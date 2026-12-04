import unittest
from unittest.mock import patch
from spd_upgrader.protocol import Packet, block_packet, status_request
from spd_upgrader.upgrade import program, HANDSHAKE, HANDSHAKE_ACK, BOOT_ID, MODEL_ID, CPU_ID, Timing


class FakeTransport:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.writes = []

    def write(self, data):
        self.writes.append(data)

    def read(self, size):
        return next(self.responses)


class UpgradeTests(unittest.TestCase):
    def test_sequence(self):
        image = bytes(2048) + bytes([255])*2048
        blocks = [block_packet(i, image[i*2048:(i+1)*2048]) for i in range(2)]
        acks = [Packet(1, 0x11, p.index, p.check, b"\x01"+bytes(7)).encode() for p in blocks]
        t = FakeTransport([BOOT_ID+b"\n", MODEL_ID, CPU_ID, HANDSHAKE_ACK.encode(), *acks])
        progress = []
        with patch("spd_upgrader.upgrade.validate_image"):
            program(t, image, Timing(0,0,0), lambda n,total: progress.append((n,total)), sleep=lambda _: None)
        expected = [b"*IDN?\n", b"IDN-SGLT-PRI?", b"*CPU?", HANDSHAKE.encode(), b"FILE:LEN 4096"]
        for p in blocks:
            expected.extend([p.encode(), status_request(p).encode()])
        expected.append(b"*GOTOMAIN\n")
        self.assertEqual(t.writes, expected)
        self.assertEqual(progress, [(1,2),(2,2)])

    def test_reject_identity(self):
        t = FakeTransport([b"wrong"])
        with patch("spd_upgrader.upgrade.validate_image"):
            with self.assertRaises(ValueError):
                program(t, bytes(2048), sleep=lambda _: None)
        self.assertEqual(t.writes, [b"*IDN?\n"])

    def test_bad_ack_no_reboot(self):
        t = FakeTransport([BOOT_ID, MODEL_ID, CPU_ID, HANDSHAKE_ACK.encode(), Packet(1,0x11).encode()])
        with patch("spd_upgrader.upgrade.validate_image"):
            with self.assertRaises(ValueError):
                program(t, bytes(2048), sleep=lambda _: None)
        self.assertNotIn(b"*GOTOMAIN\n", t.writes)

    def test_reject_image(self):
        t = FakeTransport([])
        with self.assertRaises(ValueError):
            program(t, bytes(2048))
        self.assertEqual(t.writes, [])

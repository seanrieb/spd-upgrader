import unittest
from spd_upgrader.protocol import Packet, checksum, block_packet, status_request, validate_ack


class ProtocolTests(unittest.TestCase):
    def test_block(self):
        p = block_packet(7, bytes([255])*2048)
        self.assertEqual(p.check, 0xfff80800)
        self.assertEqual(len(p.encode()), 2072)
        self.assertEqual(Packet.decode(p.encode()), p)
        self.assertEqual(len(status_request(p).encode()), 24)
        validate_ack(p, Packet(1, 0x11, 7, p.check, b"\x01"+bytes(7)))
        with self.assertRaises(ValueError):
            validate_ack(p, Packet(1, 0x11, 8, p.check, b"\x01"+bytes(7)))

    def test_invalid_length(self):
        with self.assertRaises(ValueError):
            Packet.decode(Packet(2, 0x10).encode()+b"x")

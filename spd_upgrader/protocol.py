"""UPGRADE1 packet codec; no device writes are performed here."""
import struct
from dataclasses import dataclass

HEADER = struct.Struct("<8sIHHII")
MAGIC = b"UPGRADE1"
BLOCK_SIZE = 2048


def checksum(data):
    return (-sum(data)) & 0xffffffff


@dataclass(frozen=True)
class Packet:
    op: int
    typ: int
    index: int = 0
    check: int = 0
    payload: bytes = b""

    def encode(self):
        return HEADER.pack(MAGIC, len(self.payload), self.op, self.typ,
                           self.index, self.check) + self.payload

    @classmethod
    def decode(cls, data):
        if len(data) < HEADER.size:
            raise ValueError("short UPGRADE1 packet")
        magic, length, op, typ, index, check = HEADER.unpack_from(data)
        if magic != MAGIC or len(data) != HEADER.size + length:
            raise ValueError("invalid UPGRADE1 header or length")
        return cls(op, typ, index, check, data[HEADER.size:])


def block_packet(index, data):
    if len(data) != BLOCK_SIZE:
        raise ValueError("expected exactly 2048 bytes")
    return Packet(0x10, 0x10, index, checksum(data), data)


def status_request(block):
    return Packet(1, 0x10, block.index, block.check)


def validate_ack(block, ack):
    if ack != Packet(1, 0x11, block.index, block.check, b"\x01" + bytes(7)):
        raise ValueError(f"invalid acknowledgment for block {block.index}")

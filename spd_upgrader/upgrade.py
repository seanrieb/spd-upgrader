"""Strict reference-image upgrade state machine."""
import time
from dataclasses import dataclass
from .protocol import Packet, BLOCK_SIZE, block_packet, status_request, validate_ack
from .reference import validate_image, TARGET_VERSION

BOOT_ID = b"XYZ Co Ltd,V1.0,V3.0"
MODEL_ID = b"IDN-SGLT-PRI SPD3303X-E"
CPU_ID = b"STM32F207VET6"
HANDSHAKE = Packet(2, 0x10)
HANDSHAKE_ACK = Packet(2, 0x11, payload=b"\x00\x08\x00\x00\x01\x00\x00\x00")


@dataclass(frozen=True)
class Timing:
    write_write: float = 0.250
    write_read: float = 0.150
    read_write: float = 0.250

    def __post_init__(self):
        import math
        for value in (self.write_write, self.write_read, self.read_write):
            if not math.isfinite(value) or not 0 <= value <= 60:
                raise ValueError("invalid delay")


def identify(transport, timing=Timing(), sleep=time.sleep):
    results = []
    for query, expected in ((b"*IDN?\n", BOOT_ID),
                            (b"IDN-SGLT-PRI?", MODEL_ID),
                            (b"*CPU?", CPU_ID)):
        transport.write(query)
        sleep(timing.write_read)
        result = transport.read(128).rstrip(b"\r\n")
        if result != expected:
            raise ValueError(f"unexpected identity for {query!r}: {result!r}")
        results.append(result)
        sleep(timing.read_write)
    return tuple(results)


def program(transport, image, timing=Timing(), progress=lambda n, total: None,
            sleep=time.sleep):
    """Validate identity again; transmit one exact image; do not retry on failure."""
    validate_image(image)
    identify(transport, timing, sleep)
    transport.write(HANDSHAKE.encode())
    sleep(timing.write_read)
    if Packet.decode(transport.read(32)) != HANDSHAKE_ACK:
        raise ValueError("unexpected UPGRADE1 handshake response")
    sleep(timing.read_write)
    transport.write(f"FILE:LEN {len(image)}".encode("ascii"))
    total = len(image) // BLOCK_SIZE
    for index in range(total):
        sleep(timing.write_write if index == 0 else timing.read_write)
        block = block_packet(index, image[index*BLOCK_SIZE:(index+1)*BLOCK_SIZE])
        transport.write(block.encode())
        sleep(timing.write_write)
        transport.write(status_request(block).encode())
        sleep(timing.write_read)
        validate_ack(block, Packet.decode(transport.read(32)))
        progress(index+1, total)
    sleep(timing.read_write)
    transport.write(b"*GOTOMAIN\n")


def verify_application(transport):
    response = transport.query(b"*IDN?\n").strip().decode("ascii")
    parts = response.split(",")
    if len(parts) != 5 or parts[0] != "Siglent Technologies" or parts[1] != "SPD3303X-E" or parts[3] != TARGET_VERSION or parts[4] != "V3.0":
        raise ValueError(f"unexpected application identification: {response!r}")
    return response

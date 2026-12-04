"""Strict offline extraction from a successful remote VISA JSONL capture."""
import base64
import hashlib
import json
from .protocol import Packet, block_packet, status_request, validate_ack


def extract(path):
    blocks = []
    pending = None
    requested = False
    declared = None
    reboot = False
    with open(path, encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            q, a = record["request"], record["response"]
            op = q["op"]
            if op not in ("write", "read"):
                continue
            obj = q if op == "write" else a
            data = base64.b64decode(obj.get("data", ""), validate=True)
            status = a["status"] & 0xffffffff
            if op == "write" and data.startswith(b"FILE:LEN "):
                if declared is not None or status & 0x80000000:
                    raise ValueError("duplicate or failed FILE:LEN")
                declared = int(data.split()[1])
                if declared <= 0 or declared % 2048:
                    raise ValueError("invalid declared image size")
            if declared is None:
                continue
            if status & 0x80000000:
                raise ValueError("VISA error during programming")
            if op == "write" and data == b"*GOTOMAIN\n":
                if pending is not None or len(blocks)*2048 != declared:
                    raise ValueError("premature reboot")
                reboot = True
                break
            if not data.startswith(b"UPGRADE1"):
                continue
            p = Packet.decode(data)
            if op == "write" and p.op == 0x10:
                if pending is not None or p != block_packet(len(blocks), p.payload):
                    raise ValueError("invalid or out-of-order data block")
                pending = p
                requested = False
            elif op == "write" and p.op == 1:
                if pending is None or requested or p != status_request(pending):
                    raise ValueError("unexpected status request")
                requested = True
            elif op == "read" and p.op == 1:
                if pending is None or not requested:
                    raise ValueError("unexpected acknowledgment")
                validate_ack(pending, p)
                blocks.append(pending.payload)
                pending = None
            else:
                raise ValueError("unexpected programming packet")
    image = b"".join(blocks)
    if not reboot or pending is not None or declared != len(image):
        raise ValueError("incomplete capture")
    return image


def digest(image):
    return hashlib.sha256(image).hexdigest()

import argparse
from pathlib import Path
from .capture import extract, digest


def main(argv=None):
    parser = argparse.ArgumentParser(description="Native Siglent SPD research tools")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="discover supported USB devices")
    info = sub.add_parser("info", help="query identification only")
    info.add_argument("--index", type=int, default=0)
    cap = sub.add_parser("capture", help="validate successful capture offline")
    cap.add_argument("path", type=Path)
    cap.add_argument("-o", "--output", type=Path)
    args = parser.parse_args(argv)
    if args.cmd == "capture":
        image = extract(args.path)
        print(f"Verified {len(image)//2048} blocks, {len(image)} bytes")
        print("SHA256:", digest(image))
        if args.output:
            with args.output.open("xb") as f:
                f.write(image)
        return 0
    from .usbtmc import discover, IDS, USBTMC
    devices = discover()
    if args.cmd == "list":
        for i, d in enumerate(devices):
            print(f"{i}: {d.idVendor:04x}:{d.idProduct:04x} {IDS[d.idVendor,d.idProduct]}")
        return 0
    if not 0 <= args.index < len(devices):
        parser.error("device index not found; run list")
    with USBTMC(devices[args.index]) as transport:
        print(repr(transport.query(b"*IDN?\n")))
    return 0

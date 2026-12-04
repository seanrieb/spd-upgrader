import argparse
import time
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
    ref = sub.add_parser("reference-upgrade", help="verified reference pair only; dry run by default")
    ref.add_argument("ads", type=Path)
    ref.add_argument("image", type=Path)
    ref.add_argument("--execute", action="store_true")
    ref.add_argument("--write-write-ms", type=float, default=250)
    ref.add_argument("--write-read-ms", type=float, default=150)
    ref.add_argument("--read-write-ms", type=float, default=250)
    args = parser.parse_args(argv)
    if args.cmd == "capture":
        image = extract(args.path)
        print(f"Verified {len(image)//2048} blocks, {len(image)} bytes")
        print("SHA256:", digest(image))
        if args.output:
            with args.output.open("xb") as f:
                f.write(image)
        return 0
    if args.cmd == "reference-upgrade":
        from .reference import load_reference, TARGET_VERSION
        from .upgrade import Timing, identify, program, verify_application
        image = load_reference(args.ads, args.image)
        timing = Timing(args.write_write_ms/1000, args.write_read_ms/1000, args.read_write_ms/1000)
        from .usbtmc import discover, USBTMC
        devices = discover()
        if len(devices) != 1 or (devices[0].idVendor, devices[0].idProduct) != (0x0483,0x7540):
            parser.error("connect exactly one supported instrument in bootloader mode")
        with USBTMC(devices[0]) as transport:
            for result in identify(transport, timing):
                print(result.decode("ascii"))
            print(f"Reference verified: {len(image)} bytes, target {TARGET_VERSION}")
            if not args.execute:
                print("Dry run complete; no programming commands sent.")
                return 0
            if input("Type PROGRAM to begin programming: ") != "PROGRAM":
                print("Cancelled.")
                return 1
            start = time.monotonic()
            try:
                program(transport, image, timing, lambda n,total: print(f"\r{n}/{total} blocks ({100*n/total:.1f}%)", end="", flush=True))
            except BaseException:
                print("\nProgramming stopped; keep instrument powered and inspect error. No automatic retry.")
                raise
            print(f"\nReboot command sent; elapsed {time.monotonic()-start:.1f} s")
        deadline = time.monotonic()+30
        while time.monotonic() < deadline:
            time.sleep(1)
            devices = discover()
            if len(devices) == 1 and (devices[0].idVendor,devices[0].idProduct) == (0xf4ec,0x1430):
                with USBTMC(devices[0]) as transport:
                    print("Verified:", verify_application(transport))
                return 0
        print("Reboot not verified; inspect instrument and run info.")
        return 1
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

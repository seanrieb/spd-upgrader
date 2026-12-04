# SPD Upgrader

Native Python tools for Siglent SPD3303X-E firmware research on macOS. No Windows, VISA or vendor DLL.

## Setup

Install libusb with Homebrew if needed. In your project virtual environment:

    python -m pip install -e .
    python -m unittest discover -s tests -v
    python -m spd_upgrader list
    python -m spd_upgrader info

Connect the instrument to macOS, not a virtual machine. Stop any other USB session first. The info command only sends *IDN? followed by LF.

## Offline capture validation

    python -m spd_upgrader capture local/remote_capture_success.jsonl -o local/firmware_decoded.bin

The validator checks sequential blocks, packet checksums, matching positive acknowledgments, declared length and the reboot command. Output is created only after validation and will not overwrite an existing file.

## Status

Native transport is experimental and needs physical hardware testing. ADS decoding and programming are not implemented. See docs/protocol.md. Keep all vendor images, captures and serial numbers local; do not commit them.

# SPD Upgrader

Native Python tools for Siglent SPD3303X-E firmware research on macOS. No Windows, VISA or vendor DLL.

## Setup

Install libusb with Homebrew if needed. In your project virtual environment:

    python -m pip install -e .
    python -m unittest discover -s tests -v
    python -m spd_upgrader list
    python -m spd_upgrader info

Connect the instrument to macOS, not a virtual machine. Stop any other USB session first.

## Offline capture validation

    python -m spd_upgrader capture local/remote_capture_success.jsonl -o local/firmware_decoded.bin

The validator checks sequential blocks, packet checksums, matching positive acknowledgments, declared length and the reboot command. Output is created only after validation and will not overwrite an existing file.

## Experimental reference-image upgrade

Only the exact verified SPD3303X-E V3.0 firmware 1.01.01.02.07R2 is supported. Supply both the original ADS and the extracted image; both are hash-checked. Disconnect loads, enter bootloader mode manually, and connect exactly one supported device. Dry run performs identity checks but no programming:

    python -m spd_upgrader reference-upgrade local/SPD3303X-E_V1.01.01.02.07R2.ADS local/firmware_decoded.bin

Add --execute to enable programming, then type PROGRAM at the prompt. Default delays match the successful bridge transfer; optional timing flags are experimental. Do not interrupt power during programming. No automatic retries. After final acknowledgment sends *GOTOMAIN and checks application identity.

Native USB identification has been tested in application and bootloader modes. Standalone large packet writes and programming are not yet hardware validated. General ADS decoding remains unresolved. Keep vendor images, captures and serial numbers local; do not commit them.

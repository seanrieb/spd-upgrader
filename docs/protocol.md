# Observed SPD3303X-E V3.0 protocol

The successful transfer used USBTMC with a single DEV_DEP_MSG_OUT message per application write. USB endpoint packet size is not the application message size. Tags cycle 1 through 255.

UPGRADE1 header: little endian <8sIHHII>, magic UPGRADE1, payload length, operation, type, block index, checksum. Checksum hypothesis: negative sum of payload bytes modulo 2^32. Offline capture validator checks this for every block.

Observed handshake op 2 type 0x10, response op 2 type 0x11 with payload 00 08 00 00 01 00 00 00. Then FILE:LEN 610304 (no newline), 298 blocks of 2048 bytes. Each data write op 0x10 type 0x10, status request op 1 type 0x10, response op 1 type 0x11 with eight-byte payload 01 00 00 00 00 00 00 00. After last acknowledgment the vendor application waits for user confirmation then sends *GOTOMAIN followed by LF and closes. Device reboots.

ADS encoding remains unresolved. No programming CLI is exposed. Native transport currently supports single-message reads only; it has not yet been exercised on physical hardware.

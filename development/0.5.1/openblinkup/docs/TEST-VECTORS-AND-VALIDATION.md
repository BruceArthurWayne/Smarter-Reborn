> Historical development notes. Local details removed. See the repository README before using any scripts.

# OpenBlinkUp Test Vectors & Validation (Experimental)

## Scope
This compares the reference encoder against **independently documented** protocol constraints/vectors available publicly. It does **not** prove compatibility with real Electric Imp/Smarter devices.

## Independently documented vectors/constraints used

| Item | Source | Value / constraint | Result in this project |
|---|---|---|---|
| CRC-16/ARC check value | Public CRC-16/ARC standard; rsaxvc notes CRC table fingerprint matches Linux `crc16.c` (poly 0x8005 reflected) | `crc16_arc("123456789") == 0xBB3D` | PASS (unit test) |
| Sync/preamble concept | US20140025795A1; rsaxvc writeup | 8 sync bytes of alternating pattern + preamble `0x2A` | PASS (frame structure tests; configurable sync byte 0xAA/0x55) |
| Frame fields | US20140025795A1 | length byte + body + 16-bit CRC over length+body | PASS (structure test) |
| Packet TLV form | US20140025795A1 | `type (1) + length (1) + data` | PASS (TLV encode test) |
| Packet string form (alternate report) | rsaxvc writeup | `type + UTF8 + NUL` | Supported as configurable variant (not device-verified) |
| Optical modes | Electric Imp docs | binary 2-level fixed rate; tri-level with embedded clock | Supported as experimental symbol mappings (not device-verified) |

## What is NOT available publicly (no official full-byte vector)
- No official Electric Imp-published full BlinkUp frame test vector (hex) for a known SSID/password/token.
- No official public confirmation of exact current production CRC variant/endianness/bit-order for Smarter devices.
- No official public enrollment token format.

## Validation method
- Unit tests (`tests/`): CRC vectors, frame structure, TLV encoding, bit roundtrip, encoder metadata safety.
- Runtime validator (`openblinkup/validator.py`): checks sync/preamble/length/CRC consistency for generated frames.
- Dashboard `/api/encode` returns frame hex + validation metadata (dummy/test data only).

## Result classification
- **Simulated/bench logic:** encoder/validator/tests pass in software.
- **Bench-tested on hardware:** NOT YET (no approved ESP32 flash / optical bench capture performed).
- **Genuine appliance connectivity:** NOT TESTED / NOT CLAIMED.

> Historical development notes. Local details removed. See the repository README before using any scripts.

# OpenBlinkUp Protocol Research (evidence-based)

Date: 2026-12-16  
Status: Research only. No real device provisioning performed. No credentials used.

## Sources (public)

1. Electric Imp patent US20140025795A1 / US8984107B2 ("Optically configured modularized control system..." ), published 2014-01-23 / granted 2015-03-17.  
   https://patents.google.com/patent/US20140025795A1/en
2. Electric Imp Dev Center: "How To Add BlinkUp To Your Mobile App / What is BlinkUp" (optical modes, flow).  
   https://developer.electricimp.com/manufacturing/sdkdocs/whatisblinkup
3. Electric Imp Dev Center: BlinkUp SDK downloads / platform docs (SDK customer/API-key gated).  
   https://developer.electricimp.com/manufacturing/sdkdocs
4. Electric Imp imp005 datasheet (BlinkUp phototransistor circuit, factory/end-user bit rates, electrical BlinkUp input note).  
   https://developer.electricimp.com/sites/default/files/2017-07/imp005_SPUZ1GC_20170105.pdf
5. Electric Imp imp002 specification (BlinkUp phototransistor input; end-user 30-60 bps, factory 120 bps).  
   https://cdn.sparkfun.com/datasheets/Wireless/WiFi/imp002_specification.pdf
6. Richard A. Shaw (rsaxvc.net) reverse-engineering writeup "BlinkUp Protocol Reversing" (2018-04-06), based on Android app smali analysis.  
   http://rsaxvc.net/blog/2018/4/6/BlinkUp_Protocol_Reversing.html
7. Electric Imp Bluetooth BlinkUp docs/lib (BLE alternative; same enrollment/Wi-Fi concepts, different transport).  
   https://developer.electricimp.com/examples/bluetoothblinkup  
   https://github.com/electricimp/BTLEBlinkUp
8. Electric Imp API docs: `imp.setwificonfiguration()` / `imp.setenroltokens()` concepts (device-side; not available on stock Smarter firmware).  
   https://developer.electricimp.com/api/imp/setwificonfiguration

## Verified facts (high confidence)

- BlinkUp is an optical data transmission mechanism using brightness modulation (screen/LED) sensed by device phototransistor (Sources 1,2,4,5).
- Transmitted data includes Wi-Fi/network configuration and enrollment/activation information (enrollment token / plan ID) for impCloud activation (Sources 1,2,8).
- Public docs describe two optical modes (Source 2):
  - **Binary two-level**: max/min brightness at fixed rate (**60Hz**).
  - **Tri-level**: max/mid/min with embedded clock data, allowing faster operation depending on transmitter.
- Patent describes frame structure (Source 1, [0117], [0136]-[0138]):
  - Sync: 8 bytes of `0xAA` (alternating black/white) for brightness/timing calibration.
  - `0x2A` data preamble byte.
  - Byte indicating total data length.
  - Data packet(s): `1 byte type - 1 byte length - length bytes data` (one or more).
  - 16-bit CRC of data sent between total length byte and CRC (error detection).
- imp002/imp005 docs give timing/rate context (Sources 4,5): end-user BlinkUp ~30-60 bps depending on device; factory config faster (120 bps imp002, 142 bps imp005 test fixture/red LED). Electrical config can be fed to OPTO_IN at factory rate (vendor-specific).
- Official BlinkUp SDK is proprietary/customer-gated and requires BlinkUp API key; enrollment tokens are issued/controlled by Electric Imp/manufacturer product flow (Sources 2,3).

## Reverse-engineered / plausible (medium confidence, NOT official spec)

From rsaxvc (Source 6), based on Android app smali:
- Packet types observed: `wifi(1,5,6)`, `wps(3,5)`, `fwUpgrade(4)`, `clear(7)`.
- Wifi takes: enrollment token (5), siteid (5), ssid (1), wpa2psk password (6) (field/type IDs as observed).
- Packet header: 8 bytes of `0x55/0xAA` alternating preamble (written as 85 decimal / 0b10101010), then header byte `42` (`0x2A`), then length appended and CRC updated; CRC accumulator zeroed at point indicated in writeup.
- Payload described as: 1-byte packet type followed by UTF8 string ending with NULL terminator; multiple type/string pairs can be appended.
- CRC table fingerprint matched common CRC-16 with poly `0x8005`.
- Encoding options mentioned: half and two-thirds speed; binary (black/white) and trinary encoding.

**Important discrepancy:** Patent states data packets are `type + length + data bytes`; rsaxvc states `type + UTF8 string + NULL terminator`. This may reflect different protocol versions/layers/interpretations. **Unresolved.**

## Unknown / not verified (blocking real-device compatibility)

- Exact on-wire field encoding for current production impOS/BlinkUp (v1/v2/trinary) used by Smarter devices.
- Exact symbol mapping for binary vs tri-level modes (bit-to-brightness mapping, clock embedding, framing).
- Exact CRC variant parameters for current payload format (init/xorout/refin/refout/byte order) beyond poly hint.
- Exact enrollment token/siteid/plan-id encoding expected by Smarter production devices.
- Whether Wi-Fi-only config (no valid enrollment token / no cloud activation) is accepted by stock Smarter imps; likely not useful and may be rejected.
- Whether Smarter devices use standard BlinkUp flow or vendor-specific constraints.

## Wi-Fi-only provisioning vs cloud activation (critical distinction)

- **Wi-Fi-only provisioning (theoretical):** transmit SSID/password/network params to device radio stack.
- **Cloud activation/enrollment (required for Electric Imp platform use):** device also needs valid enrollment token/plan/product association and must contact impCloud; manufacturer controls production enrollment.
- For stock Smarter appliances, Wi-Fi config alone does **not** provide local control and does **not** prove cloud ownership transfer/recovery. (Sources 2,7,8 + project constraints)

## Security/ethics boundary
- Do not fabricate/guess enrollment tokens.
- Do not bypass cloud ownership/authentication.
- Do not transmit real Wi-Fi credentials in experiments.
- Do not claim real-device compatibility without genuine tested evidence.

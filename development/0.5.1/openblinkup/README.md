# OpenBlinkUp (Experimental)

Experimental, evidence-based project to research and prototype **optical BlinkUp-style Wi-Fi provisioning** without relying on the proprietary Electric Imp mobile SDK.

## Status
- **Protocol research:** evidence collected (patent + official docs + reverse-engineering writeup).
- **Python reference encoder:** implemented as **experimental/reference** (byte-level packet builder + CRC + symbol framing). **Not verified compatible** with real Electric Imp/Smarter devices.
- **Browser optical transmitter:** experimental test pattern transmitter (uses generated frames; no credentials logged).
- **ESP32 LED transmitter prototype:** source-only prototype (NOT flashed).
- **Diagnostics dashboard:** local dashboard for encoder tests + bridge/LAN/DHCP/DNS diagnostics.

## Safety / boundaries
- No proprietary Electric Imp SDK used.
- No cloud ownership/authentication bypass. No enrollment token fabrication.
- Wi-Fi-only provisioning is investigated separately from cloud activation (they are different).
- No Wi-Fi passwords written to logs. No credentials hardcoded.
- Existing Smarter Reborn projects and ESP32 firmware are preserved; existing hardware is **not reflashed**.
- No appliance disassembly, no heater safety-control modification.

## Layout
- `docs/` research, findings, limitations
- `openblinkup/` Python package (encoder/protocol/diagnostics)
- `tests/` automated tests
- `browser/` browser-based optical transmitter prototype
- `esp32/` ESP32 LED transmitter prototype (source only)
- `dashboard/` local diagnostics/testing dashboard

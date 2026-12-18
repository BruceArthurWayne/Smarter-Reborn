> Historical development notes. Local details removed. See the repository README before using any scripts.

# BlinkUp Manager Module (Smarter Reborn)

## Purpose
A safe "Add Appliance" / BlinkUp planning module for Electric Imp-based Smarter devices (iKettle 3.0, Coffee 2nd gen, FridgeCam).

This module is **guided and diagnostic only**. It does **not** perform unsupported cloud enrollment operations.

## Features implemented
- Add Appliance wizard UI (`Add Appliance (BlinkUp)`)
- Wi-Fi configuration validation (2.4GHz guidance, SSID/password format checks)
- BlinkUp compatibility checker (platform/model/official-app/token readiness)
- Flashing-light safety warning + explicit confirmation checkbox
- Guided pairing session logging (no optical transmission by server)
- Pre-pairing subnet snapshot and post-pairing "new device candidate" check (real LAN scan)
- LED status / diagnostic reference panel
- Local event logging (redacted; no Wi-Fi passwords, no tokens)

## API endpoints (local)
- `GET /api/blinkup/info` - module capabilities, references, LED/compatibility info
- `POST /api/blinkup/compatibility` - validate Wi-Fi config and compatibility (password used for validation only, never stored)
- `POST /api/blinkup/event` - store safe event log entry (secret keys redacted)
- `POST /api/blinkup/pairing/start` - log guided pairing session start
- `POST /api/blinkup/pairing/check` - compare before/after subnet scan and return new IP/MAC candidates
- `GET /api/blinkup/events` - list local BlinkUp/pairing events

## Security & safety behavior
- Wi-Fi passwords are **not** written to DB logs and **not** written to app logs.
- SSIDs are stored only in redacted form in pairing events.
- No enrollment token generation.
- No auth/cert bypass.
- No device reset/factory clear.
- No firmware operations.
- No heating control.

## Limitations (important)
- Browser cannot perform official Electric Imp production enrollment for Smarter devices.
- Actual BlinkUp optical transmission should be done via official Smarter/Electric Imp app flow.
- Wi-Fi provisioning alone does not make Smarter production devices locally controllable or independent of Smarter/Electric Imp cloud enrollment.
- Post-pairing discovery depends on same-LAN visibility and ARP availability.

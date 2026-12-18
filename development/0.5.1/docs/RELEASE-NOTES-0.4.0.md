> Historical development notes. Local details removed. See the repository README before using any scripts.

# Smarter Reborn 0.4.0 - Electric Imp Recovery

## Release Summary
- **Version**: 0.4.0
- **Release Name**: Electric Imp Recovery
- **Status**: Read-only diagnostics — no control commands enabled
- **Server**: Umbrel 1 (<local-address>), port 8371

## What's New
### Unified Dark Dashboard
- Modern responsive dark interface with persistent navigation sidebar
- 13 view sections: Overview, Coffee Machine, iKettle, FridgeCam, Electric Imp,
  OpenBlinkUp, ESP32 Bridge, Network Discovery, Cloud Diagnostics, Home Assistant,
  Recovery Centre, Live Logs, Settings, About and Updates
- Clear connection status indicators (GREEN/AMBER/RED/GREY) throughout

### Device Sections
- **Coffee Machine (SMC01)**: Electric Imp / BlinkUp cloud device. Provisioning
  diagnostic procedure included. Not yet identified on LAN — use diagnostics to probe.
- **iKettle V3 (SMKET01)**: Verified on LAN at <local-address> (MAC <hardware-address>).
  No local control commands (boil/heat/grind) enabled. Read-only monitoring only.
- **FridgeCam (SFC01)**: Electric Imp / BlinkUp cloud device. Not yet identified on LAN.

### Electric Imp Recovery Centre
- Prioritises Smarter Coffee V2 SMC01 provisioning diagnostic procedure
- LED status interpretation table (Electric Imp 250 ms code units)
- Wi-Fi provisioning status tracking
- DHCP detection and wireless association status
- Internet connectivity assessment
- Manufacturer enrollment status (Electric Imp cloud / Smarter account)
- Guided recovery instructions distinguishing verified findings from experimental
  features and unknown states

### Protocol Research Integration
- Electric Imp BlinkUp LED code reference (verified from archived Dev Center)
- Binary two-level (60Hz) and tri-level optical modes
- Patent-described frame structure: sync 0xAA×8, preamble 0x2A, length byte,
  data packets, CRC-16
- SDK version history: Android v6.4.3–v6.5.0, iOS 20.0.1–20.2.0
- Public endpoint health: smarter.am, www.smarter.am, smarter-live.appspot.com,
  api.electricimp.com all DNS+TLS verified from this network (2026-12-16)
- Upstream Smarter V3 HA integration archived (issue #91 reports API/enrollment failures)

### smarter-client 0.2.4 Research
- PyPI package confirmed available (MIT, @kbirger)
- Downloaded and inspected locally (no global install)
- Backend: Firebase Auth + Realtime Database (`smarter-live`) via `pyrebase-air`
- Device wrapper: `SmarterKettleV3` (`SMKET01`) only — **no Coffee V2 or FridgeCam**
- Discovery: user → networks → devices → model class mapping
- Not enabled as working cloud adapter; marked experimental/unknown

### OpenBlinkUp
- 12/12 software tests passing (isolated Python 3.11 environment)
- Reference encoder/tests exist; real optical provisioning not verified on appliances
- No transmit performed on existing devices
- No enrollment token fabrication or cloud ownership bypass

### Home Assistant Integration
- Custom component scaffold: `custom_components/smarter_reborn/`
- Read-only local network adapter (ping/TCP/ARP evidence)
- Cloud/Firebase adapters marked unknown/unverified (no fake endpoints)
- No control commands exposed
- Installable manually or via HACS (custom repository)
- Diagnostics redaction: passwords/tokens/secret fields removed from exports

### Safety & Blockers
- **No control commands**: No boil/brew/grind/heater commands exposed
- **No auth bypass**: Credentials stored locally only; never echoed/logged
- **No simulated readings**: Genuine network observations only
- **Clear distinction**: verified vs experimental vs unknown
- **Remaining blockers** (see BLOCKERS.md):
  - Coffee V2 not identified on LAN (no IP/MAC/DHCP evidence)
  - FridgeCam not identified on LAN
  - Router/bridge read-only credentials not provided
  - No verified Smarter V3 cloud/Firebase API
  - HA live install not authorized

### What Has NOT Changed
- No factory reset, no reflash, no heating/brewing/grind commands
- No auth bypass or credential fabrication
- No simulated readings presented as real
- No live Umbrel/Home Assistant deployment
- No device firmware modifications
- Existing data preserved (SQLite DB, observations, settings)

## Upgrade from 0.1.0
- New dashboard with dark theme and unified navigation
- Added Coffee Machine and FridgeCam sections
- Electric Imp Recovery Centre with SMC01 diagnostic procedure
- OpenBlinkUp integration and 12/12 test results
- Cloud diagnostics with public endpoint health checks
- Home Assistant integration scaffold (0.4.0, not deployed)
- Updated packaging: umbrel-app.yml, docker-compose.yml, Dockerfile
- Version bump from 0.1.0 to 0.4.0

## Known Constraints
- Coffee V2 SMC01: not positively identified on LAN from this container
- FridgeCam SFC01: not positively identified on LAN
- Electric Imp cloud connectivity: unverified for stock V3 devices
- Router/ESP32 bridge read-only diagnostics: requires authorized credentials
- Home Assistant: scaffold only; no live deployment performed

## Compatibility
- Manual install: copy `custom_components/smarter_reborn` to `<HA config>/custom_components/`
- HACS: custom repository after review
- Umbrel: update via app-store manifest version change (0.4.0)
- Docker: rebuild image after manifest version change

## Links to Supporting Documents
- `docs/INSTALL.md` — Manual/HACS installation instructions
- `docs/ROLLBACK.md` — Rollback procedure
- `docs/BLOCKERS.md` — Remaining technical blockers
- `docs/COMPATIBILITY-REPORT.md` — Evidence-based compatibility analysis
- `docs/CLOUD-DEPENDENCY-REPORT.md` — Cloud dependency findings
- `docs/PROVISIONING-DIAGNOSTIC-SMC01.md` — SMC01 diagnostic procedure
- `docs/PROTOCOL-RESEARCH.md` — OpenBlinkUp protocol research
- `docs/ENROLLMENT-RECOVERY-AND-LIMITS.md` — Enrollment recovery findings
- `docs/PYPI-SMARTER-CLIENT-0.2.4-ANALYSIS.md` — smarter-client inspection
- `tests/` — Automated test suite (15/15 PASS)

## Testing
- Static checks: py_compile + 7 unit tests passing (FAILED 0)
- Isolated Python 3.11 environment tests (no HA dependency)
- Not: full Home Assistant runtime integration (requires approval/deployment)
- Dashboard loads, navigation works, diagnostic buttons functional
- Credentials protected (local .secrets/credentials.json, chmod 600)
- Existing data preserved (SQLite DB not overwritten)
- No unsupported controls enabled (boil/brew/grind disabled)
- Rollback procedure available (remove integration, restart HA)

## Deployment Command (Umbrel)
```bash
# After placing updated package in Umbrel app store directory:
umbrel apps update smarter-reborn
# Or manual reinstall:
# 1. Remove existing: umbrel apps remove smarter-reborn
# 2. Install updated: umbrel apps install /path/to/smarter-reborn
```

## Approval Required Before
- Any live Umbrel service restart or deployment
- Router/bridge read-only login execution (credentials not provided in this session)
- Home Assistant integration restart/restart with new config
- Any coffee machine power cycle or BlinkUp transmission attempt
</MD
echo "RELEASE-NOTES-0.4.0.md written OK"
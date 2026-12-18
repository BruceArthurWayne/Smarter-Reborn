> Historical development notes. Local details removed. See the repository README before using any scripts.

# Phase 3 Status (honest)

## Completed in this workspace
- Preserved existing project (no restart from scratch). Backups created in `<workspace>/_backups/`.
- Added modular protocol adapter system (`app/backend/adapters/`) for future devices (iKettle v3, Smarter Coffee v1/v2, FridgeCam) with honest capability flags.
- Improved backend/API for read-only monitoring:
  - `/api/adapters`, `/api/scan/subnet`, `/api/diagnostics`
  - subnet scan limited to /24 max, TCP connect probes only (no payload)
  - diagnostics are read-only (ping/ARP/TCP connect)
- Improved UI to a Smarter-like, read-only dashboard (no fake temp/water controls; clear "read-only monitoring" labels).
- Added Umbrel host install scripts (single command) and Umbrel custom-app-store-style folder (`umbrel-store/`).
- Added docs for install command and phase 3 status.

## Real network findings (verified)
- Umbrel <local-address> reachable; ports 22/80/443 open.
- Home Assistant <local-address> reachable; 8123 open; MQTT 1883 open.
- iKettle <local-address> reachable (real ICMP). MAC <hardware-address> (previously observed). No 80/443/2081 listening (connect probes).
- <local-address>/24 scan: 56 alive hosts, **0 hosts with port 2081 open**. No Coffee 2nd gen / FridgeCam positively identified by safe network fingerprint.

## Not completed (blocked / unavailable from this workspace)
- **Actual install on Umbrel dashboard**: cannot execute (no SSH/Docker access to <local-address> from this container). Install command/script prepared.
- **Actual MQTT connection/publish to existing broker**: not performed because credentials were not provided and publishing changes broker-retained discovery state. UI/script supports secure env-var credentials.
- **Automatic identification of Coffee 2nd gen / FridgeCam**: not possible via safe LAN fingerprint alone (Electric Imp cloud devices, no known local control port). Need user-confirmed IP/MAC from router/HA DHCP.

## Electric Imp / software-only bridge conclusion (evidence-based)
- iKettle 3.0 SMKET01 = Electric Imp imp005 (high confidence). Coffee 2nd gen/FridgeCam = Electric Imp/BlinkUp platform (confirmed), exact module variant not physically confirmed here.
- Software-only migration/reprogram of production-enrolled imp modules to own server/impCentral: **not feasible without vendor (Smarter) cooperation**.
- Software-only conversion of stock firmware to MQTT/ESPHome/Matter control: **not feasible** (no verified local API; ESPHome/Matter require different firmware/hardware).
- Read-only MQTT availability bridge to Home Assistant: **feasible and implemented** (availability/IP only).
- Hardware fallback (iKettle 3.0): ESP32 + ESPHome replacement projects exist; invasive and mains-risk. "Solderless" may be possible for some connections depending on method, but opening base and handling mains wiring remains required; not performed.

## Safety / constraints respected
No resets, no firmware erase/write, no auth bypass/cert bypass, no router/DNS changes, no heating activation, no unrelated service changes, no simulated readings.

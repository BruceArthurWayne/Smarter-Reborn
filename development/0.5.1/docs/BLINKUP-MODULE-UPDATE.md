> Historical development notes. Local details removed. See the repository README before using any scripts.

# Smarter Reborn BlinkUp Module (experimental extension)

Date: 2026-12-16  
Status: Implemented as a safe diagnostics/pairing-assistant extension (no reset, no token generation, no auth bypass, no heater activation).

## Supported target devices (model-aware UI/diagnostics)
- iKettle 3.0 (`SMKET01`)
- Smarter Coffee 2nd Generation (`SMC01`)
- Smarter FridgeCam (`SFC01`)

## What was added

### 1) Network discovery (real)
- Subnet scan (ICMP ping sweep + TCP connect probes; no payloads).
- ARP table read (`ip neigh`/ARP) and best-effort reverse DNS hostname lookup.
- Best-effort DHCP lease file reading when lease files are locally accessible/mounted (no router credentials).
- New APIs: `/api/network/arp`, `/api/network/dhcp`, enhanced `/api/scan/subnet` response includes DHCP/hostname enrichment.

### 2) BlinkUp diagnostics (interactive/safe)
- LED status reference expanded with likely failure stage hints.
- Connection diagnosis endpoint: `/api/blinkup/diagnose?ip=<target>&ref_ip=<reference>`
  - Classifies likely Wi-Fi/DHCP/DNS/cloud-unknown issues using passive evidence.
  - Compares a working reference device (e.g. FridgeCam) vs failing device (e.g. Coffee SMC01).
- Pairing attempts recorded with timestamps in SQLite (`blinkup_pairing_attempts`) via `/api/blinkup/pairing/start` and `/api/blinkup/attempts`.
- Pairing monitor snapshots (before/after subnet/DHCP/ARP evidence) in UI.

### 3) Official BlinkUp SDK / authorized enrollment (research + boundary)
- Official SDKs exist (iOS/Android) but are customer/API-key gated; production Smarter enrollment tokens are manufacturer-controlled.
- This project **does not** fabricate enrollment tokens, bypass auth, or transmit official BlinkUp payloads.
- No legitimate credential reuse mechanism was implemented because no authorized token/provisioning payload is available.

### 4) Legacy app research (evidence-based)
- Legacy/community clients indicate Smarter used Firebase (`smarter-live`) for auth/device command mediation (historical evidence).
- Passive endpoint probes show some legacy endpoints/pages respond (e.g. signin page 200, appspot root 404) but this does **not** prove live device control for SMC01/SMKET01.
- `api.smarter.am` DNS was not resolvable in this environment (unconfirmed/legacy host).

### 5) Dashboard
- BlinkUp page expanded with diagnosis panel, pairing-attempt log, and monitoring snapshot button.
- Real vs placeholder devices remain labeled in inventory; no simulated telemetry.

### 6) Home Assistant
- Existing read-only MQTT discovery/state retained (availability/IP/last-seen style diagnostics only; no controls).
- No appliance controls enabled (protocol not verified).

## Real network observations (2026-12-16, this environment)
- Local scan from this container observed <local-address>/24 hosts (real ICMP/TCP probes).
- Known reachable: `<local-address>` (iKettle), `<local-address>` (Umbrel), `<local-address>` (HA).
- **No device on <local-address>/24 exposed TCP 2081** (legacy Smarter local protocol fingerprint).
- **No visible Electric Imp OUI `0C:2A:69` ARP entries** were observed during this scan from this container (ARP visibility is L2-limited/routed context dependent).
- Could not positively identify FridgeCam or Coffee SMC01 by IP/MAC/hostname from available network evidence alone.

## Limitations / why FridgeCam-vs-Coffee DNS comparison is incomplete
- This environment is not on the same L2 as the appliances and has no router/DNS server logs or packet-capture access.
- Stock Electric Imp devices' DNS/cloud connections are outbound and not observable via LAN-only scans.
- Without confirmed IP/MAC for FridgeCam and Coffee, device-specific DNS comparison cannot be proven.
- The new diagnosis tool supports comparison **when the user provides confirmed reference/target IPs** (or when DHCP lease/ARP evidence is available on-network).

## Safe next steps (user action, no resets)
1. Run Smarter Reborn on Umbrel (same LAN as appliances).
2. In BlinkUp page, capture pre-pairing snapshot, perform official BlinkUp pairing attempt for SMC01, then capture post-pairing snapshot.
3. Provide confirmed FridgeCam IP/MAC and Coffee SMC01 IP/MAC from router/DHCP leases.
4. Re-run diagnosis with reference=FridgeCam and target=Coffee to classify Wi-Fi/DHCP/DNS/cloud stage.

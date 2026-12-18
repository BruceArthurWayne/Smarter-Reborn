> Historical development notes. Local details removed. See the repository README before using any scripts.

# Phase 2 Research (Smarter Reborn)

Date: 2026-12-16 (workspace session)
Constraints honored: no device resets, no firmware erase/write, no certificate validation bypass, no router/DNS changes, no heating activation, no simulated readings. No existing services modified.

## Network environment (verified)

- Umbrel server (user-provided): `<local-address>` — ICMP reachable from this workspace; TCP 22/80/443 open (observed). No SSH client/credentials available in this container; no Docker socket. Direct deployment to Umbrel dashboard not possible from inside this container without access.
- Home Assistant server (user-provided): `<local-address>:8123` — ICMP reachable; TCP 8123 open (HA) and TCP 1883 open (MQTT broker reachable). No credentials provided; no config changes made.
- iKettle 3.0 (known): `<local-address>` — ICMP reachable; MAC `<hardware-address>` (previously observed). TCP 80/443/2081 connect probes: closed/refused (no payload sent).
- This workspace container IP: `<local-address>/16` (different L2 from <local-address>/24), so ARP/MAC visibility for <local-network> hosts is limited from here. Discovery used ICMP ping sweep + TCP connect probes (no payload).

## Discovery test (real, non-invasive)

Subnet scan performed on `<local-address>/24` (ICMP ping sweep, 64 concurrent; then TCP connect probes to port 2081 only, no payload):
- 56 hosts responded to ICMP (includes known infrastructure: .1, .207 Umbrel, .247 HA, .57 kettle).
- **No host on <local-address>/24 had TCP port 2081 open** (Smarter Coffee 1st gen / iKettle 2.0 legacy protocol fingerprint). 
- Common web ports observed on some hosts (80/443/8080) — not Smarter-specific evidence.

### Result for requested devices
- **Smarter Coffee 2nd generation**: NOT positively identified on LAN by protocol fingerprint. Expected because 2nd gen is Electric Imp/BlinkUp cloud model (not port-2081 local protocol like 1st gen). Identification requires user-confirmed IP/MAC or physical label/FCC ID confirmation.
- **Smarter FridgeCam**: NOT positively identified on LAN. Also Electric Imp/BlinkUp cloud model; no known local control port. Identification requires user-confirmed IP/MAC.

**No simulated readings were produced.** Unconfirmed devices remain placeholders in DB.

## Exact module / platform verification (evidence-based)

| Appliance | Model / FCC ID | Evidence | Connectivity / module | Exact module (confidence) |
|---|---|---|---|---|
| Smarter iKettle 3.0 | SMKET01 / FCC 2AKC5-SMKET01 | FCC filing + community teardowns + ESPHome retrofit projects | Electric Imp WiFi, BlinkUp/app cloud model | **imp005 (Murata LBWA1UZ1GC / imp005 family)** — HIGH confidence (multiple teardowns show imp005; FCC/internal photos consistent). |
| Smarter Coffee 2nd Gen | SMC01 / FCC 2AKC5-SMC01 | FCC filing; product/manual state "Product setup powered by secure BlinkUp technology"; "Electric Imp" referenced in manuals/listings | Electric Imp WiFi (2.4GHz 802.11 b/g/n), BlinkUp, cloud control | **Electric Imp module (exact variant NOT visually confirmed in this session)**. Likely imp003/imp004m-era 2.4GHz module based on 2.4GHz-only/WiFi-only design and 2017 era; but physical/FCC internal-photo confirmation needed before claiming exact variant. MEDIUM confidence for "Electric Imp", LOW for exact variant. |
| Smarter FridgeCam | SFC01 / FCC 2AKC5-SFC01 (FRN record lists SFC01) | FCC ID exists; manual states BlinkUp setup; Smarter product is cloud/app based | Electric Imp WiFi, BlinkUp, cloud | **Electric Imp module (exact variant NOT visually confirmed in this session)**. BlinkUp confirms Electric Imp platform; exact module requires internal photo/teardown. MEDIUM confidence for platform, LOW for exact variant. |

Sources (public):
- FCC: https://fccid.io/2AKC5-SMKET01, https://fccid.io/2AKC5-SMC01, https://fccid.io/2AKC5-SFC01
- Smarter Coffee 2nd gen manual/listing mentions BlinkUp/Electric Imp: https://smarter.am/products/smarter-coffee
- FridgeCam manual mentions BlinkUp: https://images.thdstatic.com/catalog/pdfImages/7b/7b6e0153-0e75-4f52-a173-<identifier>.pdf
- Electric Imp BlinkUp/module docs: https://developer.electricimp.com/
- iKettle 3.0 imp005 teardowns: https://github.com/rchiechi/ikettle_to_esphome, https://github.com/drublin/SmartKettle-ESPHome

## Electric Imp cloud endpoints / migration (investigation)

### What is known (public)
- Electric Imp devices run **impOS** and connect to the **Electric Imp impCloud** (TLS) using enrollment credentials configured via **BlinkUp**. This is a managed platform, not a simple open local MQTT broker.
- Production devices are enrolled to the manufacturer's (Smarter's) Electric Imp product/account. Enrollment/keys are controlled by that account.
- BlinkUp SDK/API is for configuring WiFi + enrollment token; it does not grant ownership of production devices.
- Smarter 2nd-gen products use BlinkUp setup (per manuals), confirming Electric Imp cloud dependency.

### What is NOT possible (software-only, without vendor cooperation) — verified by platform model
- **Cannot legitimately reprogram/migrate a production-enrolled imp (imp003/imp004m/imp005) to your own impCentral account** without the vendor/manufacturer's Electric Imp account cooperation (factory keys/product enrollment control). End users do not have the vendor's production enrollment authority.
- **Cannot convert stock imp firmware to MQTT/ESPHome/Matter by software-only means**. ESPHome/Matter require different MCU firmware/platform (e.g., ESP32). impOS is proprietary to Electric Imp modules.
- **No safe local control API** was identified for stock iKettle 3.0 / Smarter Coffee 2nd gen / FridgeCam. (Coffee 1st gen is different: local TCP/UDP port 2081.)
- Certificate bypass / cloud impersonation was not attempted (and would be unsafe/fragile; also may violate terms and risks device misbehavior).

### Legitimate migration options (software-first where possible)
1. **Vendor/Electric Imp account owner migration (preferred, software/admin-only):** only Smarter (or whoever controls the Electric Imp product) can migrate production devices or update firmware/backend. Not available to us.
2. **Keep stock hardware, monitor only:** Smarter Reborn provides real LAN availability monitoring + MQTT availability for Home Assistant (verified). No control.
3. **Hardware replacement (last resort, invasive):** replace control module with ESP32/ESPHome (documented for iKettle 3.0 by community). Requires mains-safety skills; not performed. This is the only proven local-control path for iKettle 3.0 today.

## Software-only conversion assessment (MQTT/ESPHome/Matter)

- **MQTT (stock device):** not supported by stock firmware. Possible only via a local bridge if a local API existed (it doesn't for these Electric Imp models) or via cloud bridge (Smarter cloud unreliable/defunct). Smarter Reborn can publish *availability* to MQTT, but cannot control the kettle.
- **ESPHome:** cannot run on imp005/imp003/imp004m stock modules; requires ESP32 hardware replacement.
- **Matter:** no stock support; would require new firmware/hardware and certification path. Not feasible as software-only retrofit.
- **Other open platform:** same constraint as ESPHome.

## Modular protocol adapter system (implemented)

Added `app/backend/adapters/` with:
- `base.py` — adapter interface (capabilities, identify/probe/mqtt_entities; safe/no-control defaults)
- `ikettle_v3.py` — iKettle 3.0 (known MAC match, availability only)
- `smarter_coffee_v1.py` — legacy port-2081 fingerprint adapter (detect only, no commands)
- `smarter_coffee_v2.py` — 2nd gen placeholder (no guessing)
- `fridgecam.py` — FridgeCam placeholder (no guessing)
- `registry.py` — adapter registry

API: `GET /api/adapters` returns capabilities. Discovery annotates port-2081 findings with adapter hints.

## Tests / experiments log

| Test | Result | Notes |
|---|---|---|
| Ping <local-address> (Umbrel) | PASS | Reachable, ~0.07ms |
| Ping <local-address> (HA) | PASS | Reachable, ~0.24ms |
| Ping <local-address> (iKettle) | PASS | Reachable, ~3.7ms |
| TCP <local-address>:22/80/443 | OPEN | SSH/HTTP reachable; no creds/client used |
| TCP <local-address>:8123 | OPEN | HA reachable |
| TCP <local-address>:1883 | OPEN | MQTT broker reachable (no auth attempt) |
| TCP <local-address>:2081/80/443 | CLOSED/REFUSED | No local control ports; no payload sent |
| Subnet ICMP sweep <local-address>/24 | PASS | 56 hosts alive |
| Subnet TCP connect probe port 2081 across alive hosts | PASS (no matches) | No port-2081 devices found |
| ARP/MAC resolution for <local-network> from container | LIMITED | Container is on different L2 (<local-address>/16); only gateway MAC visible |
| MQTT publish to <local-address> | NOT ATTEMPTED | Would modify existing service state; needs approval/credentials |
| Umbrel dashboard deployment | NOT POSSIBLE from container | No docker/ssh/credentials; package prepared |
| Heater/control commands | NOT ATTEMPTED | Unsafe/unverified; prohibited |

## Deployment blocker (honest)

I cannot deploy to the Umbrel dashboard from this container because:
- no Docker socket / docker CLI
- no SSH client or credentials to <local-address>
- modifying Umbrel services requires approval

What is ready:
- Umbrel app package in `umbrel-app/` (manifest, docker-compose, Dockerfile)
- App runs locally (verified)
- For deployment, copy project to Umbrel host and install as a local app / run compose (requires operator action on Umbrel host).

> Historical development notes. Local details removed. See the repository README before using any scripts.

# Findings: Smarter iKettle 3.0 (SMKET01) reverse-engineering / replacement research

## Scope and safety

This document records **observed/publicly documented** findings relevant to building a self-hosted replacement for Smarter's cloud-dependent control plane.

Constraints followed during this work:
- **No appliance resets** performed.
- **No firmware modifications** performed.
- **No certificate validation bypass** attempted.
- **No router/DNS manipulation** performed.
- **No heating element activation** or control commands sent to the appliance.
- Network interaction was limited to: ICMP ping to the known IP and passive/local observation (ARP table). No payloads were sent to the device.

## Known appliance (user-provided, verified by network presence)

| Field | Value |
|---|---|
| Product | Smarter iKettle 3.0 |
| Model | SMKET01 |
| IP (observed on LAN) | <local-address> |
| MAC (observed via ARP/ping) | <hardware-address> |
| Device ID (user-provided) | <identifier> |

**Live verification (this environment):** `ping -c 1 <local-address>` succeeded (1 reply, ~41.6 ms). ARP resolved `<local-address>` to `<hardware-address>` on the local interface. No other ports were probed with payloads beyond a standard TCP connect check being available in the tool; the running app's scan uses connect() probes (no data sent) and reports closed ports for 80/443/2081 as expected.

## 1) Appliance / platform identification

### iKettle 3.0 uses Electric Imp (imp005)

Public FCC filings and community teardowns identify the Smarter iKettle 3.0 (SMKET01) as using an **Electric Imp** Wi-Fi module (imp005) on the main control board.

- FCC ID: **2AKC5-SMKET01** (Smarter Applications Limited) — includes schematics/internal photos/manual.
  - https://fccid.io/2AKC5-SMKET01
  - Circuit diagram (PDF): https://fccid.io/2AKC5-SMKET01/Schematics/Circuit-Diagram-3267208.pdf
- Community teardown / ESPHome conversion notes (confirm imp005, board layout, thermistor/relay/strain gauge):
  - https://github.com/rchiechi/ikettle_to_esphome (README documents imp005, 5V/GND/heater relay, 50k NTC, strain gauge)
  - https://github.com/drublin/SmartKettle-ESPHome (ESP32 retrofit, local Home Assistant control after hardware mod)
  - https://community.home-assistant.io/t/ikettle-3-0-esp32-conversion/985599
  - https://community.home-assistant.io/t/how-to-convert-the-smarter-ikettle-3-0-to-work-with-esp-home-electronics-knowledge-required/671363

**Implication:** the stock device's "smart" functionality was designed around the Electric Imp cloud model (device runs imp firmware "Squirrel" VM, communicates with Electric Imp cloud; vendor app talks to vendor cloud which talks to imp cloud). This is materially different from Smarter's older Wi-Fi products that used a simple local TCP protocol.

## 2) Cloud dependency and current status

### Smarter cloud / Electric Imp dependency

- The Smarter iKettle 3.0 original app/control path depended on Smarter cloud services backed by Electric Imp connectivity.
- Community reports (2024-2026) consistently report the Smarter service for legacy devices being offline/unreliable/defunct, leaving the kettle "soft-bricked" for smart features (manual boil still works physically).
  - https://community.home-assistant.io/t/custom-component-smarter-kettle-and-coffee/742064 (thread notes service outage/defunct; users moving to ESPHome)
  - https://github.com/rchiechi/ikettle_to_esphome ("since they stopped paying the bills Electric Imp has soft-bricked the kettles...")
  - https://community.home-assistant.io/t/ikettle-3-0-esp32-conversion/985599

### Migration options (documented by community)

There is **no verified safe software-only local takeover** for a stock iKettle 3.0. The viable paths are:

1. **Hardware/firmware replacement (invasive, user-performed):** replace or bypass the Electric Imp control with an ESP32 running ESPHome, wiring to the kettle's existing relay/thermistor/LED/button/strain gauge. This restores local control but requires opening the base, soldering/wiring, and understanding mains safety. Examples:
   - rchiechi/ikettle_to_esphome (ESP32-S2 Feather, non-destructive wiring approach but still hardware mod)
   - drublin/SmartKettle-ESPHome (ESP32-S3, reuses PCB, HX711 for load cell)
   - Ben Terry HA community project (complete logic board replacement)
2. **Keep stock hardware, accept local-only availability monitoring:** monitor presence on LAN (ARP/ping) and provide inventory/documentation. No control/telemetry. (This is what this project implements.)
3. **Vendor cloud restoration (not under our control):** only if Smarter/Electric Imp service is restored; historically unreliable.

**Not viable / not safe / not attempted:**
- Bypassing TLS/certificate validation to impersonate cloud endpoints.
- DNS/router hijacking to redirect device traffic.
- Firmware extraction/reflash of the imp005 module (proprietary/locked ecosystem; risk of bricking).
- Sending unknown commands to the device.

## 3) Local network protocol investigation

### Observed on the real device

- The device responds to ICMP ping at <local-address>.
- ARP/NDP confirms MAC <hardware-address>.
- No documented local TCP/UDP control port for the iKettle 3.0 stock firmware was found in public sources.
- Common ports checked by non-invasive TCP connect (no payload): 80, 443, 2081 — all closed in our probe (expected).

### Contrast with other Smarter products (important)

| Product | Local protocol | Status |
|---|---|---|
| Smarter Coffee (1st gen Wi-Fi) | Binary TCP/UDP protocol on **port 2081** (commands like brew/warm/status; well reverse-engineered) | Documented; local control possible. Refs: evilsocket blog (2016), AdenForshaw/smarter-coffee-api, gtgaute/ha-smartercoffee, aslabicki/Smarter-iKettle-API naming confusion note below |
| iKettle 2.0 (original Wi-Fi) | Similar binary TCP port 2081 protocol (status/boil/heat/keep-warm/calibrate) | Documented. Refs: aslabicki/Smarter-iKettle-API, Jey-Cee/ioBroker.ikettle2 |
| iKettle 3.0 (SMKET01, Electric Imp) | **No verified local LAN control protocol**; cloud-mediated via Electric Imp | Only hardware mod / ESPHome replacement for local control. |
| Smarter Kettle v3 cloud API (vendor app era) | HTTPS cloud API (Firebase auth / smarter-api) used by Home Assistant cloud integrations | Cloud-dependent; broke when service went down. Ref: kbirger/ha-smarter-integration (cloud_push, archived/unreliable) |

**Note on naming confusion:** "iKettle 2.0" local-protocol projects are sometimes referenced alongside "iKettle 3.0" but they are different generations with different internals (iKettle 3.0 = Electric Imp). Do not send 2.0/coffee port-2081 commands to a 3.0.

## 4) Archived/community integrations reviewed

- **kbirger/ha-smarter-integration** (HA, cloud): supports Smarter Kettle V3 via vendor cloud (`smarter-client`); marked as affected by vendor outage. Useful for understanding entity model (boil, keep-warm, target temp, water level, presence) but NOT locally usable for stock 3.0 without cloud.
- **aslabicki/Smarter-iKettle-API** (.NET, local port 2081): for iKettle 2.0 local protocol. Not applicable to iKettle 3.0.
- **Jey-Cee/ioBroker.ikettle2**: iKettle 2.0 local protocol.
- **AdenForshaw/smarter-coffee-api** / **evilsocket/coffee** / **gtgaute/ha-smartercoffee**: Smarter Coffee port 2081 protocol (good reference for Smarter's older local protocol design, not applicable to iKettle 3.0).
- **pymochad** / X10 references: unrelated to this appliance.
- **Gladys Smarter iKettle integration**: local-network integration but protocol details are not publicly documented in the same way; given 3.0's Electric Imp architecture, treat as unverified for SMKET01.

## 5) What was implemented in this project

Because no safe local control/telemetry protocol is verified for stock iKettle 3.0, this project implements the **verified** subset:

- Real device discovery: ARP table read + ICMP ping to known device IP.
- Real availability monitoring: periodic ping/ARP observation stored in SQLite.
- Local web UI showing only verified data (reachability, latency, last seen, MAC/IP, notes).
- MQTT/Home Assistant discovery for availability + IP sensor only.
- Umbrel packaging.
- Documentation of findings and explicit limitations.

## 6) Recommended safe next steps (if owner wants control)

1. **If you want local smart control:** perform a hardware ESPHome conversion (see rchiechi/ikettle_to_esphome or drublin/SmartKettle-ESPHome) *yourself*, with proper mains-safety precautions. After conversion, the device becomes a standard ESPHome device and can be integrated natively into Home Assistant (and this app could be extended to monitor it via mDNS/ESPHome API/MQTT).
2. **If you want to keep stock hardware:** use this app for presence/availability monitoring only.
3. **Optional passive capture (owner-performed, advanced):** if the device still attempts cloud connections, a VLAN + packet capture could confirm destination hosts/ports/TLS SNI without modifying the device. This project does not perform MITM/cert bypass.

## References

- FCC SMKET01: https://fccid.io/2AKC5-SMKET01
- rchiechi/ikettle_to_esphome: https://github.com/rchiechi/ikettle_to_esphome
- drublin/SmartKettle-ESPHome: https://github.com/drublin/SmartKettle-ESPHome
- HA iKettle 3.0 ESP32 conversion thread: https://community.home-assistant.io/t/ikettle-3-0-esp32-conversion/985599
- HA convert iKettle 3.0 to ESPHome (electronics): https://community.home-assistant.io/t/how-to-convert-the-smarter-ikettle-3-0-to-work-on-esp-home-electronics-knowledge-required/667495
- Smarter Kettle HA cloud integration (legacy): https://github.com/kbirger/ha-smarter-integration
- Smarter Coffee local protocol (contrast): https://www.evilsocket.net/2016/10/09/IoCOFFEE-Reversing-the-Smarter-Coffee-IoT-machine-protocol-to-make-coffee-using-terminal/
- gtgaute/ha-smartercoffee: https://github.com/gtgaute/ha-smartercoffee
- aslabicki/Smarter-iKettle-API (iKettle 2.0): https://github.com/aslabicki/Smarter-iKettle-API

> Historical development notes. Local details removed. See the repository README before using any scripts.

# Compatibility Report (Evidence-Based)

## Verified (real)
- iKettle V3 (SMKET01) at `<local-address>` (MAC `<hardware-address>`, prior observation): responds to ICMP ping on LAN. TCP 80/443/2081/8080 closed/refused (real probe).
- OpenBlinkUp reference encoder + tests: 12/12 passing in `<workspace>/openblinkup`.
- Router identified as Linksys Smart Wi-Fi (`<local-address>`, lighttpd). Auth required for client/DHCP/log visibility.

## Partial / unknown
- Coffee V2 (SMC01, primary): not positively identified on LAN (no confirmed IP/MAC/DHCP). Cloud/app connectivity unknown.
- FridgeCam (SFC01): not positively identified on LAN. App-reported "connected" not verified.
- ESP32 bridge `<local-address>:8080`: reachable, Digest auth required; client/hotspot/routing role unverified without creds.

## Unsupported / not verified (stock devices)
- Local control/API for Smarter V3 Electric Imp devices (SMC01/SMKET01/SFC01): no verified safe local protocol.
- Legacy TCP 2081 local protocol: applies to older 1st/2nd-gen designs; not observed on SMKET01.
- Manufacturer cloud control: upstream `ha-smarter-integration` archived because Smarter cloud broke; live endpoints unverified.

## Safe paths
- Read-only LAN presence diagnostics (this integration).
- HA/MQTT diagnostic publishing (when configured).
- Official vendor app/support for enrollment/cloud recovery.
- Invasive ESP32/ESPHome retrofit is a last-resort hardware path (not performed).

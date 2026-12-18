> Historical development notes. Local details removed. See the repository README before using any scripts.

# Limitations & Safety

## Safety constraints (enforced by design)

This project intentionally does **not**:

- activate heating elements / start boiling
- send any control command to the kettle
- reset the appliance
- modify firmware
- bypass TLS/certificate validation
- intercept/mitM cloud traffic
- change router, DNS, DHCP, or firewall settings

## Functional limitations

### Stock iKettle 3.0 (SMKET01, Electric Imp)

For the stock appliance, this project can only provide:

- network presence/availability (ping/ARP-observed)
- last-seen timestamp and latency
- inventory/metadata storage
- MQTT/Home Assistant *availability* entities

It cannot provide (unverified / not safely possible without hardware mod):

- current water temperature
- water level
- boil/start/stop control
- keep-warm control
- formula mode control
- cloudless local control of the original firmware

Reason: the iKettle 3.0 uses an Electric Imp imp005 cloud-connected module. Public research shows no verified safe local LAN control API for the stock firmware. Working local control solutions require invasive hardware/firmware replacement (ESP32/ESPHome).

## Data honesty

- The UI labels data as "verified" network observations.
- No fake sensor values are generated.
- "Unknown" is shown when a value is not known.

## Network behavior

The monitor performs:
- `ping -c 1 -W 1 <ip>` (ICMP)
- reads system ARP/neigh table (`ip neigh` / `arp -a`)
- optional TCP connect() probes to a few ports to confirm no local service is exposed (no payload sent)

This is low-impact but still network activity; adjust poll interval via `SMARTER_POLL_SECONDS`.

## Security notes

- The web UI has no authentication (intended for trusted LAN / Umbrel app proxy). Do not expose publicly without a reverse proxy auth layer.
- MQTT credentials (if set) are stored in the local SQLite DB unless provided via environment variables.
- No secrets are logged intentionally, but you should still treat the host as trusted.

## Umbrel packaging limitations

- The provided Umbrel package is a minimal app definition. Depending on your Umbrel version/app-store conventions, you may need to adjust the manifest fields or icons.
- The container needs LAN access to reach the kettle IP; host networking is the simplest option and is used in the compose file.

## BlinkUp / Add Appliance limitations
- The BlinkUp Manager is **guided/diagnostic only**.
- No Electric Imp enrollment token generation.
- No Smarter/Electric Imp cloud enrollment bypass.
- No optical BlinkUp transmission is performed by the server; browser mode does not implement official vendor enrollment payload transmission.
- Wi-Fi provisioning alone does not make Smarter production devices locally controllable or independent of vendor cloud enrollment.
- Wi-Fi passwords are not stored in logs/DB; SSIDs are redacted in event logs.
- Post-pairing IP/MAC detection depends on same-LAN visibility and ARP.

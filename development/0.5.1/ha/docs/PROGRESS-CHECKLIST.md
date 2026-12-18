> Historical development notes. Local details removed. See the repository README before using any scripts.

# Progress Checklist

## Completed
- [x] Backups created before development.
- [x] Separate research directory created and public repos cloned/inspected.
- [x] PyPI `smarter-client==0.2.4` confirmed available; sdist + wheel downloaded locally (no global install) and source inspected.
- [x] Licenses reviewed; attribution documented.
- [x] New independent integration project created (`smarter-reborn-integration`).
- [x] HA custom component scaffold created (`custom_components/smarter_reborn`).
- [x] Read-only local network adapter (ping/TCP/ARP evidence) implemented.
- [x] Cloud/Firebase adapters stubbed as unknown/unverified (no fake endpoints, no control).
- [x] OpenBlinkUp status adapter integrated.
- [x] Config flow + diagnostics redaction implemented.
- [x] No heating/brewing/grind control commands exposed.
- [x] Automated tests added and passed (py_compile + 5 unit tests).
- [x] Install/rollback/compatibility/cloud dependency/blocker docs created.

## Verified findings (evidence)
- [x] `smarter-client==0.2.4` is Firebase/RTDB (`smarter-live`) based, supports Smarter Kettle V3 (`SMKET01`) only; no Coffee V2/FridgeCam wrapper found.
- [x] iKettle <local-address> reachable on LAN (ICMP), ports 80/443/2081/8080 closed.
- [x] Coffee SMC01 and FridgeCam SFC01 not positively identified on LAN from this container.

## Blocked (needs credentials / environment access)
- [ ] Router <local-address> authenticated read-only diagnostics (DHCP/Wi-Fi clients/DNS/firewall/association) - credentials not provided.
- [ ] ESP32 bridge <local-address>:8080 authenticated read-only diagnostics (hotspot clients/NAT/internet) - credentials not provided.
- [ ] Positive identification of Coffee SMC01 and FridgeCam SFC01 on LAN.
- [ ] Verified Smarter cloud/Firebase device-state API for V3 appliances (needs authorized account + explicit approval for read-only login test).
- [ ] Home Assistant live install/restart validation (requires approval).

## Not started (safety/verification gated)
- [ ] Any control commands (boil/brew/grind) - intentionally disabled until verified safe.
- [ ] FridgeCam image retrieval - only after legitimate verified endpoint/auth.
- [ ] Live deployment to Umbrel/Home Assistant.

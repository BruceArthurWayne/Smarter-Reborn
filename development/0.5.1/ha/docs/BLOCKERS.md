> Historical development notes. Local details removed. See the repository README before using any scripts.

# Remaining Technical Blockers

1. Coffee machine (SMC01) not positively identified on LAN (no IP/MAC/DHCP/hostname evidence from this container).
2. FridgeCam (SFC01) not positively identified on LAN.
3. Router admin read-only access not executed (no credentials provided in this session) - needed for DHCP/Wi-Fi clients/association/DNS/firewall evidence.
4. ESP32 bridge (<local-address>:8080) Digest auth credentials not provided - needed to confirm hotspot clients/routing/NAT/internet access.
5. No verified live Smarter V3 cloud/Firebase endpoint+auth flow for real device state/control.
6. No Smarter account credentials provided; cannot test legitimate account/device listing.
7. No packet capture/router logs; cannot prove device-to-cloud traffic or auth failures.
8. HA deployment/restart not authorized/executed.

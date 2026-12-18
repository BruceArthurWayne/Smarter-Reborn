# Validation record · 0.5.1

## Live host evidence reported by the owner

| Check | Result |
|---|---|
| Running container | v0.4.1 image, healthy, zero restarts |
| Docker port display | 18080/tcp; the earlier environment value was 8080. Active socket still to be read. |
| Dashboard | 302, consistent with authentication; signed-in dashboard unverified |
| Home Assistant | HTTP 200 on host, network availability confirmed; component installation unverified |
| Old v03 test | Exited normally with status 0; unchanged |

## Independent checks

The known kettle address responded to ICMP, but the current hardware identity was not visible. Bridge Digest authentication and HA API authentication were respected. A passive eight-second mDNS/SSDP observation and the visible neighbour table did not identify Coffee or FridgeCam. The official Electric Imp summary reported operational production servers. See CLOUD-STATUS.md for transport-specific results.

## Isolated development results

- Twelve application tests passed. These include a real local HTTP server, SQLite backup and integrity, observation conflicts, unavailable probes, stale status, simulation isolation, safety checks, MQTT mocks, browser navigation and error recovery.
- Chromium 159 and axe-core 4.10.3: all 13 kitchen sections at light desktop, dark tablet and high-contrast 360 px with 200% text. Advanced navigation and 14 views checked in the narrow layout. Selected WCAG A/AA tag scans reported no violations. Keyboard skip link, synthetic image save/reload/removal, deployment mismatch response, missing device address and cloud-status rendering checked. A manual screen-reader audit and WCAG certification remain outstanding.
- Seven deployment tests passed with mocked Docker calls, including archive corruption, interrupted file replacement, stopped server recovery, commit protection, routing rejection and wrong confirmation. Isolated image smoke code passed locally. Docker was not available in this workspace.
- The new host-inspection test used a disposable SQLite DB and an actual HTTP listener on 8080. It validated `/proc` socket detection, returned health identity, seven served/disk file pairs and source hash. The Docker execution boundary was simulated. The first run found a Python name collision; the corrected test passed.
- Nine standalone HA tests passed. Three config fields validated with real Probatio 0.13.0. The target package preserves existing HA unique IDs. No claim of live HA installation or HACS publication.
- Real Mosquitto 2.1.4, bound only to loopback, with disposable synthetic data: retained discovery read by a new subscriber, online and offline transitions, per-device unavailable state and `None` reset observed by a separate client. No control topic or raw identifier in discovery. HA 2026.12.2 source cross-check performed. No live broker access, authenticated broker test, HA entity registration or expiry timing test.
- Both installation templates agree on 8080 and have no published backend port. The tested deployment script still requires confirmation of routing, matching configuration and the original database identity on Umbrel.

No physical function, account migration, optical transmission or live replacement was tested. No server or browser test establishes successful device communication.

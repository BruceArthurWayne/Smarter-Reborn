# Smarter Reborn progress

## 18 December 2026 — later device recovery update

The owner reports upgrading the private Umbrel installation to 0.5.1. Before deployment, two R6 isolated runs passed: non-root startup, restricted Docker runtime, 16 imports, 23 source/assets, seven served assets, HTTP health and disposable SQLite initialization. These tests did not establish production database migration or hardware connectivity. The public store package is unchanged.

| Appliance | Owner-reported observation | Verified live control |
| --- | --- | --- |
| iKettle 3.0 | Listed in original Smarter app, no functionality | No |
| Smarter Coffee 2nd Generation | Cannot enrol in original app | No |
| FridgeCam | Listed in original app, no functionality | No |

Experimental BlinkUp in Smarter Reborn has not successfully provisioned these devices. Current IP addresses, hardware identities, cloud association and fresh telemetry remain unverified.

### Device recovery research priorities

1. Compare read-only DHCP/ARP observations with trusted appliance records; distinguish reachability from identity.
2. Review documented Electric Imp production provisioning and account association. Do not attempt developer enrolment or bypass ownership protections.
3. Check authorised cloud reads, DNS and TLS separately; endpoint availability alone does not establish appliance service availability.
4. Audit BlinkUp compatibility offline against documented protocols; do not transmit experimental provisioning signals to stock devices.
5. Research generation-specific local protocols and historical community integrations. Do not assume older appliance protocols apply to newer hardware.
6. Improve the recovery dashboard to show evidence, last-seen time, unknown/stale status and redacted diagnostics. Keep simulated data distinct from live observations.
7. Enable read-only Home Assistant integration only after genuine device telemetry is verified.

Community contributions are welcome, particularly public documentation and synthetic protocol fixtures. Do not publish private network details, identifiers, credentials or camera data. No resets, firmware changes, heating or brewing during investigation.

## 18 December 2026

The **0.5.1 development preview** is in [development/0.5.1](development/0.5.1/README.md). The root Umbrel store entry remains the 0.2.1 simulator. The export contains 148 files. Its SHA-256 is `051fdf8ff04d0fd2c4befcfe6c261d5018f799b5bdb2fcb82bab60d582e77870` before repository documentation edits.

OpenCode reported 12 application and browser tests, 7 deployment tests, 9 Home Assistant checks and 15 BlinkUp tests passing in staging. These results do not establish live integration. The observations below describe the earlier Umbrel installation. Publishing this preview does not update that installation.

### What the checks showed

| Check | Evidence | Still to verify |
| --- | --- | --- |
| Umbrel container | Docker reported a healthy container with zero restarts and image tag `v0.4.1`. | Compare the running files and image digest with the intended build. Inclusion of v0.5.0 changes is unknown. |
| Gateway | The dashboard returned HTTP 302. Unauthenticated requests for the dashboard, health API and JavaScript led to sign-in. | Verify the dashboard, API response and asset version after sign-in. |
| Backend | Earlier configuration specified port 8080. A later Docker listing showed 18080/tcp. | Check the actual listening socket and proxy destination before changing either port. |
| Home Assistant | The web interface returned HTTP 200. Protected access required authentication. | Confirm the integration is installed and loaded, then verify MQTT discovery with an isolated broker. |
| Cloud services | The investigation reported operational Electric Imp production servers and successful TLS handshakes with the historical Firebase and Google identity hosts. | Verify authorised account access, device association and fresh appliance data separately. |

### Appliance identification

The previously configured iKettle 3.0 address answered a ping. Its current hardware identity needs a fresh comparison with a trusted record. Smarter Coffee 2nd Generation and FridgeCam remain unidentified. No live appliance control or camera retrieval was verified.

The development investigation reported that an arbitrary responding host with a MAC address could be labelled as a possible appliance. The new comparison logic still needs live verification. A read-only comparison should satisfy these tests.

- A ping and an unfamiliar MAC address leave the host unidentified.
- A known IP with a different MAC is flagged for review. It must not inherit the previous appliance identity.
- A missing MAC leaves the identity unresolved. A trusted match records the evidence separately from current reachability.
- Public reports and logs omit raw identifiers, private addresses, credentials and camera images.

### Next checks before deployment

1. Compare the running build against the development checkout and verify the authenticated gateway route.
2. Check that expired or missing cloud data appears as stale or unavailable. Test any client changes offline before attempting authorised reads.
3. Confirm Home Assistant can distinguish simulated entities from live observations. Test discovery, restart behaviour and availability without enabling appliance commands.
4. Test keyboard navigation, focus visibility, colour contrast and mobile layout.
5. Verify a consistent database backup and rollback procedure against an isolated copy before upgrading. Preserve the existing data mount and authentication.

### Research references

- [Historical Smarter Python client](https://github.com/kbirger/smarter-kettle-client) documents an earlier cloud integration. A status refresh error was reproduced with mocked data. Its relevance to the live outage remains unknown.
- [Archived Home Assistant integration](https://github.com/kbirger/ha-smarter-integration) and [community outage reports](https://github.com/kbirger/ha-smarter-integration/issues/91) provide historical context.
- [Electric Imp activation rules](https://developer.electricimp.com/manufacturing/enrollment) explain why developer BlinkUp can clear network credentials on production devices. Avoid developer enrolment attempts on stock appliances.

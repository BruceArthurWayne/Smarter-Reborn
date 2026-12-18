# Changelog

## 0.5.1 — 2026-12-18 · Private evidence build

- Record host health and HA network confirmation separately from backend identity and appliance recovery.
- Verify the process listener, returned JavaScript, API version and source tree before switching. Keep the existing authenticated 8080 route when confirmed.
- Add passive announcement listening, local lease/HA/history comparison and mismatch, stale data and unavailable probe handling. Never use latency as an identity.
- Separate provider incident reporting from public TLS, authentication and device evidence.
- Package HA direct presence sensors with existing unique IDs, options, diagnostic counts and current schema support. MQTT now uses per-device availability and the HA null-state payload.
- Extend theme, text scaling, skip navigation, focus and reduced motion to advanced pages. Correct misleading diagnostic labels.
- No live deployment, unauthorised cloud access, appliance operation or optical transmission.

## 0.5.0 — 2026-12-18 · Private candidate

- Accessible kitchen dashboard, isolated appliance examples and explicit browser-only still import.
- Redacted diagnostics, no embedded household targets, protected monitoring setup and guidance-only BlinkUp.
- Align new internal port defaults, correct health checks, require an explicit update action and add online SQLite backup.
- Revise HA configuration and presence handling. MQTT discovery now uses pseudonymous identifiers, omits IP entities and requires trusted TLS for credentials. Review migration before deployment.
- No live device or registration support added. See RECOVERY.md.

## 2026-12-18 — investigation and guarded recovery

- Added evidence-led investigation, compatibility, cloud, BlinkUp, repair, and test documentation.
- Added discovery confidence classifications: `CONFIRMED`, `PROBABLE`, `POSSIBLE`, `UNIDENTIFIED`, `OFFLINE`.
- Preserved the exact-MAC-only rule for appliance identification.
- Documented the live deployment limitation: gateway reachable, backend private, host Docker/SSH evidence still required.
- Documented public repository research and hardware-conversion alternatives.
- No live application replacement, appliance control, provisioning transmission, reset, firmware write, or router change was performed.

## Prior 0.4.1 source repairs

- Repaired dashboard loading and navigation.
- Added read-only diagnostics, persistence protection, API retries, cloud checks, MQTT availability, and guarded Umbrel update/rollback logic.

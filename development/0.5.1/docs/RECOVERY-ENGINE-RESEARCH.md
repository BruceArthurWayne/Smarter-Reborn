> Historical development notes. Local details removed. See the repository README before using any scripts.

# Electric Imp Recovery Engine Research (Experimental)

Date: 2026-12-16  
Scope: Read-only diagnostics/research only. No appliance resets, no credential overwrite, no auth bypass, no firmware modification, no heating-element activation.

## 1) Smarter original Firebase infrastructure (evidence)

**Verified public evidence (from open-source integrations):**
- `kbirger/smarter-client` (used by `ha-smarter-integration`) targets Smarter's legacy Firebase project `smarter-live`:
  - API key present in source: `AIzaSyBzQ...` (publicly embedded in client code historically)
  - Auth: `https://www.googleapis.com/identitytoolkit/v3/relyingparty/verifyPassword?key=...` (Firebase Identity Toolkit)
  - DB: `https://smarter-live.firebaseio.com`
  - Network ID: `https://us-central1-smarter-live.cloudfunctions.net/get_network`
  - Command path: `POST {network}/api/commands/send` (used by integration)
- `puddly/python-smarter-kettle-client` similarly used Smarter Firebase (`smarter-live`) and device command endpoint `/commands` (cloud-mediated, not local kettle protocol).

**Observed in this environment (passive probes, 2026-12-16):**
- `https://smarter.am/` reachable (200, Cloudflare).
- `https://smarter-live.appspot.com/` reachable but returns 404 on root.
- `https://smarter-live.appspot.com/signin?...` reachable (200 HTML) — legacy sign-in page responds.
- `https://api.smarter.am/` DNS does not resolve (from this environment).

**Interpretation (honest):**
- Legacy Firebase/app-engine surfaces still respond in some form, but this is **not proof** of live device control, live telemetry, or working command delivery for a specific kettle.
- The real Smarter cloud/device control contract is vendor-controlled and may have changed; this project does not guess undocumented endpoints/keys.

## 2) Documented cloud endpoint availability (tested passively)

Test method: DNS lookup + HTTPS GET (no credentials, no auth bypass). Results recorded by app endpoint `/api/recovery/endpoints`.

- Reachable/responding: `smarter.am`, `smarter-live.appspot.com` (404 root), legacy signin page (200), Electric Imp status/docs pages.
- Not resolving: `api.smarter.am` (tested host; unconfirmed legacy host).

**Important distinction:** endpoint reachability != live appliance control/telemetry.

## 3) Authorised account authentication (investigation boundary)

- Legacy clients show Firebase email/password auth was used historically.
- This experimental engine **does not accept, store, transmit, or test user credentials** and **does not guess API keys/endpoints**.
- Safe authorised test path (user-controlled, outside this app): official Smarter 3.0 app login, or a user-run local script with their own credentials against verified endpoints. No credentials should be shared with this project.

## 4) Historical/cached readings vs live appliance telemetry

**Classification used by the app:**
- `live_local_telemetry`: direct local device telemetry observed (NOT available for stock iKettle 3.0).
- `cloud_response_unverified_or_historical`: cloud responds but cannot be corroborated as live device telemetry.
- `no_live_telemetry`: no verified live local or cloud telemetry path.

**Stock iKettle 3.0 status (verified in this project):**
- LAN presence is real/measurable (ICMP/ARP/TCP connect probes).
- No verified local telemetry/control API (80/443/2081 closed in tests).
- Therefore genuine temperature/heating-status telemetry is **not currently retrievable** locally from stock firmware.

## 5) Electric Imp connection diagnostic module

Implemented (read-only, non-invasive): `/api/recovery/imp` and Recovery page.
- Checks: ping, ARP cache entry, TCP connect probes (80/443/2081/31314) with no payloads.
- Interprets results cautiously: LAN reachability != impCloud enrollment health.
- Cannot prove cloud-side imp enrollment without vendor diagnostics.

## 6) Manufacturer-authorised device recovery / migration

Evidence-based options:
- **Recommended (if reprovisioning needed):** official Smarter/Electric Imp BlinkUp flow via vendor app on 2.4GHz Wi-Fi (manufacturer-authorised).
- **Production migration/ownership/enrollment changes:** require Smarter/Electric Imp vendor cooperation (impCloud is manufacturer-controlled).
- **This project:** no reset, no enrollment overwrite, no auth/cert bypass, no firmware changes.
- **Fallback (invasive, not performed):** ESP32/ESPhome hardware conversion (mains-voltage risk) is the only proven local-control path seen in community projects.

## 7) Official Electric Imp optical tuning utilities (research)

**What is publicly evidenced:**
- Electric Imp BlinkUp is optical (screen/LED brightness modulation). Public docs describe 2-level 60Hz and tri-level embedded-clock modes.
- Electric Imp provides official BlinkUp SDKs/apps and troubleshooting guidance (including BlinkUp troubleshooting docs).

**Not verified as available/usable here:**
- A standalone public "optical tuning utility" binary for end-users was not confirmed in this environment.
- SDKs are customer-gated and require API keys; mobile apps (Electric Imp app / manufacturer app) are the practical official tuning/provisioning tools.

**Safe recommendation:** use official Electric Imp/Smarter app on a supported phone screen brightness setting; follow official BlinkUp troubleshooting. No custom optical transmission to production devices.

## 8) Passive optical signal analysis tool (synthetic test data)

Implemented in lab (experimental): `/api/blinkup/lab/analyze` + UI "Analyze pattern (passive)".
- Input: synthetic frame sequence only (or generated synthetic pattern).
- Output: frame counts, transitions, duration stats.
- Rejects secrets (password/token/api keys).
- No camera capture, no real device signaling, no official BlinkUp decode claim.

## 9) Genuine temperature and heating-status retrieval

**Current result: NOT VERIFIED / NOT AVAILABLE (stock iKettle 3.0).**
- No local API for temperature/heating state found.
- No safe, verified cloud telemetry path integrated (and no credentials handled).
- App explicitly reports this as unavailable rather than simulating values.

## 10) Cloud recovery diagnostic page

Implemented as "Recovery (Experimental)" view in `smarter-reborn-recovery-lab`:
- Runs recovery report (endpoint probes + local imp diagnostics + classification + recovery options).
- Probes public endpoints passively.
- Runs local imp diagnostics.
- Shows safe auth probe boundary (no credential collection).

## Safety / constraints honored
- No resets performed
- No credentials overwritten or collected
- No authentication bypass
- No firmware modified
- No heating elements activated
- Stable app preserved separately

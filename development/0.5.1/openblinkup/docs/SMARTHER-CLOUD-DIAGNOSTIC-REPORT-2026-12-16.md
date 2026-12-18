> Historical development notes. Local details removed. See the repository README before using any scripts.

# Smarter Reborn – Cloud Connectivity Diagnostic Report (Read-only)

**Date:** 2026-12-16  
**Scope:** Read-only diagnostics only. No factory resets, no reflashing, no heating/brewing activation, no auth bypass, no token fabrication, no credential exposure.  
**Primary target:** Smarter Coffee machine (2nd gen / SMC01, per project context)  
**Secondary:** Smarter iKettle 3.0, Smarter FridgeCam (SFC01)

## 1) Backup (completed)
- Backup created before this diagnostic pass:  
  `<workspace>/_backups/smarter-reborn-cloud-diag-20261216-041640.tar.gz`
- Existing Smarter Reborn projects and ESP32 bridge firmware preserved (no writes to device firmware/settings).

## 2) Real network observations (this container, 2026-12-16)

### LAN scan (real)
- Subnet: `<local-address>/24`
- Alive hosts: **69** (ICMP)
- ARP entries visible from this container: **1** (L2-limited vantage point)
- DHCP lease files accessible: **none** (`/var/lib/misc/dnsmasq.leases`, etc. not present)

### Positively identified relevant devices
| Device | IP | MAC | Hostname | Open ports (scanned) | Evidence |
|---|---:|---|---|---|---|
| Smarter iKettle 3.0 (known) | <local-address> | <hardware-address> (known prior) | not resolved | 80/443/2081/8080 closed/refused | Real ICMP reply (~25ms this run); prior real observation also recorded MAC |
| ESP32 Wi-Fi bridge (existing, preserved) | <local-address> | not visible in ARP from container | not resolved | 8080 open; 80/443/23/81 closed | Real ICMP reply; TCP 8080 open; HTTP 401 Digest auth on `/` |
| Umbrel host | <local-address> | n/a | n/a | 80/443 open | Real scan |
| Home Assistant / MQTT host | <local-address> | n/a | n/a | 1883/8080/8123 open | Real scan |

### Devices NOT positively identified (important)
| Device | Status |
|---|---|
| Smarter Coffee machine (PRIMARY) | **Not positively identified** on LAN from this vantage point (no confirmed IP/MAC/hostname/DHCP lease). |
| Smarter FridgeCam (secondary) | **Not positively identified** on LAN from this vantage point. |

There are **31 alive hosts with no open scanned ports** (common for IoT devices), but without MAC/hostname/DHCP/router evidence they cannot be safely attributed to Coffee/FridgeCam.

## 3) Cloud / endpoint checks (real, from this container)

All checked public endpoints resolved DNS and completed TLS successfully (no local DNS/TLS failure observed here):

| Endpoint | DNS | TLS | Cert expiry | Notes |
|---|---|---|---|---|
| smarter.am | OK | OK (TLSv1.3) | 2027-02-27 | Smarter web |
| www.smarter.am | OK | OK (TLSv1.3) | 2027-02-10 | Smarter web |
| smarter-live.appspot.com | OK | OK (TLSv1.3) | 2027-02-22 | Google App Engine cert (`*.appspot.com`) |
| api.electricimp.com | OK | OK (TLSv1.2) | 2027-07-02 | Amazon-issued cert for `*.electricimp.com` |
| impcentral.electricimp.com | OK | OK (TLSv1.2) | 2027-07-02 | Electric Imp |
| status.electricimp.com | OK | OK (TLSv1.3) | 2027-02-28 | Status page (CDN/shared cert SANs observed; TLS still valid) |

**Interpretation:** From this network vantage point, public Smarter/Electric Imp endpoints appear reachable and certificates valid. This does **not** prove the appliances themselves can reach them.

## 4) Device-by-device diagnostics (individual status)

### A. Smarter Coffee (2nd gen, SMC01) — PRIMARY (NOT CONNECTING TO CLOUD, user report)
- **Wi-Fi connection:** Unknown (device not identified on LAN).
- **IP address:** Unknown/unconfirmed.
- **Internet connectivity:** Unknown.
- **Cloud connectivity:** Unknown (reported as failing by user/app symptom).
- **Authentication status:** Unknown.
- **Last observed communication:** None observed in this diagnostic pass.
- **Available functionality:** Unknown.
- **Diagnostic errors:** Not positively identified on LAN; cannot test device directly.

**Most likely causes (ranked, evidence-based):**
1. **Device not on local Wi-Fi / wrong network / Wi-Fi config lost** (high) — would explain “won’t connect to cloud” and absent identifiable LAN presence.
2. **Device powered off / out of range / unstable Wi-Fi** (high).
3. **Cloud/enrollment/auth issue on vendor side or device enrollment stale** (medium) — plausible for Electric Imp/Smarter ecosystem, but cannot be confirmed without device logs/cloud-side visibility.
4. **Local DNS/firewall blocking device egress** (medium) — public endpoints resolve from this LAN, but device-specific blocking cannot be ruled out.
5. **App showing stale/cached state elsewhere (not this case)** (low for “won’t connect” symptom).

**Recommended safe next steps (no reset/reflash):**
- Confirm coffee machine is powered and in normal Wi-Fi mode (no reset).
- Check router/DHCP client list for a device with MAC OUI `0C:2A:69` (Electric Imp) and compare to kettle `<hardware-address>`.
- From router, check DNS queries / firewall denies for the coffee machine IP/MAC.
- If found on LAN but cloud still fails, capture only metadata (DNS/port 443 reachability) via router logs; do not intercept/modify TLS.
- If not found on LAN at all, the issue is likely local Wi-Fi association/config, not cloud TLS.

### B. Smarter iKettle 3.0 — SECONDARY (appears in app but no functionality, user report)
- **Wi-Fi connection:** **Observed on LAN** (real ICMP success to <local-address>).
- **IP address:** <local-address>
- **MAC:** <hardware-address> (known prior observation)
- **Internet connectivity:** **Unknown from LAN-only vantage point** (cannot see outbound connections).
- **Cloud connectivity:** **Unknown from LAN-only vantage point**; app symptom suggests impaired/stale cloud session.
- **Authentication status:** **Unknown** (vendor cloud-controlled).
- **Last observed communication:** 2026-12-16 ICMP reachable (real).
- **Available functionality:** No safe local control/telemetry channel detected (80/443/2081/8080 all closed/refused).
- **Diagnostic errors:** No open common TCP ports (expected for many Electric Imp devices); cannot prove cloud/auth.

**Most likely causes (ranked):**
1. **Stale/cached app device record or stale cloud session while device is partially online** (high) — fits “appears in app but no functionality” and device is pingable locally.
2. **Device connected to Wi-Fi but failing cloud auth/enrollment/session with Electric Imp/Smarter backend** (high) — common pattern; cannot be proven without cloud/device logs.
3. **Device can reach network but blocked from required outbound endpoints/ports by router/firewall rules** (medium).
4. **Vendor cloud-side issue / account linkage issue** (medium) — public endpoints healthy from this container, but service-specific auth may fail.

**Recommended safe next steps:**
- Compare kettle’s current IP/MAC in router DHCP with `<local-address> / <hardware-address>`.
- Check router logs for kettle DNS queries to Electric Imp/Smarter domains and any blocked outbound connections.
- Confirm app status changes after router-side connectivity test (no device reset).
- If vendor support is used, ask them to verify enrollment/cloud session for the known device MAC (legitimate support path).

### C. Smarter FridgeCam (SFC01) — SECONDARY (appears connected, user report)
- **Wi-Fi connection:** Unknown/not identified from this container.
- **IP/MAC/hostname:** Unknown/unconfirmed.
- **Internet/cloud/authentication:** Unknown from LAN-only vantage point; app reports “connected” (user report) but this may be real or cached.
- **Last observed communication:** None observed in this diagnostic pass.
- **Available functionality:** Unknown.

**Most likely causes / notes:**
1. **Device is connected but not identifiable from this L2-limited container** (high).
2. **App may display cached/last-known state** (possible) — cannot verify without router/app API evidence.
3. **Device on LAN but using different IP than expected** (high).

**Recommended safe next steps:**
- Identify FridgeCam by router DHCP/MAC OUI (`0C:2A:69*` likely) and confirm live traffic.
- Correlate “connected” status in app with actual recent LAN/DNS activity.

### D. ESP32 Wi-Fi bridge (<local-address>) — preserved
- **Observed:** Reachable by ping; TCP 8080 open.
- **HTTP probe:** `/` returns `401 Unauthorized` with Digest auth challenge (`realm="Login Required"`). `/api/status` and similar paths returned connection-closed/unauthorized without credentials.
- **Action taken:** Read-only probe only. No login attempts beyond anonymous GET, no settings changes, no reflashing.
- **Needed:** Authorized credentials (if you want bridge-side diagnostics integrated).

## 5) Comparison (why connectivity differs)

| Signal | Coffee (primary) | Kettle | FridgeCam |
|---|---|---|---|
| User/app symptom | Not connecting to cloud | Appears in app, no functionality | Appears connected |
| LAN presence confirmed | No | Yes (<local-address> ICMP) | No |
| Local control port found | Unknown | No (80/443/2081/8080 closed) | Unknown |
| Likely failure layer | Local Wi-Fi association/power/IP unknown (first) | Cloud auth/session/app-cache mismatch possible; device is on LAN | Cannot verify; may be connected or cached |

**Most plausible overall explanation:** the kettle is demonstrably on LAN but likely has impaired cloud/session functionality (or app is stale). The coffee machine is not currently identifiable on LAN, so its failure is most likely before stable LAN/cloud operation (Wi-Fi association/config/power/range). FridgeCam cannot be validated from this container.

## 6) “Cached device information” hypothesis (Smarter app)
- **Plausible:** Yes. For cloud-mediated IoT devices, mobile apps can show last-known registry state when live control/auth fails.
- **Evidence supporting plausibility:** Kettle responds to ICMP locally but app reports no functionality; no local API/control port exposed.
- **Evidence against certainty:** No access to Smarter app backend/API traffic or account device registry; cannot prove cache vs real-time status.
- **Conclusion:** **Unverified but plausible** for kettle; coffee symptom points more to offline/not-on-LAN than cache.

## 7) Publicly documented APIs / SDK / local control (research summary)
- **Electric Imp BlinkUp/impCloud:** cloud-mediated; enrollment token/plan ID required for activation. Production tokens/ownership controlled by manufacturer/Electric Imp.
- **Electric Imp local control options (general):** impOS/device APIs exist for developer-controlled firmware (`imp.setwificonfiguration`, etc.), not for stock Smarter appliance firmware.
- **Smarter legacy local protocol:** historical community reports for older models (e.g., TCP 2081 binary protocol on some 1st-gen devices) — **not applicable** to this kettle (port 2081 closed) and not verified for this coffee/fridge model.
- **Smarter 3.0 / Electric Imp devices:** no verified safe local control API discovered from public evidence in this project; treat as cloud-dependent.

## 8) Legitimate alternatives (no bypass/reset)
- **Local network control:** Not verified/supported for stock SMC01/SFC01/SMKET01 in this project; only passive monitoring.
- **Home Assistant integration:** Possible for **read-only availability/diagnostic monitoring** via existing Smarter Reborn MQTT discovery (if MQTT configured). No control/telemetry.
- **MQTT integration:** Supported by Smarter Reborn (diagnostic availability/IP/last-seen only). Not configured/published in this run.
- **Independent provisioning:** OpenBlinkUp is experimental reference/prototype only; **not verified** for real devices and cannot bypass manufacturer enrollment/cloud activation.
- **Supported cloud reconnection:** Official Smarter/Electric Imp app BlinkUp/setup flow and manufacturer/vendor support are the legitimate paths.

## 9) What I could not do (blocked / needs you)
- No router/DHCP admin access (needed to positively identify Coffee/FridgeCam by MAC/lease/DNS logs).
- No ESP32 bridge credentials (<local-address>:8080 Digest auth).
- No packet capture / no device-side logs / no Smarter cloud account visibility.
- No MQTT credentials configured for publish test.
- No physical access actions performed (and none requested).

## 10) Requested user assistance (minimal, safe)
1. Provide router/DHCP screenshot/export for devices with MAC prefix `0C:2A:69` (and current IPs for coffee/fridgecam).
2. Provide router DNS/firewall logs for kettle `<local-address>` and coffee machine (once identified).
3. If you want bridge diagnostics: provide authorized read-only credentials for `http://<local-address>:8080` (do not post publicly).
4. Confirm whether coffee machine currently shows any Wi-Fi indicator/state (no reset).

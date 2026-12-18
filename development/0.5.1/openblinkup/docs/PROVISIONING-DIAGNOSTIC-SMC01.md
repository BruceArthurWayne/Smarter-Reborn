> Historical development notes. Local details removed. See the repository README before using any scripts.

# SMC01 Provisioning Diagnostic Plan (Electric Imp) — 2026-12-16

Status: research + procedure only. No appliance was reset, reflashed or reconfigured. No heating/brewing command was sent.
Project: existing OpenBlinkUp (`<workspace>/openblinkup/`). No new project created.

Symptom under investigation: **Smarter Coffee V2 (SMC01) is not discovered on the network at all**, and reportedly **flashes green**.

---

## 1. Verified facts from official Electric Imp documentation

Sources are archived official Dev Center pages (see §11). Facts below are quoted/paraphrased from those pages, not guessed.

### 1.1 What BlinkUp transmits
- BlinkUp encodes **network configuration (Wi-Fi SSID/password) plus enrollment data (enrollment token and, for production devices, a plan ID)** into an optical signal read by the imp's phototransistor.
- The imp then "connect[s] and gain[s] access to the Electric Imp impCloud".
- **Enrollment** is "the process by which an imp-enabled device is granted access to the Electric Imp impCloud". The first production enrollment is called **activation**.
- Production devices must be enrolled by the manufacturer's own BlinkUp SDK-based app (for Smarter devices: the Smarter app), which supplies a **production enrollment token and production plan ID**. Using the wrong token type (e.g. the Electric Imp developer app on a production device) is an **unsupported flow**: the device is rejected and its network credentials are cleared.

### 1.2 LED codes (official BlinkUp troubleshooting table)
Timing unit is 250 ms. "Green" patterns relevant to this case:

| Pattern | Meaning |
|---|---|
| Green steady for 3 s after BlinkUp | **BlinkUp successful** (the imp received the optical data) |
| Green flash, then repeats / stays green blink | **Connected to imp server** (impCloud) |
| Green flash, then **orange only** | **Server rejected the imp** (e.g. wrong app/token type, enrollment mismatch) |
| Green flash, then **red**, repeating | **Runtime error in the device's Squirrel code** |
| Long amber 500/500 repeat | No network settings or enrollment credentials received |
| Long red + 2 short red | Searching for Wi-Fi network (not found) |
| Long red + 3 short red | Joining Wi-Fi network (bad password) |
| Alternating short red/amber | Getting IP address (DHCP problem) |
| Alternating short amber/red | Resolving server name (DNS problem) |
| Alternating long amber/short red | Connecting to server (firewall/TCP blocked) |
| Solid red or rapid red | Power supply problem (brown-out/reset loop) |

Critical distinction: **a 3-second green is only "BlinkUp data received"**, not "connected". A persistent green blink means the device reached impCloud, which implies it already got an IP address. A green-then-orange or green-then-red sequence means the network layer may have worked but the server or application layer failed.

### 1.3 Wi-Fi requirements
- All imps use **2.4 GHz 802.11n** (802.11b/g compatible). Only imp005 and some imp006 variants support 5 GHz. The SMC01's imp model is not verified, but the kettle-era imps are 2.4 GHz-only.
- US-sold modules cannot use channels 12–13.
- Supported security: WEP, WPA, WPA2. **WPA3**: from impOS 42.6, most imps connect only to WPA3 Transition Mode; WPA3 SAE is limited to imp005/imp006a. Enterprise 802.1x is **not** supported.
- Captive-portal / web-login networks are **not** supported.
- Hidden SSIDs work only if the SSID is typed into the BlinkUp app.
- The imp cannot act as a Wi-Fi access point.
- DHCP must be available; the device uses the DHCP-provided DNS by default.

### 1.4 Firewall/egress requirements (device → impCloud)
Outbound only: **TCP 31314** (primary), **TCP 993** (fallback 1), **TCP 443** (fallback 2), **TCP 80** (firmware fetch), **UDP 53** (DNS).

### 1.5 SDK versions (historical)
- BlinkUp SDK is proprietary/customer-gated (requires a BlinkUp API key). Public GitHub mirrors of the SDK artifacts exist: `electricimp/BlinkUpSDK-Android` (tags v6.4.3, v6.4.4, v6.4.5, v6.5.0) and `electricimp/BlinkUpSDK-iOS` (tags 20.0.1, 20.0.2, 20.1.0, 20.1.1, 20.2.0). The downloaded SDK binaries are gated; the repos provide sub-module/Swift-package integration.
- Electric Imp mobile app versions (official Dev Center page, 2023 archive): iOS 4.7.1, Android 4.6.2.
- Android BlinkUp SDK 6.4.5 (July 2021) added 60 Hz forcing on 90/120 Hz screens; iOS SDK 20.2.0 (January 2024) enabled Tri-Level BlinkUp by default.

### 1.6 Official BlinkUp applications
- **Electric Imp app** (iOS/Android): for development devices and factory fixtures only. It cannot activate a production device.
- **Manufacturer app** (Smarter app): the only supported app for production Smarter devices, because it carries Smarter's production enrollment token/plan ID.
- **BlinkUp SDK**: embedded in manufacturer apps; not a standalone provisioning tool.

---

## 2. Can Wi-Fi provisioning succeed independently of Smarter's cloud?

Provisioning is layered. Each layer can fail independently:

1. **Optical receive** (phototransistor reads BlinkUp) → 3 s green if OK.
2. **Wi-Fi scan/associate** → red flash patterns if it fails.
3. **DHCP** → red/amber alternating if it fails.
4. **DNS** → amber/red alternating if it fails.
5. **TCP to impCloud (31314/993/443)** → long amber/short red if it fails.
6. **Enrollment/authorization at impCloud** (enrollment token + plan ID) → green-then-orange if rejected.
7. **Device/agent Squirrel application** → green-then-red on runtime error.
8. **Smarter backend behind the imp agent** → app-level failures (the archived HA integration and GitHub issue #91 are about this layer).

Consequences:
- **Wi-Fi + DHCP can succeed without Smarter's cloud.** A device can be visible on the LAN (IP/MAC/DHCP lease) even if Smarter's backend is dead.
- **Activation cannot succeed without a valid impCloud enrollment context** (manufacturer token/plan). Wi-Fi-only BlinkUp does not activate the device.
- Therefore "not on the network at all" points to **layers 1–3 (or the wrong network)**, not merely to Smarter's cloud being down. A dead Smarter backend would normally still leave a DHCP lease while the imp retries.

---

## 3. Comparison with the working iKettle V3 (SMKET01)

Known, previously observed (real network evidence):

| Item | iKettle V3 | Coffee V2 (SMC01) |
|---|---|---|
| IP | `<local-address>` | **unknown** |
| MAC | `<hardware-address>` (Electric Imp OUI) | **unknown** |
| ICMP | responds | not identified |
| TCP 80/443/2081/8080 | closed/refused (typical for an imp device) | n/a |
| DHCP/hostname | unknown (no router access yet) | unknown |
| Cloud/auth state | unknown | unknown |

The kettle proves the LAN and router can carry an Electric Imp device. The coffee machine's absence is therefore a coffee-specific (or network-specific) failure, not a general LAN impossibility.

Note: `0C:2A:69` is an observed Electric Imp OUI but must not be the only search criterion; other OUIs are possible.

---

## 4. The green flash: what it can and cannot mean

"Flashes green" is ambiguous until the **exact LED and pattern** are recorded. Possibilities, in order of evidence strength:

1. **Solid green for ~3 s, once, right after the app's BlinkUp** → optical data received. Then watch what follows (amber/red/orange). This is the most likely meaning of "flashes green".
2. **Repeating green blink** → connected to impCloud. If true, the device has an IP address and must appear in *some* DHCP/client table (router or ESP32 hotspot), unless it is on a different network/VLAN or the table is incomplete.
3. **Green then orange only** → impCloud rejected the device (enrollment/token/plan problem). Network worked; authorization failed.
4. **Green then red** → device firmware runtime error after connecting.
5. **The coffee machine's own indicator LED** (power/ready/heating) rather than the imp status LED → says nothing about Wi-Fi. This must be ruled out first.

The imp status LED is usually a small LED on/behind the front panel, driven by the imp with the 250 ms-based patterns above. The machine's own LEDs may also be green. **Do not assume.**

---

## 5. What can be observed from this container (real limits)

- No router admin credentials were provided in this session, so DHCP leases, association logs, DNS/firewall logs are not readable.
- No ESP32 bridge credentials were provided; `<local-address>:8080` returns HTTP 401 Digest (`realm="Login Required"`). Hotspot client/DHCP/NAT status is unreadable.
- The container is L2-limited: ARP shows only local neighbours, so an unassociated or quiet device cannot be discovered from here.
- No Wi-Fi monitor-mode radio is available in this container; probe requests / DHCP discovers cannot be captured here.
- No packet capture or TLS interception is used or permitted.

---

## 6. Step-by-step diagnostic procedure

Do not factory-reset, clear Wi-Fi settings, reflash, or hold reset buttons. Steps marked **[approval]** change something or require credentials; they are not performed yet.

### Stage 0 — Baseline (no device interaction)
1. Record current router device/DHCP tables and bridge status **before** touching the coffee machine:
   ```bash
   cd <workspace>/openblinkup
   python3 scripts/prompt_credentials.py   # secure local prompt, no echo
   python3 scripts/auth_diag.py --router --bridge --out /tmp/smarter-baseline.json
   ```
   `auth_diag.py` performs only read-only `Get*` JNAP actions (write verbs are blocked in code) and GET-only bridge probes, and redacts secret-bearing fields.
2. Note the kettle record (`<local-address>` / `<hardware-address>`) as a positive control.

### Stage 1 — LED pattern capture (user-performed, read-only)
3. Power the coffee machine normally (or observe while the Smarter app runs BlinkUp). Do **not** hold any button.
4. Record a 60–120 s video of the LED(s) immediately after power-on and during/after BlinkUp.
5. Identify **which** LED is flashing (imp status vs machine indicator): location, color, whether it matches the 250 ms pattern family.
6. Decode with the table in §1.2. Write down: color sequence, number of flashes, durations, repeats, and the **last pattern before the LED stops** (the failure point).
7. If the pattern is long-red+2 → Wi-Fi not found; +3 → password; red/amber alternating → DHCP; amber/red alternating → DNS; long amber/short red → server TCP; green-then-orange → enrollment rejection; green-then-red → firmware error; rapid red → power.

### Stage 2 — Router-side evidence **[approval: router credentials]**
8. In the router UI/JNAP data, check and record:
   - **2.4 GHz SSID** enabled and visible; band steering not forcing 5 GHz only.
   - Security mode: WPA2-PSK or WPA3 Transition Mode (not WPA3-only SAE, no 802.1x, no captive portal).
   - MAC filtering / access control lists (is the imp's MAC blocked?).
   - DHCP enabled, pool not exhausted, lease time.
   - Client isolation / guest-network isolation (would hide or block the imp).
9. Capture the DHCP lease table and device list **before and after** a coffee power cycle **[approval: power cycle]**. Look for any **new** MAC/IP/hostname, especially `0C:2A:69:*` but not only that OUI. Use the baseline diff:
   ```bash
   python3 scripts/auth_diag.py --router --baseline /tmp/smarter-baseline.json --out /tmp/smarter-after-coffee.json
   ```
   The report includes `device_record_diff.added/removed/common`.
10. If the router exposes association/event/security logs in its UI, capture timestamps around the coffee's attempts ("deauth", "association", "4-way handshake failure", "DHCP").
11. If the coffee has ever been configured with a **static IP**, look for it (unlikely, but a static config would not appear in DHCP).

### Stage 3 — Wi-Fi association evidence (if router logs are insufficient)
12. Preferred: router association logs from Stage 2.
13. Alternative (no appliance modification): a **passive monitor-mode capture** with a separate radio (laptop/adaptor or a spare ESP32) near the coffee machine. Look for probe requests / authentication / association / DHCP Discover frames from the imp's MAC. This requires separate hardware and **[approval]** before flashing or configuring anything.
14. Do **not** reflash the existing ESP32 bridge for this.

### Stage 4 — ESP32 hotspot path (only if the coffee was provisioned to it) **[approval: bridge credentials]**
15. With bridge credentials, the read-only collector probes candidate status paths (`/api/status`, `/api/clients`, `/api/wifi`, ...). These paths are not yet verified to exist; treat any 200 response as evidence only after inspection.
16. If the bridge exposes client/DHCP data, check whether the coffee's MAC ever appears, what IP it receives, and the lease time.
17. Verify whether the hotspot really provides **internet/NAT**: compare the bridge's WAN/upstream status and routes with a client's ability to reach a public IP/DNS. Read-only status only; do not change bridge settings. Without bridge credentials this remains unverified.

### Stage 5 — DNS / egress evidence **[approval: router logs or capture]**
18. Look for DNS queries or outbound attempts from the coffee's IP/MAC in router DNS/firewall/conntrack logs. Do not intercept or decrypt TLS.
19. Expected impCloud egress is TCP 31314 → 993 → 443, plus UDP 53 DNS and TCP 80 for firmware. A device stuck at "connecting to server" would show DNS success but TCP blocked.
20. Note: Smarter's own backend is reached **through the imp agent**, so Smarter-side failure may not be distinguishable at the network layer. Electric Imp's status page and Smarter app/account behavior are the only legitimate cloud-side signals.

### Stage 6 — Cloud/enrollment interpretation (no bypass)
21. Green-then-orange = server rejected: verify you used the **Smarter app**, not the Electric Imp app. Do not fabricate tokens or use developer tokens on a production device.
22. If the device connects (green blink) but the Smarter app shows nothing, the failure is at the Smarter application/backend layer (issue #91), not Wi-Fi.
23. Check `status.electricimp.com` for platform incidents (endpoint health only).

### Stage 7 — Compare with iKettle and historical records
24. Keep a record for each appliance: MAC, IP, hostname, first/last seen, LED pattern, port state.
25. The kettle is the control. If the kettle is visible and the coffee never appears, the difference is in the coffee's provisioning state, radio, power, or the network it is configured for.

### Stage 8 — Decision tree (where exactly it fails)

| Observation | Failing layer | Missing evidence to confirm |
|---|---|---|
| No LED activity at all | power / imp not running | LED observation; power supply check |
| Rapid red / solid red | power supply brown-out | LED observation |
| Green 3 s then long amber | no Wi-Fi/enrollment data received | repeat BlinkUp; check app/optical path |
| Green 3 s then long red + 2 | Wi-Fi SSID not found (2.4 GHz? hidden? wrong SSID?) | router SSID/band settings; monitor capture |
| Green 3 s then long red + 3 | wrong Wi-Fi password / security mismatch | router security mode; re-BlinkUp |
| Green 3 s then red/amber alternating | DHCP failure | DHCP pool, MAC filtering, router leases |
| Green 3 s then amber/red alternating | DNS failure | router DNS logs |
| Green 3 s then long amber/short red | TCP to impCloud blocked | firewall/conntrack logs; port 31314/993/443 |
| Green flash then orange only | enrollment rejected | token/plan type; Smarter app used? |
| Green flash then red | Squirrel runtime error | device firmware logs (not accessible) |
| Steady green blink but absent from router table | on a different network/VLAN, or table incomplete | bridge clients; router VLANs; ARP |
| Coffee LED green but never on any client list | green is probably not the imp connected state | LED identification; monitor capture |

---

## 7. Evidence currently missing (precise)

1. Which LED flashes green, and the full color/timing sequence (video).
2. Router admin access: DHCP leases, device list, association/security logs, 2.4 GHz/WPA settings, MAC filtering.
3. ESP32 bridge access: hotspot clients, DHCP, NAT/upstream status.
4. A passive Wi-Fi capture (probe/association/DHCP) near the coffee machine.
5. The coffee's MAC address / OUI from any real source.
6. Any DNS/firewall/conntrack evidence of impCloud or Smarter connections from the coffee.
7. Imp model/firmware (only readable from the device itself or a capture).

Until items 1–4 are collected, **no IP or MAC address for the Coffee V2 can be reported as verified**.

---

## 8. Approval-gated actions (not performed)

- Router read-only login with credentials (authorized in principle; creds not provided).
- ESP32 bridge read-only login.
- Coffee power cycle while capturing leases.
- Re-running BlinkUp with the official Smarter app (does not factory-reset, but changes network settings).
- Passive monitor-mode capture (hardware needed).
- Flashing any spare ESP32 for monitoring (not the existing bridge).

Forbidden and not done: factory reset, clearing Wi-Fi settings without approval, reflashing the existing bridge, auth bypass, token fabrication, heating/brewing/grinding commands.

---

## 9. Observation sheet (fill in)

```
Date/time:
LED location (imp vs machine):
Pattern observed (colors, counts, durations, repeats):
Last pattern before LED stops:
After BlinkUp? (yes/no):
Router 2.4GHz SSID present:
Security mode:
DHCP lease before / after:
New MAC/IP/hostname seen:
Bridge client list seen:
DNS/egress log evidence:
Conclusion (layer):
```

---

## 10. What would let us identify the coffee machine

A single verified record from **any** of these sources is enough to report its IP/MAC: router DHCP lease, router device list, ESP32 hotspot client list, or a Wi-Fi capture of its probe/association frames. Until then, the Coffee V2 remains **unidentified on the network**.

---

## 11. Sources (official, archived)

- BlinkUp overview: https://developer.electricimp.com/manufacturing/sdkdocs/whatisblinkup (archived)
- BlinkUp troubleshooting + LED codes: https://developer.electricimp.com/troubleshooting/blinkup (archived)
- Network requirements (Wi-Fi, security, ports): https://developer.electricimp.com/troubleshooting/networks (archived)
- Device activation/enrollment: https://developer.electricimp.com/manufacturing/enrollment (archived)
- WPA3 support: https://developer.electricimp.com/help/wpa-3-support (archived)
- BlinkUp SDK downloads/versions: https://developer.electricimp.com/manufacturing/sdkdocs (archived)
- Electric Imp app versions: https://developer.electricimp.com/tools/blinkupapp (archived)
- SDK artifact repos: https://github.com/electricimp/BlinkUpSDK-Android , https://github.com/electricimp/BlinkUpSDK-iOS
- Bluetooth BlinkUp reference: https://github.com/electricimp/BluetoothBlinkUp
- Existing project research: `docs/PROTOCOL-RESEARCH.md`, `docs/ENROLLMENT-RECOVERY-AND-LIMITS.md`

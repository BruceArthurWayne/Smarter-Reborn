> Historical development notes. Local details removed. See the repository README before using any scripts.

# BlinkUp Optical Research (Experimental, Evidence-Based)

Date: 2026-12-16  
Scope: Research only. No real appliance provisioning. No resets, no firmware changes, no auth bypass, no enrollment-token generation, no real Wi-Fi password transmission in tests.

## 1) Official Electric Imp BlinkUp SDK repositories (examined)

### iOS SDK
- Repo: https://github.com/electricimp/BlinkUpSDK-iOS
- README confirms official SDK distribution for iOS (Swift Package; formerly submodule). 
- Docs in repo: `docs/html/index.html` (BlinkUp reference). 
- Notes from docs/README:
  - Supports iOS 11+ (per docs in repo). 
  - Requires Electric Imp customer relationship / BlinkUp API key for real use (per Dev Center docs).
  - API surface includes `BUBasicController`, `BUFlashController`, `BUConfigId`, `BUNetworkConfig/WifiConfig/WPSConfig`, `BUDevicePoller` etc.
  - Standard flow: gather network config + obtain config ID (enrollment token + plan ID) + flash + poll device.

### Android SDK
- Repo: https://github.com/electricimp/BlinkUpSDK-Android
- README confirms official SDK distribution for Android (submodule/artifacts; samples). 
- Notes:
  - Requires BlinkUp API key (customer-only).
  - `BlinkupController` handles token/plan acquisition + flashing workflow.
  - Out-of-band support exists via token acquisition for non-optical flows (e.g. BLE) in app logic.
  - SDK license/usage restricted to Electric Imp customers.

### Related official repos
- https://github.com/electricimp/cordova-plugin-blinkup (Cordova wrapper; requires private SDK binaries)
- https://github.com/electricimp/BluetoothBlinkUp (BLE BlinkUp sample)
- https://github.com/electricimp/BTLEBlinkUp (device-side BLE BlinkUp library)

## 2) Documented optical transmission format/timing (public)

### Verified public facts (Electric Imp docs)
- BlinkUp is optical data transmission using screen/LED brightness modulation read by imp photosensor.
- Payload includes network configuration and enrollment credentials (enrollment token + plan ID) for impCloud access.
- Public "What is BlinkUp" doc states two modes:
  - **Two-level mode:** max/min brightness at fixed rate (**60Hz**).
  - **Tri-level mode:** max/mid/min brightness with **embedded clock data** so transmission can run as fast as the transmitter can drive it.
- iOS SDK 20.2.0 release notes mention: "Tri-Level BlinkUp is now enabled by default..." (confirms tri-level exists in official SDK behavior).

### Not publicly documented / not verified
- Exact bit encoding, framing, preamble/sync pattern, symbol mapping, error correction/checksum, encryption/obfuscation.
- Exact payload schema/byte layout for Wi-Fi credentials and enrollment token/plan ID.
- Exact timing tolerances beyond public high-level statements.

**Conclusion:** Public docs are sufficient to understand *concepts* but **not sufficient to implement a compatible, verified BlinkUp encoder** safely.

## 3) Existing open-source BlinkUp transmitters (research result)

- Official repos are wrappers/samples around proprietary/customer SDKs, not open optical encoder implementations.
- BLE alternative is documented (BluetoothBlinkUp + BTLEBlinkUp) but still uses Electric Imp enrollment/token flows and API key.
- No trustworthy, fully documented open-source implementation of the official optical BlinkUp payload/encoding was identified in official Electric Imp repos.
- Community reverse-engineering attempts may exist, but using/replicating them for production Smarter devices risks failure and policy/safety issues; this project does **not** implement or use unverified enrollment/token encoding.

## 4) Can Wi-Fi credentials be updated without changing existing cloud ownership?

### Evidence-based answer
- **Not supported/confirmed as a safe independent operation for Smarter production devices in this project.**
- Electric Imp docs show Wi-Fi config and enrollment token/plan ID are part of activation/BlinkUp flows.
- `imp.setenroltokens(planID, token)` and `imp.setwificonfiguration(...)` exist on-device APIs (for firmware you control), but stock Smarter production firmware is vendor-controlled and not locally accessible.
- BLE/optical provisioning examples still retrieve enrollment token/plan ID from impCloud via authorized SDK/API key.
- Production enrollment/ownership is manufacturer/product-account controlled (Smarter/Electric Imp).

### Practical conclusion
- A "Wi-Fi only" optical transmit that preserves Smarter cloud ownership **cannot be honestly claimed** without vendor-authorized mechanism and undocumented protocol details.
- Attempting guessed payloads could misconfigure or disrupt an existing working device. **Not performed.**

## 5) Browser-based optical transmission feasibility

- **Feasible in principle** for generic flashing patterns (screen brightness changes via JS/Canvas/CSS).
- **Not feasible as verified Electric Imp BlinkUp** in this project because:
  - official encoding/payload spec not public
  - enrollment token/plan ID acquisition requires authorized SDK/API key flow
  - browser timing/frame-rate variability can reduce reliability
- Implemented in this project as an **isolated experimental lab** only: synthetic non-sensitive pattern generator + on-screen simulator (no real credentials/tokens, no real device targeting).

## 6) ESP32-based LED transmitter alternative

- **Feasible as hardware experiment** (drive LED with timed levels) for generic optical signaling.
- Same core blocker as browser: no verified official BlinkUp payload/encoding + no authorized enrollment token for Smarter production devices.
- Could be useful only for:
  - lab timing/sensor experiments with dummy payloads
  - future work *if* official/vendor-authorized protocol and token flow are available
- Not built as a real transmitter in this repo; documented as experimental alternative only.

## 7) Isolated optical testing laboratory (built)

Implemented in `smarter-reborn-blinkup-lab` (separate copy; stable app preserved):
- `app/backend/optical_lab.py` synthetic pattern generator (non-sensitive fixed test payload only)
- `GET /api/blinkup/lab/info` and `POST /api/blinkup/lab/pattern`
- Frontend "BlinkUp Lab (Experimental)" view with:
  - flashing-light warning + explicit confirmation
  - synthetic pattern generation/playback preview
  - no acceptance of real passwords/tokens in lab endpoint

## 8) Official production device recovery options (Smarter/Electric Imp)

- Use **official Smarter/Electric Imp app BlinkUp flow** on 2.4GHz Wi-Fi (recommended/supported path).
- If device was already connected and still works: **do not reset**; only monitor.
- If setup fails: follow vendor/manual LED troubleshooting; power-cycle only (user action) and retry official BlinkUp.
- Factory/manufacturer recovery/enrollment migration requires **Smarter/Electric Imp vendor cooperation**.
- No self-service, verified way to retarget production Smarter imp enrollment to a custom server.

## 9) Safety constraints honored
- No reset of existing kettle
- No auth/cert bypass
- No overwrite of enrollment credentials
- No firmware modification
- No real Wi-Fi passwords transmitted during experimental testing
- Stable app preserved (`smarter-reborn/`), experimental work in separate copy (`smarter-reborn-blinkup-lab/`)

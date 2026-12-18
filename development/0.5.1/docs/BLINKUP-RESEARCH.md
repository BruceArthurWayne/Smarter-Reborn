> Historical development notes. Local details removed. See the repository README before using any scripts.

# Electric Imp BlinkUp Manager (Research & Limitations)

Date: 2026-12-16  
Scope: Safe, evidence-based research for Smarter Reborn. No resets, no token generation, no auth/cert bypass, no firmware changes.

## 1) Official Electric Imp BlinkUp SDK / flow (summary)

- **BlinkUp** is Electric Imp's optical provisioning process: a mobile app flashes a patterned light signal to an imp-enabled device's light sensor.
- The BlinkUp payload typically includes **Wi-Fi configuration** (SSID/password, network settings) and **enrollment information** that associates the device with the correct Electric Imp product/account in impCloud.
- **Official SDKs** exist for mobile platforms (Electric Imp BlinkUp SDK for iOS/Android) to embed BlinkUp in manufacturer apps. This is the supported path.
- **Production enrollment is manufacturer-controlled.** For Smarter devices, the Electric Imp product/enrollment is owned by Smarter (vendor). End users do not legitimately control production enrollment tokens.

References (official Electric Imp dev docs):
- https://developer.electricimp.com/manufacturing/blinkup
- https://developer.electricimp.com/manufacturing/sdkdocs
- https://developer.electricimp.com/manufacturing/factoryblinkupfixture
- https://developer.electricimp.com/troubleshooting/blinkup

## 2) Open-source optical BlinkUp implementations / tools

- **Official sample/tuning ecosystem:** Electric Imp has public repos related to BlinkUp tooling (e.g. `blinkup_tuner`) and SDK sample references. Full proprietary SDK distribution may be account-gated.
- **Community implementations:** partial/experimental BlinkUp transmitters exist in the wild (various scripts/hardware experiments), but reliability is screen/hardware dependent and **they still require a valid payload/enrollment token** for production device activation.
- **Conclusion:** open-source optical transmission is technically plausible, but not sufficient to "take over" a Smarter production device without authorized enrollment.

## 3) Wi-Fi provisioning and enrollment requirements

### Wi-Fi provisioning (BlinkUp config)
- 2.4GHz Wi-Fi is required for the target imp modules used in Smarter devices (imp005 and related Smarter-era modules are 2.4GHz Wi-Fi).
- SSID/password must be exact. WPA2/WPA is typical; open networks are not recommended.
- Screen brightness, sensor alignment, and ambient light matter.

### Enrollment (cloud/product association)
- Enrollment binds the device to an Electric Imp product/account and impCloud.
- For **production** Smarter devices, enrollment is controlled by Smarter's Electric Imp product.
- Wi-Fi config alone does **not** provide a local API, MQTT control, or ESPHome/Matter behavior.

## 4) Browser-based / Android / iOS compatibility

| Platform | Practical compatibility | Notes |
|---|---|---|
| Android (official Smarter/EI app) | Best | Recommended for real BlinkUp transmission. |
| iOS (official Smarter/EI app) | Good | Recommended; screen timing/brightness can affect success. |
| Browser (Smarter Reborn) | Planning/diagnostics only | Smarter Reborn does **not** generate enrollment tokens or transmit official BlinkUp payloads. Used for checks/logging/discovery. |
| ESP32 / external optical tool | Experimental | Only viable with authorized payload; not implemented here. |

## 5) External ESP32-based optical configuration tools

- An ESP32 (or similar MCU) with a screen/LED can theoretically emit BlinkUp-like optical patterns.
- Practical blockers for Smarter production devices:
  - need valid enrollment payload/token (manufacturer-controlled)
  - timing/signal fidelity requirements
  - no guarantee of regaining cloud function if Smarter backend/product is unavailable
- Smarter Reborn does **not** implement optical transmission to avoid unsafe/unverified behavior and token misuse.

## 6) Device LED status and error-code diagnostics (generic)

Smarter/Electric Imp devices vary by model, but common BlinkUp/connection patterns:

- **Slow green blink**: attempting to connect to Wi-Fi / joining network
- **Solid/steady green (model-specific)**: connected
- **Slow red/orange blink**: not configured / cannot connect / setup issue
- **Fast red/orange blink**: BlinkUp/config or network failure
- **Alternating flashes during BlinkUp**: receiving optical data

Always confirm with the specific device manual. Do not factory reset an already-connected appliance unless the user explicitly accepts the risk (not supported by this tool).

## 7) Can Wi-Fi provisioning be performed independently of Smarter cloud enrollment?

**Short answer:** *Partially in theory, but not usefully/legitimately for restoring Smarter production device control in this project.*

- You can conceptually transmit Wi-Fi settings via BlinkUp mechanics, but production devices still need valid enrollment/association with the manufacturer's Electric Imp product.
- Without Smarter-controlled enrollment (or vendor-authorized migration), the device will not become locally controllable and may remain cloud-dependent/unusable.
- Smarter Reborn therefore treats Wi-Fi provisioning as **guided-only** and does not generate tokens or bypass enrollment/auth.

## 8) What Smarter Reborn implements (safe)

- "Add Appliance (BlinkUp)" wizard UI (guided)
- Wi-Fi config validation (local, no password storage/logging)
- Compatibility checker (platform/model/2.4GHz/token availability)
- Flashing-light safety warning + explicit confirmation
- Post-pairing LAN discovery check (before/after subnet scan to detect new IP/MAC candidates)
- Local event log (redacted SSID only; no passwords/tokens)
- LED diagnostics reference

## 9) What Smarter Reborn intentionally does NOT do

- No enrollment token generation
- No authentication/certificate bypass
- No device reset / factory clear
- No firmware erase/write
- No router/DNS/firewall changes
- No heating-element activation
- No fake "paired successfully" claims without real network evidence

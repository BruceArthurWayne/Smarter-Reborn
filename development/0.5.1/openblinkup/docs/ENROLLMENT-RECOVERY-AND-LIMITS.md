> Historical development notes. Local details removed. See the repository README before using any scripts.

# Enrollment Recovery / Manufacturer Mechanisms (Evidence-Based)

## Question
Can legitimate existing device enrollment be recovered for Smarter/Electric Imp devices through supported manufacturer mechanisms?

## Findings (public evidence)

- Electric Imp BlinkUp/enrollment is cloud-mediated: device receives Wi-Fi config + enrollment token/plan ID and then contacts impCloud for enrollment/activation (Electric Imp docs).
- Production enrollment/ownership is controlled by the manufacturer/product (Smarter) and Electric Imp impCloud. SDK/API keys and enrollment token issuance are customer-gated.
- Bluetooth BlinkUp exists for supported imps (imp004m/imp006) but still requires Electric Imp BlinkUp SDK + enrollment token/plan ID and manufacturer authorization.
- `imp.setenroltokens()` / `imp.setwificonfiguration()` are device-side Squirrel APIs for firmware you control; stock Smarter appliance firmware is not user-controlled.

## Legitimate/supported recovery options (recommended)
1. **Official Smarter/Electric Imp app BlinkUp** (manufacturer-supported) on 2.4GHz Wi-Fi.
2. **Manufacturer/vendor support** (Smarter/Electric Imp) for account/enrollment/cloud-side issues or migration. This is the only legitimate path for production enrollment ownership changes.
3. **Do not reset/disassemble/modify** working devices.

## What OpenBlinkUp will NOT do
- No enrollment token fabrication or guessing.
- No cloud ownership/authentication bypass.
- No firmware modification or reflashing of existing devices.
- No reset of appliances.

## Practical implication
An independent optical transmitter may at best reproduce *transport* experiments; **without a legitimate manufacturer-authorized enrollment token/plan context, genuine cloud activation/recovery for production Smarter devices cannot be claimed**.

# BlinkUp and production-device recovery

## Code actually present

The separate OpenBlinkUp lab contains a Python experimental encoder, symbol generation and frame tests. Its browser page includes a dummy-token option and experimental screen playback. The ESP32 example has GPIO output code. These are different from the installed web interface. No lab playback, GPIO operation, credentials, device changes or optical tests were performed. The reviewed backend provides LED guidance, an explicit unsupported registration response and a local metadata check. It rejects start and free-text logging requests. The old session-intent acknowledgement was never registration evidence.

Tests of an encoder can prove internal consistency but not compatibility with the optical receiver, accepted credentials, valid account rights or successful agent delivery. Browser refresh modes, display brightness, variable refresh, compositor timing and background throttling make precise optical timing uncertain. A supported native SDK could address some timing issues on compatible devices. It cannot change ownership.

## Authorisation

- [Electric Imp support, May 2018](https://forums.electricimp.com/t/5592/2) says SDK use requires customer authorisation and an API key. [Android SDK 6.4.2](https://forums.electricimp.com/t/6087) was announced in 2019. Historical iOS and Android SDK references do not establish a current licence or download. The public developer portal returned a browser challenge. Request current product-specific SDK terms, supported models, commercial requirements and service access before development.
- [Electric Imp, Dec 16 2025](https://forums.electricimp.com/t/6967/2) explicitly required a formal Smarter request for iKettle V3 unblessing. [Hiku precedent](https://forums.electricimp.com/t/6356/2) involved the production owner. [Production identity discussion](https://forums.electricimp.com/t/2411) explains why Wi-Fi credentials do not determine account ownership. No consumer self-transfer route was established. Verify Coffee 2 and camera hardware separately.
- A product's device application runs on the module, and its agent runs in impCloud. The vendor may additionally depend on Firebase, product registration and storage services. BlinkUp alone cannot supply missing application code or restore an unavailable vendor backend. A released device still needs compatible, licensed device and agent software and a safety review.

## Coffee first

Preserve the existing association. Compare the verified label with current bridge and router associations, then leases and existing logs. Record only LED pattern and time privately. Determine whether the prior other-account message was tied to the same unit. If associated and leased, request an ownership review through the vendor before any provisioning attempt. If absent, do not assume an account failure: the optical, radio and network stages remain unresolved. No blanket conclusion that production registration is required just to join Wi-Fi.

The ESP32 bridge is currently an authenticated service. It may provide existing client or wireless diagnostics if supported; it cannot issue product credentials. Do not flash it, enable optical playback or collect Wi-Fi secrets.

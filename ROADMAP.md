# Roadmap

## 0.1 · Offline preview

- [x] Compare prior integrations and record limits of endpoint evidence.
- [x] Generate repeatable sample cycles for three targets.
- [x] Implement publish-only MQTT and a standalone HA sensor component.
- [x] Test the contract, encrypted session and listener lifetime with test doubles. Validate Compose syntax.

## 0.2 · Integration validation

- [x] Run both disposable Docker tests on Umbrel. On 15 December 2026, revision `0005e6a` passed the offline snapshot and encrypted MQTT round trip for all three simulations. Only the standalone decoder was tested against the broker.

- [ ] Build and run offline on disposable amd64 and arm64 Docker hosts. Record image digests, architecture and versions.
- [ ] Check TLS hostname rejection and broker ACLs on an isolated Mosquitto instance. Confirm failed sessions recover and no message is retained.
- [ ] Run HA config flow, duplicate entry, reload, expiry and unload tests against a pinned Core release. Verify six entities and stable IDs.
- [ ] Assess [Umbrel community packaging](https://github.com/getumbrel/umbrel-apps) and test installation and removal in a disposable environment.
- [ ] In a separate Apple test home, evaluate only temperature display and unavailable state. No actuator accessories.

## Research gates

- [ ] Establish whether Europe changes authentication or data routing using public documentation. Separate current status from cached account data.
- [ ] For each exact model, require documented permission, interface and sanitised sample data before proposing a read-only adapter.
- [ ] Keep any future real data separate from simulation topics and IDs. Require independent review and explicit authorisation before hardware testing. No control functions planned.

## Publication checklist

Review the MIT choice and source notices. Run the README tests and inspect staged files for secrets. Publish the repository contents at the root of BruceArthurWayne/Smarter-Reborn. Check the Actions build before tagging a simulation preview. Do not advertise working appliance support.

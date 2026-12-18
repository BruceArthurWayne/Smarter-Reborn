# Smarter Reborn 0.5.1

Development source for [Smarter Reborn](https://github.com/BruceArthurWayne/Smarter-Reborn). This local diagnostics app investigates iKettle 3, Coffee 2 and FridgeCam. Address responses, public cloud status and simulations do not establish appliance communication. No stock control, enrollment or original photo retrieval is verified.

## Project layout

- `app/`: standard-library Python backend, device discovery, MQTT publisher and browser UI.
- `umbrel-app/`, `umbrel-store/`: Dockerfile, Compose and Umbrel templates. Review authentication, storage and routing before installation. The historical standalone installers and host-specific SSH launcher are disabled in this export. Host database pins were removed. Do not use this ZIP as an in-place update.
- [Home Assistant](ha/README.md): independent read-only presence integration and tests.
- [Cloud Bridge and Firebase](research/README.md): diagnostics, historical contracts and limits.
- `openblinkup/`, `research/`: isolated experimental development. Use synthetic inputs only. Do not transmit, provision or flash hardware.
- `docs/`: earlier design and research notes. The root reports below take precedence.

## Validation

From the extracted root with Python 3.11+, run `python3 scripts/test_candidate.py` and `python3 scripts/test_release.py`. From `openblinkup/` run `python3 -m unittest discover -s tests`. From `ha/` run `python3 -m pytest tests` with the development dependencies installed.

Current records: [investigation](INVESTIGATION.md), [tests](TEST-RESULTS.md), [recovery plan](REPAIR-PLAN.md), [compatibility](DEVICE-COMPATIBILITY.md), [cloud](CLOUD-STATUS.md), [BlinkUp](BLINKUP-ANALYSIS.md), [repository research](GITHUB-RESEARCH.md), [changelog](CHANGELOG.md), [deployment](DEPLOYMENT.md), [HA](ha/README.md). RECOVERY.md describes 0.5.0 and is historical.

Run the Python test scripts from this directory using an isolated environment. `scripts/test_candidate.py` uses temporary data. Its optional browser run needs `BROWSER_TEST=1`, Playwright, Chromium and `AXE_PATH` for accessibility scans. The host test binds loopback 8080 temporarily. The MQTT wire test needs Mosquitto and mosquitto_sub and uses a temporary loopback-only broker.

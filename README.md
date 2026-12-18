# Smarter Reborn

## [0.5.1 development preview](development/0.5.1/README.md)

The latest source includes appliance discovery, a read-only [Home Assistant integration](development/0.5.1/ha/README.md), MQTT, [cloud diagnostics](development/0.5.1/research/README.md) and experimental BlinkUp work. Cloud control, coffee machine enrolment and FridgeCam photo retrieval remain unverified.

**For isolated testing only.** Open [the development folder](development/0.5.1/) and run its tests from there. The deployment launcher and legacy installers are disabled. Publishing this source leaves existing Umbrel installations unchanged.

## Umbrel store version 0.2.1

> **Research project · Still in development**
>
> Smarter Reborn explores how to represent kitchen appliances in a local smart home dashboard. The current Umbrel preview uses simulated data only. It cannot connect to or control real appliances.

**0.2.1 · Umbrel simulation preview** for [BruceArthurWayne/Smarter-Reborn](https://github.com/BruceArthurWayne/Smarter-Reborn). Independent community project, unaffiliated with Smarter.

[Read the 18 December 2026 progress report](PROGRESS.md) for results from a separate Umbrel installation, the device discovery issue and the checks still needed before an upgrade.

## Community help wanted

Contributions to Smarter Reborn are welcome. If you know the Smarter platform, Electric Imp or BlinkUp, please share public documentation on supported device registration and backend services. Code contributions that improve the simulator or add tests using synthetic data are also welcome.

Please use [GitHub Issues](https://github.com/BruceArthurWayne/Smarter-Reborn/issues) for suggestions. Leave out Wi-Fi details, passwords, pairing codes and device identifiers. This invitation does not authorise access to any network or device.

## Umbrel app

In the Umbrel App Store, open the community stores menu and add
`https://github.com/BruceArthurWayne/Smarter-Reborn`. Open the Smarter Reborn store,
install **Smarter Reborn**, then launch it from Home. The dashboard runs behind
Umbrel's app proxy on port 8371 and refreshes every 15 seconds.
It uses only synthetic data. MQTT, Home Assistant and device connections are disabled
in this package. The separate CLI below is optional.

Umbrel injects the app proxy and copies the versioned data folder at installation.
Use the root Compose files for standalone testing. When updating bundled dashboard
code, ship a new versioned data directory and change the read-only mount accordingly.

Explore three kitchen appliances in Python before introducing any hardware. The bridge generates synthetic readings. It has no vendor login, appliance connection, command channel or camera feed. It cannot restore a cloud service.

## First run

From the repository root with Python 3.12, run the following. No install, account or network access is required for the simulator.

```sh
python -m smarter_reborn
python -m unittest discover -s tests -v
```

Expect one JSON snapshot with simulated set to true. Step zero shows water at 20 °C, one cup available and 98% camera battery. Add `--loop` for a new sample every 15 seconds. Stop with Ctrl+C. Tests use the standard library except for one optional TLS test, skipped unless `cryptography` is available.

## What works

| Area | Evidence in this release |
| --- | --- |
| Python and all three simulations | Ran locally with Python 3.12.16 |
| MQTT 3.1.1 | All three simulated readings passed the isolated Mosquitto TLS test on Umbrel and in [GitHub Actions](https://github.com/BruceArthurWayne/Smarter-Reborn/actions/runs/49431538210) |
| Home Assistant | Experimental config flow and six read-only sensors. Listener tested with stubs only |
| Docker and Umbrel | Both Docker images built and ran on Umbrel with external networking disabled at runtime. All 12 Python tests passed on the host with Python 3.13.5. Both test containers exited and were removed. No persistent deployment |
| Hardware, EU cloud and HomeKit | Research only. No live support |

[Compatibility matrix](docs/COMPATIBILITY.md) · [Research and sources](docs/RESEARCH.md) · [Bridge and lab setup](docs/LAB.md) · [Roadmap](ROADMAP.md)

## Design

`smarter_reborn/models.py` generates one versioned snapshot. The CLI prints it or explicitly publishes to a test broker. The standalone component in `custom_components/smarter_reborn` validates that same contract using Home Assistant's MQTT integration. Neither half depends on Home Assistant for simulation tests.

To add a simulator, register an Appliance with a unique slug and a pure sample function in FLEET. Add the matching fields, display names and bounds to the component and expand the cycle test. Use a new version and topic for breaking schema changes. Keep sensor IDs stable within each version.

## Contributing safely

Submit synthetic fixtures only. Omit accounts, logs, tokens, addresses, serials, photos, network captures and pairing details. Never test against a household system. No firmware, pairing, network edits, heating or brewing. See [security guidance](SECURITY.md).

Original project code is [MIT licensed](LICENSE). No upstream code is bundled. Follow the [source and licence notes](docs/RESEARCH.md) before reusing third-party work.

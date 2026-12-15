# Isolated lab guide

## Disposable MQTT check

Build a separate test image with Eclipse Mosquitto. The build downloads dependencies.
The test runs with loopback only, no external broker, no published ports and a temporary
certificate. A separate subscriber checks the exact payload and the Home Assistant decoder.
The broker exits after the test. No host credentials or mounted directories are needed.

```sh
docker build -f Dockerfile.lab -t smarter-reborn-lab .
docker run --rm --network none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=16m --cap-drop ALL smarter-reborn-lab
```

## Offline Docker preview

From the repository root on a disposable Docker host with Compose v2, run the following.

```sh
docker compose config --quiet
docker compose build
docker compose run --rm simulator
```

The build needs access to a Python base image unless already cached. The running simulator has networking disabled, no ports, a read-only filesystem and a non-root user. Stop with Ctrl+C. On a spare Umbrel development host with Compose available, use the same project directory and commands. This is a standalone Compose project, not an Umbrel App Store package. Do not edit Umbrel system files or join existing application networks.

## Optional MQTT path

Use only a disposable broker with TLS and trusted certificates. Do not point this preview at a household broker. Use a dedicated publisher allowed to write only the topic below and a separate subscriber allowed to read it. Never use a Smarter login.

| Setting | Meaning |
| --- | --- |
| SR_HOST | Test broker DNS hostname matching its certificate, no URL scheme or credentials |
| SR_PORT | TLS port, default 8883 |
| SR_USER_FILE and SR_PASSWORD_FILE | Absolute paths to separate one-line files outside the repository. Both required for MQTT Compose. Both omitted only for anonymous TLS in Python |
| SR_CA_FILE | Optional CA bundle path in Python. The Compose example uses the image's default trust store |

Set these variables in the lab environment. Keep file contents out of environment variables and command arguments. Ensure only the required user can read them. For Compose, the secret mounts must be readable by UID 10001. Do not loosen host permissions to make this work.

Choose one publisher. For a single message run `python -m smarter_reborn --mqtt`. For a container use the standalone file below. This opt-in file allows outbound networking on an isolated Compose project and exposes no listener.

```sh
docker compose -f compose.mqtt.yaml config --quiet
docker compose -f compose.mqtt.yaml run --rm --build publisher
```

**Wire contract** — one non-retained QoS 1 JSON message on `smarter_reborn/simulation/v1/state` per sample. MQTT 3.1.1 clean session, new TLS connection each cycle. Only one producer per broker. No discovery, subscriptions by the publisher, offline queue or retransmission across sessions. A failed sample is discarded. Loop mode tries a fresh sample after 15 seconds. One-shot mode exits 1 on publish failure. Acknowledgement confirms broker receipt only.

Inspect the current format with the offline CLI. The top-level keys are version (1), simulated (true), sent (Unix seconds) and devices (see [matrix](COMPATIBILITY.md)). Receivers require synchronised clocks. They reject retained messages, duplicates, malformed or incomplete known fields, samples 60 seconds old and timestamps over 5 seconds ahead. Unknown fields are ignored. The simulation flag is a label, not authentication.

## Home Assistant development instance only

1. Use a clean disposable instance already configured with MQTT on the same test broker. Do not install on production.
2. Before starting that instance, copy the entire `custom_components/smarter_reborn` directory under its configuration directory's `custom_components` folder.
3. Start the test instance. In Settings → Devices & services → Add integration, select **Smarter Reborn Simulator** and confirm.
4. Start the test publisher. Expect three simulated devices and six sensors within one cycle. Stop publishing and check that readings become unavailable 60 seconds after their sample timestamp. Remove the integration from the test instance to unload its subscriptions.

This procedure is a proposed acceptance test. No real HA installation was exercised. Do not attach automations to simulated sensors. See the [sensor API](https://developers.home-assistant.io/docs/core/entity/sensor/) and [MQTT client interface](https://github.com/home-assistant/core/blob/dev/homeassistant/components/mqtt/client.py).

> Historical development notes. Local details removed. See the repository README before using any scripts.

# OpenBlinkUp Hardware Wiring & Installation Guide (Experimental)

## Scope
Prototype guide for a **second ESP32** optical LED transmitter. This is for bench testing only.
**Do not flash or modify the existing ESP32 bridge at <local-address>.**  
**Do not dismantle appliances or modify heating safety controls.**

## What you need
- 1x spare ESP32 dev board (second ESP32, not the bridge)
- 1x high-brightness LED (red/green/white as available; start with visible LED for bench)
- 1x resistor (typically 100–330Ω for indicator LED; calculate for your LED/current)
- Optional: NPN MOSFET/transistor driver for higher LED current
- Breadboard + jumper wires
- USB power/data cable

## Wiring (simple low-current bench)
1. ESP32 `GND` -> LED cathode (through circuit return).
2. ESP32 `GPIO2` (default in prototype) -> resistor -> LED anode.
3. Ensure common ground.

For brighter output (recommended for optical sensor tests), use a transistor/MOSFET driver:
- GPIO -> gate/base resistor -> MOSFET/transistor
- LED + resistor from 5V/3V3 appropriate supply to driver
- Common GND with ESP32

## Firmware (source only)
- Location: `esp32/src/main.cpp`, `esp32/platformio.ini`
- Configure: `LED_PIN`, `FRAME_MS`, `USE_TRILEVEL`, and `FRAME_BYTES`.
- Generate frame bytes (dummy credentials only) with:
  ```bash
  cd <workspace>/openblinkup
  /tmp/py/python/bin/python3 -m openblinkup.cli encode --ssid LAB_TEST_SSID_24G --password LAB_TEST_PASSWORD_NOT_REAL --dummy-token --mode binary --frame-ms 33 --no-symbols
  ```
- Copy `frame_hex` into `FRAME_BYTES` (C byte array).

## Install/build (requires approval before flashing)
```bash
# on a machine with PlatformIO
cd <workspace>/openblinkup/esp32
pio run -e esp32dev
# ONLY after explicit approval and ONLY to spare ESP32:
pio run -e esp32dev -t upload
```

## Bench test procedure (safe)
1. Use dummy credentials only. No real Wi-Fi passwords. No real enrollment tokens.
2. Place LED facing a phototransistor/receiver test circuit (bench), not a real appliance.
3. Power ESP32; firmware waits 2s then transmits once.
4. Capture waveform/brightness timing with photodiode+scope/logic analyzer if available.
5. Record timing, symbol rate, and decode observations in docs.

## Approval gates (required)
- **Request approval before flashing any ESP32 hardware.**
- **Request approval before transmitting provisioning information to a real appliance.**
- Never transmit real Wi-Fi credentials during initial tests. Never fabricate enrollment tokens.

## Known limitations
- Current prototype uses a simple on/off (or PWM placeholder) mapping; not verified against Electric Imp receiver timing.
- No closed-loop optical feedback from appliance sensor.
- Real appliance provisioning also depends on manufacturer-controlled enrollment/cloud activation.

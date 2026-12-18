# ESP32 Optical LED Transmitter Prototype (EXPERIMENTAL, NOT FLASHED)

This is **source-only** prototype code for an ESP32 driving an LED to emit BlinkUp-style optical frames.

## Safety / status
- **NOT flashed** to any device. Existing ESP32 firmware/hardware preserved.
- No Wi-Fi credentials or enrollment tokens embedded.
- Experimental mapping only; **not verified compatible** with Electric Imp/Smarter devices.
- Do not use near real appliances unless you understand the risks; do not attempt to bypass cloud ownership/auth.

## Hardware concept (for future bench test only)
- ESP32 GPIO -> resistor -> LED (or MOSFET driver) pointing at phototransistor circuit.
- Use a current-limiting resistor appropriate for LED.
- No mains wiring. No appliance disassembly.

## Build (when explicitly approved)
- PlatformIO/Arduino framework.
- Configure GPIO pin and timing in `src/main.cpp`.
- Flash only to a spare ESP32 dev board, never to the existing bridge at <local-address>.

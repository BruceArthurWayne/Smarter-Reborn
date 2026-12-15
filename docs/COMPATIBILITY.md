# Device compatibility

All values are invented test data. “Simulated” describes local software coverage only. No radio, cloud, LAN or physical compatibility has been verified.

| Target | Fields in the simulator | Evidence for stock devices | Missing evidence |
| --- | --- | --- | --- |
| iKettle 3.0 (SMKET01, requested identifier) | water_c, on_base | Archived V3 integration reported temperature and presence | Exact variant, working status path, current regional service |
| Smarter Coffee 2nd Generation | cups_available, carafe_present | Manufacturer lists the same generation of app as iKettle 3 | Model-specific field semantics and read interface |
| Smarter FridgeCam | battery_pct, frame_count | Support documents Wi-Fi snapshots | Transport, image access and metadata API. No images collected |

Each target emits two metrics to the same simulation topic. The component converts booleans to yes/no text. Frame count is the simulation step, reset to zero on restart. Cup count does not indicate that a brew took place. Appliance names never identify a real household device.

## Apple Home

Home Assistant's [HomeKit Bridge mapping](https://www.home-assistant.io/integrations/homekit/#supported-integrations) makes the simulated water sensor a candidate because it has the temperature device class and °C units. It may look like ambient temperature in Apple Home. Keep it out of climate automations. No standalone mapping is claimed for cup count, text states, battery or frame count. A counter cannot provide camera video. No pairing, native HomeKit, Home Key or Matter support has been tested.

[Evidence and limitations](RESEARCH.md)

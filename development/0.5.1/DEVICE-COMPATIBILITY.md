# Device compatibility and options

| Model | Actual evidence | Next discriminating observation | Unsupported today |
|---|---|---|---|
| SMKET01 · iKettle 3 | Listed in app; historical hardware record; saved address replied, identity currently unconfirmed | Current matching lease and an independently advancing temperature or water timestamp through an authorised source | Live temperature, level, boil, keep warm and completion |
| SMC01 · Coffee 2 | Absent from app, provisioning failed, prior other-account warning, no confirmed address | Compare labelled hardware with AP association and DHCP separately. If present, seek vendor confirmation of account ownership and delivery. | Brew, grinder, settings, water, warming, completion and verified enrolment |
| SFC01 · FridgeCam | Listed, no confirmed address or current image. [Manufacturer](https://www.smarter.am/products/smarter-fridgecam) describes the latest snapshot. | Existing association history and a newer authorised image with original capture timestamp | Original retrieval, HA image, battery, door and temperature data |

## Recovery options

| Class | Option | Boundary |
|---|---|---|
| A · software now | Python address checks, passive announcements, local record correlation, cloud transport and platform status, manual local still import | Manual image import is separate from camera capture. Simulations cannot prove operation. |
| A · software now | Existing MQTT and HA address presence plumbing | Broker/HA deployment not verified. A ping represents an address. Keep simulated values out of automations. |
| B · development | Authenticated read-only bridge association or router lease connector, HA history adapter, timestamp and stale-data checks | Requires a documented interface, local authorisation, testing and private credential handling. No default login attempts. |
| B · development | Private local still archive and HA image adapter | Useful only once an authorised image source exists. Browser import alone has no original capture time. |
| C · manufacturer | Production ownership release, supported BlinkUp, vendor API, cloud account repair or replacement agent | Requires product-level cooperation. Confirm device variants individually. |
| D · additional hardware | ESPHome/ESP32 replacement controllers for the kettle | Published hardware experiments change electronics, violate this project's stock-hardware requirement and require independent safety review. No work performed. |
| E · unverified | Stock LAN controls via earlier protocols, direct MQTT from appliances, replacement cloud by redirection, FridgeCam video stream | No exact-model evidence. No guessed commands or traffic redirection. |

The existing ESP32 bridge could help with association history, signal quality and DHCP if it is actually serving the device and has a supported read-only endpoint. Its Digest challenge proves only that its web interface answered. It cannot confer vendor authority or make unmodified firmware accept a replacement service.

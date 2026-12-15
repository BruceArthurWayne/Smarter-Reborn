"""Read-only MQTT sensors. No service handlers or command topics."""
import time
from homeassistant.components import mqtt
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.event import async_call_later
from . import DOMAIN
from .protocol import FIELDS, TOPIC, TTL, decode


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(SimSensor(device, key) for device, key, _ in FIELDS)


class SimSensor(SensorEntity):
    _attr_should_poll = False
    _attr_available = False
    _attr_has_entity_name = True
    _cancel = None
    _last = 0

    def __init__(self, device, key):
        self.device, self.key = device, key
        self._attr_unique_id = f"simulation_{device}_{key}"
        self._attr_device_info = {"identifiers": {(DOMAIN, "simulation_" + device)},
                                  "name": "Simulated " + device.title()}
        self._attr_name = {"water_c": "Water temperature", "battery_pct": "Battery",
                           "on_base": "On base", "carafe_present": "Carafe present",
                           "cups_available": "Cups available", "frame_count": "Frame count"}[key]
        if key == "water_c":
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = "°C"
        elif key == "battery_pct":
            self._attr_device_class = SensorDeviceClass.BATTERY
            self._attr_native_unit_of_measurement = "%"

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(await mqtt.async_subscribe(self.hass, TOPIC, self.receive, qos=1))
        self.async_on_remove(self.cancel_expiry)

    @callback
    def cancel_expiry(self):
        if self._cancel:
            self._cancel()
            self._cancel = None

    @callback
    def receive(self, message):
        if message.retain:
            return
        data = decode(message.payload)
        if data is None or data["sent"] <= self._last:
            return
        self._last = data["sent"]
        value = data["devices"][self.device][self.key]
        if isinstance(value, bool):
            value = "yes" if value else "no"
        self._attr_native_value = value
        self._attr_available = True
        self.cancel_expiry()
        self._cancel = async_call_later(self.hass, max(0, self._last + TTL - time.time()),
                                        self.expire)
        self.async_write_ha_state()

    @callback
    def expire(self, now):
        self._cancel = None
        self._attr_available = False
        self.async_write_ha_state()

"""Sensors for Smarter Reborn."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SmarterRebornCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: SmarterRebornCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = []
    for device_id in coordinator.data.get("devices", {}).keys():
        entities.append(SmarterRebornStatusSensor(coordinator, device_id, "wifi_status", "WiFi Status"))
        entities.append(SmarterRebornStatusSensor(coordinator, device_id, "cloud_status", "Cloud Status"))
        entities.append(SmarterRebornStatusSensor(coordinator, device_id, "last_seen", "Last Seen"))
    async_add_entities(entities)


class SmarterRebornStatusSensor(CoordinatorEntity[SmarterRebornCoordinator], SensorEntity):
    def __init__(self, coordinator: SmarterRebornCoordinator, device_id: str, key: str, label: str) -> None:
        super().__init__(coordinator)
        self.device_id = device_id
        self.key = key
        self._attr_name = f"{coordinator.data['devices'][device_id].name} {label}"
        self._attr_unique_id = f"{DOMAIN}_{device_id}_{key}"
        self._attr_device_info = {"identifiers": {(DOMAIN, device_id)},
                                  "name": coordinator.data["devices"][device_id].name,
                                  "manufacturer": "Smarter"}

    @property
    def native_value(self):
        dev = self.coordinator.data["devices"][self.device_id]
        return getattr(dev, self.key)

    @property
    def extra_state_attributes(self):
        dev = self.coordinator.data["devices"][self.device_id]
        return {
            "capabilities": dev.capabilities,
            "internet_status": dev.internet_status,
            "auth_status": dev.auth_status,
        }

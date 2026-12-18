"""Binary sensors for Smarter Reborn."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SmarterRebornCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: SmarterRebornCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [SmarterRebornOnlineBinarySensor(coordinator, device_id) for device_id in coordinator.data.get("devices", {}).keys()]
    async_add_entities(entities)


class SmarterRebornOnlineBinarySensor(CoordinatorEntity[SmarterRebornCoordinator], BinarySensorEntity):
    def __init__(self, coordinator: SmarterRebornCoordinator, device_id: str) -> None:
        super().__init__(coordinator)
        self.device_id = device_id
        self._attr_name = f"{coordinator.data['devices'][device_id].name} LAN Presence"
        self._attr_unique_id = f"{DOMAIN}_{device_id}_lan_presence"
        self._attr_device_class = "connectivity"
        self._attr_device_info = {"identifiers": {(DOMAIN, device_id)},
                                  "name": coordinator.data["devices"][device_id].name,
                                  "manufacturer": "Smarter"}

    @property
    def is_on(self) -> bool | None:
        status = self.coordinator.data['devices'][self.device_id].wifi_status
        return {'verified': True, 'failed': False}.get(status)

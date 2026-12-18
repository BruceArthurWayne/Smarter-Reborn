"""Smarter Reborn integration (diagnostics-first, read-only)."""
from __future__ import annotations

import logging
from .const import DOMAIN

try:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.const import Platform
    from .coordinator import SmarterRebornCoordinator
    PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]
except ModuleNotFoundError as exc:  # standalone tests without Home Assistant
    if exc.name != "homeassistant":
        raise
    ConfigEntry = object  # type: ignore
    HomeAssistant = object  # type: ignore
    Platform = None  # type: ignore
    SmarterRebornCoordinator = None  # type: ignore
    PLATFORMS = []

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Smarter Reborn from a config entry."""
    coordinator = SmarterRebornCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok

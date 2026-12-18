"""Diagnostics export for Home Assistant (redacts secrets)."""
from __future__ import annotations
from typing import Any
try:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
except Exception:
    ConfigEntry = object  # type: ignore
    HomeAssistant = object  # type: ignore

from .const import DOMAIN

REDACT_KEYS = {"password", "token", "secret", "psk", "authorization", "refresh_token"}


def _redact(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: ("**REDACTED**" if any(r in k.lower() for r in REDACT_KEYS) else _redact(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_redact(v) for v in obj]
    return obj


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    coord = hass.data[DOMAIN][entry.entry_id]
    data = coord.data or {}
    devices = list(data.get('devices', {}).values())
    return {'device_count': len(devices),
            'address_replies': sum(dev.wifi_status == 'verified' for dev in devices),
            'update_success': bool(coord.last_update_success)}

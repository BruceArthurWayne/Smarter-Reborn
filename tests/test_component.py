"""Exercise listener lifetime using a minimal HA test double."""
from importlib import import_module
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch
from smarter_reborn.models import snapshot


class Entity:
    hass = object()

    async def async_added_to_hass(self):
        self.removals = []
        self.async_on_remove = self.removals.append
        self.async_write_ha_state = Mock()


class TestListener(unittest.IsolatedAsyncioTestCase):
    async def test_lifecycle(self):
        unsubscribe = Mock()
        subscribe = AsyncMock(return_value=unsubscribe)
        later = Mock()
        modules = {
            "homeassistant": Mock(),
            "homeassistant.components": SimpleNamespace(mqtt=SimpleNamespace(async_subscribe=subscribe)),
            "homeassistant.components.sensor": SimpleNamespace(SensorDeviceClass=Mock(), SensorEntity=Entity),
            "homeassistant.core": SimpleNamespace(callback=lambda fn: fn),
            "homeassistant.helpers.event": SimpleNamespace(async_call_later=later),
        }
        with patch.dict("sys.modules", modules):
            component = import_module("custom_components.smarter_reborn.sensor")
            sensors = []
            await component.async_setup_entry(None, None, sensors.extend)
            self.assertEqual(len(sensors), 6)
            for sensor in sensors:
                await sensor.async_added_to_hass()
                self.assertFalse(sensor._attr_available)
                msg = SimpleNamespace(payload=snapshot(0), retain=True)
                sensor.receive(msg)
                self.assertFalse(sensor._attr_available)
                msg.retain = False
                sensor.receive(msg)
                sensor.receive(msg)
                sensor.async_write_ha_state.assert_called_once()
                self.assertTrue(sensor._attr_available)
                later.call_args.args[2](None)
                self.assertFalse(sensor._attr_available)
                for remove in sensor.removals:
                    remove()
            self.assertEqual(unsubscribe.call_count, 6)

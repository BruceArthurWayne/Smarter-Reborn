import asyncio
from types import SimpleNamespace
from custom_components.smarter_reborn.targets import validate
from custom_components.smarter_reborn.const import DOMAIN
from custom_components.smarter_reborn.diagnostics import async_get_config_entry_diagnostics


def test_reject_nonlocal_targets():
    for address in ("example.org", "127.0.0.1", "8.8.8.8", "https://example.org"):
        try:
            validate({"coffee_smc01":address})
        except ValueError:
            continue
        raise AssertionError("Unexpected target accepted")
    assert validate({"coffee_smc01":"", "password":"synthetic"}) == {}


def test_diagnostics_only_export_counts():
    entry = SimpleNamespace(entry_id="synthetic", data={"password":"hidden"})
    device = SimpleNamespace(wifi_status="verified", mac="hidden")
    coord = SimpleNamespace(data={"devices":{"hidden":device}},last_update_success=True)
    hass = SimpleNamespace(data={DOMAIN:{entry.entry_id:coord}})
    result = asyncio.run(async_get_config_entry_diagnostics(hass,entry))
    assert result == {"device_count":1,"address_replies":1,"update_success":True}

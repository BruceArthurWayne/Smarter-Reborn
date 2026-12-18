"""Read-only monitoring. No vendor, router or broker credentials needed."""
try:
    import probatio as vol
except ImportError:  # Earlier Home Assistant releases
    import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from .const import DOMAIN, KNOWN_TARGETS
from .targets import validate


def schema(values):
    return vol.Schema({vol.Optional(key, default=values.get(key, "")): str for key in KNOWN_TARGETS})


class SmarterRebornConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        errors = {}
        if user_input is not None:
            try:
                data = validate(user_input)
                if not data:
                    raise ValueError
                return self.async_create_entry(title="Smarter Reborn", data=data)
            except ValueError:
                errors["base"] = "invalid_address"
        return self.async_show_form(step_id="user", data_schema=schema(user_input or {}), errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options(config_entry)


class Options(config_entries.OptionsFlow):
    def __init__(self, entry):
        self._entry = entry

    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                selected = validate(user_input)
                data = {**self._entry.options, **{key: selected.get(key, "") for key in KNOWN_TARGETS}}
                return self.async_create_entry(title="", data=data)
            except ValueError:
                errors["base"] = "invalid_address"
        values = user_input or {**self._entry.data, **self._entry.options}
        return self.async_show_form(step_id="init", data_schema=schema(values), errors=errors)

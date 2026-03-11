"""Config flow for Biqu Panda RGB Controller."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .client import validate_connection
from .const import CONF_HOST, DOMAIN

DATA_SCHEMA = vol.Schema({vol.Required(CONF_HOST): str})


class BiquPandaRgbConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Biqu Panda RGB Controller."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST]

            self._async_abort_entries_match({CONF_HOST: host})

            if await validate_connection(host):
                return self.async_create_entry(
                    title=f"Panda RGB ({host})",
                    data={CONF_HOST: host},
                )
            errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=DATA_SCHEMA,
            errors=errors,
        )

"""Config flow: solo il nome dell'impianto.

Tutta la configurazione (sensori, tabella, aree, switch) si fa dalla vista Admin
della dashboard Quench, attraverso l'API websocket in websocket.py.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import DEFAULT_NAME, DOMAIN, ENTRY_VERSION, SUBENTRY_AREA
from .validation import PLANT_DEFAULTS


class QuenchConfigFlow(ConfigFlow, domain=DOMAIN):
    """Creazione dell'impianto: basta il nome."""

    VERSION = ENTRY_VERSION

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title=user_input[CONF_NAME], data={}, options=dict(PLANT_DEFAULTS)
            )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_NAME, default=DEFAULT_NAME): selector.TextSelector()}
            ),
        )

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_AREA: AreaSubentryFlow}


class AreaSubentryFlow(ConfigSubentryFlow):
    """Le aree si gestiscono dalla dashboard: qui si rimanda lì."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        return self.async_abort(reason="use_dashboard")

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        return self.async_abort(reason="use_dashboard")

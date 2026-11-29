"""Config flow: impianto (entry) + aree (subentry)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_AREA_TABLE,
    CONF_BASE_VALUE,
    CONF_FLOW_RATE,
    CONF_MAX_DURATION,
    CONF_MIN_DURATION,
    CONF_RAIN_24H_SENSOR,
    CONF_RAIN_SENSOR,
    CONF_RAIN_SKIP,
    CONF_RAIN_WEEK_SENSOR,
    CONF_RUNS_PER_WEEK,
    CONF_SWITCH_MODE,
    CONF_SWITCHES,
    CONF_TABLE_OUTPUT,
    CONF_TEMP_REFERENCE,
    CONF_TEMP_SENSOR,
    CONF_TEMP_TABLE,
    CONF_UNIT,
    CONF_WEATHER,
    DEFAULT_MAX_DURATION,
    DEFAULT_MIN_DURATION,
    DEFAULT_NAME,
    DEFAULT_RAIN_SKIP,
    DOMAIN,
    MODE_SERIAL,
    OUTPUT_MM_WEEK,
    OUTPUT_MULTIPLIER,
    SUBENTRY_AREA,
    SWITCH_MODES,
    TABLE_OUTPUTS,
    TEMP_REF_MEAN_3D,
    TEMP_REFERENCES,
    UNIT_MIN,
    UNIT_MM,
    UNITS,
)
from .table import TableError, format_table, parse_table

DEFAULT_TABLE = "10: 0\n18: 10\n24: 20\n30: 30"


# ---------------------------------------------------------------- schemi


def _plant_schema(include_name: bool) -> vol.Schema:
    fields: dict[Any, Any] = {}
    if include_name:
        fields[vol.Required(CONF_NAME, default=DEFAULT_NAME)] = selector.TextSelector()
    fields.update(
        {
            vol.Required(CONF_TEMP_SENSOR): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="temperature")
            ),
            vol.Required(CONF_RAIN_SENSOR): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="precipitation")
            ),
            vol.Optional(CONF_RAIN_24H_SENSOR): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="precipitation")
            ),
            vol.Optional(CONF_RAIN_WEEK_SENSOR): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="precipitation")
            ),
            vol.Optional(CONF_WEATHER): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="weather")
            ),
            vol.Required(CONF_RAIN_SKIP, default=DEFAULT_RAIN_SKIP): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=100, step=0.5, unit_of_measurement="mm",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(CONF_TEMP_REFERENCE, default=TEMP_REF_MEAN_3D): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=TEMP_REFERENCES,
                    translation_key=CONF_TEMP_REFERENCE,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(CONF_TABLE_OUTPUT, default=OUTPUT_MM_WEEK): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=TABLE_OUTPUTS,
                    translation_key=CONF_TABLE_OUTPUT,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(CONF_TEMP_TABLE, default=DEFAULT_TABLE): selector.TextSelector(
                selector.TextSelectorConfig(multiline=True)
            ),
        }
    )
    return vol.Schema(fields)


def _validate_plant(user_input: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Normalizza la tabella. Restituisce (dati, errori)."""
    errors: dict[str, str] = {}
    data = dict(user_input)
    try:
        data[CONF_TEMP_TABLE] = format_table(parse_table(user_input[CONF_TEMP_TABLE]))
    except TableError as err:
        errors[CONF_TEMP_TABLE] = str(err)
    return data, errors


def _area_schema() -> vol.Schema:
    minutes = selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=1, max=240, step=1, unit_of_measurement="min",
            mode=selector.NumberSelectorMode.BOX,
        )
    )
    return vol.Schema(
        {
            vol.Required(CONF_NAME): selector.TextSelector(),
            vol.Required(CONF_SWITCHES): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="switch", multiple=True)
            ),
            vol.Required(CONF_SWITCH_MODE, default=MODE_SERIAL): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=SWITCH_MODES,
                    translation_key=CONF_SWITCH_MODE,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Required(CONF_UNIT, default=UNIT_MM): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=UNITS,
                    translation_key=CONF_UNIT,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Optional(CONF_FLOW_RATE): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0.1, max=200, step=0.1, unit_of_measurement="mm/h",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Optional(CONF_BASE_VALUE): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=1000, step=0.5, mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Optional(CONF_AREA_TABLE): selector.TextSelector(
                selector.TextSelectorConfig(multiline=True)
            ),
            vol.Optional(CONF_RUNS_PER_WEEK): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1, max=28, step=1, mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(CONF_MIN_DURATION, default=DEFAULT_MIN_DURATION): minutes,
            vol.Required(CONF_MAX_DURATION, default=DEFAULT_MAX_DURATION): minutes,
        }
    )


def _validate_area(
    entry: ConfigEntry,
    user_input: dict[str, Any],
    current_subentry_id: str | None,
) -> dict[str, str]:
    errors: dict[str, str] = {}
    plant = {**entry.data, **entry.options}
    output = plant.get(CONF_TABLE_OUTPUT)
    unit = user_input[CONF_UNIT]
    rate = user_input.get(CONF_FLOW_RATE)

    if not user_input.get(CONF_SWITCHES):
        errors[CONF_SWITCHES] = "no_switches"

    # Serve la portata quando l'area lavora in mm (per sapere quanti minuti
    # tenere aperto) o quando tabella e area parlano unità diverse.
    own_table = bool((user_input.get(CONF_AREA_TABLE) or "").strip())
    if own_table:
        try:
            user_input[CONF_AREA_TABLE] = format_table(parse_table(user_input[CONF_AREA_TABLE]))
        except TableError as err:
            errors[CONF_AREA_TABLE] = str(err)

    # Con una tabella propria il fabbisogno è già nell'unità dell'area.
    needs_rate = unit == UNIT_MM or (
        not own_table and output == OUTPUT_MM_WEEK and unit == UNIT_MIN
    )
    if needs_rate and not rate:
        errors[CONF_FLOW_RATE] = "flow_rate_required"

    if not own_table and output == OUTPUT_MULTIPLIER and not user_input.get(CONF_BASE_VALUE):
        errors[CONF_BASE_VALUE] = "base_value_required"

    if user_input[CONF_MIN_DURATION] >= user_input[CONF_MAX_DURATION]:
        errors[CONF_MIN_DURATION] = "min_over_max"

    # Uno switch appartiene a una sola area.
    used: set[str] = set()
    for sub_id, sub in entry.subentries.items():
        if sub.subentry_type == SUBENTRY_AREA and sub_id != current_subentry_id:
            used.update(sub.data.get(CONF_SWITCHES, []))
    if used.intersection(user_input.get(CONF_SWITCHES, [])):
        errors[CONF_SWITCHES] = "switch_in_use"

    return errors


# ---------------------------------------------------------------- flussi


class QuenchConfigFlow(ConfigFlow, domain=DOMAIN):
    """Creazione dell'impianto."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data, errors = _validate_plant(user_input)
            if not errors:
                name = data.pop(CONF_NAME)
                return self.async_create_entry(title=name, data={}, options=data)

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(_plant_schema(True), user_input),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return QuenchOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_AREA: AreaSubentryFlow}


class QuenchOptionsFlow(OptionsFlow):
    """Modifica sensori e tabella dell'impianto."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data, errors = _validate_plant(user_input)
            if not errors:
                return self.async_create_entry(data=data)

        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                _plant_schema(False), user_input or dict(self.config_entry.options)
            ),
            errors=errors,
        )


class AreaSubentryFlow(ConfigSubentryFlow):
    """Aggiunta e modifica di un'area."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        entry = self._get_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_area(entry, user_input, None)
            if not errors:
                data = dict(user_input)
                title = data.pop(CONF_NAME)
                return self.async_create_entry(title=title, data=data)

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(_area_schema(), user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_area(entry, user_input, subentry.subentry_id)
            if not errors:
                data = dict(user_input)
                title = data.pop(CONF_NAME)
                return self.async_update_and_abort(entry, subentry, title=title, data=data)

        suggested = user_input or {CONF_NAME: subentry.title, **subentry.data}
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(_area_schema(), suggested),
            errors=errors,
        )

"""Validazione della configurazione, condivisa da config flow e API della dashboard."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry

from .const import (
    CONF_AREA_TABLE,
    CONF_BASE_VALUE,
    CONF_DAYS,
    CONF_FLOW_RATE,
    CONF_LANGUAGE,
    CONF_MAX_DURATION,
    CONF_MIN_DURATION,
    CONF_MODE,
    CONF_RAIN_24H_SENSOR,
    CONF_RAIN_SENSOR,
    CONF_RAIN_SKIP,
    CONF_RAIN_WEEK_SENSOR,
    CONF_RUNS_PER_WEEK,
    CONF_SWITCH_MODE,
    CONF_SWITCHES,
    CONF_TABLE_OUTPUT,
    CONF_RAIN_WINDOW,
    CONF_TEMP_REFERENCE,
    RAIN_WINDOW_WEEK,
    RAIN_WINDOWS,
    CONF_TEMP_SENSOR,
    CONF_TEMP_TABLE,
    CONF_TIMES,
    CONF_UNIT,
    CONF_WEATHER,
    DEFAULT_MAX_DURATION,
    DEFAULT_MIN_DURATION,
    AREA_MODES,
    DEFAULT_RAIN_SKIP,
    LANGUAGES,
    MODE_SHADOW,
    WEEKDAYS,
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
from .schedule import normalize_times
from .table import TableError, format_table, parse_table

DEFAULT_TABLE = "10: 0\n18: 10\n24: 20\n30: 30"

PLANT_DEFAULTS: dict[str, Any] = {
    CONF_LANGUAGE: "auto",
    CONF_RAIN_SKIP: DEFAULT_RAIN_SKIP,
    CONF_TEMP_REFERENCE: TEMP_REF_MEAN_3D,
    CONF_RAIN_WINDOW: RAIN_WINDOW_WEEK,
    CONF_TABLE_OUTPUT: OUTPUT_MM_WEEK,
    CONF_TEMP_TABLE: DEFAULT_TABLE,
}

AREA_DEFAULTS: dict[str, Any] = {
    CONF_SWITCHES: [],
    CONF_MODE: MODE_SHADOW,
    CONF_DAYS: [],
    CONF_TIMES: [],
    CONF_SWITCH_MODE: MODE_SERIAL,
    CONF_UNIT: UNIT_MM,
    CONF_MIN_DURATION: DEFAULT_MIN_DURATION,
    CONF_MAX_DURATION: DEFAULT_MAX_DURATION,
}

_PLANT_ENTITIES = (
    CONF_TEMP_SENSOR, CONF_RAIN_SENSOR, CONF_RAIN_24H_SENSOR, CONF_RAIN_WEEK_SENSOR, CONF_WEATHER,
)
_OPTIONAL_NUMBERS = (CONF_FLOW_RATE, CONF_BASE_VALUE, CONF_RUNS_PER_WEEK)


def _num(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def validate_plant(user_input: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Pulisce e valida le opzioni dell'impianto. Restituisce (dati, errori)."""
    errors: dict[str, str] = {}
    data: dict[str, Any] = {}

    for key in _PLANT_ENTITIES:
        if value := (user_input.get(key) or "").strip():
            data[key] = value
    if CONF_TEMP_SENSOR not in data:
        errors[CONF_TEMP_SENSOR] = "required"
    if CONF_RAIN_SENSOR not in data and CONF_RAIN_WEEK_SENSOR not in data:
        errors[CONF_RAIN_SENSOR] = "rain_required"

    threshold = _num(user_input.get(CONF_RAIN_SKIP, DEFAULT_RAIN_SKIP))
    if threshold is None or threshold < 0:
        errors[CONF_RAIN_SKIP] = "invalid_number"
    else:
        data[CONF_RAIN_SKIP] = threshold

    reference = user_input.get(CONF_TEMP_REFERENCE, TEMP_REF_MEAN_3D)
    if reference not in TEMP_REFERENCES:
        errors[CONF_TEMP_REFERENCE] = "invalid_choice"
    data[CONF_TEMP_REFERENCE] = reference

    window = user_input.get(CONF_RAIN_WINDOW, RAIN_WINDOW_WEEK)
    if window not in RAIN_WINDOWS:
        errors[CONF_RAIN_WINDOW] = "invalid_choice"
    data[CONF_RAIN_WINDOW] = window

    language = user_input.get(CONF_LANGUAGE, "auto")
    if language not in LANGUAGES:
        errors[CONF_LANGUAGE] = "invalid_choice"
    data[CONF_LANGUAGE] = language

    output = user_input.get(CONF_TABLE_OUTPUT, OUTPUT_MM_WEEK)
    if output not in TABLE_OUTPUTS:
        errors[CONF_TABLE_OUTPUT] = "invalid_choice"
    data[CONF_TABLE_OUTPUT] = output

    try:
        data[CONF_TEMP_TABLE] = format_table(parse_table(user_input.get(CONF_TEMP_TABLE, "")))
    except TableError as err:
        errors[CONF_TEMP_TABLE] = str(err)

    return data, errors


def validate_area(
    entry: ConfigEntry,
    user_input: dict[str, Any],
    current_subentry_id: str | None,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Pulisce e valida un'area. Restituisce (dati, errori)."""
    errors: dict[str, str] = {}
    plant = {**entry.data, **entry.options}
    output = plant.get(CONF_TABLE_OUTPUT, OUTPUT_MM_WEEK)

    data: dict[str, Any] = {
        CONF_SWITCHES: [s for s in user_input.get(CONF_SWITCHES) or [] if s],
        CONF_SWITCH_MODE: user_input.get(CONF_SWITCH_MODE, MODE_SERIAL),
        CONF_UNIT: user_input.get(CONF_UNIT, UNIT_MM),
    }
    data[CONF_MODE] = user_input.get(CONF_MODE, MODE_SHADOW)
    if data[CONF_MODE] not in AREA_MODES:
        errors[CONF_MODE] = "invalid_choice"

    days = [d for d in WEEKDAYS if d in (user_input.get(CONF_DAYS) or [])]
    data[CONF_DAYS] = days
    try:
        data[CONF_TIMES] = normalize_times(user_input.get(CONF_TIMES) or [])
    except ValueError:
        errors[CONF_TIMES] = "invalid_time"
        data[CONF_TIMES] = []
    # In modalità attiva senza programma l'area non irrigherebbe mai da sola.
    if data[CONF_MODE] != MODE_SHADOW and not (days and data[CONF_TIMES]) and CONF_TIMES not in errors:
        errors[CONF_TIMES] = "schedule_required"
    if bool(days) != bool(data[CONF_TIMES]) and CONF_TIMES not in errors:
        errors[CONF_TIMES if days else CONF_DAYS] = "schedule_incomplete"

    if data[CONF_SWITCH_MODE] not in SWITCH_MODES:
        errors[CONF_SWITCH_MODE] = "invalid_choice"
    if data[CONF_UNIT] not in UNITS:
        errors[CONF_UNIT] = "invalid_choice"
    unit = data[CONF_UNIT]

    for key in _OPTIONAL_NUMBERS:
        value = _num(user_input.get(key))
        if value is not None:
            if value <= 0:
                errors[key] = "invalid_number"
            data[key] = int(value) if key == CONF_RUNS_PER_WEEK else value

    for key, default in ((CONF_MIN_DURATION, DEFAULT_MIN_DURATION), (CONF_MAX_DURATION, DEFAULT_MAX_DURATION)):
        value = _num(user_input.get(key, default))
        if value is None or value <= 0:
            errors[key] = "invalid_number"
        else:
            data[key] = value

    if not data[CONF_SWITCHES]:
        errors[CONF_SWITCHES] = "no_switches"

    own_table = bool((user_input.get(CONF_AREA_TABLE) or "").strip())
    if own_table:
        try:
            data[CONF_AREA_TABLE] = format_table(parse_table(user_input[CONF_AREA_TABLE]))
        except TableError as err:
            errors[CONF_AREA_TABLE] = str(err)

    # Serve la portata quando l'area lavora in mm (per sapere quanti minuti tenere
    # aperto) o quando la tabella dell'impianto dà mm e l'area ragiona in minuti.
    needs_rate = unit == UNIT_MM or (not own_table and output == OUTPUT_MM_WEEK and unit == UNIT_MIN)
    if needs_rate and CONF_FLOW_RATE not in data:
        errors[CONF_FLOW_RATE] = "flow_rate_required"

    if not own_table and output == OUTPUT_MULTIPLIER and CONF_BASE_VALUE not in data:
        errors[CONF_BASE_VALUE] = "base_value_required"

    if (
        CONF_MIN_DURATION in data and CONF_MAX_DURATION in data
        and data[CONF_MIN_DURATION] >= data[CONF_MAX_DURATION]
    ):
        errors[CONF_MIN_DURATION] = "min_over_max"

    # Uno switch appartiene a una sola area.
    used: set[str] = set()
    for sub_id, sub in entry.subentries.items():
        if sub.subentry_type == SUBENTRY_AREA and sub_id != current_subentry_id:
            used.update(sub.data.get(CONF_SWITCHES, []))
    if used.intersection(data[CONF_SWITCHES]):
        errors[CONF_SWITCHES] = "switch_in_use"

    return data, errors

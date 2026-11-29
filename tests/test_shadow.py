"""Modalità ombra: osservazione degli switch, pioggia, decisione."""

from __future__ import annotations

from datetime import timedelta

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.quench.const import DOMAIN

TEMP = "sensor.temp_out"
RAIN = "sensor.rain_day"
SWITCH = "switch.prato"

PLANT = {
    "name": "Irrigazione",
    "temperature_sensor": TEMP,
    "rain_sensor": RAIN,
    "rain_skip_threshold": 3,
    "temperature_reference": "mean_3d",
    "table_output": "mm_week",
    "temperature_table": "10: 0\n18: 10\n24: 20",
}
PRATO = {
    "name": "Prato",
    "switches": [SWITCH],
    "switch_mode": "serial",
    "unit": "mm",
    "flow_rate": 12.0,
    "min_duration": 2,
    "max_duration": 60,
}


async def _setup(hass: HomeAssistant):
    hass.states.async_set(TEMP, "25", {"unit_of_measurement": "°C", "device_class": "temperature"})
    hass.states.async_set(RAIN, "0", {"unit_of_measurement": "mm"})
    hass.states.async_set(SWITCH, "off")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    await hass.config_entries.flow.async_configure(result["flow_id"], PLANT)
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "area"), context={"source": config_entries.SOURCE_USER}
    )
    await hass.config_entries.subentries.async_configure(result["flow_id"], PRATO)
    await hass.async_block_till_done()
    return hass.config_entries.async_entries(DOMAIN)[0]


def _eid(hass, entry, key):
    reg = er.async_get(hass)
    for e in reg.entities.values():
        if e.config_entry_id == entry.entry_id and e.translation_key == key:
            return e.entity_id
    raise KeyError(key)


def _val(hass, entry, key):
    return hass.states.get(_eid(hass, entry, key)).state


async def test_decision_from_table(hass: HomeAssistant):
    entry = await _setup(hass)
    # 25 °C -> 20 mm/settimana; 20 mm a 12 mm/h = 100 min, tetto 60
    assert float(_val(hass, entry, "table_value")) == 20
    assert float(_val(hass, entry, "need")) == 20
    assert _val(hass, entry, "decision") == "run"
    assert float(_val(hass, entry, "next_run")) == 60
    assert float(_val(hass, entry, "coverage")) == 0


async def test_observes_real_run_without_switching(hass: HomeAssistant, freezer):
    calls = async_mock_service(hass, "switch", "turn_on")
    entry = await _setup(hass)

    hass.states.async_set(SWITCH, "on")
    await hass.async_block_till_done()
    assert _val(hass, entry, "status") == "running"
    # Al via del run reale Quench fotografa la sua decisione.
    assert float(_val(hass, entry, "compare_minutes")) == 60
    assert _val(hass, entry, "compare_reason") == "run"

    freezer.tick(timedelta(minutes=30))
    hass.states.async_set(SWITCH, "off")
    await hass.async_block_till_done()

    # 30 min a 12 mm/h = 6 mm
    assert float(_val(hass, entry, "week_total")) == 6
    assert float(_val(hass, entry, "last_run_minutes")) == 30
    assert float(_val(hass, entry, "residual")) == 14
    assert float(_val(hass, entry, "coverage")) == 30
    assert _val(hass, entry, "status") == "idle"
    assert calls == []


async def test_rain_accumulates_across_daily_reset(hass: HomeAssistant):
    entry = await _setup(hass)
    for value in ("2", "5"):
        hass.states.async_set(RAIN, value)
        await hass.async_block_till_done()
    hass.states.async_set(RAIN, "0")  # mezzanotte: il sensore giornaliero si azzera
    await hass.async_block_till_done()
    hass.states.async_set(RAIN, "3")
    await hass.async_block_till_done()

    assert float(_val(hass, entry, "rain_week")) == 8
    # 8 mm di pioggia su 20 di fabbisogno
    assert float(_val(hass, entry, "residual")) == 12


async def test_week_rollover_resets(hass: HomeAssistant, freezer):
    entry = await _setup(hass)
    runtime = entry.runtime_data
    runtime.area_state(next(iter(runtime.areas))).week_total = 10
    runtime.state.week_id = "1999-W01"
    runtime._roll_week()
    runtime.async_changed()
    await hass.async_block_till_done()
    assert float(_val(hass, entry, "week_total")) == 0


async def test_pause_days(hass: HomeAssistant):
    entry = await _setup(hass)
    pause = _eid(hass, entry, "pause_days")
    await hass.services.async_call(
        "number", "set_value", {"entity_id": pause, "value": 3}, blocking=True
    )
    assert float(hass.states.get(pause).state) == 3
    assert _val(hass, entry, "status") == "paused"
    assert _val(hass, entry, "decision") == "paused"


AREA_PRATO = {
    "name": "Prato NR",
    "switches": ["switch.prato_nr"],
    "switch_mode": "serial",
    "unit": "mm",
    "flow_rate": 10.0,
    "area_table": "-30: 15\n18: 20\n22: 30\n28: 40",
    "runs_per_week": 4,
    "min_duration": 5,
    "max_duration": 90,
}
AREA_AIUOLA = {
    "name": "Aiuola NR",
    "switches": ["switch.aiuola_nr"],
    "switch_mode": "serial",
    "unit": "min",
    "area_table": "-30: 15\n18: 30\n22: 45\n28: 45",
    "runs_per_week": 3,
    "min_duration": 2,
    "max_duration": 90,
}


async def _add(hass, entry, data):
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "area"), context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], data)
    assert result["type"] == "create_entry", result.get("errors")
    await hass.async_block_till_done()


def _area_val(hass, entry, area_title, key):
    reg = er.async_get(hass)
    sub_id = next(s for s, sub in entry.subentries.items() if sub.title == area_title)
    for e in reg.entities.values():
        if e.config_subentry_id == sub_id and e.translation_key == key:
            return hass.states.get(e.entity_id).state
    raise KeyError(key)


async def test_node_red_parity(hass: HomeAssistant):
    """Stessi numeri del flusso Node-RED a 25 °C."""
    entry = await _setup(hass)
    await _add(hass, entry, AREA_PRATO)
    await _add(hass, entry, AREA_AIUOLA)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    # Prato: 30 mm/sett, 4 erogazioni -> 7,5 mm -> 45 min a 10 mm/h
    assert float(_area_val(hass, entry, "Prato NR", "need")) == 30
    assert float(_area_val(hass, entry, "Prato NR", "next_run")) == 45
    # Aiuola: 45 min/sett, 3 erogazioni -> 15 min
    assert float(_area_val(hass, entry, "Aiuola NR", "need")) == 45
    assert float(_area_val(hass, entry, "Aiuola NR", "next_run")) == 15


async def test_recent_rain_skip(hass: HomeAssistant):
    entry = await _setup(hass)
    hass.states.async_set("sensor.rain_24h", "6")
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "rain_24h_sensor": "sensor.rain_24h"}
    )
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert _val(hass, entry, "decision") == "rain_recent"


async def test_weekly_rain_sensor(hass: HomeAssistant):
    entry = await _setup(hass)
    hass.states.async_set("sensor.rain_week", "52.9")
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "rain_week_sensor": "sensor.rain_week"}
    )
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert float(_val(hass, entry, "rain_week")) == 52.9
    assert _val(hass, entry, "decision") == "covered"

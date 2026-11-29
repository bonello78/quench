"""Modalità ombra: osservazione degli switch, pioggia, decisione."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant

from pytest_homeassistant_custom_component.common import async_mock_service

from .conftest import RAIN

SWITCH = "switch.prato"


async def test_decision_from_table(ready):
    q = ready
    # 25 °C -> 20 mm/settimana; 20 mm a 12 mm/h = 100 min, tetto 60
    assert float(q.val("table_value")) == 20
    assert float(q.val("need")) == 20
    assert q.val("decision") == "run"
    assert float(q.val("next_run")) == 60
    assert float(q.val("coverage")) == 0


async def test_observes_real_run_without_switching(ready, hass: HomeAssistant, freezer):
    q = ready
    calls = async_mock_service(hass, "switch", "turn_on")

    hass.states.async_set(SWITCH, "on")
    await hass.async_block_till_done()
    assert q.val("status") == "running"
    # Al via del run reale Quench fotografa la sua decisione.
    assert float(q.val("compare_minutes")) == 60
    assert q.val("compare_reason") == "run"

    freezer.tick(timedelta(minutes=30))
    hass.states.async_set(SWITCH, "off")
    await hass.async_block_till_done()

    # 30 min a 12 mm/h = 6 mm
    assert float(q.val("week_total")) == 6
    assert float(q.val("last_run_minutes")) == 30
    assert float(q.val("residual")) == 14
    assert float(q.val("coverage")) == 30
    assert q.val("status") == "idle"
    assert calls == []


async def test_rain_accumulates_across_daily_reset(ready, hass: HomeAssistant):
    q = ready
    for value in ("2", "5"):
        hass.states.async_set(RAIN, value)
        await hass.async_block_till_done()
    hass.states.async_set(RAIN, "0")  # mezzanotte: il sensore giornaliero si azzera
    await hass.async_block_till_done()
    hass.states.async_set(RAIN, "3")
    await hass.async_block_till_done()

    assert float(q.val("rain_week")) == 8
    # 8 mm di pioggia su 20 di fabbisogno
    assert float(q.val("residual")) == 12


async def test_week_rollover_resets(ready, hass: HomeAssistant):
    q = ready
    runtime = q.entry.runtime_data
    runtime.area_state(next(iter(runtime.areas))).week_total = 10
    runtime.state.week_id = "1999-W01"
    runtime._roll_week()
    runtime.async_changed()
    await hass.async_block_till_done()
    assert float(q.val("week_total")) == 0


async def test_pause_days(ready, hass: HomeAssistant):
    q = ready
    pause = q.eid("pause_days")
    await hass.services.async_call(
        "number", "set_value", {"entity_id": pause, "value": 3}, blocking=True
    )
    assert float(hass.states.get(pause).state) == 3
    assert q.val("status") == "paused"
    assert q.val("decision") == "paused"


AREA_PRATO = {
    "switches": ["switch.prato_nr"],
    "unit": "mm",
    "flow_rate": 10.0,
    "area_table": "-30: 15\n18: 20\n22: 30\n28: 40",
    "runs_per_week": 4,
    "min_duration": 5,
    "max_duration": 90,
}
AREA_AIUOLA = {
    "switches": ["switch.aiuola_nr"],
    "unit": "min",
    "area_table": "-30: 15\n18: 30\n22: 45\n28: 45",
    "runs_per_week": 3,
    "min_duration": 2,
    "max_duration": 90,
}


async def test_node_red_parity(ready):
    """Stessi numeri del flusso Node-RED a 25 °C."""
    q = ready
    assert (await q.area("Prato NR", AREA_PRATO))["result"]["success"]
    assert (await q.area("Aiuola NR", AREA_AIUOLA))["result"]["success"]
    # Prato: 30 mm/sett, 4 erogazioni -> 7,5 mm -> 45 min a 10 mm/h
    assert float(q.val("need", "Prato NR")) == 30
    assert float(q.val("next_run", "Prato NR")) == 45
    # Aiuola: 45 min/sett, 3 erogazioni -> 15 min
    assert float(q.val("need", "Aiuola NR")) == 45
    assert float(q.val("next_run", "Aiuola NR")) == 15


async def test_recent_rain_skip(ready, hass: HomeAssistant):
    q = ready
    hass.states.async_set("sensor.rain_24h", "6")
    await q.plant({**q.entry.options, "rain_24h_sensor": "sensor.rain_24h"})
    assert q.val("decision") == "rain_recent"


async def test_weekly_rain_sensor(ready, hass: HomeAssistant):
    q = ready
    hass.states.async_set("sensor.rain_week", "52.9")
    await q.plant({**q.entry.options, "rain_week_sensor": "sensor.rain_week"})
    assert float(q.val("rain_week")) == 52.9
    assert q.val("decision") == "covered"

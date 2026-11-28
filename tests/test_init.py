"""Test fase 1: config flow, subentry area, entità, prova a vuoto."""

from __future__ import annotations

import pytest

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.quench.const import DOMAIN
from custom_components.quench.table import TableError, lookup, parse_table

PLANT = {
    "name": "Irrigazione",
    "temperature_sensor": "sensor.gw1100a_outdoor_temperature",
    "rain_sensor": "sensor.gw1100a_daily_rain",
    "temperature_reference": "mean_3d",
    "table_output": "mm_week",
    "temperature_table": "18: 10\n10: 0\n24,5: 20",
}

PRATO = {
    "name": "Prato",
    "switches": ["switch.mqtt_irrigazione_prato"],
    "switch_mode": "serial",
    "unit": "mm",
    "flow_rate": 12.0,
    "min_duration": 2,
    "max_duration": 60,
}


def test_table():
    rows = parse_table("18: 10\n# commento\n10: 0\n24,5: 20")
    assert rows == [(10, 0), (18, 10), (24.5, 20)]
    assert lookup(rows, 5) == 0
    assert lookup(rows, 18) == 10
    assert lookup(rows, 30) == 20
    with pytest.raises(TableError):
        parse_table("caldo: tanto")
    with pytest.raises(TableError):
        parse_table("10: 1\n10: 2")


async def _create_plant(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], PLANT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return hass.config_entries.async_entries(DOMAIN)[0]


async def _add_area(hass, entry, data):
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "area"), context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    return await hass.config_entries.subentries.async_configure(result["flow_id"], data)


async def test_full_flow(hass: HomeAssistant):
    entry = await _create_plant(hass)
    assert entry.options["temperature_table"] == "10: 0\n18: 10\n24.5: 20"

    result = await _add_area(hass, entry, PRATO)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    reg = er.async_get(hass)
    ents = [e for e in reg.entities.values() if e.config_entry_id == entry.entry_id]
    # impianto: 5 sensori, master, pausa; area: 10 sensori, switch, number, button
    assert len(ents) == 7 + 13
    area_ents = [e for e in ents if e.config_subentry_id]
    assert len(area_ents) == 13

    # Stesso switch in una seconda area: errore.
    result = await _add_area(hass, entry, {**PRATO, "name": "Doppione"})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["switches"] == "switch_in_use"

    # Area in mm senza portata: errore.
    data = {k: v for k, v in PRATO.items() if k != "flow_rate"}
    result = await _add_area(
        hass, entry, {**data, "name": "Aiuola", "switches": ["switch.mqtt_irrigazione_aiuola"]}
    )
    assert result["errors"]["flow_rate"] == "flow_rate_required"

    # Aiuola in minuti con tabella in mm: serve comunque la portata.
    result = await _add_area(
        hass, entry,
        {**data, "name": "Aiuola", "unit": "min", "switches": ["switch.mqtt_irrigazione_aiuola"]},
    )
    assert result["errors"]["flow_rate"] == "flow_rate_required"

    result = await _add_area(
        hass, entry,
        {**PRATO, "name": "Aiuola", "unit": "min", "flow_rate": 8,
         "switches": ["switch.mqtt_irrigazione_aiuola"]},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    ents = [e for e in reg.entities.values() if e.config_entry_id == entry.entry_id]
    assert len(ents) == 7 + 13 * 2


async def test_dry_run_never_switches(hass: HomeAssistant):
    calls_on = async_mock_service(hass, "switch", "turn_on")
    entry = await _create_plant(hass)
    await _add_area(hass, entry, PRATO)
    await hass.async_block_till_done()

    events = []
    hass.bus.async_listen(f"{DOMAIN}_dry_run", lambda e: events.append(e))

    reg = er.async_get(hass)
    button = next(
        e.entity_id for e in reg.entities.values()
        if e.config_entry_id == entry.entry_id and e.domain == "button"
    )
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    await hass.async_block_till_done()

    assert len(events) == 1
    assert events[0].data["switches"] == ["switch.mqtt_irrigazione_prato"]
    assert calls_on == []


async def test_state_persists_across_reload(hass: HomeAssistant):
    entry = await _create_plant(hass)
    await _add_area(hass, entry, PRATO)
    await hass.async_block_till_done()

    reg = er.async_get(hass)
    master = next(
        e.entity_id for e in reg.entities.values()
        if e.config_entry_id == entry.entry_id and e.domain == "switch" and not e.config_subentry_id
    )
    await hass.services.async_call("switch", "turn_off", {"entity_id": master}, blocking=True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(master).state == "off"

"""Config flow ridotto e API della vista Admin."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.quench.table import TableError, lookup, parse_table

from .conftest import PRATO


def test_table():
    rows = parse_table("18: 10\n# commento\n10: 0\n24,5: 20")
    assert rows == [(10, 0), (18, 10), (24.5, 20)]
    assert lookup(rows, 5) == 0 and lookup(rows, 18) == 10 and lookup(rows, 30) == 20
    for bad in ("caldo: tanto", "10: 1\n10: 2"):
        try:
            parse_table(bad)
        except TableError:
            continue
        raise AssertionError(bad)


async def test_name_only_flow_and_defaults(quench):
    entry = quench.entry
    assert entry.title == "Irrigazione"
    # Senza sensori l'impianto parte comunque e dice che mancano i dati.
    res = await quench.call(type="quench/get_config")
    plant = res["result"]["entries"][0]["plant"]
    assert plant["table_output"] == "mm_week" and plant["temperature_table"]


async def test_admin_api_full_cycle(ready, hass: HomeAssistant):
    q = ready
    reg = er.async_get(hass)
    ents = [e for e in reg.entities.values() if e.config_entry_id == q.entry.entry_id]
    assert len(ents) == 7 + 17
    assert q.entry.options["temperature_table"] == "10: 0\n18: 10\n24: 20"

    # Stesso switch in un'altra area: errore per campo.
    res = await q.area("Doppione", PRATO)
    assert res["result"] == {"success": False, "errors": {"switches": "switch_in_use"}}

    # mm senza portata.
    data = {k: v for k, v in PRATO.items() if k != "flow_rate"}
    res = await q.area("Aiuola", {**data, "switches": ["switch.aiuola"]})
    assert res["result"]["errors"]["flow_rate"] == "flow_rate_required"

    # Minuti con tabella propria: niente portata.
    res = await q.area(
        "Aiuola",
        {**data, "unit": "min", "switches": ["switch.aiuola"], "area_table": "-30: 15\n18: 30"},
    )
    assert res["result"]["success"]
    sub_id = res["result"]["subentry_id"]
    ents = [e for e in reg.entities.values() if e.config_entry_id == q.entry.entry_id]
    assert len(ents) == 7 + 17 * 2

    # Modifica: rinomina e cambia erogazioni.
    res = await q.area(
        "Aiuola fiori",
        {**data, "unit": "min", "switches": ["switch.aiuola"], "area_table": "-30: 15", "runs_per_week": 3},
        sub_id,
    )
    assert res["result"]["success"]
    assert q.entry.subentries[sub_id].title == "Aiuola fiori"
    assert q.entry.subentries[sub_id].data["runs_per_week"] == 3

    # Eliminazione.
    res = await q.call(type="quench/delete_area", entry_id=q.entry.entry_id, subentry_id=sub_id)
    assert res["result"]["success"] and sub_id not in q.entry.subentries
    ents = [e for e in reg.entities.values() if e.config_entry_id == q.entry.entry_id]
    assert len(ents) == 7 + 17

    # Impianto: errori per campo e rinomina.
    res = await q.plant({"temperature_table": "x"})
    assert set(res["result"]["errors"]) == {"temperature_sensor", "rain_sensor", "temperature_table"}
    res = await q.plant({**q.entry.options}, title="Giardino")
    assert res["result"]["success"] and q.entry.title == "Giardino"


async def test_admin_only(hass: HomeAssistant, quench, hass_admin_user):
    hass_admin_user.groups = []
    res = await quench.call(type="quench/get_config")
    assert not res["success"] and res["error"]["code"] == "unauthorized"


async def test_dry_run_never_switches(ready, hass: HomeAssistant):
    from pytest_homeassistant_custom_component.common import async_mock_service

    calls = async_mock_service(hass, "switch", "turn_on")
    events = []
    hass.bus.async_listen("quench_dry_run", lambda e: events.append(e))
    await hass.services.async_call(
        "button", "press", {"entity_id": ready.eid("manual_start", "Prato")}, blocking=True
    )
    await hass.async_block_till_done()
    assert len(events) == 1 and calls == []


async def test_state_persists_across_reload(ready, hass: HomeAssistant):
    master = ready.eid("master")
    await hass.services.async_call("switch", "turn_off", {"entity_id": master}, blocking=True)
    assert await hass.config_entries.async_reload(ready.entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(master).state == "off"


async def test_devices_hierarchy(ready, hass: HomeAssistant):
    from homeassistant.helpers import device_registry as dr

    from custom_components.quench.const import DOMAIN

    reg = dr.async_get(hass)
    plant = reg.async_get_device(identifiers={(DOMAIN, ready.entry.entry_id)})
    sub_id = next(iter(ready.entry.subentries))
    area = reg.async_get_device(identifiers={(DOMAIN, sub_id)})
    assert plant.model == "Impianto" and area.name == "Prato"
    assert area.via_device_id == plant.id


async def test_diagnostics(ready, hass: HomeAssistant):
    from custom_components.quench.diagnostics import async_get_config_entry_diagnostics

    diag = await async_get_config_entry_diagnostics(hass, ready.entry)
    assert diag["version"] and diag["plant"]["options"]["table_output"] == "mm_week"
    area = next(iter(diag["areas"].values()))
    assert area["title"] == "Prato" and "live" in area and diag["executor"]["queue"] == []


async def test_language_sets_entity_names(ready, hass: HomeAssistant):
    q = ready
    res = await q.plant({**q.entry.options, "language": "it"})
    assert res["result"]["success"]
    await hass.async_block_till_done()
    state = hass.states.get(q.eid("week_total", "Prato"))
    assert state.attributes["friendly_name"] == "Prato Irrigato settimana"
    assert hass.states.get(q.eid("status")).attributes["language"] == "it"
    res = await q.plant({**q.entry.options, "language": "xx"})
    assert res["result"]["errors"]["language"] == "invalid_choice"

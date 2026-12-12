"""Modalità inverno: nessun automatismo finché non la spegni tu."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from unittest.mock import patch

from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.quench.const import DOMAIN

from .conftest import PRATO
from .test_schedule import ALL_DAYS, _at, _events, _tick

PROGRAM = {**PRATO, "days": ALL_DAYS, "times": ["06:00"]}


async def _winter(hass, q, on: bool, service: bool = False):
    """Con switch.turn_on simulato nel test, il servizio non arriverebbe all'entità."""
    if service:
        await hass.services.async_call(
            "switch", "turn_on" if on else "turn_off", {"entity_id": q.eid("winter_mode")},
            blocking=True,
        )
    else:
        q.entry.runtime_data.set_winter(on)
    await hass.async_block_till_done()


async def test_default_is_off(ready):
    assert ready.val("winter_mode") == "off"
    assert ready.val("status") == "idle"


async def test_active_area_opens_nothing(ready, hass: HomeAssistant, freezer):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    on = async_mock_service(hass, "switch", "turn_on")
    await q.area("Prato", {**PROGRAM, "mode": "active"}, sub_id)
    await _winter(hass, q, True)
    skipped = _events(hass, "skipped")
    await _tick(hass, freezer, _at(6))
    assert on == []
    assert skipped and skipped[0]["reason"] == "winter"
    assert q.val("last_skip", "Prato") == "winter"


async def test_shadow_area_simulates_nothing(ready, hass: HomeAssistant, freezer):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    await q.area("Prato", PROGRAM, sub_id)
    await _winter(hass, q, True)
    shadow = _events(hass, "shadow_run")
    await _tick(hass, freezer, _at(6))
    assert shadow == []
    assert q.val("last_skip", "Prato") == "winter"
    assert q.entry.runtime_data.area_state(sub_id).last_shadow_at is None


async def test_decision_and_status_then_back(ready, hass: HomeAssistant):
    q = ready
    assert q.val("decision", "Prato") == "run"
    await _winter(hass, q, True, service=True)
    assert q.val("decision", "Prato") == "winter"
    assert q.val("status") == "winter"
    # Il fabbisogno si calcola ancora.
    assert float(q.val("need", "Prato")) == 20
    await _winter(hass, q, False, service=True)
    assert q.val("decision", "Prato") == "run"
    assert q.val("status") == "idle"


async def test_next_scheduled_blocked_by(ready, hass: HomeAssistant):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    await q.area("Prato", PROGRAM, sub_id)
    assert hass.states.get(q.eid("next_scheduled", "Prato")).attributes["blocked_by"] is None
    await _winter(hass, q, True)
    state = hass.states.get(q.eid("next_scheduled", "Prato"))
    assert state.attributes["blocked_by"] == "winter" and state.state != "unknown"


async def test_activation_stops_scheduled_run_and_counts_water(ready, hass: HomeAssistant, freezer):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    async_mock_service(hass, "switch", "turn_on")
    off = async_mock_service(hass, "switch", "turn_off")
    await q.area("Prato", {**PROGRAM, "mode": "active"}, sub_id)
    finished = _events(hass, "run_finished")
    when = _at(6)
    await _tick(hass, freezer, when)
    hass.states.async_set("switch.prato", "on")
    await hass.async_block_till_done()
    freezer.move_to(when + timedelta(minutes=5))
    await _winter(hass, q, True)
    assert off and finished[0]["completed"] is False
    hass.states.async_set("switch.prato", "off")
    await hass.async_block_till_done()
    # 5 min a 12 mm/h = 1 mm
    assert float(q.val("week_total", "Prato")) == 1
    assert q.val("status") == "winter"


async def test_activation_keeps_manual_run(ready, hass: HomeAssistant, freezer):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    on = async_mock_service(hass, "switch", "turn_on")
    off = async_mock_service(hass, "switch", "turn_off")
    await q.area("Prato", {**PROGRAM, "mode": "active"}, sub_id)
    finished = _events(hass, "run_finished")
    await hass.services.async_call(
        "button", "press", {"entity_id": q.eid("manual_start", "Prato")}, blocking=True
    )
    await hass.async_block_till_done()
    assert len(on) == 1
    await _winter(hass, q, True)
    assert off == [] and finished == []
    duration = float(q.val("manual_duration", "Prato"))
    now = dt_util.utcnow() + timedelta(minutes=duration, seconds=1)
    freezer.move_to(now)
    async_fire_time_changed(hass, now)
    await hass.async_block_till_done()
    assert off and finished[0]["completed"] is True


async def test_manual_start_works_in_winter(ready, hass: HomeAssistant):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    on = async_mock_service(hass, "switch", "turn_on")
    await q.area("Prato", {**PROGRAM, "mode": "active"}, sub_id)
    await _winter(hass, q, True)
    await hass.services.async_call(
        "button", "press", {"entity_id": q.eid("manual_start", "Prato")}, blocking=True
    )
    await hass.async_block_till_done()
    assert len(on) == 1


async def test_precedence_and_skip_next_waits(ready, hass: HomeAssistant, freezer):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    await q.area("Prato", PROGRAM, sub_id)
    await hass.services.async_call(DOMAIN, "pause", {"days": 3}, blocking=True)
    await hass.services.async_call(
        "button", "press", {"entity_id": q.eid("skip_next", "Prato")}, blocking=True
    )
    await _winter(hass, q, True)
    assert q.val("status") == "winter"
    assert q.val("decision", "Prato") == "winter"
    await _tick(hass, freezer, _at(6))
    assert q.val("last_skip", "Prato") == "winter"
    assert q.entry.runtime_data.area_state(sub_id).skip_next is True

    await _winter(hass, q, False)
    await hass.services.async_call(DOMAIN, "pause", {"days": 0}, blocking=True)
    skipped = _events(hass, "skipped")
    await _tick(hass, freezer, _at(6) + timedelta(days=1))
    assert skipped[0]["reason"] == "skip_next"
    assert q.entry.runtime_data.area_state(sub_id).skip_next is False


async def test_event_and_since(ready, hass: HomeAssistant):
    q = ready
    changed = _events(hass, "winter_mode_changed")
    assert hass.states.get(q.eid("winter_mode")).attributes["since"] is None
    await _winter(hass, q, True, service=True)
    assert hass.states.get(q.eid("winter_mode")).attributes["since"] is not None
    await _winter(hass, q, False, service=True)
    assert [c["enabled"] for c in changed] == [True, False]
    assert hass.states.get(q.eid("winter_mode")).attributes["since"] is None


async def test_restart_keeps_state_and_since(ready, hass: HomeAssistant):
    q = ready
    await _winter(hass, q, True, service=True)
    since = hass.states.get(q.eid("winter_mode")).attributes["since"]
    assert await hass.config_entries.async_reload(q.entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get(q.eid("winter_mode"))
    assert state.state == "on" and state.attributes["since"] == since


async def test_missing_storage_is_off_with_warning(ready, hass: HomeAssistant, caplog):
    q = ready
    await _winter(hass, q, True, service=True)
    with patch("homeassistant.helpers.storage.Store.async_load", return_value=None):
        caplog.set_level(logging.WARNING)
        assert await hass.config_entries.async_reload(q.entry.entry_id)
        await hass.async_block_till_done()
    assert q.val("winter_mode") == "off"
    assert "storage mancante" in caplog.text


async def _legacy_entry(hass, hass_storage, master: bool, config_dir_text: str | None = None):
    entry = MockConfigEntry(domain=DOMAIN, version=1, title="Irrigazione", unique_id="q")
    entry.add_to_hass(hass)
    hass_storage[f"{DOMAIN}.{entry.entry_id}"] = {
        "version": 1,
        "minor_version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}",
        "data": {"master": master, "areas": {}},
    }
    registry = er.async_get(hass)
    old = registry.async_get_or_create(
        "switch", DOMAIN, f"{entry.entry_id}_master", config_entry=entry, suggested_object_id="irr_automatic_irrigation"
    )
    return entry, old.entity_id


async def test_migration_automatic_on_means_winter_off(hass: HomeAssistant, hass_storage):
    entry, old = await _legacy_entry(hass, hass_storage, master=True)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.version == 2
    assert er.async_get(hass).async_get(old) is None
    new = er.async_get(hass).async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_winter_mode")
    assert hass.states.get(new).state == "off"


async def test_migration_automatic_off_means_winter_on(hass: HomeAssistant, hass_storage):
    entry, old = await _legacy_entry(hass, hass_storage, master=False)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    new = er.async_get(hass).async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_winter_mode")
    state = hass.states.get(new)
    assert state.state == "on" and state.attributes["since"] is not None
    assert er.async_get(hass).async_get(old) is None


async def test_repair_issue_opens_and_closes(hass: HomeAssistant, hass_storage, tmp_path):
    from homeassistant.helpers import issue_registry as ir

    hass.config.config_dir = str(tmp_path)
    (tmp_path / "automations.yaml").write_text("- action: switch.turn_on\n  target: {entity_id: switch.irr_automatic_irrigation}\n")
    entry, old = await _legacy_entry(hass, hass_storage, master=True)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    issue_id = f"legacy_switch_{entry.entry_id}"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue and "automations.yaml" in issue.translation_placeholders["files"]

    (tmp_path / "automations.yaml").write_text("[]\n")
    from custom_components.quench.migration import async_check_legacy

    assert await async_check_legacy(hass, entry) is False
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
    assert entry.runtime_data.state.legacy_entity is None

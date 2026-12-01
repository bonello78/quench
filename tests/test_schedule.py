"""Programma, modalità attiva, servizi."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.quench import schedule
from custom_components.quench.const import DOMAIN

from .conftest import PRATO

ALL_DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def test_schedule_helpers():
    assert schedule.normalize_times(["6:00", "20:30", "06:00"]) == ["06:00", "20:30"]
    assert schedule.runs_per_week(["mon", "wed", "fri", "sun"], ["06:00"]) == 4
    monday = datetime(2026, 11, 30, 5, 0)
    assert schedule.is_due(["mon"], ["05:00"], monday)
    assert not schedule.is_due(["tue"], ["05:00"], monday)
    assert schedule.next_run(["wed"], ["06:00"], monday) == datetime(2026, 12, 2, 6, 0)
    assert schedule.next_run(["mon"], ["05:00"], monday) == datetime(2026, 12, 7, 5, 0)


def _at(hour: int, minute: int = 0) -> datetime:
    """Prossimo lunedì all'ora data, in UTC."""
    local = dt_util.now().replace(hour=hour, minute=minute, second=0, microsecond=0)
    local += timedelta(days=(7 - local.weekday()) % 7 or 7)
    return dt_util.as_utc(local)


async def _tick(hass, freezer, when):
    freezer.move_to(when)
    async_fire_time_changed(hass, when)
    await hass.async_block_till_done()


def _events(hass, name):
    out = []
    hass.bus.async_listen(f"{DOMAIN}_{name}", lambda e: out.append(e.data))
    return out


async def test_active_needs_schedule(ready):
    res = await ready.area("Prova", {**PRATO, "switches": ["switch.x"], "mode": "active"})
    assert res["result"]["errors"]["times"] == "schedule_required"
    res = await ready.area("Prova", {**PRATO, "switches": ["switch.x"], "days": ["mon"]})
    assert res["result"]["errors"]["times"] == "schedule_incomplete"
    res = await ready.area("Prova", {**PRATO, "switches": ["switch.x"], "days": ["mon"], "times": ["25:00"]})
    assert res["result"]["errors"]["times"] == "invalid_time"


async def test_shadow_scheduled_run_never_switches(ready, hass: HomeAssistant, freezer):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    await q.area("Prato", {**PRATO, "days": ALL_DAYS, "times": ["06:00"]}, sub_id)
    calls = async_mock_service(hass, "switch", "turn_on")
    shadow = _events(hass, "shadow_run")

    when = _at(6)
    await _tick(hass, freezer, when - timedelta(minutes=1))
    assert q.val("next_scheduled", "Prato") == when.isoformat()
    await _tick(hass, freezer, when)

    # 20 mm/sett in 7 erogazioni -> 2,86 mm -> 14 min a 12 mm/h
    assert shadow and shadow[0]["minutes"] == 14
    assert calls == []


async def test_active_serial_run(ready, hass: HomeAssistant, freezer):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    on = async_mock_service(hass, "switch", "turn_on")
    off = async_mock_service(hass, "switch", "turn_off")
    res = await q.area(
        "Prato",
        {**PRATO, "switches": ["switch.prato", "switch.prato2"], "mode": "active",
         "days": ALL_DAYS, "times": ["06:00"]},
        sub_id,
    )
    assert res["result"]["success"], res
    started, finished = _events(hass, "run_started"), _events(hass, "run_finished")
    when = _at(6)
    await _tick(hass, freezer, when)

    assert started and started[0]["minutes"] == 14
    assert [c.data["entity_id"] for c in on] == [["switch.prato"]]
    assert q.val("status") == "running"

    await _tick(hass, freezer, when + timedelta(minutes=14, seconds=1))
    assert [c.data["entity_id"] for c in off] == [["switch.prato"]]
    assert [c.data["entity_id"] for c in on] == [["switch.prato"], ["switch.prato2"]]

    await _tick(hass, freezer, when + timedelta(minutes=28, seconds=2))
    assert off[-1].data["entity_id"] == ["switch.prato2"]
    assert finished and finished[0]["completed"] is True
    assert q.val("status") == "idle"


async def test_stop_all_interrupts(ready, hass: HomeAssistant, freezer):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    async_mock_service(hass, "switch", "turn_on")
    off = async_mock_service(hass, "switch", "turn_off")
    await q.area("Prato", {**PRATO, "mode": "active", "days": ALL_DAYS, "times": ["06:00"]}, sub_id)
    finished = _events(hass, "run_finished")
    await _tick(hass, freezer, _at(6))

    await hass.services.async_call(DOMAIN, "stop_all", {}, blocking=True)
    await hass.async_block_till_done()
    assert off and finished[0]["completed"] is False


async def test_skip_next(ready, hass: HomeAssistant, freezer):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    await q.area("Prato", {**PRATO, "days": ALL_DAYS, "times": ["06:00"]}, sub_id)
    skipped = _events(hass, "skipped")
    await hass.services.async_call(
        "button", "press", {"entity_id": q.eid("skip_next", "Prato")}, blocking=True
    )
    await hass.async_block_till_done()
    assert q.val("decision", "Prato") == "skip_next"
    await _tick(hass, freezer, _at(6))
    assert skipped[0]["reason"] == "skip_next"
    assert q.val("last_skip", "Prato") == "skip_next"
    assert q.val("decision", "Prato") != "skip_next"


async def test_start_area_service(ready, hass: HomeAssistant):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    from .conftest import device_for

    device = device_for(hass, q.entry, sub_id)
    dry = _events(hass, "dry_run")
    await hass.services.async_call(
        DOMAIN, "start_area", {"area": device.id, "duration": 500 / 10}, blocking=True
    )
    await hass.async_block_till_done()
    assert dry[0]["duration_min"] == 50


async def test_restart_turns_off_active_switches(ready, hass: HomeAssistant):
    q = ready
    sub_id = next(iter(q.entry.subentries))
    await q.area("Prato", {**PRATO, "mode": "active", "days": ALL_DAYS, "times": ["06:00"]}, sub_id)
    off = async_mock_service(hass, "switch", "turn_off")
    hass.states.async_set("switch.prato", "on")
    assert await hass.config_entries.async_reload(q.entry.entry_id)
    await hass.async_block_till_done()
    assert off and off[0].data["entity_id"] == ["switch.prato"]

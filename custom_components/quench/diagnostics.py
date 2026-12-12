"""Diagnostica scaricabile dalla pagina dell'integrazione."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.core import HomeAssistant

from . import QuenchConfigEntry
from .const import VERSION


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: QuenchConfigEntry
) -> dict[str, Any]:
    runtime = entry.runtime_data
    ex = runtime.executor
    return {
        "version": VERSION,
        "plant": {"title": entry.title, "options": dict(entry.options)},
        "areas": {
            sub_id: {
                "title": sub.title,
                "config": dict(sub.data),
                "state": asdict(runtime.area_state(sub_id)),
                "live": {
                    k: v for k, v in asdict(runtime.live_for(sub_id)).items()
                    if k not in ("starts", "session")
                },
                "next_run": (nr.isoformat() if (nr := runtime.next_run(sub_id)) else None),
            }
            for sub_id, sub in runtime.areas.items()
        },
        "plant_state": {
            "winter_mode": runtime.state.winter,
            "since": runtime.state.winter_since,
            "pause_until": runtime.state.pause_until,
            "week_id": runtime.state.week_id,
            "rain_week": runtime.rain_week,
            "status": runtime.status,
        },
        "plant_live": asdict(runtime.live),
        "executor": {
            "current": asdict(ex.current) if ex.current else None,
            "queue": [asdict(j) for j in ex.queue],
        },
    }

"""Righe del logbook per la modalità inverno e per i run saltati."""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.core import Event, HomeAssistant, callback

from .const import DOMAIN, EVENT_SKIPPED, EVENT_WINTER_CHANGED


@callback
def async_describe_events(
    hass: HomeAssistant,
    async_describe_event: Callable[[str, str, Callable[[Event], dict[str, str]]], None],
) -> None:
    @callback
    def winter_changed(event: Event) -> dict[str, str]:
        on = event.data.get("enabled")
        return {
            "name": "Quench",
            "message": "winter mode turned on" if on else "winter mode turned off",
        }

    @callback
    def skipped(event: Event) -> dict[str, str]:
        area = event.data.get("area", "")
        reason = event.data.get("reason") or "unknown"
        return {"name": "Quench", "message": f"skipped the scheduled run of {area} ({reason})"}

    async_describe_event(DOMAIN, EVENT_WINTER_CHANGED, winter_changed)
    async_describe_event(DOMAIN, EVENT_SKIPPED, skipped)

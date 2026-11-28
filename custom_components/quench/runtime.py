"""Stato runtime e persistenza dell'impianto.

Fase 1: solo stato e persistenza. Nessuno switch viene mai acceso.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store

from .const import (
    DEFAULT_MANUAL_DURATION,
    DOMAIN,
    SIGNAL_UPDATE,
    STATE_DISABLED,
    STATE_IDLE,
    STATE_PAUSED,
    STORAGE_VERSION,
    SUBENTRY_AREA,
)
from .table import parse_table

_LOGGER = logging.getLogger(__name__)
SAVE_DELAY = 5


@dataclass
class AreaState:
    """Stato persistito di un'area."""

    enabled: bool = True
    manual_duration: float = DEFAULT_MANUAL_DURATION
    week_total: float = 0.0
    last_run: str | None = None  # ISO 8601

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> AreaState:
        return cls(
            enabled=raw.get("enabled", True),
            manual_duration=raw.get("manual_duration", DEFAULT_MANUAL_DURATION),
            week_total=raw.get("week_total", 0.0),
            last_run=raw.get("last_run"),
        )


@dataclass
class PlantState:
    """Stato persistito dell'impianto."""

    master: bool = True
    pause_days: int = 0
    areas: dict[str, AreaState] = field(default_factory=dict)


class QuenchRuntime:
    """Contenitore dello stato, condiviso dalle entità."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.state = PlantState()
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self.signal = SIGNAL_UPDATE.format(entry_id=entry.entry_id)

    # ------------------------------------------------------------ config

    @property
    def plant_config(self) -> dict[str, Any]:
        return {**self.entry.data, **self.entry.options}

    @property
    def table(self) -> list[tuple[float, float]]:
        return parse_table(self.plant_config.get("temperature_table", ""))

    @property
    def areas(self) -> dict[str, ConfigSubentry]:
        return {
            sub_id: sub
            for sub_id, sub in self.entry.subentries.items()
            if sub.subentry_type == SUBENTRY_AREA
        }

    def area_state(self, subentry_id: str) -> AreaState:
        return self.state.areas.setdefault(subentry_id, AreaState())

    @property
    def status(self) -> str:
        if not self.state.master:
            return STATE_DISABLED
        if self.state.pause_days > 0:
            return STATE_PAUSED
        return STATE_IDLE

    # ------------------------------------------------------------ persistenza

    async def async_load(self) -> None:
        raw = await self._store.async_load() or {}
        self.state = PlantState(
            master=raw.get("master", True),
            pause_days=raw.get("pause_days", 0),
            areas={
                sub_id: AreaState.from_dict(area_raw)
                for sub_id, area_raw in raw.get("areas", {}).items()
            },
        )
        # Scarta lo stato di aree che non esistono più.
        current = set(self.areas)
        for sub_id in list(self.state.areas):
            if sub_id not in current:
                self.state.areas.pop(sub_id)
        for sub_id in current:
            self.area_state(sub_id)

    def _data_to_save(self) -> dict[str, Any]:
        return {
            "master": self.state.master,
            "pause_days": self.state.pause_days,
            "areas": {
                sub_id: {
                    "enabled": a.enabled,
                    "manual_duration": a.manual_duration,
                    "week_total": a.week_total,
                    "last_run": a.last_run,
                }
                for sub_id, a in self.state.areas.items()
            },
        }

    @callback
    def async_changed(self) -> None:
        """Salva (con ritardo) e avvisa le entità."""
        self._store.async_delay_save(self._data_to_save, SAVE_DELAY)
        async_dispatcher_send(self.hass, self.signal)

    async def async_flush(self) -> None:
        await self._store.async_save(self._data_to_save())

    async def async_remove_store(self) -> None:
        await self._store.async_remove()

    # ------------------------------------------------------------ azioni

    async def async_manual_start(self, subentry_id: str) -> None:
        """Fase 1: prova a vuoto. Registra la richiesta, non apre valvole."""
        sub = self.areas[subentry_id]
        area = self.area_state(subentry_id)
        _LOGGER.warning(
            "Quench (fase 1, prova a vuoto): avvio manuale '%s' per %s min "
            "su %s. Nessuno switch è stato acceso",
            sub.title,
            area.manual_duration,
            ", ".join(sub.data.get("switches", [])),
        )
        self.hass.bus.async_fire(
            f"{DOMAIN}_dry_run",
            {
                "entry_id": self.entry.entry_id,
                "area": sub.title,
                "duration_min": area.manual_duration,
                "switches": sub.data.get("switches", []),
            },
        )

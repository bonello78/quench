"""Button: avvio manuale dell'area (in fase 1 è una prova a vuoto)."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import QuenchConfigEntry
from .entity import AreaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: QuenchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    for sub_id, sub in runtime.areas.items():
        async_add_entities(
            [ManualStartButton(runtime, sub), SkipNextButton(runtime, sub)],
            config_subentry_id=sub_id,
        )


class ManualStartButton(AreaEntity, ButtonEntity):
    def __init__(self, runtime, subentry) -> None:
        super().__init__(runtime, subentry, "manual_start")

    async def async_press(self) -> None:
        await self.runtime.async_manual_start(self.subentry.subentry_id)


class SkipNextButton(AreaEntity, ButtonEntity):
    def __init__(self, runtime, subentry) -> None:
        super().__init__(runtime, subentry, "skip_next")

    async def async_press(self) -> None:
        self.runtime.async_skip_next(self.subentry.subentry_id)

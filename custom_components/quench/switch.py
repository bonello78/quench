"""Switch: irrigazione automatica (impianto) e area abilitata."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import QuenchConfigEntry
from .entity import AreaEntity, PlantEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: QuenchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    async_add_entities([MasterSwitch(runtime)])
    for sub_id, sub in runtime.areas.items():
        async_add_entities([AreaEnabledSwitch(runtime, sub)], config_subentry_id=sub_id)


class MasterSwitch(PlantEntity, SwitchEntity):
    def __init__(self, runtime) -> None:
        super().__init__(runtime, "master")

    @property
    def is_on(self) -> bool:
        return self.runtime.state.master

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.runtime.state.master = True
        self.runtime.async_changed()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.runtime.state.master = False
        self.runtime.async_changed()


class AreaEnabledSwitch(AreaEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, runtime, subentry) -> None:
        super().__init__(runtime, subentry, "area_enabled")

    @property
    def is_on(self) -> bool:
        return self.area.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.area.enabled = True
        self.runtime.async_changed()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.area.enabled = False
        self.runtime.async_changed()

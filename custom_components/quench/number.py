"""Number: pausa in giorni (impianto) e durata manuale (area)."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import QuenchConfigEntry
from .const import CONF_MAX_DURATION, DEFAULT_MAX_DURATION
from .entity import AreaEntity, PlantEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: QuenchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    async_add_entities([PauseDaysNumber(runtime)])
    for sub_id, sub in runtime.areas.items():
        async_add_entities([ManualDurationNumber(runtime, sub)], config_subentry_id=sub_id)


class PauseDaysNumber(PlantEntity, NumberEntity):
    _attr_native_min_value = 0
    _attr_native_max_value = 30
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX
    _attr_native_unit_of_measurement = UnitOfTime.DAYS

    def __init__(self, runtime) -> None:
        super().__init__(runtime, "pause_days")

    @property
    def native_value(self) -> float:
        return self.runtime.state.pause_days

    async def async_set_native_value(self, value: float) -> None:
        self.runtime.state.pause_days = int(value)
        self.runtime.async_changed()


class ManualDurationNumber(AreaEntity, NumberEntity):
    _attr_native_min_value = 1
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, runtime, subentry) -> None:
        super().__init__(runtime, subentry, "manual_duration")
        # Il manuale non può superare il limite di sicurezza dell'area.
        self._attr_native_max_value = subentry.data.get(CONF_MAX_DURATION, DEFAULT_MAX_DURATION)

    @property
    def native_value(self) -> float:
        return min(self.area.manual_duration, self._attr_native_max_value)

    async def async_set_native_value(self, value: float) -> None:
        self.area.manual_duration = value
        self.runtime.async_changed()

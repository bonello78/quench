"""Sensori: stato impianto, irrigato settimana e ultima irrigazione per area."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfPrecipitationDepth, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import QuenchConfigEntry
from .const import (
    CONF_UNIT,
    STATE_DISABLED,
    STATE_IDLE,
    STATE_PAUSED,
    STATE_RUNNING,
    UNIT_MM,
)
from .entity import AreaEntity, PlantEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: QuenchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    async_add_entities([PlantStatusSensor(runtime)])
    for sub_id, sub in runtime.areas.items():
        async_add_entities(
            [WeekTotalSensor(runtime, sub), LastRunSensor(runtime, sub)],
            config_subentry_id=sub_id,
        )


class PlantStatusSensor(PlantEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [STATE_IDLE, STATE_RUNNING, STATE_PAUSED, STATE_DISABLED]

    def __init__(self, runtime) -> None:
        super().__init__(runtime, "status")

    @property
    def native_value(self) -> str:
        return self.runtime.status


class WeekTotalSensor(AreaEntity, SensorEntity):
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, runtime, subentry) -> None:
        super().__init__(runtime, subentry, "week_total")
        if subentry.data.get(CONF_UNIT) == UNIT_MM:
            self._attr_device_class = SensorDeviceClass.PRECIPITATION
            self._attr_native_unit_of_measurement = UnitOfPrecipitationDepth.MILLIMETERS
        else:
            self._attr_device_class = SensorDeviceClass.DURATION
            self._attr_native_unit_of_measurement = UnitOfTime.MINUTES
        self._attr_suggested_display_precision = 1

    @property
    def native_value(self) -> float:
        return round(self.area.week_total, 2)


class LastRunSensor(AreaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, runtime, subentry) -> None:
        super().__init__(runtime, subentry, "last_run")

    @property
    def native_value(self) -> datetime | None:
        if not self.area.last_run:
            return None
        return dt_util.parse_datetime(self.area.last_run)

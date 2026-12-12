"""Sensori dell'impianto e delle aree."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfPrecipitationDepth,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from homeassistant.const import EntityCategory

from . import QuenchConfigEntry
from .const import (
    AREA_MODES,
    REASON_WINTER,
    REASONS,
    STATE_IDLE,
    STATE_PAUSED,
    STATE_RUNNING,
    STATE_WINTER,
    UNIT_MM,
)
from .entity import AreaEntity, PlantEntity
from .runtime import QuenchRuntime


def _round(value: float | None, digits: int = 1) -> float | None:
    return None if value is None else round(value, digits)


def _ts(value: str | None) -> datetime | None:
    return dt_util.parse_datetime(value) if value else None


# ------------------------------------------------------------------ impianto


@dataclass(frozen=True, kw_only=True)
class PlantSensorDescription(SensorEntityDescription):
    value_fn: Callable[[QuenchRuntime], Any]


PLANT_SENSORS: tuple[PlantSensorDescription, ...] = (
    PlantSensorDescription(
        key="status",
        translation_key="status",
        device_class=SensorDeviceClass.ENUM,
        options=[STATE_IDLE, STATE_RUNNING, STATE_PAUSED, STATE_WINTER],
        value_fn=lambda r: r.status,
    ),
    PlantSensorDescription(
        key="ref_temperature",
        translation_key="ref_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=lambda r: r.live.ref_temperature,
    ),
    PlantSensorDescription(
        key="table_value",
        translation_key="table_value",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda r: r.live.table_value,
    ),
    PlantSensorDescription(
        key="rain_week",
        translation_key="rain_week",
        device_class=SensorDeviceClass.PRECIPITATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        suggested_display_precision=1,
        value_fn=lambda r: _round(r.rain_week),
    ),
    PlantSensorDescription(
        key="rain_forecast",
        translation_key="rain_forecast",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        suggested_display_precision=1,
        value_fn=lambda r: r.live.rain_forecast,
    ),
)


class PlantSensor(PlantEntity, SensorEntity):
    entity_description: PlantSensorDescription

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "status":
            return None
        ex = self.runtime.executor
        title = lambda j: self.runtime.areas[j.area_id].title if j.area_id in self.runtime.areas else j.area_id
        return {
            "language": self.runtime.language,
            "running": title(ex.current) if ex.current else None,
            "queue": [title(j) for j in ex.queue],
        }

    def __init__(self, runtime: QuenchRuntime, description: PlantSensorDescription) -> None:
        super().__init__(runtime, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.runtime)


# ------------------------------------------------------------------ area


@dataclass(frozen=True, kw_only=True)
class AreaSensorDescription(SensorEntityDescription):
    value_fn: Callable[[QuenchRuntime, str], Any]
    attrs_fn: Callable[[QuenchRuntime, str], dict[str, Any]] | None = None
    in_area_unit: bool = False  # unità = mm o minuti secondo l'area


AREA_SENSORS: tuple[AreaSensorDescription, ...] = (
    AreaSensorDescription(
        key="week_total",
        translation_key="week_total",
        state_class=SensorStateClass.TOTAL_INCREASING,
        in_area_unit=True,
        value_fn=lambda r, s: _round(r.area_state(s).week_total),
    ),
    AreaSensorDescription(
        key="need",
        translation_key="need",
        in_area_unit=True,
        value_fn=lambda r, s: _round(r.live_for(s).need),
    ),
    AreaSensorDescription(
        key="residual",
        translation_key="residual",
        in_area_unit=True,
        value_fn=lambda r, s: _round(r.live_for(s).residual),
    ),
    AreaSensorDescription(
        key="coverage",
        translation_key="coverage",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda r, s: _round(r.live_for(s).coverage, 0),
        attrs_fn=lambda r, s: {"rain": _round(r.live_for(s).rain)},
    ),
    AreaSensorDescription(
        key="next_run",
        translation_key="next_run",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0,
        value_fn=lambda r, s: r.live_for(s).minutes,
    ),
    AreaSensorDescription(
        key="decision",
        translation_key="decision",
        device_class=SensorDeviceClass.ENUM,
        options=REASONS,
        value_fn=lambda r, s: r.live_for(s).reason,
    ),
    AreaSensorDescription(
        key="next_scheduled",
        translation_key="next_scheduled",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda r, s: r.next_run(s),
        attrs_fn=lambda r, s: {
            "skip_next": r.area_state(s).skip_next,
            "mode": r.mode_of(s),
            "blocked_by": REASON_WINTER if r.state.winter else None,
        },
    ),
    AreaSensorDescription(
        key="last_skip",
        translation_key="last_skip",
        device_class=SensorDeviceClass.ENUM,
        options=REASONS,
        value_fn=lambda r, s: r.area_state(s).last_skip_reason,
        attrs_fn=lambda r, s: {"at": r.area_state(s).last_skip_at},
    ),
    AreaSensorDescription(
        key="mode",
        translation_key="mode",
        device_class=SensorDeviceClass.ENUM,
        options=AREA_MODES,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda r, s: r.mode_of(s),
    ),
    AreaSensorDescription(
        key="last_run",
        translation_key="last_run",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda r, s: _ts(r.area_state(s).last_run),
    ),
    AreaSensorDescription(
        key="last_run_minutes",
        translation_key="last_run_minutes",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0,
        value_fn=lambda r, s: r.area_state(s).last_run_minutes,
        attrs_fn=lambda r, s: {"amount": r.area_state(s).last_run_amount},
    ),
    AreaSensorDescription(
        key="compare_minutes",
        translation_key="compare_minutes",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0,
        value_fn=lambda r, s: r.area_state(s).compare_minutes,
    ),
    AreaSensorDescription(
        key="compare_reason",
        translation_key="compare_reason",
        device_class=SensorDeviceClass.ENUM,
        options=REASONS,
        value_fn=lambda r, s: r.area_state(s).compare_reason,
    ),
)


class AreaSensor(AreaEntity, SensorEntity):
    entity_description: AreaSensorDescription

    def __init__(self, runtime, subentry, description: AreaSensorDescription) -> None:
        super().__init__(runtime, subentry, description.key)
        self.entity_description = description
        if description.in_area_unit:
            if runtime.unit_of(subentry.subentry_id) == UNIT_MM:
                self._attr_device_class = SensorDeviceClass.PRECIPITATION
                self._attr_native_unit_of_measurement = UnitOfPrecipitationDepth.MILLIMETERS
            else:
                self._attr_device_class = SensorDeviceClass.DURATION
                self._attr_native_unit_of_measurement = UnitOfTime.MINUTES
            self._attr_suggested_display_precision = 1

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.runtime, self.subentry.subentry_id)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.attrs_fn
        return fn(self.runtime, self.subentry.subentry_id) if fn else None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: QuenchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    async_add_entities([PlantSensor(runtime, d) for d in PLANT_SENSORS])
    for sub_id, sub in runtime.areas.items():
        async_add_entities(
            [AreaSensor(runtime, sub, d) for d in AREA_SENSORS],
            config_subentry_id=sub_id,
        )

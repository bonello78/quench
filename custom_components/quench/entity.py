"""Entità base: impianto e area."""

from __future__ import annotations

from homeassistant.config_entries import ConfigSubentry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .runtime import AreaState, QuenchRuntime

MANUFACTURER = "Quench"


class QuenchEntity(Entity):
    """Si aggiorna quando il runtime segnala un cambiamento."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, runtime: QuenchRuntime) -> None:
        self.runtime = runtime

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, self.runtime.signal, self.async_write_ha_state)
        )


class PlantEntity(QuenchEntity):
    """Entità del dispositivo impianto."""

    def __init__(self, runtime: QuenchRuntime, key: str) -> None:
        super().__init__(runtime)
        entry = runtime.entry
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer=MANUFACTURER,
            model="Impianto",
        )


class AreaEntity(QuenchEntity):
    """Entità del dispositivo area."""

    def __init__(self, runtime: QuenchRuntime, subentry: ConfigSubentry, key: str) -> None:
        super().__init__(runtime)
        self.subentry = subentry
        self._attr_translation_key = key
        self._attr_unique_id = f"{subentry.subentry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, subentry.subentry_id)},
            name=subentry.title,
            manufacturer=MANUFACTURER,
            model="Area",
            via_device=(DOMAIN, runtime.entry.entry_id),
        )

    @property
    def area(self) -> AreaState:
        return self.runtime.area_state(self.subentry.subentry_id)

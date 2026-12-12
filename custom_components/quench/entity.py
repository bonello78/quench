"""Entità base: impianto e area."""

from __future__ import annotations

from homeassistant.config_entries import ConfigSubentry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .runtime import AreaState, QuenchRuntime



class QuenchEntity(Entity):
    """Si aggiorna quando il runtime segnala un cambiamento."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, runtime: QuenchRuntime) -> None:
        self.runtime = runtime

    _object_id_name: str | None = None

    def _apply_name(self, key: str) -> None:
        # translation_key resta (stati, icone); il nome segue la lingua di Quench.
        platform = type(self).__module__.rsplit(".", 1)[-1]
        if name := self.runtime.name_for(platform, key):
            self._attr_name = name
        self._object_id_name = self.runtime.english_name_for(platform, key)

    @property
    def suggested_object_id(self) -> str | None:
        # L'entity ID segue il nome inglese (es. switch.irrigazione_winter_mode),
        # non quello mostrato: così non cambia con la lingua.
        return self._object_id_name or super().suggested_object_id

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
        self._apply_name(key)
        # Il dispositivo lo crea __init__ (_register_devices): qui basta collegarsi.
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})


class AreaEntity(QuenchEntity):
    """Entità del dispositivo area."""

    def __init__(self, runtime: QuenchRuntime, subentry: ConfigSubentry, key: str) -> None:
        super().__init__(runtime)
        self.subentry = subentry
        self._attr_translation_key = key
        self._attr_unique_id = f"{subentry.subentry_id}_{key}"
        self._apply_name(key)
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, subentry.subentry_id)})

    @property
    def area(self) -> AreaState:
        return self.runtime.area_state(self.subentry.subentry_id)

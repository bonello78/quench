"""Quench: gestione multiarea dell'irrigazione."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .const import DOMAIN, PLATFORMS
from .runtime import QuenchRuntime

type QuenchConfigEntry = ConfigEntry[QuenchRuntime]


async def async_setup_entry(hass: HomeAssistant, entry: QuenchConfigEntry) -> bool:
    runtime = QuenchRuntime(hass, entry)
    await runtime.async_load()
    entry.runtime_data = runtime

    _remove_orphan_devices(hass, entry)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # Opzioni modificate o aree aggiunte/tolte: ricarica.
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: QuenchConfigEntry) -> bool:
    await entry.runtime_data.async_flush()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: QuenchConfigEntry) -> None:
    runtime = QuenchRuntime(hass, entry)
    await runtime.async_remove_store()


async def _async_reload(hass: HomeAssistant, entry: QuenchConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


def _remove_orphan_devices(hass: HomeAssistant, entry: QuenchConfigEntry) -> None:
    """Toglie i dispositivi di aree eliminate."""
    registry = dr.async_get(hass)
    valid = {(DOMAIN, entry.entry_id)} | {
        (DOMAIN, sub_id) for sub_id in entry.runtime_data.areas
    }
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if not device.identifiers & valid:
            registry.async_remove_device(device.id)

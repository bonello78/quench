"""Quench: irrigazione multiarea per Home Assistant."""

from __future__ import annotations

import inspect
from datetime import timedelta
import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, PLATFORMS, STRATEGY_URL, VERSION
from . import services, websocket
from .migration import async_check_legacy, async_migrate_entry
from .runtime import QuenchRuntime

_LOGGER = logging.getLogger(__name__)

type QuenchConfigEntry = ConfigEntry[QuenchRuntime]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    websocket.async_register(hass)
    services.async_register(hass)
    await _async_register_frontend(hass)
    return True


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Serve la strategia di dashboard e la carica in ogni pagina."""
    if getattr(hass, "http", None) is None:
        return
    try:
        from homeassistant.components.frontend import add_extra_js_url
        from homeassistant.components.http import StaticPathConfig

        path = Path(__file__).parent / "frontend" / "quench-strategy.js"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STRATEGY_URL, str(path), True)]
        )
        add_extra_js_url(hass, f"{STRATEGY_URL}?v={VERSION}")
    except Exception as err:  # il frontend non è indispensabile al motore
        _LOGGER.warning("Strategia di dashboard non registrata: %s", err)


async def async_setup_entry(hass: HomeAssistant, entry: QuenchConfigEntry) -> bool:
    runtime = QuenchRuntime(hass, entry)
    entry.runtime_data = runtime
    _remove_orphan_devices(hass, entry)
    _register_devices(hass, entry)

    await runtime.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await _async_watch_legacy(hass, entry)
    return True


async def _async_watch_legacy(hass: HomeAssistant, entry: QuenchConfigEntry) -> None:
    """Finché qualcosa usa ancora lo switch vecchio c'è una riparazione, che si chiude da sola."""
    if not await async_check_legacy(hass, entry):
        return

    async def recheck(_now) -> None:
        await async_check_legacy(hass, entry)

    entry.async_on_unload(async_track_time_interval(hass, recheck, timedelta(hours=6)))


async def async_unload_entry(hass: HomeAssistant, entry: QuenchConfigEntry) -> bool:
    await entry.runtime_data.executor.async_shutdown()
    await entry.runtime_data.async_flush()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: QuenchConfigEntry) -> None:
    await QuenchRuntime(hass, entry).async_remove_store()


async def _async_reload(hass: HomeAssistant, entry: QuenchConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


MANUFACTURER = "Quench"


def _register_devices(hass: HomeAssistant, entry: QuenchConfigEntry) -> None:
    """Crea il dispositivo impianto e, sotto, uno per area."""
    registry = dr.async_get(hass)
    plant = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer=MANUFACTURER,
        model="Impianto",
        sw_version=VERSION,
    )
    # HA 2026.11 sostituisce via_device con via_device_id: uso quello disponibile.
    params = inspect.signature(registry.async_get_or_create).parameters
    via = (
        {"via_device_id": plant.id}
        if "via_device_id" in params
        else {"via_device": (DOMAIN, entry.entry_id)}
    )
    for sub_id, sub in entry.runtime_data.areas.items():
        registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            config_subentry_id=sub_id,
            identifiers={(DOMAIN, sub_id)},
            name=sub.title,
            manufacturer=MANUFACTURER,
            model="Area",
            sw_version=VERSION,
            **via,
        )


def _remove_orphan_devices(hass: HomeAssistant, entry: QuenchConfigEntry) -> None:
    """Toglie i dispositivi di aree eliminate."""
    registry = dr.async_get(hass)
    valid = {(DOMAIN, entry.entry_id)} | {(DOMAIN, sub_id) for sub_id in entry.runtime_data.areas}
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if not device.identifiers & valid:
            registry.async_remove_device(device.id)

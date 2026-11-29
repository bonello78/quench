"""Servizi di Quench."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, device_registry as dr

from .const import DOMAIN

SERVICE_START_AREA = "start_area"
SERVICE_STOP_ALL = "stop_all"
SERVICE_SKIP_NEXT = "skip_next"
SERVICE_PAUSE = "pause"

AREA_SCHEMA = vol.Schema({vol.Required("area"): cv.string})
START_SCHEMA = AREA_SCHEMA.extend(
    {vol.Optional("duration"): vol.All(vol.Coerce(float), vol.Range(min=1, max=240))}
)
PAUSE_SCHEMA = vol.Schema({vol.Required("days"): vol.All(vol.Coerce(int), vol.Range(min=0, max=30))})


def _runtimes(hass: HomeAssistant):
    return [e.runtime_data for e in hass.config_entries.async_loaded_entries(DOMAIN)]


def _resolve(hass: HomeAssistant, device_id: str):
    """Dispositivo area -> (runtime, subentry_id)."""
    device = dr.async_get(hass).async_get(device_id)
    if device is not None:
        for runtime in _runtimes(hass):
            for domain, ident in device.identifiers:
                if domain == DOMAIN and ident in runtime.areas:
                    return runtime, ident
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="unknown_area", translation_placeholders={"area": device_id}
    )


def async_register(hass: HomeAssistant) -> None:
    async def start_area(call: ServiceCall) -> None:
        runtime, sub_id = _resolve(hass, call.data["area"])
        await runtime.async_start_area(sub_id, call.data.get("duration"), "service")

    async def skip_next(call: ServiceCall) -> None:
        runtime, sub_id = _resolve(hass, call.data["area"])
        runtime.async_skip_next(sub_id)

    async def stop_all(call: ServiceCall) -> None:
        for runtime in _runtimes(hass):
            runtime.executor.stop_all()

    async def pause(call: ServiceCall) -> None:
        for runtime in _runtimes(hass):
            runtime.set_pause_days(call.data["days"])
            runtime.async_changed()

    hass.services.async_register(DOMAIN, SERVICE_START_AREA, start_area, schema=START_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SKIP_NEXT, skip_next, schema=AREA_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_STOP_ALL, stop_all, schema=vol.Schema({}))
    hass.services.async_register(DOMAIN, SERVICE_PAUSE, pause, schema=PAUSE_SCHEMA)

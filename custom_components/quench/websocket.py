"""API websocket per la vista Admin della dashboard. Solo amministratori."""

from __future__ import annotations

from types import MappingProxyType
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, SUBENTRY_AREA
from .validation import AREA_DEFAULTS, PLANT_DEFAULTS, validate_area, validate_plant


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_get_config)
    websocket_api.async_register_command(hass, ws_save_plant)
    websocket_api.async_register_command(hass, ws_save_area)
    websocket_api.async_register_command(hass, ws_delete_area)


def _entry(hass: HomeAssistant, entry_id: str) -> ConfigEntry | None:
    entry = hass.config_entries.async_get_entry(entry_id)
    return entry if entry and entry.domain == DOMAIN else None


def _serialize(entry: ConfigEntry) -> dict[str, Any]:
    return {
        "entry_id": entry.entry_id,
        "title": entry.title,
        "plant": {**PLANT_DEFAULTS, **entry.data, **entry.options},
        "areas": [
            {"subentry_id": sub_id, "title": sub.title, "data": {**AREA_DEFAULTS, **sub.data}}
            for sub_id, sub in entry.subentries.items()
            if sub.subentry_type == SUBENTRY_AREA
        ],
    }


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "quench/get_config"})
@callback
def ws_get_config(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entries = hass.config_entries.async_entries(DOMAIN)
    connection.send_result(msg["id"], {"entries": [_serialize(e) for e in entries]})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "quench/save_plant",
        vol.Required("entry_id"): str,
        vol.Optional("title"): str,
        vol.Required("plant"): dict,
    }
)
@callback
def ws_save_plant(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass, msg["entry_id"])
    if entry is None:
        connection.send_error(msg["id"], "not_found", "Impianto non trovato")
        return
    data, errors = validate_plant(msg["plant"])
    if errors:
        connection.send_result(msg["id"], {"success": False, "errors": errors})
        return
    title = (msg.get("title") or entry.title).strip() or entry.title
    hass.config_entries.async_update_entry(entry, title=title, options=data)
    connection.send_result(msg["id"], {"success": True})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "quench/save_area",
        vol.Required("entry_id"): str,
        vol.Optional("subentry_id"): vol.Any(str, None),
        vol.Required("title"): str,
        vol.Required("area"): dict,
    }
)
@callback
def ws_save_area(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass, msg["entry_id"])
    if entry is None:
        connection.send_error(msg["id"], "not_found", "Impianto non trovato")
        return
    sub_id = msg.get("subentry_id")
    if sub_id and sub_id not in entry.subentries:
        connection.send_error(msg["id"], "not_found", "Area non trovata")
        return

    data, errors = validate_area(entry, msg["area"], sub_id)
    title = msg["title"].strip()
    if not title:
        errors["name"] = "required"
    if errors:
        connection.send_result(msg["id"], {"success": False, "errors": errors})
        return

    if sub_id:
        hass.config_entries.async_update_subentry(
            entry, entry.subentries[sub_id], title=title, data=data
        )
    else:
        subentry = ConfigSubentry(
            data=MappingProxyType(data), subentry_type=SUBENTRY_AREA, title=title, unique_id=None
        )
        hass.config_entries.async_add_subentry(entry, subentry)
        sub_id = subentry.subentry_id
    connection.send_result(msg["id"], {"success": True, "subentry_id": sub_id})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "quench/delete_area",
        vol.Required("entry_id"): str,
        vol.Required("subentry_id"): str,
    }
)
@callback
def ws_delete_area(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    entry = _entry(hass, msg["entry_id"])
    if entry is None or msg["subentry_id"] not in entry.subentries:
        connection.send_error(msg["id"], "not_found", "Area non trovata")
        return
    hass.config_entries.async_remove_subentry(entry, msg["subentry_id"])
    connection.send_result(msg["id"], {"success": True})

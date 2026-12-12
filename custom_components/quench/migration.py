"""Passaggio da "Irrigazione automatica" a "Modalità inverno" (0.11) e relativa riparazione."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, ENTRY_VERSION, STORAGE_VERSION

_LOGGER = logging.getLogger(__name__)

# Dove un riferimento allo switch vecchio può stare, relativo alla cartella di config.
_FILES = ("automations.yaml", "scripts.yaml", "scenes.yaml", "configuration.yaml")


def issue_id(entry: ConfigEntry) -> str:
    return f"legacy_switch_{entry.entry_id}"


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Versione 1 -> 2: lo switch "Irrigazione automatica" diventa "Modalità inverno"."""
    if entry.version > ENTRY_VERSION:
        return False  # creata da una versione più nuova
    if entry.version == 1:
        store: Store[dict] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        raw = await store.async_load() or {}
        # Automatica accesa = inverno spento, e al contrario.
        winter = not raw.pop("master", True)
        raw["winter"] = winter
        raw["winter_since"] = dt_util.now().isoformat() if winter else None
        for area in raw.get("areas", {}).values():
            for key in ("compare_reason", "last_skip_reason"):
                if area.get(key) == "disabled":  # "Irrigazione automatica spenta"
                    area[key] = "winter"
        registry = er.async_get(hass)
        old = registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_master")
        if old:
            registry.async_remove(old)
            raw["legacy_entity"] = old
        await store.async_save(raw)
        hass.config_entries.async_update_entry(entry, version=2)
        _LOGGER.info(
            "Quench: migrato alla modalità inverno (%s)", "accesa" if winter else "spenta"
        )
    return True


def _scan(config_dir: str, entity_id: str) -> list[str]:
    root = Path(config_dir)
    found = []
    candidates = [root / name for name in _FILES]
    candidates += sorted((root / ".storage").glob("lovelace*"))
    for path in candidates:
        try:
            if entity_id in path.read_text(encoding="utf-8", errors="ignore"):
                found.append(path.name)
        except OSError:
            continue
    return found


async def async_check_legacy(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Apre o chiude la riparazione. Restituisce True finché ci sono riferimenti."""
    runtime = entry.runtime_data
    entity_id = runtime.state.legacy_entity
    if not entity_id:
        return False
    files = await hass.async_add_executor_job(_scan, hass.config.config_dir, entity_id)
    if files:
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id(entry),
            is_fixable=False,
            is_persistent=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key="legacy_switch",
            translation_placeholders={"entity_id": entity_id, "files": ", ".join(files)},
        )
        return True
    ir.async_delete_issue(hass, DOMAIN, issue_id(entry))
    runtime.state.legacy_entity = None
    runtime.async_changed()
    return False

"""Fixture comuni: impianto creato come farebbe l'utente (nome + vista Admin)."""

from __future__ import annotations

import pytest

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.quench.const import DOMAIN

TEMP = "sensor.temp_out"
RAIN = "sensor.rain_day"

PLANT = {
    "temperature_sensor": TEMP,
    "rain_sensor": RAIN,
    "rain_skip_threshold": 3,
    "temperature_reference": "mean_3d",
    "table_output": "mm_week",
    "temperature_table": "18: 10\n10: 0\n24: 20",
}

PRATO = {
    "switches": ["switch.prato"],
    "switch_mode": "serial",
    "unit": "mm",
    "flow_rate": 12.0,
    "min_duration": 2,
    "max_duration": 60,
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


def device_for(hass, entry, identifier):
    """Dispositivo dato l'identificativo, senza async_get_device (deprecata in 2026.11)."""
    from homeassistant.helpers import device_registry as dr

    for device in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id):
        if (DOMAIN, identifier) in device.identifiers:
            return device
    return None


class Quench:
    """Pilota l'integrazione come la vista Admin."""

    def __init__(self, hass: HomeAssistant, ws) -> None:
        self.hass = hass
        self.ws = ws
        self._id = 0

    @property
    def entry(self):
        return self.hass.config_entries.async_entries(DOMAIN)[0]

    async def call(self, **msg):
        self._id += 1
        await self.ws.send_json({"id": self._id, **msg})
        res = await self.ws.receive_json()
        await self.hass.async_block_till_done()
        return res

    async def create(self, name="Irrigazione"):
        result = await self.hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert set(result["data_schema"].schema) == {"name"}
        await self.hass.config_entries.flow.async_configure(result["flow_id"], {"name": name})
        await self.hass.async_block_till_done()

    async def plant(self, data=None, title=None):
        msg = {"type": "quench/save_plant", "entry_id": self.entry.entry_id, "plant": data or PLANT}
        if title:
            msg["title"] = title
        return await self.call(**msg)

    async def area(self, title, data, subentry_id=None):
        return await self.call(
            type="quench/save_area", entry_id=self.entry.entry_id,
            subentry_id=subentry_id, title=title, area=data,
        )

    def eid(self, key, area=None):
        reg = er.async_get(self.hass)
        sub_id = None
        if area:
            sub_id = next(s for s, sub in self.entry.subentries.items() if sub.title == area)
        for e in reg.entities.values():
            if (
                e.config_entry_id == self.entry.entry_id
                and e.translation_key == key
                and (sub_id is None or e.config_subentry_id == sub_id)
            ):
                return e.entity_id
        raise KeyError(key)

    def val(self, key, area=None):
        return self.hass.states.get(self.eid(key, area)).state


@pytest.fixture
async def quench(hass: HomeAssistant, hass_ws_client):
    hass.states.async_set(TEMP, "25", {"unit_of_measurement": "°C", "device_class": "temperature"})
    hass.states.async_set(RAIN, "0", {"unit_of_measurement": "mm"})
    hass.states.async_set("switch.prato", "off")
    q = Quench(hass, None)
    await q.create()
    q.ws = await hass_ws_client(hass)
    return q


@pytest.fixture
async def ready(quench):
    res = await quench.plant()
    assert res["result"]["success"], res
    res = await quench.area("Prato", PRATO)
    assert res["result"]["success"], res
    return quench

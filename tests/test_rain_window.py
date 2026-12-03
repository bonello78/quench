"""Pioggia nel bilancio: settimana in corso oppure ultimi 7 giorni."""

from __future__ import annotations

from datetime import date, datetime

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.quench.runtime import _rain_last_days, _record_rain_day

from .conftest import PLANT, RAIN


def test_record_rain_day_ignores_yesterday_total_after_midnight():
    days = {"2026-06-13": 12.0}
    # 00:00:10, il sensore mostra ancora il totale di ieri: non è pioggia di oggi
    _record_rain_day(days, date(2026, 6, 14), 12.0, reset=False)
    assert "2026-06-14" not in days
    # si azzera, poi piove
    _record_rain_day(days, date(2026, 6, 14), 0.0, reset=True)
    _record_rain_day(days, date(2026, 6, 14), 3.4, reset=False)
    assert days == {"2026-06-13": 12.0, "2026-06-14": 3.4}


def test_record_rain_day_prunes_old_days():
    days = {"2026-06-01": 5.0, "2026-06-06": 1.0}
    _record_rain_day(days, date(2026, 6, 14), 2.0, reset=False)
    assert days == {"2026-06-06": 1.0, "2026-06-14": 2.0}


def test_rain_last_days_window():
    days = {"2026-06-07": 50.0, "2026-06-08": 1.0, "2026-06-13": 20.0, "2026-06-14": 2.0}
    # domenica 14: dal lunedì 8 a oggi
    assert _rain_last_days(days, date(2026, 6, 14), 7) == 23.0
    # lunedì 15: entra ancora sabato 13 e domenica 14, esce lunedì 8
    assert _rain_last_days(days, date(2026, 6, 15), 7) == 22.0


def _local(y, m, d, h):
    return dt_util.as_utc(datetime(y, m, d, h, tzinfo=dt_util.get_default_time_zone()))


async def test_weekend_rain_counts_on_monday(ready, hass: HomeAssistant, freezer):
    q = ready
    await q.plant({**PLANT, "rain_window": "rolling_7d"})

    freezer.move_to(_local(2026, 6, 13, 18))  # sabato
    hass.states.async_set(RAIN, "15")
    await hass.async_block_till_done()

    freezer.move_to(_local(2026, 6, 15, 0))  # lunedì, il sensore si azzera
    hass.states.async_set(RAIN, "0")
    await hass.async_block_till_done()
    runtime = q.entry.runtime_data
    runtime._roll_week()
    runtime.async_changed()
    await hass.async_block_till_done()

    # 15 mm del sabato contano ancora: fabbisogno 20, residuo 5
    assert float(q.val("rain_week")) == 15
    assert float(q.val("residual")) == 5

    # Con la settimana in corso il lunedì riparte da zero
    await q.plant({**PLANT, "rain_window": "week"})
    assert float(q.val("rain_week")) == 0
    assert float(q.val("residual")) == 20


async def test_rain_window_is_validated(ready):
    res = await ready.plant({**PLANT, "rain_window": "fortnight"})
    assert res["result"]["success"] is False
    assert res["result"]["errors"]["rain_window"] == "invalid_choice"

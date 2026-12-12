"""Motore di Quench: stato, osservazione, calcoli e programma.

Ogni area ha una modalità:
- ombra: Quench non tocca gli switch. Li osserva (comandati da altri, es.
  Node-RED), conta l'acqua data e, agli orari del programma, registra cosa
  avrebbe fatto;
- attiva: agli orari del programma Quench decide e irriga lui, tramite
  l'Executor (coda, serie o parallelo, sicurezze).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
import json
import logging
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Context, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import calc, schedule
from .const import (
    CONF_AREA_TABLE,
    CONF_BASE_VALUE,
    CONF_DAYS,
    CONF_FLOW_RATE,
    CONF_LANGUAGE,
    CONF_MAX_DURATION,
    CONF_MIN_DURATION,
    CONF_MODE,
    CONF_RAIN_24H_SENSOR,
    CONF_RAIN_SENSOR,
    CONF_RAIN_SKIP,
    CONF_RAIN_WEEK_SENSOR,
    CONF_RAIN_WINDOW,
    RAIN_WINDOW_ROLLING,
    CONF_RUNS_PER_WEEK,
    CONF_SWITCHES,
    CONF_TABLE_OUTPUT,
    CONF_TEMP_REFERENCE,
    CONF_TEMP_SENSOR,
    CONF_TEMP_TABLE,
    CONF_TIMES,
    CONF_UNIT,
    CONF_WEATHER,
    DEFAULT_MANUAL_DURATION,
    DEFAULT_MAX_DURATION,
    DEFAULT_MIN_DURATION,
    DEFAULT_RAIN_SKIP,
    DOMAIN,
    EVAL_INTERVAL_MIN,
    EVENT_SHADOW_RUN,
    EVENT_SKIPPED,
    EVENT_WINTER_CHANGED,
    MODE_ACTIVE,
    MODE_SHADOW,
    REASON_RUN,
    REASON_WINTER,
    REASON_SKIP_NEXT,
    SIGNAL_UPDATE,
    STATE_IDLE,
    STATE_PAUSED,
    STATE_RUNNING,
    STATE_WINTER,
    STORAGE_VERSION,
    SUBENTRY_AREA,
    TEMP_REF_MAX_YESTERDAY,
    TEMP_REF_MEAN_7D,
    TEMP_REFRESH_MIN,
    UNIT_MM,
)
from .executor import Executor, Job
from .table import lookup, parse_table

_LOGGER = logging.getLogger(__name__)
SAVE_DELAY = 5


def _week_id(day: date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number


def _rows(text: str | None) -> list[tuple[float, float]]:
    if not text or not text.strip():
        return []
    try:
        return parse_table(text)
    except ValueError:
        return []


# ------------------------------------------------------------------ stato


@dataclass
class AreaState:
    """Persistito."""

    enabled: bool = True
    manual_duration: float = DEFAULT_MANUAL_DURATION
    week_total: float = 0.0
    last_run: str | None = None
    last_run_minutes: float | None = None
    last_run_amount: float | None = None
    # Cosa avrebbe fatto Quench quando è partito l'ultimo run reale.
    compare_minutes: float | None = None
    compare_reason: str | None = None
    # Programma
    skip_next: bool = False
    last_skip_reason: str | None = None
    last_skip_at: str | None = None
    last_shadow_at: str | None = None  # ultimo run "a vuoto" in modalità ombra
    last_shadow_minutes: float | None = None

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> AreaState:
        known = cls.__dataclass_fields__
        return cls(**{k: v for k, v in raw.items() if k in known})


@dataclass
class AreaLive:
    """Calcolato, non persistito."""

    need: float | None = None
    rain: float = 0.0
    residual: float | None = None
    coverage: float | None = None
    reason: str | None = None
    minutes: float = 0.0
    running: bool = False
    # inizio apertura per switch, e minuti per switch nella sessione corrente
    starts: dict[str, datetime] = field(default_factory=dict)
    session: dict[str, float] = field(default_factory=dict)


@dataclass
class PlantState:
    """Persistito."""

    winter: bool = False  # modalità inverno: nessun automatismo
    winter_since: str | None = None
    # Switch "Irrigazione automatica" di prima della 0.11, finché i riferimenti non spariscono
    legacy_entity: str | None = None
    pause_until: str | None = None  # data ISO, esclusa
    week_id: str | None = None
    rain_closed: float = 0.0  # pioggia dei giorni chiusi della settimana
    rain_last: float = 0.0  # ultima lettura del sensore giornaliero
    rain_days: dict[str, float] = field(default_factory=dict)  # data ISO -> mm del giorno
    areas: dict[str, AreaState] = field(default_factory=dict)


@dataclass
class PlantLive:
    ref_temperature: float | None = None
    table_value: float | None = None
    rain_forecast: float | None = None
    rain_recent: float | None = None


# ------------------------------------------------------------------ runtime


class QuenchRuntime:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.state = PlantState()
        self.live = PlantLive()
        self.area_live: dict[str, AreaLive] = {}
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self.signal = SIGNAL_UPDATE.format(entry_id=entry.entry_id)
        self._switch_area: dict[str, str] = {}
        self.executor = Executor(hass, self)
        # Nomi delle entità nella lingua scelta in Admin; vuoto = lingua di sistema.
        self.names: dict[str, dict[str, str]] = {}
        self.names_en: dict[str, dict[str, str]] = {}

    # ------------------------------------------------------------ config

    @property
    def plant_config(self) -> dict[str, Any]:
        return {**self.entry.data, **self.entry.options}

    @property
    def areas(self) -> dict[str, ConfigSubentry]:
        return {
            sub_id: sub
            for sub_id, sub in self.entry.subentries.items()
            if sub.subentry_type == SUBENTRY_AREA
        }

    def area_state(self, subentry_id: str) -> AreaState:
        return self.state.areas.setdefault(subentry_id, AreaState())

    def mode_of(self, subentry_id: str) -> str:
        sub = self.areas.get(subentry_id)
        return sub.data.get(CONF_MODE, MODE_SHADOW) if sub else MODE_SHADOW

    def next_run(self, subentry_id: str) -> datetime | None:
        sub = self.areas.get(subentry_id)
        if sub is None:
            return None
        return schedule.next_run(
            sub.data.get(CONF_DAYS, []), sub.data.get(CONF_TIMES, []), dt_util.now()
        )

    def live_for(self, subentry_id: str) -> AreaLive:
        return self.area_live.setdefault(subentry_id, AreaLive())

    @property
    def rain_rolling(self) -> bool:
        return self.plant_config.get(CONF_RAIN_WINDOW) == RAIN_WINDOW_ROLLING

    @property
    def rain_week(self) -> float:
        """Pioggia che entra nel bilancio: settimana in corso o ultimi 7 giorni."""
        if self.rain_rolling:
            return round(_rain_last_days(self.state.rain_days, dt_util.now().date(), 7), 1)
        sensor = self.plant_config.get(CONF_RAIN_WEEK_SENSOR)
        if sensor:
            state = self.hass.states.get(sensor)
            value = _float(state.state) if state else None
            return max(0.0, value or 0.0)
        return max(0.0, self.state.rain_closed + self.state.rain_last)

    @property
    def pause_days_left(self) -> int:
        if not self.state.pause_until:
            return 0
        left = (date.fromisoformat(self.state.pause_until) - dt_util.now().date()).days
        return max(0, left)

    def set_pause_days(self, days: int) -> None:
        self.state.pause_until = (
            (dt_util.now().date() + timedelta(days=days)).isoformat() if days > 0 else None
        )

    @callback
    def set_winter(self, enabled: bool, context: Context | None = None) -> None:
        """Accende o spegne la modalità inverno. Non ricarica niente."""
        if enabled == self.state.winter:
            return
        self.state.winter = enabled
        self.state.winter_since = dt_util.now().isoformat() if enabled else None
        if enabled:
            # Chiude subito un run programmato in corso; quello a mano finisce.
            self.executor.stop_scheduled()
        _LOGGER.info("Quench: modalità inverno %s", "accesa" if enabled else "spenta")
        self.hass.bus.async_fire(
            EVENT_WINTER_CHANGED,
            {"entry_id": self.entry.entry_id, "enabled": enabled},
            context=context,
        )
        self.async_changed()

    @property
    def status(self) -> str:
        if self.state.winter:
            return STATE_WINTER
        if self.pause_days_left > 0:
            return STATE_PAUSED
        if self.executor.current or any(live.running for live in self.area_live.values()):
            return STATE_RUNNING
        return STATE_IDLE

    # ------------------------------------------------------------ ciclo di vita

    @property
    def language(self) -> str:
        return self.plant_config.get(CONF_LANGUAGE, "auto")

    async def _async_load_names(self) -> None:
        base = Path(__file__).parent / "translations"

        def _read(language: str) -> dict[str, dict[str, str]]:
            data = json.loads((base / f"{language}.json").read_text(encoding="utf-8"))
            return {
                platform: {key: item.get("name", "") for key, item in items.items()}
                for platform, items in data.get("entity", {}).items()
            }

        # Gli entity ID nascono sempre dai nomi inglesi, qualunque sia la lingua.
        try:
            self.names_en = await self.hass.async_add_executor_job(_read, "en")
        except (OSError, ValueError) as err:
            _LOGGER.warning("Traduzioni en non caricate: %s", err)
            self.names_en = {}
        if self.language == "auto":
            self.names = {}
            return
        try:
            self.names = await self.hass.async_add_executor_job(_read, self.language)
        except (OSError, ValueError) as err:
            _LOGGER.warning("Traduzioni %s non caricate: %s", self.language, err)
            self.names = {}

    def name_for(self, platform: str, key: str) -> str | None:
        return self.names.get(platform, {}).get(key) or None

    def english_name_for(self, platform: str, key: str) -> str | None:
        return self.names_en.get(platform, {}).get(key) or None

    async def async_start(self) -> None:
        await self._async_load()
        await self._async_load_names()
        self._roll_week()
        self._read_rain(self.hass.states.get(self.plant_config.get(CONF_RAIN_SENSOR, "")))

        for sub_id, sub in self.areas.items():
            for switch in sub.data.get(CONF_SWITCHES, []):
                self._switch_area[switch] = sub_id
                current = self.hass.states.get(switch)
                if current and current.state == STATE_ON:
                    live = self.live_for(sub_id)
                    live.starts[switch] = current.last_changed
                    live.running = True

        unsub = self.entry.async_on_unload
        if self._switch_area:
            unsub(async_track_state_change_event(
                self.hass, list(self._switch_area), self._on_switch
            ))
        if rain := self.plant_config.get(CONF_RAIN_SENSOR):
            unsub(async_track_state_change_event(self.hass, [rain], self._on_rain))
        if temp := self.plant_config.get(CONF_TEMP_SENSOR):
            unsub(async_track_state_change_event(self.hass, [temp], self._on_input))
        extra = [
            e for e in (
                self.plant_config.get(CONF_RAIN_24H_SENSOR),
                self.plant_config.get(CONF_RAIN_WEEK_SENSOR),
            ) if e
        ]
        if extra:
            unsub(async_track_state_change_event(self.hass, extra, self._on_any))
        unsub(async_track_time_interval(
            self.hass, self._on_tick, timedelta(minutes=EVAL_INTERVAL_MIN)
        ))
        unsub(async_track_time_interval(
            self.hass, self._on_refresh, timedelta(minutes=TEMP_REFRESH_MIN)
        ))
        unsub(async_track_time_change(self.hass, self._on_minute, second=0))

        # Sicurezza dopo un riavvio: nelle aree attive nessuno switch resta acceso
        # senza un run di Quench che lo governi.
        for sub_id, sub in self.areas.items():
            if self.mode_of(sub_id) != MODE_ACTIVE:
                continue
            accesi = [
                s for s in sub.data.get(CONF_SWITCHES, [])
                if (st := self.hass.states.get(s)) and st.state == STATE_ON
            ]
            if accesi:
                _LOGGER.warning("Quench: spengo %s, accesi all'avvio senza un run", accesi)
                self.hass.async_create_task(
                    self.hass.services.async_call("switch", "turn_off", {"entity_id": accesi})
                )

        await self.async_refresh_inputs()

    async def _async_load(self) -> None:
        try:
            raw = await self._store.async_load() or {}
        except Exception as err:  # storage illeggibile: si riparte da spenta
            _LOGGER.warning("Quench: storage illeggibile (%s), modalità inverno spenta", err)
            raw = {}
        else:
            if not raw and self.areas:
                _LOGGER.warning("Quench: storage mancante, modalità inverno spenta")
        winter = raw.get("winter", False)
        self.state = PlantState(
            winter=winter,
            winter_since=raw.get("winter_since") if winter else None,
            legacy_entity=raw.get("legacy_entity"),
            pause_until=raw.get("pause_until"),
            week_id=raw.get("week_id"),
            rain_closed=raw.get("rain_closed", 0.0),
            rain_last=raw.get("rain_last", 0.0),
            rain_days=dict(raw.get("rain_days", {})),
            areas={
                sub_id: AreaState.from_dict(area_raw)
                for sub_id, area_raw in raw.get("areas", {}).items()
                if sub_id in self.areas
            },
        )
        for sub_id in self.areas:
            self.area_state(sub_id)

    def _data_to_save(self) -> dict[str, Any]:
        return {
            "winter": self.state.winter,
            "winter_since": self.state.winter_since,
            "legacy_entity": self.state.legacy_entity,
            "pause_until": self.state.pause_until,
            "week_id": self.state.week_id,
            "rain_closed": self.state.rain_closed,
            "rain_last": self.state.rain_last,
            "rain_days": self.state.rain_days,
            "areas": {sub_id: vars(a) for sub_id, a in self.state.areas.items()},
        }

    async def async_flush(self) -> None:
        await self._store.async_save(self._data_to_save())

    async def async_remove_store(self) -> None:
        await self._store.async_remove()

    @callback
    def async_changed(self) -> None:
        """Ricalcola, salva con ritardo e avvisa le entità."""
        self._evaluate()
        self._store.async_delay_save(self._data_to_save, SAVE_DELAY)
        async_dispatcher_send(self.hass, self.signal)

    # ------------------------------------------------------------ settimana

    def _roll_week(self) -> None:
        week = _week_id(dt_util.now().date())
        if self.state.week_id == week:
            return
        if self.state.week_id is not None:
            _LOGGER.debug("Nuova settimana %s: azzero accumulatori", week)
        self.state.week_id = week
        for area in self.state.areas.values():
            area.week_total = 0.0
        # Il sensore giornaliero può non essersi ancora azzerato: parto da -lettura
        # così il totale settimanale riparte da 0 e torna pari al reset del sensore.
        self.state.rain_closed = -self.state.rain_last

    # ------------------------------------------------------------ pioggia

    def _read_rain(self, state) -> None:
        if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return
        value = _float(state.state)
        if value is None:
            return
        reset = value < self.state.rain_last - 0.05
        if reset:
            # Il sensore giornaliero si è azzerato: chiudo il giorno.
            self.state.rain_closed += self.state.rain_last
        self.state.rain_last = value
        _record_rain_day(self.state.rain_days, dt_util.now().date(), value, reset)

    @callback
    def _on_rain(self, event: Event[EventStateChangedData]) -> None:
        self._roll_week()
        self._read_rain(event.data["new_state"])
        self.async_changed()

    # ------------------------------------------------------------ switch

    @callback
    def _on_switch(self, event: Event[EventStateChangedData]) -> None:
        switch = event.data["entity_id"]
        sub_id = self._switch_area.get(switch)
        new, old = event.data["new_state"], event.data["old_state"]
        if sub_id is None or new is None:
            return
        live = self.live_for(sub_id)
        area = self.area_state(sub_id)
        now = dt_util.utcnow()
        was_on = old is not None and old.state == STATE_ON

        if new.state == STATE_UNAVAILABLE and self.executor.is_running(sub_id):
            _LOGGER.warning("Quench: %s non disponibile, interrompo il run", switch)
            self.executor.abort_current()

        if new.state == STATE_ON and not was_on:
            if not live.starts:
                # Inizio di un run reale: fotografo la decisione di Quench.
                self._evaluate()
                area.compare_minutes = live.minutes
                area.compare_reason = live.reason
                live.session = {}
            live.starts[switch] = now
            live.running = True
        elif was_on and new.state != STATE_ON:
            start = live.starts.pop(switch, None)
            if start is not None:
                minutes = (now - start).total_seconds() / 60
                live.session[switch] = live.session.get(switch, 0.0) + minutes
            if not live.starts:
                live.running = False
                self._close_session(sub_id, now)
        self.async_changed()

    def _close_session(self, sub_id: str, end: datetime) -> None:
        live = self.live_for(sub_id)
        session, live.session = live.session, {}
        if not session:
            return
        # Ogni switch bagna la sua parte dell'area: conta la media per switch.
        minutes = sum(session.values()) / len(session)
        sub = self.areas[sub_id]
        amount = calc.from_minutes(minutes, sub.data[CONF_UNIT], sub.data.get(CONF_FLOW_RATE))
        area = self.area_state(sub_id)
        self._roll_week()
        area.week_total += amount or 0.0
        area.last_run = end.isoformat()
        area.last_run_minutes = round(minutes, 1)
        area.last_run_amount = round(amount, 2) if amount is not None else None
        _LOGGER.debug("Run reale chiuso su %s: %.1f min, %s", sub.title, minutes, amount)
        self.hass.bus.async_fire(
            f"{DOMAIN}_run_observed",
            {
                "entry_id": self.entry.entry_id,
                "area": sub.title,
                "minutes": area.last_run_minutes,
                "amount": area.last_run_amount,
                "quench_minutes": area.compare_minutes,
                "quench_reason": area.compare_reason,
            },
        )

    # ------------------------------------------------------------ ingressi esterni

    @callback
    def _on_input(self, event: Event[EventStateChangedData]) -> None:
        # La temperatura di riferimento si aggiorna nel refresh orario; qui serve
        # solo come ripiego quando il recorder non ha ancora statistiche.
        if self.live.ref_temperature is None:
            self.async_changed()

    @callback
    def _on_any(self, _event: Event[EventStateChangedData]) -> None:
        self.async_changed()

    async def _on_tick(self, _now: datetime) -> None:
        self._roll_week()
        self.async_changed()

    async def _on_refresh(self, _now: datetime) -> None:
        await self.async_refresh_inputs()

    async def async_refresh_inputs(self) -> None:
        if self.rain_rolling:
            await self._async_seed_rain_days()
        self.live.ref_temperature = await self._async_reference_temperature()
        self.live.rain_forecast = await self._async_rain_forecast()
        self.async_changed()

    async def _async_seed_rain_days(self) -> None:
        """Riempie dai dati del recorder i giorni passati che Quench non ha visto.

        Serve dopo l'installazione o quando si passa alla finestra di 7 giorni:
        senza, per una settimana mancherebbe la pioggia caduta prima.
        """
        entity_id = self.plant_config.get(CONF_RAIN_SENSOR)
        if not entity_id:
            return
        today = dt_util.now().date()
        missing = [
            today - timedelta(days=n) for n in range(1, 7)
            if (today - timedelta(days=n)).isoformat() not in self.state.rain_days
        ]
        if not missing:
            return
        try:
            from homeassistant.components.recorder import get_instance
            from homeassistant.components.recorder.statistics import (
                statistics_during_period,
            )

            end = dt_util.start_of_local_day()
            start = end - timedelta(days=6)
            result = await get_instance(self.hass).async_add_executor_job(
                statistics_during_period,
                self.hass, start, end, {entity_id}, "day", None, {"change"},
            )
        except Exception as err:  # recorder assente o senza statistiche
            _LOGGER.debug("Statistiche della pioggia non disponibili: %s", err)
            return
        for row in result.get(entity_id, []):
            start_ts = row.get("start")
            change = row.get("change")
            if start_ts is None or change is None:
                continue
            when = dt_util.as_local(
                start_ts if isinstance(start_ts, datetime)
                else dt_util.utc_from_timestamp(start_ts)
            ).date()
            if when in missing:
                self.state.rain_days[when.isoformat()] = round(max(0.0, change), 1)

    async def _async_reference_temperature(self) -> float | None:
        cfg = self.plant_config
        entity_id = cfg.get(CONF_TEMP_SENSOR)
        if not entity_id:
            return None
        mode = cfg.get(CONF_TEMP_REFERENCE)
        days = 1 if mode == TEMP_REF_MAX_YESTERDAY else 7 if mode == TEMP_REF_MEAN_7D else 3
        stat = "max" if mode == TEMP_REF_MAX_YESTERDAY else "mean"
        try:
            from homeassistant.components.recorder import get_instance
            from homeassistant.components.recorder.statistics import (
                statistics_during_period,
            )

            end = dt_util.start_of_local_day()
            start = end - timedelta(days=days)
            result = await get_instance(self.hass).async_add_executor_job(
                statistics_during_period,
                self.hass, start, end, {entity_id}, "day", None, {stat},
            )
            values = [row[stat] for row in result.get(entity_id, []) if row.get(stat) is not None]
            if values:
                return round(max(values) if stat == "max" else sum(values) / len(values), 1)
        except Exception as err:  # recorder assente o senza statistiche
            _LOGGER.debug("Statistiche non disponibili per %s: %s", entity_id, err)
        return None

    async def _async_rain_forecast(self) -> float | None:
        """Pioggia prevista: somma delle prossime 24 ore, o il giorno corrente."""
        weather = self.plant_config.get(CONF_WEATHER)
        if not weather:
            return None
        now = dt_util.now()
        for kind in ("hourly", "daily"):
            try:
                response = await self.hass.services.async_call(
                    "weather", "get_forecasts",
                    {"entity_id": weather, "type": kind},
                    blocking=True, return_response=True,
                )
            except Exception as err:
                _LOGGER.debug("Previsioni %s non disponibili da %s: %s", kind, weather, err)
                continue
            items = (response or {}).get(weather, {}).get("forecast", [])
            if not items:
                continue
            if kind == "hourly":
                horizon = now + timedelta(hours=24)
                total = 0.0
                for item in items:
                    when = dt_util.parse_datetime(item.get("datetime", ""))
                    if when and when < horizon:
                        total += _float(item.get("precipitation")) or 0.0
                return round(total, 1)
            for item in items:
                when = dt_util.parse_datetime(item.get("datetime", ""))
                if when and dt_util.as_local(when).date() >= now.date():
                    return _float(item.get("precipitation")) or 0.0
        return None

    # ------------------------------------------------------------ valutazione

    def _current_temperature(self) -> float | None:
        if self.live.ref_temperature is not None:
            return self.live.ref_temperature
        state = self.hass.states.get(self.plant_config.get(CONF_TEMP_SENSOR, ""))
        return _float(state.state) if state else None

    @staticmethod
    def _runs_per_week(data: dict[str, Any]) -> int | None:
        # Con un programma le erogazioni si contano da lì, come faceva Node-RED.
        planned = schedule.runs_per_week(data.get(CONF_DAYS, []), data.get(CONF_TIMES, []))
        if planned:
            return planned
        return int(data[CONF_RUNS_PER_WEEK]) if data.get(CONF_RUNS_PER_WEEK) else None

    @callback
    def _evaluate(self) -> None:
        cfg = self.plant_config
        rows = _rows(cfg.get(CONF_TEMP_TABLE))
        temperature = self._current_temperature()
        self.live.table_value = (
            lookup(rows, temperature) if rows and temperature is not None else None
        )
        paused = self.pause_days_left > 0
        rain24 = self.hass.states.get(cfg.get(CONF_RAIN_24H_SENSOR) or "")
        rain_recent = _float(rain24.state) if rain24 else None
        self.live.rain_recent = rain_recent

        for sub_id, sub in self.areas.items():
            data = sub.data
            unit = data[CONF_UNIT]
            rate = data.get(CONF_FLOW_RATE)
            area = self.area_state(sub_id)
            live = self.live_for(sub_id)

            area_rows = _rows(data.get(CONF_AREA_TABLE))
            if area_rows:
                # Tabella propria: il valore è già il fabbisogno settimanale dell'area.
                need = lookup(area_rows, temperature) if temperature is not None else None
            elif self.live.table_value is not None:
                need = calc.weekly_need(
                    cfg.get(CONF_TABLE_OUTPUT), self.live.table_value, unit, rate,
                    data.get(CONF_BASE_VALUE),
                )
            else:
                need = None
            rain = calc.rain_in_unit(self.rain_week, unit, rate)
            bal = calc.balance(need, area.week_total, rain)
            live.need, live.rain = bal.need, bal.rain
            live.residual, live.coverage = bal.residual, bal.coverage

            decision = calc.decide(
                winter=self.state.winter,
                paused=paused,
                area_enabled=area.enabled,
                rain_forecast=self.live.rain_forecast,
                rain_skip_threshold=cfg.get(CONF_RAIN_SKIP, DEFAULT_RAIN_SKIP),
                residual=bal.residual,
                need=bal.need,
                runs_per_week=self._runs_per_week(data),
                rain_recent=rain_recent,
                unit=unit,
                rate=rate,
                min_duration=data.get(CONF_MIN_DURATION, DEFAULT_MIN_DURATION),
                max_duration=data.get(CONF_MAX_DURATION, DEFAULT_MAX_DURATION),
            )
            if area.skip_next and not self.state.winter:
                # Il prossimo run in programma verrà saltato: la decisione lo dice subito.
                decision = calc.Decision(REASON_SKIP_NEXT, 0)
            live.reason, live.minutes = decision.reason, decision.minutes

    # ------------------------------------------------------------ azioni

    # ------------------------------------------------------------ programma

    async def _on_minute(self, now: datetime) -> None:
        local = dt_util.as_local(now)
        for sub_id, sub in self.areas.items():
            if schedule.is_due(sub.data.get(CONF_DAYS, []), sub.data.get(CONF_TIMES, []), local):
                self.async_scheduled_run(sub_id)

    @callback
    def async_scheduled_run(self, sub_id: str) -> None:
        """È l'ora di un run in programma: decide e, se attiva, irriga."""
        sub = self.areas[sub_id]
        area = self.area_state(sub_id)
        self._roll_week()
        self._evaluate()
        live = self.live_for(sub_id)

        if self.state.winter:
            # Inverno vince su tutto, anche su skip_next: resta in attesa.
            self._record_skip(sub_id, REASON_WINTER)
        elif area.skip_next:
            area.skip_next = False
            self._record_skip(sub_id, REASON_SKIP_NEXT)
        elif live.reason != REASON_RUN:
            self._record_skip(sub_id, live.reason)
        elif self.mode_of(sub_id) == MODE_ACTIVE:
            self.executor.enqueue(Job(sub_id, live.minutes, "scheduled"))
        else:
            area.last_shadow_at = dt_util.utcnow().isoformat()
            area.last_shadow_minutes = live.minutes
            self.hass.bus.async_fire(
                EVENT_SHADOW_RUN,
                {"entry_id": self.entry.entry_id, "area": sub.title, "minutes": live.minutes},
            )
            _LOGGER.info("Quench (ombra): %s irrigherebbe %s min", sub.title, live.minutes)
        self.async_changed()

    def _record_skip(self, sub_id: str, reason: str | None) -> None:
        area = self.area_state(sub_id)
        area.last_skip_reason = reason
        area.last_skip_at = dt_util.utcnow().isoformat()
        self.hass.bus.async_fire(
            EVENT_SKIPPED,
            {"entry_id": self.entry.entry_id, "area": self.areas[sub_id].title, "reason": reason},
        )

    # ------------------------------------------------------------ azioni

    async def async_start_area(self, subentry_id: str, minutes: float | None, source: str) -> None:
        """Avvio a mano o da servizio. In ombra è una prova a vuoto."""
        sub = self.areas[subentry_id]
        area = self.area_state(subentry_id)
        max_minutes = sub.data.get(CONF_MAX_DURATION, DEFAULT_MAX_DURATION)
        minutes = min(float(minutes or area.manual_duration), max_minutes)
        if self.mode_of(subentry_id) == MODE_ACTIVE:
            self.executor.enqueue(Job(subentry_id, minutes, source))
            return
        _LOGGER.warning(
            "Quench (modalità ombra): avvio di '%s' per %s min su %s. Nessuno switch acceso",
            sub.title, minutes, ", ".join(sub.data.get(CONF_SWITCHES, [])),
        )
        self.hass.bus.async_fire(
            f"{DOMAIN}_dry_run",
            {
                "entry_id": self.entry.entry_id,
                "area": sub.title,
                "duration_min": minutes,
                "switches": sub.data.get(CONF_SWITCHES, []),
            },
        )

    async def async_manual_start(self, subentry_id: str) -> None:
        await self.async_start_area(subentry_id, None, "manual")

    @callback
    def async_skip_next(self, subentry_id: str) -> None:
        self.area_state(subentry_id).skip_next = True
        self.async_changed()

    def unit_of(self, subentry_id: str) -> str:
        return self.areas[subentry_id].data.get(CONF_UNIT, UNIT_MM)


def _record_rain_day(days: dict[str, float], today: date, value: float, reset: bool) -> None:
    """Segna la lettura del sensore giornaliero come pioggia di oggi.

    Subito dopo mezzanotte il sensore può mostrare ancora il totale di ieri:
    finché non si azzera, quella lettura non viene attribuita a oggi.
    """
    key = today.isoformat()
    yesterday = (today - timedelta(days=1)).isoformat()
    if (
        not reset
        and key not in days
        and value > 0
        and abs(value - days.get(yesterday, -1.0)) < 0.05
    ):
        return
    days[key] = round(max(0.0, value), 1)
    oldest = (today - timedelta(days=8)).isoformat()
    for old in [d for d in days if d < oldest]:
        del days[old]


def _rain_last_days(days: dict[str, float], today: date, count: int) -> float:
    """Pioggia degli ultimi `count` giorni di calendario, oggi compreso."""
    first = (today - timedelta(days=count - 1)).isoformat()
    last = today.isoformat()
    return sum(v for d, v in days.items() if first <= d <= last)

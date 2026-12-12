"""Costanti dell'integrazione Quench."""

from __future__ import annotations

DOMAIN = "quench"
PLATFORMS = ["sensor", "switch", "number", "button"]
VERSION = "0.11.1"

SUBENTRY_AREA = "area"

# --- Impianto (opzioni della config entry) ---
CONF_TEMP_SENSOR = "temperature_sensor"
CONF_RAIN_SENSOR = "rain_sensor"
CONF_WEATHER = "weather_entity"
CONF_TEMP_REFERENCE = "temperature_reference"
CONF_TABLE_OUTPUT = "table_output"
CONF_TEMP_TABLE = "temperature_table"
CONF_RAIN_24H_SENSOR = "rain_24h_sensor"
CONF_LANGUAGE = "language"  # auto, it, en: dashboard e nomi delle entità
LANGUAGES = ["auto", "it", "en"]
CONF_RAIN_WEEK_SENSOR = "rain_week_sensor"  # se presente sostituisce il conteggio interno
CONF_RAIN_WINDOW = "rain_window"  # finestra della pioggia contata nel bilancio
RAIN_WINDOW_WEEK = "week"  # da lunedì 00:00 (o il sensore settimanale)
RAIN_WINDOW_ROLLING = "rolling_7d"  # ultimi 7 giorni, oggi compreso
RAIN_WINDOWS = [RAIN_WINDOW_WEEK, RAIN_WINDOW_ROLLING]

TEMP_REF_MAX_YESTERDAY = "max_yesterday"
TEMP_REF_MEAN_3D = "mean_3d"
TEMP_REF_MEAN_7D = "mean_7d"
TEMP_REFERENCES = [TEMP_REF_MAX_YESTERDAY, TEMP_REF_MEAN_3D, TEMP_REF_MEAN_7D]

OUTPUT_MM_WEEK = "mm_week"
OUTPUT_MIN_DAY = "min_day"
OUTPUT_MULTIPLIER = "multiplier"
TABLE_OUTPUTS = [OUTPUT_MM_WEEK, OUTPUT_MIN_DAY, OUTPUT_MULTIPLIER]

# --- Area (subentry) ---
CONF_SWITCHES = "switches"
CONF_UNIT = "unit"
CONF_FLOW_RATE = "flow_rate"  # mm/h
CONF_BASE_VALUE = "base_value"  # fabbisogno base settimanale (solo con moltiplicatore)
CONF_SWITCH_MODE = "switch_mode"
CONF_MAX_DURATION = "max_duration"  # minuti
CONF_MIN_DURATION = "min_duration"  # minuti
CONF_AREA_TABLE = "area_table"  # tabella propria: fabbisogno settimanale nell'unità dell'area
CONF_MODE = "mode"  # ombra o attiva
CONF_DAYS = "days"  # programma: giorni della settimana
CONF_TIMES = "times"  # programma: orari HH:MM
CONF_RUNS_PER_WEEK = "runs_per_week"  # erogazioni a settimana: dose = fabbisogno / erogazioni

MODE_SHADOW = "shadow"
MODE_ACTIVE = "active"
AREA_MODES = [MODE_SHADOW, MODE_ACTIVE]
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

UNIT_MM = "mm"
UNIT_MIN = "min"
UNITS = [UNIT_MM, UNIT_MIN]

MODE_PARALLEL = "parallel"
MODE_SERIAL = "serial"
SWITCH_MODES = [MODE_PARALLEL, MODE_SERIAL]

DEFAULT_NAME = "Irrigazione"
DEFAULT_MAX_DURATION = 60
DEFAULT_MIN_DURATION = 2
DEFAULT_MANUAL_DURATION = 10

CONF_RAIN_SKIP = "rain_skip_threshold"  # mm previsti per saltare
DEFAULT_RAIN_SKIP = 3.0

# --- Motivi della decisione ---
REASON_RUN = "run"
REASON_WINTER = "winter"
REASON_PAUSED = "paused"
REASON_AREA_DISABLED = "area_disabled"
REASON_RAIN_FORECAST = "rain_forecast"
REASON_RAIN_RECENT = "rain_recent"
REASON_COVERED = "covered"
REASON_BELOW_MIN = "below_min"
REASON_NO_DATA = "no_data"
REASON_SKIP_NEXT = "skip_next"  # salto chiesto a mano per il prossimo run
REASONS = [
    REASON_RUN,
    REASON_WINTER,
    REASON_PAUSED,
    REASON_AREA_DISABLED,
    REASON_RAIN_RECENT,
    REASON_RAIN_FORECAST,
    REASON_COVERED,
    REASON_BELOW_MIN,
    REASON_NO_DATA,
    REASON_SKIP_NEXT,
]

# --- Intervalli ---
EVAL_INTERVAL_MIN = 15
TEMP_REFRESH_MIN = 60

# --- Frontend ---
STRATEGY_URL = "/quench_static/quench-strategy.js"

# --- Esecuzione ---
SAFETY_MARGIN_MIN = 2  # oltre la durata prevista lo switch viene spento comunque

# --- Eventi ---
EVENT_RUN_STARTED = f"{DOMAIN}_run_started"
EVENT_RUN_FINISHED = f"{DOMAIN}_run_finished"
EVENT_SKIPPED = f"{DOMAIN}_skipped"
EVENT_SHADOW_RUN = f"{DOMAIN}_shadow_run"
EVENT_WINTER_CHANGED = f"{DOMAIN}_winter_mode_changed"

# --- Persistenza ---
STORAGE_VERSION = 1
ENTRY_VERSION = 3  # 2: "Irrigazione automatica" sostituita da "Modalità inverno"
# 3: entity ID della modalità inverno in inglese (la 0.11.0 lo creava nella lingua di Quench)
SIGNAL_UPDATE = f"{DOMAIN}_update_{{entry_id}}"

# --- Chiavi di stato ---
STATE_IDLE = "idle"
STATE_RUNNING = "running"
STATE_PAUSED = "paused"
STATE_WINTER = "winter"

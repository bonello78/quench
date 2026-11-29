"""Calcoli puri: unità, fabbisogno, bilancio e decisione. Nessuna dipendenza da HA."""

from __future__ import annotations

from dataclasses import dataclass
import math

from .const import (
    OUTPUT_MIN_DAY,
    OUTPUT_MM_WEEK,
    OUTPUT_MULTIPLIER,
    REASON_AREA_DISABLED,
    REASON_BELOW_MIN,
    REASON_COVERED,
    REASON_DISABLED,
    REASON_NO_DATA,
    REASON_PAUSED,
    REASON_RAIN_FORECAST,
    REASON_RAIN_RECENT,
    REASON_RUN,
    UNIT_MIN,
    UNIT_MM,
)


def to_minutes(amount: float, unit: str, rate: float | None) -> float | None:
    """Quantità nell'unità dell'area -> minuti di apertura."""
    if unit == UNIT_MIN:
        return amount
    if not rate:
        return None
    return amount / rate * 60


def from_minutes(minutes: float, unit: str, rate: float | None) -> float | None:
    """Minuti di apertura -> quantità nell'unità dell'area."""
    if unit == UNIT_MIN:
        return minutes
    if not rate:
        return None
    return minutes * rate / 60


def rain_in_unit(rain_mm: float, unit: str, rate: float | None) -> float:
    """Pioggia (mm) nell'unità dell'area. Senza portata un'area a minuti la ignora."""
    if unit == UNIT_MM:
        return rain_mm
    if not rate:
        return 0.0
    return rain_mm / rate * 60


def weekly_need(
    output: str,
    table_value: float,
    unit: str,
    rate: float | None,
    base_value: float | None,
) -> float | None:
    """Fabbisogno settimanale nell'unità dell'area."""
    if output == OUTPUT_MULTIPLIER:
        return None if base_value is None else base_value * table_value
    if output == OUTPUT_MM_WEEK:
        mm = table_value
        return mm if unit == UNIT_MM else to_minutes(mm, UNIT_MM, rate)
    if output == OUTPUT_MIN_DAY:
        minutes = table_value * 7
        return minutes if unit == UNIT_MIN else from_minutes(minutes, UNIT_MM, rate)
    return None


@dataclass
class Balance:
    need: float | None
    irrigated: float
    rain: float
    residual: float | None
    coverage: float | None  # percentuale


def balance(need: float | None, irrigated: float, rain: float) -> Balance:
    if need is None:
        return Balance(None, irrigated, rain, None, None)
    given = irrigated + rain
    residual = max(0.0, need - given)
    coverage = 100.0 if need <= 0 else min(999.0, given / need * 100)
    return Balance(need, irrigated, rain, residual, coverage)


@dataclass
class Decision:
    reason: str
    minutes: float  # 0 se non si irriga


def decide(
    *,
    master: bool,
    paused: bool,
    area_enabled: bool,
    rain_forecast: float | None,
    rain_skip_threshold: float,
    residual: float | None,
    need: float | None = None,
    runs_per_week: int | None = None,
    rain_recent: float | None = None,
    unit: str,
    rate: float | None,
    min_duration: float,
    max_duration: float,
) -> Decision:
    """Cosa farebbe Quench adesso per l'area. L'ordine dei controlli conta."""
    if not master:
        return Decision(REASON_DISABLED, 0)
    if paused:
        return Decision(REASON_PAUSED, 0)
    if not area_enabled:
        return Decision(REASON_AREA_DISABLED, 0)
    if residual is None:
        return Decision(REASON_NO_DATA, 0)
    if rain_skip_threshold > 0:
        if rain_recent is not None and rain_recent >= rain_skip_threshold:
            return Decision(REASON_RAIN_RECENT, 0)
        if rain_forecast is not None and rain_forecast >= rain_skip_threshold:
            return Decision(REASON_RAIN_FORECAST, 0)
    if residual <= 0:
        return Decision(REASON_COVERED, 0)
    # Con le erogazioni a settimana ogni run dà la sua quota, mai più del residuo.
    dose = residual
    if runs_per_week and need is not None:
        dose = min(need / runs_per_week, residual)
    minutes = to_minutes(dose, unit, rate)
    if minutes is None:
        return Decision(REASON_NO_DATA, 0)
    # Arrotondamento classico (x,5 per eccesso), come Math.round in JavaScript.
    minutes = math.floor(min(minutes, max_duration) + 0.5)
    if minutes < min_duration:
        return Decision(REASON_BELOW_MIN, 0)
    return Decision(REASON_RUN, minutes)

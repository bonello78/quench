"""Programma di un'area: giorni della settimana e orari. Funzioni pure."""

from __future__ import annotations

from datetime import datetime, timedelta
import re

from .const import WEEKDAYS

_TIME = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")


def parse_time(text: str) -> tuple[int, int] | None:
    match = _TIME.match((text or "").strip())
    return (int(match.group(1)), int(match.group(2))) if match else None


def normalize_times(times: list[str]) -> list[str]:
    """Orari validi, HH:MM, ordinati e senza doppioni. Solleva ValueError se uno non va."""
    out = set()
    for text in times or []:
        parsed = parse_time(text)
        if parsed is None:
            raise ValueError(text)
        out.add(f"{parsed[0]:02d}:{parsed[1]:02d}")
    return sorted(out)


def runs_per_week(days: list[str], times: list[str]) -> int:
    return len([d for d in days if d in WEEKDAYS]) * len(times)


def is_due(days: list[str], times: list[str], local_now: datetime) -> bool:
    """Vero se adesso (al minuto) c'è un run in programma."""
    return WEEKDAYS[local_now.weekday()] in days and local_now.strftime("%H:%M") in times


def next_run(days: list[str], times: list[str], local_now: datetime) -> datetime | None:
    """Prossimo orario in programma dopo adesso (fuso locale), entro otto giorni."""
    if not days or not times:
        return None
    base = local_now.replace(second=0, microsecond=0)
    for offset in range(8):
        day = base + timedelta(days=offset)
        if WEEKDAYS[day.weekday()] not in days:
            continue
        for text in times:
            hour, minute = parse_time(text)
            when = day.replace(hour=hour, minute=minute)
            if when > local_now:
                return when
    return None

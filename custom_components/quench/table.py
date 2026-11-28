"""Tabella delle temperature: parsing, validazione e lettura.

Formato testo, una soglia per riga:  "<temperatura>: <valore>"
Esempio:
    10: 0
    18: 10
    24: 20
    30: 30

La lettura è a gradini: vale la riga con la soglia più alta <= temperatura.
Sotto la prima soglia il valore è 0.
"""

from __future__ import annotations

import re

_LINE = re.compile(r"^\s*(-?\d+(?:[.,]\d+)?)\s*[:=]\s*(\d+(?:[.,]\d+)?)\s*$")


class TableError(ValueError):
    """Tabella non valida. Il messaggio è la chiave d'errore del config flow."""


def _num(text: str) -> float:
    return float(text.replace(",", "."))


def parse_table(text: str) -> list[tuple[float, float]]:
    """Restituisce le righe ordinate per temperatura. Solleva TableError."""
    rows: list[tuple[float, float]] = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = _LINE.match(line)
        if not match:
            raise TableError("table_format")
        rows.append((_num(match.group(1)), _num(match.group(2))))

    if not rows:
        raise TableError("table_empty")

    temps = [t for t, _ in rows]
    if len(set(temps)) != len(temps):
        raise TableError("table_duplicate")

    return sorted(rows)


def lookup(rows: list[tuple[float, float]], temperature: float) -> float:
    """Valore della tabella per la temperatura data (a gradini)."""
    value = 0.0
    for threshold, row_value in rows:
        if temperature >= threshold:
            value = row_value
        else:
            break
    return value


def format_table(rows: list[tuple[float, float]]) -> str:
    """Testo normalizzato, per riscriverlo nelle opzioni."""

    def fmt(x: float) -> str:
        return f"{x:g}"

    return "\n".join(f"{fmt(t)}: {fmt(v)}" for t, v in rows)

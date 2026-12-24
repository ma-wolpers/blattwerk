"""Zahlenstrahl: Zahlwerte, Groessenangaben und Sichtbarkeit lesen und formatieren
(reine Hilfsfunktionen ohne Layout).
"""

from __future__ import annotations

from .answer_special_shared import _safe_float


def _format_numberline_value(value, positive_sign=False):
    """Format numeric values with compact decimal output and comma separator."""
    rounded = 0.0 if abs(value) < 1e-9 else value
    text = f"{rounded:.6f}".rstrip("0").rstrip(".")
    if text in {"-0", ""}:
        text = "0"
    if positive_sign and rounded > 0:
        text = f"+{text}"
    return text.replace(".", ",")


def _as_numberline_float(value):
    """Parse numeric values for numberline config, tolerant to decimal comma."""
    if isinstance(value, str):
        value = value.strip().replace(",", ".")
    return _safe_float(value)


def _parse_numberline_positive_float(value, default):
    """Parse strictly positive floats for numberline values (comma tolerant)."""
    parsed = _as_numberline_float(value)
    if parsed is None or parsed <= 0:
        return default
    return parsed

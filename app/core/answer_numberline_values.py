"""Zahlenstrahl: Zahlwerte, Groessenangaben und Sichtbarkeit lesen und formatieren
(reine Hilfsfunktionen ohne Layout).
"""

from __future__ import annotations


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
    return _as_float(value)


def _parse_numberline_positive_float(value, default):
    """Parse strictly positive floats for numberline values (comma tolerant)."""
    parsed = _as_numberline_float(value)
    if parsed is None or parsed <= 0:
        return default
    return parsed


def _as_float(value):
    """Convert value to float and return None on failure."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _is_visible(show_value, include_solutions):
    """Evaluate marker-based visibility for numberline elements."""
    if show_value in {"worksheet", "solution", "both", "invalid"}:
        normalized = show_value
    else:
        normalized = _normalize_show_mode(show_value)
    if normalized == "worksheet":
        return not include_solutions
    if normalized == "solution":
        return include_solutions
    if normalized == "both":
        return True
    return False


def _normalize_show_mode(show_value):
    """Normalize marker visibility to internal `worksheet|solution|both` mode."""
    normalized = str(show_value or "&").strip()
    if normalized == "§":
        return "worksheet"
    if normalized == "%":
        return "solution"
    if normalized == "&":
        return "both"
    return "invalid"

"""Eine Regel für CSS-Längen in Blattwerk-Optionen: Validator und Renderer lesen gleich.

Eine CSS-Länge ist eine Zahl mit Einheit, z. B. `3cm`, `2,5cm` (Dezimalkomma erlaubt, wird
zu `2.5cm`), `70%`, `1.2em`. Die Einheit ist Pflicht: Im Inline-CSS ist `height:3` ungültig
und der Browser verwirft es still, deshalb meldet der Validator so einen Wert (`OP006`),
statt ihn durchzulassen. `auto` gilt nur dort, wo eine Option es ausdrücklich zulässt (bei
`BlockOptionSpec` über `allowed_values`, im Renderer über `allow_auto=True`). Groß-/
Kleinschreibung zählt nicht; normalisiert wird klein.

Früher hatte jeder Renderer seine eigene Regex mit eigener Einheitenliste (Diagramme ohne
`pt`, QR-Code mit `vmin`, …), und der Validator akzeptierte Zahlen ohne Einheit, die kein
Renderer verstand.
"""

from __future__ import annotations

import re

CSS_LENGTH_UNITS = ("px", "%", "cm", "mm", "in", "pt", "em", "rem", "vw", "vh", "vmin", "vmax")
"""Alle Einheiten, die eine Blattwerk-Option tragen darf."""

_UNIT_ALTERNATION = "|".join(re.escape(unit) for unit in sorted(CSS_LENGTH_UNITS, key=len, reverse=True))

CSS_LENGTH_PATTERN = rf"\d+(?:[.,]\d+)?(?:{_UNIT_ALTERNATION})"
"""Regex-Quelltext einer CSS-Länge (ohne Anker), zum Einbetten in größere Muster (z. B. den
Abstandsmarker `-= 2cm`). Längere Einheiten stehen vorn, damit `vmin` nicht als `vm…` scheitert."""

_CSS_LENGTH_RE = re.compile(CSS_LENGTH_PATTERN, flags=re.IGNORECASE)

_ABSOLUTE_UNITS_IN_CM = {"cm": 1.0, "mm": 0.1, "in": 2.54, "pt": 2.54 / 72.0, "px": 2.54 / 96.0}


def normalize_css_length(raw_value, *, allow_auto=False):
    """Liest eine CSS-Länge nach der gemeinsamen Regel.

    Args:
        raw_value: Optionswert (beliebiger Typ; `None`/leer = keine Länge).
        allow_auto: `auto` zulassen (nur für Optionen, bei denen es im CSS wirkt).

    Returns:
        Die normalisierte Länge (klein, Punkt statt Komma), ``"auto"`` oder ``None``,
        wenn der Wert keine gültige Länge ist.

    Example:
        >>> normalize_css_length(" 2,5CM ")
        '2.5cm'
        >>> normalize_css_length("3") is None
        True
        >>> normalize_css_length("auto", allow_auto=True)
        'auto'
    """
    text = str(raw_value if raw_value is not None else "").strip().lower()
    if allow_auto and text == "auto":
        return text
    if not _CSS_LENGTH_RE.fullmatch(text):
        return None
    return text.replace(",", ".")


def parse_css_length(raw_value, default, *, allow_auto=False):
    """Wie `normalize_css_length`, liefert aber `default` statt ``None`` (Renderer-Rückfall).

    Der Renderer fällt still zurück; die Meldung dazu kommt vom Validator (`OP006`), der
    dieselbe Regel prüft.

    Args:
        raw_value: Optionswert.
        default: Rückgabe bei fehlendem oder ungültigem Wert (auch ``None`` oder ``""``).
        allow_auto: `auto` zulassen.

    Returns:
        Normalisierte Länge oder `default`.
    """
    value = normalize_css_length(raw_value, allow_auto=allow_auto)
    return default if value is None else value


def css_length_to_cm(raw_value):
    """Rechnet eine absolute CSS-Länge (`cm`, `mm`, `in`, `pt`, `px`) in Zentimeter um.

    Relative Einheiten (`%`, `em`, `vw`, …) hängen vom Layout ab und haben ohne Browser keinen
    festen Wert; dann ``None``, und der Aufrufer wählt seinen eigenen Rückfall.

    Args:
        raw_value: Optionswert.

    Returns:
        Zentimeter als `float` oder ``None``.

    Example:
        >>> css_length_to_cm("5mm")
        0.5
        >>> css_length_to_cm("2em") is None
        True
    """
    value = normalize_css_length(raw_value)
    if value is None:
        return None
    match = re.fullmatch(r"(\d+(?:\.\d+)?)([a-z%]+)", value)
    factor = _ABSOLUTE_UNITS_IN_CM.get(match.group(2))
    return None if factor is None else float(match.group(1)) * factor

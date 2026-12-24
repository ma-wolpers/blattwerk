"""Zahlen in Diagrammblöcken: lesen, anzeigen, Achsen, Quartile, arithmetisches Mittel und σ.

Einzige Quelle für die Schreibweisen `3,5`, `3.5`, `1/3` und `50%`. Gerechnet wird mit
`Fraction`, damit Lösungen exakt bleiben und `1/3 + 2/3` wirklich 1 ist.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction

_NUMBER_RE = re.compile(r"^[-+]?\d+(?:[.,]\d+)?$")
_FRACTION_RE = re.compile(r"^([-+]?\d+)\s*/\s*(\d+)$")
_LIST_SPLIT_RE = re.compile(r";|,\s+")
_MAX_DECIMALS = 4
_NICE_STEPS = (1, 2, 5, 10)


def parse_number(text: str) -> Fraction | None:
    """Liest eine Zahl; `None`, wenn es keine ist.

    Args:
        text: `3`, `3,5`, `3.5`, `1/3` oder `50%`.
    """
    value = str(text).strip()
    percent = value.endswith("%")
    if percent:
        value = value[:-1].strip()
    fraction = _FRACTION_RE.match(value)
    if fraction:
        if not int(fraction.group(2)):
            return None
        result = Fraction(int(fraction.group(1)), int(fraction.group(2)))
    elif _NUMBER_RE.match(value):
        result = Fraction(value.replace(",", "."))
    else:
        return None
    return result / 100 if percent else result


def split_numbers(text: str) -> list[str]:
    """Trennt eine Liste an `;` oder `, `; ein Komma ohne Leerzeichen bleibt Dezimalkomma."""
    return [part.strip() for part in _LIST_SPLIT_RE.split(str(text)) if part.strip()]


def format_decimal(value: float, decimals: int) -> str:
    """Dezimalzahl mit höchstens `decimals` Nachkommastellen, Dezimalkomma, ohne Nullen am Ende.

    Einzige Quelle für „gerundet anzeigen“ in Diagrammen, Zahlenstrahl und Konstruktionen.
    Anders als ``f"{x:g}"`` schreibt sie nie Exponenten (``0,00001`` statt ``1e-05``), und ein
    auf null gerundeter negativer Wert erscheint als ``0`` statt ``-0``.

    Args:
        value: Zahl.
        decimals: Höchstzahl der Nachkommastellen (0 rundet auf ganze Zahlen).

    Example:
        >>> format_decimal(6.0, 1), format_decimal(36.8699, 0), format_decimal(0.25, 6), format_decimal(-0.0001, 2)
        ('6', '37', '0,25', '0')
    """
    text = f"{float(value):.{decimals}f}"
    if decimals > 0:
        text = text.rstrip("0").rstrip(".")
    if text in ("-0", ""):
        text = "0"
    return text.replace(".", ",")


def format_number(value: Fraction) -> str:
    """Anzeige mit Dezimalkomma; was nicht endlich aufgeht, bleibt ein Bruch."""
    if value.denominator == 1:
        return str(value.numerator)
    denominator = value.denominator
    for factor in (2, 5):
        while denominator % factor == 0:
            denominator //= factor
    if denominator == 1:
        return format_decimal(float(value), _MAX_DECIMALS)
    return f"{value.numerator}/{value.denominator}"


def nice_ticks(low: float, high: float, target: int = 5) -> list[float]:
    """Achsenmarken in runden Schritten (1, 2, 5 mal Zehnerpotenz), die `low` bis `high` abdecken."""
    if high <= low:
        high = low + 1.0
    raw = (high - low) / max(1, target)
    power = 10 ** math.floor(math.log10(raw))
    step = next(multiple * power for multiple in _NICE_STEPS if multiple * power >= raw)
    first = math.floor(low / step)
    last = math.ceil(high / step)
    return [round(index * step, 10) for index in range(first, last + 1)]


def median(values: list[Fraction]) -> Fraction:
    """Median einer sortierten, nicht leeren Liste."""
    middle = len(values) // 2
    if len(values) % 2:
        return values[middle]
    return (values[middle - 1] + values[middle]) / 2


def mean(values: list[Fraction]) -> Fraction:
    """Arithmetisches Mittel einer nicht leeren Liste, exakt als `Fraction`."""
    return sum(values, Fraction(0)) / len(values)


def population_sd(values: list[Fraction]) -> Fraction | float:
    """Empirische Standardabweichung σ (Teiler n, nicht n − 1) einer nicht leeren Liste.

    Teiler n, weil die Schule die empirische Standardabweichung der erhobenen Daten
    beschreibt (GTR: `stDevPop`/`σx`), nicht die Schätzung für eine Grundgesamtheit.
    Geht die Wurzel aus der exakten Varianz rational auf, bleibt das Ergebnis eine
    `Fraction` (dann zeigt `format_number` es ohne Rundung); sonst ist es ein `float`,
    den der Aufrufer gerundet und als Näherung kennzeichnen muss.
    """
    center = mean(values)
    variance = sum(((value - center) ** 2 for value in values), Fraction(0)) / len(values)
    root_num, root_den = math.isqrt(variance.numerator), math.isqrt(variance.denominator)
    if root_num * root_num == variance.numerator and root_den * root_den == variance.denominator:
        return Fraction(root_num, root_den)
    return math.sqrt(variance)


def five_numbers(values: list[Fraction]) -> tuple[Fraction, Fraction, Fraction, Fraction, Fraction]:
    """Fünf-Punkte-Zusammenfassung für den Boxplot.

    Quartile sind die Mediane der unteren und oberen Hälfte ohne den Median selbst
    (Schulmethode). Die Rechenregel steht in der Blockdoku, andere Werkzeuge können
    abweichen.

    Returns:
        `(minimum, q1, median, q3, maximum)`.
    """
    data = sorted(values)
    half = len(data) // 2
    lower, upper = data[:half], data[-half:] if half else data
    if not lower:
        lower = data
    return data[0], median(lower), median(data), median(upper), data[-1]

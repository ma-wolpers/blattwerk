"""`:::chart type=dot`: Punktdiagramm aus Rohdaten, auf Wunsch mit Lage- und Streumaßen.

Jede Zeile ist eine Datenreihe (`schulweg: 5, 7, 8` oder ohne Namen `5, 7, 8`). Gleiche
Werte stapeln sich wie im Punktdiagramm des GTR; mehrere Reihen stehen untereinander auf
einer gemeinsamen Achse (wie beim Boxplot).

`measures=` zeichnet Kennwerte ein, die Blattwerk selbst aus den Daten rechnet
(`diagram_numbers.mean`, `five_numbers`, `population_sd`). Sie werden nie von Hand
eingetragen, damit Bild und Daten nicht auseinanderlaufen können:

* `location` (Lagemaße): arithmetisches Mittel x̄ gestrichelt, Median durchgezogen.
* `spread` (Streumaße): x̄ gestrichelt und σ als Pfeile von x̄ nach x̄ − σ und x̄ + σ.
* `all`: beides; `none` (Standard): nur die Punkte.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

from .diagram_numbers import five_numbers, format_number, mean, nice_ticks, population_sd
from .diagram_svg import LINE_HEIGHT, Canvas, text_width
from .diagram_text import Cell, make_cell, plain_cell
from .document_language import label, language_from_options

MEASURES = ("none", "location", "spread", "all")
_PLOT_W = 360.0
_MARGIN = 12.0
_SIDE = 44.0
_LABEL_COLUMN = 90.0
_DOT_R = 3.0
_DOT_STEP = 8.0
_ROW_GAP = 12.0
_ARROW_GAP = 8.0
_DECIMALS = 2
_MEAN_LINE = "diagram-accent diagram-dashed"


@dataclass(frozen=True)
class Measures:
    """Kennwerte einer Datenreihe; `sd` ist `float`, wenn die Wurzel nicht aufgeht."""

    mean: Fraction
    median: Fraction
    sd: Fraction | float


def measures_of(values) -> Measures:
    """Rechnet arithmetisches Mittel, Median (Schulmethode aus `five_numbers`) und σ (Teiler n)."""
    data = sorted(values)
    return Measures(mean(data), five_numbers(data)[2], population_sd(data))


def display_value(value: Fraction | float) -> tuple[str, bool]:
    """Anzeigetext eines Kennwerts und ob er gerundet ist.

    Exakte Werte mit endlicher Dezimaldarstellung erscheinen wie überall in Blattwerk
    (`format_number`, Dezimalkomma). Periodische Brüche (`46/3`) und irrationale σ wären
    als Bruch bzw. lange Dezimalzahl im Bild schlecht lesbar; sie werden auf zwei
    Nachkommastellen gerundet, und der Aufrufer schreibt dann `≈` statt `=`.

    Returns:
        `(text, rounded)`, z. B. `("15", False)` oder `("6,12", True)`.
    """
    if isinstance(value, Fraction):
        text = format_number(value)
        if "/" not in text:
            return text, False
    rounded = f"{float(value):.{_DECIMALS}f}".rstrip("0").rstrip(".").replace(".", ",")
    return rounded, True


def measure_label(name: str, value: Fraction | float, hide: bool) -> tuple[Cell, str]:
    """Beschriftung `x̄ = 15` als Zelle; bei `hide` wird nur die Zahl zur Lücke.

    Returns:
        `(zelle, klartext)`; der Klartext dient nur der Breitenberechnung.
    """
    shown, rounded = display_value(value)
    sign = "≈" if rounded else "="
    plain = f"{name} {sign} {shown}"
    return (make_cell(f"{name} {sign} %{{{shown}}}") if hide else plain_cell(plain)), plain


def _mode(options) -> str:
    """Gewählte Kennwerte; Unbekanntes meldet der Validator (`OP002`), gezeichnet wird dann nichts."""
    value = str((options or {}).get("measures") or "none").lower()
    return value if value in MEASURES else "none"


@dataclass(frozen=True)
class _Frame:
    """Waagerechte Geometrie: Achsenbereich, Zeichenfläche und Grenzen für Beschriftungen."""

    ticks: tuple[float, ...]
    x0: float
    left_bound: float
    right_bound: float

    def x_of(self, value) -> float:
        """Bildschirm-x eines Datenwerts."""
        low, high = self.ticks[0], self.ticks[-1]
        return self.x0 + (float(value) - low) / ((high - low) or 1) * _PLOT_W


def _side_label(canvas: Canvas, frame: _Frame, cell: Cell, plain: str, x: float, y: float, side: str) -> None:
    """Beschriftung neben einer senkrechten Linie: `left` endet links davon, `right` beginnt rechts.

    So überdecken sich die Beschriftungen von arithmetischem Mittel und Median nicht, auch wenn die
    beiden Werte dicht beieinanderliegen: Die linke Linie bekommt ihre Beschriftung links,
    die rechte rechts. Am Rand wird die Beschriftung in die Zeichenfläche geschoben.
    """
    width = text_width(plain) + 8
    cx = x - 3 - width / 2 if side == "left" else x + 3 + width / 2
    cx = min(max(cx, frame.left_bound + width / 2), frame.right_bound - width / 2)
    canvas.label(cell, cx, y, width, align="right" if side == "left" else "left")


def _draw_location(canvas: Canvas, frame: _Frame, found: Measures, hide: bool, baseline: float, line_top: float, label_y: float, median_name: str) -> None:
    """Lagemaße: x̄ gestrichelt, Median durchgezogen, Beschriftungen auf abgewandten Seiten.

    `median_name` ist das Wort „Median“ in der Dokumentsprache (`chart_median`).
    """
    x_mean, x_median = frame.x_of(found.mean), frame.x_of(found.median)
    canvas.line(x_median, baseline, x_median, line_top, css="diagram-accent")
    canvas.line(x_mean, baseline, x_mean, line_top, css=_MEAN_LINE)
    if found.mean == found.median:
        cell, plain = measure_label(f"x̄ = {median_name}", found.mean, hide)
        canvas.label(cell, x_mean, label_y, text_width(plain) + 8)
        return
    mean_cell, mean_plain = measure_label("x̄", found.mean, hide)
    median_cell, median_plain = measure_label(median_name, found.median, hide)
    mean_side = "right" if found.mean > found.median else "left"
    median_side = "left" if mean_side == "right" else "right"
    _side_label(canvas, frame, mean_cell, mean_plain, x_mean, label_y, mean_side)
    _side_label(canvas, frame, median_cell, median_plain, x_median, label_y, median_side)


def _draw_spread(canvas: Canvas, frame: _Frame, found: Measures, hide: bool, baseline: float, line_top: float, arrow_y: float) -> None:
    """Streumaße: x̄ gestrichelt (falls nicht schon da) und σ als Pfeile nach beiden Seiten.

    Passt die Beschriftung `σ = 6` nicht über eine Pfeilhälfte, steht sie einmal rechts
    neben der rechten Pfeilspitze, damit sie die Linien von x̄ und Median nicht überdeckt.
    """
    x_mean = frame.x_of(found.mean)
    left, right = frame.x_of(float(found.mean) - float(found.sd)), frame.x_of(float(found.mean) + float(found.sd))
    canvas.line(left, arrow_y, right, arrow_y, css="diagram-accent")
    if found.sd:
        canvas.arrow((left, arrow_y), (x_mean, arrow_y), "solid")
        canvas.arrow((right, arrow_y), (x_mean, arrow_y), "solid")
    cell, plain = measure_label("σ", found.sd, hide)
    width = text_width(plain) + 8
    label_y = arrow_y - LINE_HEIGHT / 2 - 1
    if x_mean - left >= width + 4:
        canvas.label(cell, (left + x_mean) / 2, label_y, width)
        canvas.label(cell, (x_mean + right) / 2, label_y, width)
    else:
        canvas.label(cell, min(right + 4 + width / 2, frame.right_bound - width / 2), arrow_y, width, align="left")


def _layers(mode: str) -> tuple[float, float]:
    """Höhe der Beschriftungs- und der Pfeilschicht über den Punkten."""
    label_h = LINE_HEIGHT + 4 if mode != "none" else 0.0
    arrow_h = LINE_HEIGHT + _ARROW_GAP + 4 if mode in ("spread", "all") else 0.0
    return label_h, arrow_h


def _frame(rows, mode: str, labelled: bool, label_column: float) -> _Frame:
    """Achsenbereich aus allen Daten; bei Streumaßen reicht er bis x̄ ± σ jeder Reihe."""
    values = [float(value) for row in rows for value in row.values]
    if mode in ("spread", "all"):
        for row in rows:
            found = measures_of(row.values)
            values += [float(found.mean) - float(found.sd), float(found.mean) + float(found.sd)]
    ticks = nice_ticks(min(values), max(values), 8)
    left_bound = _MARGIN + (label_column if labelled else 0.0)
    x0 = left_bound + _SIDE
    return _Frame(tuple(ticks), x0, left_bound, x0 + _PLOT_W + _SIDE)


def render_dot(canvas: Canvas, rows, options) -> tuple[float, float]:
    """Zeichnet alle Reihen untereinander und die gemeinsame Zahlenachse darunter.

    Args:
        canvas: Zeichenfläche des Blocks.
        rows: Datenzeilen aus `diagram_chart.parse` (mindestens ein Wert je Zeile).
        options: Blockoptionen; gelesen werden `measures`, `gaps` und die Laufzeitsprache
            (`_language`, für das Wort „Median“).

    Returns:
        Breite und Höhe der Zeichnung.
    """
    mode = _mode(options)
    hide = str(options.get("gaps") or "") == "values"
    labelled = any(row.label for row in rows)
    label_column = max(_LABEL_COLUMN, max(text_width(row.label) for row in rows) + 10) if labelled else 0.0
    frame = _frame(rows, mode, labelled, label_column)
    label_h, arrow_h = _layers(mode)
    baseline = _MARGIN
    for row in rows:
        stack = max(Counter(row.values).values())
        top = baseline if baseline == _MARGIN else baseline + _ROW_GAP
        baseline = top + label_h + arrow_h + stack * _DOT_STEP + 4
        canvas.line(frame.x0, baseline, frame.x0 + _PLOT_W, baseline)
        if row.label:
            canvas.label(row.label, _MARGIN + label_column / 2, baseline - LINE_HEIGHT / 2, label_column, align="left")
        if row.gap and not canvas.include_solutions:
            continue
        for value, count in Counter(row.values).items():
            for level in range(count):
                canvas.ellipse(frame.x_of(value), baseline - _DOT_STEP * (level + 0.5) - 1, _DOT_R, _DOT_R, "diagram-solid")
        if mode == "none":
            continue
        found = measures_of(row.values)
        line_top, label_y = top + label_h, top + label_h / 2
        if mode in ("location", "all"):
            _draw_location(canvas, frame, found, hide, baseline, line_top, label_y, label("chart_median", language_from_options(options)))
        if mode in ("spread", "all"):
            if mode == "spread":
                canvas.line(frame.x_of(found.mean), baseline, frame.x_of(found.mean), line_top, css=_MEAN_LINE)
                cell, plain = measure_label("x̄", found.mean, hide)
                canvas.label(cell, frame.x_of(found.mean), label_y, text_width(plain) + 8)
            _draw_spread(canvas, frame, found, hide, baseline, line_top, top + label_h + LINE_HEIGHT + 2)
    for tick in frame.ticks:
        canvas.line(frame.x_of(tick), baseline, frame.x_of(tick), baseline + 3)
        canvas.label(f"{tick:g}".replace(".", ","), frame.x_of(tick), baseline + LINE_HEIGHT / 2 + 3, 40.0)
    return frame.right_bound + _MARGIN, baseline + LINE_HEIGHT + 4 + _MARGIN

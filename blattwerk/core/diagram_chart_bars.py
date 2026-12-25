"""Balken für `:::chart type=bar`: Wertbeschriftung und waagerechte Balken.

`orientation=horizontal` legt die Balken quer: Die Beschriftungen stehen links vor der
senkrechten Achse, die Balken wachsen nach rechts, die Zahlenachse liegt unten. So
zeichnet auch der GTR ein Balkendiagramm, wenn die Spalte an der senkrechten Achse
hinzugefügt wird. Senkrechte Balken (Standard) zeichnet `diagram_chart._render_bars`;
beide nutzen `value_cell`, damit Lücken (`%`, `gaps=values`) gleich aussehen.
"""

from __future__ import annotations

from fractions import Fraction

from .diagram_numbers import format_decimal, format_number, nice_ticks
from .diagram_svg import DATA_TONES, LINE_HEIGHT, Canvas, text_width
from .diagram_text import Cell, catalog_choice, make_cell, plain_cell

ORIENTATIONS = ("vertical", "horizontal")
_PLOT_W = 280.0
_MARGIN = 12.0
_SLOT = 40.0
_BAR_SHARE = 0.62
_LABEL_GAP = 8.0
_VALUE_GAP = 7.0


def orientation_of(options) -> str:
    """Gewählte Ausrichtung der Balken; ohne Angabe `vertical`."""
    return catalog_choice(options, "chart", "orientation")


def value_cell(value: Fraction, row, hide: bool) -> Cell:
    """Zahl am Balkenende; als Lücke, wenn `gaps=values` oder die Zeile es verlangt.

    Args:
        value: Der Wert des Balkens.
        row: Die Datenzeile (`row.gap`: Lücke im Arbeitsblatt).
        hide: `True` bei `gaps=values`.

    Returns:
        Eine Zelle mit der Zahl oder mit einer Lücke, die in der Lösung die Zahl zeigt.
    """
    text = format_number(value)
    return make_cell(f"%{{{text}}}") if hide or row.gap else plain_cell(text)


def render_horizontal_bars(canvas: Canvas, rows, options) -> tuple[float, float]:
    """Zeichnet waagerechte Balken, von oben nach unten in der Reihenfolge der Zeilen.

    Die Beschriftungen stehen rechtsbündig vor der Achse, die Zahl jedes Balkens rechts
    neben seinem Ende. Eine Lücke (`%`) lässt im Arbeitsblatt den Balken weg, die
    Beschriftung bleibt stehen; der farbige Versatz rückt nach rechts unten und reicht
    deshalb nie links über die Achse.

    Args:
        canvas: Zeichenfläche des Blocks.
        rows: Datenzeilen aus `diagram_chart.parse`, je genau ein Wert ≥ 0.
        options: Blockoptionen; gelesen wird `gaps`.

    Returns:
        Breite und Höhe der Zeichnung.
    """
    hide = catalog_choice(options, "chart", "gaps") == "values"
    ticks = nice_ticks(0.0, float(max(row.values[0] for row in rows)))
    label_column = max(text_width(row.label) for row in rows) + _LABEL_GAP
    x0 = _MARGIN + label_column + _LABEL_GAP
    axis_y = _MARGIN + _SLOT * len(rows)
    canvas.line(x0, _MARGIN, x0, axis_y)
    canvas.line(x0, axis_y, x0 + _PLOT_W, axis_y)
    value_room = 0.0
    for index, row in enumerate(rows):
        cy = _MARGIN + _SLOT * (index + 0.5)
        length = float(row.values[0]) / ticks[-1] * _PLOT_W
        if not (row.gap and not canvas.include_solutions):
            tone = DATA_TONES[index % len(DATA_TONES)]
            canvas.rect(x0 + length / 2, cy, length, _SLOT * _BAR_SHARE, css=f"diagram-bar {tone}")
        number = format_number(row.values[0])
        width = text_width(number) + 8
        canvas.label(value_cell(row.values[0], row, hide), x0 + length + _VALUE_GAP + width / 2, cy, width, align="left")
        value_room = max(value_room, length + _VALUE_GAP + width - _PLOT_W)
        canvas.label(row.label, _MARGIN + label_column / 2, cy, label_column, align="right")
    for tick in ticks:
        x = x0 + (tick - ticks[0]) / ((ticks[-1] - ticks[0]) or 1) * _PLOT_W
        canvas.line(x, axis_y, x, axis_y + 3)
        canvas.label(format_decimal(tick, 6), x, axis_y + LINE_HEIGHT / 2 + 3, 40.0)
    return x0 + _PLOT_W + max(value_room, 20.0) + _MARGIN, axis_y + LINE_HEIGHT + 4 + _MARGIN

"""`:::pyramid`: Pyramide oder Stufen, eine Zeile je Ebene von oben nach unten.

Syntax: je Zeile eine Ebene, die erste ist die Spitze bzw. die oberste Stufe. `%` am
Zeilenanfang macht eine Ebene im Arbeitsblatt zur Lücke, `%{…}` nur einen Teil.
`shape=pyramid` (Standard) zeichnet ein in Bänder geteiltes Dreieck, `shape=stairs` eine
Treppe, die von links unten nach rechts oben steigt.
"""

from __future__ import annotations

from dataclasses import dataclass

from .diagram_svg import DATA_TONES, LINE_HEIGHT, Canvas, balanced_lines, text_width
from .diagram_text import Cell, ParseIssue, iter_source_lines, catalog_choice, make_cell

MAX_LEVELS = 10
"""Mehr Ebenen ergeben zu flache Bänder."""
_PAD = 12.0
_MARGIN = 10.0
_LINE_LIMIT = 150.0
_SLOPE = 0.85
"""Halbe Pyramidenbreite je Höhe: etwas steiler als 45°."""
_STEP_MIN = 90.0


@dataclass(frozen=True)
class Level:
    """Eine Ebene mit ihrer Quellzeile."""

    line: int
    text: Cell


def parse(content) -> tuple[list[Level], list[ParseIssue]]:
    """Liest je Zeile eine Ebene, von der Spitze zur Basis.

    Args:
        content: Blockinhalt.

    Returns:
        ``(ebenen, issues)``; mehr als `MAX_LEVELS` ergibt `PY002` (Fehler), die
        überzähligen fallen weg.
    """
    levels = [Level(source.number, make_cell(source.text, source.show)) for source in iter_source_lines(content)]
    issues: list[ParseIssue] = []
    if len(levels) > MAX_LEVELS:
        issues.append(ParseIssue("PY002", "error", levels[MAX_LEVELS].line, f"Eine Pyramide hat höchstens {MAX_LEVELS} Ebenen."))
        levels = levels[:MAX_LEVELS]
    return levels, issues


def _text_size(level: Level) -> tuple[float, int]:
    """Breite der breitesten Zeile und Zeilenzahl des Texts, auf höchstens zwei Zeilen umbrochen.

    Args:
        level: Ebene.
    """
    lines = balanced_lines(level.text.text, _LINE_LIMIT, max_lines=2) or [""]
    return max(text_width(line) for line in lines), len(lines)


def _band_height(levels: list[Level]) -> float:
    """Gemeinsame Bandhöhe aller Ebenen: genug für den Text mit den meisten Zeilen.

    Gleich hohe Bänder lassen die Pyramide gleichmäßig aussehen.

    Args:
        levels: Alle Ebenen.
    """
    return max(_text_size(level)[1] for level in levels) * LINE_HEIGHT + 2 * _PAD


def _band_bounds(levels: list[Level], band: float) -> list[float]:
    """Obere Kanten aller Bänder plus Basis, von der Spitze (y = 0) aus gemessen.

    Die Flanken haben die feste Steigung `_SLOPE` (halbe Breite je Höhe). Damit ein Text
    in die Mitte seines Bands passt, muss diese Mitte tief genug liegen; ein Band, bei dem
    das nicht reicht, wird höher statt die ganze Pyramide breiter. So bleibt die Schrift
    lesbar, die Spitze wird bei langem Text nur etwas höher.
    """
    bounds = [0.0]
    for level in levels:
        needed_mid = (_text_size(level)[0] + 2 * _PAD) / (2 * _SLOPE)
        bounds.append(bounds[-1] + max(band, 2 * (needed_mid - bounds[-1])))
    return bounds


def _draw_pyramid(canvas: Canvas, levels: list[Level], band: float) -> tuple[float, float]:
    """Zeichnet ein Dreieck aus Bändern mit fester Flankensteigung.

    Die Spitze ist ein Dreieck, alle weiteren Ebenen Trapeze. Der Text der Spitze sitzt
    etwas tiefer, wo das Dreieck breiter ist.

    Args:
        canvas: Zeichenfläche.
        levels: Ebenen von oben nach unten.
        band: Bandhöhe.

    Returns:
        ``(breite, höhe)`` der Zeichnung.
    """
    bounds = _band_bounds(levels, band)
    base = 2 * _SLOPE * bounds[-1]
    apex_x = _MARGIN + base / 2
    for index, level in enumerate(levels):
        top, bottom = bounds[index], bounds[index + 1]
        half_top, half_bottom = _SLOPE * top, _SLOPE * bottom
        points = [(apex_x - half_top, _MARGIN + top), (apex_x + half_top, _MARGIN + top), (apex_x + half_bottom, _MARGIN + bottom), (apex_x - half_bottom, _MARGIN + bottom)]
        canvas.polygon(points if index else points[1:], DATA_TONES[index % len(DATA_TONES)])
        middle = (top + bottom) / 2
        label_y = _MARGIN + (middle + (bottom - middle) / 3 if index == 0 else middle)
        canvas.label(level.text, apex_x, label_y, 2 * _SLOPE * (label_y - _MARGIN) - _PAD, band - _PAD, wrap=True)
    return base + 2 * _MARGIN, bounds[-1] + 2 * _MARGIN


def _draw_stairs(canvas: Canvas, levels: list[Level], band: float) -> tuple[float, float]:
    """Zeichnet eine Treppe: die unterste Ebene links und am niedrigsten, die erste Zeile rechts oben.

    Unter jeder Stufe ab der zweiten füllt ein Sockel bis zum Boden, damit die Stufen
    als Treppe statt als lose Kästen erscheinen.

    Args:
        canvas: Zeichenfläche.
        levels: Ebenen von oben nach unten.
        band: Bandhöhe.

    Returns:
        ``(breite, höhe)`` der Zeichnung.
    """
    count = len(levels)
    step = max([_STEP_MIN] + [_text_size(level)[0] + 2 * _PAD for level in levels])
    floor = _MARGIN + count * band
    for rank, level in enumerate(reversed(levels)):
        x = _MARGIN + rank * step + step / 2
        top = floor - (rank + 1) * band
        canvas.rect(x, top + band / 2, step, band, css=DATA_TONES[(count - 1 - rank) % len(DATA_TONES)])
        if rank:
            canvas.rect(x, (top + band + floor) / 2, step, floor - top - band, css="diagram-line")
        canvas.label(level.text, x, top + band / 2, step - _PAD, band - _PAD, wrap=True)
    return count * step + 2 * _MARGIN, count * band + 2 * _MARGIN


def render(options, content, include_solutions=False) -> str:
    """Zeichnet Pyramide oder Treppe nach `shape`.

    Args:
        options: Blockoptionen (`shape`).
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML; leer bei leerem Block.
    """
    levels, _issues = parse(content)
    if not levels:
        return ""
    options = options or {}
    canvas = Canvas(include_solutions)
    band = _band_height(levels)
    if catalog_choice(options, "pyramid", "shape") == "stairs":
        width, height = _draw_stairs(canvas, levels, band)
    else:
        width, height = _draw_pyramid(canvas, levels, band)
    return canvas.finish("pyramid", options, width, height)

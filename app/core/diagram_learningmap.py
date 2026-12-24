"""`:::learningmap`: Lernlandkarte, Themen der Einheit als geschwungener Weg.

Syntax: eine Zeile je Thema (Station) in der Reihenfolge der Einheit. Eine eingerückte
Zeile ist ein Abzweig (Zusatz- oder Wahlthema) der Station davor; tiefer geht es nicht.
`per_row=4` (2 bis 6) bestimmt, wie viele Stationen nebeneinander stehen; der Weg läuft
schlangenförmig Zeile für Zeile. Jede Station und jeder Abzweig ist ein leerer Kreis zum
Abhaken; die letzte Station ist doppelt umrandet (Ziel). `%` macht ein Thema zur Lücke.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .diagram_svg import LINE_HEIGHT, Canvas
from .diagram_text import Cell, ParseIssue, iter_source_lines, make_cell, option_count

MIN_PER_ROW, MAX_PER_ROW = 2, 6
_DEFAULT_PER_ROW = 4
MAX_STATIONS = 24
_WIDTH = 640.0
_MARGIN = 70.0
_STATION = 13.0
_BRANCH = 9.0
_LABEL_SPACE = 2.6 * LINE_HEIGHT
"""Platz über einem Kreis für die (höchstens zweizeilige) Beschriftung."""
_ROW = _LABEL_SPACE + 2 * _STATION + LINE_HEIGHT
"""Grundhöhe einer Zeile: Beschriftung, Kreis und Abstand."""
_BRANCH_STEP = 2.0 * LINE_HEIGHT


@dataclass
class Station:
    """Ein Thema auf dem Weg mit seinen Abzweigen."""

    cell: Cell
    branches: list[Cell] = field(default_factory=list)


def parse(content) -> tuple[list[Station], list[ParseIssue]]:
    """Stationen und Abzweige aus der Einrückung (Grundlinie: die kleinste im Block).

    `LK002` (Fehler): Abzweig vor der ersten Station oder tiefer als eine Ebene.
    `LK003` (Fehler): mehr als `MAX_STATIONS` Kreise insgesamt.
    """
    stations: list[Station] = []
    issues: list[ParseIssue] = []
    sources = list(iter_source_lines(content))
    base = min((source.width for source in sources), default=0)
    branch_width = None
    total = 0
    for source in sources:
        if total == MAX_STATIONS:
            issues.append(ParseIssue("LK003", "error", source.number, f"Höchstens {MAX_STATIONS} Themen passen auf eine Lernlandkarte."))
            break
        cell = make_cell(source.text, source.show)
        if source.width <= base:
            stations.append(Station(cell))
            branch_width = None
        elif not stations or (branch_width is not None and source.width != branch_width):
            issues.append(ParseIssue("LK002", "error", source.number, "Ein Abzweig gehört eine Ebene unter ein Thema; tiefer eingerückt geht nicht."))
            continue
        else:
            branch_width = source.width
            stations[-1].branches.append(cell)
        total += 1
    return stations, issues


def _per_row(options) -> int | None:
    """Stationen je Zeile aus `per_row`, ohne Angabe der Standard.

    Args:
        options: Blockoptionen.

    Returns:
        Zahl von `MIN_PER_ROW` bis `MAX_PER_ROW` oder ``None`` bei ungültiger Angabe (dann
        meldet `check` `LK004`, und der Renderer nimmt den Standard).
    """
    return option_count(options, "per_row", _DEFAULT_PER_ROW, MIN_PER_ROW, MAX_PER_ROW)


def check(collect, options, _model) -> None:
    """Meldet `LK004` (Fehler), wenn `per_row` keine Zahl von 2 bis 6 ist.

    Args:
        collect: Diagnose-Sammler.
        options: Blockoptionen.
        _model: Stationen (ungenutzt).
    """
    if _per_row(options) is None:
        collect.add("LK004", f"`per_row` muss eine Zahl von {MIN_PER_ROW} bis {MAX_PER_ROW} sein.", anchor="LK004")


def _layout(stations: list[Station], per_row: int) -> tuple[list[tuple[float, float]], float]:
    """Mittelpunkte der Stationen auf einem Schlangenweg und die Gesamthöhe.

    Gerade Zeilen laufen von links nach rechts, ungerade zurück, damit der Weg ohne Sprung
    weitergeht. Eine Zeile wird um die Abzweige ihrer längsten Station höher.

    Args:
        stations: Stationen in Wegreihenfolge.
        per_row: Stationen je Zeile.

    Returns:
        ``(punkte, höhe)``.
    """
    step = (_WIDTH - 2 * _MARGIN) / max(per_row - 1, 1)
    points, y = [], _LABEL_SPACE + _STATION
    for start in range(0, len(stations), per_row):
        row = stations[start:start + per_row]
        reverse = (start // per_row) % 2 == 1
        for offset in range(len(row)):
            column = per_row - 1 - offset if reverse else offset
            points.append((_MARGIN + column * step, y))
        y += _ROW + max(len(station.branches) for station in row) * _BRANCH_STEP
    return points, y - _ROW + _STATION + LINE_HEIGHT / 2


def _path(points: list[tuple[float, float]], per_row: int) -> str:
    """SVG-Pfad des Wegs durch alle Stationen.

    Innerhalb einer Zeile gerade Strecken, am Zeilenende eine Kehre als Kurve nach außen,
    damit der Weg wie ein Pfad und nicht wie ein Zickzack aussieht.

    Args:
        points: Mittelpunkte aus `_layout`.
        per_row: Stationen je Zeile.
    """
    data = f"M {points[0][0]:.1f} {points[0][1]:.1f}"
    for index in range(1, len(points)):
        (x0, y0), (x1, y1) = points[index - 1], points[index]
        if index % per_row:
            data += f" L {x1:.1f} {y1:.1f}"
            continue
        bulge = _MARGIN * 0.8 if x0 > _WIDTH / 2 else -_MARGIN * 0.8
        data += f" C {x0 + bulge:.1f} {y0:.1f} {x1 + bulge:.1f} {y1:.1f} {x1:.1f} {y1:.1f}"
    return data


def render(options, content, include_solutions=False) -> str:
    """Zeichnet Weg, Stationen mit Abhakkreisen, Abzweige und Beschriftungen.

    Die letzte Station hat einen doppelten Kreis als Ziel. Abzweige hängen gestrichelt unter
    ihrer Station; in der rechten Hälfte steht ihr Text links vom Kreis, damit er nicht über
    den Rand läuft. Ohne Stationen entsteht eine leere Fläche als Platzhalter.

    Args:
        options: Blockoptionen (`per_row`).
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML.
    """
    stations, _issues = parse(content)
    if not stations:
        return Canvas(include_solutions).finish("learningmap", options, _WIDTH, 2 * _STATION)
    per_row = _per_row(options) or _DEFAULT_PER_ROW
    points, height = _layout(stations, per_row)
    step = (_WIDTH - 2 * _MARGIN) / max(per_row - 1, 1)
    label_width = min(step - 12, 150.0)
    canvas = Canvas(include_solutions)
    if len(points) > 1:
        canvas.path(_path(points, per_row), css="diagram-accent")
    for index, (station, (x, y)) in enumerate(zip(stations, points)):
        if station.branches:
            last_y = y + len(station.branches) * _BRANCH_STEP
            canvas.line(x, y + _STATION, x, last_y - _BRANCH, dashed=True)
        # Rechte Hälfte: Abzweig-Beschriftung links vom Kreis, sonst liefe sie über den Rand.
        side = -1 if x > _WIDTH / 2 else 1
        for number, branch in enumerate(station.branches, start=1):
            branch_y = y + number * _BRANCH_STEP
            canvas.ellipse(x, branch_y, _BRANCH, _BRANCH)
            text_x = x + side * (_BRANCH + 4 + label_width / 2)
            canvas.label(branch, text_x, branch_y, label_width, LINE_HEIGHT * 2, align="left" if side > 0 else "right", wrap=True)
        if index == len(stations) - 1 and len(stations) > 1:
            canvas.ellipse(x, y, _STATION + 4, _STATION + 4)
        canvas.ellipse(x, y, _STATION, _STATION)
        label_x, align = x, "center"
        if index and index % per_row == 0:
            # Erste Station nach einer Kehre: Beschriftung nach innen, sonst kreuzt sie der Weg.
            inward = -1 if x > _WIDTH / 2 else 1
            label_x, align = x + inward * (label_width / 2 - _STATION), "right" if inward < 0 else "left"
        canvas.label(station.cell, label_x, y - _STATION - 1.2 * LINE_HEIGHT, label_width, LINE_HEIGHT * 2, align=align, wrap=True)
    return canvas.finish("learningmap", options, _WIDTH, height)

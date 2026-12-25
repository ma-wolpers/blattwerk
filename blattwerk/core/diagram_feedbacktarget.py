"""`:::feedbacktarget`: Feedback-Zielscheibe, ein Sektor je Kriterium.

Syntax: eine Zeile je Kriterium; das erste beginnt oben, die übrigen folgen im
Uhrzeigersinn. `steps=4` (2 bis 10) zeichnet so viele Ringe, nummeriert von außen (1)
nach innen: Die Mitte heißt „trifft voll zu“. `levels="nie, selten, oft, immer"` benennt die
Stufen von außen nach innen; die Namen stehen in einer Legende unter der Scheibe, die
Ringzahl folgt dann aus der Anzahl. `%` macht ein Kriterium im Arbeitsblatt zur Lücke.

Schüler:innen markieren je Sektor einen Punkt; je näher an der Mitte, desto besser.
"""

from __future__ import annotations

import math

from .diagram_svg import DATA_TONES, LINE_HEIGHT, Canvas
from .diagram_text import ParseIssue, iter_source_lines, make_cell, option_count

MIN_STEPS, MAX_STEPS = 2, 10
_DEFAULT_STEPS = 4
MAX_CRITERIA = 12
_RADIUS = 170.0
_LABEL_WIDTH = 150.0
_SIDE = _LABEL_WIDTH + 20.0
"""Platz links und rechts der Scheibe für die Kriterien."""
_TOP = 2.4 * LINE_HEIGHT
"""Platz über und unter der Scheibe für Kriterien oben/unten."""


def parse(content) -> tuple[list, list[ParseIssue]]:
    """Liest je Zeile ein Kriterium (einen Sektor).

    Args:
        content: Blockinhalt.

    Returns:
        ``(zellen, issues)``; mehr als `MAX_CRITERIA` ergibt `FT002` (Fehler), die
        überzähligen fallen weg.
    """
    cells, issues = [], []
    for source in iter_source_lines(content):
        if len(cells) == MAX_CRITERIA:
            issues.append(ParseIssue("FT002", "error", source.number, f"Höchstens {MAX_CRITERIA} Kriterien passen auf eine Zielscheibe."))
            break
        cells.append(make_cell(source.text, source.show))
    return cells, issues


def _levels(options) -> list[str]:
    """Stufennamen aus `levels`, kommagetrennt, von außen nach innen.

    Args:
        options: Blockoptionen.

    Example:
        >>> _levels({'levels': 'kaum, teils, gut'})
        ['kaum', 'teils', 'gut']
    """
    raw = str((options or {}).get("levels") or "")
    return [part.strip() for part in raw.split(",") if part.strip()]


def _steps(options) -> int | None:
    """Ringzahl aus `steps`, ohne `steps` aus der Zahl der `levels`, sonst der Standard.

    Args:
        options: Blockoptionen.

    Returns:
        Ringzahl oder ``None``, wenn `steps` keine Zahl von `MIN_STEPS` bis `MAX_STEPS` ist
        (dann meldet `check` `FT003`, und der Renderer nimmt den Standard).
    """
    names = _levels(options)
    return option_count(options, "steps", len(names) if names else _DEFAULT_STEPS, MIN_STEPS, MAX_STEPS)


def check(collect, options, model) -> None:
    """Prüft Ringzahl, Skala und Kriterienzahl.

    `FT003` (Fehler): `steps` außerhalb 2 bis 10 oder `levels` mit falscher Länge, auch
    wenn `steps` und `levels` einander widersprechen. `FT004` (Warnung): nur ein Kriterium.

    Args:
        collect: Diagnose-Sammler.
        options: Blockoptionen.
        model: Kriterien aus `parse`.
    """
    names = _levels(options)
    steps = _steps(options)
    if steps is None:
        collect.add("FT003", f"`steps` muss eine Zahl von {MIN_STEPS} bis {MAX_STEPS} sein.", anchor="FT003")
    elif names and len(names) != steps:
        collect.add("FT003", f"`levels` nennt {len(names)} Stufen, `steps` verlangt {steps}.", anchor="FT003")
    elif names and not MIN_STEPS <= len(names) <= MAX_STEPS:
        collect.add("FT003", f"`levels` braucht {MIN_STEPS} bis {MAX_STEPS} Stufen.", anchor="FT003")
    if len(model) == 1:
        collect.add("FT004", "Eine Zielscheibe mit nur einem Kriterium ist ein einzelner Kreis; mindestens zwei sind sinnvoll.", anchor="FT004")


def _circle(radius: float, cx: float, cy: float) -> str:
    """SVG-Pfad eines Kreises aus zwei Halbbögen.

    Als Pfad statt als Kreis-Element, weil Pfade auf der Zeichenfläche ohne Füllung bleiben
    und die Sektoren darunter sichtbar lassen.

    Args:
        radius: Radius.
        cx: Mittelpunkt x.
        cy: Mittelpunkt y.
    """
    return (
        f"M {cx - radius:.1f} {cy:.1f} a {radius:.1f} {radius:.1f} 0 1 0 {2 * radius:.1f} 0 "
        f"a {radius:.1f} {radius:.1f} 0 1 0 {-2 * radius:.1f} 0"
    )


def _label_box(angle: float, cx: float, cy: float) -> tuple[float, float, str]:
    """Mittelpunkt und Ausrichtung einer Kriteriumsbeschriftung außerhalb der Scheibe.

    Rechts der Scheibe linksbündig, links rechtsbündig, oben und unten mittig und eine Zeile
    weiter weg, damit der Text die Scheibe nicht berührt.

    Args:
        angle: Winkel der Sektormitte.
        cx: Scheibenmitte x.
        cy: Scheibenmitte y.

    Returns:
        ``(x, y, ausrichtung)``.
    """
    edge_x = cx + (_RADIUS + 10) * math.cos(angle)
    edge_y = cy + (_RADIUS + 10) * math.sin(angle)
    horizontal = math.cos(angle)
    if horizontal > 0.25:
        return edge_x + _LABEL_WIDTH / 2, edge_y, "left"
    if horizontal < -0.25:
        return edge_x - _LABEL_WIDTH / 2, edge_y, "right"
    shift = LINE_HEIGHT if math.sin(angle) > 0 else -LINE_HEIGHT
    return edge_x, edge_y + shift, "center"


def render(options, content, include_solutions=False) -> str:
    """Zeichnet die Zielscheibe: Sektoren je Kriterium, Ringe, Ringzahlen und Kriterien.

    Die Ringzahlen stehen auf der oberen Grenze, Stufe 1 außen und die höchste innen (wie
    bei einer Zielscheibe). Mit `levels` erklärt eine Legende die Zahlen.

    Args:
        options: Blockoptionen (`steps`, `levels`).
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML.
    """
    cells, _issues = parse(content)
    steps = _steps(options) or _DEFAULT_STEPS
    names = _levels(options) if len(_levels(options)) == steps else []
    count = max(len(cells), 1)
    width = 2 * (_RADIUS + _SIDE)
    cx, cy = width / 2, _TOP + _RADIUS
    height = cy + _RADIUS + _TOP + (LINE_HEIGHT * 1.5 if names else 0)
    canvas = Canvas(include_solutions)
    span = 2 * math.pi / count
    start = -math.pi / 2
    for index in range(count):
        first = start + index * span
        canvas.sector(cx, cy, _RADIUS, first, first + span - 1e-6, DATA_TONES[index % len(DATA_TONES)])
    for ring in range(1, steps + 1):
        canvas.path(_circle(_RADIUS * ring / steps, cx, cy))
    if count > 1:
        for index in range(count):
            angle = start + index * span
            canvas.line(cx, cy, cx + _RADIUS * math.cos(angle), cy + _RADIUS * math.sin(angle))
    band = _RADIUS / steps
    for number in range(1, steps + 1):
        # Ringzahl auf der Grenze oben: Stufe 1 außen, die höchste in der Mitte.
        middle = _RADIUS - (number - 0.5) * band
        canvas.label(str(number), cx + 9, cy - middle, 18, LINE_HEIGHT, weight="bold")
    for index, cell in enumerate(cells):
        label_x, label_y, align = _label_box(start + (index + 0.5) * span, cx, cy)
        canvas.label(cell, label_x, label_y, _LABEL_WIDTH, LINE_HEIGHT * 2, align=align, wrap=True)
    if names:
        legend = " · ".join(f"{number} = {name}" for number, name in enumerate(names, start=1))
        canvas.label(legend, cx, height - LINE_HEIGHT, width - 20, LINE_HEIGHT)
    return canvas.finish("feedbacktarget", options, width, height)

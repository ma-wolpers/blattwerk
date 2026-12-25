"""`:::cycle`: Kreislauf, eine Zeile je Schritt, im Uhrzeigersinn mit gebogenen Pfeilen.

Syntax: je Zeile ein Schritt (`Verdunstung`), Inline-Lücken wie `%{Kondensation}` oder `%`
am Zeilenanfang für den ganzen Schritt. `center="Wasserkreislauf"` setzt einen Titel in die
Mitte. Der erste Schritt steht oben, die übrigen folgen im Uhrzeigersinn; der letzte Pfeil
führt zurück zum ersten.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .diagram_svg import DATA_TONES, LINE_HEIGHT, Canvas, balanced_lines, text_width
from .diagram_text import Cell, ParseIssue, iter_source_lines, make_cell

MAX_STEPS = 12
"""Mehr Schritte passen nicht lesbar auf einen Kreis."""
_BOX_TEXT = 104.0
_BOX_PAD = 10.0
_ARC_GAP = 6.0
_MIN_RADIUS = 80.0
_MARGIN = 10.0
_CENTER_TEXT = 120.0


@dataclass(frozen=True)
class Step:
    """Ein Schritt des Kreislaufs mit seiner Quellzeile."""

    line: int
    text: Cell


def parse(content) -> tuple[list[Step], list[ParseIssue]]:
    """Liest je Zeile einen Schritt.

    Mehr als `MAX_STEPS` Schritte passen nicht lesbar auf einen Kreis; die überzähligen
    fallen weg und werden gemeldet.

    Args:
        content: Blockinhalt.

    Returns:
        ``(schritte, issues)``; `CY003` bei zu vielen Schritten (Fehler).
    """
    steps = [Step(source.number, make_cell(source.text, source.show)) for source in iter_source_lines(content)]
    issues: list[ParseIssue] = []
    if len(steps) > MAX_STEPS:
        issues.append(ParseIssue("CY003", "error", steps[MAX_STEPS].line, f"Ein Kreislauf hat höchstens {MAX_STEPS} Schritte."))
        steps = steps[:MAX_STEPS]
    return steps, issues


def check(collect, _options, steps: list[Step]) -> None:
    """Warnt mit `CY002` bei nur einem Schritt; ein Kreislauf braucht mindestens zwei.

    Args:
        collect: Diagnose-Sammler.
        _options: Blockoptionen (ungenutzt).
        steps: Schritte aus `parse`.
    """
    if len(steps) == 1:
        collect.add("CY002", "Ein Kreislauf braucht mindestens zwei Schritte.", anchor="CY002")


def _box_size(step: Step) -> tuple[float, float]:
    """Breite und Höhe des Kastens nach dem ausgewogen umbrochenen Text.

    Args:
        step: Schritt.
    """
    lines = balanced_lines(step.text.text, _BOX_TEXT)
    width = max(text_width(line) for line in lines) if lines else 0.0
    return max(width, 40.0) + 2 * _BOX_PAD, len(lines) * LINE_HEIGHT + _BOX_PAD


def _radius(count: int, sizes: list[tuple[float, float]], title_width: float) -> float:
    """Kreisradius, bei dem benachbarte Kästen sich nicht berühren.

    Der Abstand zweier Nachbarn auf dem Kreis ist die Sehne `2 r sin(π/n)`; sie muss die
    Diagonale des größten Kastens plus Abstand fassen. Mit Mitteltitel reicht der Radius
    außerdem so weit, dass seitliche Kästen den Titel nicht berühren.

    Args:
        count: Zahl der Schritte.
        sizes: Kastengrößen.
        title_width: Breite des Mitteltitels, 0 ohne Titel.

    Returns:
        Radius; 0 bei weniger als zwei Schritten.
    """
    if count < 2:
        return 0.0
    largest = max(math.hypot(w, h) for w, h in sizes)
    clear_title = title_width / 2 + max(w for w, _h in sizes) / 2 + 2 * _ARC_GAP if title_width else 0.0
    return max(_MIN_RADIUS, clear_title, (largest + 2 * _ARC_GAP + 24) / (2 * math.sin(math.pi / count)))


def _exit_angle(radius: float, angle: float, size: tuple[float, float]) -> float:
    """Winkel, um den ein Bogen ab der Kastenmitte bis knapp hinter den Kastenrand läuft.

    Die Bogenrichtung ist die Tangente; der Abstand bis zum Rand entlang dieser Richtung
    ist die Sehne, aus der der Winkel folgt. So beginnt und endet jeder Pfeil am Kasten
    statt in ihm.

    Args:
        radius: Kreisradius.
        angle: Lage des Kastens auf dem Kreis.
        size: Kastengröße.
    """
    dx, dy = abs(math.sin(angle)), abs(math.cos(angle))
    half_w, half_h = size[0] / 2, size[1] / 2
    reach = min(half_w / dx if dx > 1e-9 else math.inf, half_h / dy if dy > 1e-9 else math.inf) + _ARC_GAP
    return 2 * math.asin(min(1.0, reach / (2 * radius)))


def _point(cx: float, cy: float, radius: float, angle: float) -> tuple[float, float]:
    """Punkt auf dem Kreis um `(cx, cy)` beim Winkel `angle` (Bogenmaß, SVG-Richtung).

    Example:
        >>> _point(0.0, 0.0, 10.0, 0.0)
        (10.0, 0.0)
    """
    return cx + radius * math.cos(angle), cy + radius * math.sin(angle)


def _draw_arcs(canvas: Canvas, center: tuple[float, float], radius: float, angles: list[float], sizes) -> None:
    """Zeichnet gebogene Pfeile von jedem Schritt zum nächsten, der letzte zurück zum ersten.

    Stehen zwei Kästen so nah, dass kein Bogen zwischen sie passt, entfällt dieser Pfeil.

    Args:
        canvas: Zeichenfläche.
        center: Kreismittelpunkt.
        radius: Kreisradius.
        angles: Lage jedes Kastens.
        sizes: Kastengrößen.
    """
    count = len(angles)
    step = 2 * math.pi / count
    for index in range(count):
        start = angles[index] + _exit_angle(radius, angles[index], sizes[index])
        nxt = (index + 1) % count
        end = angles[index] + step - _exit_angle(radius, angles[nxt], sizes[nxt])
        if end <= start:
            continue  # Kästen zu nah, kein sichtbarer Bogen
        x1, y1 = _point(*center, radius, start)
        x2, y2 = _point(*center, radius, end)
        canvas.path(f"M {x1:.1f} {y1:.1f} A {radius:.1f} {radius:.1f} 0 0 1 {x2:.1f} {y2:.1f}", css="diagram-accent")
        canvas.arrow((x2, y2), _point(*center, radius, end - 0.05), "solid")


def render(options, content, include_solutions=False) -> str:
    """Zeichnet die Schritte als getönte Kästen auf einem Kreis, beginnend oben.

    Die Töne wechseln je Schritt (`DATA_TONES`), damit benachbarte Schritte auch im
    S/W-Druck unterscheidbar sind. `center=` steht fett in der Mitte.

    Args:
        options: Blockoptionen (`center`).
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML; leer bei leerem Block.
    """
    steps, _issues = parse(content)
    if not steps:
        return ""
    options = options or {}
    sizes = [_box_size(step) for step in steps]
    title = str(options.get("center") or "").strip()
    title_lines = balanced_lines(title, _CENTER_TEXT) if title else []
    title_width = max(text_width(line) for line in title_lines) + 10 if title_lines else 0.0
    radius = _radius(len(steps), sizes, title_width)
    half_w = max(w for w, _h in sizes) / 2
    half_h = max(h for _w, h in sizes) / 2
    center = (_MARGIN + radius + half_w, _MARGIN + radius + half_h)
    angles = [-math.pi / 2 + index * 2 * math.pi / len(steps) for index in range(len(steps))]
    canvas = Canvas(include_solutions)
    if len(steps) > 1:
        _draw_arcs(canvas, center, radius, angles, sizes)
    for index, (step, angle, (width, height)) in enumerate(zip(steps, angles, sizes)):
        x, y = _point(*center, radius, angle)
        canvas.rect(x, y, width, height, radius=8.0, css=DATA_TONES[index % len(DATA_TONES)])
        canvas.label(step.text, x, y, width - _BOX_PAD, height, wrap=True)
    if title_lines and len(steps) > 1:
        canvas.label(make_cell(title), *center, title_width, len(title_lines) * LINE_HEIGHT + 4, wrap=True, weight="bold")
    return canvas.finish("cycle", options, 2 * (_MARGIN + radius + half_w), 2 * (_MARGIN + radius + half_h))

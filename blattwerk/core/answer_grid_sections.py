"""Sektionsrenderer der Geometry für `points`, `sequence`, `pairs` und `functions` samt Zeichenbausteinen.

Jeder Sektionsrenderer liest seine YAML-Einträge (`answer_grid_entries`) und zeichnet sie
mit einem Baustein, der schon gelesene Werte nimmt: `draw_point` und `draw_segment`. Die
Konstruktionen (`answer_grid_construction`) zeichnen ihre Punkte und Strecken mit genau
diesen Bausteinen, ohne Umweg über YAML; Aussehen, Labels und Hindernisse fürs
Label-Layout bleiben so an einer Stelle.

Vertrag aller Sektionsrenderer: ``(raw_entries, coord_system, frame, include_solutions,
options) -> (shapes, label_specs, obstacles)``. ``options`` sind die Blockoptionen (die
Konstruktion braucht `unit`); die übrigen Sektionen ignorieren sie.
"""

from __future__ import annotations

from .answer_grid_coords import to_svg
from .answer_grid_entries import _parse_functions, _parse_pairs, _parse_points, _parse_sequence
from .answer_grid_function_eval import _sample_function_points
from .answer_grid_label_model import (
    TIER_LINE,
    LabelSpec,
    Obstacle,
    point_cross_obstacles,
    polyline_obstacles,
    stroke_pad,
)
from .answer_grid_svg_style import _svg_fill_style_attr, _svg_stroke_style_attr

_CROSS_HALF = 0.18


def _point_cross_svg(px, py, mode, stroke_style):
    """Die beiden Linien eines Punktkreuzes (Markup unverändert seit vor dem Umzug aus `answer_grid_primitives`).

    Args:
        px: x in SVG-Koordinaten.
        py: y in SVG-Koordinaten.
        mode: Sichtbarkeit für die CSS-Klasse.
        stroke_style: Fertiges ``style``-Attribut oder leerer Text.

    Returns:
        Zwei ``<line>``-Elemente.
    """
    h = _CROSS_HALF
    return [
        f"<line class='grid-point grid-mode-{mode}'{stroke_style} x1='{px - h:.4f}' y1='{py - h:.4f}' x2='{px + h:.4f}' y2='{py + h:.4f}' />",
        f"<line class='grid-point grid-mode-{mode}'{stroke_style} x1='{px - h:.4f}' y1='{py + h:.4f}' x2='{px + h:.4f}' y2='{py - h:.4f}' />",
    ]


def draw_point(px, py, label, color, thickness, mode, label_mode=None):
    """Zeichnet einen Punkt als Kreuz mit optionalem Label (Standard: rechts oberhalb).

    Gemeinsamer Baustein von `points`, `sequence` und den Konstruktionen.

    Args:
        px: x in SVG-Koordinaten.
        py: y in SVG-Koordinaten.
        label: Beschriftung oder leerer Text.
        color: Geprüfte Farbe oder ``None`` (Farbe der Sichtbarkeit aus dem CSS).
        thickness: Geprüfte Strichstärke oder ``None``.
        mode: Sichtbarkeit für die CSS-Klasse (`both`, `worksheet`, `solution`).
        label_mode: Abweichende Sichtbarkeit nur fürs Label (eine Konstruktion färbt ein
            Label mit Lösungsteil in der Lösung grün, auch wenn der Punkt beiden gehört).

    Returns:
        ``(shapes, labels, obstacles)``.
    """
    shapes = _point_cross_svg(px, py, mode, _svg_stroke_style_attr(color, thickness))
    obstacles = point_cross_obstacles(px, py, thickness or 1.15)
    labels = []
    if label:
        labels.append(LabelSpec(
            text=label, css_class=f"grid-point-label grid-mode-{label_mode or mode}", x=px + 0.24, y=py - 0.24,
            kind="point", anchor=(px, py), style_attr=_svg_fill_style_attr(color),
        ))
    return shapes, labels, obstacles


def draw_segment(start, end, label, color, thickness, mode, line_style, label_mode=None, css_class="grid-segment"):
    """Zeichnet eine Strecke mit optionalem Label (Standard: rechts oberhalb der Mitte).

    Gemeinsamer Baustein von `pairs` und den Konstruktionen (auch für Geraden und Strahlen,
    die vorher auf den sichtbaren Bereich gekürzt wurden).

    Args:
        start: Anfang in SVG-Koordinaten.
        end: Ende in SVG-Koordinaten.
        label: Beschriftung oder leerer Text.
        color: Geprüfte Farbe oder ``None``.
        thickness: Geprüfte Strichstärke oder ``None``.
        mode: Sichtbarkeit für die CSS-Klasse.
        line_style: ``solid`` oder ``dashed``.
        label_mode: Abweichende Sichtbarkeit nur fürs Label (siehe `draw_point`).
        css_class: Linienklasse; Konstruktionen zeichnen Geraden und Strahlen als dünnere
            ``grid-line``, Strecken bleiben ``grid-segment`` wie in `pairs`.

    Returns:
        ``(shapes, labels, obstacles)``.
    """
    (gx1, gy1), (gx2, gy2) = start, end
    stroke_style = _svg_stroke_style_attr(color, thickness)
    shapes = [
        f"<line class='{css_class} {css_class}-{line_style} grid-mode-{mode}'{stroke_style} x1='{gx1:.4f}' y1='{gy1:.4f}' x2='{gx2:.4f}' y2='{gy2:.4f}' />"
    ]
    mid_x, mid_y = (gx1 + gx2) / 2, (gy1 + gy2) / 2
    obstacles = [Obstacle(TIER_LINE, "segment", (gx1, gy1, gx2, gy2), stroke_pad(thickness or 2.5), ("segment", (mid_x, mid_y)))]
    labels = []
    if label:
        labels.append(LabelSpec(
            text=label, css_class=f"grid-segment-label grid-mode-{label_mode or mode}", x=mid_x + 0.16, y=mid_y - 0.16,
            kind="segment", anchor=(mid_x, mid_y), style_attr=_svg_fill_style_attr(color),
        ))
    return shapes, labels, obstacles


def _collect(parts):
    """Fügt mehrere ``(shapes, labels, obstacles)`` zu einem zusammen, in der gegebenen Reihenfolge.

    Die Reihenfolge ist Teil der Ausgabe (Zeichenreihenfolge und deterministisches
    Label-Layout); sie bleibt deshalb genau wie bei der früheren Schleife.

    Args:
        parts: Ergebnisse von Zeichenbausteinen.

    Returns:
        Die vereinigten Listen.
    """
    shapes, labels, obstacles = [], [], []
    for part_shapes, part_labels, part_obstacles in parts:
        shapes.extend(part_shapes)
        labels.extend(part_labels)
        obstacles.extend(part_obstacles)
    return shapes, labels, obstacles


def render_points_section(raw_entries, coord_system, frame, include_solutions, _options=None):
    """Section-Renderer für `points`: liest die Einträge und zeichnet jeden mit `draw_point`.

    Punkte im Randbereich werden gezeichnet, Punkte außerhalb nicht (der Validator meldet sie).

    Args:
        raw_entries: YAML-Liste der Sektion.
        coord_system: Umrechnung Objekt- → Mathe-Rasterkoordinaten.
        frame: Rahmen.
        include_solutions: ``True`` für die Lösung.
        _options: Blockoptionen (hier ungenutzt, gemeinsamer Vertrag).

    Returns:
        ``(shapes, labels, obstacles)``.
    """
    entries = _parse_points(raw_entries, coord_system, include_solutions)
    return _collect(
        draw_point(*to_svg(math_x, math_y, frame.height_units), label, color, thickness, mode)
        for math_x, math_y, label, color, thickness, mode in entries
        if frame.is_visible(math_x, math_y)
    )


def render_sequence_section(raw_entries, coord_system, frame, include_solutions, _options=None):
    """Section-Renderer für `sequence`: Verbindungslinie nach x sortiert, darüber die Punktkreuze.

    Args:
        raw_entries: YAML-Liste der Sektion.
        coord_system: Umrechnung Objekt- → Mathe-Rasterkoordinaten.
        frame: Rahmen.
        include_solutions: ``True`` für die Lösung.
        _options: Blockoptionen (ungenutzt).

    Returns:
        ``(shapes, labels, obstacles)``; Farbe und Dicke der Linie kommen vom ersten Punkt.
    """
    entries = _parse_sequence(raw_entries, coord_system, include_solutions)
    rows = frame.height_units
    visible = [(*to_svg(x, y, rows), *rest) for x, y, *rest in entries if frame.is_visible(x, y)]

    shapes, labels, obstacles = [], [], []
    if len(visible) >= 2:
        seq_color, seq_thickness, seq_mode = visible[0][3], visible[0][4], visible[0][5]
        ordered = sorted(visible, key=lambda item: item[0])
        points_attr = " ".join(f"{x:.4f},{y:.4f}" for x, y, _label, _color, _thickness, _mode in ordered)
        stroke_style = _svg_stroke_style_attr(seq_color, seq_thickness)
        shapes.append(
            f"<polyline class='grid-sequence-line grid-mode-{seq_mode}'{stroke_style} points='{points_attr}' />"
        )
        obstacles.extend(polyline_obstacles([(x, y) for x, y, *_rest in ordered], TIER_LINE, stroke_pad(seq_thickness or 1.5)))

    point_shapes, point_labels, point_obstacles = _collect(draw_point(*entry) for entry in visible)
    return shapes + point_shapes, labels + point_labels, obstacles + point_obstacles


def render_pairs_section(raw_entries, coord_system, frame, include_solutions, _options=None):
    """Section-Renderer für `pairs`: liest die Strecken und zeichnet jede mit `draw_segment`.

    Args:
        raw_entries: YAML-Liste der Sektion.
        coord_system: Umrechnung Objekt- → Mathe-Rasterkoordinaten.
        frame: Rahmen.
        include_solutions: ``True`` für die Lösung.
        _options: Blockoptionen (ungenutzt).

    Returns:
        ``(shapes, labels, obstacles)``.
    """
    entries = _parse_pairs(raw_entries, coord_system, include_solutions)
    rows = frame.height_units
    return _collect(
        draw_segment(to_svg(x1, y1, rows), to_svg(x2, y2, rows), label, color, thickness, mode, line_style)
        for x1, y1, x2, y2, label, color, thickness, mode, line_style in entries
    )


def render_functions_section(raw_entries, coord_system, frame, include_solutions, _options=None):
    """Section-Renderer für `functions`: Graph als Polylinie aus Proben bis in den Randbereich.

    Die Hindernisse nutzen genau die gezeichneten Proben; das Label steht am Kurvenende.

    Args:
        raw_entries: YAML-Liste der Sektion.
        coord_system: Umrechnung (Achse nötig für Funktionen).
        frame: Rahmen.
        include_solutions: ``True`` für die Lösung.
        _options: Blockoptionen (ungenutzt).

    Returns:
        ``(shapes, labels, obstacles)``.
    """
    entries = _parse_functions(raw_entries, coord_system.axis_active, include_solutions)
    shapes, labels, obstacles = [], [], []
    for expr, x_min, x_max, label, color, thickness, mode, line_style in entries:
        samples = _sample_function_points(expr, x_min, x_max, coord_system, frame)
        if len(samples) < 2:
            continue
        poly_points = [to_svg(x, y, frame.height_units) for x, y in samples]
        points_attr = " ".join(f"{x:.4f},{y:.4f}" for x, y in poly_points)
        stroke_style = _svg_stroke_style_attr(color, thickness)
        shapes.append(
            f"<polyline class='grid-function-line grid-function-line-{line_style} grid-mode-{mode}'{stroke_style} points='{points_attr}' />"
        )
        obstacles.extend(polyline_obstacles(poly_points, TIER_LINE, stroke_pad(thickness or 1.1), owner=("function", poly_points[-1])))
        if label:
            end_x, end_y = poly_points[-1]
            labels.append(LabelSpec(
                text=label, css_class=f"grid-function-label grid-mode-{mode}", x=end_x + 0.16, y=end_y - 0.16,
                kind="function", anchor=(end_x, end_y), style_attr=_svg_fill_style_attr(color),
            ))
    return shapes, labels, obstacles

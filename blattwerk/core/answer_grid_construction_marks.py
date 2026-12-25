"""Zeichenformen, die es nur in Konstruktionen gibt: gekürzte Geraden, Vektorspitzen, Markierungen, Winkel, Sektoren.

Alles arbeitet in SVG-Koordinaten der Geometry (1 Einheit = 1 Rasterzelle, `y` nach unten),
außer `clip_line`, die in Mathe-Rasterkoordinaten kürzt (der sichtbare Bereich ist dort
definiert). Winkel werden im gezeichneten Raum bestimmt, damit Bogen und Schenkel auch
bei ungleichen Schritten (`step_x` ≠ `step_y`, Warnung `GK011`) zusammenpassen.

Markup folgt den Geometry-Konventionen: Klasse je Form plus ``grid-mode-…`` für die Farbe
der Sichtbarkeit, eigene Farbe/Dicke nur als ``style``.
"""

from __future__ import annotations

import math

from .answer_grid_label_model import TIER_LINE, polyline_obstacles, stroke_pad
from .answer_grid_svg_style import _svg_shape_style_attr, _svg_stroke_style_attr

ANGLE_RADIUS = 0.6
"""Radius des Winkelbogens in Rasterzellen (bei `scale=1cm` also 6 mm)."""
MARK_SPACING = 0.12
"""Abstand mehrerer Markierungsstriche bzw. -bögen."""
ANGLE_LABEL_MAX_RADIUS = 2.0
"""Größter Bogenradius, auf den ein Winkelbogen wächst, damit sein Maß im Bogen steht."""
ANGLE_LABEL_MAX_DISTANCE = 3.0
"""Weiter als so weit vom Scheitel rückt ein Winkelmaß nicht (sehr spitze Winkel)."""
_LABEL_GAP = 0.06
_TICK_HALF = 0.18
_HEAD_LENGTH = 0.35
_HEAD_HALF_WIDTH = 0.13
_ARC_SAMPLES = 24


def clip_line(a, b, kind, extent):
    """Kürzt eine Gerade oder einen Strahl auf den sichtbaren Bereich (Liang-Barsky).

    Args:
        a: Erster Punkt in Mathe-Rasterkoordinaten (Anfang des Strahls).
        b: Zweiter Punkt (Richtung).
        kind: ``line`` (beidseitig unbegrenzt) oder ``ray`` (ab `a`).
        extent: ``(links, unten, rechts, oben)`` des sichtbaren Bereichs.

    Returns:
        ``(anfang, ende)`` des sichtbaren Stücks oder ``None``, wenn nichts sichtbar ist.

    Example:
        >>> clip_line((1.0, 1.0), (2.0, 1.0), "line", (0.0, 0.0, 4.0, 3.0))
        ((0.0, 1.0), (4.0, 1.0))
        >>> clip_line((1.0, 1.0), (2.0, 1.0), "ray", (0.0, 0.0, 4.0, 3.0))
        ((1.0, 1.0), (4.0, 1.0))
    """
    dx, dy = b[0] - a[0], b[1] - a[1]
    low, high = (0.0 if kind == "ray" else -math.inf), math.inf
    left, bottom, right, top = extent
    for p, q in ((-dx, a[0] - left), (dx, right - a[0]), (-dy, a[1] - bottom), (dy, top - a[1])):
        if abs(p) < 1e-12:
            if q < 0:
                return None
            continue
        t = q / p
        if p < 0:
            low = max(low, t)
        else:
            high = min(high, t)
    if low > high or math.isinf(low) or math.isinf(high):
        return None
    return (a[0] + low * dx, a[1] + low * dy), (a[0] + high * dx, a[1] + high * dy)


def _unit(start, end):
    """Einheitsvektor von `start` nach `end` im SVG-Raum samt Länge.

    Args:
        start: Anfang.
        end: Ende.

    Returns:
        ``((ux, uy), länge)`` oder ``None`` bei Länge 0 (dann gibt es keine Richtung für
        Spitze oder Striche).
    """
    length = math.dist(start, end)
    if length < 1e-12:
        return None
    return ((end[0] - start[0]) / length, (end[1] - start[1]) / length), length


def arrow_head(start, end, mode, color):
    """Pfeilspitze eines Vektors am Ende `end` und der Punkt, an dem der Schaft enden soll.

    Der Schaft endet an der Basis der Spitze, sonst schaute das Linienende durch die Spitze.

    Args:
        start: Anfang des Vektors (SVG).
        end: Spitze (SVG).
        mode: Sichtbarkeit für die CSS-Klasse.
        color: Eigene Farbe oder ``None``.

    Returns:
        ``(markup, schaftende)``; bei Länge 0 ``([], end)``.
    """
    unit = _unit(start, end)
    if unit is None:
        return [], end
    (ux, uy), length = unit
    head = min(_HEAD_LENGTH, length / 2)
    base = (end[0] - ux * head, end[1] - uy * head)
    left = (base[0] - uy * _HEAD_HALF_WIDTH, base[1] + ux * _HEAD_HALF_WIDTH)
    right = (base[0] + uy * _HEAD_HALF_WIDTH, base[1] - ux * _HEAD_HALF_WIDTH)
    points = " ".join(f"{x:.4f},{y:.4f}" for x, y in (end, left, right))
    style = f" style='fill:{color}'" if color else ""
    return [f"<polygon class='grid-vector-arrowhead grid-mode-{mode}'{style} points='{points}' />"], base


def segment_marks(start, end, count, mode, color, thickness):
    """Markierungsstriche quer zur Strecke in ihrer Mitte (gleich lange Strecken).

    Args:
        start: Anfang (SVG).
        end: Ende (SVG).
        count: 1 bis 3 Striche.
        mode: Sichtbarkeit für die CSS-Klasse.
        color: Eigene Farbe oder ``None``.
        thickness: Eigene Dicke oder ``None``.

    Returns:
        Markup der Striche.
    """
    unit = _unit(start, end)
    if unit is None or count <= 0:
        return []
    (ux, uy), _length = unit
    mid = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    style = _svg_stroke_style_attr(color, thickness)
    marks = []
    for index in range(count):
        shift = (index - (count - 1) / 2) * MARK_SPACING
        cx, cy = mid[0] + ux * shift, mid[1] + uy * shift
        x1, y1 = cx - uy * _TICK_HALF, cy + ux * _TICK_HALF
        x2, y2 = cx + uy * _TICK_HALF, cy - ux * _TICK_HALF
        marks.append(f"<line class='grid-mark grid-mode-{mode}'{style} x1='{x1:.4f}' y1='{y1:.4f}' x2='{x2:.4f}' y2='{y2:.4f}' />")
    return marks


def svg_heading(origin, point):
    """Richtung von `origin` nach `point` im SVG-Raum, mathematisch gezählt (gegen den Uhrzeigersinn, Grad).

    Example:
        >>> svg_heading((0.0, 0.0), (0.0, -1.0))
        90.0
    """
    return math.degrees(math.atan2(origin[1] - point[1], point[0] - origin[0])) % 360.0


def svg_polar(center, radius, degrees):
    """Punkt im SVG-Raum bei Richtung `degrees` und Abstand `radius`.

    Die Richtung zählt mathematisch (gegen den Uhrzeigersinn ab rechts); die y-Umkehr des
    SVG steckt im Minus.

    Args:
        center: Bezugspunkt (SVG).
        radius: Abstand.
        degrees: Richtung in Grad.

    Returns:
        Den Punkt.
    """
    return center[0] + radius * math.cos(math.radians(degrees)), center[1] - radius * math.sin(math.radians(degrees))


def _arc_path(center, radius, start, sweep):
    """SVG-Pfad eines Bogens gegen den Uhrzeigersinn.

    Wegen der y-Umkehr ist `sweep-flag` immer 0 (wie in `answer_grid_circles`);
    `large-arc` ab mehr als 180°.

    Args:
        center: Mittelpunkt (SVG).
        radius: Radius.
        start: Startrichtung in Grad.
        sweep: Öffnung in Grad.

    Returns:
        Den Pfad für ``d``.
    """
    x1, y1 = svg_polar(center, radius, start)
    x2, y2 = svg_polar(center, radius, start + sweep)
    large = 1 if sweep > 180.0 else 0
    return f"M {x1:.4f} {y1:.4f} A {radius:.4f} {radius:.4f} 0 {large} 0 {x2:.4f} {y2:.4f}"


def arc_samples(center, radius, start, sweep):
    """Abgetasteter Bogen als Punktfolge, damit das Label-Layout ihn als Hindernis kennt.

    Args:
        center: Mittelpunkt (SVG).
        radius: Radius.
        start: Startrichtung in Grad.
        sweep: Öffnung in Grad.

    Returns:
        Punkte vom Anfang bis zum Ende des Bogens (mindestens drei).
    """
    steps = max(2, int(_ARC_SAMPLES * sweep / 360.0) + 1)
    return [svg_polar(center, radius, start + sweep * index / steps) for index in range(steps + 1)]


def _extent(half_width, half_height, degrees):
    """Ausdehnung einer achsenparallelen Box von ihrer Mitte aus in Richtung `degrees`."""
    return half_width * abs(math.cos(math.radians(degrees))) + half_height * abs(math.sin(math.radians(degrees)))


def angle_label_fit(start, sweep, half_width, half_height, marks, inside=True):
    """Bogenradius und Abstand des Winkelmaßes, sodass das Maß im Winkel steht.

    Das Maß steht auf der Winkelhalbierenden so nah am Scheitel, wie es zwischen die Schenkel
    passt: Der Abstand der Textmitte zu jedem Schenkel ist mindestens die Ausdehnung der
    (achsenparallelen) Textbox quer zu diesem Schenkel. Reicht dann ein Bogen bis
    `ANGLE_LABEL_MAX_RADIUS` um die äußerste Ecke, wächst der Bogen und das Maß steht darin;
    sonst (spitze Winkel) bleibt der Bogen klein und das Maß steht dahinter, weiter zwischen
    den Schenkeln.

    Args:
        start: Richtung des ersten Schenkels (Grad, mathematisch gezählt).
        sweep: Öffnung des gezeichneten Winkels in Grad.
        half_width: Halbe Textbreite (Rasterzellen).
        half_height: Halbe Texthöhe.
        marks: Anzahl der Bögen (`marks`, mindestens einer).
        inside: ``False`` hält den Bogen klein und stellt das Label hinter ihn (der Bogen
            eines rechten Winkels gehört dem Punkt, wenn das Label kein Maß ist).

    Returns:
        ``(bogenradius, abstand)``: Radius des innersten Bogens und Abstand der Textmitte vom
        Scheitel.

    Example:
        >>> radius, distance = angle_label_fit(0.0, 90.0, 0.4, 0.3, 1)
        >>> round(radius, 2), round(distance, 2)
        (1.21, 0.65)
        >>> angle_label_fit(0.0, 15.0, 0.4, 0.3, 1)[0]
        0.6
    """
    bisector = start + sweep / 2
    if sweep < 180.0:
        across = max(_extent(half_width, half_height, start + 90.0), _extent(half_width, half_height, start + sweep + 90.0))
        distance = (across + _LABEL_GAP) / math.sin(math.radians(sweep / 2))
    else:
        distance = _extent(half_width, half_height, bisector) + _LABEL_GAP
    distance = min(distance, ANGLE_LABEL_MAX_DISTANCE)
    cx, cy = svg_polar((0.0, 0.0), distance, bisector)
    corner = max(math.hypot(cx + sx * half_width, cy + sy * half_height) for sx in (-1, 1) for sy in (-1, 1))
    if inside and corner + _LABEL_GAP <= ANGLE_LABEL_MAX_RADIUS:
        return max(ANGLE_RADIUS, corner + _LABEL_GAP), distance
    outer = ANGLE_RADIUS + (max(1, marks) - 1) * MARK_SPACING
    return ANGLE_RADIUS, max(distance, outer + _extent(half_width, half_height, bisector) + _LABEL_GAP)


def sector_centroid_distance(radius, sweep):
    """Abstand des Schwerpunkts eines Kreissektors vom Scheitel (Mitte der Winkelfläche).

    Formel ``2 r sin(a) / (3 a)`` mit dem halben Öffnungswinkel ``a`` im Bogenmaß.

    Args:
        radius: Radius des Sektors.
        sweep: Öffnung in Grad.

    Returns:
        Den Abstand auf der Winkelhalbierenden.

    Example:
        >>> round(sector_centroid_distance(0.6, 90.0), 3)
        0.36
    """
    half = math.radians(sweep / 2)
    return 2 * radius * math.sin(half) / (3 * half) if half > 1e-9 else 2 * radius / 3


def angle_mark(vertex, start, sweep, marks, mode, color, thickness, fill, right=False, radius=ANGLE_RADIUS):
    """Winkelbogen am Scheitel; ein rechter Winkel bekommt Bogen mit Punkt (Schulkonvention).

    Args:
        vertex: Scheitel (SVG).
        start: Richtung des ersten Schenkels (mathematisch gezählt, Grad).
        sweep: Öffnung gegen den Uhrzeigersinn (Grad), im gezeichneten Raum.
        marks: Anzahl der Bögen (0 oder 1: einer; 2, 3: gleiche Winkel kennzeichnen).
        mode: Sichtbarkeit für die CSS-Klasse.
        color: Eigene Farbe oder ``None``.
        thickness: Eigene Dicke oder ``None``.
        fill: Eigene Füllfarbe oder ``None`` (dann ungefüllt).
        right: Ob der Punkt für den rechten Winkel gezeichnet wird (der Aufrufer entscheidet
            nach dem gerechneten Maß und der Beschriftung); er sitzt im Schwerpunkt der
            Bogenfläche, auch wenn ungleiche Schritte den Winkel verzerrt zeichnen.
        radius: Radius des innersten Bogens (mit Maß aus `angle_label_fit`).

    Returns:
        ``(markup, obstacles)``.
    """
    count = max(1, marks)
    shapes, obstacles = [], []
    if fill:
        first, second = svg_polar(vertex, radius, start), svg_polar(vertex, radius, start + sweep)
        wedge = sector_path(vertex, radius, radius, first, second, 1 if sweep > 180.0 else 0)
        shapes.append(f"<path class='grid-angle-fill grid-mode-{mode}' style='fill:{fill}' d='{wedge}' />")
    style = _svg_shape_style_attr(color, thickness, None)
    for index in range(count):
        arc_radius = radius + index * MARK_SPACING
        shapes.append(f"<path class='grid-angle grid-mode-{mode}'{style} d='{_arc_path(vertex, arc_radius, start, sweep)}' />")
        obstacles.extend(polyline_obstacles(arc_samples(vertex, arc_radius, start, sweep), TIER_LINE, stroke_pad(thickness or 1.0)))
    if right:
        dot_x, dot_y = svg_polar(vertex, sector_centroid_distance(radius, sweep), start + sweep / 2)
        dot_style = f" style='fill:{color}'" if color else ""
        shapes.append(f"<circle class='grid-angle-dot grid-mode-{mode}'{dot_style} cx='{dot_x:.4f}' cy='{dot_y:.4f}' r='0.07' />")
    return shapes, obstacles


def angle_label_area(vertex, start, sweep, distance):
    """Winkelsektor, in dem das Label-Layout das Winkelmaß halten muss (Flächenlabel).

    Args:
        vertex: Scheitel (SVG).
        start: Richtung des ersten Schenkels (Grad).
        sweep: Öffnung (Grad).
        distance: Abstand der Textmitte vom Scheitel; der Sektor reicht etwas weiter.

    Returns:
        Die Kontur als Punktfolge.
    """
    return (vertex, *arc_samples(vertex, distance + 0.8, start, sweep))


def sector_path(center, rx, ry, start_point, end_point, large):
    """SVG-Pfad eines Kreissektors: Mittelpunkt, Radius zum Anfang, Bogen, zurück.

    Args:
        center: Mittelpunkt (SVG).
        rx: Radius in x (Rasterzellen).
        ry: Radius in y.
        start_point: Bogenanfang (SVG).
        end_point: Bogenende (SVG).
        large: ``1`` bei mehr als 180°.

    Returns:
        Den Pfad für ``d``.
    """
    return (
        f"M {center[0]:.4f} {center[1]:.4f} L {start_point[0]:.4f} {start_point[1]:.4f} "
        f"A {rx:.4f} {ry:.4f} 0 {large} 0 {end_point[0]:.4f} {end_point[1]:.4f} Z"
    )


def compass_span(radius):
    """Halbe Öffnung eines Zirkelbogens in Grad: etwa 0,8 Zellen Bogenlänge je Seite, höchstens 30°.

    Example:
        >>> round(compass_span(3.0), 1), compass_span(1.0)
        (15.3, 30.0)
    """
    return min(30.0, math.degrees(0.8 / radius))

"""Geometrie für `:::solid`: Netze und Schrägbilder von Quader, Dreiecksprisma und Zylinder.

Alle Längen in Zeichen-Einheiten (der Aufrufer rechnet Maßeinheit → Einheiten um). Jede
Funktion liefert ein `Drawing`: Größe und eine Zeichenfunktion, die an einen Versatz zeichnet.

Schrägbild in Kavalierperspektive: Tiefe unter 45° nach rechts oben, auf die Hälfte
verkürzt. Verdeckt ist eine Kante, wenn beide angrenzenden Flächen vom Betrachter weg zeigen
(`_hidden_edges`); das gilt für jeden konvexen Körper, deshalb teilen Quader und Prisma eine Rechnung.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from .diagram_svg import LINE_HEIGHT, Canvas
from .diagram_text import Cell

DEPTH = 0.5
"""Verkürzung der Tiefe im Schrägbild."""
_COS = math.cos(math.radians(45)) * DEPTH
_VIEW = (-_COS, -_COS, 1.0)
"""Richtung, die die Projektion auf einen Punkt abbildet (für die Sichtbarkeit)."""
LABEL_ROOM = 1.6 * LINE_HEIGHT
"""Rand über und unter jeder Zeichnung für Maßbeschriftungen."""
SIDE_ROOM = 62.0
"""Rand links und rechts: Maße an senkrechten Kanten stehen neben der Zeichnung."""


@dataclass
class Drawing:
    """Eine Zeichnung: Breite, Höhe (ohne Rand) und `draw(canvas, left, top)`."""

    width: float
    height: float
    draw: Callable[[Canvas, float, float], None]


_LABEL_WIDTH = 56.0


def _label(canvas: Canvas, cell: Cell, x: float, y: float, side: int = 0) -> None:
    """Setzt eine Maßbeschriftung an `(x, y)`.

    Mittig (`side=0`) für waagrechte Kanten; neben einer senkrechten Kante beginnt sie bei
    `side=1` rechts neben `x` und endet bei `side=-1` links davor. So bleibt sie innerhalb
    von `SIDE_ROOM` und überdeckt die Kante nicht.

    Args:
        canvas: Zeichenfläche.
        cell: Beschriftung (Lücke, wenn das Maß mit `%` verborgen ist).
        x: Bezugspunkt waagrecht (Kantenmitte bzw. Kante).
        y: Mitte der Beschriftung senkrecht.
        side: 0 mittig, 1 rechts daneben, -1 links daneben.
    """
    if not side:
        canvas.label(cell, x, y, _LABEL_WIDTH + 14, LINE_HEIGHT)
        return
    center = x + side * (6 + _LABEL_WIDTH / 2)
    canvas.label(cell, center, y, _LABEL_WIDTH, LINE_HEIGHT, align="left" if side > 0 else "right")


def _project(point, left: float, bottom: float) -> tuple[float, float]:
    """Kavalierprojektion eines 3D-Punkts auf die Zeichenfläche.

    x nach rechts, y nach oben, z (Tiefe) unter 45° nach rechts oben mit Faktor `DEPTH`.
    Die SVG-y-Achse zeigt nach unten, deshalb wird y von `bottom` abgezogen.

    Args:
        point: `(x, y, z)` in Zeichen-Einheiten.
        left: x-Lage des Ursprungs.
        bottom: y-Lage des Ursprungs.

    Example:
        >>> tuple(round(v, 3) for v in _project((1.0, 2.0, 0.0), 10.0, 50.0))
        (11.0, 48.0)
    """
    x, y, z = point
    return left + x + z * _COS, bottom - y - z * _COS


def _hidden_edges(vertices, faces) -> set[frozenset]:
    """Kanten, die im Schrägbild verdeckt sind.

    Jede Fläche bekommt eine Normale, die vom Körpermittelpunkt weg zeigt; zeigt sie gegen
    die Blickrichtung `_VIEW`, ist die Fläche sichtbar. Eine Kante ist verdeckt, wenn keine
    ihrer beiden Flächen sichtbar ist. Das gilt für jeden konvexen Körper, deshalb teilen
    Quader und Prisma diese Rechnung.

    Args:
        vertices: 3D-Ecken.
        faces: Flächen als Eckenindizes entlang des Rands.

    Returns:
        Verdeckte Kanten als `frozenset` zweier Eckenindizes.
    """
    center = [sum(axis) / len(vertices) for axis in zip(*vertices)]
    facing: dict[frozenset, list[bool]] = {}
    for face in faces:
        a, b, c = (vertices[index] for index in face[:3])
        normal = _cross([b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)])
        middle = [sum(vertices[index][i] for index in face) / len(face) for i in range(3)]
        if sum(normal[i] * (middle[i] - center[i]) for i in range(3)) < 0:
            normal = [-value for value in normal]
        front = sum(normal[i] * _VIEW[i] for i in range(3)) < 0
        for first, second in zip(face, face[1:] + face[:1]):
            facing.setdefault(frozenset((first, second)), []).append(front)
    return {edge for edge, fronts in facing.items() if not any(fronts)}


def _cross(u, v) -> list[float]:
    """Kreuzprodukt zweier 3D-Vektoren (Normale einer Fläche).

    Example:
        >>> _cross([1, 0, 0], [0, 1, 0])
        [0, 0, 1]
    """
    return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]


def _oblique(vertices, faces, labels) -> Drawing:
    """Schrägbild eines konvexen Körpers mit gestrichelten verdeckten Kanten.

    Args:
        vertices: 3D-Ecken.
        faces: Flächen als Eckenindizes (Reihenfolge entlang des Rands).
        labels: `(zelle, 3D-Punkt, seite, versatz_y)` je Maß; `seite` wie bei `_label`.
    """
    projected = [_project(point, 0.0, 0.0) for point in vertices]
    min_x, max_x = min(p[0] for p in projected), max(p[0] for p in projected)
    min_y, max_y = min(p[1] for p in projected), max(p[1] for p in projected)
    hidden = _hidden_edges(vertices, faces)
    edges = {frozenset((a, b)) for face in faces for a, b in zip(face, face[1:] + face[:1])}

    def draw(canvas: Canvas, left: float, top: float) -> None:
        """Zeichnet Kanten (verdeckte gestrichelt) und Maße, verschoben an `(left, top)`.

        Args:
            canvas: Zeichenfläche.
            left: linke Kante der Zeichnung.
            top: obere Kante der Zeichnung.
        """
        shift_x, shift_y = left - min_x, top - min_y
        for edge in edges:
            a, b = (projected[index] for index in edge)
            canvas.line(a[0] + shift_x, a[1] + shift_y, b[0] + shift_x, b[1] + shift_y, dashed=edge in hidden)
        for cell, point, side, dy in labels:
            x, y = _project(point, 0.0, 0.0)
            _label(canvas, cell, x + shift_x, y + shift_y + dy, side)

    return Drawing(max_x - min_x, max_y - min_y, draw)


def cuboid_oblique(length: float, width: float, height: float, cells) -> Drawing:
    """Schrägbild eines Quaders.

    Länge nach rechts, Breite in die Tiefe, Höhe nach oben. Maße: Länge unter der
    Vorderkante, Breite rechts an der unteren Tiefenkante, Höhe links an der Vorderseite.

    Args:
        length: Länge in Zeichen-Einheiten.
        width: Breite (Tiefe).
        height: Höhe.
        cells: Beschriftungen in der Reihenfolge Länge, Breite, Höhe.
    """
    l, b, h = length, width, height
    vertices = [(0, 0, 0), (l, 0, 0), (l, h, 0), (0, h, 0), (0, 0, b), (l, 0, b), (l, h, b), (0, h, b)]
    faces = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [3, 2, 6, 7], [0, 3, 7, 4], [1, 2, 6, 5]]
    labels = [(cells[0], (l / 2, 0, 0), 0, LINE_HEIGHT * 0.7), (cells[1], (l, 0, b / 2), 1, 4), (cells[2], (0, h / 2, 0), -1, 0)]
    return _oblique(vertices, faces, labels)


def triangle_apex(a: float, b: float, c: float) -> tuple[float, float]:
    """Spitze eines Dreiecks über der Grundseite `b` von (0, 0) nach (b, 0).

    `a` ist die linke, `c` die rechte Seite. Ein unmögliches Dreieck fängt der Parser
    vorher ab (`SO003`); `max(…, 0)` schützt nur vor Rundungsfehlern im Grenzfall.

    Args:
        a: linke Seite.
        b: Grundseite.
        c: rechte Seite.

    Example:
        >>> triangle_apex(3, 4, 5)
        (0.0, 3.0)
    """
    x = (a * a - c * c + b * b) / (2 * b)
    return x, math.sqrt(max(a * a - x * x, 0.0))


def prism_oblique(a: float, b: float, c: float, depth: float, cells) -> Drawing:
    """Schrägbild eines Dreiecksprismas: Dreieck vorn, Körperhöhe in die Tiefe.

    Maße: Grundseite unter dem Dreieck, Körperhöhe rechts an der unteren Tiefenkante.
    Die anderen Seiten stehen nur im Netz, damit das Schrägbild lesbar bleibt.

    Args:
        a: linke Dreiecksseite.
        b: Grundseite.
        c: rechte Dreiecksseite.
        depth: Körperhöhe.
        cells: Beschriftungen für a, b, c, h.
    """
    apex_x, apex_y = triangle_apex(a, b, c)
    front = [(0, 0, 0), (b, 0, 0), (apex_x, apex_y, 0)]
    vertices = front + [(x, y, depth) for x, y, _z in front]
    faces = [[0, 1, 2], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]]
    labels = [(cells[1], (b / 2, 0, 0), 0, LINE_HEIGHT * 0.7), (cells[3], (b, 0, depth / 2), 1, 4)]
    return _oblique(vertices, faces, labels)


def cylinder_oblique(radius: float, height: float, cells) -> Drawing:
    """Schrägbild eines aufrechten Zylinders.

    Grund- und Deckfläche sind Ellipsen (flacher als die Tiefenverkürzung, damit der Körper
    nicht gekippt wirkt); die hintere Hälfte der Grundfläche ist verdeckt und gestrichelt.

    Args:
        radius: Radius.
        height: Höhe.
        cells: Beschriftungen für r und h.
    """
    ry = radius * DEPTH * 0.7

    def draw(canvas: Canvas, left: float, top: float) -> None:
        """Zeichnet Ellipsen, Mantellinien, Radius und Maße an `(left, top)`.

        Args:
            canvas: Zeichenfläche.
            left: linke Kante der Zeichnung.
            top: obere Kante der Zeichnung.
        """
        cx, top_y, bottom_y = left + radius, top + ry, top + ry + height
        canvas.ellipse(cx, top_y, radius, ry, "diagram-line")
        canvas.path(f"M {cx - radius:.1f} {bottom_y:.1f} A {radius:.1f} {ry:.1f} 0 0 0 {cx + radius:.1f} {bottom_y:.1f}")
        canvas.path(f"M {cx - radius:.1f} {bottom_y:.1f} A {radius:.1f} {ry:.1f} 0 0 1 {cx + radius:.1f} {bottom_y:.1f}", dashed=True)
        canvas.line(cx - radius, top_y, cx - radius, bottom_y)
        canvas.line(cx + radius, top_y, cx + radius, bottom_y)
        canvas.line(cx, top_y, cx + radius, top_y, dashed=True)
        _label(canvas, cells[0], cx + radius / 2, top_y - LINE_HEIGHT * 0.6)
        _label(canvas, cells[1], cx + radius, (top_y + bottom_y) / 2, 1)

    return Drawing(2 * radius, height + 2 * ry, draw)


def _rect(canvas: Canvas, x: float, y: float, width: float, height: float) -> None:
    """Rechteck mit linker oberer Ecke `(x, y)`.

    `Canvas.rect` nimmt den Mittelpunkt; Netze rechnen aber von Ecken aus.

    Args:
        canvas: Zeichenfläche.
        x: linke Kante.
        y: obere Kante.
        width: Breite.
        height: Höhe.
    """
    canvas.rect(x + width / 2, y + height / 2, width, height, css="diagram-shape")


def cuboid_net(length: float, width: float, height: float, cells) -> Drawing:
    """Netz eines Quaders.

    Ein senkrechter Streifen aus Rückseite, Deckfläche, Vorderseite und Grundfläche, die
    beiden Seitenflächen links und rechts an der Vorderseite (die übliche Kreuzform).

    Args:
        length: Länge.
        width: Breite.
        height: Höhe.
        cells: Beschriftungen für Länge, Breite, Höhe.
    """
    l, b, h = length, width, height

    def draw(canvas: Canvas, left: float, top: float) -> None:
        """Zeichnet die sechs Flächen und die drei Maße an `(left, top)`.

        Args:
            canvas: Zeichenfläche.
            left: linke Kante der Zeichnung.
            top: obere Kante der Zeichnung.
        """
        x = left + b
        for y, face_height in ((top, h), (top + h, b), (top + h + b, h), (top + 2 * h + b, b)):
            _rect(canvas, x, y, l, face_height)
        _rect(canvas, left, top + h + b, b, h)
        _rect(canvas, x + l, top + h + b, b, h)
        _label(canvas, cells[0], x + l / 2, top + 2 * h + 2 * b + LINE_HEIGHT * 0.7)
        _label(canvas, cells[1], left + b / 2, top + h + b - LINE_HEIGHT * 0.6)
        _label(canvas, cells[2], x + l + b, top + 1.5 * h + b, 1)

    return Drawing(l + 2 * b, 2 * h + 2 * b, draw)


def prism_net(a: float, b: float, c: float, depth: float, cells) -> Drawing:
    """Netz eines Dreiecksprismas.

    Die drei Mantelrechtecke (Breiten a, b, c) nebeneinander, die beiden Dreiecke oben und
    unten an der mittleren Seite b.

    Args:
        a: linke Dreiecksseite.
        b: Grundseite.
        c: rechte Dreiecksseite.
        depth: Körperhöhe (Höhe der Rechtecke).
        cells: Beschriftungen für a, b, c, h.
    """
    apex_x, apex_y = triangle_apex(a, b, c)

    def draw(canvas: Canvas, left: float, top: float) -> None:
        """Zeichnet Rechtecke, Dreiecke und Maße an `(left, top)`.

        Args:
            canvas: Zeichenfläche.
            left: linke Kante der Zeichnung.
            top: obere Kante der Zeichnung.
        """
        y = top + apex_y
        for x, side in ((left, a), (left + a, b), (left + a + b, c)):
            _rect(canvas, x, y, side, depth)
        base = left + a
        canvas.polygon([(base, y), (base + b, y), (base + apex_x, y - apex_y)])
        canvas.polygon([(base, y + depth), (base + b, y + depth), (base + apex_x, y + depth + apex_y)])
        for cell, x, side in ((cells[0], left, a), (cells[1], left + a, b), (cells[2], left + a + b, c)):
            _label(canvas, cell, x + side / 2, y + depth / 2)
        _label(canvas, cells[3], left + a + b + c, y + depth / 2, 1)

    return Drawing(a + b + c, depth + 2 * apex_y, draw)


def cylinder_net(radius: float, height: float, cells) -> Drawing:
    """Netz eines Zylinders: Mantel (Umfang mal Höhe), Kreise oben und unten in der Mitte.

    Args:
        radius: Radius.
        height: Höhe.
        cells: Beschriftungen für r und h.
    """
    mantle = 2 * math.pi * radius
    width = max(mantle, 2 * radius)

    def draw(canvas: Canvas, left: float, top: float) -> None:
        """Zeichnet Kreise, Mantel, Radius und Maße an `(left, top)`.

        Die Radiusbeschriftung steht rechts neben dem oberen Kreis auf Höhe des Radius, damit
        sie den Kreisrand nicht schneidet.

        Args:
            canvas: Zeichenfläche.
            left: linke Kante der Zeichnung.
            top: obere Kante der Zeichnung.
        """
        cx = left + width / 2
        canvas.ellipse(cx, top + radius, radius, radius, "diagram-shape")
        _rect(canvas, cx - mantle / 2, top + 2 * radius, mantle, height)
        canvas.ellipse(cx, top + 3 * radius + height, radius, radius, "diagram-shape")
        canvas.line(cx, top + radius, cx + radius, top + radius, dashed=True)
        _label(canvas, cells[0], cx + radius, top + radius, 1)
        _label(canvas, cells[1], cx + mantle / 2, top + 2 * radius + height / 2, 1)

    return Drawing(width, height + 4 * radius, draw)

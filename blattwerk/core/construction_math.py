"""Reine Geometrie für Konstruktionen: Punkte als ``(x, y)``-Tupel, Winkel in Grad.

Keine Blattwerk-Begriffe, keine Fehlertexte: Entartete Fälle (parallele Geraden, gleiche
Punkte, Punkte auf einer Linie) ergeben ``None`` bzw. eine leere Liste, und erst die
Auswertung (`construction_eval`) formuliert daraus Meldungen. So bleibt jede Funktion
einzeln prüfbar und wiederverwendbar.

Konventionen (wie im ganzen Geometry-Block): ``(0, 0)`` links unten, y nach oben,
Winkel gegen den Uhrzeigersinn ab der positiven x-Richtung. Mehrere Lösungen ordnet
`ordered` einheitlich: von links nach rechts, bei gleichem x von unten nach oben.

GRENZE: Gerechnet wird mit Gleitkommazahlen und der Toleranz `EPS`; Konstruktionen mit
Längen unter etwa 1e-6 Einheiten gelten als entartet.
"""

from __future__ import annotations

import math

Point = tuple[float, float]

EPS = 1e-9
"""Toleranz für „gleich“, „parallel“, „berührt“ und „liegt auf“ (in Einheiten bzw. relativ)."""


def sub(p: Point, q: Point) -> Point:
    """Vektor von `q` nach `p`.

    Example:
        >>> sub((3, 4), (1, 1))
        (2, 3)
    """
    return p[0] - q[0], p[1] - q[1]


def add(p: Point, v: Point) -> Point:
    """Punkt `p` verschoben um den Vektor `v`.

    Example:
        >>> add((1, 1), (2, 3))
        (3, 4)
    """
    return p[0] + v[0], p[1] + v[1]


def mul(v: Point, factor: float) -> Point:
    """Vektor `v` mit `factor` vervielfacht."""
    return v[0] * factor, v[1] * factor


def cross(v: Point, w: Point) -> float:
    """z-Komponente des Kreuzprodukts; positiv, wenn `w` links von `v` liegt."""
    return v[0] * w[1] - v[1] * w[0]


def dot(v: Point, w: Point) -> float:
    """Skalarprodukt zweier Vektoren."""
    return v[0] * w[0] + v[1] * w[1]


def dist(p: Point, q: Point) -> float:
    """Abstand zweier Punkte.

    Example:
        >>> dist((0, 0), (3, 4))
        5.0
    """
    return math.hypot(p[0] - q[0], p[1] - q[1])


def same(p: Point, q: Point) -> bool:
    """Ob zwei Punkte im Rahmen von `EPS` gleich sind."""
    return dist(p, q) < EPS


def direction(degrees: float) -> Point:
    """Einheitsvektor in Richtung `degrees`.

    Example:
        >>> tuple(round(c, 9) for c in direction(90))
        (0.0, 1.0)
    """
    radians = math.radians(degrees)
    return math.cos(radians), math.sin(radians)


def heading(v: Point) -> float:
    """Richtung eines Vektors in Grad, 0 bis unter 360.

    Example:
        >>> heading((0, -2))
        270.0
    """
    return math.degrees(math.atan2(v[1], v[0])) % 360.0


def polar(p: Point, length: float, degrees: float) -> Point:
    """Punkt im Abstand `length` von `p` in Richtung `degrees`."""
    return add(p, mul(direction(degrees), length))


def rotate(p: Point, center: Point, degrees: float) -> Point:
    """Dreht `p` um `center` gegen den Uhrzeigersinn.

    Example:
        >>> tuple(round(c, 9) for c in rotate((2, 0), (0, 0), 90))
        (0.0, 2.0)
    """
    (dx, dy), (cos, sin) = sub(p, center), direction(degrees)
    return center[0] + dx * cos - dy * sin, center[1] + dx * sin + dy * cos


def dilate(p: Point, center: Point, factor: float) -> Point:
    """Zentrische Streckung von `p` an `center` mit dem Faktor `factor`."""
    return add(center, mul(sub(p, center), factor))


def midpoint(p: Point, q: Point) -> Point:
    """Mitte der Strecke von `p` nach `q`."""
    return (p[0] + q[0]) / 2, (p[1] + q[1]) / 2


def foot(p: Point, a: Point, b: Point) -> Point | None:
    """Lotfußpunkt von `p` auf die Gerade durch `a` und `b`; ``None`` bei ``a == b``.

    Example:
        >>> foot((2, 5), (0, 0), (4, 0))
        (2.0, 0.0)
    """
    v = sub(b, a)
    length2 = dot(v, v)
    if length2 < EPS * EPS:
        return None
    return add(a, mul(v, dot(sub(p, a), v) / length2))


def reflect_in_line(p: Point, a: Point, b: Point) -> Point | None:
    """Spiegelt `p` an der Geraden durch `a` und `b`; ``None`` bei ``a == b``."""
    base = foot(p, a, b)
    return None if base is None else dilate(p, base, -1.0)


def line_parameter(p: Point, a: Point, b: Point) -> float:
    """Lage von `p` auf der Geraden ``a + t·(b − a)`` als `t` (0 bei `a`, 1 bei `b`)."""
    v = sub(b, a)
    return dot(sub(p, a), v) / dot(v, v)


def intersect_lines(a1: Point, b1: Point, a2: Point, b2: Point) -> tuple[Point, float, float] | None:
    """Schnitt der Geraden ``a1 + t·(b1 − a1)`` und ``a2 + u·(b2 − a2)``.

    Returns:
        ``(punkt, t, u)``; ``None`` bei parallelen oder entarteten Geraden.

    Example:
        >>> intersect_lines((0, 0), (2, 2), (0, 2), (2, 0))
        ((1.0, 1.0), 0.5, 0.5)
    """
    v, w = sub(b1, a1), sub(b2, a2)
    denominator = cross(v, w)
    if abs(denominator) < EPS * max(1.0, math.hypot(*v) * math.hypot(*w)):
        return None
    t = cross(sub(a2, a1), w) / denominator
    u = cross(sub(a2, a1), v) / denominator
    return add(a1, mul(v, t)), t, u


def intersect_line_circle(a: Point, b: Point, center: Point, radius: float) -> list[tuple[Point, float]]:
    """Schnittpunkte der Geraden durch `a`, `b` mit einem Kreis, je mit Parameter `t`.

    Berührt die Gerade den Kreis (Abstand gleich Radius im Rahmen von `EPS`), gibt es
    genau einen Punkt, den Lotfußpunkt.

    Example:
        >>> [p for p, _t in intersect_line_circle((-5, 0), (5, 0), (0, 0), 2)]
        [(-2.0, 0.0), (2.0, 0.0)]
    """
    base = foot(center, a, b)
    if base is None:
        return []
    gap = dist(center, base)
    if gap > radius + EPS * max(1.0, radius):
        return []
    # Die Toleranz gilt für das Quadrat: Die Wurzel vergrößert Rundungsreste beim Berühren
    # (aus 1e-15 würden 3e-8), und aus einem Berührpunkt würden sonst zwei.
    square = radius * radius - gap * gap
    half = math.sqrt(max(square, 0.0))
    v = sub(b, a)
    unit = mul(v, 1.0 / math.hypot(*v))
    if square < EPS * max(1.0, radius * radius):
        points = [base]
    else:
        points = [add(base, mul(unit, -half)), add(base, mul(unit, half))]
    return [(point, line_parameter(point, a, b)) for point in points]


def intersect_circles(c1: Point, r1: float, c2: Point, r2: float) -> list[Point]:
    """Schnittpunkte zweier Kreise (0, 1 oder 2); gleiche Kreise ergeben keine Punkte.

    Example:
        >>> [tuple(round(c, 6) for c in p) for p in ordered(intersect_circles((0, 0), 5, (8, 0), 5))]
        [(4.0, -3.0), (4.0, 3.0)]
    """
    gap = dist(c1, c2)
    tolerance = EPS * max(1.0, r1, r2)
    if gap < tolerance or gap > r1 + r2 + tolerance or gap < abs(r1 - r2) - tolerance:
        return []
    along = (r1 * r1 - r2 * r2 + gap * gap) / (2 * gap)
    square = r1 * r1 - along * along
    half = math.sqrt(max(square, 0.0))
    unit = mul(sub(c2, c1), 1.0 / gap)
    base = add(c1, mul(unit, along))
    if square < EPS * max(1.0, r1 * r1):
        return [base]
    normal = (-unit[1], unit[0])
    return [add(base, mul(normal, half)), add(base, mul(normal, -half))]


def tangent_points(p: Point, center: Point, radius: float) -> list[Point]:
    """Berührpunkte der Tangenten von `p` an einen Kreis.

    Liegt `p` auf dem Kreis, ist `p` selbst der Berührpunkt; liegt er innen, gibt es keinen.
    Die Berührpunkte liegen auf dem Thaleskreis über der Strecke von `p` zum Mittelpunkt.
    """
    gap = dist(p, center)
    if abs(gap - radius) < EPS * max(1.0, radius):
        return [p]
    if gap < radius:
        return []
    return intersect_circles(center, radius, midpoint(p, center), gap / 2)


def circumcenter(a: Point, b: Point, c: Point) -> Point | None:
    """Umkreismittelpunkt; ``None``, wenn die Punkte auf einer Linie liegen.

    Example:
        >>> circumcenter((0, 0), (4, 0), (0, 3))
        (2.0, 1.5)
    """
    d = 2 * cross(sub(b, a), sub(c, a))
    if abs(d) < EPS:
        return None
    ab, ac = sub(b, a), sub(c, a)
    ux = (ac[1] * dot(ab, ab) - ab[1] * dot(ac, ac)) / d
    uy = (ab[0] * dot(ac, ac) - ac[0] * dot(ab, ab)) / d
    return a[0] + ux, a[1] + uy


def incircle(a: Point, b: Point, c: Point) -> tuple[Point, float] | None:
    """Inkreismittelpunkt und Inkreisradius; ``None`` bei Punkten auf einer Linie.

    Der Mittelpunkt ist das mit den Gegenseitenlängen gewichtete Mittel der Ecken.

    Example:
        >>> incircle((0, 0), (4, 0), (0, 3))
        ((1.0, 1.0), 1.0)
    """
    la, lb, lc = dist(b, c), dist(a, c), dist(a, b)
    perimeter = la + lb + lc
    area = abs(cross(sub(b, a), sub(c, a))) / 2
    if area < EPS:
        return None
    center = ((la * a[0] + lb * b[0] + lc * c[0]) / perimeter, (la * a[1] + lb * b[1] + lc * c[1]) / perimeter)
    return center, 2 * area / perimeter


def centroid(points: list[Point]) -> Point:
    """Mittel der Ecken (beim Dreieck der Schwerpunkt)."""
    return sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)


def orthocenter(a: Point, b: Point, c: Point) -> Point | None:
    """Höhenschnittpunkt über die Eulergerade ``H = A + B + C − 2·U``; ``None`` bei Linie."""
    center = circumcenter(a, b, c)
    if center is None:
        return None
    return a[0] + b[0] + c[0] - 2 * center[0], a[1] + b[1] + c[1] - 2 * center[1]


def angle_at(a: Point, vertex: Point, b: Point) -> float:
    """Winkel am Scheitel von Schenkel `vertex→a` gegen den Uhrzeigersinn bis `vertex→b`, 0 bis unter 360.

    Example:
        >>> angle_at((1, 0), (0, 0), (0, 1)), angle_at((0, 1), (0, 0), (1, 0))
        (90.0, 270.0)
    """
    return (heading(sub(b, vertex)) - heading(sub(a, vertex))) % 360.0


def polygon_area(points: list[Point]) -> float:
    """Flächeninhalt eines einfachen Vielecks (Gaußsche Trapezformel, ohne Vorzeichen).

    Example:
        >>> polygon_area([(0, 0), (4, 0), (4, 3)])
        6.0
    """
    total = sum(cross(points[i], points[(i + 1) % len(points)]) for i in range(len(points)))
    return abs(total) / 2


def perimeter(points: list[Point]) -> float:
    """Umfang eines geschlossenen Vielecks."""
    return sum(dist(points[i], points[(i + 1) % len(points)]) for i in range(len(points)))


def regular_polygon(a: Point, b: Point, sides: int) -> list[Point]:
    """Ecken eines regelmäßigen Vielecks über der Seite AB, links von A→B (gegen den Uhrzeigersinn).

    Example:
        >>> [tuple(round(c, 9) + 0.0 for c in p) for p in regular_polygon((0.0, 0.0), (1.0, 0.0), 4)]
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    """
    corners = [a, b]
    turn = 360.0 / sides
    while len(corners) < sides:
        corners.append(rotate(corners[-2], corners[-1], -(180.0 - turn)))
    return corners


def ordered(points: list[Point]) -> list[Point]:
    """Einheitliche Reihenfolge mehrerer Lösungen: von links nach rechts, bei gleichem x von unten.

    Gleiche x-Werte im Rahmen von `EPS` zählen als gleich, damit Rundungsreste die
    Reihenfolge senkrecht übereinanderliegender Punkte nicht umdrehen.
    """
    return sorted(points, key=lambda p: (round(p[0] / (EPS * 1e3)), p[1]))

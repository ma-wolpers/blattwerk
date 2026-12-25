"""`Schneide`: Schnittpunkte zweier Konstruktionsobjekte, mit den Grenzen von Strecke, Strahl und Bogen.

Unterstützt Linie–Linie, Linie–Kreis, Kreis–Kreis (je auch Bögen) sowie Vielecke über ihre
Seiten. Strecken und Vektoren schneiden nur zwischen ihren Endpunkten, Strahlen nur ab dem
Anfang, Bögen nur auf ihrem Bogenstück, wie man es beim Konstruieren erwartet. Die
Lösungen kommen in der einheitlichen Reihenfolge von `ordered` (links → rechts, unten → oben).
"""

from __future__ import annotations

from .construction_math import EPS, Point, heading, intersect_circles, intersect_line_circle, intersect_lines, ordered, same, sub
from .construction_objects import GCircle, GLine, GPolygon, ConstructionError, TYPE_NAMES, type_key


def _within(kind: str, t: float) -> bool:
    """Ob ein Linienparameter innerhalb der Grenzen einer Linienart liegt.

    Der Parameter `t` zählt entlang der Linie von ihrem ersten (0) zu ihrem zweiten Punkt
    (1). Strecken und Vektoren enden an beiden Punkten, Strahlen nur am Anfang, Geraden nie.
    Die Toleranz `EPS` hält Schnittpunkte genau auf einem Endpunkt.

    Args:
        kind: ``segment``, ``vector``, ``ray`` oder ``line``.
        t: Parameter des Schnittpunkts.

    Returns:
        ``True``, wenn der Punkt auf dem Linienstück liegt.
    """
    if kind in ("segment", "vector"):
        return -EPS <= t <= 1 + EPS
    if kind == "ray":
        return t >= -EPS
    return True


def on_arc(circle: GCircle, point: Point) -> bool:
    """Ob ein Punkt des Kreises auf dem Bogenstück liegt (Vollkreis: immer).

    Example:
        >>> on_arc(GCircle((0, 0), 1, 0, 90), (0, 1)), on_arc(GCircle((0, 0), 1, 0, 90), (-1, 0))
        (True, False)
    """
    if circle.is_full:
        return True
    span = (circle.end - circle.start) % 360.0 or 360.0
    offset = (heading(sub(point, circle.center)) - circle.start) % 360.0
    return offset <= span + 1e-7 or offset >= 360.0 - 1e-7


def _edges(polygon: GPolygon) -> list[GLine]:
    """Seiten eines Vielecks als Strecken, in Eckenreihenfolge und geschlossen.

    So schneidet `intersect` ein Vieleck wie mehrere Strecken.

    Args:
        polygon: Das Vieleck.

    Returns:
        Eine Strecke je Seite.
    """
    corners = polygon.corners
    return [GLine(corners[i], corners[(i + 1) % len(corners)], "segment") for i in range(len(corners))]


def _line_line(first: GLine, second: GLine) -> list[Point]:
    """Schnittpunkt zweier Linien innerhalb ihrer Grenzen.

    Args:
        first: Erste Linie.
        second: Zweite Linie.

    Returns:
        Den Schnittpunkt als einziges Element oder eine leere Liste, wenn er außerhalb einer
        Strecke oder eines Strahls liegt.

    Raises:
        ConstructionError: `GK006` bei parallelen Linien, mit eigener Begründung statt
            „kein Schnittpunkt“.
    """
    hit = intersect_lines(first.a, first.b, second.a, second.b)
    if hit is None:
        raise ConstructionError("GK006", "Die Linien sind parallel und schneiden sich nicht.")
    point, t, u = hit
    return [point] if _within(first.kind, t) and _within(second.kind, u) else []


def _line_round(line: GLine, circle: GCircle) -> list[Point]:
    """Schnittpunkte einer Linie mit einem Kreis oder Bogen.

    Berührende Linien (Tangenten) liefern genau einen Punkt; die Toleranz dafür steckt in
    `intersect_line_circle`. Bögen behalten nur Punkte auf ihrem Bogenstück (`on_arc`).

    Args:
        line: Die Linie.
        circle: Kreis, Bogen oder Sektor.

    Returns:
        Null bis zwei Punkte.
    """
    return [p for p, t in intersect_line_circle(line.a, line.b, circle.center, circle.radius) if _within(line.kind, t) and on_arc(circle, p)]


def _round_round(first: GCircle, second: GCircle) -> list[Point]:
    """Schnittpunkte zweier Kreise oder Bögen.

    Args:
        first: Erster Kreis.
        second: Zweiter Kreis.

    Returns:
        Null bis zwei Punkte, bei Bögen nur die auf beiden Bogenstücken.

    Raises:
        ConstructionError: `GK006`, wenn beide Kreise aufeinanderliegen (unendlich viele
            gemeinsame Punkte).
    """
    if same(first.center, second.center) and abs(first.radius - second.radius) < EPS:
        raise ConstructionError("GK006", "Die Kreise liegen aufeinander; Schnittpunkte gibt es nicht einzeln.")
    return [p for p in intersect_circles(first.center, first.radius, second.center, second.radius) if on_arc(first, p) and on_arc(second, p)]


def _pair(first, second) -> list[Point]:
    """Schnittpunkte zweier Objekte ohne Vieleck, unabhängig von der Reihenfolge der Typen.

    Args:
        first: Linie oder Kreis.
        second: Linie oder Kreis.

    Returns:
        Die Schnittpunkte in beliebiger Reihenfolge (`intersect` ordnet sie).

    Raises:
        ConstructionError: `GK003` für Typen, die sich nicht schneiden lassen (etwa Punkte),
            `GK006` aus den Einzelfällen.
    """
    if isinstance(first, GLine) and isinstance(second, GLine):
        return _line_line(first, second)
    if isinstance(first, GLine) and isinstance(second, GCircle):
        return _line_round(first, second)
    if isinstance(first, GCircle) and isinstance(second, GLine):
        return _line_round(second, first)
    if isinstance(first, GCircle) and isinstance(second, GCircle):
        return _round_round(first, second)
    raise ConstructionError("GK003", f"`Schneide` braucht Linien, Kreise oder Vielecke, nicht {TYPE_NAMES[type_key(first)]} und {TYPE_NAMES[type_key(second)]}.")


def intersect(first, second) -> list[Point]:
    """Alle Schnittpunkte zweier Objekte, ohne doppelte, in der Reihenfolge von `ordered`.

    Vielecke schneiden über ihre Seiten; eine parallele Seite ist dabei kein Fehler, sie
    trägt nur nichts bei.

    Raises:
        ConstructionError: `GK006` ohne Schnittpunkt (mit Begründung), `GK003` bei Typen,
            die sich nicht schneiden lassen (Punkt, Winkel, Zahl).
    """
    if isinstance(first, GPolygon) or isinstance(second, GPolygon):
        parts_first = _edges(first) if isinstance(first, GPolygon) else [first]
        parts_second = _edges(second) if isinstance(second, GPolygon) else [second]
        points: list[Point] = []
        for part in parts_first:
            for other in parts_second:
                try:
                    points += _pair(part, other)
                except ConstructionError as error:
                    if error.code != "GK006":
                        raise
    else:
        points = _pair(first, second)
    unique: list[Point] = []
    for point in points:
        if not any(same(point, known) for known in unique):
            unique.append(point)
    if not unique:
        raise ConstructionError("GK006", "Die Objekte schneiden sich nicht (Strecken, Strahlen und Bögen nur innerhalb ihrer Grenzen).")
    return ordered(unique)

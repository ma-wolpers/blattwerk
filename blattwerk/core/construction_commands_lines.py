"""Befehle der Gruppe „Linien“: Strecke, Gerade, Strahl, Vektor und abgeleitete Linien."""

from __future__ import annotations

from .construction_command_types import CommandSpec, Overload
from .construction_math import EPS, add, angle_at, direction, dist, foot, heading, midpoint, mul, ordered, same, sub, tangent_points
from .construction_objects import ConstructionError, GCircle, GLine, GPoint


def _two_points(kind: str):
    """Erzeugt die Ausführung für `Strecke`, `Gerade`, `Strahl` und `Vektor`.

    Alle vier entstehen aus zwei verschiedenen Punkten und unterscheiden sich nur in der Art;
    eine Fabrik statt vier gleicher Funktionen.

    Args:
        kind: ``segment``, ``line``, ``ray`` oder ``vector``.

    Returns:
        Die Funktion ``run(a, b) -> GLine``.
    """
    def run(a: GPoint, b: GPoint) -> GLine:
        """Linie der Art `kind` von A nach B.

        Args:
            a: Anfangspunkt.
            b: Zweiter Punkt (bei Strecke und Vektor das Ende).

        Returns:
            Die Linie.

        Raises:
            ConstructionError: `GK008`, wenn beide Punkte zusammenfallen.
        """
        if same(a.xy, b.xy):
            raise ConstructionError("GK008", "Die beiden Punkte fallen zusammen; dazwischen gibt es keine Linie.")
        return GLine(a.xy, b.xy, kind)
    return run


def _unit(line: GLine):
    """Richtungsvektor der Länge 1 einer Linie.

    Args:
        line: Die Linie.

    Returns:
        Den Einheitsvektor von ihrem ersten zu ihrem zweiten Punkt.

    Raises:
        ConstructionError: `GK008`, wenn die Linie zwei gleiche Punkte hat (Befehle erzeugen
            solche Linien nicht, die Prüfung schützt trotzdem vor einer Division durch 0).
    """
    length = dist(line.a, line.b)
    if length < EPS:
        raise ConstructionError("GK008", "Die Linie hat zwei gleiche Punkte.")
    return mul(sub(line.b, line.a), 1.0 / length)


def _perpendicular(point: GPoint, line: GLine) -> GLine:
    """Senkrechte zu einer Linie durch einen Punkt, als Gerade.

    Der zweite Punkt liegt eine Einheit links der Richtung der Linie; für das Zeichnen zählt
    nur die Gerade, nicht dieser Hilfspunkt.

    Args:
        point: Punkt, durch den die Senkrechte geht.
        line: Bezugslinie.

    Returns:
        Die Senkrechte.
    """
    ux, uy = _unit(line)
    return GLine(point.xy, add(point.xy, (-uy, ux)), "line")


def _parallel_through(point: GPoint, line: GLine) -> GLine:
    """Parallele zu einer Linie durch einen Punkt, als Gerade.

    Args:
        point: Punkt, durch den die Parallele geht.
        line: Bezugslinie.

    Returns:
        Die Parallele.
    """
    return GLine(point.xy, add(point.xy, _unit(line)), "line")


def _parallel_at(line: GLine, distance: float) -> GLine:
    """Parallele zu einer Linie in festem Abstand, als Gerade.

    Positive Abstände liegen links der Richtung der Linie (von ihrem ersten zum zweiten Punkt),
    negative rechts, passend zum Umlaufsinn gegen den Uhrzeigersinn.

    Args:
        line: Bezugslinie.
        distance: Abstand mit Vorzeichen.

    Returns:
        Die Parallele.
    """
    ux, uy = _unit(line)
    shift = (-uy * distance, ux * distance)
    return GLine(add(line.a, shift), add(line.b, shift), "line")


def _bisector(a: GPoint, b: GPoint) -> GLine:
    """Mittelsenkrechte der Strecke AB, als Gerade.

    Args:
        a: Erster Endpunkt.
        b: Zweiter Endpunkt.

    Returns:
        Die Senkrechte durch die Mitte von AB.

    Raises:
        ConstructionError: `GK008`, wenn A und B zusammenfallen.
    """
    if same(a.xy, b.xy):
        raise ConstructionError("GK008", "Die beiden Punkte fallen zusammen; es gibt keine Mittelsenkrechte.")
    middle = midpoint(a.xy, b.xy)
    return _perpendicular(GPoint(middle), GLine(a.xy, b.xy, "segment"))


def _angle_bisector(a: GPoint, vertex: GPoint, b: GPoint) -> GLine:
    """Winkelhalbierende des Winkels ASB, als Strahl ab dem Scheitel S.

    Gemessen wird wie bei `Winkel` gegen den Uhrzeigersinn von SA nach SB; über 180° halbiert
    der Strahl also den überstumpfen Winkel. So passen Winkelbogen und Halbierende immer
    zusammen.

    Args:
        a: Punkt auf dem ersten Schenkel.
        vertex: Scheitel S.
        b: Punkt auf dem zweiten Schenkel.

    Returns:
        Den Strahl.

    Raises:
        ConstructionError: `GK008`, wenn ein Schenkelpunkt auf dem Scheitel liegt.
    """
    if same(a.xy, vertex.xy) or same(b.xy, vertex.xy):
        raise ConstructionError("GK008", "Ein Schenkelpunkt fällt mit dem Scheitel zusammen.")
    middle = heading(sub(a.xy, vertex.xy)) + angle_at(a.xy, vertex.xy, b.xy) / 2
    return GLine(vertex.xy, add(vertex.xy, direction(middle)), "ray")


def _tangents(point: GPoint, circle: GCircle) -> list[GLine]:
    """Tangenten von einem Punkt an einen Kreis.

    Von außen gibt es zwei (geordnet nach ihren Berührpunkten), auf dem Kreis eine (senkrecht
    zum Radius), von innen keine.

    Args:
        point: Punkt P.
        circle: Der Kreis.

    Returns:
        Die Tangenten als Geraden.

    Raises:
        ConstructionError: `GK006`, wenn P im Kreis liegt.
    """
    touches = tangent_points(point.xy, circle.center, circle.radius)
    if not touches:
        raise ConstructionError("GK006", "Der Punkt liegt im Kreis; von dort gibt es keine Tangente.")
    if len(touches) == 1:
        return [_perpendicular(point, GLine(circle.center, point.xy, "segment"))]
    return [GLine(point.xy, touch, "line") for touch in ordered(touches)]


def _height(a: GPoint, b: GPoint, c: GPoint) -> GLine:
    """Höhe von A auf die Gerade BC, als Strecke bis zum Fußpunkt.

    Der Fußpunkt darf außerhalb der Seite BC liegen (stumpfwinkliges Dreieck); dann zeigt das
    Blatt die Höhe wie im Heft, die Verlängerung von BC zeichnet man bei Bedarf als Gerade.

    Args:
        a: Ecke, von der die Höhe ausgeht.
        b: Erste Ecke der Grundseite.
        c: Zweite Ecke der Grundseite.

    Returns:
        Die Höhe.

    Raises:
        ConstructionError: `GK008` bei entartetem Dreieck.
    """
    if same(b.xy, c.xy):
        raise ConstructionError("GK008", "B und C fallen zusammen.")
    base = foot(a.xy, b.xy, c.xy)
    if dist(a.xy, base) < EPS:
        raise ConstructionError("GK008", "A liegt auf der Geraden BC; das ist kein Dreieck.")
    return GLine(a.xy, base, "segment")


def _median(a: GPoint, b: GPoint, c: GPoint) -> GLine:
    """Seitenhalbierende von A zur Mitte von BC, als Strecke.

    Args:
        a: Ecke, von der sie ausgeht.
        b: Erste Ecke der Gegenseite.
        c: Zweite Ecke der Gegenseite.

    Returns:
        Die Seitenhalbierende.

    Raises:
        ConstructionError: `GK008`, wenn A in der Mitte von BC liegt.
    """
    middle = midpoint(b.xy, c.xy)
    if same(a.xy, middle):
        raise ConstructionError("GK008", "A liegt in der Mitte von BC; das ist kein Dreieck.")
    return GLine(a.xy, middle, "segment")


COMMANDS = (
    CommandSpec("Strecke", "Linien", (
        Overload("Strecke(A, B)", ("point", "point"), _two_points("segment"), "Strecke von A nach B.", "c = Strecke(A, B)"),
    )),
    CommandSpec("Gerade", "Linien", (
        Overload("Gerade(A, B)", ("point", "point"), _two_points("line"), "Gerade durch A und B (über die ganze Zeichenfläche).", "h = Gerade(A, C)"),
    )),
    CommandSpec("Strahl", "Linien", (
        Overload("Strahl(A, B)", ("point", "point"), _two_points("ray"), "Strahl ab A durch B.", "r = Strahl(A, C)"),
    )),
    CommandSpec("Vektor", "Linien", (
        Overload("Vektor(A, B)", ("point", "point"), _two_points("vector"), "Pfeil von A nach B (auch für `Verschiebe`).", "v = Vektor(A, M)"),
    )),
    CommandSpec("Senkrechte", "Linien", (
        Overload("Senkrechte(P, g)", ("point", "linear"), _perpendicular, "Gerade durch P, senkrecht zu g.", "l = Senkrechte(C, g)"),
    )),
    CommandSpec("Parallele", "Linien", (
        Overload("Parallele(P, g)", ("point", "linear"), _parallel_through, "Gerade durch P, parallel zu g.", "p = Parallele(C, g)"),
        Overload("Parallele(g, abstand)", ("linear", "number"), _parallel_at,
                 "Parallele zu g im Abstand `abstand`, links der Richtung von g (negativ: rechts).", "p = Parallele(g, 2)"),
    )),
    CommandSpec("Mittelsenkrechte", "Linien", (
        Overload("Mittelsenkrechte(A, B)", ("point", "point"), _bisector, "Mittelsenkrechte der Strecke AB.", "m = Mittelsenkrechte(A, B)"),
        Overload("Mittelsenkrechte(s)", ("segment",), lambda s: _bisector(GPoint(s.a), GPoint(s.b)), "Mittelsenkrechte der Strecke s.", "m = Mittelsenkrechte(s)"),
    )),
    CommandSpec("Winkelhalbierende", "Linien", (
        Overload("Winkelhalbierende(A, S, B)", ("point", "point", "point"), _angle_bisector,
                 "Winkelhalbierende des Winkels bei S von SA gegen den Uhrzeigersinn bis SB, als Strahl ab S.", "w = Winkelhalbierende(B, A, C)"),
    )),
    CommandSpec("Tangente", "Linien", (
        Overload("Tangente(P, k)", ("point", "circle"), _tangents,
                 "Tangenten von P an den Kreis k: zwei von außen (Reihenfolge nach ihren Berührpunkten), eine, wenn P auf k liegt.",
                 "t1, t2 = Tangente(P, k)"),
    ), multi=True),
    CommandSpec("Höhe", "Linien", (
        Overload("Höhe(A, B, C)", ("point", "point", "point"), _height, "Höhe von A auf die Gerade BC, als Strecke bis zum Fußpunkt.", "ha = Höhe(A, B, C)"),
    )),
    CommandSpec("Seitenhalbierende", "Linien", (
        Overload("Seitenhalbierende(A, B, C)", ("point", "point", "point"), _median, "Strecke von A zur Mitte von BC.", "sa = Seitenhalbierende(A, B, C)"),
    )),
)
"""Die Linienbefehle in Doku-Reihenfolge."""

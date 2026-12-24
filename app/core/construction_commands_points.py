"""Befehle der Gruppe „Punkte“: freie und abgeleitete Punkte, Schnitte, besondere Punkte im Dreieck."""

from __future__ import annotations

from .construction_command_types import CommandSpec, Overload
from .construction_intersect import intersect
from .construction_math import add, centroid, circumcenter, direction, foot, incircle, midpoint, mul, orthocenter, polar, same, sub
from .construction_objects import ConstructionError, GLine, GPoint
from .construction_triangle import third_point


def _distinct(*points: GPoint) -> None:
    """Bricht ab, wenn zwei der Punkte zusammenfallen.

    Besondere Punkte eines Dreiecks sind sonst nicht oder nur zufällig definiert; die Meldung
    nennt die Ursache statt eines Rechenfehlers.

    Args:
        points: Die Punkte.

    Raises:
        ConstructionError: `GK008` bei zwei gleichen Punkten.
    """
    for index, first in enumerate(points):
        if any(same(first.xy, other.xy) for other in points[index + 1:]):
            raise ConstructionError("GK008", "Zwei der Punkte fallen zusammen.")


def _triangle_point(function, a: GPoint, b: GPoint, c: GPoint) -> GPoint:
    """Besonderer Punkt eines Dreiecks über eine Funktion aus `construction_math`.

    Gemeinsamer Rahmen für Schwerpunkt, Umkreis-, Inkreis- und Höhenschnittpunkt: erst gleiche
    Punkte, dann Punkte auf einer Linie (die Funktion liefert dann ``None``) als `GK008`.

    Args:
        function: Rechnet aus drei Punkt-Tupeln einen Punkt oder ``None``.
        a: Erste Ecke.
        b: Zweite Ecke.
        c: Dritte Ecke.

    Returns:
        Den Punkt.

    Raises:
        ConstructionError: `GK008` bei entartetem Dreieck.
    """
    _distinct(a, b, c)
    result = function(a.xy, b.xy, c.xy)
    if result is None:
        raise ConstructionError("GK008", "Die drei Punkte liegen auf einer Linie; das ist kein Dreieck.")
    return GPoint(result)


def _on_segment(segment: GLine, share: float) -> GPoint:
    """Punkt bei einem Anteil der Strecke, von ihrem Anfang aus gezählt.

    `Punkt(s, 0.5)` ist die Mitte, `Punkt(s, 0)` der Anfang. Anteile außerhalb von 0 bis 1
    lägen nicht mehr auf der Strecke und sind daher ein Fehler.

    Args:
        segment: Die Strecke.
        share: Anteil von 0 bis 1.

    Returns:
        Den Punkt.

    Raises:
        ConstructionError: `GK008` bei einem Anteil außerhalb von 0 bis 1.
    """
    if not 0 <= share <= 1:
        raise ConstructionError("GK008", "Der Anteil auf einer Strecke liegt zwischen 0 und 1.")
    return GPoint(add(segment.a, mul(sub(segment.b, segment.a), share)))


def _foot(point: GPoint, line: GLine) -> GPoint:
    """Lotfußpunkt von P auf die Gerade durch die Linie.

    Auch bei Strecken und Strahlen zählt die ganze Gerade, wie beim Lotfällen im Heft; der
    Fußpunkt darf also außerhalb der Strecke liegen.

    Args:
        point: Der Punkt P.
        line: Die Linie.

    Returns:
        Den Fußpunkt.

    Raises:
        ConstructionError: `GK008`, wenn die Linie zwei gleiche Punkte hat.
    """
    result = foot(point.xy, line.a, line.b)
    if result is None:
        raise ConstructionError("GK008", "Die Linie hat zwei gleiche Punkte.")
    return GPoint(result)


def _triangle(a: GPoint, b: GPoint, /, **given) -> list[GPoint]:
    """Dritte Ecke(n) eines Dreiecks aus der Grundseite AB und zwei weiteren Angaben.

    Die Grundseite ist positional-only (``/``), damit die Angaben `a` und `b` (Seitenlängen)
    nicht mit den Parameternamen kollidieren. Die Fallunterscheidung (SSS, SWS, WSW, SWW, SsW)
    steckt in `construction_triangle.third_point`; im mehrdeutigen SsW-Fall gibt es zwei
    Lösungen.

    Args:
        a: Ecke A.
        b: Ecke B.
        **given: Genau zwei von `a`, `b`, `alpha`, `beta`, `gamma`.

    Returns:
        Die möglichen Ecken C, links von A→B.

    Raises:
        ConstructionError: `GK007` mit der Begründung, warum es kein Dreieck gibt.
    """
    points, problem = third_point(a.xy, b.xy, given)
    if not points:
        raise ConstructionError("GK007", problem)
    return [GPoint(point) for point in points]


def _incenter(a, b, c):
    """Mittelpunkt des Inkreises, ohne den Radius.

    Passt `incircle` (liefert Mittelpunkt und Radius) an die Form von `_triangle_point` an.

    Args:
        a: Erste Ecke als Tupel.
        b: Zweite Ecke als Tupel.
        c: Dritte Ecke als Tupel.

    Returns:
        Den Mittelpunkt oder ``None`` bei entartetem Dreieck.
    """
    result = incircle(a, b, c)
    return None if result is None else result[0]


COMMANDS = (
    CommandSpec("Punkt", "Punkte", (
        Overload("Punkt(P, länge, winkel)", ("point", "number", "number"), lambda p, length, angle: GPoint(polar(p.xy, length, angle)),
                 "Punkt im Abstand `länge` von P in Richtung `winkel` (0° nach rechts, gegen den Uhrzeigersinn).", "Q = Punkt(A, 4, 30°)"),
        Overload("Punkt(k, winkel)", ("round", "number"), lambda k, angle: GPoint(add(k.center, mul(direction(angle), k.radius))),
                 "Punkt auf dem Kreis k in Richtung `winkel` vom Mittelpunkt aus.", "Q = Punkt(k, 45°)"),
        Overload("Punkt(s, anteil)", ("segment", "number"), _on_segment,
                 "Punkt auf der Strecke s beim Anteil 0 (Anfang) bis 1 (Ende).", "Q = Punkt(s, 0.25)"),
    )),
    CommandSpec("Mittelpunkt", "Punkte", (
        Overload("Mittelpunkt(A, B)", ("point", "point"), lambda a, b: GPoint(midpoint(a.xy, b.xy)), "Mitte der Strecke AB.", "Mab = Mittelpunkt(A, B)"),
        Overload("Mittelpunkt(s)", ("segment",), lambda s: GPoint(midpoint(s.a, s.b)), "Mitte der Strecke s.", "Ms = Mittelpunkt(s)"),
        Overload("Mittelpunkt(k)", ("round",), lambda k: GPoint(k.center), "Mittelpunkt des Kreises oder Bogens k.", "Mk = Mittelpunkt(k)"),
    )),
    CommandSpec("Schneide", "Punkte", (
        Overload("Schneide(a, b)", ("object", "object"), lambda first, second: [GPoint(p) for p in intersect(first, second)],
                 "Schnittpunkte zweier Linien, Kreise oder Vielecke; Strecken, Strahlen und Bögen nur innerhalb ihrer Grenzen. "
                 "Mehrere Schnittpunkte: von links nach rechts (bei gleichem x von unten), wählen mit `Schneide(a, b, 2)` oder `S, T = Schneide(a, b)`.",
                 "S, T = Schneide(k, Gerade(A, M))"),
    ), multi=True),
    CommandSpec("Lotfußpunkt", "Punkte", (
        Overload("Lotfußpunkt(P, g)", ("point", "linear"), _foot, "Fußpunkt des Lots von P auf die Gerade durch g.", "F = Lotfußpunkt(C, g)"),
    )),
    CommandSpec("Schwerpunkt", "Punkte", (
        Overload("Schwerpunkt(A, B, C)", ("point", "point", "point"), lambda a, b, c: _triangle_point(lambda *p: centroid(list(p)), a, b, c),
                 "Schnittpunkt der Seitenhalbierenden des Dreiecks ABC.", "S = Schwerpunkt(A, B, C)"),
    )),
    CommandSpec("Umkreismittelpunkt", "Punkte", (
        Overload("Umkreismittelpunkt(A, B, C)", ("point", "point", "point"), lambda a, b, c: _triangle_point(circumcenter, a, b, c),
                 "Schnittpunkt der Mittelsenkrechten des Dreiecks ABC.", "U = Umkreismittelpunkt(A, B, C)"),
    )),
    CommandSpec("Inkreismittelpunkt", "Punkte", (
        Overload("Inkreismittelpunkt(A, B, C)", ("point", "point", "point"), lambda a, b, c: _triangle_point(_incenter, a, b, c),
                 "Schnittpunkt der Winkelhalbierenden des Dreiecks ABC.", "I = Inkreismittelpunkt(A, B, C)"),
    )),
    CommandSpec("Höhenschnittpunkt", "Punkte", (
        Overload("Höhenschnittpunkt(A, B, C)", ("point", "point", "point"), lambda a, b, c: _triangle_point(orthocenter, a, b, c),
                 "Schnittpunkt der Höhen des Dreiecks ABC.", "H = Höhenschnittpunkt(A, B, C)"),
    )),
    CommandSpec("Dreieckspunkt", "Punkte", (
        Overload("Dreieckspunkt(A, B, …)", ("point", "point"), _triangle,
                 "Dritte Ecke C des Dreiecks über der Grundseite c = AB aus genau zwei der Angaben `a`, `b`, `α`, `β`, `γ` "
                 "(auch `alpha`, `beta`, `gamma`); C liegt links von A→B. Hat SsW zwei Lösungen, wählt `n=2` die zweite.",
                 "Q = Dreieckspunkt(A, B, a=5, b=4)", keywords=("a", "b", "alpha", "beta", "gamma")),
    ), multi=True),
)
"""Die Punktbefehle in Doku-Reihenfolge."""


"""Befehle der Gruppen „Abbildungen“, „Maße“ (ohne `Winkel`) und „Zahlen“."""

from __future__ import annotations

import math

from .construction_command_types import CommandSpec, Overload
from .construction_math import EPS, add, dilate, dist, foot, polygon_area, reflect_in_line, rotate, same, sub
from .construction_objects import ConstructionError, GLine, GPoint, map_object, polygon_perimeter


def _reflect_line(value, axis: GLine):
    """Spiegelung eines Objekts an der Geraden durch die Achse.

    Spiegelungen kehren den Umlaufsinn um; `map_object` tauscht deshalb bei Bögen und Winkeln
    Anfang und Ende (``mirrored=True``), damit sie weiter gegen den Uhrzeigersinn laufen.

    Args:
        value: Abzubildendes Objekt.
        axis: Spiegelachse.

    Returns:
        Das Bild.

    Raises:
        ConstructionError: `GK008`, wenn die Achse zwei gleiche Punkte hat.
    """
    if same(axis.a, axis.b):
        raise ConstructionError("GK008", "Die Spiegelachse hat zwei gleiche Punkte.")
    return map_object(value, lambda p: reflect_in_line(p, axis.a, axis.b), mirrored=True)


def _reflect_point(value, center: GPoint):
    """Punktspiegelung an Z, also eine Drehung um 180°; der Umlaufsinn bleibt.

    Args:
        value: Abzubildendes Objekt.
        center: Zentrum Z.

    Returns:
        Das Bild.
    """
    return map_object(value, lambda p: rotate(p, center.xy, 180.0))


def _rotate(value, angle: float, center: GPoint):
    """Drehung um Z gegen den Uhrzeigersinn (negative Winkel drehen im Uhrzeigersinn).

    Args:
        value: Abzubildendes Objekt.
        angle: Drehwinkel in Grad.
        center: Drehzentrum Z.

    Returns:
        Das Bild.
    """
    return map_object(value, lambda p: rotate(p, center.xy, angle))


def _translate_vector(value, vector: GLine):
    """Verschiebung um einen Vektor.

    Args:
        value: Abzubildendes Objekt.
        vector: Der Vektor (zählt als Pfeil von seinem Anfang zu seinem Ende).

    Returns:
        Das Bild.
    """
    shift = sub(vector.b, vector.a)
    return map_object(value, lambda p: add(p, shift))


def _translate_points(value, start: GPoint, end: GPoint):
    """Verschiebung um den Pfeil von A nach B, ohne den Vektor erst zu benennen.

    Args:
        value: Abzubildendes Objekt.
        start: Anfang A des Pfeils.
        end: Ende B des Pfeils.

    Returns:
        Das Bild.
    """
    shift = sub(end.xy, start.xy)
    return map_object(value, lambda p: add(p, shift))


def _dilate(value, center: GPoint, factor: float):
    """Zentrische Streckung an Z mit Faktor k.

    Negative Faktoren strecken über Z hinaus (das Bild steht auf dem Kopf); Radien werden mit
    |k| multipliziert.

    Args:
        value: Abzubildendes Objekt.
        center: Streckzentrum Z.
        factor: Streckfaktor k.

    Returns:
        Das Bild.

    Raises:
        ConstructionError: `GK008` bei k = 0.
    """
    if abs(factor) < EPS:
        raise ConstructionError("GK008", "Der Streckfaktor darf nicht 0 sein.")
    return map_object(value, lambda p: dilate(p, center.xy, factor), radius_factor=abs(factor))


def _distance_to_line(point: GPoint, line: GLine) -> float:
    """Abstand eines Punkts zur Geraden durch die Linie (Länge des Lots).

    Args:
        point: Der Punkt.
        line: Die Linie.

    Returns:
        Den Abstand.

    Raises:
        ConstructionError: `GK008`, wenn die Linie zwei gleiche Punkte hat.
    """
    base = foot(point.xy, line.a, line.b)
    if base is None:
        raise ConstructionError("GK008", "Die Linie hat zwei gleiche Punkte.")
    return dist(point.xy, base)


def _root(value: float) -> float:
    """Quadratwurzel.

    Args:
        value: Zahl ab 0.

    Returns:
        Die Wurzel.

    Raises:
        ConstructionError: `GK008` bei einer negativen Zahl.
    """
    if value < 0:
        raise ConstructionError("GK008", "Aus einer negativen Zahl lässt sich keine Wurzel ziehen.")
    return math.sqrt(value)


def _tan(value: float) -> float:
    """Tangens eines Winkels in Grad.

    Args:
        value: Winkel in Grad.

    Returns:
        Den Tangens.

    Raises:
        ConstructionError: `GK008` bei 90° + k · 180°, wo der Tangens nicht definiert ist.
    """
    if abs(math.cos(math.radians(value))) < EPS:
        raise ConstructionError("GK008", "Der Tangens ist bei 90° nicht definiert.")
    return math.tan(math.radians(value))


COMMANDS = (
    CommandSpec("Spiegle", "Abbildungen", (
        Overload("Spiegle(objekt, g)", ("object", "linear"), _reflect_line, "Achsenspiegelung an der Geraden durch g.", "V2 = Spiegle(V, Gerade(C, P))"),
        Overload("Spiegle(objekt, Z)", ("object", "point"), _reflect_point, "Punktspiegelung am Punkt Z.", "A2 = Spiegle(A, M)"),
    )),
    CommandSpec("Drehe", "Abbildungen", (
        Overload("Drehe(objekt, winkel, Z)", ("object", "number", "point"), _rotate, "Drehung um Z gegen den Uhrzeigersinn.", "V2 = Drehe(V, 90°, A)"),
    )),
    CommandSpec("Verschiebe", "Abbildungen", (
        Overload("Verschiebe(objekt, v)", ("object", "vector"), _translate_vector, "Verschiebung um den Vektor v.", "k2 = Verschiebe(k, Vektor(A, B))"),
        Overload("Verschiebe(objekt, A, B)", ("object", "point", "point"), _translate_points, "Verschiebung um den Pfeil von A nach B.", "k2 = Verschiebe(k, A, C)"),
    )),
    CommandSpec("Streckung", "Abbildungen", (
        Overload("Streckung(objekt, Z, k)", ("object", "point", "number"), _dilate, "Zentrische Streckung an Z mit dem Faktor k (negativ: über Z hinaus).", "V2 = Streckung(V, A, 0.5)"),
    )),
    CommandSpec("Länge", "Maße", (
        Overload("Länge(A, B)", ("point", "point"), lambda a, b: dist(a.xy, b.xy), "Abstand der Punkte A und B (Zahl).", "d = Länge(A, B)"),
        Overload("Länge(s)", ("segment",), lambda s: dist(s.a, s.b), "Länge der Strecke s (Zahl).", "d = Länge(s)"),
    )),
    CommandSpec("Abstand", "Maße", (
        Overload("Abstand(P, Q)", ("point", "point"), lambda a, b: dist(a.xy, b.xy), "Abstand zweier Punkte (Zahl).", "d = Abstand(A, C)"),
        Overload("Abstand(P, g)", ("point", "linear"), _distance_to_line, "Abstand von P zur Geraden durch g (Zahl).", "d = Abstand(C, g)"),
    )),
    CommandSpec("Fläche", "Maße", (
        Overload("Fläche(V)", ("polygon",), lambda v: polygon_area(list(v.corners)), "Flächeninhalt des Vielecks V (Zahl).", "f = Fläche(V)"),
        Overload("Fläche(k)", ("circle",), lambda k: math.pi * k.radius ** 2, "Flächeninhalt des Kreises k (Zahl).", "f = Fläche(k)"),
    )),
    CommandSpec("Umfang", "Maße", (
        Overload("Umfang(V)", ("polygon",), polygon_perimeter, "Umfang des Vielecks V (Zahl).", "u1 = Umfang(V)"),
        Overload("Umfang(k)", ("circle",), lambda k: 2 * math.pi * k.radius, "Umfang des Kreises k (Zahl).", "u1 = Umfang(k)"),
    )),
    CommandSpec("x", "Zahlen", (Overload("x(P)", ("point",), lambda p: p.xy[0], "x-Koordinate von P.", "q = x(A)"),)),
    CommandSpec("y", "Zahlen", (Overload("y(P)", ("point",), lambda p: p.xy[1], "y-Koordinate von P.", "q = y(A)"),)),
    CommandSpec("wurzel", "Zahlen", (Overload("wurzel(z)", ("number",), _root, "Quadratwurzel.", "q = wurzel(2)"),)),
    CommandSpec("sin", "Zahlen", (Overload("sin(winkel)", ("number",), lambda v: math.sin(math.radians(v)), "Sinus (Winkel in Grad).", "q = sin(30°)"),)),
    CommandSpec("cos", "Zahlen", (Overload("cos(winkel)", ("number",), lambda v: math.cos(math.radians(v)), "Kosinus (Winkel in Grad).", "q = cos(60°)"),)),
    CommandSpec("tan", "Zahlen", (Overload("tan(winkel)", ("number",), _tan, "Tangens (Winkel in Grad).", "q = tan(45°)"),)),
)
"""Abbildungs-, Maß- und Zahlbefehle in Doku-Reihenfolge."""


"""Befehle der Gruppen „Kreise“ und „Flächen“ sowie `Winkel` (Maße)."""

from __future__ import annotations

from .construction_command_types import CommandSpec, Overload
from .construction_math import angle_at, circumcenter, dist, heading, incircle, midpoint, regular_polygon, same, sub
from .construction_objects import ConstructionError, GAngle, GCircle, GPoint, GPolygon


def _circle(center: GPoint, radius: float) -> GCircle:
    """Kreis um M mit Radius r.

    Args:
        center: Mittelpunkt.
        radius: Radius (auch eine Strecke, deren Länge zählt).

    Returns:
        Den Kreis.

    Raises:
        ConstructionError: `GK008` bei einem Radius von 0 oder kleiner.
    """
    if radius <= 0:
        raise ConstructionError("GK008", "Der Radius muss größer als 0 sein.")
    return GCircle(center.xy, radius)


def _through(center: GPoint, point: GPoint) -> GCircle:
    """Kreis um M durch den Punkt A (Radius = Abstand MA).

    Args:
        center: Mittelpunkt.
        point: Punkt auf dem Kreis.

    Returns:
        Den Kreis.

    Raises:
        ConstructionError: `GK008`, wenn A auf M liegt.
    """
    return _circle(center, dist(center.xy, point.xy))


def _circumcircle(a: GPoint, b: GPoint, c: GPoint) -> GCircle:
    """Kreis durch drei Punkte (Umkreis des Dreiecks).

    Args:
        a: Erster Punkt.
        b: Zweiter Punkt.
        c: Dritter Punkt.

    Returns:
        Den Kreis.

    Raises:
        ConstructionError: `GK008`, wenn die Punkte auf einer Linie liegen oder zwei
            zusammenfallen.
    """
    center = circumcenter(a.xy, b.xy, c.xy)
    if center is None or same(a.xy, b.xy) or same(b.xy, c.xy) or same(a.xy, c.xy):
        raise ConstructionError("GK008", "Die drei Punkte liegen auf einer Linie; durch sie geht kein Kreis.")
    return GCircle(center, dist(center, a.xy))


def _incircle(a: GPoint, b: GPoint, c: GPoint) -> GCircle:
    """Inkreis des Dreiecks ABC (berührt alle drei Seiten).

    Args:
        a: Erste Ecke.
        b: Zweite Ecke.
        c: Dritte Ecke.

    Returns:
        Den Kreis.

    Raises:
        ConstructionError: `GK008` bei entartetem Dreieck.
    """
    result = incircle(a.xy, b.xy, c.xy)
    if result is None:
        raise ConstructionError("GK008", "Die drei Punkte liegen auf einer Linie; das ist kein Dreieck.")
    return GCircle(*result)


def _thales(a: GPoint, b: GPoint) -> GCircle:
    """Thaleskreis über der Strecke AB (Mittelpunkt in der Mitte, Durchmesser AB).

    Args:
        a: Erster Endpunkt.
        b: Zweiter Endpunkt.

    Returns:
        Den Kreis.

    Raises:
        ConstructionError: `GK008`, wenn A und B zusammenfallen.
    """
    if same(a.xy, b.xy):
        raise ConstructionError("GK008", "Die beiden Punkte fallen zusammen.")
    return GCircle(midpoint(a.xy, b.xy), dist(a.xy, b.xy) / 2)


def _arc(sector: bool):
    """Erzeugt die Ausführung für `Kreisbogen` und `Kreissektor`.

    Beide haben dieselben Argumente und unterscheiden sich nur darin, ob die Radien zum
    Mittelpunkt mitgezeichnet werden.

    Args:
        sector: ``True`` für den Sektor.

    Returns:
        Die Funktion ``run(center, start, end) -> GCircle``.
    """
    def run(center: GPoint, start: GPoint, end: GPoint) -> GCircle:
        """Bogen um M mit Radius MA, gegen den Uhrzeigersinn von A bis zur Richtung von B.

        B muss nicht auf dem Kreis liegen; es bestimmt nur, wo der Bogen endet. So lässt sich ein
        Bogen direkt zwischen zwei Schenkeln zeichnen.

        Args:
            center: Mittelpunkt M.
            start: Anfangspunkt A (legt den Radius fest).
            end: Punkt in Richtung des Bogenendes.

        Returns:
            Den Bogen bzw. Sektor.

        Raises:
            ConstructionError: `GK008`, wenn A oder B auf M liegt.
        """
        if same(center.xy, start.xy) or same(center.xy, end.xy):
            raise ConstructionError("GK008", "Ein Randpunkt fällt mit dem Mittelpunkt zusammen.")
        return GCircle(center.xy, dist(center.xy, start.xy), heading(sub(start.xy, center.xy)), heading(sub(end.xy, center.xy)), sector)
    return run


def _polygon(*points: GPoint, names=()) -> GPolygon:
    """Vieleck aus mindestens drei Punkten, in der angegebenen Reihenfolge.

    Args:
        *points: Die Ecken.
        names: Namen der Argumente (oder ``None`` für unbenannte); daraus entstehen bei
            Abbildungen die Bildpunkte `A'` ….

    Returns:
        Das Vieleck.

    Raises:
        ConstructionError: `GK008`, wenn zwei aufeinanderfolgende Ecken zusammenfallen.
    """
    corners = tuple(point.xy for point in points)
    if any(same(corners[i], corners[(i + 1) % len(corners)]) for i in range(len(corners))):
        raise ConstructionError("GK008", "Zwei aufeinanderfolgende Ecken fallen zusammen.")
    labels = tuple(names) if len(names) == len(corners) else (None,) * len(corners)
    return GPolygon(corners, labels)


def _regular(a: GPoint, b: GPoint, sides: float, names=()) -> GPolygon:
    """Regelmäßiges n-Eck über der Seite AB, links von A→B.

    Die übrigen Ecken bleiben unbenannt; benennen lassen sie sich mit `Punkt(…)` oder
    `Schneide(…)` nicht, wohl aber als Bild einer Abbildung (`A'`, `B'`).

    Args:
        a: Erste Ecke.
        b: Zweite Ecke.
        sides: Anzahl der Ecken, 3 bis 24.
        names: Namen der Argumente.

    Returns:
        Das Vieleck.

    Raises:
        ConstructionError: `GK008` bei unpassender Eckenzahl oder gleichen Punkten.
    """
    if sides != int(sides) or not 3 <= sides <= 24:
        raise ConstructionError("GK008", "Ein regelmäßiges Vieleck hat 3 bis 24 Ecken.")
    if same(a.xy, b.xy):
        raise ConstructionError("GK008", "Die beiden Punkte fallen zusammen.")
    corners = tuple(regular_polygon(a.xy, b.xy, int(sides)))
    labels = (names[0], names[1]) + (None,) * (len(corners) - 2) if len(names) >= 2 else (None,) * len(corners)
    return GPolygon(corners, labels)


def _angle(a: GPoint, vertex: GPoint, b: GPoint) -> GAngle:
    """Winkel bei S, gegen den Uhrzeigersinn von SA bis SB.

    Die Richtung entscheidet: `Winkel(B, A, C)` ist im Dreieck ABC (gegen den Uhrzeigersinn
    beschriftet) der Innenwinkel α; mit vertauschten Schenkeln ergibt sich 360° − α.

    Args:
        a: Punkt auf dem ersten Schenkel.
        vertex: Scheitel S.
        b: Punkt auf dem zweiten Schenkel.

    Returns:
        Den Winkel (Gradmaß 0 bis 360).

    Raises:
        ConstructionError: `GK008`, wenn ein Schenkelpunkt auf dem Scheitel liegt.
    """
    if same(a.xy, vertex.xy) or same(b.xy, vertex.xy):
        raise ConstructionError("GK008", "Ein Schenkelpunkt fällt mit dem Scheitel zusammen.")
    return GAngle(vertex.xy, heading(sub(a.xy, vertex.xy)), angle_at(a.xy, vertex.xy, b.xy))


COMMANDS = (
    CommandSpec("Kreis", "Kreise", (
        Overload("Kreis(M, r)", ("point", "number"), _circle, "Kreis um M mit Radius r (auch eine Strecke als Radius).", "k1 = Kreis(A, 3)"),
        Overload("Kreis(M, A)", ("point", "point"), _through, "Kreis um M durch A.", "k1 = Kreis(M, A)"),
        Overload("Kreis(A, B, C)", ("point", "point", "point"), _circumcircle, "Kreis durch A, B und C.", "k1 = Kreis(A, B, C)"),
    )),
    CommandSpec("Umkreis", "Kreise", (
        Overload("Umkreis(A, B, C)", ("point", "point", "point"), _circumcircle, "Umkreis des Dreiecks ABC.", "u = Umkreis(A, B, C)"),
    )),
    CommandSpec("Inkreis", "Kreise", (
        Overload("Inkreis(A, B, C)", ("point", "point", "point"), _incircle, "Inkreis des Dreiecks ABC.", "i = Inkreis(A, B, C)"),
    )),
    CommandSpec("Thaleskreis", "Kreise", (
        Overload("Thaleskreis(A, B)", ("point", "point"), _thales, "Kreis mit der Strecke AB als Durchmesser.", "th = Thaleskreis(A, B)"),
    )),
    CommandSpec("Kreisbogen", "Kreise", (
        Overload("Kreisbogen(M, A, B)", ("point", "point", "point"), _arc(False),
                 "Bogen um M mit Radius MA, gegen den Uhrzeigersinn von A bis zur Richtung von B.", "b1 = Kreisbogen(A, B, C)"),
    )),
    CommandSpec("Kreissektor", "Kreise", (
        Overload("Kreissektor(M, A, B)", ("point", "point", "point"), _arc(True),
                 "Wie `Kreisbogen`, mit den Radien zum Mittelpunkt (Tortenstück).", "ks = Kreissektor(A, B, C)"),
    )),
    CommandSpec("Vieleck", "Flächen", (
        Overload("Vieleck(A, B, C, …)", ("points",), _polygon, "Vieleck mit den Ecken in dieser Reihenfolge (mindestens drei).", "D = Vieleck(A, B, P, C)", takes_names=True),
        Overload("Vieleck(A, B, n)", ("point", "point", "number"), _regular, "Regelmäßiges n-Eck über der Seite AB, links von A→B.", "Q6 = Vieleck(A, B, 6)", takes_names=True),
    )),
    CommandSpec("Winkel", "Maße", (
        Overload("Winkel(A, S, B)", ("point", "point", "point"), _angle,
                 "Winkel bei S von SA gegen den Uhrzeigersinn bis SB, mit Winkelbogen (90° als Quadrat mit Punkt).", "α = Winkel(B, A, C)"),
    )),
)
"""Kreis-, Flächen- und Winkelbefehle in Doku-Reihenfolge."""

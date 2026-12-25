"""Werte einer Konstruktion: Punkt, Linie, Kreis(bogen), Vieleck, Winkel und Zahl.

Alle Objekte sind unveränderlich und kennen nur ihre Geometrie in Objektkoordinaten (wie
die übrigen Geometry-Sektionen: ohne Achse Rastereinheiten, mit Achse mathematische
Koordinaten). Zeichnen, Beschriften und Sichtbarkeit kommen erst in der Auswertung
(`construction_eval`) und beim Rendern (`construction_render`) hinzu.

Zahlen sind gewöhnliche ``float``; in Zahlkontexten zählt eine Strecke (oder ein Vektor)
als ihre Länge und ein Winkel als sein Gradmaß (`as_number`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .construction_math import Point, add, direction, dist, heading, perimeter, polygon_area, sub


class ConstructionError(Exception):
    """Eine Anweisung lässt sich nicht ausführen; wird zur Meldung `code` an ihrer Zeile.

    Rechenfehler laufen nur als dieser Typ aus den Befehlen heraus, damit die Auswertung
    sie an einer Stelle in Meldungen übersetzt und nie ein ``ZeroDivisionError`` o. Ä. bis
    zum Renderer durchschlägt.
    """

    def __init__(self, code: str, message: str):
        """Merkt sich Code und Meldung.

        Args:
            code: Diagnosecode, etwa ``GK008``.
            message: Meldung für Lehrkräfte, ohne Zeilenangabe.
        """
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class GPoint:
    """Ein Punkt."""

    xy: Point


@dataclass(frozen=True)
class GLine:
    """Eine gerade Linie durch `a` und `b`.

    Attributes:
        a: Erster Punkt (Anfang bei Strecke, Strahl, Vektor).
        b: Zweiter Punkt (Ende bei Strecke und Vektor, Richtung beim Strahl).
        kind: ``segment`` (Strecke), ``line`` (Gerade), ``ray`` (Strahl) oder ``vector``.
    """

    a: Point
    b: Point
    kind: str


@dataclass(frozen=True)
class GCircle:
    """Kreis, Kreisbogen oder Kreissektor.

    Attributes:
        center: Mittelpunkt.
        radius: Radius (größer als 0).
        start: Anfangswinkel des Bogens in Grad oder ``None`` beim Vollkreis.
        end: Endwinkel; der Bogen läuft gegen den Uhrzeigersinn von `start` bis `end`.
        sector: Beim Bogen: mit den Radien zum Mittelpunkt (Kreissektor).
    """

    center: Point
    radius: float
    start: float | None = None
    end: float | None = None
    sector: bool = False

    @property
    def is_full(self) -> bool:
        """Ob das Objekt ein Vollkreis ist und kein Bogen oder Sektor.

        Bögen tragen Start- und Endwinkel; nur beim Vollkreis fehlen beide. Schnitte und das
        Zeichnen fragen diese Eigenschaft ab, statt `start` selbst zu prüfen.

        Returns:
            ``True`` ohne Startwinkel.
        """
        return self.start is None


@dataclass(frozen=True)
class GPolygon:
    """Ein geschlossenes Vieleck.

    Attributes:
        corners: Ecken in Reihenfolge.
        names: Namen der Ecken, soweit sie aus benannten Punkten stammen (sonst ``None``);
            Abbildungen geben ihren Bildecken diese Namen mit Strich (A → A').
    """

    corners: tuple[Point, ...]
    names: tuple[str | None, ...]


@dataclass(frozen=True)
class GAngle:
    """Ein Winkel am Scheitel `vertex`, von `start` (Grad) gegen den Uhrzeigersinn um `measure` Grad."""

    vertex: Point
    start: float
    measure: float


TYPE_NAMES = {
    "point": "Punkt", "segment": "Strecke", "line": "Gerade", "ray": "Strahl", "vector": "Vektor",
    "circle": "Kreis", "arc": "Kreisbogen", "sector": "Kreissektor", "polygon": "Vieleck", "angle": "Winkel", "number": "Zahl",
}
"""Typnamen für Meldungen und die Doku, nach `type_key`."""


def type_key(value) -> str:
    """Schlüssel des Typs für Meldungen und Überladungen.

    Example:
        >>> type_key(GLine((0, 0), (1, 0), "ray")), type_key(2.5), type_key(GCircle((0, 0), 1, 0, 90))
        ('ray', 'number', 'arc')
    """
    if isinstance(value, GPoint):
        return "point"
    if isinstance(value, GLine):
        return value.kind
    if isinstance(value, GCircle):
        return "circle" if value.is_full else ("sector" if value.sector else "arc")
    if isinstance(value, GPolygon):
        return "polygon"
    if isinstance(value, GAngle):
        return "angle"
    return "number"


def as_number(value) -> float | None:
    """Zahlwert: Zahl selbst, Länge einer Strecke/eines Vektors, Gradmaß eines Winkels; sonst ``None``.

    Example:
        >>> as_number(GLine((0, 0), (3, 4), "segment")), as_number(GAngle((0, 0), 0, 45)), as_number(GPoint((1, 1)))
        (5.0, 45, None)
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, GLine) and value.kind in ("segment", "vector"):
        return dist(value.a, value.b)
    if isinstance(value, GAngle):
        return value.measure
    return None


def measure_of(value) -> float | None:
    """Der Wert, den `label==` bzw. `label=?` an ein Objekt schreibt.

    Eine Quelle für „welche Zahl gehört zu diesem Objekt“: Strecke und Vektor ihre Länge,
    Winkel sein Gradmaß, Vieleck seine Fläche, Kreis sein Radius, Zahl sich selbst.

    Args:
        value: Ein Konstruktionsobjekt oder eine Zahl.

    Returns:
        Die Zahl oder ``None`` bei Objekten ohne Maß (Punkt, Gerade, Strahl).

    Example:
        >>> measure_of(GCircle((0.0, 0.0), 2.5))
        2.5
    """
    if isinstance(value, GPolygon):
        return polygon_area(list(value.corners))
    if isinstance(value, GCircle):
        return value.radius
    return as_number(value)


def polygon_perimeter(value: GPolygon) -> float:
    """Umfang eines Vielecks (Summe der Seitenlängen, letzte Ecke zurück zur ersten).

    Args:
        value: Das Vieleck.

    Returns:
        Den Umfang in Einheiten des Koordinatensystems.

    Example:
        >>> polygon_perimeter(GPolygon(((0.0, 0.0), (3.0, 0.0), (0.0, 4.0)), (None, None, None)))
        12.0
    """
    return perimeter(list(value.corners))


def primed(name: str | None) -> str | None:
    """Name eines Bildpunkts nach einer Abbildung.

    Wie im Unterricht: das Bild von ``A`` heißt ``A'``, das Bild davon ``A''``. Unbenannte
    Ecken bleiben unbenannt.

    Args:
        name: Name des Urbilds oder ``None``.

    Returns:
        Den Namen mit angehängtem Strich oder ``None``.

    Example:
        >>> primed("A"), primed("A'"), primed(None)
        ("A'", "A''", None)
    """
    return None if name is None else f"{name}'"


def map_object(value, point_map: Callable[[Point], Point], *, radius_factor: float = 1.0, mirrored: bool = False):
    """Bildet ein Objekt mit einer Punktabbildung ab (Spiegelung, Drehung, Verschiebung, Streckung).

    Kreise behalten ihre Form; der Radius wird mit `radius_factor` vervielfacht (Betrag des
    Streckfaktors). Bögen und Winkel werden über die Bilder ihrer Randpunkte neu bestimmt;
    eine Spiegelung (`mirrored`) kehrt den Umlaufsinn um, darum tauschen Anfang und Ende.

    Args:
        value: Ein Objekt oder eine Zahl (Zahlen bleiben unverändert).
        point_map: Abbildung eines Punkts.
        radius_factor: Faktor für Radien (bei Streckung ``|k|``).
        mirrored: Ob die Abbildung den Umlaufsinn umkehrt.

    Example:
        >>> map_object(GPolygon(((0, 0), (1, 0), (0, 1)), ("A", "B", None)), lambda p: (p[0] + 1, p[1])).names
        ("A'", "B'", None)
    """
    if isinstance(value, GPoint):
        return GPoint(point_map(value.xy))
    if isinstance(value, GLine):
        return GLine(point_map(value.a), point_map(value.b), value.kind)
    if isinstance(value, GPolygon):
        return GPolygon(tuple(point_map(p) for p in value.corners), tuple(primed(n) for n in value.names))
    if isinstance(value, GCircle):
        center = point_map(value.center)
        if value.is_full:
            return GCircle(center, value.radius * radius_factor)
        first, last = (_arc_angle(center, point_map(add(value.center, _offset(value.radius, angle)))) for angle in (value.start, value.end))
        start, end = (last, first) if mirrored else (first, last)
        return GCircle(center, value.radius * radius_factor, start, end, value.sector)
    if isinstance(value, GAngle):
        vertex = point_map(value.vertex)
        first, last = (_arc_angle(vertex, point_map(add(value.vertex, direction(angle)))) for angle in (value.start, value.start + value.measure))
        return GAngle(vertex, last if mirrored else first, value.measure)
    return value


def _offset(radius: float, degrees: float) -> Point:
    """Vektor der Länge `radius` in Richtung `degrees` (0° nach rechts, gegen den Uhrzeigersinn).

    Hilfe für `map_object`, um Bogenenden als Punkte abzubilden.

    Args:
        radius: Länge.
        degrees: Richtung in Grad.

    Returns:
        Den Vektor als Punkt-Tupel.
    """
    unit = direction(degrees)
    return unit[0] * radius, unit[1] * radius


def _arc_angle(center: Point, point: Point) -> float:
    """Richtung von `center` zu `point` in Grad (0 bis 360).

    Gegenstück zu `_offset`: nach einer Abbildung wird aus den abgebildeten Bogenenden der
    neue Start- bzw. Endwinkel zurückgerechnet.

    Args:
        center: Mittelpunkt.
        point: Punkt auf dem Bogen.

    Returns:
        Die Richtung in Grad.
    """
    return heading(sub(point, center))

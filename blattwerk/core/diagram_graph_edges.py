"""Zeichnen einer Kante zwischen zwei Knoten: gerade oder gebogen, Pfeil, Beschriftung.

Gemeinsam für `:::graph` (Kreise), `:::conceptmap` und `:::causalloop` (Kästen): Die Form
des Knotens kommt nur über die Austrittsfunktionen herein, alles andere ist gleich.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .diagram_route import curve_points, edge_label_center, ellipse_exit
from .diagram_svg import LINE_HEIGHT, Canvas, text_width
from .diagram_text import Cell

Exit = Callable[[tuple[float, float]], tuple[float, float]]
"""Punkt auf dem Knotenrand in Richtung eines Zielpunkts."""


def circle_exit(center: tuple[float, float], radius: float) -> Exit:
    """Austrittsfunktion eines kreisförmigen Knotens (`graph`, `statediagram`).

    Args:
        center: Mittelpunkt des Kreises.
        radius: Radius.

    Example:
        >>> circle_exit((0.0, 0.0), 10.0)((20.0, 0.0))
        (10.0, 0.0)
    """
    cx, cy = center
    return lambda toward: ellipse_exit(cx, cy, radius, radius, toward)


@dataclass(frozen=True)
class DrawnEdge:
    """Lage einer gezeichneten Kante: Anfang, Ende, Punkt vor der Spitze, Mitte, Kontrollpunkt."""

    start: tuple[float, float]
    end: tuple[float, float]
    tail: tuple[float, float]
    middle: tuple[float, float]
    control: tuple[float, float] | None = None

    def point(self, share: float) -> tuple[float, float]:
        """Punkt bei Anteil `share` (0 = Anfang, 1 = Ende) auf der gezeichneten Kante.

        Bei einer gebogenen Kante auf der quadratischen Bézierkurve, sonst auf der Strecke.
        Aufrufer setzen damit Beschriftungen und prüfen Kollisionen.

        Args:
            share: Anteil von 0 bis 1.

        Example:
            >>> DrawnEdge((0, 0), (10, 0), (0, 0), (0, 0), None).point(0.5)
            (5.0, 0.0)
        """
        if self.control is None:
            return tuple(a + share * (b - a) for a, b in zip(self.start, self.end))
        rest = 1 - share
        return tuple(rest * rest * a + 2 * rest * share * c + share * share * b for a, c, b in zip(self.start, self.control, self.end))


def draw_edge(canvas: Canvas, centers: tuple[tuple[float, float], tuple[float, float]], exits: tuple[Exit, Exit], *, directed: bool, label: Cell | None, bend: float = 0.0) -> DrawnEdge:
    """Zeichnet eine Kante zwischen zwei verschiedenen Knoten.

    Args:
        canvas: Zeichenfläche.
        centers: Mittelpunkte von Anfangs- und Endknoten.
        exits: Austrittsfunktionen beider Knoten (Kreis, Rechteck, …).
        directed: Pfeilspitze am Ende.
        label: Beschriftung neben der Mitte, oder ``None``.
        bend: Ausbuchtung für Gegenkanten (0 = gerade).

    Returns:
        Die Lage der Kante, etwa für ein Zeichen an der Spitze (`causalloop`).
    """
    (ax, ay), (bx, by) = centers
    exit_start, exit_end = exits
    if bend:
        control, middle = curve_points((ax, ay), (bx, by), bend)
        start, end = exit_start(control), exit_end(control)
        canvas.path(f"M {start[0]:.1f} {start[1]:.1f} Q {control[0]:.1f} {control[1]:.1f} {end[0]:.1f} {end[1]:.1f}")
        tail = control
    else:
        control = None
        start, end = exit_start((bx, by)), exit_end((ax, ay))
        canvas.line(*start, *end)
        tail = start
        middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    if directed:
        canvas.arrow(end, tail, "solid")
    if label is not None:
        width = text_width(label.text) + 8
        canvas.label(label, *edge_label_center(start, end, middle, width, LINE_HEIGHT), width)
    return DrawnEdge(start, end, tail, middle, control)

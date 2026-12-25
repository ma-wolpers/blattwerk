"""Tests für die reine Geometrie der Konstruktionen (`construction_math`, `construction_triangle`)."""

from __future__ import annotations

import math

import pytest

from blattwerk.core.construction_math import (
    angle_at,
    circumcenter,
    dilate,
    foot,
    incircle,
    intersect_circles,
    intersect_line_circle,
    intersect_lines,
    ordered,
    orthocenter,
    polygon_area,
    reflect_in_line,
    regular_polygon,
    rotate,
    tangent_points,
)
from blattwerk.core.construction_triangle import third_point


def _close(point, expected, places=6):
    """Punktvergleich mit Rundung (Gleitkomma)."""
    return tuple(round(c, places) + 0.0 for c in point) == tuple(float(c) for c in expected)


def test_intersections_and_their_order():
    """Schnitte Gerade/Gerade, Gerade/Kreis, Kreis/Kreis; Reihenfolge links → rechts, dann unten → oben."""
    assert intersect_lines((0, 0), (1, 0), (0, 1), (1, 1)) is None
    points = [p for p, _t in intersect_line_circle((0, -5), (0, 5), (0, 0), 3)]
    assert [_close(p, e) for p, e in zip(points, [(0, -3), (0, 3)])] == [True, True]
    assert len(intersect_line_circle((-5, 3), (5, 3), (0, 0), 3)) == 1
    assert intersect_line_circle((-5, 4), (5, 4), (0, 0), 3) == []
    assert intersect_circles((0, 0), 2, (0, 0), 2) == []
    assert len(intersect_circles((0, 0), 2, (4, 0), 2)) == 1
    assert ordered([(1, 5), (0, 9), (1, -1)]) == [(0, 9), (1, -1), (1, 5)]


def test_special_points_of_a_right_triangle():
    """Umkreismitte auf der Hypotenuse, Inkreis (1|1) mit r = 1, Höhenschnitt in der rechten Ecke."""
    a, b, c = (0, 0), (4, 0), (0, 3)
    assert circumcenter(a, b, c) == (2.0, 1.5)
    assert incircle(a, b, c) == ((1.0, 1.0), 1.0)
    assert _close(orthocenter(a, b, c), (0, 0))
    assert circumcenter(a, (1, 1), (2, 2)) is None


def test_mappings_and_measures():
    """Lot, Spiegelung, Drehung, Streckung, Winkel, Fläche, regelmäßiges Sechseck."""
    assert foot((3, 3), (0, 0), (0, 0)) is None
    assert _close(reflect_in_line((1, 3), (0, 0), (4, 0)), (1, -3))
    assert _close(rotate((3, 1), (1, 1), 180), (-1, 1))
    assert dilate((2, 2), (1, 1), 3) == (4, 4)
    assert angle_at((1, 0), (0, 0), (-1, 0)) == 180.0
    assert polygon_area([(0, 0), (2, 0), (2, 2), (0, 2)]) == 4.0
    hexagon = regular_polygon((0.0, 0.0), (1.0, 0.0), 6)
    assert len(hexagon) == 6 and math.isclose(polygon_area(hexagon), 3 * math.sqrt(3) / 2)


def test_tangents_from_outside_on_and_inside():
    """Zwei Berührpunkte von außen, einer auf dem Kreis, keiner von innen."""
    assert [_close(p, e) for p, e in zip(ordered(tangent_points((0, 5), (0, 0), 3)), [(-2.4, 1.8), (2.4, 1.8)])] == [True, True]
    assert tangent_points((3, 0), (0, 0), 3) == [(3, 0)]
    assert tangent_points((1, 0), (0, 0), 3) == []


@pytest.mark.parametrize(("given", "expected"), [
    ({"a": 3, "b": 5}, (4, 3)),
    ({"b": 3, "alpha": 90}, (0, 3)),
    ({"a": 3, "beta": 90}, (4, 3)),
    ({"alpha": 60, "beta": 60}, (2, 2 * math.sqrt(3))),
    ({"alpha": 30, "gamma": 90}, (3, math.sqrt(3))),
    ({"beta": 30, "gamma": 90}, (1, math.sqrt(3))),
])
def test_third_point_for_each_congruence_case(given, expected):
    """SSS, SWS (zweimal), WSW, SWW (zweimal); C liegt links von A→B (hier oberhalb)."""
    points, problem = third_point((0, 0), (4, 0), given)
    assert problem == "" and len(points) == 1 and _close(points[0], tuple(round(c, 6) for c in expected))


def test_ssw_has_zero_one_or_two_solutions():
    """SsW (a, α) bei c = 6: a = 4 zwei, a = 3 eine (rechter Winkel), a = 7 eine, a = 2 keine Lösung."""
    assert len(third_point((0, 0), (6, 0), {"a": 4, "alpha": 30})[0]) == 2
    assert len(third_point((0, 0), (6, 0), {"a": 3, "alpha": 30})[0]) == 1
    assert len(third_point((0, 0), (6, 0), {"a": 7, "alpha": 30})[0]) == 1
    assert "reicht nicht" in third_point((0, 0), (6, 0), {"a": 2, "alpha": 30})[1]
    points, _problem = third_point((0, 0), (5, 0), {"a": 3, "gamma": 90})
    assert len(points) == 1 and _close(points[0], (3.2, 2.4))


@pytest.mark.parametrize(("a", "b", "given", "words"), [
    ((0, 0), (4, 0), {"a": 1, "b": 2}, "länger sein als die dritte"),
    ((0, 0), (4, 0), {"a": 2, "b": 2}, "länger sein als die dritte"),
    ((0, 0), (4, 0), {"alpha": 100, "beta": 80}, "180°"),
    ((0, 0), (4, 0), {"a": 3}, "genau zwei"),
    ((0, 0), (4, 0), {"a": 3, "b": 4, "alpha": 30}, "genau zwei"),
    ((0, 0), (4, 0), {"a": -3, "b": 4}, "länger als 0"),
    ((0, 0), (4, 0), {"alpha": 190, "b": 4}, "zwischen 0° und 180°"),
    ((1, 1), (1, 1), {"a": 3, "b": 4}, "derselbe Punkt"),
])
def test_third_point_explains_why_there_is_no_triangle(a, b, given, words):
    """Unmögliche, entartete und über- bzw. unterbestimmte Angaben ergeben eine Begründung."""
    points, problem = third_point(a, b, given)
    assert points == [] and words in problem

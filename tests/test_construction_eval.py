"""Tests der Konstruktionssprache: Syntax, Befehle, Auswertung und Diagnosen GK001-GK012."""

import math

import pytest

from blattwerk.core.construction_command_types import EXAMPLE_PRELUDE
from blattwerk.core.construction_commands import COMMANDS, find_command
from blattwerk.core.construction_eval import evaluate_construction
from blattwerk.core.construction_objects import GAngle, GCircle, GLine, GPoint, GPolygon
from blattwerk.core.construction_syntax import LABEL_SHOW, LABEL_SOLVE, parse_style, split_style

PRELUDE = "\n".join(EXAMPLE_PRELUDE)
EXAMPLES = [overload.example for spec in COMMANDS for overload in spec.overloads]


def run(text):
    """Wertet aus und liefert ``(objekte nach name, codes)``."""
    result = evaluate_construction(text)
    return {built.name: built for built in result.objects if built.name}, [issue.code for issue in result.issues]


def close(point, expected):
    """Punktvergleich mit Rundungstoleranz."""
    return math.isclose(point[0], expected[0], abs_tol=1e-9) and math.isclose(point[1], expected[1], abs_tol=1e-9)


@pytest.mark.parametrize("example", EXAMPLES)
def test_every_documented_example_runs_cleanly(example):
    """Jedes Beispiel der (später generierten) Befehlstabelle läuft ohne Meldung."""
    result = evaluate_construction(PRELUDE + "\n" + example)
    assert result.issues == ()


def test_command_names_are_case_and_umlaut_insensitive():
    """`lotfusspunkt`, `LOTFUSSPUNKT` und `Lotfußpunkt` sind derselbe Befehl."""
    spec = find_command("Lotfußpunkt")
    assert find_command("lotfusspunkt") is spec
    assert find_command("LOTFUSSPUNKT") is spec
    assert find_command("hoehenschnittpunkt") is find_command("Höhenschnittpunkt")


def test_circumcircle_passes_through_all_corners():
    """Umkreis: Mittelpunkt gleich weit von allen Ecken."""
    objects, codes = run("A = (0, 0)\nB = (6, 0)\nC = (1, 4)\nu = Umkreis(A, B, C)")
    assert codes == []
    circle = objects["u"].value
    assert isinstance(circle, GCircle)
    for name in "ABC":
        assert math.isclose(math.dist(circle.center, objects[name].value.xy), circle.radius)


def test_intersections_are_ordered_left_to_right_and_selectable():
    """Mehrere Lösungen: von links nach rechts; Index wählt, mehrere Namen verteilen."""
    text = "M = (0, 0)\nk = Kreis(M, 5)\ng = Gerade((-9, 3), (9, 3))\nS, T = Schneide(k, g)\nR = Schneide(k, g, 2)"
    objects, codes = run(text)
    assert codes == []
    assert close(objects["S"].value.xy, (-4, 3))
    assert close(objects["T"].value.xy, (4, 3))
    assert close(objects["R"].value.xy, (4, 3))


def test_triangle_from_sides_lies_left_of_base():
    """SSS: C liegt links von A→B (Umlaufsinn gegen den Uhrzeigersinn)."""
    objects, codes = run("A = (0, 0)\nB = (4, 0)\nC = Dreieckspunkt(A, B, a=3, b=5)")
    assert codes == []
    assert close(objects["C"].value.xy, (4, 3))


def test_greek_keyword_aliases():
    """`α`/`alpha` und `β`/`beta` sind dieselbe Angabe."""
    first, _ = run("A = (0, 0)\nB = (4, 0)\nC = Dreieckspunkt(A, B, α=90°, β=45°)")
    second, _ = run("A = (0, 0)\nB = (4, 0)\nC = Dreieckspunkt(A, B, alpha=90, beta=45)")
    assert close(first["C"].value.xy, (0, 4))
    assert close(second["C"].value.xy, (0, 4))


def test_arithmetic_with_lengths_and_angles():
    """Strecken zählen als Länge, Winkel als Gradmaß; Zahlen werden nicht gezeichnet."""
    text = "A = (0, 0)\nB = (3, 0)\nC = (0, 4)\nr = Länge(B, C) / 2 + 1\nw = Winkel(B, A, C) - 30°\nk = Kreis(A, r)\nP = Punkt(A, r, w)"
    objects, codes = run(text)
    assert codes == []
    assert "r" not in objects and "w" not in objects
    assert math.isclose(objects["k"].value.radius, 3.5)
    assert math.isclose(math.dist(objects["P"].value.xy, (0, 0)), 3.5)


def test_mapping_a_named_polygon_creates_primed_points():
    """Spiegelbild eines benannten Vielecks: Bildpunkte `A'` … sind danach benutzbar."""
    text = "A = (1, 1)\nB = (3, 1)\nC = (1, 2)\nV = Vieleck(A, B, C)\nW = Spiegle(V, Gerade((0, 0), (0, 1)))\nd = Strecke(A, A')"
    objects, codes = run(text)
    assert codes == []
    assert close(objects["A'"].value.xy, (-1, 1))
    assert objects["A'"].implicit
    assert isinstance(objects["W"].value, GPolygon)
    assert isinstance(objects["d"].value, GLine)


def test_unnamed_objects_and_all_solutions_are_drawn():
    """Unbenannte Objekte zählen; unbenannte Mehrfachlösungen ergeben alle Punkte."""
    result = evaluate_construction("M = (0, 0)\nk = Kreis(M, 2)\nSchneide(k, Gerade((-3, 0), (3, 0)))\nWinkel((1, 0), M, (0, 1))")
    unnamed = [built.value for built in result.objects if built.name is None]
    assert sum(isinstance(value, GPoint) for value in unnamed) == 2
    assert any(isinstance(value, GAngle) and math.isclose(value.measure, 90) for value in unnamed)


def test_names_may_equal_command_names():
    """`X` neben dem Befehl `x(…)`: Aufruf und Verweis sind an der Klammer zu unterscheiden."""
    objects, codes = run("X = (2, 3)\nHöhe = (1, 1)\nq = x(X) + y(Höhe)\nk = Kreis(X, q)")
    assert codes == []
    assert math.isclose(objects["k"].value.radius, 3)


def test_line_markers_set_visibility():
    """`%` nur Lösung, `§` nur Arbeitsblatt."""
    objects, _ = run("A = (0, 0)\n% B = (1, 0)\n§ C = (0, 1)")
    assert (objects["A"].show, objects["B"].show, objects["C"].show) == ("both", "solution", "worksheet")


@pytest.mark.parametrize(("text", "code"), [
    ("k = Kreis(M", "GK001"),
    ("A = (1, 2", "GK001"),
    ("A = (0, 0)\nk = Kreiss(A, 2)", "GK002"),
    ("A = (0, 0)\nk = Kreis(A, A, A, A)", "GK003"),
    ("A = (0, 0)\nk = Kreis(A, 2,5)", "GK003"),
    ("A = (0, 0)\nB = (1, 0)\nC = Dreieckspunkt(A, B, a=2, d=3)", "GK003"),
    ("k = Kreis(A, 2)", "GK004"),
    ("A = (0, 0)\nA = (1, 1)", "GK005"),
    ("A, A = Schneide(Kreis((0, 0), 2), Gerade((-3, 0), (3, 0)))", "GK005"),
    ("g = Gerade((0, 0), (1, 0))\nh = Gerade((0, 1), (1, 1))\nS = Schneide(g, h)", "GK006"),
    ("k = Kreis((0, 0), 1)\nl = Kreis((5, 0), 1)\nS = Schneide(k, l)", "GK006"),
    ("k = Kreis((0, 0), 2)\nS = Schneide(k, Gerade((-3, 0), (3, 0)), 3)", "GK006"),
    ("k = Kreis((0, 0), 2)\nS = Schneide(k, Gerade((-3, 0), (3, 0)))", "GK006"),
    ("A = (0, 0)\nB = (10, 0)\nC = Dreieckspunkt(A, B, a=2, b=3)", "GK007"),
    ("A = (0, 0)\ng = Gerade(A, A)", "GK008"),
    ("r = 1 / 0", "GK008"),
    ("A = (0, 0) | wobble", "GK009"),
    ("A = (0, 0) | color=nicht;farbe", "GK009"),
    ("A = (0, 0) | marks=4", "GK009"),
    ("A = (0, 0) | marks=2", "GK009"),
    ("A = (0, 0) | label==", "GK009"),
    ("k = Kreis((0, 0), 2) | marks=1", "GK009"),
    ("g = Gerade((0, 0), (1, 0)) | arcs", "GK009"),
    ("g = Gerade((0, 0), (1, 0)) | fill=#eeeeee", "GK009"),
    ("% M = (0, 0)\nk = Kreis(M, 2)", "GK012"),
])
def test_diagnostic_codes(text, code):
    """Jeder Fehlerfall ergibt genau den erwarteten Code (und nur ihn)."""
    _, codes = run(text)
    assert codes == [code]


def test_broken_names_do_not_cascade():
    """Nur die Ursache wird gemeldet; Folgezeilen eines fehlerhaften Namens schweigen."""
    _, codes = run("A = (0, 0)\nk = Kreis(A\nS = Mittelpunkt(k)\nd = Länge(A, S)\nB = (1, 1)")
    assert codes == ["GK001"]


def test_solution_only_dependency_is_transitive_and_hidden_objects_are_fine():
    """`GK012` folgt Abhängigkeiten über mehrere Zeilen; versteckte und Lösungsobjekte warnen nicht."""
    _, codes = run("% M = (0, 0)\nk = Kreis(M, 2) | hidden\nh = Kreis(Mittelpunkt(k), 3) | hidden\n% c = Kreis(M, 1)")
    assert codes == []
    _, codes = run("% M = (0, 0)\nk = Kreis(M, 2) | hidden\nP = Punkt(k, 90°)")
    assert codes == ["GK012"]


def test_second_image_of_same_polygon_warns_instead_of_failing():
    """Zwei Bilder desselben Vielecks: Konstruktion gilt, nur die doppelte Beschriftung entfällt."""
    objects, codes = run("A = (1, 0)\nB = (2, 0)\nV = Vieleck(A, B, (1, 1))\nW = Drehe(V, 90°, (0, 0))\nX = Drehe(V, 180°, (0, 0))")
    assert codes == ["GK005", "GK005"]
    assert "X" in objects


def test_style_parsing():
    """Stil: Schalter, Werte, Beschriftungsformen, Kommas in Anführungszeichen."""
    assert split_style('k = Kreis(M, 2) | label="a | b"') == ("k = Kreis(M, 2) ", ' label="a | b"')
    style, issues = parse_style('hidden, arcs, line=dashed, thickness=2, fill=#eeeeee, marks=2, label="r, 1"', 1)
    assert issues == []
    assert (style.hidden, style.arcs, style.line, style.thickness, style.fill, style.marks, style.label) == (True, True, "dashed", 2.0, "#eeeeee", 2, "r, 1")
    assert parse_style("label==", 1)[0].label == LABEL_SHOW
    assert parse_style("label=?", 1)[0].label == LABEL_SOLVE
    assert parse_style('label=""', 1)[0].label == ""


def test_decimal_comma_hint():
    """`2,5` statt `2.5`: die Meldung nennt die Schreibweise."""
    result = evaluate_construction("A = (0, 0)\nk = Kreis(A, 2,5)")
    assert "Punkt (2.5)" in result.issues[0].message

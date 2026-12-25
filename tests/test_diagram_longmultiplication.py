"""Tests für die schriftliche Multiplikation `:::longmultiplication` (`diagram_longmultiplication`).

Die gemeinsamen Teile (Lückenstufen, Eindeutigkeit, Zeichnen) prüft `test_diagram_longdivision.py`;
hier stehen der Rechenweg, die Anordnung, Farben/Pfeile und die Codes `MU001`-`MU010`.
"""

from __future__ import annotations

from fractions import Fraction

import pytest

from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_longmultiplication import build, parse
from blattwerk.core.diagram_written_gaps import hidden_for
from written_calc_support import block_codes, grid_lines, visible_texts


def _scheme(text: str):
    """Schema der ersten Aufgabe einer Zeile."""
    return build(parse(text)[0][0])


def _codes(options, content) -> list[str]:
    """Diagnosecodes eines einzelnen `longmultiplication`-Blocks."""
    return block_codes("longmultiplication", options, content)


def test_partial_products_end_under_their_digit():
    scheme = _scheme("234 · 12")
    assert grid_lines(scheme) == [
        "2 3 4 · 1 2",
        "    2 3 4",
        "      4 6 8",
        "    2 8 0 8",
    ]
    assert scheme.value == 2808 and scheme.rules[0].row == 2


def test_zero_digit_gets_full_zero_row():
    assert grid_lines(_scheme("234 · 105"))[2] == "      0 0 0"
    assert _scheme("234 · 105").value == 24570


def test_single_digit_factor_writes_result_directly():
    scheme = _scheme("234 · 3")
    assert grid_lines(scheme) == ["2 3 4 · 3", "    7 0 2"]
    assert scheme.rules[0].row == 0 and not scheme.arrows


def test_comma_counts_places_of_both_factors():
    assert grid_lines(_scheme("0,2 · 0,3"))[1] == "    0,0 6"
    assert grid_lines(_scheme("0,25 × 13"))[-1] == "      3,2 5"
    assert _scheme("4,5 x 0,3").value == Fraction(135, 100)


def test_all_operator_spellings_are_accepted():
    for operator in "·⋅*x×":
        assert parse(f"12 {operator} 3")[0], operator
    tasks, issues = parse("12 : 3")
    assert not tasks and [issue.code for issue in issues] == ["MU002"]


def test_colors_pair_digit_and_partial_product():
    scheme = _scheme("234 · 12")
    steps = {(g.row, g.col): g.step for g in scheme.glyphs}
    assert steps[(0, 4)] == 0 and steps[(0, 5)] == 1 and steps[(1, 4)] == 0 and steps[(2, 5)] == 1
    assert all(g.step is None for g in scheme.glyphs if g.part == "result")


def test_arrows_run_from_digit_to_end_of_its_row():
    assert [(a.col, a.row_from, a.row_to) for a in _scheme("234 · 12").arrows] == [(4, 0, 1), (5, 0, 2)]
    html = render_diagram_block("longmultiplication", {"arrows": "true", "colors": "true"}, "234 · 12")
    assert html.count("written-arrow") == 2 and "diagram-data-1" in html


def test_arrows_get_a_blank_row_below_the_task():
    spaced = build(parse("234 · 12")[0][0], spaced=True)
    assert grid_lines(spaced)[1] == "" and [(a.row_from, a.row_to) for a in spaced.arrows] == [(0, 2), (0, 3)]
    assert grid_lines(build(parse("234 · 3")[0][0], spaced=True)) == ["2 3 4 · 3", "    7 0 2"]


def test_gaps_and_comma_gap():
    task = parse("4,5 · 0,3")[0][0]
    scheme = build(task)
    comma = next(g for g in scheme.glyphs if g.is_comma and g.part == "result")
    assert hidden_for({"comma": "gap"}, task, scheme).hides(comma)
    assert visible_texts(render_diagram_block("longmultiplication", {"gaps": "result"}, "234 · 3")).count("?") == 3


def test_given_result_marks_become_gaps():
    scheme = _scheme("234 · 12 = 2%{8}08")
    assert [g.gap for g in scheme.glyphs if g.part == "result"] == [False, True, False, False]


@pytest.mark.parametrize(
    ("options", "content", "code"),
    [
        ({}, "", "MU001"),
        ({}, "234 + 12", "MU002"),
        ({}, "234 · 12 = 2809", "MU005"),
        ({}, "234 · 12 = 2808 R 1", "MU005"),
        ({"gaps": "all"}, "%{2}3 · 4", "MU006"),
        ({"gaps": "digits", "count": "40"}, "12 · 3", "MU008"),
        ({}, "1234567890123 · 7", "MU009"),
        ({}, "%{1}%{2}%{3}%{4}%{5} · 7", "MU010"),
    ],
)
def test_validator_codes(options, content, code):
    assert code in _codes(options, content)


def test_correct_tasks_pass():
    assert _codes({}, "234 · 12 = 2808\n0,2 · 0,3 = 0,06") == []
    assert _codes({}, "2%{3}4 · 12") == []

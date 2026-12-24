"""Tests für die schriftliche Division `:::longdivision` und die gemeinsamen Rechenblock-Module.

Abgedeckt: `diagram_written_model` (Aufgabenzeilen), `diagram_longdivision` (Algorithmus und
Anordnung), `diagram_written_gaps` (Lückenstufen, Komma, Eindeutigkeit), `diagram_written_render`
(Arbeitsblatt/Lösung, Farben, Pfeile) und die Validator-Codes `LD001`-`LD010`.
"""

from __future__ import annotations

import re
from fractions import Fraction

import pytest

from app.core.diagram_block_dispatch import render_diagram_block, validate_diagram_blocks
from app.core.diagram_longdivision import build, parse
from app.core.diagram_written_gaps import ambiguity, hidden_for


def _task(text: str):
    """Die erste Aufgabe einer Zeile."""
    return parse(text)[0][0]


def _grid(scheme) -> list[str]:
    """Schema als Textzeilen, ein Zeichen je Kästchen (Komma hängt an seiner Ziffer)."""
    rows = [[" "] * scheme.cols for _ in range(scheme.rows)]
    for glyph in sorted(scheme.glyphs, key=lambda g: g.is_comma):
        rows[glyph.row][glyph.col] = rows[glyph.row][glyph.col] + "," if glyph.is_comma else glyph.text
    return ["".join(cell.ljust(2) if "," not in cell else cell for cell in row).rstrip() for row in rows]


def _codes(options, content) -> list[str]:
    """Diagnosecodes eines einzelnen Blocks."""
    return [diag.code for diag in validate_diagram_blocks([("longdivision", options, content)])]


def _visible_texts(html: str) -> list[str]:
    """Sichtbare Zeichen im Arbeitsblatt (Lücken als `?`), in Zeichenreihenfolge."""
    html = re.sub(r"<span class='diagram-hidden'>.*?</span>", "?", html)
    return [text for text in re.findall(r"<span>([^<]*)</span>", html) if text]


def test_parse_reads_operands_markers_and_given_result():
    task = _task("4%{3}2 : 6 = 7%{2}")
    assert (task.left.digits, task.left.hidden) == ("432", (False, True, False))
    assert task.given.digits == "72" and task.given.hidden == (False, True)
    assert _task("12,7 : 3 = 4,2 R 0,1").given_remainder.value == Fraction(1, 10)
    tasks, issues = parse("433 : 4\n433 + 4\n% 756 : 8")
    assert [t.text for t in tasks] == ["433 : 4", "756 : 8"] and [i.code for i in issues] == ["LD002"]
    assert tasks[1].show == "solution" and not any(tasks[1].left.hidden)


def test_intermediate_zero_is_written_out():
    scheme = build(_task("432 : 4"), decimal=False, places=3)
    assert _grid(scheme) == [
        "  4 3 2 : 4 = 1 0 8",
        "− 4",
        "  0 3",
        "  − 0",
        "    3 2",
        "  − 3 2",
        "      0",
    ]
    assert scheme.value == 108 and scheme.remainder == 0


def test_start_takes_digits_until_divisor_fits():
    scheme = build(_task("156 : 3"), decimal=False, places=3)
    assert _grid(scheme)[:2] == ["  1 5 6 : 3 = 5 2", "− 1 5"]


def test_remainder_mode_writes_r():
    scheme = build(_task("433 : 4"), decimal=False, places=3)
    assert _grid(scheme)[0] == "  4 3 3 : 4 = 1 0 8   R 1"
    assert scheme.remainder == 1


def test_decimal_mode_appends_ghost_zeros_with_arrows():
    scheme = build(_task("35 : 4"), decimal=True, places=3)
    assert _grid(scheme)[0] == "  3 5,0 0 : 4 = 8,7 5"
    assert [g.text for g in scheme.glyphs if g.part == "ghost"] == ["0", ",", "0"]
    assert [arrow.col for arrow in scheme.arrows] == [3, 4]
    assert scheme.value == Fraction(875, 100)


def test_integer_part_smaller_than_divisor_starts_with_zero():
    scheme = build(_task("3 : 4"), decimal=True, places=3)
    assert _grid(scheme)[:3] == ["  3,0 0 : 4 = 0,7 5", "− 0", "  3 0"]


def test_decimal_dividend_sets_comma_when_crossing():
    assert _grid(build(_task("12,6 : 3"), decimal=False, places=3))[0] == "  1 2,6 : 3 = 4,2"
    remainder = build(_task("12,7 : 3"), decimal=False, places=3)
    assert _grid(remainder)[0] == "  1 2,7 : 3 = 4,2   R 0,1" and remainder.remainder == Fraction(1, 10)


def test_non_terminating_division_stops_after_places():
    scheme = build(_task("1 : 3"), decimal=True, places=2)
    assert scheme.open_end and _grid(scheme)[0].endswith("= 0,3 3 …")
    assert "LD007" in _codes({"result": "decimal", "places": "2"}, "1 : 3")


def test_ghost_zeros_disappear_when_steps_are_open():
    plain = build(_task("3 : 8"), decimal=True, places=3, ghosts=False)
    assert not any(g.part == "ghost" for g in plain.glyphs) and not plain.arrows and plain.value == Fraction(375, 1000)
    html = render_diagram_block("longdivision", {"result": "decimal", "gaps": "all"}, "3 : 8", include_solutions=True)
    assert "written-ghost" not in html


def test_gap_levels_hide_the_right_parts():
    task = _task("432 : 4")
    scheme = build(task, decimal=False, places=3)
    for mode, hidden_parts in (("none", set()), ("result", {"result"}), ("steps", {"step", "ghost"}), ("all", {"result", "step", "ghost"})):
        assert set(hidden_for({"gaps": mode}, task, scheme).parts) == hidden_parts


def test_digit_gaps_are_deterministic_and_skip_operands():
    task = _task("1248 : 6")
    scheme = build(task, decimal=False, places=3)
    first = hidden_for({"gaps": "digits", "count": "4"}, task, scheme)
    assert first == hidden_for({"gaps": "digits", "count": "4"}, task, scheme)
    assert len(first.cells) == 4 and all(part in ("result", "step") for _r, _c, part in first.cells)
    assert first != hidden_for({"gaps": "digits", "count": "4", "seed": "7"}, task, scheme)


def test_comma_stays_unless_comma_gap():
    task = _task("27 : 4")
    scheme = build(task, decimal=True, places=3)
    result_comma = next(g for g in scheme.glyphs if g.is_comma and g.part == "result")
    everything = {(g.row, g.col, g.part) for g in scheme.glyphs}
    assert not hidden_for({}, task, scheme).hides(result_comma)
    assert hidden_for({"comma": "gap"}, task, scheme).hides(result_comma)
    shown = hidden_for({}, task, scheme).__class__(frozenset(everything), frozenset())
    assert not shown.hides(result_comma)


def test_worksheet_hides_and_solution_shows():
    options = {"gaps": "result"}
    worksheet = _visible_texts(render_diagram_block("longdivision", options, "84 : 4"))
    solution = render_diagram_block("longdivision", options, "84 : 4", include_solutions=True)
    assert worksheet.count("?") == 2 and ":" in worksheet and "=" in worksheet
    assert "diagram-hidden" not in solution and "written-gap" not in solution


def test_colors_and_arrows_are_optional():
    plain = render_diagram_block("longdivision", {}, "552 : 4")
    rich = render_diagram_block("longdivision", {"colors": "true", "arrows": "true"}, "552 : 4")
    assert "diagram-data-" not in plain and "written-arrow" not in plain
    assert "diagram-data-1" in rich and rich.count("written-arrow") == 2


def test_open_structure_hides_decorations_in_worksheet():
    options = {"colors": "true", "arrows": "true", "gaps": "all"}
    assert "written-arrow" not in render_diagram_block("longdivision", options, "552 : 4")
    assert "written-arrow" in render_diagram_block("longdivision", options, "552 : 4", include_solutions=True)


def test_labels_and_grid_options():
    html = render_diagram_block("longdivision", {"labels": "letters"}, "84 : 4\n96 : 8")
    assert "a)" in html and "b)" in html
    assert "written-grid" not in render_diagram_block("longdivision", {"grid": "false"}, "84 : 4")


def test_operand_gap_ambiguity():
    options = {"gaps": "none"}
    build_task = lambda task: build(task, False, 3)  # noqa: E731
    assert ambiguity(options, _task("4%{3}2 : 4"), build_task) == 1
    assert ambiguity(options, _task("%{4}32 : 4"), lambda task: build(task, False, 3)) == 1
    assert ambiguity({"gaps": "all"}, _task("%{8}4 : 4"), build_task) > 1
    assert ambiguity(options, _task("432 : 4"), build_task) is None


@pytest.mark.parametrize(
    ("options", "content", "code"),
    [
        ({}, "", "LD001"),
        ({}, "433 + 4", "LD002"),
        ({}, "433 : 0", "LD003"),
        ({}, "12 : 0,4", "LD004"),
        ({}, "433 : 4 = 108 R 2", "LD005"),
        ({"result": "decimal"}, "35 : 4 = 8,7", "LD005"),
        ({"gaps": "all"}, "%{8}4 : 4", "LD006"),
        ({"gaps": "digits", "count": "40"}, "84 : 4", "LD008"),
        ({}, "1234567890123 : 7", "LD009"),
        ({}, "%{1}%{2}%{3}%{4}%{5} : 7", "LD010"),
    ],
)
def test_validator_codes(options, content, code):
    assert code in _codes(options, content)


def test_correct_given_results_pass():
    assert _codes({}, "433 : 4 = 108 R 1") == []
    assert _codes({"result": "decimal"}, "35 : 4 = 8,75") == []
    assert _codes({"gaps": "digits"}, "4%{3}2 : 4") == []

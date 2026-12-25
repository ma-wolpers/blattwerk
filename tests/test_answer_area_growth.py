"""Wachsende Antwortflächen: Höhenoptionen sind Mindestmaße, Text liegt im Fluss.

Siehe `blattwerk/core/answer_area_markup.py`. Ob der Text die Fläche im Druck wirklich
vergrößert, entscheidet das CSS; hier wird das Markup-Modell festgehalten, auf dem es
aufbaut (kein Absolut-Overlay für Text, Mindestmaße als Style, Liniatur bis Seitenhöhe).
"""

from blattwerk.core.answer_area_markup import RULING_LINES_PER_AREA, ruled_lines_html
from blattwerk.core.blatt_kern_answer_dispatch import _render_answer_block

LONG_SOLUTION = "% " + ("Ein langer Lösungssatz, der mehrfach umbricht. " * 6).strip()


def test_lines_rows_is_minimum_and_ruling_reaches_beyond_it():
    html = _render_answer_block({"type": "lines", "rows": "1"}, LONG_SOLUTION, include_solutions=True)

    assert html.startswith("<div class='answer lines ruled-lines' style='--rows:1'>")
    assert html.count("class='ruling-line'") == RULING_LINES_PER_AREA
    assert "answer-overlay" not in html


def test_ruling_has_at_least_rows_lines_for_tall_minimums():
    html = ruled_lines_html(RULING_LINES_PER_AREA + 5, "answer lines")

    assert html.count("class='ruling-line'") == RULING_LINES_PER_AREA + 5


def test_lines_height_option_still_sets_the_line_pitch():
    html = _render_answer_block({"type": "lines", "rows": "2", "height": "1.2cm"}, "", include_solutions=False)

    assert "style='--rows:2; --answer-line-pitch:1.2cm'" in html


def test_grid_rows_is_minimum_and_text_flows_inside():
    html = _render_answer_block({"type": "grid", "rows": "2", "cols": "10"}, LONG_SOLUTION, include_solutions=True)

    assert "style='--rows:2; --cell-size:0.5cm; --cols:10'" in html
    assert "height:calc(60 * var(--cell-size))" in html  # 29,7 cm / 0,5 cm, nicht gestreckt
    assert "<div class='answer-flow-text'>" in html
    assert "answer-overlay-text" not in html


def test_dots_height_is_minimum_and_text_flows_inside():
    html = _render_answer_block({"type": "dots", "height": "1cm"}, LONG_SOLUTION, include_solutions=True)

    assert html.startswith("<div class='answer dots' style='min-height:1cm'><div class='answer-flow-text'>")


def test_space_text_sits_inside_the_box_with_minimum_height():
    html = _render_answer_block({"type": "space", "height": "1cm"}, LONG_SOLUTION, include_solutions=True)

    assert html.startswith("<div class='answer space' style='min-height:1cm'><div class='answer-flow-text'>")
    assert "answer-with-solution" not in html


def test_space_without_text_keeps_default_minimum_and_solution_mode_stays_empty():
    assert _render_answer_block({"type": "space"}, "", include_solutions=False) == (
        "<div class='answer space' style='min-height:3cm'></div>"
    )
    assert _render_answer_block({"type": "space"}, "§{Nur AB}", include_solutions=True) == ""


def test_geometry_fallback_text_stands_above_the_drawing():
    html = _render_answer_block({"type": "geometry", "width": "6", "height": "4"}, "solution: Freier Text", include_solutions=True)

    assert html.startswith("<div class='answer-with-solution'><div class='answer-solution-text'>")
    assert html.index("Freier Text") < html.index("class='answer grid geometry")
    assert "answer-overlay-text" not in html


def test_geometry_without_fallback_text_is_unchanged():
    html = _render_answer_block({"type": "geometry", "width": "6", "height": "4"}, "", include_solutions=True)

    assert "answer-with-solution" not in html

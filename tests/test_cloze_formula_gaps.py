"""Formeln in Lückentext-Lücken: `{{$\\frac{6}{10}$}}` (Regel in `blattwerk/core/cloze_gaps.py`)."""

from __future__ import annotations

from blattwerk.core.blatt_kern_answer_choice import _render_cloze_answer
from blattwerk.core.blatt_kern_shared import _new_markdown_converter
from blattwerk.core.blatt_validator_answers import check_cloze
from blattwerk.core.cloze_gaps import find_cloze_gaps, visible_length
from blattwerk.core.diagram_validation import DiagnosticCollector

FORMULA_TEXT = r"Ein Anteil von {{$\frac{6}{10}$}} ist {{60}} Prozent."


def _codes(content):
    """Diagnosecodes von `check_cloze` für einen Blockinhalt."""
    collect = DiagnosticCollector(0, "cloze", {}, "Lückentext")
    check_cloze(collect, {}, content)
    return [diagnostic.code for diagnostic in collect.diagnostics]


def test_formula_gap_is_one_gap():
    """Die Klammern im Bruch beenden die Lücke nicht."""
    assert [match.group(1) for match in find_cloze_gaps(FORMULA_TEXT)] == [r"$\frac{6}{10}$", "60"]


def test_formula_gap_raises_no_an046():
    """Bisher meldete der Validator hier fälschlich AN046."""
    assert _codes(FORMULA_TEXT) == []


def test_braces_outside_formula_still_an046():
    """Geschweifte Klammern ohne Formel bleiben ein Fehler."""
    assert "AN046" in _codes("Text {{a{b}c}} hier.")


def test_unclosed_gap_still_an046():
    """Eine offene Lücke bleibt ein Fehler, auch neben einer Formel-Lücke."""
    assert "AN046" in _codes(r"{{$\frac{1}{2}$}} und {{offen")


def test_solution_keeps_latex_for_mathjax():
    """Die Lösung trägt die Formel unverändert, MathJax setzt sie im Browser."""
    html = _render_cloze_answer(_new_markdown_converter(), {}, FORMULA_TEXT, include_solutions=True)
    assert r"$\frac{6}{10}$" in html


def test_worksheet_wordbank_contains_formula():
    """Auch die Wortbank zeigt die Formel."""
    html = _render_cloze_answer(_new_markdown_converter(), {"words": "below"}, FORMULA_TEXT, include_solutions=False)
    assert r"<span class='cloze-word'>$\frac{6}{10}$</span>" in html


def test_visible_length_ignores_latex_syntax():
    """Die Lückenbreite richtet sich nach dem sichtbaren Formeltext, nicht nach dem LaTeX-Quelltext."""
    assert visible_length(r"$\frac{6}{10}$") == 3
    assert visible_length("Haus") == 4

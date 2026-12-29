"""Ankreuz-Wertung `scoring=` an `mc`/`checkgrid`: Schreibweisen, Prüfungen KL015-KL018, Manifest, Erwartungshorizont."""

from __future__ import annotations

import doctest

from blattwerk.core import answer_scoring, blatt_kern_answer_choice
from blattwerk.core.answer_scoring import SCORING_ALL_OR_NOTHING, SCORING_PER_BOX, SCORING_PER_BOX_PENALTY, normalize_scoring
from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.exam_expectation_horizon import build_expectation_horizon_html
from blattwerk.core.exam_manifest import build_exam_manifest_from_text

HEAD = "---\nTitel: Probe\n---\n\n"


def _task(body: str, points: int = 2) -> str:
    return f":::task points={points} afb=1\nKreuze an.\n:::\n\n{body}\n"


MC_OK = ":::mc scoring={value}\n- [x] A\n- [ ] B\n:::\n"
GRID = ":::checkgrid scoring=alles\ncolumns: [stimmt, stimmt nicht]\nrows:\n{rows}\n:::\n"


def _codes(text: str, document_type: str = "exam") -> list[str]:
    diagnostics = inspect_markdown_text(text, document_type=document_type).diagnostics
    return [d.code for d in diagnostics if d.code in {"KL015", "KL016", "KL017", "KL018", "OP002"}]


def test_doctests():
    assert doctest.testmod(answer_scoring).failed == 0
    assert doctest.testmod(blatt_kern_answer_choice).failed == 0


def test_spellings_map_to_one_key_each():
    assert {normalize_scoring(v) for v in ("alles", "ALL_OR_NOTHING")} == {SCORING_ALL_OR_NOTHING}
    assert {normalize_scoring(v) for v in ("je_kreuz", "je-kreuz", "per_box")} == {SCORING_PER_BOX}
    assert {normalize_scoring(v) for v in ("je_kreuz_mit_abzug", "per_box_penalty")} == {SCORING_PER_BOX_PENALTY}
    assert normalize_scoring("halb") is None


def test_valid_scoring_in_an_exam_is_quiet():
    assert _codes(HEAD + _task(MC_OK.format(value="je_kreuz"))) == []


def test_unknown_value_is_an_error_not_a_silent_default():
    text = HEAD + _task(MC_OK.format(value="halb"))
    diagnostics = [d for d in inspect_markdown_text(text, document_type="exam").diagnostics if d.code == "KL018"]
    assert [d.severity for d in diagnostics] == ["error"]
    assert "alles" in diagnostics[0].message and "je_kreuz_mit_abzug" in diagnostics[0].message
    assert "OP002" not in _codes(text)


def test_scoring_without_a_correct_answer_is_an_error_per_question():
    text = HEAD + _task(":::mc scoring=alles\nErste?\n- [ ] A\n- [ ] B\n\nZweite?\n- [x] C\n- [ ] D\n:::\n")
    diagnostics = [d for d in inspect_markdown_text(text, document_type="exam").diagnostics if d.code == "KL015"]
    assert [(d.severity, "Erste" in d.message) for d in diagnostics] == [("error", True)]


def test_true_false_mode_always_has_a_correct_box():
    assert _codes(HEAD + _task(":::mc tf=true scoring=alles correct=false\nDie Erde ist flach.\n:::\n")) == []


def test_checkgrid_rows_without_correct_stay_silently_ungraded():
    partly = GRID.format(rows="  - text: Eins\n    correct: 1\n  - text: Zwei")
    nothing = GRID.format(rows="  - text: Eins\n  - text: Zwei")
    assert _codes(HEAD + _task(partly)) == []
    assert _codes(HEAD + _task(nothing)) == ["KL015"]


def test_scoring_outside_an_exam_is_only_a_hint():
    text = HEAD + _task(MC_OK.format(value="halb"))
    diagnostics = [d for d in inspect_markdown_text(text, document_type="worksheet").diagnostics if d.code.startswith("KL01")]
    assert [(d.code, d.severity) for d in diagnostics] == [("KL016", "warning")]


def test_two_checkbox_blocks_of_one_task_must_agree():
    agreeing = HEAD + _task(MC_OK.format(value="alles") + "\n" + MC_OK.format(value="all_or_nothing"))
    mixed = HEAD + _task(MC_OK.format(value="alles") + "\n" + ":::mc\n- [x] A\n:::\n")
    assert _codes(agreeing) == []
    assert _codes(mixed) == ["KL017"]
    other_task = HEAD + _task(MC_OK.format(value="alles")) + "\n" + _task(":::mc\n- [x] A\n:::\n")
    assert _codes(other_task) == []


def test_manifest_carries_scoring_per_code_with_the_default():
    text = HEAD + _task(MC_OK.format(value="je_kreuz")) + "\n" + _task(":::mc\n- [x] A\n:::\n") + "\n" + _task(":::lines n=2\n:::\n")
    tasks = build_exam_manifest_from_text(text)["tasks"]
    assert [(t["code"], t["scoring"]) for t in tasks] == [("1", SCORING_PER_BOX), ("2", SCORING_PER_BOX_PENALTY), ("3", None)]


def test_manifest_assigns_scoring_to_the_subtask_of_the_block():
    text = HEAD + ":::task points=4 afb=1\nKreuze an.\n:::\n\n:::subtask points=2\nErst.\n:::\n\n:::lines n=1\n:::\n\n:::subtask points=2\nDann.\n:::\n\n" + MC_OK.format(value="alles")
    tasks = build_exam_manifest_from_text(text)["tasks"]
    assert [(t["code"], t["scoring"]) for t in tasks] == [("1A", None), ("1B", SCORING_ALL_OR_NOTHING)]


def test_expectation_horizon_names_the_scoring():
    html, _diagnostics = build_expectation_horizon_html(HEAD + _task(MC_OK.format(value="alles")))
    assert "Ankreuzen: alles oder nichts" in html
    plain, _ = build_expectation_horizon_html(HEAD + _task(":::lines n=1\n:::\n"))
    assert "Ankreuzen" not in plain

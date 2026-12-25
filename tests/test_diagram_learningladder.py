"""Tests für `:::learningladder` (Lernleiter) und ihre Aufgabenverweise."""

from __future__ import annotations

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.selfcheck_items import TASK_REF_LABELS_OPTION, annotate_selfcheck_task_references

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"
STEPS = "- Erweitern -> a\n- Gleichnamig\n  Nur Zähler addieren.\n- Ungleichnamig -> b"


def _codes(text: str) -> list[str]:
    """Validator-Codes eines Arbeitsblatts."""
    return [d.code for d in inspect_markdown_text(HEAD + text, document_type="worksheet").diagnostics]


def test_known_references_are_fine_unknown_is_tr001():
    """Verweise auf vorhandene ids sind ok, eine unbekannte id ist `TR001`."""
    tasks = ":::task id=a\nX\n:::\n:::task id=b\nY\n:::\n"
    assert not {"TR001", "LL001", "LL002"} & set(_codes(f":::learningladder\n{STEPS}\n:::\n{tasks}"))
    assert "TR001" in _codes(f":::learningladder\n- Stufe -> fehlt\n:::\n{tasks}")


def test_empty_and_too_many_steps():
    """Leer ergibt `LL001`, mehr als zehn Stufen `LL002`."""
    assert "LL001" in _codes(":::learningladder\n:::\n")
    assert "LL002" in _codes(":::learningladder\n" + "\n".join(f"- S{index}" for index in range(11)) + "\n:::\n")


def test_annotation_sets_task_numbers():
    """Die Annotation trägt die Aufgabennummern auch an der Lernleiter ein."""
    blocks = [
        ("learningladder", {}, STEPS),
        ("task", {"id": "a", "_auto_number": 1}, "X"),
        ("task", {"id": "b", "_auto_number": 2}, "Y"),
    ]
    options = annotate_selfcheck_task_references(blocks, "de")[0][1]
    assert options[TASK_REF_LABELS_OPTION] == ("1", "", "2")


def test_hardest_step_on_top_with_goal_and_hint():
    """Die letzte (schwierigste) Stufe steht oben, Ziel und Erklärung erscheinen."""
    html = render_diagram_block("learningladder", {"goal": "Brüche addieren", TASK_REF_LABELS_OPTION: ("1", "", "2")}, STEPS, include_solutions=False)
    assert html.index("Ungleichnamig") < html.index("Gleichnamig") < html.index("Erweitern")
    assert "Brüche addieren" in html and "Nur Zähler addieren." in html
    assert "→ 2" in html and html.count("ladder-check") == 3

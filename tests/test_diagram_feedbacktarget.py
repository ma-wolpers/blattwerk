"""Tests für `:::feedbacktarget` (Feedback-Zielscheibe)."""

from __future__ import annotations

import pytest

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"
CRITERIA = "Mitgearbeitet\nGeholfen\nZiel erreicht"


def _codes(content: str, options: str = "") -> list[str]:
    """Validator-Codes eines Dokuments mit genau dieser Zielscheibe."""
    text = f"{HEAD}:::feedbacktarget {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_valid_block_has_no_messages():
    """Drei Kriterien mit Standardringen ergeben keine Meldung des Blocks."""
    assert not [code for code in _codes(CRITERIA) if code.startswith("FT")]


def test_empty_block_warns():
    """Ohne Kriterien `FT001`."""
    assert "FT001" in _codes("")


@pytest.mark.parametrize("options", ["steps=1", "steps=11", "steps=viele", 'steps=3 levels="a, b"'])
def test_invalid_steps_or_levels_is_an_error(options):
    """Ringzahl außerhalb 2-10 oder Widerspruch zu `levels` ergibt `FT003`."""
    assert "FT003" in _codes(CRITERIA, options)


def test_too_many_criteria_and_single_criterion():
    """Mehr als 12 Kriterien sind `FT002`, eines allein `FT004`."""
    assert "FT002" in _codes("\n".join(f"K{index}" for index in range(13)))
    assert "FT004" in _codes("Nur eins")


def test_levels_set_rings_and_legend():
    """Ohne `steps` folgt die Ringzahl aus `levels`, die Namen stehen in der Legende."""
    html = render_diagram_block("feedbacktarget", {"levels": "nie, oft, immer"}, CRITERIA, include_solutions=False)
    assert "1 = nie" in html and "3 = immer" in html
    assert ">4<" not in html


def test_gap_criterion_hidden_in_worksheet():
    """`%` macht ein Kriterium im Arbeitsblatt zur Lücke, die Lösung zeigt es."""
    content = CRITERIA + "\n% Sauber dokumentiert"
    worksheet = render_diagram_block("feedbacktarget", {}, content, include_solutions=False)
    solution = render_diagram_block("feedbacktarget", {}, content, include_solutions=True)
    assert "diagram-gap" in worksheet and worksheet != solution
    assert "diagram-hidden" not in solution

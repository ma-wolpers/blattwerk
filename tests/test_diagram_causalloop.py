"""Tests für `:::causalloop` (Wirkungsgefüge)."""

from __future__ import annotations

import pytest

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_causalloop import _loop_marks, find_loops, parse

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"
MARKET = "Preis -> Nachfrage: -\nNachfrage -> Preis: +\nPreis -> Angebot: +\nAngebot -> Preis: -"


def _codes(content: str) -> list[str]:
    """Validator-Codes eines Dokuments mit genau diesem Wirkungsgefüge."""
    text = f"{HEAD}:::causalloop\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_minus_is_typeset_as_minus_sign():
    """`-` wird als echtes Minuszeichen gesetzt, `+` bleibt."""
    model, issues = parse("A -> B: -\nB -> A: +")
    assert not issues
    assert [edge.label.text for edge in model.edges] == ["−", "+"]


@pytest.mark.parametrize(("content", "code"), [("A - B: +", "CL002"), ("A -> B", "CL003"), ("A -> B: viel", "CL003"), ("", "CL001")])
def test_errors(content, code):
    """Ohne Pfeil `CL002`, ohne gültiges Zeichen `CL003`, leer `CL001`."""
    assert code in _codes(content)


def test_duplicate_warns_and_valid_is_quiet():
    """Doppelte Wirkung `CL004`; das Marktbeispiel ist ohne Meldung."""
    assert "CL004" in _codes("A -> B: +\nA -> B: -")
    assert not [code for code in _codes(MARKET) if code.startswith("CL")]


def test_loops_and_polarity():
    """Zwei Schleifen, beide mit einem − und damit ausgleichend; ohne − verstärkend."""
    model, _issues = parse(MARKET)
    assert sorted(map(tuple, find_loops(model))) == [("Preis", "Angebot"), ("Preis", "Nachfrage")]
    assert {cell.text for cell, _loop in _loop_marks(model)} == {"ausgleichend (−)"}
    growth, _issues = parse("Geburten -> Bevölkerung: +\nBevölkerung -> Geburten: +")
    assert [cell.text for cell, _loop in _loop_marks(growth)] == ["verstärkend (+)"]


def test_gap_sign_also_hides_loop_mark():
    """Ein Zeichen als Lücke macht auch die Schleifenmarke zur Lücke."""
    content = "A -> B: %{-}\nB -> A: +"
    worksheet = render_diagram_block("causalloop", {"loops": "true"}, content, include_solutions=False)
    solution = render_diagram_block("causalloop", {"loops": "true"}, content, include_solutions=True)
    assert "diagram-gap" in worksheet and worksheet != solution
    assert "ausgleichend" in solution and "diagram-hidden" not in solution

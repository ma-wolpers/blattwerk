"""Tests für `:::conceptcartoon` (Concept Cartoon)."""

from __future__ import annotations

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_conceptcartoon import parse

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str, options: str = 'statement="S"') -> list[str]:
    """Validator-Codes eines Dokuments mit genau diesem Concept Cartoon."""
    text = f"{HEAD}:::conceptcartoon {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_speakers():
    """Je Zeile Name und Meinung; ein Doppelpunkt in der Meinung bleibt erhalten."""
    speakers, issues = parse("Lea: Ja: sicher.\nTim: Nein.")
    assert not issues
    assert [(speaker.name, speaker.opinion.text) for speaker in speakers] == [("Lea", "Ja: sicher."), ("Tim", "Nein.")]


def test_messages():
    """Ohne Namen `CC002`, zu viele `CC003`, ohne Aussage `CC004`, leer `CC001`."""
    assert "CC002" in _codes("Ohne Doppelpunkt")
    assert "CC003" in _codes("\n".join(f"P{index}: M" for index in range(7)))
    assert "CC004" in _codes("Lea: Ja.", options="")
    assert "CC001" in _codes("")
    assert not [code for code in _codes("Lea: Ja.") if code.startswith("CC")]


def test_own_bubble_and_gap():
    """`own=true` ergänzt „Ich“; `%` macht eine Meinung zur Lücke."""
    worksheet = render_diagram_block("conceptcartoon", {"own": "true"}, "Lea: Ja.\n% Tim: Nein.", include_solutions=False)
    solution = render_diagram_block("conceptcartoon", {"own": "true"}, "Lea: Ja.\n% Tim: Nein.", include_solutions=True)
    assert "Ich" in worksheet and "cartoon-own" in worksheet
    assert "diagram-gap" in worksheet and worksheet != solution and "diagram-hidden" not in solution

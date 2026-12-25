"""Tests für `:::conceptmap` (Begriffsnetz) und die gemeinsamen Kantenteile."""

from __future__ import annotations

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_conceptmap import _choose_bend, parse
from blattwerk.core.diagram_route import Box

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str) -> list[str]:
    """Validator-Codes eines Dokuments mit genau diesem Begriffsnetz."""
    text = f"{HEAD}:::conceptmap\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_parse_nodes_and_labelled_edges():
    """Verbindungen mit Beschriftung und einzelne Begriffe."""
    model, issues = parse("Pflanze -> Sauerstoff: produziert\nSonne - Pflanze: Licht\nWasser")
    assert not issues
    assert list(model.nodes) == ["Pflanze", "Sauerstoff", "Sonne", "Wasser"]
    assert [(edge.directed, edge.label.text) for edge in model.edges] == [(True, "produziert"), (False, "Licht")]


def test_messages():
    """Syntaxfehler `CM002`, fehlende Beschriftung `CM003`, doppelte Verbindung `CM004`, leer `CM001`."""
    assert "CM002" in _codes("Nur: Doppelpunkt")
    assert "CM003" in _codes("A -> B")
    assert "CM004" in _codes("A -> B: x\nA -> B: y")
    assert "CM001" in _codes("")
    assert not [code for code in _codes("A -> B: x\nB - C: y") if code.startswith("CM")]


def test_edge_bends_around_a_box_in_between():
    """Liegt ein Kasten auf der Geraden, biegt die Kante aus; sonst bleibt sie gerade."""
    top, middle, bottom = Box(100, 0, 60, 20), Box(100, 60, 60, 20), Box(100, 120, 60, 20)
    assert _choose_bend(top, bottom, [top, middle, bottom], reverse=False) != 0.0
    assert _choose_bend(top, middle, [top, middle, bottom], reverse=False) == 0.0


def test_gap_label_hidden_in_worksheet():
    """`%{…}` macht eine Beschriftung zur Lücke, die Lösung zeigt sie."""
    content = "Sonne -> Pflanze: %{liefert Licht}"
    worksheet = render_diagram_block("conceptmap", {}, content, include_solutions=False)
    solution = render_diagram_block("conceptmap", {}, content, include_solutions=True)
    assert "diagram-gap" in worksheet and worksheet != solution
    assert "diagram-hidden" not in solution

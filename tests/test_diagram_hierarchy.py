"""Tests für `:::hierarchy` (Organigramm, Stammbaum, Taxonomie)."""

from __future__ import annotations

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_hierarchy import parse

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str) -> list[str]:
    """Validator-Codes eines Dokuments mit genau dieser Hierarchie."""
    text = f"{HEAD}:::hierarchy\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_indentation_builds_tree_and_pairs():
    """Einrückung ergibt Kinder, `A + B` ein Paar; gleiche Namen bleiben getrennt."""
    nodes, issues = parse("Oma + Opa\n  Kind\n    Enkel\n  Kind")
    assert not issues
    root, child, grandchild, second = nodes.values()
    assert [cell.text for cell in root.members] == ["Oma", "Opa"]
    assert root.children == [child.key, second.key] and child.children == [grandchild.key]


def test_messages():
    """Zweite Wurzel `HI003`, eingerückte Zeile ohne Eltern `HI002`, leer `HI001`."""
    assert "HI003" in _codes("A\nB")
    assert "HI002" in _codes("  A\nB")
    assert "HI001" in _codes("")
    assert not [code for code in _codes("A\n  B\n  C") if code.startswith("HI")]


def test_gap_box_hidden_in_worksheet():
    """`%` macht einen Kasten zur Lücke, die Lösung zeigt ihn."""
    content = "Wirbeltiere\n  Säugetiere\n  % Vögel"
    worksheet = render_diagram_block("hierarchy", {}, content, include_solutions=False)
    solution = render_diagram_block("hierarchy", {}, content, include_solutions=True)
    assert "diagram-gap" in worksheet and worksheet != solution
    assert "diagram-hidden" not in solution

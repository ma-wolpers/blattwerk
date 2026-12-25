"""Tests für `:::fishbone` (Fischgräte, Ishikawa)."""

from __future__ import annotations

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_fishbone import parse

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str, options: str = 'effect="W"') -> list[str]:
    """Validator-Codes eines Dokuments mit genau dieser Fischgräte."""
    text = f"{HEAD}:::fishbone {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_categories_and_causes():
    """Zeilen ohne Einrückung sind Kategorien, eingerückte ihre Ursachen."""
    categories, issues = parse("Licht\n  dunkel\n  Norden\nWasser")
    assert not issues
    assert [(category.cell.text, len(category.causes)) for category in categories] == [("Licht", 2), ("Wasser", 0)]


def test_messages():
    """Ursache ohne Kategorie `FB002`, zu viele Kategorien `FB003`, ohne Wirkung `FB004`, leer `FB001`."""
    assert "FB002" in _codes("  Ursache\nKategorie")
    assert "FB003" in _codes("\n".join(f"K{index}" for index in range(9)))
    assert "FB004" in _codes("Licht", options="")
    assert "FB001" in _codes("")
    assert not [code for code in _codes("Licht\n  dunkel") if code.startswith("FB")]


def test_gap_cause_and_effect_hidden_in_worksheet():
    """`%` macht eine Ursache zur Lücke, `effect="%{…}"` die Wirkung; die Lösung zeigt beides."""
    worksheet = render_diagram_block("fishbone", {"effect": "%{Wirkung}"}, "Licht\n  % dunkel", include_solutions=False)
    solution = render_diagram_block("fishbone", {"effect": "%{Wirkung}"}, "Licht\n  % dunkel", include_solutions=True)
    assert "diagram-gap" in worksheet and worksheet != solution
    assert "Wirkung" in solution and "dunkel" in solution and "diagram-hidden" not in solution

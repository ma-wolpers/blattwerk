"""Tests für `:::swot` und die Menügruppen der Diagrammblöcke (`family`)."""

from __future__ import annotations

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.block_insert_menu_families import BLOCK_INSERT_FAMILIES
from blattwerk.core.diagram_block_catalog import DIAGRAM_BLOCKS, DIAGRAM_FAMILIES, METHODS_FAMILY
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_swot import parse

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str, options: str = "") -> list[str]:
    """Validator-Codes eines Dokuments mit genau dieser SWOT-Analyse."""
    text = f"{HEAD}:::swot {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_parse_accepts_letters_and_german_titles():
    """`S:` und `Stärken:` landen im selben Feld, Groß-/Kleinschreibung egal."""
    model, issues = parse("S: a\nstärken: b\nT: c")
    assert [cell.text for cell in model.entries["S"]] == ["a", "b"]
    assert [cell.text for cell in model.entries["T"]] == ["c"] and not issues


def test_unknown_field_is_an_error_and_empty_block_is_a_template():
    """Falsches Kürzel `SW002`; ein leerer Block ist die Vorlage und wird nicht gemeldet."""
    assert "SW002" in _codes("X: etwas")
    assert not [code for code in _codes("") if code.startswith("SW")]
    html = render_diagram_block("swot", {}, "", include_solutions=False)
    assert html.count("field-cell") == 4 and "<li" not in html


def test_gap_and_height():
    """`%`-Eintrag ist im Arbeitsblatt eine Lücke; `height` setzt die Mindesthöhe."""
    worksheet = render_diagram_block("swot", {"height": "5cm"}, "% S: geheim", include_solutions=False)
    solution = render_diagram_block("swot", {"height": "5cm"}, "% S: geheim", include_solutions=True)
    assert "diagram-gap" in worksheet and worksheet != solution and "geheim" in solution
    assert "min-height:5cm" in worksheet


def test_every_family_is_a_menu_group_in_order():
    """Jeder Block nennt eine bekannte Gruppe; das Menü zeigt sie in `DIAGRAM_FAMILIES`-Reihenfolge."""
    assert {spec.family for spec in DIAGRAM_BLOCKS} <= set(DIAGRAM_FAMILIES)
    labels = [label for label, _entries in BLOCK_INSERT_FAMILIES]
    assert labels.index("Diagramme") + 1 == labels.index(METHODS_FAMILY)
    assert ("SWOT-Analyse", "swot", None) in dict(BLOCK_INSERT_FAMILIES)[METHODS_FAMILY]

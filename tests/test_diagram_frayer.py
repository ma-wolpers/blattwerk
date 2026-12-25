"""Tests für `:::frayer` und das gemeinsame Feldraster (`diagram_field_grid`)."""

from __future__ import annotations

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_frayer import parse

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str, options: str = 'term="Primzahl"') -> list[str]:
    """Validator-Codes eines Dokuments mit genau diesem Frayer-Modell."""
    text = f"{HEAD}:::frayer {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_parse_accepts_singular_and_plural():
    """`beispiel:` und `Beispiele:` landen im selben Feld."""
    model, issues = parse("beispiel: 2\nBeispiele: 3\ndefinition: zwei Teiler")
    assert [cell.text for cell in model.entries["beispiele"]] == ["2", "3"] and not issues


def test_codes():
    """Unbekanntes Feld `FY002`, fehlender Begriff `FY003`; leerer Block mit Begriff ist sauber."""
    assert "FY002" in _codes("farbe: rot")
    assert "FY003" in _codes("definition: x", options="")
    assert not [code for code in _codes("") if code.startswith("FY")]


def test_term_in_center_and_gaps():
    """Der Begriff liegt mittig; `%`-Einträge und ein Lücken-Begriff sind im Arbeitsblatt Lücken."""
    html = render_diagram_block("frayer", {"term": "Primzahl"}, "", include_solutions=False)
    assert "field-center" in html and "Primzahl" in html and html.count("field-cell") == 4
    worksheet = render_diagram_block("frayer", {"term": "%{Primzahl}"}, "% beispiele: 7", include_solutions=False)
    solution = render_diagram_block("frayer", {"term": "%{Primzahl}"}, "% beispiele: 7", include_solutions=True)
    assert worksheet.count("diagram-gap") >= 1 and worksheet != solution and "diagram-hidden" not in solution

"""Tests für `:::cycle` (Kreislauf)."""

from __future__ import annotations

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_cycle import MAX_STEPS, parse

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str, options: str = "") -> list[str]:
    """Validator-Codes eines Dokuments mit genau diesem Kreislauf."""
    text = f"{HEAD}:::cycle {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_parse_reads_one_step_per_line():
    """Jede Zeile ist ein Schritt, die Quellzeile bleibt für Meldungen erhalten."""
    steps, issues = parse("A\n\nB\nC")
    assert [step.text.text for step in steps] == ["A", "B", "C"]
    assert [step.line for step in steps] == [1, 3, 4]
    assert issues == []


def test_too_many_steps_is_an_error():
    """Mehr als `MAX_STEPS` Schritte ergeben `CY003`."""
    assert "CY003" in _codes("\n".join(f"S{i}" for i in range(MAX_STEPS + 1)))


def test_empty_and_single_step_warn():
    """Leerer Block `CY001`, ein einziger Schritt `CY002`; zwei Schritte sind sauber."""
    assert "CY001" in _codes("")
    assert "CY002" in _codes("Nur einer")
    assert not [code for code in _codes("A\nB") if code.startswith("CY")]


def test_gap_only_in_solution():
    """Eine `%`-Zeile ist im Arbeitsblatt eine platzhaltende Lücke und steht in der Lösung."""
    content = "Verdunstung\nKondensation\n% Versickerung"
    worksheet = render_diagram_block("cycle", {}, content, include_solutions=False)
    solution = render_diagram_block("cycle", {}, content, include_solutions=True)
    assert worksheet != solution and "diagram-gap" in worksheet
    assert "Versickerung" in solution and "diagram-hidden" not in solution
    assert worksheet.count("<path") == solution.count("<path") >= 3


def test_center_title_and_empty_render():
    """`center` steht in der Mitte; ein leerer Block rendert nichts."""
    html = render_diagram_block("cycle", {"center": "Wasserkreislauf"}, "A\nB\nC", include_solutions=False)
    assert "Wasserkreislauf" in html and "diagram-cycle" in html
    assert render_diagram_block("cycle", {}, "", include_solutions=False) == ""

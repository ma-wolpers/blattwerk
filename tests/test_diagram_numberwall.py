"""Tests für `:::numberwall` (Zahlenmauer)."""

from __future__ import annotations

from fractions import Fraction

import pytest

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_numberwall import parse, solve_wall

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str, options: str = "") -> list[str]:
    """Validator-Codes eines Dokuments mit genau dieser Zahlenmauer."""
    text = f"{HEAD}:::numberwall {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_solves_upwards_and_downwards():
    """Fehlende Steine folgen von unten nach oben und aus einem Stein darüber nach unten."""
    wall, issues = parse("?\n? ?\n%{7} ? 9\n3 4 ? 5")
    assert not issues
    values = solve_wall({}, wall).values
    assert values[(3, 2)] == 4 and values[(0, 0)] == 32


def test_product_wall():
    """`op=mal` multipliziert."""
    wall, _issues = parse("?\n2 3")
    assert solve_wall({"op": "mal"}, wall).values[(0, 0)] == Fraction(6)


@pytest.mark.parametrize(("content", "code"), [("10\n3 4", "ZM004"), ("?\n? ?\n? ? ?", "ZM005"), ("?\n3", "ZM003"), ("?\nx 3", "ZM002"), ("", "ZM001")])
def test_messages(content, code):
    """Widerspruch, nicht eindeutig, falsche Steinzahl, unlesbar, leer."""
    assert code in _codes(content)


def test_valid_wall_is_quiet():
    """Eine aufgehende Mauer ergibt keine Meldung."""
    assert not [code for code in _codes("7\n3 4") if code.startswith("ZM")]


def test_gap_brick_hidden_in_worksheet():
    """`?` und `%{…}` sind im Arbeitsblatt Lücken, die Lösung zeigt die Werte."""
    worksheet = render_diagram_block("numberwall", {}, "?\n3 %{4}", include_solutions=False)
    solution = render_diagram_block("numberwall", {}, "?\n3 %{4}", include_solutions=True)
    assert "diagram-gap" in worksheet and worksheet != solution
    assert ">7<" in solution and "diagram-hidden" not in solution

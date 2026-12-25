"""Tests für `:::pyramid` (Pyramide/Stufen)."""

from __future__ import annotations

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_pyramid import MAX_LEVELS, _band_bounds, _band_height, parse

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str, options: str = "") -> list[str]:
    """Validator-Codes eines Dokuments mit genau dieser Pyramide."""
    text = f"{HEAD}:::pyramid {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_parse_and_limits():
    """Eine Ebene je Zeile; zu viele Ebenen `PY002`, leer `PY001`, falsche Form ist ein Optionsfehler."""
    levels, issues = parse("Spitze\nMitte\nBasis")
    assert [level.text.text for level in levels] == ["Spitze", "Mitte", "Basis"] and not issues
    assert "PY002" in _codes("\n".join(f"E{i}" for i in range(MAX_LEVELS + 1)))
    assert "PY001" in _codes("")
    assert not [code for code in _codes("A\nB", "shape=stairs") if code.startswith("PY")]
    assert _codes("A\nB", "shape=kreis")


def test_long_apex_text_makes_band_taller_not_wider():
    """Ein langer Spitzentext vergrößert nur das oberste Band; die übrigen bleiben gleich hoch."""
    levels, _ = parse("Selbstverwirklichung als langer Text\nB\nC")
    band = _band_height(levels)
    bounds = _band_bounds(levels, band)
    assert bounds[1] > band
    assert bounds[2] - bounds[1] == bounds[3] - bounds[2] == band


def test_gap_and_shapes():
    """`%`-Ebene ist im Arbeitsblatt eine Lücke; beide Formen rendern, leer ergibt nichts."""
    for shape in ("pyramid", "stairs"):
        worksheet = render_diagram_block("pyramid", {"shape": shape}, "A\n% B", include_solutions=False)
        solution = render_diagram_block("pyramid", {"shape": shape}, "A\n% B", include_solutions=True)
        assert worksheet != solution and "diagram-gap" in worksheet and "diagram-hidden" not in solution
    assert render_diagram_block("pyramid", {}, "", include_solutions=False) == ""

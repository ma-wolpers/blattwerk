"""Tests für `:::learningmap` (Lernlandkarte)."""

from __future__ import annotations

import pytest

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_learningmap import _layout, parse

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str, options: str = "") -> list[str]:
    """Validator-Codes eines Dokuments mit genau dieser Lernlandkarte."""
    text = f"{HEAD}:::learningmap {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_branches_attach_to_previous_station():
    """Eingerückte Zeilen werden Abzweige der Station davor."""
    stations, issues = parse("A\n  A1\n  A2\nB")
    assert not issues
    assert [len(station.branches) for station in stations] == [2, 0]


@pytest.mark.parametrize("content", ["  Abzweig zuerst\nA", "A\n  A1\n    zu tief"])
def test_bad_indentation_is_lk002(content):
    """Abzweig ohne Station davor oder zu tief eingerückt ergibt `LK002`."""
    assert "LK002" in _codes(content)


def test_limits():
    """Leer `LK001`, zu viele Themen `LK003`, ungültiges `per_row` `LK004`."""
    assert "LK001" in _codes("")
    assert "LK003" in _codes("\n".join(f"T{index}" for index in range(25)))
    assert "LK004" in _codes("A\nB", "per_row=9")


def test_snake_layout_reverses_every_second_row():
    """Zweite Zeile läuft von rechts nach links."""
    stations, _issues = parse("\n".join("ABCDEF"))
    points, _height = _layout(stations, 3)
    assert points[0][0] < points[2][0]
    assert points[3][0] > points[5][0] and points[3][1] > points[0][1]


def test_gap_topic_hidden_in_worksheet():
    """`%` macht ein Thema im Arbeitsblatt zur Lücke, die Lösung zeigt es."""
    content = "Zahlen\n% Addieren\nTest"
    worksheet = render_diagram_block("learningmap", {}, content, include_solutions=False)
    solution = render_diagram_block("learningmap", {}, content, include_solutions=True)
    assert "diagram-gap" in worksheet and worksheet != solution
    assert "diagram-hidden" not in solution

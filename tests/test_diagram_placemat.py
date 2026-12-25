"""Tests für `:::placemat` und die Drehung von Beschriftungen."""

from __future__ import annotations

import pytest

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_placemat import _boundaries, _perimeter_point

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str, options: str = "") -> list[str]:
    """Validator-Codes eines Dokuments mit genau diesem Placemat."""
    text = f"{HEAD}:::placemat {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


@pytest.mark.parametrize("students", ["1", "7"])
def test_students_out_of_range_is_an_error(students):
    """Weniger als 2 oder mehr als 6 Personen ergibt `PM002`."""
    assert "PM002" in _codes("", f"students={students}")


def test_empty_block_is_a_template():
    """Ohne Inhalt keine Meldung des Blocks."""
    assert not [code for code in _codes("") if code.startswith("PM")]


def test_four_students_meet_the_corners():
    """Bei vier Personen liegen die Grenzen genau auf den Ecken des Rechtecks."""
    corners = {_perimeter_point(0, 0, 640, 300, fraction)[0] for fraction in _boundaries(4, 640, 300)}
    assert corners == {(0, 0), (640, 0), (640, 300), (0, 300)}


@pytest.mark.parametrize("count", [2, 3, 6])
def test_one_label_per_student_rotated(count):
    """Je Person eine Beschriftung, mindestens eine zum Rand gedreht."""
    html = render_diagram_block("placemat", {"students": str(count)}, "Auftrag", include_solutions=False)
    assert all(f"Person {index}" in html for index in range(1, count + 1))
    assert f"Person {count + 1}" not in html and "rotate(" in html

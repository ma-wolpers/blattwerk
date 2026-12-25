"""Tests für `:::solid` (Körpernetze und Schrägbilder)."""

from __future__ import annotations

import math
import re

import pytest

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_solid import PX_PER_CM, drawings, parse
from blattwerk.core.diagram_solid_geometry import _hidden_edges, triangle_apex

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str, options: str = "") -> list[str]:
    """Validator-Codes eines Dokuments mit genau diesem Block."""
    text = f"{HEAD}:::solid {options}\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_parse_all_solids():
    """Würfel wird zum Quader, Dezimalkomma geht, `%` verbirgt die Maße."""
    solids, issues = parse("würfel 2\nquader 4 x 3 × 2\nprisma dreieck 3 4 5 h=6\n% zylinder r=1,5 h=5")
    assert not issues
    assert [solid.kind for solid in solids] == ["cuboid", "cuboid", "prism", "cylinder"]
    assert solids[0].sizes == (2, 2, 2) and float(solids[3].sizes[0]) == 1.5 and solids[3].hidden


@pytest.mark.parametrize(("content", "code"), [("kugel r=2", "SO002"), ("quader 0 x 1 x 1", "SO002"), ("prisma dreieck 1 2 5 h=3", "SO003"), ("", "SO001")])
def test_errors(content, code):
    """Unlesbar, Maß 0, unmögliches Dreieck, leer."""
    assert code in _codes(content)


def test_too_wide_warns():
    """Breiter als 17 cm ergibt `SO004`; passend nicht."""
    assert "SO004" in _codes("quader 12 x 3 x 2", "view=net")
    assert not [code for code in _codes("quader 3 x 1,5 x 2") if code.startswith("SO")]


def test_true_scale():
    """Mit `scale=1cm` ist das Quadernetz l + 2b Zentimeter breit."""
    net = drawings({"view": "net"}, parse("quader 4 x 2 x 3")[0])[0]
    assert math.isclose(net.width, 8 * PX_PER_CM) and math.isclose(net.height, 10 * PX_PER_CM)
    half = drawings({"view": "net", "scale": "5mm"}, parse("quader 4 x 2 x 3")[0])[0]
    assert math.isclose(half.width, 4 * PX_PER_CM)


def test_hidden_edges_of_cuboid():
    """Im Kavalier-Schrägbild sind genau die drei Kanten an der hinteren unteren linken Ecke verdeckt."""
    vertices = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    faces = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [3, 2, 6, 7], [0, 3, 7, 4], [1, 2, 6, 5]]
    assert _hidden_edges(vertices, faces) == {frozenset((4, 5)), frozenset((4, 7)), frozenset((0, 4))}


def test_triangle_apex_right_angle():
    """3-4-5: Spitze über der linken Ecke in Höhe 3."""
    assert triangle_apex(3, 4, 5) == pytest.approx((0.0, 3.0))


def test_rows_are_separate_svgs_and_gaps():
    """Je Zeile ein SVG; `%` macht die Maße im Arbeitsblatt zu Lücken."""
    html = render_diagram_block("solid", {"view": "net"}, "quader 12 x 1 x 1\nquader 12 x 1 x 1", include_solutions=False)
    assert len(re.findall("<svg", html)) == 2
    worksheet = render_diagram_block("solid", {}, "% würfel 2", include_solutions=False)
    solution = render_diagram_block("solid", {}, "% würfel 2", include_solutions=True)
    assert "diagram-gap" in worksheet and "2 cm" in solution and "diagram-hidden" not in solution

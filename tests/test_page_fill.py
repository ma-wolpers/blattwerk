"""Schreibfelder mit `fill=page` (`page_fill_blocks`, Wachstum in `page_end_placement`).

Drei Ebenen:

* Nummerierung und Hülle (reines HTML).
* Messlogik mit synthetischen PDFs: wächst nur ohne Inhalt darunter, Pass-2-CSS rundet.
* Echtes Chromium (übersprungen ohne Browser): Feld endet am Satzspiegel, Linien und
  Kästchen auf ganzen Schritten, Inhalt darunter verhindert das Wachsen, Operatorenliste
  und Feld im selben Druck.
"""

from __future__ import annotations

from pathlib import Path

import fitz
import pytest

from blattwerk.core.blatt_kern_io_pdf import find_chromium_executable
from blattwerk.core.page_end_placement import SAFETY_PT, compute_fill_heights, page_end_style, usable_bottom
from blattwerk.core.page_end_probes import PROBE_KIND_FILL, content_area, probe_uri
from blattwerk.core.page_fill_blocks import PAGE_FILL_INDEX_KEY, annotate_page_fill_blocks, wrap_page_fill_html

A4 = (595.0, 842.0)


# -- Nummerierung und Hülle ------------------------------------------------------------


def test_only_write_fields_with_fill_page_are_numbered_in_document_order():
    blocks = [
        ("dots", {"fill": "page"}, ""),
        ("task", {"fill": "page"}, "x"),
        ("lines", {"rows": "3"}, ""),
        ("grid", {"fill": "Page"}, ""),
    ]
    result = annotate_page_fill_blocks(blocks)
    assert [options.get(PAGE_FILL_INDEX_KEY) for _type, options, _content in result] == [0, None, None, 1]
    assert PAGE_FILL_INDEX_KEY not in blocks[0][1]


def test_without_fill_blocks_list_is_returned_unchanged():
    blocks = [("dots", {"height": "4cm"}, "")]
    assert annotate_page_fill_blocks(blocks) is blocks


def test_wrapper_carries_id_and_both_probes():
    html = wrap_page_fill_html("<div class='answer dots'></div>", {PAGE_FILL_INDEX_KEY: 2})
    assert html.startswith("<div class='page-fill' id='page-fill-2'>")
    assert probe_uri(PROBE_KIND_FILL, 2, "top") in html and probe_uri(PROBE_KIND_FILL, 2, "bottom") in html


@pytest.mark.parametrize("answer_html, options", [("<div class='answer'></div>", {}), ("", {PAGE_FILL_INDEX_KEY: 0})])
def test_wrapper_needs_index_and_visible_field(answer_html, options):
    assert wrap_page_fill_html(answer_html, options) == answer_html


# -- Messlogik (synthetisch) -----------------------------------------------------------


def _doc_with_fill(top_y, bottom_y, texts=()):
    doc = fitz.open()
    page = doc.new_page(width=A4[0], height=A4[1])
    for y, text in texts:
        page.insert_text((60, y), text)
    for edge, y in (("top", top_y), ("bottom", bottom_y)):
        page.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(43, y, 552, y + 0.75), "uri": probe_uri(PROBE_KIND_FILL, 0, edge)})
    return doc


def test_last_field_on_page_grows_to_content_bottom():
    doc = _doc_with_fill(300, 420, texts=[(120, "Aufgabe 1")])
    inner_height = 420 - 300.75
    room = usable_bottom(doc[0], "a4_portrait", False) - 420.75 - SAFETY_PT
    assert compute_fill_heights(doc, "a4_portrait", False) == {0: pytest.approx(inner_height + room, abs=0.05)}


def test_field_with_content_below_keeps_its_height():
    doc = _doc_with_fill(300, 420, texts=[(120, "Aufgabe 1"), (500, "Aufgabe 2")])
    assert compute_fill_heights(doc, "a4_portrait", False) == {}


def test_pass2_style_rounds_down_to_field_step_with_plain_fallback():
    style = page_end_style({}, {3: 412.5})
    assert "#page-fill-3>.answer{min-height:412.5pt !important;" in style
    assert "min-height:round(down,412.5pt,var(--page-fill-step)) !important;" in style


# -- Integration (echtes Chromium) -----------------------------------------------------

needs_chromium = pytest.mark.skipif(find_chromium_executable() is None, reason="kein Chromium-Browser installiert")
HEAD = "---\ndocument_type: {dt}\nTitel: T\nFach: Mathe\nThema: X\n---\n"
TASK = ":::task\nAufgabe eins.\n:::\n"


def _build(tmp_path, body, document_type="worksheet"):
    from blattwerk.core.blatt_kern_io_build import build_worksheet

    suffix = ".kbw" if document_type == "exam" else ".abw"
    source = tmp_path / f"doc{suffix}"
    source.write_text(HEAD.format(dt=document_type) + body, encoding="utf-8")
    return Path(build_worksheet(str(source), str(tmp_path / "doc.pdf"), include_solutions=False, document_type=document_type))


def _lowest_drawing(pdf_path):
    """(Seitenzahl, unterste Zeichnungskante der letzten Seite im Satzspiegel, Wachstumsgrenze, Linkzahl)."""
    with fitz.open(pdf_path) as doc:
        page = doc[-1]
        area = content_area(page.rect, "a4_portrait", False)
        bottom = max(d["rect"].y1 for d in page.get_drawings() if d["rect"].y1 <= area.bottom + 5)
        return doc.page_count, bottom, usable_bottom(page, "a4_portrait", False), sum(len(p.get_links()) for p in doc)


@needs_chromium
@pytest.mark.parametrize("field", [":::dots height=4cm fill=page\n:::\n", ":::space height=3cm fill=page\n:::\n"])
def test_dots_and_space_end_at_content_bottom(tmp_path, field):
    pages, bottom, limit, links = _lowest_drawing(_build(tmp_path, TASK + field))
    assert pages == 1 and links == 0
    assert limit - SAFETY_PT - 1.5 <= bottom <= limit + 0.5


@needs_chromium
@pytest.mark.parametrize("field, step_pt", [(":::lines rows=3 fill=page\n:::\n", 20.0), (":::grid rows=4 fill=page\n:::\n", 14.2)])
def test_lines_and_grid_grow_by_whole_steps(tmp_path, field, step_pt):
    """Linien und Kästchen enden auf einer ganzen Linie bzw. Reihe, also höchstens einen Schritt vor dem Ende."""
    pages, bottom, limit, _links = _lowest_drawing(_build(tmp_path, TASK + field))
    assert pages == 1
    assert limit - SAFETY_PT - step_pt - 1.0 <= bottom <= limit + 0.5
    assert bottom > 600  # tatsächlich gewachsen (ohne fill: Feld endet weit oben)


@needs_chromium
def test_field_with_content_below_keeps_min_height(tmp_path):
    pages, bottom, _area, _links = _lowest_drawing(_build(tmp_path, TASK + ":::dots height=4cm fill=page\n:::\n:::task\nDarunter.\n:::\n"))
    assert pages == 1 and bottom < 400


@needs_chromium
def test_exam_closing_field_fills_page_next_to_operator_legend(tmp_path):
    """Operatorenliste oben, Abschlussfeld unten: beide im selben zweiten Druck, keine neue Seite."""
    body = (
        ":::operators scope=all:::\n\n--\n\n:::task points=2 afb=1\n!!Nenne!! zwei Beispiele.\n:::\n:::lines rows=3\n:::\n"
        ":::info\nWas möchtest du mir noch mitteilen?\n:::\n:::dots height=4cm fill=page\n:::\n"
    )
    pages, bottom, limit, links = _lowest_drawing(_build(tmp_path, body, document_type="exam"))
    assert pages == 1 and links == 0
    assert limit - SAFETY_PT - 1.5 <= bottom <= limit + 0.5


# -- Validator (AN056) -----------------------------------------------------------------


@pytest.mark.parametrize("document_type, expected", [("presentation", ["AN056"]), ("worksheet", []), ("exam", [])])
def test_fill_page_warns_only_where_slides_have_no_page_end(document_type, expected):
    from blattwerk.core.blatt_validator import inspect_markdown_text

    text = f"---\ndocument_type: {document_type}\nTitel: T\n---\n:::dots height=4cm fill=page\n:::\n"
    inspected = inspect_markdown_text(text, document_type=document_type)
    assert [d.code for d in inspected.diagnostics if d.code == "AN056"] == expected


def test_unknown_fill_value_is_reported():
    from blattwerk.core.blatt_validator import inspect_markdown_text

    text = "---\ndocument_type: worksheet\nTitel: T\n---\n:::lines rows=3 fill=seite\n:::\n"
    inspected = inspect_markdown_text(text, document_type="worksheet")
    assert "OP002" in [d.code for d in inspected.diagnostics]

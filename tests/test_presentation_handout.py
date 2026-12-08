"""Tests fuer `app/core/presentation_handout.py` (Handout-PDF, synthetische Folien)."""

from __future__ import annotations

import math

import fitz
import pytest

from app.core.presentation_handout import (
    HANDOUT_OFF,
    HANDOUT_OPTIONS,
    PAGE_MARGIN_PT,
    ensure_handout_request,
    handout_render_options,
    handout_tile_boxes,
    impose_handout,
)

SLIDE_W, SLIDE_H = 960.0, 540.0  # 16:9 (33.867 x 19.05 cm)
A4 = fitz.paper_rect("a4")


def _write_slides(path, count):
    with fitz.open() as doc:
        for index in range(count):
            page = doc.new_page(width=SLIDE_W, height=SLIDE_H)
            page.insert_text((80, 200), f"Inhalt Folie {index + 1}", fontsize=40)
        doc.save(path)


def test_options_are_one_two_four_six():
    assert HANDOUT_OPTIONS == (1, 2, 4, 6)
    assert HANDOUT_OFF == 1


@pytest.mark.parametrize("per_page", [2, 4, 6])
def test_impose_handout_packs_slides_onto_a4_portrait_pages(tmp_path, per_page):
    pdf = tmp_path / "praesentation.pdf"
    _write_slides(pdf, 5)

    pages = impose_handout(pdf, per_page)

    assert pages == math.ceil(5 / per_page)
    with fitz.open(pdf) as doc:
        assert doc.page_count == pages
        for page in doc:
            assert page.rect.width == pytest.approx(A4.width)
            assert page.rect.height == pytest.approx(A4.height)
        text = "".join(page.get_text() for page in doc)
    for number in range(1, 6):
        assert f"Inhalt Folie {number}" in text
    words = {word[4] for page in fitz.open(pdf) for word in page.get_text("words")}
    assert {"1", "2", "3", "4", "5"} <= words


def test_impose_handout_keeps_slide_order_on_page(tmp_path):
    pdf = tmp_path / "praesentation.pdf"
    _write_slides(pdf, 2)

    impose_handout(pdf, 2)

    with fitz.open(pdf) as doc:
        page = doc[0]
        first = page.search_for("Inhalt Folie 1")[0]
        second = page.search_for("Inhalt Folie 2")[0]
    assert first.y0 < second.y0


def test_impose_handout_off_leaves_file_untouched(tmp_path):
    pdf = tmp_path / "praesentation.pdf"
    _write_slides(pdf, 3)
    before = pdf.read_bytes()

    assert impose_handout(pdf, HANDOUT_OFF) == 0
    assert pdf.read_bytes() == before


@pytest.mark.parametrize("per_page", [2, 4, 6])
def test_tile_boxes_stay_inside_margins_and_keep_aspect_ratio(per_page):
    boxes = handout_tile_boxes((A4.width, A4.height), (SLIDE_W, SLIDE_H), per_page)

    assert len(boxes) == per_page
    for slide_box, number_box in boxes:
        x0, y0, x1, y1 = slide_box
        assert (x1 - x0) / (y1 - y0) == pytest.approx(SLIDE_W / SLIDE_H)
        assert x0 >= PAGE_MARGIN_PT - 1e-6 and y0 >= PAGE_MARGIN_PT - 1e-6
        assert x1 <= A4.width - PAGE_MARGIN_PT + 1e-6
        assert number_box[1] >= y1 and number_box[3] <= A4.height - PAGE_MARGIN_PT + 1e-6
    tops = [box[0][1] for box in boxes]
    assert tops == sorted(tops)


def test_render_options_force_clean_slides_only_when_active():
    assert handout_render_options(4, "both", False) == ("none", True)
    assert handout_render_options(HANDOUT_OFF, "before", False) == ("before", False)


@pytest.mark.parametrize(
    ("per_page", "document_type", "suffix"),
    [
        (3, "presentation", ".pdf"),
        (2, "worksheet", ".pdf"),
        (2, "presentation", ".html"),
    ],
)
def test_ensure_handout_request_rejects_invalid_combinations(per_page, document_type, suffix):
    with pytest.raises(ValueError):
        ensure_handout_request(per_page, document_type=document_type, output_suffix=suffix)


def test_ensure_handout_request_accepts_valid_and_off():
    ensure_handout_request(2, document_type="presentation", output_suffix=".PDF")
    ensure_handout_request(HANDOUT_OFF, document_type="worksheet", output_suffix=".html")

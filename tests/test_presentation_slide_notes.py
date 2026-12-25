"""Sprechernotizen: `%%Kommentare%%` je Folie (`presentation_slide_notes`) und ihr Weg ins PPTX.

Rendering-Seite über den echten Präsentationspfad (`render_html` mit
`slide_notes_out`), PPTX-Seite mit echtem python-pptx (`apply_speaker_notes`)
und über die Orchestrierung von `build_presentation_pptx` (Browser gemockt).
"""

from pathlib import Path

from pptx import Presentation

from blattwerk.core.blatt_kern_layout_render import render_html
from blattwerk.core.blatt_kern_pptx_export import build_presentation_pptx
from blattwerk.core.blatt_kern_pptx_export_editable import RenderableElement, SlideExtractionResult, TextRun
from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.build_requests import WorksheetDesignOptions
from blattwerk.core.inline_markup.spans import comment_texts
from blattwerk.core.pptx_speaker_notes import PPTX004_SPEAKER_NOTES_SKIPPED, apply_speaker_notes

_HEAD = "---\nTitel: Notizen\n---\n\n"


def _notes(body, **render_options):
    inspected = inspect_markdown_text(_HEAD + body, document_type="presentation")
    notes = []
    html = render_html(
        inspected.meta, inspected.blocks, document_type="presentation",
        page_format="presentation_16_9", slide_notes_out=notes, **render_options,
    )
    return notes, html


def test_comment_texts_trims_lines_and_skips_empty_and_unclosed():
    assert comment_texts("a %% eins %% b %%   %% c") == ["eins"]
    assert comment_texts("%% zwei\n   Zeilen %%") == ["zwei\nZeilen"]
    assert comment_texts("offen %% ohne Ende") == []


def test_each_slide_gets_its_own_comments_in_source_order():
    notes, html = _notes(
        ":::info\nErste Folie %%Inline-Tipp%%\n:::\n%% Notiz eins %%\n\n"
        "--!\n:::info\nZweite Folie\n:::\n\n"
        "--!\n%% Notiz drei %%\n:::info\nDritte\n:::\n"
    )

    assert notes == ["Inline-Tipp\nNotiz eins", "", "Notiz drei"]
    assert html.count("class='ab-slide'") == 3
    assert "Notiz eins" not in html and "Inline-Tipp" not in html


def test_step_slides_all_show_the_notes_of_the_whole_logical_slide():
    body = ":::info\nSchritt 1 %%vorne%%\n:::\n-+\n:::info\nSchritt 2\n:::\n%%hinten%%\n"

    notes, _html = _notes(body)
    merged, _html = _notes(body, presentation_ignore_framebreaks=True)

    assert notes == ["vorne\nhinten", "vorne\nhinten"]
    assert merged == ["vorne\nhinten"]


def test_comment_only_slide_moves_its_notes_to_the_next_slide():
    notes, _html = _notes(":::info\nA\n:::\n--!\n%% gehört zu B %%\n--!\n:::info\nB\n:::\n")

    assert notes == ["", "gehört zu B"]


def test_black_screens_get_empty_notes_in_dom_order():
    notes, html = _notes(":::info\nA %%x%%\n:::\n", black_screen_mode="both")

    assert notes == ["", "x", ""]
    assert html.count("<section class='ab-slide ab-slide-black'>") == 2


def test_apply_speaker_notes_writes_notes_slides():
    prs = Presentation()
    for _ in range(3):
        prs.slides.add_slide(prs.slide_layouts[6])

    written = apply_speaker_notes(prs.slides, ["eins", "", "drei\nzwei Zeilen"])

    assert written == 2
    assert prs.slides[0].notes_slide.notes_text_frame.text == "eins"
    assert not prs.slides[1].has_notes_slide
    assert prs.slides[2].notes_slide.notes_text_frame.text == "drei\nzwei Zeilen"


def test_apply_speaker_notes_skips_everything_on_count_mismatch():
    prs = Presentation()
    for _ in range(3):
        prs.slides.add_slide(prs.slide_layouts[6])
    diagnostics = []

    assert apply_speaker_notes(prs.slides, ["a", "b"], diagnostics) == 0
    assert [d.code for d in diagnostics] == [PPTX004_SPEAKER_NOTES_SKIPPED]
    assert not any(slide.has_notes_slide for slide in prs.slides)

    silent = []
    apply_speaker_notes(prs.slides, ["", ""], silent)
    assert silent == []


def _fill_notes(notes):
    def _fake_build(request):
        request.slide_notes_out.extend(notes)

    return _fake_build


def test_editable_pptx_export_carries_notes(tmp_path, monkeypatch):
    monkeypatch.setattr("blattwerk.core.blatt_kern_pptx_export.build_worksheet_from_request", _fill_notes(["Hallo", ""]))
    element = RenderableElement(
        kind="text", left_emu=0, top_emu=0, width_emu=100_000, height_emu=100_000, align="left",
        runs=[TextRun(text="T", font_size_pt=12.0, bold=False, italic=False, color_rgb=(0, 0, 0))],
    )
    monkeypatch.setattr(
        "blattwerk.core.blatt_kern_pptx_export.extract_slide_elements",
        lambda *_a, **_k: [SlideExtractionResult(elements=[element]) for _ in range(2)],
    )
    out = tmp_path / "out.pptx"

    build_presentation_pptx(
        Path("unused.pbw"), out, design=WorksheetDesignOptions("indigo", "segoe", "normal"), editable=True,
    )

    slides = list(Presentation(str(out)).slides)
    assert slides[0].notes_slide.notes_text_frame.text == "Hallo"
    assert not slides[1].has_notes_slide


def test_raster_pptx_export_carries_notes(tmp_path, monkeypatch):
    from PIL import Image

    monkeypatch.setattr("blattwerk.core.blatt_kern_pptx_export.build_worksheet_from_request", _fill_notes(["", "Raster"]))
    monkeypatch.setattr(
        "blattwerk.core.blatt_kern_pptx_export.rasterize_pdf",
        lambda *_a, **_k: [Image.new("RGB", (16, 9), "white") for _ in range(2)],
    )
    out = tmp_path / "out.pptx"

    build_presentation_pptx(Path("unused.pbw"), out, design=WorksheetDesignOptions("indigo", "segoe", "normal"))

    slides = list(Presentation(str(out)).slides)
    assert not slides[0].has_notes_slide
    assert slides[1].notes_slide.notes_text_frame.text == "Raster"

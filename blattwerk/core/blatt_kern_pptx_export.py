"""PPTX export: two rendering paths.

`build_presentation_pptx(..., editable=False)` (default) renders each
presentation slide as an image and packages them into a python-pptx
presentation -- the original, always-available raster path
(`_build_presentation_pptx_raster`).

`build_presentation_pptx(..., editable=True)` attempts the experimental
editable export instead (`blatt_kern_pptx_export_editable.py`): real
PowerPoint text boxes for supported text, individual cropped image shapes
for everything else, per the support matrix documented there. It degrades
gracefully in two stages -- see that module's docstring for the full A/B/C
model:

- Stage A/B (editable pipeline started successfully): per-slide, either
  real shapes (`build_editable_slide`) or -- if that one slide's
  extraction hit a recoverable Playwright error -- a single-slide raster
  fallback (`SlideExtractionResult.raster_image_bytes`), reported via a
  `PPTX001` diagnostic.
- Stage C (the editable pipeline couldn't even start -- no Playwright, no
  browser, launch/navigation failure): falls through to
  `_build_presentation_pptx_raster` entirely, reported via a `PPTX002`
  diagnostic.

A fallback is never silent: every `PPTX001`/`PPTX002` lands in
`diagnostics_out` (surfaced to the user via
`blatt_ui_export.py::_show_compile_overflow_warnings`, whose code filter
was extended to include them -- see that function).
"""

from __future__ import annotations

import io
from pathlib import Path

from ..styles.blatt_styles import page_size_cm
from .blatt_kern_pptx_export_editable import EditableExportUnavailable, extract_slide_elements
from .blatt_validator_types import BuildDiagnostic
from .pptx_font_hint import bundled_font_hint
from .pptx_speaker_notes import apply_speaker_notes
from .build_requests import WorksheetBuildRequest, build_worksheet_from_request
from .core_files import core_files
from .document_type_registry import DOCUMENT_TYPE_PRESENTATION
from .pdf_raster import rasterize_pdf, temp_pdf_path


# 1 cm = 360000 EMU (English Metric Units, the unit python-pptx uses)
_CM_TO_EMU = 360_000


def _cm_to_emu(value_cm: float) -> int:
    return round(value_cm * _CM_TO_EMU)


def _slide_size_emu(page_format: str) -> tuple[int, int]:
    """Return the slide size in EMU for a known page format.

    The size comes from `PAGE_LAYOUTS` via `blatt_styles.page_size_cm` -- the
    same source as the printed PDF, so PPTX and PDF can never disagree. An
    unknown format raises (`ValueError`) instead of silently falling back.
    """
    width_cm, height_cm = page_size_cm(page_format)
    return _cm_to_emu(width_cm), _cm_to_emu(height_cm)


def build_presentation_pptx(
    input_path: Path,
    output_path: Path,
    page_format: str = "presentation_16_9",
    print_profile: str = "standard",
    design=None,
    include_solutions: bool = False,
    black_screen_mode: str = "none",
    presentation_section_separator: str = "dot",
    presentation_hide_future_sections: bool = False,
    presentation_ignore_framebreaks: bool = False,
    metadata_defaults: dict | None = None,
    diagnostics_out=None,
    copyright_text_override: str | None = None,
    render_dpi: int = 200,
    editable: bool = False,
) -> Path:
    """Writes a .pptx file for the given presentation document; returns the path written.

    The file is built in memory and published through ``core_files().publish_export``
    (setting „Gesperrte Zieldatei“), so the returned path can be the alternate name.

    `editable=True` attempts the experimental editable export first and
    falls back to the raster path on any Stage-C condition (see module
    docstring) -- `editable=False` (default) goes straight to the raster
    path, unchanged from before this parameter existed.
    """

    build_kwargs = dict(
        input_path=input_path,
        page_format=page_format,
        print_profile=print_profile,
        design=design,
        include_solutions=include_solutions,
        black_screen_mode=black_screen_mode,
        presentation_section_separator=presentation_section_separator,
        presentation_hide_future_sections=presentation_hide_future_sections,
        presentation_ignore_framebreaks=presentation_ignore_framebreaks,
        metadata_defaults=metadata_defaults,
        copyright_text_override=copyright_text_override,
    )

    if editable:
        try:
            return _build_presentation_pptx_editable(
                output_path=output_path, diagnostics_out=diagnostics_out, **build_kwargs
            )
        except EditableExportUnavailable as exc:
            if diagnostics_out is not None:
                diagnostics_out.append(
                    BuildDiagnostic(
                        code="PPTX002",
                        message=(
                            f"Editierbarer PPTX-Export nicht möglich ({exc}) -- "
                            "vollständiges Bild-PPTX wurde stattdessen erstellt."
                        ),
                        severity="warning",
                    )
                )
            # Falls through to the raster path below -- Stage C.

    return _build_presentation_pptx_raster(
        output_path=output_path, diagnostics_out=diagnostics_out, render_dpi=render_dpi, **build_kwargs
    )


def _render_presentation_source(output_path: Path, diagnostics_out, build_kwargs: dict) -> list[str]:
    """Rendert die Präsentation über die normale Pipeline nach ``output_path`` (HTML oder PDF).

    Die eine Stelle, an der beide PPTX-Wege ihren `WorksheetBuildRequest`
    bauen; sie unterscheiden sich nur im Zwischenformat (editierbar: HTML,
    Raster: PDF).

    Args:
        output_path: temporäre ``.html``- oder ``.pdf``-Datei.
        diagnostics_out: Diagnoseliste des Exports (wird weitergereicht).
        build_kwargs: die Render-Optionen aus `build_presentation_pptx`
            (Feldnamen von `WorksheetBuildRequest`).

    Returns:
        Sprechernotizen je gerenderter Folie (``slide_notes_out``,
        `presentation_slide_notes`), für `apply_speaker_notes`.
    """
    slide_notes: list[str] = []
    request_kwargs = {**build_kwargs, "metadata_defaults": build_kwargs.get("metadata_defaults") or {}}
    build_worksheet_from_request(
        WorksheetBuildRequest(
            output_path=output_path,
            diagnostics_out=diagnostics_out,
            slide_notes_out=slide_notes,
            document_type=DOCUMENT_TYPE_PRESENTATION,
            **request_kwargs,
        )
    )
    return slide_notes


def _build_presentation_pptx_editable(*, output_path: Path, diagnostics_out, **build_kwargs) -> Path:
    """Stage A/B: real text-box/image-shape export via
    `blatt_kern_pptx_export_editable.py`. Raises
    `EditableExportUnavailable` (Stage C trigger) if the pipeline can't
    even start -- callers handle that by falling back to the raster path,
    this function itself never does.

    `build_kwargs` sind die Render-Optionen aus `build_presentation_pptx`
    (siehe `_render_presentation_source`). Jede PPTX-Folie entspricht genau
    einer ``.ab-slide``-Section, die Sprechernotizen passen also immer
    (`apply_speaker_notes`).
    """

    try:
        from pptx import Presentation
        from pptx.util import Emu
    except ImportError as exc:
        raise RuntimeError(
            "python-pptx ist nicht installiert. Installiere es mit: pip install python-pptx"
        ) from exc

    slide_width_emu, slide_height_emu = _slide_size_emu(build_kwargs["page_format"])

    with core_files().scratch_dir("blattwerk-pptx-") as temp_dir:
        temp_html_path = temp_dir / "praesentation.html"
        slide_notes = _render_presentation_source(temp_html_path, diagnostics_out, build_kwargs)
        results = extract_slide_elements(temp_html_path, slide_width_emu, slide_height_emu)

    if not results:
        raise ValueError("Das Dokument hat keine Folien – PPTX kann nicht erstellt werden.")

    prs = Presentation()
    prs.slide_width = Emu(slide_width_emu)
    prs.slide_height = Emu(slide_height_emu)
    blank_layout = prs.slide_layouts[6]

    for slide_index, result in enumerate(results):
        slide = prs.slides.add_slide(blank_layout)
        if result.elements is not None:
            build_editable_slide(slide, result.elements)
            continue

        # Stage B: this one slide couldn't be extracted -- rasterize just
        # it, the rest of the presentation stays editable.
        buf = io.BytesIO(result.raster_image_bytes or b"")
        if buf.getbuffer().nbytes:
            slide.shapes.add_picture(
                buf, left=Emu(0), top=Emu(0), width=Emu(slide_width_emu), height=Emu(slide_height_emu)
            )
        if diagnostics_out is not None:
            diagnostics_out.append(
                BuildDiagnostic(
                    code="PPTX001",
                    message=(
                        f"Folie {slide_index + 1} als Bild eingebettet (Grund: {result.raster_reason}) "
                        "-- Text auf dieser Folie ist nicht editierbar."
                    ),
                    severity="warning",
                )
            )

    apply_speaker_notes(prs.slides, slide_notes, diagnostics_out)
    font_hint = bundled_font_hint(results)
    if font_hint is not None and diagnostics_out is not None:
        diagnostics_out.append(font_hint)
    return _publish_presentation(prs, output_path)


def _publish_presentation(prs, output_path: Path) -> Path:
    """Save *prs* into memory and publish it on *output_path*; returns the path written.

    Raises:
        CoreFileLockedError: the target stays locked under „Fehler melden“.
        CoreFileError: it cannot be written for another reason.
    """
    buffer = io.BytesIO()
    prs.save(buffer)
    return core_files().publish_export(output_path, buffer.getvalue(), kind="pptx")


def build_editable_slide(slide, elements) -> None:
    """Adds `elements` (a `list[RenderableElement]`, already EMU-positioned
    by `blatt_kern_pptx_export_editable.py`) to an existing (blank)
    python-pptx `slide` as text boxes, pictures and tables -- pure
    `python-pptx` construction, no DOM/browser logic. Shapes are added in
    the order `elements` is given in (document order, from extraction),
    which approximates normal non-overlapping CSS document-flow stacking;
    no stronger z-index/stacking guarantee is made (see the editable-export
    module's support matrix).

    `kind="table"` (B4) uses `python-pptx`'s `shapes.add_table(...)` --
    column widths/row heights come straight from `TableData` (already
    EMU-scaled), each `TableCell`'s text/alignment/bold/background is
    applied to its GRID ORIGIN cell, and cells with `row_span`/`col_span`
    > 1 are merged via `.merge()` afterwards. `TableCell.text` is flat
    (no inline-run list, unlike `element.runs` for `kind="text"` -- see
    `TableCell`'s docstring for why).
    """

    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_AUTO_SIZE, PP_ALIGN
    from pptx.util import Emu, Pt

    align_map = {
        "left": PP_ALIGN.LEFT,
        "center": PP_ALIGN.CENTER,
        "right": PP_ALIGN.RIGHT,
        "justify": PP_ALIGN.JUSTIFY,
    }

    for element in elements:
        if element.kind == "image":
            if not element.image_bytes:
                continue
            slide.shapes.add_picture(
                io.BytesIO(element.image_bytes),
                left=Emu(element.left_emu),
                top=Emu(element.top_emu),
                width=Emu(element.width_emu),
                height=Emu(element.height_emu),
            )
            continue

        if element.kind == "table":
            table_data = element.table
            if table_data and table_data.cells:
                graphic_frame = slide.shapes.add_table(
                    table_data.rows,
                    table_data.cols,
                    Emu(element.left_emu),
                    Emu(element.top_emu),
                    Emu(element.width_emu),
                    Emu(element.height_emu),
                )
                pptx_table = graphic_frame.table
                for column_index, column_width_emu in enumerate(table_data.column_widths_emu):
                    pptx_table.columns[column_index].width = Emu(column_width_emu)
                for row_index, row_height_emu in enumerate(table_data.row_heights_emu):
                    pptx_table.rows[row_index].height = Emu(row_height_emu)
                # Text/formatting/fill are set on the merge ORIGIN cell
                # (its own row/col) BEFORE calling `.merge()` -- python-pptx
                # exposes every cell within a merged span as the same
                # underlying `_Cell`, so writing to the origin is enough
                # and merging last avoids writing into an already-merged,
                # non-origin cell.
                for cell_data in table_data.cells:
                    pptx_cell = pptx_table.cell(cell_data.row, cell_data.col)
                    pptx_cell.text_frame.text = cell_data.text
                    paragraph = pptx_cell.text_frame.paragraphs[0]
                    paragraph.alignment = align_map.get(cell_data.align, PP_ALIGN.LEFT)
                    if paragraph.runs:
                        paragraph.runs[0].font.bold = cell_data.bold
                    if cell_data.background_rgb:
                        pptx_cell.fill.solid()
                        pptx_cell.fill.fore_color.rgb = RGBColor(*cell_data.background_rgb)
                    if cell_data.row_span > 1 or cell_data.col_span > 1:
                        other_cell = pptx_table.cell(
                            cell_data.row + cell_data.row_span - 1, cell_data.col + cell_data.col_span - 1
                        )
                        pptx_cell.merge(other_cell)
            continue

        if not element.runs:
            continue
        textbox = slide.shapes.add_textbox(
            Emu(element.left_emu), Emu(element.top_emu), Emu(element.width_emu), Emu(element.height_emu)
        )
        text_frame = textbox.text_frame
        text_frame.word_wrap = True
        text_frame.auto_size = MSO_AUTO_SIZE.NONE
        text_frame.margin_left = 0
        text_frame.margin_right = 0
        text_frame.margin_top = 0
        text_frame.margin_bottom = 0
        paragraph = text_frame.paragraphs[0]
        paragraph.alignment = align_map.get(element.align, PP_ALIGN.LEFT)
        # One `add_run()` per `TextRun` -- python-pptx supports multiple
        # runs per paragraph unrestricted; a plain, unformatted paragraph
        # is simply a one-run list, no special-casing needed here.
        for text_run in element.runs:
            run = paragraph.add_run()
            run.text = text_run.text
            run.font.size = Pt(text_run.font_size_pt)
            run.font.bold = text_run.bold
            run.font.italic = text_run.italic
            run.font.color.rgb = RGBColor(*text_run.color_rgb)
            if text_run.font_name:
                run.font.name = text_run.font_name


def _build_presentation_pptx_raster(*, output_path: Path, diagnostics_out, render_dpi: int, **build_kwargs) -> Path:
    """Stage C / default path: render every page of the document to an
    image and write a .pptx file. Each rendered page becomes one slide --
    the slide dimensions match the chosen page_format so the images fill
    the slides exactly without borders. This is what `editable=False`
    (the default) always runs, and what `editable=True` falls back to.

    `build_kwargs` sind die Render-Optionen aus `build_presentation_pptx`
    (siehe `_render_presentation_source`). Sprechernotizen kommen dazu, solange
    PDF-Seiten und Folien 1:1 passen (`apply_speaker_notes`, sonst `PPTX004`).
    """

    try:
        from pptx import Presentation
        from pptx.util import Emu
    except ImportError as exc:
        raise RuntimeError(
            "python-pptx ist nicht installiert. "
            "Installiere es mit: pip install python-pptx"
        ) from exc

    # 1. Render to a temporary PDF via the normal pipeline
    with temp_pdf_path() as pdf_path:
        slide_notes = _render_presentation_source(pdf_path, diagnostics_out, build_kwargs)

        # 2. Convert each PDF page to a PIL image
        slide_images = rasterize_pdf(pdf_path, render_dpi)

    if not slide_images:
        raise ValueError("Das Dokument hat keine Seiten – PPTX kann nicht erstellt werden.")

    # 3. Build the PPTX
    slide_width_emu, slide_height_emu = _slide_size_emu(build_kwargs["page_format"])

    prs = Presentation()
    prs.slide_width = Emu(slide_width_emu)
    prs.slide_height = Emu(slide_height_emu)

    blank_layout = prs.slide_layouts[6]  # completely blank layout

    for img in slide_images:
        slide = prs.slides.add_slide(blank_layout)

        # Save image to an in-memory buffer
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        # Fill entire slide with the image
        slide.shapes.add_picture(
            buf,
            left=Emu(0),
            top=Emu(0),
            width=Emu(slide_width_emu),
            height=Emu(slide_height_emu),
        )

    apply_speaker_notes(prs.slides, slide_notes, diagnostics_out)
    return _publish_presentation(prs, output_path)

"""Worksheet/help-card build orchestration helpers."""

from __future__ import annotations

from pathlib import Path
import re

from .core_files import core_files
from .export_path_guardrails import validate_export_output_path
from .blatt_kern_io_html import absolutize_local_image_sources, apply_image_size_options
from .blatt_kern_io_pdf import write_pdf_from_html
from .export_staging import html_export_bytes, staged_export
from .page_end_placement import write_pdf_with_page_end_layout
from .pdf_documents import open_pdf
from .pdf_running_elements import annotate_pdf_running_elements
from .print_map import PrintMapRecorder
from .render_job import stage
from .render_stages import (
    STAGE_APPENDIX,
    STAGE_HANDOUT,
    STAGE_HTML,
    STAGE_STAMP,
    STAGE_VALIDATE,
    STAGE_WORD_NOTES,
)
from .presentation_handout import HANDOUT_OFF, ensure_handout_request, handout_black_screen_mode, impose_handout
from .blatt_kern_help_render import collect_help_blocks
from .help_card_pages import render_help_cards_print_html
from .help_cards_appendix import HELP_APPENDIX_NONE, append_help_cards_appendix, ensure_help_appendix_request
from .blatt_kern_layout_render import render_html
from .blatt_kern_shared import get_copyright_text, is_hole_punch_layout_enabled
from .document_language import resolve_document_language
from .document_type_registry import has_slide_layout, solutions_renderable
from .word_note_pdf_check import append_word_note_placement_warnings
from .selfcheck_bw_warning import append_bw_ampel_warnings
from .blatt_validator import (
    BuildDiagnostic,
    InspectedDocument,
    has_blocking_diagnostics,
    inspect_markdown_document,
    inspect_markdown_text,
    summarize_blocking_diagnostics,
)


_PRESENTATION_SLIDE_SECTION_RE = re.compile(r"<section class='ab-slide(?:\s|')")


def _count_expected_presentation_pages_from_html(html: str) -> int:
    """Count rendered slide sections in presentation HTML."""

    return len(_PRESENTATION_SLIDE_SECTION_RE.findall(str(html or "")))


def _append_presentation_overflow_warning(
    *,
    diagnostics_out,
    html: str,
    pdf_path: Path,
):
    """Append PT002 warning when rendered PDF overflows expected presentation pages."""

    if diagnostics_out is None:
        return

    expected_pages = _count_expected_presentation_pages_from_html(html)
    if expected_pages <= 0:
        return

    try:
        with open_pdf(pdf_path) as doc:
            rendered_pages = len(doc)
    except Exception:
        return

    if rendered_pages <= expected_pages:
        return

    diagnostics_out.append(
        BuildDiagnostic(
            code="PT002",
            message=(
                "Präsentations-Overflow erkannt: Die gerenderte PDF hat "
                f"{rendered_pages} Seite(n), erwartet waren {expected_pages} Folie(n). "
                "Mindestens eine Folie ist vertikal überfüllt."
            ),
            severity="warning",
        )
    )


def _raise_on_blocking_diagnostics(diagnostics):
    if not has_blocking_diagnostics(diagnostics):
        return
    summary = summarize_blocking_diagnostics(diagnostics)
    raise ValueError(f"Dokument enthält kritische Fehler und kann nicht gebaut werden:\n{summary}")


def _merge_metadata_defaults(meta: dict[str, object], metadata_defaults: dict[str, str] | None):
    """Merge default metadata values into parsed frontmatter when fields are missing."""

    if not metadata_defaults:
        return dict(meta)

    merged = dict(meta)
    for key, value in metadata_defaults.items():
        text = str(value or "").strip()
        if not text:
            continue
        existing = str(merged.get(key, "") or "").strip()
        if not existing:
            merged[key] = text
    return merged


def build_worksheet(
    md_path,
    out_path,
    include_solutions=False,
    page_format="a4_portrait",
    print_profile="standard",
    color_profile="indigo",
    font_profile="segoe",
    font_size_profile="normal",
    tint=True,
    diagnostics_out=None,
    block_on_critical=True,
    metadata_defaults=None,
    copyright_text_override=None,
    black_screen_mode="none",
    presentation_section_separator="dot",
    presentation_hide_future_sections=False,
    presentation_ignore_framebreaks=False,
    computation_cache=None,
    document_type="worksheet",
    help_appendix=HELP_APPENDIX_NONE,
    presentation_handout=HANDOUT_OFF,
    slide_notes_out=None,
):
    """Erstellt aus einer Markdown-Datei eine HTML- oder PDF-Ausgabe.

    `slide_notes_out`: optionale Ausgabeliste für Präsentationen, die pro
    gerenderter Folie (DOM-Reihenfolge, Black-Screens ``""``) die
    Sprechernotiz aus den `%%Kommentaren%%` aufnimmt -- genutzt vom
    PPTX-Export (`pptx_speaker_notes`). Ändert die Ausgabe selbst nicht.

    `presentation_handout` (`presentation_handout.HANDOUT_OPTIONS`): mehr als 1
    setzt die gedruckten Folien auf der Staging-Arbeitsdatei zu 2/4/6 pro
    A4-Seite zusammen (`impose_handout`, Ausrichtung je Stufe aus
    `HANDOUT_LAYOUTS`). Black-Screens entfallen dafür unabhängig von
    `black_screen_mode` (`handout_black_screen_mode`); schrittweise Folien
    folgen weiter `presentation_ignore_framebreaks`.
    Nur Präsentationen und PDF; sonst `ValueError` vor jedem Rendering.

    `help_appendix` (`help_cards_appendix.HELP_APPENDIX_*`): hängt die
    sichtbaren Lernhilfen hinter die Arbeitsblattseiten -- auf der
    Staging-Arbeitsdatei, nach Kopf-/Fußzeile, mit dem schon geparsten
    Dokument. Nur PDF und nur Typen mit `help_appendix_supported`; sonst
    `ValueError` vor jedem Rendering.

    Das Ziel wird *vor* Validierung und Rendering geprüft (Einstellung „Gesperrte Zieldatei“, `core_files().prepare_export_target`) -
    eine gesperrte Ziel-PDF scheitert sofort bzw. weicht auf
    ``(neu)`` aus, statt erst nach dem teuren Build.

    `document_type` ist der aus der Dateiendung bestimmte Typ (Invariante I1,
    `document_semantics.type_for_path`). Typbedingtes Verhalten (Folien-Layout,
    keine Lösungsfassung bei Präsentationen, keine Sozialform-Icons bei
    Klausuren) kommt aus den Registry-Capabilities, nie aus dem Frontmatter.

    `computation_cache` ist ein optionaler, bereits von der Anwendungsschicht
    geöffneter `BlockComputationCache` (siehe
    `blattwerk/core/block_computation_cache.py`) -- diese Funktion erzeugt ihn
    nicht selbst, sondern reicht ihn nur an den Validierungs- (`inspect_markdown_text`)
    und den Rendering-Pass (`render_html`) weiter, damit beide dieselben
    teuren, deterministischen Blockberechnungen (z. B. ein Kreuzworträtsel-Layout)
    wiederverwenden können, statt sie unabhängig voneinander doppelt zu berechnen.
    """
    out_file = validate_export_output_path(
        out_path,
        allowed_suffixes={".pdf", ".html"},
    )
    ensure_help_appendix_request(help_appendix, document_type=document_type, output_suffix=out_file.suffix)
    ensure_handout_request(presentation_handout, document_type=document_type, output_suffix=out_file.suffix)
    black_screen_mode = handout_black_screen_mode(presentation_handout, black_screen_mode)
    md_file = Path(md_path)
    text = core_files().read_text(md_file)
    with stage(STAGE_VALIDATE):
        inspected = inspect_markdown_text(text, cache=computation_cache, document_type=document_type)
    meta = _merge_metadata_defaults(inspected.meta, metadata_defaults)
    if not solutions_renderable(document_type):
        include_solutions = False
    blocks = inspected.blocks
    if block_on_critical:
        _raise_on_blocking_diagnostics(inspected.diagnostics)
    if diagnostics_out is not None:
        diagnostics_out.extend(inspected.diagnostics)
    word_notes = []
    with stage(STAGE_HTML):
        html = render_html(
            meta,
            blocks,
            include_solutions=include_solutions,
            page_format=page_format,
            print_profile=print_profile,
            color_profile=color_profile,
            font_profile=font_profile,
            font_size_profile=font_size_profile,
            tint=tint,
            black_screen_mode=black_screen_mode,
            presentation_section_separator=presentation_section_separator,
            presentation_hide_future_sections=presentation_hide_future_sections,
            presentation_ignore_framebreaks=presentation_ignore_framebreaks,
            cache=computation_cache,
            word_notes_out=word_notes,
            document_type=document_type,
            slide_notes_out=slide_notes_out,
        )
        html = absolutize_local_image_sources(html, md_file.parent)
        html = apply_image_size_options(html)
    append_bw_ampel_warnings(diagnostics_out=diagnostics_out, blocks=blocks, color_profile=color_profile)
    suffix = out_file.suffix.lower()

    if suffix == ".html":
        return core_files().publish_export(out_file, html_export_bytes(html), kind="html")

    if suffix == ".pdf":
        # Druck und Nachbearbeitung nur auf der privaten Arbeitsdatei; erst der Publish
        # beim Verlassen des Blocks beruehrt das Ziel (siehe `export_staging`).
        with staged_export(out_file) as staged:
            pdf_file = staged.work_path
            if has_slide_layout(document_type):
                write_pdf_from_html(html, pdf_file)
                _append_presentation_overflow_warning(
                    diagnostics_out=diagnostics_out,
                    html=html,
                    pdf_path=pdf_file,
                )
                with stage(STAGE_HANDOUT):
                    impose_handout(pdf_file, presentation_handout)
            else:
                # Druckkarte nur bei Klausuren: gemessen am fertigen Druck, eingebettet nach dem Anhang.
                recorder = PrintMapRecorder.for_export(
                    document_type, text=text, blocks=blocks, include_solutions=include_solutions,
                    page_format=page_format, hole_punch_enabled=is_hole_punch_layout_enabled(meta),
                )
                # Seitenende (Operatorenliste, fill=page; best-effort, vor Kopf-/Fußzeile; ohne Messmarken ein Druck).
                write_pdf_with_page_end_layout(
                    html, pdf_file, page_format=page_format, hole_punch_enabled=is_hole_punch_layout_enabled(meta),
                    measure=recorder.measure if recorder else None,
                )
                with stage(STAGE_STAMP):
                    annotate_pdf_running_elements(
                        pdf_file,
                        meta.get("Titel", "").strip(),
                        str(copyright_text_override or get_copyright_text(meta)),
                        print_profile=print_profile,
                        include_solutions=include_solutions,
                        language=resolve_document_language(meta)[0],
                    )
                with stage(STAGE_WORD_NOTES):
                    append_word_note_placement_warnings(
                        diagnostics_out=diagnostics_out,
                        pdf_path=pdf_file,
                        word_notes=word_notes,
                        page_format=page_format,
                        hole_punch_enabled=is_hole_punch_layout_enabled(meta),
                    )
                with stage(STAGE_APPENDIX):
                    append_help_cards_appendix(
                        pdf_file,
                        mode=help_appendix,
                        md_dir=md_file.parent,
                        meta=meta,
                        blocks=blocks,
                        include_solutions=include_solutions,
                        page_format=page_format,
                        print_profile=print_profile,
                        color_profile=color_profile,
                        font_profile=font_profile,
                        font_size_profile=font_size_profile,
            tint=tint,
                    )
                if recorder is not None:
                    recorder.embed(pdf_file)
        return staged.published_path

    raise ValueError("Ausgabedatei muss auf .pdf oder .html enden.")


def load_help_card_source(
    md_path,
    *,
    metadata_defaults=None,
    computation_cache=None,
    block_on_critical=True,
    diagnostics_out=None,
):
    """Liest und validiert eine Quelldatei für die Lernhilfen-Ausgabe.

    Gemeinsamer Einstieg für `build_help_cards` und die UI-Pfade, die Karten
    einzeln rendern (PNG-Export, Lernhilfen-Fenster): gleiche Validierung,
    gleiche Metadaten-Defaults.

    Args:
        md_path: Pfad der Quelldatei.
        metadata_defaults: App-Vorgaben für fehlende Frontmatter-Felder.
        computation_cache: optionaler `BlockComputationCache` für die Validierung.
        block_on_critical: blockierende Diagnosen werfen `ValueError`.
        diagnostics_out: optionale Liste, die alle Diagnosen erhält.

    Returns:
        ``(md_file, meta, blocks)``.
    """
    md_file = Path(md_path)
    text = core_files().read_text(md_file)
    inspected = inspect_markdown_text(text, cache=computation_cache)
    meta = _merge_metadata_defaults(inspected.meta, metadata_defaults)
    if block_on_critical:
        _raise_on_blocking_diagnostics(inspected.diagnostics)
    if diagnostics_out is not None:
        diagnostics_out.extend(inspected.diagnostics)
    return md_file, meta, inspected.blocks


def build_help_cards(
    md_path,
    out_path,
    include_solutions=False,
    page_format="a4_portrait",
    print_profile="standard",
    color_profile="indigo",
    font_profile="segoe",
    font_size_profile="normal",
    tint=True,
    add_running_elements=True,
    diagnostics_out=None,
    block_on_critical=True,
    metadata_defaults=None,
    copyright_text_override=None,
    computation_cache=None,
):
    """Erstellt aus Hilfeblöcken einer Markdown-Datei eine HTML- oder PDF-Ausgabe.

    `computation_cache` wird nur an den Validierungs-Pass (`inspect_markdown_text`)
    weitergereicht -- `render_help_cards_html` konsumiert aktuell keinen Cache,
    da Hilfekarten bisher keine Blocktypen mit teurer, cachbarer Berechnung
    (z. B. `crossword`) einbetten (siehe `blattwerk/core/block_computation_cache.py`).

    Das Ziel wird *vor* dem Rendern geprüft (Einstellung „Gesperrte Zieldatei“, `core_files().prepare_export_target`),
    damit eine gesperrte Ziel-PDF sofort scheitert bzw. auf ``(neu)`` ausweicht.
    """

    out_file = validate_export_output_path(
        out_path,
        allowed_suffixes={".pdf", ".html"},
    )
    md_file, meta, blocks = load_help_card_source(
        md_path,
        metadata_defaults=metadata_defaults,
        computation_cache=computation_cache,
        block_on_critical=block_on_critical,
        diagnostics_out=diagnostics_out,
    )

    help_blocks = collect_help_blocks(blocks, include_solutions=include_solutions)
    if not help_blocks:
        raise ValueError("Keine Hilfeblöcke gefunden.")

    html = render_help_cards_print_html(
        md_file.parent,
        meta,
        blocks,
        include_solutions=include_solutions,
        page_format=page_format,
        print_profile=print_profile,
        color_profile=color_profile,
        font_profile=font_profile,
        font_size_profile=font_size_profile,
        tint=tint,
    )
    suffix = out_file.suffix.lower()

    if suffix == ".html":
        return core_files().publish_export(out_file, html_export_bytes(html), kind="html")

    if suffix == ".pdf":
        with staged_export(out_file) as staged:
            write_pdf_from_html(html, staged.work_path)
            if add_running_elements:
                annotate_pdf_running_elements(
                    staged.work_path,
                    meta.get("Titel", "").strip(),
                    str(copyright_text_override or get_copyright_text(meta)),
                    print_profile=print_profile,
                    include_solutions=include_solutions,
                    language=resolve_document_language(meta)[0],
                )
        return staged.published_path

    raise ValueError("Ausgabedatei muss auf .pdf oder .html enden.")

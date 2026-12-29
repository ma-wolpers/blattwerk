"""Baut das vollständige Arbeitsblatt-HTML-Dokument (öffentlicher Einstiegspunkt).

Oberste Schicht der `blatt_kern_layout_*`-Modulfamilie -- die Aufteilung
entstand, weil die urspruengliche `blatt_kern_layout_render.py` mit 950
Zeilen weit ueber dem projektweiten ~300-Zeilen-Limit lag (siehe
`docs/intern/DEVELOPMENT_LOG.md`). Vier Verantwortlichkeiten, jede in einem
eigenen Modul, mit einseitiger, azyklischer Abhaengigkeitskette:

- `blatt_kern_layout_estimate.py` (Platzbedarfs-Schaetzung fuer Bloecke)
- `blatt_kern_layout_columns.py` (baut auf estimate.py auf: `columns`/
  `nextcol`/`endcolumns`-Rendering, normaler Block-Body)
- `blatt_kern_layout_presentation.py` (baut auf columns.py auf: Folien +
  vollstaendiges Praesentations-HTML-Dokument)
- dieses Modul (baut auf presentation.py auf: `render_html`, der von aussen
  genutzte Arbeitsblatt/Praesentation-Einstiegspunkt)

`render_columns_container` wird hier zusaetzlich re-exportiert (unveraendert
importierbar fuer `tests/test_layout_section_breaks.py`), obwohl die
Funktion inzwischen in `blatt_kern_layout_columns.py` lebt -- derselbe
Re-Export-Stil wie z. B. `answer_special.py` fuer seine Submodule.
"""

from __future__ import annotations

from html import escape

from .inline_markup.word_notes import collect_word_notes
from .inline_markup.style_spans import collect_inline_style_fonts
from .operator_legend_blocks import annotate_operator_blocks
from .page_fill_blocks import annotate_page_fill_blocks
from ..styles.blatt_styles import (
    DEFAULT_PRESENTATION_PAGE_FORMAT,
    PRESENTATION_PAGE_FORMATS,
    build_inline_font_css,
    build_stylesheet,
    resolve_printable_height_cm,
    resolve_printable_width_cm,
)
from .document_font import resolve_document_font_profile
from .document_language import html_lang, label, resolve_document_language
from ..styles.page_geometry import resolve_gutter_widths_cm
from .blatt_kern_shared import (
    _meta_bool_ja_nein,
    annotate_task_help_references,
    annotate_standalone_subtasks,
    assign_task_numbers,
    format_meta_line,
    get_current_school_year_label,
    is_hole_punch_layout_enabled,
    split_sections,
)
from .blatt_kern_layout_columns import render_body_with_columns, render_columns_container
from .blatt_kern_layout_presentation import _render_presentation_html
from .evaluation_table import annotate_evaluation_blocks
from .emoji_markup import mark_emoji_glyphs
from .student_header import render_student_header
from .exam_part_render import annotate_exam_parts, attach_part_headers, document_header_owner, tag_student_header
from .document_type_registry import has_slide_layout
from .mathjax_support import PROFILE_DOCUMENT, mathjax_head
from .derived_tracetable import annotate_trace_sources
from .selfcheck_items import annotate_selfcheck_task_references
from .task_region_probes import annotate_layout_probes


def render_html(
    meta,
    blocks,
    include_solutions=False,
    page_format="a4_portrait",
    print_profile="standard",
    color_profile="indigo",
    font_profile="segoe",
    font_size_profile="normal",
    tint=True,
    black_screen_mode="none",
    presentation_section_separator="dot",
    presentation_hide_future_sections=False,
    presentation_ignore_framebreaks=False,
    cache=None,
    word_notes_out=None,
    document_type="worksheet",
    slide_notes_out=None,
):
    """Baut das vollständige HTML-Dokument inklusive Styles und Header/Footer.

    `slide_notes_out` (nur Folien-Layouts): optionale Ausgabeliste, die pro
    ``.ab-slide``-Section die Sprechernotiz aufnimmt (`_render_presentation_html`,
    `presentation_slide_notes`); bei Arbeitsblättern bleibt sie unberührt.

    `word_notes_out` ist eine optionale, mutable Ausgabeliste (Muster wie
    `diagnostics_out` in `build_worksheet`): jede beim Rendern des Bodys
    tatsächlich erzeugte Worterklärung (`WordNoteOccurrence`) wird angehängt.
    Ob das Stylesheet die rechte Randspalte reserviert, hängt an genau dieser
    Sammlung, nicht an einer Textsuche im fertigen HTML.

    `cache` is an optional `BlockComputationCache` opened by the application
    layer (see `blattwerk/core/block_computation_cache.py`); it is threaded down to
    every block via `_with_runtime_layout_options()` so block renderers can
    reuse a computation already performed during validation. GRENZE:
    presentation documents currently render through a separate path that
    does not yet consume `cache` (out of scope until a block needing it
    appears there).

    The Operatoren-Legende (`operator_legend.py`, the "Garage" in the
    Haus/Garage split -- this function itself stays fach-/stufen-neutral)
    is never appended automatically: it renders only where the author
    places an explicit `:::operators:::` block
    (`operator_legend_blocks.annotate_operator_blocks`, scope
    `previous|all|part`). By default that block is worksheet-only like the
    former automatic legend (`should_render_block`). The presentation branch
    above returns before this point, so presentations never render it.
    """
    # Ein gueltiges `font_profile` im Frontmatter hat Vorrang vor der App-Auswahl.
    font_profile, _ = resolve_document_font_profile(meta, font_profile)
    if has_slide_layout(document_type):
        presentation_format = str(page_format or "").strip()
        if not presentation_format or presentation_format not in PRESENTATION_PAGE_FORMATS:
            presentation_format = str(
                (meta or {}).get("presentation_layout")
                or (meta or {}).get("presentation_format")
                or DEFAULT_PRESENTATION_PAGE_FORMAT
            ).strip()
        return mark_emoji_glyphs(_render_presentation_html(
            meta,
            blocks,
            include_solutions=False,
            page_format=presentation_format,
            print_profile=print_profile,
            color_profile=color_profile,
            font_profile=font_profile,
            font_size_profile=font_size_profile,
            tint=tint,
            black_screen_mode=black_screen_mode,
            presentation_section_separator=presentation_section_separator,
            presentation_hide_future_sections=presentation_hide_future_sections,
            presentation_ignore_framebreaks=presentation_ignore_framebreaks,
            slide_notes_out=slide_notes_out,
        ))

    # Einmal aufgelöst, danach sichtbar weitergegeben (Labels, `<html lang>`, Datumsformat).
    language, _ = resolve_document_language(meta)
    # Zuerst: Die Druckkarten-Marken tragen die Quellindizes (Klausuren; spätere Annotationen verschieben sie).
    blocks = annotate_layout_probes(blocks, document_type)
    blocks = annotate_evaluation_blocks(blocks, document_type, language=language)
    # Vor annotate_exam_parts: dort verschiebt der synthetische Teil-A-Block die Indizes.
    blocks = annotate_operator_blocks(blocks, meta, document_type)
    blocks = annotate_page_fill_blocks(blocks)
    header_owner = document_header_owner(blocks, document_type)
    blocks = annotate_exam_parts(blocks, document_type, language=language)
    student_header = render_student_header(meta)
    # Jeder Klausurteil auf neuer Seite bekommt dieselbe Kopfzeile wie der Dokumentanfang.
    blocks = attach_part_headers(blocks, student_header)
    student_header = tag_student_header(student_header, header_owner)
    numbered_blocks = assign_task_numbers(blocks)
    enriched_blocks = annotate_standalone_subtasks(numbered_blocks)
    enriched_blocks = annotate_task_help_references(
        enriched_blocks,
        include_solutions=include_solutions,
        help_tag=(meta or {}).get("tag"),
        document_type=document_type,
        language=language,
    )
    enriched_blocks = annotate_selfcheck_task_references(enriched_blocks, language)
    enriched_blocks = annotate_trace_sources(enriched_blocks)
    hole_punch_enabled = is_hole_punch_layout_enabled(meta)
    gutter_left_cm, gutter_right_cm = resolve_gutter_widths_cm(reserve_gutters=True)
    printable_width_cm = max(
        0.5,
        resolve_printable_width_cm(page_format, hole_punch_enabled=hole_punch_enabled)
        - gutter_left_cm
        - gutter_right_cm,
    )
    printable_height_cm = resolve_printable_height_cm(
        page_format,
        hole_punch_enabled=hole_punch_enabled,
    )
    with collect_word_notes() as collected_word_notes, collect_inline_style_fonts() as inline_font_keys:
        body = render_body_with_columns(
            enriched_blocks,
            include_solutions=include_solutions,
            document_type=document_type,
            printable_width_cm=printable_width_cm,
            printable_height_cm=printable_height_cm,
            cache=cache,
            language=language,
        )
    has_word_notes = bool(collected_word_notes)
    if word_notes_out is not None:
        word_notes_out.extend(collected_word_notes)
    sectioned_body = split_sections(body)

    meta_line = format_meta_line(meta)
    right_header_html = escape(get_current_school_year_label(language=language))
    if include_solutions:
        right_header_html = (
            f"<span class='solution-version-inline'>{escape(label('solution_version', language))}</span>"
        )

    document_header = ""
    if _meta_bool_ja_nein(meta.get("show_document_header"), default=True):
        document_header = f"""
<div class="document-header">
<div class="header-meta">
{meta_line}
</div>
<div class="header-right">
<div class="header-school-year">{right_header_html}</div>
</div>
</div>
"""

    stylesheet = build_stylesheet(
        page_format,
        print_profile,
        hole_punch_enabled=hole_punch_enabled,
        color_profile=color_profile,
        font_profile=font_profile,
        font_size_profile=font_size_profile,
        tint=tint,
        slide_layout=has_slide_layout(document_type),
        reserve_gutters=True,
        has_word_notes=has_word_notes,
    ) + build_inline_font_css(inline_font_keys, font_profile)

    return mark_emoji_glyphs(f"""<!DOCTYPE html>
<html lang="{html_lang(language)}">
<head>
<meta charset="utf-8">
<title>{meta.get("Titel", "Arbeitsblatt")}</title>
{mathjax_head(PROFILE_DOCUMENT)}
<style>
{stylesheet}
</style>
</head>
<body>

{document_header}

{student_header}

<h1>{meta.get("Titel", "")}</h1>

{sectioned_body}

<!-- Footer wird nach PDF-Erzeugung einheitlich per PyMuPDF gesetzt. -->

</body>
</html>
""")

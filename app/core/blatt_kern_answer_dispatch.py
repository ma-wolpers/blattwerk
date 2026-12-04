"""Blocktyp-übergreifender Dispatcher für Antwort-Blöcke (`_render_answer_block`).

Ausgelagert aus `blatt_kern_answer_table.py`, damit jene Datei auf die
Tabellen-spezifische Logik begrenzt bleibt (Datei-Größenlimit). Importiert
`_render_table_answer` von dort -- keine Rückimporte, also keine zyklische
Abhängigkeit. Wachsende Flächen (`lines`, `space`) bauen ihr Markup über
`answer_area_markup` (Höhenoptionen = Mindestmaße); CSS-Längen liest
`styles.css_length`.
"""

from __future__ import annotations

from html import escape

from ..styles.css_length import parse_css_length
from .answer_special import (
    render_checkgrid_answer,
    render_crossword_answer,
    render_matching_answer,
    render_ordering_answer,
    render_wordsearch_answer,
)
from .blatt_kern_shared import _new_markdown_converter, _safe_int
from .answer_grid_plot import (
    render_dots_answer,
    render_geometry_answer,
    render_grid_answer,
)
from .answer_numberline import render_number_line_answer
from .answer_area_markup import flow_text_html, ruled_lines_html
from .answer_line_markers import render_answer_line_rows_html_for_mode
from .blatt_kern_answer_choice import (
    _render_answer_solution_text,
    _render_cloze_answer,
    _render_multiple_choice_answer,
)
from .blatt_kern_answer_table import _render_table_answer


def _render_answer_block(block_type, options=None, content=None, include_solutions=False):
    """Rendert dedizierte Antwort-Blocktypen (lines/grid/geometry/...)."""
    if isinstance(block_type, dict) and isinstance(options, str):
        # Legacy helper-Aufruf aus Unit-Tests: _render_answer_block(options, content, ...)
        legacy_options = block_type
        block_type = legacy_options.get("type", "")
        content = options
        options = legacy_options

    options = options or {}
    content = content or ""
    normalized_block_type = (block_type or "").strip().lower()
    if not normalized_block_type:
        return ""

    if normalized_block_type == "mc":
        return _render_multiple_choice_answer(options, content, include_solutions)

    if normalized_block_type == "cloze":
        md = _new_markdown_converter()
        return _render_cloze_answer(md, options, content, include_solutions)

    if normalized_block_type == "table":
        return _render_table_answer(options, content, include_solutions)

    if normalized_block_type == "matching":
        return render_matching_answer(options, content, include_solutions)

    if normalized_block_type == "wordsearch":
        return render_wordsearch_answer(options, content, include_solutions)

    if normalized_block_type == "crossword":
        return render_crossword_answer(options, content, include_solutions)

    if normalized_block_type == "ordering":
        return render_ordering_answer(options, content, include_solutions)

    if normalized_block_type == "checkgrid":
        return render_checkgrid_answer(options, content, include_solutions)

    if normalized_block_type == "lines":
        return _render_lines_answer(options, content, include_solutions)

    if normalized_block_type == "grid":
        return render_grid_answer(
            options, content, include_solutions, _render_answer_solution_text
        )

    if normalized_block_type == "geometry":
        return render_geometry_answer(
            options, content, include_solutions, _render_answer_solution_text
        )

    if normalized_block_type == "numberline":
        return render_number_line_answer(options, content, include_solutions, _render_answer_solution_text)

    if normalized_block_type == "dots":
        return render_dots_answer(options, content, include_solutions, _render_answer_solution_text)

    if normalized_block_type == "space":
        return _render_space_answer(options, content, include_solutions)

    return ""


def _render_lines_answer(options, content, include_solutions):
    """Rendert `:::lines`: linierte Fläche mit mindestens `rows` Linien, die mit dem Text wächst.

    Beide Modi teilen einen Pfad. Jede sichtbare Quellzeile wird eine Zeile im Fluss mit
    `line-height` = Linienabstand. Umbrochene Zeilen belegen also ganze weitere Linien,
    und die Liniatur (Hintergrund von `ruled-lines`) läuft unter ihnen mit. Mehr Zeilen
    als `rows` zu zählen ist dafür nicht nötig: Der Fluss ergibt max(rows, Inhalt) von selbst.

    Args:
        options: Blockoptionen (`rows` = Mindestanzahl Linien, `height` = Linienabstand).
        content: Rohinhalt mit Sichtbarkeitsmarkern (`%`, `§`, `&`).
        include_solutions: Lösungsmodus.

    Returns:
        HTML der Fläche. Im Lösungsmodus ``""``, wenn der Block Inhalt hat, aber nichts davon
        in der Lösung sichtbar ist (bisheriges Verhalten, z. B. nur `§{...}`).
    """
    rows_html = render_answer_line_rows_html_for_mode(
        content,
        include_solutions=include_solutions,
        default_show="both",
        highlight_solution_segments=True,
    )
    if include_solutions and not rows_html:
        return ""
    stack_html = f"<div class='answer-solution-text lines-row-stack'>{rows_html}</div>" if rows_html else ""
    return ruled_lines_html(
        max(1, _safe_int(options.get("rows", 3), 3)),
        "answer lines",
        stack_html,
        pitch=parse_css_length(options.get("height"), ""),
    )


def _render_space_answer(options, content, include_solutions):
    """Rendert `:::space`: freier Kasten mit Mindesthöhe `height`, Text steht im Kasten.

    Der Kasten wächst, wenn der Text mehr Platz braucht. Arbeits- und Lösungsblatt sind
    damit gleich hoch, solange der Text in die Mindesthöhe passt.

    Args:
        options: Blockoptionen (`height` = Mindesthöhe, Standard 3cm).
        content: Rohinhalt mit Sichtbarkeitsmarkern.
        include_solutions: Lösungsmodus.

    Returns:
        HTML des Kastens. Im Lösungsmodus ``""``, wenn kein Text sichtbar ist (bisheriges
        Verhalten).
    """
    text_html = _render_answer_solution_text(content, include_solutions=include_solutions)
    if include_solutions and not text_html:
        return ""
    min_height = parse_css_length(options.get("height"), "3cm")
    return f"<div class='answer space' style='min-height:{escape(min_height)}'>{flow_text_html(text_html)}</div>"

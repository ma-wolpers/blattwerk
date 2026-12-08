"""Self-assessment/reflection-scale block renderer -- open-ended (no answer).

Reuses `mc`'s glyph-based option rendering *idea* (a row of selectable
symbols), but with no "correct" one -- there is no worksheet/solution
divergence, so this is dispatched directly like `material`/`info`, not
through `_render_answer_block()` (see `answer_special_mindmap.py`'s
module docstring for the same rationale in more detail).
"""

from __future__ import annotations

from html import escape

from .answer_special_shared import (
    _new_markdown_converter,
    _option_is_enabled,
    _safe_int,
    convert_markdown_with_math,
)
from .selfcheck_items import TASK_REF_HEADER_OPTION, TASK_REF_LABELS_OPTION, parse_selfcheck_items

_MIN_STEPS, _MAX_STEPS, _DEFAULT_STEPS = 2, 7, 3
AMPEL_SCALE = "ampel"
"""Skala, deren Bedeutung an Farben hängt (S/W-Warnung `SC002`, `selfcheck_bw_warning.py`)."""
_KNOWN_SCALES = frozenset({"smiley", AMPEL_SCALE, "sterne", "zahlen"})

_SCALE_GLYPH_PRESETS = {
    "smiley": {
        3: ("\U0001F61F", "\U0001F610", "\U0001F642"),  # worried, neutral, slight smile
        5: ("\U0001F61F", "\U0001F641", "\U0001F610", "\U0001F642", "\U0001F604"),
    },
    AMPEL_SCALE: {
        3: ("\U0001F534", "\U0001F7E1", "\U0001F7E2"),  # red, yellow, green
    },
}


def resolve_selfcheck_scale(options):
    """Einzige Auflösung der `scale=`-Option eines `:::selfcheck`-Blocks.

    Kleinschreibung, Standard `smiley`; eine unbekannte Skala fällt ebenfalls auf
    `smiley` zurück. Genutzt von Renderer, Validator (`SC001`) und der S/W-Warnung
    (`SC002`), damit alle dieselbe Skala sehen.

    Example:
        >>> resolve_selfcheck_scale({"scale": " Ampel "}), resolve_selfcheck_scale({"scale": "x"})
        ('ampel', 'smiley')
    """
    scale = str((options or {}).get("scale") or "smiley").strip().lower()
    return scale if scale in _KNOWN_SCALES else "smiley"


def _resolve_scale_glyphs(scale, steps):
    """Returns `steps` glyph strings for `scale`, one per selectable step.

    Falls back to plain numbered circles when no curated glyph set exists
    for this exact `(scale, steps)` combination (e.g. `smiley` with
    `steps=4`) -- always renders *something* usable rather than requiring
    an exhaustive preset table.
    """
    preset = _SCALE_GLYPH_PRESETS.get(scale)
    if preset and steps in preset:
        return list(preset[steps])
    if scale == "sterne":
        return ["☆"] * steps  # unfilled star, differentiated by position only
    return [str(step) for step in range(1, steps + 1)]


def _render_statement_cell(md, item):
    """Aussage plus optionale Erklärung (kleiner, eigene Zeile) als eine Zelle."""
    statement_html = convert_markdown_with_math(md, item.statement).strip()
    if not item.explanation:
        return f"<span class='selfcheck-statement'>{statement_html}</span>"
    explanation_html = convert_markdown_with_math(md, item.explanation).strip()
    return (
        "<span class='selfcheck-statement'>"
        f"<span class='selfcheck-statement-text'>{statement_html}</span>"
        f"<span class='selfcheck-explanation'>{explanation_html}</span>"
        "</span>"
    )


def _render_header_row(scale_html, scale_labels, refs_header):
    """Kopfzeile über den Spalten, oder ``""``, wenn es nichts zu beschriften gibt.

    `scale_labels` sind die `label1`/`label2`-Texte (nur bei `dual=true`, sonst
    ``None``). Ohne Skalenbeschriftung, aber mit Verweisspalte, hält eine
    unsichtbare Kopie der Skala deren Breite frei, damit „Aufgaben“ genau über
    den Verweisen steht.
    """
    if not scale_labels and refs_header is None:
        return ""
    if scale_labels:
        scale_header = (
            "<span class='selfcheck-scale-group'>"
            + "".join(f"<span class='selfcheck-scale-label'>{escape(text)}</span>" for text in scale_labels)
            + "</span>"
        )
    else:
        scale_header = f"<span class='selfcheck-scale-spacer' aria-hidden='true'>{scale_html}</span>"
    refs_cell = "" if refs_header is None else f"<span class='selfcheck-refs'>{escape(refs_header)}</span>"
    return (
        "<div class='selfcheck-header-row'>"
        "<span class='selfcheck-statement'></span>"
        f"{scale_header}{refs_cell}"
        "</div>"
    )


def render_selfcheck_block(options, content):
    """Renders a `:::selfcheck` block: one row per statement, each with a
    `steps`-wide scale of selectable symbols and no marked "correct" one.

    `dual=true` renders **two** independent instances of the same scale per
    row (e.g. a self-assessment and a teacher-assessment column, or an
    earlier/later self-assessment -- the two use cases the option was
    requested for) instead of picking one fixed pair of labels. `label1`/
    `label2` optionally caption the two columns via a header row; without
    either set (the default), the two columns render unlabeled.

    Einträge kommen aus `selfcheck_items.parse_selfcheck_items`: eine
    eingerückte Erklärung erscheint kleiner unter der Aussage. Hat
    `annotate_selfcheck_task_references` Verweistexte gesetzt
    (`TASK_REF_LABELS_OPTION`), folgt rechts eine Spalte „Aufgaben“ mit den
    aufgelösten Nummern; sonst sieht der Block aus wie bisher.
    """
    items = parse_selfcheck_items(content)
    if not items:
        return ""

    options = options or {}
    scale = resolve_selfcheck_scale(options)
    steps = max(_MIN_STEPS, min(_MAX_STEPS, _safe_int(options.get("steps"), _DEFAULT_STEPS)))
    glyphs = _resolve_scale_glyphs(scale, steps)
    glyphs_html = "".join(f"<span class='selfcheck-glyph'>{escape(glyph)}</span>" for glyph in glyphs)

    dual = _option_is_enabled(options.get("dual"), default=False)
    single_scale_html = f"<span class='selfcheck-scale'>{glyphs_html}</span>"
    if dual:
        scale_html = f"<span class='selfcheck-scale-group'>{single_scale_html}{single_scale_html}</span>"
    else:
        scale_html = single_scale_html

    scale_labels = None
    if dual:
        label1 = str(options.get("label1") or "").strip()
        label2 = str(options.get("label2") or "").strip()
        if label1 or label2:
            scale_labels = (label1, label2)

    ref_texts = options.get(TASK_REF_LABELS_OPTION)
    refs_header = options.get(TASK_REF_HEADER_OPTION) if ref_texts else None
    header_html = _render_header_row(scale_html, scale_labels, refs_header)

    md = _new_markdown_converter()
    rows = []
    for index, item in enumerate(items):
        refs_html = ""
        if ref_texts:
            ref_text = ref_texts[index] if index < len(ref_texts) else ""
            refs_html = f"<span class='selfcheck-refs'>{escape(ref_text)}</span>"
        rows.append(
            "<div class='selfcheck-row'>"
            f"{_render_statement_cell(md, item)}"
            f"{scale_html}{refs_html}"
            "</div>"
        )

    return f"<div class='selfcheck-block'>{header_html}{''.join(rows)}</div>"

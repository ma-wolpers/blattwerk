"""`:::selfcheck` (Selbsteinschätzung), ein von `:::table` abgeleiteter Block.

Eine Tabellenzeile je Aussage: Aussage (mit optionaler Erklärung), eine Skala aus
wählbaren Symbolen ohne „richtiges“ (bei `dual=true` zwei), rechts optional die
Nummern der Aufgaben aus `-> id`. Gesetzt wird mit dem Tabellenrenderer
(`derived_block_dispatch`), so gelten `width`, `widths`, `row_height` und `alignment`
wie bei `table`; die eigene Optik (Zebrastreifen, keine senkrechten Linien) hängt an
der Klasse `selfcheck-table`. Keine Lösungsfassung (`solution_variant=False`).

Modulvertrag siehe `derived_block_catalog`; Prüfungen `AN050`/`AN051` hier,
`SC001` (`blatt_validator_document`), `SC002` (`selfcheck_bw_warning`), `TR001`/`TR002`
(`blatt_validator_task_references`).
"""

from __future__ import annotations

from html import escape

from .answer_special_shared import (
    _new_markdown_converter,
    _option_is_enabled,
    _safe_int,
    convert_markdown_with_math,
)
from .answer_table_layout import TableLayout
from .selfcheck_items import TASK_REF_HEADER_OPTION, TASK_REF_LABELS_OPTION, SelfcheckItem, parse_selfcheck_items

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


def parse(content) -> tuple[list[SelfcheckItem], list]:
    """Liest die Aussagen (`selfcheck_items.parse_selfcheck_items`); Strukturfehler gibt es nicht."""
    return parse_selfcheck_items(content), []


def is_empty(_options, _items) -> bool:
    """Nie „leer“ im Sinne der gemeinsamen Meldung: `check` meldet `AN050` mit eigenem Text."""
    return False


def check(collect, options, items) -> None:
    """Selbsteinschätzung: Aussagen vorhanden, Spaltennamen nur mit `dual` (`AN050`, `AN051`)."""
    if not items:
        collect.add("AN050", "Der Block enthält keine Aussagen.")
    dual = _option_is_enabled(options.get("dual"), default=False)
    if (options.get("label1") or options.get("label2")) and not dual:
        collect.add("AN051", "`label1`/`label2` wirken nur zusammen mit `dual=true`.")


def _scale_cell_html(options) -> str:
    """Eine Skala als HTML: `steps` Symbole der gewählten `scale` nebeneinander."""
    scale = resolve_selfcheck_scale(options)
    steps = max(_MIN_STEPS, min(_MAX_STEPS, _safe_int(options.get("steps"), _DEFAULT_STEPS)))
    glyphs = _resolve_scale_glyphs(scale, steps)
    glyphs_html = "".join(f"<span class='selfcheck-glyph'>{escape(glyph)}</span>" for glyph in glyphs)
    return f"<span class='selfcheck-scale'>{glyphs_html}</span>"


def _column_headers(scale_count: int, scale_labels, refs_header) -> list[str]:
    """Kopfzeile: leer über der Aussage, Skalenbeschriftung, „Aufgaben“; `[]` ohne Kopf.

    Einen Kopf gibt es nur, wenn etwas zu beschriften ist (`label1`/`label2` bei
    `dual=true` oder eine Verweisspalte), wie bisher.
    """
    if not scale_labels and refs_header is None:
        return []
    labels = list(scale_labels) if scale_labels else [""] * scale_count
    return ["", *labels, *([] if refs_header is None else [str(refs_header)])]


def expand(options, items, include_solutions) -> TableLayout | None:
    """Übersetzt die Aussagen in ein `TableLayout` mit HTML-Zellen; `None` ohne Aussagen.

    Args:
        options: Vollständige Blockoptionen, auch die vom Kern ergänzten Verweistexte
            (`TASK_REF_LABELS_OPTION`, `TASK_REF_HEADER_OPTION`).
        items: Die Aussagen aus `parse`.
        include_solutions: Ohne Wirkung; eine Selbsteinschätzung hat keine Lösung.
    """
    del include_solutions
    if not items:
        return None
    dual = _option_is_enabled(options.get("dual"), default=False)
    scale_count = 2 if dual else 1
    scale_labels = None
    if dual:
        labels = (str(options.get("label1") or "").strip(), str(options.get("label2") or "").strip())
        scale_labels = labels if any(labels) else None
    ref_texts = options.get(TASK_REF_LABELS_OPTION)
    refs_header = options.get(TASK_REF_HEADER_OPTION) if ref_texts else None

    md = _new_markdown_converter()
    scale_html = _scale_cell_html(options)
    rows = []
    for index, item in enumerate(items):
        row = [{"html": _render_statement_cell(md, item), "class": "selfcheck-statement-cell"}]
        row += [{"html": scale_html, "class": "selfcheck-scale-cell"}] * scale_count
        if ref_texts:
            ref_text = ref_texts[index] if index < len(ref_texts) else ""
            row.append({"html": escape(ref_text), "class": "selfcheck-refs"})
        rows.append(row)
    return TableLayout(
        rows=len(rows),
        cols=len(rows[0]),
        column_headers=_column_headers(scale_count, scale_labels, refs_header),
        cells=rows,
        css_class="selfcheck-table",
    )

"""Messmarken der Druckkarte: wo Aufgaben, Bereichsenden und Spalten einer Klausur im PDF stehen.

Nur Klausuren (`.kbw`) bekommen diese Marken. Andere Typen bleiben Byte für Byte
unverändert (`annotate_layout_probes` gibt die Blockliste dann unverändert zurück).
Format und Suche liegen in `page_end_probes` (eine Messfamilie), die Auswertung in
`exam_layout`, die Ablage im PDF in `print_map`.

Ablauf:

1. `annotate_layout_probes` hängt **vor** jeder anderen Render-Annotation an Aufgaben,
   Teilaufgaben, Bereichsenden und Spaltenbereiche die Option `LAYOUT_PROBE_KEY` =
   (Art, Quellindex). Spätere Annotationen verschieben Indizes (synthetischer
   Teil-A-Block), die Option reist mit.
2. Beim Rendern setzt `with_layout_probe` die Marke als erstes Kind des ersten
   Elements eines Blocks (hinter einem Seitenumbruch-Element: bei einem Teil auf neuer
   Seite ist das die Kopfzeile bzw. Überschrift), `column_probe_pair` je Spalte ein
   Markenpaar.
3. Nach dem letzten Druck liest `measure_layout` alle Marken.

Lage der Marke (Spike Schulpilot 2.1 belegt: 0 von 344 Wortpositionen verschoben):

* absolut positioniert (`layout-probe` in ``assets/worksheet.css``), nimmt keinen Platz;
* nie letztes Kind: ``.task > *:last-child``, ``.task:last-child`` und
  ``.subtask:last-child`` würden sonst andere Elemente treffen;
* nie erstes Kind unter einer ``> *:first-child``-Regel, außer mit Ersatzregel: In
  ``.column`` stehen die Spaltenmarken vorn, und
  ``.column > .layout-probe + .layout-probe + *`` setzt den Abstand des ersten echten
  Blocks wie ``.column > *:first-child``. ``.column`` wird für die Spaltenmarken
  positioniert (``:has(> .layout-probe)``), damit ``left:0;right:0`` die Spaltenbreite
  ergibt.
"""

from __future__ import annotations

import re

from .document_type_registry import DOCUMENT_TYPE_EXAM
from .exam_layout import ColumnBox, LayoutMarks, MarkPoint
from .exam_parts_position import PART_SPLIT_BLOCKS
from .operator_legend_blocks import OPERATORS_BLOCK_TYPE
from .page_end_probes import (
    PROBE_KIND_ANSWER,
    PROBE_KIND_COLUMN,
    PROBE_KIND_END,
    PROBE_KIND_TASK,
    find_probe_links,
    layout_probe_html,
    probe_uri,
)
from .answer_scoring import SCORING_BLOCK_TYPES

LAYOUT_PROBE_KEY = "_layout_probe"
"""Block-Option (Art, Quellindex); gesetzt nur von `annotate_layout_probes`."""
START_BLOCK_TYPES = frozenset({"task", "subtask"})
END_BLOCK_TYPES = frozenset({"evaluation", OPERATORS_BLOCK_TYPE, *PART_SPLIT_BLOCKS})
COLUMNS_BLOCK_TYPE = "columns"
_LEADING_BREAKS = re.compile(r"\s*(?:<div[^>]*\bab-pagebreak\b[^>]*>\s*</div>\s*)*")
_OPEN_TAG = re.compile(r"<[a-zA-Z][^>]*>")


def _probe_kind(block_type: str) -> str | None:
    """Markenart eines Blocktyps oder ``None`` (keine Marke): Bereichsrand, Spalten oder Ankreuzblock."""
    if block_type in SCORING_BLOCK_TYPES:
        return PROBE_KIND_ANSWER
    if block_type in START_BLOCK_TYPES:
        return PROBE_KIND_TASK
    if block_type in END_BLOCK_TYPES:
        return PROBE_KIND_END
    return PROBE_KIND_COLUMN if block_type == COLUMNS_BLOCK_TYPE else None


def annotate_layout_probes(blocks, document_type: str | None):
    """Markiert Bereichsränder einer Klausur mit (Art, Quellindex); andere Typen unverändert.

    Args:
        blocks: Blockliste, wie sie der Renderer bekommt (ihre Indizes sind die
            Quellindizes der Karte).
        document_type: Typ aus der Dateiendung; nur ``exam`` wird markiert.

    Returns:
        Neue Liste (Optionen kopiert) bzw. ``blocks`` selbst.
    """
    if document_type != DOCUMENT_TYPE_EXAM:
        return blocks
    result = []
    for index, (block_type, options, content) in enumerate(blocks):
        kind = _probe_kind(block_type)
        if kind is not None:
            options = {**(options or {}), LAYOUT_PROBE_KEY: (kind, index)}
        result.append((block_type, options, content))
    return result


def with_layout_probe(html: str, options) -> str:
    """Setzt die Marke eines Aufgaben- oder Endblocks als erstes Kind seines ersten Elements.

    Ein führendes Seitenumbruch-Element (``ab-pagebreak``, Klausurteil auf neuer
    Seite) wird übersprungen, damit die Marke auf der neuen Seite steht. Ohne Marke
    in ``options``, ohne HTML oder ohne öffnendes Element bleibt ``html`` unverändert.
    """
    probe = (options or {}).get(LAYOUT_PROBE_KEY)
    if not html or not probe or probe[0] in (PROBE_KIND_COLUMN, PROBE_KIND_ANSWER):
        return html
    tag = _OPEN_TAG.match(html, _LEADING_BREAKS.match(html).end())
    if tag is None:
        return html
    kind, index = probe
    return html[: tag.end()] + layout_probe_html(kind, index, "top") + html[tag.end():]


def answer_box_html(options, glyph: str, group: int, option: int) -> str:
    """Kästchen-Zeichen ``glyph``, in einer Klausur in den Messlink seiner Identität gehüllt.

    Ohne Marke in ``options`` (kein Klausurexport) bleibt ``glyph`` unverändert, damit
    andere Typen Byte für Byte gleich bleiben. Die Marke trägt der Ankreuzblock selbst
    (`mc`, `checkgrid`) bzw. der `--w`-Trenner des Wahlteils; gezählt wird ihr Quellindex.
    Ausgewertet in `answer_field_probes`.

    Example:
        >>> answer_box_html({}, "☐", 0, 1)
        '☐'
        >>> answer_box_html({"_layout_probe": ("answer", 4)}, "☐", 0, 1)
        "<a class='answer-probe' href='https://blattwerk.invalid/answer/4/0/1' tabindex='-1'>☐</a>"
    """
    probe = (options or {}).get(LAYOUT_PROBE_KEY)
    if not probe:
        return glyph
    return f"<a class='answer-probe' href='{probe_uri(PROBE_KIND_ANSWER, probe[1], group, option)}' tabindex='-1'>{glyph}</a>"


def column_probe_pair(options, column_number: int) -> str:
    """Markenpaar (obere und untere Kante, volle Spaltenbreite) für Spalte ``column_number`` (0-basiert).

    Leer, wenn der Spaltenbereich nicht markiert ist (keine Klausur).
    """
    probe = (options or {}).get(LAYOUT_PROBE_KEY)
    if not probe or probe[0] != PROBE_KIND_COLUMN:
        return ""
    container = probe[1]
    return layout_probe_html(
        PROBE_KIND_COLUMN, container, column_number, "top", extra_class="layout-probe-column-top"
    ) + layout_probe_html(PROBE_KIND_COLUMN, container, column_number, "bottom", extra_class="layout-probe-column-bottom")


def measure_layout(doc) -> LayoutMarks:
    """Liest alle Druckkarten-Marken aus dem PDF (vor `strip_probe_links`).

    Eine Marke zählt nur, wenn sie genau einmal vorkommt; sonst steht sie in
    ``unclear`` und fehlt (Auswertung `exam_layout`, nie geraten).
    """
    unclear: list[str] = []
    boundaries: dict[int, MarkPoint] = {}
    for kind in (PROBE_KIND_TASK, PROBE_KIND_END):
        for parts, hits in find_probe_links(doc, kind).items():
            if len(parts) != 2 or not parts[0].isdigit() or parts[1] != "top" or len(hits) != 1:
                unclear.append("/".join((kind, *parts)))
                continue
            page, rect = hits[0]
            boundaries[int(parts[0])] = MarkPoint(page, rect.x0, rect.y0)
    return LayoutMarks(boundaries, _columns(find_probe_links(doc, PROBE_KIND_COLUMN), unclear), tuple(unclear))


def _columns(found, unclear: list[str]) -> dict[int, tuple[ColumnBox, ...]]:
    """Spalten je Bereich aus den Markenpaaren; ein Bereich mit unvollständiger Spalte entfällt ganz."""
    edges: dict[tuple[int, int], dict[str, tuple[int, object]]] = {}
    for parts, hits in found.items():
        if len(parts) != 3 or not (parts[0].isdigit() and parts[1].isdigit()) or len(hits) != 1:
            unclear.append("/".join((PROBE_KIND_COLUMN, *parts)))
            continue
        edges.setdefault((int(parts[0]), int(parts[1])), {})[parts[2]] = hits[0]
    containers: dict[int, list[tuple[int, ColumnBox | None]]] = {}
    for (container, number), sides in edges.items():
        box = None
        if "top" in sides and "bottom" in sides:
            (top_page, top), (bottom_page, bottom) = sides["top"], sides["bottom"]
            box = ColumnBox(MarkPoint(top_page, top.x0, top.y0), MarkPoint(bottom_page, bottom.x0, bottom.y1), top.x1)
        containers.setdefault(container, []).append((number, box))
    result = {}
    for container, columns in containers.items():
        ordered = [box for _number, box in sorted(columns, key=lambda item: item[0])]
        if any(box is None for box in ordered):
            unclear.append(f"{PROBE_KIND_COLUMN}/{container}")
            continue
        result[container] = tuple(ordered)
    return result

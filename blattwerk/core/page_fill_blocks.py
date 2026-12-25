"""Schreibfelder mit `fill=page`: wachsen am Seitenende bis zum Satzspiegel.

Die Höhe (`rows`/`height`) bleibt das Mindestmaß. Ist das Feld das Letzte auf
seiner Seite, wächst es im fertigen PDF, bis die Seite voll ist. Steht darunter
noch etwas auf derselben Seite, bleibt es so hoch wie angegeben. Gedacht ist das
für Abschlussfelder wie „Was möchtest du mir noch mitteilen?“ in Klausuren.

Ablauf:

1. `annotate_page_fill_blocks` (in `render_html`) gibt jedem Feld mit
   `fill=page` einen dokumentweit eindeutigen Index als Laufzeitoption.
2. Der Renderer (`blatt_kern_task_render`) hüllt das Feld per
   `wrap_page_fill_html` in ``<div class='page-fill' id='page-fill-<k>'>`` mit
   zwei Messmarken (`page_end_probes`, Art ``fill``).
3. `page_end_placement` misst nach dem ersten Druck und setzt im zweiten Druck
   die Mindesthöhe des Felds. Das CSS rundet dabei auf ganze Linien bzw.
   Kästchen ab (`--page-fill-step`, ``assets/worksheet.css``).

GRENZE: Gilt nur im PDF (und damit Vorschau/PNG). Im HTML-Export gibt es keine
Seiten, das Feld behält seine Mindesthöhe. Folien (`.pbw`) rendern über einen
eigenen Pfad ohne Nummerierung; dort wirkt die Option nicht.
"""

from __future__ import annotations

from .page_end_probes import PROBE_KIND_FILL, probe_link_html

FILL_OPTION = "fill"
FILL_PAGE = "page"
FILL_VALUES = frozenset({FILL_PAGE})
PAGE_FILL_BLOCK_TYPES = frozenset({"lines", "grid", "dots", "space"})
PAGE_FILL_INDEX_KEY = "_page_fill_index"
PAGE_FILL_ELEMENT_ID_PREFIX = "page-fill-"


def wants_page_fill(block_type: str, options: dict | None) -> bool:
    """Ob ein Block ein Schreibfeld mit `fill=page` ist (Groß/Klein egal)."""
    if block_type not in PAGE_FILL_BLOCK_TYPES:
        return False
    return str((options or {}).get(FILL_OPTION) or "").strip().lower() == FILL_PAGE


def annotate_page_fill_blocks(blocks):
    """Nummeriert alle Schreibfelder mit `fill=page` in Dokumentreihenfolge.

    Spalten (`columns`/`nextcol`/`endcolumns`) sind flache Zustandsblöcke, die
    Felder darin stehen also ebenfalls in dieser Liste. Der Index landet als
    Laufzeitoption `PAGE_FILL_INDEX_KEY` in den Optionen (die Eingabeliste bleibt
    unverändert). Ein Feld, das in dieser Fassung nicht sichtbar ist, hinterlässt
    eine Lücke in der Zählung; die Messung arbeitet nur mit gefundenen Marken.

    Args:
        blocks: Blockliste ``(typ, optionen, inhalt)``.

    Returns:
        Neue Blockliste; ohne solche Felder dieselbe Liste.

    Example:
        >>> annotate_page_fill_blocks([("dots", {"fill": "page"}, "")])[0][1][PAGE_FILL_INDEX_KEY]
        0
    """
    if not any(wants_page_fill(block_type, options) for block_type, options, _content in blocks):
        return blocks
    result = []
    fill_index = 0
    for block_type, options, content in blocks:
        if wants_page_fill(block_type, options):
            options = {**options, PAGE_FILL_INDEX_KEY: fill_index}
            fill_index += 1
        result.append((block_type, options, content))
    return result


def wrap_page_fill_html(answer_html: str, options: dict | None) -> str:
    """Hüllt ein gerendertes Schreibfeld mit `fill=page` in Wrapper plus Messmarken.

    Ohne Index (`annotate_page_fill_blocks` lief nicht, z. B. bei Folien) oder ohne
    HTML (Feld in dieser Fassung ausgeblendet) bleibt das Feld unverändert. Der
    Abstand nach dem Feld wandert per CSS vom Feld auf den Wrapper, damit die untere
    Marke direkt an der Unterkante des Felds sitzt und `ProbePosition.inner_height`
    genau die Feldhöhe ist.
    """
    fill_index = (options or {}).get(PAGE_FILL_INDEX_KEY)
    if fill_index is None or not answer_html:
        return answer_html
    return (
        f"<div class='page-fill' id='{PAGE_FILL_ELEMENT_ID_PREFIX}{fill_index}'>"
        f"{probe_link_html(PROBE_KIND_FILL, fill_index, 'top')}"
        f"{answer_html}"
        f"{probe_link_html(PROBE_KIND_FILL, fill_index, 'bottom')}"
        "</div>"
    )

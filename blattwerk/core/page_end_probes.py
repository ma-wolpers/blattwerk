"""Messmarken: Elemente im fertigen PDF wiederfinden und ihre Umgebung prüfen.

Chromium kennt kein CSS „bis zum Seitenende“ oder „unten auf der Seite“, und das PDF
sagt nicht, wo eine Aufgabe steht. Blattwerk misst deshalb im gedruckten PDF. Eine
Messmarke ist ein unsichtbarer 1-px-Link mit eigener URI
``https://blattwerk.invalid/<art>/<teil>/…`` (`probe_uri`); im PDF liefert
`page.get_links()` sein Rechteck. Nach dem letzten Druck entfernt `strip_probe_links`
alle Marken aller Arten.

Arten:

* ``legend``: Operatorenliste (`operator_legend_blocks.wrap_legend_html`), rutscht
  ans Seitenende (`page_end_placement`).
* ``fill``: Schreibfeld mit `fill=page` (`page_fill_blocks.wrap_page_fill_html`),
  wächst bis zum Seitenende.
* ``task``, ``end``, ``column``: Druckkarte einer Klausur (`task_region_probes`):
  Anfang einer Aufgabe oder Teilaufgabe, Ende eines Aufgabenbereichs, Spalten.
* ``answer``: Ankreuzkästchen einer Klausur (`task_region_probes.answer_box_html`,
  ausgewertet in `answer_field_probes`).

Drei Formen: ``legend``/``fill`` sind Block-Links im Fluss (`probe_link_html`, je
1 px hoch, ein Paar ``top``/``bottom`` um das Element). Die Bereichsmarken der
Druckkarte sind absolut positioniert (`layout_probe_html`) und verschieben nichts.
Eine Antwortmarke hüllt das Kästchen-Zeichen als Inline-Link ein; ihr Rechteck ist
seine Zeichenzelle.

Dieses Modul ist die einzige Stelle für Messmarken-Format, die Suche im PDF
(`find_probe_links`), Satzspiegel und die Prüfungen „Inhalt darüber/darunter“.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import fitz

from ..styles.blatt_styles import PAGE_LAYOUTS, _css_length_to_cm, resolve_page_side_margins_cm
from .pdf_documents import open_pdf, replacing_pdf

PROBE_URI_PREFIX = "https://blattwerk.invalid/"
PROBE_KIND_LEGEND = "legend"
PROBE_KIND_FILL = "fill"
PROBE_KIND_TASK = "task"
PROBE_KIND_END = "end"
PROBE_KIND_COLUMN = "column"
PROBE_KIND_ANSWER = "answer"
PROBE_EDGES = ("top", "bottom")
_POINTS_PER_CM = 72.0 / 2.54
TOLERANCE_PT = 0.5
"""Messtoleranz (Chromium rastert auf 0,75 pt = 1 px)."""


@dataclass(frozen=True)
class ProbePosition:
    """Gemessene Lage eines Elements zwischen seinen Messmarken (pt, Seite 0-basiert).

    Attributes:
        page: Seite beider Marken.
        top: Oberkante der oberen Marke (= Oberkante des Elements samt Marken).
        bottom: Unterkante der unteren Marke.
        inner_top: Unterkante der oberen Marke (= Oberkante des Inhalts dazwischen).
        inner_bottom: Oberkante der unteren Marke (= Unterkante des Inhalts dazwischen).
    """

    page: int
    top: float
    bottom: float
    inner_top: float
    inner_bottom: float

    @property
    def inner_height(self) -> float:
        """Höhe des Inhalts zwischen den Marken in pt (ohne die Marken selbst)."""
        return self.inner_bottom - self.inner_top


@dataclass(frozen=True)
class ContentArea:
    """Satzspiegel einer Seite in pt (aus `PAGE_LAYOUTS`, wie im `@page`-CSS)."""

    left: float
    top: float
    right: float
    bottom: float


def probe_uri(kind: str, *parts) -> str:
    """URI einer Messmarke der Art ``kind``; ``parts`` sind ihre Pfadteile (meist Index und Kante).

    Example:
        >>> probe_uri(PROBE_KIND_LEGEND, 0, "top")
        'https://blattwerk.invalid/legend/0/top'
        >>> probe_uri(PROBE_KIND_COLUMN, 7, 2, "bottom")
        'https://blattwerk.invalid/column/7/2/bottom'
    """
    return PROBE_URI_PREFIX + "/".join([kind, *(str(part) for part in parts)])


def probe_link_html(kind: str, index: int, edge: str) -> str:
    """Unsichtbare 1-px-Messmarke als Block-Link (für Screenreader und Tastatur ausgeblendet).

    Die Klasse `page-end-probe` (``assets/worksheet.css``) macht den Link zu einem
    1 px hohen Block. Chromium schreibt dafür ein Link-Rechteck ins PDF.
    """
    return f"<a class='page-end-probe' href='{probe_uri(kind, index, edge)}' aria-hidden='true' tabindex='-1'></a>"


def layout_probe_html(kind: str, *parts, extra_class: str = "") -> str:
    """Absolut positionierte 1-px-Messmarke (Klasse `layout-probe`, ``assets/worksheet.css``).

    Sie nimmt keinen Platz ein und verschiebt nichts, solange sie nicht als letztes
    Kind oder als erstes Kind unter einer ``> *:first-child``-Regel steht
    (`task_region_probes` kennt die Regeln). ``extra_class`` setzt Kanten, z. B. die
    Spaltenmarken auf volle Spaltenbreite.
    """
    classes = f"layout-probe {extra_class}".strip()
    return f"<a class='{classes}' href='{probe_uri(kind, *parts)}' aria-hidden='true' tabindex='-1'></a>"


def find_probe_links(doc, kind: str) -> dict[tuple[str, ...], list[tuple[int, fitz.Rect]]]:
    """Alle Messlinks der Art ``kind`` im PDF: Pfadteile → Fundstellen (Seite 0-basiert, Rechteck in pt).

    Die einzige Suche nach Messmarken; ein Pfad kann mehrfach vorkommen (dann
    entscheidet der Aufrufer, dass er nicht eindeutig ist).

    Example:
        Die Marke ``…/legend/0/top`` erscheint als Schlüssel ``("0", "top")``.
    """
    prefix = f"{PROBE_URI_PREFIX}{kind}/"
    found: dict[tuple[str, ...], list[tuple[int, fitz.Rect]]] = {}
    for page_number, page in enumerate(doc):
        for link in page.get_links():
            uri = str(link.get("uri") or "")
            if uri.startswith(prefix):
                found.setdefault(tuple(uri[len(prefix):].split("/")), []).append((page_number, link["from"]))
    return found


def has_probes(html: str, kind: str | None = None) -> bool:
    """Ob ``html`` Messmarken enthält (``kind=None``: irgendeiner Art)."""
    return f"{PROBE_URI_PREFIX}{kind}/" in html if kind else PROBE_URI_PREFIX in html


def measure_probes(doc, kind: str) -> dict[int, ProbePosition | None]:
    """Sucht je Element der Art ``kind`` seine Messmarken; ``None`` = nicht eindeutig messbar.

    Nicht eindeutig: eine Marke fehlt oder kommt mehrfach vor, oder obere und
    untere Marke liegen auf verschiedenen Seiten (Element über einen Seitenumbruch).

    Args:
        doc: Geöffnetes PyMuPDF-Dokument.
        kind: ``PROBE_KIND_LEGEND`` oder ``PROBE_KIND_FILL``.

    Returns:
        Lage je Index, in aufsteigender Reihenfolge.
    """
    found: dict[tuple[int, str], list[tuple[int, fitz.Rect]]] = {}
    for parts, hits in find_probe_links(doc, kind).items():
        if len(parts) == 2 and parts[0].isdigit() and parts[1] in PROBE_EDGES:
            found[(int(parts[0]), parts[1])] = hits
    result: dict[int, ProbePosition | None] = {}
    for index in sorted({key[0] for key in found}):
        tops, bottoms = found.get((index, "top"), []), found.get((index, "bottom"), [])
        if len(tops) != 1 or len(bottoms) != 1 or tops[0][0] != bottoms[0][0]:
            result[index] = None
            continue
        (page, top_rect), (_page, bottom_rect) = tops[0], bottoms[0]
        result[index] = ProbePosition(page, top_rect.y0, bottom_rect.y1, top_rect.y1, bottom_rect.y0)
    return result


def content_area(page_rect, page_format: str, hole_punch_enabled: bool) -> ContentArea:
    """Satzspiegel aus Seitenrechteck und denselben Rändern wie das Stylesheet."""
    layout = PAGE_LAYOUTS.get(page_format, PAGE_LAYOUTS["a4_portrait"])
    left_cm, right_cm = resolve_page_side_margins_cm(page_format, hole_punch_enabled)
    top_pt = _css_length_to_cm(layout["page_margin_top_css"], 2.0) * _POINTS_PER_CM
    bottom_pt = _css_length_to_cm(layout["page_margin_bottom_css"], 1.5) * _POINTS_PER_CM
    return ContentArea(
        left=left_cm * _POINTS_PER_CM,
        top=top_pt,
        right=page_rect.width - right_cm * _POINTS_PER_CM,
        bottom=page_rect.height - bottom_pt,
    )


def _content_rects(page) -> list[fitz.Rect]:
    """Rechtecke aller Text-, Bild- und Zeichenblöcke einer Seite."""
    rects = [fitz.Rect(block[:4]) for block in page.get_text("blocks")]
    rects += [fitz.Rect(info["bbox"]) for info in page.get_image_info()]
    rects += [fitz.Rect(drawing["rect"]) for drawing in page.get_drawings()]
    return rects


def has_content_above(page, top_y: float, area: ContentArea) -> bool:
    """Ob auf der Seite im Satzspiegel Inhalt oberhalb von ``top_y`` endet.

    Berücksichtigt Text-, Bild- und Zeichenblöcke, deren Rechteck den Satzspiegel
    schneidet (Elemente nur im Rand, z. B. Lochmarken, zählen nicht).
    """
    area_rect = fitz.Rect(area.left, area.top, area.right, area.bottom)
    return any(rect.intersects(area_rect) and rect.y1 <= top_y - TOLERANCE_PT for rect in _content_rects(page))


def has_content_below(page, bottom_y: float, area: ContentArea) -> bool:
    """Ob auf der Seite unterhalb von ``bottom_y`` noch Inhalt im Satzspiegel steht.

    Zählt nur Text-, Bild- und Zeichenblöcke, die **ganz** im Satzspiegel liegen
    (Oberkante unter ``bottom_y``, Unterkante nicht unter dem Satzspiegel). Die
    Fußzeile mit der Seitenzahl ragt zwar von unten in den Satzspiegel hinein,
    endet aber im Rand und zählt deshalb nicht; Fließtext und Tabellen enden nie
    unter dem Satzspiegel.

    Args:
        page: PyMuPDF-Seite aus Pass 1.
        bottom_y: Unterkante des Elements in pt (untere Messmarke).
        area: Satzspiegel der Seite (`content_area`).

    Returns:
        ``True``, wenn das Element nicht das Letzte auf der Seite ist: Ein
        Verschieben oder Wachsen bis zum Seitenende würde diesen Inhalt auf die
        nächste Seite drücken.
    """
    return any(
        rect.y0 >= bottom_y + TOLERANCE_PT
        and rect.y1 <= area.bottom + TOLERANCE_PT
        and rect.x1 > area.left
        and rect.x0 < area.right
        for rect in _content_rects(page)
    )


def page_words(doc) -> list[list[str]]:
    """Sortierte Wortliste je Seite, um Inhaltswanderungen zwischen Pass 1 und 2 zu erkennen.

    Die Reihenfolge innerhalb einer Seite spielt keine Rolle (Verschieben und
    Wachsen ändern Positionen), nur welche Wörter auf welcher Seite stehen.
    """
    return [sorted(word[4] for word in page.get_text("words")) for page in doc]


def strip_probe_links(pdf_path: Path) -> None:
    """Entfernt nur die eigenen Messlinks aller Arten aus dem PDF (andere Links bleiben)."""
    with replacing_pdf(pdf_path, garbage=3) as save, open_pdf(pdf_path) as doc:
        removed = False
        for page in doc:
            for link in page.get_links():
                if str(link.get("uri") or "").startswith(PROBE_URI_PREFIX):
                    page.delete_link(link)
                    removed = True
        if removed:
            save(doc)

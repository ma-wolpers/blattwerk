"""Handout-PDF für Präsentationen: mehrere Folien auf einer A4-Seite.

Einzige Quelle für die Handout-Stufen (`HANDOUT_LAYOUTS`: Raster und
Ausrichtung je Stufe), den Vertrag (`ensure_handout_request`), die erzwungene
Render-Option (`handout_black_screen_mode`) und das Zusammensetzen
(`impose_handout`).

Ablauf in `build_worksheet`: Chromium druckt die Präsentation wie immer mit
einer Seite pro Folie; danach setzt `impose_handout` diese Seiten auf der
Staging-Arbeitsdatei als Vektorgrafik (`show_pdf_page`) in ein Raster auf
A4-Seiten (2 und 6 hoch, 4 quer), jede Folie in einem dünnen Rahmen mit leicht
abgerundeten Ecken und mit Foliennummer darunter. Folien-HTML/-CSS und
Vorschau bleiben unberührt.

Black-Screens fallen im Handout immer weg; ob schrittweise Folien (``-+``)
einzeln erscheinen, entscheidet weiter `presentation_ignore_framebreaks`
(Checkbox im Exportdialog).

GRENZE: Eine überlaufende Folie (Warnung PT002) belegt mehrere PDF-Seiten; das
Handout zählt dann PDF-Seiten statt Folien, ab dort verschieben sich die
Nummern. PT002 meldet den Überlauf bereits.
GRENZE: Nur PDF-Export; Vorschau, PNG, PPTX und HTML zeigen weiter einzelne Folien.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import NamedTuple

import fitz

from .document_type_registry import has_slide_layout
from .pdf_running_elements import running_font_file
from .pdf_documents import open_pdf, replacing_pdf
from .pdf_text_stamp_adapter import ALIGN_CENTER, draw_box, stamp_line


class HandoutLayout(NamedTuple):
    """Raster und Papierausrichtung einer Handout-Stufe."""

    columns: int
    rows: int
    landscape: bool

    @property
    def paper(self) -> str:
        """PyMuPDF-Papiername (``"a4"`` hoch, ``"a4-l"`` quer)."""
        return "a4-l" if self.landscape else "a4"

    @property
    def orientation_label(self) -> str:
        """Ausrichtung für Hinweistexte: ``"hoch"`` oder ``"quer"``."""
        return "quer" if self.landscape else "hoch"


HANDOUT_OFF = 1
"""Eine Folie pro Seite = normales Präsentations-PDF (kein Handout)."""

HANDOUT_LAYOUTS = {
    HANDOUT_OFF: None,
    2: HandoutLayout(columns=1, rows=2, landscape=False),
    4: HandoutLayout(columns=2, rows=2, landscape=True),
    6: HandoutLayout(columns=2, rows=3, landscape=False),
}
"""Folien pro Seite → Raster und Ausrichtung; ``None`` = aus. 4 steht quer, weil
2×2-Folien im 16:9-Format dort deutlich größer werden als auf A4 hoch."""

HANDOUT_OPTIONS = tuple(HANDOUT_LAYOUTS)
"""Wählbare Stufen in Anzeigereihenfolge (Exportdialog, Einstellungen)."""

_CM = 72 / 2.54
PAGE_MARGIN_PT = 1.5 * _CM
COLUMN_GAP_PT = 0.8 * _CM
ROW_GAP_PT = 0.6 * _CM
NUMBER_FONT_SIZE_PT = 9.0
NUMBER_GAP_PT = 3.0
"""Abstand zwischen Rahmenunterkante und Nummernzeile."""
NUMBER_LINE_PT = NUMBER_FONT_SIZE_PT * 1.6
"""Höhe der Nummernbox; muss die feste Zeilenhöhe von `stamp_line` aufnehmen."""
FRAME_WIDTH_PT = 0.5
FRAME_RADIUS_PT = 0.2 * _CM
"""Eckenradius des Rahmens (leicht abgerundet, 2 mm)."""
FRAME_INSET_PT = FRAME_RADIUS_PT * (1 - 1 / math.sqrt(2)) + FRAME_WIDTH_PT
"""Abstand Folie ↔ Rahmen: so viel, dass die eckige Folie nicht über die runde
Rahmenecke hinausragt (Abstand Ecke ↔ Bogen = r·(1-1/√2)) plus Linienstärke."""
FRAME_COLOR = (0.6, 0.6, 0.6)
NUMBER_COLOR = (0.35, 0.35, 0.35)


def handout_active(per_page: int) -> bool:
    """Ob ``per_page`` ein echtes Handout (mehr als eine Folie pro Seite) bedeutet."""
    return HANDOUT_LAYOUTS.get(per_page) is not None


def handout_stage_description(per_page: int) -> str:
    """Kurzbeschreibung einer Stufe für Exportdialog und Einstellungen (eine Quelle).

    Example:
        >>> handout_stage_description(4)
        '4 Folien auf A4 quer'
        >>> handout_stage_description(HANDOUT_OFF)
        'jede Folie auf eigener Seite im Folienformat'
    """
    layout = HANDOUT_LAYOUTS[per_page]
    if layout is None:
        return "jede Folie auf eigener Seite im Folienformat"
    return f"{per_page} Folien auf A4 {layout.orientation_label}"


def ensure_handout_request(per_page: int, *, document_type: str, output_suffix: str) -> None:
    """Prüft den Handout-Vertrag *vor* dem Build; die UI bietet Ungültiges gar nicht an.

    Args:
        per_page: Folien pro Seite, eine Stufe aus `HANDOUT_OPTIONS`.
        document_type: Typ aus der Dateiendung (nur Typen mit Folien-Layout).
        output_suffix: Endung der Ausgabedatei (nur ``.pdf``).

    Raises:
        ValueError: unbekannte Stufe, Handout an einem Typ ohne Folien-Layout
            oder an einer Nicht-PDF-Ausgabe.
    """
    if per_page not in HANDOUT_LAYOUTS:
        raise ValueError(f"Unbekannte Handout-Stufe: {per_page!r} (erlaubt: {HANDOUT_OPTIONS})")
    if not handout_active(per_page):
        return
    if not has_slide_layout(document_type):
        raise ValueError(f"Handout gibt es für den Dokumenttyp {document_type!r} nicht.")
    if output_suffix.lower() != ".pdf":
        raise ValueError("Handout gibt es nur für PDF-Ausgaben.")


def handout_black_screen_mode(per_page: int, black_screen_mode: str) -> str:
    """Black-Screen-Modus für `render_html`: im Handout immer ``"none"``.

    Ein schwarzes Feld auf Papier ist nutzlos; diese Funktion ist die eine
    Stelle dafür -- der Dialog graut die Black-Screen-Wahl nur aus.
    Schrittweise Folien bleiben dagegen wählbar (`presentation_ignore_framebreaks`).

    Example:
        >>> handout_black_screen_mode(2, "both")
        'none'
        >>> handout_black_screen_mode(HANDOUT_OFF, "both")
        'both'
    """
    return "none" if handout_active(per_page) else black_screen_mode


def handout_tile_boxes(page_size, slide_size, per_page: int):
    """Berechnet je Rasterzelle den Folienrahmen und die Nummernbox darunter.

    Der Rahmen wird seitenverhältnistreu so groß wie möglich in seine Zelle
    eingepasst (abzüglich Nummernzeile); Rahmen plus Nummer stehen horizontal
    und vertikal zentriert in der Zelle. Die Folie selbst sitzt um
    `FRAME_INSET_PT` eingerückt im Rahmen (`impose_handout`). Zellen laufen
    zeilenweise von links oben nach rechts unten.

    Args:
        page_size: ``(Breite, Höhe)`` der Handout-Seite in pt.
        slide_size: ``(Breite, Höhe)`` der Folie in pt.
        per_page: aktive Stufe aus `HANDOUT_LAYOUTS`.

    Returns:
        Liste von ``(frame_box, number_box)``, je ``(x0, y0, x1, y1)`` in pt;
        so viele Einträge wie Folien pro Seite.

    Example:
        >>> boxes = handout_tile_boxes((595.0, 842.0), (960.0, 540.0), 2)
        >>> len(boxes), round(boxes[0][0][2] - boxes[0][0][0], 1)
        (2, 510.0)
    """
    layout = HANDOUT_LAYOUTS[per_page]
    page_w, page_h = page_size
    slide_w, slide_h = slide_size
    cell_w = (page_w - 2 * PAGE_MARGIN_PT - (layout.columns - 1) * COLUMN_GAP_PT) / layout.columns
    cell_h = (page_h - 2 * PAGE_MARGIN_PT - (layout.rows - 1) * ROW_GAP_PT) / layout.rows
    caption_h = NUMBER_GAP_PT + NUMBER_LINE_PT
    scale = min(cell_w / slide_w, (cell_h - caption_h) / slide_h)
    tile_w, tile_h = slide_w * scale, slide_h * scale
    boxes = []
    for index in range(layout.columns * layout.rows):
        row, column = divmod(index, layout.columns)
        cell_x = PAGE_MARGIN_PT + column * (cell_w + COLUMN_GAP_PT)
        cell_y = PAGE_MARGIN_PT + row * (cell_h + ROW_GAP_PT)
        x0 = cell_x + (cell_w - tile_w) / 2
        y0 = cell_y + (cell_h - tile_h - caption_h) / 2
        frame_box = (x0, y0, x0 + tile_w, y0 + tile_h)
        number_top = y0 + tile_h + NUMBER_GAP_PT
        boxes.append((frame_box, (x0, number_top, x0 + tile_w, number_top + NUMBER_LINE_PT)))
    return boxes


def _inset_box(box, inset):
    """Verkleinert ``(x0, y0, x1, y1)`` an allen Seiten um ``inset`` pt."""
    x0, y0, x1, y1 = box
    return (x0 + inset, y0 + inset, x1 - inset, y1 - inset)


def impose_handout(pdf_path, per_page: int) -> int:
    """Ersetzt das Folien-PDF ``pdf_path`` durch sein Handout.

    Jede Seite des gedruckten PDFs ist eine Folie; sie wird als Vektorgrafik
    eingerückt in die nächste freie Rasterzelle gesetzt, mit abgerundetem
    Rahmen (`draw_box`) und Foliennummer (`stamp_line`, Schrift der
    Laufelemente). Papier und Raster kommen aus `HANDOUT_LAYOUTS`. Gespeichert
    wird über `replacing_pdf`. Bei ``HANDOUT_OFF`` bleibt die Datei unverändert.

    Args:
        pdf_path: Staging-Arbeitsdatei der Präsentation; wird ersetzt.
        per_page: Stufe aus `HANDOUT_OPTIONS`.

    Returns:
        Anzahl der Handout-Seiten (0 bei ``HANDOUT_OFF``).
    """
    if not handout_active(per_page):
        return 0
    pdf_path = Path(pdf_path)
    font_file = running_font_file()
    paper = fitz.paper_rect(HANDOUT_LAYOUTS[per_page].paper)
    with replacing_pdf(pdf_path) as save:
        with open_pdf(pdf_path) as slides, fitz.open() as handout:
            for sheet_index in range(math.ceil(slides.page_count / per_page)):
                page = handout.new_page(width=paper.width, height=paper.height)
                first = sheet_index * per_page
                for offset in range(min(per_page, slides.page_count - first)):
                    slide_number = first + offset
                    slide_rect = slides[slide_number].rect
                    frame_box, number_box = handout_tile_boxes(
                        (paper.width, paper.height), (slide_rect.width, slide_rect.height), per_page
                    )[offset]
                    page.show_pdf_page(fitz.Rect(*_inset_box(frame_box, FRAME_INSET_PT)), slides, slide_number)
                    draw_box(
                        page, frame_box, stroke=FRAME_COLOR, fill=None, width=FRAME_WIDTH_PT,
                        radius_pt=FRAME_RADIUS_PT,
                    )
                    stamp_line(
                        page, number_box, str(slide_number + 1),
                        font_file=font_file, size=NUMBER_FONT_SIZE_PT, color=NUMBER_COLOR, align=ALIGN_CENTER,
                    )
            page_count = handout.page_count
            save(handout)
    return page_count

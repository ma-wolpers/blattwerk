"""Handout-PDF für Präsentationen: mehrere Folien auf einer A4-Hochformat-Seite.

Einzige Quelle für die Handout-Stufen (`HANDOUT_GRIDS`), den Vertrag
(`ensure_handout_request`), die erzwungenen Render-Optionen
(`handout_render_options`) und das Zusammensetzen (`impose_handout`).

Ablauf in `build_worksheet`: Chromium druckt die Präsentation wie immer mit
einer Seite pro Folie; danach setzt `impose_handout` diese Seiten auf der
Staging-Arbeitsdatei als Vektorgrafik (`show_pdf_page`) in ein Raster auf
A4-Hochformat-Seiten, jede Folie mit dünnem Rahmen und Foliennummer darunter.
Folien-HTML/-CSS und Vorschau bleiben unberührt.

GRENZE: Eine überlaufende Folie (Warnung PT002) belegt mehrere PDF-Seiten; das
Handout zählt dann PDF-Seiten statt Folien, ab dort verschieben sich die
Nummern. PT002 meldet den Überlauf bereits.
GRENZE: Nur PDF-Export; Vorschau, PNG, PPTX und HTML zeigen weiter einzelne Folien.
"""

from __future__ import annotations

import math
from pathlib import Path

import fitz

from .document_type_registry import has_slide_layout
from .pdf_running_elements import running_font_file
from .pdf_text_stamp_adapter import ALIGN_CENTER, draw_box, replacing_pdf, stamp_line

HANDOUT_OFF = 1
"""Eine Folie pro Seite = normales Präsentations-PDF (kein Handout)."""

HANDOUT_GRIDS = {HANDOUT_OFF: None, 2: (1, 2), 4: (2, 2), 6: (2, 3)}
"""Folien pro Seite → Raster ``(Spalten, Zeilen)`` auf A4 hoch; ``None`` = aus."""

HANDOUT_OPTIONS = tuple(HANDOUT_GRIDS)
"""Wählbare Stufen in Anzeigereihenfolge (Exportdialog)."""

HANDOUT_PAPER = "a4"
"""PyMuPDF-Papiername der Handout-Seite (Hochformat)."""

_CM = 72 / 2.54
PAGE_MARGIN_PT = 1.5 * _CM
COLUMN_GAP_PT = 0.8 * _CM
ROW_GAP_PT = 0.6 * _CM
NUMBER_FONT_SIZE_PT = 9.0
NUMBER_GAP_PT = 3.0
"""Abstand zwischen Folienunterkante und Nummernzeile."""
NUMBER_LINE_PT = NUMBER_FONT_SIZE_PT * 1.6
"""Höhe der Nummernbox; muss die feste Zeilenhöhe von `stamp_line` aufnehmen."""
FRAME_WIDTH_PT = 0.5
FRAME_COLOR = (0.6, 0.6, 0.6)
NUMBER_COLOR = (0.35, 0.35, 0.35)


def handout_active(per_page: int) -> bool:
    """Ob ``per_page`` ein echtes Handout (mehr als eine Folie pro Seite) bedeutet."""
    return HANDOUT_GRIDS.get(per_page) is not None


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
    if per_page not in HANDOUT_GRIDS:
        raise ValueError(f"Unbekannte Handout-Stufe: {per_page!r} (erlaubt: {HANDOUT_OPTIONS})")
    if not handout_active(per_page):
        return
    if not has_slide_layout(document_type):
        raise ValueError(f"Handout gibt es für den Dokumenttyp {document_type!r} nicht.")
    if output_suffix.lower() != ".pdf":
        raise ValueError("Handout gibt es nur für PDF-Ausgaben.")


def handout_render_options(per_page: int, black_screen_mode: str, ignore_framebreaks: bool) -> tuple[str, bool]:
    """Render-Optionen, die im Handout erzwungen werden.

    Ein Handout zeigt nur echte Inhaltsfolien: keine Black-Screens und von
    schrittweisen Folien (``-+``) nur die finale. Diese Funktion ist die eine
    Stelle dafür -- der Dialog graut die Optionen nur aus.

    Example:
        >>> handout_render_options(2, "both", False)
        ('none', True)
        >>> handout_render_options(HANDOUT_OFF, "both", False)
        ('both', False)

    Returns:
        ``(black_screen_mode, ignore_framebreaks)`` für `render_html`.
    """
    if handout_active(per_page):
        return "none", True
    return black_screen_mode, ignore_framebreaks


def handout_tile_boxes(page_size, slide_size, per_page: int):
    """Berechnet je Rasterzelle die Folienfläche und die Nummernbox darunter.

    Die Folie wird seitenverhältnistreu so groß wie möglich in ihre Zelle
    eingepasst (abzüglich Nummernzeile); Folie plus Nummer stehen horizontal
    und vertikal zentriert in der Zelle. Zellen laufen zeilenweise von links
    oben nach rechts unten.

    Args:
        page_size: ``(Breite, Höhe)`` der Handout-Seite in pt.
        slide_size: ``(Breite, Höhe)`` der Folie in pt.
        per_page: aktive Stufe aus `HANDOUT_GRIDS`.

    Returns:
        Liste von ``(slide_box, number_box)``, je ``(x0, y0, x1, y1)`` in pt;
        so viele Einträge wie Folien pro Seite.

    Example:
        >>> boxes = handout_tile_boxes((595.0, 842.0), (960.0, 540.0), 2)
        >>> len(boxes), round(boxes[0][0][2] - boxes[0][0][0], 1)
        (2, 510.0)
    """
    columns, rows = HANDOUT_GRIDS[per_page]
    page_w, page_h = page_size
    slide_w, slide_h = slide_size
    cell_w = (page_w - 2 * PAGE_MARGIN_PT - (columns - 1) * COLUMN_GAP_PT) / columns
    cell_h = (page_h - 2 * PAGE_MARGIN_PT - (rows - 1) * ROW_GAP_PT) / rows
    caption_h = NUMBER_GAP_PT + NUMBER_LINE_PT
    scale = min(cell_w / slide_w, (cell_h - caption_h) / slide_h)
    tile_w, tile_h = slide_w * scale, slide_h * scale
    boxes = []
    for index in range(columns * rows):
        row, column = divmod(index, columns)
        cell_x = PAGE_MARGIN_PT + column * (cell_w + COLUMN_GAP_PT)
        cell_y = PAGE_MARGIN_PT + row * (cell_h + ROW_GAP_PT)
        x0 = cell_x + (cell_w - tile_w) / 2
        y0 = cell_y + (cell_h - tile_h - caption_h) / 2
        slide_box = (x0, y0, x0 + tile_w, y0 + tile_h)
        number_top = y0 + tile_h + NUMBER_GAP_PT
        boxes.append((slide_box, (x0, number_top, x0 + tile_w, number_top + NUMBER_LINE_PT)))
    return boxes


def impose_handout(pdf_path, per_page: int) -> int:
    """Ersetzt das Folien-PDF ``pdf_path`` durch sein Handout.

    Jede Seite des gedruckten PDFs ist eine Folie; sie wird als Vektorgrafik
    in die nächste freie Rasterzelle gesetzt, mit Rahmen (`draw_box`) und
    Foliennummer (`stamp_line`, Schrift der Laufelemente). Gespeichert wird
    über `replacing_pdf`. Bei ``HANDOUT_OFF`` bleibt die Datei unverändert.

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
    paper = fitz.paper_rect(HANDOUT_PAPER)
    with replacing_pdf(pdf_path) as save:
        with fitz.open(pdf_path) as slides, fitz.open() as handout:
            for sheet_index in range(math.ceil(slides.page_count / per_page)):
                page = handout.new_page(width=paper.width, height=paper.height)
                first = sheet_index * per_page
                for offset in range(min(per_page, slides.page_count - first)):
                    slide_number = first + offset
                    slide_rect = slides[slide_number].rect
                    slide_box, number_box = handout_tile_boxes(
                        (paper.width, paper.height), (slide_rect.width, slide_rect.height), per_page
                    )[offset]
                    page.show_pdf_page(fitz.Rect(*slide_box), slides, slide_number)
                    draw_box(page, slide_box, stroke=FRAME_COLOR, fill=None, width=FRAME_WIDTH_PT)
                    stamp_line(
                        page, number_box, str(slide_number + 1),
                        font_file=font_file, size=NUMBER_FONT_SIZE_PT, color=NUMBER_COLOR, align=ALIGN_CENTER,
                    )
            page_count = handout.page_count
            save(handout)
    return page_count

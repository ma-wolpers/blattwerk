"""Laufende PDF-Elemente: Kopf-/Fusszeile, Seitenzahlen und Copyright nachtraeglich in
die von Chromium gedruckte PDF stempeln.

Fachliche Regeln (was wo steht) leben hier; Geometrie und Schrift sind Daten in
`blattwerk/styles/blatt_styles_data.py` (`RUNNING_ELEMENT_LAYOUTS`, `RUNNING_ELEMENT_FONT_KEY`,
`RUNNING_BADGE_STYLE`), alle PyMuPDF-Aufrufe im Adapter `pdf_text_stamp_adapter.py`.

Alle Laufelemente nutzen *eine* mitgelieferte Unicode-Schrift. Zeichen ohne Glyphe
(Emoji) entfallen, zu lange Texte werden auf eine Zeile gekuerzt, und ein Element, das
trotzdem nicht passt, wirft `StampError` - es fehlt nie still.
"""

from __future__ import annotations

from pathlib import Path

from ..styles.blatt_styles import (
    RUNNING_BADGE_STYLE,
    RUNNING_ELEMENT_FONT_KEY,
    RUNNING_ELEMENT_GAP_PT,
    RUNNING_ELEMENT_LAYOUTS,
    RUNNING_LARGE_MIN_LONG_SIDE_PT,
    resolve_pdf_running_colors,
)
from ..styles.bundled_fonts import bundled_font_file
from .blatt_kern_shared import get_current_school_year_label
from .core_files import core_files
from .document_language import DEFAULT_LANGUAGE, label
from .pdf_text_stamp_adapter import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_RIGHT,
    PYMUPDF_AVAILABLE,
    draw_box,
    font_ascender,
    open_pdf_pages,
    stamp_line,
    stamp_text_at,
    text_width,
)

PAGE_NUMBER_COLOR = (0.0, 0.0, 0.0)


def is_large_running_layout(width_pt: float, height_pt: float) -> bool:
    """Decide whether a page gets the large running-elements layout.

    The longer page edge decides, so A4 landscape (842 x 595 pt) is treated like A4
    portrait. Checking only the height (the former rule) put A4 landscape into the
    compact A5 layout with small header/footer fonts.

    Args:
        width_pt: Page width in PDF points.
        height_pt: Page height in PDF points.

    Example:
        >>> is_large_running_layout(842, 595), is_large_running_layout(595, 420)
        (True, False)
    """
    return max(width_pt, height_pt) > RUNNING_LARGE_MIN_LONG_SIDE_PT


def running_layout(width_pt: float, height_pt: float) -> dict:
    """Absolute Geometrie (pt) der Laufelemente fuer eine Seite.

    Rechnet die seitenunabhaengigen Daten aus `RUNNING_ELEMENT_LAYOUTS` (Abstaende ab
    Unterkante) in absolute Koordinaten um.

    Example:
        >>> running_layout(595, 842)["footer_bottom"]
        826
    """
    data = RUNNING_ELEMENT_LAYOUTS["large" if is_large_running_layout(width_pt, height_pt) else "compact"]
    layout = dict(data)
    layout["width"] = width_pt
    layout["footer_top"] = height_pt - data["footer_top_from_bottom"]
    layout["footer_bottom"] = height_pt - data["footer_bottom_from_bottom"]
    return layout


def page_number_top(width_pt: float, height_pt: float) -> float:
    """Oberkante der Seitenzahlzeile in pt, wie `_stamp_footer` sie stempelt.

    Die Seitenzahl sitzt höher als die übrige Fußzeile und ragt deshalb von unten in
    den Satzspiegel. Inhalt, der erst nach dem Druck bis ans Seitenende gezogen wird
    (`page_end_placement`), muss über dieser Kante enden. Die Zeilenoberkante
    (Grundlinie minus Oberlänge) liegt etwas über den sichtbaren Ziffern und ist
    damit eine sichere Grenze.

    Args:
        width_pt: Seitenbreite in pt.
        height_pt: Seitenhöhe in pt.
    """
    layout = running_layout(width_pt, height_pt)
    baseline = layout["footer_bottom"] - layout["page_number_baseline_lift"]
    return baseline - font_ascender(running_font_file(), layout["page_number_font_size"])


def running_font_file() -> str:
    """Schriftdatei aller Laufelemente (Katalog `bundled_fonts`, Schluessel aus den Daten)."""
    return str(bundled_font_file(RUNNING_ELEMENT_FONT_KEY))


def normalize_running_title(title) -> str:
    """Titel fuer die Kopfzeile: Gedankenstriche zu ``-``, Rand-Leerraum weg.

    Example:
        >>> normalize_running_title("  A – B ")
        'A - B'
    """
    return (title or "").replace("–", "-").replace("—", "-").strip()


def annotate_pdf_running_elements(
    pdf_path, title, copyright_text, print_profile="standard", include_solutions=False, language=DEFAULT_LANGUAGE
):
    """Stempelt Copyright, Seitenzahlen und (ab Seite 2) Titel und Kopf-Label in die PDF.

    - Fusszeile: Copyright links, "Seite i von n" rechts (nur bei mehreren Seiten).
    - Kopfzeile ab Seite 2: Titel links zur Zuordbarkeit; rechts das Schuljahr oder
      in der Loesungsfassung ein Badge "Lösungsversion".

    Alle drei Texte kommen in der Dokumentsprache ``language`` aus der Label-Tabelle
    (`document_language.label`); ohne Angabe der Programm-Standard Deutsch.

    Ohne PyMuPDF oder ohne Datei passiert nichts (bisheriges Verhalten).

    Raises:
        StampError: Ein Element passt trotz Kuerzung nicht oder die PDF ist leer.
    """
    pdf_path = Path(pdf_path)
    if not PYMUPDF_AVAILABLE or not core_files().exists(pdf_path):
        return

    colors = resolve_pdf_running_colors(print_profile)
    font_file = running_font_file()
    title_text = normalize_running_title(title)
    if include_solutions:
        right_label = label("solution_version", language)
    else:
        right_label = get_current_school_year_label(language=language)

    with open_pdf_pages(pdf_path) as pages:
        page_count = len(pages)
        for index, (page, (width, height)) in enumerate(pages):
            layout = running_layout(width, height)
            _stamp_footer(page, layout, font_file, copyright_text or "", index, page_count, colors, language)
            if index > 0:
                _stamp_header(page, layout, font_file, title_text, right_label, include_solutions, colors)


def _stamp_footer(page, layout, font_file, copyright_text, index, page_count, colors, language=DEFAULT_LANGUAGE):
    """Fusszeile einer Seite: Seitenzahl rechts, Copyright links im verbleibenden Platz.

    Die Seitenzahl kommt zuerst, damit das Copyright um ihre Breite plus Abstand
    gekuerzt werden kann, statt sie zu ueberlappen. Ihr Text ("Seite i von n")
    kommt in der Dokumentsprache ``language``.
    """
    reserved = 0.0
    if page_count > 1:
        number_text = label("page_of", language, page=index + 1, pages=page_count)
        size = layout["page_number_font_size"]
        number_width = text_width(font_file, number_text, size)
        x = max(layout["side_inset"], layout["width"] - layout["side_inset"] - number_width)
        y = layout["footer_bottom"] - layout["page_number_baseline_lift"]
        stamp_text_at(page, x, y, number_text, font_file=font_file, size=size, color=PAGE_NUMBER_COLOR)
        reserved = number_width + RUNNING_ELEMENT_GAP_PT

    box = (
        layout["side_inset"],
        layout["footer_top"],
        max(layout["side_inset"] + 1, layout["width"] - layout["side_inset"] - reserved),
        layout["footer_bottom"],
    )
    stamp_line(
        page, box, copyright_text,
        font_file=font_file, size=layout["footer_font_size"], color=colors["footer_color"], align=ALIGN_LEFT,
    )


def _stamp_header(page, layout, font_file, title_text, right_label, include_solutions, colors):
    """Kopfzeile ab Seite 2: rechtes Label/Badge zuerst, dann der Titel im Restplatz."""
    left = layout["side_inset"]
    right = layout["width"] - layout["side_inset"]
    top, bottom = layout["header_top"], layout["header_bottom"]
    size = layout["header_font_size"]

    label_width = 0.0
    if include_solutions:
        label_width = _stamp_solution_badge(page, layout, font_file, right_label)
    elif right_label:
        label_width = text_width(font_file, right_label, size)
        stamp_line(
            page, (left, top, right, bottom), right_label,
            font_file=font_file, size=size, color=colors["running_title_color"], align=ALIGN_RIGHT,
        )

    if title_text:
        reserved = label_width + RUNNING_ELEMENT_GAP_PT if label_width else 0.0
        stamp_line(
            page, (left, top, max(left + 1, right - reserved), bottom), title_text,
            font_file=font_file, size=size, color=colors["running_title_color"], align=ALIGN_LEFT,
        )


def _stamp_solution_badge(page, layout, font_file, badge_text) -> float:
    """Zeichnet das Lösungs-Badge (deutsch "Lösungsversion") rechts in die Kopfzeile.

    Args:
        badge_text: Text in der Dokumentsprache (Label `solution_version`); die
            Geometrie kommt aus `RUNNING_BADGE_STYLE`.

    Returns:
        Die Badge-Breite in pt, damit der Titel links davor Platz laesst.
    """
    style = RUNNING_BADGE_STYLE
    size = max(8, layout["header_font_size"] - 1)
    width = text_width(font_file, badge_text, size) + 2 * style["horizontal_pad"]
    top, bottom = layout["header_top"], layout["header_bottom"]
    x1 = layout["width"] - layout["side_inset"]
    x0 = max(layout["side_inset"], x1 - width)
    y0 = top + style["vertical_pad"]
    y1 = min(bottom - 1, y0 + max(style["min_height"], (bottom - top) - 2))

    draw_box(page, (x0, y0, x1, y1), stroke=style["stroke"], fill=style["fill"], width=style["stroke_width"])
    stamp_line(
        page, (x0, y0, x1, y1), badge_text,
        font_file=font_file, size=size, color=style["stroke"], align=ALIGN_CENTER,
    )
    return width

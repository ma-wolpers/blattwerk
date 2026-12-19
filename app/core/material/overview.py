"""Übersicht (Ansicht `overview`): das Lehrkraftblatt neben den Druckbögen.

Die Druckbögen sind zum Ausschneiden da; die Übersicht zeigt der Lehrkraft auf
A4 hochkant, *was* sie druckt -- ohne Kopien und ohne Schnittlinien. Jede
Unterart bestimmt ihre Übersicht selbst (`MaterialKind.overview`). Dieses
Modul liefert den Rahmen (`overview_document`: Seite, Kopfzeile) und die
Übersicht der Textkarten (`gallery_html`: jede verschiedene Karte einmal,
nummeriert und verkleinert). Spätere Unterarten (Domino: Lösungskette) setzen
eigenen Inhalt in denselben Rahmen.

Die verkleinerten Karten nutzen dieselben Feld-Regeln und dasselbe Fit-Script
wie die Druckbögen (`sheet.field_stylesheet`, `sheet.fit_script`), maßstäblich
verkleinert: Seitenverhältnis, Rand und damit der Umbruch entsprechen dem
Druck, auch bei `schriftgroesse: einheitlich`.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from math import ceil

from .model import Card, Section
from .options import KindLayout, MaterialOptions
from .sheet import card_html, cell_size_mm, field_stylesheet, fit_script

PAGE_MARGIN_MM = 15
"""Rand der Übersichtsseite; großzügig, damit kein Drucker etwas abschneidet."""

GALLERY_COLUMNS = 4
GALLERY_GAP_MM = 4
_CONTENT_WIDTH_MM = 210 - 2 * PAGE_MARGIN_MM

_PAGE_CSS = f"""
@page {{ size: A4 portrait; margin: {PAGE_MARGIN_MM}mm; }}
html, body {{ margin: 0; padding: 0; background: #fff; color: #000; font-family: Arial, "Segoe UI", sans-serif; }}
.kopf h1 {{ font-size: 14pt; margin: 0 0 1mm 0; }}
.kopf p {{ font-size: 9pt; margin: 0 0 5mm 0; color: #444; }}
"""


@dataclass(frozen=True)
class OverviewInput:
    """Alles, was eine Unterart für ihre Übersicht braucht.

    Attributes:
        title: Titel des Dokuments.
        kind_label: Anzeigename der Unterart (für die Kopfzeile).
        sections: Die nicht-leeren Abschnitte der Quelle (z. B. für eine
            Lösungskette, die die Druckreihenfolge nicht verrät).
        cards: Die Karten der Unterart in Druckreihenfolge, ohne Kopien.
        options: Aufgelöste Optionen.
        layout: Raster der Unterart.
    """

    title: str
    kind_label: str
    sections: tuple[Section, ...]
    cards: tuple[Card, ...]
    options: MaterialOptions
    layout: KindLayout


def sheet_count(source: OverviewInput) -> int:
    """Anzahl der Druckbögen (A4-Seiten), die die Karten samt Kopien brauchen."""
    return ceil(len(source.cards) * source.options.kopien / source.options.pro_seite)


def sheet_summary(source: OverviewInput) -> str:
    """Kennzahlen der Druckbögen für die Kopfzeile, z. B. „24 Karten auf 2 Druckbögen (12 pro Seite)“."""
    printed = len(source.cards) * source.options.kopien
    pages = sheet_count(source)
    return (
        f"{printed} Karte{'n' if printed != 1 else ''} auf {pages} Druckb{'ögen' if pages != 1 else 'ogen'} "
        f"({source.options.pro_seite} pro Seite)"
    )


def overview_document(source: OverviewInput, details: str, body: str, *, extra_css: str = "", script: str = "") -> str:
    """Vollständiges HTML der Übersicht: Kopfzeile, Inhalt der Unterart, optional ein Script.

    Args:
        source: Die Übersichtsdaten (Titel, Unterart).
        details: Zweite Kopfzeile nach „Übersicht · Unterart · “ (Kennzahlen).
        body: Fertiges HTML des Inhalts.
        extra_css: Zusätzliche Regeln der Unterart.
        script: Script am Ende von `<body>` (z. B. das Fit-Script).
    """
    head = (
        f'<header class="kopf"><h1>{escape(source.title)}</h1>'
        f"<p>Übersicht · {escape(source.kind_label)} · {escape(details)}</p></header>"
    )
    return (
        "<!DOCTYPE html>\n<html lang=\"de\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{escape(source.title)} – Übersicht</title>\n<style>{_PAGE_CSS}{extra_css}</style>\n</head>\n"
        f"<body>\n{head}\n{body}\n{script}\n</body>\n</html>\n"
    )


def _distinct_with_counts(cards: tuple[Card, ...]) -> list[tuple[Card, int]]:
    """Jede verschiedene Karte einmal (erste Fundstelle zählt) mit ihrer Anzahl in der Quelle."""
    counts: dict[Card, int] = {}
    for card in cards:
        counts[card] = counts.get(card, 0) + 1
    return list(counts.items())


def gallery_html(source: OverviewInput) -> str:
    """Übersicht der Textkarten (Schilder, Karten): jede verschiedene Karte einmal, nummeriert, verkleinert.

    Die Karten stehen zu viert nebeneinander, maßstäblich verkleinert aus der
    Rasterzelle des Druckbogens; der Rand (`rand`) schrumpft im selben Maß.
    Über jeder Karte steht ihre Nummer, und wenn sie mehr als einmal gedruckt
    wird, wie oft (Vorkommen in der Quelle × `kopien`).
    """
    cell_width, cell_height = cell_size_mm(source.options, source.layout)
    mini_width = (_CONTENT_WIDTH_MM - (GALLERY_COLUMNS - 1) * GALLERY_GAP_MM) / GALLERY_COLUMNS
    scale = mini_width / cell_width
    css = (
        f".galerie {{ display: flex; flex-wrap: wrap; gap: {GALLERY_GAP_MM}mm; }}\n"
        f".galerie figure {{ margin: 0; width: {mini_width:g}mm; break-inside: avoid; page-break-inside: avoid; }}\n"
        ".galerie figcaption { font-size: 9pt; color: #444; margin-bottom: 1mm; }\n"
        f".karte {{ box-sizing: border-box; width: {mini_width:g}mm; height: {cell_height * scale:g}mm; "
        "overflow: hidden; display: flex; border: 0.2mm solid #999; }\n"
        + field_stylesheet(source.options.rand_mm * scale, source.options.fett)
    )
    distinct = _distinct_with_counts(source.cards)
    figures = []
    for number, (card, count) in enumerate(distinct, start=1):
        printed = count * source.options.kopien
        caption = f"<b>{number}</b>" + (f" · {printed}×" if printed > 1 else "")
        figures.append(f"<figure><figcaption>{caption}</figcaption>{card_html(card)}</figure>")
    details = sheet_summary(source)
    if len(distinct) > 1:
        details = f"{len(distinct)} verschiedene · {details}"
    body = '<main class="galerie">' + "".join(figures) + "</main>"
    return overview_document(source, details, body, extra_css=css, script=fit_script(source.options))

"""Reine Datentypen des Material-Typs: Quellabschnitte und druckbare Karten.

Bewusst ohne Logik und ohne Importe aus dem Paket, damit Unterart-Module,
Registry und Parser sie nutzen können, ohne Importzyklen zu erzeugen.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    """Ein nicht-leerer Abschnitt des Rumpfs zwischen zwei `---`-Trennern.

    Attributes:
        text: Abschnittstext ohne führende/abschließende Leerzeilen; jede
            Zeile ist links und rechts von Leerraum befreit, innere
            Zeilenumbrüche bleiben erhalten.
        line_number: 1-basierte Zeile im Gesamtdokument, in der der Text
            beginnt (für Diagnosen).
    """

    text: str
    line_number: int


@dataclass(frozen=True)
class Face:
    """Ein Textfeld einer Karte, dessen Schriftgröße das Fit-Script bestimmt.

    Attributes:
        html: Fertiges, bereits escaptes HTML des Feldinhalts
            (`text_block_html.render_cell_text`).
        block: Ob der Inhalt als linksbündiger Block mittig im Feld steht
            (bei Listen); sonst ist der Text zentriert.
    """

    html: str
    block: bool = False


@dataclass(frozen=True)
class Card:
    """Eine druckbare Karte, also eine Zelle im Raster eines Bogens.

    Attributes:
        faces: Die Textfelder der Karte nebeneinander. Ein Feld füllt die
            ganze Karte (Schilder, Karten); zwei Felder teilen sie mit einer
            durchgezogenen Linie (Domino).

    `BAUSTELLE(material-karte)`: Rückseite (Memory) und Kartenstil
    (Ampelkarten) kommen mit ihren Unterarten dazu.
    """

    faces: tuple[Face, ...]

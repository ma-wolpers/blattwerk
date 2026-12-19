"""Textkarten: jeder `---`-Abschnitt wird eine Karte mit einem Textfeld.

Gemeinsame Kartenbildung der Unterarten Schilder und Karten (`kinds.py`); die
beiden unterscheiden sich nur in ihren Standardwerten (`KindLayout`).
Schilder: Begriffe für eine Sortieraufgabe, Stationsschilder,
Tafelüberschriften -- eine Karte pro Seite, fett. Karten: Aufgaben- oder
Rätselkarten -- mehrere pro Seite, normale Schrift.
"""

from __future__ import annotations

from ..blatt_validator_types import BuildDiagnostic
from .model import Card, Section
from .options import MaterialOptions
from .sheet import face_from_text


def build_cards(sections: tuple[Section, ...], options: MaterialOptions) -> tuple[Card, ...]:
    """Eine Karte je Abschnitt, in Quellreihenfolge.

    Args:
        sections: Die nicht-leeren Abschnitte des Dokuments.
        options: Aufgelöste Optionen (für Textkarten nicht gebraucht; Signatur
            wie bei allen Unterarten).
    """
    del options
    return tuple(Card(faces=(face_from_text(section.text),)) for section in sections)


def inspect(sections: tuple[Section, ...], options: MaterialOptions) -> list[BuildDiagnostic]:
    """Unterart-eigene Diagnosen: Textkarten haben keine über die allgemeinen hinaus."""
    del sections, options
    return []

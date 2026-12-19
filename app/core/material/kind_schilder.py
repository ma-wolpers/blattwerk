"""Unterart Schilder: jeder `---`-Abschnitt wird ein Schild mit einem Textfeld.

Typisch sind Begriffe für eine Sortier- oder Zuordnungsaufgabe,
Stationsschilder oder Tafelüberschriften: eine Karte pro Seite, Text so groß
wie möglich. Mit `pro_seite`/`kopien` entsteht auch ein Kartenbogen.
"""

from __future__ import annotations

from ..blatt_validator_types import BuildDiagnostic
from .model import Card, Section
from .options import MaterialOptions
from .sheet import face_from_text


def build_cards(sections: tuple[Section, ...], options: MaterialOptions) -> tuple[Card, ...]:
    """Ein Schild je Abschnitt, in Quellreihenfolge.

    Args:
        sections: Die nicht-leeren Abschnitte des Dokuments.
        options: Aufgelöste Optionen (für Schilder nicht gebraucht; Signatur
            wie bei allen Unterarten).
    """
    del options
    return tuple(Card(faces=(face_from_text(section.text),)) for section in sections)


def inspect(sections: tuple[Section, ...], options: MaterialOptions) -> list[BuildDiagnostic]:
    """Unterart-eigene Diagnosen: Schilder haben keine über die allgemeinen hinaus."""
    del sections, options
    return []

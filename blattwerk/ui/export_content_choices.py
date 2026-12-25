"""Inhalts-Auswahl des Exportdialogs („Inhalt:“) und Dateinamen-Suffixe der Ansichten.

Welche Inhalte ein Typ exportieren kann, folgt aus seinen Vorschau-Ansichten
(`document_type_registry.preview_variants`), plus „Beides“ für das
Ansichtenpaar (`export_pair`): Aufgabe | Lösung | Beides | Erwartungshorizont
bei Klausuren, Druckbögen | Übersicht | Beides bei Material. Dialog
(`export_dialog_worksheet`) und Export (`blatt_ui_export_support`) lesen
Beschriftung, Taste und Suffix nur hier -- so bleiben Vorschlag im Dialog und
tatsächlich geschriebener Dateiname gleich.

Die Lösung ist die einzige Ansicht mit Einstellungen: ihre Beschriftungen
(`worksheet_label`/`solution_label`) und ihr Suffix (`solution_suffix`)
stellt die Lehrkraft selbst ein; alle anderen kommen aus der Registry.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ..core.document_type_registry import (
    PREVIEW_VARIANT_EXPECTATION,
    PREVIEW_VARIANT_OVERVIEW,
    PREVIEW_VARIANT_SOLUTION,
    PREVIEW_VARIANT_WORKSHEET,
    VIEW_FILE_SUFFIXES,
    export_pair,
    preview_variant_label,
    preview_variants,
)

EXPORT_BOTH = "both"
"""Inhalt „Beides“: beide Ansichten aus `export_pair` in zwei Dateien."""

_KEYS = {
    PREVIEW_VARIANT_WORKSHEET: "a",
    PREVIEW_VARIANT_SOLUTION: "l",
    PREVIEW_VARIANT_OVERVIEW: "ü",
    PREVIEW_VARIANT_EXPECTATION: "h",
    EXPORT_BOTH: "b",
}
"""Taste je Inhalt im Exportdialog; die Hauptansicht ist immer A."""


@dataclass(frozen=True)
class ExportContentChoice:
    """Ein Radio der Zeile „Inhalt:“.

    Attributes:
        value: Ansicht (`PREVIEW_VARIANT_*`) oder `EXPORT_BOTH`.
        label: Beschriftung.
        key: Taste (ein Zeichen, kleingeschrieben).
        suffix: Dateinamen-Suffix für den Vorschlag im Dialog (`view_file_suffix`;
            „Beides“ und die Hauptansicht: keins).
    """

    value: str
    label: str
    key: str
    suffix: str = ""


def view_file_suffix(view: str, preferences: Mapping[str, object]) -> str:
    """Dateinamen-Suffix einer Ansicht: Lösung aus der Einstellung, sonst aus der Registry (Hauptansicht: keins)."""
    if view == PREVIEW_VARIANT_SOLUTION:
        return str(preferences.get("solution_suffix", "_loesung") or "_loesung")
    return VIEW_FILE_SUFFIXES.get(view, "")


def export_content_choices(document_type: str | None, preferences: Mapping[str, object]) -> tuple[ExportContentChoice, ...]:
    """Die Inhalts-Radios für einen Typ, in Registry-Reihenfolge; „Beides“ direkt hinter dem Paar.

    Args:
        document_type: Kanonischer Typ (``None``: keine Auswahl).
        preferences: Einstellungen (Beschriftungen der Lösungsfassung).

    Returns:
        Leeres Tupel, wenn der Typ nur eine Ansicht hat (dann gibt es keine
        Zeile „Inhalt:“).
    """
    variants = preview_variants(document_type)
    if len(variants) < 2:
        return ()
    own_labels: dict[str, str] = {}
    if PREVIEW_VARIANT_SOLUTION in variants:
        own_labels = {
            PREVIEW_VARIANT_WORKSHEET: str(preferences.get("worksheet_label", "Aufgaben") or "Aufgaben"),
            PREVIEW_VARIANT_SOLUTION: str(preferences.get("solution_label", "Loesung") or "Loesung"),
        }
    pair = export_pair(document_type)
    choices = []
    for variant in variants:
        label = own_labels.get(variant) or preview_variant_label(document_type, variant)
        choices.append(ExportContentChoice(variant, label, _KEYS[variant], view_file_suffix(variant, preferences)))
        if pair is not None and variant == pair[1]:
            choices.append(ExportContentChoice(EXPORT_BOTH, "Beides", _KEYS[EXPORT_BOTH]))
    return tuple(choices)

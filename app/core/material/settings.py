"""Laufzeit-Optionen des Materials aus den App-Einstellungen (nicht aus dem Frontmatter).

Gegenstück zu `kurzentwurf_settings`: Vorschau und Export reichen ein
`material_options`-Mapping durch (`document_preview_build`,
`document_export_build`), `resolve_material_options` macht daraus gültige
Werte. Heute nur die Schreibweise von Buchstabenlisten („a)“/„a.“,
`text_block_html.LETTER_LIST_PREFERENCE`), die auch der Kurzentwurf nutzt.
"""

from __future__ import annotations

from collections.abc import Mapping

from ..text_block_html import DEFAULT_LETTER_LIST_STYLE, LETTER_LIST_PREFERENCE, coerce_letter_list_style


def resolve_material_options(raw: Mapping[str, object] | None) -> dict[str, object]:
    """Gültige Laufzeit-Optionen; fehlende oder ungültige Werte ergeben die Standards.

    Args:
        raw: Mapping wie von `material_options_from_preferences` oder ``None``.
    """
    source = raw if isinstance(raw, Mapping) else {}
    return {"letter_list_style": coerce_letter_list_style(source.get("letter_list_style", DEFAULT_LETTER_LIST_STYLE))}


def material_options_from_preferences(preferences: Mapping[str, object] | None) -> dict[str, object]:
    """Liest die Material-relevanten Einstellungen (Buchstabenliste) aus den Nutzereinstellungen."""
    prefs = preferences if isinstance(preferences, Mapping) else {}
    return resolve_material_options({"letter_list_style": prefs.get(LETTER_LIST_PREFERENCE, DEFAULT_LETTER_LIST_STYLE)})

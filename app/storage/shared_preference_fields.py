"""Nutzereinstellungen, deren Felder aus bw-gui kommen, im Blattwerk-Katalogformat.

Blattwerk beschreibt seine Einstellungen als Dicts (`PREFERENCE_SPECS`), bw-gui
liefert gemeinsame Felder als `SettingsFieldSpec` (z. B. die Textfeld-Schrift,
`bw_gui.dialogs.text_font_settings`). Dieses Modul wandelt solche Felder in
Katalogeinträge um, damit Schlüssel, Auswahl, Standard und Grenzen nur in bw-gui
stehen (SSOT) und Blattwerk höchstens das Label wählt.
"""

from __future__ import annotations

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.dialogs import SettingsFieldSpec, text_font_settings_fields

__all__ = ["preference_entries_from_fields", "text_font_preference_entries"]


def preference_entries_from_fields(fields: tuple[SettingsFieldSpec, ...], *, tab: str) -> dict[str, dict[str, object]]:
    """Katalogeinträge (`PREFERENCE_SPECS`-Format) für bw-gui-Felder.

    Args:
        fields: Felder aus bw-gui; Schlüssel, Typ, Standard, Auswahl, Grenzen,
            Hinweis und `live_apply` werden unverändert übernommen.
        tab: Tab des Blattwerk-Einstellungsdialogs (Schlüssel aus `TAB_ORDER`).

    Returns:
        Schlüssel -> Spec-Dict, so wie `user_preferences_adapter` es erwartet.
    """
    entries: dict[str, dict[str, object]] = {}
    for field in fields:
        entry: dict[str, object] = {
            "tab": tab,
            "label": field.label,
            "type": field.field_type,
            "default": field.default,
            "live_apply": field.live_apply,
        }
        if field.field_type == "enum":
            entry["values"] = list(field.enum_values)
        if field.min_value is not None:
            entry["min"] = field.min_value
        if field.max_value is not None:
            entry["max"] = field.max_value
        if field.hint:
            entry["hint"] = field.hint
        entries[field.key] = entry
    return entries


def text_font_preference_entries(*, tab: str) -> dict[str, dict[str, object]]:
    """Schrift und Größe des Schreibbereichs (alle Textfelder ohne eigene Schrift).

    Die Felder kommen aus bw-gui; Blattwerk benennt sie nach seinem wichtigsten
    Textfeld, dem Schreibbereich.

    Args:
        tab: Tab des Einstellungsdialogs.
    """
    fields = text_font_settings_fields(family_label="Editor-Schrift", size_label="Editor-Schriftgröße (pt)")
    return preference_entries_from_fields(fields, tab=tab)

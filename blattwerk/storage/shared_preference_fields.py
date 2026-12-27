"""Nutzereinstellungen, deren Felder aus bw-gui kommen, im Blattwerk-Katalogformat.

Blattwerk beschreibt seine Einstellungen als Dicts (`PREFERENCE_SPECS`), bw-gui
liefert gemeinsame Felder als `SettingsFieldSpec` (z. B. den Abschnitt
„Darstellung“, `bw_gui.dialogs.appearance_settings`, die Export-Felder aus
`bw_gui.dialogs.export_settings`). Dieses Modul wandelt solche Felder in
Katalogeinträge um, damit Schlüssel, Auswahl, Standard und Grenzen nur in bw-gui
stehen (SSOT) und Blattwerk höchstens das Label wählt.
"""

from __future__ import annotations

from bw_gui.dialogs import SettingsFieldSpec, appearance_settings_fields, export_settings_fields

__all__ = ["appearance_preference_entries", "export_preference_entries", "preference_entries_from_fields"]


def preference_entries_from_fields(fields: tuple[SettingsFieldSpec, ...], *, tab: str) -> dict[str, dict[str, object]]:
    """Katalogeinträge (`PREFERENCE_SPECS`-Format) für bw-gui-Felder.

    Args:
        fields: Felder aus bw-gui; Schlüssel, Typ, Standard, Auswahl samt
            Beschriftungen und Erklärungen je Stufe (`enum_labels`/`enum_hints`),
            Grenzen, Hinweis und `live_apply` werden unverändert übernommen;
            `settings_dialog._build_dialog_spec` baut daraus wieder dasselbe Feld.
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
            if field.enum_labels:
                entry["enum_labels"] = list(field.enum_labels)
            if field.enum_hints:
                entry["enum_hints"] = list(field.enum_hints)
        if field.min_value is not None:
            entry["min"] = field.min_value
        if field.max_value is not None:
            entry["max"] = field.max_value
        if field.hint:
            entry["hint"] = field.hint
        entries[field.key] = entry
    return entries


def appearance_preference_entries(*, tab: str, default_theme: str) -> dict[str, dict[str, object]]:
    """Der Abschnitt „Darstellung“ aus bw-gui: Theme, Farbstärke, Skalierung, Textschrift, Bewegung, Fenstergröße.

    Felder, Beschriftungen, Auswahl und Standards stehen nur in bw-gui und sind in allen
    Programmen gleich (bw-gui ``APPEARANCE_SETTINGS_CONTRACT.md``); Blattwerk wählt nur
    sein Start-Theme. Normalisiert werden die Werte mit bw-guis
    ``normalize_appearance_settings`` (``user_preferences_adapter``), nicht mit den
    allgemeinen Katalogregeln.

    Args:
        tab: Tab des Einstellungsdialogs.
        default_theme: Blattwerks Start-Theme (Standard des Theme-Felds, Ziel von „Alle Standard“).
    """
    return preference_entries_from_fields(appearance_settings_fields(default_theme=default_theme), tab=tab)


def export_preference_entries(*, tab: str) -> dict[str, dict[str, object]]:
    """„PDFs nach dem Export automatisch öffnen“ und „Gesperrte Zieldatei“ (bw-gui, Entscheidung 48).

    Schlüssel, Werte und Standards stehen nur in bw-gui; der Schlüssel
    ``export_locked_target_policy`` ist derselbe wie vorher in Blattwerk, ein
    gespeicherter Wert gilt also ohne Migration weiter. Angewendet werden die Werte mit
    ``bw_gui.files.apply_export_settings`` (Start und nach dem Speichern der Einstellungen).

    Args:
        tab: Tab des Einstellungsdialogs.
    """
    return preference_entries_from_fields(export_settings_fields(), tab=tab)

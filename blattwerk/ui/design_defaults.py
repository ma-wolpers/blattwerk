"""Gestaltungs-Voreinstellungen (Farbprofil, Tönung) je Dokumenttyp-Gruppe.

Klausuren werden meist schwarz-weiß gedruckt und haben deshalb eigene
Voreinstellungen (`default_color_profile_exam`, `default_tint_exam`; Standard
`bw` ohne Tönung). Welche Gruppe ein Typ hat, sagt die Registry
(`design_defaults_group`); woher eine Gruppe ihre gespeicherte Gestaltung nimmt,
steht nur hier:

* allgemein: die zuletzt benutzte Gestaltung in `ui_settings`
  (`resolve_persisted_design_profiles`, dieselbe Quelle wie beim Start);
* Klausur: die Klausur-Voreinstellungen in den Nutzereinstellungen.

Regeln:

* Neuer Tab: Stammt die aktuelle Reglerstellung aus derselben Gruppe, übernimmt er
  sie (bisheriges Verhalten). Sonst startet er mit der gespeicherten Gestaltung
  seiner Gruppe, damit Schwarz-Weiß aus einer Klausur nicht in ein Arbeitsblatt
  sickert und umgekehrt.
* Speichern: Nur eine Reglerstellung aus der allgemeinen Gruppe schreibt die
  allgemeine Gestaltung fort (`writes_general_design`); eine aus einer Klausur
  landet in den Klausur-Schlüsseln (`design_preference_keys`).
"""

from __future__ import annotations

from ..core.document_type_registry import DESIGN_DEFAULTS_EXAM, DESIGN_DEFAULTS_GENERAL, design_defaults_group
from ..styles.ui_profile_adapter import resolve_persisted_design_profiles
from ..styles.worksheet_design import COLOR_PROFILE_ORDER

_PREFERENCE_KEYS = {
    DESIGN_DEFAULTS_GENERAL: ("default_color_profile", "default_tint"),
    DESIGN_DEFAULTS_EXAM: ("default_color_profile_exam", "default_tint_exam"),
}


DESIGN_VARS_SOURCE_ATTR = "_design_vars_source_type"
"""Attribut der App: Typ des Tabs, aus dem die aktuelle Farb-/Tönungsauswahl stammt."""


def design_vars_document_type(app) -> str | None:
    """Typ des Tabs, aus dem die aktuelle Reglerstellung der App stammt.

    `_apply_document_tab_state` setzt ihn; er bleibt auch nach dem Schließen des letzten
    Tabs stehen, weil die Regler dann noch dessen Auswahl zeigen. ``None`` heißt, es wurde
    noch kein Tab angewendet (beim Start geladene allgemeine Gestaltung).
    """
    return getattr(app, DESIGN_VARS_SOURCE_ATTR, None)


def design_preference_keys(document_type: str | None) -> tuple[str, str]:
    """Einstellungsschlüssel `(Farbprofil, Tönung)` für die Gruppe eines Dokumenttyps.

    Args:
        document_type: Kanonischer Typ oder ``None`` (kein Dokument: allgemein).

    Returns:
        Die beiden Schlüssel in `PREFERENCE_SPECS`.
    """
    return _PREFERENCE_KEYS[design_defaults_group(document_type)]


def writes_general_design(document_type: str | None) -> bool:
    """Ob eine Reglerstellung aus einem Tab dieses Typs die allgemeine Gestaltung fortschreibt."""
    return design_defaults_group(document_type) == DESIGN_DEFAULTS_GENERAL


def stored_design(document_type: str | None, preferences: dict, ui_settings: dict) -> tuple[str, bool]:
    """Gespeicherte Gestaltung `(Farbprofil, Tönung)` der Gruppe eines Dokumenttyps.

    Args:
        document_type: Typ, dessen Gruppe gefragt ist.
        preferences: Normalisierte Nutzereinstellungen (`normalize_user_preferences`).
        ui_settings: Persistierte UI-Einstellungen (zuletzt benutzte allgemeine Gestaltung).

    Returns:
        Farbprofil und Tönung.
    """
    if writes_general_design(document_type):
        profiles = resolve_persisted_design_profiles(ui_settings, color_profile_order=COLOR_PROFILE_ORDER)
        return profiles["worksheet_color_profile"], bool(profiles["worksheet_tint"])
    color_key, tint_key = design_preference_keys(document_type)
    return str(preferences[color_key]), bool(preferences[tint_key])


def initial_tab_design(
    document_type: str | None,
    vars_document_type: str | None,
    current_design: tuple[str, bool],
    preferences: dict,
    ui_settings: dict,
) -> tuple[str, bool]:
    """Farbprofil und Tönung, mit denen ein neuer Tab startet.

    Args:
        document_type: Typ des neuen Tabs.
        vars_document_type: Typ des Tabs, aus dem die aktuelle Reglerstellung stammt
            (``None``: noch keiner, dann gilt die beim Start geladene allgemeine Gestaltung).
        current_design: Aktuelle Reglerstellung `(Farbprofil, Tönung)`.
        preferences: Normalisierte Nutzereinstellungen.
        ui_settings: Persistierte UI-Einstellungen.

    Returns:
        `current_design` bei gleicher Gruppe, sonst die gespeicherte Gestaltung der
        Gruppe des neuen Tabs.
    """
    if design_defaults_group(document_type) == design_defaults_group(vars_document_type):
        return current_design
    return stored_design(document_type, preferences, ui_settings)

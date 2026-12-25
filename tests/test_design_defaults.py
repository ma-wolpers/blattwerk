"""Gestaltungs-Voreinstellungen je Dokumenttyp-Gruppe (`blattwerk/ui/design_defaults.py`)."""

from __future__ import annotations

from blattwerk.core.document_type_registry import DESIGN_DEFAULTS_EXAM, DESIGN_DEFAULTS_GENERAL, design_defaults_group
from blattwerk.storage.user_preferences_adapter import normalize_user_preferences
from blattwerk.ui.design_defaults import design_preference_keys, initial_tab_design, stored_design, writes_general_design

UI_SETTINGS = {"worksheet_color_profile": "terracotta", "worksheet_tint": True}


def test_exam_has_own_group_everything_else_general():
    """Nur Klausuren haben eigene Voreinstellungen; unbekannt/``None`` ist allgemein."""
    assert design_defaults_group("exam") == DESIGN_DEFAULTS_EXAM
    for document_type in ("worksheet", "presentation", "markdown", None, "unbekannt"):
        assert design_defaults_group(document_type) == DESIGN_DEFAULTS_GENERAL
    assert design_preference_keys("exam") == ("default_color_profile_exam", "default_tint_exam")
    assert design_preference_keys("worksheet") == ("default_color_profile", "default_tint")
    assert not writes_general_design("exam") and writes_general_design("worksheet")


def test_exam_defaults_are_black_and_white_without_tint():
    """Ohne eigene Einstellung druckt eine Klausur schwarz-weiß ohne getönte Flächen."""
    preferences = normalize_user_preferences({})
    assert stored_design("exam", preferences, UI_SETTINGS) == ("bw", False)
    assert stored_design("worksheet", preferences, UI_SETTINGS) == ("terracotta", True)


def test_new_tab_of_same_group_keeps_current_selection():
    """Gleiche Gruppe: bisheriges Verhalten, der neue Tab übernimmt die Reglerstellung."""
    preferences = normalize_user_preferences({})
    assert initial_tab_design("worksheet", "worksheet", ("indigo", False), preferences, UI_SETTINGS) == ("indigo", False)
    assert initial_tab_design("worksheet", None, ("indigo", False), preferences, UI_SETTINGS) == ("indigo", False)
    assert initial_tab_design("exam", "exam", ("indigo", True), preferences, UI_SETTINGS) == ("indigo", True)


def test_new_tab_of_other_group_starts_with_its_stored_design():
    """Klausur nach Arbeitsblatt startet bw; Arbeitsblatt nach Klausur bekommt nicht deren bw."""
    preferences = normalize_user_preferences({"default_color_profile_exam": "bw", "default_tint_exam": False})
    assert initial_tab_design("exam", "worksheet", ("terracotta", True), preferences, UI_SETTINGS) == ("bw", False)
    assert initial_tab_design("worksheet", "exam", ("bw", False), preferences, UI_SETTINGS) == ("terracotta", True)

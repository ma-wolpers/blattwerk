"""Blattwerk offers bw-gui's export settings fields (bw-gui plan B6, decision 48)."""

from __future__ import annotations

from bw_gui.files import current_export_settings
from bw_gui.files.context import app_context
from bw_gui.testing.export_settings_check import check_export_settings_offered

from blattwerk.storage.core_files_adapter import EXPORT_KINDS
from blattwerk.storage.user_preferences_adapter import normalize_user_preferences
from blattwerk.ui.settings_dialog import _build_dialog_spec


def _field(key):
    spec = _build_dialog_spec()
    return next(field for section in spec.sections for field in section.fields if field.key == key)


def test_both_export_fields_are_in_the_dialog():
    assert check_export_settings_offered(_build_dialog_spec(), EXPORT_KINDS) == []


def test_locked_target_choice_shows_labels_and_per_option_hints():
    field = _field("export_locked_target_policy")

    assert field.enum_values == ("error", "alternate_name")
    assert field.enum_label("error") == "Fehler melden"
    assert len(field.enum_hints) == 2 and all(field.enum_hints)
    assert field.default == "error"


def test_stored_lock_policy_value_keeps_working():
    normalized = normalize_user_preferences({"export_locked_target_policy": "alternate_name"})

    assert normalized["export_locked_target_policy"] == "alternate_name"
    assert normalized["export_open_after"] is True


def test_file_layer_knows_blattwerk_and_its_export_kinds():
    context = app_context()

    assert context.app_id == "Blattwerk"
    assert "pdf" in context.export_kinds
    assert current_export_settings().locked_target_policy == "error"

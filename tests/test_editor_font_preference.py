"""Editor font preference (Einstellungen -> Ansicht und Layout -> Editor-Schrift/-größe).

Fields, keys, choice and limits come from bw-gui (`text_font_settings_fields`); Blattwerk
only renames the labels, persists the choice and hands it to `apply_text_font_settings`,
which changes every ``Text`` without an own font live -- the Schreibbereich included.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont

import pytest

from blattwerk.storage.user_preferences_adapter import normalize_user_preferences
from blattwerk.ui.blatt_ui_persistence_settings import BlattwerkAppPersistenceSettingsMixin
from blattwerk.ui.settings_dialog import _BlattwerkTabbedSettingsDialog, _build_dialog_spec
from bw_gui.dialogs import TEXT_FONT_FAMILY_KEY, TEXT_FONT_SIZE_KEY, apply_text_font_settings, text_font_settings_fields
from bw_gui.runtime import ui
from bw_gui.testing.tk_root import create_tk_root
from bw_gui.theming import (
    DEFAULT_TEXT_FONT_FAMILY,
    DEFAULT_TEXT_FONT_SIZE,
    MAX_TEXT_FONT_SIZE,
    TEXT_FONT_CHOICES,
    configure_ttk_theme,
    set_text_font,
)


def test_entries_come_from_bw_gui_with_blattwerk_labels():
    """Keys, choice and limits are bw-gui's; only the labels are Blattwerk's."""
    from blattwerk.storage.user_preferences_specs import PREFERENCE_SPECS

    family_field, size_field = text_font_settings_fields()
    family, size = PREFERENCE_SPECS[TEXT_FONT_FAMILY_KEY], PREFERENCE_SPECS[TEXT_FONT_SIZE_KEY]
    assert (family["label"], size["label"]) == ("Editor-Schrift", "Editor-Schriftgröße (pt)")
    assert family["values"] == list(family_field.enum_values) == list(TEXT_FONT_CHOICES)
    assert (size["min"], size["max"]) == (size_field.min_value, size_field.max_value)
    assert family["tab"] == size["tab"] == "view_layout"
    assert family["live_apply"] and size["live_apply"]


def test_defaults_and_normalization():
    """Defaults are bw-gui's; a family outside the list falls back, the size is clamped."""
    assert normalize_user_preferences({})[TEXT_FONT_FAMILY_KEY] == DEFAULT_TEXT_FONT_FAMILY
    assert normalize_user_preferences({})[TEXT_FONT_SIZE_KEY] == DEFAULT_TEXT_FONT_SIZE
    prefs = normalize_user_preferences({TEXT_FONT_FAMILY_KEY: "Wingdings", TEXT_FONT_SIZE_KEY: 99})
    assert (prefs[TEXT_FONT_FAMILY_KEY], prefs[TEXT_FONT_SIZE_KEY]) == (DEFAULT_TEXT_FONT_FAMILY, MAX_TEXT_FONT_SIZE)
    assert normalize_user_preferences({TEXT_FONT_FAMILY_KEY: "Segoe UI"})[TEXT_FONT_FAMILY_KEY] == "Segoe UI"


def test_host_without_root_is_a_no_op():
    """Headless hosts (no window yet) skip the font step without error."""

    class _Host(BlattwerkAppPersistenceSettingsMixin):
        pass

    _Host()._apply_editor_font(normalize_user_preferences({}))


@pytest.fixture(scope="module")
def _module_root():
    """Ein unsichtbares Tk-Fenster für das Modul (gemeinsame bw-gui-Hilfe: wiederholt die Tk-Init-Rennbedingung)."""
    root = create_tk_root()
    root.withdraw()
    configure_ttk_theme(root, "mono_day")
    yield root
    root.destroy()


@pytest.fixture
def tk_root(_module_root):
    """Das Modulfenster; setzt die Textfeld-Schrift nach jedem Test auf den Standard zurück."""
    yield _module_root
    set_text_font(_module_root, DEFAULT_TEXT_FONT_FAMILY, DEFAULT_TEXT_FONT_SIZE)


def test_preference_changes_an_existing_editor_live(tk_root):
    """An editor-like Text built before the change shows the new font at once."""

    class _Host(BlattwerkAppPersistenceSettingsMixin):
        def apply_text_font_settings(self, raw):
            """As a standalone ``BwBaseWindow``: bw-gui's function on its root."""
            return apply_text_font_settings(self.root, raw)

    host = _Host()
    host.root = tk_root
    editor = tk.Text(tk_root)
    installed = {name.lower() for name in tkfont.families(tk_root)}
    family = next((name for name in TEXT_FONT_CHOICES if name.lower() in installed and name != DEFAULT_TEXT_FONT_FAMILY), None)
    if family is None:
        pytest.skip("no second choice font installed")

    host._apply_editor_font(normalize_user_preferences({TEXT_FONT_FAMILY_KEY: family, TEXT_FONT_SIZE_KEY: 13}))

    actual = tkfont.Font(root=tk_root, font=editor.cget("font")).actual()
    assert (actual["family"].lower(), actual["size"]) == (family.lower(), 13)


def test_cancel_keeps_a_live_font_choice(tk_root, monkeypatch):
    """Cancel follows bw-gui: the live choice is not reverted and is committed."""
    monkeypatch.setattr(tk_root, "wait_window", lambda *_: None)
    monkeypatch.setattr(ui.Toplevel, "grab_set", lambda self: None)
    live: list[dict] = []
    commits: list[dict] = []
    initial = normalize_user_preferences({})
    dialog = _BlattwerkTabbedSettingsDialog(
        tk_root, title="t", theme_key="mono_day", spec=_build_dialog_spec(), initial_values=initial,
        initial_section="view_layout", on_live_apply=live.append, on_commit=commits.append,
    )
    try:
        dialog._field_vars[TEXT_FONT_FAMILY_KEY].set("Courier New")
        dialog._on_cancel()
    finally:
        if dialog.window.winfo_exists():
            dialog.window.destroy()

    assert dialog.result is None
    assert all(values[TEXT_FONT_FAMILY_KEY] != DEFAULT_TEXT_FONT_FAMILY for values in live)  # nothing reverted
    assert commits[-1][TEXT_FONT_FAMILY_KEY] == "Courier New"

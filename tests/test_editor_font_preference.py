"""Editor font preference (Einstellungen -> Ansicht und Layout -> Editor-Schrift/-größe).

The choice list and defaults come from bw-gui (``TEXT_FONT_CHOICES``); Blattwerk only
persists the choice and hands it to ``set_text_font``, which changes every ``Text``
without an own font live -- the Schreibbereich included.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont

import pytest

from app.storage.user_preferences_adapter import normalize_user_preferences
from app.ui.blatt_ui_persistence_settings import BlattwerkAppPersistenceSettingsMixin
from bw_gui.theming import (
    DEFAULT_TEXT_FONT_FAMILY,
    DEFAULT_TEXT_FONT_SIZE,
    MAX_TEXT_FONT_SIZE,
    TEXT_FONT_CHOICES,
    configure_ttk_theme,
    set_text_font,
)


def test_defaults_and_choices_come_from_bw_gui():
    """Defaults are bw-gui's; the enum offers exactly bw-gui's list."""
    from app.storage.user_preferences_specs import PREFERENCE_SPECS

    prefs = normalize_user_preferences({})
    assert prefs["editor_font_family"] == DEFAULT_TEXT_FONT_FAMILY
    assert prefs["editor_font_size"] == DEFAULT_TEXT_FONT_SIZE
    assert PREFERENCE_SPECS["editor_font_family"]["values"] == list(TEXT_FONT_CHOICES)
    assert PREFERENCE_SPECS["editor_font_family"]["tab"] == "view_layout"


def test_unknown_family_and_oversize_are_normalized():
    """A stored family outside the list falls back; the size is clamped."""
    prefs = normalize_user_preferences({"editor_font_family": "Wingdings", "editor_font_size": 99})
    assert prefs["editor_font_family"] == DEFAULT_TEXT_FONT_FAMILY
    assert prefs["editor_font_size"] == MAX_TEXT_FONT_SIZE
    assert normalize_user_preferences({"editor_font_family": "Segoe UI"})["editor_font_family"] == "Segoe UI"


def test_host_without_root_is_a_no_op():
    """Headless hosts (no window yet) skip the font step without error."""

    class _Host(BlattwerkAppPersistenceSettingsMixin):
        pass

    _Host()._apply_editor_font(normalize_user_preferences({}))


@pytest.fixture
def tk_root():
    try:
        root = tk.Tk()
    except tk.TclError as exc:  # no display
        pytest.skip(f"Tk not available: {exc}")
    root.withdraw()
    configure_ttk_theme(root, "mono_day")
    yield root
    root.destroy()


def test_preference_changes_an_existing_editor_live(tk_root):
    """An editor-like Text built before the change shows the new font at once."""

    class _Host(BlattwerkAppPersistenceSettingsMixin):
        pass

    host = _Host()
    host.root = tk_root
    editor = tk.Text(tk_root)
    installed = {name.lower() for name in tkfont.families(tk_root)}
    family = next((name for name in TEXT_FONT_CHOICES if name.lower() in installed and name != DEFAULT_TEXT_FONT_FAMILY), None)
    if family is None:
        pytest.skip("no second choice font installed")

    host._apply_editor_font(normalize_user_preferences({"editor_font_family": family, "editor_font_size": 13}))

    actual = tkfont.Font(root=tk_root, font=editor.cget("font")).actual()
    assert (actual["family"].lower(), actual["size"]) == (family.lower(), 13)
    set_text_font(tk_root, DEFAULT_TEXT_FONT_FAMILY, DEFAULT_TEXT_FONT_SIZE)

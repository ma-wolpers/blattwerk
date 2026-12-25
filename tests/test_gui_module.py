"""``blattwerk.gui_module``: Blattwerk builds as a module of a bw-gui ``ModuleHost`` (Schulpilot Stufe 1.2).

Synthetic settings only: the autouse fixture ``_isolate_local_config`` points Blattwerk's
data folder at ``tmp_path``. The print browser is not started (``prewarm_pdf_printing``
is replaced), and the process's app lock is restored afterwards. Checks the embedding
rules of bw-gui's contract: the host owns title, icon, geometry and the window-wide
appearance (theme, Tk scaling, text font); Blattwerk's stored values neither switch the
window nor get overwritten, and its settings dialog leaves those fields out.
"""

from __future__ import annotations

import pytest
from bw_gui.hosting import ModuleHost
from bw_gui.runtime._module_slot import SLOT_BUILT
from bw_gui.testing.tk_root import create_tk_root, default_root
from bw_gui.theming._text_font import ensure_text_font

from blattwerk import gui_module
from blattwerk.bootstrap import process_locks
from blattwerk.core.print_service import set_fallback_listener
from blattwerk.storage.local_config_store import (
    load_ui_settings,
    load_user_preferences,
    save_ui_settings,
    save_user_preferences,
)
from blattwerk.ui import settings_dialog
from blattwerk.ui.settings_dialog import WINDOW_WIDE_PREFERENCE_KEYS, SettingsDialog, _build_dialog_spec

OWN_THEME = "sand_terracotta"
HOST_THEME = "mono_night"  # neither Blattwerk's own nor bw-gui's default


@pytest.fixture
def no_print_browser(monkeypatch):
    monkeypatch.setattr(gui_module, "prewarm_pdf_printing", lambda: None)
    monkeypatch.setattr(process_locks, "_current_app_lock", None)  # this test claims its own lock
    yield
    lock = process_locks.current_app_lock()
    if lock is not None:
        lock.release()
    set_fallback_listener(None)


def test_blattwerk_builds_into_a_module_host_and_keeps_the_window_wide_appearance(no_print_browser):
    save_ui_settings({"theme": OWN_THEME})
    save_user_preferences({"default_theme_key": OWN_THEME, "ui_scale_percent": 120, "text_font_size": 15,
                           "remember_window_geometry": True})
    host = create_tk_root(lambda: ModuleHost(start_maximized=False, theme_key=HOST_THEME))
    scaling_before = float(host.tk_root.tk.call("tk", "scaling"))
    font_size_before = int(ensure_text_font(host.tk_root).cget("size"))
    closed = False
    with default_root(host.tk_root):  # Blattwerk creates images without ``master``; the host is the only root
        try:
            host.add_module("blattwerk", "Blattwerk", gui_module.build_window)
            window = host.show("blattwerk")
            host.tk_root.update()
            assert host.slots["blattwerk"].state == SLOT_BUILT
            assert window.tk_root is host.tk_root
            assert host.tk_root.title() == "Schulpilot – Blattwerk"
            assert host.theme_key == HOST_THEME == window.theme_key == window.theme_var.get()
            assert float(host.tk_root.tk.call("tk", "scaling")) == scaling_before  # no 120 %
            assert int(ensure_text_font(host.tk_root).cget("size")) == font_size_before  # no 15 pt

            other = next(key for key in ("porcelain", "charcoal") if key != HOST_THEME)
            window.apply_theme(other)  # Ansicht radio: switches the whole window ...
            host.tk_root.update()
            assert host.theme_key == other
            window._commit_user_preferences(window._build_current_user_preferences_payload())
            closed = host.close()  # Blattwerk's close check persists its UI state
            assert closed
        finally:
            if not closed:
                host.tk_root.destroy()
    # ... but Blattwerk started alone still finds its own values.
    assert load_ui_settings().get("theme") == OWN_THEME
    assert "window_geometry" not in load_ui_settings()  # the host's window is not Blattwerk's
    preferences = load_user_preferences()
    assert (preferences["default_theme_key"], preferences["ui_scale_percent"], preferences["text_font_size"]) == (
        OWN_THEME, 120, 15)


def test_embedded_the_settings_dialog_leaves_the_window_wide_fields_out():
    keys = {field.key for section in _build_dialog_spec(WINDOW_WIDE_PREFERENCE_KEYS).sections for field in section.fields}
    assert keys and not keys & WINDOW_WIDE_PREFERENCE_KEYS
    all_keys = {field.key for section in _build_dialog_spec().sections for field in section.fields}
    assert WINDOW_WIDE_PREFERENCE_KEYS <= all_keys  # standalone they are all there


def test_hidden_fields_keep_their_values_in_every_callback(monkeypatch):
    captured = {}

    class _Dialog:
        def __init__(self, _parent, **kwargs):
            captured.update(kwargs)
            self.result = None

    monkeypatch.setattr(settings_dialog, "_BlattwerkTabbedSettingsDialog", _Dialog)
    live, commits = [], []
    SettingsDialog(None, theme_key=HOST_THEME, preferences={"default_theme_key": OWN_THEME, "ui_scale_percent": 120},
                   on_live_apply=live.append, on_commit=commits.append, hidden_keys=WINDOW_WIDE_PREFERENCE_KEYS)
    captured["on_live_apply"]({"max_recent_files": 3})  # the dialog only knows its visible fields
    captured["on_commit"]({"max_recent_files": 3})
    for values in (live[0], commits[0]):
        assert values["default_theme_key"] == OWN_THEME and values["ui_scale_percent"] == 120
        assert values["max_recent_files"] == 3

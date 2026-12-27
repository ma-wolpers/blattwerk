"""Abschnitt „Darstellung“ in Blattwerk (Einstellungen -> Darstellung).

Felder, Beschriftungen, Auswahl, Standards und die Normalisierung kommen aus bw-gui
(``appearance_settings_fields``, ``normalize_appearance_settings``); Blattwerk wählt nur
sein Start-Theme (``slate_indigo``), speichert die Werte in seinen Nutzereinstellungen und
wendet sie über ``BwBaseWindow.apply_appearance_settings`` an. Die gemerkte Fenstergröße
läuft über bw-guis ``geometry_memory``.
"""

from __future__ import annotations

import pytest

from blattwerk.storage.user_preferences_adapter import normalize_user_preferences
from blattwerk.storage.user_preferences_specs import PREFERENCE_SPECS
from blattwerk.ui.blatt_ui_persistence import BlattwerkAppPersistenceMixin
from blattwerk.ui.blatt_ui_persistence_settings import BlattwerkAppPersistenceSettingsMixin
from blattwerk.ui.settings_dialog import _build_dialog_spec
from blattwerk.ui.ui_theme import DEFAULT_THEME
from bw_gui.dialogs import (
    APPEARANCE_KEYS,
    APPEARANCE_SECTION_KEY,
    APPEARANCE_SECTION_LABEL,
    REMEMBER_WINDOW_GEOMETRY_KEY,
    TEXT_FONT_FAMILY_KEY,
    TEXT_FONT_SIZE_KEY,
    THEME_INTENSITY_KEY,
    THEME_KEY,
    UI_SCALE_PERCENT_KEY,
    TabbedSettingsDialog,
    appearance_settings_fields,
    normalize_appearance_settings,
)
from bw_gui.runtime import ui
from bw_gui.testing.tk_root import create_tk_root
from bw_gui.theming import DEFAULT_TEXT_FONT_FAMILY, MAX_TEXT_FONT_SIZE, configure_ttk_theme


def _appearance_section():
    (section,) = [item for item in _build_dialog_spec().sections if item.key == APPEARANCE_SECTION_KEY]
    return section


def test_the_section_is_bw_guis_with_blattwerks_start_theme():
    """Same fields, labels, choices and defaults as in every program; only the start theme is Blattwerk's."""
    assert DEFAULT_THEME == "slate_indigo"
    section = _appearance_section()
    assert section.label == APPEARANCE_SECTION_LABEL
    expected = appearance_settings_fields(default_theme=DEFAULT_THEME)
    assert [field.key for field in section.fields] == [field.key for field in expected]
    for got, want in zip(section.fields, expected):
        assert (got.label, got.field_type, got.default, got.enum_values, got.live_apply) == (
            want.label, want.field_type, want.default, want.enum_values, want.live_apply)
    assert all(PREFERENCE_SPECS[key]["tab"] == APPEARANCE_SECTION_KEY for key in APPEARANCE_KEYS)


def test_density_and_tooltip_switch_are_gone():
    """Removed on the user's decision (2026-12-27): compact everywhere, tooltips always on."""
    keys = {field.key for section in _build_dialog_spec().sections for field in section.fields}
    assert not keys & {"ui_density", "tooltips_enabled", "default_theme_key"}
    stored = normalize_user_preferences({"ui_density": "comfort", "tooltips_enabled": False})
    assert "ui_density" not in stored and "tooltips_enabled" not in stored


def test_normalization_is_bw_guis_and_migrates_the_old_theme_key():
    defaults = normalize_user_preferences({})
    expected = normalize_appearance_settings({}, default_theme=DEFAULT_THEME)
    assert {key: defaults[key] for key in APPEARANCE_KEYS} == expected
    assert defaults[THEME_KEY] == DEFAULT_THEME
    assert normalize_user_preferences({"default_theme_key": "mono_night"})[THEME_KEY] == "mono_night"
    both = {"default_theme_key": "mono_night", THEME_KEY: "porcelain"}
    assert normalize_user_preferences(both)[THEME_KEY] == "porcelain"  # the new key wins
    assert normalize_user_preferences({UI_SCALE_PERCENT_KEY: 115})[UI_SCALE_PERCENT_KEY] == 110  # nearest step, not 100
    prefs = normalize_user_preferences({TEXT_FONT_FAMILY_KEY: "Wingdings", TEXT_FONT_SIZE_KEY: 99})
    assert (prefs[TEXT_FONT_FAMILY_KEY], prefs[TEXT_FONT_SIZE_KEY]) == (DEFAULT_TEXT_FONT_FAMILY, MAX_TEXT_FONT_SIZE)
    assert normalize_user_preferences({TEXT_FONT_FAMILY_KEY: "segoe ui"})[TEXT_FONT_FAMILY_KEY] == "Segoe UI"


class _LiveHost(BlattwerkAppPersistenceSettingsMixin):
    """Records the order: appearance first, then the new values become ``user_preferences``."""

    is_embedded = False

    def __init__(self) -> None:
        self.user_preferences = {"marker": "stored"}
        self.calls: list[tuple[str, object]] = []

    def apply_appearance_settings(self, raw):
        self.calls.append(("appearance", dict(raw), self.user_preferences.get("marker")))

    def __getattr__(self, name):  # everything after the appearance step is out of this test's scope
        raise _Stop(name)


class _Stop(Exception):
    pass


def test_live_apply_hands_the_values_to_bw_gui_before_taking_them_over():
    """apply_theme stores (Ansicht-Menü path); until then ``user_preferences`` is the stored state."""
    host = _LiveHost()
    with pytest.raises(_Stop):
        host._apply_user_preferences_live({THEME_KEY: "mono_night", THEME_INTENSITY_KEY: "dezent"})
    ((step, values, marker_then),) = host.calls
    assert step == "appearance" and marker_then == "stored"
    assert (values[THEME_KEY], values[THEME_INTENSITY_KEY]) == ("mono_night", "dezent")
    assert host.user_preferences[THEME_KEY] == "mono_night"


@pytest.fixture(scope="module")
def tk_root():
    root = create_tk_root()
    root.withdraw()
    configure_ttk_theme(root, "mono_day")
    yield root
    root.destroy()


def test_cancel_keeps_a_live_font_choice(tk_root, monkeypatch):
    """Cancel follows bw-gui: the live choice is not reverted and is committed."""
    monkeypatch.setattr(tk_root, "wait_window", lambda *_: None)
    monkeypatch.setattr(ui.Toplevel, "grab_set", lambda self: None)
    live: list[dict] = []
    commits: list[dict] = []
    dialog = TabbedSettingsDialog(
        tk_root, title="t", theme_key="mono_day", spec=_build_dialog_spec(),
        initial_values=normalize_user_preferences({}), initial_section=APPEARANCE_SECTION_KEY,
        on_live_apply=live.append, on_commit=commits.append,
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


class _Memory:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def restore(self) -> None:
        self.calls.append("restore")

    def start_tracking(self) -> None:
        self.calls.append("track")

    def flush(self) -> None:
        self.calls.append("flush")


class _GeometryHost(BlattwerkAppPersistenceMixin):
    def __init__(self, *, embedded: bool, preferences: dict) -> None:
        self.embedded = embedded
        self.user_preferences = preferences
        self.ui_settings: dict = {}
        self.memory_args: dict | None = None

    def geometry_memory(self, *, load, save, enabled):
        if self.embedded:
            return None
        self.memory_args = {"load": load, "save": save, "enabled": enabled}
        return _Memory()


def test_window_geometry_goes_through_bw_guis_memory(monkeypatch):
    import blattwerk.ui.blatt_ui_persistence_history as history

    written: list[dict] = []
    monkeypatch.setattr(history, "save_ui_settings", lambda settings: written.append(dict(settings)))
    host = _GeometryHost(embedded=False, preferences=normalize_user_preferences({REMEMBER_WINDOW_GEOMETRY_KEY: True}))
    host._restore_window_geometry()
    host._start_window_geometry_tracking()
    host._flush_window_geometry()
    assert host._window_geometry_memory.calls == ["restore", "track", "flush"]
    args = host.memory_args
    assert args["enabled"]() is True
    args["save"]("900x600+10+20")
    assert args["load"]() == "900x600+10+20" and written[-1]["window_geometry"] == "900x600+10+20"
    args["save"](None)  # setting off: forget
    assert "window_geometry" not in host.ui_settings and "window_geometry" not in written[-1]
    host.user_preferences = normalize_user_preferences({})
    assert args["enabled"]() is False  # read fresh each time (bw-gui default: off)


def test_embedded_the_window_geometry_is_the_hosts():
    host = _GeometryHost(embedded=True, preferences=normalize_user_preferences({REMEMBER_WINDOW_GEOMETRY_KEY: True}))
    host._restore_window_geometry()
    host._start_window_geometry_tracking()
    host._flush_window_geometry()  # nothing to do, no error
    assert host._window_geometry_memory is None

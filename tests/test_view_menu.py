"""Menüs „Ansicht“, „Datei“ und „Extras“: Hinweise und Aktionen aus der Registry (headless).

Die Fake-App nutzt die echten Mixins und die echte Registry
(``build_preview_keybinding_registry``); nur die Aktionen, die Tk bräuchten,
protokollieren ihren Aufruf. Erwartungen stehen als feste Texte da, damit sie nicht
nur die Registry gegen sich selbst vergleichen.
"""

from __future__ import annotations

import pytest

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.menu._menu_mnemonics import collect_mnemonics

from app.core.document_type_registry import DOCUMENT_TYPE_EXAM, DOCUMENT_TYPE_KURZENTWURF, DOCUMENT_TYPE_PRESENTATION, DOCUMENT_TYPE_WORKSHEET
from app.ui.blatt_shortcuts import PAGE_FORMAT_INTENTS, build_preview_keybinding_registry
from app.ui.blatt_ui_document_tabs import BlattwerkDocumentTabsMixin
from app.ui.blatt_ui_menu_items import BlattwerkAppMenuItemsMixin
from app.ui.blatt_ui_menu_view import BlattwerkAppMenuViewMixin
from app.ui.blatt_ui_preview_toolbar import BlattwerkAppPreviewToolbarMixin
from app.ui.ui_constants import EDITOR_VIEW_BOTH, VIEW_FIT_WIDTH, VIEW_LAYOUT_SINGLE

_RECORDED = frozenset({
    "prev_page", "next_page", "_compile_now", "open_export_dialog", "open_help_preview_window", "pick_input",
    "create_new_markdown_file", "save_markdown_file_as", "_open_local_settings_dialog", "_cycle_theme",
    "_cycle_font_profile", "_open_last_markdown", "_toggle_shortcut_debug_overlay", "_toggle_shortcut_debug_offline",
    "_handle_global_escape", "_scroll_preview_vertical", "_cycle_design_color_profile", "set_view_fit_mode",
    "set_preview_layout_mode", "change_zoom", "_set_editor_view_mode", "refresh_preview",
    "_convert_markdown_tables_in_active_tab", "open_help_docs_dialog", "_open_recent_file",
})
"""Aktionen, die in der echten App Tk bräuchten: hier protokollieren sie nur."""


class _Var:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class _FakeApp(BlattwerkAppMenuViewMixin, BlattwerkAppMenuItemsMixin, BlattwerkAppPreviewToolbarMixin, BlattwerkDocumentTabsMixin):
    def __init__(self, document_type=DOCUMENT_TYPE_WORKSHEET, preferences=None):
        self.log = []
        self.user_preferences = preferences or {}
        self.recent_files = []
        self._current_preview_document_type = document_type
        self.preview_mode_var = _Var("worksheet")
        self.preview_page_format_var = _Var("a4_portrait")
        self.preview_contrast_var = _Var("standard")
        self.preview_black_screen_var = _Var("none")
        self.preview_fit_mode_var = _Var(VIEW_FIT_WIDTH)
        self.preview_layout_mode_var = _Var(VIEW_LAYOUT_SINGLE)
        self.editor_view_mode_var = _Var(EDITOR_VIEW_BOTH)
        self.shortcut_debug_enabled_var = _Var(False)
        self.keybinding_registry = build_preview_keybinding_registry(self)

    def __getattr__(self, name):
        if name in _RECORDED:
            return lambda *args: self.log.append((name, *args))
        raise AttributeError(name)


def _labels(items):
    """Beschriftungen, Trennlinie als ``"---"``, Untermenü als ``(label, [...])``, grau als ``"~label"``."""
    result = []
    for item in items:
        kind = item.get("type", "command")
        if kind == "separator":
            result.append("---")
        elif kind == "submenu":
            result.append((item["label"], _labels(item["items"])))
        else:
            result.append(("~" if kind == "disabled" else "") + item["label"])
    return result


def _find(items, label):
    return next(item for item in items if item.get("label") == label)


def test_view_menu_on_a_worksheet():
    assert _labels(_FakeApp()._menu_view_items()) == [
        "Seitenbreite (0)", "Ganze Seite (1)",
        "---",
        "Einzelseite (E)", "Seiten nebeneinander (N)", "Seiten untereinander (U)",
        "---",
        "Nur Vorschau (Strg+1)", "Vorschau und Schreibbereich (Strg+2)", "Nur Schreibbereich (Strg+3)",
        "---",
        "Vorschau aktualisieren (Leertaste)", "Vergrößern (+)", "Verkleinern (-)",
        "---",
        ("Vorschau-Ansicht (Tab)", ["Aufgabe", "Lösung"]),
        ("Seitenformat", ["DIN A4 (4)", "A4 quer (Q)", "DIN A5 (5)"]),
        ("Kontrast (S)", ["Normal", "Hoch"]),
        "Farbprofil wechseln (F)", "Schriftprofil wechseln (Strg+Shift+F)",
        "~Black-Screen vorher und nachher",
        "---",
        "Lernhilfenansicht (Strg+Shift+H)",
    ]


def test_presentation_offers_slide_formats_and_black_screen():
    items = _FakeApp(DOCUMENT_TYPE_PRESENTATION)._menu_view_items()
    labels = _labels(items)
    assert "~Vorschau-Ansicht (Tab)" in labels
    assert ("Seitenformat", ["16:9", "16:10", "4:3"]) in labels
    assert "Black-Screen vorher und nachher (K)" in labels


def test_exam_offers_three_views_and_kurzentwurf_none():
    assert ("Vorschau-Ansicht (Tab)", ["Aufgabe", "Lösung", "Erwartungshorizont"]) in _labels(_FakeApp(DOCUMENT_TYPE_EXAM)._menu_view_items())
    labels = _labels(_FakeApp(DOCUMENT_TYPE_KURZENTWURF)._menu_view_items())
    assert "~Vorschau-Ansicht (Tab)" in labels and "~Seitenformat" in labels


def test_no_document_greys_every_document_choice():
    labels = _labels(_FakeApp(None)._menu_view_items())
    for label in ("~Vorschau-Ansicht (Tab)", "~Seitenformat", "~Black-Screen vorher und nachher"):
        assert label in labels


def test_menu_rows_run_the_same_actions_as_the_keys():
    app = _FakeApp(DOCUMENT_TYPE_EXAM)
    items = app._menu_view_items()
    _find(items, "Nur Vorschau (Strg+1)")["command"]()
    _find(items, "Vergrößern (+)")["command"]()
    _find(items, "Vorschau aktualisieren (Leertaste)")["command"]()
    assert app.log == [("_set_editor_view_mode", "preview_only"), ("change_zoom", 10), ("_compile_now",)]


def test_choice_rows_set_their_option_and_refresh():
    app = _FakeApp(DOCUMENT_TYPE_WORKSHEET)
    items = app._menu_view_items()
    _find(_find(items, "Vorschau-Ansicht (Tab)")["items"], "Lösung")["command"]()
    _find(_find(items, "Seitenformat")["items"], "DIN A5 (5)")["command"]()
    _find(_find(items, "Kontrast (S)")["items"], "Hoch")["command"]()
    assert (app.preview_mode_var.get(), app.preview_page_format_var.get(), app.preview_contrast_var.get()) == (
        "solution", "a5_landscape", "strong",
    )
    assert app.log.count(("refresh_preview",)) == 3


def test_an_open_menu_cannot_set_a_format_the_new_view_hides():
    """Menü offen, dann Erwartungshorizont gewählt: die alte Formatzeile ändert nichts mehr."""
    app = _FakeApp(DOCUMENT_TYPE_EXAM)
    items = app._menu_view_items()
    _find(_find(items, "Vorschau-Ansicht (Tab)")["items"], "Erwartungshorizont")["command"]()
    _find(_find(items, "Seitenformat")["items"], "DIN A5 (5)")["command"]()
    assert app.preview_page_format_var.get() == "a4_portrait"
    assert _labels(app._menu_view_items()).count("~Seitenformat") == 1


def test_checked_radios_follow_the_state():
    app = _FakeApp(DOCUMENT_TYPE_WORKSHEET)
    app.preview_page_format_var.set("a4_landscape")
    rows = _find(app._menu_view_items(), "Seitenformat")["items"]
    assert [row["checked"] for row in rows] == [False, True, False]


@pytest.mark.parametrize("preferences", [{"shortcuts_menu_hints_visible": False}, {"shortcuts_preview_group_enabled": False}])
def test_hints_disappear_when_hidden_or_when_window_keys_are_off(preferences):
    app = _FakeApp(preferences=preferences)
    labels = _labels(app._menu_view_items())
    assert labels[0] == "Seitenbreite" and ("Seitenformat", ["DIN A4", "A4 quer", "DIN A5"]) in labels
    assert _labels(app._menu_file_items())[3] == "Exportieren…"


def test_file_menu_has_export_and_leaves_settings_and_quit_to_bw_gui():
    app = _FakeApp()
    items = app._menu_file_items()
    assert _labels(items) == [
        "Neues Dokument… (Strg+N)", "Markdown öffnen… (Strg+O)", "Speichern unter… (Strg+Shift+S)",
        "Exportieren… (Strg+E)", ("Zuletzt geöffnet", ["~(leer)"]),
    ]
    items[3]["command"]()
    assert app.log == [("open_export_dialog",)]


def test_extras_has_the_debug_overlay_switch():
    app = _FakeApp()
    row = _find(app._menu_extras_items(), "Shortcut-Debug-Overlay (Strg+Shift+D)")
    assert row["type"] == "checkbox" and row["checked"] is False
    row["command"]()
    assert app.log == [("_toggle_shortcut_debug_overlay",)]


def test_menus_are_valid_bw_gui_menus():
    for document_type in (None, DOCUMENT_TYPE_WORKSHEET, DOCUMENT_TYPE_PRESENTATION, DOCUMENT_TYPE_EXAM):
        app = _FakeApp(document_type)
        for items in (app._menu_view_items(), app._menu_file_items(), app._menu_extras_items()):
            assert collect_mnemonics(app._to_shared_menu_items(items)) == {}


def test_page_format_keys_come_from_one_table():
    registry = build_preview_keybinding_registry(_FakeApp())
    assert {fmt: str(registry.shortcut_for_intent(intent)) for fmt, intent in PAGE_FORMAT_INTENTS.items()} == {
        "a4_portrait": "4", "a4_landscape": "Q", "a5_landscape": "5",
    }
    assert registry.find_conflicts() == []


def test_unknown_intent_is_an_error_not_a_dead_menu_row():
    with pytest.raises(KeyError):
        _FakeApp()._intent_handler("preview.does_not_exist")

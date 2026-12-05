"""Menü „Bearbeiten“, Befehlstabelle des Schreibbereichs und Ausgrauen (headless).

Die Erwartungen stehen bewusst als feste Texte da („Suchen (Strg+F)“): Sie prüfen,
dass Menü und Tastenbindung dieselbe Tabelle lesen, ohne die Tabelle nur gegen
sich selbst zu vergleichen.
"""

from __future__ import annotations

import pytest

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.contracts.key_spec import overlaps
from bw_gui.contracts.multicursor_commands import MULTICURSOR_COMMANDS
from bw_gui.menu._menu_mnemonics import collect_mnemonics

from app.ui.blatt_ui_block_insert_menu import BlattwerkAppBlockInsertMenuMixin
from app.ui.blatt_ui_menu_edit import BlattwerkAppMenuEditMixin, greyed_menu_items
from app.ui.blatt_ui_menu_items import BlattwerkAppMenuItemsMixin
from app.ui.editor_commands import EDITOR_MENU_GROUPS, MULTICURSOR_COMMAND_LABELS, EditorCommand, build_editor_commands
from app.ui.editor_marker_shortcuts import MARKER_KEY_ACTIONS
from app.ui.ui_constants import EDITOR_DOCUMENT_LOADED, EDITOR_DOCUMENT_NOT_LOADED, EDITOR_VIEW_BOTH, EDITOR_VIEW_PREVIEW_ONLY


class _Var:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class _Widget:
    def __init__(self, log):
        self.log = log

    def focus_set(self):
        self.log.append("focus")


class _Multicursor:
    def __init__(self, log):
        self.log = log

    def invoke(self, name):
        self.log.append(("invoke", name))


class _FakeApp(BlattwerkAppMenuEditMixin, BlattwerkAppMenuItemsMixin, BlattwerkAppBlockInsertMenuMixin):
    """Host ohne Tk: jede Editor-Methode, die die Tabelle braucht, protokolliert nur ihren Aufruf."""

    def __init__(self, *, mode=EDITOR_VIEW_BOTH, state=EDITOR_DOCUMENT_LOADED, preferences=None):
        self.log = []
        self.editor_widget = _Widget(self.log)
        self.editor_multicursor = _Multicursor(self.log)
        self.editor_view_mode_var = _Var(mode)
        self._editor_document_state = state
        self.user_preferences = preferences or {}

    def __getattr__(self, name):
        if name.startswith(("_on_editor", "_toggle_editor", "_editor_single", "_editor_marker")):
            return lambda *args: self.log.append((name, *args))
        raise AttributeError(name)

    def _editor_commands(self):
        return build_editor_commands(self)

    def _insert_block_from_menu(self, snippet, block_type):
        self.log.append(("insert", block_type))


def _labels(items):
    """Beschriftungen der Zeilen, Trennlinie als ``"---"``, Untermenü als ``(label, [...])``."""
    result = []
    for item in items:
        if item.get("type") == "separator":
            result.append("---")
        elif item.get("type") == "submenu":
            result.append((item["label"], _labels(item["items"])))
        else:
            result.append(item["label"])
    return result


def test_edit_menu_blocks_and_labels():
    assert _labels(_FakeApp()._menu_edit_items()) == [
        "Rückgängig (Strg+Z)", "Wiederholen (Strg+Y)",
        "---",
        "Ausschneiden (Strg+X)", "Kopieren (Strg+C)", "Einfügen (Strg+V)", "Alles auswählen (Strg+A)",
        "---",
        "Suchen (Strg+F)", "Ersetzen (Strg+H)",
        "---",
        "Aus-/Einkommentieren (%)",
        ("Formatieren", [
            "Kursiv / Fett (*)", "Kursiv / Unterstrichen (_)", "Hervorheben (=)", "Spoiler (|)",
            "Formel ($)", "Code / Codeblock (`)", "Hochstellen (^)", "Tiefstellen / Durchstreichen (~)",
        ]),
        "---",
        "Vorschläge anzeigen (Strg+Leertaste)", "Blockpaar ::: ::: einfügen (Strg+:)",
    ]


def test_format_submenu_follows_the_marker_table():
    submenu = next(item for item in _FakeApp()._menu_edit_items() if item.get("type") == "submenu")
    assert [item["label"].rsplit(" (", 1)[0] for item in submenu["items"]] == [action.label for action in MARKER_KEY_ACTIONS]


def test_hints_follow_the_menu_hint_setting():
    labels = _labels(_FakeApp(preferences={"shortcuts_menu_hints_visible": False})._menu_edit_items())
    assert labels[0] == "Rückgängig" and "Suchen" in labels


def test_disabled_editor_keys_drop_only_their_hints():
    labels = _labels(_FakeApp(preferences={"shortcuts_editor_group_enabled": False})._menu_edit_items())
    assert "Rückgängig (Strg+Z)" in labels and "Suchen" in labels and "Aus-/Einkommentieren" in labels


def test_menu_commands_focus_the_editor_first_and_run_their_action():
    app = _FakeApp()
    commands = {item["label"]: item["command"] for item in app._menu_edit_items() if "command" in item}
    commands["Kopieren (Strg+C)"]()
    commands["Suchen (Strg+F)"]()
    commands["Aus-/Einkommentieren (%)"]()
    assert app.log == [
        "focus", ("invoke", "copy"),
        "focus", ("_toggle_editor_find_bar",),
        "focus", ("_on_editor_comment_menu",),
    ]
    submenu = next(item for item in app._menu_edit_items() if item.get("type") == "submenu")
    app.log.clear()
    submenu["items"][0]["command"]()
    assert app.log == ["focus", ("_on_editor_marker_menu", "star")]


@pytest.mark.parametrize(
    ("mode", "state", "enabled"),
    [
        (EDITOR_VIEW_BOTH, EDITOR_DOCUMENT_LOADED, True),
        (EDITOR_VIEW_PREVIEW_ONLY, EDITOR_DOCUMENT_LOADED, False),
        (EDITOR_VIEW_BOTH, EDITOR_DOCUMENT_NOT_LOADED, False),
    ],
)
def test_editor_menu_enabled_states(mode, state, enabled):
    assert _FakeApp(mode=mode, state=state)._editor_menu_enabled() is enabled


def test_greyed_items_keep_separators_and_submenus_and_drop_actions():
    items = [
        {"type": "command", "label": "A", "command": print, "mnemonic": "a", "description": "x"},
        {"type": "separator"},
        {"type": "submenu", "label": "S", "items": [{"type": "radio", "label": "R", "checked": True, "command": print}]},
    ]
    assert greyed_menu_items(items) == [
        {"type": "disabled", "label": "A"},
        {"type": "separator"},
        {"type": "submenu", "label": "S", "items": [{"type": "disabled", "label": "R"}]},
    ]


def test_greyed_insert_menu_is_a_valid_bw_gui_menu():
    app = _FakeApp(mode=EDITOR_VIEW_PREVIEW_ONLY)
    shared = app._to_shared_menu_items(app._editor_dependent_menu(app._menu_insert_block_items()))
    assert collect_mnemonics(shared) == {}
    leaves = [child for item in shared for child in (item.items if item.type == "submenu" else (item,))]
    assert leaves and all(item.type == "disabled" for item in leaves)
    assert app._editor_dependent_menu(app._menu_insert_block_items()) == greyed_menu_items(app._menu_insert_block_items())


def test_enabled_editor_keeps_menus_unchanged():
    app = _FakeApp()
    items = app._menu_insert_block_items()
    assert app._editor_dependent_menu(items) is items


def test_command_table_is_consistent():
    commands = build_editor_commands(_FakeApp())
    ids = [command.binding_id for command in commands]
    assert len(ids) == len(set(ids))
    specs = [(command.binding_id, spec) for command in commands for spec in command.keys]
    clashes = [(a, b) for i, (a, first) in enumerate(specs) for b, second in specs[i + 1:] if a != b and overlaps(first, second)]
    assert clashes == []
    assert {command.menu_group for command in commands if command.on_menu} <= set(EDITOR_MENU_GROUPS)
    assert set(MULTICURSOR_COMMAND_LABELS) == {command.name for command in MULTICURSOR_COMMANDS}


def test_menu_command_without_label_is_rejected():
    with pytest.raises(ValueError, match="label"):
        EditorCommand("x", (), None, on_menu=print, menu_group="search")

"""Kürzelübersicht (Menü „Shortcuts“): Zeilen aus den KeySpecs, Gruppen über ein ausdrückliches Feld.

Geprüft werden das Zeilenformat, die Gruppierung, beide Adapter (Registry und
Befehlstabelle des Schreibbereichs) und die Filter nach Einstellungen. Die Tabellen
selbst sind die echten; nur die App-Methoden sind Stubs.
"""

from __future__ import annotations

import pytest

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.contracts.key_spec import KeySpec
from bw_gui.shortcuts import humanize_key_group

from app.ui.blatt_shortcuts import build_preview_keybinding_registry
from app.ui.blatt_ui_menu_items import EDITOR_OVERVIEW_HEADING, BlattwerkAppMenuItemsMixin
from app.ui.editor_commands import build_editor_commands, editor_overview_entries
from app.ui.shortcut_overview import OVERVIEW_GROUP_KEY, OverviewEntry, iter_overview_lines, overview_line, registry_overview_entries

_k = KeySpec.parse


class _AnyMethodStubApp:
    """Jeder Attributzugriff liefert einen No-Op: Registry und Befehlstabelle brauchen nur Verweise."""

    def __getattr__(self, _name):
        return lambda *_args, **_kwargs: None


def _registry_lines():
    return list(iter_overview_lines(registry_overview_entries(build_preview_keybinding_registry(_AnyMethodStubApp()).all())))


def _editor_lines():
    return list(iter_overview_lines(editor_overview_entries(build_editor_commands(_AnyMethodStubApp()))))


def test_line_format_and_grouping():
    entries = [OverviewEntry("a", (_k("4"),), "Format"), OverviewEntry("a", (_k("Q"),)), OverviewEntry("b", (_k("Ctrl+E"),), "Export")]
    assert list(iter_overview_lines(entries)) == ["4/Q   Format", "Strg+E   Export"]
    assert overview_line("Esc", "Zurück") == "Esc   Zurück"


@pytest.mark.parametrize("entries", [[OverviewEntry("a", (_k("4"),))], [OverviewEntry("a", (_k("4"),), "x"), OverviewEntry("a", (_k("5"),), "y")]])
def test_a_group_needs_exactly_one_label(entries):
    with pytest.raises(ValueError, match="genau ein Label"):
        list(iter_overview_lines(entries))


def test_registry_rows_have_a_label_or_a_group_with_a_label():
    definitions = build_preview_keybinding_registry(_AnyMethodStubApp()).all()
    labelled = {definition.binding_id for definition in definitions if definition.description}
    for definition in definitions:
        if definition.description:
            assert OVERVIEW_GROUP_KEY not in definition.metadata, definition.binding_id
        else:
            assert definition.metadata.get(OVERVIEW_GROUP_KEY) in labelled, definition.binding_id


def test_no_label_repeats_its_own_key_text():
    """Tastentext gehört nicht mehr in die Beschreibung: Er entsteht aus der KeySpec."""
    for definition in build_preview_keybinding_registry(_AnyMethodStubApp()).all():
        key_text = humanize_key_group([definition.primary_key])
        assert not definition.description.startswith(key_text + " "), definition.binding_id


def test_registry_overview_examples():
    lines = _registry_lines()
    for line in ("4/Q/5   Seitenformat A4 / A4 quer / A5", "Esc   Zurück", "O/Strg+O   Markdown öffnen",
                 "Strg+1/2/3   Vorschau / beides / Schreibbereich", "-/+   Verkleinern / Vergrößern"):
        assert line in lines


def test_editor_overview_examples():
    lines = _editor_lines()
    for line in ("Strg+Z   Rückgängig", "Strg+Y/Strg+Shift+Z   Wiederholen", "Strg+F   Suchen", "%   Aus-/Einkommentieren",
                 "*   Kursiv / Fett", "Strg+Rücktaste/Entf   Wort davor / danach löschen",
                 "Strg+Alt+Hoch/Runter   Cursor darüber / darunter hinzufügen"):
        assert line in lines
    assert not any(line.startswith(("Tab ", "Enter ")) for line in lines)


class _MenuApp(BlattwerkAppMenuItemsMixin):
    def __init__(self, preferences):
        self.user_preferences = preferences
        self.keybinding_registry = build_preview_keybinding_registry(_AnyMethodStubApp())

    def _editor_commands(self):
        return build_editor_commands(_AnyMethodStubApp())


def _menu(preferences):
    return [item.get("label", "---") for item in _MenuApp(preferences)._menu_shortcuts_items()]


def test_shortcuts_menu_shows_both_parts_with_a_heading():
    labels = _menu({})
    heading = labels.index(EDITOR_OVERVIEW_HEADING)
    assert labels[: heading - 1] == _registry_lines() and labels[heading + 1:] == _editor_lines()


def test_shortcuts_menu_drops_parts_whose_keys_are_off():
    without_window = _menu({"shortcuts_preview_group_enabled": False})
    assert without_window[0] == EDITOR_OVERVIEW_HEADING
    without_editor = _menu({"shortcuts_editor_group_enabled": False})
    assert "Strg+Z   Rückgängig" in without_editor and "Strg+F   Suchen" not in without_editor
    assert _menu({"shortcuts_menu_hints_visible": False}) == ["(leer)"]

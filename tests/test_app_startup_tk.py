"""Starttest: echtes Blattwerk-Hauptfenster (isolierte Konfiguration, kein Dokument), Tasten ohne OS-Fokus.

Baut ``BlattwerkApp`` ohne Startdatei; die lokale Konfiguration liegt (wie in der
autouse-Fixture von ``conftest.py``, hier modulweit) im Temp-Verzeichnis -- keine
echten Einstellungen.
Tastendrücke laufen über ``bw_gui.testing.keys.press_key`` durch die bw-gui-
Dispatcher; das ``background_windows``-Plugin gibt den OS-Vordergrund sofort zurück.

Abgesichert: Start über ``BwBaseWindow`` mit installiertem Router ohne fremde
``all``-Tastaturbindungen, die Hauptfenster-Kürzel hängen am Window-Binder
(``Ctrl+Shift+D`` öffnet das Debug-Overlay ohne Feststelltaste), und die
Menü-Hinweistexte kommen aus der Registry.
"""

from __future__ import annotations

import pytest

from bw_gui.runtime.key_router import router_for
from bw_gui.testing.keys import press_key
from bw_gui.testing.tk_root import create_tk_root

SHIFT, CONTROL = 0x0001, 0x0004


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    """Ein Hauptfenster für das Modul (ein Tk-Interpreter; isolierte Konfiguration)."""
    from app.storage import local_config_store
    from app.ui.blatt_ui import BlattwerkApp

    state_dir = tmp_path_factory.mktemp("blattwerk_start_state")
    patcher = pytest.MonkeyPatch()
    for name in ("STORAGE_STATE_DIR", "LOCAL_CONFIG_PATH", "LEGACY_RECENT_FILES_PATH", "LEGACY_UI_SETTINGS_PATH",
                 "ROOT_LEGACY_RECENT_FILES_PATH", "ROOT_LEGACY_UI_SETTINGS_PATH"):
        target = state_dir if name == "STORAGE_STATE_DIR" else state_dir / f"{name.lower()}.json"
        patcher.setattr(local_config_store, name, target)
    instance = create_tk_root(BlattwerkApp)
    instance.root.update()
    yield instance
    instance.root.destroy()
    patcher.undo()


def test_start_installs_router_and_window_shortcuts(app):
    assert router_for(app.root).verify() == []
    assert app._window_shortcut_binder.registry.all()


def test_shortcuts_menu_lists_window_and_editor_keys(app):
    """Menü „Shortcuts“: Fenster-Tasten aus der Registry, dann der Schreibbereich aus der Befehlstabelle."""
    labels = [item.get("label", "---") for item in app._menu_shortcuts_items()]
    assert "Strg+E   Exportieren" in labels and "O/Strg+O   Markdown öffnen" in labels
    heading = labels.index("Schreibbereich (Formatieren/Kommentieren: erst markieren)")
    assert labels.index("Strg+E   Exportieren") < heading < labels.index("Strg+F   Suchen")
    assert "Strg+Z   Rückgängig" in labels and "%   Aus-/Einkommentieren" in labels


def test_menu_bar_has_bearbeiten_and_greys_editor_menus_without_a_document(app):
    """Leiste: Datei, Bearbeiten (Alt+B), Ansicht, Einfügen …; ohne Dokument sind Bearbeiten und Einfügen grau."""
    definitions = app._menu_bar.definitions
    assert [d.key for d in definitions][:4] == ["file", "edit", "view", "insert_block"]
    edit = next(d for d in definitions if d.key == "edit")
    assert (edit.label, edit.alt) == ("Bearbeiten", "b")
    assert not app._editor_menu_enabled()
    edit_items = edit.items_provider()
    assert edit_items and all(item.type in {"disabled", "separator", "submenu"} for item in edit_items)
    assert edit_items[0].label == "Rückgängig (Strg+Z)"


def test_file_menu_ends_with_bw_gui_settings_and_quit(app):
    """Datei: eigene Einträge mit Hinweisen, dann bw-guis Einstellungen und Beenden (je einmal)."""
    file_section = next(d for d in app._menu_bar.definitions if d.key == "file")
    labels = [item.label for item in file_section.items_provider() if item.type != "separator"]
    assert labels[3] == "Exportieren… (Strg+E)"
    assert labels[-2:] == ["Einstellungen", "Beenden"] and labels.count("Beenden") == 1


def test_ctrl_shift_d_toggles_the_debug_overlay(app):
    before = bool(app.shortcut_debug_enabled_var.get())
    assert press_key(app.root, "D", state=CONTROL | SHIFT) is True
    app.root.update()
    assert bool(app.shortcut_debug_enabled_var.get()) is not before


def test_editor_keys_run_on_the_editor_widget_binder(app):
    """Strg+F im Schreibbereich öffnet die Suchleiste, Esc in der Suche schließt sie wieder."""
    assert press_key(app.editor_widget, "f", state=CONTROL) is True
    assert app._editor_search_visible is True
    assert press_key(app._editor_search_query_entry, "Escape") is True
    assert app._editor_search_visible is False


def test_several_cursors_work_in_the_real_app(app, tmp_path):
    """Durchlauf im echten Fenster: Cursor setzen, tippen, Undo mit Cursorn, Esc, Dokumentwechsel."""
    doc = tmp_path / "doc.abw"
    doc.write_text("Zeile eins\nZeile zwei\nZeile drei\n", encoding="utf-8")
    app._load_editor_content(doc)
    app.root.update()
    text, controller = app.editor_widget, app.editor_multicursor
    ctrl_alt = CONTROL | 0x20000

    text.mark_set("insert", "1.0")
    assert press_key(text, "Down", state=ctrl_alt) is True
    assert press_key(text, "Down", state=ctrl_alt) is True
    assert controller.is_active()
    assert press_key(text, "x", char="x") is True
    assert text.get("1.0", "end-1c") == "xZeile eins\nxZeile zwei\nxZeile drei\n"

    assert press_key(text, "z", state=CONTROL) is True
    assert text.get("1.0", "end-1c") == "Zeile eins\nZeile zwei\nZeile drei\n" and controller.is_active()

    assert press_key(text, "Escape") is True
    assert not controller.is_active()

    other = tmp_path / "other.abw"
    other.write_text("Anderer Text\n", encoding="utf-8")
    app._load_editor_content(other)
    press_key(text, "z", state=CONTROL)
    assert text.get("1.0", "end-1c") == "Anderer Text\n"

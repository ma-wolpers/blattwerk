"""Lokale Konfiguration über ``bw_gui.files``: Golden-Bytes und Lesefehler (bw-gui-Plan B1).

Nur der von ``tests/conftest.py`` gesetzte Temp-Datenordner; nie der echte.
"""

from __future__ import annotations

import json
from datetime import datetime

import pytest
from bw_gui.files import FileAccessError

from blattwerk.storage import local_config_file
from blattwerk.storage import local_config_store as lcs
from blattwerk.storage import state_location
from blattwerk.storage.local_config_file import broken_copy_path, take_config_notices


def _broken_copies():
    """Die beiseitegelegten Sicherungen im Datenordner."""
    return sorted(state_location.state_dir().glob("blattwerk_local_config.defekt-*.json"))


def test_saved_config_bytes_are_unchanged(tmp_path):
    """UTF-8 ohne BOM, ``indent=2``, Umlaute im Klartext, kein abschliessender Zeilenumbruch."""
    config = lcs.load_local_config()
    config[lcs.UI_SETTINGS_KEY] = {"theme": "dunkel", "zuletzt": "Übung"}

    saved = lcs.save_local_config(config)

    data = lcs.local_config_path().read_bytes()
    assert data == json.dumps(saved, indent=2, ensure_ascii=False).encode("utf-8")
    assert "Übung".encode("utf-8") in data and not data.endswith(b"\n")


def test_missing_config_gives_defaults_without_notice():
    assert lcs.load_local_config() == lcs.normalize_local_config({})
    assert take_config_notices() == []


@pytest.mark.parametrize("content", [b"{kaputt", b"[1, 2]", b"\xff\xfe{"])
def test_broken_config_is_set_aside_before_anything_overwrites_it(content):
    """Kaputter Inhalt wird gesichert und gemeldet; das Speichern danach legt eine neue Datei an."""
    lcs.local_config_path().write_bytes(content)

    assert lcs.load_local_config() == lcs.normalize_local_config({})

    [backup] = _broken_copies()
    assert backup.read_bytes() == content
    [notice] = take_config_notices()
    assert str(backup) in notice
    lcs.save_ui_settings({"theme": "dunkel"})
    assert lcs.load_ui_settings() == {"theme": "dunkel"}
    assert _broken_copies() == [backup]


def test_set_aside_never_overwrites_an_older_backup(monkeypatch):
    """Gleiche Sekunde, Name schon vergeben: die neue Sicherung bekommt ``-2``."""
    now = datetime(2026, 12, 25, 14, 30, 0)
    monkeypatch.setattr(local_config_file, "datetime", type("_Clock", (), {"now": staticmethod(lambda: now)}))
    path = lcs.local_config_path()
    broken_copy_path(path, now).write_text("alt", encoding="utf-8")
    path.write_text("{neu-kaputt", encoding="utf-8")

    lcs.load_local_config()

    assert broken_copy_path(path, now).read_text(encoding="utf-8") == "alt"
    assert broken_copy_path(path, now, 2).read_text(encoding="utf-8") == "{neu-kaputt"


def test_unreadable_config_is_never_replaced(monkeypatch):
    """Gesperrt oder ohne Rechte: Standardwerte, Hinweis, und Speichern laesst die Datei stehen."""
    path = lcs.local_config_path()
    path.write_text(json.dumps({"ui_settings": {"theme": "hell"}}), encoding="utf-8")

    def _locked(read_path, *_args, **_kwargs):
        raise FileAccessError(f"„{read_path.name}“ ist gesperrt.", path=read_path)

    monkeypatch.setattr(local_config_file, "read_json_or_default", _locked)

    assert lcs.load_local_config() == lcs.normalize_local_config({})
    lcs.save_ui_settings({"theme": "dunkel"})

    assert json.loads(path.read_text(encoding="utf-8")) == {"ui_settings": {"theme": "hell"}}
    assert _broken_copies() == []
    [notice] = take_config_notices()
    assert "nicht lesen" in notice and str(path) in notice


def test_broken_config_that_cannot_be_set_aside_stays_untouched(monkeypatch):
    path = lcs.local_config_path()
    path.write_text("{kaputt", encoding="utf-8")
    monkeypatch.setattr(local_config_file, "_set_aside", lambda _path: None)

    lcs.save_ui_settings({"theme": "dunkel"})

    assert path.read_text(encoding="utf-8") == "{kaputt"
    [notice] = take_config_notices()
    assert "ließ sich nicht sichern" in notice


def test_root_legacy_files_live_in_the_program_folder():
    """Die alten Dateien neben dem Programm leiten sich aus dem einen Programmordner ab."""
    assert lcs.ROOT_LEGACY_RECENT_FILES_PATH.parent != state_location.PROGRAM_ROOT  # conftest biegt um
    assert state_location.PROGRAM_ROOT.joinpath("blattwerk", "storage").is_dir()


def test_legacy_migration_adopts_recent_files_and_removes_the_old_file():
    legacy = state_location.state_dir() / lcs.LEGACY_RECENT_FILES_NAME
    legacy.write_text(json.dumps({"recent_files": ["a.abw", "b.abw"]}), encoding="utf-8")

    config = lcs.migrate_legacy_config(delete_legacy_files=True)

    assert config[lcs.RECENT_FILES_KEY] == ["a.abw", "b.abw"]
    assert not legacy.exists()


def test_legacy_migration_keeps_an_unreadable_old_file():
    """Eine alte Datei, die sich nicht lesen laesst, wird nicht geloescht (Inhalt nie uebernommen)."""
    legacy = state_location.state_dir() / lcs.LEGACY_UI_SETTINGS_NAME
    legacy.write_bytes(b"\xff{kaputt")

    lcs.migrate_legacy_config(delete_legacy_files=True)

    assert legacy.read_bytes() == b"\xff{kaputt"


def test_startup_shows_the_notices_once(monkeypatch):
    """Die Oberflaeche zeigt alle Hinweise in einer Warnung und danach keinen mehr."""
    from types import SimpleNamespace

    from blattwerk.ui import blatt_ui_persistence_settings as settings_ui

    shown = []
    monkeypatch.setattr(settings_ui, "messagebox", SimpleNamespace(showwarning=lambda *args: shown.append(args)))
    lcs.local_config_path().write_text("{kaputt", encoding="utf-8")
    lcs.load_local_config()
    show = settings_ui.BlattwerkAppPersistenceSettingsMixin._show_local_config_notices

    show(None)
    show(None)

    [(title, text)] = shown
    assert title == "Einstellungen" and "beschädigt" in text

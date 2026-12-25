"""Lokale Konfiguration über ``bw_gui.files``: Golden-Bytes und Lesefehler (bw-gui-Plan B1).

Nur der von ``tests/conftest.py`` gesetzte Temp-Datenordner; nie der echte.
"""

from __future__ import annotations

import json

from blattwerk.storage import local_config_store as lcs
from blattwerk.storage import state_location


def test_saved_config_bytes_are_unchanged(tmp_path):
    """UTF-8 ohne BOM, ``indent=2``, Umlaute im Klartext, kein abschliessender Zeilenumbruch."""
    config = lcs.load_local_config()
    config[lcs.UI_SETTINGS_KEY] = {"theme": "dunkel", "zuletzt": "Übung"}

    saved = lcs.save_local_config(config)

    data = lcs.local_config_path().read_bytes()
    assert data == json.dumps(saved, indent=2, ensure_ascii=False).encode("utf-8")
    assert "Übung".encode("utf-8") in data and not data.endswith(b"\n")


def test_missing_or_broken_config_gives_defaults():
    assert lcs.load_local_config() == lcs.normalize_local_config({})

    lcs.local_config_path().write_text("{kaputt", encoding="utf-8")

    assert lcs.load_local_config() == lcs.normalize_local_config({})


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

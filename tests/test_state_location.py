"""Datenordner und einmalige Uebernahme des alten Zustandsordners (``blattwerk/storage/state_location.py``).

Alle Tests arbeiten mit Temp-Ordnern; der echte alte Ordner und der echte Datenordner
werden nie beruehrt (die autouse-Fixture in ``conftest.py`` setzt den aufgeloesten Ordner).
"""

from __future__ import annotations

import pytest

from blattwerk.bootstrap.process_locks import default_lock_dir
from blattwerk.storage import local_config_store, state_location
from blattwerk.storage.state_location import LegacyStateConflict, adopt_legacy_state, default_runs_dir


def _make(folder, *names):
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).write_text(name, encoding="utf-8")


def test_moves_every_entry_and_removes_the_old_folder(tmp_path):
    legacy, target = tmp_path / "alt", tmp_path / "neu"
    _make(legacy, "blattwerk_local_config.json")
    _make(legacy / "locks", "app-1.lock")

    assert adopt_legacy_state(legacy, target) == ["blattwerk_local_config.json", "locks"]
    assert (target / "blattwerk_local_config.json").read_text(encoding="utf-8") == "blattwerk_local_config.json"
    assert (target / "locks" / "app-1.lock").exists()
    assert not legacy.exists()


def test_existing_data_folder_with_other_entries_is_fine(tmp_path):
    """Im Datenordner liegen schon die Migrationslaeufe; nur gleiche Namen blockieren."""
    legacy, target = tmp_path / "alt", tmp_path / "neu"
    _make(legacy, "blattwerk_local_config.json")
    _make(target / "migrations", "plan.json")

    assert adopt_legacy_state(legacy, target) == ["blattwerk_local_config.json"]
    assert (target / "migrations" / "plan.json").exists()


def test_same_name_in_both_blocks_and_moves_nothing(tmp_path):
    legacy, target = tmp_path / "alt", tmp_path / "neu"
    _make(legacy, "blattwerk_local_config.json", "blattwerk_recent.json")
    _make(target, "blattwerk_local_config.json")

    with pytest.raises(LegacyStateConflict, match="blattwerk_local_config.json"):
        adopt_legacy_state(legacy, target)
    assert sorted(p.name for p in legacy.iterdir()) == ["blattwerk_local_config.json", "blattwerk_recent.json"]
    assert [p.name for p in target.iterdir()] == ["blattwerk_local_config.json"]


def test_resumes_after_an_interrupted_move(tmp_path):
    """Schon verschobene Eintraege stehen nicht mehr im alten Ordner und kollidieren nicht."""
    legacy, target = tmp_path / "alt", tmp_path / "neu"
    _make(legacy, "blattwerk_recent.json")
    _make(target, "blattwerk_local_config.json")

    assert adopt_legacy_state(legacy, target) == ["blattwerk_recent.json"]
    assert not legacy.exists()


def test_missing_old_folder_does_nothing(tmp_path):
    assert adopt_legacy_state(tmp_path / "gibt-es-nicht", tmp_path / "neu") == []
    assert not (tmp_path / "neu").exists()


def test_every_state_path_uses_the_one_data_folder():
    """Konfiguration, Sperren und Migrationslaeufe liegen im selben Ordner (SSOT)."""
    base = state_location.state_dir()
    assert local_config_store.local_config_path().parent == base
    assert default_lock_dir() == base / "locks"
    assert default_runs_dir() == base / "migrations"


def test_suite_never_resolves_the_real_data_folder(tmp_path_factory):
    """Waechter: in Tests ist der Ordner gesetzt, sonst wuerde der echte alte Ordner verschoben."""
    assert state_location._state_dir is not None
    assert state_location._state_dir.is_relative_to(tmp_path_factory.getbasetemp())

"""Sicherungen beim Speichern (bw-gui-Plan B11; Entscheidungen 41 und 45). Nur ``tmp_path``."""

from __future__ import annotations

import os
from datetime import datetime, timedelta

from blattwerk.storage.document_backup import (
    BACKUP_DIR_NAME,
    LEGACY_BACKUP_DIR_NAME,
    backup_before_save,
    backups_of,
)

T0 = datetime(2026, 12, 25, 8, 0, 0)


def _doc(tmp_path, name="blatt.abw", text="Inhalt"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_backup_lands_in_sicherungen_with_timestamp_name(tmp_path):
    doc = _doc(tmp_path)

    backup = backup_before_save(doc, 3, now=T0)

    assert backup == tmp_path / BACKUP_DIR_NAME / "blatt_20261225_080000.abw"
    assert backup.read_text(encoding="utf-8") == "Inhalt"


def test_rotation_keeps_newest_and_never_touches_other_documents(tmp_path):
    """Bug 5: ``blatt_2`` beginnt mit ``blatt_`` und darf nicht mitrotiert werden."""
    doc = _doc(tmp_path)
    folder = tmp_path / BACKUP_DIR_NAME
    folder.mkdir()
    foreign = folder / "blatt_2_20200101_000000.abw"
    foreign.write_text("fremd", encoding="utf-8")
    for minute in range(4):
        doc.write_text(f"v{minute}", encoding="utf-8")
        stamp = (T0 + timedelta(minutes=minute)).timestamp()
        os.utime(doc, (stamp, stamp))
        backup_before_save(doc, 2, now=T0 + timedelta(minutes=minute))

    kept = [path.read_text(encoding="utf-8") for path in backups_of(doc, folder)]
    assert kept == ["v3", "v2"]
    assert foreign.exists()


def test_second_save_in_the_same_second_keeps_the_older_backup(tmp_path):
    doc = _doc(tmp_path, text="vor dem ersten Speichern")
    backup_before_save(doc, 3, now=T0)
    doc.write_text("nach dem ersten Speichern", encoding="utf-8")

    assert backup_before_save(doc, 3, now=T0) is None
    only = backups_of(doc, tmp_path / BACKUP_DIR_NAME)
    assert [path.read_text(encoding="utf-8") for path in only] == ["vor dem ersten Speichern"]


def test_legacy_backups_of_this_document_move_and_empty_folder_goes(tmp_path):
    doc = _doc(tmp_path)
    legacy = tmp_path / LEGACY_BACKUP_DIR_NAME
    legacy.mkdir()
    (legacy / "blatt_20250101_120000.abw").write_text("alt", encoding="utf-8")

    backup_before_save(doc, 5, now=T0)

    assert not legacy.exists()
    names = sorted(path.name for path in backups_of(doc, tmp_path / BACKUP_DIR_NAME))
    assert names == ["blatt_20250101_120000.abw", "blatt_20261225_080000.abw"]


def test_legacy_folder_with_other_files_stays(tmp_path):
    doc = _doc(tmp_path)
    legacy = tmp_path / LEGACY_BACKUP_DIR_NAME
    legacy.mkdir()
    (legacy / "anderes_20250101_120000.abw").write_text("fremd", encoding="utf-8")

    backup_before_save(doc, 5, now=T0)

    assert (legacy / "anderes_20250101_120000.abw").exists()

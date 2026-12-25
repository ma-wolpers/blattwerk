"""Migrations-Facette des Kern-Dateizugangs (``core/migration/files_port.py``) und ihr Adapter.

Die Primitiven darunter testet bw-gui (``test_files_platform_ops.py``,
``test_files_metadata.py``); hier nur, was die Engine von der Grenze erwartet:
Kern-Fehler statt ``OSError``, Sortierung wie bisher, nie überschreiben. Nur ``tmp_path``.
"""

from __future__ import annotations

import pytest

from blattwerk.core.core_files import CoreFileExistsError, CoreFileMissingError, CoreFilesNotConfigured
from blattwerk.core.migration import files_port, fs_ops
from blattwerk.core.migration.files_port import migration_files
from blattwerk.core.migration.plan import plan_forced_files


def test_list_dir_sorts_by_exact_name_and_keeps_hidden_entries(tmp_path):
    """Die Reihenfolge bestimmt die Eintragsnummern im Plan (bisher ``sorted(os.scandir)``)."""
    folder = tmp_path / "ordner"
    folder.mkdir()
    for name in ("c.md", "B.md", ".versteckt", "a.md"):
        (folder / name).write_text("x", encoding="utf-8")

    names = [path.name for path in migration_files().list_dir(folder)]

    assert names == [".versteckt", "B.md", "a.md", "c.md"]


def test_rename_and_create_never_overwrite(tmp_path):
    src, dst = tmp_path / "a.md", tmp_path / "b.md"
    src.write_bytes(b"neu")
    dst.write_bytes(b"alt")

    with pytest.raises(CoreFileExistsError):
        fs_ops.rename_no_replace(src, dst)
    with pytest.raises(CoreFileExistsError):
        fs_ops.write_new_file(dst, b"anders")

    assert (src.read_bytes(), dst.read_bytes()) == (b"neu", b"alt")


def test_write_new_file_reports_the_identity(tmp_path):
    path = tmp_path / "neu.bin"

    identity = fs_ops.write_new_file(path, b"12345")

    assert identity == fs_ops.identity_of(path)
    assert identity.size == 5


def test_create_dir_refuses_an_existing_folder(tmp_path):
    run_dir = tmp_path / "laeufe" / "20261225-1"

    migration_files().create_dir(run_dir)

    assert run_dir.is_dir()
    with pytest.raises(CoreFileExistsError):
        migration_files().create_dir(run_dir)


def test_append_durable_appends_with_line_endings_as_given(tmp_path):
    journal = tmp_path / "journal.jsonl"

    migration_files().append_durable(journal, "eins\n")
    migration_files().append_durable(journal, "zwei\n")

    assert journal.read_bytes() == b"eins\nzwei\n"


def test_missing_files_are_core_errors(tmp_path):
    missing = tmp_path / "fehlt.md"
    with pytest.raises(CoreFileMissingError):
        fs_ops.stat(missing)
    with pytest.raises(CoreFileMissingError):
        fs_ops.read_with_identity(missing)
    with pytest.raises(CoreFileMissingError):
        fs_ops.remove(missing)


def test_read_with_identity_notices_a_change_while_reading(tmp_path, monkeypatch):
    path = tmp_path / "datei.md"
    path.write_bytes(b"vorher")
    real_stat = fs_ops.stat
    calls = []

    def stat_then_grow(target, **kwargs):
        calls.append(target)
        if len(calls) == 2:
            path.write_bytes(b"nachher, laenger")
        return real_stat(target, **kwargs)

    monkeypatch.setattr(fs_ops, "stat", stat_then_grow)

    with pytest.raises(fs_ops.ChangedDuringRead):
        fs_ops.read_with_identity(path)


def test_without_a_start_point_there_is_no_silent_fallback(monkeypatch):
    monkeypatch.setattr(files_port, "_files", None)
    with pytest.raises(CoreFilesNotConfigured):
        migration_files()


def test_a_missing_forced_file_is_reported_as_missing(tmp_path):
    """Bis 2026-12 brach der Plan hier mit ``FileNotFoundError`` ab, statt „fehlt“ zu melden."""
    plan = plan_forced_files(tmp_path, [tmp_path / "weg.md"], "abw")

    assert [(item.path, item.status) for item in plan.report] == [("weg.md", "fehlt")]
    assert plan.entries == []

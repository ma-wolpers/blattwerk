"""Charakterisierung der Dateisystem-Primitiven in `blattwerk/core/migration/fs_ops.py`.

bw-gui-Plan Schritt 4.0, Commit 0c: Die Primitiven (No-Replace-Umbenennen, exklusives
Anlegen, Zeiten, Schreibschutz, Windows-Attribute, Erstellzeit) wandern als Basis von
``bw_gui.files._platform_ops`` nach bw-gui. Diese Tests halten ihr heutiges Verhalten
fest; die Zeit-Präzision wird gemessen, nicht angenommen (NTFS speichert 100 ns).

`FileIdentity`, `read_with_identity` und `ChangedDuringRead` bleiben als
Recovery-Konzepte der Migration in Blattwerk und sind hier nicht Gegenstand.
Alle Dateien liegen in ``tmp_path``.
"""

from __future__ import annotations

import os
import sys

import pytest

from blattwerk.core.migration import fs_ops

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Windows-Attribute/NTFS")
_NTFS_TICK_NS = 100


def test_rename_no_replace_moves_when_the_target_is_free(tmp_path):
    src, dst = tmp_path / "a.txt", tmp_path / "b.txt"
    src.write_bytes(b"inhalt")

    fs_ops.rename_no_replace(src, dst)

    assert not src.exists()
    assert dst.read_bytes() == b"inhalt"


def test_rename_no_replace_never_overwrites_and_leaves_both_files_unchanged(tmp_path):
    src, dst = tmp_path / "a.txt", tmp_path / "b.txt"
    src.write_bytes(b"neu")
    dst.write_bytes(b"alt")

    with pytest.raises(FileExistsError):
        fs_ops.rename_no_replace(src, dst)

    assert src.read_bytes() == b"neu"
    assert dst.read_bytes() == b"alt"


def test_write_new_file_creates_exclusively_and_reports_the_identity(tmp_path):
    path = tmp_path / "neu.bin"

    identity = fs_ops.write_new_file(path, b"12345")

    assert path.read_bytes() == b"12345"
    assert identity.size == 5
    assert identity.mtime_ns == os.stat(path).st_mtime_ns
    with pytest.raises(FileExistsError):
        fs_ops.write_new_file(path, b"anders")
    assert path.read_bytes() == b"12345"


def test_set_times_keeps_whole_ticks_exactly(tmp_path):
    path = tmp_path / "zeit.txt"
    path.write_bytes(b"x")
    atime, mtime = 1_600_000_000_000_000_000, 1_700_000_000_123_456_700

    fs_ops.set_times(path, atime, mtime)

    assert os.stat(path).st_mtime_ns == mtime


@windows_only
def test_set_times_truncates_below_the_ntfs_tick(tmp_path):
    """Gemessen: NTFS speichert mtime in 100-ns-Schritten, der Rest wird abgeschnitten."""
    path = tmp_path / "zeit.txt"
    path.write_bytes(b"x")
    mtime = 1_700_000_000_123_456_789

    fs_ops.set_times(path, mtime, mtime)

    assert os.stat(path).st_mtime_ns == mtime // _NTFS_TICK_NS * _NTFS_TICK_NS


def test_set_readonly_round_trip(tmp_path):
    path = tmp_path / "schutz.txt"
    path.write_bytes(b"x")
    assert not fs_ops.is_readonly(path)

    fs_ops.set_readonly(path, True)
    try:
        assert fs_ops.is_readonly(path)
    finally:
        fs_ops.set_readonly(path, False)
    assert not fs_ops.is_readonly(path)


@windows_only
def test_set_windows_attributes_sets_hidden_without_touching_read_only(tmp_path):
    path = tmp_path / "sichtbar.txt"
    path.write_bytes(b"x")
    assert not fs_ops.is_hidden(path, os.stat(path))

    assert fs_ops.set_windows_attributes(path, fs_ops.FILE_ATTRIBUTE_HIDDEN) is True

    result = os.stat(path)
    assert fs_ops.is_hidden(path, result)
    assert not fs_ops.is_readonly(path)
    assert fs_ops.set_windows_attributes(path, 0) is True
    assert not fs_ops.is_hidden(path, os.stat(path))


def test_dot_names_count_as_hidden_everywhere(tmp_path):
    path = tmp_path / ".versteckt"
    path.write_bytes(b"x")
    assert fs_ops.is_hidden(path, os.stat(path))


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX-Verhalten")
def test_windows_attributes_are_a_no_op_elsewhere(tmp_path):
    path = tmp_path / "datei.txt"
    path.write_bytes(b"x")
    assert fs_ops.set_windows_attributes(path, fs_ops.FILE_ATTRIBUTE_HIDDEN) is True
    assert fs_ops.file_attributes(os.stat(path)) == 0


@windows_only
def test_set_creation_time_is_read_back_in_whole_ticks(tmp_path):
    path = tmp_path / "geburt.txt"
    path.write_bytes(b"x")
    creation = 1_500_000_000_987_654_321

    assert fs_ops.set_creation_time(path, creation) is True

    assert fs_ops.birthtime_ns(os.stat(path)) == creation // _NTFS_TICK_NS * _NTFS_TICK_NS


def test_set_creation_time_with_none_is_a_successful_no_op(tmp_path):
    path = tmp_path / "datei.txt"
    path.write_bytes(b"x")
    assert fs_ops.set_creation_time(path, None) is True


def test_same_inode_tells_hard_links_from_copies(tmp_path):
    original = tmp_path / "a.txt"
    original.write_bytes(b"x")
    copy = tmp_path / "kopie.txt"
    copy.write_bytes(b"x")
    link = tmp_path / "link.txt"
    os.link(original, link)

    assert fs_ops.same_inode(original, link)
    assert not fs_ops.same_inode(original, copy)


def test_regular_files_are_no_reparse_points(tmp_path):
    path = tmp_path / "datei.txt"
    path.write_bytes(b"x")
    assert not fs_ops.is_link_or_reparse(path)

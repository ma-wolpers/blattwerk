"""The core's file port (`core/core_files.py`) and its bw-gui adapter (user decision 2026-12-25)."""

from __future__ import annotations

from pathlib import Path

import pytest

from blattwerk.core import core_files as core_files_module
from blattwerk.core.core_files import (
    CoreFileDecodeError,
    CoreFileError,
    CoreFileMissingError,
    CoreFilesNotConfigured,
    core_files,
)
from blattwerk.storage.core_files_adapter import BwGuiCoreFiles
from blattwerk.storage.state_location import PROGRAM_ROOT


def test_unset_port_fails_loudly(monkeypatch):
    monkeypatch.setattr(core_files_module, "_files", None)
    with pytest.raises(CoreFilesNotConfigured, match="install_core_files"):
        core_files()


def test_tests_run_with_the_bw_gui_adapter():
    assert isinstance(core_files(), BwGuiCoreFiles)


def test_read_text_matches_path_read_text_byte_for_byte(tmp_path: Path):
    source = tmp_path / "blatt.abw"
    source.write_bytes("\ufeffZeile 1\r\nZeile 2\rÄ\n".encode("utf-8"))

    assert BwGuiCoreFiles().read_text(source) == source.read_text(encoding="utf-8")


def test_errors_arrive_as_core_errors(tmp_path: Path):
    files = BwGuiCoreFiles()
    broken = tmp_path / "kaputt.abw"
    broken.write_bytes(b"\xff\xfe\xfa")

    with pytest.raises(CoreFileMissingError) as missing:
        files.read_text(tmp_path / "fehlt.abw")
    with pytest.raises(CoreFileDecodeError):
        files.read_text(broken)

    assert missing.value.path == tmp_path / "fehlt.abw"
    assert not isinstance(missing.value, OSError), "Port-Fehler erben bewusst nicht von OSError"
    assert isinstance(missing.value.__cause__, Exception)


def test_queries_and_times(tmp_path: Path):
    files = BwGuiCoreFiles()
    (tmp_path / "b.json").write_text("{}", encoding="utf-8")
    (tmp_path / "a.json").write_text("{}", encoding="utf-8")
    (tmp_path / "c.txt").write_text("", encoding="utf-8")

    assert [path.name for path in files.find_files(tmp_path, "*.json")] == ["a.json", "b.json"]
    assert files.find_files(tmp_path / "fehlt", "*.json") == []
    assert files.modified_ns(tmp_path / "fehlt.json") is None
    assert files.modified_ns(tmp_path / "a.json") == (tmp_path / "a.json").stat().st_mtime_ns
    assert files.is_dir(tmp_path) and files.is_file(tmp_path / "c.txt") and not files.exists(tmp_path / "x")


def test_assets_live_in_the_program_folder():
    files = BwGuiCoreFiles()

    assert files.program_root() == PROGRAM_ROOT
    assert files.asset_path("assets/worksheet.css") == PROGRAM_ROOT.resolve() / "assets" / "worksheet.css"
    with pytest.raises(CoreFileMissingError):
        files.asset_path("assets/gibt-es-nicht.css")
    with pytest.raises(ValueError):
        files.asset_path("../ausserhalb.txt")


def test_core_file_error_is_the_family_root():
    for error_type in (CoreFileMissingError, CoreFileDecodeError):
        assert issubclass(error_type, CoreFileError)

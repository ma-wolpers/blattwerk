"""„PDFs nach dem Export automatisch öffnen“: nur der Einzelexport der GUI öffnet (bw-gui-Plan B6b)."""

from __future__ import annotations

from pathlib import Path

from bw_gui.files import ExternalOpenError, apply_export_settings

from blattwerk.core.core_files import CoreFileLockedError
from blattwerk.ui.blatt_ui_export_support import BlattwerkAppExportSupportMixin


class _Status:
    def __init__(self) -> None:
        self.value = ""

    def set(self, value: str) -> None:
        self.value = value


class _Host(BlattwerkAppExportSupportMixin):
    def __init__(self) -> None:
        self.status_var = _Status()


def test_written_pdfs_open_others_do_not(tmp_path, recorded_opener):
    files = [tmp_path / "blatt.pdf", tmp_path / "blatt_loesung.pdf", tmp_path / "blatt.html", tmp_path / "seiten.zip"]
    for path in files:
        path.write_bytes(b"x")

    _Host()._open_exported_pdfs(files)

    assert recorded_opener.calls == [("open_document", files[0]), ("open_document", files[1])]


def test_setting_off_opens_nothing(tmp_path, recorded_opener):
    apply_export_settings({"export_open_after": False})
    pdf = tmp_path / "blatt.pdf"
    pdf.write_bytes(b"x")

    _Host()._open_exported_pdfs([pdf])

    assert recorded_opener.calls == []


def test_failing_opener_is_only_a_status_hint(tmp_path, recorded_opener, monkeypatch):
    def broken(path: Path) -> None:
        raise ExternalOpenError("Kein Programm für PDF.", path=path)

    monkeypatch.setattr(recorded_opener, "open_document", broken)
    pdf = tmp_path / "blatt.pdf"
    pdf.write_bytes(b"x")
    host = _Host()

    host._open_exported_pdfs([pdf])

    assert "ließ sich nicht öffnen" in host.status_var.value


def test_locked_target_message_names_the_way_out():
    from bw_gui.files import FileLockedError

    try:
        raise CoreFileLockedError("gesperrt", path="blatt.pdf") from FileLockedError(
            "Die Datei „blatt.pdf“ ist noch in einem anderen Programm geöffnet.", path="blatt.pdf"
        )
    except CoreFileLockedError as error:
        text = BlattwerkAppExportSupportMixin._export_error_text(error)

    assert "blatt.pdf" in text and "Gesperrte Zieldatei" in text
    assert BlattwerkAppExportSupportMixin._export_error_text(ValueError("Endung")) == "Endung"


def test_a_zip_of_pdfs_is_shown_in_the_file_manager(tmp_path, recorded_opener):
    """Help cards of all open tabs: bw-gui's rule for a ZIP of PDFs is „reveal“, not „open“."""
    bundle = tmp_path / "lernhilfen.zip"
    bundle.write_bytes(b"x")

    _Host()._open_exported_pdfs([bundle], zipped=True)

    assert recorded_opener.calls == [("reveal", bundle)]

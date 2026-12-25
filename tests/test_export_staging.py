"""Staging von Exporten: privat bauen, erst am Ende aufs Ziel veroeffentlichen.

Regression: Chromium druckte direkt aufs Ziel; war die Ziel-PDF im Viewer offen, blieb
still die *alte* Datei liegen und Praesentationen meldeten trotzdem Erfolg.

Seit bw-gui-Plan B6 veroeffentlicht der Port `core_files().publish_export` ueber
bw-guis ``ExportService``; Retry, versteckte Hilfsdatei und Ausweichnamen testet bw-gui
(``tests/test_files_export.py``). Hier bleiben die Blattwerk-Faelle.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from bw_gui.files import ExportService, apply_export_settings

import blattwerk.core.blatt_kern_io_build as io_build
import blattwerk.core.export_staging as staging
from blattwerk.core import core_files as core_files_module
from blattwerk.core.core_files import CoreFileLockedError
from blattwerk.core.export_staging import html_export_bytes, staged_export, write_document_output
from blattwerk.storage.core_files_adapter import BwGuiCoreFiles

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Windows-Sperrsemantik")
PRESENTATION = "---\nTitel: Folien\n---\n\n## Folie 1\n\n:::info\nHallo\n:::\n"


def _fake_pdf(html, path):
    """Drucker-Ersatz: schreibt das HTML als Bytes (kein Chromium noetig)."""
    Path(path).write_bytes(html.encode("utf-8"))
    return Path(path)


def _only(folder: Path, *names: str) -> bool:
    """True, wenn im Ordner genau diese Dateien liegen (keine Hilfsdateien uebrig).

    ``blattwerk_state`` ist der Datenordner, den ``tests/conftest.py`` je Test in ``tmp_path`` anlegt.
    """
    return sorted(path.name for path in folder.iterdir() if path.name != "blattwerk_state") == sorted(names)


@pytest.fixture
def locked(monkeypatch):
    """Port mit einer Sperr-Probe, die genau die eingetragenen Pfade als geoeffnet meldet."""
    paths: set[Path] = set()
    files = BwGuiCoreFiles(export_service=lambda: ExportService(is_locked=lambda path: Path(path).resolve() in paths))
    monkeypatch.setattr(core_files_module, "_files", files)
    return paths


def test_publish_writes_target_and_leaves_nothing_behind(tmp_path):
    """Normalfall: Ziel enthaelt das neue Ergebnis, keine Reste."""
    target = tmp_path / "blatt.pdf"
    written = write_document_output("neu", target, render_pdf=_fake_pdf)
    assert written == target
    assert target.read_text(encoding="utf-8") == "neu"
    assert _only(tmp_path, "blatt.pdf")


def test_failed_render_publishes_nothing(tmp_path):
    """Fehler im Block: altes Ziel bleibt, keine Reste."""
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    with pytest.raises(ValueError):
        with staged_export(target) as staged:
            staged.work_path.write_text("halb", encoding="utf-8")
            raise ValueError("Build kaputt")
    assert target.read_text(encoding="utf-8") == "alt"
    assert _only(tmp_path, "blatt.pdf")


def test_lock_during_build_raises_and_keeps_old_file(tmp_path, locked):
    """Ziel wird waehrend des Builds gesperrt, Einstellung „Fehler melden“: klarer Fehler."""
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    with pytest.raises(CoreFileLockedError):
        with staged_export(target) as staged:
            _fake_pdf("neu", staged.work_path)
            locked.add(target.resolve())
    assert target.read_text(encoding="utf-8") == "alt"
    assert _only(tmp_path, "blatt.pdf")


def test_lock_during_build_uses_alternate_name(tmp_path, locked):
    """„Als ‚Name (neu)‘ speichern“ gilt auch beim Veroeffentlichen."""
    apply_export_settings({"export_locked_target_policy": "alternate_name"})
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    locked.add(target.resolve())

    written = write_document_output("neu", target, render_pdf=_fake_pdf)

    assert written.name == "blatt (neu).pdf"
    assert written.read_text(encoding="utf-8") == "neu"
    assert target.read_text(encoding="utf-8") == "alt"


@windows_only
def test_real_open_handle_blocks_the_export(tmp_path):
    """Echte Sperre (offene Datei): `CoreFileLockedError`, alte Datei bleibt."""
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    with open(target, "rb"):
        with pytest.raises(CoreFileLockedError):
            write_document_output("neu", target, render_pdf=_fake_pdf)
    assert target.read_text(encoding="utf-8") == "alt"
    assert _only(tmp_path, "blatt.pdf")


@windows_only
def test_presentation_with_locked_target_no_longer_reports_success(tmp_path, monkeypatch):
    """Frueher: Chromium scheiterte still, Erfolg mit alter PDF. Jetzt: klarer Fehler."""
    source = tmp_path / "folien.pbw"
    source.write_text(PRESENTATION, encoding="utf-8")
    target = tmp_path / "folien.pdf"
    target.write_text("alt", encoding="utf-8")
    monkeypatch.setattr(io_build, "write_pdf_from_html", _fake_pdf)
    monkeypatch.setattr(io_build, "_append_presentation_overflow_warning", lambda **kwargs: None)

    with open(target, "rb"):
        with pytest.raises(CoreFileLockedError):
            io_build.build_worksheet(source, target, page_format="presentation_16_9", document_type="presentation")
    assert target.read_text(encoding="utf-8") == "alt"


def test_publish_without_a_work_file_raises_runtime_error(tmp_path):
    with pytest.raises(RuntimeError, match="nicht erstellt"):
        staging.publish_export_file(tmp_path / "fehlt.pdf", tmp_path / "blatt.pdf")
    assert not (tmp_path / "blatt.pdf").exists()


def test_publish_creates_missing_target_folders(tmp_path):
    work = tmp_path / "work.pdf"
    work.write_bytes(b"pdf")
    written = staging.publish_export_file(work, tmp_path / "neu" / "ordner" / "blatt.pdf")
    assert written.read_bytes() == b"pdf"


def test_html_target_is_published_without_printing(tmp_path):
    """`.html` braucht keinen Drucker und behaelt die Bytes von frueher (`Path.write_text`)."""
    target = tmp_path / "unter" / "blatt.html"

    written = write_document_output("<p>ä</p>\n", target, render_pdf=lambda *a: pytest.fail("kein Druck"))

    assert written == target
    assert target.read_bytes() == ("<p>ä</p>" + os.linesep).encode("utf-8")
    assert html_export_bytes("<p>ä</p>\n") == target.read_bytes()


def test_nothing_is_opened_by_the_core(tmp_path, recorded_opener):
    """Der Kern veroeffentlicht ohne Nachaktion; nur der Einzelexport der GUI oeffnet."""
    write_document_output("neu", tmp_path / "blatt.pdf", render_pdf=_fake_pdf)
    assert recorded_opener.calls == []

"""Staging von Exporten: privat bauen, erst am Ende aufs Ziel veroeffentlichen.

Regression: Chromium druckte direkt aufs Ziel; war die Ziel-PDF im Viewer offen, blieb
still die *alte* Datei liegen und Praesentationen meldeten trotzdem Erfolg.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

import blattwerk.core.blatt_kern_io_build as io_build
import blattwerk.core.export_staging as staging
from blattwerk.core.export_path_guardrails import (
    LOCK_POLICY_ALTERNATE,
    ExportTargetPolicy,
    LockedExportTargetError,
)
from blattwerk.core.export_staging import staged_export, write_document_output

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Windows-Sperrsemantik")
PRESENTATION = "---\nTitel: Folien\n---\n\n## Folie 1\n\n:::info\nHallo\n:::\n"


@pytest.fixture(autouse=True)
def _no_publish_delay(monkeypatch):
    """Retry ohne Wartezeit, damit gesperrte Faelle schnell bleiben."""
    monkeypatch.setattr(staging, "PUBLISH_RETRY_DELAY_SECONDS", 0)


def _fake_pdf(html, path):
    """Drucker-Ersatz: schreibt das HTML als Bytes (kein Chromium noetig)."""
    Path(path).write_bytes(html.encode("utf-8"))
    return Path(path)


def _leftovers(folder: Path):
    """Versteckte Publish-Reste im Zielordner."""
    return list(folder.glob(".~blattwerk-*"))


def test_publish_writes_target_and_leaves_nothing_behind(tmp_path):
    """Normalfall: Ziel enthaelt das neue Ergebnis, keine Reste."""
    target = tmp_path / "blatt.pdf"
    written = write_document_output("neu", target, render_pdf=_fake_pdf)
    assert written == target
    assert target.read_text(encoding="utf-8") == "neu"
    assert _leftovers(tmp_path) == []


def test_failed_render_publishes_nothing(tmp_path):
    """Fehler im Block: altes Ziel bleibt, keine Reste."""
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    with pytest.raises(ValueError):
        with staged_export(target) as staged:
            staged.work_path.write_text("halb", encoding="utf-8")
            raise ValueError("Build kaputt")
    assert target.read_text(encoding="utf-8") == "alt"
    assert _leftovers(tmp_path) == []


@windows_only
def test_lock_during_build_raises_and_keeps_old_file(tmp_path):
    """Ohne Probe (z. B. CLI) erkennt der Publish die Sperre exakt."""
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    with open(target, "rb"):
        with pytest.raises(LockedExportTargetError):
            write_document_output("neu", target, render_pdf=_fake_pdf)
    assert target.read_text(encoding="utf-8") == "alt"
    assert _leftovers(tmp_path) == []


@windows_only
def test_lock_during_build_uses_alternate_name(tmp_path):
    """Policy "alternate_name" gilt auch beim Publish."""
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    with open(target, "rb"):
        written = write_document_output(
            "neu", target, ExportTargetPolicy(LOCK_POLICY_ALTERNATE), render_pdf=_fake_pdf
        )
    assert written.name == "blatt (neu).pdf"
    assert written.read_text(encoding="utf-8") == "neu"
    assert target.read_text(encoding="utf-8") == "alt"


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
        with pytest.raises(LockedExportTargetError):
            io_build.build_worksheet(source, target, page_format="presentation_16_9", document_type="presentation")
    assert target.read_text(encoding="utf-8") == "alt"


# --- Charakterisierung vor dem Umzug nach bw_gui.files (bw-gui-Plan 4.0, Commit 0b) ---
#
# Die folgenden Tests halten das Veroeffentlichen fest, auf dem `files.export` aufbaut:
# Retry nur bei Sperrfehlern (PermissionError bzw. WinError 5/32/33), genau
# PUBLISH_ATTEMPTS Versuche, andere OSError sofort, kein versteckter Rest. Die Sperre
# wird per Ersatz fuer `os.replace` simuliert, damit sie auf jedem System greift.


class _ReplaceScript:
    """Ersatz fuer `os.replace`: wirft fuer die ersten `failures` Aufrufe aufs Ziel."""

    def __init__(self, real_replace, *, failures: int, error: OSError, blocked: set[str]):
        self.real_replace = real_replace
        self.failures = failures
        self.error = error
        self.blocked = blocked
        self.calls: list[str] = []

    def __call__(self, src, dst):
        name = Path(dst).name
        self.calls.append(name)
        if name in self.blocked and self.failures > 0:
            self.failures -= 1
            raise self.error
        return self.real_replace(src, dst)


def _script_replace(monkeypatch, *, failures, error, blocked=("blatt.pdf",)):
    script = _ReplaceScript(staging.os.replace, failures=failures, error=error, blocked=set(blocked))
    monkeypatch.setattr(staging.os, "replace", script)
    return script


def test_transient_lock_is_retried_until_the_replace_succeeds(tmp_path, monkeypatch):
    """Zwei Sperrfehler, dann Erfolg: drei Versuche, Ziel neu, kein Rest."""
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    script = _script_replace(monkeypatch, failures=2, error=PermissionError(13, "gesperrt"))

    written = write_document_output("neu", target, render_pdf=_fake_pdf)

    assert written == target
    assert target.read_text(encoding="utf-8") == "neu"
    assert script.calls == ["blatt.pdf"] * 3
    assert _leftovers(tmp_path) == []


def test_lasting_lock_gives_up_after_all_attempts_and_keeps_the_old_file(tmp_path, monkeypatch):
    """Sperre haelt an: genau PUBLISH_ATTEMPTS Versuche, dann LockedExportTargetError."""
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    script = _script_replace(monkeypatch, failures=99, error=PermissionError(13, "gesperrt"))

    with pytest.raises(LockedExportTargetError):
        write_document_output("neu", target, render_pdf=_fake_pdf)

    assert script.calls == ["blatt.pdf"] * staging.PUBLISH_ATTEMPTS
    assert target.read_text(encoding="utf-8") == "alt"
    assert _leftovers(tmp_path) == []


@pytest.mark.parametrize("winerror", sorted(staging._LOCK_WINERRORS))
def test_lock_winerrors_count_as_lock_without_being_permission_errors(winerror):
    """WinError 5/32/33 gelten auch als Sperre, wenn das OSError keine PermissionError ist."""
    error = OSError("gesperrt")
    error.winerror = winerror
    assert staging._is_lock_error(error)


def test_other_os_errors_propagate_on_the_first_attempt(tmp_path, monkeypatch):
    """Kein Sperrfehler (z. B. Platte voll): sofort weiterreichen, kein Retry, kein Rest."""
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    script = _script_replace(monkeypatch, failures=1, error=OSError(28, "Kein Platz"))

    with pytest.raises(OSError, match="Kein Platz") as caught:
        write_document_output("neu", target, render_pdf=_fake_pdf)

    assert not isinstance(caught.value, (PermissionError, LockedExportTargetError))
    assert script.calls == ["blatt.pdf"]
    assert target.read_text(encoding="utf-8") == "alt"
    assert _leftovers(tmp_path) == []


def test_alternate_policy_publishes_to_the_first_free_name_after_a_lasting_lock(tmp_path, monkeypatch):
    """Policy "alternate_name" beim Publish: Ziel bleibt gesperrt, "(neu)" wird geschrieben."""
    target = tmp_path / "blatt.pdf"
    target.write_text("alt", encoding="utf-8")
    script = _script_replace(monkeypatch, failures=99, error=PermissionError(13, "gesperrt"))

    written = write_document_output("neu", target, ExportTargetPolicy(LOCK_POLICY_ALTERNATE), render_pdf=_fake_pdf)

    assert written == tmp_path / "blatt (neu).pdf"
    assert written.read_text(encoding="utf-8") == "neu"
    assert script.calls == ["blatt.pdf"] * staging.PUBLISH_ATTEMPTS + ["blatt (neu).pdf"]
    assert _leftovers(tmp_path) == []


def test_hidden_sibling_lives_next_to_the_target_and_carries_the_pid(tmp_path, monkeypatch):
    """Die Zwischendatei liegt im Zielordner (gleiches Dateisystem) und heisst `.~blattwerk-{pid}-{name}`."""
    seen: list[Path] = []
    real_replace = staging.os.replace

    def spy(src, dst):
        seen.append(Path(src))
        return real_replace(src, dst)

    monkeypatch.setattr(staging.os, "replace", spy)
    write_document_output("neu", tmp_path / "blatt.pdf", render_pdf=_fake_pdf)

    assert seen == [tmp_path / f".~blattwerk-{staging.os.getpid()}-blatt.pdf"]


def test_publish_without_a_work_file_raises_runtime_error(tmp_path):
    with pytest.raises(RuntimeError, match="nicht erstellt"):
        staging.publish_export_file(tmp_path / "fehlt.pdf", tmp_path / "blatt.pdf")
    assert not (tmp_path / "blatt.pdf").exists()
    assert _leftovers(tmp_path) == []


def test_publish_creates_missing_target_folders(tmp_path):
    work = tmp_path / "work.pdf"
    work.write_bytes(b"pdf")
    written = staging.publish_export_file(work, tmp_path / "neu" / "ordner" / "blatt.pdf")
    assert written.read_bytes() == b"pdf"


def test_html_target_is_written_directly_without_staging(tmp_path, monkeypatch):
    """`.html` geht am Staging vorbei: kein Drucker, kein Replace, direkt geschrieben."""
    monkeypatch.setattr(staging.os, "replace", lambda *a: pytest.fail("HTML darf nicht gestaged werden"))
    target = tmp_path / "unter" / "blatt.html"

    written = write_document_output("<p>ä</p>", target, render_pdf=lambda *a: pytest.fail("kein Druck"))

    assert written == target
    assert target.read_bytes() == "<p>ä</p>".encode("utf-8")

"""Gesperrte Export-Zieldatei: sofort abbrechen oder auf ``(neu)`` ausweichen, *vor* dem Rendern.

Die Sperr-Probe und die Ausweichnamen sind bw-guis (``ExportService.prepare_target``);
hier wird abgesichert, dass `validate_export_output_path` sie nach Blattwerks eigener
Pruefung anwendet und dass `build_worksheet` vor dem Rendern scheitert.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from bw_gui.files import ExportService, apply_export_settings

import blattwerk.core.blatt_kern_io_build as build_module
from blattwerk.core import core_files as core_files_module
from blattwerk.core.core_files import CoreFileLockedError
from blattwerk.core.export_path_guardrails import validate_export_output_path
from blattwerk.storage.core_files_adapter import BwGuiCoreFiles

WORKSHEET = "---\nTitel: Test\n---\n\n:::info\nHallo\n:::\n"


@pytest.fixture
def locked(monkeypatch):
    """Port mit einer Sperr-Probe, die genau die eingetragenen Pfade als geoeffnet meldet."""
    paths: set[Path] = set()
    files = BwGuiCoreFiles(export_service=lambda: ExportService(is_locked=lambda path: Path(path).resolve() in paths))
    monkeypatch.setattr(core_files_module, "_files", files)
    return paths


def test_unlocked_target_stays_as_is(tmp_path, locked):
    target = tmp_path / "blatt.pdf"
    assert validate_export_output_path(target, allowed_suffixes={".pdf"}) == target.resolve()


def test_locked_target_fails_under_the_default_setting(tmp_path, locked):
    target = tmp_path / "blatt.pdf"
    locked.add(target.resolve())
    with pytest.raises(CoreFileLockedError, match="blatt.pdf"):
        validate_export_output_path(target, allowed_suffixes={".pdf"})


def test_locked_target_moves_to_the_first_free_alternate_name(tmp_path, locked):
    apply_export_settings({"export_locked_target_policy": "alternate_name"})
    target = tmp_path / "blatt.pdf"
    locked.update({target.resolve(), (tmp_path / "blatt (neu).pdf").resolve()})

    resolved = validate_export_output_path(target, allowed_suffixes={".pdf"})

    assert resolved.name == "blatt (neu 2).pdf"
    assert validate_export_output_path(resolved, allowed_suffixes={".pdf"}) == resolved


def test_blattwerk_checks_come_first(tmp_path, locked):
    """Ungueltige Endung bleibt ein `ValueError`, auch wenn das Ziel gesperrt ist."""
    target = tmp_path / "blatt.txt"
    locked.add(target.resolve())
    with pytest.raises(ValueError, match="Endung"):
        validate_export_output_path(target, allowed_suffixes={".pdf"})


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-Sperrsemantik")
def test_build_fails_before_rendering_when_target_is_locked(tmp_path, monkeypatch):
    """„Fehler melden“: kein Rendern, alte Datei bleibt unveraendert."""
    source = tmp_path / "blatt.abw"
    source.write_text(WORKSHEET, encoding="utf-8")
    target = tmp_path / "blatt.html"
    target.write_text("alt", encoding="utf-8")
    render_calls = []
    monkeypatch.setattr(build_module, "render_html", lambda *a, **k: render_calls.append(1) or "")

    with open(target, "rb"):
        with pytest.raises(CoreFileLockedError):
            build_module.build_worksheet(source, target)

    assert render_calls == []
    assert target.read_text(encoding="utf-8") == "alt"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-Sperrsemantik")
def test_build_writes_alternate_name_when_target_is_locked(tmp_path):
    """„Als ‚Name (neu)‘ speichern“: Ergebnis landet in ``blatt (neu).html``."""
    apply_export_settings({"export_locked_target_policy": "alternate_name"})
    source = tmp_path / "blatt.abw"
    source.write_text(WORKSHEET, encoding="utf-8")
    target = tmp_path / "blatt.html"
    target.write_text("alt", encoding="utf-8")

    with open(target, "rb"):
        written = build_module.build_worksheet(source, target)

    assert Path(written).name == "blatt (neu).html"
    assert target.read_text(encoding="utf-8") == "alt"
    assert "Hallo" in Path(written).read_text(encoding="utf-8")

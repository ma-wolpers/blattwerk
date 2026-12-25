"""Tests: die Handout-Stufe läuft vom UI-Export bis in `build_worksheet` durch.

Ergänzt `test_presentation_handout.py` (Modul selbst) und
`test_presentation_export_dialog_ignore_framebreaks.py` (Dialog-Ergebnis):
hier nur die Verdrahtung `_export_pdf` → `WorksheetBuildRequest` →
`build_worksheet`, inklusive der im Core erzwungenen Render-Optionen.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from blattwerk.core import blatt_kern_io_build
from blattwerk.core.build_requests import WorksheetBuildRequest, WorksheetDesignOptions, build_worksheet_from_request
from blattwerk.ui.blatt_ui_export import BlattwerkAppExportMixin


class _StopAfterCall(Exception):
    pass


def _make_exporter():
    exporter = object.__new__(BlattwerkAppExportMixin)
    exporter._detect_document_type = lambda _path: "presentation"
    exporter._worksheet_design_options = lambda: WorksheetDesignOptions("indigo", "segoe", "normal")
    exporter._current_presentation_footer_export_options = lambda: ("dot", False)
    exporter._metadata_defaults_from_preferences = lambda: {}
    exporter._copyright_text_from_preferences = lambda: ""
    exporter._computation_cache_for = lambda _path: None
    exporter._export_target_policy = lambda: None
    return exporter


@pytest.mark.parametrize("per_page", [1, 2, 6])
def test_export_pdf_puts_handout_into_build_request(monkeypatch, tmp_path, per_page):
    captured = {}

    def _fake_export_document_pdf(**kwargs):
        captured.update(kwargs)
        raise _StopAfterCall()

    monkeypatch.setattr("blattwerk.ui.blatt_ui_export_documents.export_document_pdf", _fake_export_document_pdf)

    with pytest.raises(_StopAfterCall):
        _make_exporter()._export_pdf(
            tmp_path / "praesentation.pbw", tmp_path / "out.pdf", "presentation_16_9", "worksheet", "standard",
            presentation_handout=per_page,
        )

    assert captured["worksheet_request"].presentation_handout == per_page


def test_build_request_forwards_handout_to_build_worksheet(monkeypatch):
    captured = {}
    monkeypatch.setattr("blattwerk.core.build_requests.build_worksheet", lambda *args, **kwargs: captured.update(kwargs))

    build_worksheet_from_request(
        WorksheetBuildRequest(input_path=Path("a.pbw"), output_path=Path("a.pdf"), presentation_handout=4)
    )

    assert captured["presentation_handout"] == 4


@pytest.mark.parametrize("ignore_framebreaks", [False, True])
def test_build_worksheet_drops_black_screens_but_keeps_framebreak_choice(monkeypatch, tmp_path, ignore_framebreaks):
    source = tmp_path / "praesentation.pbw"
    source.write_text("# Folie\n", encoding="utf-8")
    captured = {}
    monkeypatch.setattr(
        blatt_kern_io_build,
        "inspect_markdown_text",
        lambda *_args, **_kwargs: SimpleNamespace(meta={}, blocks=[], diagnostics=[]),
    )

    def _fake_render_html(*_args, **kwargs):
        captured.update(kwargs)
        raise _StopAfterCall()

    monkeypatch.setattr(blatt_kern_io_build, "render_html", _fake_render_html)

    with pytest.raises(_StopAfterCall):
        blatt_kern_io_build.build_worksheet(
            source, tmp_path / "out.pdf", document_type="presentation",
            black_screen_mode="both", presentation_ignore_framebreaks=ignore_framebreaks, presentation_handout=2,
        )

    assert captured["black_screen_mode"] == "none"
    assert captured["presentation_ignore_framebreaks"] is ignore_framebreaks


def test_build_worksheet_rejects_handout_for_worksheets_before_rendering(tmp_path):
    source = tmp_path / "blatt.abw"
    source.write_text("# Blatt\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Handout"):
        blatt_kern_io_build.build_worksheet(
            source, tmp_path / "out.pdf", document_type="worksheet", presentation_handout=2
        )

"""Document-type aware export build helpers."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import tempfile
from typing import Mapping
import zipfile

from PIL import Image

from .kurzentwurf_runtime.build import export_pdf_from_source, render_html_from_source

from .blatt_validator import BuildDiagnostic
from .block_computation_cache import BlockComputationCache
from .help_cards_appendix import HELP_APPENDIX_NONE
from .build_requests import WorksheetBuildRequest, build_worksheet_from_request
from .document_preview_build import build_preview_images_for_document
from .kurzentwurf_settings import resolve_kurzentwurf_runtime_options
from .document_type_registry import (
    PIPELINE_KURZENTWURF,
    PIPELINE_MARKDOWN,
    PIPELINE_MATERIAL,
    PREVIEW_VARIANT_WORKSHEET,
    spec_for_type,
)
from .plain_markdown_render import build_plain_markdown
from .material.render import build_material
from .export_path_guardrails import ExportTargetPolicy, validate_export_output_path
from .export_staging import staged_export


def export_document_pdf(
    *,
    input_path: Path,
    output_path: Path,
    document_type: str,
    include_solutions: bool,
    worksheet_request: WorksheetBuildRequest,
    kurzentwurf_options: Mapping[str, object] | None = None,
    view: str = PREVIEW_VARIANT_WORKSHEET,
    material_options: Mapping[str, object] | None = None,
) -> Path:
    """Export one document variant as PDF (Pipeline nach Dokumenttyp).

    `worksheet_request.target_policy` gilt fuer jede Pipeline (gesperrte Zieldatei).
    `view` (`document_type_registry.preview_variants`) waehlt bei Material
    Druckboegen oder Uebersicht; die Worksheet-Pipeline unterscheidet Aufgabe
    und Loesung weiter ueber `include_solutions`.
    """

    pipeline = spec_for_type(document_type).pipeline
    policy = worksheet_request.target_policy
    if pipeline == PIPELINE_MARKDOWN:
        return build_plain_markdown(input_path, output_path.with_suffix(".pdf"), target_policy=policy)
    if pipeline == PIPELINE_MATERIAL:
        return build_material(
            input_path, output_path.with_suffix(".pdf"), view=view, target_policy=policy, material_options=material_options
        )
    if pipeline == PIPELINE_KURZENTWURF:
        _ensure_supported_kurzentwurf_mode(include_solutions)
        return _export_kurzentwurf_pdf(
            input_path=input_path,
            output_path=output_path,
            diagnostics_out=worksheet_request.diagnostics_out,
            kurzentwurf_options=kurzentwurf_options,
            target_policy=policy,
        )

    return Path(build_worksheet_from_request(replace(worksheet_request, document_type=document_type)))


def export_document_html(
    *,
    input_path: Path,
    output_path: Path,
    document_type: str,
    include_solutions: bool,
    worksheet_request: WorksheetBuildRequest,
    kurzentwurf_options: Mapping[str, object] | None = None,
    view: str = PREVIEW_VARIANT_WORKSHEET,
    material_options: Mapping[str, object] | None = None,
) -> Path:
    """Export one document variant as HTML (Pipeline nach Dokumenttyp); `view` wie bei `export_document_pdf`."""

    pipeline = spec_for_type(document_type).pipeline
    policy = worksheet_request.target_policy
    if pipeline == PIPELINE_MARKDOWN:
        return build_plain_markdown(input_path, output_path.with_suffix(".html"), target_policy=policy)
    if pipeline == PIPELINE_MATERIAL:
        return build_material(
            input_path, output_path.with_suffix(".html"), view=view, target_policy=policy, material_options=material_options
        )
    if pipeline == PIPELINE_KURZENTWURF:
        _ensure_supported_kurzentwurf_mode(include_solutions)
        return _export_kurzentwurf_html(
            input_path=input_path,
            output_path=output_path,
            diagnostics_out=worksheet_request.diagnostics_out,
            kurzentwurf_options=kurzentwurf_options,
            target_policy=policy,
        )

    return Path(build_worksheet_from_request(replace(worksheet_request, document_type=document_type)))


def export_document_png(
    *,
    input_path: Path,
    output_path: Path,
    document_type: str,
    include_solutions: bool,
    page_format: str,
    contrast_profile: str,
    worksheet_design,
    metadata_defaults: dict[str, str] | None = None,
    copyright_override: str | None = None,
    black_screen_mode: str = "none",
    presentation_section_separator: str = "dot",
    presentation_hide_future_sections: bool = False,
    presentation_ignore_framebreaks: bool = False,
    diagnostics_out: list[BuildDiagnostic] | None = None,
    kurzentwurf_options: Mapping[str, object] | None = None,
    computation_cache: BlockComputationCache | None = None,
    target_policy: ExportTargetPolicy | None = None,
    help_appendix: str = HELP_APPENDIX_NONE,
    view: str = PREVIEW_VARIANT_WORKSHEET,
    material_options: Mapping[str, object] | None = None,
) -> list[Path]:
    """Export one document variant as one or more PNG files.

    Das Ziel wird vor dem Rendern der Seitenbilder geprueft (`target_policy`).
    `help_appendix` haengt die Lernhilfen als weitere Seitenbilder an
    (gleicher Build wie Vorschau und PDF, siehe `help_cards_appendix`).
    `view` ist die Ansicht wie in der Vorschau (`preview_variant`).
    """

    target_path = validate_export_output_path(
        output_path.with_suffix(".png"), allowed_suffixes={".png"}, target_policy=target_policy
    )
    if spec_for_type(document_type).pipeline == PIPELINE_KURZENTWURF:
        _ensure_supported_kurzentwurf_mode(include_solutions)

    pages, diagnostics = build_preview_images_for_document(
        input_path,
        document_type=document_type,
        include_solutions=include_solutions,
        page_format=page_format,
        contrast_profile=contrast_profile,
        worksheet_design=worksheet_design,
        metadata_defaults=metadata_defaults,
        copyright_override=copyright_override,
        black_screen_mode=black_screen_mode,
        presentation_section_separator=presentation_section_separator,
        presentation_hide_future_sections=presentation_hide_future_sections,
        presentation_ignore_framebreaks=presentation_ignore_framebreaks,
        kurzentwurf_options=kurzentwurf_options,
        computation_cache=computation_cache,
        help_appendix=help_appendix,
        preview_variant=view,
        material_options=material_options,
    )
    _extend_diagnostics(diagnostics_out, diagnostics)
    return _save_png_pages(target_path=target_path, pages=pages)


def export_document_png_zip(
    *,
    input_path: Path,
    output_path: Path,
    document_type: str,
    include_solutions: bool,
    page_format: str,
    contrast_profile: str,
    worksheet_design,
    metadata_defaults: dict[str, str] | None = None,
    copyright_override: str | None = None,
    black_screen_mode: str = "none",
    presentation_section_separator: str = "dot",
    presentation_hide_future_sections: bool = False,
    presentation_ignore_framebreaks: bool = False,
    diagnostics_out: list[BuildDiagnostic] | None = None,
    kurzentwurf_options: Mapping[str, object] | None = None,
    computation_cache: BlockComputationCache | None = None,
    target_policy: ExportTargetPolicy | None = None,
    help_appendix: str = HELP_APPENDIX_NONE,
    view: str = PREVIEW_VARIANT_WORKSHEET,
    material_options: Mapping[str, object] | None = None,
) -> Path:
    """Export one document variant as a ZIP archive with page PNGs.

    Das Ziel wird vor dem Rendern der Seitenbilder geprueft (`target_policy`).
    `help_appendix` haengt die Lernhilfen als weitere Seitenbilder an
    (gleicher Build wie Vorschau und PDF, siehe `help_cards_appendix`).
    `view` ist die Ansicht wie in der Vorschau (`preview_variant`).
    """

    target_path = validate_export_output_path(
        output_path.with_suffix(".zip"), allowed_suffixes={".zip"}, target_policy=target_policy
    )
    if spec_for_type(document_type).pipeline == PIPELINE_KURZENTWURF:
        _ensure_supported_kurzentwurf_mode(include_solutions)

    pages, diagnostics = build_preview_images_for_document(
        input_path,
        document_type=document_type,
        include_solutions=include_solutions,
        page_format=page_format,
        contrast_profile=contrast_profile,
        worksheet_design=worksheet_design,
        metadata_defaults=metadata_defaults,
        copyright_override=copyright_override,
        black_screen_mode=black_screen_mode,
        presentation_section_separator=presentation_section_separator,
        presentation_hide_future_sections=presentation_hide_future_sections,
        presentation_ignore_framebreaks=presentation_ignore_framebreaks,
        kurzentwurf_options=kurzentwurf_options,
        computation_cache=computation_cache,
        help_appendix=help_appendix,
        preview_variant=view,
        material_options=material_options,
    )
    _extend_diagnostics(diagnostics_out, diagnostics)
    return _save_png_zip(target_path=target_path, pages=pages)


def _export_kurzentwurf_pdf(
    *,
    input_path: Path,
    output_path: Path,
    diagnostics_out: list[BuildDiagnostic] | None,
    kurzentwurf_options: Mapping[str, object] | None,
    target_policy: ExportTargetPolicy | None = None,
) -> Path:
    """Kurzentwurf als PDF; Ziel wird vor dem Rendern geprueft."""
    target_path = validate_export_output_path(
        output_path.with_suffix(".pdf"), allowed_suffixes={".pdf"}, target_policy=target_policy
    )
    source = input_path.read_text(encoding="utf-8")
    runtime_options = resolve_kurzentwurf_runtime_options(kurzentwurf_options)
    # Ein Fehler (ValueError) im Block verhindert den Publish; das Ziel bleibt unberuehrt.
    with staged_export(target_path, target_policy) as staged:
        success, inspection = export_pdf_from_source(source, staged.work_path, **runtime_options)
        diagnostics = [_to_build_diagnostic(diag) for diag in inspection.diagnostics]
        _extend_diagnostics(diagnostics_out, diagnostics)
        if not success:
            raise ValueError(_format_kurzentwurf_export_error(diagnostics, "PDF"))
    return staged.published_path


def _export_kurzentwurf_html(
    *,
    input_path: Path,
    output_path: Path,
    diagnostics_out: list[BuildDiagnostic] | None,
    kurzentwurf_options: Mapping[str, object] | None,
    target_policy: ExportTargetPolicy | None = None,
) -> Path:
    """Kurzentwurf als HTML; Ziel wird vor dem Rendern geprueft."""
    target_path = validate_export_output_path(
        output_path.with_suffix(".html"), allowed_suffixes={".html"}, target_policy=target_policy
    )
    target_path.parent.mkdir(parents=True, exist_ok=True)
    source = input_path.read_text(encoding="utf-8")
    runtime_options = resolve_kurzentwurf_runtime_options(kurzentwurf_options)
    html, inspection = render_html_from_source(source, **runtime_options)
    diagnostics = [_to_build_diagnostic(diag) for diag in inspection.diagnostics]
    _extend_diagnostics(diagnostics_out, diagnostics)
    if html is None:
        raise ValueError(_format_kurzentwurf_export_error(diagnostics, "HTML"))
    target_path.write_text(html, encoding="utf-8")
    return target_path


def _save_png_pages(*, target_path: Path, pages: list[Image.Image]) -> list[Path]:
    """Speichert die Seitenbilder unter dem bereits validierten ``target_path``."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if not pages:
        raise ValueError("Export erzeugte keine Seiten.")

    created_files: list[Path] = []
    page_count = len(pages)
    for index, image in enumerate(pages, start=1):
        page_path = target_path if page_count == 1 else target_path.with_name(f"{target_path.stem}_{index:02d}{target_path.suffix}")
        image.save(page_path)
        created_files.append(page_path)
    return created_files


def _save_png_zip(*, target_path: Path, pages: list[Image.Image]) -> Path:
    """Schreibt das ZIP der Seitenbilder unter dem bereits validierten ``target_path``."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if not pages:
        raise ValueError("Export erzeugte keine Seiten.")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir_path = Path(tmp_dir)
        with zipfile.ZipFile(target_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for index, image in enumerate(pages, start=1):
                png_name = f"page_{index:03d}.png"
                png_path = tmp_dir_path / png_name
                image.save(png_path)
                archive.write(png_path, arcname=png_name)
    return target_path


def _ensure_supported_kurzentwurf_mode(include_solutions: bool):
    if include_solutions:
        raise ValueError("Kurzentwurf unterstützt keinen Lösungs- oder Beides-Export.")


def _extend_diagnostics(target: list[BuildDiagnostic] | None, diagnostics: list[BuildDiagnostic]):
    if target is None or not diagnostics:
        return
    target.extend(diagnostics)


def _to_build_diagnostic(diagnostic) -> BuildDiagnostic:
    line_number = getattr(diagnostic, "line", None)
    return BuildDiagnostic(
        code=str(getattr(diagnostic, "code", "KZF000") or "KZF000"),
        message=str(getattr(diagnostic, "message", "Kurzentwurf-Fehler") or "Kurzentwurf-Fehler"),
        severity=str(getattr(diagnostic, "severity", "warning") or "warning"),
        line_number=int(line_number) if isinstance(line_number, int) else None,
    )


def _format_kurzentwurf_export_error(diagnostics: list[BuildDiagnostic], export_kind: str) -> str:
    if not diagnostics:
        return f"Kurzentwurf konnte nicht als {export_kind} exportiert werden."

    error_diagnostics = [diag for diag in diagnostics if str(diag.severity or "").lower() == "error"]
    relevant = error_diagnostics or diagnostics
    lines = []
    for diagnostic in relevant[:5]:
        location = f" Zeile {diagnostic.line_number}" if diagnostic.line_number is not None else ""
        lines.append(f"- {diagnostic.code}{location}: {diagnostic.message}")
    return f"Kurzentwurf konnte nicht als {export_kind} exportiert werden:\n\n" + "\n".join(lines)
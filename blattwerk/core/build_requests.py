"""Typed request objects for worksheet/help-card build flows."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .blatt_kern_io_build import build_help_cards, build_worksheet
from .block_computation_cache import BlockComputationCache
from .export_path_guardrails import ExportTargetPolicy
from .help_cards_appendix import HELP_APPENDIX_NONE
from .presentation_handout import HANDOUT_OFF


@dataclass(frozen=True)
class WorksheetDesignOptions:
    """Normalized design profile set passed from UI to build flows."""

    color_profile: str
    font_profile: str
    font_size_profile: str
    tint: bool = True
    """Flächen tönen (Kästen, Diagramme); `False` lässt sie weiß. Gilt für jedes Farbprofil."""

    def as_kwargs(self):
        return {
            "color_profile": self.color_profile,
            "font_profile": self.font_profile,
            "font_size_profile": self.font_size_profile,
            "tint": self.tint,
        }


@dataclass(frozen=True)
class WorksheetBuildRequest:
    """Typed request for worksheet build/export operations."""

    input_path: Path
    output_path: Path
    include_solutions: bool = False
    page_format: str = "a4_portrait"
    print_profile: str = "standard"
    design: WorksheetDesignOptions = WorksheetDesignOptions(
        color_profile="indigo",
        font_profile="segoe",
        font_size_profile="normal",
    )
    metadata_defaults: dict[str, str] | None = None
    copyright_text_override: str | None = None
    black_screen_mode: str = "none"
    presentation_section_separator: str = "dot"
    presentation_hide_future_sections: bool = False
    presentation_ignore_framebreaks: bool = False
    diagnostics_out: list | None = None
    computation_cache: BlockComputationCache | None = None
    document_type: str = "worksheet"
    target_policy: ExportTargetPolicy | None = None
    """Umgang mit gesperrter Zieldatei; gilt fuer alle Pipelines in `document_export_build`."""
    help_appendix: str = HELP_APPENDIX_NONE
    """Lernhilfen-Anhang (`help_cards_appendix.HELP_APPENDIX_*`), nur bei PDF; siehe `build_worksheet`."""
    presentation_handout: int = HANDOUT_OFF
    """Folien pro A4-Seite (`presentation_handout.HANDOUT_OPTIONS`), nur Präsentation + PDF."""
    slide_notes_out: list | None = None
    """Ausgabeliste für Sprechernotizen je Folie (siehe `build_worksheet`), z. B. für PPTX."""


@dataclass(frozen=True)
class HelpCardsBuildRequest:
    """Typed request for help-cards build/export operations."""

    input_path: Path
    output_path: Path
    include_solutions: bool = False
    page_format: str = "a4_portrait"
    print_profile: str = "standard"
    design: WorksheetDesignOptions = WorksheetDesignOptions(
        color_profile="indigo",
        font_profile="segoe",
        font_size_profile="normal",
    )
    add_running_elements: bool = True
    block_on_critical: bool = True
    metadata_defaults: dict[str, str] | None = None
    copyright_text_override: str | None = None
    computation_cache: BlockComputationCache | None = None
    target_policy: ExportTargetPolicy | None = None


def build_worksheet_from_request(request: WorksheetBuildRequest):
    """Execute worksheet build from a typed request object."""

    return build_worksheet(
        str(request.input_path),
        str(request.output_path),
        include_solutions=request.include_solutions,
        page_format=request.page_format,
        print_profile=request.print_profile,
        metadata_defaults=request.metadata_defaults,
        copyright_text_override=request.copyright_text_override,
        black_screen_mode=request.black_screen_mode,
        presentation_section_separator=request.presentation_section_separator,
        presentation_hide_future_sections=request.presentation_hide_future_sections,
        presentation_ignore_framebreaks=request.presentation_ignore_framebreaks,
        diagnostics_out=request.diagnostics_out,
        computation_cache=request.computation_cache,
        document_type=request.document_type,
        target_policy=request.target_policy,
        help_appendix=request.help_appendix,
        presentation_handout=request.presentation_handout,
        slide_notes_out=request.slide_notes_out,
        **request.design.as_kwargs(),
    )


def build_help_cards_from_request(request: HelpCardsBuildRequest):
    """Execute help-cards build from a typed request object."""

    return build_help_cards(
        str(request.input_path),
        str(request.output_path),
        include_solutions=request.include_solutions,
        page_format=request.page_format,
        print_profile=request.print_profile,
        add_running_elements=request.add_running_elements,
        block_on_critical=request.block_on_critical,
        metadata_defaults=request.metadata_defaults,
        copyright_text_override=request.copyright_text_override,
        computation_cache=request.computation_cache,
        target_policy=request.target_policy,
        **request.design.as_kwargs(),
    )

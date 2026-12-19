"""Dokument-Exporte als Bilder und Folien: PNG, PNG-ZIP und PPTX.

Fassungen und Dateinamen je Inhalt liefert `_export_targets`
(`blatt_ui_export_support`), wie bei PDF und HTML.
"""

from __future__ import annotations

from pathlib import Path
from ..core.document_type_registry import PREVIEW_VARIANT_SOLUTION
from ..core.help_cards_appendix import HELP_APPENDIX_NONE
from ..core.document_export_build import (
    export_document_png,
    export_document_png_zip,
)
from ..core.kurzentwurf_settings import (
    kurzentwurf_runtime_options_from_preferences,
)
from ..core.material.settings import material_options_from_preferences
from ..core.export_path_guardrails import validate_export_output_path
from ..core.blatt_kern_pptx_export import build_presentation_pptx


class BlattwerkAppExportImagesMixin:
    """Schreibt ein Dokument als PNG, PNG-ZIP oder PPTX."""

    def _export_png(
        self,
        input_path: Path,
        output_path: Path,
        page_format: str,
        mode: str,
        contrast_profile: str,
        black_screen_mode: str = "none",
        presentation_ignore_framebreaks: bool = False,
        compile_diagnostics=None,
        help_appendix: str = HELP_APPENDIX_NONE,
    ):
        """Exportiert jede Fassung von `mode` (eine Ansicht oder „Beides“) als PNG-Seiten.

        `help_appendix` hängt die Lernhilfen als weitere Seiten an
        (`help_cards_appendix`); die übrigen Optionen gelten für jede Fassung
        gleich und stehen deshalb einmal in `common`.
        """
        worksheet_design = self._worksheet_design_options()
        document_type = self._detect_document_type(input_path)
        preferences = getattr(self, "user_preferences", {})
        kurzentwurf_options = kurzentwurf_runtime_options_from_preferences(preferences)
        metadata_defaults = self._metadata_defaults_from_preferences()
        copyright_override = self._copyright_text_from_preferences() or None
        section_separator, hide_future_sections = self._current_presentation_footer_export_options()
        target_policy = self._export_target_policy()
        common = dict(
            page_format=page_format,
            contrast_profile=contrast_profile,
            worksheet_design=worksheet_design,
            metadata_defaults=metadata_defaults,
            copyright_override=copyright_override,
            black_screen_mode=black_screen_mode,
            presentation_section_separator=section_separator,
            presentation_hide_future_sections=hide_future_sections,
            presentation_ignore_framebreaks=presentation_ignore_framebreaks,
            diagnostics_out=compile_diagnostics,
            kurzentwurf_options=kurzentwurf_options,
            material_options=material_options_from_preferences(preferences),
            target_policy=target_policy,
            help_appendix=help_appendix,
        )

        computation_cache = self._computation_cache_for(input_path)
        written = []
        for view, target in self._export_targets(document_type, mode, output_path):
            written.extend(
                export_document_png(
                    input_path=input_path,
                    output_path=target,
                    document_type=document_type,
                    include_solutions=view == PREVIEW_VARIANT_SOLUTION,
                    view=view,
                    **common,
                    computation_cache=computation_cache,
                )
            )
        return written

    def _export_png_zip(
        self,
        input_path: Path,
        output_path: Path,
        page_format: str,
        mode: str,
        contrast_profile: str,
        black_screen_mode: str = "none",
        presentation_ignore_framebreaks: bool = False,
        compile_diagnostics=None,
        help_appendix: str = HELP_APPENDIX_NONE,
    ):
        """Exportiert jede Fassung von `mode` als ZIP mit PNG-Seiten (eine ZIP je Fassung).

        `help_appendix` wie bei `_export_png`; gemeinsame Optionen in `common`.
        """
        worksheet_design = self._worksheet_design_options()
        document_type = self._detect_document_type(input_path)
        preferences = getattr(self, "user_preferences", {})
        kurzentwurf_options = kurzentwurf_runtime_options_from_preferences(preferences)
        metadata_defaults = self._metadata_defaults_from_preferences()
        copyright_override = self._copyright_text_from_preferences() or None
        section_separator, hide_future_sections = self._current_presentation_footer_export_options()
        target_policy = self._export_target_policy()
        common = dict(
            page_format=page_format,
            contrast_profile=contrast_profile,
            worksheet_design=worksheet_design,
            metadata_defaults=metadata_defaults,
            copyright_override=copyright_override,
            black_screen_mode=black_screen_mode,
            presentation_section_separator=section_separator,
            presentation_hide_future_sections=hide_future_sections,
            presentation_ignore_framebreaks=presentation_ignore_framebreaks,
            diagnostics_out=compile_diagnostics,
            kurzentwurf_options=kurzentwurf_options,
            material_options=material_options_from_preferences(preferences),
            target_policy=target_policy,
            help_appendix=help_appendix,
        )
        computation_cache = self._computation_cache_for(input_path)
        return [
            export_document_png_zip(
                input_path=input_path,
                output_path=target,
                document_type=document_type,
                include_solutions=view == PREVIEW_VARIANT_SOLUTION,
                view=view,
                **common,
                computation_cache=computation_cache,
            )
            for view, target in self._export_targets(document_type, mode, output_path)
        ]

    def _export_pptx(
        self,
        input_path: Path,
        output_path: Path,
        page_format: str,
        mode: str,
        contrast_profile: str,
        black_screen_mode: str = "none",
        presentation_ignore_framebreaks: bool = False,
        compile_diagnostics=None,
        editable_pptx: bool = False,
    ):
        """Export as PPTX. `editable_pptx=True` attempts the experimental
        editable export (real text-boxes/image-shapes, see
        `blatt_kern_pptx_export_editable.py`) with an automatic fallback
        to the raster path (one slide-image per page, 200 DPI) -- default
        `False` always uses the raster path directly."""
        worksheet_design = self._worksheet_design_options()
        section_separator, hide_future_sections = (
            self._current_presentation_footer_export_options()
        )
        metadata_defaults = {}
        if hasattr(self, "_metadata_defaults_from_preferences"):
            metadata_defaults = self._metadata_defaults_from_preferences()
        copyright_override = None
        if hasattr(self, "_copyright_text_from_preferences"):
            copyright_override = self._copyright_text_from_preferences() or None

        target_policy = self._export_target_policy()
        written = []
        # PPTX gibt es nur für Präsentationen; die haben kein Ansichtenpaar, „Beides“ heißt dort
        # wie bisher Aufgabe + Lösung -- genau der Rückfall von `_export_targets` ohne Typ.
        for view, target in self._export_targets(None, mode, output_path):
            target = validate_export_output_path(
                target.with_suffix(".pptx"), allowed_suffixes={".pptx"}, target_policy=target_policy
            )
            build_presentation_pptx(
                input_path=input_path,
                output_path=target,
                page_format=page_format,
                print_profile=contrast_profile,
                design=worksheet_design,
                include_solutions=view == PREVIEW_VARIANT_SOLUTION,
                black_screen_mode=black_screen_mode,
                presentation_section_separator=section_separator,
                presentation_hide_future_sections=hide_future_sections,
                presentation_ignore_framebreaks=presentation_ignore_framebreaks,
                metadata_defaults=metadata_defaults,
                copyright_text_override=copyright_override,
                diagnostics_out=compile_diagnostics,
                editable=editable_pptx,
            )
            written.append(target)
        return written

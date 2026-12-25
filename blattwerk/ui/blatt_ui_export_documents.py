"""Dokument-Exporte als Seiten: PDF und HTML.

Welche Fassungen unter welchem Namen entstehen (eine Ansicht oder „Beides“),
entscheidet `_export_targets` (`blatt_ui_export_support`); hier wird je
Fassung nur noch exportiert.
"""

from __future__ import annotations

from pathlib import Path
from ..core.document_type_registry import PREVIEW_VARIANT_SOLUTION
from ..core.help_cards_appendix import HELP_APPENDIX_NONE
from ..core.presentation_handout import HANDOUT_OFF
from ..core.document_export_build import export_document_html, export_document_pdf
from ..core.kurzentwurf_settings import (
    kurzentwurf_runtime_options_from_preferences,
)
from ..core.material.settings import material_options_from_preferences


class BlattwerkAppExportDocumentsMixin:
    """Schreibt ein Dokument als PDF oder HTML."""

    def _export_pdf(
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
        presentation_handout: int = HANDOUT_OFF,
    ):
        """Exportiert jede Fassung von `mode` (eine Ansicht oder „Beides“) als PDF.

        `help_appendix` hängt die Lernhilfen hinter die Seiten jeder Fassung
        (`help_cards_appendix`); `presentation_handout` setzt Präsentationsfolien
        zu 2/4/6 pro A4-Seite (`presentation_handout`). Die für alle Fassungen
        gleichen Request-Optionen stehen einmal in `request_options`.

        Returns:
            Die geschriebenen Dateien in Schreibreihenfolge.
        """
        request_options = dict(
            page_format=page_format,
            contrast_profile=contrast_profile,
            black_screen_mode=black_screen_mode,
            presentation_ignore_framebreaks=presentation_ignore_framebreaks,
            diagnostics_out=compile_diagnostics,
            help_appendix=help_appendix,
            presentation_handout=presentation_handout,
        )
        return self._export_page_documents(export_document_pdf, input_path, output_path, mode, request_options)

    def _export_html(
        self,
        input_path: Path,
        output_path: Path,
        page_format: str,
        mode: str,
        contrast_profile: str,
        black_screen_mode: str = "none",
        presentation_ignore_framebreaks: bool = False,
        compile_diagnostics=None,
    ):
        """Exportiert jede Fassung von `mode` als HTML (ohne Lernhilfen-Anhang und Handout)."""
        request_options = dict(
            page_format=page_format,
            contrast_profile=contrast_profile,
            black_screen_mode=black_screen_mode,
            presentation_ignore_framebreaks=presentation_ignore_framebreaks,
            diagnostics_out=compile_diagnostics,
        )
        return self._export_page_documents(export_document_html, input_path, output_path, mode, request_options)

    def _export_page_documents(self, export, input_path: Path, output_path: Path, mode: str, request_options: dict):
        """Gemeinsamer Ablauf von PDF- und HTML-Export: eine `export`-Ausführung je Fassung.

        Args:
            export: `export_document_pdf` oder `export_document_html`.
            input_path: Quelldatei.
            output_path: Ziel aus dem Dialog.
            mode: Inhalt aus dem Dialog (Ansicht oder „Beides“).
            request_options: Optionen des Worksheet-Requests, für alle Fassungen gleich.
        """
        document_type = self._detect_document_type(input_path)
        preferences = getattr(self, "user_preferences", {})
        kurzentwurf_options = kurzentwurf_runtime_options_from_preferences(preferences)
        material_options = material_options_from_preferences(preferences)
        written = []
        for view, target in self._export_targets(document_type, mode, output_path):
            include_solutions = view == PREVIEW_VARIANT_SOLUTION
            written.append(
                export(
                    input_path=input_path,
                    output_path=target,
                    document_type=document_type,
                    include_solutions=include_solutions,
                    kurzentwurf_options=kurzentwurf_options,
                    material_options=material_options,
                    view=view,
                    worksheet_request=self._worksheet_build_request(
                        input_path=input_path,
                        output_path=target,
                        include_solutions=include_solutions,
                        **request_options,
                    ),
                )
            )
        return written

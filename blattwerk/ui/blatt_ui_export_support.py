"""Export-Hilfen: Dokumenttyp, Lernhilfen-Zustand, Metadaten-/Copyright-Vorgaben,
Diagnose-Hinweise, Dateinamen je Ansicht (`_export_targets`) und Build-Requests.
"""

from __future__ import annotations

from pathlib import Path

from bw_gui.dialogs.export_feedback import export_error_text
from bw_gui.files import Container, ExportArtifact, ExportService, read_text

from .dialog_services import messagebox
from ..core.help_cards_appendix import HELP_APPENDIX_NONE
from ..core.presentation_handout import HANDOUT_OFF
from ..core.build_requests import HelpCardsBuildRequest, WorksheetBuildRequest
from ..core.blatt_kern_help_render import collect_help_blocks
from ..core.blatt_validator import inspect_markdown_text
from ..core.core_files import CoreFileError
from ..core.diagnostic_warnings import build_warning_payload
from ..storage import acknowledged_warnings_store
from ..core.document_type_registry import PREVIEW_VARIANT_SOLUTION, PREVIEW_VARIANT_WORKSHEET, export_pair
from .export_content_choices import EXPORT_BOTH, view_file_suffix
from .export_defaults import _ALLOWED_SECTION_SEPARATOR_MODES, _normalize_choice


class BlattwerkAppExportSupportMixin:
    """Gemeinsame Hilfen fuer alle Exportwege."""

    def _current_presentation_footer_export_options(self):
        """Returns normalized presentation footer options from current preview controls."""

        separator_value = str(
            getattr(self, "preview_section_separator_var", None).get()
            if getattr(self, "preview_section_separator_var", None) is not None
            else "dot"
        ).strip().lower()
        separator_value = _normalize_choice(
            separator_value,
            _ALLOWED_SECTION_SEPARATOR_MODES,
            "dot",
        )

        hide_future_var = getattr(self, "preview_hide_future_sections_var", None)
        hide_future_value = hide_future_var.get() if hide_future_var is not None else False
        if isinstance(hide_future_value, str):
            hide_future_value = hide_future_value.strip().lower() in {
                "1",
                "true",
                "yes",
                "ja",
                "on",
            }

        return separator_value, bool(hide_future_value)

    def _detect_document_type(self, input_path: Path) -> str | None:
        """Typ des Dokuments für Exporte (delegiert an die eine UI-Typquelle, I1)."""
        return self._read_document_type(input_path)

    def _count_visible_lernhilfen(self, input_path: Path, include_solutions: bool) -> int:
        """Counts currently visible lernhilfen blocks for a given document and mode."""

        try:
            text = read_text(input_path)
            inspected = inspect_markdown_text(text)
        except Exception:
            return 0

        return len(
            collect_help_blocks(
                inspected.blocks,
                include_solutions=include_solutions,
            )
        )

    def _update_lernhilfen_action_state(self, input_path: Path | None = None, include_solutions: bool | None = None):
        """Updates the lernhilfen controls of the preview row for the active document.

        Sets `_active_lernhilfen_available` and, from that one value, the
        "Lernhilfen" button and the Lernhilfen-Anhang radios
        (`_set_lernhilfen_available`).
        """

        button = getattr(self, "lernhilfen_action_btn", None)
        if button is None:
            return

        active_input_path = input_path if input_path is not None else self._validate_input()
        if not active_input_path:
            self._set_lernhilfen_available(button, False)
            return

        spec = self._document_spec_for_path(active_input_path)
        if spec is None or not spec.blocks:
            # Intentional gate, not just the incidental "0 :::-blocks found" side
            # effect below -- Kurzentwurf and plain Markdown have no `:::` block
            # semantics and therefore no Lernhilfen concept at all.
            self._set_lernhilfen_available(button, False)
            return

        if include_solutions is None:
            include_solutions = self.preview_mode_var.get() == "solution"

        has_lernhilfen = self._count_visible_lernhilfen(active_input_path, include_solutions=include_solutions) > 0
        self._set_lernhilfen_available(button, has_lernhilfen)

    def _set_lernhilfen_available(self, button, available: bool) -> None:
        """Single place that applies "this document has visible Lernhilfen" to the UI.

        Args:
            button: the preview-row "Lernhilfen" button.
            available: whether visible Lernhilfen exist in the current view.
        """
        self._active_lernhilfen_available = available
        button.config(state="normal" if available else "disabled")
        if hasattr(self, "_set_preview_help_appendix_enabled"):
            self._set_preview_help_appendix_enabled(available)

    def _current_preview_has_lernhilfen(self, input_path: Path | None = None) -> bool:
        """Returns whether current document has visible lernhilfen in active preview mode."""

        active_input_path = input_path if input_path is not None else self._validate_input()
        if not active_input_path:
            return False

        include_solutions = self.preview_mode_var.get() == "solution"
        return self._count_visible_lernhilfen(active_input_path, include_solutions=include_solutions) > 0

    def _metadata_defaults_from_preferences(self):
        preferences = getattr(self, "user_preferences", {})
        defaults = {
            "Autor": str(preferences.get("default_document_author", "") or "").strip(),
            "Schule": str(preferences.get("default_school_name", "") or "").strip(),
            "Fach": str(preferences.get("default_subject", "") or "").strip(),
            "Klassenstufe": str(preferences.get("default_grade_level", "") or "").strip(),
            "Sprache": str(preferences.get("language_variant", "") or "").strip(),
            "Datumsformat": str(preferences.get("date_format", "") or "").strip(),
        }
        return {key: value for key, value in defaults.items() if value}

    def _copyright_text_from_preferences(self):
        preferences = getattr(self, "user_preferences", {})
        holder = str(preferences.get("copyright_holder", "") or "").strip()
        mode = str(preferences.get("copyright_year_mode", "current") or "current").strip()
        fixed_year = int(str(preferences.get("copyright_year_fixed", 2026) or 2026))
        footer_extra = str(preferences.get("footer_extra_text", "") or "").strip()

        if not holder:
            return ""

        from datetime import datetime

        current_year = datetime.now().year
        if mode == "fixed":
            year_text = str(fixed_year)
        elif mode == "span":
            year_text = f"{fixed_year}-{current_year}" if fixed_year <= current_year else str(current_year)
        else:
            year_text = str(current_year)

        base = f"{holder} · {year_text}"
        if footer_extra:
            return f"{base} · {footer_extra}"
        return base

    def _show_export_diagnostics(self, input_path: Path, *, html_export: bool = False):
        """Zeigt nicht-blockierende Warnungen vor dem Export an.

        Args:
            input_path: Quelldatei.
            html_export: Das Ziel ist eine HTML-Datei; nur dann gelten die Formel-Hinweise.
        """
        preferences = getattr(self, "user_preferences", {})
        if not bool(preferences.get("pre_export_diagnostics_enabled", True)):
            return

        warning_payload = build_warning_payload(
            input_path, "Export", acknowledged_repo=acknowledged_warnings_store, html_export=html_export
        )
        if warning_payload is None or warning_payload["count"] <= 0:
            return

        messagebox.showwarning(
            warning_payload["title"],
            "Export laeuft weiter, aber es gibt Warnungen:\n\n" + warning_payload["message"],
        )

    def _show_compile_overflow_warnings(self, diagnostics, context_label: str = "Export"):
        """Zeigt Warnungen aus dem Compile-/Render-Schritt einmal pro Dokumentzustand.

        Einzige Stelle für Vorschau und Export, gefiltert über
        `_SURFACED_COMPILE_WARNING_CODES`. Dieselben Meldungen im selben Kontext erscheinen
        nicht erneut, sonst käme die Warnung bei jeder Aktualisierung der Vorschau wieder.

        Args:
            diagnostics: Diagnosen des Laufs.
            context_label: Kontext für Titel und Text, etwa "Vorschau" oder "Export".
        """

        overflow_warnings = [
            diag for diag in (diagnostics or [])
            if str(getattr(diag, "code", "")) in self._SURFACED_COMPILE_WARNING_CODES
        ]
        if not overflow_warnings:
            return

        signature = (context_label, tuple((diag.code, str(diag.message)) for diag in overflow_warnings))
        if signature == getattr(self, "_last_compile_warning_signature", None):
            return
        self._last_compile_warning_signature = signature

        lines = [f"- {diag.code}: {diag.message}" for diag in overflow_warnings]
        messagebox.showwarning(
            f"Blattwerk-Warnungen ({context_label})",
            f"{context_label} lief weiter, aber es gibt Compile-Warnungen:\n\n" + "\n".join(lines),
        )

    def _with_view_suffix(self, path_obj: Path, view: str) -> Path:
        """`path_obj` mit dem Suffix der Ansicht (`view_file_suffix`), ohne es doppelt anzuhängen.

        Die Hauptansicht hat kein Suffix; dann bleibt der Pfad unverändert.
        """
        suffix = view_file_suffix(view, getattr(self, "user_preferences", {}))
        if not suffix or path_obj.stem.endswith(suffix):
            return path_obj
        return path_obj.with_name(path_obj.stem + suffix + path_obj.suffix)

    def _without_view_suffix(self, path_obj: Path, view: str) -> Path:
        """`path_obj` ohne das Suffix der Ansicht, falls der Name darauf endet."""
        suffix = view_file_suffix(view, getattr(self, "user_preferences", {}))
        if suffix and path_obj.stem.endswith(suffix):
            return path_obj.with_name(path_obj.stem[: -len(suffix)] + path_obj.suffix)
        return path_obj

    def _export_targets(self, document_type: str | None, mode: str, output_path: Path) -> list[tuple[str, Path]]:
        """Die zu schreibenden Fassungen eines Exports als ``(Ansicht, Ziel)``, in Schreibreihenfolge.

        Einzige Stelle, die aus dem Inhalt des Exportdialogs (`mode`) die
        Dateinamen ableitet -- für PDF, HTML, PNG, ZIP und PPTX gleich:

        * eine Ansicht: das Ziel bekommt deren Suffix (Lösung `_loesung`,
          Übersicht `_uebersicht`; die Hauptansicht keins);
        * „Beides“ (`EXPORT_BOTH`): das Ansichtenpaar des Typs
          (`export_pair`; ohne Paar wie bisher Aufgabe + Lösung). Die erste
          Fassung ohne Suffix, die zweite mit ihrem.

        Args:
            document_type: Kanonischer Typ des Dokuments.
            mode: Inhalt aus dem Dialog (Ansicht oder `EXPORT_BOTH`).
            output_path: Vom Dialog gewähltes Ziel.
        """
        if mode == EXPORT_BOTH:
            first, second = export_pair(document_type) or (PREVIEW_VARIANT_WORKSHEET, PREVIEW_VARIANT_SOLUTION)
            base = self._without_view_suffix(output_path, second)
            return [(first, base), (second, self._with_view_suffix(base, second))]
        return [(mode, self._with_view_suffix(output_path, mode))]

    def _computation_cache_for(self, input_path: Path):
        """Hasattr-guarded lookup of `_resolve_computation_cache` (defined in the
        preview mixin, `blatt_ui_preview.py`) -- keeps this mixin usable on its
        own (e.g. in tests that only combine `BlattwerkAppExportMixin`) without
        requiring every test double to also implement the preview mixin.
        `None` is always a safe fallback (every downstream consumer treats it
        as "no cache, compute directly")."""
        resolver = getattr(self, "_resolve_computation_cache", None)
        return resolver(input_path) if resolver is not None else None

    def _open_exported_pdfs(self, paths, *, zipped: bool = False) -> None:
        """Run the post action for the PDFs an export just wrote, if „PDFs nach dem Export automatisch öffnen“ is on.

        The core publishes every export without a post action (it also renders into temp
        folders that must never open); the GUI calls this once after a successful export.
        The rules are bw-gui's (``post_action_for``: setting on, PDF only; a single PDF is
        opened, a ZIP of PDFs is shown in the file manager). An action that fails is a
        status hint, never an export failure.

        Args:
            paths: The written files, as the exporters return them. Without *zipped* only
                ``.pdf`` files count (PNG, HTML, PPTX are skipped).
            zipped: *paths* are ZIP archives of PDFs (help cards of all open tabs).
        """
        service = ExportService()
        container = Container.ZIP if zipped else Container.FILE
        for path in paths:
            if not zipped and Path(path).suffix.lower() != ".pdf":
                continue
            outcome = service.post_action_for(ExportArtifact(Path(path), "pdf", container))
            if outcome.error is not None:
                what = "Ordner" if zipped else "PDF"
                self.status_var.set(f"Export abgeschlossen – {what} ließ sich nicht öffnen: {outcome.error}")

    @staticmethod
    def _export_error_text(error: BaseException) -> str:
        """Message for a failed export: a file error in bw-gui's words, anything else as is.

        A locked target under „Fehler melden“ then names the way out (close the file or
        choose „Als ‚Name (neu)‘ speichern“ under „Gesperrte Zieldatei“); bw-gui reads the
        original ``FileServiceError`` from the core error's ``__cause__``.
        """
        if isinstance(error, CoreFileError):
            return export_error_text(error)
        return str(error)

    def _worksheet_build_request(
        self,
        *,
        input_path: Path,
        output_path: Path,
        include_solutions: bool,
        page_format: str,
        contrast_profile: str,
        black_screen_mode: str = "none",
        presentation_section_separator: str | None = None,
        presentation_hide_future_sections: bool | None = None,
        presentation_ignore_framebreaks: bool = False,
        diagnostics_out=None,
        help_appendix: str = HELP_APPENDIX_NONE,
        presentation_handout: int = HANDOUT_OFF,
    ):
        """Baut den `WorksheetBuildRequest` aus den Vorschau-/Einstellungswerten.

        `help_appendix` (`help_cards_appendix.HELP_APPENDIX_*`) und
        `presentation_handout` (Folien pro A4-Seite,
        `presentation_handout.HANDOUT_OPTIONS`) kommen aus dem Exportdialog;
        Design, Metadaten, Copyright, Rechen-Cache und Ziel-Policy liest die
        Methode selbst.
        """
        default_separator, default_hide_future = (
            self._current_presentation_footer_export_options()
        )
        return WorksheetBuildRequest(
            input_path=input_path,
            output_path=output_path,
            include_solutions=include_solutions,
            page_format=page_format,
            print_profile=contrast_profile,
            design=self._worksheet_design_options(),
            metadata_defaults=self._metadata_defaults_from_preferences(),
            copyright_text_override=self._copyright_text_from_preferences() or None,
            black_screen_mode=black_screen_mode,
            presentation_section_separator=(
                presentation_section_separator
                if presentation_section_separator is not None
                else default_separator
            ),
            presentation_hide_future_sections=(
                bool(presentation_hide_future_sections)
                if presentation_hide_future_sections is not None
                else default_hide_future
            ),
            presentation_ignore_framebreaks=bool(presentation_ignore_framebreaks),
            diagnostics_out=diagnostics_out,
            computation_cache=self._computation_cache_for(input_path),
            help_appendix=help_appendix,
            presentation_handout=presentation_handout,
        )

    def _help_cards_build_request(
        self,
        *,
        input_path: Path,
        output_path: Path,
        include_solutions: bool,
        page_format: str,
        contrast_profile: str,
        add_running_elements: bool = True,
    ):
        return HelpCardsBuildRequest(
            input_path=input_path,
            output_path=output_path,
            include_solutions=include_solutions,
            page_format=page_format,
            print_profile=contrast_profile,
            design=self._worksheet_design_options(),
            add_running_elements=add_running_elements,
            metadata_defaults=self._metadata_defaults_from_preferences(),
            copyright_text_override=self._copyright_text_from_preferences() or None,
            computation_cache=self._computation_cache_for(input_path),
        )

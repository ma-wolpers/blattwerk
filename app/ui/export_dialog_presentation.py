"""Export dialog for presentations.

Split out of export_dialog.py (file-size rule); bodies unchanged."""

from pathlib import Path
from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.contracts.key_spec import KeySpec
from bw_gui.runtime import ui, widgets
from bw_gui.widgets import Checkbox

from ..core.blatt_kern_pptx_export_editable import is_editable_pptx_available
from ..core.presentation_handout import HANDOUT_OFF, HANDOUT_OPTIONS, handout_active, handout_stage_description
from .dialog_services import filedialog, messagebox
from .ui_theme import get_theme
from .export_dialog_base import CANCEL_KEY, EXPORT_KEY, _BaseExportDialog, _build_shortcuts_help_text


def _handout_hint(per_page: int) -> str:
    """Hinweis zur gewählten Stufe „Folien pro Seite“ (nur diese, volle Zeilenbreite).

    Die Stufenbeschreibung kommt aus `handout_stage_description`; bei aktivem
    Handout kommt dazu, was es mit den Folien macht.

    Example:
        >>> _handout_hint(4)
        '4 Folien auf A4 quer, mit Rahmen und Nummer. Ohne Black-Screens.'
    """
    description = handout_stage_description(per_page)
    if not handout_active(per_page):
        return description[:1].upper() + description[1:] + "."
    return f"{description}, mit Rahmen und Nummer. Ohne Black-Screens."


class PresentationExportDialog(_BaseExportDialog):
    """Modaler Dialog fuer Praesentations-Exporte."""

    def __init__(
        self,
        parent,
        input_path: Path,
        default_format: str,
        black_screen_default: str,
        theme_key: str,
        initial_output_dir: str | None = None,
        handout_default: int = HANDOUT_OFF,
    ):
        """Baut den Dialog; ``handout_default`` ist die Vorauswahl „Folien pro Seite“
        (Einstellung `default_presentation_handout`, `_resolve_export_default_handout`)."""
        super().__init__(parent, input_path, theme_key, initial_output_dir=initial_output_dir)
        self.format_var = ui.StringVar(value=default_format)
        self.black_screen_var = ui.StringVar(value=black_screen_default)
        self.ignore_framebreaks_var = ui.BooleanVar(value=False)
        self.editable_pptx_var = ui.BooleanVar(value=False)
        self.handout_var = ui.StringVar(value=str(handout_default))
        self._editable_pptx_available = is_editable_pptx_available()

        self.window.title("Praesentation exportieren")
        self._build_ui()
        self._bind_shortcuts()
        self._refresh_output_suggestion(force=True)
        self._show_window()

    def _build_ui(self):
        theme = get_theme(self.theme_key)

        outer = widgets.Frame(self.window, padding=14)
        outer.pack(fill="both", expand=True)

        widgets.Label(outer, text="Praesentations-Export", font=("Segoe UI", 11, "bold")).pack(anchor="w")

        fmt_row = widgets.Frame(outer)
        fmt_row.pack(fill="x", pady=(10, 4))
        widgets.Label(fmt_row, text="Format:", width=15).pack(side="left")
        widgets.Radiobutton(fmt_row, text="PDF", value="pdf", variable=self.format_var, command=self._refresh_output_suggestion).pack(side="left")
        widgets.Radiobutton(fmt_row, text="PPTX", value="pptx", variable=self.format_var, command=self._refresh_output_suggestion).pack(side="left", padx=(12, 0))
        widgets.Radiobutton(fmt_row, text="PNG", value="png", variable=self.format_var, command=self._refresh_output_suggestion).pack(side="left", padx=(12, 0))
        widgets.Radiobutton(fmt_row, text="PNG (ZIP)", value="pngzip", variable=self.format_var, command=self._refresh_output_suggestion).pack(side="left", padx=(12, 0))
        widgets.Radiobutton(fmt_row, text="HTML", value="html", variable=self.format_var, command=self._refresh_output_suggestion).pack(side="left", padx=(12, 0))

        self.handout_row = widgets.Frame(outer)
        handout_line = widgets.Frame(self.handout_row)
        handout_line.pack(fill="x")
        widgets.Label(handout_line, text="Folien pro Seite:", width=15).pack(side="left")
        for index, per_page in enumerate(HANDOUT_OPTIONS):
            widgets.Radiobutton(
                handout_line, text=str(per_page), value=str(per_page),
                variable=self.handout_var, command=self._sync_handout_row,
            ).pack(side="left", padx=(0 if index == 0 else 12, 0))
        self.handout_hint_label = widgets.Label(self.handout_row, style="Muted.TLabel", justify="left")
        self.handout_hint_label.pack(fill="x", pady=(2, 0))

        black_row = widgets.Frame(outer)
        self._handout_row_anchor = black_row
        black_row.pack(fill="x", pady=(4, 4))
        widgets.Label(black_row, text="Black-Screen:", width=15).pack(side="left")
        self._handout_locked_widgets = [
            widgets.Radiobutton(black_row, text=text, value=value, variable=self.black_screen_var)
            for text, value in (("Aus", "none"), ("Vorher", "before"), ("Nachher", "after"), ("Beides", "both"))
        ]
        for index, radio in enumerate(self._handout_locked_widgets):
            radio.pack(side="left", padx=(0 if index == 0 else 12, 0))

        framebreak_row = widgets.Frame(outer)
        framebreak_row.pack(fill="x", pady=(4, 4))
        framebreak_checkbox = Checkbox(
            framebreak_row,
            text="Schrittweise Folien (-+) zu einer Folie zusammenfassen",
            variable=self.ignore_framebreaks_var,
        )
        framebreak_checkbox.pack(side="left")

        self.editable_pptx_row = widgets.Frame(outer)
        self.editable_pptx_checkbutton = Checkbox(
            self.editable_pptx_row,
            text="Editierbare Text-/Bildelemente (experimentell)",
            variable=self.editable_pptx_var,
        )
        self.editable_pptx_checkbutton.pack(side="left")
        self.editable_pptx_hint_label = widgets.Label(
            self.editable_pptx_row,
            text="(benoetigt: pip install -r requirements-editable-pptx.txt)",
            style="Muted.TLabel",
        )
        if not self._editable_pptx_available:
            self.editable_pptx_checkbutton.configure(state="disabled")
            self.editable_pptx_hint_label.pack(side="left", padx=(8, 0))

        out_row = widgets.Frame(outer)
        self._editable_pptx_row_anchor = out_row
        out_row.pack(fill="x", pady=(10, 4))
        widgets.Label(out_row, text="Ausgabe:", width=15).pack(side="left")
        widgets.Entry(out_row, textvariable=self.output_var).pack(side="left", fill="x", expand=True, padx=(0, 8))
        widgets.Button(out_row, text="Durchsuchen…", style="SecondaryAction.TButton", command=self._pick_output).pack(side="left")
        self._sync_editable_pptx_row_visibility()
        self._sync_handout_row()

        actions = widgets.Frame(outer)
        actions.pack(fill="x", pady=(12, 0))
        widgets.Button(actions, text="?", width=3, style="SecondaryAction.TButton", command=self._toggle_shortcuts_help).pack(side="right")
        widgets.Button(actions, text="Exportieren", style="PrimaryAction.TButton", command=self._confirm).pack(side="left")
        widgets.Button(actions, text="Abbrechen", style="SecondaryAction.TButton", command=self._cancel).pack(side="left", padx=(8, 0))

        self.shortcuts_frame = widgets.LabelFrame(outer, text="Shortcuts")
        widgets.Label(
            self.shortcuts_frame,
            style="Muted.TLabel",
            justify="left",
            text=self._build_shortcuts_help_text(),
        ).pack(anchor="w", padx=8, pady=6)

        self._set_shortcuts_help_visible(False)
        self.window.configure(bg=theme["bg_main"])

    @staticmethod
    def _build_shortcuts_help_text() -> str:
        return _build_shortcuts_help_text(
            (
                ("Exportieren", EXPORT_KEY),
                ("Abbrechen", CANCEL_KEY),
            ),
            (
                ("Format wechseln", "P"),
                ("Black-Screen beides", "K"),
                ("Durchsuchen", "D"),
            ),
        )

    @staticmethod
    def _allowed_formats():
        return ["pdf", "pptx", "png", "pngzip", "html"]

    def _extra_char_shortcuts(self):
        """K: Black-Screen beides."""
        return ((KeySpec.char("k"), "black_both", lambda: self.black_screen_var.set("both")),)

    def _extension(self):
        selected_format = self.format_var.get()
        if selected_format == "pdf":
            return ".pdf"
        if selected_format == "html":
            return ".html"
        if selected_format == "png":
            return ".png"
        if selected_format == "pptx":
            return ".pptx"
        return ".zip"

    def _refresh_output_suggestion(self, force=False):
        current = self.output_var.get().strip()
        self._sync_editable_pptx_row_visibility()
        self._sync_handout_row()
        if current and not force:
            return

        stem = self.input_path.with_suffix("")
        self.output_var.set(str(stem) + self._extension())

    def _sync_editable_pptx_row_visibility(self):
        """Shows the "Editierbare Text-/Bildelemente"-row only for PPTX exports.

        Kept as an always-inert-when-hidden row (rather than not creating
        it at all for non-PPTX formats) so `self.editable_pptx_var` stays
        a stable, always-present attribute `_confirm()` can read
        unconditionally. `before=` anchors it right above the output row
        every time -- plain `pack()` after a `pack_forget()` would append
        it at the END of the current pack order instead of restoring its
        original position, visibly jumping it below "Ausgabe"/the action
        buttons after toggling the format radio buttons back and forth.
        """

        if self.format_var.get() == "pptx":
            self.editable_pptx_row.pack(fill="x", pady=(4, 4), before=self._editable_pptx_row_anchor)
        else:
            self.editable_pptx_row.pack_forget()

    def _selected_handout(self) -> int:
        """Gewählte Folien pro Seite; außerhalb von PDF immer `HANDOUT_OFF`.

        Der Wert liegt als Text in `handout_var` (bw-gui hat kein `IntVar`).
        """
        if self.format_var.get() != "pdf":
            return HANDOUT_OFF
        return int(self.handout_var.get())

    def _sync_handout_row(self):
        """Zeigt „Folien pro Seite“ nur bei PDF und sperrt, was das Handout erzwingt.

        Sichtbarkeit nach dem Muster von `_sync_editable_pptx_row_visibility`
        (Zeile bleibt bestehen, `before=` hält ihren Platz über „Black-Screen“).
        Bei aktivem Handout sind nur die Black-Screen-Radios ausgegraut, weil
        `presentation_handout.handout_black_screen_mode` sie ohnehin
        überschreibt; die -+-Checkbox bleibt wählbar. Der Hinweis beschreibt
        nur die gewählte Stufe (`_handout_hint`).
        """
        if self.format_var.get() == "pdf":
            self.handout_row.pack(fill="x", pady=(4, 4), before=self._handout_row_anchor)
        else:
            self.handout_row.pack_forget()
        selected = self._selected_handout()
        active = handout_active(selected)
        for widget in self._handout_locked_widgets:
            widget.configure(state="disabled" if active else "normal")
        self.handout_hint_label.configure(text=_handout_hint(selected))

    def _pick_output(self):
        ext = self._extension()
        fmt_label = (
            "PDF" if ext == ".pdf"
            else "PPTX" if ext == ".pptx"
            else "HTML" if ext == ".html"
            else "PNG" if ext == ".png"
            else "ZIP"
        )
        dialog_kwargs = {
            "title": "Ausgabe speichern unter",
            "defaultextension": ext,
            "initialfile": Path(self.output_var.get().strip() or f"export{ext}").name,
            "filetypes": [(fmt_label, f"*{ext}"), ("Alle Dateien", "*.*")],
        }
        if self.initial_output_dir and Path(self.initial_output_dir).is_dir():
            dialog_kwargs["initialdir"] = self.initial_output_dir

        selected = filedialog.asksaveasfilename(**dialog_kwargs)
        if selected:
            self.output_var.set(selected)

    def _confirm(self):
        out = self.output_var.get().strip().strip('"').strip("'")
        if not out:
            messagebox.showwarning("Fehlende Ausgabe", "Bitte gib eine Ausgabedatei an.", parent=self.window)
            return

        out_path = Path(out)
        if out_path.suffix.lower() != self._extension():
            out_path = out_path.with_suffix(self._extension())

        self.result = {
            "format": self.format_var.get(),
            "mode": "worksheet",
            "black_screen": self.black_screen_var.get(),
            "ignore_framebreaks": bool(self.ignore_framebreaks_var.get()),
            "editable_pptx": bool(self.editable_pptx_var.get()),
            "presentation_handout": self._selected_handout(),
            "output_path": out_path,
        }
        self.window.destroy()

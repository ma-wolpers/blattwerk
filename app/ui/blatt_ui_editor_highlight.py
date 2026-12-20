"""Schreibbereich: Tags, Syntax- und Blockpaar-Hervorhebung, Theme-Farben (BlattwerkApp-Mixin).

Die Hervorhebungsregeln selbst liegen Tk-frei im Kern (`app/core/highlight_document.py`
und die Dialekt-/Inline-Highlighter dahinter); dieser Mixin holt den Text einmal,
übersetzt die gelieferten Spans in Tk-Indizes und setzt die Tags. Farben und
Priorität kommen aus `editor_syntax_palette.py`."""

from __future__ import annotations

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.runtime import ui

from ..core.block_line_scan import scan_block_lines
from ..core.document_type_registry import PIPELINE_WORKSHEET, spec_for_type
from ..core.highlight_document import document_highlight_spans
from ..core.highlight_worksheet import header_token_end
from .editor_syntax_palette import SEARCH_TAGS, SYNTAX_TAG_STYLES, THEME_TOKEN_PREFIX
from .ui_theme import get_theme, is_dark_theme

_HIGHLIGHT_TAGS = tuple(tag_name for tag_name, _dark, _light in SYNTAX_TAG_STYLES if tag_name not in SEARCH_TAGS)
"""Alle Tags, die eine Hervorhebungs-Aktualisierung neu setzt (Suchtreffer verwaltet `blatt_ui_editor_search.py`)."""


class BlattwerkAppEditorHighlightMixin:
    """Schreibbereich: Tags, Syntax- und Blockpaar-Hervorhebung, Theme-Farben (BlattwerkApp-Mixin)."""

    def _configure_editor_diagnostic_tags(self):
        """Configures text tags for diagnostic line highlighting."""

        if self.editor_widget is None:
            return

        dark_theme = is_dark_theme(self.theme_var.get() if hasattr(self, "theme_var") else None)
        if dark_theme:
            self.editor_widget.tag_configure("diag_warning", background="#3F331F")
            self.editor_widget.tag_configure("diag_error", background="#4A2329")
        else:
            self.editor_widget.tag_configure("diag_warning", background="#fff4d8")
            self.editor_widget.tag_configure("diag_error", background="#ffe2e2")

    def _configure_editor_syntax_tags(self):
        """Konfiguriert alle Hervorhebungs-Tags aus `SYNTAX_TAG_STYLES` und legt ihre Priorität fest.

        Liest je Tag die Optionen des aktiven Themes (dunkel/hell) aus der
        Farbtabelle `editor_syntax_palette.py`; Werte mit `THEME_TOKEN_PREFIX`
        kommen aus `get_theme`. Jeder Tag wird in Tabellenreihenfolge angehoben
        (`tag_raise`), damit die Priorität nach jedem Theme-Wechsel wieder der
        Tabelle entspricht; die Auswahl (`sel`) liegt danach immer oben.
        Wird beim Aufbau des Editors und bei jedem Theme-Wechsel aufgerufen
        (`blatt_ui_style_theme.py`).
        """

        if self.editor_widget is None:
            return

        theme_name = self.theme_var.get() if hasattr(self, "theme_var") else None
        theme = get_theme(theme_name)
        dark_theme = is_dark_theme(theme_name)

        for tag_name, dark_options, light_options in SYNTAX_TAG_STYLES:
            options = dark_options if dark_theme else light_options
            self.editor_widget.tag_configure(
                tag_name,
                **{
                    key: theme[value[len(THEME_TOKEN_PREFIX):]] if value.startswith(THEME_TOKEN_PREFIX) else value
                    for key, value in options.items()
                },
            )
            self.editor_widget.tag_raise(tag_name)
        self.editor_widget.tag_raise("sel")

    def _apply_editor_theme_widgets(self):
        """Applies theme colors to editor side widgets beyond the main text area."""

        theme = get_theme(self.theme_var.get() if hasattr(self, "theme_var") else None)
        dark_theme = is_dark_theme(self.theme_var.get() if hasattr(self, "theme_var") else None)

        border_hex = theme["border"]
        if dark_theme:
            border_hex = "#3A4654"

        listbox_kwargs = {
            "background": theme["bg_surface"],
            "foreground": theme["fg_primary"],
            "selectbackground": theme["accent_soft"],
            "selectforeground": theme["fg_primary"],
            "highlightthickness": 1,
            "highlightbackground": border_hex,
            "highlightcolor": theme["accent"],
            "relief": "flat",
            "borderwidth": 0,
        }

        self._apply_editor_diagnostics_theme_widgets()

        if self.editor_outline_listbox is not None:
            self.editor_outline_listbox.configure(**listbox_kwargs)

        if self._editor_completion_listbox is not None:
            self._editor_completion_listbox.configure(**listbox_kwargs)

        if self._editor_completion_popup is not None and self._editor_completion_popup.winfo_exists():
            try:
                self._editor_completion_popup.configure(
                    background=theme["bg_surface"],
                    highlightthickness=1,
                    highlightbackground=border_hex,
                )
            except ui.TclError:
                pass

    def _queue_editor_highlighting(self, immediate: bool = False):
        """Schedules syntax highlighting refresh with light debounce."""

        if self.editor_widget is None:
            return

        if self._editor_highlighting_after_id is not None:
            self.root.after_cancel(self._editor_highlighting_after_id)
            self._editor_highlighting_after_id = None

        if immediate:
            self._refresh_editor_highlighting()
            return

        self._editor_highlighting_after_id = self.root.after(
            self._editor_highlighting_delay_ms,
            self._refresh_editor_highlighting,
        )

    def _editor_highlight_pipeline(self) -> str:
        """Pipeline des aktiven Dokuments (`DocumentTypeSpec.pipeline`) für die Dialektweiche.

        Ohne bekannten Typ (z. B. noch kein Pfad) gilt der Blockdialekt wie bisher.
        """
        document_type = self._editor_active_document_type()
        return spec_for_type(document_type).pipeline if document_type else PIPELINE_WORKSHEET

    def _refresh_editor_highlighting(self):
        """Setzt alle Hervorhebungs-Tags neu (Frontmatter, Dialekt, Inline-Ebene).

        Holt den Text genau einmal (`get("1.0", "end-1c")`, unabhängig von der
        Dokumentlänge), merkt sich die Blockstruktur für die Blockpaar-Hervorhebung
        und lässt `document_highlight_spans` alle Spans berechnen. Jeder Span wird
        in Tk-Indizes übersetzt: `end=None` wird `N.end`, `through_newline`
        reicht bis `N+1.0` (ganzzeilige Hintergründe).
        """

        self._editor_highlighting_after_id = None
        if self.editor_widget is None:
            return

        for tag_name in _HIGHLIGHT_TAGS:
            self.editor_widget.tag_remove(tag_name, "1.0", "end")

        full_text = self.editor_widget.get("1.0", "end-1c")
        scan = scan_block_lines(full_text)
        self._editor_block_scan = scan

        for span in document_highlight_spans(full_text, scan, self._editor_highlight_pipeline()):
            if span.through_newline:
                end_index = f"{span.line + 1}.0"
            elif span.end is None:
                end_index = f"{span.line}.end"
            else:
                end_index = f"{span.line}.{span.end}"
            self.editor_widget.tag_add(span.tag, f"{span.line}.{span.start}", end_index)

        self._refresh_editor_block_pair_highlight()

    def _queue_editor_block_pair_highlight(self, immediate: bool = False):
        """Schedules a block-pair highlight refresh (debounced on KeyRelease)."""

        if self.editor_widget is None:
            return

        if self._editor_block_pair_after_id is not None:
            self.root.after_cancel(self._editor_block_pair_after_id)
            self._editor_block_pair_after_id = None

        if immediate:
            self._refresh_editor_block_pair_highlight()
            return

        self._editor_block_pair_after_id = self.root.after(
            self._editor_block_pair_delay_ms,
            self._refresh_editor_block_pair_highlight,
        )

    def _refresh_editor_block_pair_highlight(self):
        """Highlights opening/closing marker pair for block at current cursor line."""

        self._editor_block_pair_after_id = None
        if self.editor_widget is None:
            return

        self.editor_widget.tag_remove("syn_block_pair", "1.0", "end")

        scan = getattr(self, "_editor_block_scan", None)
        if scan is None:
            return

        current_line = int(self.editor_widget.index("insert").split(".")[0])
        span = scan.span_at(current_line)
        if span is None or span.close_line is None:
            return

        self._tag_block_pair_marker(span.open_line, span.block_type)
        self._tag_block_pair_marker(span.close_line, None)

    def _tag_block_pair_marker(self, line_no: int, block_type: str | None):
        """Markiert das Token `:::name` (Kopfzeile, `block_type` gesetzt) bzw. `:::` (Schlusszeile)."""

        if self.editor_widget is None:
            return

        line_text = self.editor_widget.get(f"{line_no}.0", f"{line_no}.end")
        if block_type is not None:
            start_col, end_col = header_token_end(line_text, block_type)
        else:
            start_col = line_text.find(":::")
            end_col = start_col + 3

        self.editor_widget.tag_add(
            "syn_block_pair",
            f"{line_no}.{start_col}",
            f"{line_no}.{end_col}",
        )

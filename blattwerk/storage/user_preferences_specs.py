"""Katalog der Nutzereinstellungen: Tabs des Einstellungsdialogs und `PREFERENCE_SPECS`.

Reine Daten (Label, Typ, Default, erlaubte Werte, Tab je Einstellung). Validierung und
Normalisierung leben in `user_preferences_adapter.py`, das diese Namen re-exportiert.
"""

# line-limit: data-only
from __future__ import annotations

from .shared_preference_fields import text_font_preference_entries
from ..core.text_block_html import DEFAULT_LETTER_LIST_STYLE, LETTER_LIST_PREFERENCE, LETTER_LIST_STYLES
from ..ui.ui_constants import (
    EDITOR_VIEW_BOTH,
    VIEW_FIT_WIDTH,
    VIEW_LAYOUT_SINGLE,
)
from ..ui.ui_theme import DEFAULT_THEME, THEME_ORDER
from ..styles.blatt_styles import (
    DEFAULT_FONT_PROFILE,
    DEFAULT_FONT_SIZE_PROFILE,
    FONT_PROFILE_ORDER,
    FONT_SIZE_PROFILE_ORDER,
    DEFAULT_PRESENTATION_PAGE_FORMAT,
    DEFAULT_WORKSHEET_PAGE_FORMAT,
    PRESENTATION_PAGE_FORMATS,
    WORKSHEET_PAGE_FORMATS,
)
from ..styles.worksheet_design import (
    CONTRAST_PROFILE_ORDER,
    DEFAULT_COLOR_PROFILE,
    COLOR_PROFILE_ORDER,
)
from ..core.export_path_guardrails import LOCK_POLICIES, LOCK_POLICY_ERROR
from ..core.presentation_handout import HANDOUT_OFF, HANDOUT_OPTIONS, handout_stage_description
from ..core.kurzentwurf_runtime.column_widths import DEFAULT_COLUMN_WEIGHTS_TEXT
from ..core.kurzentwurf_runtime.render_html import (
    DEFAULT_ANT_MARKER_LABEL,
    DEFAULT_BODY_FONT_SIZE_PT,
    DEFAULT_PAGE_ORIENTATION_MODE,
    DEFAULT_PAGE_MARGIN_CM,
    DEFAULT_PHASE_ROW_SEPARATOR_MODE,
    DEFAULT_PHASE_ROW_SPACING_PX,
    DEFAULT_S_MARKER_LABEL,
    PAGE_ORIENTATION_HORIZONTAL,
    PAGE_ORIENTATION_VERTICAL,
    PHASE_SEPARATOR_LINE,
    PHASE_SEPARATOR_SPACE,
)
from .local_config_store import (
    DEFAULT_MAX_RECENT_FILES,
    MAX_MAX_RECENT_FILES,
    MIN_MAX_RECENT_FILES,
)

TAB_ORDER = [
    "general",
    "editor_completion",
    "editor_diagnostics",
    "view_layout",
    "design_theme",
    "export",
    "shortcuts",
    "identity",
    "document_defaults",
    "document_types",
    "accessibility",
    "backup",
]

TAB_LABELS = {
    "general": "Allgemein",
    "editor_completion": "Editor Vervollständigung",
    "editor_diagnostics": "Editor Diagnostik",
    "view_layout": "Ansicht und Layout",
    "design_theme": "Design und Theme",
    "export": "Export",
    "shortcuts": "Shortcuts",
    "identity": "Identitaet und Copyright",
    "document_defaults": "Dokument Defaults",
    "document_types": "Dokumenttypen",
    "accessibility": "Bedienung und Accessibility",
    "backup": "Sicherheit und Backup",
}

PREFERENCE_SPECS = {
    # Allgemein
    "max_recent_files": {
        "tab": "general",
        "label": "Maximal zuletzt geoeffnete Dateien",
        "type": "int",
        "default": DEFAULT_MAX_RECENT_FILES,
        "min": MIN_MAX_RECENT_FILES,
        "max": MAX_MAX_RECENT_FILES,
    },
    "remember_dialog_dirs": {
        "tab": "general",
        "label": "Dialog-Ordner merken",
        "type": "bool",
        "default": True,
    },
    "start_with_last_file": {
        "tab": "general",
        "label": "Beim Start letzte Datei laden",
        "type": "bool",
        "default": False,
    },
    "computation_cache_lifetime": {
        "tab": "general",
        "label": "Lebensdauer des Berechnungs-Caches",
        "type": "enum",
        "default": "session",
        "values": ["session", "persistent"],
    },
    # Editor Versvollstaendigung
    "completion_auto_enabled": {
        "tab": "editor_completion",
        "label": "Auto-Completion Vorschlaege",
        "type": "bool",
        "default": True,
    },
    "completion_trigger_colon": {"tab": "editor_completion", "label": "Trigger Doppelpunkt", "type": "bool", "default": True},
    "completion_trigger_equals": {"tab": "editor_completion", "label": "Trigger Gleichheitszeichen", "type": "bool", "default": True},
    "completion_trigger_enter": {"tab": "editor_completion", "label": "Trigger Enter", "type": "bool", "default": True},
    "completion_context_sources": {
        "tab": "editor_completion",
        "label": "Completion-Kontextquellen",
        "type": "enum",
        "default": "smart",
        "values": ["smart", "all", "manual_only"],
    },
    "completion_popup_width_mode": {
        "tab": "editor_completion",
        "label": "Completion-Popup Breite",
        "type": "enum",
        "default": "wide",
        "values": ["compact", "normal", "wide"],
    },
    "option_value_language_style": {
        "tab": "editor_completion",
        "label": "Sprachstil fuer Options-Wert-Vorschlaege",
        "type": "enum",
        "default": "german",
        "values": ["german", "english"],
    },
    "option_value_show_abbreviations": {
        "tab": "editor_completion",
        "label": "Abkuerzungen in Options-Wert-Vorschlaegen anzeigen",
        "type": "bool",
        "default": False,
    },
    # Editor Diagnostik
    "diagnostics_live_enabled": {
        "tab": "editor_diagnostics",
        "label": "Live-Diagnostik aktiv",
        "type": "bool",
        "default": True,
    },
    "diagnostics_debounce_ms": {
        "tab": "editor_diagnostics",
        "label": "Diagnostik Debounce (ms)",
        "type": "int",
        "default": 350,
        "min": 100,
        "max": 3000,
    },
    "diagnostics_severity_threshold": {
        "tab": "editor_diagnostics",
        "label": "Diagnostik Schwellwert",
        "type": "enum",
        "default": "warning",
        "values": ["error", "warning", "info"],
    },
    "outline_visible_on_start": {
        "tab": "editor_diagnostics",
        "label": "Outline beim Start zeigen",
        "type": "bool",
        "default": True,
    },
    "outline_debounce_ms": {
        "tab": "editor_diagnostics",
        "label": "Outline Debounce (ms)",
        "type": "int",
        "default": 220,
        "min": 80,
        "max": 3000,
    },
    "syntax_warning_highlight_enabled": {
        "tab": "editor_diagnostics",
        "label": "Syntaxwarnungen hervorheben",
        "type": "bool",
        "default": True,
    },
    # Ansicht und Layout
    "startup_editor_view_mode": {
        "tab": "view_layout",
        "label": "Start Bereichsansicht",
        "type": "enum",
        "default": EDITOR_VIEW_BOTH,
        "values": ["preview_only", "both", "editor_only"],
        "live_apply": True,
    },
    "startup_fit_mode": {
        "tab": "view_layout",
        "label": "Start Fit-Modus",
        "type": "enum",
        "default": VIEW_FIT_WIDTH,
        "values": ["fit_width", "fit_page"],
        "live_apply": True,
    },
    "startup_layout_mode": {
        "tab": "view_layout",
        "label": "Start Layout",
        "type": "enum",
        "default": VIEW_LAYOUT_SINGLE,
        "values": ["single", "strip", "stack"],
        "live_apply": True,
    },
    "startup_split_ratio": {
        "tab": "view_layout",
        "label": "Start Split-Verhaeltnis",
        "type": "float",
        "default": 0.5,
        "min": 0.2,
        "max": 0.8,
    },
    "responsive_controls_wrap": {
        "tab": "view_layout",
        "label": "Responsive Control-Wrapping",
        "type": "bool",
        "default": True,
    },
    "preview_auto_refresh_on_tab_switch": {
        "tab": "view_layout",
        "label": "Vorschau bei Tabwechsel automatisch aktualisieren",
        "type": "bool",
        "default": False,
    },
    "preview_auto_refresh_on_edit_idle_enabled": {
        "tab": "view_layout",
        "label": "Vorschau nach Tipp-Pause automatisch aktualisieren",
        "type": "bool",
        "default": False,
    },
    "preview_auto_refresh_on_edit_idle_delay_ms": {
        "tab": "view_layout",
        "label": "Vorschau Verzoegerung nach Tipp-Pause (ms)",
        "type": "int",
        "default": 1200,
        "min": 200,
        "max": 10000,
    },
    # Schrift des Schreibbereichs (und aller Textfelder ohne eigene Schrift): Felder aus bw-gui
    **text_font_preference_entries(tab="view_layout"),
    "remember_window_geometry": {
        "tab": "view_layout",
        "label": "Fenstergeometrie merken",
        "type": "bool",
        "default": False,
    },
    # Design und Theme
    "default_theme_key": {
        "tab": "design_theme",
        "label": "Theme",
        "type": "enum",
        "default": DEFAULT_THEME,
        "values": list(THEME_ORDER),
        "live_apply": True,
    },
    "default_color_profile": {
        "tab": "design_theme",
        "label": "Farbprofil",
        "type": "enum",
        "default": DEFAULT_COLOR_PROFILE,
        "values": list(COLOR_PROFILE_ORDER),
        "live_apply": True,
    },
    "default_tint": {
        "tab": "design_theme",
        "label": "Flächen tönen",
        "type": "bool",
        "default": True,
        "live_apply": True,
    },
    # Klausuren werden meist schwarz-weiß gedruckt (siehe blattwerk/ui/design_defaults.py).
    "default_color_profile_exam": {
        "tab": "design_theme",
        "label": "Farbprofil für Klausuren",
        "type": "enum",
        "default": "bw",
        "values": list(COLOR_PROFILE_ORDER),
        "live_apply": True,
    },
    "default_tint_exam": {
        "tab": "design_theme",
        "label": "Flächen tönen in Klausuren",
        "type": "bool",
        "default": False,
        "live_apply": True,
    },
    "default_font_profile": {
        "tab": "design_theme",
        "label": "Schriftprofil",
        "type": "enum",
        "default": DEFAULT_FONT_PROFILE,
        "values": list(FONT_PROFILE_ORDER),
        "live_apply": True,
    },
    "default_font_size_profile": {
        "tab": "design_theme",
        "label": "Schriftgroessenprofil",
        "type": "enum",
        "default": DEFAULT_FONT_SIZE_PROFILE,
        "values": list(FONT_SIZE_PROFILE_ORDER),
        "live_apply": True,
    },
    "default_contrast_profile": {
        "tab": "design_theme",
        "label": "Druckprofil",
        "type": "enum",
        "default": CONTRAST_PROFILE_ORDER[0],
        "values": list(CONTRAST_PROFILE_ORDER),
        "live_apply": True,
    },
    "font_size_profile_per_tab": {
        "tab": "design_theme",
        "label": "Schriftgroesse pro Tab merken",
        "type": "bool",
        "default": True,
    },
    # Export
    "default_export_page_format_worksheet": {
        "tab": "export",
        "label": "Export Seitenformat (Arbeitsblatt)",
        "type": "enum",
        "default": DEFAULT_WORKSHEET_PAGE_FORMAT,
        "values": list(WORKSHEET_PAGE_FORMATS),
    },
    "default_export_page_format_presentation": {
        "tab": "export",
        "label": "Export Seitenformat (Praesentation)",
        "type": "enum",
        "default": DEFAULT_PRESENTATION_PAGE_FORMAT,
        "values": list(PRESENTATION_PAGE_FORMATS),
    },
    "default_black_screen_presentation": {
        "tab": "export",
        "label": "Black-Screen (Praesentation)",
        "hint": "Schwarze Folien: none = aus, before = vorher, after = nachher, both = vorher und nachher",
        "type": "enum",
        "default": "both",
        "values": ["none", "before", "after", "both"],
        "live_apply": True,
    },
    "default_presentation_handout": {
        "tab": "export",
        "label": "Folien pro Seite (Präsentations-PDF)",
        "hint": "; ".join(f"{option} = {handout_stage_description(option)}" for option in HANDOUT_OPTIONS)
        + ". Vorauswahl im Exportdialog, dort je Export änderbar.",
        "type": "enum",
        "default": str(HANDOUT_OFF),
        "values": [str(option) for option in HANDOUT_OPTIONS],
    },
    "default_export_format_worksheet": {
        "tab": "export",
        "label": "Export Dateiformat (Arbeitsblatt)",
        "type": "enum",
        "default": "pdf",
        "values": ["pdf", "html", "png", "pngzip"],
    },
    "default_export_format_presentation": {
        "tab": "export",
        "label": "Export Dateiformat (Praesentation)",
        "type": "enum",
        "default": "pptx",
        "values": ["pdf", "pptx", "png", "pngzip", "html"],
    },
    "default_export_mode": {
        "tab": "export",
        "label": "Export Modus",
        "type": "enum",
        "default": "worksheet",
        "values": ["worksheet", "solution", "both"],
    },
    "solution_suffix": {
        "tab": "export",
        "label": "Loesungs-Suffix",
        "type": "str",
        "default": "_loesung",
    },
    "pre_export_diagnostics_enabled": {
        "tab": "export",
        "label": "Pre-Export Diagnostik anzeigen",
        "type": "bool",
        "default": True,
    },
    "remember_export_dir": {
        "tab": "export",
        "label": "Export-Ordner merken",
        "type": "bool",
        "default": True,
    },
    "export_locked_target_policy": {
        "tab": "export",
        "label": "Gesperrte Zieldatei",
        "hint": "Zieldatei noch in einem anderen Programm geöffnet: error = sofort abbrechen, "
        "alternate_name = als „Name (neu)“ speichern",
        "type": "enum",
        "default": LOCK_POLICY_ERROR,
        "values": list(LOCK_POLICIES),
    },
    # Shortcuts
    "shortcuts_preview_group_enabled": {
        "tab": "shortcuts",
        "label": "Shortcut-Gruppe Vorschau aktiv",
        "type": "bool",
        "default": True,
    },
    "shortcuts_editor_group_enabled": {
        "tab": "shortcuts",
        "label": "Shortcut-Gruppe Editor aktiv",
        "type": "bool",
        "default": True,
    },
    "shortcuts_menu_hints_visible": {
        "tab": "shortcuts",
        "label": "Shortcut-Hinweise im Menue anzeigen",
        "type": "bool",
        "default": True,
    },
    # Allgemein neu
    "copyright_holder": {
        "tab": "identity",
        "label": "Copyright-Inhaber",
        "type": "str",
        "default": "",
    },
    "copyright_year_mode": {
        "tab": "identity",
        "label": "Copyright-Zeitraummodus",
        "type": "enum",
        "default": "current",
        "values": ["current", "fixed", "span"],
    },
    "copyright_year_fixed": {
        "tab": "identity",
        "label": "Copyright-Jahr (fix)",
        "type": "int",
        "default": 2026,
        "min": 1990,
        "max": 2100,
    },
    "default_document_author": {
        "tab": "identity",
        "label": "Dokumentautor Standard",
        "type": "str",
        "default": "",
    },
    "default_school_name": {
        "tab": "identity",
        "label": "Schulname Standard",
        "type": "str",
        "default": "",
    },
    "default_subject": {
        "tab": "identity",
        "label": "Fach Standard",
        "type": "str",
        "default": "",
    },
    "default_grade_level": {
        "tab": "identity",
        "label": "Klassenstufe Standard",
        "type": "str",
        "default": "",
    },
    "footer_extra_text": {
        "tab": "identity",
        "label": "Fusszeilen-Zusatztext",
        "type": "str",
        "default": "",
    },
    # Dokument Defaults
    "new_doc_title_prefix": {
        "tab": "document_defaults",
        "label": "Titel-Praefix neue Dokumente",
        "type": "str",
        "default": "",
    },
    "worksheet_label": {
        "tab": "document_defaults",
        "label": "Aufgabenblatt-Label",
        "type": "str",
        "default": "Aufgaben",
    },
    "solution_label": {
        "tab": "document_defaults",
        "label": "Loesungsblatt-Label",
        "type": "str",
        "default": "Loesung",
    },
    "language_variant": {
        "tab": "document_defaults",
        "label": "Sprachvariante",
        "type": "enum",
        "default": "de-DE",
        "values": ["de-DE", "de-AT", "de-CH"],
    },
    "date_format": {
        "tab": "document_defaults",
        "label": "Datumsformat",
        "type": "enum",
        "default": "DD.MM.YYYY",
        "values": ["DD.MM.YYYY", "YYYY-MM-DD"],
    },
    # Dokumenttypen
    "kurzentwurf_column_widths_text": {
        "tab": "document_types",
        "label": "Kurzentwurf Spaltengewichte",
        "type": "str",
        "default": DEFAULT_COLUMN_WEIGHTS_TEXT,
    },
    "kurzentwurf_show_document_header": {
        "tab": "document_types",
        "label": "Kurzentwurf Dokumentkopf anzeigen",
        "type": "bool",
        "default": False,
    },
    "kurzentwurf_body_font_size_pt": {
        "tab": "document_types",
        "label": "Kurzentwurf Schriftgroesse (pt)",
        "type": "float",
        "default": DEFAULT_BODY_FONT_SIZE_PT,
        "min": 8.0,
        "max": 16.0,
    },
    "kurzentwurf_page_margin_cm": {
        "tab": "document_types",
        "label": "Kurzentwurf Seitenrand (cm)",
        "type": "float",
        "default": DEFAULT_PAGE_MARGIN_CM,
        "min": 0.4,
        "max": 4.0,
    },
    "kurzentwurf_page_orientation_mode": {
        "tab": "document_types",
        "label": "Kurzentwurf Ausrichtung",
        "type": "enum",
        "default": DEFAULT_PAGE_ORIENTATION_MODE,
        "values": [PAGE_ORIENTATION_VERTICAL, PAGE_ORIENTATION_HORIZONTAL],
    },
    "kurzentwurf_phase_row_separator_mode": {
        "tab": "document_types",
        "label": "Kurzentwurf Segmenttrenner",
        "type": "enum",
        "default": DEFAULT_PHASE_ROW_SEPARATOR_MODE,
        "values": [PHASE_SEPARATOR_LINE, PHASE_SEPARATOR_SPACE],
    },
    "kurzentwurf_phase_row_spacing_px": {
        "tab": "document_types",
        "label": "Kurzentwurf Segmentabstand (px)",
        "type": "int",
        "default": DEFAULT_PHASE_ROW_SPACING_PX,
        "min": 0,
        "max": 40,
    },
    "kurzentwurf_s_marker_label": {
        "tab": "document_types",
        "label": "Kurzentwurf Label S>",
        "type": "str",
        "default": DEFAULT_S_MARKER_LABEL,
    },
    "kurzentwurf_ant_marker_label": {
        "tab": "document_types",
        "label": "Kurzentwurf Label ant<",
        "type": "str",
        "default": DEFAULT_ANT_MARKER_LABEL,
    },
    LETTER_LIST_PREFERENCE: {
        "tab": "document_types",
        "label": "Buchstabenliste (Kurzentwurf, Material)",
        "type": "enum",
        "default": DEFAULT_LETTER_LIST_STYLE,
        "values": list(LETTER_LIST_STYLES),
    },
    # Accessibility
    "tooltips_enabled": {
        "tab": "accessibility",
        "label": "Tooltips anzeigen",
        "type": "bool",
        "default": True,
    },
    "ui_scale_percent": {
        "tab": "accessibility",
        "label": "UI-Skalierung (Prozent)",
        "type": "int",
        "default": 100,
        "min": 90,
        "max": 130,
    },
    "reduce_motion": {
        "tab": "accessibility",
        "label": "Bewegungsreduktion",
        "type": "bool",
        "default": False,
    },
    "ui_density": {
        "tab": "accessibility",
        "label": "UI-Dichte",
        "type": "enum",
        "default": "comfort",
        "values": ["comfort", "compact"],
    },
    # Backup
    "backup_on_save": {
        "tab": "backup",
        "label": "Backup beim Speichern",
        "type": "bool",
        "default": False,
    },
    "backup_versions_keep": {
        "tab": "backup",
        "label": "Anzahl Backup-Versionen",
        "type": "int",
        "default": 3,
        "min": 1,
        "max": 50,
    },
}

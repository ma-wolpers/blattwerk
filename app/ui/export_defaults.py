"""Export-Vorgaben der GUI: erlaubte Formate, Modi und Seitenformate je Layoutfamilie.

Reine Normalisierungslogik ohne Tk; genutzt von den Export-Mixins und dem
Praesentations-/Arbeitsblatt-Exportdialog.
"""

from __future__ import annotations

from ..styles.blatt_styles import (
    DEFAULT_PRESENTATION_PAGE_FORMAT,
    DEFAULT_WORKSHEET_PAGE_FORMAT,
    PRESENTATION_PAGE_FORMATS,
    WORKSHEET_PAGE_FORMATS,
)
from ..core.presentation_handout import HANDOUT_OFF, HANDOUT_OPTIONS
from ..core.document_type_registry import (
    DOCUMENT_TYPE_PRESENTATION,
    DOCUMENT_TYPE_WORKSHEET,
    spec_for_type,
)


# Abgeleitet aus der Registry ("unterstützte Formate je Typ", keine Format-Registry).
_ALLOWED_WORKSHEET_EXPORT_FORMATS = set(spec_for_type(DOCUMENT_TYPE_WORKSHEET).export_formats)
_ALLOWED_PRESENTATION_EXPORT_FORMATS = set(spec_for_type(DOCUMENT_TYPE_PRESENTATION).export_formats)
_ALLOWED_LERNHILFEN_EXPORT_FORMATS = {"pdf", "png", "pngzip"}
_ALLOWED_EXPORT_MODES = {"worksheet", "solution", "both", "expectation", "overview"}
_ALLOWED_BLACK_SCREEN_MODES = {"none", "before", "after", "both"}
_ALLOWED_SECTION_SEPARATOR_MODES = {"dot", "arrow"}
# Aus dem Formatkatalog abgeleitet: Ein Format, das die Vorschau anbietet, darf der
# Export nie stillschweigend durch den Praeferenz-Fallback ersetzen.
_ALLOWED_WORKSHEET_PAGE_FORMATS = set(WORKSHEET_PAGE_FORMATS)
_ALLOWED_PRESENTATION_PAGE_FORMATS = set(PRESENTATION_PAGE_FORMATS)


def _normalize_choice(value, allowed_values, default):
    """Normalize string choices against an allow-list."""
    normalized = str(value or "").strip().lower()
    if normalized in allowed_values:
        return normalized
    return default


def _resolve_export_default_format(preferences, layout_family):
    """Return the preferred export format for the worksheet vs presentation layout family."""
    if layout_family == "presentation":
        preferred = preferences.get(
            "default_export_format_presentation",
            preferences.get("default_export_format", "pptx"),
        )
        return _normalize_choice(preferred, _ALLOWED_PRESENTATION_EXPORT_FORMATS, "pptx")

    preferred = preferences.get(
        "default_export_format_worksheet",
        preferences.get("default_export_format", "pdf"),
    )
    return _normalize_choice(preferred, _ALLOWED_WORKSHEET_EXPORT_FORMATS, "pdf")


def _resolve_export_default_handout(preferences) -> int:
    """Vorauswahl „Folien pro Seite“ im Präsentations-Export aus den Einstellungen.

    Die Einstellung `default_presentation_handout` speichert die Stufe als
    Text (Enum-Werte sind Strings); unbekannte Werte fallen auf
    `HANDOUT_OFF` zurück, damit eine alte oder handbearbeitete Konfiguration
    nie einen ungültigen Export auslöst.

    Example:
        >>> _resolve_export_default_handout({"default_presentation_handout": "2"})
        2
        >>> _resolve_export_default_handout({})
        1
    """
    allowed = {str(option) for option in HANDOUT_OPTIONS}
    return int(_normalize_choice(preferences.get("default_presentation_handout"), allowed, str(HANDOUT_OFF)))


def _resolve_export_default_page_format(preferences, layout_family):
    """Return the preferred page format for the worksheet vs presentation layout family."""
    if layout_family == "presentation":
        preferred = preferences.get(
            "default_export_page_format_presentation",
            preferences.get("default_export_page_format", DEFAULT_PRESENTATION_PAGE_FORMAT),
        )
        return _normalize_choice(preferred, _ALLOWED_PRESENTATION_PAGE_FORMATS, DEFAULT_PRESENTATION_PAGE_FORMAT)

    preferred = preferences.get(
        "default_export_page_format_worksheet",
        preferences.get("default_export_page_format", DEFAULT_WORKSHEET_PAGE_FORMAT),
    )
    return _normalize_choice(preferred, _ALLOWED_WORKSHEET_PAGE_FORMATS, DEFAULT_WORKSHEET_PAGE_FORMAT)

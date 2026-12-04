"""Menü „Ansicht“: Seitenansicht, Fensteraufteilung und die Vorschau-Optionen (BlattwerkApp-Mixin).

Jede Zeile mit einer Fenster-Taste entsteht über ``_intent_radio``/``_intent_command``
(``blatt_ui_menu_items.py``): Hinweis in Klammern und Aktion kommen aus derselben
Registry-Zeile wie die Taste. Was eine Vorschau-Option anbietet, fragen Menü und
Toolbar an derselben Stelle:

* Ansichten: ``document_type_registry.preview_variants`` (Beschriftung
  ``PREVIEW_VARIANT_LABELS``),
* Seitenformate: ``_visible_page_formats`` (Beschriftung aus dem Stil-Katalog, Taste
  über ``PAGE_FORMAT_INTENTS``),
* Black-Screen: Fähigkeit ``show_black_screen`` (``_preview_capability_active``).

Eine Auswahl, die für das aktive Dokument nichts anbietet, erscheint als graue Zeile
statt als leeres Untermenü. bw-gui hängt die Theme-Auswahl selbst an.
"""

from __future__ import annotations


from .blatt_shortcuts import PAGE_FORMAT_INTENTS
from .ui_constants import (
    EDITOR_VIEW_BOTH,
    EDITOR_VIEW_EDITOR_ONLY,
    EDITOR_VIEW_PREVIEW_ONLY,
    VIEW_FIT_PAGE,
    VIEW_FIT_WIDTH,
    VIEW_LAYOUT_SINGLE,
    VIEW_LAYOUT_STACK,
    VIEW_LAYOUT_STRIP,
)
from .ui_intents import UiIntent
from ..core.document_type_registry import PREVIEW_VARIANT_LABELS, coerce_preview_variant, preview_variants
from ..styles.blatt_styles import PRESENTATION_PAGE_FORMAT_LABELS, WORKSHEET_PAGE_FORMAT_LABELS
from ..styles.worksheet_design import CONTRAST_PROFILE_LABELS, CONTRAST_PROFILE_ORDER

_FIT_RADIOS = (
    (VIEW_FIT_WIDTH, "Seitenbreite", UiIntent.PREVIEW_FIT_WIDTH),
    (VIEW_FIT_PAGE, "Ganze Seite", UiIntent.PREVIEW_FIT_PAGE),
)
_LAYOUT_RADIOS = (
    (VIEW_LAYOUT_SINGLE, "Einzelseite", UiIntent.PREVIEW_LAYOUT_SINGLE),
    (VIEW_LAYOUT_STRIP, "Seiten nebeneinander", UiIntent.PREVIEW_LAYOUT_STRIP),
    (VIEW_LAYOUT_STACK, "Seiten untereinander", UiIntent.PREVIEW_LAYOUT_STACK),
)
_EDITOR_VIEW_RADIOS = (
    (EDITOR_VIEW_PREVIEW_ONLY, "Nur Vorschau", UiIntent.GLOBAL_VIEW_PREVIEW),
    (EDITOR_VIEW_BOTH, "Vorschau und Schreibbereich", UiIntent.GLOBAL_VIEW_BOTH),
    (EDITOR_VIEW_EDITOR_ONLY, "Nur Schreibbereich", UiIntent.GLOBAL_VIEW_EDITOR),
)
"""Radio-Gruppen: Wert, Menütext, Intention der Taste (Aktion und Hinweis kommen aus der Registry)."""

PAGE_FORMAT_LABELS = {**WORKSHEET_PAGE_FORMAT_LABELS, **PRESENTATION_PAGE_FORMAT_LABELS}
"""Beschriftung je Seitenformat (Arbeitsblatt- und Folienformate)."""

_SEPARATOR = {"type": "separator"}


def choice_submenu(label: str, rows: list[dict]) -> dict:
    """Untermenü *label* mit *rows*; ohne Zeilen eine graue Zeile mit demselben Text.

    bw-gui kennt kein ausgegrautes Untermenü; ein leeres würde aufklappen, ohne etwas
    anzubieten. Die graue Zeile sagt: hier gibt es für dieses Dokument nichts zu wählen.
    """
    if rows:
        return {"type": "submenu", "label": label, "items": rows}
    return {"type": "disabled", "label": label}


class BlattwerkAppMenuViewMixin:
    """Baut das Menü „Ansicht“ (BlattwerkApp-Mixin)."""

    def _menu_view_items(self):
        """Zeilen des Menüs „Ansicht“: Seitenansicht, Seitenanordnung, Fensteraufteilung, Vorschau, Lernhilfen."""
        groups = (
            (_FIT_RADIOS, self.preview_fit_mode_var.get()),
            (_LAYOUT_RADIOS, self.preview_layout_mode_var.get()),
            (_EDITOR_VIEW_RADIOS, self.editor_view_mode_var.get()),
        )
        items = []
        for radios, current in groups:
            items += [self._intent_radio(text, intent, current == value) for value, text, intent in radios]
            items.append(_SEPARATOR)
        return [
            *items,
            *self._menu_preview_items(),
            _SEPARATOR,
            self._intent_command("Lernhilfenansicht", UiIntent.GLOBAL_HELP_PREVIEW),
        ]

    def _menu_preview_items(self) -> list[dict]:
        """Der Vorschau-Block: Aktualisieren, Zoom, Ansicht, Seitenformat, Kontrast, Profile, Black-Screen.

        Dieselben Aktionen wie die Vorschau-Tasten, die nur bei Fokus in der Vorschau
        wirken; der Menüweg wirkt immer.
        """
        if self._preview_capability_active("show_black_screen"):
            black_screen = self._intent_command("Black-Screen vorher und nachher", UiIntent.PREVIEW_BLACK_BOTH)
        else:
            black_screen = {"type": "disabled", "label": "Black-Screen vorher und nachher"}
        return [
            self._intent_command("Vorschau aktualisieren", UiIntent.PREVIEW_REFRESH),
            self._intent_command("Vergrößern", UiIntent.PREVIEW_ZOOM_IN),
            self._intent_command("Verkleinern", UiIntent.PREVIEW_ZOOM_OUT),
            _SEPARATOR,
            choice_submenu(self._menu_label("Vorschau-Ansicht", UiIntent.PREVIEW_TOGGLE_MODE), self._menu_variant_rows()),
            choice_submenu("Seitenformat", self._menu_page_format_rows()),
            {"type": "submenu", "label": self._menu_label("Kontrast", UiIntent.PREVIEW_TOGGLE_CONTRAST), "items": self._menu_contrast_rows()},
            self._intent_command("Farbprofil wechseln", UiIntent.PREVIEW_CYCLE_DESIGN),
            self._intent_command("Schriftprofil wechseln", UiIntent.GLOBAL_CYCLE_FONT),
            black_screen,
        ]

    def _menu_variant_rows(self) -> list[dict]:
        """Radios der Vorschau-Ansichten des aktiven Typs; leer, wenn es nur eine gibt.

        Der Hinweis „(Tab)“ steht am Untermenü, weil die Taste durchschaltet statt
        eine Ansicht zu wählen.
        """
        document_type = getattr(self, "_current_preview_document_type", None)
        variants = preview_variants(document_type)
        if len(variants) < 2:
            return []
        current = coerce_preview_variant(document_type, self.preview_mode_var.get())
        return [
            {
                "type": "radio",
                "label": PREVIEW_VARIANT_LABELS[variant],
                "checked": variant == current,
                "command": lambda v=variant: self._set_preview_variant(v),
            }
            for variant in variants
        ]

    def _menu_page_format_rows(self) -> list[dict]:
        """Radios der wählbaren Seitenformate (``_visible_page_formats``), mit Taste, wo es eine gibt."""
        document_type = getattr(self, "_current_preview_document_type", None)
        current = self.preview_page_format_var.get()
        rows = []
        for page_format in self._visible_page_formats(document_type, self.preview_mode_var.get()):
            intent = PAGE_FORMAT_INTENTS.get(page_format)
            label = PAGE_FORMAT_LABELS[page_format]
            rows.append({
                "type": "radio",
                "label": self._menu_label(label, intent) if intent else label,
                "checked": page_format == current,
                "command": lambda f=page_format: self._set_page_format(f),
            })
        return rows

    def _menu_contrast_rows(self) -> list[dict]:
        """Radios der Kontrastprofile; „S“ schaltet weiter, daher steht die Taste am Untermenü."""
        current = self.preview_contrast_var.get()
        return [
            {
                "type": "radio",
                "label": CONTRAST_PROFILE_LABELS[profile],
                "checked": profile == current,
                "command": lambda p=profile: self._set_contrast_profile(p),
            }
            for profile in CONTRAST_PROFILE_ORDER
        ]

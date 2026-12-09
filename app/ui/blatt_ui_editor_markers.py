"""Schreibbereich: Formatierungs- und Kommentar-Aktionen für Taste und Menü (BlattwerkApp-Mixin).

Aus ``blatt_ui_editor_keys.py`` ausgelagert (300-Zeilen-Regel). Die Regeln selbst
stehen Tk-frei in ``editor_marker_shortcuts.py`` (``MARKER_KEY_ACTIONS``,
``apply_percent_marker``, ``apply_percent_at_caret``); hier steht nur die Anwendung
auf den Editor. Je Aktion gibt es **eine** Implementierung mit dem Schalter
``at_caret``:

* Taste (``at_caret=False``): ohne Auswahl wird das Zeichen normal getippt
  (Rückgabe ``False`` → Handler liefert ``None``).
* Menü „Bearbeiten“ (``at_caret=True``): wirkt immer. Ohne Auswahl fügt
  Formatieren das leere Paar ein, Kommentieren schaltet die Zeile des Cursors um.

GRENZE: Aus-/Einkommentieren über das Menü mit mehreren Cursorn geht nur, wenn
jeder Cursor etwas markiert hat; sonst Hinweis in der Statusleiste und keine
Änderung. Zwei Cursor in einer Zeile oder ein Cursor in einer markierten Zeile
ergäben überlappende Ganzzeilen-Änderungen.
"""

from __future__ import annotations

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.contracts.events import EventResult

from .blatt_ui_editor_multicursor import MATH_CROSSING_MESSAGE, BlattwerkAppEditorMultiCursorMixin
from .editor_marker_shortcuts import (
    MARKER_KEY_ACTION_BY_NAME,
    apply_percent_at_caret,
    apply_percent_marker,
    selection_crosses_math_boundary,
)
from .blatt_ui_editor_edits import editor_surface

MULTICURSOR_COMMENT_MESSAGE = (
    "Aus-/Einkommentieren über das Menü geht mit mehreren Cursorn nur, wenn jeder Cursor "
    "etwas markiert hat. Esc beendet die Mehrfach-Cursor."
)


def _is_multiline(first, last) -> bool:
    """Ob zwei Tk-Indizes (``"zeile.spalte"``) in verschiedenen Zeilen liegen."""
    return str(first).split(".")[0] != str(last).split(".")[0]


class BlattwerkAppEditorMarkersMixin(BlattwerkAppEditorMultiCursorMixin):
    """Formatieren und Aus-/Einkommentieren im Schreibbereich, für Taste und Menü."""

    _MARKER_CONTEXT_CHARS = 40

    # -- Einstiege: Taste und Menü ----------------------------------------------------

    def _on_editor_marker_key(self, _event, name):
        """Marker-Taste *name* (`MARKER_KEY_ACTIONS`): wirkt nur auf eine Auswahl.

        Liefert `None` ohne Auswahl, dann tippt der Text das Zeichen normal --
        so bleibt Tippen von `*`/`_`/`=`/`~`/`^`/`|`/`$`/`` ` `` außerhalb des
        dokumentierten "Text markieren, Taste drücken"-Ablaufs unverändert.
        """
        return EventResult.HANDLED if self._apply_editor_marker(name, at_caret=False) else None

    def _on_editor_marker_menu(self, name):
        """Menü „Bearbeiten → Formatieren“: wie die Taste, ohne Auswahl das leere Paar am Cursor."""
        self._apply_editor_marker(name, at_caret=True)

    def _on_editor_percent_key(self, _event=None):
        """`%` bei Auswahl: aus-/einkommentieren; ohne Auswahl `None` (normales Tippen)."""
        return EventResult.HANDLED if self._toggle_editor_comment(at_caret=False) else None

    def _on_editor_comment_menu(self):
        """Menü „Aus-/Einkommentieren“: wie `%`, ohne Auswahl die ganze Zeile des Cursors."""
        self._toggle_editor_comment(at_caret=True)

    def _editor_marker_applies(self, _event) -> bool:
        """Ob eine Marker-Taste zuständig ist; sonst bekommt der Multi-Cursor-Controller sie.

        Mit mehreren Cursorn nur, wenn mindestens eine Region etwas markiert hat --
        sonst tippt jeder Cursor das Zeichen. Ein ausgeführter Widget-Shortcut
        unterdrückt `on_key` auch bei `None` (bw-gui-Keyboard-Contract), deshalb
        reicht „nicht zuständig“ im Handler nicht.
        """
        return not self._editor_multicursor_active() or self._editor_multicursor_has_selection()

    # -- Die eine Implementierung je Aktion ----------------------------------------------

    def _apply_editor_marker(self, name, *, at_caret) -> bool:
        """Wendet die Formatierung *name* an; liefert, ob die Aktion zuständig war.

        Mit Auswahl: die Regel aus `MARKER_KEY_ACTIONS`; eine Auswahl, die eine
        `$...$`-Formelgrenze schneidet, wird abgelehnt (Statusleiste). Ohne Auswahl
        nur mit *at_caret*: das leere Paar am Cursor (Cursor in der Mitte), sonst
        `False`. Mit mehreren Cursorn je Region (`_apply_marker_to_regions`).
        """
        action = MARKER_KEY_ACTION_BY_NAME[name]

        def resolve(before, selected, after, first, last):
            return action.apply(before, selected, after, _is_multiline(first, last))

        if self._editor_multicursor_active():
            return self._apply_marker_to_regions(action.marker_char, resolve, at_caret=at_caret)

        context = self._editor_marker_context()
        if context is None:
            if not at_caret:
                return False
            insert = self.editor_widget.index("insert")
            before, _selected, after = self._editor_context_around(insert, insert)
            self._apply_editor_marker_edit(insert, insert, resolve(before, "", after, insert, insert))
            return True

        before, selected, after, sel_first, sel_last = context
        if self._editor_selection_crosses_math(sel_first, sel_last):
            self.status_var.set(MATH_CROSSING_MESSAGE)
            return True
        self._apply_editor_marker_edit(sel_first, sel_last, resolve(before, selected, after, sel_first, sel_last))
        return True

    def _toggle_editor_comment(self, *, at_caret) -> bool:
        """Aus-/Einkommentieren; liefert, ob die Aktion zuständig war.

        Mehrzeilig wird die Auswahl vorher auf ganze Zeilen erweitert
        (`_editor_full_line_selection`), damit jede berührte Zeile vollständig
        umgeschaltet wird. Eine Auswahl, die eine Formelgrenze schneidet, wird
        abgelehnt. Ohne Auswahl nur mit *at_caret*: die Zeile des Cursors
        (`apply_percent_at_caret`). Mehrere Cursor: siehe Modul-GRENZE.
        """
        if self._editor_multicursor_active():
            if at_caret and any(region.is_caret for region in self.editor_multicursor.regions):
                self.status_var.set(MULTICURSOR_COMMENT_MESSAGE)
                return True
            return self._apply_percent_to_regions()

        context = self._editor_marker_context()
        if context is None:
            if not at_caret:
                return False
            insert = self.editor_widget.index("insert")
            edit = apply_percent_at_caret(
                self.editor_widget.get("insert linestart", "insert"),
                self.editor_widget.get("insert", "insert lineend"),
            )
            self._apply_editor_marker_edit(insert, insert, edit)
            return True

        before, selected, after, sel_first, sel_last = context
        is_multiline = _is_multiline(sel_first, sel_last)
        if is_multiline:
            sel_first, sel_last = self._editor_full_line_selection(sel_first, sel_last)
            selected = self.editor_widget.get(sel_first, sel_last)
        if self._editor_selection_crosses_math(sel_first, sel_last):
            self.status_var.set(MATH_CROSSING_MESSAGE)
            return True

        edit = apply_percent_marker(before, selected, after, is_multiline=is_multiline)
        self._apply_editor_marker_edit(sel_first, sel_last, edit)
        return True

    def _apply_percent_to_regions(self) -> bool:
        """`%` bei mehreren Cursorn: je Auswahl wie mit einem Cursor, mehrzeilig auf ganze Zeilen erweitert."""
        return self._apply_marker_to_regions(
            "%",
            lambda before, selected, after, first, last: apply_percent_marker(before, selected, after, is_multiline=_is_multiline(first, last)),
            resolve_range=lambda first, last: self._editor_full_line_selection(first, last) if _is_multiline(first, last) else (first, last),
        )

    # -- Editor-Zugriff ---------------------------------------------------------------

    def _editor_marker_context(self):
        """Liefert `(before, selected, after)` um die aktuelle Selektion, plus die absoluten Zeichen-Offsets.

        Kontext ist auf `_MARKER_CONTEXT_CHARS` begrenzt -- für die
        Randlauf-Erkennung reicht ein kurzer Ausschnitt, das volle Dokument
        muss dafür nicht gelesen werden. Liefert `None`, wenn keine
        Selektion existiert.
        """
        if self.editor_widget is None:
            return None

        selection = self.editor_widget.tag_ranges("sel")
        if not selection:
            return None

        sel_first, sel_last = selection[0], selection[1]
        return (*self._editor_context_around(sel_first, sel_last), sel_first, sel_last)

    def _editor_context_around(self, sel_first, sel_last):
        """Liefert `(before, selected, after)` um einen Bereich (für die Randlauf-Erkennung)."""
        before = self.editor_widget.get(f"{sel_first} -{self._MARKER_CONTEXT_CHARS}c", sel_first)
        selected = self.editor_widget.get(sel_first, sel_last)
        after = self.editor_widget.get(sel_last, f"{sel_last} +{self._MARKER_CONTEXT_CHARS}c")
        return before, selected, after

    def _editor_selection_crosses_math(self, sel_first, sel_last) -> bool:
        """Prüft die Selektion gegen das GESAMTE Dokument auf eine Formelgrenzen-Überschneidung."""
        surface = editor_surface(self.editor_widget)
        return selection_crosses_math_boundary(surface.content(), surface.offset(sel_first), surface.offset(sel_last))

    def _apply_editor_marker_edit(self, sel_first, sel_last, edit) -> None:
        """Wendet ein `MarkerEdit` an: Text ersetzen, neue (innere) Selektion setzen, Editor-Zustand aktualisieren.

        Reihenfolge ist hier bewusst wichtig (Tk löst einen relativen
        Indexausdruck wie `"1.7 -1c"` bei JEDEM Aufruf frisch gegen den
        AKTUELLEN Textinhalt auf, nicht gegen den Zustand zum Zeitpunkt der
        String-Erzeugung):
        1. `replace_start`/`replace_end` werden VOR jeder Mutation zu
           konkreten `"zeile.spalte"`-Strings aufgelöst -- sie beziehen
           sich auf die ALTE Selektion, deren Zeilenlänge sich durch das
           gleich folgende Ersetzen ändert.
        2. `select_from`/`select_to` werden dagegen ERST NACH dem Ersetzen
           aufgelöst -- sie beziehen sich auf `edit.replacement`, dessen
           Länge von der alten Selektion abweichen kann (z. B.
           `*Welt*` -> `**Welt**`); vor dem Einfügen existiert dieser
           Text an der Zielposition schlicht noch nicht.
        Beide Fehler (zu früh bzw. zu spät aufgelöst) wurden beim Testen
        mit einem echten Tk-`Text`-Widget als reale Bugs gefunden.
        Ist die neue Auswahl leer (`select_start == select_end`), steht danach
        nur der Cursor dort.

        Die Änderung ist genau ein Rückgängig-Schritt (Taste wie Menü): ein
        `replace` zwischen zwei Trennmarken. Früher liefen `delete` und `insert`
        getrennt, ein Strg+Z ließ dann den Text ohne Auswahl und ohne Marker stehen.
        """
        replace_start = self.editor_widget.index(
            f"{sel_first} -{edit.strip_left}c" if edit.strip_left else sel_first
        )
        replace_end = self.editor_widget.index(
            f"{sel_last} +{edit.strip_right}c" if edit.strip_right else sel_last
        )

        # Ein Rückgängig-Schritt: `replace` statt delete+insert (Tk trennt sonst beide),
        # Trennmarken davor/danach, damit ein reines Einfügen (leere Auswahl) nicht mit
        # gerade Getipptem verschmilzt.
        self.editor_widget.edit_separator()
        self.editor_widget.replace(replace_start, replace_end, edit.replacement)
        self.editor_widget.edit_separator()

        select_from = self.editor_widget.index(f"{replace_start} +{edit.select_start}c")
        select_to = self.editor_widget.index(f"{replace_start} +{edit.select_end}c")
        self.editor_widget.tag_remove("sel", "1.0", "end")
        self.editor_widget.tag_add("sel", select_from, select_to)
        self.editor_widget.mark_set("insert", select_to)

        self.editor_widget.focus_set()
        self._queue_editor_highlighting(immediate=True)
        self._queue_editor_diagnostics(immediate=True)
        self._queue_editor_outline(immediate=True)

    def _editor_full_line_selection(self, sel_first, sel_last):
        """Erweitert eine mehrzeilige Auswahl auf ganze Zeilen (Zeilenanfang bis Zeilenende).

        Endet die Auswahl ganz am Anfang einer Zeile (Spalte 0, typisch beim
        zeilenweisen Markieren mit Shift+↓), gehört diese Zeile nicht dazu.
        Liefert konkrete ``"zeile.spalte"``-Indizes.
        """
        start = self.editor_widget.index(f"{sel_first} linestart")
        end_index = self.editor_widget.index(sel_last)
        if end_index.endswith(".0"):
            end_index = self.editor_widget.index(f"{end_index} -1c")
        return start, self.editor_widget.index(f"{end_index} lineend")

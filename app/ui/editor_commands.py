"""Befehle des Schreibbereichs: die eine Tabelle für Tasten, Menü „Bearbeiten“ und Übersicht.

Jede Zeile ist ein ``EditorCommand``. Daraus entstehen

* die Tastenbindung am Editor (``BlattwerkAppEditorKeysMixin._bind_editor_keys``),
  für jede Zeile mit ``on_key``;
* das Menü „Bearbeiten“ (``blatt_ui_menu_edit.py``), für jede Zeile mit ``on_menu``,
  gruppiert nach ``menu_group`` in der Reihenfolge von ``EDITOR_MENU_GROUPS``; der
  Hinweis in Klammern ist ``keys[0]``.
* die Kürzelübersicht im Menü „Shortcuts“ (``editor_overview_entries`` ->
  ``shortcut_overview.iter_overview_lines``), für jede Zeile mit Text.

Rückgängig, Wiederholen und die Zwischenablage gehören bw-guis Multi-Cursor-Controller
(``MULTICURSOR_COMMANDS``): Ihre Zeilen haben kein ``on_key`` (bw-gui bindet die Tasten
selbst), nehmen die Tasten aus bw-guis Tabelle und laufen im Menü über
``MultiCursorController.invoke``. Die Formatierungs-Tasten kommen aus
``editor_marker_shortcuts.MARKER_KEY_ACTIONS``.

Tk-frei: Die Tabelle hält nur Verweise auf die Methoden der App.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.contracts.key_spec import KeySpec
from bw_gui.contracts.multicursor_commands import MULTICURSOR_COMMANDS

from .editor_marker_shortcuts import COMMENT_KEY, COMMENT_LABEL, MARKER_KEY_ACTIONS
from .shortcut_overview import OverviewEntry

EDITOR_MENU_BLOCKS = (("history",), ("clipboard",), ("search",), ("comment", "format"), ("insert",))
"""Aufbau des Menüs „Bearbeiten“: Blöcke in dieser Reihenfolge, getrennt durch
Trennlinien; jeder Block reiht seine Gruppen aneinander. ``"format"`` wird das
Untermenü „Formatieren“ (``blatt_ui_menu_edit.py``)."""

EDITOR_MENU_GROUPS = tuple(group for block in EDITOR_MENU_BLOCKS for group in block)
"""Alle Gruppen in Menüreihenfolge (abgeleitet aus ``EDITOR_MENU_BLOCKS``)."""

MULTICURSOR_COMMAND_LABELS = {
    "undo": "Rückgängig",
    "redo": "Wiederholen",
    "cut": "Ausschneiden",
    "copy": "Kopieren",
    "paste": "Einfügen",
    "select_all": "Alles auswählen",
}
"""Beschriftungen der bw-gui-Befehle (die Tabelle in bw-gui hat bewusst keine Texte)."""

_MULTICURSOR_MENU_GROUPS = {"undo": "history", "redo": "history"}
"""Alle übrigen bw-gui-Befehle stehen im Block ``"clipboard"``."""


@dataclass(frozen=True)
class EditorCommand:
    """Ein Befehl des Schreibbereichs.

    Attributes:
        binding_id: ID ohne Präfix; gebunden wird ``editor.<binding_id>``.
        keys: Tastenalternativen (eine ``KeySpec`` wird zum 1-Tupel); ``keys[0]`` ist
            der Hinweis im Menü.
        on_key: Tastenhandler ``(event) -> EventResult | None``; ``None`` als
            Rückgabe lässt die Taste durch (z. B. Marker ohne Auswahl wird getippt).
            ``on_key=None``: Die Taste bindet bw-gui selbst (Multi-Cursor-Befehle).
        label: Text im Menü; leer = nicht im Menü.
        on_menu: Aktion ohne Event für das Menü; wirkt immer (anders als ``on_key``).
        menu_group: Block im Menü (``EDITOR_MENU_GROUPS``).
        applies_when: Bedingung der Tastenbindung (``WidgetShortcutBinder``).
        overview_label: Text in der Kürzelübersicht, wenn die Zeile kein ``label`` hat
            (z. B. Wort löschen); sonst steht dort ``label``.
        overview_group: ``binding_id`` der Zeile, mit der diese Taste in der Übersicht
            eine Zeile teilt („Strg+Rücktaste/Entf“); die Folgezeile hat kein Label.
    """

    binding_id: str
    keys: tuple[KeySpec, ...]
    on_key: Callable[[object], object] | None
    label: str = ""
    on_menu: Callable[[], object] | None = None
    menu_group: str = ""
    applies_when: Callable[[object], bool] | None = None
    overview_label: str = ""
    overview_group: str = ""

    def __post_init__(self) -> None:
        """Normalisiert ``keys`` zu einem Tupel und prüft die Menü-Felder auf Vollständigkeit."""
        keys = (self.keys,) if isinstance(self.keys, KeySpec) else tuple(self.keys)
        object.__setattr__(self, "keys", keys)
        if self.on_menu is not None and (not self.label or self.menu_group not in EDITOR_MENU_GROUPS):
            raise ValueError(f"Menübefehl {self.binding_id!r} braucht label und eine Gruppe aus EDITOR_MENU_GROUPS")

    @property
    def primary_key(self) -> KeySpec:
        """Die erste Taste: der Hinweis im Menü."""
        return self.keys[0]


def build_editor_commands(app) -> tuple[EditorCommand, ...]:
    """Baut die Befehlstabelle des Schreibbereichs für *app* (BlattwerkApp oder Test-Stand-in).

    Reihenfolge: erst die bw-gui-Befehle, dann die Editor-Tasten. Die Reihenfolge der
    Menüeinträge ergibt sich je Block aus dieser Reihenfolge.
    """
    _k = KeySpec.parse
    commands = [
        EditorCommand(
            f"multicursor.{command.name}", command.keys, None,
            label=MULTICURSOR_COMMAND_LABELS[command.name],
            on_menu=lambda name=command.name: app.editor_multicursor.invoke(name),
            menu_group=_MULTICURSOR_MENU_GROUPS.get(command.name, "clipboard"),
        )
        for command in MULTICURSOR_COMMANDS
    ]
    commands += [
        EditorCommand(
            "completion.trigger", _k("Ctrl+Space"), app._on_editor_completion_trigger,
            label="Vorschläge anzeigen", on_menu=app._on_editor_completion_trigger, menu_group="insert",
        ),
        # Ctrl+":" -- früher <Control-colon> plus <Control-Shift-period>; auf deutscher und
        # US-Belegung *ist* ":" Shift+".", eine logische Spec deckt beides ab.
        EditorCommand(
            "insert_triple_pair", _k("Ctrl+:"), app._on_editor_insert_triple_pair,
            label="Blockpaar ::: ::: einfügen", on_menu=app._on_editor_insert_triple_pair, menu_group="insert",
        ),
        EditorCommand("escape", _k("Escape (tolerate: Shift)"), app._on_editor_escape),
        EditorCommand("completion.tab", _k("Tab"), app._on_editor_tab, applies_when=app._editor_single_cursor_applies),
        EditorCommand("completion.up", _k("Up"), app._on_editor_completion_move_up, applies_when=app._editor_single_cursor_applies),
        EditorCommand("completion.down", _k("Down"), app._on_editor_completion_move_down, applies_when=app._editor_single_cursor_applies),
        EditorCommand("completion.enter", _k("Enter"), app._on_editor_completion_enter, applies_when=app._editor_single_cursor_applies),
        EditorCommand(
            "completion.reject_newline", (_k("Ctrl+Enter (tolerate: Shift)"), _k("Shift+Enter")),
            app._on_editor_completion_reject_and_newline, applies_when=app._editor_single_cursor_applies,
        ),
        EditorCommand(
            "delete_word_before", _k("Ctrl+Backspace (tolerate: Shift)"), app._on_editor_delete_word_before,
            overview_label="Wort davor / danach löschen",
        ),
        EditorCommand(
            "delete_word_after", _k("Ctrl+Delete (tolerate: Shift)"), app._on_editor_delete_word_after,
            overview_group="delete_word_before",
        ),
        EditorCommand("find", _k("Ctrl+F"), app._toggle_editor_find_bar, label="Suchen", on_menu=app._toggle_editor_find_bar, menu_group="search"),
        EditorCommand("replace", _k("Ctrl+H"), app._toggle_editor_replace_bar, label="Ersetzen", on_menu=app._toggle_editor_replace_bar, menu_group="search"),
        EditorCommand(
            "multicursor.add_above", _k("Ctrl+Alt+Up"), app._on_editor_add_cursor_above,
            overview_label="Cursor darüber / darunter hinzufügen",
        ),
        EditorCommand(
            "multicursor.add_below", _k("Ctrl+Alt+Down"), app._on_editor_add_cursor_below,
            overview_group="multicursor.add_above",
        ),
        EditorCommand(
            "marker.percent", KeySpec.char(COMMENT_KEY), app._on_editor_percent_key,
            label=COMMENT_LABEL, on_menu=app._on_editor_comment_menu, menu_group="comment",
            applies_when=app._editor_marker_applies,
        ),
    ]
    commands += [
        EditorCommand(
            f"marker.{action.name}", KeySpec.char(action.marker_char),
            lambda event, name=action.name: app._on_editor_marker_key(event, name),
            label=action.label, on_menu=lambda name=action.name: app._on_editor_marker_menu(name),
            menu_group="format", applies_when=app._editor_marker_applies,
        )
        for action in MARKER_KEY_ACTIONS
    ]
    return tuple(commands)


def editor_overview_entries(commands) -> tuple[OverviewEntry, ...]:
    """Adapter für die Kürzelübersicht: jede Zeile mit Label, Übersichtslabel oder Übersichtsgruppe.

    Gezeigt werden alle Tasten einer Zeile (Alternativen wie Strg+Y/Strg+Shift+Z).
    Zeilen ohne Text (Tab, Pfeile, Enter im Vorschlagsfenster, Esc) bleiben draußen:
    Sie wirken nur in einer Lage, die die Übersicht nicht beschreibt.

    Args:
        commands: Die Befehle (``build_editor_commands``), ggf. schon gefiltert.
    """
    return tuple(
        OverviewEntry(command.overview_group or command.binding_id, command.keys, command.overview_label or command.label)
        for command in commands
        if command.label or command.overview_label or command.overview_group
    )

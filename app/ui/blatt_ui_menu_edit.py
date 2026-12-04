"""Menü „Bearbeiten“ und das Ausgrauen der editorabhängigen Menüs (BlattwerkApp-Mixin).

„Bearbeiten“ entsteht vollständig aus der Befehlstabelle des Schreibbereichs
(``editor_commands.build_editor_commands``): jede Zeile mit ``on_menu``, in Blöcken
nach ``EDITOR_MENU_BLOCKS``, die Gruppe ``"format"`` als Untermenü „Formatieren“. Der
Hinweis in Klammern ist die erste Taste der Zeile (``compose_menu_label``) und folgt
der Einstellung „Shortcut-Hinweise im Menü anzeigen“ (``_menu_hint``).

„Bearbeiten“ und „Einfügen“ wirken auf den Schreibbereich. Solange er nicht benutzbar
ist (nur Vorschau sichtbar oder kein Dokument geladen), zeigen beide Menüs ihre
Einträge ausgegraut (``_editor_dependent_menu``); die Prüfung ``_editor_menu_enabled``
gibt es nur hier.
"""

from __future__ import annotations

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.shortcuts import compose_menu_label

from .editor_commands import EDITOR_MENU_BLOCKS
from .ui_constants import EDITOR_DOCUMENT_LOADED, EDITOR_VIEW_PREVIEW_ONLY

FORMAT_MENU_LABEL = "Formatieren"


def greyed_menu_items(items: list[dict]) -> list[dict]:
    """Dieselben Menüzeilen, aber nicht auslösbar (pure Funktion).

    * Trennlinien bleiben.
    * Untermenüs bleiben aufklappbar, ihre Einträge werden ausgegraut: bw-gui kennt
      kein ausgegrautes Untermenü, und eine ``"disabled"``-Zeile verlöre das ▸.
    * Jede andere Zeile wird ``{"type": "disabled", "label": …}``. Befehl,
      Kennbuchstabe und Beschreibung entfallen: bw-gui lehnt einen Kennbuchstaben
      an einer ausgegrauten Zeile ab und zeigt dort keine Beschreibung.
    """
    greyed = []
    for item in items:
        kind = item.get("type", "command")
        if kind == "separator":
            greyed.append(item)
        elif kind == "submenu":
            greyed.append({"type": "submenu", "label": item["label"], "items": greyed_menu_items(list(item.get("items", [])))})
        else:
            greyed.append({"type": "disabled", "label": item["label"]})
    return greyed


class BlattwerkAppMenuEditMixin:
    """Baut das Menü „Bearbeiten“ und graut editorabhängige Menüs aus."""

    def _editor_menu_enabled(self) -> bool:
        """Ob der Schreibbereich für Menübefehle benutzbar ist (die eine Prüfung für „Bearbeiten“ und „Einfügen“).

        Benutzbar heißt: der Editor existiert, die Ansicht ist nicht „Nur Vorschau“
        und ein Dokument ist geladen (``EDITOR_DOCUMENT_LOADED``).
        """
        return (
            getattr(self, "editor_widget", None) is not None
            and self.editor_view_mode_var.get() != EDITOR_VIEW_PREVIEW_ONLY
            and getattr(self, "_editor_document_state", None) == EDITOR_DOCUMENT_LOADED
        )

    def _editor_dependent_menu(self, items: list[dict]) -> list[dict]:
        """Gibt *items* unverändert zurück, solange der Schreibbereich benutzbar ist, sonst ausgegraut."""
        return items if self._editor_menu_enabled() else greyed_menu_items(items)

    def _run_editor_menu_action(self, action) -> None:
        """Führt eine Menüaktion des Schreibbereichs aus, mit dem Fokus im Editor.

        Das Menü hat den Fokus beim Klick schon abgezogen. Der Editor bekommt ihn
        **vor** der Aktion zurück, damit Aktionen, die den Fokus selbst setzen (z. B.
        die Suchleiste), ihn behalten.
        """
        self.editor_widget.focus_set()
        action()

    def _editor_command_hint(self, command):
        """Taste neben einem Befehl im Menü, oder ``None``.

        Kein Hinweis, wenn die Shortcut-Hinweise ausgeschaltet sind (``_menu_hint``)
        oder die Editor-Tasten in den Einstellungen abgeschaltet und daher nicht
        gebunden sind (``shortcuts_editor_group_enabled``). Die Tasten der bw-gui-Befehle
        (``on_key is None``) sind immer gebunden.
        """
        preferences = getattr(self, "user_preferences", {})
        if command.on_key is not None and not bool(preferences.get("shortcuts_editor_group_enabled", True)):
            return None
        return self._menu_hint(command.primary_key)

    def _menu_edit_items(self) -> list[dict]:
        """Baut die Zeilen des Menüs „Bearbeiten“ aus der Befehlstabelle.

        Blöcke nach ``EDITOR_MENU_BLOCKS``, getrennt durch Trennlinien; leere Blöcke
        entfallen. Die Gruppe ``"format"`` wird das Untermenü „Formatieren“.
        """
        items = []
        for block in EDITOR_MENU_BLOCKS:
            rows = [row for group in block for row in self._menu_edit_group_rows(group)]
            if not rows:
                continue
            if items:
                items.append({"type": "separator"})
            items.extend(rows)
        return items

    def _menu_edit_group_rows(self, group: str) -> list[dict]:
        """Die Menüzeilen einer Gruppe in Tabellenreihenfolge; ``"format"`` als ein Untermenü."""
        rows = [
            {
                "type": "command",
                "label": compose_menu_label(command.label, self._editor_command_hint(command)),
                "command": lambda action=command.on_menu: self._run_editor_menu_action(action),
            }
            for command in self._editor_commands()
            if command.on_menu is not None and command.menu_group == group
        ]
        if group == "format" and rows:
            return [{"type": "submenu", "label": FORMAT_MENU_LABEL, "items": rows}]
        return rows

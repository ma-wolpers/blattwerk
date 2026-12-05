"""Menümodell der Hauptansicht: Datei-, Extras- und Kürzel-Einträge plus die Registry-Helfer (BlattwerkApp-Mixin).

Menüzeilen, die eine Fenster-Taste haben, bauen ``_intent_command``/``_intent_radio``:
Text-Hinweis und Aktion kommen aus derselben Zeile der Registry
(``blatt_shortcuts.build_preview_keybinding_registry``), die die Taste bindet. Das
Menü „Ansicht“ steht in ``blatt_ui_menu_view.py``, „Bearbeiten“ in
``blatt_ui_menu_edit.py``."""

from __future__ import annotations

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.menu import MenuItem as SharedMenuItem
from bw_gui.shortcuts import compose_menu_label

import dataclasses

from .editor_commands import editor_overview_entries
from .shortcut_overview import iter_overview_lines, registry_overview_entries
from .ui_intents import UiIntent

_MENU_ITEM_FIELDS = frozenset(field.name for field in dataclasses.fields(SharedMenuItem))
"""Erlaubte Schlüssel einer Menü-Dict-Zeile: genau die Felder von bw-guis `MenuItem`."""

EDITOR_OVERVIEW_HEADING = "Schreibbereich (Formatieren/Kommentieren: erst markieren)"
"""Überschrift der Editor-Tasten im Menü „Shortcuts“; der Zusatz erklärt, warum `*` oder `%` ohne Markierung getippt werden."""


class BlattwerkAppMenuItemsMixin:
    """Menümodell der Hauptansicht: Datei-, Ansicht-, Extras- und Kürzel-Einträge (BlattwerkApp-Mixin)."""

    def _to_shared_menu_items(self, items: list[dict]):
        """Wandelt die Dict-Zeilen der Menüs in bw-gui-`MenuItem`s um.

        Generisch über die Felder von `MenuItem`: Ein neues bw-gui-Feld (wie
        `mnemonic`) braucht hier keine Nacharbeit. `type` fehlt -> `"command"`,
        Untermenüs werden rekursiv umgewandelt. Ein unbekannter Schlüssel ist ein
        Tippfehler und löst `KeyError` aus, statt still zu verschwinden.
        """

        converted = []
        for item in items:
            unknown = set(item) - _MENU_ITEM_FIELDS
            if unknown:
                raise KeyError(f"Unbekannte Menü-Schlüssel {sorted(unknown)} in {item.get('label')!r}")
            fields = {"type": "command", **item}
            if fields["type"] == "submenu":
                fields["items"] = self._to_shared_menu_items(list(fields.get("items", [])))
            converted.append(SharedMenuItem(**fields))
        return tuple(converted)

    def _refresh_custom_menu_model(self):
            """Refresh hook used by persistence when recent files change."""

            menu_bar = getattr(self, "_menu_bar", None)
            if menu_bar is not None:
                menu_bar.build()

    def _menu_shortcuts_items(self):
        """Zeilen des Menüs „Shortcuts“: Fenster-Tasten, dann die Tasten des Schreibbereichs.

        Beide Teile entstehen aus den Tabellen, die die Tasten binden
        (``shortcut_overview``). Ein Teil fehlt, wenn seine Tasten nicht gebunden sind
        (``_window_shortcuts_enabled``; Editor-Tasten über ``_editor_command_keys_bound``,
        die bw-gui-Tasten Rückgängig/Zwischenablage bleiben). Sind Menü-Hinweise
        abgeschaltet, ist das Menü leer.
        """
        window_lines, editor_lines = [], []
        if self._menu_hints_visible():
            if self._window_shortcuts_enabled():
                window_lines = list(iter_overview_lines(registry_overview_entries(self.keybinding_registry.all())))
            bound = [command for command in self._editor_commands() if self._editor_command_keys_bound(command)]
            editor_lines = list(iter_overview_lines(editor_overview_entries(bound)))
        rows = [{"type": "disabled", "label": line} for line in window_lines]
        if editor_lines:
            if rows:
                rows.append({"type": "separator"})
            rows.append({"type": "disabled", "label": EDITOR_OVERVIEW_HEADING})
            rows += [{"type": "disabled", "label": line} for line in editor_lines]
        return rows or [{"type": "disabled", "label": "(leer)"}]

    def _editor_keys_enabled(self) -> bool:
        """Ob die Tasten des Schreibbereichs gebunden sind (Einstellung „Editor-Kürzel“).

        Die eine Prüfung für ``_build_editor_panel`` (bindet sonst nichts) und für
        Menühinweise und Übersicht (``_editor_command_keys_bound``).
        """
        preferences = getattr(self, "user_preferences", {})
        return bool(preferences.get("shortcuts_editor_group_enabled", True))

    def _editor_command_keys_bound(self, command) -> bool:
        """Ob die Tasten von *command* wirken: bw-gui-Befehle (``on_key is None``) immer, sonst nach ``_editor_keys_enabled``."""
        return command.on_key is None or self._editor_keys_enabled()
    def _menu_hints_visible(self) -> bool:
        """Ob Menüs Tastenkürzel zeigen (Einstellung „Shortcut-Hinweise im Menü anzeigen“).

        Die eine Prüfung für das Menü „Shortcuts“ und für die Hinweise in Klammern
        hinter Menüeinträgen (``_menu_hint``).
        """
        preferences = getattr(self, "user_preferences", {})
        return bool(preferences.get("shortcuts_menu_hints_visible", True))

    def _menu_hint(self, shortcut):
        """Die Taste, die ein Menüeintrag in Klammern zeigt, oder ``None``, wenn Hinweise aus sind.

        Args:
            shortcut: ``KeySpec`` (oder ``None``) aus der Tabelle, die die Taste auch bindet.

        Returns:
            *shortcut* bzw. ``None``; das Ergebnis geht an ``compose_menu_label``.
        """
        return shortcut if self._menu_hints_visible() else None

    def _window_shortcuts_enabled(self) -> bool:
        """Ob die Fenster-Tasten der Registry gebunden sind (Einstellung „Vorschau-Kürzel“).

        Die eine Prüfung für ``_bind_shortcuts`` (bindet sonst gar nichts) und für die
        Hinweise in Klammern (``_menu_label``): Ein Menü verspricht keine Taste, die
        nicht wirkt.
        """
        preferences = getattr(self, "user_preferences", {})
        return bool(preferences.get("shortcuts_preview_group_enabled", True))

    def _menu_label(self, text: str, intent: str) -> str:
        """Menütext mit der Taste der Registry-Zeile zu *intent* in Klammern („Exportieren… (Strg+E)“).

        Die Taste kommt aus derselben Zeile, die sie bindet
        (``keybinding_registry.shortcut_for_intent``). Kein Hinweis, wenn die
        Fenster-Tasten aus sind oder Menü-Hinweise abgeschaltet sind (``_menu_hint``).

        Args:
            text: Sichtbarer Menütext ohne Taste.
            intent: ``UiIntent`` der Registry-Zeile.
        """
        shortcut = self.keybinding_registry.shortcut_for_intent(intent) if self._window_shortcuts_enabled() else None
        return compose_menu_label(text, self._menu_hint(shortcut))

    def _intent_handler(self, intent: str):
        """Die Aktion der Registry-Zeile zu *intent*: Menü und Taste lösen dasselbe aus.

        Raises:
            KeyError: Keine Zeile mit Aktion für *intent* (Tippfehler im Menü), statt
                einen Menüpunkt ohne Wirkung zu bauen.
        """
        for definition in self.keybinding_registry.bindings_for_intent(intent):
            if definition.handler is not None:
                return definition.handler
        raise KeyError(f"Keine Registry-Aktion für {intent!r}")

    def _intent_command(self, text: str, intent: str) -> dict:
        """Menüzeile, deren Text-Hinweis und Aktion aus der Registry-Zeile zu *intent* kommen."""
        return {"type": "command", "label": self._menu_label(text, intent), "command": self._intent_handler(intent)}

    def _intent_radio(self, text: str, intent: str, checked: bool) -> dict:
        """Radio-Zeile wie ``_intent_command``; *checked* sagt, ob die Option gerade gilt."""
        return {"type": "radio", "label": self._menu_label(text, intent), "checked": checked, "command": self._intent_handler(intent)}

    def _menu_file_items(self):
        """Zeilen des Menüs „Datei“.

        „Einstellungen“ und „Beenden“ hängt bw-gui selbst an (``BwBaseWindow``); die
        einzelnen Seiten der Einstellungen sind Tabs im Dialog.
        """
        recent_items = [
            {"type": "command", "label": file_path, "command": (lambda p=file_path: self._open_recent_file(p))}
            for file_path in self.recent_files
        ] or [{"type": "disabled", "label": "(leer)"}]
        return [
            self._intent_command("Neues Dokument…", UiIntent.GLOBAL_NEW_FILE),
            self._intent_command("Markdown öffnen…", UiIntent.GLOBAL_OPEN_FILE_CTRL),
            self._intent_command("Speichern unter…", UiIntent.GLOBAL_SAVE_AS),
            self._intent_command("Exportieren…", UiIntent.GLOBAL_EXPORT),
            {"type": "submenu", "label": "Zuletzt geöffnet", "items": recent_items},
        ]

    def _menu_extras_items(self):
        """Zeilen des Menüs „Extras“ (mit dem Debug-Overlay, früher unter Datei › Einstellungen)."""
        return [
            {
                "type": "command",
                "label": "Markdown-Tabellen in Blattwerk-Tabellen umwandeln",
                "command": self._convert_markdown_tables_in_active_tab,
            },
            {"type": "separator"},
            {
                "type": "checkbox",
                "label": self._menu_label("Shortcut-Debug-Overlay", UiIntent.GLOBAL_DEBUG_OVERLAY),
                "checked": bool(self.shortcut_debug_enabled_var.get()),
                "command": self._intent_handler(UiIntent.GLOBAL_DEBUG_OVERLAY),
            },
            {"type": "separator"},
            {"type": "command", "label": "Dokumentation…", "command": self.open_help_docs_dialog},
        ]

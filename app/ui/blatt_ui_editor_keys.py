"""Schreibbereich: Tastenbindung, Completion-Abgleich beim Tippen, Wortlöschen (BlattwerkApp-Mixin).

Aus ``blatt_ui_editor.py`` ausgelagert (300-Zeilen-Regel); Tasten über den bw-gui-Keyboard-Contract.
Welche Taste was tut, steht in der einen Tabelle ``editor_commands.build_editor_commands``;
Formatieren und Kommentieren liegen in ``blatt_ui_editor_markers.py``."""

from __future__ import annotations

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.contracts import Key
from bw_gui.contracts.events import EventResult
from bw_gui.runtime import WidgetShortcutBinder

from .blatt_ui_editor_markers import BlattwerkAppEditorMarkersMixin
from .editor_commands import build_editor_commands
from .ui_constants import EDITOR_DOCUMENT_LOADED


class BlattwerkAppEditorKeysMixin(BlattwerkAppEditorMarkersMixin):
    """Schreibbereich: Tastenbindung, Completion-Abgleich beim Tippen, Wortlöschen (BlattwerkApp-Mixin)."""

    def _editor_commands(self):
        """Die Befehlstabelle des Schreibbereichs (``build_editor_commands``), einmal je App gebaut."""
        commands = getattr(self, "_editor_command_table", None)
        if commands is None:
            commands = build_editor_commands(self)
            self._editor_command_table = commands
        return commands

    def _bind_editor_keys(self):
        """Bind the editor shortcuts on a ``WidgetShortcutBinder`` of the editor (before Text class bindings).

        Every row of ``_editor_commands()`` with an ``on_key`` handler is bound as
        ``editor.<binding_id>``; rows without one (undo, clipboard) are bound by
        bw-gui's multi-cursor controller itself. Every definition is active while
        the editor itself has text focus. A handler returning ``None`` lets the key
        reach the Text class binding (e.g. ↑ moves the cursor while no completion is
        open, a marker key without selection is typed). Modifiers are exact;
        Shift+Tab therefore no longer needs a no-op binding to keep Tab's completion
        accept from firing. Ctrl+Shift+Enter keeps rejecting the completion like
        Ctrl+Enter (formerly Tk picked either binding).
        """
        keys = WidgetShortcutBinder(self.editor_widget)
        for command in self._editor_commands():
            if command.on_key is None:
                continue
            keys.bind(
                command.keys, command.on_key, binding_id=f"editor.{command.binding_id}",
                intent=f"editor.{command.binding_id}", allow_when_text_input=True,
                applies_when=command.applies_when,
            )
        self._editor_keys = keys

    def _editor_single_cursor_applies(self, _event) -> bool:
        """Ob eine Completion-Taste (Tab, ↑/↓, Enter …) zuständig ist: nur mit einem Cursor.

        Mit mehreren Cursorn bekommt der Multi-Cursor-Controller die Taste. Ein
        ausgeführter Widget-Shortcut unterdrückt `on_key` auch dann, wenn er `None`
        liefert (bw-gui-Keyboard-Contract), deshalb reicht „nicht zuständig“ im Handler nicht.
        """
        return not self._editor_multicursor_active()

    _EDITOR_ARROWS = frozenset({Key.UP, Key.DOWN, Key.LEFT, Key.RIGHT})

    def _on_editor_key_after(self, event=None):
        """Keeps the completion popup in sync after a key reached the editor (``on_key(phase="after")``).

        Runs after the Text class binding inserted or deleted text, and only for keys
        no editor shortcut consumed (formerly ``<KeyRelease>``, which also fired after
        consumed keys -- e.g. after accepting a suggestion with Enter it reopened the
        list beside the explicit chaining rule). Lock and modifier keys (``Key.OTHER``
        without text) are ignored, the typed character comes from ``KeyEvent.text``.
        """

        if self.editor_widget is None or event is None:
            return

        if event.key is Key.ESCAPE:
            return

        if event.key is Key.OTHER and event.text is None:
            return

        if event.text in {".", ":"} and self._is_editor_completion_visible():
            return

        if event.key in self._EDITOR_ARROWS:
            self._queue_editor_block_pair_highlight()
            return

        preferences = getattr(self, "user_preferences", {})
        if not bool(preferences.get("completion_auto_enabled", True)):
            self._queue_editor_block_pair_highlight()
            return

        trigger_chars = {"_", " ", "!"}
        if bool(preferences.get("completion_trigger_colon", True)):
            trigger_chars.add(":")
        if bool(preferences.get("completion_trigger_equals", True)):
            trigger_chars.add("=")

        trigger_keys = {Key.BACKSPACE}
        if bool(preferences.get("completion_trigger_enter", True)):
            trigger_keys.add(Key.ENTER)

        should_trigger = event.key in trigger_keys or bool(
            event.text and (event.text.isalnum() or event.text in trigger_chars)
        )

        if should_trigger:
            self._open_editor_completion(auto=True)
        else:
            self._close_editor_completion()

        self._queue_editor_block_pair_highlight()

    def _on_editor_insert_triple_pair(self, _event=None):
        """Inserts `::: :::` and opens completion at center cursor position."""

        if self.editor_widget is None:
            return EventResult.HANDLED

        insert_index = self.editor_widget.index("insert")
        self.editor_widget.insert(insert_index, "::: :::")
        self.editor_widget.mark_set("insert", f"{insert_index}+3c")
        self.editor_widget.focus_set()
        self._queue_editor_highlighting(immediate=True)
        self._queue_editor_diagnostics(immediate=True)
        self._queue_editor_outline(immediate=True)
        self._open_editor_completion(auto=False)
        return EventResult.HANDLED

    def _on_editor_escape(self, _event=None):
        """Escape: first ends multi-cursor mode, then closes completion and leaves the editor."""

        if self.editor_multicursor is not None and self.editor_multicursor.handle_escape():
            return EventResult.HANDLED
        self._close_editor_completion()
        if self.root is not None and bool(self.root.winfo_exists()):
            self.root.focus_set()
        return EventResult.HANDLED

    def _on_editor_tab(self, _event=None):
        """Applies selected completion on tab when popup is visible."""

        if self._editor_completion_items:
            return self._on_editor_completion_accept()
        return None

    def _on_editor_delete_word_before(self, _event=None):
        """Deletes the word (or whitespace token) before the cursor (Ctrl+Backspace)."""

        if self._editor_multicursor_active():
            return self._delete_word_at_regions(self._editor_word_length_before, forward=False)

        chars_to_delete = self._editor_word_length_before(self.editor_widget.index("insert"))
        if chars_to_delete > 0:
            self.editor_widget.delete(f"insert -{chars_to_delete}c", "insert")
        return EventResult.HANDLED

    def _editor_word_length_before(self, cursor_pos):
        """Characters Ctrl+Backspace removes at *cursor_pos* (the line break at a line start)."""

        line, col = map(int, cursor_pos.split("."))

        if col == 0:
            return 1 if line > 1 else 0

        text_before = self.editor_widget.get(f"{line}.0", cursor_pos)
        pos = len(text_before)

        while pos > 0 and text_before[pos - 1] in " \t":
            pos -= 1
        if pos > 0:
            if text_before[pos - 1].isalnum() or text_before[pos - 1] == "_":
                while pos > 0 and (text_before[pos - 1].isalnum() or text_before[pos - 1] == "_"):
                    pos -= 1
            else:
                while pos > 0 and not text_before[pos - 1].isalnum() and text_before[pos - 1] not in " \t_":
                    pos -= 1

        return len(text_before) - pos

    def _on_editor_delete_word_after(self, _event=None):
        """Deletes the word (or whitespace token) after the cursor (Ctrl+Delete)."""

        if self._editor_multicursor_active():
            return self._delete_word_at_regions(self._editor_word_length_after, forward=True)

        chars_to_delete = self._editor_word_length_after(self.editor_widget.index("insert"))
        if chars_to_delete > 0:
            self.editor_widget.delete("insert", f"insert +{chars_to_delete}c")
        return EventResult.HANDLED

    def _editor_word_length_after(self, cursor_pos):
        """Characters Ctrl+Delete removes at *cursor_pos* (the line break at a line end)."""

        line_end = self.editor_widget.index(f"{cursor_pos} lineend")

        if self.editor_widget.compare(cursor_pos, "==", line_end):
            return 1

        text_after = self.editor_widget.get(cursor_pos, line_end)
        pos = 0

        while pos < len(text_after) and text_after[pos] in " \t":
            pos += 1
        if pos < len(text_after):
            if text_after[pos].isalnum() or text_after[pos] == "_":
                while pos < len(text_after) and (text_after[pos].isalnum() or text_after[pos] == "_"):
                    pos += 1
            else:
                while pos < len(text_after) and not text_after[pos].isalnum() and text_after[pos] not in " \t_":
                    pos += 1

        return pos

    def _on_editor_mouse_click(self, _event=None):
        """Closes completion popup when user clicks in editor.

        Returns ``HANDLED`` while no document is loaded, which stops Tk's
        built-in Text class binding for <Button-1> from running -- that
        binding unconditionally moves keyboard focus into the widget
        regardless of its `-state` (verified empirically: state="disabled"
        and takefocus=0 alone do not prevent click-to-focus). Without this
        guard, clicking the disabled editor would still focus it and make
        it the "text input focused" target for the global shortcut gating
        of the window binder (bw-gui text-input contract), silently blocking shortcuts
        like open-file ('o') and open-recent ('z').
        """

        if self._editor_document_state != EDITOR_DOCUMENT_LOADED:
            return EventResult.HANDLED

        self._close_editor_completion()
        if hasattr(self, "root"):
            self.root.after_idle(self._refresh_editor_block_pair_highlight)

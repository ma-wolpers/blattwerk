"""Editor completion mixin: open the suggestion list, take a suggestion, close it.

Ausgelagert aus `blatt_ui_editor.py` (300-Zeilen-Konvention), zweites von drei
Completion-Modulen. Die Liste selbst (Fenster, Zeilen, Erklärungsspalte, Maus,
Farben, Overlay-Anmeldung) ist bw-guis `SuggestionPopup`
(`SUGGESTION_POPUP_CONTRACT.md`); sie ist auch die einzige Auskunft über
„offen“ (`self._editor_completion.visible`). Hier steht, was Blattwerk dazugibt:
welche Vorschläge in welcher Reihenfolge erscheinen, was eine Übernahme in den
Text schreibt und was die Tasten aus `editor_commands.py` auslösen.
Kontext-Erkennung lebt in `blatt_ui_editor_completion_context.py`,
nutzungsbasiertes Ranking in `blatt_ui_editor_completion_ranking.py` -- dieses
Modul ruft beide über `self.` auf, ohne sie zu importieren (gemeinsame
Mixin-Komposition in `blatt_ui.py`).
"""

from __future__ import annotations

from dataclasses import dataclass

from bw_gui.contracts.events import EventResult
from bw_gui.widgets import Suggestion, SuggestionPopup, caret_rect

from ..core.insert_placeholders import resolve_insert_placeholders


@dataclass(frozen=True)
class CompletionChoice:
    """Wert einer Listenzeile: der Kandidat aus der Kontext-Erkennung und die Textstelle, die er ersetzt."""

    candidate: dict
    replace_start: str
    replace_end: str


class BlattwerkAppEditorCompletionPopupMixin:
    """Vorschlagsliste des Schreibbereichs: öffnen, navigieren, übernehmen, schließen."""

    def _create_editor_completion(self) -> SuggestionPopup:
        """Die eine Liste des Fensters; bis zum ersten Vorschlag entsteht kein Tk-Fenster."""

        return SuggestionPopup(self.root, self._insert_editor_completion)

    def _on_editor_completion_trigger(self, _event=None):
        """Opens completion suggestions manually via Ctrl+Space."""

        self._open_editor_completion(auto=False)
        return EventResult.HANDLED

    def _on_editor_completion_move_up(self, _event=None):
        """Moves completion selection up when popup is visible."""

        return EventResult.HANDLED if self._editor_completion.move(-1) else None

    def _on_editor_completion_move_down(self, _event=None):
        """Moves completion selection down when popup is visible."""

        return EventResult.HANDLED if self._editor_completion.move(1) else None

    def _on_editor_completion_accept(self, _event=None):
        """Enter and Tab: take the marked suggestion; without an open list the key stays with the text."""

        return EventResult.HANDLED if self._editor_completion.accept() else None

    def _on_editor_completion_reject_and_newline(self, _event=None):
        """Closes any open completion popup and inserts a plain newline (Ctrl+Enter / Shift+Enter).

        Both modifiers previously fell through to the unmodified `<Return>`
        binding (no more specific binding existed), so they accepted the
        open suggestion just like plain Enter -- exactly the opposite of
        "reject". Explicitly bound so the more specific pattern wins.
        """

        self._close_editor_completion()
        self.editor_widget.insert("insert", "\n")
        self.editor_widget.see("insert")
        self._queue_editor_highlighting(immediate=True)
        self._queue_editor_diagnostics(immediate=True)
        self._queue_editor_outline(immediate=True)
        return EventResult.HANDLED

    def _open_editor_completion(self, auto: bool):
        """Shows the suggestions for the caret position; closes the list if there are none."""

        if self.editor_widget is None or self._editor_multicursor_active():
            return

        # Erwartungstypen zuerst: eigener, enger Kontext (blatt_ui_editor_completion_points.py).
        context = self._collect_expectation_kind_completion_context(auto=auto) or self._collect_editor_completion_context(
            auto=auto
        )
        near = caret_rect(self.editor_widget)
        if context is None or near is None:
            self._close_editor_completion()
            return

        preferences = getattr(self, "user_preferences", {})
        self._editor_completion.show(
            (
                self._editor_suggestion(candidate, context["replace_start"], context["replace_end"])
                for candidate in self._ranked_editor_completions(context)
            ),
            near,
            width=preferences.get("completion_popup_width_mode", "wide"),
        )

    def _ranked_editor_completions(self, context: dict) -> list[dict]:
        """Candidates of *context*, block types and option values in the learned order."""

        suggestions = context.get("suggestions") or []
        kind = context.get("kind")
        if kind == "block_type":
            return self._rank_block_type_suggestions(suggestions)
        if kind == "option_value":
            meta = context["meta"]
            return self._rank_option_value_suggestions(
                suggestions, block_type=meta["block_type"], option_key=meta["option_key"]
            )
        return suggestions

    @staticmethod
    def _editor_suggestion(candidate: dict, replace_start: str, replace_end: str) -> Suggestion:
        """One list row for *candidate*: its label and, if it carries a `"detail"`, the explanation beside the list."""

        detail = candidate.get("detail") or {}
        texts = (detail.get("description"), detail.get("value_hint"))
        return Suggestion(
            candidate["label"],
            CompletionChoice(candidate, replace_start, replace_end),
            detail_title=detail.get("title") or "",
            detail_text="\n\n".join(text for text in texts if text),
        )

    def _insert_editor_completion(self, suggestion: Suggestion) -> None:
        """Writes the taken suggestion into the text; the list has already closed itself.

        After an option key such as `rows=` it opens again with that key's values.
        """

        choice: CompletionChoice = suggestion.value
        self._record_editor_completion_usage(choice.candidate)

        insert_text, cursor_offset = self._resolve_completion_insert(choice.candidate)
        if insert_text is None or cursor_offset is None:
            return

        self.editor_widget.delete(choice.replace_start, choice.replace_end)
        self.editor_widget.insert(choice.replace_start, insert_text)
        self.editor_widget.mark_set("insert", f"{choice.replace_start}+{cursor_offset}c")
        self.editor_widget.focus_set()
        self._queue_editor_highlighting(immediate=True)
        self._queue_editor_diagnostics(immediate=True)
        self._queue_editor_outline(immediate=True)
        if self._should_chain_completion_after_accept(choice.candidate, insert_text):
            self._open_editor_completion(auto=True)

    @staticmethod
    def _should_chain_completion_after_accept(candidate: dict, insert_text: str) -> bool:
        """Returns True when accepting `candidate` should immediately reopen completion for the next token.

        Konkret: nach Übernahme eines `block_option`-Kandidaten, dessen
        eingefügter Text auf `=` endet (z. B. `rows=`), sollen sofort die
        passenden Wert-Vorschläge nachgeladen werden -- genau das Verhalten,
        das auch beim echten Tippen von `key=` automatisch auftritt
        (siehe `docs/nutzer/NUTZERHANDBUCH.md`, Abschnitt 11).
        """
        kind = str(candidate.get("kind") or "").strip().lower()
        return kind == "block_option" and insert_text.endswith("=")

    @staticmethod
    def _resolve_completion_insert(candidate):
        """Returns insert text plus target cursor offset after insertion (rules: `resolve_insert_placeholders`)."""

        if not isinstance(candidate, dict):
            return None, None

        raw_insert_text = candidate.get("insert_text")
        if raw_insert_text is None:
            return None, None

        return resolve_insert_placeholders(raw_insert_text)

    def _close_editor_completion(self):
        """Closes the suggestion list; does nothing if it is closed."""

        self._editor_completion.hide()

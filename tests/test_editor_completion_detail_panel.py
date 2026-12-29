"""Which explanation the suggestion list shows for a candidate (`_editor_suggestion`).

That the column follows the arrow keys, a click and the mouse, and disappears where there
is nothing to explain, belongs to bw-gui's `SuggestionPopup`
(`bw-gui/tests/test_suggestion_popup.py`); the way through Blattwerk's main window is in
`test_editor_completion_behavior_tk.py`.
"""

from __future__ import annotations

from blattwerk.ui.blatt_ui_editor_completion_popup import BlattwerkAppEditorCompletionPopupMixin, CompletionChoice

_DETAIL_WITH_HINT = {"title": "mode", "description": "Steuert das Ausgabeverhalten.", "value_hint": "Standard: worksheet"}
_DETAIL_WITHOUT_HINT = {"title": "Bestimmen", "description": "Den Wert ermitteln.", "value_hint": None}


def _row(candidate):
    return BlattwerkAppEditorCompletionPopupMixin._editor_suggestion(candidate, "1.3", "1.5")


def test_row_shows_title_description_and_value_hint():
    row = _row({"label": "mode", "detail": _DETAIL_WITH_HINT})

    assert (row.label, row.detail_title) == ("mode", "mode")
    assert row.detail_text == "Steuert das Ausgabeverhalten.\n\nStandard: worksheet"


def test_row_omits_value_hint_line_when_none():
    assert _row({"label": "Bestimmen", "detail": _DETAIL_WITHOUT_HINT}).detail_text == "Den Wert ermitteln."


def test_value_hint_alone_has_no_empty_lines_above():
    assert _row({"label": "x", "detail": {"title": "x", "value_hint": "Standard: 3"}}).detail_text == "Standard: 3"


def test_row_without_detail_explains_nothing():
    # Kandidaten ohne Datenquelle haben "detail": None oder den Schlüssel gar nicht.
    for candidate in ({"label": "rows", "detail": None}, {"label": "rows", "insert_text": "rows="}):
        row = _row(candidate)
        assert (row.detail_title, row.detail_text) == ("", "")


def test_row_knows_the_candidate_and_what_it_replaces():
    candidate = {"label": "rows", "insert_text": "rows="}

    assert _row(candidate).value == CompletionChoice(candidate, "1.3", "1.5")

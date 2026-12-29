"""Rechtsklick in der Diagnoseliste öffnet bw-guis Kontextmenü (echtes Hauptfenster, erfundene Meldungen)."""

from __future__ import annotations

import tkinter as tk

import pytest

from bw_gui.runtime import overlay_state, topmost_window
from bw_gui.testing.keys import press_key

from app_window_support import app  # noqa: F401  (fixture)
from blattwerk.ui.ui_constants import EDITOR_VIEW_BOTH


@pytest.fixture
def tree(app, monkeypatch):
    """Diagnoseliste mit einem Fehler und einer Warnung; ohne echte Fokusprüfung des Menüs."""
    monkeypatch.setattr("bw_gui.menu._menu_focus.MenuFocusWatch._schedule_check", lambda _self: None)
    app._set_editor_view_mode(EDITOR_VIEW_BOTH)
    app._set_editor_diagnostics([
        {"line": 1, "code": "BL004", "severity": "error", "message": "erfunden", "identity": None},
        {"line": 1, "code": "OP002", "severity": "warning", "message": "erfunden", "identity": "ident-1"},
    ])
    app.root.update()
    yield app.editor_diagnostics_listbox
    app._set_editor_diagnostics([])


def _right_click(tree, row_id):
    x, y, _width, height = tree.bbox(row_id)
    point = {"x": x + 5, "y": y + height // 2}
    tree.event_generate("<ButtonPress-3>", **point)
    tree.event_generate("<ButtonRelease-3>", **point)
    tree.update()


def _texts(widget):
    own = [str(widget.cget("text"))] if widget.winfo_class() in {"Label", "TLabel"} else []
    return own + [text for child in widget.winfo_children() for text in _texts(child)]


def test_right_click_on_a_warning_marks_the_row_and_offers_both_actions(app, tree):
    _right_click(tree, "row-1")
    popup = topmost_window(app.root)
    assert overlay_state(app.root).menu_open and tree.selection() == ("row-1",)
    texts = _texts(popup)
    assert "Als gelesen markieren" in texts and "Alle in diesem Dokument wieder anzeigen" in texts
    assert not [child for child in tree.winfo_children() if isinstance(child, tk.Menu)]
    press_key(app.root, "Escape")
    app.root.update()
    assert not overlay_state(app.root).menu_open and topmost_window(app.root) is None


def test_right_click_on_an_error_offers_only_the_reset_and_leaves_the_selection(app, tree):
    before = tree.selection()
    _right_click(tree, "row-0")
    texts = _texts(topmost_window(app.root))
    assert "Als gelesen markieren" not in texts and "Alle in diesem Dokument wieder anzeigen" in texts
    assert tree.selection() == before
    press_key(app.root, "Escape")

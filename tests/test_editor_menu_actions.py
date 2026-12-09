"""Menü „Bearbeiten“ im echten Editor: Formatieren und Kommentieren mit und ohne Auswahl (echtes Tk).

Die Regeln selbst testen `test_editor_marker_shortcuts.py` und
`test_editor_percent_comment.py`; hier steht, dass der Menüweg sie am Editor
richtig anwendet -- mit einem und mit mehreren Cursorn. Nur synthetische Dokumente.
"""

from __future__ import annotations

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.testing.keys import press_key

from app.ui.blatt_ui_editor_completion_popup import BlattwerkAppEditorCompletionPopupMixin
from app.ui.blatt_ui_editor_markers import MULTICURSOR_COMMENT_MESSAGE
from app.ui.blatt_ui_editor_multicursor import MATH_CROSSING_MESSAGE, MULTICURSOR_OVERLAP_MESSAGE
from editor_state_support import _RealEditor, _write, no_real_dialogs, tk_root  # noqa: F401  (fixtures)

CTRL = 0x4
BUTTON1 = 0x100


class _Editor(_RealEditor, BlattwerkAppEditorCompletionPopupMixin):
    """Stand-in mit echtem Controller und echten Editor-Tasten."""

    def __init__(self, root):
        super().__init__(root)
        self._attach_editor_multicursor()
        self._editor_completion_items = []
        self._editor_save_after_id = None
        self._editor_save_delay_ms = 600000
        self._bind_editor_keys()

    def _toggle_editor_find_bar(self, _event=None):
        pass

    def _toggle_editor_replace_bar(self, _event=None):
        pass

    def _queue_editor_auto_preview_refresh(self):
        pass

    def _save_editor_content(self):
        pass


def _open(root, tmp_path, content):
    app = _Editor(root)
    app._load_editor_content(_write(tmp_path, "doc.abw", content))
    root.update()
    return app


def _value(app):
    return app.editor_widget.get("1.0", "end-1c")


def _with_cursor(app):
    """Text mit dem Cursor als ``|`` (nur für einen Cursor)."""
    text = app.editor_widget
    return text.get("1.0", "insert") + "|" + text.get("insert", "end-1c")


def _ctrl_click(app, index):
    text = app.editor_widget
    x, y, _w, height = text.bbox(index)
    text.event_generate("<ButtonPress-1>", x=x + 1, y=y + height // 2, state=CTRL)
    text.event_generate("<ButtonRelease-1>", x=x + 1, y=y + height // 2, state=CTRL | BUTTON1)
    text.update()


def test_format_menu_without_selection_inserts_the_empty_pair(tmp_path, tk_root):
    app = _open(tk_root, tmp_path, "ab cd\n")
    app.editor_widget.mark_set("insert", "1.3")
    app._on_editor_marker_menu("star")
    assert _with_cursor(app) == "ab *|*cd\n"
    app._on_editor_marker_menu("caret")
    assert _with_cursor(app) == "ab *^{|}*cd\n"


def test_format_menu_with_selection_acts_like_the_key(tmp_path, tk_root):
    menu = _open(tk_root, tmp_path, "ab cd\n")
    menu.editor_widget.tag_add("sel", "1.0", "1.2")
    menu._on_editor_marker_menu("star")
    key = _open(tk_root, tmp_path, "ab cd\n")
    key.editor_widget.tag_add("sel", "1.0", "1.2")
    press_key(key.editor_widget, "asterisk", char="*")
    assert _value(menu) == _value(key) == "*ab* cd\n"


def test_format_menu_refuses_a_selection_crossing_a_formula(tmp_path, tk_root):
    app = _open(tk_root, tmp_path, "a $x$ b\n")
    app.editor_widget.tag_add("sel", "1.0", "1.3")
    app._on_editor_marker_menu("star")
    assert _value(app) == "a $x$ b\n" and app.status_var.get() == MATH_CROSSING_MESSAGE


def test_comment_menu_without_selection_toggles_only_the_current_line(tmp_path, tk_root):
    app = _open(tk_root, tmp_path, "eins\n  zwei\ndrei\n")
    app.editor_widget.mark_set("insert", "2.4")
    app._on_editor_comment_menu()
    assert _with_cursor(app) == "eins\n  %%zw|ei%%\ndrei\n"
    app._on_editor_comment_menu()
    assert _with_cursor(app) == "eins\n  zw|ei\ndrei\n"


def test_format_menu_with_several_carets_is_one_undo_step(tmp_path, tk_root):
    app = _open(tk_root, tmp_path, "aaa\nbbb\n")
    app.editor_widget.mark_set("insert", "1.1")
    _ctrl_click(app, "2.1")
    assert app._editor_multicursor_active()
    app._on_editor_marker_menu("star")
    assert _value(app) == "a**aa\nb**bb\n"
    assert [(r.start, r.end) for r in app.editor_multicursor.regions] == [(2, 2), (8, 8)]
    press_key(app.editor_widget, "z", state=CTRL)
    assert _value(app) == "aaa\nbbb\n"


def test_format_menu_refuses_carets_too_close_together(tmp_path, tk_root):
    app = _open(tk_root, tmp_path, "a***b\n")
    app.editor_widget.mark_set("insert", "1.2")
    _ctrl_click(app, "1.3")
    assert app._editor_multicursor_active()
    app._on_editor_marker_menu("star")
    assert _value(app) == "a***b\n" and app.status_var.get() == MULTICURSOR_OVERLAP_MESSAGE


def test_comment_menu_with_a_caret_among_several_cursors_changes_nothing(tmp_path, tk_root):
    app = _open(tk_root, tmp_path, "aaa\nbbb\n")
    app.editor_widget.mark_set("insert", "1.1")
    _ctrl_click(app, "2.1")
    app._on_editor_comment_menu()
    assert _value(app) == "aaa\nbbb\n" and app.status_var.get() == MULTICURSOR_COMMENT_MESSAGE


def test_every_key_row_is_bound_on_the_editor(tmp_path, tk_root):
    app = _open(tk_root, tmp_path, "a\n")
    bound = {entry[0].binding_id for entry in app._editor_keys._entries}
    assert bound == {f"editor.{command.binding_id}" for command in app._editor_commands() if command.on_key is not None}


def test_one_undo_step_reverts_a_marker_key_and_a_menu_action(tmp_path, tk_root):
    """Ein Strg+Z nimmt Formatieren und Kommentieren mit einem Cursor ganz zurück (Taste und Menü)."""
    app = _open(tk_root, tmp_path, "ab cd\n")
    app.editor_widget.tag_add("sel", "1.0", "1.2")
    press_key(app.editor_widget, "asterisk", char="*")
    assert _value(app) == "*ab* cd\n"
    press_key(app.editor_widget, "z", state=CTRL)
    assert _value(app) == "ab cd\n"

    app.editor_widget.mark_set("insert", "1.3")
    app._on_editor_marker_menu("caret")
    assert _value(app) == "ab ^{}cd\n"
    press_key(app.editor_widget, "z", state=CTRL)
    assert _value(app) == "ab cd\n"

    app._on_editor_comment_menu()
    assert _value(app) == "%%ab cd%%\n"
    press_key(app.editor_widget, "z", state=CTRL)
    assert _value(app) == "ab cd\n"


def test_menu_pair_after_typing_is_its_own_undo_step(tmp_path, tk_root):
    """Ein leeres Paar direkt nach dem Tippen verschmilzt nicht mit dem Getippten."""
    app = _open(tk_root, tmp_path, "ab\n")
    app.editor_widget.mark_set("insert", "1.2")
    app.editor_widget.insert("insert", "x")  # wie Tks Klassenbindung beim Tippen
    app._on_editor_marker_menu("star")
    assert _value(app) == "abx**\n"
    press_key(app.editor_widget, "z", state=CTRL)
    assert _value(app) == "abx\n"

"""Charakterisierung: die Vorschlagsliste des Schreibbereichs, wie der Nutzer sie erlebt (echtes Hauptfenster).

Geprüft wird nur, was von außen zu sehen ist: Tasten laufen durch die bw-gui-Dispatcher,
die Liste wird über den Overlay-Stack gefunden (``topmost_window``), das Ergebnis steht im
Text. Kein Test kennt Felder oder Methoden der Liste; ihr Innenleben darf sich ändern,
diese Aussagen nicht. Nur synthetische Dokumente.
"""

from __future__ import annotations

import tkinter as tk

import pytest

from bw_gui.runtime import overlay_state, topmost_window
from bw_gui.testing.keys import press_key

from app_window_support import app  # noqa: F401  (fixture)
from blattwerk.core.completion_catalogs import get_completion_block_types
from blattwerk.ui.ui_constants import EDITOR_VIEW_BOTH, EDITOR_VIEW_PREVIEW_ONLY
from blattwerk.ui.ui_theme import get_theme

SHIFT, CONTROL, ALT = 0x0001, 0x0004, 0x20000


def _descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from _descendants(child)


class _Editor:
    """Der Schreibbereich aus Sicht des Nutzers: tippen, Tasten drücken, die offene Liste ansehen."""

    def __init__(self, app):
        self.app, self.root, self.text = app, app.root, app.editor_widget

    def press(self, keysym, *, char="", state=0):
        return press_key(self.text, keysym, char=char, state=state)

    def type(self, text):
        """Tippt: das Zeichen steht im Text, danach sieht der Schreibbereich die Taste."""
        for char in text:
            self.text.insert("insert", char)
            self.press({" ": "space", ":": "colon", "=": "equal"}.get(char, char), char=char)

    def caret_at(self, index):
        self.text.mark_set("insert", index)

    @property
    def content(self):
        return self.text.get("1.0", "end-1c")

    # -- die Liste ---------------------------------------------------------------
    @property
    def popup(self):
        """Das Fenster der offenen Liste oder ``None``."""
        self.root.update()
        return topmost_window(self.root)

    @property
    def listbox(self):
        return next(w for w in _descendants(self.popup) if isinstance(w, tk.Listbox))

    @property
    def labels(self):
        return list(self.listbox.get(0, "end")) if self.popup is not None else []

    @property
    def marked(self):
        return [self.listbox.get(index) for index in self.listbox.curselection()]

    @property
    def explanation(self):
        """Die sichtbaren Texte neben der Liste."""
        labels = [w for w in _descendants(self.popup) if w.winfo_class() in {"Label", "TLabel"} and w.winfo_ismapped()]
        return [str(label.cget("text")) for label in labels]

    def _point_of(self, label):
        """Punkt der Zeile *label* in der Liste."""
        index = self.listbox.get(0, "end").index(label)
        self.listbox.see(index)
        self.root.update()
        x, y, _width, height = self.listbox.bbox(index)
        return {"x": x + 3, "y": y + height // 2}

    def point_at(self, label):
        """Bewegt die Maus auf die Zeile *label*."""
        self.listbox.event_generate("<Motion>", **self._point_of(label))

    def click(self, label, *, times=1):
        """Klickt *times*-mal auf die Zeile *label*, ohne die Maus vorher zu bewegen."""
        listbox, point = self.listbox, self._point_of(label)
        for _ in range(times):
            listbox.event_generate("<ButtonPress-1>", **point)
            listbox.event_generate("<ButtonRelease-1>", **point)
        self.root.update()


@pytest.fixture
def editor(app, tmp_path, monkeypatch):
    """Leeres Dokument im sichtbaren Schreibbereich, Einstellungen wie ausgeliefert, ohne Auto-Speichern."""
    monkeypatch.setattr(app, "_editor_save_delay_ms", 600_000)
    document = tmp_path / "doc.abw"
    document.write_text("\n", encoding="utf-8")
    preferences = dict(app.user_preferences)
    app._load_editor_content(document)
    app._set_editor_view_mode(EDITOR_VIEW_BOTH)
    app.root.update()
    app.editor_widget.focus_force()
    app.root.update()
    view = _Editor(app)
    view.caret_at("1.0")
    yield view
    press_key(app.editor_widget, "Escape")
    app.user_preferences = preferences
    app.root.update()


def _task_options(editor):
    """Liste mit den Optionen von ``:::task`` öffnen."""
    editor.type(":::task ")
    assert "work" in editor.labels


# -- öffnen, filtern, schließen -----------------------------------------------------


def test_typing_three_colons_offers_every_block_type_with_the_first_one_marked(editor):
    editor.type(":::")
    assert set(get_completion_block_types()) <= {label.split()[0] for label in editor.labels}
    assert editor.marked == editor.labels[:1]
    assert overlay_state(editor.root).menu_open
    assert editor.root.focus_get() is editor.text


def test_typing_on_narrows_the_list_and_closes_it_when_nothing_fits(editor):
    editor.type(":::m")
    first = editor.labels
    editor.type("a")
    assert editor.labels and set(editor.labels) < set(first)
    editor.type("xq")
    assert editor.popup is None and not overlay_state(editor.root).menu_open


def test_ctrl_space_opens_the_list_without_typing(editor):
    editor.text.insert("insert", ":::ma")
    assert editor.popup is None
    assert editor.press("space", state=CONTROL)
    assert "material" in editor.labels


def test_nothing_opens_in_plain_text(editor):
    editor.type("Hallo Welt")
    assert editor.popup is None
    editor.press("space", state=CONTROL)
    assert editor.popup is None


def test_the_list_can_be_switched_off_for_typing(editor):
    editor.app.user_preferences = {**editor.app.user_preferences, "completion_auto_enabled": False}
    editor.type(":::")
    assert editor.popup is None
    editor.press("space", state=CONTROL)
    assert editor.labels


def test_the_list_opens_right_below_the_caret(editor):
    editor.type(":::")
    x, y, _width, height = editor.text.bbox("insert")
    assert editor.popup.winfo_rootx() == editor.text.winfo_rootx() + x
    assert editor.popup.winfo_rooty() == editor.text.winfo_rooty() + y + height + 2


def test_a_click_into_the_text_closes_the_list(editor):
    editor.type(":::")
    editor.text.event_generate("<ButtonPress-1>", x=5, y=5)
    editor.text.event_generate("<ButtonRelease-1>", x=5, y=5)
    editor.root.update()
    assert editor.popup is None


def test_leaving_for_the_preview_closes_the_list(editor):
    editor.type(":::")
    editor.app._set_editor_view_mode(EDITOR_VIEW_PREVIEW_ONLY)
    editor.root.update()
    assert editor.popup is None


# -- Tasten ------------------------------------------------------------------------


def test_arrows_move_the_mark_and_stop_at_both_ends(editor):
    editor.type(":::m")
    labels = editor.labels
    assert len(labels) >= 2
    assert editor.press("Up") and editor.marked == labels[:1]
    assert editor.press("Down") and editor.marked == labels[1:2]
    for _ in labels:
        assert editor.press("Down")
    assert editor.marked == labels[-1:]
    assert editor.press("Up") and editor.marked == labels[-2:-1]
    assert editor.content == ":::m\n"


def test_arrows_enter_and_tab_belong_to_the_text_while_the_list_is_closed(editor):
    for keysym in ("Up", "Down", "Return", "Tab"):
        assert editor.press(keysym) is False


@pytest.mark.parametrize("keysym", ["Return", "Tab"])
def test_enter_and_tab_take_the_marked_block_type_instead_of_the_typed_start(editor, keysym):
    editor.type(":::mater")
    assert editor.marked and editor.marked[0].startswith("material")
    assert editor.press(keysym)
    assert editor.content.startswith(":::material") and ":::mater:::" not in editor.content
    assert editor.popup is None
    assert editor.press(keysym) is False


@pytest.mark.parametrize("state", [CONTROL, SHIFT, CONTROL | SHIFT])
def test_ctrl_or_shift_enter_rejects_the_list_and_starts_a_new_line(editor, state):
    editor.type(":::mater")
    assert editor.press("Return", state=state)
    assert editor.popup is None
    assert editor.content == ":::mater\n\n" and editor.text.index("insert") == "2.0"


def test_escape_closes_the_list_and_leaves_the_editor(editor):
    editor.type(":::mater")
    assert editor.press("Escape")
    assert editor.popup is None and editor.content == ":::mater\n"
    assert editor.root.focus_get() is not editor.text


def test_escape_outside_the_editor_still_leads_to_the_preview_after_the_list_was_open(editor):
    """Bis 2026-12-29 schloss dieses Escape nur noch einmal die längst versteckte Liste."""
    editor.type(":::mater")
    editor.press("Escape")
    assert editor.popup is None
    press_key(editor.root, "Escape")
    assert editor.app.editor_view_mode_var.get() == EDITOR_VIEW_PREVIEW_ONLY


def test_escape_outside_the_editor_closes_the_open_list_without_a_rest(editor):
    editor.type(":::mater")
    window = editor.popup
    press_key(editor.root, "Escape")
    assert editor.popup is None and editor.app.editor_view_mode_var.get() == EDITOR_VIEW_BOTH
    assert editor.press("Tab") is False and editor.press("Return") is False
    assert editor.content == ":::mater\n"
    editor.press("space", state=CONTROL)
    assert editor.popup is window  # dasselbe Fenster, nicht zerstört


def test_the_list_opens_again_after_each_way_of_closing(editor):
    for close in (("Escape", 0), ("Return", CONTROL), ("Tab", 0)):
        editor.text.delete("1.0", "end")
        editor.type(":::mater")
        assert editor.labels, close
        editor.press(close[0], state=close[1])
        assert editor.popup is None


# -- übernehmen ----------------------------------------------------------------------


def test_an_option_ending_with_equals_offers_its_values_at_once(editor):
    _task_options(editor)
    for _ in range(editor.labels.index("work")):
        editor.press("Down")
    assert editor.marked == ["work"]
    editor.press("Return")
    assert editor.content == ":::task work=\n"
    values = editor.labels
    assert values and "work" not in values and editor.marked == values[:1]
    editor.press("Return")
    assert editor.popup is None
    assert editor.content.startswith(":::task work=") and len(editor.content) > len(":::task work=\n")


def test_what_was_taken_comes_first_the_next_time(editor):
    editor.type(":::")
    last = editor.labels[-1]
    for _ in get_completion_block_types():
        editor.press("Down")
    editor.press("Return")
    editor.text.delete("1.0", "end")
    editor.type(":::")
    assert editor.labels[0] == last


# -- Maus ----------------------------------------------------------------------------


def test_a_double_click_takes_the_row_and_the_text_keeps_the_keys(editor):
    editor.type(":::m")
    target = next(label for label in editor.labels if label.startswith("material"))
    editor.click(target, times=2)
    assert editor.popup is None
    assert editor.content.startswith(":::material")
    assert editor.root.focus_get() is editor.text


def test_a_click_marks_the_row_and_enter_takes_it(editor):
    editor.type(":::m")
    target = editor.labels[-1]
    assert editor.marked != [target]
    editor.click(target)
    assert editor.marked == [target]
    assert press_key(editor.root.focus_get(), "Return")
    editor.root.update()
    assert editor.popup is None and editor.content.startswith(f":::{target.split()[0]}")


def test_the_mark_follows_the_mouse(editor):
    editor.type(":::m")
    target = editor.labels[-1]
    editor.point_at(target)
    assert editor.marked == [target]
    assert editor.content == ":::m\n"


# -- Aussehen ----------------------------------------------------------------------------


def test_the_explanation_follows_the_marked_row(editor):
    _task_options(editor)
    seen = {}
    for _ in editor.labels:
        seen[editor.marked[0]] = editor.explanation
        editor.press("Down")
    assert seen["work"][0] == "work" and len(seen["work"]) == 2 and seen["work"][1]
    assert len({texts[0] for texts in seen.values() if texts}) > 1


def test_without_an_explanation_there_is_no_column(editor, monkeypatch):
    monkeypatch.setattr(
        editor.app, "_build_block_option_key_suggestions",
        lambda *_args, **_kwargs: [{"label": "nackt", "insert_text": "nackt=", "kind": "block_option"}],
    )
    editor.type(":::task ")
    assert editor.labels == ["nackt"] and editor.explanation == []


@pytest.mark.parametrize(("mode", "least"), [("compact", 32), ("normal", 40), ("wide", 46)])
def test_the_width_setting_sets_how_narrow_the_list_may_get(editor, mode, least):
    editor.app.user_preferences = {**editor.app.user_preferences, "completion_popup_width_mode": mode}
    editor.type(":::ma")
    assert int(editor.listbox.cget("width")) == max(least, max(map(len, editor.labels)) + 2)


def test_at_most_eight_rows_are_shown(editor):
    editor.type(":::")
    assert len(editor.labels) > 8 and int(editor.listbox.cget("height")) == 8
    editor.type("mater")
    assert int(editor.listbox.cget("height")) == len(editor.labels) < 8


def test_the_list_takes_a_new_theme_while_open_and_while_hidden(editor):
    before = editor.app.theme_var.get()
    editor.type(":::")
    try:
        for theme_key in ("porcelain", "charcoal"):
            editor.app.apply_theme(theme_key)
            editor.root.update()
            assert editor.listbox.cget("background") == get_theme(theme_key)["bg_surface"]
            assert editor.listbox.cget("foreground") == get_theme(theme_key)["fg_primary"]
        editor.press("Escape")
        editor.app.apply_theme("porcelain")
        editor.press("space", state=CONTROL)
        assert editor.listbox.cget("background") == get_theme("porcelain")["bg_surface"]
    finally:
        editor.app.apply_theme(before)


# -- mehrere Cursor ------------------------------------------------------------------------


def test_with_several_cursors_the_list_closes_and_stays_closed(editor):
    editor.text.insert("1.0", "eins\nzwei\n")
    editor.caret_at("3.0")
    editor.type(":::")
    assert editor.labels
    assert editor.press("Up", state=CONTROL | ALT)
    assert editor.app.editor_multicursor.is_active() and editor.popup is None
    editor.press("space", state=CONTROL)
    assert editor.popup is None
    editor.press("Escape")
    assert not editor.app.editor_multicursor.is_active()

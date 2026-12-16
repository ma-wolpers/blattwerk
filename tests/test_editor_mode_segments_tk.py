"""Bereichsknöpfe (Vorschau / Vorschau + Schreibbereich / Schreibbereich) als bw-gui SegmentedButtons.

Echtes Tk: geprüft wird, dass Knopf, ``editor_view_mode_var``, Strg+1/2/3 (über die
echte Tastenregistry) und der gespeicherte Startbereich synchron bleiben und dass die
Knöpfe gezeichnete Icons statt der in Segoe UI fehlenden Zeichen ◧ ◫ ✎ zeigen.
Die Radios im Menü „Ansicht“ lösen dieselben Intents wie Strg+1/2/3 aus
(``blatt_ui_menu_view._EDITOR_VIEW_RADIOS``) und sind damit mitgeprüft.
"""

from __future__ import annotations

import pytest

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.contracts.key_spec import KeySpec
from bw_gui.runtime import ui, widgets
from bw_gui.testing.tk_root import create_tk_root
from bw_gui.theming import configure_ttk_theme

from app.ui.blatt_shortcuts import build_preview_keybinding_registry
from app.ui.blatt_ui_build import BlattwerkAppBuildMixin
from app.ui.ui_constants import EDITOR_VIEW_BOTH, EDITOR_VIEW_EDITOR_ONLY, EDITOR_VIEW_PREVIEW_ONLY

MODES = (EDITOR_VIEW_PREVIEW_ONLY, EDITOR_VIEW_BOTH, EDITOR_VIEW_EDITOR_ONLY)


class _Harness(BlattwerkAppBuildMixin):
    """Minimaler Wirt: echte Bereichsknöpfe, ``_set_editor_view_mode`` protokolliert nur.

    Jede andere App-Methode, die die Tastenregistry beim Aufbau referenziert, ist
    ein No-Op (wie ``_AnyMethodStubApp`` in ``test_blatt_shortcuts_registry.py``).
    """

    def __init__(self, root: ui.Tk, mode: str) -> None:
        self.root = root
        self.mode_calls: list[str] = []
        self.editor_view_mode_var = ui.StringVar(master=root, value=mode)
        row = widgets.Frame(root, style="ControlStrip.TFrame")
        row.pack(fill="x")
        self.segments = self._build_editor_mode_segments(row)
        self.segments.pack(side="left")

    def __getattr__(self, _name):
        def _noop(*_args, **_kwargs):
            return None

        return _noop

    def _set_editor_view_mode(self, mode: str) -> None:
        """Wie die echte Methode: Var setzen (falls anders); Aufteilung/Speichern entfallen hier."""
        self.mode_calls.append(mode)
        if mode != self.editor_view_mode_var.get():
            self.editor_view_mode_var.set(mode)


@pytest.fixture(scope="module")
def _module_tk_root():
    """Ein echter Tk-Interpreter je Modul (mehrere ``Tk()`` je Prozess wackeln unter Windows)."""
    root = create_tk_root(ui.Tk)
    configure_ttk_theme(root, "midnight_cyan")
    yield root
    root.destroy()


@pytest.fixture
def make_harness(_module_tk_root):
    """Baut einen Wirt mit gegebenem Startbereich; räumt die Widgets danach ab."""
    built = []

    def _make(mode: str = EDITOR_VIEW_PREVIEW_ONLY) -> _Harness:
        host = _Harness(_module_tk_root, mode)
        _module_tk_root.update_idletasks()
        built.append(host)
        return host

    yield _make
    for child in _module_tk_root.winfo_children():
        child.destroy()


def test_buttons_show_drawn_icons_with_the_area_as_tooltip_name(make_harness):
    host = make_harness()

    assert host.segments.keys == MODES
    for mode in MODES:
        button = host.segments.button(mode)
        assert button.cget("image"), "Icon statt Schriftzeichen"
        assert str(button.cget("compound")) == "image"
        assert button.cget("text") in {"Vorschau", "Vorschau + Schreibbereich", "Schreibbereich"}


@pytest.mark.parametrize("start_mode", MODES)
def test_saved_start_mode_is_highlighted(make_harness, start_mode):
    host = make_harness(start_mode)

    assert host.segments.selected == start_mode


def test_click_goes_through_set_editor_view_mode_and_moves_the_highlight(make_harness):
    host = make_harness()

    host.segments.button(EDITOR_VIEW_BOTH).invoke()

    assert host.mode_calls == [EDITOR_VIEW_BOTH]
    assert host.editor_view_mode_var.get() == EDITOR_VIEW_BOTH
    assert host.segments.selected == EDITOR_VIEW_BOTH


@pytest.mark.parametrize(
    ("key", "mode"),
    (("Ctrl+1", EDITOR_VIEW_PREVIEW_ONLY), ("Ctrl+2", EDITOR_VIEW_BOTH), ("Ctrl+3", EDITOR_VIEW_EDITOR_ONLY)),
)
def test_ctrl_number_moves_the_highlight_without_calling_back(make_harness, key, mode):
    host = make_harness(EDITOR_VIEW_EDITOR_ONLY if mode == EDITOR_VIEW_PREVIEW_ONLY else EDITOR_VIEW_PREVIEW_ONLY)
    registry = build_preview_keybinding_registry(host)
    definition = next(d for d in registry.all() if d.keys == (KeySpec.parse(key),))

    definition.handler()

    # Genau ein Aufruf (die Taste); das Verschieben der Hervorhebung ruft on_select nicht zurück.
    assert host.mode_calls == [mode]
    assert host.segments.selected == mode


def test_writing_the_var_only_moves_the_highlight(make_harness):
    host = make_harness()

    host.editor_view_mode_var.set(EDITOR_VIEW_EDITOR_ONLY)

    assert host.segments.selected == EDITOR_VIEW_EDITOR_ONLY
    assert host.mode_calls == []

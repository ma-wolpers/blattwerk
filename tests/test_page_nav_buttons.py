"""Knopfpaar „vorherige/nächste Seite“: gezeichnete Symbole statt der in Segoe UI fehlenden ◀/▶."""

from __future__ import annotations

import pytest

from bw_gui.runtime import ui
from bw_gui.testing.tk_root import create_tk_root
from bw_gui.theming import button_icon, configure_ttk_theme

from blattwerk.ui.page_nav_buttons import NEXT_PAGE_LABEL, PREV_PAGE_LABEL, build_page_nav_buttons


@pytest.fixture(scope="module")
def tk_root():
    root = create_tk_root()
    root.withdraw()
    configure_ttk_theme(root, "mono_day")
    yield root
    root.destroy()


def test_buttons_show_chevrons_and_keep_their_names(tk_root):
    calls: list[str] = []
    row = ui.Frame(tk_root)
    prev_btn, next_btn = build_page_nav_buttons(row, lambda: calls.append("prev"), lambda: calls.append("next"))

    assert (button_icon(prev_btn), button_icon(next_btn)) == ("chevron_left", "chevron_right")
    assert (prev_btn.cget("text"), next_btn.cget("text")) == (PREV_PAGE_LABEL, NEXT_PAGE_LABEL)
    assert "◀" not in prev_btn.cget("text") and "▶" not in next_btn.cget("text")

    prev_btn.invoke()
    next_btn.invoke()
    assert calls == ["prev", "next"]
    row.destroy()

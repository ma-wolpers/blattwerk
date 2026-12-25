"""Blattwerks Theme ändert keinen bw-gui-Stil, auch allein gestartet.

bw-gui besitzt seine Stile in jedem Programm (bw-gui ``THEME_CONTRACT.md``, „Style
ownership“). Bis 2026-12-25 überschrieb ``ui_theme.configure_ttk_theme`` fünf
Grundstile. GRENZE: Blattwerks eigene Dichte-Einstellung
(``blatt_ui_persistence_settings``, BAUSTELLE(darstellung-einstellungen)) läuft nicht
über den Theme-Aufruf und ist hier nicht abgedeckt.
"""

from __future__ import annotations

import pytest
from bw_gui.testing.tk_root import create_tk_root
from bw_gui.testing.window_state import bw_gui_style_overrides

from blattwerk.ui.ui_theme import configure_ttk_theme


@pytest.fixture
def root():
    instance = create_tk_root()
    instance.withdraw()
    yield instance
    instance.destroy()


@pytest.mark.parametrize("theme_key", ["slate_indigo", "mono_day", "mono_night"])
def test_blattwerk_theme_changes_no_bw_gui_style(root, theme_key):
    assert bw_gui_style_overrides(root, configure_ttk_theme, theme_key) == []

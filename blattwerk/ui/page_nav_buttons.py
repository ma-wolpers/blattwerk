"""Das Knopfpaar „vorherige/nächste Seite“ der Vorschauen (Hauptvorschau und Lernhilfen).

Die Knöpfe zeigen bw-guis gezeichnete Symbole ``chevron_left``/``chevron_right`` statt
der Zeichen ◀/▶, die Segoe UI fehlen (bw-gui ``ICON_CONTRACT.md``); der Text bleibt der
Name des Knopfs, der Tooltip nennt ihn für den Nutzer.
"""

from __future__ import annotations

from typing import Callable

from bw_gui.runtime import widgets
from bw_gui.theming import set_button_icon
from bw_gui.widgets import HoverTooltip

PREV_PAGE_LABEL = "Vorherige Seite"
NEXT_PAGE_LABEL = "Nächste Seite"


def build_page_nav_buttons(parent, on_prev: Callable[[], None], on_next: Callable[[], None]):
    """Baut und packt das Knopfpaar links in *parent* und gibt ``(zurück, weiter)`` zurück.

    Der Aufrufer schaltet die Knöpfe später per ``config(state=...)`` an und aus; das
    Symbol folgt dabei der Textfarbe des jeweiligen Zustands.

    Args:
        parent: Zeile, in der die Knöpfe nebeneinander stehen.
        on_prev: Blättert eine Seite zurück.
        on_next: Blättert eine Seite weiter.
    """
    buttons = []
    for label, icon, command, padx in (
        (PREV_PAGE_LABEL, "chevron_left", on_prev, 0),
        (NEXT_PAGE_LABEL, "chevron_right", on_next, (8, 0)),
    ):
        button = widgets.Button(parent, text=label, command=command, width=5, style="TButton")
        set_button_icon(button, icon)
        HoverTooltip(button, label)
        button.pack(side="left", padx=padx)
        buttons.append(button)
    return buttons[0], buttons[1]

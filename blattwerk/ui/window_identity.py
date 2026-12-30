"""Fensteridentität von Blattwerk: Programmsymbol und Taskleisten-Kennung.

Die Logik (Tk-``iconbitmap`` + WinAPI, AppUserModelID) liegt in bw-gui
(``bw_gui.runtime.window_icon``); hier stehen nur die Werte des Programms.
"""

from __future__ import annotations

from pathlib import Path

from bw_gui.files import AssetRoot, FileServiceError
from bw_gui.runtime import configure_process_identity

_ASSETS = AssetRoot(__file__, "../../assets")
"""Gebündelte Programmdateien (Icon), nur lesend."""

WINDOW_ICON_NAME = "app.ico"
"""Dateiname des Fenster-Icons in ``assets/`` (bei Umbenennungen mitziehen; Test prüft es)."""

APP_USER_MODEL_ID = "Blattwerk.Desktop"
"""Taskleisten-Kennung des Programms (neutral, ohne persönliche Ordner- oder Cloud-Namen).

Eine Änderung trennt angeheftete Taskleisten-Symbole vom laufenden Fenster; dann einmal
neu anheften (im CHANGELOG vermerkt).
"""


def app_icon_path() -> Path | None:
    """Pfad des Programmsymbols für ``BwBaseWindow(icon=...)`` oder ``None``, wenn es fehlt.

    ``None`` lässt bw-gui das Tk-Standardsymbol behalten; ein fehlendes Symbol ist kein
    Startfehler (der Test ``test_window_icon_asset`` hält fest, dass es mitgeliefert wird).
    """
    try:
        return _ASSETS.path_for_library(WINDOW_ICON_NAME)
    except FileServiceError:
        return None


def configure_windows_process_identity() -> None:
    """Setzt Blattwerks Taskleisten-Kennung für den Prozess (nur der Standalone-Start ruft das).

    Prozessweit, daher im Einstieg ``blattwerk.py`` vor dem ersten Fenster und nie in
    ``gui_module`` (bw-gui ``MODULE_HOST_CONTRACT.md``, Invariante 4).
    """
    configure_process_identity(APP_USER_MODEL_ID)

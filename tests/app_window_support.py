"""Gemeinsame Fixture: das echte Blattwerk-Hauptfenster mit isolierter Konfiguration, ohne Dokument.

Genutzt von ``test_app_startup_tk.py`` und den Tests der Vorschlagsliste. Die lokale
Konfiguration liegt (wie in der autouse-Fixture von ``conftest.py``, hier modulweit) im
Temp-Verzeichnis -- keine echten Einstellungen.
"""

from __future__ import annotations

import pytest

from bw_gui.testing.tk_root import create_tk_root


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    """Ein Hauptfenster für das Modul (ein Tk-Interpreter; isolierte Konfiguration)."""
    from blattwerk.storage import local_config_store, state_location
    from blattwerk.ui.blatt_ui import BlattwerkApp

    state_dir = tmp_path_factory.mktemp("blattwerk_start_state")
    patcher = pytest.MonkeyPatch()
    patcher.setattr(state_location, "_state_dir", state_dir)
    for name in ("ROOT_LEGACY_RECENT_FILES_PATH", "ROOT_LEGACY_UI_SETTINGS_PATH"):
        patcher.setattr(local_config_store, name, state_dir / f"{name.lower()}.json")
    instance = create_tk_root(BlattwerkApp)
    instance.root.update()
    yield instance
    instance.root.destroy()
    patcher.undo()

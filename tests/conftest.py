
# Tk-Testfenster geben den OS-Vordergrund sofort an das Fenster des Entwicklers
# zurück (keine "geklauten" Tastendrücke während eines Testlaufs); mit
# TK_FOCUS_TESTS=1 deaktiviert. Siehe bw-gui docs/KEYBINDING_CONTRACT.md.
from bw_gui.testing.background_windows import pytest_configure, pytest_unconfigure  # noqa: F401
from bw_gui.testing.external_open import RecordingOpener, block_real_external_open  # noqa: F401


import tempfile
from pathlib import Path

import pytest
from bw_gui.files.context import reset_app_context

from blattwerk.storage import local_config_store as _local_config_store
from blattwerk.storage.local_config_file import take_config_notices
from blattwerk.storage import state_location as _state_location
from blattwerk.storage.core_files_adapter import install_core_files

_ROOT_LEGACY_NAMES = ("ROOT_LEGACY_RECENT_FILES_PATH", "ROOT_LEGACY_UI_SETTINGS_PATH")

# Sicherheitsnetz fuer Zugriffe vor der ersten Fixture (z. B. beim Sammeln der Tests): Der
# Datenordner ist ab hier gesetzt, die echte Aufloesung samt Uebernahme des alten Ordners
# laeuft im Testprozess nie. Die Fixture unten ersetzt ihn je Test durch tmp_path.
_state_location._state_dir = Path(tempfile.mkdtemp(prefix="blattwerk-test-state-"))

# Der Kern braucht seinen Dateizugang wie jeder Startpunkt (`core/core_files.py`), auch
# schon beim Sammeln der Tests; die Fixture `recorded_opener` richtet ihn je Test neu ein.
install_core_files(external_opener=RecordingOpener())


@pytest.fixture(autouse=True)
def recorded_opener():
    """Jeder Test: Dateischicht wie in der App (``install_core_files``), der Öffner zeichnet nur auf.

    Export-Einstellungen sind die bw-gui-Standards, solange kein Test oder gebautes
    Hauptfenster andere anwendet; danach wird der Kontext zurückgesetzt.
    ``block_real_external_open`` (oben importiert) lässt jeden Test scheitern, der den
    echten Öffner erreichen würde.
    """
    opener = RecordingOpener()
    install_core_files(external_opener=opener)
    yield opener
    reset_app_context()


@pytest.fixture(autouse=True)
def _isolate_local_config(tmp_path, monkeypatch):
    """Leitet die lokale Blattwerk-Konfiguration fuer jeden Test in ein Temp-Verzeichnis um.

    Ohne diese Fixture schreibt jeder Test, der (auch indirekt) `save_user_preferences`,
    `save_ui_settings` oder die Legacy-Migration aufruft, in den echten Datenordner und
    ueberschreibt die Einstellungen der Entwicklerin bzw. loescht Legacy-Dateien; vor allem
    wuerde der erste Zugriff den echten alten Zustandsordner uebernehmen (verschieben).
    Deshalb ist der aufgeloeste Datenordner (`state_location._state_dir`) gesetzt, die
    Aufloesung laeuft im Test nie. Tests, die eigene Pfade brauchen, setzen ihn selbst.

    Die prozessweiten Hinweise zur Einstellungsdatei werden vorher und nachher geleert:
    Ein liegengebliebener Hinweis liesse einen spaeteren App-Start-Test einen modalen
    Dialog oeffnen.
    """
    take_config_notices()
    state_dir = tmp_path / "blattwerk_state"
    state_dir.mkdir()
    monkeypatch.setattr(_state_location, "_state_dir", state_dir)
    for name in _ROOT_LEGACY_NAMES:
        monkeypatch.setattr(_local_config_store, name, state_dir / f"root.{name.lower()}.json")
    yield
    take_config_notices()

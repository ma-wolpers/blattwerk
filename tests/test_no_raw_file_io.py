"""Prinzip F in Blattwerk: Dateizugriffe nur über ``bw_gui.files``, im Kern nur über den Port.

Etappe A (Handles, Schreiben, Prozesse, Temp, Drittbibliotheken, ``__file__``) und
Etappe B (Abfragen: ``exists``, ``stat``, ``resolve`` …) verbindlich seit dem
bw-gui-Plan B13 (2026-12-25). ``blattwerk/core`` und ``blattwerk/styles`` sind Kern: Sie
importieren nie ``bw_gui`` und erreichen Dateien nur über ``core.core_files.core_files()``
und die Migrations-Facette ``core.migration.files_port.migration_files()``
(ARCHITEKTUR, „Dateizugang des Kerns“).

Die gezählten Opt-outs (``# bw-files: <Regel> <Begründung>``) sind hier festgeschrieben;
ein neuer braucht eine bewusste Änderung dieses Tests.
"""

from __future__ import annotations

from pathlib import Path

from bw_gui.testing.filesystem_guard import BINDING, RULE, find_offenders, opt_outs

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE = REPO_ROOT / "blattwerk"
CORE_DIRS = ("core", "styles")

KNOWN_OPT_OUTS = {
    # Dauerbrowser: Popen mit vererbtem Pipe-Paar und die beiden Pipe-Enden (keine Dateien).
    "blattwerk/core/chromium_pipe.py": 3,
    # Suchanker der Portable-Markierung und die einmalige Übernahme über Laufwerke (BAUSTELLE).
    "blattwerk/storage/state_location.py": 2,
}


def test_package_has_no_raw_file_access():
    """Etappe A und B (``BINDING``): keine rohen Zugriffe, keine rohen Abfragen, Kern ohne ``bw_gui``."""
    assert find_offenders(PACKAGE, BINDING, core_dirs=CORE_DIRS) == {}, RULE


def test_only_the_known_opt_outs_exist():
    """Schlüssel wie im Guard-Bericht (ab dem Repo-Ordner), als POSIX-Text verglichen."""
    counted = {Path(key).as_posix(): len(lines) for key, lines in opt_outs(PACKAGE).items()}
    assert counted == KNOWN_OPT_OUTS

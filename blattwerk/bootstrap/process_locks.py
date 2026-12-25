"""Gegenseitiger Ausschluss zwischen laufender Blattwerk-App und Migration (Plan 2.6).

Befund: Der Single-Instance-Port (`single_instance.py`) ist kein Lock -- ein
App-Start wartet höchstens 30 s auf eine Bestätigung und startet danach
trotzdem. Deshalb gibt es echte, absturzsichere OS-Byte-Locks; die Sperre selbst
kommt aus ``bw_gui.files.locks`` (das Betriebssystem gibt sie beim Prozessende
frei), hier steht nur das Protokoll.

Protokoll ("erst anmelden, dann die andere Seite prüfen"):

* **App:** `locks/app-<pid>.lock` sperren und für die Lebensdauer halten,
  **dann** prüfen, ob `migration.lock` belegt ist; falls ja, eigene Sperre
  freigeben und nicht starten.
* **Migration (CLI/GUI-Lauf):** `migration.lock` für die gesamte Laufzeit
  halten, **dann** alle `app-*.lock` prüfen (die eigene App-Instanz bei der
  GUI-Migration ausgenommen); belegt → abbrechen, verwaist → löschen.

Weil jede Seite sich zuerst anmeldet, sieht mindestens eine die andere; es
laufen nie beide gleichzeitig (schlimmstenfalls brechen beide ab).
"""

from __future__ import annotations

import os
from pathlib import Path

from bw_gui.files import FileServiceError, delete_file
from bw_gui.files import query as file_query
from bw_gui.files.locks import ProcessLock, held_elsewhere, try_acquire

from blattwerk.storage.state_location import LegacyStateConflict, state_dir

__all__ = [
    "MIGRATION_LOCK_NAME",
    "AppStartBlocked",
    "ProcessLock",
    "acquire_migration_lock",
    "claim_app_instance",
    "current_app_lock",
    "default_lock_dir",
    "register_app_instance",
]

MIGRATION_LOCK_NAME = "migration.lock"

_current_app_lock: ProcessLock | None = None

MIGRATION_RUNNING_MESSAGE = (
    "Gerade läuft eine Migration der Blattwerk-Dateien auf die neuen Dateiendungen.\n\n"
    "Bitte starte Blattwerk erneut, wenn sie abgeschlossen ist."
)


class AppStartBlocked(RuntimeError):
    """Blattwerk darf gerade nicht starten; die Meldung ist deutsch und für den Nutzer."""


def claim_app_instance() -> ProcessLock:
    """App-Start, allein oder als Schulpilot-Modul: Datenordner übernehmen, eigene Sperre halten.

    Die eine Stelle für beide Wege (``blattwerk.py`` und ``gui_module.build_window``).
    Je Prozess einmal: Hält der Prozess schon eine App-Sperre (``blattwerk.py`` meldet
    sich vor dem schweren GUI-Import an, das Fenster danach noch einmal), kommt sie
    unverändert zurück. Die Sperre lebt bis zum Prozessende (das OS gibt sie auch nach
    einem Absturz frei).

    Raises:
        AppStartBlocked: Der alte Zustandsordner ließ sich nicht übernehmen
            (``LegacyStateConflict``), oder gerade läuft eine Migration.
        FileServiceError: Die Sperrdatei lässt sich nicht anlegen oder öffnen.
    """
    if _current_app_lock is not None:
        return _current_app_lock
    try:
        lock_dir = default_lock_dir()
    except LegacyStateConflict as conflict:
        raise AppStartBlocked(str(conflict)) from conflict
    lock = register_app_instance(lock_dir)
    if lock is None:
        raise AppStartBlocked(MIGRATION_RUNNING_MESSAGE)
    return lock


def current_app_lock() -> ProcessLock | None:
    """Die Sperre dieser App-Instanz (für die GUI-Migration), falls registriert."""
    return _current_app_lock


def default_lock_dir() -> Path:
    """Gemeinsamer Lock-Ordner von App und CLI im Datenordner (``state_location``).

    Je Benutzer statt je Checkout: Die Migration schuetzt die Dokumente, und die sind fuer
    jeden Checkout dieselben.

    Raises:
        LegacyStateConflict: Der alte Zustandsordner liess sich nicht uebernehmen.
    """
    return state_dir() / "locks"


def register_app_instance(lock_dir: Path) -> ProcessLock | None:
    """App-Start: eigene Sperre halten, dann Migration prüfen.

    Args:
        lock_dir: Gemeinsamer Lock-Ordner (wird bei Bedarf angelegt).

    Returns:
        Die gehaltene Sperre oder ``None``, wenn gerade eine Migration läuft
        (dann darf die App nicht starten).

    Raises:
        FileServiceError: Die Sperrdatei lässt sich nicht anlegen oder öffnen.
    """
    path = Path(lock_dir) / f"app-{os.getpid()}.lock"
    lock = try_acquire(path)
    if lock is None:
        return None
    if held_elsewhere(Path(lock_dir) / MIGRATION_LOCK_NAME):
        lock.release()
        _remove_quietly(path)
        return None
    global _current_app_lock
    _current_app_lock = lock
    return lock


def acquire_migration_lock(lock_dir: Path, *, own_app_lock: ProcessLock | None = None) -> ProcessLock | None:
    """Migration: `migration.lock` halten, dann laufende App-Instanzen prüfen.

    Verwaiste App-Sperren (Prozess beendet) werden dabei entfernt.

    Args:
        lock_dir: Gemeinsamer Lock-Ordner (wird bei Bedarf angelegt).
        own_app_lock: Bei der GUI-Migration die Sperre der eigenen App-Instanz,
            die nicht als „fremde laufende App“ zählt.

    Returns:
        Die gehaltene Sperre oder ``None`` (andere Migration oder fremde App läuft).

    Raises:
        FileServiceError: Die Sperrdatei lässt sich nicht anlegen oder öffnen.
    """
    lock = try_acquire(Path(lock_dir) / MIGRATION_LOCK_NAME)
    if lock is None:
        return None
    own = file_query.real_path(own_app_lock.path) if own_app_lock is not None else None
    for app_lock in file_query.find_files(lock_dir, "app-*.lock"):
        if own is not None and file_query.real_path(app_lock) == own:
            continue
        if held_elsewhere(app_lock):
            lock.release()
            return None
        _remove_quietly(app_lock)  # verwaist (Prozess beendet)
    return lock


def _remove_quietly(path: Path) -> None:
    """Entfernt eine nicht gehaltene Sperrdatei; scheitert das, bleibt sie liegen (harmlos)."""
    try:
        delete_file(path, missing_ok=True)
    except FileServiceError:
        pass

"""Sicherungskopien beim Speichern (Einstellung „Backup beim Speichern“).

Vor dem Überschreiben eines Dokuments legt der Editor eine Kopie in den Ordner
``Sicherungen`` neben dem Dokument (bw-gui-Entscheidung 41) und hält davon höchstens
``keep`` Versionen. Der Name ist ``{stem}_JJJJMMTT_HHMMSS{suffix}``; nur solche Namen
gehören zu diesem Dokument. Früher lief die Rotation über ``{stem}_*{suffix}`` und
löschte dabei auch Sicherungen eines anderen Dokuments, dessen Name mit demselben
Stamm beginnt (``blatt`` und ``blatt_2``).

Altbestand aus dem früheren Ordner ``backup_pre_migration`` zieht beim nächsten
Speichern des Dokuments mit um; ein danach leerer Altordner wird entfernt.

Ob und wie viele Versionen, entscheidet `backup_versions` aus den Einstellungen;
`backup_if_enabled` ist der Einstieg für den Editor und für andere Programme, die
ein Dokument ändern (`blattwerk.api.backup_exam`).

Alle Dateizugriffe über ``bw_gui.files``; Fehler sind ``FileServiceError``. Der
Aufrufer meldet sie sichtbar und speichert trotzdem (bw-gui-Entscheidung 45).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

from bw_gui.files import (
    FileAlreadyExistsError,
    FileServiceError,
    OnExisting,
    copy_file,
    delete_empty_dir,
    delete_file,
    ensure_dir,
    move,
)
from bw_gui.files import query as file_query

BACKUP_DIR_NAME = "Sicherungen"
LEGACY_BACKUP_DIR_NAME = "backup_pre_migration"
_TIMESTAMP_FORMAT = "%Y%m%d_%H%M%S"


def backup_versions(preferences: Mapping[str, object]) -> int:
    """Wie viele Versionen zu behalten sind (1-50, Standard 3); ``0`` = „Backup beim Speichern“ ist aus."""
    if not bool(preferences.get("backup_on_save", False)):
        return 0
    return max(1, min(50, int(str(preferences.get("backup_versions_keep", 3) or 3))))


def backup_if_enabled(document: Path, preferences: Mapping[str, object]) -> Path | None:
    """Sichert ein vorhandenes Dokument vor dem Überschreiben, wenn die Einstellung an ist.

    Args:
        document: Das gleich überschriebene Dokument; fehlt es, gibt es nichts zu sichern.
        preferences: Einstellungen (``backup_on_save``, ``backup_versions_keep``).

    Returns:
        Die neue Sicherung, sonst ``None`` (ausgeschaltet, kein Dokument oder schon eine aus dieser Sekunde).

    Raises:
        FileServiceError: Wie `backup_before_save`.
    """
    keep = backup_versions(preferences)
    return backup_before_save(document, keep) if keep and file_query.is_file(document) else None


def _backup_name_pattern(document: Path) -> re.Pattern[str]:
    """Namen der Sicherungen genau dieses Dokuments (Zeitstempel fest 8+6 Ziffern)."""
    return re.compile(rf"^{re.escape(document.stem)}_\d{{8}}_\d{{6}}{re.escape(document.suffix)}$")


def backups_of(document: Path, folder: Path) -> list[Path]:
    """Liefert die Sicherungen von *document* in *folder*, neueste zuerst (nach Änderungszeit).

    Args:
        document: Das Dokument, dessen Sicherungen gesucht werden.
        folder: Sicherungsordner; fehlt er, ist die Liste leer.
    """
    if not file_query.is_dir(folder):
        return []
    pattern = _backup_name_pattern(document)
    entries = [entry for entry in file_query.list_entries(folder) if not entry.is_dir and pattern.match(entry.name)]
    entries.sort(key=lambda entry: entry.mtime_ns, reverse=True)
    return [entry.path for entry in entries]


def _adopt_legacy_backups(document: Path, target_dir: Path) -> None:
    """Verschiebt die Sicherungen dieses Dokuments aus dem Altordner; leerer Altordner geht weg.

    Ein gleichnamiger Eintrag im neuen Ordner wird nie überschrieben; die alte Kopie
    bleibt dann im Altordner liegen (und der Altordner mit ihr).
    """
    legacy_dir = document.parent / LEGACY_BACKUP_DIR_NAME
    for old_backup in backups_of(document, legacy_dir):
        try:
            move(old_backup, target_dir / old_backup.name, on_existing=OnExisting.REFUSE)
        except FileAlreadyExistsError:
            continue
    if file_query.is_dir(legacy_dir):
        delete_empty_dir(legacy_dir)


def backup_before_save(document: Path, keep: int, *, now: datetime | None = None) -> Path | None:
    """Kopiert *document* vor dem Überschreiben nach ``Sicherungen`` und rotiert.

    Args:
        document: Vorhandenes Dokument (wird gleich überschrieben).
        keep: Höchstzahl der Sicherungen dieses Dokuments (mindestens 1).
        now: Zeitstempel der neuen Sicherung (Tests); Standard jetzt.

    Returns:
        Die neue Sicherung, oder ``None``, wenn es für diese Sekunde schon eine gibt
        (zweites Speichern in derselben Sekunde: die ältere Kopie bleibt).

    Raises:
        FileServiceError: Kopieren, Umzug oder Ordner anlegen schlug fehl. Das
            Aufräumen alter Versionen wirft nie; was nicht gelöscht werden kann, bleibt.

    Example:
        >>> import tempfile
        >>> folder = Path(tempfile.mkdtemp())
        >>> (folder / "blatt.abw").write_text("x", encoding="utf-8")
        1
        >>> backup_before_save(folder / "blatt.abw", 3, now=datetime(2026, 12, 25, 8, 0, 0)).name
        'blatt_20261225_080000.abw'
    """
    target_dir = document.parent / BACKUP_DIR_NAME
    ensure_dir(target_dir)
    _adopt_legacy_backups(document, target_dir)
    stamp = (now or datetime.now()).strftime(_TIMESTAMP_FORMAT)
    backup = target_dir / f"{document.stem}_{stamp}{document.suffix}"
    try:
        copy_file(document, backup, on_existing=OnExisting.REFUSE, preserve_metadata=True)
    except FileAlreadyExistsError:
        backup = None
    for stale in backups_of(document, target_dir)[max(1, keep) :]:
        try:
            delete_file(stale, missing_ok=True)
        except FileServiceError:
            continue
    return backup

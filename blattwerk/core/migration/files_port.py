"""Die Migrations-Facette des Kern-Dateizugangs: Identitaet, nie ueberschreiben, Metadaten.

Die Migration braucht mehr als der uebrige Kern (``core.core_files.CoreFiles``): einen
``stat`` mit Datei-ID und Windows-Attributen, Umbenennen ohne Ueberschreiben, exklusives
Anlegen, Zeiten, Erstellzeit, Attribute und ein Journal, das jede Zeile per ``fsync``
festschreibt. Diese Facette setzt derselbe Startpunkt wie den Kern-Port
(``storage.core_files_adapter.install_core_files``); ohne ihn wirft der erste Zugriff
:class:`~blattwerk.core.core_files.CoreFilesNotConfigured`, nie ein stiller Rueckfall.

Fehler sind die des Kern-Ports (``CoreFileMissingError``, ``CoreFileExistsError``,
``CoreFileError`` …), nie ``OSError``. Die Implementierung liegt in
``storage/migration_files_adapter.py`` auf ``bw_gui.files`` (``metadata``, ``move``,
``open_append_stream``).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from ..core_files import CoreFilesNotConfigured

__all__ = ["FileStat", "MigrationFiles", "migration_files", "use_migration_files"]


@dataclass(frozen=True)
class FileStat:
    """Was ein ``stat`` ueber eine Datei sagt (Kern-eigener Typ, kein bw-gui-Typ).

    Attributes:
        size: Groesse in Bytes.
        mtime_ns: Letzte Aenderung in ns.
        atime_ns: Letzter Zugriff in ns (Lesen darf sie aendern).
        birthtime_ns: Erstellzeit oder ``None`` (POSIX).
        dev: Geraetenummer; mit *ino* die Identitaet der Datei.
        ino: Inode bzw. Windows-Datei-ID; ``0`` = unbekannt.
        attributes: Windows-Dateiattribute (POSIX ``0``).
        readonly: Schreibgeschuetzt.
        is_dir: Ein Ordner.
        is_link_or_reparse: Symlink, Junction oder anderer Reparse Point.
        hidden: Name mit ``.`` oder Windows-Attribut HIDDEN/SYSTEM.
        is_cloud_placeholder: Inhalt liegt nicht auf der Platte (OneDrive „nur online“).
    """

    size: int
    mtime_ns: int
    atime_ns: int
    birthtime_ns: int | None
    dev: int
    ino: int
    attributes: int
    readonly: bool
    is_dir: bool
    is_link_or_reparse: bool
    hidden: bool
    is_cloud_placeholder: bool


class MigrationFiles(Protocol):
    """Was die Migrations-Engine ausser ``CoreFiles`` vom Dateisystem braucht."""

    def stat(self, path: Path, *, follow_links: bool = True) -> FileStat:
        """Ein ``stat``; ``follow_links=False`` beschreibt einen Link selbst.

        Raises:
            CoreFileMissingError: *path* fehlt.
            CoreFileError: anderer Grund.
        """
        ...

    def list_dir(self, folder: Path) -> list[Path]:
        """Alle Eintraege von *folder* (auch versteckte), nach Namen sortiert, ohne Links zu folgen.

        Raises:
            CoreFileError: Der Ordner liess sich nicht lesen.
        """
        ...

    def rename_no_replace(self, source: Path, target: Path) -> None:
        """Benennt *source* in *target* um, ohne ein bestehendes *target* je zu ueberschreiben.

        Raises:
            CoreFileExistsError: *target* existiert; beide bleiben unveraendert.
            CoreFileMissingError: *source* fehlt.
            CoreFileError: anderer Grund.
        """
        ...

    def create_new_file(self, path: Path, data: bytes) -> FileStat:
        """Legt *path* exklusiv an, schreibt, ``fsync``-t; ohne Temp-Datei.

        Raises:
            CoreFileExistsError: *path* existiert und bleibt unveraendert.
            CoreFileError: anderer Grund (z. B. Ordner fehlt).
        """
        ...

    def create_dir(self, path: Path) -> None:
        """Legt den Ordner *path* samt Eltern neu an; ein vorhandener ist ein Fehler.

        Raises:
            CoreFileExistsError: *path* gibt es schon.
            CoreFileError: anderer Grund.
        """
        ...

    def append_durable(self, path: Path, text: str) -> None:
        """Haengt *text* (UTF-8, Zeilenenden wie gegeben) an und kehrt erst nach ``fsync`` zurueck.

        Raises:
            CoreFileError: Die Datei liess sich nicht oeffnen oder beschreiben.
        """
        ...

    def set_times(self, path: Path, atime_ns: int, mtime_ns: int) -> None:
        """Setzt Zugriffs- und Aenderungszeit (NTFS: ganze 100-ns-Ticks).

        Raises:
            CoreFileError: Die Zeiten liessen sich nicht setzen.
        """
        ...

    def set_creation_time(self, path: Path, creation_ns: int | None) -> bool:
        """Setzt die Erstellzeit (nur Windows); ``True`` bei Erfolg und fuer ``None``, sonst ``False``."""
        ...

    def set_readonly(self, path: Path, readonly: bool) -> None:
        """Setzt bzw. entfernt den Schreibschutz ausdruecklich.

        Raises:
            CoreFileError: Der Schutz liess sich nicht aendern.
        """
        ...

    def transfer_attributes(self, path: Path, attributes: int) -> bool:
        """Uebertraegt HIDDEN/SYSTEM/ARCHIVE; ``False``, wenn Windows ablehnt (POSIX: ``True``).

        Raises:
            CoreFileError: *path* liess sich nicht pruefen.
        """
        ...


_files: MigrationFiles | None = None


def use_migration_files(files: MigrationFiles) -> None:
    """Setzt die Facette fuer diesen Prozess (``install_core_files``)."""
    global _files
    _files = files


def migration_files() -> MigrationFiles:
    """Die vom Startpunkt gesetzte Facette.

    Raises:
        CoreFilesNotConfigured: Kein Startpunkt hat sie gesetzt.
    """
    if _files is None:
        raise CoreFilesNotConfigured(
            "Blattwerk-Migration ohne Dateizugang: Der Startpunkt muss "
            "blattwerk.storage.core_files_adapter.install_core_files() aufrufen."
        )
    return _files

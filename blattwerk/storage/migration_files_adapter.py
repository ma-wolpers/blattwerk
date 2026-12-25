"""``MigrationFiles`` auf ``bw_gui.files``: die Migrations-Facette des Kern-Dateizugangs.

Gesetzt von ``core_files_adapter.install_core_files`` zusammen mit dem Kern-Port. Jeder
``FileServiceError`` wird zum gleichbedeutenden Kern-Fehler (``translated_errors``), der
Kern sieht keinen bw-gui-Typ.
"""

from __future__ import annotations

import os
from pathlib import Path

from bw_gui.files import (
    FileStatus,
    create_new_file,
    ensure_dir,
    file_status,
    list_entries,
    move,
    open_append_stream,
    set_creation_time,
    set_readonly,
    set_times,
    transfer_attributes,
)
from bw_gui.files import query as file_query

from ..core.core_files import CoreFileExistsError
from ..core.migration.files_port import FileStat, use_migration_files
from .core_files_adapter import translated_errors


def _core_stat(status: FileStatus) -> FileStat:
    """Der Kern-Typ zu einem bw-gui-``FileStatus``."""
    return FileStat(
        size=status.size,
        mtime_ns=status.mtime_ns,
        atime_ns=status.atime_ns,
        birthtime_ns=status.birthtime_ns,
        dev=status.dev,
        ino=status.ino,
        attributes=status.attributes,
        readonly=status.readonly,
        is_dir=status.is_dir,
        is_link_or_reparse=status.is_link_or_reparse,
        hidden=status.hidden,
        is_cloud_placeholder=status.is_cloud_placeholder,
    )


class BwGuiMigrationFiles:
    """Die eine Implementierung von ``core.migration.files_port.MigrationFiles``."""

    def stat(self, path: Path, *, follow_links: bool = True) -> FileStat:
        """Siehe ``MigrationFiles.stat``."""
        with translated_errors():
            return _core_stat(file_status(path, follow_links=follow_links))

    def list_dir(self, folder: Path) -> list[Path]:
        """Siehe ``MigrationFiles.list_dir``; exakt nach Namen sortiert wie bisher ``sorted(os.scandir)``.

        Die Reihenfolge bestimmt die Eintragsnummern im Plan; ``list_entries`` sortiert
        ohne Gross-/Kleinschreibung, deshalb wird hier neu sortiert.
        """
        with translated_errors():
            entries = list_entries(folder)
        return sorted((entry.path for entry in entries), key=lambda path: path.name)

    def rename_no_replace(self, source: Path, target: Path) -> None:
        """Siehe ``MigrationFiles.rename_no_replace`` (``files.move`` mit ``REFUSE``)."""
        with translated_errors():
            move(source, target)

    def create_new_file(self, path: Path, data: bytes) -> FileStat:
        """Siehe ``MigrationFiles.create_new_file``."""
        with translated_errors():
            return _core_stat(create_new_file(path, data))

    def create_dir(self, path: Path) -> None:
        """Siehe ``MigrationFiles.create_dir``.

        GRENZE: Pruefen und Anlegen sind zwei Schritte. Der einzige Aufrufer
        (``runner.new_run_dir``) traegt eine Zufalls-ID im Namen, ein Wettlauf ist dort
        praktisch ausgeschlossen.
        """
        if file_query.exists(path):
            raise CoreFileExistsError(f"Den Ordner „{Path(path).name}“ gibt es schon.", path=path)
        with translated_errors():
            ensure_dir(path)

    def append_durable(self, path: Path, text: str) -> None:
        """Siehe ``MigrationFiles.append_durable``."""
        with translated_errors(), open_append_stream(path) as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())

    def set_times(self, path: Path, atime_ns: int, mtime_ns: int) -> None:
        """Siehe ``MigrationFiles.set_times``."""
        with translated_errors():
            set_times(path, atime_ns=atime_ns, mtime_ns=mtime_ns)

    def set_creation_time(self, path: Path, creation_ns: int | None) -> bool:
        """Siehe ``MigrationFiles.set_creation_time``."""
        return set_creation_time(path, creation_ns)

    def set_readonly(self, path: Path, readonly: bool) -> None:
        """Siehe ``MigrationFiles.set_readonly``."""
        with translated_errors():
            set_readonly(path, readonly)

    def transfer_attributes(self, path: Path, attributes: int) -> bool:
        """Siehe ``MigrationFiles.transfer_attributes``."""
        with translated_errors():
            return transfer_attributes(path, attributes)


def install_migration_files() -> None:
    """Setzt die Migrations-Facette; nur ``install_core_files`` ruft das auf."""
    use_migration_files(BwGuiMigrationFiles())

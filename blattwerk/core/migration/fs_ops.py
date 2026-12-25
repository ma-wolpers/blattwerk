"""Dateigrenze der Migration: Identität, No-Replace-Umbenennen, Attribute, Zeiten.

Die Engine (``forward``, ``rollback``, ``plan``, ``runner``, ``journal``) fasst Dateien
nur über dieses Modul an; es spricht ausschließlich mit dem Kern-Port
(``core.core_files.core_files``) und seiner Migrations-Facette
(``files_port.migration_files``). Die Primitiven selbst liegen in ``bw_gui.files``
(``metadata``, ``move``; dorthin aus diesem Modul hochgezogen, bw-gui-Plan 4.1a/B3).

Sicherheitsregeln (Plan, Abschnitt 2.4):

* **Nie überschreiben.** :func:`rename_no_replace` ist die einzige Umbenennung; ein
  vorhandenes Ziel ist ``CoreFileExistsError`` (Windows ``os.rename``, POSIX ``link`` +
  ``unlink``: nicht atomar, den Zwischenzustand mit zwei Namen auf derselben Datei
  erkennt die Recovery). Ersetzen oder atomares Schreiben nutzt die Migration nicht.
* **Identität = Hash + Inode.** :class:`FileIdentity` kombiniert Inhalt (SHA-256,
  Größe, ``mtime_ns``) mit ``dev``/``ino`` (Windows: Datei-ID). ``atime`` gehört bewusst
  nicht dazu, weil Lesen sie verändern darf.
* **Metadaten** werden explizit gesetzt (keine Abhängigkeit vom Verhalten einzelner
  Kopier-APIs); Fehlschläge melden die Aufrufer als Warnung.

Fehler sind die des Kern-Ports (``CoreFileMissingError``, ``CoreFileExistsError``,
``CoreFileError``), nie ``OSError``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..content_hash import sha256_hex
from ..core_files import core_files
from .files_port import FileStat, migration_files


@dataclass(frozen=True)
class FileIdentity:
    """Inhalt plus Dateisystem-Identität einer Datei (ohne `atime`)."""

    size: int
    mtime_ns: int
    sha256: str
    dev: int
    ino: int

    def has_inode(self) -> bool:
        """Ob eine verlässliche Inode/File-ID verfügbar ist (``ino == 0``: nein)."""
        return self.ino != 0

    def as_dict(self) -> dict:
        return {"size": self.size, "mtime_ns": self.mtime_ns, "sha256": self.sha256, "dev": self.dev, "ino": self.ino}

    @classmethod
    def from_dict(cls, data: dict) -> "FileIdentity":
        return cls(int(data["size"]), int(data["mtime_ns"]), str(data["sha256"]), int(data["dev"]), int(data["ino"]))


class ChangedDuringRead(Exception):
    """Die Datei hat sich während des Lesens verändert."""


def stat(path: Path, *, follow_links: bool = True) -> FileStat:
    """Ein ``stat`` von *path* (``follow_links=False``: den Link selbst).

    Raises:
        CoreFileMissingError: *path* fehlt.
    """
    return migration_files().stat(path, follow_links=follow_links)


def read_with_identity(path: Path) -> tuple[bytes, FileIdentity]:
    """Liest eine Datei und liefert Bytes samt Identität.

    ``stat`` vor und nach dem Lesen muss übereinstimmen (Größe, ``mtime_ns``, Inode);
    sonst wurde die Datei während des Lesens verändert (:class:`ChangedDuringRead`).

    Raises:
        CoreFileMissingError: *path* fehlt.
        ChangedDuringRead: siehe oben.
    """
    before = stat(path)
    data = core_files().read_bytes(path)
    after = stat(path)
    if (before.size, before.mtime_ns, before.ino) != (after.size, after.mtime_ns, after.ino):
        raise ChangedDuringRead(str(path))
    return data, FileIdentity(after.size, after.mtime_ns, sha256_hex(data), after.dev, after.ino)


def identity_of(path: Path) -> FileIdentity:
    """Identität einer Datei (liest den Inhalt)."""
    return read_with_identity(path)[1]


def same_inode(path_a: Path, path_b: Path) -> bool:
    """Ob zwei Pfade auf dieselbe Datei zeigen (nur mit verfügbarer Inode/File-ID)."""
    stat_a, stat_b = stat(path_a), stat(path_b)
    return stat_a.ino != 0 and (stat_a.dev, stat_a.ino) == (stat_b.dev, stat_b.ino)


def exists(path: Path) -> bool:
    """Ob *path* existiert (Datei oder Ordner)."""
    return core_files().exists(path)


def read_bytes(path: Path) -> bytes:
    """Der Inhalt von *path*.

    Raises:
        CoreFileMissingError: *path* fehlt.
    """
    return core_files().read_bytes(path)


def remove(path: Path) -> None:
    """Löscht die Datei *path*; eine fehlende ist ein Fehler (die Engine prüft vorher).

    Raises:
        CoreFileMissingError: *path* fehlt.
    """
    core_files().delete_file(path)


def ensure_dir(path: Path) -> None:
    """Legt den Ordner *path* samt Eltern an, falls er fehlt."""
    core_files().ensure_dir(path)


def real_path(path: Path) -> Path:
    """Absoluter Pfad mit aufgelösten Links (wie ``Path.resolve()``, nicht strikt)."""
    return core_files().real_path(path)


def rename_no_replace(src: Path, dst: Path) -> None:
    """Benennt *src* in *dst* um, ohne ein bestehendes *dst* je zu überschreiben.

    Raises:
        CoreFileExistsError: *dst* existiert bereits (*src* bleibt unverändert).
    """
    migration_files().rename_no_replace(src, dst)


def write_new_file(path: Path, data: bytes) -> FileIdentity:
    """Legt eine Datei exklusiv an, schreibt, ``fsync``-t und liefert ihre Identität.

    Raises:
        CoreFileExistsError: *path* existiert bereits.
    """
    result = migration_files().create_new_file(path, data)
    return FileIdentity(result.size, result.mtime_ns, sha256_hex(data), result.dev, result.ino)


def is_link_or_reparse(path: Path) -> bool:
    """Symlink, Junction oder anderer Reparse Point (wird nie betreten/migriert)."""
    return stat(path, follow_links=False).is_link_or_reparse


def is_readonly(path: Path) -> bool:
    """Ob die Datei schreibgeschützt ist (Windows-Read-only-Attribut bzw. kein Schreibbit)."""
    return stat(path).readonly


def set_readonly(path: Path, readonly: bool) -> None:
    """Setzt bzw. entfernt den Schreibschutz explizit."""
    migration_files().set_readonly(path, readonly)


def set_windows_attributes(path: Path, attributes: int) -> bool:
    """Überträgt Hidden/System/Archive auf *path* (ohne Read-only zu berühren).

    Returns:
        ``True`` bei Erfolg oder wenn nichts zu tun ist (POSIX).
    """
    return migration_files().transfer_attributes(path, attributes)


def set_times(path: Path, atime_ns: int, mtime_ns: int) -> None:
    """Setzt `atime`/`mtime` explizit."""
    migration_files().set_times(path, atime_ns, mtime_ns)


def set_creation_time(path: Path, creation_ns: int | None) -> bool:
    """Setzt die Erstellungszeit (best effort, nur Windows). ``False`` bei Fehlschlag."""
    return migration_files().set_creation_time(path, creation_ns)

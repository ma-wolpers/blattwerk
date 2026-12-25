"""The core's only way to the file system: the ``CoreFiles`` port (Prinzip F, bw-gui plan 4.2/4.3).

The core never imports ``bw_gui`` (``import bw_gui`` loads Tk, and the core must stay
usable without it). It reaches files through this port instead. Every start point
sets the port exactly once before the core touches a file:

* the app (``blattwerk.py``), both CLIs and the tools under ``tools/`` call
  ``blattwerk.storage.core_files_adapter.install_core_files()``;
* the tests do the same in ``tests/conftest.py``.

Without that call the first file access raises :class:`CoreFilesNotConfigured`, never a
silent fallback (user decision 2026-12-25: "beim Start gesetzt", like bw-gui's own
process-wide ``configure_app``). Threads share the port. The core starts programs
(the PDF browser) only through :meth:`CoreFiles.run_program`; the one exception is the
long-running DevTools browser in ``chromium_pipe``, which needs ``subprocess.Popen``
with an inherited pipe pair (counted opt-out there).

The port raises only the errors defined here. They deliberately do not inherit from
``OSError``: a forgotten ``except OSError`` in the core then shows up in review instead
of silently catching something else. The messages are German and meant for the user.

GRENZE: ``blattwerk.api`` (Tk-free by contract) does not set the port, because the
adapter imports ``bw_gui``. As long as the API exports no core function that touches
files this is no gap; a future API function with file access needs a Tk-free adapter.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol

__all__ = [
    "CoreFileDecodeError",
    "CoreFileError",
    "CoreFileExistsError",
    "CoreFileLockedError",
    "CoreFileMissingError",
    "CoreFiles",
    "CoreFilesNotConfigured",
    "ProgramOutput",
    "core_files",
    "use_core_files",
]


class CoreFileError(Exception):
    """A file operation of the core failed; ``str(error)`` is the German user message.

    Attributes:
        path: The file or folder concerned (``None`` if there is none).
    """

    def __init__(self, message: str, *, path: Path | str | None = None) -> None:
        """Store *message* and *path*.

        Args:
            message: German text for the user.
            path: The file or folder concerned.
        """
        super().__init__(message)
        self.path = Path(path) if path is not None else None


class CoreFileMissingError(CoreFileError):
    """The file or folder does not exist."""


class CoreFileExistsError(CoreFileError):
    """The target exists and the operation must not replace it."""


class CoreFileLockedError(CoreFileError):
    """Another program holds the file open (e.g. a PDF viewer)."""


class CoreFileDecodeError(CoreFileError):
    """The bytes are no valid UTF-8 text."""


class CoreFilesNotConfigured(RuntimeError):
    """A start point forgot ``install_core_files()``; a programming error, not a user error."""


class ProgramOutput(Protocol):
    """Result of :meth:`CoreFiles.run_program`: exit code and raw output of the program."""

    returncode: int
    stdout: bytes
    stderr: bytes


class CoreFiles(Protocol):
    """What the core may ask of the file system. Implemented in ``blattwerk/storage``.

    Paths of bundled program files ("assets") are given relative to the program folder,
    e.g. ``"assets/mathjax"`` or ``"data/operatoren/mathematik.json"``; a name may not
    leave the program folder.
    """

    def read_text(self, path: Path) -> str:
        """Return the UTF-8 text of *path* (universal newlines, a BOM is kept).

        Raises:
            CoreFileMissingError: *path* does not exist.
            CoreFileDecodeError: the bytes are no valid UTF-8.
            CoreFileError: any other reason it cannot be read.
        """
        ...

    def read_bytes(self, path: Path) -> bytes:
        """Return the content of *path*.

        Raises:
            CoreFileMissingError: *path* does not exist.
            CoreFileError: any other reason it cannot be read.
        """
        ...

    def modified_ns(self, path: Path) -> int | None:
        """Return the modification time of *path* in nanoseconds, ``None`` if it is missing.

        Raises:
            CoreFileError: *path* exists but cannot be examined.
        """
        ...

    def exists(self, path: Path) -> bool:
        """Whether *path* exists (file or folder)."""
        ...

    def is_file(self, path: Path) -> bool:
        """Whether *path* is an existing file."""
        ...

    def is_dir(self, path: Path) -> bool:
        """Whether *path* is an existing folder."""
        ...

    def find_files(self, folder: Path, pattern: str) -> list[Path]:
        """Return the files in *folder* matching *pattern* (not recursive), sorted; ``[]`` if missing.

        Raises:
            CoreFileError: *folder* exists but cannot be listed.
        """
        ...

    def real_path(self, path: Path) -> Path:
        """Return the absolute path with links followed (``Path.resolve`` without ``strict``).

        Raises:
            CoreFileError: the path cannot be examined.
        """
        ...

    def program_root(self) -> Path:
        """Return the program folder (the repository checkout Blattwerk runs from)."""
        ...

    def asset_path(self, name: str) -> Path:
        """Return the path of the existing bundled file or folder *name*, for libraries.

        Raises:
            ValueError: *name* leaves the program folder.
            CoreFileMissingError: the asset does not exist (incomplete checkout).
        """
        ...

    def scratch_dir(self, prefix: str) -> AbstractContextManager[Path]:
        """Context manager: a fresh private temp folder, removed with its content afterwards.

        A removal error after success is only logged (Chromium's crash handler may hold a
        file for a moment); after a failure the original error stays primary.

        Raises:
            CoreFileError: the folder cannot be created.
        """
        ...

    def prepare_export_target(self, target: Path) -> Path:
        """Apply the locked-target setting to *target* before anything is rendered.

        Returns:
            *target*, or under „Als ‚Name (neu)‘ speichern“ the first free alternate name
            if *target* is open in another program.

        Raises:
            CoreFileLockedError: locked and the setting is „Fehler melden“ (or no
                alternate name is free).
            CoreFileError: the target cannot be examined.
        """
        ...

    def publish_export(self, target: Path, data: bytes, *, kind: str) -> Path:
        """Write the finished export *data* onto *target* in one step; returns the path written.

        The locked-target setting applies again (a lock may appear during a long build);
        nothing is opened afterwards, that is the caller's decision.

        Args:
            target: The (already validated) export target.
            data: The complete file content.
            kind: Content kind (``"pdf"``, ``"html"``, ``"png"``, ``"pptx"``).

        Raises:
            CoreFileLockedError: the target stays locked under „Fehler melden“.
            CoreFileError: any other reason it cannot be written.
        """
        ...

    def write_bytes(self, path: Path, data: bytes) -> None:
        """Write *data* to *path* atomically (hidden sibling, then replace); creates the folder.

        For the core's own files (work files in a scratch folder, the computation cache);
        an export target goes through :meth:`publish_export`, which applies the
        locked-target setting.

        Raises:
            CoreFileLockedError: *path* is open in another program.
            CoreFileError: any other reason it cannot be written.
        """
        ...

    def replace_file(self, source: Path, target: Path) -> None:
        """Move *source* onto *target*, replacing it in one step (same folder or drive).

        Raises:
            CoreFileMissingError: *source* does not exist.
            CoreFileLockedError: *target* stays locked.
            CoreFileError: any other reason it cannot be moved.
        """
        ...

    def delete_file(self, path: Path, *, missing_ok: bool = False) -> None:
        """Delete the file *path*.

        Raises:
            CoreFileMissingError: *path* does not exist and *missing_ok* is false.
            CoreFileError: any other reason it cannot be deleted.
        """
        ...

    def ensure_dir(self, path: Path) -> Path:
        """Create the folder *path* with its parents if needed and return it.

        Raises:
            CoreFileError: it cannot be created (a file of that name, no permission).
        """
        ...

    def run_program(
        self, args: Sequence[str | Path], *, timeout: float, env: Mapping[str, str] | None = None
    ) -> ProgramOutput:
        """Run *args* without a console window, wait at most *timeout* seconds.

        Args:
            args: Program and arguments; no shell is involved.
            timeout: Seconds until the program is stopped.
            env: The program's complete environment (``None`` = inherit).

        Returns:
            Exit code and raw output; a non-zero exit code is returned, not raised.

        Raises:
            CoreFileError: the program did not finish in time or could not be started.
        """
        ...

    def read_asset_bytes(self, name: str) -> bytes:
        """Return the content of the bundled file *name*, read once per process.

        Only for files that never change while the program runs (fonts, licences).
        Files a developer edits live (``assets/worksheet.css``) are read with
        :meth:`read_text` on :meth:`asset_path`, so a change is seen.

        Raises:
            ValueError: *name* leaves the program folder.
            CoreFileMissingError: the asset does not exist.
            CoreFileError: any other reason it cannot be read.
        """
        ...


_files: CoreFiles | None = None


def use_core_files(files: CoreFiles) -> None:
    """Set the port for this process; start points call this once, tests per session.

    Args:
        files: The implementation (``BwGuiCoreFiles`` outside of tests).
    """
    global _files
    _files = files


def core_files() -> CoreFiles:
    """Return the port set by the start point.

    Raises:
        CoreFilesNotConfigured: no start point has called :func:`use_core_files`.
    """
    if _files is None:
        raise CoreFilesNotConfigured(
            "Blattwerk-Kern ohne Dateizugang: Der Startpunkt muss "
            "blattwerk.storage.core_files_adapter.install_core_files() aufrufen."
        )
    return _files

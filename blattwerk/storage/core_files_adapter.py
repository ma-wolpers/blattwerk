"""``CoreFiles`` on top of ``bw_gui.files``: the one implementation of the core's file port.

The core (``blattwerk/core``, ``blattwerk/styles``) never imports ``bw_gui``; it asks
``core.core_files.core_files()``. This module answers with ``bw_gui.files`` and turns
every ``FileServiceError`` into the core's own error of the same meaning, so the core
never sees a bw-gui type (same rule as Kursplaner's ``infrastructure/storage.py``).

Start points call :func:`install_core_files` once (GUI composition root
``bootstrap.wiring.build_gui_dependencies``, CLIs, tools, ``tests/conftest.py``). It also
configures the bw-gui app context (``configure_app``): ``ExportService`` needs it, and in
a ``ModuleHost`` every module configures it while it is built (bw-gui
``MODULE_HOST_CONTRACT.md``, invariant 4).
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from bw_gui.files import (
    AssetRoot,
    ExportService,
    ExternalOpener,
    FileAlreadyExistsError,
    FileLockedError,
    FileMissingError,
    FileParseError,
    FileServiceError,
    read_bytes,
    OnExisting,
    bytes_writer,
    configure_app,
    read_text,
    scratch_dir,
)
from bw_gui.files import query as file_query

from ..core.core_files import (
    CoreFileDecodeError,
    CoreFileError,
    CoreFileExistsError,
    CoreFileLockedError,
    CoreFileMissingError,
    use_core_files,
)
from ..app_info import APP_INFO
from .state_location import PROGRAM_ROOT

EXPORT_KINDS = ("pdf", "html", "png", "pptx")
"""Inhaltsarten, die Blattwerk exportiert (ZIP ist ein Behälter, keine Art); mit ``pdf``
bietet der Einstellungsdialog die bw-gui-Export-Felder an."""

_TRANSLATION: tuple[tuple[type[FileServiceError], type[CoreFileError]], ...] = (
    (FileMissingError, CoreFileMissingError),
    (FileAlreadyExistsError, CoreFileExistsError),
    (FileLockedError, CoreFileLockedError),
    (FileParseError, CoreFileDecodeError),
)
"""bw-gui error → core error; the first matching row wins, anything else is ``CoreFileError``."""


def core_error_for(error: FileServiceError) -> CoreFileError:
    """Return the core error with the same meaning, message and path as *error*.

    Args:
        error: What ``bw_gui.files`` raised.

    Example:
        >>> type(core_error_for(FileMissingError("weg", path="a.md"))).__name__
        'CoreFileMissingError'
    """
    for source, target in _TRANSLATION:
        if isinstance(error, source):
            return target(str(error), path=error.path)
    return CoreFileError(str(error), path=error.path)


@contextmanager
def _translated() -> Iterator[None]:
    """Re-raise a ``FileServiceError`` as the matching core error (cause kept)."""
    try:
        yield
    except FileServiceError as error:
        raise core_error_for(error) from error


@contextmanager
def _translated_scratch_dir(prefix: str) -> Iterator[Path]:
    """``files.scratch_dir`` with creation and clean-up errors as core errors.

    The block itself only calls port methods, which translate already; a
    ``FileServiceError`` here therefore comes from creating or removing the folder.
    """
    with _translated(), scratch_dir(prefix) as folder:
        yield folder


class BwGuiCoreFiles:
    """The ``CoreFiles`` port implemented with ``bw_gui.files`` (see ``core/core_files.py``)."""

    def __init__(self, export_service: Callable[[], ExportService] = ExportService) -> None:
        """Bind the bundled files to the program folder and choose the export service.

        Args:
            export_service: Builds the ``ExportService`` per export (it reads the configured
                app context); tests pass one with a fake lock probe.
        """
        self._assets = AssetRoot(__file__, "../..")
        self._export_service = export_service

    def read_text(self, path: Path) -> str:
        """See ``CoreFiles.read_text``."""
        with _translated():
            return read_text(Path(path))

    def read_bytes(self, path: Path) -> bytes:
        """See ``CoreFiles.read_bytes``."""
        with _translated():
            return read_bytes(Path(path))

    def modified_ns(self, path: Path) -> int | None:
        """See ``CoreFiles.modified_ns``."""
        with _translated():
            entry = file_query.file_entry(Path(path))
        return None if entry is None else entry.mtime_ns

    def exists(self, path: Path) -> bool:
        """See ``CoreFiles.exists``."""
        return file_query.exists(Path(path))

    def is_file(self, path: Path) -> bool:
        """See ``CoreFiles.is_file``."""
        return file_query.is_file(Path(path))

    def is_dir(self, path: Path) -> bool:
        """See ``CoreFiles.is_dir``."""
        return file_query.is_dir(Path(path))

    def find_files(self, folder: Path, pattern: str) -> list[Path]:
        """See ``CoreFiles.find_files``."""
        with _translated():
            return file_query.find_files(Path(folder), pattern)

    def real_path(self, path: Path) -> Path:
        """See ``CoreFiles.real_path``."""
        with _translated():
            return file_query.real_path(Path(path))

    def program_root(self) -> Path:
        """See ``CoreFiles.program_root``."""
        return PROGRAM_ROOT

    def asset_path(self, name: str) -> Path:
        """See ``CoreFiles.asset_path``."""
        with _translated():
            return self._assets.path_for_library(name)

    def scratch_dir(self, prefix: str):
        """See ``CoreFiles.scratch_dir``."""
        return _translated_scratch_dir(prefix)

    def prepare_export_target(self, target: Path) -> Path:
        """See ``CoreFiles.prepare_export_target``."""
        with _translated():
            return self._export_service().prepare_target(Path(target))

    def publish_export(self, target: Path, data: bytes, *, kind: str) -> Path:
        """See ``CoreFiles.publish_export`` (``ExportService.export_file`` without post action)."""
        result = self._export_service().export_file(
            kind, Path(target), bytes_writer(data), on_existing=OnExisting.REPLACE, post_action=False
        )
        if result.failures:
            error = result.failures[0].error
            if isinstance(error, FileServiceError):
                raise core_error_for(error) from error
            raise CoreFileError(f"Export fehlgeschlagen: {error}", path=target) from error
        return result.artifacts[0].path

    def read_asset_bytes(self, name: str) -> bytes:
        """See ``CoreFiles.read_asset_bytes``."""
        with _translated():
            return self._assets.read_bytes(name)


def install_core_files(*, external_opener: ExternalOpener | None = None) -> None:
    """Set up the file layer: bw-gui app context and the core's file port.

    Every start point calls this before core work; calling it again (tests, a module
    rebuilt by a host) replaces both, the export settings snapshot stays.

    Args:
        external_opener: Opener for PDFs after an export; ``None`` = the system default
            application. Tests pass ``bw_gui.testing.external_open.RecordingOpener``.
    """
    configure_app(APP_INFO.name, EXPORT_KINDS, external_opener=external_opener)
    use_core_files(BwGuiCoreFiles())

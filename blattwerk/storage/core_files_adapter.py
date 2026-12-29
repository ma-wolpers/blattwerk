"""``CoreFiles`` on top of ``bw_gui.files``: the one implementation of the core's file port.

The core (``blattwerk/core``, ``blattwerk/styles``) never imports ``bw_gui``; it asks
``core.core_files.core_files()``. This module answers with ``bw_gui.files`` and turns
every ``FileServiceError`` into the core's own error of the same meaning, so the core
never sees a bw-gui type (same rule as Kursplaner's ``infrastructure/storage.py``).

Start points call :func:`install_core_files` once (GUI composition root
``bootstrap.wiring.build_gui_dependencies``, CLIs, tools, ``tests/conftest.py``). It also
configures the bw-gui app context (``configure_app``): ``ExportService`` needs it, and in
a ``ModuleHost`` every module configures it while it is built (bw-gui
``MODULE_HOST_CONTRACT.md``, invariant 4). ``blattwerk.api`` calls only
:func:`install_core_port` (the port without the app context), because it runs on behalf
of another program whose context must stay.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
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
    OnExisting,
    ProgramResult,
    atomic_write_bytes,
    bytes_writer,
    configure_app,
    delete_file,
    ensure_dir,
    move,
    read_bytes,
    read_text,
    run_program,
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
def translated_errors() -> Iterator[None]:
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
    with translated_errors(), scratch_dir(prefix) as folder:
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
        with translated_errors():
            return read_text(Path(path))

    def read_bytes(self, path: Path) -> bytes:
        """See ``CoreFiles.read_bytes``."""
        with translated_errors():
            return read_bytes(Path(path))

    def modified_ns(self, path: Path) -> int | None:
        """See ``CoreFiles.modified_ns``."""
        with translated_errors():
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
        with translated_errors():
            return file_query.find_files(Path(folder), pattern)

    def real_path(self, path: Path) -> Path:
        """See ``CoreFiles.real_path``."""
        with translated_errors():
            return file_query.real_path(Path(path))

    def program_root(self) -> Path:
        """See ``CoreFiles.program_root``."""
        return PROGRAM_ROOT

    def asset_path(self, name: str) -> Path:
        """See ``CoreFiles.asset_path``."""
        with translated_errors():
            return self._assets.path_for_library(name)

    def scratch_dir(self, prefix: str):
        """See ``CoreFiles.scratch_dir``."""
        return _translated_scratch_dir(prefix)

    def prepare_export_target(self, target: Path) -> Path:
        """See ``CoreFiles.prepare_export_target``."""
        with translated_errors():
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

    def write_bytes(self, path: Path, data: bytes) -> None:
        """See ``CoreFiles.write_bytes`` (``files.atomic_write_bytes``, replacing)."""
        with translated_errors():
            atomic_write_bytes(Path(path), data, on_existing=OnExisting.REPLACE)

    def replace_file(self, source: Path, target: Path) -> None:
        """See ``CoreFiles.replace_file`` (``files.move``, replacing)."""
        with translated_errors():
            move(Path(source), Path(target), on_existing=OnExisting.REPLACE)

    def delete_file(self, path: Path, *, missing_ok: bool = False) -> None:
        """See ``CoreFiles.delete_file``."""
        with translated_errors():
            delete_file(Path(path), missing_ok=missing_ok)

    def ensure_dir(self, path: Path) -> Path:
        """See ``CoreFiles.ensure_dir``."""
        with translated_errors():
            return ensure_dir(Path(path))

    def run_program(
        self, args: Sequence[str | Path], *, timeout: float, env: Mapping[str, str] | None = None
    ) -> ProgramResult:
        """See ``CoreFiles.run_program`` (``files.run_program``; timeout and start errors translated)."""
        with translated_errors():
            return run_program(args, timeout=timeout, env=env)

    def read_asset_bytes(self, name: str) -> bytes:
        """See ``CoreFiles.read_asset_bytes``."""
        with translated_errors():
            return self._assets.read_bytes(name)


def install_core_files(*, external_opener: ExternalOpener | None = None) -> None:
    """Set up the file layer: bw-gui app context, the core's file port and its migration facet.

    Every start point calls this before core work; calling it again (tests, a module
    rebuilt by a host) replaces both, the export settings snapshot stays.

    Args:
        external_opener: Opener for PDFs after an export; ``None`` = the system default
            application. Tests pass ``bw_gui.testing.external_open.RecordingOpener``.
    """
    configure_app(APP_INFO.name, EXPORT_KINDS, external_opener=external_opener)
    install_core_port()


def install_core_port() -> None:
    """Set only the core's file port and its migration facet, never the bw-gui app context.

    The one place that knows what the port consists of: :func:`install_core_files`
    builds on it, and ``blattwerk.api`` calls it when another program uses Blattwerk
    before (or without) Blattwerk's own start point. bw-gui keeps one app context per
    process, and in a ``ModuleHost`` it belongs to the module that is shown
    (``MODULE_HOST_CONTRACT.md``, invariant 4), so code running on behalf of another
    program must not call ``configure_app``. Reading and writing files need no context;
    only exports do (``bw_gui/files/context.py``).

    Calling it again replaces the port with an equal one; it never raises.
    """
    from .migration_files_adapter import install_migration_files  # imports this module

    use_core_files(BwGuiCoreFiles())
    install_migration_files()

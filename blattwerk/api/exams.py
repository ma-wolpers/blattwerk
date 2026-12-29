"""Exams for other programs: the manifest of a `.kbw` and editing its expectations.

The one implementation behind both ways in: Schulpilot's bridge Blattwerk → Korrektor
calls these functions directly, and the command lines ``exam_manifest_cli`` and
``exam_expectations_cli`` print their answers as JSON. Everything here answers with
plain data in the established JSON contracts; nothing is printed and no exception
leaves for a problem with the exam itself.

Contract (binding for every function of this module):

* **No Tk on import.** Storage modules (which import ``bw_gui`` and with it ``tkinter``)
  are imported inside the functions.
* **Never the bw-gui app context.** Blattwerk's core reaches files only through its
  port (`core/core_files.py`). If no start point of Blattwerk has set it yet, the first
  call sets it with `storage.core_files_adapter.install_core_port` - never with
  ``install_core_files``, because ``configure_app`` would take the process-wide app
  context away from the program that is shown (bw-gui ``MODULE_HOST_CONTRACT.md``,
  invariant 4).
* **Never changes the exam.** Editing returns the new text; the caller writes it, so
  saving, undo and redo stay one operation on its side. A backup is the only write,
  and only into Blattwerk's folder ``Sicherungen`` next to the exam, when the user's
  setting asks for it.
* **Answers, not exceptions.** Every answer carries ``schema``, ``version`` and
  ``errors`` (``[]`` when fine). Codes: manifest ``MF000`` unexpected failure, ``MF001``
  not an exam, ``MF002`` file missing; expectations ``EE000`` unexpected failure,
  ``EE001`` not an exam, ``EE002`` file missing, ``EE003`` file changed since it was
  read, ``EE004`` edit refused. ``MISSING_CODES``/``FAILURE_CODES`` group them for
  callers that need a status (the CLIs' exit codes).
* Synchronous and fast: no printing, no browser; one call reads the file once.

Answer shapes:

* :func:`exam_manifest`: the manifest of `core/exam_manifest.py` (schema
  ``blattwerk.exam-manifest``).
* :func:`expectation_view` (schema ``blattwerk.exam-expectations``): ``digest``
  (SHA-256 of the file's bytes, the identity of the version being edited), ``manifest``,
  ``kinds`` (the expectation kinds to choose from), ``targets`` (``code``, ``notes``,
  ``entries`` with raw ``text``, ``points``, ``path``, ``cap``, ``kind``) and ``backup``
  (whether the setting "Backup beim Speichern" is on). An exam with blocking diagnostics
  has no ``targets``; the reasons are in ``manifest["errors"]``.
* :func:`apply_expectation_edit`: the request is ``{"digest", "edits": [{"code",
  "notes", "items": [...]}]}`` with items like the entries plus ``index``
  (`core/expectation_editing.ItemEdit`). The answer adds ``text`` (the exact new file
  content, to be written as UTF-8 without touching line endings), its ``manifest`` and
  ``warnings``.
* :func:`backup_exam`: ``backup_path`` (the new copy, or ``None`` when the setting is
  off or there is nothing to copy).
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any

from blattwerk.core.document_semantics import type_for_path
from blattwerk.core.document_type_registry import solution_file_suffix
from blattwerk.core.exam_manifest import EXAM_TYPE, SCHEMA as MANIFEST_SCHEMA, VERSION as MANIFEST_VERSION
from blattwerk.core.exam_manifest import build_exam_manifest, build_exam_manifest_from_text, decimal_text
from blattwerk.core.expectation_editing import ExpectationEditError, ItemEdit, TargetEdit, edit_expectations
from blattwerk.core.expectation_kinds import EXPECTATION_KINDS
from blattwerk.core.expectation_source import TargetKey, read_source_targets

EXPECTATIONS_SCHEMA = "blattwerk.exam-expectations"
EXPECTATIONS_VERSION = 1
MISSING_CODES = frozenset({"MF002", "EE001", "EE002"})
"""Codes for "there is no such exam" (the CLIs exit with 1)."""
FAILURE_CODES = frozenset({"MF000", "EE000"})
"""Codes for an unexpected failure (the CLIs exit with 2)."""
_MANIFEST_CODES = ("MF002", "MF000")
_EXPECTATION_CODES = ("EE002", "EE000")


def ensure_core_files() -> None:
    """Make sure Blattwerk's core has its file port, without touching the bw-gui app context.

    A no-op when a start point of Blattwerk (its window, a CLI, the tests) has set it;
    otherwise `install_core_port` sets it (see module docstring, "Never the bw-gui app
    context"). Imported lazily, so importing this module loads no Tk.
    """
    from blattwerk.core.core_files import CoreFilesNotConfigured, core_files

    try:
        core_files()
    except CoreFilesNotConfigured:
        from blattwerk.storage.core_files_adapter import install_core_port

        install_core_port()


def exam_manifest(path: str | Path) -> dict[str, Any]:
    """The manifest of the exam at ``path`` (see module docstring); problems are ``errors``, never raised.

    ``solution_layout`` reads the solution PDF under the user's Blattwerk setting for its
    suffix (`solution_file_suffix`), the same name the export dialog proposes.
    """
    path = Path(path)

    def run() -> dict[str, Any]:
        from blattwerk.storage.local_config_store import load_user_preferences

        return build_exam_manifest(path, solution_suffix=solution_file_suffix(load_user_preferences()))

    return _guarded(path, _manifest_failure, _MANIFEST_CODES, run, check_type=False)


def expectation_view(path: str | Path) -> dict[str, Any]:
    """The editing view of the exam at ``path`` (see module docstring, ``expectation_view``)."""
    path = Path(path)
    return _guarded(path, _expectation_failure, _EXPECTATION_CODES, lambda: read_view(_read_bytes(path)))


def apply_expectation_edit(path: str | Path, request: Mapping[str, Any]) -> dict[str, Any]:
    """The new text of the exam at ``path`` for ``request``; the file itself stays unchanged."""
    path = Path(path)
    return _guarded(path, _expectation_failure, _EXPECTATION_CODES, lambda: apply_request(_read_bytes(path), request))


def backup_exam(path: str | Path) -> dict[str, Any]:
    """Copy the exam to ``Sicherungen`` if the user's setting asks for it; callers do this right before replacing it."""
    path = Path(path)

    def run() -> dict[str, Any]:
        from blattwerk.storage.document_backup import backup_if_enabled
        from blattwerk.storage.local_config_store import load_user_preferences

        copy = backup_if_enabled(path, load_user_preferences())
        return _expectation_answer(backup_path=None if copy is None else str(copy))

    return _guarded(path, _expectation_failure, _EXPECTATION_CODES, run)


def read_view(data: bytes) -> dict[str, Any]:
    """The editing view of an exam's bytes (module docstring, ``expectation_view``); needs the core port."""
    from blattwerk.storage.document_backup import backup_versions
    from blattwerk.storage.local_config_store import load_user_preferences

    text = data.decode("utf-8")
    manifest = build_exam_manifest_from_text(text)
    targets = [] if manifest["errors"] else read_source_targets(text)
    return _expectation_answer(
        digest=_digest(data),
        manifest=manifest,
        kinds=[{"key": kind.key, "label": kind.label, "symbol": kind.symbol, "deduction_only": kind.deduction_label is not None} for kind in EXPECTATION_KINDS],
        targets=[
            {"code": target.key.code, "notes": target.key.notes, "entries": [
                {"text": entry.text, "points": decimal_text(entry.item.points), "path": entry.item.path,
                 "cap": decimal_text(entry.item.cap), "kind": entry.item.kind}
                for entry in target.entries
            ]}
            for target in targets
        ],
        backup=backup_versions(load_user_preferences()) > 0,
    )


def apply_request(data: bytes, request: Mapping[str, Any]) -> dict[str, Any]:
    """The new text for an edit request on an exam's bytes (module docstring); refusals are ``errors``."""
    if request["digest"] != _digest(data):
        return _expectation_failure("EE003", "Die Blattwerk-Datei wurde inzwischen geändert.")
    edits = [
        TargetEdit(TargetKey(edit["code"], bool(edit.get("notes"))), tuple(_item(item) for item in edit["items"]))
        for edit in request["edits"]
    ]
    try:
        edited = edit_expectations(data.decode("utf-8"), edits)
    except ExpectationEditError as error:
        return _expectation_failure("EE004", str(error), target=error.key, position=error.position)
    return _expectation_answer(text=edited.text, manifest=build_exam_manifest_from_text(edited.text), warnings=list(edited.warnings))


def _guarded(path: Path, failure: Callable[[str, str], dict[str, Any]], codes: tuple[str, str],
             run: Callable[[], dict[str, Any]], *, check_type: bool = True) -> dict[str, Any]:
    """Set the port, check the file (type, existence) and turn any unexpected error into the failure answer.

    Args:
        path: The exam file.
        failure: Builds the answer for one problem in the contract of the caller.
        codes: ``(missing, unexpected)`` codes of that contract.
        run: Produces the answer once the file is known to exist.
        check_type: Off for the manifest: `build_exam_manifest` answers a foreign file
            itself (``MF001``), as it always did.
    """
    missing_code, unexpected = codes
    try:
        ensure_core_files()
        from blattwerk.core.core_files import core_files

        if check_type and type_for_path(path) != EXAM_TYPE:
            return failure("EE001", f"Keine Blattwerk-Klausur (.kbw): {path.name}")
        if not core_files().is_file(path):
            return failure(missing_code, f"Datei nicht gefunden: {path}")
        return run()
    except Exception as exc:  # noqa: BLE001 - every failure must reach the caller as an answer (contract)
        return failure(unexpected, f"{type(exc).__name__}: {exc}")


def _read_bytes(path: Path) -> bytes:
    """The exam's bytes through the core port."""
    from blattwerk.core.core_files import core_files

    return core_files().read_bytes(path)


def _manifest_failure(code: str, message: str) -> dict[str, Any]:
    """A manifest that only reports a problem (no tasks)."""
    return {"schema": MANIFEST_SCHEMA, "version": MANIFEST_VERSION,
            "errors": [{"code": code, "message": message, "line": None}], "tasks": [], "task_expectations": []}


def _expectation_answer(**fields: Any) -> dict[str, Any]:
    """An expectations answer with the common head; ``errors`` is always present."""
    return {"schema": EXPECTATIONS_SCHEMA, "version": EXPECTATIONS_VERSION, "errors": [], **fields}


def _expectation_failure(code: str, message: str, *, target: TargetKey | None = None, position: int | None = None) -> dict[str, Any]:
    """An expectations answer that only reports one problem."""
    named = None if target is None else {"code": target.code, "notes": target.notes}
    return _expectation_answer(errors=[{"code": code, "message": message, "target": named, "position": position}])


def _item(raw: Mapping[str, Any]) -> ItemEdit:
    """One requested expectation; numbers arrive as exact decimal strings."""
    points, cap = (None if raw.get(name) is None else Decimal(raw[name]) for name in ("points", "cap"))
    return ItemEdit(raw.get("index"), raw["text"], points, raw.get("path"), cap, raw.get("kind"))


def _digest(data: bytes) -> str:
    """SHA-256 of the file content, the identity of the version being edited."""
    return hashlib.sha256(data).hexdigest()

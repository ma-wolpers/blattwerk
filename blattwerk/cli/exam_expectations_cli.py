"""CLI bridge: read and edit the expectations of a Blattwerk exam (`.kbw`) as JSON (`expectation_editing`).

Used by the Korrektor like `exam_manifest_cli`. **Never changes the exam
itself**: the caller gets the new text and replaces the file, so that saving,
undo and redo are one and the same operation on its side::

    python -m blattwerk.cli.exam_expectations_cli --file X.kbw
    python -m blattwerk.cli.exam_expectations_cli --file X.kbw --request edit.json
    python -m blattwerk.cli.exam_expectations_cli --file X.kbw --backup

Every answer carries ``schema``, ``version`` and ``errors`` (each with
``code``, ``message`` and, if known, ``target`` and ``position``).

* **Read** adds ``digest`` (SHA-256 of the file's bytes), ``manifest``
  (`exam_manifest`), ``kinds`` (the expectation kinds to choose from),
  ``targets`` (``code``, ``notes``, ``entries`` with raw ``text``, ``points``,
  ``path``, ``cap``, ``kind``) and ``backup`` (whether the user's setting
  "Backup beim Speichern" is on). An exam with blocking diagnostics has no
  ``targets``; the reasons are in ``manifest["errors"]``.
* **Request** is ``{"digest", "edits": [{"code", "notes", "items": [...]}]}``
  with items like the entries plus ``index`` (`expectation_editing.ItemEdit`).
  The answer adds ``text`` (exact new file content, to be written as UTF-8
  without touching line endings), its ``manifest`` and ``warnings``. A digest
  that no longer matches the file is the error ``EE003``.
* **Backup** copies the exam to `Sicherungen` if the setting is on; the caller
  runs it right before replacing the file.

Codes: EE000 unexpected failure, EE001 no exam, EE002 file missing, EE003 file
changed, EE004 edit refused. Exit codes: 0 = answered (``errors`` may still
name a refused edit), 1 = no such exam, 2 = unexpected failure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path

from bw_gui.files import query as file_query
from bw_gui.files import read_bytes, read_text

from blattwerk.cli.json_output import print_json
from blattwerk.core.document_semantics import type_for_path
from blattwerk.core.exam_manifest import EXAM_TYPE, build_exam_manifest_from_text, decimal_text
from blattwerk.core.expectation_editing import ExpectationEditError, ItemEdit, TargetEdit, edit_expectations
from blattwerk.core.expectation_kinds import EXPECTATION_KINDS
from blattwerk.core.expectation_source import TargetKey, read_source_targets
from blattwerk.storage.core_files_adapter import install_core_files
from blattwerk.storage.document_backup import backup_if_enabled, backup_versions
from blattwerk.storage.local_config_store import load_user_preferences

SCHEMA = "blattwerk.exam-expectations"
VERSION = 1


def _answer(**fields) -> dict:
    """An answer with the common head; ``errors`` is always present."""
    return {"schema": SCHEMA, "version": VERSION, "errors": [], **fields}


def _failure(code: str, message: str, *, target: TargetKey | None = None, position: int | None = None) -> dict:
    """An answer that only reports one problem."""
    named = None if target is None else {"code": target.code, "notes": target.notes}
    return _answer(errors=[{"code": code, "message": message, "target": named, "position": position}])


def read_view(data: bytes) -> dict:
    """The editing view of an exam's bytes (see module docstring, "Read")."""
    text = data.decode("utf-8")
    manifest = build_exam_manifest_from_text(text)
    targets = [] if manifest["errors"] else read_source_targets(text)
    return _answer(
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


def apply_request(data: bytes, request: dict) -> dict:
    """The new text for an edit request (see module docstring, "Request"); refusals are ``errors``."""
    if request["digest"] != _digest(data):
        return _failure("EE003", "Die Blattwerk-Datei wurde inzwischen geändert.")
    edits = [
        TargetEdit(TargetKey(edit["code"], bool(edit.get("notes"))), tuple(_item(item) for item in edit["items"]))
        for edit in request["edits"]
    ]
    try:
        edited = edit_expectations(data.decode("utf-8"), edits)
    except ExpectationEditError as error:
        return _failure("EE004", str(error), target=error.key, position=error.position)
    return _answer(text=edited.text, manifest=build_exam_manifest_from_text(edited.text), warnings=list(edited.warnings))


def _item(raw: dict) -> ItemEdit:
    """One requested expectation; numbers arrive as exact decimal strings."""
    points, cap = (None if raw.get(name) is None else Decimal(raw[name]) for name in ("points", "cap"))
    return ItemEdit(raw.get("index"), raw["text"], points, raw.get("path"), cap, raw.get("kind"))


def _digest(data: bytes) -> str:
    """SHA-256 of the file content, the identity of the version being edited."""
    return hashlib.sha256(data).hexdigest()


def _run(path: Path, args: argparse.Namespace) -> dict:
    """The answer for a valid exam file."""
    if args.backup:
        copy = backup_if_enabled(path, load_user_preferences())
        return _answer(backup_path=None if copy is None else str(copy))
    data = read_bytes(path)
    return apply_request(data, json.loads(read_text(Path(args.request)))) if args.request else read_view(data)


def main(argv: list[str] | None = None) -> int:
    """Answer one read, edit or backup request on stdout; return the exit code (see module docstring)."""
    parser = argparse.ArgumentParser(prog="blattwerk-exam-expectations", description="Read or edit the expectations of a Blattwerk exam (.kbw) as JSON.")
    parser.add_argument("--file", required=True, help="Path to a Blattwerk exam (.kbw); it is never changed")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--request", help="Path to a JSON edit request")
    action.add_argument("--backup", action="store_true", help="Make a backup copy if the user's setting asks for one")
    parser.add_argument("--pretty", action="store_true", help="Indent the JSON for human inspection")
    args = parser.parse_args(argv)
    install_core_files()
    path = Path(args.file)
    if type_for_path(path) != EXAM_TYPE:
        payload, code = _failure("EE001", f"Keine Blattwerk-Klausur (.kbw): {path.name}"), 1
    elif not file_query.is_file(path):
        payload, code = _failure("EE002", f"Datei nicht gefunden: {path}"), 1
    else:
        try:
            payload, code = _run(path, args), 0
        except Exception as exc:  # noqa: BLE001 - every failure must still reach the caller as JSON
            payload, code = _failure("EE000", f"{type(exc).__name__}: {exc}"), 2
    print_json(payload, pretty=args.pretty)
    return code


if __name__ == "__main__":
    raise SystemExit(main())

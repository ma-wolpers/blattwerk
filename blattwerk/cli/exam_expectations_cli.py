"""CLI: read and edit the expectations of a Blattwerk exam (`.kbw`) as JSON (`blattwerk.api.exams`).

A command-line adapter onto `blattwerk.api` (one implementation for both ways in; the
answer shapes and error codes are documented there). **Never changes the exam itself**:
the caller gets the new text and replaces the file, so that saving, undo and redo are
one and the same operation on its side::

    python -m blattwerk.cli.exam_expectations_cli --file X.kbw
    python -m blattwerk.cli.exam_expectations_cli --file X.kbw --request edit.json
    python -m blattwerk.cli.exam_expectations_cli --file X.kbw --backup

Without an option it prints the editing view (`expectation_view`); ``--request``
prints the new text for an edit request (`apply_expectation_edit`); ``--backup`` makes
a backup copy if the user's setting asks for one (`backup_exam`), right before the
caller replaces the file.

Exit codes: 0 = answered (``errors`` may still name a refused edit), 1 = no such exam,
2 = unexpected failure.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from bw_gui.files import read_text

from blattwerk.api.exams import (
    EXPECTATIONS_SCHEMA,
    EXPECTATIONS_VERSION,
    FAILURE_CODES,
    MISSING_CODES,
    apply_expectation_edit,
    backup_exam,
    expectation_view,
)
from blattwerk.cli.json_output import exit_code, print_json
from blattwerk.storage.core_files_adapter import install_core_files

SCHEMA = EXPECTATIONS_SCHEMA
VERSION = EXPECTATIONS_VERSION


def _answer_for(args: argparse.Namespace) -> dict:
    """The API answer for the chosen action; a request file that cannot be read is an ``EE000`` failure."""
    if args.backup:
        return backup_exam(args.file)
    if args.request:
        try:
            request = json.loads(read_text(Path(args.request)))
        except Exception as exc:  # noqa: BLE001 - every failure must still reach the caller as JSON
            return {"schema": SCHEMA, "version": VERSION, "errors": [
                {"code": "EE000", "message": f"{type(exc).__name__}: {exc}", "target": None, "position": None}]}
        return apply_expectation_edit(args.file, request)
    return expectation_view(args.file)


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
    payload = _answer_for(args)
    print_json(payload, pretty=args.pretty)
    return exit_code(payload, missing=MISSING_CODES, failed=FAILURE_CODES)


if __name__ == "__main__":
    raise SystemExit(main())

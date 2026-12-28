"""CLI bridge: the evaluation data of a Blattwerk exam (`.kbw`) as JSON on stdout (`exam_manifest`).

Used by the Korrektor (sibling repo), which does not have Blattwerk installed
and runs this with Blattwerk's own venv::

    python -m blattwerk.cli.exam_manifest_cli --file "Klausur.kbw"

Output is always one UTF-8 JSON object. Exit codes: 0 = manifest written
(it may still carry ``errors`` - blocking diagnostics of the exam), 1 = file
missing, 2 = unexpected failure (``{"schema", "version", "errors": [...]}``
with code ``MF000`` and the exception text).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from bw_gui.files import query as file_query

from blattwerk.cli.json_output import print_json
from blattwerk.core.exam_manifest import SCHEMA, VERSION, build_exam_manifest
from blattwerk.storage.core_files_adapter import install_core_files


def _failure(code: str, message: str) -> dict:
    """A manifest that only reports a problem (no tasks)."""
    return {"schema": SCHEMA, "version": VERSION, "errors": [{"code": code, "message": message, "line": None}], "tasks": [], "task_expectations": []}


def main(argv: list[str] | None = None) -> int:
    """Parse ``--file`` (and ``--pretty``), print the manifest, return the exit code (see module docstring)."""
    parser = argparse.ArgumentParser(prog="blattwerk-exam-manifest", description="Emit the evaluation data of a Blattwerk exam (.kbw) as JSON.")
    parser.add_argument("--file", required=True, help="Path to a Blattwerk exam (.kbw)")
    parser.add_argument("--pretty", action="store_true", help="Indent the JSON for human inspection")
    args = parser.parse_args(argv)
    install_core_files()
    path = Path(args.file)
    if not file_query.is_file(path):
        payload, code = _failure("MF002", f"Datei nicht gefunden: {path}"), 1
    else:
        try:
            payload, code = build_exam_manifest(path), 0
        except Exception as exc:  # noqa: BLE001 - every failure must still reach the caller as JSON
            payload, code = _failure("MF000", f"{type(exc).__name__}: {exc}"), 2
    print_json(payload, pretty=args.pretty)
    return code


if __name__ == "__main__":
    raise SystemExit(main())

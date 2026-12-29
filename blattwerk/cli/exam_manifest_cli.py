"""CLI: the evaluation data of a Blattwerk exam (`.kbw`) as JSON on stdout (`blattwerk.api.exams.exam_manifest`).

A command-line adapter onto `blattwerk.api` (one implementation for both ways in;
the contract and the error codes are documented there)::

    python -m blattwerk.cli.exam_manifest_cli --file "Klausur.kbw"

Output is always one UTF-8 JSON object. Exit codes: 0 = manifest written
(it may still carry ``errors`` - blocking diagnostics of the exam), 1 = file
missing, 2 = unexpected failure (code ``MF000`` with the exception text).
"""

from __future__ import annotations

import argparse

from blattwerk.api.exams import FAILURE_CODES, MISSING_CODES, exam_manifest
from blattwerk.cli.json_output import exit_code, print_json
from blattwerk.storage.core_files_adapter import install_core_files


def main(argv: list[str] | None = None) -> int:
    """Parse ``--file`` (and ``--pretty``), print the manifest, return the exit code (see module docstring)."""
    parser = argparse.ArgumentParser(prog="blattwerk-exam-manifest", description="Emit the evaluation data of a Blattwerk exam (.kbw) as JSON.")
    parser.add_argument("--file", required=True, help="Path to a Blattwerk exam (.kbw)")
    parser.add_argument("--pretty", action="store_true", help="Indent the JSON for human inspection")
    args = parser.parse_args(argv)
    install_core_files()
    payload = exam_manifest(args.file)
    print_json(payload, pretty=args.pretty)
    return exit_code(payload, missing=MISSING_CODES, failed=FAILURE_CODES)


if __name__ == "__main__":
    raise SystemExit(main())

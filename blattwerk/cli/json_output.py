"""Output of the JSON command lines for sibling programs: always one UTF-8 JSON object on stdout."""

from __future__ import annotations

import json
import sys
from collections.abc import Collection


def exit_code(payload: dict, *, missing: Collection[str], failed: Collection[str]) -> int:
    """Exit code for an answer of `blattwerk.api`: 2 if an error code is in ``failed``, 1 if in ``missing``, else 0.

    0 also covers answers whose ``errors`` report a problem *of the exam* (blocking
    diagnostics, a refused edit): the command answered, the caller reads ``errors``.
    """
    codes = {str(error.get("code")) for error in payload.get("errors", [])}
    if codes & set(failed):
        return 2
    return 1 if codes & set(missing) else 0


def print_json(payload: dict, *, pretty: bool = False) -> None:
    """Print ``payload`` as one UTF-8 JSON object (Windows consoles default to a legacy code page).

    Args:
        payload: JSON-serialisable answer.
        pretty: Indent for human inspection.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2 if pretty else None))

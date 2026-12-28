"""Output of the JSON command lines for sibling programs: always one UTF-8 JSON object on stdout."""

from __future__ import annotations

import json
import sys


def print_json(payload: dict, *, pretty: bool = False) -> None:
    """Print ``payload`` as one UTF-8 JSON object (Windows consoles default to a legacy code page).

    Args:
        payload: JSON-serialisable answer.
        pretty: Indent for human inspection.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2 if pretty else None))

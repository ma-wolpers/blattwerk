"""Zeitplan eines Kurzentwurfs: Beginn und Ende jeder Phase aus Startzeit und Dauern.

Aus `validator.py` gelöst (Dateigrößen-Regel): Die Zeitberechnung ist eine eigene
Zuständigkeit mit eigenen Diagnosen.
"""

from __future__ import annotations

import re

from .model import PHASE_SPECS, Diagnostic
from .region import compute_phase_region_id

_OPTIONAL_TIME_PHASES = {spec.display_name for spec in PHASE_SPECS if not spec.requires_explicit_time}
"""Phasen, die ohne eigene Zeitangabe mitlaufen dürfen."""

_TIME_RE = re.compile(r"^(?P<hour>[01]?\d|2[0-3]):(?P<minute>[0-5]\d)$")


def resolve_phase_times(
    normalized_blocks: list[dict[str, object]],
    *,
    global_start_time: str,
    diagnostics: list[Diagnostic],
) -> tuple[list[int | None], list[int | None]]:
    """Berechnet Beginn und Ende jeder Phase in Minuten seit Mitternacht.

    Phasen ohne Pflichtzeit (`requires_explicit_time=False`) laufen ohne eigene Dauer mit.
    Fehlende oder widersprüchliche Angaben landen als Diagnosen in `diagnostics`
    (etwa `KZF130`, wenn Dauern ohne Startzeit angegeben sind); dann bleiben die
    betroffenen Zeiten ``None``.

    Args:
        normalized_blocks: Phasenblöcke des Validators mit `phase`, `duration_minutes`
            und optional eigener Startzeit.
        global_start_time: Startzeit aus dem Kopf (`start:`), Text ``HH:MM`` oder leer.
        diagnostics: Liste, an die Befunde angehängt werden.

    Returns:
        ``(starts, ends)``, je ein Eintrag pro Block.
    """
    if not normalized_blocks:
        return [], []

    timed_blocks = [b for b in normalized_blocks if str(b["phase"]) not in _OPTIONAL_TIME_PHASES]
    has_duration = any(block["duration_minutes"] is not None for block in timed_blocks)

    starts: list[int | None] = [None] * len(normalized_blocks)
    ends: list[int | None] = [None] * len(normalized_blocks)

    if has_duration:
        if not global_start_time:
            diagnostics.append(
                Diagnostic(
                    code="KZF130",
                    severity="error",
                    message="Dauer-Modus (t=...) erfordert globale Startzeit im Front-Matter (start: HH:MM).",
                )
            )
            return starts, ends

        cursor = parse_time_to_minutes(global_start_time)
        if cursor is None:
            diagnostics.append(
                Diagnostic(
                    code="KZF131",
                    severity="error",
                    message=f"Ungültige globale Startzeit: {global_start_time}.",
                )
            )
            return starts, ends

        for index, block in enumerate(normalized_blocks):
            phase = str(block["phase"])
            duration = block["duration_minutes"]
            line = int(block["line"])

            if phase in _OPTIONAL_TIME_PHASES:
                continue

            if duration is None:
                diagnostics.append(
                    Diagnostic(
                        code="KZF132",
                        severity="error",
                        message="Alle Phasen müssen t=... setzen, wenn Dauer-Modus verwendet wird.",
                        line=line,
                    )
                )
                continue

            if cursor is None:
                continue

            start_text = str(block["start_time"] or "").strip()
            if start_text:
                explicit_start = parse_time_to_minutes(start_text)
                if explicit_start is None:
                    diagnostics.append(
                        Diagnostic(
                            code="KZF134",
                            severity="error",
                            message=f"Ungültige Startzeit im Header: {start_text}.",
                            line=line,
                        )
                    )
                elif explicit_start != cursor:
                    diagnostics.append(
                        Diagnostic(
                            code="KZF136",
                            severity="warning",
                            message=(
                                "start=... passt nicht zur fortlaufenden t=...-Berechnung und wird ignoriert."
                            ),
                            line=line,
                            region_id=compute_phase_region_id(phase, duration, start_text),
                            anchor="",
                        )
                    )

            starts[index] = cursor
            cursor = cursor + int(duration)
            ends[index] = cursor

        return starts, ends

    first_timed_index = next(
        (i for i, b in enumerate(normalized_blocks) if str(b["phase"]) not in _OPTIONAL_TIME_PHASES),
        None,
    )
    for index, block in enumerate(normalized_blocks):
        phase = str(block["phase"])
        line = int(block["line"])

        if phase in _OPTIONAL_TIME_PHASES:
            continue

        start_text = str(block["start_time"] or "").strip()
        if index == first_timed_index and not start_text:
            start_text = global_start_time.strip()

        if not start_text:
            # Times are fully optional: a phase without start/duration info
            # simply renders without a time label.
            continue

        parsed_start = parse_time_to_minutes(start_text)
        if parsed_start is None:
            diagnostics.append(
                Diagnostic(
                    code="KZF134",
                    severity="error",
                    message=f"Ungültige Startzeit im Header: {start_text}.",
                    line=line,
                )
            )
            continue

        starts[index] = parsed_start

    for index in range(len(normalized_blocks) - 1):
        if starts[index + 1] is not None:
            ends[index] = starts[index + 1]

    return starts, ends


def parse_time_to_minutes(time_text: str) -> int | None:
    """Uhrzeit ``H:MM``/``HH:MM`` in Minuten seit Mitternacht; ``None`` bei anderem Text.

    Example:
        >>> parse_time_to_minutes("8:05"), parse_time_to_minutes("25:00")
        (485, None)
    """
    match = _TIME_RE.fullmatch(str(time_text or "").strip())
    if not match:
        return None

    hour = int(match.group("hour"))
    minute = int(match.group("minute"))
    return hour * 60 + minute

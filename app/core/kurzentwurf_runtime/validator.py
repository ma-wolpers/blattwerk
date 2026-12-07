from __future__ import annotations

from collections import Counter, defaultdict
import re

from ..inline_markup.spans import comment_only_line_indices
from .dsl import parse_kurzentwerfer_text
from .math_support import collect_math_diagnostics
from .phase_order import collect_phase_order_diagnostics
from .region import compute_phase_region_id
from .model import (
    ACTIVITY_KIND_STUDENT,
    ALLOWED_PHASES,
    ActivityEntry,
    FORBIDDEN_BLATTWERK_MARKERS,
    LEGACY_ROW_MARKERS,
    PHASE_SPECS,
    Diagnostic,
    InspectionResult,
    KurzentwurfDocument,
    KurzentwurfPhaseBlock,
    KurzentwurfSegment,
)

_PHASE_LOOKUP = {spec.hashtag: spec.display_name for spec in PHASE_SPECS}

_OPTIONAL_TIME_PHASES = {spec.display_name for spec in PHASE_SPECS if not spec.requires_explicit_time}

_TIME_RE = re.compile(r"^(?P<hour>[01]?\d|2[0-3]):(?P<minute>[0-5]\d)$")
_COLON_MARKER_RE = re.compile(r"^\s*(S|A|U|ant)\s*:\s*", re.IGNORECASE)


def inspect_kurzentwerfer_text(source: str) -> InspectionResult:
    """Inspect source text and return validated document model plus diagnostics.

    Die Syntaxprüfungen `KZF010`/`KZF100`/`KZF101` lassen Zeilen eines reinen
    `%%…%%`-Kommentarbereichs aus (`comment_only_line_indices`): Auskommentierter
    Text ist keine Struktur.
    """

    parsed = parse_kurzentwerfer_text(source)
    diagnostics: list[Diagnostic] = list(parsed.diagnostics)

    source_lines = source.splitlines()
    commented = comment_only_line_indices(source)
    structural_lines = [(number, line) for number, line in enumerate(source_lines, start=1) if number - 1 not in commented]
    structural_text = "\n".join(line for _number, line in structural_lines)

    for marker in FORBIDDEN_BLATTWERK_MARKERS:
        if marker in structural_text:
            diagnostics.append(
                Diagnostic(
                    code="KZF010",
                    severity="error",
                    message=(
                        f"Blattwerk-Marker '{marker}' ist in Kurzentwurf ungültig. "
                        "Bitte die Kurzentwurf-DSL verwenden."
                    ),
                )
            )

    for marker in LEGACY_ROW_MARKERS:
        marker_prefix = marker.lower()
        for line_number, line in structural_lines:
            if marker_prefix in line.lower():
                diagnostics.append(
                    Diagnostic(
                        code="KZF100",
                        severity="error",
                        message=(
                            "Legacy-[row]-Syntax ist in DSL V2 nicht erlaubt. "
                            "Bitte #phase, --- und Marker S>/A>/U> sowie s</ant< nutzen."
                        ),
                        line=line_number,
                    )
                )

    for line_number, line in structural_lines:
        if _COLON_MARKER_RE.match(line):
            diagnostics.append(
                Diagnostic(
                    code="KZF101",
                    severity="error",
                    message="Marker mit Doppelpunkt sind ungültig. Bitte S>/A>/U> und s</ant< verwenden.",
                    line=line_number,
                )
            )

    diagnostics.extend(collect_math_diagnostics(source))

    normalized_blocks: list[dict[str, object]] = []
    for raw_phase in parsed.phases:
        normalized_phase = _normalize_phase(raw_phase.phase)
        if normalized_phase is None:
            diagnostics.append(
                Diagnostic(
                    code="KZF011",
                    severity="error",
                    message=(
                        "Ungültige Phase '"
                        f"{raw_phase.phase}'. Erlaubt sind: {', '.join(ALLOWED_PHASES)}."
                    ),
                    line=raw_phase.line,
                )
            )
            continue

        if not raw_phase.segments:
            diagnostics.append(
                Diagnostic(
                    code="KZF102",
                    severity="error",
                    message="#phase muss mindestens ein Segment enthalten.",
                    line=raw_phase.line,
                )
            )
            continue

        if raw_phase.segments[0].full_row:
            diagnostics.append(
                Diagnostic(
                    code="KZF115",
                    severity="error",
                    message=(
                        "Erstes Segment einer Phase braucht mindestens einen Spaltenmarker "
                        "(S>/A>/U>/s</ant<) und darf keine reine Vollbreitenzeile sein."
                    ),
                    line=raw_phase.segments[0].line,
                )
            )
            continue

        current_schritte: str | None = None
        # Geerbt werden nur die s<-Einträge (wie früher der s<-Text), nie Antizipationen.
        current_student_entries: tuple[ActivityEntry, ...] = ()
        current_umgebung: str | None = None
        validated_segments: list[KurzentwurfSegment] = []

        for raw_segment in raw_phase.segments:
            explicit_schritte = _normalize_optional(raw_segment.schritte)
            explicit_umgebung = _normalize_optional(raw_segment.umgebung)
            student_entries = tuple(e for e in raw_segment.activities if e.kind == ACTIVITY_KIND_STUDENT)
            has_anticipation = len(student_entries) < len(raw_segment.activities)

            if raw_segment.full_row:
                # Full-row segments are standalone annotations: they neither
                # inherit from nor feed into the surrounding column state, and
                # they break inheritance for whatever follows them.
                validated_segments.append(
                    KurzentwurfSegment(
                        schritte=explicit_schritte or "",
                        umgebung="",
                        inherit_schritte=False,
                        inherit_aktivitaeten=False,
                        inherit_umgebung=False,
                        line=raw_segment.line,
                        full_row=True,
                    )
                )
                current_schritte = None
                current_student_entries = ()
                current_umgebung = None
                continue

            inherit_schritte = explicit_schritte is None
            inherit_umgebung = explicit_umgebung is None
            inherit_aktivitaeten = not student_entries and not has_anticipation

            if explicit_schritte is not None:
                current_schritte = explicit_schritte
            if student_entries:
                current_student_entries = student_entries
            if explicit_umgebung is not None:
                current_umgebung = explicit_umgebung

            validated_segments.append(
                KurzentwurfSegment(
                    schritte=current_schritte or "",
                    umgebung=current_umgebung or "",
                    activities=(() if student_entries else current_student_entries) + raw_segment.activities,
                    inherit_schritte=inherit_schritte,
                    inherit_aktivitaeten=inherit_aktivitaeten,
                    inherit_umgebung=inherit_umgebung,
                    line=raw_segment.line,
                    full_row=False,
                )
            )

        normalized_blocks.append(
            {
                "phase": normalized_phase,
                "duration_minutes": raw_phase.duration_minutes,
                "start_time": (raw_phase.start_time or "").strip(),
                "line": raw_phase.line,
                "segments": tuple(validated_segments),
            }
        )

    diagnostics.extend(collect_phase_order_diagnostics(normalized_blocks))

    starts, ends = _resolve_phase_times(
        normalized_blocks,
        global_start_time=(parsed.global_start_time or "").strip(),
        diagnostics=diagnostics,
    )

    if any(item.severity == "error" for item in diagnostics):
        return InspectionResult(document=None, diagnostics=tuple(diagnostics))

    phase_totals = Counter(str(block["phase"]) for block in normalized_blocks)
    phase_running = defaultdict(int)
    validated_blocks: list[KurzentwurfPhaseBlock] = []

    for index, block in enumerate(normalized_blocks):
        phase = str(block["phase"])
        phase_running[phase] += 1
        display_phase = phase
        if phase_totals[phase] > 1:
            display_phase = f"{phase} {_to_roman(phase_running[phase])}"

        validated_blocks.append(
            KurzentwurfPhaseBlock(
                phase=phase,
                display_phase=display_phase,
                start_minutes=starts[index],
                end_minutes=ends[index],
                segments=tuple(block["segments"]),
                line=int(block["line"]),
            )
        )

    document = KurzentwurfDocument(
        title=parsed.title.strip() or "Kurzentwurf",
        subtitle=parsed.subtitle.strip(),
        phases=tuple(validated_blocks),
    )
    return InspectionResult(document=document, diagnostics=tuple(diagnostics))


def _resolve_phase_times(
    normalized_blocks: list[dict[str, object]],
    *,
    global_start_time: str,
    diagnostics: list[Diagnostic],
) -> tuple[list[int | None], list[int | None]]:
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

        cursor = _parse_time_to_minutes(global_start_time)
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
                explicit_start = _parse_time_to_minutes(start_text)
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

        parsed_start = _parse_time_to_minutes(start_text)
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


def _normalize_phase(raw_phase: str) -> str | None:
    normalized = " ".join((raw_phase or "").strip().lower().split())
    return _PHASE_LOOKUP.get(normalized)


def _normalize_optional(value: str | None) -> str | None:
    text = str(value or "").strip()
    return text if text else None


def _parse_time_to_minutes(time_text: str) -> int | None:
    match = _TIME_RE.fullmatch(str(time_text or "").strip())
    if not match:
        return None

    hour = int(match.group("hour"))
    minute = int(match.group("minute"))
    return hour * 60 + minute


def _to_roman(number: int) -> str:
    if number <= 0:
        return ""

    numeral_map = (
        (1000, "M"),
        (900, "CM"),
        (500, "D"),
        (400, "CD"),
        (100, "C"),
        (90, "XC"),
        (50, "L"),
        (40, "XL"),
        (10, "X"),
        (9, "IX"),
        (5, "V"),
        (4, "IV"),
        (1, "I"),
    )
    remaining = number
    chunks: list[str] = []
    for value, symbol in numeral_map:
        while remaining >= value:
            chunks.append(symbol)
            remaining -= value
    return "".join(chunks)

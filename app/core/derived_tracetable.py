"""`:::tracetable` (Belegungstabelle), ein von `:::table` abgeleiteter Block.

Quelle ist genau eins von beiden: ein Struktogramm mit `id=` im Dokument (`of=id`) oder
Struktogramm-Code im Block selbst. `start="a=3, b=7"` belegt alle Parameter der Signatur
(`signature` des Struktogramms bzw. des Blocks). `struktogramm_interpreter` führt den
Ablauf aus; die Tabelle hat je Variable eine Spalte (Parameter zuerst, dann in der
Reihenfolge der ersten Zuweisung, zuletzt „Rückgabe“) und je Zuweisung eine Zeile, in
der nur die geänderte Zelle steht. Die Lösung ist damit berechnet und fehlerfrei.

Im Arbeitsblatt sind alle Werte Lücken außer der Startzeile (`prefill=start`, Standard;
`prefill=none` lässt auch sie leer). `extra_rows=` hängt leere Zeilen an, damit die Zahl
der Zeilen nichts verrät.

`of=id` braucht das Dokument: `annotate_trace_sources` hängt Code und Signatur des
Struktogramms als interne Optionen an, im Renderpfad und vor der Validierung.
"""

from __future__ import annotations

from .answer_table_layout import TableLayout
from .diagram_text import option_choice
from .struktogramm_interpreter import Interpreter, Trace, TraceError, parse_start, show_value, signature_parameters
from .struktogramm_parse import parse_struktogramm

SOURCE_OPTION = "_trace_source"
"""Interne Option: Code des Struktogramms aus `of=id`."""
SIGNATURE_OPTION = "_trace_signature"
"""Interne Option: Signatur des Struktogramms aus `of=id`."""
PREFILL = ("start", "none")
_MAX_EXTRA_ROWS = 30


def annotate_trace_sources(blocks):
    """Hängt an jede `:::tracetable of=id` Code und Signatur des Struktogramms mit dieser `id`.

    Bei doppelter `id` gilt das erste Struktogramm. Blöcke ohne Treffer bleiben unverändert
    (die Prüfung meldet dann `BT003`).

    Args:
        blocks: `(block_type, options, content)`-Tupel.

    Returns:
        Neue Blockliste gleicher Länge.
    """
    sources: dict[str, tuple[str, str]] = {}
    for block_type, options, content in blocks:
        key = str((options or {}).get("id") or "").strip()
        if block_type == "structogram" and key and key not in sources:
            sources[key] = (content or "", str((options or {}).get("signature") or ""))
    annotated = []
    for block_type, options, content in blocks:
        target = str((options or {}).get("of") or "").strip()
        if block_type == "tracetable" and target in sources:
            options = {**(options or {}), SOURCE_OPTION: sources[target][0], SIGNATURE_OPTION: sources[target][1]}
        annotated.append((block_type, options, content))
    return annotated


def parse(content):
    """Struktogramm-Code im Block (leer bei `of=id`); Fehler wie beim `:::structogram`."""
    return parse_struktogramm(content or "")


def is_empty(options, elements) -> bool:
    """Leer heißt: weder Code im Block noch `of`."""
    return not elements and not str((options or {}).get("of") or "").strip()


def _source(options, elements):
    """Elemente und Signatur, aus dem Block oder aus `of=id`; `None`, wenn `of` ins Leere zeigt."""
    if elements:
        return elements, str(options.get("signature") or "")
    if SOURCE_OPTION not in options:
        return None
    referenced, _issues = parse_struktogramm(options[SOURCE_OPTION])
    return referenced, str(options.get(SIGNATURE_OPTION) or options.get("signature") or "")


def run_trace(options, elements) -> Trace:
    """Führt das Struktogramm mit den Startwerten aus.

    Raises:
        TraceError: Startwerte fehlen oder der Ablauf ist nicht möglich.
    """
    options = options or {}
    elements, signature = _source(options, elements)
    start = parse_start(str(options.get("start") or ""))
    missing = [name for name in signature_parameters(signature) if name not in start]
    if missing:
        raise TraceError(f"`start` belegt nicht alle Parameter der Signatur; es fehlt {', '.join(missing)}.")
    return Interpreter(start).run(elements)


def check(collect, options, elements) -> None:
    """Quelle (`BT002`, `BT003`), Startwerte und Ablauf (`BT004`) prüfen."""
    options = options or {}
    target = str(options.get("of") or "").strip()
    if elements and target:
        collect.add("BT002", "Entweder `of=id` oder Struktogramm-Code im Block, nicht beides.", "error", "BT002")
        return
    if _source(options, elements) is None:
        collect.add("BT003", f"Kein `:::structogram` mit `id={target}` im Dokument.", "error", "BT003")
        return
    try:
        run_trace(options, elements)
    except TraceError as error:
        where = f" (Zeile {error.line} des Struktogramms)" if error.line else ""
        collect.add("BT004", f"{error}{where}", "error", "BT004")


def _extra_rows(options) -> int:
    """Leere Zusatzzeilen aus `extra_rows` (0 bis `_MAX_EXTRA_ROWS`)."""
    try:
        return min(max(int(str(options.get("extra_rows") or 0)), 0), _MAX_EXTRA_ROWS)
    except ValueError:
        return 0


def expand(options, elements, include_solutions) -> TableLayout | None:
    """Übersetzt das Protokoll in ein `TableLayout`; `None`, wenn kein Ablauf möglich ist."""
    del include_solutions
    options = options or {}
    if _source(options, elements) is None:
        return None
    try:
        trace = run_trace(options, elements)
    except TraceError:
        return None
    columns = trace.columns
    prefill = option_choice(options, "prefill", PREFILL, "start") == "start"
    # Die ersten Protokollschritte sind die Startwerte (Reihenfolge aus `start`).
    count = len(parse_start(str(options.get("start") or "")))
    start_values = dict(trace.steps[:count])
    rows: list[list[str]] = []
    if start_values:
        rows.append([
            "" if column not in start_values else (show_value(start_values[column]) if prefill else f"%{{{show_value(start_values[column])}}}")
            for column in columns
        ])
    for name, value in trace.steps[count:]:
        rows.append([f"%{{{show_value(value)}}}" if column == name else "" for column in columns])
    rows += [[""] * len(columns) for _ in range(_extra_rows(options))]
    return TableLayout(rows=max(1, len(rows)), cols=max(1, len(columns)), column_headers=columns, cells=rows)


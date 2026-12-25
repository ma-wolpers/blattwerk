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
from .diagram_text import catalog_choice, option_int
from .struktogramm_interpreter import Interpreter, Trace, TraceError, parse_start, show_value, signature_parameters
from .struktogramm_parse import parse_struktogramm

SOURCE_OPTION = "_trace_source"
"""Interne Option: Code des Struktogramms aus `of=id`."""
SIGNATURE_OPTION = "_trace_signature"
"""Interne Option: Signatur des Struktogramms aus `of=id`."""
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
    """Liest Struktogramm-Code, der direkt im Block steht.

    Bei `of=id` ist der Block leer und das Ergebnis eine leere Liste; der Code kommt dann
    über `annotate_trace_sources`. Fehler meldet der Parser wie beim `:::structogram`.

    Args:
        content: Blockinhalt.

    Returns:
        ``(elemente, issues)`` aus `parse_struktogramm`.
    """
    return parse_struktogramm(content or "")


def is_empty(options, elements) -> bool:
    """Leer heißt: weder Code im Block noch `of=`.

    `of=` allein ist nicht leer, auch wenn der Block selbst keinen Inhalt hat.

    Args:
        options: Blockoptionen.
        elements: Elemente aus `parse`.
    """
    return not elements and not str((options or {}).get("of") or "").strip()


def _source(options, elements):
    """Elemente und Signatur, die ausgeführt werden: aus dem Block oder aus `of=id`.

    Args:
        options: Blockoptionen samt der internen Optionen von `annotate_trace_sources`.
        elements: Elemente aus dem Block.

    Returns:
        ``(elemente, signatur)`` oder ``None``, wenn `of` auf kein Struktogramm zeigt.
    """
    if elements:
        return elements, str(options.get("signature") or "")
    if SOURCE_OPTION not in options:
        return None
    referenced, _issues = parse_struktogramm(options[SOURCE_OPTION])
    return referenced, str(options.get(SIGNATURE_OPTION) or options.get("signature") or "")


def run_trace(options, elements) -> Trace:
    """Führt das Struktogramm mit den Startwerten aus `start=` aus.

    Jeder Parameter der Signatur braucht einen Startwert; sonst würde der Ablauf mit einer
    weniger klaren Meldung an der ersten Verwendung scheitern.

    Args:
        options: Blockoptionen.
        elements: Elemente aus dem Block (leer bei `of=id`).

    Returns:
        Das Protokoll des Ablaufs.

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
    """Prüft Quelle, Startwerte und Ablauf.

    `BT002`: Code im Block und `of=` zugleich (Widerspruch). `BT003`: `of=` zeigt auf kein
    Struktogramm. `BT004`: Startwerte fehlen oder der Ablauf scheitert, mit Zeile im
    Struktogramm, wenn sie bekannt ist. Alle drei sind Fehler, weil sonst keine Lösung
    entstehen kann.

    Args:
        collect: Diagnose-Sammler.
        options: Blockoptionen.
        elements: Elemente aus `parse`.
    """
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
    """Zahl der leeren Zusatzzeilen aus `extra_rows`, begrenzt auf `_MAX_EXTRA_ROWS`.

    Args:
        options: Blockoptionen; ungültige Werte zählen als 0 (der Validator meldet sie).
    """
    return min(option_int(options, "extra_rows", 0), _MAX_EXTRA_ROWS)


def expand(options, elements, include_solutions) -> TableLayout | None:
    """Übersetzt das Protokoll in die Tabelle des Elternblocks `table`.

    Spalten sind die Variablen in der Reihenfolge ihres ersten Auftretens. Die erste Zeile
    enthält die Startwerte, mit `prefill=start` sichtbar, sonst als Lücken. Danach eine Zeile
    je Zuweisung, nur die geänderte Zelle gefüllt (als Lücke). So hat das Arbeitsblatt genau
    so viele Zeilen wie die Lösung, plus `extra_rows`.

    Args:
        options: Blockoptionen.
        elements: Elemente aus `parse`.
        include_solutions: Ungenutzt; die Lücken entscheidet der Tabellenrenderer.

    Returns:
        `TableLayout` oder ``None``, wenn kein Ablauf möglich ist (dann meldet `check`).
    """
    del include_solutions
    options = options or {}
    if _source(options, elements) is None:
        return None
    try:
        trace = run_trace(options, elements)
    except TraceError:
        return None
    columns = trace.columns
    prefill = catalog_choice(options, "tracetable", "prefill") == "start"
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

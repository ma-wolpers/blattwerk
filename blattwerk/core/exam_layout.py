"""Aufgabenbereiche einer Klausur aus gemessenen Marken: welcher Teil des Blatts zu welchem Code gehört.

Rein (kein PDF, kein Tk): Eingabe sind die Blockliste, die Marken aus dem gedruckten
PDF (`task_region_probes.measure_layout`) und die Seitenrahmen; Ausgabe die
Rechtecke je Code. Abnehmer ist die Druckkarte (`print_map`), über sie der Korrektor
(Zuschnitt). Verbindliche Regeln (Schulpilot-Plan Stufe 2):

1. Codes kommen nur aus `points_model.iter_units` (`points_model.unit_code`).
2. Ein Bereich beginnt an der Marke seiner (Teil-)Aufgabe und endet an der nächsten
   Marke in Dokumentreihenfolge: Aufgabe, Teilaufgabe, Klausurteil,
   Bewertungstabelle, Operatorenliste; sonst am Dokumentende.
3. Aufgabe ohne oder mit nur einer Teilaufgabe: Beginn bei „Aufgabe N“.
4. Kopf vor „a.“: kein Bereich, außer er enthält ein sichtbares Antwortfeld
   (`ANSWER_BLOCK_TYPES`, `writebox`); dann gehört er zu a.
5. Seitenumbruch: ein Rechteck je Seite; Streifen ganz im oberen oder unteren
   Seitenrand entfallen.
6. Ohne Spalten die volle Seitenbreite (geschrieben wird auch am Rand); in
   `:::columns` wird in der Mitte der Lücke geteilt, außen bis zum Seitenrand.
7. Spalteninhalt vor der ersten Marke einer Spalte gehört zur laufenden Aufgabe,
   ebenso Inhalt unter den Spalten.
8. Rechtecke desselben Codes auf einer Seite werden vereinigt, wenn die Vereinigung
   kein Rechteck eines anderen Codes überdeckt.

Lesereihenfolge: Das Dokument zerfällt in „Flüsse“ (volle Breite, dann je Spalte eines
Spaltenbereichs, dann wieder volle Breite …). Eine Marke gehört zu dem Fluss, in
dessen Bereich sie liegt; ein Bereich läuft von seiner Marke durch alle folgenden
Flüsse bis zur nächsten Marke. Nichts wird geraten: Eine Marke außerhalb jedes
Flusses oder hinter der nächsten beendet keinen Bereich still, ihr Code bekommt
dann keinen (`TaskLayout.unplaced`).

GRENZE: verschachtelte Spaltenbereiche, verkleinerte Drucke (2 auf 1) und
A3-Broschüren kennt die Karte nicht.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .blatt_kern_shared import should_render_block
from .blatt_validator_constants import ANSWER_BLOCK_TYPES
from .document_type_registry import DOCUMENT_TYPE_EXAM
from .exam_parts_position import PART_SPLIT_BLOCKS
from .points_model import iter_units, unit_code

TOLERANCE_PT = 0.5
"""Messtoleranz in pt (Chromium rastert auf 0,75 pt)."""
HEADER_ANSWER_TYPES = frozenset(ANSWER_BLOCK_TYPES | {"writebox"})
"""Blöcke, die einen Aufgabenkopf zum Antwortbereich von a. machen (Regel 4)."""


@dataclass(frozen=True)
class MarkPoint:
    """Gemessene Marke: Seite (0-basiert) und linke obere Ecke in pt (Ursprung oben links)."""

    page: int
    x: float
    y: float

    @property
    def key(self) -> tuple[int, float]:
        """Ort in Leserichtung über die Seiten (Seite, dann Höhe)."""
        return (self.page, self.y)


@dataclass(frozen=True)
class ColumnBox:
    """Eine Spalte eines Spaltenbereichs: obere Kante (mit linkem Rand), untere Kante, rechter Rand."""

    top: MarkPoint
    bottom: MarkPoint
    right: float


@dataclass(frozen=True)
class LayoutMarks:
    """Alle Marken eines Drucks.

    Attributes:
        boundaries: Quellindex des Blocks → Marke (Anfänge und Enden, Regel 2).
        columns: Quellindex des ``columns``-Blocks → Spalten in Reihenfolge.
        unclear: Marken, die fehlten oder mehrfach vorkamen (nur fürs Protokoll).
    """

    boundaries: dict[int, MarkPoint]
    columns: dict[int, tuple[ColumnBox, ...]] = field(default_factory=dict)
    unclear: tuple[str, ...] = ()


@dataclass(frozen=True)
class PageFrame:
    """Seite in pt: Größe und Satzspiegel oben/unten (Regel 5)."""

    width: float
    height: float
    content_top: float
    content_bottom: float


@dataclass(frozen=True)
class TaskRegion:
    """Ein Rechteck eines Codes: Seite 0-basiert, ``box`` = (x0, y0, x1, y1) in pt, oben links."""

    code: str
    page: int
    box: tuple[float, float, float, float]


@dataclass(frozen=True)
class TaskLayout:
    """Ergebnis: Rechtecke in Dokumentreihenfolge und Codes, deren Bereich nicht bestimmbar war."""

    regions: tuple[TaskRegion, ...]
    unplaced: tuple[str, ...]


@dataclass(frozen=True)
class _Flow:
    start: tuple[int, float]
    end: tuple[int, float]
    xs: tuple[float, float] | None  # None = volle Seitenbreite


def region_starts(blocks) -> dict[int, str]:
    """Quellindex jeder Marke, an der ein Bereich beginnt → Code (Regeln 1, 3, 4).

    Marken ohne Eintrag (Kopf ohne Antwortfeld, Teilaufgabe vor der ersten Aufgabe,
    Enden) beenden nur den vorigen Bereich.
    """
    starts: dict[int, str] = {}
    for unit in iter_units(blocks):
        if len(unit.subtasks) <= 1:
            code = unit_code(unit.number, None)
            starts[unit.block_index] = code
            starts.update({sub.block_index: code for sub in unit.subtasks})
            continue
        first = unit.subtasks[0]
        if _header_has_answer(blocks[unit.block_index + 1:first.block_index]):
            starts[unit.block_index] = unit_code(unit.number, first.letter)
        starts.update({sub.block_index: unit_code(unit.number, sub.letter) for sub in unit.subtasks})
    return starts


def block_codes(blocks) -> dict[int, str]:
    """Quellindex jedes Blocks, der zu einem Code gehört → Code (dieselben Regeln wie die Bereiche).

    Ein Block gehört zum Code der letzten Bereichs-Marke davor. Kein Code: vor der
    ersten Aufgabe, im Aufgabenkopf ohne Antwortfeld (Regel 4) und nach einem
    Teil-Trenner bis zur nächsten Aufgabe (`PART_SPLIT_BLOCKS`, wie `iter_units`).
    Genutzt für die Ankreuz-Wertung je Code (`answer_scoring.scoring_by_code`).
    """
    starts = region_starts(blocks)
    codes: dict[int, str] = {}
    current: str | None = None
    for index, (block_type, _options, _content) in enumerate(blocks):
        if block_type in PART_SPLIT_BLOCKS or (block_type == "task" and index not in starts):
            current = None
        current = starts.get(index, current)
        if current is not None:
            codes[index] = current
    return codes


def _header_has_answer(header_blocks) -> bool:
    """Ob im Aufgabenkopf ein in der Aufgabenfassung sichtbares Antwortfeld steht (Regel 4)."""
    return any(
        block_type in HEADER_ANSWER_TYPES and should_render_block(block_type, options, False, DOCUMENT_TYPE_EXAM)
        for block_type, options, _content in header_blocks
    )


def build_task_layout(blocks, marks: LayoutMarks, frames: list[PageFrame]) -> TaskLayout:
    """Rechtecke je Code aus Blockliste, Marken und Seitenrahmen (Regeln im Modul-Docstring).

    Args:
        blocks: Dieselbe Blockliste, deren Indizes die Marken tragen (vor jeder
            Render-Annotation).
        marks: Gemessene Marken (`task_region_probes.measure_layout`).
        frames: Seitenrahmen des gemessenen PDFs, eine je Seite.

    Returns:
        `TaskLayout`; ohne Seiten oder ohne Marken leer.
    """
    starts = region_starts(blocks)
    if not frames:
        return TaskLayout((), tuple(dict.fromkeys(starts.values())))
    flows = _flows([marks.columns[index] for index in sorted(marks.columns)], frames)
    ordered = sorted(marks.boundaries.items())
    doc_end = (len(frames) - 1, frames[-1].height)
    pieces: list[TaskRegion] = []
    unplaced: list[str] = []
    for position, (index, point) in enumerate(ordered):
        code = starts.get(index)
        if code is None:
            continue
        following = ordered[position + 1][1] if position + 1 < len(ordered) else None
        spans = _spans(point, following, flows, doc_end)
        if spans is None:
            unplaced.append(code)
            continue
        for flow, start, end in spans:
            pieces.extend(_rects(code, start, end, flow.xs, frames))
    placed = {region.code for region in pieces}
    missing = [code for code in dict.fromkeys(starts.values()) if code not in placed and code not in unplaced]
    return TaskLayout(tuple(_merge(pieces)), tuple(dict.fromkeys(unplaced + missing)))


def _flows(containers: list[tuple[ColumnBox, ...]], frames: list[PageFrame]) -> list[_Flow]:
    """Flüsse in Leserichtung: volle Breite, je Spalte eines Bereichs, wieder volle Breite (Regeln 6, 7)."""
    flows: list[_Flow] = []
    cursor = (0, 0.0)
    for boxes in containers:
        if not boxes:
            continue
        top = min(box.top.key for box in boxes)
        bottom = max(box.bottom.key for box in boxes)
        flows.append(_Flow(cursor, top, None))
        width = frames[min(boxes[0].top.page, len(frames) - 1)].width
        for number, box in enumerate(boxes):
            left = 0.0 if number == 0 else (boxes[number - 1].right + box.top.x) / 2
            right = width if number == len(boxes) - 1 else (box.right + boxes[number + 1].top.x) / 2
            flows.append(_Flow(box.top.key, bottom, (left, right)))
        cursor = bottom
    flows.append(_Flow(cursor, (len(frames) - 1, frames[-1].height), None))
    return flows


def _before(a: tuple[int, float], b: tuple[int, float]) -> bool:
    """Ob ``a`` in Leserichtung nicht hinter ``b`` liegt (mit Messtoleranz)."""
    return a[0] < b[0] or (a[0] == b[0] and a[1] <= b[1] + TOLERANCE_PT)


def _flow_of(point: MarkPoint, flows: list[_Flow]) -> int | None:
    """Index des Flusses, in dem die Marke liegt: zuerst Spalten (nach x), sonst volle Breite."""
    inside = [number for number, flow in enumerate(flows) if _before(flow.start, point.key) and _before(point.key, flow.end)]
    for number in inside:
        xs = flows[number].xs
        if xs is not None and xs[0] - TOLERANCE_PT <= point.x < xs[1]:
            return number
    return next((number for number in inside if flows[number].xs is None), None)


def _spans(point: MarkPoint, following: MarkPoint | None, flows: list[_Flow], doc_end):
    """Abschnitte (Fluss, von, bis) eines Bereichs von ``point`` bis zur nächsten Marke; ``None`` = unklar."""
    first = _flow_of(point, flows)
    last = len(flows) - 1 if following is None else _flow_of(following, flows)
    end = doc_end if following is None else following.key
    if first is None or last is None or last < first or not _before(point.key, end):
        return None
    if first == last:
        return [(flows[first], point.key, end)]
    middle = [(flows[number], flows[number].start, flows[number].end) for number in range(first + 1, last)]
    return [(flows[first], point.key, flows[first].end), *middle, (flows[last], flows[last].start, end)]


def _rects(code: str, start, end, xs, frames: list[PageFrame]):
    """Ein Rechteck je Seite zwischen ``start`` und ``end``; Streifen nur im Seitenrand entfallen (Regel 5)."""
    for page in range(start[0], min(end[0], len(frames) - 1) + 1):
        frame = frames[page]
        top = start[1] if page == start[0] else 0.0
        bottom = end[1] if page == end[0] else frame.height
        if bottom - top <= TOLERANCE_PT:
            continue
        if bottom <= frame.content_top + TOLERANCE_PT or top >= frame.content_bottom - TOLERANCE_PT:
            continue
        left, right = xs if xs is not None else (0.0, frame.width)
        yield TaskRegion(code, page, (left, top, right, bottom))


def _overlaps(a, b) -> bool:
    """Ob sich zwei Rechtecke mehr als um die Messtoleranz überdecken."""
    return min(a[2], b[2]) - max(a[0], b[0]) > TOLERANCE_PT and min(a[3], b[3]) - max(a[1], b[1]) > TOLERANCE_PT


def _union(a, b):
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def _merge(pieces: list[TaskRegion]) -> list[TaskRegion]:
    """Vereinigt Rechtecke desselben Codes auf einer Seite, solange kein fremdes überdeckt wird (Regel 8)."""
    merged = list(pieces)
    changed = True
    while changed:
        changed = False
        for i, first in enumerate(merged):
            for j in range(i + 1, len(merged)):
                second = merged[j]
                if (first.code, first.page) != (second.code, second.page):
                    continue
                box = _union(first.box, second.box)
                others = (r.box for r in merged if r.page == first.page and r.code != first.code)
                if any(_overlaps(box, other) for other in others):
                    continue
                merged[i] = TaskRegion(first.code, first.page, box)
                del merged[j]
                changed = True
                break
            if changed:
                break
    return merged

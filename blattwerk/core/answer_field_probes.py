"""Antwortmarken der Druckkarte: wo jedes Ankreuzkästchen einer Klausur im PDF steht.

Gleiche Messfamilie wie die Aufgabenbereiche (`page_end_probes`, Art ``answer``), nur
eine andere Form: Statt einer leeren Marke wird das Kästchen-Zeichen selbst in einen
Messlink gehüllt (`answer_box_html`). Ein Inline-Link ändert das Layout nicht. Sein
Rechteck im PDF ist die Zeichenzelle des Kästchens, also das Feld, in dem der
Korrektor nach einem Kreuz sucht. Nach dem Messen entfernt `strip_probe_links` die
Links, das Zeichen bleibt.

Identität einer Marke: ``answer/<Quellindex>/<Gruppe>/<Option>``; das Einhüllen macht
`task_region_probes.answer_box_html` (Renderseite, ohne Rückgriff auf die Renderer).

* `mc`: Gruppe = Frage (bei `tf=true` die Aussage), Option = Kästchen in der Frage.
* `checkgrid`: Gruppe = Zeile, Option = Spalte.
* Wahlteil („Diesen Wahlteil wähle ich.“): der `--w`-Trenner, Gruppe 0, Option 0.

Den Quellindex trägt `task_region_probes.LAYOUT_PROBE_KEY`. Er reist über spätere
Annotationen mit, die Indizes verschieben. Was richtig ist, kommt nicht aus dem PDF,
sondern aus denselben Funktionen wie im Renderer (`multiple_choice_groups`,
`parse_checkgrid_payload`). Den Code liefert `exam_layout.block_codes`, also dieselben
Regeln wie für die Bereiche.

GRENZE(antwortfelder): Das Rechteck ist die Zeichenzelle (Schrift-Ober- bis
Unterlänge), nicht der gezeichnete Rand des Kästchens. Gemessen (Segoe, normale Größe):
Zelle etwa 9,7 × 15 pt, Kästchen etwa 7,7 × 7,8 pt im unteren Teil der Zelle; Link und
Zeichenzelle weichen höchstens 0,2 pt ab. Der Korrektor sucht das Kreuz in der Zelle.

GRENZE(antwortfelder): Wie alle Messmarken stehen die Links auch im HTML-Export einer
Klausur. Dort sehen sie aus wie das Zeichen allein und sind nicht anklickbar
(``.answer-probe`` in ``assets/worksheet.css``) und nicht per Tab erreichbar.
"""

from __future__ import annotations

from .answer_scoring import SCORING_BLOCK_TYPES
from .answer_special_checkgrid import parse_checkgrid_payload
from .blatt_kern_answer_choice import multiple_choice_groups
from .exam_layout import block_codes
from .exam_parts import CHOICE_SPLIT_BLOCK, resolve_exam_parts
from .page_end_probes import PROBE_KIND_ANSWER, find_probe_links
FIELD_KIND_CHOICE = "choice"
"""Art des Wahlteil-Kästchens in ``answer_fields``; sonst ist die Art der Blocktyp (``mc``, ``checkgrid``)."""


def measure_answer_boxes(doc, unclear: list[str]) -> dict[tuple[int, int, int], tuple[int, tuple[float, float, float, float]]]:
    """Alle Antwortmarken im PDF: (Quellindex, Gruppe, Option) → (Seite 0-basiert, Rechteck).

    Nur eindeutige Marken zählen; andere kommen nach ``unclear`` (nie geraten).
    """
    found = {}
    for parts, hits in find_probe_links(doc, PROBE_KIND_ANSWER).items():
        if len(parts) != 3 or not all(part.isdigit() for part in parts) or len(hits) != 1:
            unclear.append("/".join((PROBE_KIND_ANSWER, *parts)))
            continue
        page, rect = hits[0]
        found[tuple(int(part) for part in parts)] = (page, (rect.x0, rect.y0, rect.x1, rect.y1))
    return found


def answer_fields(blocks, boxes) -> list[dict]:
    """Einträge ``answer_fields`` der Karte in Dokumentreihenfolge (Vertrag in `print_map`, das auch rundet).

    Args:
        blocks: Quell-Blockliste (die Indizes der Marken).
        boxes: Ergebnis von `measure_answer_boxes`.
    """
    codes = block_codes(blocks)
    correct_by_block: dict[int, dict[tuple[int, int], bool]] = {}
    fields = []
    for (index, group, option), (page, box) in sorted(boxes.items()):
        if index >= len(blocks):
            continue
        block_type, options, content = blocks[index]
        if block_type not in SCORING_BLOCK_TYPES and block_type != CHOICE_SPLIT_BLOCK:
            continue
        if index not in correct_by_block:
            correct_by_block[index] = _correct_boxes(block_type, options or {}, content)
        is_choice = block_type == CHOICE_SPLIT_BLOCK
        fields.append({
            "kind": FIELD_KIND_CHOICE if is_choice else block_type,
            "code": None if is_choice else codes.get(index),
            "part": _part_label(blocks, index) if is_choice else None,
            "block": index,
            "group": group,
            "option": option,
            "correct": None if is_choice else correct_by_block[index].get((group, option), False),
            "page": page + 1,
            "box": list(box),
        })
    return fields


def _correct_boxes(block_type: str, options, content) -> dict[tuple[int, int], bool]:
    """(Gruppe, Option) → richtig, wie der Renderer es sieht."""
    if block_type == "mc":
        return {
            (group, option): correct
            for group, (_question, choices) in enumerate(multiple_choice_groups(options, content))
            for option, (_label, correct) in enumerate(choices)
        }
    if block_type == "checkgrid":
        columns, rows = parse_checkgrid_payload(content)
        return {
            (row, column): correct_index == column + 1
            for row, (_text, correct_index) in enumerate(rows)
            for column in range(len(columns))
        }
    return {}


def _part_label(blocks, index: int) -> str | None:
    """Label des Wahlteils, den der Trenner ``index`` eröffnet (wie im Manifest-Feld ``part``)."""
    layout = resolve_exam_parts(blocks, "exam").layout
    part = None if layout is None else layout.part_for_block(index)
    return None if part is None else part.label

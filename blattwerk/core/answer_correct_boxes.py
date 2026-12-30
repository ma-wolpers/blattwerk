"""Welche Kästchen eines Ankreuzblocks richtig sind: die eine Zählung (Druckkarte und `KL019`).

Ein eigenes, leichtes Modul: ``answer_scoring`` ist eine Konstantenquelle, die der
Validator früh lädt, und darf die Parser nicht importieren (Importkreis); die Druckkarte
(``answer_field_probes``) zieht PyMuPDF nach, das die Prüfung im Editor nicht laden soll.
"""

from __future__ import annotations

from .answer_special_checkgrid import parse_checkgrid_payload
from .blatt_kern_answer_choice import multiple_choice_groups


def correct_boxes(block_type: str, options, content) -> dict[tuple[int, int], bool]:
    """(Gruppe, Option) → richtig, wie der Renderer es sieht (dieselben Parser).

    Die eine Zählung richtiger Kästchen: die Druckkarte (``answer_field_probes``) schreibt
    damit ``correct`` je Kästchen, `KL019` (``blatt_validator_point_step``) teilt damit die
    Punkte auf.

    Args:
        block_type: ``mc`` oder ``checkgrid``; andere Blöcke haben keine Kästchen.
        options: Blockoptionen.
        content: Blockinhalt.
    """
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

"""Klausur-Diagnosen: Teil-Trenner `--hm`/`--w` und AFB (KL001–KL012, KL014).

Die Struktur der Teile (und jedes Strukturproblem) kommt allein aus
`exam_parts.resolve_exam_parts`, die Blatt-Logik der AFB aus
`exam_analysis.iter_scored_leaves` -- dieselben Funktionen nutzen Renderer und
Auswertung, damit Validator und Darstellung nie auseinanderlaufen. Dieses
Modul übersetzt nur Codes in Meldungen und Schweregrade. KL013 (Lernhilfe
ohne Lernhilfe-Abzug) liegt bei den Lernhilfen-Diagnosen in `blatt_validator_help`.
"""

from __future__ import annotations

from decimal import Decimal

from .blatt_validator_region import block_diagnostic, compute_block_region_id
from .blatt_validator_types import BuildDiagnostic
from .exam_analysis import iter_scored_leaves, parse_afb
from .exam_parts import PART_KIND_CHOICE, PART_SPLIT_BLOCKS, resolve_exam_parts
from .points_model import STATUS_OK, build_points_model, points_text

_PART_PROBLEMS = {
    "KL001": ("error", "`--hm` darf in einer Klausur höchstens zweimal vorkommen (Deckblatt | Teil A | Teil B)."),
    "KL002": ("warning", "`--hm` wirkt nur in Klausuren (.kbw) und wird hier ignoriert."),
    "KL004": ("error", "Ein Teil-Trenner muss auf oberster Ebene stehen (nicht in `:::columns`): `--hm` zwischen zwei Aufgaben, `--w` vor einem Wahlteil mit mindestens einer Aufgabe."),
    "KL005": ("error", "Nach einem Teil-Trenner (`--hm`, `--w`) muss eine neue Aufgabe (`:::task`) folgen -- Teilaufgaben oder Lösungen dürfen nicht von ihrer Aufgabe getrennt werden."),
    "KL007": ("error", "Vor dem ersten von zwei `--hm` (Deckblatt) dürfen keine Aufgaben, Teilaufgaben oder Lösungen stehen."),
    "KL008": ("error", "`--w` ohne offenen Wahlbereich: Der erste Wahlteil eines Bereichs braucht die Anzahl, z. B. `--w[1] Titel`."),
    "KL009": ("error", "`--w[k]` in einem offenen Wahlbereich: weitere Wahlteile desselben Bereichs ohne `[k]` schreiben (`--w Titel`); ein neuer Bereich beginnt erst nach `--hm`."),
    "KL010": ("error", "Ungültige Anzahl in `--w[k]`: k muss eine ganze Zahl von 1 bis (Anzahl der Wahlteile - 1) sein."),
    "KL012": ("error", "`--w` (Wahlteil) gibt es nur in Klausuren (.kbw)."),
}
"""Meldung und Schwere je Strukturproblem; Fehler blockieren den Export (nie still „kein Split“)."""


def _part_region(blocks, index) -> str | None:
    """Eigene Region je Teilblock (`PART_SPLIT_BLOCKS`), damit gleich aussehende
    Teil-Trenner einzeln bestätigt werden; sonst die übliche Region (``None``)."""
    block_type, options, _content = blocks[index]
    if block_type not in PART_SPLIT_BLOCKS:
        return None
    return compute_block_region_id(block_type, options) + f":{index}"


def validate_exam(blocks, document_type: str = "worksheet") -> list[BuildDiagnostic]:
    """Prüft die Teil-Trenner (alle Typen) und AFB (nur Klausur)."""
    diagnostics: list[BuildDiagnostic] = []
    resolution = resolve_exam_parts(blocks, document_type)
    for problem in resolution.problems:
        severity, message = _PART_PROBLEMS[problem.code]
        diagnostics.append(block_diagnostic(blocks, problem.block_index, problem.code, message, severity=severity, region_id=_part_region(blocks, problem.block_index)))
    if document_type != "exam":
        return diagnostics

    units = build_points_model(blocks)
    if resolution.layout is not None:
        diagnostics.extend(_unequal_choice_points(resolution.layout, units, blocks))
        diagnostics.extend(_untitled_choice_parts(resolution.layout, blocks))
    for _unit, leaf, _reason in iter_scored_leaves(units):
        if leaf is not None and leaf.afb is None:
            diagnostics.append(block_diagnostic(blocks, leaf.block_index, "KL003", f"{leaf.label}: Anforderungsbereich fehlt (`afb=1|2|3`).", region_id=_part_region(blocks, leaf.block_index)))
    for unit in units:
        if unit.subtasks_pointed:
            continue
        for sub in unit.subtasks:
            if parse_afb(sub.options) is not None:
                diagnostics.append(block_diagnostic(blocks, sub.block_index, "KL006", f"Aufgabe {unit.number}{sub.letter or ''}: `afb` wirkt nicht, weil die Teilaufgaben keine eigenen Punkte haben.", region_id=_part_region(blocks, sub.block_index)))
    return diagnostics


def _untitled_choice_parts(layout, blocks) -> list[BuildDiagnostic]:
    """`KL014`: Jeder Wahlteil soll einen Titel tragen (Warnung, der Export läuft trotzdem)."""
    return [
        block_diagnostic(blocks, part.marker_block, "KL014", f"{part.label} hat keinen Titel (`--w Titel`); die Überschrift zeigt dann nur die Nummer.", region_id=_part_region(blocks, part.marker_block))
        for part in layout.parts
        if part.kind == PART_KIND_CHOICE and not str(blocks[part.marker_block][1].get("title") or "").strip()
    ]


def _unequal_choice_points(layout, units, blocks) -> list[BuildDiagnostic]:
    """`KL011`: Alle Wahlteile eines Bereichs müssen dieselbe Punktzahl haben.

    Geprüft wird nur, wenn alle Aufgaben des Bereichs gültige Punkte haben --
    fehlende oder widersprüchliche Punkte melden bereits `PK…`.
    """
    parts = {part.part_id: part for part in layout.parts}
    diagnostics = []
    for group in layout.groups:
        sums = {}
        for part_id in group.part_ids:
            part_units = [unit for unit in units if parts[part_id].contains(unit.block_index)]
            if any(unit.status != STATUS_OK for unit in part_units):
                break
            sums[part_id] = sum((unit.effective for unit in part_units), start=Decimal(0))
        else:
            if len(set(sums.values())) > 1:
                listing = ", ".join(f"{parts[part_id].label}: {points_text(value)}" for part_id, value in sums.items())
                diagnostics.append(block_diagnostic(blocks, parts[group.part_ids[0]].marker_block, "KL011", f"Die Wahlteile eines Bereichs müssen gleich viele Punkte haben ({listing}).", severity="error", region_id=_part_region(blocks, parts[group.part_ids[0]].marker_block)))
    return diagnostics

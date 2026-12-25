"""Validator für Aufgabenverweise aus `:::selfcheck` (`TR001`, `TR002`).

Die Verweise selbst liest nur `selfcheck_items.parse_selfcheck_items`; hier wird
lediglich geprüft, ob jede genannte id genau eine Aufgabe/Teilaufgabe meint.
Beide Fälle sind Fehler: Ein Verweis auf die falsche oder keine Aufgabe würde
Schülerinnen und Schüler auf dem Blatt in die Irre führen.
"""

from __future__ import annotations

from .blatt_validator_region import compute_block_region_id
from .blatt_validator_types import BuildDiagnostic
from .selfcheck_items import TASK_REF_BLOCK_TYPES, parse_selfcheck_items, referenceable_block_types


def _collect_task_ids(blocks, diagnostics):
    """Sammelt alle `id=` von Aufgaben/Teilaufgaben und meldet Doppelte (`TR002`)."""
    known_ids = set()
    for index, (block_type, options, _content) in enumerate(blocks):
        if block_type not in referenceable_block_types():
            continue
        task_id = str((options or {}).get("id") or "").strip()
        if not task_id:
            continue
        if task_id in known_ids:
            diagnostics.append(
                BuildDiagnostic(
                    code="TR002",
                    severity="error",
                    message=f"Die id `{task_id}` kommt mehrfach vor; Verweise wären nicht eindeutig.",
                    block_index=index,
                    block_type=block_type,
                    region_id=compute_block_region_id(block_type, options or {}),
                    anchor=f"TR002:{task_id}",
                )
            )
        known_ids.add(task_id)
    return known_ids


def validate_task_references(blocks):
    """Prüft die Aufgabenverweise aller Blöcke aus `TASK_REF_BLOCK_TYPES` (selfcheck, learningladder).

    Args:
        blocks: Geparste Blöcke als `(block_type, options, content)`-Tupel.

    Returns:
        Liste von `BuildDiagnostic` (`TR001` je unbekannter id und Block,
        `TR002` je doppelter id), möglicherweise leer.
    """
    diagnostics = []
    known_ids = _collect_task_ids(blocks, diagnostics)
    for index, (block_type, options, content) in enumerate(blocks):
        if block_type not in TASK_REF_BLOCK_TYPES:
            continue
        referenced = []
        for item in parse_selfcheck_items(content):
            referenced.extend(task_id for task_id in item.task_ids if task_id not in referenced)
        for task_id in referenced:
            if task_id in known_ids:
                continue
            diagnostics.append(
                BuildDiagnostic(
                    code="TR001",
                    severity="error",
                    message=(
                        f"Der Verweis `-> {task_id}` nennt keine Aufgabe. "
                        f"Setze `id={task_id}` an die gemeinte `:::task`/`:::subtask` "
                        "oder korrigiere den Namen."
                    ),
                    block_index=index,
                    block_type=block_type,
                    region_id=compute_block_region_id(block_type, options or {}),
                    anchor=f"TR001:{task_id}",
                )
            )
    return diagnostics

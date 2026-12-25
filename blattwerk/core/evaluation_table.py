"""Bewertungstabelle `:::evaluation:::` (Plan Phase 7): eine Semantik für alle Renderpfade.

`build_evaluation_table` liefert die fachliche Tabelle (Datenklasse), die
Vorschau, HTML, PDF und PNG identisch über `render_evaluation_html` ausgeben.
Punkte kommen ausschließlich aus `points_model`, Teile aus `exam_parts.resolve_exam_parts`,
die Gesamtsumme bei Teilen aus `exam_parts.exam_max_points`.

* `level=task` (Standard): eine Spalte je Aufgabe mit ihren effektiven Punkten
  (bei nur bepunkteten Teilaufgaben deren Summe).
* `level=subtask`: je Aufgabe mit bepunkteten Teilaufgaben die Spalten 1a, 1b, …,
  sonst eine Spalte für die Aufgabe.
* Fehlende Punkte zeigen „–“ (EV001), inkonsistente „?“.
* Σ nur, wenn alle Zellen bekannt sind, sonst „–“ mit Fußnote.
* Bonuspunkte (`bonus=true`) erscheinen nicht in der Tabelle: Bonus-Aufgaben
  fehlen, Bonus-Teilaufgaben fehlen bei `level=subtask` und zählen bei
  `level=task` nicht zur Aufgabenspalte (Nutzerentscheidung 2026-10-21).
* `parts=true` gruppiert bei gültiger Teilstruktur nach Klausurteilen (eine Gruppe je Teil).
  Mit Wahlteilen wird immer nach Teilen gruppiert (eine gemeinsame Σ über alle
  Wahlaufgaben wäre falsch); vor dem ersten Wahlteil eines Bereichs steht
  „Wahlteile: k aus n“, die Gesamtsumme kommt aus `exam_max_points`. Teile ohne
  Aufgaben (z. B. ein Pflichtteil nur mit Einleitung) erscheinen nicht.
* `grade=true` hängt unter die Tabelle rechtsbündig leere Felder „Dies sind ___ %“
  und „Note: ___“ an -- genau einmal je Block (auch bei `parts=true`). Die
  Option gilt pro `evaluation`-Block; Blöcke ohne `grade` bekommen keine Felder.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from html import escape

from .document_language import DEFAULT_LANGUAGE, label, label_html
from .exam_parts import ExamPartLayout, exam_max_points, resolve_exam_parts
from .document_type_registry import spec_for_type
from .flag_values import option_is_true
from .points_model import (
    STATUS_MISSING,
    STATUS_OK,
    build_points_model,
    format_points,
    points_text,
    subtask_effective,
)

CELL_MISSING = "–"
CELL_INCONSISTENT = "?"


@dataclass(frozen=True)
class EvaluationCell:
    """Eine Spalte der Tabelle: Beschriftung, Höchstpunkte oder Markierung (`–`/`?`)."""
    label: str
    points: Decimal | None
    marker: str | None  # None, "–" oder "?"


@dataclass
class EvaluationGroup:
    """Spaltengruppe (ganze Klausur oder ein Hilfsmittel-Teil)."""
    title: str | None
    cells: list[EvaluationCell] = field(default_factory=list)
    part_id: str | None = None
    choice_note: str | None = None

    @property
    def total(self) -> Decimal | None:
        """Summe der Gruppe oder ``None``, wenn eine Zelle unbekannt ist."""
        if any(cell.points is None for cell in self.cells):
            return None
        return sum((cell.points for cell in self.cells), Decimal(0))


@dataclass
class EvaluationTable:
    """Fachliche Bewertungstabelle eines `:::evaluation`-Blocks."""
    title: str | None
    groups: list[EvaluationGroup]
    missing_units: list[str] = field(default_factory=list)
    grade: bool = False
    layout: ExamPartLayout | None = None
    """Teilstruktur bei `parts=true`; dann gilt `exam_max_points` für die Gesamtsumme."""

    @property
    def grand_total(self) -> Decimal | None:
        """Gesamtsumme aller Gruppen (mit Wahlteilen über `exam_max_points`) oder ``None``, wenn eine Gruppe unbekannt ist."""
        if self.layout is not None:
            return exam_max_points(self.layout, {group.part_id: group.total for group in self.groups})
        totals = [group.total for group in self.groups]
        return None if any(total is None for total in totals) else sum(totals, Decimal(0))


def _unit_cells(unit, level: str) -> list[EvaluationCell]:
    """Zellen einer Aufgabeneinheit; Bonus-Aufgaben und -Teilaufgaben bleiben außen vor."""
    if unit.status == STATUS_OK and unit.is_bonus:
        return []
    if unit.status == STATUS_OK and level == "subtask" and unit.subtasks_pointed:
        return [
            EvaluationCell(f"{unit.number}{sub.letter or ''}", subtask_effective(unit, sub), None)
            for sub in unit.subtasks if not sub.is_bonus
        ]
    if unit.status == STATUS_OK:
        return [EvaluationCell(unit.number, unit.regular_points, None)]
    marker = CELL_MISSING if unit.status == STATUS_MISSING else CELL_INCONSISTENT
    return [EvaluationCell(unit.number, None, marker)]


def build_evaluation_table(blocks, options: dict, document_type: str, language=DEFAULT_LANGUAGE) -> EvaluationTable:
    """Baut die Tabelle für einen `:::evaluation`-Block aus dem ganzen Dokument.

    ``language`` wählt die Teilnamen und den Wahlhinweis (Dokumentsprache).
    """
    level = "subtask" if str((options or {}).get("level") or "task").strip().lower() == "subtask" else "task"
    title = str((options or {}).get("title") or "").strip() or None
    units = build_points_model(blocks)
    layout = resolve_exam_parts(blocks, document_type, language).layout
    use_parts = layout is not None and (option_is_true(options, "parts") or bool(layout.groups))
    groups = [EvaluationGroup(part.label, part_id=part.part_id, choice_note=_choice_note(layout, part, language)) for part in layout.parts] if use_parts else [EvaluationGroup(None)]
    missing = []
    for unit in units:
        group = groups[layout.part_for_block(unit.block_index).order] if use_parts else groups[0]
        group.cells.extend(_unit_cells(unit, level))
        if unit.status == STATUS_MISSING:
            missing.append(unit.number)
    return EvaluationTable(title, groups, missing, grade=option_is_true(options, "grade"), layout=layout if use_parts else None)


def _choice_note(layout, part, language=DEFAULT_LANGUAGE) -> str | None:
    """„Wahlteile: k aus n“ am ersten Wahlteil eines Bereichs, sonst ``None``."""
    group = next((group for group in layout.groups if group.part_ids[0] == part.part_id), None)
    return None if group is None else label("evaluation_choice_note", language, k=group.k, n=len(group.part_ids))


def _grade_html(language=DEFAULT_LANGUAGE) -> str:
    """Leere Felder für Prozent und Note, rechtsbündig unter der Tabelle."""
    blank = "<span class='evaluation-blank'></span>"
    return (
        "<div class='evaluation-grade'>"
        f"<div class='evaluation-grade-row'>{label_html('evaluation_percent', language, blank=blank)}</div>"
        f"<div class='evaluation-grade-row'>{label_html('evaluation_grade', language, blank=blank)}</div>"
        "</div>"
    )


def _group_html(group: EvaluationGroup, language=DEFAULT_LANGUAGE) -> str:
    """HTML einer Spaltengruppe mit Kopf, Höchstpunkten und leerer Zeile „erreicht“ (Labels in ``language``)."""
    total = group.total
    header = "".join(f"<th>{escape(cell.label)}</th>" for cell in group.cells)
    maxima = "".join(
        f"<td>{escape(cell.marker) if cell.marker else format_points(cell.points)}</td>" for cell in group.cells
    )
    empty = "<td></td>" * len(group.cells)
    total_text = format_points(total) if total is not None else f"{CELL_MISSING}*"
    caption = f"<div class='evaluation-group-title'>{escape(group.title)}</div>" if group.title else ""
    if group.choice_note:
        caption = f"<div class='evaluation-choice-note'>{escape(group.choice_note)}</div>" + caption
    return (
        f"{caption}<table class='evaluation-table'>"
        f"<tr><th>{label_html('evaluation_task', language)}</th>{header}<th>Σ</th></tr>"
        f"<tr><th>{label_html('evaluation_max_points', language)}</th>{maxima}<td>{total_text}</td></tr>"
        f"<tr><th>{label_html('evaluation_reached', language)}</th>{empty}<td></td></tr></table>"
    )


def render_evaluation_html(table: EvaluationTable, language=DEFAULT_LANGUAGE) -> str:
    """HTML der Bewertungstabelle (für alle Renderpfade gleich; Labels in ``language``)."""
    parts = [f"<div class='evaluation-title'>{escape(table.title)}</div>"] if table.title else []
    parts.extend(_group_html(group, language) for group in table.groups if group.cells or len(table.groups) == 1)
    if len(table.groups) > 1:
        grand = table.grand_total
        grand_text = escape(points_text(grand if grand is not None else CELL_MISSING + "*", language))
        parts.append(f"<div class='evaluation-grand-total'>{label_html('evaluation_total', language, total=grand_text)}</div>")
    if any(group.total is None for group in table.groups):
        parts.append(f"<div class='evaluation-footnote'>{label_html('evaluation_footnote', language)}</div>")
    if table.grade:
        parts.append(_grade_html(language))
    return f"<div class='evaluation'>{''.join(parts)}</div>"


def annotate_evaluation_blocks(blocks, document_type: str, language=DEFAULT_LANGUAGE):
    """Hängt an jeden `evaluation`-Block das fertige HTML (`_evaluation_html`) an.

    Nur für Typen mit Capability `evaluation` (Arbeitsblatt, Klausur); sonst
    bleibt der Block ohne Annotation und rendert nichts. ``language`` ist die
    Dokumentsprache der Tabellenbeschriftung.
    """
    if not document_type or not spec_for_type(document_type).evaluation:
        return blocks
    if not any(block_type == "evaluation" for block_type, _o, _c in blocks):
        return blocks
    result = []
    for block_type, options, content in blocks:
        if block_type == "evaluation":
            table = build_evaluation_table(blocks, options, document_type, language)
            options = {**options, "_evaluation_html": render_evaluation_html(table, language)}
        result.append((block_type, options, content))
    return result

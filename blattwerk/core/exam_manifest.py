"""Klausur-Manifest: die Bewertungsdaten einer `.kbw` als versionierter JSON-Vertrag für andere Programme.

Erster Abnehmer ist der Korrektor (Nachbar-Repo): Er liest daraus Aufgaben,
Punkte und Erwartungen, statt sie neu einzugeben. Er bekommt es nur über die
Brücke des Schulpiloten (``schulpilot/bridges/blattwerk_korrektor``), die
`blattwerk.api.exam_manifest` aufruft und das Manifest in den Bewertungskatalog des
Korrektors übersetzt. Eine Kommandozeile dafür gibt es nicht mehr.

Das Manifest **berechnet nichts neu**, es setzt nur die vorhandenen
Einzelquellen zusammen:

* Nummern/Codes: `points_model.iter_units` (Aufgabe = laufende Nummer,
  Buchstabe nur bei mehr als einer Teilaufgabe) - dieselbe Beschriftung wie
  im Erwartungshorizont (`exam_expectation_horizon._target_rows`).
* Punkte: `build_points_model` / `subtask_effective`, Bonus über `is_bonus`.
* Erwartungen: `expectation_items.collect_expectation_targets` (Zuordnung)
  und die Felder von `ExpectationItem` (Punktklammer aus `points_suffix`),
  das erreichbare Maximum je Ziel aus `expectation_points_total`.
* Text: `inline_markup.parse_inline_markup` als flache Runs.

Vertrag (Version 1, `SCHEMA`/`VERSION`):

``{"schema", "version", "title", "subject", "errors": [{code, message, line}],
"tasks": [...], "task_expectations": [...]}``

* ``tasks``: je bewertbare Einheit (Teilaufgabe, sonst Aufgabe ohne
  Teilaufgaben) ``code`` (``"2A"``, ``"3"``), ``task`` (Nummer), ``subtask``
  (Buchstabe oder ``null``), ``task_title``, ``points`` (Dezimal-String oder
  ``null`` bei Punktproblemen), ``bonus``, ``afb``, ``part`` (Teil-Label oder
  ``null``), ``expectations``, ``expectations_max``, ``scoring`` (Ankreuz-Wertung
  ``all_or_nothing|per_box|per_box_penalty`` aus `answer_scoring`, wenn der Code
  Ankreuzblöcke enthält, sonst ``null``; die Formel kennt nur der Korrektor).
* ``task_expectations``: Erwartungen auf Aufgabenebene einer Aufgabe *mit*
  Teilaufgaben (``{"task", "expectations"}``) - sie gehören zu keinem Code.
* Eine Erwartung: ``index`` (Position im Ziel, Abzüge eingeschlossen),
  ``label``, ``runs`` (``{"kind": text|code|math, "text", "bold", "italic"}``),
  ``plain``, ``points`` (Dezimal-String oder ``null``), ``path``, ``cap``,
  ``deduction``, ``kind`` (Schlüssel aus `expectation_kinds` oder ``null``),
  ``kind_symbol``, ``kind_label``.
* ``errors``: blockierende Diagnosen (wie beim Export); dann ist ``tasks`` leer.
* ``layout`` (nur `build_exam_manifest`, aus einer Datei): Lage der Aufgaben aus
  der Druckkarte von ``<stem>.pdf`` neben der .kbw, ``{"status": ok|missing|outdated,
  "message", "pages", "regions", "answer_fields", "template_pdf"}``
  (`print_map.exam_layout_status`; ``answer_fields`` = Ankreuzkästchen, Vertrag dort).
  Fehlt das PDF oder ist es veraltet, bleiben Punkte und Erwartungen trotzdem
  nutzbar; nur die Lage fehlt, und ``message`` sagt, was zu tun ist.
* ``solution_layout``: dasselbe für die Lösungs-PDF ``<stem><solution_suffix>.pdf``
  (Bereiche der Lösungsfassung, für die Lösung neben der Abgabe).

Versionsregel: Neue Felder dürfen ohne Versionssprung hinzukommen;
Umbenennen, Entfernen oder eine geänderte Bedeutung erhöhen ``VERSION``.
Dezimalzahlen sind Strings mit ``.`` (exakt, keine Float-Rundung).
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from .answer_scoring import scoring_by_code
from .core_files import core_files
from .blatt_kern_shared import parse_blocks
from .blatt_validator import blocking_diagnostics, inspect_markdown_text
from .document_semantics import type_for_path
from .document_type_registry import DEFAULT_SOLUTION_SUFFIX, DOCUMENT_TYPE_EXAM
from .exam_analysis import parse_afb
from .exam_layout import block_codes
from .exam_parts import resolve_exam_parts
from .expectation_items import collect_expectation_targets, expectation_points_total
from .expectation_kinds import kind_by_key
from .frontmatter import content_after_frontmatter, parse_frontmatter
from .inline_markup import parse_inline_markup
from .points_model import build_points_model, subtask_effective, unit_code
from .print_map import VARIANT_SOLUTION, exam_layout_status

SCHEMA = "blattwerk.exam-manifest"
VERSION = 1
EXAM_TYPE = DOCUMENT_TYPE_EXAM


def build_exam_manifest(path: str | Path, *, solution_suffix: str = DEFAULT_SOLUTION_SUFFIX) -> dict:
    """Manifest einer `.kbw`-Datei; eine andere Endung ergibt nur einen Fehler im Manifest.

    ``solution_suffix`` nennt die Lösungs-PDF für ``solution_layout`` (die Einstellung
    der Nutzerin, `document_type_registry.solution_file_suffix`; `blattwerk.api` reicht
    sie durch).
    """
    path = Path(path)
    if type_for_path(path) != EXAM_TYPE:
        return _empty({}, [{"code": "MF001", "message": f"Keine Blattwerk-Klausur (.kbw): {path.name}", "line": None}])
    text = core_files().read_text(path)
    manifest = build_exam_manifest_from_text(text)
    manifest["layout"] = exam_layout_status(path, text)
    manifest["solution_layout"] = exam_layout_status(path, text, variant=VARIANT_SOLUTION, solution_suffix=solution_suffix)
    return manifest


def build_exam_manifest_from_text(text: str) -> dict:
    """Manifest eines Klausurtexts (siehe Moduldoku); blockierende Diagnosen ergeben ``errors`` und keine Aufgaben."""
    meta, _rest = parse_frontmatter(text)
    meta = meta if isinstance(meta, dict) else {}
    inspected = inspect_markdown_text(text, document_type=EXAM_TYPE)
    errors = [
        {"code": d.code, "message": d.message, "line": d.line_number}
        for d in blocking_diagnostics(inspected.diagnostics)
    ]
    manifest = _empty(meta, errors)
    if errors:
        return manifest
    content, _line = content_after_frontmatter(text)
    blocks = parse_blocks(content.strip())
    layout = resolve_exam_parts(blocks, EXAM_TYPE).layout
    targets, _issues = collect_expectation_targets(blocks)
    by_key = {(target.unit_index, target.subtask_position): target for target in targets}
    for unit_index, unit in enumerate(build_points_model(blocks)):
        part = None if layout is None else layout.part_for_block(unit.block_index).label
        title = str(unit.options.get("title") or "").strip()
        task_level = by_key.get((unit_index, None))
        if not unit.subtasks:
            manifest["tasks"].append(_task_entry(unit.number, None, title, unit.effective, unit.is_bonus, parse_afb(unit.options), part, task_level))
            continue
        if task_level is not None and task_level.items:
            manifest["task_expectations"].append({"task": unit.number, "expectations": _expectations(task_level.items)})
        for position, sub in enumerate(unit.subtasks):
            afb = parse_afb(sub.options) or parse_afb(unit.options)
            manifest["tasks"].append(_task_entry(
                unit.number, sub.letter, title, subtask_effective(unit, sub), sub.is_bonus or unit.is_bonus, afb, part,
                by_key.get((unit_index, position)),
            ))
    scorings = scoring_by_code(blocks, block_codes(blocks))
    for task in manifest["tasks"]:
        task["scoring"] = scorings.get(task["code"])
    return manifest


def _empty(meta: dict, errors: list[dict]) -> dict:
    """Manifest-Gerüst ohne Aufgaben."""
    return {
        "schema": SCHEMA,
        "version": VERSION,
        "title": str(meta.get("Titel") or "").strip(),
        "subject": str(meta.get("Fach") or "").strip(),
        "errors": errors,
        "tasks": [],
        "task_expectations": [],
    }


def _task_entry(number, letter, title, points, bonus, afb, part, target) -> dict:
    """Ein bewertbarer Code (Teilaufgabe oder Aufgabe ohne Teilaufgaben)."""
    items = target.items if target is not None else []
    return {
        "code": unit_code(number, letter),
        "task": number,
        "subtask": letter,
        "task_title": title,
        "points": decimal_text(points),
        "bonus": bool(bonus),
        "afb": afb,
        "part": part,
        "expectations": _expectations(items),
        "expectations_max": decimal_text(expectation_points_total(items).total) if items else None,
    }


def _expectations(items) -> list[dict]:
    """Die Erwartungen eines Ziels in Dokumentreihenfolge (Abzüge eingeschlossen)."""
    entries = []
    for index, item in enumerate(items):
        kind = kind_by_key(item.kind) if item.kind else None
        runs = _runs(item.text)
        entries.append({
            "index": index,
            "label": item.label,
            "runs": runs,
            "plain": "".join(run["text"] for run in runs),
            "points": decimal_text(item.points),
            "path": item.path,
            "cap": decimal_text(item.cap),
            "deduction": item.is_deduction,
            "kind": item.kind,
            "kind_symbol": kind.symbol if kind else None,
            "kind_label": kind.label if kind else None,
        })
    return entries


def _runs(text: str) -> list[dict]:
    """Flache Textläufe; ``!!Operator!!`` ist fett (wie gedruckt), Formeln und Code bleiben roh."""
    runs, _diagnostics = parse_inline_markup(text)
    return [
        {"kind": run.kind, "text": run.text, "bold": bool(run.bold), "italic": bool(run.italic)}
        for run in runs
        if run.text
    ]


def decimal_text(value) -> str | None:
    """Exakter Dezimal-String mit ``.`` (``Decimal("1.50")`` -> ``"1.5"``, ``10`` -> ``"10"``)."""
    if not isinstance(value, Decimal):
        return None
    text = f"{value.normalize():f}"
    return "0" if text in {"-0", ""} else text

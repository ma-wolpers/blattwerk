"""Erwartungshorizont einer Klausur als HTML/PDF (Plan Phase 6).

Datenquellen ausschließlich: `expectation_items` (Erwartungen aus `:::expectation`),
`points_model` (Punktzahlen), `exam_analysis` (Teilsummen) und
`exam_parts.resolve_exam_parts` (Teile, auch Wahlteile). Es gibt **keinen
Aufgabentext** und keine Musterlösung, nur die Erwartungen, und keine AFB-Statistik
(intern, nur in der Klausur-Übersicht des Editors). Bonuspunkte
(`bonus=true`) stehen getrennt: „Aufgabe 3 (2 P + 2 Bonuspunkte)“, „Aufgabe 3b
(+2 Bonuspunkte)“, Teilsummen ohne Bonus mit Bonus-Zusatz.

Fehlerverhalten:

* Blockierende Diagnosen (PK001/PK002/PK004/PK005, SL008 und alle anderen
  Fehler) → kein Export (`ValueError` mit Zusammenfassung).
* Ziel ohne jede `(P)`-Angabe → Export mit leerer Punktspalte, SL005.
* Teilweise annotiert (SL006) → Export mit der Validator-Warnung.
* (Teil-)Aufgabe ohne Erwartung → Zeile „keine Erwartung
  hinterlegt“, SL007.
"""

from __future__ import annotations

from html import escape
from pathlib import Path

from .answer_scoring import SCORING_LABELS, scoring_by_code
from .core_files import core_files
from .blatt_kern_io_pdf import write_pdf_from_html
from .markdown_factory import new_markdown, unwrap_single_paragraph
from .export_staging import write_document_output
from .blatt_kern_shared import parse_blocks
from .frontmatter import parse_frontmatter
from .blatt_validator import has_blocking_diagnostics, inspect_markdown_text, summarize_blocking_diagnostics
from .blatt_validator_types import BuildDiagnostic
from .exam_layout import block_codes
from .exam_parts import resolve_exam_parts
from .exam_analysis import analyze_exam
from .export_path_guardrails import validate_export_output_path
from .frontmatter import content_after_frontmatter
from .math_span_protection import convert_markdown_with_math
from .document_language import DEFAULT_LANGUAGE, label
from .points_model import (
    bonus_text,
    build_points_model,
    format_points,
    format_signed_points,
    points_text,
    points_with_bonus,
    subtask_effective,
    unit_code,
)
from .expectation_items import collect_expectation_targets
from .expectation_kinds import EXPECTATION_KINDS, deduction_label_for, kind_by_key
from .mathjax_support import PROFILE_PLAIN, mathjax_head
from .points_suffix import path_label
from .student_header import HEADER_DATE_KIND, InvalidHeaderValue, resolve_header_value

_REGION = "exam:expectation-horizon"
_STYLE = """
@page { size: A4 portrait; margin: 1.8cm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 9pt; color: #111; }
h1 { font-size: 14pt; margin: 0 0 0.2em; } h2 { font-size: 11.5pt; margin: 1em 0 0.3em; }
h3 { font-size: 10pt; margin: 0.9em 0 0.3em; } .meta { color: #444; margin: 0 0 0.8em; }
table { border-collapse: collapse; width: 100%; margin: 0.2em 0 0.6em; }
th, td { border: 1px solid #999; padding: 0.25em 0.45em; vertical-align: top; text-align: left; }
th { background: #eee; } td.num, th.num { width: 2.4em; text-align: center; }
td.pts, th.pts { width: 4.5em; text-align: center; } .target-row td { background: #f6f6f6; font-weight: 600; }
.missing { color: #a33; font-style: italic; } .path { font-weight: 600; } .deduction td { background: #fbf3f3; } .deduction-label { font-weight: 600; color: #a33; }
.option-cap td { font-style: italic; color: #444; } table.legend { width: auto; } td.kind { text-align: center; } .sum { font-weight: 600; margin: 0.2em 0 0.8em; }
"""


def _inline(text: str) -> str:
    """Erwartungstext als Inline-HTML (Markdown + Mathe-Schutz, ein einzelner Absatz ausgepackt)."""
    return unwrap_single_paragraph(convert_markdown_with_math(new_markdown(inline_markup=False), text, lambda value: value))


def _diag(code: str, message: str) -> BuildDiagnostic:
    """Export-Hinweis des Erwartungshorizonts (SL005/SL007), ohne Blockbezug."""
    return BuildDiagnostic(code=code, message=message, region_id=_REGION, anchor=message)


def build_expectation_horizon_html(text: str) -> tuple[str, list[BuildDiagnostic]]:
    """Erzeugt das HTML des Erwartungshorizonts samt eigener Hinweise (SL005/SL007)."""
    meta, _rest = parse_frontmatter(text)
    content, _line = content_after_frontmatter(text)
    blocks = parse_blocks(content.strip())
    units = build_points_model(blocks)
    targets, _issues = collect_expectation_targets(blocks)
    layout = resolve_exam_parts(blocks, "exam").layout
    analysis = analyze_exam(blocks, "exam")
    diagnostics: list[BuildDiagnostic] = []
    targets_by_key = {(t.unit_index, t.subtask_position): t for t in targets}
    scorings = scoring_by_code(blocks, block_codes(blocks))

    body = [f"<h1>Erwartungshorizont</h1>", _meta_line(meta)]
    current_part = None
    for unit_index, unit in enumerate(units):
        part = None if layout is None else layout.part_for_block(unit.block_index)
        if part is not None and part != current_part:
            if current_part is not None:
                body.append(_part_sum(analysis.parts[current_part.order]))
            body.extend(_part_heading(layout, part))
            current_part = part
        body.append(f"<h3>{escape(label('task_numbered', DEFAULT_LANGUAGE, number=unit.number))} ({_unit_points_text(unit)})</h3>")
        body.append("<table><tr><th class='num'>Nr.</th><th>Erwartung</th><th class='pts'>max. P.</th><th class='pts'>erreicht</th></tr>")
        keys = []
        if not unit.subtasks or (unit_index, None) in targets_by_key:
            keys.append((unit_index, None))  # Aufgabenebene (bei Teilaufgaben nur, wenn dort Erwartungen stehen)
        keys.extend((unit_index, position) for position in range(len(unit.subtasks)))
        for key in keys:
            body.extend(_target_rows(unit, key, targets_by_key.get(key), diagnostics, scorings))
        body.append("</table>")
    if current_part is not None:
        body.append(_part_sum(analysis.parts[current_part.order]))
    body.append(_part_sum(analysis.total))
    body.append(_kinds_legend(targets))
    document_title = escape(str(meta.get("Titel") or "").strip()) if isinstance(meta, dict) else ""
    # Ohne `Titel` nur "Erwartungshorizont" (früher doppelt: "Erwartungshorizont – Erwartungshorizont").
    title = f"Erwartungshorizont – {document_title}" if document_title else "Erwartungshorizont"
    html = (
        "<!DOCTYPE html>\n<html lang=\"de\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{title}</title>\n"
        f"{mathjax_head(PROFILE_PLAIN)}\n"
        f"<style>{_STYLE}</style>\n</head>\n<body>\n" + "\n".join(body) + "\n</body>\n</html>\n"
    )
    return html, diagnostics


def _meta_line(meta) -> str:
    """Kopfzeile des Erwartungshorizonts: Titel · Fach · Thema · Datum · Dauer.

    `Datum` folgt denselben Typregeln wie die Schülerkopfzeile
    (`student_header.resolve_header_value`): ISO-Datum → `TT.MM.JJJJ`,
    Platzhalter und ungültige Typen entfallen.
    """
    if not isinstance(meta, dict):
        return ""
    parts = []
    for key in ("Titel", "Fach", "Thema", "Datum", "Dauer"):
        if key == "Datum":
            try:
                value = resolve_header_value(HEADER_DATE_KIND, meta.get(key))
            except InvalidHeaderValue:
                value = None
        else:
            value = str(meta.get(key)).strip() if meta.get(key) else None
        if value:
            parts.append(value)
    return f"<p class='meta'>{escape(' · '.join(parts))}</p>" if parts else ""


def _target_rows(unit, key, target, diagnostics, scorings) -> list[str]:
    """Tabellenzeilen eines Ziels (Aufgabe oder Teilaufgabe); ergänzt SL005/SL007 in `diagnostics`.

    ``scorings`` (Code → Ankreuz-Wertung, `answer_scoring.scoring_by_code`): Hat der Code
    Ankreuzblöcke, sagt eine Zeile unter dem Ziel, wie die Kreuze zählen.
    """
    _unit_index, position = key
    if position is None:
        target_label = label("task_numbered", DEFAULT_LANGUAGE, number=unit.number)
    else:
        sub = unit.subtasks[position]
        target_label = label("task_numbered", DEFAULT_LANGUAGE, number=f"{unit.number}{sub.letter or ''}")
        expected = subtask_effective(unit, sub)
        bonus = sub.is_bonus or unit.is_bonus
        points = f"+{bonus_text(expected)}" if bonus else points_text(expected)
    rows = []
    if position is not None:
        rows.append(f"<tr class='target-row'><td colspan='4'>{escape(target_label)} ({escape(points)})</td></tr>")
    code = None if position is None and unit.subtasks else unit_code(unit.number, None if position is None else unit.subtasks[position].letter)
    if scorings.get(code):
        rows.append(f"<tr class='option-cap'><td class='num'></td><td>Ankreuzen: {escape(SCORING_LABELS[scorings[code]])}</td><td class='pts'></td><td class='pts'></td></tr>")
    if target is None or not target.items:
        diagnostics.append(_diag("SL007", f"Erwartungshorizont: {target_label} hat keine Erwartung (`:::expectation`)."))
        rows.append("<tr><td class='num'></td><td class='missing'>keine Erwartung hinterlegt</td><td class='pts'></td><td class='pts'></td></tr>")
        return rows
    if all(item.points is None for item in target.items):
        diagnostics.append(_diag("SL005", f"Erwartungshorizont: {target_label} hat keine Teilpunkte `(xP)`."))
    expectations = [item for item in target.items if not item.is_deduction]
    for item in expectations:
        points = _item_points_text(item)
        path = _alternative_label(item)
        number = escape(item.label) if item.label else ""  # nur selbst geschriebene Nummern, nie automatisch
        rows.append(f"<tr><td class='num'>{number}</td><td>{path}{_kind_symbol(item)}{_inline(item.text)}</td><td class='pts'>{points}</td><td class='pts'></td></tr>")
    caps = sorted({item.cap for item in expectations if item.is_option})
    if caps:
        rows.append(
            "<tr class='option-cap'><td class='num'></td><td>Optionen zählen zusammen höchstens "
            f"{escape(points_text(' bzw. '.join(format_points(cap) for cap in caps)))}</td><td class='pts'></td><td class='pts'></td></tr>"
        )
    for item in target.items:
        if item.is_deduction:
            rows.append(
                f"<tr class='deduction'><td class='num'></td><td><span class='deduction-label'>{escape(deduction_label_for(item.kind))}:</span> "
                f"{_kind_symbol(item)}{_inline(item.text)}</td><td class='pts'>{_item_points_text(item)}</td><td class='pts'></td></tr>"
            )
    return rows


def _alternative_label(item) -> str:
    """Kennzeichnung vor dem Text: `Weg A:` für alternative Wege, `Option:` für summative Optionen."""
    if item.path and not item.is_deduction:
        return f"<span class='path'>{escape(path_label(item.path))}:</span> "
    if item.is_option:
        return "<span class='path'>Option:</span> "
    return ""


def _kind_symbol(item) -> str:
    """Symbol des Erwartungstyps vor dem Text (leer ohne bzw. mit unbekanntem Typ)."""
    if item.kind is None:
        return ""
    kind = kind_by_key(item.kind)
    return f"<span class='kind' title='{escape(kind.label)}'>{kind.symbol}</span> "


def _kinds_legend(targets) -> str:
    """Eine Legende der tatsächlich verwendeten Erwartungstypen (Katalogreihenfolge), sonst leer."""
    used = {item.kind for target in targets for item in target.items if item.kind}
    if not used:
        return ""
    rows = "".join(
        f"<tr><td class='kind'>{kind.symbol}</td><td>{escape(kind.label)}</td><td>{escape(kind.description)}</td></tr>"
        for kind in EXPECTATION_KINDS if kind.key in used
    )
    return (
        "<h2>Erwartungstypen</h2>\n<table class='legend'><tr><th>Symbol</th><th>Typ</th><th>Bedeutung</th></tr>"
        f"{rows}</table>"
    )


def _item_points_text(item) -> str:
    """Punktspalte eines Erwartungspunkts: `2` bei `(2P)`, `−0,5` bei einem Abzug, leer ohne Zahlenwert.

    Alternative Wege und Optionen erkennt die Korrektur an der Kennzeichnung `Weg A:` bzw. `Option:` in
    der Erwartungsspalte, nicht an der Punktzahl.
    """
    if item.points is None:
        return ""
    return format_signed_points(item.points)


def _unit_points_text(unit) -> str:
    """Punktangabe im Aufgabentitel: `4 P`, `2 P + 2 Bonuspunkte` oder `+3 Bonuspunkte` (escaped)."""
    if unit.is_bonus:
        return escape(f"+{bonus_text(unit.bonus_points)}")
    return escape(points_with_bonus(unit.regular_points, unit.bonus_points))


def _part_heading(layout, part) -> list[str]:
    """Überschrift eines Teils; vor dem ersten Wahlteil eines Bereichs der Hinweis „k aus n“."""
    html = []
    group = next((group for group in layout.groups if group.part_ids[0] == part.part_id), None)
    if group is not None:
        html.append(f"<p class='choice-note'>Wahlbereich: {group.k} aus {len(group.part_ids)} Wahlteilen werden gewertet (die angekreuzten).</p>")
    html.append(f"<h2>{escape(part.heading or part.label)}</h2>")
    return html


def _part_sum(part) -> str:
    """Summenzeile eines Klausurteils bzw. der ganzen Klausur (`Gesamt`, mit Wahlteilen die erreichbaren Punkte).

    Bonuspunkte stehen getrennt dahinter.
    """
    sum_label = "Gesamt" if part.label == "Gesamt" else f"Summe {part.label}"
    return f"<p class='sum'>{escape(sum_label)}: {escape(points_with_bonus(part.points, part.bonus_points))}</p>"


def build_expectation_horizon(
    input_path, output_path, *, diagnostics_out: list | None = None
) -> Path:
    """Exportiert den Erwartungshorizont als `.html` oder `.pdf` (Endung von `output_path`).

    Das Ziel wird vor dem Rendern geprüft (Einstellung „Gesperrte Zieldatei“, `core_files().prepare_export_target`).

    Raises:
        ValueError: bei blockierenden Diagnosen (z. B. Punktfehlern).
        CoreFileLockedError: Ziel gesperrt unter „Fehler melden“.
    """
    target = validate_export_output_path(
        output_path, allowed_suffixes={".pdf", ".html"}
    )
    text = core_files().read_text(Path(input_path))
    inspected = inspect_markdown_text(text, document_type="exam")
    if has_blocking_diagnostics(inspected.diagnostics):
        raise ValueError(summarize_blocking_diagnostics(inspected.diagnostics))
    html, diagnostics = build_expectation_horizon_html(text)
    if diagnostics_out is not None:
        diagnostics_out.extend(diagnostics)
    return write_document_output(html, target, render_pdf=write_pdf_from_html)

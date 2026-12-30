"""Validation and diagnostics for Blattwerk markdown documents (öffentliche API).

Schlanker Einstiegspunkt: definiert die öffentlichen Funktionen
(`inspect_markdown_text`, `inspect_markdown_document`,
`has_blocking_diagnostics`, `summarize_blocking_diagnostics`) sowie die
Re-Exports `BuildDiagnostic`/`InspectedDocument`/`BLOCK_OPTION_SPECS`/
`OPTIONAL_FRONTMATTER_FIELDS`/`KNOWN_ANSWER_TYPES`, die externer Code (u. a.
`completion_catalogs.py` als `validator.BLOCK_OPTION_SPECS`/
`validator.OPTIONAL_FRONTMATTER_FIELDS`/`validator.KNOWN_ANSWER_TYPES`)
weiterhin unverändert aus `blattwerk.core.blatt_validator` importiert. Die
eigentliche Prüflogik ist auf Nachbarmodule verteilt: Konstanten
(`blatt_validator_constants.py`), Regex-Muster (`blatt_validator_patterns.py`),
Wert-Helper (`blatt_validator_value_helpers.py`), Marker-Syntax
(`blatt_validator_marker_syntax.py`), YAML-Entry-Validierung
(`blatt_validator_yaml_entries.py`) und die vier Kern-Validierungsschritte
(`blatt_validator_document.py`) — dieses Modul ruft sie nur noch in der
richtigen Reihenfolge auf.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from .core_files import core_files
from .blatt_kern_shared import parse_blocks
from .frontmatter import parse_frontmatter
from .blatt_validator_constants import (
    BLOCK_ALLOWED_OPTIONS,
    BLOCK_OPTION_KEY_ALIASES,
    BLOCK_OPTION_SPECS,
    CRITICAL_DIAGNOSTIC_CODES,
    KNOWN_ANSWER_TYPES,
    KNOWN_BLOCK_TYPES,
    REMOVED_BLOCK_NAMES,
    OPTION_VALUE_STYLE_CATALOGS,
    OPTIONAL_FRONTMATTER_FIELDS,
)
from .blatt_validator_block_options import _validate_block_options
from .blatt_validator_columns import _validate_columns_structure
from .blatt_validator_document import (
    _validate_block_type_specifics,
    _validate_frontmatter,
    _validate_yaml_answer_payload,
)
from .blatt_validator_marker_syntax import _collect_block_marker_syntax_diagnostics
from .blatt_validator_region import compute_block_region_id
from .blatt_validator_types import BuildDiagnostic, InspectedDocument
from .blatt_validator_value_helpers import (
    _collect_absolute_image_paths,
    _extract_validation_content_and_base_line,
)
from .blatt_validator_evaluation import validate_evaluation
from .blatt_validator_exam import validate_exam
from .blatt_validator_point_step import validate_point_step
from .blatt_validator_scoring import validate_scoring
from .blatt_validator_help import validate_help_blocks
from .blatt_validator_solution_display import validate_solution_display
from .blatt_validator_page_fill import validate_page_fill
from .block_availability import validate_block_availability
from .blatt_validator_geometry_labels import validate_geometry_labels
from .blatt_validator_tables import validate_tables
from .blatt_validator_answers import validate_block_contents
from .blatt_validator_task_references import validate_task_references
from .derived_block_dispatch import validate_derived_blocks
from .derived_tracetable import annotate_trace_sources
from .diagram_block_dispatch import validate_diagram_blocks
from .blatt_validator_operator_legend import validate_operator_legend
from .blatt_validator_points import validate_points
from .operator_legend import collect_used_operators

__all__ = [
    "BuildDiagnostic",
    "InspectedDocument",
    "BLOCK_OPTION_SPECS",
    "BLOCK_OPTION_KEY_ALIASES",
    "OPTION_VALUE_STYLE_CATALOGS",
    "OPTIONAL_FRONTMATTER_FIELDS",
    "KNOWN_ANSWER_TYPES",
    "has_blocking_diagnostics",
    "summarize_blocking_diagnostics",
    "inspect_markdown_text",
    "inspect_markdown_document",
]


def _collect_document_diagnostics(meta, blocks, content_text, content_base_line=1, cache=None, document_type="worksheet", point_step=None):
    """Orchestriert die vollständige Dokumentprüfung: Marker-Syntax, Frontmatter, je Block Optionen/Typ/YAML,
    abschließend die dokumentweite `columns`/`nextcol`/`endcolumns`-Paarungsprüfung (`BL007`-`BL011`).

    `cache` ist ein optionaler `BlockComputationCache` (siehe
    `blattwerk/core/block_computation_cache.py`), der an `_validate_yaml_answer_payload`
    durchgereicht wird -- Blocktypen mit teurer, deterministischer Validierung
    (z. B. `crossword`) können damit dasselbe Ergebnis wiederverwenden, das
    später beim Rendern erneut gebraucht wird, statt es zweimal zu berechnen.

    `point_step` (kleinster Punkteschritt, ``Decimal``) schaltet `KL019` zu; ohne ihn
    (Export, Manifest, Kommandozeile) prüft `blatt_validator_point_step` nichts."""
    diagnostics = _collect_block_marker_syntax_diagnostics(
        content_text, base_line=content_base_line
    )
    diagnostics.extend(_validate_frontmatter(meta))

    for index, (block_type, options, content) in enumerate(blocks):
        if block_type == "answer":
            diagnostics.append(
                BuildDiagnostic(
                    code="AN008",
                    message=(
                        "Legacy-Syntax `:::answer type=...` ist nicht mehr erlaubt. "
                        "Bitte dedizierten Blocktyp nutzen, z. B. `:::grid` oder `:::lines`."
                    ),
                    severity="error",
                    block_index=index,
                    block_type=block_type,
                )
            )
            continue

        absolute_image_paths = _collect_absolute_image_paths(content)
        if absolute_image_paths:
            preview = ", ".join(absolute_image_paths[:2])
            remainder = len(absolute_image_paths) - 2
            remainder_text = f" (+{remainder} weitere)" if remainder > 0 else ""
            diagnostics.append(
                BuildDiagnostic(
                    code="PT001",
                    message=(
                        "Absolute lokale Bildpfade gefunden. "
                        "Bitte relative Projektpfade verwenden: "
                        f"{preview}{remainder_text}"
                    ),
                    block_index=index,
                    block_type=block_type,
                    region_id=compute_block_region_id(block_type, options),
                    anchor="",
                )
            )

        if block_type in REMOVED_BLOCK_NAMES:
            replacement = REMOVED_BLOCK_NAMES[block_type]
            diagnostics.append(
                BuildDiagnostic(
                    code="BL013",
                    severity="error",
                    message=(
                        f"Den Blocknamen `{block_type}` gibt es nicht mehr, der Block heißt jetzt `{replacement}`. "
                        "Ganze Ordner stellt `tools/migrate_block_names.py` um."
                    ),
                    block_index=index,
                    block_type=block_type,
                    region_id=compute_block_region_id(block_type, options),
                    anchor="",
                )
            )
            continue

        if block_type not in KNOWN_BLOCK_TYPES:
            diagnostics.append(
                BuildDiagnostic(
                    code="BL001",
                    message=f"Unbekannter Blocktyp `{block_type}` wird ignoriert.",
                    block_index=index,
                    block_type=block_type,
                    region_id=compute_block_region_id(block_type, options),
                    anchor="",
                )
            )
            continue

        allowed_options = BLOCK_ALLOWED_OPTIONS.get(block_type, set())
        qrcode_url_value = _validate_block_options(
            diagnostics, index, block_type, options, allowed_options, document_type
        )

        is_answer_block = _validate_block_type_specifics(
            diagnostics, index, block_type, options, content, qrcode_url_value, document_type
        )
        if not is_answer_block:
            continue

        _validate_yaml_answer_payload(diagnostics, index, block_type, options, content, cache=cache)

    diagnostics.extend(_validate_columns_structure(blocks))
    diagnostics.extend(validate_points(blocks, document_type))
    diagnostics.extend(validate_exam(blocks, document_type))
    diagnostics.extend(validate_scoring(blocks, document_type))
    diagnostics.extend(validate_point_step(blocks, document_type, point_step))
    diagnostics.extend(validate_block_availability(blocks, document_type))
    diagnostics.extend(validate_solution_display(blocks, document_type))
    diagnostics.extend(validate_page_fill(blocks, document_type))
    diagnostics.extend(validate_help_blocks(blocks, document_type))
    diagnostics.extend(validate_evaluation(blocks, document_type))
    _, operator_diagnostics = collect_used_operators(blocks, meta)
    diagnostics.extend(operator_diagnostics)
    diagnostics.extend(validate_operator_legend(blocks, meta, document_type))
    diagnostics.extend(validate_geometry_labels(blocks))
    diagnostics.extend(validate_tables(blocks))
    diagnostics.extend(validate_diagram_blocks(blocks))
    diagnostics.extend(validate_derived_blocks(annotate_trace_sources(blocks)))
    diagnostics.extend(validate_block_contents(blocks))
    diagnostics.extend(validate_task_references(blocks))
    return _collapse_mj001_diagnostics(diagnostics)


def _collapse_mj001_diagnostics(diagnostics):
    """Kollabiert mehrfache `MJ001` (Formel-Syntax-Hinweis) auf ein Vorkommen pro Dokument.

    `MJ001` wird pro Block emittiert (siehe `_validate_block_type_specifics` in
    `blatt_validator_document.py`), war aber nie als dokumentweit einmalige
    Meldung gedacht -- die einzige "einmalig"-Logik im Repo betraf bisher nur
    das Popup-Signature-Gedächtnis in `blatt_ui_preview.py` (verhindert ein
    erneutes Modal bei unverändertem Dokument, zählt aber keine Vorkommen).
    Bewusst eine eng auf `MJ001` zugeschnittene Regel, kein allgemeiner
    Diagnostic-Deduplicator: der erste `MJ001`-Eintrag bleibt an seiner
    ursprünglichen Position (gleicher `block_index`, gleiche relative
    Reihenfolge zu allen anderen Diagnosen), jeder weitere wird entfernt und
    seine Anzahl der Message des ersten angehängt. Alle anderen Codes bleiben
    unverändert.
    """
    collapsed = []
    mj001_seen = False
    extra_mj001_count = 0
    for diagnostic in diagnostics:
        if diagnostic.code != "MJ001":
            collapsed.append(diagnostic)
            continue
        if not mj001_seen:
            mj001_seen = True
            collapsed.append(diagnostic)
        else:
            extra_mj001_count += 1

    if extra_mj001_count:
        for position, diagnostic in enumerate(collapsed):
            if diagnostic.code == "MJ001":
                collapsed[position] = replace(
                    diagnostic,
                    message=diagnostic.message + f" (+{extra_mj001_count} weitere Vorkommen im Dokument)",
                )
                break

    return collapsed


def blocking_diagnostics(diagnostics):
    """The diagnostics that block an export: every ``error`` and every code in `CRITICAL_DIAGNOSTIC_CODES`.

    The one definition of "blocking"; `has_blocking_diagnostics`,
    `summarize_blocking_diagnostics` and the exam manifest (`exam_manifest`) use it.
    """
    return [
        diagnostic
        for diagnostic in (diagnostics or [])
        if diagnostic.severity == "error" or diagnostic.code in CRITICAL_DIAGNOSTIC_CODES
    ]


def has_blocking_diagnostics(diagnostics):
    """Return true when diagnostics contain critical errors."""
    return bool(blocking_diagnostics(diagnostics))


def summarize_blocking_diagnostics(diagnostics):
    """Create compact error summary text for blocking diagnostics."""
    blocking = blocking_diagnostics(diagnostics)
    if not blocking:
        return ""

    lines = []
    for diagnostic in blocking[:5]:
        location = (
            f" [Block {diagnostic.block_index}]"
            if diagnostic.block_index is not None
            else ""
        )
        lines.append(f"- {diagnostic.code}{location}: {diagnostic.message}")

    remaining = len(blocking) - len(lines)
    if remaining > 0:
        lines.append(f"- ... und {remaining} weitere kritische Fehler")

    return "\n".join(lines)


def inspect_markdown_text(markdown_text, cache=None, document_type="worksheet", point_step=None):
    """Parse markdown text and return parsed document plus diagnostics.

    `cache` is an optional `BlockComputationCache`, forwarded to
    `_collect_document_diagnostics`/`_validate_yaml_answer_payload` -- see
    `blattwerk/core/block_computation_cache.py` for the ownership contract
    (callers open it, this function only ever receives it).

    `document_type` (aus der Dateiendung) schaltet typabhängige Prüfungen
    zu, z. B. Punkt-/Lösungsdiagnosen nur für Arbeitsblatt und Klausur.
    `point_step` (kleinster Punkteschritt) schaltet die Warnung `KL019` zu; nur Editor
    und Diagnosedialog der Vorschau übergeben ihn.
    """
    meta, _content_unused = parse_frontmatter(markdown_text)
    content, content_base_line = _extract_validation_content_and_base_line(markdown_text)
    blocks = parse_blocks(content)
    diagnostics = _collect_document_diagnostics(
        meta,
        blocks,
        content,
        content_base_line=content_base_line,
        cache=cache,
        document_type=document_type,
        point_step=point_step,
    )
    return InspectedDocument(meta=meta, blocks=blocks, diagnostics=diagnostics)


def inspect_markdown_document(md_path, cache=None):
    """Read markdown file and return parsed document plus diagnostics."""
    md_file = Path(md_path)
    text = core_files().read_text(md_file)
    return inspect_markdown_text(text, cache=cache)

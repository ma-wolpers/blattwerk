"""Prüfungen der Ankreuz-Wertung `scoring=` (KL015-KL018), Schlüssel und Schreibweisen aus `answer_scoring`.

- `KL015` (Fehler): `scoring` an einem Block, dessen Frage kein richtiges Kästchen hat.
  Der Korrektor könnte dann nichts werten. Richtig heißt, was gedruckt wird:
  `multiple_choice_groups` bzw. `parse_checkgrid_payload`, dieselben Parser wie im Renderer.
  Bewusst still: `checkgrid`-Zeilen ohne `correct` bleiben ungewertet, solange eine
  Zeile ein richtiges Feld hat.
- `KL016` (Hinweis): `scoring` außerhalb einer Klausur (.kbw) wirkt nicht.
- `KL017` (Fehler): Zwei Ankreuzblöcke derselben (Teil-)Aufgabe werten verschieden.
  Der Korrektor wertet je Aufgabe; ein stiller Vorrang des ersten Blocks würde anders
  werten als geschrieben. Blöcke mit unbekanntem Wert zählen hier nicht mit (schon `KL018`).
- `KL018` (Fehler): unbekannter Wert in einer Klausur. Nicht die generische `OP002`,
  denn die ist nur ein Hinweis; ein stiller Rückfall auf den Standard würde anders
  werten als gewollt.
"""

from __future__ import annotations

from .answer_scoring import DEFAULT_SCORING, SCORING_ALIASES, SCORING_BLOCK_TYPES, SCORING_LABELS, SCORING_OPTION, block_scoring, normalize_scoring
from .answer_special_checkgrid import parse_checkgrid_payload
from .blatt_kern_answer_choice import multiple_choice_groups
from .blatt_validator_region import block_diagnostic
from .blatt_validator_types import BuildDiagnostic
from .document_type_registry import DOCUMENT_TYPE_EXAM
from .exam_layout import block_codes


def validate_scoring(blocks, document_type: str) -> list[BuildDiagnostic]:
    """Alle `scoring`-Prüfungen eines Dokuments (siehe Moduldoku)."""
    diagnostics: list[BuildDiagnostic] = []
    scored = [
        index
        for index, (block_type, options, _content) in enumerate(blocks)
        if block_type in SCORING_BLOCK_TYPES and str((options or {}).get(SCORING_OPTION) or "").strip()
    ]
    if document_type != DOCUMENT_TYPE_EXAM:
        return [
            block_diagnostic(blocks, index, "KL016", "`scoring` wirkt nur in Klausuren (.kbw) und wird hier ignoriert.")
            for index in scored
        ]
    unknown = {index for index in scored if normalize_scoring(blocks[index][1][SCORING_OPTION]) is None}
    for index in scored:
        if index in unknown:
            diagnostics.append(_unknown_value(blocks, index))
        diagnostics.extend(_missing_correct(blocks, index))
    diagnostics.extend(_conflicting_scoring(blocks, unknown))
    return diagnostics


def _unknown_value(blocks, index) -> BuildDiagnostic:
    """`KL018` mit allen Schreibweisen, gruppiert nach Schlüssel (``all_or_nothing``/``alles``, ...)."""
    spellings = {}
    for spelling, key in SCORING_ALIASES.items():
        spellings.setdefault(key, []).append(spelling)
    allowed = ", ".join("/".join(names) for names in spellings.values())
    value = blocks[index][1][SCORING_OPTION]
    return block_diagnostic(blocks, index, "KL018", f"Unbekannte Ankreuz-Wertung `scoring={value}`. Erlaubt: {allowed}.", severity="error")


def _missing_correct(blocks, index) -> list[BuildDiagnostic]:
    """`KL015` je Frage (bei `mc`) bzw. je Block (bei `checkgrid`) ohne richtiges Kästchen."""
    block_type, options, content = blocks[index]
    if block_type == "checkgrid":
        _columns, rows = parse_checkgrid_payload(content)
        if rows and all(correct is None for _text, correct in rows):
            return [block_diagnostic(blocks, index, "KL015", "`scoring` ist gesetzt, aber keine Zeile hat `correct:`; der Korrektor kann nichts werten.", severity="error")]
        return []
    problems = []
    for question, choices in multiple_choice_groups(options or {}, content):
        if not any(correct for _label, correct in choices):
            where = f" bei „{question}“" if question else ""
            problems.append(block_diagnostic(blocks, index, "KL015", f"`scoring` ist gesetzt, aber keine Antwort ist als richtig markiert{where}.", severity="error"))
    return problems


def _conflicting_scoring(blocks, unknown: set[int]) -> list[BuildDiagnostic]:
    """`KL017` an jedem Block, der von der Wertung des ersten Blocks desselben Codes abweicht (ohne `unknown`)."""
    codes = block_codes(blocks)
    first_by_code: dict[str, str] = {}
    diagnostics = []
    for index, (block_type, options, _content) in enumerate(blocks):
        code = codes.get(index)
        if block_type not in SCORING_BLOCK_TYPES or code is None or index in unknown:
            continue
        scoring = block_scoring(options)
        first = first_by_code.setdefault(code, scoring)
        if first != scoring:
            diagnostics.append(block_diagnostic(
                blocks, index, "KL017",
                f"Aufgabe {code}: Die Ankreuzblöcke werten verschieden („{SCORING_LABELS[first]}“ und „{SCORING_LABELS[scoring]}“). Eine Aufgabe braucht eine Wertung; ohne `scoring` gilt „{SCORING_LABELS[DEFAULT_SCORING]}“.",
                severity="error",
            ))
    return diagnostics

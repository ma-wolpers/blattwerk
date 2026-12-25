"""Punkt- und Erwartungsdiagnosen (PK001–PK006, SL001/SL006/SL008, SL015–SL024).

Liest Punkte nur über `points_model`, Erwartungen und ihre Summe nur über
`expectation_items` und die Suffix-Grammatik nur über `points_suffix`
(Invariante I4). Gilt für Arbeitsblätter und Klausuren.

Fehler (blockieren den Export wie alle Blattwerk-Fehler): PK001, PK002,
PK004, PK005, SL008, SL018, SL019, SL020, SL021. Warnungen: PK003, PK006, SL001,
SL006, SL015, SL016, SL017, SL022, SL023, SL024.

SL024: Punktangaben in `:::solution` zählen nicht (die Lösung ist reiner
Text); sie gehören in `:::expectation`. Erkannt mit derselben Grammatik
(`expectation_items.solution_has_points`). SL004 entfällt: Eine Punktklammer
am Zeilenende beendet immer eine Erwartung, eine „falsche Stelle“ gibt es nicht.

Erwartungstypen (`(0,5P An)`) sind optional; ein unbekannter Typ ist nur eine
Warnung (SL017), Wert und Weg des Punkts zählen trotzdem. Ein Typ, der nur
als Abzug Sinn ergibt (`Lh`, `is_deduction_only_kind`), ohne Minuszeichen ist
die Warnung SL023.

Abzüge je Fehler (`(−0,5P)`) zählen in keine Summe; ein Weg-Buchstabe daran
ist wirkungslos (SL016).

Alternative Wege (`(0,5aP)`/`(1bP)`): PK002 vergleicht gemeinsam + bester
Weg (+ summative Optionen `(x/kP)`, höchstens k) exakt mit der Punktzahl.
Ein unlesbares Suffix (SL018) hat keinen Zahlenwert; für dieses Ziel
entfallen deshalb SL006, SL015 und PK002 (keine Doppelmeldung aus
derselben Ursache). Optionen: SL019 (verschiedene Höchstwerte), SL020
(Option > k), SL021 (Σ < k) sind Fehler, SL022 (Σ = k, Schreibweise
unnötig) eine Warnung. Entfallen: SL009–SL014.
"""

from __future__ import annotations

from decimal import Decimal

from .blatt_validator_region import block_diagnostic
from .blatt_validator_types import BuildDiagnostic
from .points_model import (
    STATUS_INCONSISTENT,
    STATUS_NON_NUMERIC,
    STATUS_OK,
    TaskUnit,
    build_points_model,
    format_points,
    subtask_effective,
)
from .expectation_kinds import is_deduction_only_kind, valid_kinds_hint
from .points_suffix import SUFFIX_GRAMMAR_HINT, SUFFIX_INVALID, path_label
from .expectation_items import collect_expectation_targets, expectation_points_total, solution_has_points
from .document_type_registry import has_points


def validate_points(blocks, document_type: str = "worksheet") -> list[BuildDiagnostic]:
    """Prüft Punktangaben und Erwartungen (nur Typen mit Capability `points`: Arbeitsblatt, Klausur)."""
    if not has_points(document_type):
        return []
    units = build_points_model(blocks)
    diagnostics = [d for unit in units for d in _unit_diagnostics(unit, blocks)]
    targets, issues = collect_expectation_targets(blocks)
    for issue in issues:
        severity = "error" if issue.code == "SL008" else "warning"
        diagnostics.append(block_diagnostic(blocks, issue.block_index, issue.code, issue.message, severity=severity))
    for target in targets:
        diagnostics.extend(_target_diagnostics(target, units[target.unit_index], blocks))
    diagnostics.extend(
        block_diagnostic(blocks, index, "SL024", "Punktangaben in `:::solution` zählen nicht -- Erwartungen mit Teilpunkten gehören in einen "
            "`:::expectation`-Block.")
        for index, (block_type, _options, content) in enumerate(blocks)
        if block_type == "solution" and solution_has_points(content)
    )
    return diagnostics


def _unit_diagnostics(unit: TaskUnit, blocks) -> list[BuildDiagnostic]:
    """Punktfehler einer Aufgabeneinheit aus `points_model` (PK001, PK003, PK004)."""
    label = f"Aufgabe {unit.number}"
    result = []
    if "PK001" in unit.codes:
        total = sum((sub.value for sub in unit.subtasks), Decimal(0))
        result.append(block_diagnostic(blocks, unit.block_index, "PK001", f"{label}: `points={unit.raw}` passt nicht zur Summe der Teilaufgaben ({format_points(total)}).", severity="error"))
    if "PK004" in unit.codes:
        result.append(block_diagnostic(blocks, unit.block_index, "PK004", f"{label}: Nur ein Teil der Teilaufgaben hat Punkte -- entweder alle oder keine bepunkten.", severity="error"))
    if "PK003" in unit.codes:
        result.append(block_diagnostic(blocks, unit.block_index, "PK003", f"{label}: Punktangabe ist keine Zahl."))
    return result


def _target_diagnostics(target, unit: TaskUnit, blocks) -> list[BuildDiagnostic]:
    """Diagnosen eines Erwartungsziels (Aufgabe oder Teilaufgabe), Reihenfolge siehe Moduldocstring."""
    anchor_index = target.block_indices[0]
    label = f"Aufgabe {unit.number}" + (f"{target.subtask_letter}" if target.subtask_letter else "")
    result = []
    unreadable = _unreadable_suffix_diagnostics(target, label, blocks, anchor_index)
    if unreadable:
        return result + unreadable
    for item in target.items:
        if item.kind_token and item.kind is None:
            result.append(block_diagnostic(blocks, anchor_index, "SL017", f"Erwartung zu {label}: unbekannter Erwartungstyp `{item.kind_token}` in `{item.suffix_text}`. "
                f"Gültig (Name oder Kürzel): {valid_kinds_hint()}."))
        if is_deduction_only_kind(item.kind) and not item.is_deduction:
            result.append(block_diagnostic(blocks, anchor_index, "SL023", f"Erwartung zu {label}: Erwartungstyp `{item.kind_token}` gilt nur als Abzug -- "
                f"Minuszeichen ergänzen, z. B. `(−1P {item.kind_token})`."))
        if item.is_deduction and item.path:
            result.append(block_diagnostic(blocks, anchor_index, "SL016", f"Erwartung zu {label}: Abzug `{item.suffix_text}` mit Weg-Buchstabe -- Abzüge gelten für die ganze "
                "(Teil-)Aufgabe, der Buchstabe wird ignoriert."))
    paths = sorted({item.path for item in target.items if item.path and not item.is_deduction})
    if len(paths) == 1:
        result.append(block_diagnostic(blocks, anchor_index, "SL015", f"Erwartung zu {label}: Nur {path_label(paths[0])} (`{paths[0]}`) ist markiert -- ohne zweiten Weg gibt es keine Alternative."))
    annotated = [item.points for item in target.items if item.points is not None]
    if not annotated:
        return result
    if target.is_task_level and unit.subtasks_pointed:
        result.append(block_diagnostic(blocks, anchor_index, "PK005", f"Erwartung zu {label}: Teilpunkte auf Aufgabenebene, obwohl die Teilaufgaben bepunktet sind.", severity="error"))
        return result
    if len(annotated) < len(target.items):
        result.append(block_diagnostic(blocks, anchor_index, "SL006", f"Erwartung zu {label}: Nur ein Teil der Erwartungen hat Punkte -- keine Summenprüfung."))
        return result
    expected = unit.effective if target.is_task_level else subtask_effective(unit, unit.subtasks[target.subtask_position])
    if expected is None:
        if unit.status in (STATUS_INCONSISTENT, STATUS_NON_NUMERIC):
            return result  # Punktfehler der Aufgabe ist bereits gemeldet
        result.append(block_diagnostic(blocks, anchor_index, "PK006", f"Erwartung zu {label}: Teilpunkte vergeben, aber {label} hat keine eigene Punktzahl."))
        return result
    total = expectation_points_total(target.items)
    option_problems = _option_diagnostics(target, total, label, blocks, anchor_index)
    result.extend(option_problems)
    if any(d.severity == "error" for d in option_problems):
        return result
    if total.total != expected and unit.status == STATUS_OK:
        result.append(block_diagnostic(blocks, anchor_index, "PK002", f"Erwartung zu {label}: Summe der Teilpunkte ({_total_text(total)}) "
            f"weicht von der Punktzahl ({format_points(expected)}) ab.", severity="error"))
    return result


def _unreadable_suffix_diagnostics(target, label: str, blocks, anchor_index: int) -> list[BuildDiagnostic]:
    """SL018 (unlesbares Suffix) je betroffenem Punkt, als Fehler."""
    result = []
    for item in target.items:
        if item.suffix_status == SUFFIX_INVALID:
            result.append(block_diagnostic(blocks, anchor_index, "SL018", f"Erwartung zu {label}: Punktangabe `{item.suffix_text}` ist nicht lesbar. Erlaubt: {SUFFIX_GRAMMAR_HINT}.", severity="error"))
    return result


def _total_text(total) -> str:
    """Summe für PK002: `2` bzw. bei Wegen `gemeinsam 1 + bester Weg a 1 = 2`."""
    if not total.paths:
        return format_points(total.total)
    parts = [f"gemeinsam {format_points(total.shared)}"]
    if total.paths:
        parts.append(f"bester {path_label(total.best_path)} {format_points(total.paths[total.best_path])}")
    if total.option_caps:
        cap = max(total.option_caps)
        parts.append(f"Optionen {format_points(min(total.options, cap))} (höchstens {format_points(cap)})")
    return " + ".join(parts) + f" = {format_points(total.total)}"


def _option_diagnostics(target, total, label: str, blocks, anchor_index: int) -> list[BuildDiagnostic]:
    """Prüft summative Optionen `(x/kP)` eines Ziels (SL019–SL022).

    * SL019 (Fehler): verschiedene Höchstwerte k in einem Ziel -- unklar,
      welcher gilt (GRENZE: eine Optionsgruppe je Ziel).
    * SL020 (Fehler): eine einzelne Option bringt mehr als k Punkte.
    * SL021 (Fehler): Σ Optionen < k -- der Höchstwert ist nicht erreichbar.
    * SL022 (Warnung): Σ Optionen = k -- jede Option wird gebraucht, die
      Schreibweise `(x/kP)` ist unnötig, `(xP)` genügt.
    """
    if not total.option_caps:
        return []
    if len(total.option_caps) > 1:
        caps = ", ".join(format_points(cap) for cap in sorted(total.option_caps))
        return [block_diagnostic(blocks, anchor_index, "SL019", f"Erwartung zu {label}: Optionen mit verschiedenen Höchstwerten ({caps}) -- alle `(x/kP)` "
            "eines Ziels brauchen dasselbe k.", severity="error")]
    cap = next(iter(total.option_caps))
    result = [
        block_diagnostic(blocks, anchor_index, "SL020", f"Erwartung zu {label}: Option `{item.suffix_text}` bringt mehr als den Höchstwert {format_points(cap)}.", severity="error")
        for item in target.items if item.is_option and item.points > cap
    ]
    if total.options < cap:
        result.append(block_diagnostic(blocks, anchor_index, "SL021", f"Erwartung zu {label}: Die Optionen ergeben zusammen nur {format_points(total.options)} von "
            f"höchstens {format_points(cap)} Punkten -- der Höchstwert ist nicht erreichbar.", severity="error"))
    elif total.options == cap:
        result.append(block_diagnostic(blocks, anchor_index, "SL022", f"Erwartung zu {label}: Die Optionen ergeben genau den Höchstwert {format_points(cap)} -- jede wird "
            "gebraucht, `(xP)` genügt statt `(x/kP)`."))
    return result

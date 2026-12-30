"""`KL019` (Warnung): Punkte einer Klausur, die nicht zum kleinsten Punkteschritt passen.

Den Schritt stellt die Lehrkraft ein (Einstellungen → Bewertung, Standard 0,5 P; Regel
in ``stammbuch.point_step``, Nutzerentscheidung 2026-12-30). Es wird nie gerundet: Ein
Wert neben dem Schritt ist ein Fehler im Klausurentwurf, und Blattwerk sagt es schon
beim Schreiben, nicht erst der Korrektor beim Bewerten. Gemeldet wird:

* ein **Ankreuz-Anteil** neben dem Schritt: (Teil-)Aufgabenpunkte geteilt durch die
  richtigen Kästchen (``stammbuch.checkbox_scoring.share_fits``, dieselbe Formel wie der
  Korrektor; Kästchen aus ``answer_correct_boxes``). Solche Kreuze liest der Korrektor
  nicht (``2 P auf 3 Kästchen = 0,67 P je Kreuz``);
* **(Teil-)Aufgabenpunkte** neben dem Schritt (volle Punkte gehen beim Bewerten zwar
  immer, Teilpunkte darunter aber nicht);
* **Erwartungspunkte und Deckel** ``(x/kP)`` neben dem Schritt (Abzüge mit ihrem Betrag).

Nur in Klausuren und nur, wenn der Aufrufer einen Schritt übergibt (Editor und
Diagnosedialog der Vorschau). Export, Manifest und Kommandozeile prüfen ohne Schritt: Dort
zählen nur Fehler, und ``KL019`` ist keiner.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from stammbuch.checkbox_scoring import box_share, share_fits
from stammbuch.point_step import fits_step, point_step_of, step_text

from .answer_correct_boxes import correct_boxes
from .answer_scoring import SCORING_BLOCK_TYPES, scoring_by_code
from .blatt_validator_region import block_diagnostic
from .blatt_validator_types import BuildDiagnostic
from .document_type_registry import DOCUMENT_TYPE_EXAM
from .exam_layout import block_codes
from .expectation_items import collect_expectation_targets
from .points_model import build_points_model, format_points, subtask_effective, unit_code

CODE = "KL019"


def point_step_setting(raw: object, document_type: str | None) -> tuple[Decimal | None, list[BuildDiagnostic]]:
    """Der Schritt aus der Einstellung für `validate_point_step`, nie still der Standard.

    Ein unlesbarer Wert schaltet `KL019` aus und gibt für eine Klausur einen sichtbaren
    Hinweis zurück (wie im Korrektor, der dann Punkte gar nicht erst annimmt).

    Args:
        raw: Gespeicherter Wert (``user_preferences["point_step"]``); ``None`` = Standard 0,5.
        document_type: Typ des geprüften Dokuments; nur Klausuren bekommen den Hinweis.

    Returns:
        ``(Schritt, [])`` oder ``(None, [Hinweis])`` bzw. ``(None, [])`` außerhalb einer Klausur.
    """
    try:
        return point_step_of(raw), []
    except ValueError as error:
        if document_type != DOCUMENT_TYPE_EXAM:
            return None, []
        hint = f"{error} Die Punkte werden deshalb nicht geprüft; bitte unter Einstellungen → Bewertung einen Schritt wählen."
        return None, [BuildDiagnostic(code=CODE, message=hint, line_number=1)]


def validate_point_step(blocks, document_type: str, point_step: Decimal | None) -> list[BuildDiagnostic]:
    """Alle `KL019`-Warnungen eines Dokuments (siehe Moduldoku); ohne Schritt oder außerhalb einer Klausur keine.

    Args:
        blocks: Blockliste ``(typ, optionen, inhalt)``.
        document_type: Kanonischer Dokumenttyp.
        point_step: Kleinster Punkteschritt (``stammbuch.point_step_of``) oder ``None``.
    """
    if point_step is None or document_type != DOCUMENT_TYPE_EXAM:
        return []
    step = step_text(point_step)
    diagnostics: list[BuildDiagnostic] = []
    points_by_code = _task_points(blocks)
    for code, (points, index) in points_by_code.items():
        if not fits_step(points, point_step):
            diagnostics.append(block_diagnostic(
                blocks, index, CODE, f"Aufgabe {code} ist {_text(points)} P wert, Punkte gehen in Schritten von {step} P."
            ))
    diagnostics.extend(_shares(blocks, {code: points for code, (points, _index) in points_by_code.items()}, point_step))
    diagnostics.extend(_expectations(blocks, point_step))
    return diagnostics


def _task_points(blocks) -> dict[str, tuple[Decimal, int]]:
    """Code → (Punkte, Block) aller bewertbaren Einheiten mit lesbaren Punkten (wie das Manifest sie zählt)."""
    found: dict[str, tuple[Decimal, int]] = {}
    for unit in build_points_model(blocks):
        if not unit.subtasks:
            if isinstance(unit.effective, Decimal):
                found[unit_code(unit.number, None)] = (unit.effective, unit.block_index)
            continue
        for sub in unit.subtasks:
            points = subtask_effective(unit, sub)
            if points is not None:
                found[unit_code(unit.number, sub.letter)] = (points, sub.block_index)
    return found


def _shares(blocks, points_by_code: dict[str, Decimal], point_step: Decimal) -> list[BuildDiagnostic]:
    """`KL019` am ersten Ankreuzblock je Code, dessen Anteil je Kästchen nicht zum Schritt passt."""
    codes = block_codes(blocks)
    correct: dict[str, int] = {}
    first: dict[str, int] = {}
    for index, (block_type, options, content) in enumerate(blocks):
        code = codes.get(index)
        if block_type in SCORING_BLOCK_TYPES and code is not None:
            correct[code] = correct.get(code, 0) + sum(correct_boxes(block_type, options or {}, content).values())
            first.setdefault(code, index)
    diagnostics = []
    for code, scoring in scoring_by_code(blocks, codes).items():
        points = points_by_code.get(code)
        if points is None or share_fits(scoring, points, correct[code], point_step):
            continue
        share = box_share(scoring, points, correct[code])
        diagnostics.append(block_diagnostic(
            blocks, first[code], CODE,
            f"Aufgabe {code}: {_text(points)} P auf {correct[code]} richtige Kästchen sind {_text(share)} P je Kreuz, "
            f"Punkte gehen in Schritten von {step_text(point_step)} P. Der Korrektor liest diese Kreuze nicht.",
        ))
    return diagnostics


def _expectations(blocks, point_step: Decimal) -> list[BuildDiagnostic]:
    """`KL019` am Erwartungsblock je Erwartung, deren Punkte oder Deckel nicht zum Schritt passen."""
    targets, _issues = collect_expectation_targets(blocks)
    diagnostics = []
    for target in targets:
        index = target.block_indices[0] if target.block_indices else None
        for item in target.items:
            for value in (item.points, item.cap):
                if index is None or value is None or fits_step(abs(value), point_step):
                    continue
                diagnostics.append(block_diagnostic(
                    blocks, index, CODE,
                    f"Erwartung „{_short(item.text)}“: {_text(abs(value))} P, Punkte gehen in Schritten von {step_text(point_step)} P.",
                ))
    return diagnostics


def _text(points: Decimal) -> str:
    """Punkte für die Meldung, auf zwei Stellen (``0,67``), wie der Korrektor sie nennt."""
    return format_points(points.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP).normalize())


def _short(text: str, limit: int = 40) -> str:
    """Anfang des Erwartungstexts für die Meldung."""
    clean = " ".join(str(text or "").split())
    return clean if len(clean) <= limit else clean[: limit - 1] + "…"

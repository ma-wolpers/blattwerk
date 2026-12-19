"""Validator für Material-Dokumente (`.mbw`).

Der Renderer ist bei Optionen absichtlich tolerant: ungültige Werte fallen
still auf den Standard zurück, leere Stücke werden übersprungen. Damit das
nicht unbemerkt bleibt, meldet dieser Validator:

* ``MBW001`` (Fehler): `art:` fehlt oder nennt keine bekannte Unterart --
  ohne Unterart wird nichts gerendert.
* ``MBW002`` (Fehler): Das Dokument enthält keinen Abschnitt.
* ``MBW003`` (Warnung): Auf einen `---`-Trenner folgt ein leeres Stück
  (z. B. doppeltes `---` oder `---` am Ende) -- vermutlich ein Tippfehler.
* ``MBW004`` (Warnung): Ungültiger Wert einer Gestaltungsoption.
* ``MBW005`` (Warnung): Option, die die gewählte Unterart nicht kennt.
* ``MBW006`` (Warnung, nur beim HTML-Export): Das Dokument enthält Formeln;
  eine exportierte HTML-Datei braucht für sie Internet
  (`document_diagnostics.HTML_EXPORT_ONLY_CODES`). Einmal je Dokument, an der
  ersten Formel.

Dazu kommen die Diagnosen der Unterart (`MaterialKind.inspect`), beim Domino
(`kind_domino.inspect`):

* ``MBW007`` (Fehler): Zeile oder Block, aus dem kein Paar wird (kein oder
  mehr als ein `|`, leere Hälfte, mehrere `--`).
* ``MBW008`` (Fehler): weniger als drei Paare.
* ``MBW009`` (Warnung): Aufgabe oder Antwort kommt doppelt vor -- die Kette
  wäre mehrdeutig. Die
Marker-Diagnosen (`document_type`, FM008-FM010) kommen wie bei allen Typen
zusätzlich aus `document_semantics.marker_diagnostics`.
"""

from __future__ import annotations

from ..blatt_validator_types import BuildDiagnostic
from ..math_span_protection import find_math_span_ranges
from ..mathjax_support import HTML_EXPORT_MATH_NOTICE
from .kinds import KIND_KEY
from .options import option_problems
from .render import missing_kind_message
from .source import parse_material


def inspect_material_text(text: str) -> list[BuildDiagnostic]:
    """Prüft einen `.mbw`-Text und liefert alle Material-Diagnosen.

    Args:
        text: Vollständiger Dokumenttext inkl. Frontmatter.

    Returns:
        Diagnosen in der Reihenfolge Unterart, Optionen, leere Stücke,
        leeres Dokument, Unterart-eigene Diagnosen.
    """
    parsed = parse_material(text)
    diagnostics: list[BuildDiagnostic] = []
    if parsed.kind is None or parsed.options is None:
        diagnostics.append(
            BuildDiagnostic(code="MBW001", message=missing_kind_message(parsed.meta.get(KIND_KEY)), severity="error")
        )
    else:
        diagnostics.extend(_option_diagnostics(parsed))
    diagnostics.extend(
        BuildDiagnostic(
            code="MBW003",
            message="Leerer Abschnitt nach '---' (doppelter oder abschließender Trenner?).",
            severity="warning",
            line_number=line,
        )
        for line in parsed.empty_segment_lines
    )
    if not parsed.sections:
        diagnostics.append(
            BuildDiagnostic(
                code="MBW002",
                message="Das Dokument enthält keinen Inhalt. Abschnitte werden durch '---' getrennt.",
                severity="error",
            )
        )
    elif parsed.kind is not None and parsed.options is not None:
        diagnostics.extend(parsed.kind.inspect(parsed.sections, parsed.options))
    diagnostics.extend(_math_notice(parsed.sections))
    return diagnostics


def _math_notice(sections) -> list[BuildDiagnostic]:
    """`MBW006` an der ersten Formel (`$…$`/`$$…$$`, gleiche Erkennung wie der Formelschutz), sonst nichts."""
    for section in sections:
        ranges = find_math_span_ranges(section.text)
        if ranges:
            line = section.line_number + section.text.count("\n", 0, ranges[0][0])
            return [BuildDiagnostic(code="MBW006", message=HTML_EXPORT_MATH_NOTICE, severity="warning", line_number=line)]
    return []


def _option_diagnostics(parsed) -> list[BuildDiagnostic]:
    """MBW004 für ungültige, MBW005 für von der Unterart nicht vorgesehene Optionen."""
    invalid, unexpected = option_problems(parsed.meta, parsed.kind.layout, parsed.kind.options)
    diagnostics = [
        BuildDiagnostic(
            code="MBW004", message=f"Ungültige Option {problem} -- es gilt der Standardwert.", severity="warning"
        )
        for problem in invalid
    ]
    diagnostics.extend(
        BuildDiagnostic(
            code="MBW005",
            message=f"Die Option `{name}` gilt für die Unterart {parsed.kind.label} nicht und wird ignoriert.",
            severity="warning",
        )
        for name in unexpected
    )
    return diagnostics

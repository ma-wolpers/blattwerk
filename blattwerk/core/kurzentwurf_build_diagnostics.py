"""Kurzentwurf-Diagnosen für Vorschau und Export: Übersetzung und Fehlerzusammenfassung.

Vorher führten `document_preview_build` und `document_export_build` je eine wortgleiche
Übersetzung und eine fast gleiche Zusammenfassung; nur die Überschrift unterscheidet sich.
"""

from __future__ import annotations

from .blatt_validator_types import BuildDiagnostic

MAX_LISTED_DIAGNOSTICS = 5
"""So viele Befunde nennt die Fehlermeldung höchstens, damit sie lesbar bleibt."""


def to_build_diagnostic(diagnostic) -> BuildDiagnostic:
    """Übersetzt eine Diagnose der Kurzentwurf-Runtime in eine `BuildDiagnostic`.

    Die Runtime liefert eigene Objekte; fehlende Felder bekommen neutrale Werte
    (`KZF000`, „Kurzentwurf-Fehler“, Warnung), damit Vorschau und Export nie an
    einer unvollständigen Diagnose scheitern.

    Args:
        diagnostic: Diagnose der Runtime mit `code`, `message`, `severity`, `line`.
    """
    line_number = getattr(diagnostic, "line", None)
    return BuildDiagnostic(
        code=str(getattr(diagnostic, "code", "KZF000") or "KZF000"),
        message=str(getattr(diagnostic, "message", "Kurzentwurf-Fehler") or "Kurzentwurf-Fehler"),
        severity=str(getattr(diagnostic, "severity", "warning") or "warning"),
        line_number=int(line_number) if isinstance(line_number, int) else None,
    )


def kurzentwurf_error_summary(diagnostics: list[BuildDiagnostic], headline: str) -> str:
    """Fehlermeldung für einen gescheiterten Kurzentwurf-Lauf.

    Nennt bevorzugt die Fehler (sonst alle Befunde), höchstens `MAX_LISTED_DIAGNOSTICS`,
    je mit Code und Zeile.

    Args:
        diagnostics: Befunde des Laufs.
        headline: Satz ohne Schlusspunkt, etwa „Kurzentwurf konnte nicht gerendert werden“.

    Example:
        >>> kurzentwurf_error_summary([], "Kurzentwurf konnte nicht gerendert werden")
        'Kurzentwurf konnte nicht gerendert werden.'
    """
    if not diagnostics:
        return f"{headline}."
    errors = [diag for diag in diagnostics if str(diag.severity or "").lower() == "error"]
    lines = []
    for diagnostic in (errors or diagnostics)[:MAX_LISTED_DIAGNOSTICS]:
        location = f" Zeile {diagnostic.line_number}" if diagnostic.line_number is not None else ""
        lines.append(f"- {diagnostic.code}{location}: {diagnostic.message}")
    return f"{headline}:\n\n" + "\n".join(lines)

"""Schreibt Sprechernotizen (Präsentatormodus) in die Folien eines PPTX-Exports.

Die Notizen kommen aus `presentation_slide_notes` über die Ausgabeliste
``slide_notes_out`` des Builds: ein Eintrag pro gerenderter Folie in
DOM-Reihenfolge. Beide PPTX-Wege nutzen diese eine Funktion:

* editierbar: eine PPTX-Folie pro ``.ab-slide``-Section -- Zählung passt immer;
* Raster (Screenshots): eine PPTX-Folie pro PDF-Seite -- passt, solange keine
  Folie überläuft.

GRENZE: Läuft eine Folie über (Warnung PT002), hat das PDF mehr Seiten als
Folien; die Zuordnung Notiz -> Folie ist dann nicht mehr eindeutig. Statt
Notizen an falsche Folien zu hängen, entfallen dann alle Notizen und die
Warnung `PPTX004` erklärt warum.
"""

from __future__ import annotations

from .blatt_validator_types import BuildDiagnostic

PPTX004_SPEAKER_NOTES_SKIPPED = "PPTX004"
"""Warnung: Sprechernotizen entfallen, weil Folien- und Notizenzahl abweichen."""


def apply_speaker_notes(slides, notes, diagnostics_out=None) -> int:
    """Setzt je Folie den Notiztext; leere Notizen legen keine Notizseite an.

    Args:
        slides: python-pptx-Folien in Präsentationsreihenfolge (``prs.slides``
            oder eine Liste davon).
        notes: Notiztexte aus ``slide_notes_out``, ein Eintrag pro Folie.
        diagnostics_out: optionale Liste; erhält `PPTX004`, wenn die Anzahl
            nicht passt und Kommentare vorhanden gewesen wären.

    Returns:
        Anzahl der Folien, die eine Notiz bekommen haben.

    Example:
        >>> apply_speaker_notes([], [])
        0
    """
    slides = list(slides)
    notes = list(notes or [])
    if len(slides) != len(notes):
        if any(notes) and diagnostics_out is not None:
            diagnostics_out.append(
                BuildDiagnostic(
                    code=PPTX004_SPEAKER_NOTES_SKIPPED,
                    message=(
                        f"Sprechernotizen ausgelassen: {len(slides)} PPTX-Folien, aber {len(notes)} "
                        "Folien mit Kommentaren -- vermutlich läuft eine Folie über (PT002)."
                    ),
                    severity="warning",
                )
            )
        return 0
    written = 0
    for slide, text in zip(slides, notes):
        if text:
            slide.notes_slide.notes_text_frame.text = text
            written += 1
    return written

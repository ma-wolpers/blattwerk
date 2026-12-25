"""Editor-Hervorhebung: gemeinsames Span-Modell aller Highlighter (ohne Tk).

Die Highlighter (`highlight_inline.py`, `highlight_worksheet.py`,
`kurzentwurf_runtime/highlight.py`) liefern nur `HighlightSpan`-Werte; der
Editor-Mixin (`blatt_ui_editor_highlight.py`) übersetzt sie in Tk-Indizes und
setzt die Tags. Farben und Tag-Priorität stehen ausschließlich in
`blattwerk/ui/editor_syntax_palette.py`.
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass


@dataclass(frozen=True)
class HighlightSpan:
    """Ein zu färbender Bereich innerhalb **einer** Zeile.

    Attributes:
        tag: Tag-Name aus der Farbtabelle (`SYNTAX_TAG_STYLES`).
        line: Zeilennummer, 1-basiert (wie Tk-Indizes).
        start: Anfangsspalte (0-basiert, Zeichen).
        end: Endspalte (exklusiv); ``None`` bedeutet „bis Zeilenende“ (Tk `N.end`).
        through_newline: ``True`` schließt den Zeilenumbruch ein (Tk `N+1.0`),
            damit eine Hintergrundfarbe über die ganze Editorbreite reicht
            (Phasenbänder). Gilt nur zusammen mit ``end=None``.
    """

    tag: str
    line: int
    start: int
    end: int | None = None
    through_newline: bool = False


class LineOffsets:
    """Rechnet absolute Textpositionen in `(Zeile, Spalte)` um, z. B. für mehrzeilige Regex-Treffer.

    Die Zeilenanfänge werden einmal berechnet; jede Umrechnung ist eine
    binäre Suche. Zeilen sind durch ``\\n`` getrennt wie im Tk-Textwidget
    (`widget.get("1.0", "end-1c")`).
    """

    def __init__(self, text: str):
        """Merkt sich die Anfangsposition jeder Zeile von `text`."""
        self._starts = [0]
        for index, char in enumerate(text):
            if char == "\n":
                self._starts.append(index + 1)

    def position(self, offset: int) -> tuple[int, int]:
        """`(Zeile 1-basiert, Spalte)` der absoluten Position `offset`."""
        line_index = bisect.bisect_right(self._starts, offset) - 1
        return line_index + 1, offset - self._starts[line_index]

    def spans(self, tag: str, start: int, end: int) -> list[HighlightSpan]:
        """Zerlegt den absoluten Bereich `[start, end)` in einen `HighlightSpan` je berührter Zeile.

        Leere Teilstücke (z. B. ein Treffer, der genau am Zeilenumbruch endet)
        entfallen; Zwischenzeilen werden bis zum Zeilenende gefärbt.
        """
        first_line, first_col = self.position(start)
        last_line, last_col = self.position(end)
        if first_line == last_line:
            return [HighlightSpan(tag, first_line, first_col, last_col)] if last_col > first_col else []
        result = [HighlightSpan(tag, first_line, first_col, None)]
        result.extend(HighlightSpan(tag, line, 0, None) for line in range(first_line + 1, last_line))
        if last_col > 0:
            result.append(HighlightSpan(tag, last_line, 0, last_col))
        return result

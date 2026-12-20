"""Kurzentwurf-DSL: Rolle jeder Quellzeile, wie der Parser (`dsl.py`) sie gelesen hat.

`parse_kurzentwerfer_text` hält für jede Zeile fest, als was sie zählt und in
welche Spalte ihr Inhalt geht. Die Editor-Hervorhebung
(`kurzentwurf_runtime/highlight.py`) liest nur diese Rollen und baut die
Zustandsmaschine (aktive Spalte, `|`-Wechsel, auskommentierte Zeilen) damit
nicht ein zweites Mal nach.
"""

from __future__ import annotations

from dataclasses import dataclass

ROLE_FRONTMATTER = "frontmatter"
ROLE_META = "meta"
"""`@title:`/`@start:`-Metazeile vor der ersten Phase."""
ROLE_PHASE = "phase"
ROLE_SEPARATOR = "separator"
"""`---` als Segmenttrenner innerhalb einer Phase."""
ROLE_MARKER = "marker"
ROLE_COLUMN_SWITCH = "column_switch"
ROLE_INLINE_PIPE = "inline_pipe"
"""Zeile mit `|` im Text: ungültige Inline-Pipe-Syntax (`KZF042`)."""
ROLE_CONTINUATION = "continuation"
"""Folgezeile ohne Marker; ihr Inhalt geht in `LineRole.column`."""
ROLE_COMMENT = "comment"
"""Zeile eines reinen `%%…%%`-Kommentarbereichs, nie Struktur."""
ROLE_BLANK = "blank"
ROLE_OUTSIDE = "outside"
"""Text vor der ersten Phase, den der Parser übergeht."""


@dataclass(frozen=True)
class LineRole:
    """Rolle einer Quellzeile.

    Attributes:
        line: Zeilennummer, 1-basiert.
        kind: Eine der `ROLE_*`-Konstanten.
        column: Spaltenschlüssel (`LineMarkerSpec.target_field`), in den der
            Inhalt der Zeile geht; bei Markern die Spalte des Markers, bei
            `|`-Wechseln die neue aktive Spalte, sonst ``None``.
        marker: Marker-Token wie in `LINE_MARKER_SPECS` (`S>`, `s<`, `ant>` …),
            nur bei `ROLE_MARKER`.
    """

    line: int
    kind: str
    column: str | None = None
    marker: str | None = None

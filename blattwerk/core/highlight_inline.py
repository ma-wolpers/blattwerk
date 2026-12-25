"""Editor-Hervorhebung der Inline-Syntax, gemeinsam für alle Dokumenttypen.

Reihenfolge wie im Parser (`inline_markup/syntax.py`): Kommentare → Mathe →
Code → Marker. Was eine frühere Stufe erkannt hat, wird für die späteren
**ausgeblendet** (durch Leerzeichen ersetzt, Positionen bleiben gleich) -- so
färbt ein `*` in einer Formel oder ein `!!` in einem Kommentar nichts.

Muster kommen ausschließlich aus den Parser-Modulen (`COMMENT_PATTERN`,
`MATH_SPAN_PATTERN`, `FENCE_PATTERN`, `INLINE_CODE_PATTERN`,
`emphasis.pair_pattern`/`prefix_patterns`), welche Marker es gibt und wie sie
funktionieren, aus `MARKER_SPECS` (`mechanism`, `applies_to`).
"""

from __future__ import annotations

import re

from .highlight_model import HighlightSpan, LineOffsets
from .inline_markup.emphasis import pair_pattern, prefix_patterns
from .inline_markup.spans import COMMENT_PATTERN, FENCE_PATTERN, INLINE_CODE_PATTERN
from .inline_markup.syntax import (
    ALL_DOCUMENT_TYPES,
    MARKER_SPECS,
    MECHANISM_PAIR,
    MECHANISM_PREFIX,
    MECHANISM_STACK,
    MarkerSpec,
)
from .math_span_protection import MATH_SPAN_PATTERN

_OPERATOR_MARKER = "operator"
"""`MarkerSpec.name` des Aufgaben-Operators `!!…!!`; sein Inhalt bekommt eine eigene Farbe."""


def _applies(spec: MarkerSpec, pipeline: str) -> bool:
    """Ob `spec` in `pipeline` gerendert wird (`ALL_DOCUMENT_TYPES` gilt für jede Pipeline)."""
    return spec.applies_to == ALL_DOCUMENT_TYPES or pipeline in spec.applies_to


def _stack_pattern(delimiter: str) -> re.Pattern[str]:
    """Näherungsmuster für eine Stufe eines Stack-Markers (`*`, `**`, `_`, `__` …).

    Inhalt beginnt und endet nicht mit Leerraum; `_` zählt nicht innerhalb
    eines Wortes (`snake_case`), wie beim Parser. Siehe GRENZE in
    `inline_highlight_spans`.
    """
    escaped = re.escape(delimiter)
    word_bound = delimiter.startswith("_")
    before = r"(?<![\\\w])" if word_bound else r"(?<!\\)"
    after = r"(?!\w)" if word_bound else ""
    return re.compile(before + escaped + r"(?=\S)(.+?)(?<=\S)(?<!\\)" + escaped + after)


def _pair_markers(pipeline: str) -> list[tuple[re.Pattern[str], str, int]]:
    """`(Muster, Inhalts-Tag, Begrenzerlänge)` aller Paar- und Stack-Marker, längste zuerst.

    Stack-Marker (`*`, `_`) werden über ihre Eskalationsstufen (`***`, `**`,
    `*`) gefärbt; längere zuerst, damit `**x**` nicht als zwei `*` gelesen wird.
    """
    markers = []
    for spec in MARKER_SPECS:
        if spec.mechanism not in (MECHANISM_PAIR, MECHANISM_STACK) or not _applies(spec, pipeline):
            continue
        tag = "syn_operator" if spec.name == _OPERATOR_MARKER else "syn_markup_text"
        build = _stack_pattern if spec.mechanism == MECHANISM_STACK else pair_pattern
        markers.extend((build(level.delimiter), tag, len(level.delimiter)) for level in spec.levels)
    return sorted(markers, key=lambda marker: -marker[2])


def _prefix_chars(pipeline: str) -> list[str]:
    """Präfix-Zeichen (`~`, `^`) aller Präfix-Marker der Pipeline."""
    return [
        level.delimiter
        for spec in MARKER_SPECS
        if spec.mechanism == MECHANISM_PREFIX and _applies(spec, pipeline)
        for level in spec.levels
    ]


class _InlineScan:
    """Sammelt Spans und blendet erkannte Bereiche für spätere Stufen aus."""

    def __init__(self, text: str):
        """Startet mit dem unveränderten `text`."""
        self.offsets = LineOffsets(text)
        self.chars = list(text)
        self.spans: list[HighlightSpan] = []

    def text(self) -> str:
        """Aktueller Text mit allen bisher ausgeblendeten Bereichen."""
        return "".join(self.chars)

    def mark(self, tag: str, start: int, end: int, *, blank: bool = True) -> None:
        """Färbt `[start, end)` mit `tag`; blendet den Bereich aus, wenn `blank`."""
        self.spans.extend(self.offsets.spans(tag, start, end))
        if blank:
            for index in range(start, end):
                if self.chars[index] != "\n":
                    self.chars[index] = " "

    def protect(self, pattern: re.Pattern[str], tag: str) -> None:
        """Färbt jeden Treffer von `pattern` ganz und blendet ihn aus (Kommentar, Mathe, Code)."""
        for match in pattern.finditer(self.text()):
            self.mark(tag, match.start(), match.end())

    def delimited(self, pattern: re.Pattern[str], content_tag: str) -> None:
        """Färbt die Begrenzer gedimmt und Gruppe 1 mit `content_tag`; blendet nur die Begrenzer aus.

        Der Inhalt bleibt sichtbar, damit verschachtelte Marker (`**==x==**`)
        in späteren Durchläufen noch erkannt werden.
        """
        for match in pattern.finditer(self.text()):
            self.mark("syn_markup_delim", match.start(), match.start(1))
            self.mark(content_tag, match.start(1), match.end(1), blank=False)
            self.mark("syn_markup_delim", match.end(1), match.end())


def inline_highlight_spans(text: str, pipeline: str) -> list[HighlightSpan]:
    """Spans der Inline-Syntax (Kommentare, Mathe, Code, Betonungen, Operatoren).

    Args:
        text: Ganzer Dokumenttext (Zeilen durch ``\\n`` getrennt).
        pipeline: `DocumentTypeSpec.pipeline` des Dokuments; bestimmt, welche
            Marker gelten (`MarkerSpec.applies_to`).

    Returns:
        Spans in Erkennungsreihenfolge. Welche Zeilen davon ausgenommen sind
        (Frontmatter, Strukturzeilen), entscheidet `highlight_document.py`.

    GRENZE: `*`/`_` werden mit einem Näherungsmuster (`_stack_pattern`)
    gefärbt; den vollständigen Delimiter-Stack (`emphasis.py`, z. B.
    `**so*etwas***`) bildet der Editor nicht nach, weil der Parser keine
    Quellpositionen liefert. Die Bedeutung bleibt beim Parser.
    """
    scan = _InlineScan(text)
    scan.protect(COMMENT_PATTERN, "syn_comment")
    scan.protect(MATH_SPAN_PATTERN, "syn_math")
    scan.protect(FENCE_PATTERN, "syn_code")
    scan.protect(INLINE_CODE_PATTERN, "syn_code")
    for pattern, tag, _length in _pair_markers(pipeline):
        scan.delimited(pattern, tag)
    for char in _prefix_chars(pipeline):
        for pattern in prefix_patterns(char):
            scan.delimited(pattern, "syn_markup_text")
    return scan.spans

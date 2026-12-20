"""Editor-Hervorhebung für den `:::`-Blockdialekt (Arbeitsblatt, Präsentation, Klausur, Material).

Aus `blatt_ui_editor_highlight.py` herausgelöst, Regeln unverändert: Blockköpfe
(`:::name` + `key=value`), Schlusszeilen, Kontrollmarker, Zeilenmarker `§ % &`,
Inline-Stile `-<…>` und Listenzeichen. Die Bedeutung all dessen bleibt bei den
Parsern; hier entstehen nur Positionen (`HighlightSpan`).
"""

from __future__ import annotations

import re

from .answer_line_markers import MARKER_TOKEN_PATTERN
from .blatt_kern_shared_parsing import LIST_LINE_PATTERN
from .block_line_scan import BlockScan, LineKind
from .control_markers import control_marker_line_match
from .diagram_block_catalog import DIAGRAM_BLOCK_NAMES
from .diagram_text import INDENTED_LINE_MARKER_RE
from .highlight_model import HighlightSpan
from .inline_markup.style_spans import STYLE_MARKER_REGEX

_INLINE_STYLE_MARKER_PATTERN = re.compile(STYLE_MARKER_REGEX)
_LINE_MARKER_PATTERN = re.compile(rf"^([{re.escape(MARKER_TOKEN_PATTERN)}])(?=\s|$)")
# GRENZE: Färbt nur Zeichenpositionen. `parse_options` (shlex) liefert keine
# Positionen, daher ein eigenes Muster; die Bedeutung der Optionen bleibt beim Parser.
_OPTION_PATTERN = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)=(\"[^\"]*\"|'[^']*'|[^\s]+)")


def _diagram_content_lines(scan: BlockScan) -> set[int]:
    """Zeilennummern (1-basiert) im Inhalt geschlossener Diagrammblöcke.

    Dort stehen Zeilenmarker nach der Einrückung (`INDENTED_LINE_MARKER_RE`),
    überall sonst nur am absoluten Zeilenanfang.
    """
    lines: set[int] = set()
    for span in scan.spans:
        if span.close_line is not None and span.block_type in DIAGRAM_BLOCK_NAMES:
            lines.update(range(span.open_line + 1, span.close_line))
    return lines


def header_token_end(line_text: str, block_type: str) -> tuple[int, int]:
    """`(Anfang, Ende)` des Tokens `:::name` in einer Kopfzeile (Einrückung berücksichtigt)."""
    start = len(line_text) - len(line_text.lstrip())
    return start, start + 3 + len(block_type)


def _close_line_spans(line_no: int, line_text: str, malformed: bool) -> list[HighlightSpan]:
    """`:::` einer Schlusszeile; bei einer fehlerhaften Schlusszeile zusätzlich der Rest als Fehler."""
    marker_col = line_text.find(":::")
    spans = [HighlightSpan("syn_block_fence", line_no, marker_col, marker_col + 3)]
    if malformed:
        error_start = marker_col + 3
        while error_start < len(line_text) and line_text[error_start].isspace():
            error_start += 1
        if error_start < len(line_text):
            spans.append(HighlightSpan("syn_block_close_error", line_no, error_start, len(line_text)))
    return spans


def _header_spans(line_no: int, line_text: str, block_type: str) -> list[HighlightSpan]:
    """`:::`, Blockname und jede `key=value`-Option einer Kopfzeile."""
    token_start, token_end = header_token_end(line_text, block_type)
    fence_end = min(token_start + 3, token_end)
    spans = [
        HighlightSpan("syn_block_fence", line_no, token_start, fence_end),
        HighlightSpan("syn_block_type", line_no, fence_end, token_end),
    ]
    for match in _OPTION_PATTERN.finditer(line_text, token_end):
        spans.append(HighlightSpan("syn_option_key", line_no, match.start(1), match.end(1)))
        spans.append(HighlightSpan("syn_option_value", line_no, match.start(2), match.end(2)))
    return spans


def worksheet_highlight_spans(
    lines: list[str], scan: BlockScan, skip_lines: set[int]
) -> tuple[list[HighlightSpan], set[int]]:
    """Spans des Blockdialekts für alle Zeilen außer `skip_lines` (z. B. Frontmatter).

    Args:
        lines: Dokumentzeilen (`text.split("\\n")`).
        scan: Blockstruktur aus `scan_block_lines` desselben Textes.
        skip_lines: Zeilennummern, die ein anderer Highlighter verantwortet.

    Returns:
        ``(spans, structure_lines)``: die Spans und die Zeilen, die reine
        Struktur sind (Schluss-, Kontroll- und Kopfzeilen) und deshalb keine
        Inline-Hervorhebung bekommen.
    """
    spans: list[HighlightSpan] = []
    structure_lines: set[int] = set()
    diagram_lines = _diagram_content_lines(scan)
    for line_no, line_text in enumerate(lines, start=1):
        if line_no in skip_lines:
            continue
        scanned = scan.line(line_no)
        if scanned.kind in (LineKind.CLOSE, LineKind.MALFORMED):
            spans.extend(_close_line_spans(line_no, line_text, scanned.kind is LineKind.MALFORMED))
            structure_lines.add(line_no)
            continue
        # Kontrollmarker (`--hm`, `--!`, `--# …` …): abgeleitet aus `CONTROL_MARKERS`.
        control_match = control_marker_line_match(line_text)
        if control_match:
            spans.append(HighlightSpan("syn_control", line_no, control_match.start(2), control_match.end(2)))
            structure_lines.add(line_no)
            continue
        if scanned.is_header:
            spans.extend(_header_spans(line_no, line_text, scanned.header_type))
            structure_lines.add(line_no)
        marker_pattern = INDENTED_LINE_MARKER_RE if line_no in diagram_lines else _LINE_MARKER_PATTERN
        for match in marker_pattern.finditer(line_text):
            spans.append(HighlightSpan("syn_marker", line_no, match.start(1), match.end(1)))
        list_match = LIST_LINE_PATTERN.match(line_text)
        if list_match and line_no not in diagram_lines:
            spans.append(HighlightSpan("syn_list", line_no, list_match.start(2), list_match.end(2)))
        # Inline-Stile `-<SPEC>`/`-<>`: dieselbe Regex wie der Parser (`style_spans.py`).
        for match in _INLINE_STYLE_MARKER_PATTERN.finditer(line_text):
            spans.append(HighlightSpan("syn_inline_style", line_no, match.start(), match.end()))
    return spans, structure_lines

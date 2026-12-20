"""Editor-Hervorhebung eines ganzen Dokuments: Frontmatter + Dialekt + Inline-Ebene.

Einziger Einstieg für den Editor-Mixin (`blatt_ui_editor_highlight.py`). Die
Weiche zwischen den Dialekten läuft über die Pipeline aus der Registry
(`DocumentTypeSpec.pipeline`): der Kurzentwurf hat eine eigene DSL
(`kurzentwurf_runtime/highlight.py`), alle anderen Typen den `:::`-Blockdialekt
(`highlight_worksheet.py`). Die Inline-Ebene (`highlight_inline.py`) gilt für alle.
"""

from __future__ import annotations

import re

from .block_line_scan import BlockScan
from .document_type_registry import PIPELINE_KURZENTWURF
from .frontmatter import frontmatter_editing_lines
from .highlight_inline import inline_highlight_spans
from .highlight_model import HighlightSpan
from .highlight_worksheet import worksheet_highlight_spans
from .kurzentwurf_runtime.highlight import kurzentwurf_highlight_spans

# GRENZE: Nur die Position des Schlüssels zum Färben; YAML selbst liest `frontmatter.py`.
_FRONTMATTER_KEY_PATTERN = re.compile(r"^(\s*)([^:\s][^:]*)(\s*:)")

_COMMENT_TAG = "syn_comment"
"""Kommentare färben auch Strukturzeilen (z. B. `:::task %%Notiz%%`), alle anderen Inline-Tags nicht."""


def _frontmatter_spans(lines: list[str], frontmatter: range) -> tuple[list[HighlightSpan], set[int]]:
    """Trennlinien und Schlüssel des Frontmatters; dazu alle Frontmatter-Zeilen.

    Öffnungs- und (falls schon geschrieben) Schlusszeile werden ganz gefärbt,
    nie eine `---`-Trennlinie im Rumpf (`frontmatter_editing_lines`).
    """
    if not frontmatter:
        return [], set()
    spans = []
    for line_no in frontmatter:
        if line_no == frontmatter.start:
            spans.append(HighlightSpan("syn_frontmatter_delim", line_no, 0, None))
            continue
        key_match = _FRONTMATTER_KEY_PATTERN.match(lines[line_no - 1])
        if key_match:
            spans.append(HighlightSpan("syn_frontmatter_key", line_no, key_match.start(2), key_match.end(2)))
    if frontmatter.stop <= len(lines):
        spans.append(HighlightSpan("syn_frontmatter_delim", frontmatter.stop, 0, None))
    return spans, set(range(frontmatter.start, frontmatter.stop + 1))


def document_highlight_spans(text: str, scan: BlockScan, pipeline: str) -> list[HighlightSpan]:
    """Alle Spans für den Editor.

    Args:
        text: Ganzer Editortext (`widget.get("1.0", "end-1c")`).
        scan: Blockstruktur (`scan_block_lines`) desselben Textes; nur der
            Blockdialekt nutzt sie.
        pipeline: `DocumentTypeSpec.pipeline` des Dokuments.

    Returns:
        Spans für Frontmatter, Dialekt und Inline-Ebene. Frontmatter-Zeilen
        bekommen keine weitere Hervorhebung; Strukturzeilen des Dialekts nur
        Kommentare. Der Inline-Ebene wird das Frontmatter ausgeblendet
        übergeben, damit z. B. ein `$` im YAML nie mit dem Rumpf ein Paar bildet.
    """
    lines = text.split("\n")
    spans, frontmatter_lines = _frontmatter_spans(lines, frontmatter_editing_lines(text))
    if pipeline == PIPELINE_KURZENTWURF:
        dialect_spans, structure_lines = kurzentwurf_highlight_spans(text, frontmatter_lines)
    else:
        dialect_spans, structure_lines = worksheet_highlight_spans(lines, scan, frontmatter_lines)
    spans.extend(dialect_spans)
    inline_text = "\n".join(
        " " * len(line) if line_no in frontmatter_lines else line for line_no, line in enumerate(lines, start=1)
    )
    for span in inline_highlight_spans(inline_text, pipeline):
        if span.line in structure_lines and span.tag != _COMMENT_TAG:
            continue
        spans.append(span)
    return spans

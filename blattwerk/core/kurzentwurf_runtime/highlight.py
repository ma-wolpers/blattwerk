"""Editor-Hervorhebung der Kurzentwurf-DSL (`.ebw`).

Liest die Zeilenrollen des echten Parsers (`ParsedKurzentwurf.line_roles`) und
färbt danach: Phasenkopf (`#phase t= start=`, Band je Phase), Zeilenmarker je
Art, `---`/`|`, `@meta:`-Zeilen, Fehler (`ant>`, Text hinter `A>`, Inline-`|`),
den Inhalt jeder Zeile in der Farbe ihrer Spalte, Sozialformen in der
Lernumgebung, Anmerkungen am Ende einer Antizipation, Listenzeichen und den
harten Umbruch `\\`. Alle Muster und Kataloge kommen aus den Parser-Modulen.

GRENZE: Der Parser zerlegt mit `str.splitlines()`, der Editor mit ``\\n``.
Seltene Sonderumbrüche (Seitenvorschub, U+2028) im Text verschieben die
Zuordnung ab dieser Stelle; der Export ist davon nicht betroffen.
"""

from __future__ import annotations

from ..highlight_model import HighlightSpan
from ..text_block_html import bullet_marker_end, ends_with_hard_break
from .activity_cell import TRAILING_NOTE_RE
from .dsl import parse_kurzentwerfer_text
from .dsl_frontmatter import META_RE
from .dsl_line_roles import (
    ROLE_COLUMN_SWITCH,
    ROLE_CONTINUATION,
    ROLE_INLINE_PIPE,
    ROLE_MARKER,
    ROLE_META,
    ROLE_PHASE,
    ROLE_SEPARATOR,
    LineRole,
)
from .dsl_phases import PHASE_ATTR_RE
from .dsl_segments import LINE_MARKER_RE, SOCIAL_FORM_WORD_RE
from .model import (
    CONVERSATION_SOCIAL_FORM_TOKENS,
    LINE_MARKER_SPECS,
    PHASE_SPECS,
    WORK_SOCIAL_FORM_TOKENS,
)

_REJECTED_MARKERS = frozenset(spec.token for spec in LINE_MARKER_SPECS if spec.rejected)
_INLINE_VALUE_FORBIDDEN = frozenset(spec.token for spec in LINE_MARKER_SPECS if not spec.accepts_inline_value)
_PHASE_HASHTAGS = frozenset(spec.hashtag for spec in PHASE_SPECS)
_STRUCTURE_ROLES = frozenset({ROLE_PHASE, ROLE_META, ROLE_SEPARATOR, ROLE_COLUMN_SWITCH, ROLE_INLINE_PIPE})


def marker_tag(token: str) -> str:
    """Tag eines Zeilenmarkers (`LineMarkerSpec.token`), z. B. ``syn_ke_m_S>``."""
    return f"syn_ke_m_{token}"


def column_tag(column: str) -> str:
    """Tag für Inhalt einer Spalte (`LineMarkerSpec.target_field`), z. B. ``syn_ke_col_umgebung``."""
    return f"syn_ke_col_{column}"


def band_tag(hashtag: str) -> str:
    """Tag des ganzzeiligen Bands einer Phase (`PhaseSpec.hashtag`), z. B. ``syn_ke_band_einstieg``."""
    return f"syn_ke_band_{hashtag}"


def _phase_spans(line_no: int, text: str, indent: int) -> list[HighlightSpan]:
    """`#hashtag`, `t=`/`start=`-Attribute und (bei bekannter Phase) das Band."""
    hashtag_end = indent + len(text[indent:].split(maxsplit=1)[0])
    spans = [HighlightSpan("syn_ke_phase", line_no, indent, hashtag_end)]
    hashtag = text[indent + 1:hashtag_end].casefold()
    if hashtag in _PHASE_HASHTAGS:
        spans.insert(0, HighlightSpan(band_tag(hashtag), line_no, 0, None, through_newline=True))
    for match in PHASE_ATTR_RE.finditer(text, indent + 1):
        spans.append(HighlightSpan("syn_option_key", line_no, match.start("key"), match.end("key")))
        spans.append(HighlightSpan("syn_option_value", line_no, match.start("value"), match.end("value")))
    return spans


def _content_spans(line_no: int, text: str, start: int, column: str) -> list[HighlightSpan]:
    """Inhalt ab `start` in der Spaltenfarbe, dazu Listenzeichen, `\\`, Sozialformen und Anmerkung."""
    end = len(text.rstrip())
    while start < end and text[start].isspace():
        start += 1
    if start >= end:
        return []
    spans = [HighlightSpan(column_tag(column), line_no, start, end)]
    content = text[start:end]
    marker_end = bullet_marker_end(content)
    if marker_end is not None:
        spans.append(HighlightSpan("syn_list", line_no, start, start + marker_end))
    has_break = ends_with_hard_break(content)
    if has_break:
        spans.append(HighlightSpan("syn_hard_break", line_no, end - 1, end))
    if column == "umgebung":
        for match in SOCIAL_FORM_WORD_RE.finditer(text, start, end):
            word = match.group(0).casefold()
            if word in CONVERSATION_SOCIAL_FORM_TOKENS or word in WORK_SOCIAL_FORM_TOKENS:
                tag = "syn_ke_social_talk" if word in CONVERSATION_SOCIAL_FORM_TOKENS else "syn_ke_social_work"
                spans.append(HighlightSpan(tag, line_no, match.start(), match.end()))
    if column == "antizipiert" and not has_break:
        note = TRAILING_NOTE_RE.match(content)
        if note:
            spans.append(HighlightSpan("syn_ke_note", line_no, start + note.start("note"), start + note.end("note")))
    return spans


def _marker_spans(line_no: int, text: str, indent: int, role: LineRole) -> list[HighlightSpan]:
    """Marker-Token (abgelehnte Marker als Fehler) und der Inhalt dahinter."""
    # `^` im Muster verankert nicht an einer Startposition, daher auf dem getrimmten Text.
    match = LINE_MARKER_RE.match(text[indent:])
    marker_end = indent + match.end("marker")
    rejected = role.marker in _REJECTED_MARKERS
    spans = [HighlightSpan("syn_ke_error" if rejected else marker_tag(role.marker), line_no, indent, marker_end)]
    if role.marker in _INLINE_VALUE_FORBIDDEN:
        value_end = len(text.rstrip())
        value_start = indent + match.start("value")
        if value_start < value_end:
            spans.append(HighlightSpan("syn_ke_error", line_no, value_start, value_end))
        return spans
    return spans + _content_spans(line_no, text, marker_end, role.column)


def _role_spans(role: LineRole, text: str) -> list[HighlightSpan]:
    """Spans einer Zeile nach ihrer Rolle (Kommentar-, Leer- und Außenzeilen: keine)."""
    indent = len(text) - len(text.lstrip())
    line_no = role.line
    if role.kind == ROLE_PHASE:
        return _phase_spans(line_no, text, indent)
    if role.kind == ROLE_META:
        meta = META_RE.match(text.strip())
        return [
            HighlightSpan("syn_frontmatter_key", line_no, indent, indent + meta.end("key")),
            HighlightSpan("syn_option_value", line_no, indent + meta.start("value"), indent + meta.end("value")),
        ]
    if role.kind in (ROLE_SEPARATOR, ROLE_COLUMN_SWITCH):
        return [HighlightSpan("syn_ke_sep", line_no, indent, len(text.rstrip()))]
    if role.kind == ROLE_INLINE_PIPE:
        return [HighlightSpan("syn_ke_error", line_no, index, index + 1) for index, char in enumerate(text) if char == "|"]
    if role.kind == ROLE_MARKER:
        return _marker_spans(line_no, text, indent, role)
    if role.kind == ROLE_CONTINUATION:
        return _content_spans(line_no, text, 0, role.column)
    return []


def kurzentwurf_highlight_spans(text: str, skip_lines: set[int]) -> tuple[list[HighlightSpan], set[int]]:
    """Spans der Kurzentwurf-DSL für alle Zeilen außer `skip_lines` (Frontmatter).

    Args:
        text: Ganzer Editortext.
        skip_lines: Zeilen, die ein anderer Highlighter verantwortet.

    Returns:
        ``(spans, structure_lines)``: die Spans und die reinen Strukturzeilen
        (Phasenkopf, Meta, `---`, `|`, Inline-`|`), die keine
        Inline-Hervorhebung bekommen.
    """
    lines = text.split("\n")
    spans: list[HighlightSpan] = []
    structure_lines: set[int] = set()
    for role in parse_kurzentwerfer_text(text).line_roles:
        if role.line in skip_lines or role.line > len(lines):
            continue
        if role.kind in _STRUCTURE_ROLES:
            structure_lines.add(role.line)
        spans.extend(_role_spans(role, lines[role.line - 1]))
    return spans, structure_lines

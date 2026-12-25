"""Kurzentwurf-Hervorhebung (`kurzentwurf_runtime/highlight.py`) und Zeilenrollen des Parsers."""

from __future__ import annotations

from blattwerk.core.kurzentwurf_runtime.dsl import parse_kurzentwerfer_text
from blattwerk.core.kurzentwurf_runtime.dsl_line_roles import (
    ROLE_BLANK,
    ROLE_COLUMN_SWITCH,
    ROLE_COMMENT,
    ROLE_CONTINUATION,
    ROLE_FRONTMATTER,
    ROLE_MARKER,
    ROLE_PHASE,
    ROLE_SEPARATOR,
)
from blattwerk.core.kurzentwurf_runtime.highlight import kurzentwurf_highlight_spans

_SOURCE = "\n".join(
    [
        "---",  # 1
        "document_type: kurzentwurf",  # 2
        "---",  # 3
        "#einstieg t=10 start=08:00",  # 4
        "S> Leitfrage",  # 5
        "A>",  # 6
        "s< vermuten \\",  # 7
        "und begründen",  # 8
        "ant< - Ich glaube ... (Fehlvorstellung)",  # 9
        "U> LSG, dann EA",  # 10
        "%% S> auskommentiert %%",  # 11
        "",  # 12
        "#erarbeitung t=20",  # 13
        "A> Text",  # 14
        "ant> falsch",  # 15
        "---",  # 16
        "S> Neu",  # 17
        "|",  # 18
        "Folgezeile",  # 19
        "Text | Pipe",  # 20
    ]
)


def _tagged(text: str) -> list[tuple[int, str, str]]:
    """`(Zeile, Tag, gefärbter Text)` je Span (Frontmatter Zeilen 1-3 ausgenommen)."""
    lines = text.split("\n")
    spans, _structure = kurzentwurf_highlight_spans(text, {1, 2, 3})
    return [
        (span.line, span.tag, lines[span.line - 1][span.start:len(lines[span.line - 1]) if span.end is None else span.end])
        for span in spans
    ]


def test_parser_records_one_role_per_line():
    roles = parse_kurzentwerfer_text(_SOURCE).line_roles
    assert [role.line for role in roles] == list(range(1, 21))
    kinds = {role.line: role.kind for role in roles}
    assert kinds[1] == kinds[3] == ROLE_FRONTMATTER
    assert kinds[4] == ROLE_PHASE
    assert kinds[11] == ROLE_COMMENT
    assert kinds[12] == ROLE_BLANK
    assert kinds[16] == ROLE_SEPARATOR
    assert kinds[18] == ROLE_COLUMN_SWITCH
    assert (roles[4].kind, roles[4].marker, roles[4].column) == (ROLE_MARKER, "S>", "schritte")


def test_continuation_follows_the_parsers_column():
    roles = {role.line: role for role in parse_kurzentwerfer_text(_SOURCE).line_roles}
    assert (roles[8].kind, roles[8].column) == (ROLE_CONTINUATION, "aktivitaeten")
    # `|` nach `S>` springt in die Spalte Lernaktivitäten, die Folgezeile landet dort.
    assert roles[18].column == "aktivitaeten"
    assert roles[19].column == "aktivitaeten"


def test_phase_header_band_hashtag_and_attributes():
    tagged = _tagged(_SOURCE)
    assert (4, "syn_ke_band_einstieg", "#einstieg t=10 start=08:00") in tagged
    assert (4, "syn_ke_phase", "#einstieg") in tagged
    assert (4, "syn_option_key", "start") in tagged
    assert (4, "syn_option_value", "08:00") in tagged


def test_each_marker_and_its_column_content():
    tagged = _tagged(_SOURCE)
    assert (5, "syn_ke_m_S>", "S>") in tagged
    assert (5, "syn_ke_col_schritte", "Leitfrage") in tagged
    assert (6, "syn_ke_m_A>", "A>") in tagged
    assert (8, "syn_ke_col_aktivitaeten", "und begründen") in tagged
    assert (9, "syn_ke_m_ant<", "ant<") in tagged


def test_social_forms_notes_lists_and_hard_break():
    tagged = _tagged(_SOURCE)
    assert (10, "syn_ke_social_talk", "LSG") in tagged
    assert (10, "syn_ke_social_work", "EA") in tagged
    assert (9, "syn_ke_note", "(Fehlvorstellung)") in tagged
    assert (9, "syn_list", "- ") in tagged
    assert (7, "syn_hard_break", "\\") in tagged


def test_errors_are_marked():
    tagged = _tagged(_SOURCE)
    assert (14, "syn_ke_error", "Text") in tagged
    assert (15, "syn_ke_error", "ant>") in tagged
    assert (20, "syn_ke_error", "|") in tagged


def test_commented_marker_line_is_no_structure():
    assert [entry for entry in _tagged(_SOURCE) if entry[0] == 11] == []


def test_structure_lines_exclude_inline_highlighting():
    _spans, structure = kurzentwurf_highlight_spans(_SOURCE, {1, 2, 3})
    assert {4, 13, 16, 18, 20} <= structure
    assert 5 not in structure

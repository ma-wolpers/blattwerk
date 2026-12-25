"""Mehrzeilige `%%…%%`-Kommentare sind für die Blockstruktur unsichtbar (nur synthetische Texte).

Zeilen eines reinen Kommentarbereichs (`comment_only_line_indices`) sind in
`parse_blocks`, `build_block_index_line_map`, `scan_block_lines` und im
Markersyntax-Validator nie Blockkopf, `:::`-Schluss oder Kontrollmarker. So
lässt sich ein ganzer Block samt `:::`-Zeilen auskommentieren.
"""

from __future__ import annotations

import pytest

from blattwerk.core.blatt_kern_shared import parse_blocks
from blattwerk.core.blatt_kern_shared_parsing import build_block_index_line_map
from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.block_line_scan import LineKind, scan_block_lines
from blattwerk.core.inline_markup.spans import comment_only_line_indices, strip_comments
from blattwerk.core.kurzentwurf_runtime.build import render_html_from_source
from blattwerk.core.kurzentwurf_runtime.validator import inspect_kurzentwerfer_text
from validator_doc_support import build_document

_COMMENTED_BLOCK = ":::task\nA\n:::\n\n%%Notiz\n:::info\nalt\n:::%%\n\n-+\n\n:::task\nB\n:::"
"""Ein auskommentierter `:::info`-Block zwischen zwei Aufgaben, danach ein echter Marker `-+`."""

_STRUCTURAL_CODES = {"BL002", "BL003", "BL004", "BL005", "BL006", "BL017"}


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("a\n%%x\n:::\ny%%\nb", {1, 2, 3}),
        ("a\n%%x%%\nb", {1}),
        ("%%a%%\n%%b%%", {0, 1}),
        ("a\r\n%%x\r\n:::%%\r\nb", {1, 2}),
        ("a\n%%a%% Text %%b%%\nb", set()),
        ("a\n%%nicht geschlossen\n:::\nb", set()),
        ("ohne Kommentar", set()),
    ],
)
def test_comment_only_line_indices(source, expected):
    assert comment_only_line_indices(source) == frozenset(expected)


def test_parse_blocks_ignores_a_commented_out_block():
    blocks = parse_blocks(_COMMENTED_BLOCK)

    types = [block_type for block_type, _options, _content in blocks]
    assert types.count("task") == 2
    assert "info" not in types
    assert len([block_type for block_type in types if block_type != "raw"]) == 3  # zwei Aufgaben + der echte `-+`
    raw_text = "".join(content for block_type, _o, content in blocks if block_type == "raw")
    assert ":::info" in raw_text  # Kommentar bleibt Rohtext, die Inline-Ebene entfernt ihn
    assert strip_comments(raw_text)[0].strip() == ""


def test_commented_close_marker_does_not_close_the_open_block():
    blocks = parse_blocks(":::info\nA\n%%\n:::\n%%\nB\n:::")

    assert [block_type for block_type, _o, _c in blocks] == ["info"]
    assert strip_comments(blocks[0][2])[0] == "A\nB"


@pytest.mark.parametrize("marker", ["-+", "--!", "--", "--# Titel"])
def test_commented_control_markers_create_no_marker(marker):
    plain = parse_blocks("Text\nmehr")
    commented = parse_blocks(f"Text\n%%\n{marker}\n%%\nmehr")

    assert [b[0] for b in commented] == [b[0] for b in plain] == ["raw"]


def test_block_index_line_map_matches_parse_blocks_with_comments():
    index_map = build_block_index_line_map(_COMMENTED_BLOCK)

    assert len(index_map) == len(parse_blocks(_COMMENTED_BLOCK))
    assert index_map[0] == 1  # erste Aufgabe
    assert index_map[max(index_map)] == 12  # zweite Aufgabe, Zeilennummer unverändert


def test_scan_marks_commented_lines_as_content_or_outside():
    scan = scan_block_lines(":::info\nA\n%%\n:::\n%%\n:::\n%%:::x\n:::%%")

    kinds = [(line.kind, line.commented) for line in scan.lines]
    assert kinds == [
        (LineKind.OPEN, False),
        (LineKind.CONTENT, False),
        (LineKind.CONTENT, True),
        (LineKind.CONTENT, True),
        (LineKind.CONTENT, True),
        (LineKind.CLOSE, False),
        (LineKind.OUTSIDE, True),
        (LineKind.OUTSIDE, True),
    ]
    (span,) = scan.spans
    assert (span.open_line, span.close_line) == (1, 6)


def test_validator_reports_no_structure_errors_for_a_commented_out_block():
    inspected = inspect_markdown_text(build_document(_COMMENTED_BLOCK))

    assert not _STRUCTURAL_CODES & {d.code for d in inspected.diagnostics}


_KURZENTWURF_HEAD = "---\nStundenthema: T\nLerngruppe: X\nstart: 08:00\n---\n"


def test_kurzentwurf_commented_phase_and_segment_are_no_structure():
    body = (
        "#einstieg t=10\nS> eins\nA>\ns< a\nant< b\nU> u\n"
        "%%\n---\nS> Verworfen\n\n#erarbeitung t=5\n%%\n"
        "#sicherung t=80\nS> x\nA>\ns< y\nant< z\nU> u\n"
    )
    result = inspect_kurzentwerfer_text(_KURZENTWURF_HEAD + body)

    assert [phase.phase for phase in result.document.phases] == ["Einstieg", "Ergebnissicherung"]
    assert len(result.document.phases[0].segments) == 1
    assert not [d for d in result.diagnostics if d.severity == "error"]
    html, _ = render_html_from_source(_KURZENTWURF_HEAD + body)
    assert "Verworfen" not in html and "Erarbeitung" not in html


def test_kurzentwurf_commented_blattwerk_and_legacy_markers_are_no_errors():
    body = "#einstieg t=10\nS> eins\n%%\n:::info\nS: alt\n:::\n%%\nA>\ns< a\nant< b\nU> u\n"
    codes = {d.code for d in inspect_kurzentwerfer_text(_KURZENTWURF_HEAD + body).diagnostics}

    assert not {"KZF010", "KZF100", "KZF101"} & codes


def test_real_structure_errors_after_a_comment_keep_their_line_numbers():
    body = "%%a\nb\nc%%\n::: kaputt"
    plain_line = next(
        d.line_number for d in inspect_markdown_text(build_document("x\nx\nx\n::: kaputt")).diagnostics if d.code == "BL002"
    )
    commented_line = next(
        d.line_number for d in inspect_markdown_text(build_document(body)).diagnostics if d.code == "BL002"
    )

    assert commented_line == plain_line

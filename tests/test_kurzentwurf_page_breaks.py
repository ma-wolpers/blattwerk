"""Tests für die Seitenumbruch-Sperren gespannter Kurzentwurf-Zellen.

Chromium bricht Zellen mit `rowspan` nicht verlässlich um (Rest läuft unter
die Tabelle). `render_html._page_break_guards` markiert darum die Zeilen
gespannter Gruppen; geprüft wird hier das erzeugte HTML, nicht Chromium
selbst.
"""

import re

from blattwerk.core.kurzentwurf_runtime.build import render_html_from_source
from blattwerk.core.kurzentwurf_runtime.render_html import KEEP_TOGETHER_ROW_CLASS, KEEP_WITH_NEXT_ROW_CLASS


def _row_classes(body: str) -> list[set[str]]:
    """Rendert einen Kurzentwurf mit einer Phase und liefert die Klassen jeder Segmentzeile."""
    source = "---\nStundenthema: T\nLerngruppe: X\nstart: 08:00\n---\n#erarbeitung t=10\n" + body + "\n"
    html, inspection = render_html_from_source(source)
    assert html is not None, inspection.diagnostics
    return [set(match.split()) for match in re.findall(r'<tr class="(phase-segment-row[^"]*)"', html)]


def test_single_segment_phase_has_no_page_break_guards():
    rows = _row_classes("S> eins\nA>\ns< a\nU> EA")
    assert len(rows) == 1
    assert KEEP_WITH_NEXT_ROW_CLASS not in rows[0]
    assert KEEP_TOGETHER_ROW_CLASS not in rows[0]


def test_inherited_schritte_keep_whole_group_on_one_page():
    rows = _row_classes("S> Ablauf:\n1. eins\n2. zwei\nA>\ns< a\nU> EA\n---\nS>\nA>\ns< b\nU> PA")
    assert len(rows) == 2
    assert {KEEP_WITH_NEXT_ROW_CLASS, KEEP_TOGETHER_ROW_CLASS} <= rows[0]
    assert KEEP_TOGETHER_ROW_CLASS in rows[1]
    assert KEEP_WITH_NEXT_ROW_CLASS not in rows[1]


def test_segments_with_own_content_only_bind_first_row_for_phase_cell():
    rows = _row_classes(
        "S> eins\nA>\ns< a\nU> EA\n---\nS> zwei\nA>\ns< b\nU> PA\n---\nS> drei\nA>\ns< c\nU> GA"
    )
    assert len(rows) == 3
    assert KEEP_WITH_NEXT_ROW_CLASS in rows[0]
    assert all(KEEP_WITH_NEXT_ROW_CLASS not in row for row in rows[1:])
    assert all(KEEP_TOGETHER_ROW_CLASS not in row for row in rows)


def test_page_break_guard_css_is_emitted():
    html, _ = render_html_from_source("---\nStundenthema: T\nstart: 08:00\n---\n#einstieg t=5\nS> x\nA>\ns< a\nU> EA\n")
    assert f"tr.{KEEP_WITH_NEXT_ROW_CLASS} {{" in html
    assert f"tr.{KEEP_TOGETHER_ROW_CLASS} td {{" in html
    assert "break-after: avoid;" in html

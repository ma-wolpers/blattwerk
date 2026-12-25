"""Material-Unterart Domino: Paar-Parser, Kette, Druckmischung, Diagnosen, Übersicht, PDF.

Dazu die Regression der Fit-Rundung (gerundete Breite gegen gebrochene
Inhaltsbox), die bei Domino-Hälften auffiel, aber alle Unterarten betraf.
"""

import fitz
import pytest

from blattwerk.core.blatt_kern_io_pdf import find_chromium_executable
from blattwerk.core.material.kind_domino import MIN_PAIRS, chain_cards, chain_order, print_order
from blattwerk.core.material.kinds import DOMINO, SCHILDER, frontmatter_fields
from blattwerk.core.material.model import Section
from blattwerk.core.material.options import resolve_options
from blattwerk.core.material.pairs import parse_pairs
from blattwerk.core.material.render import build_material, render_material_html
from blattwerk.core.material.validator import inspect_material_text

needs_chromium = pytest.mark.skipif(find_chromium_executable() is None, reason="kein Chromium-Browser installiert")
MM = 72 / 25.4
PAIRS = "".join(f"{n} + {n} | {2 * n}\n" for n in range(1, 9))


def _doc(body: str, extra: str = "", kind: str = "domino") -> str:
    """Baut ein `.mbw`-Dokument der Unterart `kind` mit optionalen Frontmatter-Zeilen."""
    return f"---\ndocument_type: material\nart: {kind}\n{extra}---\n{body}"


def _codes(text: str) -> list[str]:
    return [diagnostic.code for diagnostic in inspect_material_text(text)]


# -- Paar-Parser ------------------------------------------------------------------


def test_line_and_block_pairs_mix_with_line_numbers():
    sections = (Section("a | 1\n\nb | 2", 5), Section("**c**\nweiter\n--\n3\n- x", 9))
    parsed = parse_pairs(sections)
    assert not parsed.problems
    assert [(p.task, p.answer, p.line_number) for p in parsed.pairs] == [
        ("a", "1", 5),
        ("b", "2", 7),
        ("**c**\nweiter", "3\n- x", 9),
    ]


def test_bar_inside_formula_and_escaped_bar_do_not_split():
    parsed = parse_pairs((Section("$|{-3}|$ \\| x | 3 \\| $a \\| b$", 1),))
    assert not parsed.problems
    pair = parsed.pairs[0]
    assert pair.task == "$|{-3}|$ | x"
    assert pair.answer == "3 | $a \\| b$"  # in der Formel bleibt \| LaTeX


@pytest.mark.parametrize(
    ("text", "line", "needle"),
    [
        ("ohne Trenner", 4, "keinen Trenner"),
        ("a | b | c", 4, "2 Trenner"),
        (" | b", 4, "links (Aufgabe)"),
        ("a\n--\nb\n--\nc", 7, "genau eine"),
        ("--\nb", 4, "die Aufgabe"),
    ],
)
def test_broken_lines_and_blocks_are_reported_and_skipped(text, line, needle):
    parsed = parse_pairs((Section(text, 4),))
    assert not parsed.pairs
    (problem,) = parsed.problems
    assert problem.line_number == line and needle in problem.message


# -- Kette und Druckreihenfolge ---------------------------------------------------------


def test_chain_is_closed_and_uses_each_task_and_answer_once():
    pairs = parse_pairs((Section(PAIRS, 1),)).pairs
    chain = chain_order(pairs, 7)
    halves = chain_cards(chain)
    assert sorted(right for _left, right in halves) == sorted(p.task for p in pairs)
    assert sorted(left for left, _right in halves) == sorted(p.answer for p in pairs)
    for index, (left, _right) in enumerate(halves):
        assert left == chain[index - 1].answer  # Karte 1 trägt die Antwort der letzten Aufgabe


def test_same_seed_same_cards_other_seed_other_chain():
    first = render_material_html(_doc(PAIRS, "mischen: 3\n"))
    assert render_material_html(_doc(PAIRS, "mischen: 3\n")) == first
    assert render_material_html(_doc(PAIRS, "mischen: 4\n")) != first


@pytest.mark.parametrize("seed", range(1, 30))
def test_print_order_never_mirrors_the_chain(seed):
    order = print_order(8, seed)
    assert sorted(order) == list(range(8))
    steps = {(b - a) % 8 for a, b in zip(order, order[1:])}
    assert steps not in ({1}, {7})


def test_cards_have_two_faces_with_divider_css():
    html = render_material_html(_doc(PAIRS))
    assert html.count('<div class="karte">') == 8
    assert html.count('<div class="karte-feld">') == 16
    assert ".karte-feld + .karte-feld { border-left: 0.4mm solid #000; }" in html


# -- Optionen und Diagnosen ----------------------------------------------------------


def test_domino_defaults_and_grid():
    options = resolve_options({}, DOMINO.layout, DOMINO.options)
    assert (options.pro_seite, options.fett, options.mischen, options.kopien) == (12, False, 1, 1)
    assert dict(DOMINO.layout.portrait_grid) == {8: (2, 4), 10: (2, 5), 12: (2, 6), 14: (2, 7), 16: (2, 8)}


def test_valid_domino_has_no_diagnostics():
    assert _codes(_doc(PAIRS)) == []


def test_domino_diagnostics():
    assert _codes(_doc("a | 1\nb | 2\n")) == ["MBW008"]
    assert _codes(_doc(PAIRS + "kaputt\n")) == ["MBW007"]
    assert _codes(_doc(PAIRS + "1 + 1 | 99\n")) == ["MBW009"]  # Aufgabe doppelt
    assert _codes(_doc(PAIRS + "neu | 2\n")) == ["MBW009"]  # Antwort doppelt
    assert _codes(_doc(PAIRS, "kopien: 2\nausrichtung: quer\n")) == ["MBW005", "MBW005"]
    assert _codes(_doc(PAIRS, "mischen: 0\n")) == ["MBW004"]
    assert _codes(_doc("A\n", "mischen: 2\n", kind="schilder")) == ["MBW005"]
    assert MIN_PAIRS == 3


def test_completion_offers_shuffle_for_domino_only():
    domino = {spec.name for spec in frontmatter_fields(DOMINO)}
    schilder = {spec.name for spec in frontmatter_fields(SCHILDER)}
    assert "mischen" in domino and "kopien" not in domino and "ausrichtung" not in domino
    assert "mischen" not in schilder


def test_overview_lists_the_chain_with_next_card():
    html = render_material_html(_doc("a | 1\nb | 2\nc | 3\n", "mischen: 5\n"), "overview")
    assert html.count("<tr><td class=\"nr\">") == 3
    assert "Lösungskette (mischen: 5)" in html
    assert "<b>→ 1</b>" in html  # die letzte Karte führt zurück zur ersten


# -- PDF ---------------------------------------------------------------------------


def _spans(page):
    return [
        (span["text"].strip(), span["size"], fitz.Rect(span["bbox"]))
        for block in page.get_text("dict")["blocks"]
        for line in block.get("lines", [])
        for span in line["spans"]
        if span["text"].strip()
    ]


@needs_chromium
def test_each_half_is_fitted_inside_its_own_half(tmp_path):
    source = tmp_path / "d.mbw"
    source.write_text(_doc(PAIRS, "pro_seite: 8\n"), encoding="utf-8")
    page = fitz.open(build_material(source, tmp_path / "d.pdf"))[0]
    halves = [fitz.Rect(col * 52.5 * MM, row * 74.25 * MM, (col + 1) * 52.5 * MM, (row + 1) * 74.25 * MM)
              for row in range(4) for col in range(4)]
    spans = _spans(page)
    assert len(spans) >= 16
    for text, size, rect in spans:
        assert size > 12, (text, size)  # Rundungs-Regression: sonst 4 px
        assert any(half.contains(rect) for half in halves), (text, rect)


@needs_chromium
def test_plain_cards_in_a_four_column_grid_are_not_shrunk_to_minimum(tmp_path):
    # Karten 16 pro Seite hochkant: gerundete Breite > gebrochene Inhaltsbox, früher 3 pt (per Scan belegt).
    source = tmp_path / "k.mbw"
    source.write_text(_doc("Eins\n---\nZwei\n", "pro_seite: 16\n", kind="karten"), encoding="utf-8")
    page = fitz.open(build_material(source, tmp_path / "k.pdf"))[0]
    assert all(size > 20 for _text, size, _rect in _spans(page)), _spans(page)

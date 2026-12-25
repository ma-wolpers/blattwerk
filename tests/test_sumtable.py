"""`:::sumtable` (erbt von `table`) und die gemeinsamen Rechenzellen (`computed_cells`)."""

from __future__ import annotations

from fractions import Fraction

import pytest

from blattwerk.core.blatt_validator_constants import BLOCK_ALLOWED_OPTIONS, BLOCK_OPTION_SPECS
from blattwerk.core.block_insert_menu_families import BLOCK_INSERT_FAMILIES
from blattwerk.core.block_mode_policy import SOLUTION_VARIANT_BLOCK_TYPES
from blattwerk.core.computed_cells import Constraint, parse_cell_token, solve
from blattwerk.core.derived_block_dispatch import render_derived_block, validate_derived_blocks
from blattwerk.core.derived_sumtable import parse

FOUR_FIELD = "12|%{8}|20\n?|15|=\n=|?|50\n"


def _codes(content, **options):
    """Diagnosecodes eines einzelnen `sumtable`-Blocks."""
    return [d.code for d in validate_derived_blocks([("sumtable", options, content)])]


@pytest.mark.parametrize(
    ("raw", "kind", "value"),
    [
        ("12", "given", Fraction(12)),
        ("0,25", "given", Fraction(1, 4)),
        ("50%", "given", Fraction(1, 2)),
        ("%{3/4}", "gap", Fraction(3, 4)),
        ("?", "solve", None),
        ("=", "show", None),
    ],
)
def test_cell_tokens(raw, kind, value):
    """Zahlen wie überall in Blattwerk; Lücken über die gemeinsame Sichtbarkeitsregel."""
    token = parse_cell_token(raw)
    assert (token.kind, token.value) == (kind, value)


@pytest.mark.parametrize("raw", ["drei", "3 %{4}", "%{x}", "§{3}"])
def test_unreadable_cell_tokens(raw):
    """Text, gemischte Sichtbarkeit und Arbeitsblatt-Marker sind keine Rechenzellen."""
    assert parse_cell_token(raw) is None


def test_solve_propagates_and_reports_contradiction_and_open_cells():
    """Weitergeben über mehrere Bedingungen; Widerspruch und Unbestimmtes getrennt."""
    chain = [Constraint("s", ("a", "b")), Constraint("t", ("s", "c"))]
    result = solve({"a": Fraction(1), "t": Fraction(10), "c": Fraction(4)}, {"b", "s"}, chain)
    assert (result.values["s"], result.values["b"]) == (6, 5)
    bad = solve({"a": Fraction(1), "b": Fraction(1), "s": Fraction(3)}, set(), chain[:1])
    assert bad.contradictions == chain[:1]
    open_ = solve({"s": Fraction(3)}, {"a", "b"}, chain[:1])
    assert open_.unresolved == {"a", "b"}


def test_solve_product_with_zero_factor_stays_open():
    """Beim Produkt ist eine Zelle neben dem Faktor 0 unbestimmt, statt durch 0 zu teilen."""
    result = solve({"p": Fraction(0), "a": Fraction(0)}, {"b"}, [Constraint("p", ("a", "b"), "product")])
    assert result.unresolved == {"b"}


def test_catalog_inherits_table_look_and_locks_size():
    """Geerbt: Aussehen und Sichtbarkeit; gesperrt: `rows`/`cols`; eigene Standards."""
    allowed = BLOCK_ALLOWED_OPTIONS["sumtable"]
    assert {"widths", "column_headers", "row_headers", "totals", "mode"} <= allowed
    assert not {"rows", "cols"} & allowed
    defaults = {spec.name: spec.default for spec in BLOCK_OPTION_SPECS["sumtable"]}
    assert defaults["alignment"] == "center" and defaults["totals"] == "both"
    assert "sumtable" in SOLUTION_VARIANT_BLOCK_TYPES
    entries = dict(BLOCK_INSERT_FAMILIES)["Grafische/räumliche Übungen"]
    keys = [key for _title, key, _letter in entries]
    assert keys[keys.index("table") + 1] == "sumtable"


def test_four_field_table_renders_worksheet_and_solution():
    """Lücken bleiben im Arbeitsblatt leer, `=` steht auf beiden Fassungen, Lösung vollständig."""
    options = {"column_headers": "B|nicht B|Summe", "row_headers": "A|nicht A|Summe"}
    sheet = render_derived_block("sumtable", options, FOUR_FIELD, False)
    solution = render_derived_block("sumtable", options, FOUR_FIELD, True)
    assert "answer-table" in sheet and "<th scope='row' class='table-row-header'>nicht A</th>" in sheet
    for shown in ("27", "30"):  # `=`: Blattwerk rechnet, sichtbar
        assert f">{shown}<" in sheet
    for value in ("8", "15", "23"):  # Lücken: nur in der Lösung lesbar
        assert f">{value}<" not in sheet.replace(">15</td>", "")  # gegebene 15 in Zeile 2 ausgenommen
        assert value in solution
    assert "--table-text-align:center" in sheet


def test_valid_table_has_no_diagnostics():
    """Die Vierfeldertafel geht auf: keine Meldung."""
    assert _codes(FOUR_FIELD) == []


@pytest.mark.parametrize(
    ("content", "options", "expected"),
    [
        ("", {}, ["SU001"]),
        ("1|zwei|3\n", {}, ["SU002"]),
        ("1|2|3\n4|5\n", {}, ["SU003"]),
        ("1|2|3\n", {}, ["SU004"]),
        ("1|2|4\n", {"totals": "rows"}, ["SU005"]),
        ("?|?|5\n", {"totals": "rows"}, ["SU006", "SU006"]),
        ("% 1|2|3\n", {"totals": "rows"}, ["SU007"]),
        ("1|2|3\n", {"totals": "rows", "widths": "1 2"}, ["AN020"]),
    ],
)
def test_diagnostics(content, options, expected):
    """Jeder Fehlerfall ergibt genau seinen Code; Elternprüfung `AN020` nur ohne eigenen Fehler."""
    assert _codes(content, **options) == expected


def test_parse_keeps_going_after_unreadable_cell():
    """Eine unlesbare Zelle wird als `?` weitergeführt, das Raster bleibt vollständig."""
    grid, issues = parse("1|x|3\n")
    assert [token.kind for token in grid[0]] == ["given", "solve", "given"]
    assert [issue.code for issue in issues] == ["SU002"]

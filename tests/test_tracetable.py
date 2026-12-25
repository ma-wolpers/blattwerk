"""Tests für `:::tracetable` (Belegungstabelle) und den Struktogramm-Interpreter."""

from __future__ import annotations

import pytest

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.derived_block_dispatch import render_derived_block
from blattwerk.core.derived_tracetable import annotate_trace_sources, expand
from blattwerk.core.struktogramm_interpreter import Interpreter, TraceError, parse_start, show_value, signature_parameters
from blattwerk.core.struktogramm_parse import parse_struktogramm

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"
SUM = "summe <- 0\nfür i von 1 bis n\n    summe <- summe + i\nrückgabe summe"


def _run(code: str, start: str) -> list[tuple[str, str]]:
    """Protokoll eines Ablaufs als `(spalte, anzeige)`."""
    elements, issues = parse_struktogramm(code)
    assert not issues
    return [(name, show_value(value)) for name, value in Interpreter(parse_start(start)).run(elements).steps]


def _codes(body: str) -> list[str]:
    """Validator-Codes eines Arbeitsblatts."""
    return [d.code for d in inspect_markdown_text(HEAD + body, document_type="worksheet").diagnostics]


def test_for_loop_and_return():
    """Zählschleife, Summe und Rückgabe."""
    assert _run(SUM, "n=3") == [("n", "3"), ("summe", "0"), ("i", "1"), ("summe", "1"), ("i", "2"), ("summe", "3"), ("i", "3"), ("summe", "6"), ("Rückgabe", "6")]


@pytest.mark.parametrize(("code", "start", "last"), [
    ("wiederhole\n    a <- a div 2\nbis a = 0", "a=5", ("a", "0")),
    ("solange a mod 2 = 0\n    a <- a / 2", "a=12", ("a", "3")),
    ("d[1] <- 9", "d=[1, 2, 3]", ("d", "[1, 9, 3]")),
    ("auswahl x\n    fall 1\n        y <- \"eins\"\n    sonst\n        y <- \"viele\"", "x=4", ("y", "viele")),
    ("wiederhole 3-mal\n    a <- a * 2", "a=1", ("a", "8")),
    ("für i von 10 bis 1 mit Schrittweite -4\n    a <- a + i", "a=0", ("a", "18")),
    ("r <- länge(d) > 2 und nicht falsch", "d=[1, 2, 3]", ("r", "wahr")),
    ("n <- länge(\"Haus\") + länge([länge(d), 2])", "d=[1, 2, 3]", ("n", "6")),
    ("x <- 1 / 4", "", ("x", "0,25")),
])
def test_language(code, start, last):
    """Alle Schleifenformen, Auswahl, Reihungen, Ausdrücke."""
    assert _run(code, start)[-1] == last


def test_errors_and_limits():
    """Keine Zuweisung, unbekannter Name, Endlosschleife ergeben `TraceError`."""
    for code in ("gib x aus", "a <- b + 1", "solange wahr\n    a <- 1", "a <- summe(1)", "a <- länge(3)", "a <- länge(1, 2)", "a <- (1, 2)"):
        elements, _issues = parse_struktogramm(code)
        with pytest.raises(TraceError):
            Interpreter({}).run(elements)


def test_signature_parameters():
    """Parameternamen aus der Signatur."""
    assert signature_parameters("f(d: dyn. Reihung vom Inhaltstyp Ganzzahl, v: Ganzzahl): Wahrheitswert") == ["d", "v"]


def test_messages():
    """Quellen und Ablauf werden geprüft."""
    structogram = ':::structogram id=s signature="f(a: Ganzzahl)"\nb <- a\n:::\n'
    assert not [c for c in _codes(structogram + ':::tracetable of=s start="a=1"\n:::\n') if c.startswith("BT")]
    assert "BT001" in _codes(":::tracetable\n:::\n")
    assert "BT002" in _codes(structogram + ':::tracetable of=s start="a=1"\nb <- 1\n:::\n')
    assert "BT003" in _codes(':::tracetable of=fehlt start="a=1"\n:::\n')
    assert "BT004" in _codes(structogram + ":::tracetable of=s\n:::\n")


def test_table_layout_prefill_and_extra_rows():
    """Startzeile sichtbar, übrige Werte Lücken, Zusatzzeilen leer; `prefill=none` macht auch den Start zur Lücke."""
    elements, _issues = parse_struktogramm(SUM)
    layout = expand({"start": "n=2", "extra_rows": "2"}, elements, False)
    assert layout.column_headers == ["n", "summe", "i", "Rückgabe"]
    assert layout.cells[0] == ["2", "", "", ""] and layout.cells[1] == ["", "%{0}", "", ""]
    assert layout.cells[-1] == ["", "", "", ""] and len(layout.cells) == 1 + 6 + 2
    assert expand({"start": "n=2", "prefill": "none"}, elements, False).cells[0][0] == "%{2}"


def test_annotation_and_render():
    """`of=id` holt Code und Signatur; die Lösung enthält die berechneten Werte."""
    blocks = annotate_trace_sources([("structogram", {"id": "s"}, SUM), ("tracetable", {"of": "s", "start": "n=2"}, "")])
    options = blocks[1][1]
    worksheet = render_derived_block("tracetable", options, "", include_solutions=False)
    solution = render_derived_block("tracetable", options, "", include_solutions=True)
    assert worksheet != solution and ">3<" in solution.replace(" ", "")


def test_menu_keeps_catalog_order_of_table_children():
    """Summentabelle und Belegungstabelle folgen „Tabelle“ in Katalogreihenfolge."""
    from blattwerk.core.block_insert_menu_families import BLOCK_INSERT_FAMILIES

    keys = [key for _title, key, _letter in dict(BLOCK_INSERT_FAMILIES)["Grafische/räumliche Übungen"]]
    start = keys.index("table")
    assert keys[start + 1: start + 3] == ["sumtable", "tracetable"]

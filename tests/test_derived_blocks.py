"""Mechanismus „abgeleitete Blöcke“: Optionsvererbung, Menü, Rendern und Prüfen über den Elternblock.

Der Katalog ist hier noch leer bzw. wird mit einem Probeblock bestückt; die echten
Blöcke (`sumtable`, ...) testen ihre eigenen Dateien.
"""

from __future__ import annotations

import sys
import types

import pytest

from blattwerk.core import derived_block_dispatch as dispatch
from blattwerk.core.answer_table_layout import TableLayout, resolve_table_layout
from blattwerk.core.blatt_kern_answer_table import _render_table_answer, render_table_layout
from blattwerk.core.blatt_validator_specs import BlockOptionSpec, DerivedBlockSpec
from blattwerk.core.block_insert_menu_families import _insert_derived_blocks
from blattwerk.core.derived_block_catalog import derive_option_specs, parent_options
from blattwerk.core.diagram_text import ParseIssue

_PARENT = (
    BlockOptionSpec("rows", "integer", None, False, 4),
    BlockOptionSpec("widths", "text", None, False, None),
    BlockOptionSpec("alignment", "enum", frozenset({"left", "right"}), False, None),
)
_PROBE = DerivedBlockSpec(
    name="probetable",
    parent="table",
    title="Probetabelle",
    module="probe_module_for_tests",
    snippet=":::probetable\n1|2\n:::\n",
    empty_code="PR001",
    inherit=("widths", "alignment"),
    defaults=(("alignment", "right"),),
    options=(BlockOptionSpec("extra", "boolean", None, False, False),),
)


def test_derive_option_specs_keeps_parent_order_overrides_default_and_appends_own():
    """Nur geerbte Optionen, Elternreihenfolge, eigener Standard, eigene Optionen hinten."""
    derived = derive_option_specs(_PARENT, _PROBE)
    assert [(spec.name, spec.default) for spec in derived] == [
        ("widths", None),
        ("alignment", "right"),
        ("extra", False),
    ]


@pytest.mark.parametrize(
    "changes",
    [
        {"inherit": ("nope",)},
        {"defaults": (("rows", 3),)},
        {"options": (BlockOptionSpec("widths", "text", None, False, None),)},
    ],
)
def test_derive_option_specs_rejects_inconsistent_catalog(changes):
    """Unbekannte, nicht geerbte oder doppelt definierte Optionen sind ein Katalogfehler."""
    from dataclasses import replace

    with pytest.raises(ValueError):
        derive_option_specs(_PARENT, replace(_PROBE, **changes))


def test_parent_options_passes_only_inherited_and_fills_own_defaults():
    """Eigene Optionen bleiben beim Kind, fehlende geerbte bekommen den eigenen Standard."""
    assert parent_options(_PROBE, {"extra": "ja", "widths": "1 2", "rows": "9"}) == {
        "alignment": "right",
        "widths": "1 2",
    }
    assert parent_options(_PROBE, {"alignment": "left"})["alignment"] == "left"


def test_menu_places_derived_block_right_after_parent(monkeypatch):
    """Der abgeleitete Block steht direkt hinter seinem Elternblock, ohne Kennbuchstaben."""
    families = [("A", [("Linien", "lines", "L")]), ("B", [("Tabelle", "table", "B"), ("X", "matching", "Z")])]
    monkeypatch.setattr("blattwerk.core.block_insert_menu_families.DERIVED_BLOCKS", (_PROBE,))
    _insert_derived_blocks(families)
    assert [key for _t, key, _l in families[1][1]] == ["table", "probetable", "matching"]
    assert families[1][1][1] == ("Probetabelle", "probetable", None)


def test_table_render_split_is_identical_to_direct_render():
    """`_render_table_answer` = `resolve_table_layout` + `render_table_layout`."""
    options = {"cols": "3", "column_headers": "a|b|c", "widths": "1 2 1"}
    content = "cells:\n  - [x, '%{y}', z]\n"
    for solutions in (False, True):
        assert _render_table_answer(options, content, solutions) == render_table_layout(
            resolve_table_layout(options, content), options, solutions
        )


@pytest.fixture
def probe_registered(monkeypatch):
    """Registriert `_PROBE` samt Modul: Zeilen `a|b`, leere Zeile `!` ergibt einen Fehler."""
    module = types.ModuleType("blattwerk.core.probe_module_for_tests")

    def parse(content):
        rows, issues = [], []
        for number, line in enumerate(str(content or "").splitlines(), start=1):
            if line.strip() == "!":
                issues.append(ParseIssue("PR002", "error", number, "Ausrufezeichen"))
            elif line.strip():
                rows.append(line.split("|"))
        return rows, issues

    def expand(options, model, include_solutions):
        return TableLayout(rows=len(model), cols=max((len(r) for r in model), default=1), cells=model)

    module.parse, module.expand = parse, expand
    monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(dispatch, "DERIVED_BLOCKS_BY_NAME", {"probetable": _PROBE})
    monkeypatch.setattr(dispatch, "DERIVED_BLOCK_NAMES", frozenset({"probetable"}))
    dispatch._module.cache_clear()
    yield
    dispatch._module.cache_clear()


def test_render_goes_through_parent_renderer_with_inherited_options(probe_registered):
    """Gerendert wird mit `render_table_layout`; der eigene Standard `alignment=right` greift."""
    html = dispatch.render_derived_block("probetable", {}, "1|2\n3|4\n")
    assert "answer-table" in html and "--table-text-align:right" in html
    assert html.count("<tr>") == 2


def test_parent_check_runs_on_expanded_layout_with_child_title(probe_registered):
    """AN020 kommt vom Elternblock, trägt aber den Namen des abgeleiteten Blocks."""
    blocks = [("probetable", {"widths": "1 2 3"}, "1|2\n")]
    codes = {d.code: d for d in dispatch.validate_derived_blocks(blocks)}
    assert "AN020" in codes and codes["AN020"].message.startswith("Probetabelle:")


def test_own_errors_and_empty_block_skip_parent_checks(probe_registered):
    """Nach einem eigenen Fehler oder bei leerem Block keine Folgemeldungen des Elternblocks."""
    broken = dispatch.validate_derived_blocks([("probetable", {"widths": "1 2 3"}, "1|2\n!\n")])
    assert [d.code for d in broken] == ["PR002"]
    empty = dispatch.validate_derived_blocks([("probetable", {"widths": "1 2 3"}, "")])
    assert [d.code for d in empty] == ["PR001"]

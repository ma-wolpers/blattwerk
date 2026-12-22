"""Diagnose AN020: `widths=` einer Tabelle passt nicht zur Spaltenzahl.

Rechnet Spaltenzahl und Breitenregel mit denselben Funktionen wie der Renderer
(`answer_table_layout.resolve_table_layout`, `widths_count_mismatch`), damit die
Warnung genau dann erscheint, wenn Breiten tatsaechlich ignoriert oder abgeschnitten
werden. `check_table_layout` prueft ein fertiges `TableLayout` und dient auch den
von `table` abgeleiteten Bloecken (`derived_block_dispatch`).
"""

from __future__ import annotations

from .answer_table_layout import TableLayout, resolve_table_layout, widths_count_mismatch
from .blatt_validator_types import BuildDiagnostic
from .diagram_validation import DiagnosticCollector


def check_table_layout(collect: DiagnosticCollector, options, layout: TableLayout) -> None:
    """Meldet AN020 (Warnung), wenn die Anzahl der `widths`-Werte nicht zum Layout passt.

    Erlaubt sind ``cols`` Werte (Datenspalten) und - mit `row_headers` - ``cols + 1``
    Werte (erster Wert = Kopfspalte).

    Args:
        collect: Sammler mit Blockkontext; sein Titel steht vor der Meldung.
        options: Blockoptionen (gelesen wird `widths`).
        layout: Das Layout, das der Renderer tatsaechlich setzt.
    """
    mismatch = widths_count_mismatch(options.get("widths"), layout.cols, layout.has_row_header_column)
    if mismatch is None:
        return
    given, allowed = mismatch
    allowed_text = " oder ".join(str(value) for value in allowed)
    collect.add(
        "AN020",
        f"`widths` hat {given} Werte, die Tabelle hat aber {layout.cols} Datenspalten "
        f"-- erwartet werden {allowed_text} Werte"
        + (" (bei `row_headers` gilt ein zusätzlicher erster Wert für die Kopfspalte)" if layout.has_row_header_column else "")
        + ". Überzählige Werte werden ignoriert, zu wenige heben `widths` ganz auf.",
    )


def validate_tables(blocks) -> list[BuildDiagnostic]:
    """AN020 fuer jede `:::table` mit `widths` (Einstieg fuer den Orchestrator)."""
    diagnostics: list[BuildDiagnostic] = []
    for index, (block_type, options, content) in enumerate(blocks):
        if block_type != "table" or not options.get("widths"):
            continue
        collect = DiagnosticCollector(index, block_type, options, "Tabelle")
        check_table_layout(collect, options, resolve_table_layout(options, content))
        diagnostics.extend(collect.diagnostics)
    return diagnostics

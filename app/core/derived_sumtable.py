"""`:::sumtable`: Tabelle mit Summenzeile und/oder -spalte, erbt von `:::table`.

Inhalt: eine Zeile je Tabellenzeile, Zellen mit `|` getrennt, Summenzeile und
-spalte stehen mit im Raster (Vierfeldertafel = 3 × 3). Zelltokens siehe
`computed_cells`. `totals=` legt fest, welche Summen gelten: ``both`` (letzte Zeile
und letzte Spalte), ``rows`` (letzte Spalte = Summe ihrer Zeile) oder ``columns``
(letzte Zeile = Summe ihrer Spalte).

Modulvertrag siehe `derived_block_catalog`; Diagnosecodes `SU001`-`SU007`.
"""

from __future__ import annotations

from .answer_table_layout import TableLayout, parse_positional_option_list
from .computed_cells import CellToken, Constraint, SolveResult, cell_text, parse_cell_token, solve_tokens
from .diagram_text import ParseIssue, catalog_choice, iter_source_lines


Grid = list[list[CellToken]]


def parse(content) -> tuple[Grid, list[ParseIssue]]:
    """Liest das Raster; unlesbare Zellen und ungleich lange Zeilen sind Fehler.

    Eine unlesbare Zelle wird als ``?`` weitergeführt, damit Vorschau und weitere
    Prüfungen nicht an einer Stelle abbrechen.
    """
    grid: Grid = []
    issues: list[ParseIssue] = []
    for source in iter_source_lines(content):
        if source.show != "both":
            issues.append(ParseIssue(
                "SU007", "error", source.number,
                "Ein Zeilenmarker gilt in der Summentabelle nicht; markiere einzelne Zellen "
                "als Lücke (`%{12}` oder `?`).",
            ))
        row = []
        for raw in source.text.split("|"):
            token = parse_cell_token(raw)
            if token is None:
                issues.append(ParseIssue(
                    "SU002", "error", source.number,
                    f"„{raw.strip()}“ ist keine Zahl. Erlaubt sind Zahlen, `%{{12}}` (Lücke), "
                    "`?` (Lücke, Blattwerk rechnet) und `=` (Blattwerk rechnet, sichtbar).",
                ))
                token = CellToken("solve")
            row.append(token)
        grid.append(row)
    widths = {len(row) for row in grid}
    if len(widths) > 1:
        issues.append(ParseIssue(
            "SU003", "error", 1,
            f"Die Zeilen haben verschieden viele Zellen ({', '.join(str(w) for w in sorted(widths))}). "
            "Jede Zeile braucht gleich viele, auch die Summenzeile.",
        ))
    return grid, issues


def _constraints(grid: Grid, totals: str) -> list[Constraint]:
    """Summenbedingungen des Rasters nach `totals`.

    Mit Zeilensummen ist die letzte Spalte je Zeile die Summe der übrigen, mit Spaltensummen
    die letzte Zeile je Spalte. Bei `both` ist die Ecke beides; das macht die Vierfeldertafel
    lösbar.

    Args:
        grid: Raster aus `parse`.
        totals: ``both``, ``rows`` oder ``columns``.
    """
    rows, cols = len(grid), min((len(row) for row in grid), default=0)
    result: list[Constraint] = []
    if totals in ("both", "rows") and cols >= 2:
        result += [Constraint((r, cols - 1), tuple((r, c) for c in range(cols - 1))) for r in range(rows)]
    if totals in ("both", "columns") and rows >= 2:
        result += [Constraint((rows - 1, c), tuple((r, c) for r in range(rows - 1))) for c in range(cols)]
    return result


def solve_grid(options, grid: Grid) -> tuple[SolveResult, list[Constraint]]:
    """Löst das Raster nach `totals`.

    Args:
        options: Blockoptionen.
        grid: Raster aus `parse`.

    Returns:
        ``(ergebnis, bedingungen)``; die Bedingungen braucht der Aufrufer für Meldungen.
    """
    totals = catalog_choice(options, "sumtable", "totals")
    constraints = _constraints(grid, totals)
    return solve_tokens(grid, constraints), constraints


def _cell_name(key) -> str:
    """Zelle für Meldungen, 1-basiert wie im Quelltext gezählt.

    Example:
        >>> _cell_name((1, 2))
        'Zeile 2, Spalte 3'
    """
    return f"Zeile {key[0] + 1}, Spalte {key[1] + 1}"


def check(collect, options, grid: Grid) -> None:
    """Fachprüfung der Summentabelle.

    `SU004` (Fehler): zu klein für die gewählten Summen. `SU005` (Fehler): Die gegebenen
    Zahlen widersprechen einer Summe. `SU006` (Warnung): Eine gesuchte Zelle folgt nicht
    eindeutig und bleibt auch in der Lösung leer.

    Args:
        collect: Diagnose-Sammler.
        options: Blockoptionen.
        grid: Raster aus `parse`.
    """
    if len(grid) < 2 and catalog_choice(options, "sumtable", "totals") != "rows":
        collect.add("SU004", "Für eine Summenzeile braucht die Tabelle mindestens zwei Zeilen.", "error")
        return
    if min(len(row) for row in grid) < 2 and catalog_choice(options, "sumtable", "totals") != "columns":
        collect.add("SU004", "Für eine Summenspalte braucht die Tabelle mindestens zwei Spalten.", "error")
        return
    result, _constraints_used = solve_grid(options, grid)
    for constraint in result.contradictions:
        parts = " + ".join(_cell_name(key) for key in constraint.terms)
        collect.add(
            "SU005",
            f"Die Summe geht nicht auf: {parts} ergibt nicht {_cell_name(constraint.target)}.",
            "error",
            f"SU005:{constraint.target}",
        )
    for key in sorted(result.unresolved):
        collect.add(
            "SU006",
            f"{_cell_name(key)} lässt sich aus den übrigen Zahlen nicht eindeutig berechnen; "
            "die Zelle bleibt auch in der Lösung leer. Gib dort einen Wert an (`%{…}`) "
            "oder eine weitere Zahl in derselben Zeile oder Spalte.",
            anchor=f"SU006:{key}",
        )


def expand(options, grid: Grid, include_solutions: bool) -> TableLayout:
    """Übersetzt das Raster in ein `TableLayout`; Lücken werden ``%{…}``-Zellen.

    `include_solutions` braucht es nicht: die Lösungs-Sichtbarkeit setzt der
    Tabellenrenderer aus den ``%{…}``-Zellen.
    """
    del include_solutions
    result, _ = solve_grid(options, grid)
    cells = [
        [cell_text(token, result.values.get((r, c))) for c, token in enumerate(row)]
        for r, row in enumerate(grid)
    ]
    return TableLayout(
        rows=max(1, len(grid)),
        cols=max((len(row) for row in grid), default=1),
        column_headers=parse_positional_option_list(options.get("column_headers")),
        row_headers=parse_positional_option_list(options.get("row_headers")),
        cells=cells,
    )

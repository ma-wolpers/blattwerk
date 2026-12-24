"""`:::numberwall`: Zahlenmauer, jeder Stein ist die Summe (oder das Produkt) der zwei darunter.

Syntax: eine Zeile je Schicht von oben nach unten, die oberste hat einen Stein, jede
weitere einen mehr; Steine durch Leerzeichen (oder `|`) getrennt. Je Stein ein Zelltoken
wie in `:::sumtable` (gemeinsam: `computed_cells`): Zahl (gegeben), `%{12}` (Lücke mit Wert,
geprüft), `?` (Lücke, Blattwerk rechnet), `=` (Blattwerk rechnet, sichtbar).
`op=plus` (Standard) oder `op=mal` legt die Rechenart fest.

Blattwerk prüft, ob jede Summe aufgeht (Widerspruch = Fehler) und ob jeder `?`/`=`-Stein
eindeutig folgt (sonst Warnung, der Stein bleibt leer).
"""

from __future__ import annotations

import re

from .computed_cells import CellToken, Constraint, SolveResult, cell_text, parse_cell_token, solve_tokens
from .diagram_svg import Canvas, text_width
from .diagram_text import ParseIssue, iter_source_lines, catalog_choice, make_cell

MAX_ROWS = 8
_SPLIT = re.compile(r"[|\s]+")
_BRICK_HEIGHT = 30.0
Wall = list[list[CellToken]]

def parse(content) -> tuple[Wall, list[ParseIssue]]:
    """Liest die Schichten.

    `ZM002` (Fehler): Stein ist kein Zelltoken (wird als `?` weitergeführt). `ZM003` (Fehler):
    Schicht mit falscher Steinzahl. `ZM006` (Fehler): mehr als `MAX_ROWS` Schichten.
    """
    wall: Wall = []
    issues: list[ParseIssue] = []
    for source in iter_source_lines(content):
        if len(wall) == MAX_ROWS:
            issues.append(ParseIssue("ZM006", "error", source.number, f"Höchstens {MAX_ROWS} Schichten passen in eine Zahlenmauer."))
            break
        row = []
        for raw in (part for part in _SPLIT.split(source.text.strip()) if part):
            token = parse_cell_token(raw)
            if token is None:
                issues.append(ParseIssue("ZM002", "error", source.number, f"„{raw}“ ist keine Zahl. Erlaubt sind Zahlen, `%{{12}}`, `?` und `=`."))
                token = CellToken("solve")
            row.append(token)
        if len(row) != len(wall) + 1:
            issues.append(ParseIssue("ZM003", "error", source.number, f"Schicht {len(wall) + 1} braucht {len(wall) + 1} Steine, hier sind es {len(row)}."))
            continue
        wall.append(row)
    return wall, issues

def solve_wall(options, wall: Wall) -> SolveResult:
    """Löst die Mauer: Jeder Stein ist Summe (oder mit `op=mal` Produkt) der zwei Steine darunter.

    Args:
        options: Blockoptionen (`op`).
        wall: Schichten von oben nach unten, Schicht r hat r+1 Steine.

    Returns:
        Werte, Widersprüche und nicht eindeutige Steine.
    """
    op = "product" if catalog_choice(options, "numberwall", "op") == "mal" else "sum"
    constraints = [Constraint((r, c), ((r + 1, c), (r + 1, c + 1)), op) for r in range(len(wall) - 1) for c in range(r + 1)]
    return solve_tokens(wall, constraints)

def _name(key) -> str:
    """Stein für Meldungen, von oben gezählt.

    Example:
        >>> _name((0, 0))
        'Schicht 1, Stein 1'
    """
    return f"Schicht {key[0] + 1}, Stein {key[1] + 1}"

def check(collect, options, wall: Wall) -> None:
    """Meldet Widersprüche (`ZM004`, Fehler) und nicht eindeutige Steine (`ZM005`, Warnung).

    Ein Widerspruch heißt: Die gegebenen Zahlen passen nicht zusammen; die Lösung wäre
    falsch. Ein nicht eindeutiger Stein bleibt auch in der Lösung leer.

    Args:
        collect: Diagnose-Sammler.
        options: Blockoptionen.
        wall: Mauer aus `parse`.
    """
    result = solve_wall(options, wall)
    sign = "·" if catalog_choice(options, "numberwall", "op") == "mal" else "+"
    for constraint in result.contradictions:
        below = f" {sign} ".join(_name(key) for key in constraint.terms)
        collect.add("ZM004", f"Die Mauer geht nicht auf: {below} ergibt nicht {_name(constraint.target)}.", "error", f"ZM004:{constraint.target}")
    for key in sorted(result.unresolved):
        collect.add("ZM005", f"{_name(key)} folgt nicht eindeutig aus den übrigen Steinen und bleibt leer; gib dort oder darunter eine Zahl an.", anchor=f"ZM005:{key}")

def render(options, content, include_solutions=False) -> str:
    """Zeichnet die Steine versetzt übereinander, alle gleich breit.

    Die Steinbreite richtet sich nach der längsten Zahl, damit auch berechnete Werte in der
    Lösung hineinpassen.

    Args:
        options: Blockoptionen.
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML; leer bei leerem Block.
    """
    wall, _issues = parse(content)
    if not wall:
        return ""
    result = solve_wall(options, wall)
    texts = [[cell_text(token, result.values.get((r, c))) for c, token in enumerate(row)] for r, row in enumerate(wall)]
    longest = max((text_width(text.replace("%{", "").replace("}", "")) for row in texts for text in row), default=0.0)
    brick = max(52.0, longest + 18)
    count = len(wall)
    canvas = Canvas(include_solutions)
    for r, row in enumerate(texts):
        left = (count - r - 1) * brick / 2 + 1
        y = r * _BRICK_HEIGHT + _BRICK_HEIGHT / 2 + 1
        for c, text in enumerate(row):
            cx = left + c * brick + brick / 2
            canvas.rect(cx, y, brick, _BRICK_HEIGHT, css="diagram-shape")
            canvas.label(make_cell(text), cx, y, brick - 6, _BRICK_HEIGHT)
    return canvas.finish("numberwall", options, count * brick + 2, count * _BRICK_HEIGHT + 2)

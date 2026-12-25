"""Zeilen einer Konstruktion lesen: `Namen = Ausdruck | Stil`, mit Zeilenmarkern für die Sichtbarkeit.

Eine Anweisung je Zeile (Leerzeilen und Kommentarzeilen zählen nicht, wie in allen
Diagrammblöcken über `iter_source_lines`):

* ``A = (1, 2)`` freier Punkt, ``r = 3`` bzw. ``w = 40°`` Zahl,
* ``k = Kreis(M, r)`` benanntes Objekt, ``Strecke(A, B)`` unbenanntes,
* ``S, T = Schneide(k1, k2)`` mehrere Lösungen auf einmal,
* ``… | line=dashed, color=#c62828, label="k"`` Stil nach dem ersten ``|`` außerhalb von
  Klammern und Anführungszeichen,
* ``%`` am Zeilenanfang: nur in der Lösung, ``§``: nur im Arbeitsblatt.

Dezimalzahlen schreiben sich mit Punkt (``2.5``), weil das Komma Argumente trennt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from .answer_special_shared import parse_svg_color, parse_svg_thickness
from .blatt_validator_constants import KNOWN_GRID_LINE_STYLES
from .computed_cells import SHOW_TOKEN, SOLVE_TOKEN
from .diagram_expression import Expr, ExpressionError, Grammar, parse_expression
from .diagram_text import ParseIssue, iter_source_lines

GRAMMAR = Grammar(
    levels=((("+", "-"), False), (("*", "/"), False), (("^",), True)),
    prefix=("-",),
    aliases={"·": "*", "−": "-"},
    atom=r"\d+(?:\.\d+)?°?|[^\W\d][\w']*",
    calls=True,
    keywords=True,
)
"""Ausdrücke der Konstruktionssprache: Grundrechenarten, Potenz, Aufrufe, Tupel, benannte Argumente."""

NAME_PATTERN = r"[^\W\d][\w']*"
_ASSIGN = re.compile(rf"^\s*(?P<names>{NAME_PATTERN}(?:\s*,\s*{NAME_PATTERN})*)\s*=(?!=)\s*(?P<rest>.+)$")
_STYLE_ITEM = re.compile(r'^(?P<key>[A-Za-z_]+)\s*(?:=\s*(?P<value>"(?:[^"\\]|\\.)*"|.*))?$')
_DECIMAL_COMMA = re.compile(r"\d,\d")

STYLE_KEYS = ("hidden", "arcs", "line", "color", "thickness", "fill", "marks", "label")
"""Stilangaben hinter ``|`` in der Reihenfolge der Doku; Warnung `GK009` und Anleitung lesen sie hier."""

LABEL_SHOW = SHOW_TOKEN
"""`label==`: der berechnete Wert steht sichtbar da (Zeichen wie bei `sumtable`)."""
LABEL_SOLVE = SOLVE_TOKEN
"""`label=?`: der berechnete Wert ist im Arbeitsblatt eine Lücke."""


@dataclass(frozen=True)
class Style:
    """Darstellung eines Objekts; ``None`` heißt jeweils: Standard der Geometry.

    Attributes:
        hidden: Hilfsobjekt, wird gerechnet, aber nie gezeichnet.
        arcs: Kreis nur als Zirkelbögen an den Punkten, die auf ihm konstruiert sind.
        color: Linienfarbe (geprüft mit `parse_svg_color`).
        thickness: Strichstärke (geprüft mit `parse_svg_thickness`).
        fill: Füllfarbe (Vieleck, Kreis, Sektor).
        line: ``solid`` oder ``dashed``.
        label: ``None`` Standard (Punkte zeigen ihren Namen), ``""`` keine Beschriftung,
            `LABEL_SHOW`/`LABEL_SOLVE` berechneter Wert, sonst Text (darf ``%{…}`` enthalten).
        marks: 1 bis 3 Markierungsstriche bzw. -bögen (gleich lange Strecken, gleiche Winkel).
    """

    hidden: bool = False
    arcs: bool = False
    color: str | None = None
    thickness: float | None = None
    fill: str | None = None
    line: str | None = None
    label: str | None = None
    marks: int = 0


@dataclass(frozen=True)
class Statement:
    """Eine gelesene Anweisung.

    Attributes:
        line: Zeile in der Konstruktion (1-basiert).
        names: Vergebene Namen (leer bei unbenanntem Objekt).
        expr: Ausdrucksbaum aus `diagram_expression`; ``None``, wenn die Zeile unlesbar ist
            (ihre Namen gelten dann als fehlerhaft, damit Folgezeilen keine Folgefehler melden).
        style: Darstellung.
        show: Sichtbarkeit aus dem Zeilenmarker (`both`, `worksheet`, `solution`).
        text: Die Zeile ohne Marker (für Hinweise in Meldungen).
    """

    line: int
    names: tuple[str, ...]
    expr: Expr | None
    style: Style
    show: str
    text: str


def split_style(text: str) -> tuple[str, str]:
    """Trennt Anweisung und Stil am ersten ``|`` außerhalb von Klammern und Anführungszeichen.

    Example:
        >>> split_style('k = Kreis(M, 2) | label="k | 1"')
        ('k = Kreis(M, 2) ', ' label="k | 1"')
    """
    depth, quoted = 0, False
    for index, char in enumerate(text):
        if char == '"':
            quoted = not quoted
        elif not quoted and char in "([":
            depth += 1
        elif not quoted and char in ")]":
            depth -= 1
        elif not quoted and depth == 0 and char == "|":
            return text[:index], text[index + 1:]
    return text, ""


def _style_items(text: str) -> list[str]:
    """Zerlegt den Stil an Kommas außerhalb von Anführungszeichen; leere Stücke fallen weg.

    Example:
        >>> _style_items('label="a, b", hidden')
        ['label="a, b"', 'hidden']
    """
    items, current, quoted = [], "", False
    for char in text:
        if char == '"':
            quoted = not quoted
        if char == "," and not quoted:
            items.append(current)
            current = ""
        else:
            current += char
    items.append(current)
    return [item.strip() for item in items if item.strip()]


def parse_style(text: str, line: int) -> tuple[Style, list[ParseIssue]]:
    """Liest den Stil; Ungültiges ergibt die Warnung `GK009` und bleibt beim Standard.

    Example:
        >>> parse_style('line=dashed, label==, marks=2, hidden', 1)[0]
        Style(hidden=True, arcs=False, color=None, thickness=None, fill=None, line='dashed', label='=', marks=2)
    """
    style, issues = Style(), []

    def warn(message: str) -> None:
        """Hängt eine `GK009`-Warnung an."""
        issues.append(ParseIssue("GK009", "warning", line, message))

    for item in _style_items(text):
        match = _STYLE_ITEM.match(item)
        if match is None:
            warn(f"Die Stilangabe `{item}` lässt sich nicht lesen; Form: `name` oder `name=wert`.")
            continue
        key, raw = match.group("key"), match.group("value")
        value = None if raw is None else (raw[1:-1].replace('\\"', '"') if raw.startswith('"') else raw.strip())
        if key in ("hidden", "arcs"):
            style = replace(style, **{key: True}) if value is None else style
            if value is not None:
                warn(f"`{key}` steht ohne Wert.")
        elif key in ("color", "fill"):
            parsed = parse_svg_color(value)
            style = replace(style, **{key: parsed}) if parsed else style
            if not parsed:
                warn(f"`{key}={value or ''}` ist keine gültige Farbe.")
        elif key == "thickness":
            parsed = parse_svg_thickness(value)
            style = replace(style, thickness=parsed) if parsed else style
            if not parsed:
                warn(f"`thickness={value or ''}` ist keine positive Zahl.")
        elif key == "line":
            if value in KNOWN_GRID_LINE_STYLES:
                style = replace(style, line=value)
            else:
                warn(f"`line` ist `solid` oder `dashed`, nicht `{value}`.")
        elif key == "label":
            style = replace(style, label=value or "")
        elif key == "marks":
            if value in ("1", "2", "3"):
                style = replace(style, marks=int(value))
            else:
                warn("`marks` ist 1, 2 oder 3.")
        else:
            warn(f"Unbekannte Stilangabe `{key}`; erlaubt sind {', '.join(STYLE_KEYS)}.")
    return style, issues


def parse_statement(text: str, line: int, show: str) -> tuple[Statement, list[ParseIssue]]:
    """Liest eine Zeile; unlesbare Zeilen ergeben `GK001` (Fehler) und eine Anweisung ohne Ausdruck.

    Example:
        >>> statement, issues = parse_statement("k = Kreis(M", 3, "both")
        >>> statement.names, statement.expr, [issue.code for issue in issues]
        (('k',), None, ['GK001'])
    """
    body, style_text = split_style(text)
    style, issues = parse_style(style_text, line)
    match = _ASSIGN.match(body)
    names = tuple(name.strip() for name in match.group("names").split(",")) if match else ()
    rest = match.group("rest") if match else body
    try:
        expr = parse_expression(rest.strip(), GRAMMAR)
    except ExpressionError as error:
        hint = " Dezimalzahlen schreibst du mit Punkt (2.5)." if _DECIMAL_COMMA.search(rest) else ""
        unreadable = ParseIssue("GK001", "error", line, f"`{text.strip()}` lässt sich nicht lesen: {error}{hint}")
        return Statement(line, names, None, style, show, text.strip()), issues + [unreadable]
    return Statement(line, names, expr, style, show, text.strip()), issues


def parse_construction(text: str) -> tuple[list[Statement], list[ParseIssue]]:
    """Liest alle Zeilen einer Konstruktion.

    Args:
        text: Inhalt der Sektion `construction` (YAML-Literal).

    Returns:
        ``(anweisungen, issues)`` in Zeilenreihenfolge.
    """
    statements: list[Statement] = []
    issues: list[ParseIssue] = []
    for source in iter_source_lines(text):
        statement, found = parse_statement(source.text, source.number, source.show)
        issues += found
        statements.append(statement)
    return statements, issues

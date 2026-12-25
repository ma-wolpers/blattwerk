"""Rechenzellen: gegebene, gesuchte und berechnete Zahlen in Rastern mit Rechenbedingungen.

Gemeinsame Grundlage für Blöcke, in denen Zellen über Summen oder Produkte
zusammenhängen (`:::sumtable`, später `:::numberwall`). Ein Block beschreibt seine
Zellen mit Zelltokens und seine Bedingungen als `Constraint`s; `solve` gibt bekannte
Werte weiter, bis nichts mehr folgt.

Zelltokens (Zahlen wie überall in Blattwerk über `diagram_numbers.parse_number`:
Dezimalkomma, Brüche `3/4`, Prozent):

* ``12``: gegeben, steht auf Arbeitsblatt und Lösung.
* ``%{12}``: Lücke mit Wert. Der Wert steht nur in der Lösung und wird gegen die
  Bedingungen geprüft. Die Sichtbarkeit liest `parse_answer_line_visibility`, dieselbe
  Regel wie in allen Antwortblöcken.
* ``?``: Lücke, den Wert berechnet Blattwerk (nur in der Lösung).
* ``=``: berechnet und auf beiden Fassungen sichtbar.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from math import prod
from typing import Hashable, Literal

from .answer_line_markers import parse_answer_line_visibility
from .diagram_numbers import format_number, parse_number

CellKind = Literal["given", "gap", "solve", "show"]
SOLVE_TOKEN = "?"
SHOW_TOKEN = "="


@dataclass(frozen=True)
class CellToken:
    """Eine gelesene Rechenzelle.

    Attributes:
        kind: ``given`` (Zahl), ``gap`` (``%{…}``), ``solve`` (``?``), ``show`` (``=``).
        value: Der angegebene Wert bei ``given``/``gap``, sonst `None`.
        text: Der Zahltext wie geschrieben (``0,25`` bleibt ``0,25``).
    """

    kind: CellKind
    value: Fraction | None = None
    text: str = ""

    @property
    def is_computed(self) -> bool:
        """True, wenn Blattwerk den Wert ausrechnen soll (``?`` oder ``=``).

        Example:
            >>> parse_cell_token("=").is_computed, parse_cell_token("4").is_computed
            (True, False)
        """
        return self.kind in ("solve", "show")

    @property
    def is_gap(self) -> bool:
        """True, wenn der Wert im Arbeitsblatt fehlt (``%{…}`` oder ``?``).

        ``=`` ist berechnet, aber sichtbar, also keine Lücke.

        Example:
            >>> parse_cell_token("?").is_gap, parse_cell_token("=").is_gap
            (True, False)
        """
        return self.kind in ("gap", "solve")


def parse_cell_token(raw: str) -> CellToken | None:
    """Liest ein Zelltoken; `None`, wenn es keines ist (etwa Text oder ``%{zwölf}``).

    Example:
        >>> parse_cell_token("%{1,5}").kind, parse_cell_token("?").kind
        ('gap', 'solve')
        >>> parse_cell_token("drei") is None
        True
    """
    text = str(raw or "").strip()
    if text == SOLVE_TOKEN:
        return CellToken("solve")
    if text == SHOW_TOKEN:
        return CellToken("show")
    segments = [seg for seg in parse_answer_line_visibility(text)["segments"] if seg["text"].strip()]
    shows = {seg["show"] for seg in segments}
    number_text = "".join(seg["text"] for seg in segments).strip()
    value = parse_number(number_text) if number_text else None
    if value is None or shows - {"both", "solution"} or len(shows) != 1:
        return None
    return CellToken("gap" if shows == {"solution"} else "given", value, number_text)


@dataclass(frozen=True)
class Constraint:
    """Rechenbedingung: `target` ist Summe oder Produkt der `terms`.

    Schlüssel sind beliebig (bei Tabellen ``(zeile, spalte)``), damit jeder Block seine
    eigene Adressierung behält.
    """

    target: Hashable
    terms: tuple[Hashable, ...]
    op: Literal["sum", "product"] = "sum"

    def combine(self, values) -> Fraction:
        """Summe bzw. Produkt der übergebenen Werte, exakt als Bruch.

        Args:
            values: Werte der Terme.

        Example:
            >>> Constraint((0, 0), (), "product").combine([Fraction(2), Fraction(3)])
            Fraction(6, 1)
        """
        return sum(values, Fraction(0)) if self.op == "sum" else prod(values, start=Fraction(1))


@dataclass
class SolveResult:
    """Ergebnis von `solve`.

    Attributes:
        values: Alle bekannten und erschlossenen Werte.
        contradictions: Bedingungen, deren Werte nicht aufgehen.
        unresolved: Gesuchte Zellen, deren Wert nicht eindeutig folgt.
    """

    values: dict
    contradictions: list[Constraint] = field(default_factory=list)
    unresolved: set = field(default_factory=set)


def _missing_value(constraint: Constraint, values: dict, missing) -> Fraction | None:
    """Wert der einzigen fehlenden Zelle einer Bedingung; `None`, wenn er nicht folgt.

    Beim Produkt ist eine fehlende Zelle neben einem Faktor 0 unbestimmt.
    """
    if missing == constraint.target:
        return constraint.combine(values[key] for key in constraint.terms)
    others = [values[key] for key in constraint.terms if key != missing]
    if constraint.op == "sum":
        return values[constraint.target] - sum(others, Fraction(0))
    divisor = prod(others, start=Fraction(1))
    return values[constraint.target] / divisor if divisor else None


def solve(known: dict, unknown, constraints) -> SolveResult:
    """Erschließt gesuchte Zellen durch Weitergeben und prüft alle Bedingungen.

    In jeder Runde wird jede Bedingung mit genau einer fehlenden Zelle gelöst, bis keine
    Runde mehr etwas ergibt. Das genügt für Summentabellen und Zahlenmauern; ein
    Gleichungssystem, das nur gemeinsam lösbar ist, bleibt `unresolved` (Warnung statt
    geratener Werte).

    Args:
        known: Gegebene Werte (auch Lücken mit Wert), Schlüssel → `Fraction`.
        unknown: Schlüssel der gesuchten Zellen.
        constraints: Die Bedingungen.

    Returns:
        Werte, widersprüchliche Bedingungen (jede höchstens einmal) und offene Zellen.

    Example:
        >>> result = solve({"a": Fraction(2), "s": Fraction(5)}, {"b"}, [Constraint("s", ("a", "b"))])
        >>> result.values["b"], result.contradictions
        (Fraction(3, 1), [])
    """
    values = dict(known)
    progress = True
    while progress:
        progress = False
        for constraint in constraints:
            missing = [key for key in (constraint.target, *constraint.terms) if key not in values]
            if len(missing) != 1:
                continue
            value = _missing_value(constraint, values, missing[0])
            if value is not None:
                values[missing[0]] = value
                progress = True
    contradictions = [
        constraint
        for constraint in constraints
        if all(key in values for key in (constraint.target, *constraint.terms))
        and constraint.combine(values[key] for key in constraint.terms) != values[constraint.target]
    ]
    return SolveResult(values, contradictions, set(unknown) - set(values))


def solve_tokens(rows, constraints) -> SolveResult:
    """Löst ein Raster aus Zelltokens: Schlüssel ``(zeile, spalte)``, 0-basiert.

    Gemeinsam für `sumtable` und `numberwall`: Gegebene Werte (Zahl, ``%{…}``) sind bekannt,
    ``?`` und ``=`` unbekannt.

    Args:
        rows: Zeilen mit `CellToken`-Einträgen, ungleich lang erlaubt (Mauer).
        constraints: Bedingungen über dieselben Schlüssel.

    Returns:
        Das Ergebnis von `solve`.

    Example:
        >>> grid = [[parse_cell_token("2"), parse_cell_token("3"), parse_cell_token("?")]]
        >>> solve_tokens(grid, [Constraint((0, 2), ((0, 0), (0, 1)))]).values[(0, 2)]
        Fraction(5, 1)
    """
    cells = {(r, c): token for r, row in enumerate(rows) for c, token in enumerate(row)}
    known = {key: token.value for key, token in cells.items() if token.value is not None}
    unknown = {key for key, token in cells.items() if token.is_computed}
    return solve(known, unknown, constraints)


def cell_text(token: CellToken, value: Fraction | None) -> str:
    """Zelltext für `render_solution_marked_cell_text`: Lücken als ``%{…}``, sonst sichtbar.

    Gegebene Zahlen bleiben wie geschrieben; berechnete erscheinen mit Dezimalkomma
    (`format_number`). Ein nicht erschließbarer Wert ergibt eine leere Zelle.
    """
    shown = token.text if token.kind in ("given", "gap") else (format_number(value) if value is not None else "")
    if not shown:
        return ""
    return f"%{{{shown}}}" if token.is_gap else shown

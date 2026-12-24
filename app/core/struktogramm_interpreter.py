"""Führt einen Struktogramm-Baum aus (`struktogramm_parse`) und protokolliert jede Zuweisung.

Grundlage von `:::tracetable`: Die Lösung der Belegungstabelle wird berechnet und kann
daher keinen Fehler enthalten. Unterstützt wird die Pseudocode-Sprache der Struktogramme:

* Zuweisung `x <- Ausdruck` (auch `←`), auch in ein Reihungsfeld `d[i] <- …`
* `wenn`/`sonst`, `auswahl`/`fall`/`sonst`
* `solange B`, `für i von A bis E` (optional `mit Schrittweite S`), `für alle x aus d`,
  `wiederhole N-mal`, `wiederhole` … `bis B`
* `rückgabe X` beendet den Ablauf

Ausdrücke über `diagram_expression` (ohne `eval`): Zahlen (exakt als Bruch, Dezimalkomma),
`wahr`/`falsch`, Text in `"…"`, Reihungen `[1, 2, 3]`, `d[i]` (Zählung ab 0), `länge(d)`,
`+ - * /`, `div`, `mod`, Vergleiche `= ≠ < ≤ > ≥` (auch `<> != <= >=`), `und`, `oder`, `nicht`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction

from .diagram_expression import Expr, ExpressionError, Grammar, parse_expression
from .diagram_numbers import format_number, parse_number
from .struktogramm_parse import FOOT_LOOP_PREFIX, Branch, Loop, Statement, Switch

MAX_STEPS = 400
"""Höchstens so viele Protokollzeilen; mehr deutet auf eine Endlosschleife."""
RETURN_COLUMN = "Rückgabe"

_GRAMMAR = Grammar(
    levels=(
        (("oder",), False),
        (("und",), False),
        (("=", "≠", "<", "≤", ">", "≥"), False),
        (("+", "-"), False),
        (("*", "/", "div", "mod"), False),
    ),
    prefix=("nicht", "-"),
    aliases={"<>": "≠", "!=": "≠", "<=": "≤", ">=": "≥", "·": "*", ":": "/"},
    atom=r'"[^"]*"|\[[^\]]*\]|\d+(?:[.,]\d+)?|[^\W\d]\w*(?:\[[^\]]*\]|\([^()]*\))?',
)
_ASSIGN = re.compile(r"^(?P<name>[^\W\d]\w*)(?:\[(?P<index>.+)\])?\s*(?:<-|←)\s*(?P<value>.+)$")
_FOR_RANGE = re.compile(r"^für\s+(?P<var>[^\W\d]\w*)\s+von\s+(?P<start>.+?)\s+bis\s+(?P<end>.+?)(?:\s+mit\s+schrittweite\s+(?P<step>.+))?$", re.IGNORECASE)
_FOR_EACH = re.compile(r"^für\s+alle\s+(?P<var>[^\W\d]\w*)\s+aus\s+(?P<items>.+)$", re.IGNORECASE)
_REPEAT = re.compile(r"^wiederhole\s+(?P<count>.+?)\s*-?\s*mal$", re.IGNORECASE)
_WHILE = re.compile(r"^solange\s+(?P<condition>.+)$", re.IGNORECASE)


class TraceError(Exception):
    """Ablauf nicht möglich; `line` ist die Zeile im Struktogramm (0 = unbekannt)."""

    def __init__(self, message: str, line: int = 0):
        """Merkt sich Meldung und Zeile."""
        super().__init__(message)
        self.line = line


class _Return(Exception):
    """Interner Abbruch bei `rückgabe`."""


@dataclass
class Trace:
    """Protokoll: Spalten (Variablen) und je Schritt die geänderte Spalte mit Wert."""

    columns: list[str] = field(default_factory=list)
    steps: list[tuple[str, object]] = field(default_factory=list)


def show_value(value) -> str:
    """Anzeige eines Werts: `wahr`/`falsch`, Zahlen mit Dezimalkomma, Reihungen in `[…]`."""
    if isinstance(value, bool):
        return "wahr" if value else "falsch"
    if isinstance(value, Fraction):
        return format_number(value)
    if isinstance(value, list):
        return "[" + ", ".join(show_value(item) for item in value) + "]"
    return str(value)


def _split_items(text: str) -> list[str]:
    """Trennt an Kommas außerhalb von Klammern und Anführungszeichen."""
    parts, depth, quoted, current = [], 0, False, ""
    for char in text:
        if char == '"':
            quoted = not quoted
        elif not quoted and char in "[(":
            depth += 1
        elif not quoted and char in "])":
            depth -= 1
        if char == "," and depth == 0 and not quoted:
            parts.append(current.strip())
            current = ""
        else:
            current += char
    if current.strip():
        parts.append(current.strip())
    return parts


class Interpreter:
    """Führt einen Baum mit Startwerten aus; `run` liefert das Protokoll."""

    def __init__(self, parameters: dict[str, object]):
        """Startbelegung; die Parameter sind die ersten Spalten und die erste Zeile."""
        self.values = dict(parameters)
        self.trace = Trace(list(parameters), [(name, value) for name, value in parameters.items()])
        self.line = 0
        self.spins = 0

    def run(self, elements) -> Trace:
        """Führt die Elemente aus, bis sie enden oder `rückgabe` kommt."""
        try:
            self._block(elements)
        except _Return:
            pass
        return self.trace

    # --- Ausdrücke -------------------------------------------------------------
    def evaluate(self, text: str):
        """Wertet einen Ausdruck aus."""
        try:
            return self._value(parse_expression(text.strip(), _GRAMMAR))
        except ExpressionError as error:
            raise TraceError(f"`{text.strip()}`: {error}", self.line) from error

    def _atom(self, token: str):
        """Blatt: Zahl, Wahrheitswert, Text, Reihung, Variable, `d[i]`, `länge(d)`."""
        lowered = token.lower()
        if lowered in ("wahr", "falsch"):
            return lowered == "wahr"
        if token.startswith('"'):
            return token[1:-1]
        if token.startswith("["):
            return [self.evaluate(item) for item in _split_items(token[1:-1])]
        number = parse_number(token)
        if number is not None:
            return number
        call = re.match(r"^(\w+)\((.*)\)$", token)
        if call:
            if call.group(1).lower() not in ("länge", "laenge"):
                raise TraceError(f"Die Funktion `{call.group(1)}` kennt die Belegungstabelle nicht (nur `länge`).", self.line)
            return Fraction(len(self.evaluate(call.group(2))))
        index = re.match(r"^(\w+)\[(.+)\]$", token)
        if index:
            return self._item(index.group(1), index.group(2))
        if token not in self.values:
            raise TraceError(f"`{token}` hat noch keinen Wert.", self.line)
        return self.values[token]

    def _item(self, name: str, index_text: str):
        """Feld einer Reihung (Zählung ab 0)."""
        items, position = self._atom(name), self.evaluate(index_text)
        if not isinstance(items, (list, str)) or not isinstance(position, Fraction) or position.denominator != 1 or not 0 <= position < len(items):
            raise TraceError(f"`{name}[{index_text}]` liegt außerhalb der Reihung.", self.line)
        return items[int(position)]

    def _value(self, expr: Expr):
        """Wertet einen Ausdrucksbaum aus."""
        if expr.is_leaf:
            return self._atom(expr.value)
        args = [self._value(child) for child in expr.children]
        operator = expr.value
        try:
            if operator == "nicht":
                return not args[0]
            if len(args) == 1:
                return -args[0]
            left, right = args
            if operator in ("und", "oder"):
                return (left and right) if operator == "und" else (left or right)
            if operator in ("=", "≠"):
                return (left == right) == (operator == "=")
            return {
                "<": lambda: left < right, "≤": lambda: left <= right, ">": lambda: left > right, "≥": lambda: left >= right,
                "+": lambda: left + right, "-": lambda: left - right, "*": lambda: left * right, "/": lambda: Fraction(left) / right,
                "div": lambda: Fraction(left // right), "mod": lambda: left % right,
            }[operator]()
        except ZeroDivisionError as error:
            raise TraceError("Division durch 0.", self.line) from error
        except TypeError as error:
            raise TraceError(f"`{operator}` passt nicht zu den Werten {show_value(args[0])} und {show_value(args[-1])}.", self.line) from error

    # --- Anweisungen -----------------------------------------------------------
    def _record(self, name: str, value) -> None:
        """Merkt eine Zuweisung als Protokollzeile (neue Variable = neue Spalte)."""
        if len(self.trace.steps) >= MAX_STEPS:
            raise TraceError(f"Mehr als {MAX_STEPS} Schritte; läuft eine Schleife endlos?", self.line)
        if name not in self.trace.columns:
            self.trace.columns.append(name)
        self.trace.steps.append((name, value))

    def _assign(self, name: str, value) -> None:
        """Setzt eine Variable und protokolliert sie."""
        self.values[name] = value
        self._record(name, value)

    def _block(self, elements) -> None:
        """Führt eine Folge aus."""
        for element in elements:
            self.line = element.line
            if isinstance(element, Statement):
                self._statement(element)
            elif isinstance(element, Branch):
                self._block(element.yes if self._truth(element.condition.text) else element.no)
            elif isinstance(element, Switch):
                self._switch(element)
            elif isinstance(element, Loop):
                self._loop(element)

    def _truth(self, text: str) -> bool:
        """Bedingung, die ein Wahrheitswert sein muss."""
        value = self.evaluate(text)
        if not isinstance(value, bool):
            raise TraceError(f"`{text.strip()}` ist keine Bedingung (wahr/falsch).", self.line)
        return value

    def _statement(self, element: Statement) -> None:
        """Zuweisung oder Rückgabe; anderes kann die Tabelle nicht ausführen."""
        text = element.cell.text.strip()
        if element.kind == "return":
            self._record(RETURN_COLUMN, self.evaluate(text.removeprefix("gib ").removesuffix(" zurück")))
            raise _Return
        match = _ASSIGN.match(text)
        if element.kind != "plain" or match is None:
            raise TraceError(f"`{text}` ist keine Zuweisung (`x <- …`); die Belegungstabelle kann es nicht ausführen.", self.line)
        value = self.evaluate(match.group("value"))
        if match.group("index") is None:
            self._assign(match.group("name"), value)
            return
        items = self.values.get(match.group("name"))
        position = self.evaluate(match.group("index"))
        if not isinstance(items, list) or not isinstance(position, Fraction) or not 0 <= position < len(items):
            raise TraceError(f"`{match.group('name')}[{match.group('index')}]` liegt außerhalb der Reihung.", self.line)
        items = list(items)
        items[int(position)] = value
        self._assign(match.group("name"), items)

    def _switch(self, element: Switch) -> None:
        """Erster passender `fall`, sonst `sonst`."""
        value = self.evaluate(element.expression.text)
        for case in element.cases:
            if self.evaluate(case.value.text) == value:
                self._block(case.body)
                return
        self._block(element.default or [])

    def _loop(self, element: Loop) -> None:
        """Alle Schleifenformen; die Schrittgrenze schützt vor Endlosschleifen."""
        text = element.text.text.strip()
        if element.kind == "foot":
            condition = text.removeprefix(FOOT_LOOP_PREFIX)
            while True:
                self._block(element.body)
                self.line = element.line
                if self._truth(condition):
                    return
                self._guard()
        if (match := _FOR_RANGE.match(text)) is not None:
            value, end = self.evaluate(match.group("start")), self.evaluate(match.group("end"))
            step = self.evaluate(match.group("step")) if match.group("step") else Fraction(1)
            if not step:
                raise TraceError("Die Schrittweite ist 0.", self.line)
            while (value <= end) if step > 0 else (value >= end):
                self._assign(match.group("var"), value)
                self._block(element.body)
                self.line = element.line
                value = self.values[match.group("var")] + step
            return
        if (match := _FOR_EACH.match(text)) is not None:
            for item in list(self.evaluate(match.group("items"))):
                self._assign(match.group("var"), item)
                self._block(element.body)
            return
        if (match := _REPEAT.match(text)) is not None:
            for _ in range(int(self.evaluate(match.group("count")))):
                self._block(element.body)
                self._guard()
            return
        if (match := _WHILE.match(text)) is not None:
            while self._truth(match.group("condition")):
                self._block(element.body)
                self.line = element.line
                self._guard()
            return
        raise TraceError(f"Die Schleife `{text}` kann die Belegungstabelle nicht ausführen.", self.line)

    def _guard(self) -> None:
        """Bricht ab, wenn eine Schleife ohne Zuweisung zu oft läuft."""
        self.spins += 1
        if self.spins > MAX_STEPS * 10:
            raise TraceError(f"Die Schleife endet nicht; nach {MAX_STEPS * 10} Durchläufen abgebrochen.", self.line)


def parse_start(text: str) -> dict[str, object]:
    """Liest `start="a=3, d=[1, 2]"` in Startwerte (Reihenfolge bleibt); Ausdrücke ohne Variablen."""
    reader = Interpreter({})
    values: dict[str, object] = {}
    for part in _split_items(text):
        name, equals, raw = part.partition("=")
        if not equals or not name.strip():
            raise TraceError(f"`{part}` ist keine Startbelegung wie `a=3`.")
        values[name.strip()] = reader.evaluate(raw)
    return values


def signature_parameters(signature: str) -> list[str]:
    """Parameternamen aus `name(a: Ganzzahl, d: …): Typ`."""
    inner = signature.partition("(")[2].rpartition(")")[0]
    return [part.partition(":")[0].strip() for part in _split_items(inner) if part.partition(":")[0].strip()]

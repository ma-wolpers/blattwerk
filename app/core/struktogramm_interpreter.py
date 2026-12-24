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
    atom=r'"[^"]*"|\[[^\]]*\]|\d+(?:[.,]\d+)?|[^\W\d]\w*(?:\[[^\]]*\])?',
    calls=True,
)
_ASSIGN = re.compile(r"^(?P<name>[^\W\d]\w*)(?:\[(?P<index>.+)\])?\s*(?:<-|←)\s*(?P<value>.+)$")
_FOR_RANGE = re.compile(r"^für\s+(?P<var>[^\W\d]\w*)\s+von\s+(?P<start>.+?)\s+bis\s+(?P<end>.+?)(?:\s+mit\s+schrittweite\s+(?P<step>.+))?$", re.IGNORECASE)
_FOR_EACH = re.compile(r"^für\s+alle\s+(?P<var>[^\W\d]\w*)\s+aus\s+(?P<items>.+)$", re.IGNORECASE)
_REPEAT = re.compile(r"^wiederhole\s+(?P<count>.+?)\s*-?\s*mal$", re.IGNORECASE)
_WHILE = re.compile(r"^solange\s+(?P<condition>.+)$", re.IGNORECASE)


class TraceError(Exception):
    """Ablauf nicht möglich; `line` ist die Zeile im Struktogramm (0 = unbekannt)."""

    def __init__(self, message: str, line: int = 0):
        """Merkt sich Meldung und Zeile.

        Args:
            message: Meldung für die Lehrkraft (erscheint als `BT004`).
            line: Zeile im Struktogramm, an der der Ablauf scheiterte; 0, wenn sie nicht
                feststeht (etwa beim Lesen von `start=`).
        """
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
    """Anzeige eines Werts in der Belegungstabelle.

    Wahrheitswerte deutsch, Zahlen über `format_number` (Dezimalkomma, exakte Brüche
    werden so kurz wie möglich geschrieben), Reihungen rekursiv in eckigen Klammern,
    Text unverändert.

    Args:
        value: `bool`, `Fraction`, `list` oder `str` aus dem Interpreter.

    Example:
        >>> show_value(True), show_value(Fraction(5, 2)), show_value([Fraction(1), False])
        ('wahr', '2,5', '[1, falsch]')
    """
    if isinstance(value, bool):
        return "wahr" if value else "falsch"
    if isinstance(value, Fraction):
        return format_number(value)
    if isinstance(value, list):
        return "[" + ", ".join(show_value(item) for item in value) + "]"
    return str(value)


def _split_items(text: str) -> list[str]:
    """Trennt an Kommas, die nicht in Klammern oder Anführungszeichen stehen.

    Gebraucht für Reihungsliterale, `start=` und Parameterlisten: Ein Komma in `[1, 2]`
    oder in `"a, b"` gehört zum Wert, nicht zur Aufzählung. Leere Teile am Ende fallen weg.

    Args:
        text: Aufzählung ohne die äußeren Klammern.

    Example:
        >>> _split_items('a=3, d=[1, 2], t="x, y"')
        ['a=3', 'd=[1, 2]', 't="x, y"']
    """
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
        """Legt die Startbelegung an.

        Die Parameter werden die ersten Spalten, und jede Startbelegung ist eine eigene
        Protokollzeile, damit die Tabelle mit den Startwerten beginnt (`prefill=start`).

        Args:
            parameters: Startwerte in Spaltenreihenfolge, etwa aus `parse_start`.
        """
        self.values = dict(parameters)
        self.trace = Trace(list(parameters), [(name, value) for name, value in parameters.items()])
        self.line = 0
        self.spins = 0

    def run(self, elements) -> Trace:
        """Führt die Elemente aus, bis sie enden oder eine `rückgabe` kommt.

        Args:
            elements: Elementliste aus `struktogramm_parse.parse_struktogramm`.

        Returns:
            Das Protokoll (`Trace`). Bei unausführbaren Stellen wirft der Ablauf `TraceError`.
        """
        try:
            self._block(elements)
        except _Return:
            pass
        return self.trace

    # --- Ausdrücke -------------------------------------------------------------
    def evaluate(self, text: str):
        """Wertet einen Ausdruck in der aktuellen Belegung aus.

        Args:
            text: Ausdruck in Struktogramm-Schreibweise, etwa `a mod b = 0`.

        Returns:
            `Fraction`, `bool`, `str` oder `list`.

        Raises:
            TraceError: Bei Syntaxfehlern (mit Zeile) oder unbekannten Variablen.
        """
        try:
            return self._value(parse_expression(text.strip(), _GRAMMAR))
        except ExpressionError as error:
            raise TraceError(f"`{text.strip()}`: {error}", self.line) from error

    def _atom(self, token: str):
        """Wert eines Blatts im Ausdrucksbaum.

        Reihenfolge der Deutungen: Wahrheitswert, Text, Reihungsliteral, Zahl, Reihungsfeld
        `d[i]`, Variable. Zahlen sind exakte Brüche, damit `0,1 + 0,2` genau `0,3` ergibt.
        Aufrufe wie `länge(d)` liest der Ausdrucksparser (`Grammar.calls`), siehe `_call`.

        Args:
            token: Ein Atom, wie es die Grammatik `_GRAMMAR` abgrenzt.

        Raises:
            TraceError: Unbekannte Funktion oder Variable ohne Wert.
        """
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
        index = re.match(r"^(\w+)\[(.+)\]$", token)
        if index:
            return self._item(index.group(1), index.group(2))
        if token not in self.values:
            raise TraceError(f"`{token}` hat noch keinen Wert.", self.line)
        return self.values[token]

    def _item(self, name: str, index_text: str):
        """Feld `name[index]` einer Reihung oder eines Texts, Zählung ab 0.

        Args:
            name: Variablenname der Reihung.
            index_text: Ausdruck für die Position.

        Raises:
            TraceError: Kein Feld, keine ganze Zahl oder Position außerhalb.
        """
        items, position = self._atom(name), self.evaluate(index_text)
        if not isinstance(items, (list, str)) or not isinstance(position, Fraction) or position.denominator != 1 or not 0 <= position < len(items):
            raise TraceError(f"`{name}[{index_text}]` liegt außerhalb der Reihung.", self.line)
        return items[int(position)]

    def _value(self, expr: Expr):
        """Wertet einen Ausdrucksbaum rekursiv aus.

        Operatoren arbeiten direkt auf Python-Werten; `/` rechnet immer als Bruch, `div` ganzzahlig
        (abgerundet, wie in der Schulnotation), `mod` mit Python-Rest. Fehler der Rechnung
        werden zu Meldungen für Lehrkräfte.

        Args:
            expr: Knoten aus `diagram_expression.parse_expression`.

        Raises:
            TraceError: Division durch 0 oder Operator passt nicht zu den Werten.
        """
        if expr.is_leaf:
            return self._atom(expr.value)
        if expr.value == "call":
            return self._call(expr.children[0].value, expr.children[1:])
        if expr.value == "tuple":
            raise TraceError("Werte in runden Klammern mit Komma gibt es im Struktogramm nicht; Reihungen schreibst du `[1, 2, 3]`.", self.line)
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

    def _call(self, name: str, arguments) -> Fraction:
        """Wertet einen Funktionsaufruf aus; Struktogramme kennen nur `länge`/`laenge`.

        Mehr Funktionen gibt es bewusst nicht: Struktogramme im Unterricht rechnen mit den
        Grundrechenarten, und `länge` braucht man für Schleifen über Reihungen.

        Args:
            name: Funktionsname wie geschrieben.
            arguments: Argumentknoten.

        Returns:
            Die Länge der Reihung bzw. des Texts.

        Raises:
            TraceError: Unbekannte Funktion, falsche Argumentzahl oder Wert ohne Länge.
        """
        if name.lower() not in ("länge", "laenge"):
            raise TraceError(f"Die Funktion `{name}` kennt die Belegungstabelle nicht (nur `länge`).", self.line)
        if len(arguments) != 1 or arguments[0].value == "=":
            raise TraceError("`länge` braucht genau einen Wert, etwa `länge(d)`.", self.line)
        value = self._value(arguments[0])
        if not isinstance(value, (list, str)):
            raise TraceError(f"`länge` braucht eine Reihung oder einen Text, nicht {show_value(value)}.", self.line)
        return Fraction(len(value))

    # --- Anweisungen -----------------------------------------------------------
    def _record(self, name: str, value) -> None:
        """Hängt eine Protokollzeile an; eine neue Variable wird eine neue Spalte.

        Args:
            name: Geänderte Variable (oder `RETURN_COLUMN`).
            value: Neuer Wert.

        Raises:
            TraceError: Mehr als `MAX_STEPS` Zeilen (sonst würde eine Endlosschleife die
                Tabelle beliebig lang machen).
        """
        if len(self.trace.steps) >= MAX_STEPS:
            raise TraceError(f"Mehr als {MAX_STEPS} Schritte; läuft eine Schleife endlos?", self.line)
        if name not in self.trace.columns:
            self.trace.columns.append(name)
        self.trace.steps.append((name, value))

    def _assign(self, name: str, value) -> None:
        """Setzt eine Variable und protokolliert die Zuweisung.

        Args:
            name: Variablenname.
            value: Neuer Wert.
        """
        self.values[name] = value
        self._record(name, value)

    def _block(self, elements) -> None:
        """Führt eine Folge von Elementen aus und merkt sich die aktuelle Zeile für Meldungen.

        Args:
            elements: Liste aus `Statement`, `Branch`, `Switch`, `Loop`.
        """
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
        """Wertet eine Bedingung aus, die wahr oder falsch sein muss.

        Zahlen gelten nicht als Wahrheitswert, damit ein Tippfehler wie `wenn a` statt
        `wenn a > 0` auffällt statt still weiterzurechnen.

        Args:
            text: Bedingung.

        Raises:
            TraceError: Ergebnis ist kein Wahrheitswert.
        """
        value = self.evaluate(text)
        if not isinstance(value, bool):
            raise TraceError(f"`{text.strip()}` ist keine Bedingung (wahr/falsch).", self.line)
        return value

    def _statement(self, element: Statement) -> None:
        """Führt eine Anweisung aus: Zuweisung (auch in ein Reihungsfeld) oder Rückgabe.

        Andere Anweisungen (etwa `Ausgabe x`) haben keinen Platz in der Belegungstabelle und
        werden gemeldet, statt still übersprungen. Ein Reihungsfeld wird auf einer Kopie
        geändert, damit frühere Protokollzeilen ihren alten Wert behalten.

        Args:
            element: Anweisung aus dem Struktogramm.

        Raises:
            TraceError: Keine Zuweisung oder Feld außerhalb der Reihung.
            _Return: Bei `rückgabe`, um den Ablauf sofort zu beenden.
        """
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
        """Führt den ersten `fall` aus, dessen Wert gleich dem Ausdruck ist, sonst `sonst`.

        Args:
            element: Auswahl aus dem Struktogramm.
        """
        value = self.evaluate(element.expression.text)
        for case in element.cases:
            if self.evaluate(case.value.text) == value:
                self._block(case.body)
                return
        self._block(element.default or [])

    def _loop(self, element: Loop) -> None:
        """Führt eine Schleife aus.

        Formen: Fußschleife (`wiederhole` … `bis B`), Zählschleife `für i von A bis E`
        (optional `mit Schrittweite S`, auch negativ), `für alle x aus d`, `wiederhole N-mal`,
        `solange B`. Bei der Zählschleife zählt die Laufvariable vom zuletzt gesetzten Wert
        weiter, damit eine Änderung im Rumpf wirkt wie in echtem Code. Schleifen ohne
        Zuweisung schützt `_guard`, sonst `MAX_STEPS`.

        Args:
            element: Schleife aus dem Struktogramm.

        Raises:
            TraceError: Unbekannte Schleifenform, Schrittweite 0 oder kein Ende.
        """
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
        """Zählt Schleifendurchläufe und bricht nach `MAX_STEPS * 10` ab.

        Nötig für Schleifen, die nichts zuweisen: Die Schrittgrenze in `_record` greift dort
        nie, und der Ablauf würde sonst hängen.

        Raises:
            TraceError: Zu viele Durchläufe.
        """
        self.spins += 1
        if self.spins > MAX_STEPS * 10:
            raise TraceError(f"Die Schleife endet nicht; nach {MAX_STEPS * 10} Durchläufen abgebrochen.", self.line)


def parse_start(text: str) -> dict[str, object]:
    """Liest die Startbelegung aus `start="a=3, d=[1, 2]"`.

    Die Reihenfolge bleibt erhalten (sie bestimmt die Spalten). Werte sind Ausdrücke
    ohne Variablen, ausgewertet mit einem leeren Interpreter.

    Args:
        text: Wert der Option `start`.

    Raises:
        TraceError: Teil ohne `=` oder ohne Namen, oder ungültiger Ausdruck.

    Example:
        >>> {name: show_value(value) for name, value in parse_start('a=3, d=[1, 2]').items()}
        {'a': '3', 'd': '[1, 2]'}
    """
    reader = Interpreter({})
    values: dict[str, object] = {}
    for part in _split_items(text):
        name, equals, raw = part.partition("=")
        if not equals or not name.strip():
            raise TraceError(f"`{part}` ist keine Startbelegung wie `a=3`.")
        values[name.strip()] = reader.evaluate(raw)
    return values


def signature_parameters(signature: str) -> list[str]:
    """Parameternamen aus einer Struktogramm-Signatur, ohne Typen.

    Args:
        signature: Kopfzeile wie `ggt(a: Ganzzahl, b: Ganzzahl): Ganzzahl`.

    Example:
        >>> signature_parameters('ggt(a: Ganzzahl, b: Ganzzahl): Ganzzahl')
        ['a', 'b']
    """
    inner = signature.partition("(")[2].rpartition(")")[0]
    return [part.partition(":")[0].strip() for part in _split_items(inner) if part.partition(":")[0].strip()]

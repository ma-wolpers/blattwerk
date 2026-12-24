"""Ausdrucksparser für `:::termtree`, `:::logicgates`, Struktogramme und Konstruktionen (Präzedenzklettern, ohne `eval`).

Welche Operatoren gelten, legt der Aufrufer in einer Tabelle fest. Alle Nutzer teilen
sich damit Klammern, Vorrang und Fehlerbehandlung. Mit `Grammar.calls` kommen Aufrufe
`name(a, b)` und Tupel `(x, y)` hinzu, mit `Grammar.keywords` benannte Argumente
`name(a, b=2)`; beides ist standardmäßig aus, damit Sprachen ohne Aufrufe (Terme,
Logik) Kommas und `=` weiter als Fehler bzw. Operator lesen.

Knoten der Erweiterung:
* Aufruf: ``Expr("call", (Expr(name), arg1, …))``,
* benanntes Argument darin: ``Expr("=", (Expr(name), wert))``,
* Tupel: ``Expr("tuple", (x, y, …))`` (mindestens zwei Glieder; ``(x)`` bleibt ``x``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass


class ExpressionError(ValueError):
    """Der Ausdruck ist nicht wohlgeformt; die Meldung ist für Lehrkräfte formuliert."""


@dataclass(frozen=True)
class Expr:
    """Ausdrucksknoten: Blatt mit `children == ()`, sonst Operator `value` und seine Operanden."""

    value: str
    children: tuple = ()

    @property
    def is_leaf(self) -> bool:
        """Blatt: Zahl oder Variable."""
        return not self.children


@dataclass(frozen=True)
class Grammar:
    """Operatoren einer Ausdruckssprache.

    Attributes:
        levels: Binäre Operatoren je Vorrangstufe, schwächste zuerst: `(operatoren, rechtsassoziativ)`.
        prefix: Einstellige Operatoren davor.
        aliases: Schreibvarianten auf ihren Hauptnamen, z. B. `:` auf `/`.
        atom: Regex für ein Blatt.
        calls: Ein Name direkt vor ``(`` ist ein Aufruf; ``(a, b)`` ist ein Tupel.
        keywords: In Aufrufen ist ``name=wert`` ein benanntes Argument (nur mit `calls`).
    """

    levels: tuple[tuple[tuple[str, ...], bool], ...]
    prefix: tuple[str, ...]
    aliases: dict[str, str]
    atom: str
    calls: bool = False
    keywords: bool = False


def _tokens(text: str, grammar: Grammar) -> list[str]:
    """Zerlegt den Text; Wortoperatoren dürfen nicht in Namen hineinschneiden."""
    words = [op for ops, _right in grammar.levels for op in ops] + list(grammar.prefix) + list(grammar.aliases)
    words += [","] if grammar.calls else []
    words += ["="] if grammar.keywords else []
    symbols = sorted({re.escape(word) for word in words if not word.isalpha()}, key=len, reverse=True)
    pattern = re.compile("|".join([grammar.atom, r"[()]"] + symbols))
    tokens: list[str] = []
    position = 0
    while position < len(text):
        if text[position].isspace():
            position += 1
            continue
        match = pattern.match(text, position)
        if not match or not match.group(0):
            raise ExpressionError(f"Unerwartetes Zeichen `{text[position]}`.")
        tokens.append(grammar.aliases.get(match.group(0).lower(), match.group(0)))
        position = match.end()
    return tokens


class TokenCursor:
    """Lesezeiger über eine Tokenliste; gemeinsame Basis der Parser in `diagram_expression`
    (Ausdrücke) und `diagram_syntax` (EBNF-Regeln).

    Attributes:
        tokens: Die Token in Lesereihenfolge.
        pos: Index des nächsten ungelesenen Tokens; Parser rücken ihn selbst vor.
    """

    def __init__(self, tokens: list[str]):
        """Beginnt vor dem ersten Token."""
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> str | None:
        """Nächstes Token, ohne es zu verbrauchen; `None` am Ende."""
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None


class _Parser(TokenCursor):
    """Präzedenzklettern über die Token."""

    def __init__(self, tokens: list[str], grammar: Grammar):
        """Merkt sich Token und Grammatik."""
        super().__init__(tokens)
        self.grammar = grammar

    def _normalized(self) -> str | None:
        """Nächstes Token in Kleinschreibung (für Wortoperatoren)."""
        token = self.peek()
        return token.lower() if token is not None else None

    def binary(self, level: int) -> Expr:
        """Liest Stufe `level` und alles, was stärker bindet."""
        if level == len(self.grammar.levels):
            return self.prefix()
        operators, right = self.grammar.levels[level]
        left = self.binary(level + 1)
        while self._normalized() in operators:
            operator = self._normalized()
            self.pos += 1
            other = self.binary(level if right else level + 1)
            left = Expr(operator, (left, other))
        return left

    def prefix(self) -> Expr:
        """Einstelliger Operator oder Atom."""
        if self._normalized() in self.grammar.prefix:
            operator = self._normalized()
            self.pos += 1
            return Expr(operator, (self.prefix(),))
        return self.atom()

    def atom(self) -> Expr:
        """Klammerausdruck, Tupel, Aufruf oder Blatt."""
        token = self.peek()
        if token is None:
            raise ExpressionError("Der Ausdruck endet zu früh.")
        self.pos += 1
        if token == "(":
            items = self._items(keywords=False)
            return items[0] if len(items) == 1 else Expr("tuple", tuple(items))
        if token in (")", ",", "=") or token.lower() in {op for ops, _right in self.grammar.levels for op in ops}:
            raise ExpressionError(f"An dieser Stelle passt `{token}` nicht.")
        if self.grammar.calls and token[0].isalpha() and self.peek() == "(":
            self.pos += 1
            return Expr("call", (Expr(token), *self._items(keywords=self.grammar.keywords, empty=True)))
        return Expr(token)

    def _items(self, *, keywords: bool, empty: bool = False) -> list[Expr]:
        """Liest Glieder bis zur schließenden Klammer, getrennt durch Kommas (nur mit `calls`).

        Args:
            keywords: Ob ``name=wert`` als benanntes Argument gilt (Aufrufe mit `Grammar.keywords`).
            empty: Ob ``()`` ohne Glied erlaubt ist (Aufruf ohne Argumente).

        Returns:
            Die Glieder; benannte Argumente als ``Expr("=", (Expr(name), wert))``.

        Raises:
            ExpressionError: Fehlende Klammer, leeres Glied oder Komma ohne `calls`.
        """
        items: list[Expr] = []
        if empty and self.peek() == ")":
            self.pos += 1
            return items
        while True:
            name = self.peek()
            if keywords and name and name[0].isalpha() and self.pos + 1 < len(self.tokens) and self.tokens[self.pos + 1] == "=":
                self.pos += 2
                items.append(Expr("=", (Expr(name), self.binary(0))))
            else:
                items.append(self.binary(0))
            if self.peek() == "," and self.grammar.calls:
                self.pos += 1
                continue
            if self.peek() != ")":
                raise ExpressionError("Es fehlt eine schließende Klammer.")
            self.pos += 1
            return items


def parse_expression(text: str, grammar: Grammar) -> Expr:
    """Parst einen Ausdruck.

    Args:
        text: Ausdruck, z. B. `(3+4)*2`.
        grammar: Operatoren der Sprache.

    Returns:
        Wurzel des Ausdrucksbaums.

    Raises:
        ExpressionError: bei falscher Klammerung oder unerwarteten Zeichen.
    """
    parser = _Parser(_tokens(text, grammar), grammar)
    result = parser.binary(0)
    if parser.peek() is not None:
        raise ExpressionError(f"Unerwartetes `{parser.peek()}` am Ende.")
    return result

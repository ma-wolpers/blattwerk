"""Gemeinsames Modell der schriftlichen Rechenblöcke (`:::longdivision`, `:::longmultiplication`).

Eine Zeile im Block ist eine Aufgabe wie ``433 : 4`` oder ``23,4 · 12``, optional mit
``= Ergebnis`` (wird gegen die Rechnung geprüft). Ziffern, die im Arbeitsblatt fehlen sollen,
stehen in ``%{…}`` (``4%{3}2 : 6``), ein ``%`` am Zeilenanfang lässt die ganze Rechnung offen.

Die Rechenblöcke bauen aus einer Aufgabe ein `Scheme`: Zeichen in Kästchen (`Glyph`, eine
Zelle je Zeichen wie im Rechenheft), Striche unter Zeilen (`Rule`) und senkrechte Pfeile
(`Arrow`). Lücken, Farben und Zeichnen sind für beide Rechenarten gleich und arbeiten nur auf
diesem Modell (`diagram_written_gaps`, `diagram_written_render`).

Rollen (`Glyph.part`), nach denen sich die Lückenstufen richten:

* ``task``   -- Aufgabe: Operanden, ``:``, ``·``, ``=``; nur mit ``%{…}`` offen.
* ``result`` -- Ergebnis samt Komma, ``R`` und Rest bzw. ``…``.
* ``step``   -- Zwischenrechnung: Produkte, Differenzen, Minuszeichen, Teilprodukte.
* ``ghost``  -- gedachte Nullen (und ihr Komma), die die Division mit Komma anhängt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from fractions import Fraction

from .answer_line_markers import parse_answer_line_visibility
from .diagram_text import ParseIssue, iter_source_lines

MAX_DIGITS = 12
"""Längste erlaubte Zahl; längere Aufgaben wären auf A4 nicht mehr lesbar (Validator `…009`)."""

PARTS = ("task", "result", "step", "ghost")
_NUMBER_RE = re.compile(r"^(\d+)(?:[.,](\d+))?$")
_REMAINDER_RE = re.compile(r"^(.*?)\s*R\s*(.+)$")


@dataclass(frozen=True)
class Number:
    """Eine Zahl der Aufgabe als Ziffernfolge mit Nachkommastellen und Lückenmarken.

    Attributes:
        digits: Alle Ziffern ohne Komma, z. B. ``"2345"`` für ``23,45``.
        places: Zahl der Nachkommastellen (``2`` für ``23,45``).
        hidden: Je Ziffer, ob sie per ``%{…}`` im Arbeitsblatt fehlt.
    """

    digits: str
    places: int
    hidden: tuple[bool, ...]

    @property
    def value(self) -> Fraction:
        """Exakter Wert, z. B. ``Fraction(469, 20)`` für ``23,45``."""
        return Fraction(int(self.digits), 10**self.places)

    @property
    def integer_count(self) -> int:
        """Zahl der Ziffern vor dem Komma."""
        return len(self.digits) - self.places

    def with_digits(self, digits: str) -> Number:
        """Gleiche Zahl mit anderen Ziffern (zum Durchprobieren von Lücken)."""
        return replace(self, digits=digits)


@dataclass(frozen=True)
class Task:
    """Eine Aufgabenzeile: zwei Operanden, optional angegebenes Ergebnis (+ Rest)."""

    line: int
    text: str
    show: str
    left: Number
    right: Number
    given: Number | None = None
    given_remainder: Number | None = None

    @property
    def operand_gaps(self) -> int:
        """Zahl der ``%{…}``-Lücken in beiden Operanden."""
        return sum(self.left.hidden) + sum(self.right.hidden)


@dataclass(frozen=True)
class Glyph:
    """Ein Zeichen in einem Kästchen.

    Attributes:
        row: Zeile im Schema (0 = Aufgabe).
        col: Spalte im Schema (0 = linkes Kästchen).
        text: Zeichen; ``","`` sitzt unten rechts im Kästchen seiner Ziffer.
        part: Rolle aus `PARTS`, steuert die Lückenstufen.
        step: Farbgruppe (0-basiert) oder ``None`` ohne Tönung.
        gap: Per ``%{…}`` vom Autor als Lücke markiert.
    """

    row: int
    col: int
    text: str
    part: str
    step: int | None = None
    gap: bool = False

    @property
    def is_digit(self) -> bool:
        """Ob das Zeichen eine Ziffer ist (nur Ziffern kommen für ``gaps=digits`` infrage)."""
        return self.text.isdigit()

    @property
    def is_comma(self) -> bool:
        """Kommas teilen sich das Kästchen ihrer Ziffer und folgen deren Sichtbarkeit."""
        return self.text == ","


@dataclass(frozen=True)
class Rule:
    """Strich unter Zeile `row` über die Kästchen `col_from` bis `col_to` (einschließlich)."""

    row: int
    col_from: int
    col_to: int
    part: str


@dataclass(frozen=True)
class Arrow:
    """Senkrechter Pfeil in Spalte `col` von Zeile `row_from` hinunter zu Zeile `row_to`."""

    col: int
    row_from: int
    row_to: int
    step: int


@dataclass(frozen=True)
class Scheme:
    """Fertig angeordnete Rechnung; Spalten beginnen bei 0 (`normalized`).

    Attributes:
        glyphs: Alle Zeichen.
        rules: Striche.
        arrows: Pfeile (Runterholen bzw. Ziffer zum Teilprodukt).
        open_end: Division mit Komma ging nach `places` Stellen nicht auf (``…`` steht dahinter).
        value: Ergebnis, wie es im Schema steht (bei ``open_end`` abgeschnitten); der Validator
            vergleicht ein angegebenes ``= …`` damit, statt die Rechnung ein zweites Mal zu führen.
        remainder: Rest, wie er hinter ``R`` steht (sonst 0).
    """

    glyphs: tuple[Glyph, ...]
    rules: tuple[Rule, ...] = ()
    arrows: tuple[Arrow, ...] = ()
    open_end: bool = False
    value: Fraction = Fraction(0)
    remainder: Fraction = Fraction(0)

    @property
    def rows(self) -> int:
        """Zahl der Kästchenzeilen."""
        return 1 + max(glyph.row for glyph in self.glyphs)

    @property
    def cols(self) -> int:
        """Zahl der Kästchenspalten."""
        return 1 + max([glyph.col for glyph in self.glyphs] + [rule.col_to for rule in self.rules])

    def normalized(self) -> Scheme:
        """Verschiebt alles so, dass die linke Spalte 0 ist (Minuszeichen können links überstehen)."""
        shift = -min([glyph.col for glyph in self.glyphs] + [rule.col_from for rule in self.rules])
        if not shift:
            return self
        return replace(
            self,
            glyphs=tuple(replace(glyph, col=glyph.col + shift) for glyph in self.glyphs),
            rules=tuple(replace(rule, col_from=rule.col_from + shift, col_to=rule.col_to + shift) for rule in self.rules),
            arrows=tuple(replace(arrow, col=arrow.col + shift) for arrow in self.arrows),
        )


def number_glyphs(number: Number, row: int, first_col: int, part: str, step: int | None = None, comma: bool = True) -> list[Glyph]:
    """Kästchen einer Zahl ab `first_col`, Komma im Kästchen der letzten Ganzzahl-Ziffer.

    Args:
        number: Die Zahl samt Lückenmarken.
        row: Zeile im Schema.
        first_col: Spalte der ersten Ziffer.
        part: Rolle aller Kästchen.
        step: Farbgruppe aller Kästchen.
        comma: ``False`` unterdrückt das Komma (Teilprodukte stehen ohne Komma da).
    """
    glyphs = [Glyph(row, first_col + index, digit, part, step, number.hidden[index]) for index, digit in enumerate(number.digits)]
    if comma and number.places:
        last_whole = number.integer_count - 1
        glyphs.append(Glyph(row, first_col + last_whole, ",", part, step, number.hidden[last_whole]))
    return glyphs


def plain_number(value: int, places: int = 0, min_digits: int = 1) -> Number:
    """Berechnete Zahl ohne Lücken, mit führenden Nullen bis `min_digits` (``0,06`` braucht ``006``)."""
    digits = str(value).rjust(max(min_digits, places + 1), "0")
    return Number(digits, places, (False,) * len(digits))


def given_marks(task: Task, digits: str) -> tuple[bool, ...] | None:
    """Lückenmarken des angegebenen Ergebnisses (``= 1%{0}8``) für die gerechneten Ergebnisziffern.

    Args:
        task: Aufgabe mit angegebenem Ergebnis (oder ohne).
        digits: Gerechnete Ergebnisziffern ohne Komma, wie sie im Schema stehen.

    Returns:
        Je Ergebnisziffer, ob sie fehlt (rechtsbündig zugeordnet, führende Nullen zählen nicht);
        ``None`` ohne angegebenes Ergebnis oder wenn es Ziffer für Ziffer nicht passt.

    Example:
        >>> task = parse_tasks("234 · 12 = 2%{8}08", "·", "MU002", "")[0][0]
        >>> given_marks(task, "2808")
        (False, True, False, False)
    """
    if task.given is None or task.given.digits.lstrip("0") != digits.lstrip("0"):
        return None
    offset = len(task.given.digits) - len(digits)
    return tuple(task.given.hidden[index + offset] if index + offset >= 0 else False for index in range(len(digits)))


def _marked_chars(text: str, show: str) -> list[tuple[str, bool]]:
    """Zeichen mit Lückenmarke aus ``%{…}`` (Leerraum fällt weg), wie `diagram_placevalue_model._segments`."""
    parsed = parse_answer_line_visibility(text, default_show=show)
    return [(char, segment["show"] == "solution") for segment in parsed["segments"] for char in segment["text"] if not char.isspace()]


def _number(chars: list[tuple[str, bool]]) -> Number | None:
    """Liest eine Zahl wie ``23,45`` aus markierten Zeichen; ``None``, wenn es keine ist."""
    match = _NUMBER_RE.match("".join(char for char, _hidden in chars))
    if not match:
        return None
    digits = [(char, hidden) for char, hidden in chars if char.isdigit()]
    return Number("".join(char for char, _h in digits), len(match.group(2) or ""), tuple(hidden for _c, hidden in digits))


def _split(chars: list[tuple[str, bool]], separators: str) -> list[list[tuple[str, bool]]] | None:
    """Teilt an genau einem Rechenzeichen aus `separators`; ``None`` bei keinem oder mehreren."""
    positions = [index for index, (char, _hidden) in enumerate(chars) if char in separators]
    if len(positions) != 1:
        return None
    return [chars[: positions[0]], chars[positions[0] + 1 :]]


def parse_tasks(content, operators: str, code: str, example: str) -> tuple[list[Task], list[ParseIssue]]:
    """Liest die Aufgabenzeilen eines Blocks fehlertolerant.

    Args:
        content: Roher Blockinhalt.
        operators: Erlaubte Rechenzeichen, z. B. ``":/÷"`` oder ``"·*x×"``.
        code: Fehlercode für eine Zeile, die keine solche Aufgabe ist (``LD002``/``MU002``).
        example: Beispiel für die Fehlermeldung.

    Returns:
        Die lesbaren Aufgaben und je unlesbarer Zeile ein `ParseIssue`.
    """
    tasks: list[Task] = []
    issues: list[ParseIssue] = []
    for source in iter_source_lines(content):
        task = _parse_task(source.number, source.text, source.show, operators)
        if task is None:
            issues.append(ParseIssue(code, "error", source.number, f"`{source.text}` ist keine Aufgabe wie `{example}`."))
        else:
            tasks.append(task)
    return tasks, issues


def _parse_task(line: int, text: str, show: str, operators: str) -> Task | None:
    """Eine Aufgabenzeile ``a ∘ b`` oder ``a ∘ b = c`` (Division auch ``= c R r``).

    Marken werden mit ``both`` gelesen: Ein ``%`` am Zeilenanfang (`show`) lässt die Rechnung offen,
    nicht die Aufgabe; das entscheidet `diagram_written_render` über `Task.show`.
    """
    task_text, _sep, result_text = text.partition("=")
    halves = _split(_marked_chars(task_text, "both"), operators)
    if halves is None:
        return None
    left, right = (_number(half) for half in halves)
    if left is None or right is None:
        return None
    given = remainder = None
    if result_text.strip():
        match = _REMAINDER_RE.match(result_text.strip())
        result_part, remainder_part = (match.group(1), match.group(2)) if match else (result_text, "")
        given = _number(_marked_chars(result_part, "both"))
        remainder = _number(_marked_chars(remainder_part, "both")) if remainder_part else None
        if given is None or (remainder_part and remainder is None):
            return None
    return Task(line, text.strip(), show, left, right, given, remainder)

"""`:::longmultiplication`: schriftliche Multiplikation in deutscher Schulnotation, in Kästchen.

Ablauf wie im Unterricht: Der erste Faktor wird mit jeder Ziffer des zweiten Faktors
multipliziert, von der höchsten an. Jedes Teilprodukt endet genau unter seiner Ziffer, rückt
also je Zeile eine Stelle nach rechts. Unter einem Strich steht die Summe, das Ergebnis.

* Eine Null im zweiten Faktor bekommt eine volle Nullzeile (so viele Nullen, wie der erste
  Faktor Ziffern hat, Entscheidung der Lehrkraft); führende Nullen des zweiten Faktors
  (``0,3``) bekommen keine Zeile.
* Hat der zweite Faktor nur eine Ziffer (ohne führende Nullen), steht das Ergebnis direkt
  unter dem Strich, ohne Teilprodukt.
* Komma: Die Teilprodukte stehen ohne Komma, das Ergebnis bekommt so viele Nachkommastellen
  wie beide Faktoren zusammen (``0,2 · 0,3 = 0,06``, fehlende Stellen mit führenden Nullen).
* `colors` tönt Ziffer k des zweiten Faktors und ihr Teilprodukt gleich, `arrows` zeichnet
  einen Pfeil von der Ziffer hinunter zum Ende ihres Teilprodukts. Mit `arrows` rückt die
  Rechnung eine Zeile tiefer: Sonst hätte der Pfeil zum ersten Teilprodukt (direkt unter der
  Aufgabe) keinen Platz für seine Spitze (Entscheidung der Lehrkraft, 2026-12-24).

GRENZE: Überträge beim Addieren der Teilprodukte werden nicht als kleine Ziffern gezeichnet.
GRENZE: Deutsche Schulnotation, auch bei ``Sprache: pt-BR``.
"""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

from .diagram_text import option_flag
from .diagram_written_model import MAX_DIGITS, Arrow, Glyph, Rule, Scheme, Task, given_marks, number_glyphs, parse_tasks, plain_number
from .diagram_written_render import check_common, estimate_common, render_common

__all__ = ["build", "check", "estimate_weight", "parse", "render"]

OPERATORS = "·⋅*x×"
"""Erlaubte Malzeichen in der Quelle; gezeichnet wird immer ``·``."""


def parse(content):
    """Liest die Aufgaben (`MU002` für Zeilen, die keine Multiplikation sind)."""
    return parse_tasks(content, OPERATORS, "MU002", "234 · 12")


def _factor_glyphs(task: Task, first: int, multi: bool) -> list[Glyph]:
    """Aufgabenzeile ``a · b``; Ziffer k des zweiten Faktors bekommt bei mehreren Teilprodukten Farbgruppe k."""
    left, right = task.left, task.right
    glyphs = number_glyphs(left, 0, 0, "task") + [Glyph(0, len(left.digits), "·", "task")]
    for glyph in number_glyphs(right, 0, len(left.digits) + 1, "task"):
        index = glyph.col - len(left.digits) - 1
        step = index - first if multi and not glyph.is_comma and index >= first else None
        glyphs.append(replace(glyph, step=step))
    return glyphs


def build(task: Task, spaced: bool = False) -> Scheme | None:
    """Rechnet die Multiplikation aus und ordnet sie in Kästchen an.

    Args:
        task: Aufgabe ``a · b``, beide Faktoren dürfen ein Komma haben.
        spaced: Leerzeile zwischen Aufgabe und erstem Teilprodukt (Platz für die Pfeile).

    Returns:
        Das Schema oder ``None`` bei zu langen Zahlen.
    """
    left, right = task.left, task.right
    if max(len(left.digits), len(right.digits)) > MAX_DIGITS:
        return None
    base = int(left.digits)
    first = next((index for index, digit in enumerate(right.digits) if digit != "0"), len(right.digits) - 1)
    multi = len(right.digits) - first > 1
    end_col = len(left.digits) + len(right.digits)
    glyphs = _factor_glyphs(task, first, multi)
    arrows: list[Arrow] = []
    row = 2 if spaced and multi else 1
    if multi:
        for step, index in enumerate(range(first, len(right.digits))):
            digit = int(right.digits[index])
            text = str(base * digit) if digit else "0" * len(str(base))
            col = len(left.digits) + 1 + index
            glyphs += [Glyph(row, col - len(text) + 1 + offset, char, "step", step) for offset, char in enumerate(text)]
            arrows.append(Arrow(col, 0, row, step))
            row += 1
    total = base * int(right.digits)
    places = left.places + right.places
    result = plain_number(total, places)
    marks = given_marks(task, result.digits)
    if marks:
        result = replace(result, hidden=marks)
    glyphs += number_glyphs(result, row, end_col - len(result.digits) + 1, "result")
    rule = Rule(row - 1, min(glyph.col for glyph in glyphs), end_col, "step")
    return Scheme(tuple(glyphs), (rule,), tuple(arrows), False, Fraction(total, 10**places)).normalized()


def _builder(options):
    """Baut Schemata mit den Blockoptionen; mit `arrows` eine Leerzeile unter der Aufgabe."""
    spaced = option_flag(options, "arrows") is True
    return lambda task: build(task, spaced)


def render(options, content, include_solutions=False) -> str:
    """Rendert alle Multiplikationen des Blocks; nicht rechenbare Zeilen fallen weg."""
    options = options or {}
    tasks, _issues = parse(content)
    return render_common("longmultiplication", options, tasks, [_builder(options)(task) for task in tasks], include_solutions)


def check(collect, options, tasks) -> None:
    """Gemeinsame Prüfungen aus `check_common`.

    `MU005` angegebenes Ergebnis falsch (auch ein ``R …``), `MU006` Operandenlücken mehrdeutig,
    `MU008` `count` zu groß, `MU009` Zahl zu lang, `MU010` zu viele Operandenlücken zum Prüfen.
    Die Nummern entsprechen denen von `:::longdivision`; `MU003`/`MU004`/`MU007` gibt es nicht,
    weil ihre Fälle (durch 0, Divisor mit Komma, geht nicht auf) beim Multiplizieren nicht vorkommen.
    """
    codes = {"wrong": "MU005", "ambiguous": "MU006", "count": "MU008", "length": "MU009", "unchecked": "MU010"}
    check_common(collect, options, tasks, _builder(options), codes)


def estimate_weight(options, content) -> float:
    """Layoutgewicht aus der Höhe aller Kästchenzeilen."""
    options = options or {}
    tasks, _issues = parse(content)
    return estimate_common(options, [_builder(options)(task) for task in tasks])

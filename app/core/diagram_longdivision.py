"""`:::longdivision`: schriftliche Division in deutscher Schulnotation, Ziffer für Ziffer in Kästchen.

Ablauf wie im Unterricht (und im DorFuchs-Lied „Schriftliche Division“): Zuerst so weit nach
rechts gehen, bis der Divisor hineinpasst; dann je Schritt Dividieren, Multiplizieren,
Subtrahieren, nächste Ziffer herunterholen. Bleibt am Ende ein Rest, steht er als ``R 1``
(`result=remainder`) oder es geht mit Komma und angehängten Nullen weiter (`result=decimal`,
höchstens `places` Nachkommastellen, sonst ``…``). Die angehängten Nullen stehen grau als
„gedachte Nullen“ im Dividenden, damit der Pfeil beim Herunterholen einen Ursprung hat; ist
die Zwischenrechnung offen (`gaps=steps|all`), fehlen sie dort ganz (`shows_ghosts`).

Eine Null als Ergebnisziffer wird mit ``−0`` vollständig ausgeschrieben, auch am Anfang, wenn
die Ganzzahl kleiner als der Divisor ist (``3 : 4 = 0,75``): Die Frage „Wie oft passt der
Divisor hinein?“ hat dann die Antwort 0.

GRENZE: Ein Divisor mit Komma wird nicht umgeformt (`LD004`); das Komma vorher verschieben.
GRENZE: Deutsche Schulnotation, auch bei ``Sprache: pt-BR``.
"""

from __future__ import annotations

from fractions import Fraction

from .diagram_block_catalog import LONGDIVISION_DEFAULT_PLACES, LONGDIVISION_RESULT_MODES
from .diagram_text import option_choice, option_int
from .diagram_written_gaps import shows_ghosts
from .diagram_written_model import MAX_DIGITS, Arrow, Glyph, Rule, Scheme, Task, number_glyphs, parse_tasks, plain_number
from .diagram_written_render import check_common, estimate_common, render_common

__all__ = ["build", "check", "estimate_weight", "parse", "render"]



def parse(content):
    """Liest die Aufgaben (`LD002` für Zeilen, die keine Division sind)."""
    return parse_tasks(content, ":/÷", "LD002", "433 : 4")


def _decimal(options) -> bool:
    """Ob mit Komma statt Rest weitergerechnet wird (`result=decimal`)."""
    return option_choice(options, "result", LONGDIVISION_RESULT_MODES, "remainder") == "decimal"


def _start(digits: list[int], whole: int, divisor: int) -> tuple[int, int]:
    """Vorbereitung: kürzeste linke Ziffernfolge ≥ Divisor, höchstens die ganze Ganzzahl.

    Returns:
        (Spalte der letzten genommenen Ziffer, ihr Wert).
    """
    pos, current = 0, digits[0]
    while current < divisor and pos < max(whole, 1) - 1:
        pos += 1
        current = current * 10 + digits[pos]
    return pos, current


def build(task: Task, decimal: bool, places: int, ghosts: bool = True) -> Scheme | None:
    """Rechnet die Division aus und ordnet sie in Kästchen an.

    Args:
        task: Aufgabe; der Divisor muss eine ganze Zahl > 0 sein.
        decimal: Mit Komma weiterrechnen statt Rest.
        places: Höchstzahl der Nachkommastellen im Ergebnis bei `decimal`.
        ghosts: Gedachte Nullen (samt Komma und Pfeil) in den Dividenden schreiben.

    Returns:
        Das Schema oder ``None`` bei Divisor 0, Divisor mit Komma oder zu langen Zahlen.
    """
    dividend, divisor_number = task.left, task.right
    divisor = int(divisor_number.digits)
    if divisor_number.places or divisor == 0 or max(len(dividend.digits), len(divisor_number.digits)) > MAX_DIGITS:
        return None
    digits = [int(char) for char in dividend.digits]
    whole = dividend.integer_count
    pos, current = _start(digits, whole, divisor)
    glyphs = [replace_step(glyph, 0 if glyph.col <= pos and not glyph.is_comma else None) for glyph in number_glyphs(dividend, 0, 0, "task")]
    rules: list[Rule] = []
    arrows: list[Arrow] = []
    quotient: list[tuple[int, int]] = []
    current_text, row, step, ghost_count = str(current), 1, 0, 0
    while True:
        digit_q = current // divisor
        rest = current - digit_q * divisor
        quotient.append((pos, digit_q))
        product = str(digit_q * divisor)
        glyphs += [Glyph(row, pos - len(product) + 1 + i, char, "step", step) for i, char in enumerate(product)]
        glyphs.append(Glyph(row, pos - len(product), "−", "step", step))
        rules.append(Rule(row, min(pos - len(product), pos - len(current_text) + 1), pos, "step"))
        row += 1
        following = pos + 1
        decimals = sum(1 for col, _d in quotient if col >= whole)
        if following < len(digits):
            brought, ghost = digits[following], False
        elif rest and decimal and decimals < places:
            brought, ghost = 0, True
        else:
            rest_text = str(rest)
            glyphs += [Glyph(row, pos - len(rest_text) + 1 + i, char, "step", step) for i, char in enumerate(rest_text)]
            break
        rest_text = str(rest)
        glyphs += [Glyph(row, pos - len(rest_text) + 1 + i, char, "step", step) for i, char in enumerate(rest_text)]
        glyphs.append(Glyph(row, following, str(brought), "step", step + 1))
        if ghost and ghosts:
            ghost_count += 1
            glyphs.append(Glyph(0, following, "0", "ghost", step + 1))
            if ghost_count == 1 and not dividend.places:
                glyphs.append(Glyph(0, whole - 1, ",", "ghost"))
        if not ghost or ghosts:
            arrows.append(Arrow(following, 0, row, step + 1))
        current, current_text, pos, step, row = rest * 10 + brought, rest_text + str(brought), following, step + 1, row + 1
    open_end = bool(decimal and rest)
    glyphs += _task_tail(task, quotient, whole, len(digits) + ghost_count, open_end, rest, decimal)
    decimals = sum(1 for col, _d in quotient if col >= whole)
    value = Fraction(int("".join(str(d) for _c, d in quotient)), 10**decimals)
    remainder = Fraction(rest, 10**dividend.places) if not decimal else Fraction(0)
    return Scheme(tuple(glyphs), tuple(rules), tuple(arrows), open_end, value, remainder).normalized()


def replace_step(glyph: Glyph, step: int | None) -> Glyph:
    """Gleiche Glyphe mit anderer Farbgruppe (Startziffern des Dividenden gehören zu Schritt 0)."""
    return Glyph(glyph.row, glyph.col, glyph.text, glyph.part, step, glyph.gap)


def _task_tail(task: Task, quotient, whole: int, first_col: int, open_end: bool, rest: int, decimal: bool) -> list[Glyph]:
    """Rest der Aufgabenzeile: ``: Divisor = Ergebnis`` und ``R …`` bzw. ``…``.

    Ziffernlücken im angegebenen Ergebnis (``= 1%{0}8``) übertragen sich auf die
    Ergebnisziffern, wenn das angegebene Ergebnis zur Rechnung passt.
    """
    col = first_col
    glyphs = [Glyph(0, col, ":", "task")]
    glyphs += number_glyphs(task.right, 0, col + 1, "task")
    col += 1 + len(task.right.digits)
    glyphs.append(Glyph(0, col, "=", "task"))
    col += 1
    given_hidden = _given_hidden(task, quotient, whole)
    for index, (dividend_col, digit) in enumerate(quotient):
        hidden = given_hidden[index] if given_hidden else False
        glyphs.append(Glyph(0, col, str(digit), "result", index, hidden))
        if dividend_col == whole - 1 and index < len(quotient) - 1:
            glyphs.append(Glyph(0, col, ",", "result", index, hidden))
        col += 1
    if open_end:
        glyphs.append(Glyph(0, col, "…", "result"))
    elif rest and not decimal:
        remainder = plain_number(rest, task.left.places)
        glyphs.append(Glyph(0, col + 1, "R", "result"))
        glyphs += number_glyphs(remainder, 0, col + 2, "result")
    return glyphs


def _given_hidden(task: Task, quotient, whole: int) -> tuple[bool, ...] | None:
    """Lückenmarken des angegebenen Ergebnisses, wenn es Ziffer für Ziffer zur Rechnung passt."""
    if task.given is None or task.given.digits.lstrip("0") != "".join(str(d) for _c, d in quotient).lstrip("0"):
        return None
    offset = len(task.given.digits) - len(quotient)
    return tuple(task.given.hidden[index + offset] if index + offset >= 0 else False for index in range(len(quotient)))


def _builder(options):
    """Baut Schemata mit den Blockoptionen; gedachte Nullen nur bei sichtbarer Zwischenrechnung."""
    decimal, places = _decimal(options), option_int(options, "places", LONGDIVISION_DEFAULT_PLACES)
    return lambda task: build(task, decimal, places, shows_ghosts(options, task))


def render(options, content, include_solutions=False) -> str:
    """Rendert alle Divisionen des Blocks; nicht rechenbare Zeilen fallen weg."""
    options = options or {}
    tasks, _issues = parse(content)
    return render_common("longdivision", options, tasks, [_builder(options)(task) for task in tasks], include_solutions)


def check(collect, options, tasks) -> None:
    """Fachliche Prüfungen: `LD003` durch 0, `LD004` Divisor mit Komma, `LD007` geht nicht auf.

    Dazu die gemeinsamen aus `check_common`: `LD005` angegebenes Ergebnis falsch, `LD006`
    Operandenlücken mehrdeutig, `LD008` `count` zu groß, `LD009` Zahl zu lang, `LD010`
    zu viele Operandenlücken zum Prüfen.
    """
    build_task = _builder(options)
    places = option_int(options, "places", LONGDIVISION_DEFAULT_PLACES)
    for task in tasks:
        anchor = f":{task.line}"
        if task.right.places:
            collect.add("LD004", f"`{task.text}`: Der Divisor hat ein Komma. Verschiebe das Komma vorher in beiden Zahlen.", "error", "LD004" + anchor)
        elif not int(task.right.digits):
            collect.add("LD003", f"`{task.text}`: Durch 0 kann man nicht teilen.", "error", "LD003" + anchor)
        scheme = build_task(task)
        if scheme is not None and scheme.open_end:
            collect.add("LD007", f"`{task.text}` geht nach {places} Nachkommastellen nicht auf; das Ergebnis endet mit `…`.", "warning", "LD007" + anchor)
    codes = {"wrong": "LD005", "ambiguous": "LD006", "count": "LD008", "length": "LD009", "unchecked": "LD010"}
    check_common(collect, options, tasks, build_task, codes)


def estimate_weight(options, content) -> float:
    """Layoutgewicht aus der Höhe aller Kästchenzeilen."""
    options = options or {}
    tasks, _issues = parse(content)
    return estimate_common(options, [_builder(options)(task) for task in tasks])

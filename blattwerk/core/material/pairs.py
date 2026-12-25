"""Paare aus Aufgabe und Antwort: gemeinsame Quelle für Domino (und später Memory, Trimino).

Zwei Schreibweisen, auch gemischt in einem Dokument (Entscheidung 2026-12-14):

* **Zeilenform:** Ein Abschnitt *ohne* `--`-Zeile enthält ein Paar je
  nicht-leerer Zeile, `Aufgabe | Antwort`. Ein `|` innerhalb einer Formel
  (`$|x|$`, erkannt wie überall über `find_math_span_ranges`) zählt nicht als
  Trenner, ebenso `\\|` -- das wird zu einem wörtlichen `|`.
* **Blockform:** Ein Abschnitt *mit* einer Zeile `--` ist genau ein Paar: oben
  die Aufgabe, unten die Antwort, beide mehrzeilig und formatierbar.

Der Parser ist tolerant wie der Renderer: fehlerhafte Zeilen oder Blöcke
werden übersprungen und als `PairProblem` mit Zeilennummer gemeldet; die
Unterart macht daraus Diagnosen (`kind_domino.inspect`).
"""

from __future__ import annotations

from dataclasses import dataclass

from ..math_span_protection import find_math_span_ranges
from .model import Section

PAIR_SEPARATOR = "|"
ESCAPED_SEPARATOR = "\\|"
BLOCK_SEPARATOR = "--"


@dataclass(frozen=True)
class Pair:
    """Ein Paar aus Aufgabe und Antwort.

    Attributes:
        task: Quelltext der Aufgabe (Kurztext mit Formatierung und Formeln).
        answer: Quelltext der Antwort.
        line_number: Zeile im Gesamtdokument, an der das Paar beginnt.
    """

    task: str
    answer: str
    line_number: int


@dataclass(frozen=True)
class PairProblem:
    """Eine Zeile oder ein Block, aus dem kein Paar wurde."""

    message: str
    line_number: int


@dataclass(frozen=True)
class ParsedPairs:
    """Ergebnis von `parse_pairs`: gültige Paare in Quellreihenfolge und Probleme."""

    pairs: tuple[Pair, ...]
    problems: tuple[PairProblem, ...]


def parse_pairs(sections: tuple[Section, ...]) -> ParsedPairs:
    """Liest alle Paare aus den Abschnitten eines Material-Dokuments.

    Args:
        sections: Die nicht-leeren `---`-Abschnitte.

    Returns:
        Paare in Quellreihenfolge und die Probleme der übersprungenen
        Zeilen und Blöcke.
    """
    pairs: list[Pair] = []
    problems: list[PairProblem] = []
    for section in sections:
        lines = section.text.split("\n")
        if any(line.strip() == BLOCK_SEPARATOR for line in lines):
            _collect(_block_pair(lines, section.line_number), pairs, problems)
            continue
        for offset, line in enumerate(lines):
            if line.strip():
                _collect(_line_pair(line, section.line_number + offset), pairs, problems)
    return ParsedPairs(tuple(pairs), tuple(problems))


def _collect(result: Pair | PairProblem, pairs: list[Pair], problems: list[PairProblem]) -> None:
    """Hängt ein Ergebnis an die passende Liste an."""
    (pairs if isinstance(result, Pair) else problems).append(result)


def _block_pair(lines: list[str], line_number: int) -> Pair | PairProblem:
    """Ein Paar in Blockform: genau eine `--`-Zeile, darüber Aufgabe, darunter Antwort."""
    separators = [index for index, line in enumerate(lines) if line.strip() == BLOCK_SEPARATOR]
    if len(separators) > 1:
        return PairProblem(
            f"Ein Paar-Block hat {len(separators)} Zeilen `{BLOCK_SEPARATOR}` -- erlaubt ist genau eine "
            "(oben die Aufgabe, unten die Antwort).",
            line_number + separators[1],
        )
    split = separators[0]
    task = "\n".join(lines[:split]).strip()
    answer = "\n".join(lines[split + 1 :]).strip()
    if not task or not answer:
        missing = "die Aufgabe (über" if not task else "die Antwort (unter"
        return PairProblem(f"Im Paar-Block fehlt {missing} der Zeile `{BLOCK_SEPARATOR}`).", line_number + split)
    return Pair(task=task, answer=answer, line_number=line_number)


def _line_pair(line: str, line_number: int) -> Pair | PairProblem:
    """Ein Paar in Zeilenform `Aufgabe | Antwort`; `|` in Formeln und `\\|` trennen nicht."""
    positions = separator_positions(line)
    if len(positions) != 1:
        if positions:
            detail = f"hat {len(positions)} Trenner `{PAIR_SEPARATOR}`; ein wörtliches `{PAIR_SEPARATOR}` als `{ESCAPED_SEPARATOR}` schreiben"
        else:
            detail = f"hat keinen Trenner `{PAIR_SEPARATOR}`"
        return PairProblem(
            f"Die Zeile {detail}. Ein Paar steht als `Aufgabe {PAIR_SEPARATOR} Antwort` in einer Zeile "
            f"oder als eigener Abschnitt mit einer Zeile `{BLOCK_SEPARATOR}`.",
            line_number,
        )
    task = unescape_separator(line[: positions[0]].strip())
    answer = unescape_separator(line[positions[0] + 1 :].strip())
    if not task or not answer:
        side = "links (Aufgabe)" if not task else "rechts (Antwort)"
        return PairProblem(f"Im Paar fehlt der Text {side} vom `{PAIR_SEPARATOR}`.", line_number)
    return Pair(task=task, answer=answer, line_number=line_number)


def _outside_math(index: int, ranges: list[tuple[int, int]]) -> bool:
    """Ob `index` außerhalb aller Formelbereiche liegt."""
    return not any(start <= index < end for start, end in ranges)


def separator_positions(line: str) -> list[int]:
    """Positionen der Paar-Trenner einer Zeile: `|` außerhalb von Formeln, nicht als `\\|`."""
    ranges = find_math_span_ranges(line)
    return [
        index
        for index, char in enumerate(line)
        if char == PAIR_SEPARATOR and (index == 0 or line[index - 1] != "\\") and _outside_math(index, ranges)
    ]


def unescape_separator(text: str) -> str:
    """Macht `\\|` außerhalb von Formeln zu `|`; in Formeln bleibt `\\|` LaTeX (Doppelstrich)."""
    ranges = find_math_span_ranges(text)
    parts: list[str] = []
    index = 0
    while index < len(text):
        if text.startswith(ESCAPED_SEPARATOR, index) and _outside_math(index, ranges):
            parts.append(PAIR_SEPARATOR)
            index += len(ESCAPED_SEPARATOR)
            continue
        parts.append(text[index])
        index += 1
    return "".join(parts)

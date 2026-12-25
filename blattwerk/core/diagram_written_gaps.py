"""Lücken der schriftlichen Rechenblöcke: was im Arbeitsblatt fehlt und ob es eindeutig lösbar ist.

Lückenstufen (`gaps`):

* ``none``   -- nur die ``%{…}``-Lücken des Autors.
* ``result`` -- dazu das ganze Ergebnis (samt Komma, ``R`` und Rest).
* ``steps``  -- dazu die Zwischenrechnung. Gedachte Nullen gibt es dann gar nicht
  (`shows_ghosts`), sonst verrieten Leerkästchen die Zahl der Nachkommastellen.
* ``all``    -- nur die Aufgabe bleibt. Ein ``%`` am Zeilenanfang wirkt genauso für eine Zeile.
* ``digits`` -- `count` einzelne Ziffern aus Ergebnis und Zwischenrechnung, fest gewählt über
  ``random.Random(f"{seed}:{aufgabe}")``. Die Operanden bleiben stehen, deshalb lässt sich
  jede dieser Lücken eindeutig nachrechnen.

Kommas fehlen nie mit ihrer Ziffer: Ohne Option steht das Komma im Ergebnis immer da, mit
``comma=gap`` fehlt es dort immer und ohne Markierung (Entscheidung der Lehrkraft,
2026-12-24: Die Kommasetzung ist dann selbst die Aufgabe).

``%{…}`` in den Operanden kann mehrdeutig sein (``%{1}2 : 3`` hat viele Lösungen).
`ambiguity` probiert alle Belegungen durch und zählt, wie viele zum Sichtbaren passen.
"""

from __future__ import annotations

import itertools
import random
from dataclasses import dataclass, replace
from typing import Callable

from .diagram_block_catalog import WRITTEN_COMMA_MODES, WRITTEN_DEFAULT_COUNT, WRITTEN_GAP_MODES
from .diagram_text import option_choice, option_int
from .diagram_written_model import Glyph, Number, Scheme, Task

STRUCTURE_HIDING = ("steps", "all")
MAX_CHECKED_GAPS = 4
"""Mehr Operandenlücken werden nicht durchprobiert (10⁴ Schemata sind die Obergrenze fürs Prüfen)."""


@dataclass(frozen=True)
class Hidden:
    """Was im Arbeitsblatt fehlt.

    Attributes:
        cells: Einzelne Kästchen als ``(row, col, part)`` (Autor- und Ziffernlücken).
        parts: Ganz versteckte Rollen (``result``, ``step``, ``ghost``).
        comma_gap: Kommas im Ergebnis fehlen (``comma=gap``).
    """

    cells: frozenset[tuple[int, int, str]]
    parts: frozenset[str]
    comma_gap: bool = False

    def hides(self, glyph: Glyph) -> bool:
        """Ob `glyph` im Arbeitsblatt fehlt; ein Komma folgt nie seiner Ziffer."""
        if glyph.part in self.parts:
            return True
        if glyph.is_comma:
            return self.comma_gap and glyph.part == "result"
        return (glyph.row, glyph.col, glyph.part) in self.cells


def task_mode(options, task: Task) -> str:
    """Lückenstufe einer Aufgabe; ``%`` am Zeilenanfang erzwingt ``all``."""
    return "all" if task.show == "solution" else option_choice(options, "gaps", WRITTEN_GAP_MODES, "none")


def shows_ghosts(options, task: Task) -> bool:
    """Ob gedachte Nullen im Dividenden stehen: nur, wenn die Zwischenrechnung sichtbar ist."""
    return task_mode(options, task) not in STRUCTURE_HIDING


def digit_candidates(scheme: Scheme) -> list[tuple[int, int, str]]:
    """Ziffernkästchen, die ``gaps=digits`` wählen darf: Ergebnis und Zwischenrechnung."""
    return sorted({(g.row, g.col, g.part) for g in scheme.glyphs if g.part in ("result", "step") and g.is_digit})


def hidden_for(options, task: Task, scheme: Scheme) -> Hidden:
    """Lücken einer Aufgabe nach `gaps`, `count`, `seed` und `comma`."""
    mode = task_mode(options, task)
    cells = {(g.row, g.col, g.part) for g in scheme.glyphs if g.gap and not g.is_comma}
    parts = set()
    if mode in ("result", "all"):
        parts.add("result")
    if mode in STRUCTURE_HIDING:
        parts |= {"step", "ghost"}
    if mode == "digits":
        candidates = digit_candidates(scheme)
        count = option_int(options, "count", WRITTEN_DEFAULT_COUNT)
        cells |= set(random.Random(f"{option_int(options, 'seed', 0)}:{task.text}").sample(candidates, min(count, len(candidates))))
    comma_gap = option_choice(options, "comma", WRITTEN_COMMA_MODES, "show") == "gap"
    return Hidden(frozenset(cells), frozenset(parts), comma_gap)


def _visible(scheme: Scheme, hidden: Hidden) -> tuple[frozenset, frozenset]:
    """Was man im Arbeitsblatt sieht: sichtbare Zeichen und die Lage aller Kästchen (Rahmen verraten sie)."""
    shown = frozenset((g.row, g.col, g.text) for g in scheme.glyphs if not hidden.hides(g))
    shape = frozenset((g.row, g.col) for g in scheme.glyphs if not g.is_comma and g.part not in hidden.parts)
    return shown, shape


def _variants(number: Number) -> list[Number]:
    """Alle Belegungen der ``%{…}``-Ziffern einer Zahl; keine führende Null vor weiteren Ganzzahl-Ziffern."""
    slots = [index for index, hidden in enumerate(number.hidden) if hidden]
    variants = []
    for combo in itertools.product("0123456789", repeat=len(slots)):
        digits = list(number.digits)
        for slot, digit in zip(slots, combo):
            digits[slot] = digit
        if digits[0] == "0" and number.integer_count > 1:
            continue
        variants.append(number.with_digits("".join(digits)))
    return variants


def ambiguity(options, task: Task, build: Callable[[Task], Scheme | None]) -> int | None:
    """Zahl der Operanden-Belegungen, die zum Sichtbaren passen (1 = eindeutig).

    Args:
        options: Blockoptionen (bestimmen die Lücken).
        task: Aufgabe mit ``%{…}`` in den Operanden.
        build: Baut das Schema einer Aufgabe wie der Block selbst.

    Returns:
        Die Anzahl passender Belegungen, ``None`` ohne Operandenlücken, ohne Schema oder mit
        mehr als `MAX_CHECKED_GAPS` Lücken (dann prüft der Validator nicht).
    """
    original = build(task)
    if not task.operand_gaps or task.operand_gaps > MAX_CHECKED_GAPS or original is None:
        return None
    hidden = hidden_for(options, task, original)
    target = _visible(original, hidden)
    matches = 0
    for left in _variants(task.left):
        for right in _variants(task.right):
            scheme = build(replace(task, left=left, right=right))
            matches += scheme is not None and _visible(scheme, hidden) == target
    return matches

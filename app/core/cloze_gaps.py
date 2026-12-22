"""Einzige Regel für Lücken `{{…}}` im Lückentext (`:::cloze`).

Validator (`blatt_validator_answers`), Renderer (`blatt_kern_answer_choice`) und
Layoutschätzung (`blatt_kern_layout_estimate`) lesen Lücken nur über dieses Modul.

Eine Lücke darf Formeln enthalten: `{{$\\frac{6}{10}$}}`. Innerhalb von `$…$` bzw.
`$$…$$` sind geschweifte Klammern Teil der Formel und schließen die Lücke nicht.
Außerhalb von Formeln sind `{` und `}` in einer Lücke nicht erlaubt (sonst wäre
`{{a}} {{b}}` mehrdeutig); der Validator meldet das als `AN046`.
"""

from __future__ import annotations

import re

_FORMULA = r"\$\$[^\n]+?\$\$|\$[^$\n]+?\$"
CLOZE_GAP_PATTERN = re.compile(r"\{\{\s*((?:" + _FORMULA + r"|[^{}\n])+?)\s*\}\}")
"""Erkennt eine Lücke; Gruppe 1 ist das Lösungswort ohne Rand-Leerzeichen.

Example:
    >>> [m.group(1) for m in CLOZE_GAP_PATTERN.finditer("{{Haus}} und {{$\\\\frac{6}{10}$}}")]
    ['Haus', '$\\\\frac{6}{10}$']
"""

_FORMULA_RE = re.compile(_FORMULA)
_COMMAND_RE = re.compile(r"\\[A-Za-z]+")
_FORMULA_SYNTAX_RE = re.compile(r"[{}$^_\\]")


def find_cloze_gaps(text) -> list[re.Match]:
    """Alle Lücken eines Lückentexts in Schreibreihenfolge.

    Args:
        text: Roher Blockinhalt (``None`` gilt als leer).

    Returns:
        Treffer von `CLOZE_GAP_PATTERN`; ``group(0)`` ist die ganze Lücke samt Klammern.
    """
    return list(CLOZE_GAP_PATTERN.finditer(text or ""))


def strip_cloze_gaps(text) -> str:
    """Text ohne gültige Lücken; übrig gebliebene `{{`/`}}` sind nicht geschlossene Lücken (`AN046`)."""
    return CLOZE_GAP_PATTERN.sub("", text or "")


def visible_length(solution: str) -> int:
    """Ungefähre Zahl sichtbarer Zeichen des Lösungsworts, für die Lückenbreite.

    Formeln zählen ohne LaTeX-Befehle und Klammern: `$\\frac{6}{10}$` wird wie
    `610` gezählt, also ungefähr so breit, wie der gesetzte Bruch auf dem Blatt ist.

    Example:
        >>> visible_length("Haus"), visible_length("$\\\\frac{6}{10}$")
        (4, 3)
    """

    def formula_length(match: re.Match) -> str:
        inner = _FORMULA_SYNTAX_RE.sub("", _COMMAND_RE.sub("", match.group(0)))
        return "x" * len(inner.replace(" ", ""))

    return len(_FORMULA_RE.sub(formula_length, solution))

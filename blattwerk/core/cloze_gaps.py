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

from .answer_special_shared import split_distractor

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
    """Entfernt alle gültigen Lücken aus dem Text.

    Was danach noch an `{{` oder `}}` übrig ist, gehört zu einer nicht geschlossenen Lücke;
    der Validator meldet das als `AN046`.

    Args:
        text: Lückentext.

    Example:
        >>> strip_cloze_gaps('a {{b}} c {{d')
        'a  c {{d'
    """
    return CLOZE_GAP_PATTERN.sub("", text or "")


def split_cloze_distractors(text) -> tuple[str, list[str]]:
    """Trennt Wortbank-Ablenker (Zeilen `~ Wort`) vom Lückentext.

    Ein Ablenker steht nur in der Wortbank des Arbeitsblatts, nie im Text und nie in
    der Lösung. So lässt sich die letzte Lücke nicht mehr per Ausschluss füllen.
    Die Markierung selbst liest `answer_special_shared.split_distractor` (eine Regel
    für alle Antwortblöcke).

    Args:
        text: Roher Blockinhalt.

    Returns:
        ``(text_ohne_ablenkerzeilen, ablenker)`` in Schreibreihenfolge.

    Example:
        >>> split_cloze_distractors("Der {{Hund}} bellt.\\n~ Katze\\n~ Maus")
        ('Der {{Hund}} bellt.', ['Katze', 'Maus'])
    """
    kept: list[str] = []
    distractors: list[str] = []
    for line in (text or "").splitlines():
        word, is_distractor = split_distractor(line.strip())
        if is_distractor and word:
            distractors.append(word)
        else:
            kept.append(line)
    return "\n".join(kept), distractors


def visible_length(solution: str) -> int:
    """Ungefähre Zahl sichtbarer Zeichen des Lösungsworts, für die Lückenbreite.

    Formeln zählen ohne LaTeX-Befehle und Klammern: `$\\frac{6}{10}$` wird wie
    `610` gezählt, also ungefähr so breit, wie der gesetzte Bruch auf dem Blatt ist.

    Example:
        >>> visible_length("Haus"), visible_length("$\\\\frac{6}{10}$")
        (4, 3)
    """

    def formula_length(match: re.Match) -> str:
        """Ersatz für eine Formel: so viele Zeichen, wie sie sichtbar etwa breit ist.

        Befehle (`\frac`), Klammern und Hoch-/Tiefzeichen zählen nicht, Leerzeichen auch nicht.

        Args:
            match: Treffer einer Formel `$…$`.
        """
        inner = _FORMULA_SYNTAX_RE.sub("", _COMMAND_RE.sub("", match.group(0)))
        return "x" * len(inner.replace(" ", ""))

    return len(_FORMULA_RE.sub(formula_length, solution))

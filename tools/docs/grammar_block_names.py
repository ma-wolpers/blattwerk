"""Hält die Blockliste `block_name` in `docs/nutzer/GRAMMAR.md` aus dem Code aktuell.

Vorher war sie eine Abschrift von `KNOWN_BLOCK_TYPES` und lief auseinander (es fehlten
Dutzende Blöcke). Jetzt erzeugt `generate_authoring_guides.py` den Bereich zwischen
den beiden EBNF-Kommentarmarken neu; `--check` meldet Abweichungen.
"""

from __future__ import annotations

from pathlib import Path

from blattwerk.core.blatt_validator_constants import KNOWN_BLOCK_TYPES

GRAMMAR_PATH = Path(__file__).resolve().parents[2] / "docs" / "nutzer" / "GRAMMAR.md"
BEGIN_MARK = "(* BEGIN generiert aus KNOWN_BLOCK_TYPES *)"
END_MARK = "(* END generiert *)"
INTERNAL_BLOCK_TYPES = frozenset({"raw"})
"""Typen, die niemand schreibt: `raw` ist der Fließtext zwischen den Blöcken."""
_INDENT = " " * len("block_name        = ")


def block_name_rule() -> str:
    """Die Regel `block_name` mit allen schreibbaren Blocktypen, alphabetisch.

    Example:
        >>> block_name_rule().splitlines()[0].startswith("block_name        = ")
        True
    """
    names = sorted(KNOWN_BLOCK_TYPES - INTERNAL_BLOCK_TYPES)
    lines = [f'block_name        = "{names[0]}"'] + [f'{_INDENT[:-2]}| "{name}"' for name in names[1:]]
    return "\n".join(lines) + " ;"


def render_grammar(text: str) -> str:
    """Ersetzt den markierten Bereich in `text` durch die aktuelle Regel.

    Args:
        text: Inhalt von `GRAMMAR.md`; muss beide Marken genau einmal enthalten.

    Raises:
        ValueError: Wenn eine Marke fehlt oder doppelt ist (dann ist die Datei von Hand
            kaputt gegangen und soll nicht still überschrieben werden).
    """
    if text.count(BEGIN_MARK) != 1 or text.count(END_MARK) != 1:
        raise ValueError(f"{GRAMMAR_PATH.name}: Marken {BEGIN_MARK} / {END_MARK} fehlen oder sind doppelt.")
    head, rest = text.split(BEGIN_MARK, 1)
    _old, tail = rest.split(END_MARK, 1)
    return f"{head}{BEGIN_MARK}\n{block_name_rule()}\n{END_MARK}{tail}"

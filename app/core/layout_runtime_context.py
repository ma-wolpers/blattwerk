"""Lesen des Laufzeit-Layoutkontexts, den `blatt_kern_layout_columns._with_runtime_layout_options` setzt.

Einzige Quelle für den Rückfallwert der druckbaren Breite. Vorher stand ``18.0`` cm
getrennt in `answer_grid_plot`, `answer_special_crossword` und `answer_special_wordsearch`
(Konsolidierung mit der Lehrkraft vereinbart, 2026-12-18).

Bewusst ein eigenes, importfreies Modul: `blatt_kern_layout_columns` importiert den
Block-Renderer, ein Import von dort in die Blockmodule ergäbe einen Zyklus.
"""

from __future__ import annotations

PRINTABLE_WIDTH_KEY = "_printable_width_cm"
"""Optionsschlüssel, unter dem das Layout die druckbare Breite in cm mitgibt."""

DEFAULT_PRINTABLE_WIDTH_CM = 18.0
"""Druckbare Breite, wenn ein Block ohne Layoutkontext gerendert wird (Tests, Direktaufrufe).

Entspricht ungefähr A4 hochkant abzüglich der Standardränder.
"""


def printable_width_cm(options) -> float:
    """Druckbare Breite in cm aus den Blockoptionen, sonst `DEFAULT_PRINTABLE_WIDTH_CM`.

    Args:
        options: Blockoptionen mit dem Laufzeitschlüssel `PRINTABLE_WIDTH_KEY` (oder ohne).

    Returns:
        Die mitgegebene Breite, wenn sie eine positive Zahl ist; sonst der Rückfallwert.
        Wirft nie: unlesbare Werte gelten als fehlend.

    Example:
        >>> printable_width_cm({"_printable_width_cm": 16.5}), printable_width_cm({})
        (16.5, 18.0)
    """
    try:
        value = float((options or {}).get(PRINTABLE_WIDTH_KEY))
    except (TypeError, ValueError):
        return DEFAULT_PRINTABLE_WIDTH_CM
    return value if value > 0 else DEFAULT_PRINTABLE_WIDTH_CM

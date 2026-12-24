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

PRINTABLE_HEIGHT_KEY = "_printable_height_cm"
"""Optionsschlüssel für die druckbare Höhe in cm; nicht jeder Aufrufer setzt ihn."""

DEFAULT_PRINTABLE_WIDTH_CM = 18.0
"""Druckbare Breite, wenn ein Block ohne Layoutkontext gerendert wird (Tests, Direktaufrufe).

Entspricht ungefähr A4 hochkant abzüglich der Standardränder.
"""


def runtime_length_cm(options, key: str) -> float | None:
    """Eine Länge des Laufzeitkontexts in cm, ``None`` wenn sie fehlt oder unbrauchbar ist.

    Für Blöcke, die ohne Kontext anders rechnen (Zahlenstrahl: feste Breite, Kreuzworträtsel:
    ohne Grenze) statt auf `DEFAULT_PRINTABLE_WIDTH_CM` zurückzufallen.

    Args:
        options: Blockoptionen.
        key: `PRINTABLE_WIDTH_KEY` oder `PRINTABLE_HEIGHT_KEY`.

    Returns:
        Die Länge, wenn sie eine positive Zahl ist; sonst ``None``. Wirft nie.

    Example:
        >>> runtime_length_cm({"_printable_height_cm": "25"}, PRINTABLE_HEIGHT_KEY), runtime_length_cm({}, PRINTABLE_WIDTH_KEY)
        (25.0, None)
    """
    try:
        value = float((options or {}).get(key))
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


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
    value = runtime_length_cm(options, PRINTABLE_WIDTH_KEY)
    return DEFAULT_PRINTABLE_WIDTH_CM if value is None else value

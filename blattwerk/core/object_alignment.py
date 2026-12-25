"""Objekt-Ausrichtung (`align=`, bei `qrcode` auch `alignment=`, im Bildtitel `align=`).

Einzige Quelle für die erlaubten Schreibweisen und ihre Bedeutung. Der Validator
(`KNOWN_ALIGN_VALUES`, `_is_valid_object_align`) und alle Renderer (Blöcke, Spalten,
Bildtitel) lesen hier. Früher stand die Tabelle dreimal in Renderern und ein viertes Mal
als Werteliste im Validator; die Kurzformen `l`/`r`/`c`/`m`/`j`/`b` kannte nur der
Validator, im Blatt wirkten sie nicht.

Nicht gemeint: die Textausrichtung pro Tabellenspalte (`:::table alignment=`) und das
engere `align` von `:::matching`; beide haben eigene Regeln.
"""

from __future__ import annotations

OBJECT_ALIGN_ALIASES = {
    "left": "left",
    "l": "left",
    "links": "left",
    "linksbundig": "left",
    "linksbuendig": "left",
    "right": "right",
    "r": "right",
    "rechts": "right",
    "rechtsbundig": "right",
    "rechtsbuendig": "right",
    "center": "center",
    "c": "center",
    "centre": "center",
    "middle": "center",
    "mitte": "center",
    "m": "center",
    "zentriert": "center",
    "justify": "block",
    "j": "block",
    "block": "block",
    "blocksatz": "block",
    "b": "block",
}
"""Schreibweise (klein, `ü`→`u`, `ß`→`ss`) → Ausrichtung `left`/`right`/`center`/`block`."""


def normalize_object_alignment(raw_value) -> str:
    """Liest einen Ausrichtungswert nach `OBJECT_ALIGN_ALIASES`.

    Args:
        raw_value: Optionswert (beliebiger Typ; `None`/leer = keine Ausrichtung).

    Returns:
        `left`, `right`, `center` oder `block`; ``""`` für fehlende oder unbekannte Werte
        (der Validator meldet unbekannte Werte als `OP002`).

    Example:
        >>> normalize_object_alignment(" Linksbündig ")
        'left'
        >>> normalize_object_alignment("c")
        'center'
        >>> normalize_object_alignment("schief")
        ''
    """
    normalized = str(raw_value or "").strip().lower().replace("ü", "u").replace("ß", "ss")
    return OBJECT_ALIGN_ALIASES.get(normalized, "")

"""Gemeinsame Hilfen für die Tests der schriftlichen Rechenblöcke (`:::longdivision`, `:::longmultiplication`)."""

from __future__ import annotations

import re

from blattwerk.core.diagram_block_dispatch import validate_diagram_blocks


def grid_lines(scheme) -> list[str]:
    """Schema als Textzeilen, ein Zeichen je Kästchen (zwei Zeichen breit; Komma hängt an seiner Ziffer)."""
    rows = [[" "] * scheme.cols for _ in range(scheme.rows)]
    for glyph in sorted(scheme.glyphs, key=lambda g: g.is_comma):
        rows[glyph.row][glyph.col] = rows[glyph.row][glyph.col] + "," if glyph.is_comma else glyph.text
    return ["".join(cell.ljust(2) if "," not in cell else cell for cell in row).rstrip() for row in rows]


def block_codes(block: str, options, content) -> list[str]:
    """Diagnosecodes eines einzelnen Blocks."""
    return [diag.code for diag in validate_diagram_blocks([(block, options, content)])]


def visible_texts(html: str) -> list[str]:
    """Sichtbare Zeichen im Arbeitsblatt (Lücken als `?`), in Zeichenreihenfolge."""
    html = re.sub(r"<span class='diagram-hidden'>.*?</span>", "?", html)
    return [text for text in re.findall(r"<span>([^<]*)</span>", html) if text]

"""`fill=page` ohne Wirkung, weil der Typ Folien rendert (`AN056`).

Schreibfelder mit `fill=page` wachsen nur im Druck von Arbeitsblättern und
Klausuren bis zum Seitenende (`page_fill_blocks`, `page_end_placement`). Folien
(`has_slide_layout`) rendern über einen eigenen Pfad ohne Messung; dort hätte die
Option still keine Wirkung. **AN056 (Warnung)** meldet das. Ob ein Block die
Option trägt, entscheidet allein `page_fill_blocks.wants_page_fill` (dieselbe
Regel wie beim Rendern).
"""

from __future__ import annotations

from .blatt_validator_region import compute_block_region_id
from .blatt_validator_types import BuildDiagnostic
from .document_type_registry import has_slide_layout
from .page_fill_blocks import wants_page_fill


def validate_page_fill(blocks, document_type: str = "worksheet") -> list[BuildDiagnostic]:
    """`AN056` je Schreibfeld mit `fill=page` in einem Typ mit Folien-Layout.

    Args:
        blocks: geparste Blockliste.
        document_type: Typ aus der Dateiendung.

    Returns:
        Eine Warnung je betroffenem Block; leer für Typen mit Seiten.
    """
    if not has_slide_layout(document_type):
        return []
    return [
        BuildDiagnostic(
            code="AN056",
            message=(
                f"`fill=page` in `:::{block_type}` wirkt in Präsentationen nicht: Folien haben "
                "kein Seitenende, das Feld behält seine Höhe."
            ),
            block_index=index,
            block_type=block_type,
            region_id=compute_block_region_id(block_type, options),
            anchor="AN056",
        )
        for index, (block_type, options, _content) in enumerate(blocks)
        if wants_page_fill(block_type, options)
    ]

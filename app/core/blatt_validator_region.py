"""Region identity for Arbeitsblatt/`:::`-block diagnostics.

Belongs to the worksheet-validator family, not to the generic
acknowledgment infrastructure (`diagnostic_identity.py`) -- a different
diagnosis family, or the Kurzentwurf source, is free to define its own
notion of "region" without touching this module.
"""

from __future__ import annotations

from .blatt_validator_types import BuildDiagnostic
from .content_hash import short_identity_hash


def compute_block_region_id(block_type: str, options: dict) -> str:
    """Region for a diagnostic anchored to a `:::`-block's own header.

    Uses `block_type` + all current options, deliberately excluding the
    block's body text -- editing unrelated prose inside the block must
    not change its region. GRENZE: two blocks of the same type with
    identical options (true duplicates) intentionally collide here; see
    the "bewusste Duplikat-Entscheidung" entry in
    `docs/intern/DEVELOPMENT_LOG.md` for the accepted trade-off.
    """

    canonical_options = ",".join(f"{key}={options[key]}" for key in sorted(options))
    payload = f"{block_type}|{canonical_options}"
    return f"worksheet:block:{short_identity_hash(payload)}"


def block_header_diagnostic(index: int, block_type: str, options, code: str, message: str, severity: str = "warning", region_id: str | None = None) -> BuildDiagnostic:
    """Diagnose am Kopf eines `:::`-Blocks: Region aus Typ und Optionen, Anker = Code.

    Einzige Stelle, an der Block-Diagnosen der Dokumentprüfungen gebaut werden (vorher
    sechs gleiche Hilfsfunktionen in `blatt_validator_exam/help/evaluation/structure/
    operator_legend/points`).

    Args:
        index: Position des Blocks in der Blockliste.
        block_type: Blocktyp.
        options: Blockoptionen (``None`` zählt wie keine).
        code: Diagnose-Code, zugleich Anker für „Hinweis bestätigen“.
        message: Meldung für die Lehrkraft.
        severity: ``"warning"`` (Standard) oder ``"error"``.
        region_id: Eigene Region statt der aus Typ und Optionen, etwa wenn eine Prüfung
            mehrere gleich aussehende Blöcke auseinanderhalten muss (`blatt_validator_exam`).

    Example:
        >>> block_header_diagnostic(2, "task", {}, "PT001", "Text").anchor
        'PT001'
    """
    return BuildDiagnostic(
        code=code,
        message=message,
        severity=severity,
        block_index=index,
        block_type=block_type,
        region_id=region_id or compute_block_region_id(block_type, options or {}),
        anchor=code,
    )


def block_diagnostic(blocks, index: int, code: str, message: str, severity: str = "warning", region_id: str | None = None) -> BuildDiagnostic:
    """Wie `block_header_diagnostic`, aber Typ und Optionen aus ``blocks[index]``.

    Args:
        blocks: Blockliste ``(typ, optionen, inhalt)``.
        index: Position des gemeinten Blocks.
        code, message, severity, region_id: wie bei `block_header_diagnostic`.
    """
    block_type, options, _content = blocks[index]
    return block_header_diagnostic(index, block_type, options, code, message, severity, region_id)

"""Ankreuz-Wertung `scoring=` an `mc` (auch `tf`) und `checkgrid`: einzige Quelle für Schlüssel, Schreibweisen, Beschriftung.

Nur in Klausuren (`.kbw`): Der Korrektor liest daraus, wie er die Kreuze einer
(Teil-)Aufgabe wertet (Schulpilot-Plan Stufe 2, Ankreuzfelder; Nutzerentscheidung
2026-12-24). Blattwerk kennt nur den Schlüssel und seine Beschriftung; die Formel,
wie viele Punkte ein Kreuz bringt, gibt es allein im Korrektor.

Schlüssel: ``all_or_nothing`` (alles oder nichts), ``per_box`` (je richtiges
Kästchen), ``per_box_penalty`` (je richtiges Kästchen, ein falsches zieht ab; der
Standard). Deutsche Schreibweisen wie bei ``align``: ``alles``, ``je_kreuz``,
``je_kreuz_mit_abzug``. Ohne Angabe gilt der Standard; ein unbekannter Wert ist ein
Fehler (`KL018`), weil ein stiller Rückfall anders werten würde als gewollt; alle
Prüfungen stehen in `blatt_validator_scoring` (KL015-KL018).
"""

from __future__ import annotations

SCORING_OPTION = "scoring"
SCORING_ALL_OR_NOTHING = "all_or_nothing"
SCORING_PER_BOX = "per_box"
SCORING_PER_BOX_PENALTY = "per_box_penalty"
DEFAULT_SCORING = SCORING_PER_BOX_PENALTY
SCORING_BLOCK_TYPES = frozenset({"mc", "checkgrid"})
"""Blöcke mit Ankreuzfeldern, die der Korrektor werten kann."""

SCORING_ALIASES = {
    "all_or_nothing": SCORING_ALL_OR_NOTHING,
    "alles": SCORING_ALL_OR_NOTHING,
    "per_box": SCORING_PER_BOX,
    "je_kreuz": SCORING_PER_BOX,
    "per_box_penalty": SCORING_PER_BOX_PENALTY,
    "je_kreuz_mit_abzug": SCORING_PER_BOX_PENALTY,
}
"""Schreibweise (klein, Bindestrich wie Unterstrich) → Schlüssel."""

SCORING_LABELS = {
    SCORING_ALL_OR_NOTHING: "alles oder nichts",
    SCORING_PER_BOX: "je richtiges Kreuz",
    SCORING_PER_BOX_PENALTY: "je richtiges Kreuz, ein falsches zieht ab",
}
"""Beschriftung im Erwartungshorizont."""


def normalize_scoring(raw, default=None) -> str | None:
    """Schlüssel zu einer Schreibweise (Groß/klein und ``-``/``_`` egal), sonst ``default``.

    Example:
        >>> normalize_scoring("Je-Kreuz"), normalize_scoring("alles"), normalize_scoring("halb")
        ('per_box', 'all_or_nothing', None)
    """
    return SCORING_ALIASES.get(str(raw or "").strip().lower().replace("-", "_"), default)


def block_scoring(options) -> str:
    """Wirksame Wertung eines Ankreuzblocks: die angegebene (falls gültig), sonst der Standard."""
    raw = (options or {}).get(SCORING_OPTION)
    return (normalize_scoring(raw) if raw else None) or DEFAULT_SCORING


def scoring_by_code(blocks, block_codes: dict[int, str]) -> dict[str, str]:
    """Wertung je Code, der Ankreuzblöcke enthält (erster Block entscheidet; Widersprüche meldet `KL017`).

    Args:
        blocks: Blockliste.
        block_codes: Quellindex → Code (`exam_layout.block_codes`).
    """
    result: dict[str, str] = {}
    for index, (block_type, options, _content) in enumerate(blocks):
        code = block_codes.get(index)
        if block_type in SCORING_BLOCK_TYPES and code is not None:
            result.setdefault(code, block_scoring(options))
    return result

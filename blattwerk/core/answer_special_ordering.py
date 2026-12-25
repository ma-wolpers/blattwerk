"""Ordering/Reihenfolge answer renderer.

The author writes items in their correct order; the worksheet shows them
shuffled with an empty rank box next to each, and the solution shows the
same shuffled order with the correct rank filled in -- so a teacher can
match item-by-item against what's actually printed on the worksheet.

Ablenker (`- ~ Text`, Regel in `answer_special_shared.split_distractor`) gehören
nicht in die Reihenfolge: Sie werden mitgemischt, zählen beim Nummerieren nicht
mit und behalten in der Lösung ein leeres Kästchen.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from html import escape

from .answer_special_shared import (
    _new_markdown_converter,
    convert_markdown_with_math,
    parse_bullet_list_lines,
    split_distractor,
)
from .blatt_kern_shared_blocks import _alpha_label


@dataclass(frozen=True)
class OrderingEntry:
    """Ein Eintrag von `:::ordering`.

    Attributes:
        text: Angezeigter Text ohne Listenzeichen und ohne `~`.
        rank: Richtige Position (1-basiert) oder ``None`` für einen Ablenker.
    """

    text: str
    rank: int | None


def parse_ordering_entries(content) -> list[OrderingEntry]:
    """Liest alle Einträge in Schreibreihenfolge; Ränge zählen nur die echten Elemente.

    Example:
        >>> [(e.text, e.rank) for e in parse_ordering_entries("- Teig\\n- ~ Auto\\n- Backen")]
        [('Teig', 1), ('Auto', None), ('Backen', 2)]
    """
    entries: list[OrderingEntry] = []
    rank = 0
    for raw in parse_bullet_list_lines(content):
        text, is_distractor = split_distractor(raw)
        if is_distractor:
            entries.append(OrderingEntry(text, None))
        else:
            rank += 1
            entries.append(OrderingEntry(text, rank))
    return entries


def parse_ordering_items(content):
    """Die echten Elemente in richtiger Reihenfolge, ohne Ablenker."""
    return [entry.text for entry in parse_ordering_entries(content) if entry.rank is not None]


def _shuffle_entries(entries):
    """Mischt die Einträge deterministisch, Startwert aus den Texten.

    Die Identität wird vermieden, wenn es mehr als eine Reihenfolge gibt. Gemischt
    werden ganze Einträge (Text samt Rang), damit doppelte Texte ihren eigenen Rang
    behalten. Ohne Ablenker ergibt das dieselbe Mischung wie früher.
    """
    if len(entries) <= 1:
        return list(entries)

    rng = random.Random("|".join(entry.text for entry in entries))
    shuffled = list(entries)
    original = list(entries)
    for _ in range(8):
        rng.shuffle(shuffled)
        if shuffled != original:
            return shuffled
    return original[1:] + original[:1]


def _format_rank_label(rank_number, numbering_mode):
    """Rangbezeichnung als Zahl oder Buchstabe (`numbering`)."""
    if numbering_mode == "letters":
        return _alpha_label(rank_number)
    return str(rank_number)


def render_ordering_answer(options, content, include_solutions):
    """Renders a `:::ordering` block: shuffled items with rank boxes."""
    entries = parse_ordering_entries(content)
    if not entries:
        return ""

    numbering_mode = str((options or {}).get("numbering") or "numeric").strip().lower()
    if numbering_mode not in {"numeric", "letters"}:
        numbering_mode = "numeric"

    md = _new_markdown_converter()
    rows_html = []
    for entry in _shuffle_entries(entries):
        box_classes = ["ordering-rank-box"]
        rank_label = ""
        if include_solutions and entry.rank is not None:
            rank_label = _format_rank_label(entry.rank, numbering_mode)
            box_classes.append("ordering-rank-filled")
        item_html = convert_markdown_with_math(md, entry.text).strip()
        rows_html.append(
            "<div class='ordering-item'>"
            f"<span class='{' '.join(box_classes)}'>{escape(rank_label)}</span>"
            f"<span class='ordering-label'>{item_html}</span>"
            "</div>"
        )

    return f"<div class='answer ordering-answer'>{''.join(rows_html)}</div>"


def estimate_ordering_weight(options, content):
    """Estimates layout weight from item count, mirroring the shape/clamping
    used by other list-based answer blocks (e.g. `estimate_wordsearch_weight`)."""
    entries = parse_ordering_entries(content)
    if not entries:
        return 0.0
    return max(1.0, min(6.0, 0.6 + len(entries) * 0.45))

"""Reading a `:::crossword` block: entries, grid bounds and code options.

Split out of `crossword_placement.py` (which keeps the placement algorithm) so both
stay under the file-size limit and validation/rendering share one reading of the
block's content and options.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import yaml

from .flag_values import option_is_true

_CROSSWORD_TOKEN_PATTERN = re.compile(r"[^A-Za-z0-9ÄÖÜäöü]")


def _normalize_crossword_token(word):
    """Normalizes a crossword word/code-word to an upper-case token, keeping digits.

    Deliberately **not** `wordsearch_placement.py::_normalize_wordsearch_token`
    (which strips digits too) -- for a wordsearch grid every cell is
    genuinely just a letter, but a crossword answer's digits are part of
    its actual identity (e.g. distinguishing `Wort1`/`Wort2`, or an answer
    like `H2O`). Stripping them silently collapsed distinct author-intended
    words into the same normalized string. Still strips everything else
    (whitespace, punctuation) -- a placed word is one character per grid
    cell, so it must stay a single contiguous token either way.
    """
    if word is None:
        return ""
    text = str(word).strip()
    text = text.replace("ß", "ss").replace("ẞ", "SS")
    text = _CROSSWORD_TOKEN_PATTERN.sub("", text)
    return text.upper()


@dataclass(frozen=True)
class CrosswordEntry:
    """One clued crossword word, as authored (word already normalized)."""

    word: str
    clue: str


def parse_crossword_entries(content: str) -> list[CrosswordEntry]:
    """Parses the `:::crossword` YAML content into normalized entries.

    Expected shape (a dict at the YAML root, consistent with every other
    `YAML_ANSWER_TYPES` block type -- a bare list at the root would trip the
    generic `AN004` "expected mapping" validator diagnosis):

        words:
          - word: HAUS
            clue: Wo man wohnt
          - lösung: BAUM
            hinweis: Hat Blätter

    Accepts `words`/`woerter`/`wörter` as the root key and `word`/`wort`/
    `lösung`/`loesung` plus `clue`/`hinweis` as per-entry key aliases.
    Entries with an empty/unnormalizable word are skipped. Unlike
    `parse_wordsearch_words`, entries whose normalized word collides with an
    earlier one (e.g. two entries genuinely spelled the same way, up to
    case) are **kept** (not silently dropped) -- the placement algorithm
    has no word-uniqueness assumption (each entry is placed independently),
    and silently discarding a duplicate previously also discarded its
    distinct clue with zero diagnostic. Each placement keeps its own
    originating clue (`CrosswordPlacement.clue`, set in
    `build_crossword_layout`) rather than looking it up by word text
    afterwards, so two entries that do end up with the same word never lose
    or swap their distinct clues downstream. Callers that want to flag
    likely-accidental duplicates do so separately via `CW004` in
    `crossword_validation.py`.
    """
    if not (content or "").strip():
        return []

    try:
        parsed = yaml.safe_load(content)
    except yaml.YAMLError:
        return []

    if not isinstance(parsed, dict):
        return []

    raw_entries = parsed.get("words") or parsed.get("woerter") or parsed.get("wörter")
    if not isinstance(raw_entries, list):
        return []

    entries: list[CrosswordEntry] = []
    for raw_entry in raw_entries:
        if not isinstance(raw_entry, dict):
            continue
        raw_word = raw_entry.get("word") or raw_entry.get("wort") or raw_entry.get("lösung") or raw_entry.get("loesung")
        word = _normalize_crossword_token(raw_word)
        if not word:
            continue
        clue = str(raw_entry.get("clue") or raw_entry.get("hinweis") or "").strip()
        entries.append(CrosswordEntry(word=word, clue=clue))

    return entries


_DEFAULT_CROSSWORD_MAXW = 18
_DEFAULT_CROSSWORD_MAXH = 18
"""Fallback grid bounds used only when neither an explicit `maxw=`/`maxh=`
option nor a render-time printable-area estimate is available -- notably
during validation, which runs before the export page format is chosen (see
Slice 3 for the render-time, page-format-aware default). When the author
leaves both options unset, the validator's pre-check and the renderer's
actual computation may therefore resolve different bounds and land on
different `BlockComputationCache` keys, each computing its own layout once
-- an accepted, narrow gap in the "don't compute twice" optimization (the
cache is documented as a fail-safe performance aid, never a correctness
requirement), not a bug. Setting `maxw=`/`maxh=` explicitly makes both
passes agree and reuse the same cached layout."""


def _safe_int_option(value):
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def resolve_crossword_bounds(options, cell_size_cm=0.72, printable_width_cm=None, printable_height_cm=None):
    """Resolves `(maxw, maxh)`: explicit options first, then a printable-area
    estimate (if the caller has one -- only the renderer does, see Slice 3),
    else the fixed fallback above."""
    maxw = _safe_int_option((options or {}).get("maxw"))
    if maxw is None:
        maxw = max(1, int(printable_width_cm // cell_size_cm)) if printable_width_cm else _DEFAULT_CROSSWORD_MAXW

    maxh = _safe_int_option((options or {}).get("maxh"))
    if maxh is None:
        maxh = max(1, int(printable_height_cm // cell_size_cm)) if printable_height_cm else _DEFAULT_CROSSWORD_MAXH

    return maxw, maxh


def parse_crossword_code_options(options):
    """Parses `code=`/`code_row=` identically for validation and rendering.

    Returns `(code_word_raw, code_word_normalized, code_row)` -- shared by
    `crossword_validation.py` and `answer_special_crossword.py` so both
    interpret the same option strings the same way (a divergence here
    would mean the validator's pre-check and the renderer's actual
    computation could disagree about whether a code is even present).
    """
    code_word_raw = str((options or {}).get("code") or "").strip()
    code_word = _normalize_crossword_token(code_word_raw) if code_word_raw else ""
    code_row = option_is_true(options, "code_row")
    return code_word_raw, code_word, code_row

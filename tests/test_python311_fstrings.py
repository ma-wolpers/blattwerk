"""Guard: no f-string that only parses from Python 3.12 on.

``pyproject.toml`` promises ``requires-python >= 3.11`` and the CI runs 3.11.
Since Python 3.12 (PEP 701) an f-string may reuse its own quote inside a
replacement field (``f"{g("a")}"``); 3.11 rejects that file with a
``SyntaxError``, and every test that imports it fails to collect. Locally a
newer Python accepts it silently, so the mistake only showed in the CI
(``exam_part_render.py``, 2026-12-30). This test finds it on any Python that
tokenizes f-strings (3.12+); on 3.11 the import itself already fails.

Rule as Python 3.11 had it: a single-quoted f-string forbids its quote
character inside; a triple-quoted one forbids only its own triple quote.
"""

from __future__ import annotations

import io
import tokenize
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_SKIP_PARTS = {".venv", "venv", "__pycache__", "bw-gui", "stammbuch", "node_modules", "build", "dist"}


def _quote_of(token_text: str) -> str:
    """Return the quote of a string token without its prefix: ``'``, ``"``, ``'''`` or ``\"\"\"``."""
    text = token_text.lstrip("rRbBfFuUtT")
    return text[:3] if text[:3] in ('"""', "'''") else text[:1]


def _clashes(inner: str, outer: str) -> bool:
    """Whether a string with quote ``inner`` inside an f-string with quote ``outer`` breaks Python 3.11."""
    return inner[0] == outer if len(outer) == 1 else inner == outer


def _lines_needing_312(source: str) -> list[int]:
    """Return the line numbers where ``source`` reuses an outer f-string quote inside a replacement field."""
    lines: list[int] = []
    open_quotes: list[str] = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.FSTRING_START:
            quote = _quote_of(token.string)
            if any(_clashes(quote, outer) for outer in open_quotes):
                lines.append(token.start[0])
            open_quotes.append(quote)
        elif token.type == tokenize.FSTRING_END:
            open_quotes.pop()
        elif token.type == tokenize.STRING and open_quotes:
            if any(_clashes(_quote_of(token.string), outer) for outer in open_quotes):
                lines.append(token.start[0])
    return lines


pytestmark = pytest.mark.skipif(not hasattr(tokenize, "FSTRING_START"), reason="tokenizer before 3.12 has no f-string tokens")


def test_the_check_finds_a_reused_quote_and_allows_what_311_allows():
    assert _lines_needing_312('x = f"{g("a")}"\n') == [1]
    assert _lines_needing_312("x = f'{g(f'{y}')}'\n") == [1]
    assert _lines_needing_312("x = f\"{g('a')}\"\n") == []
    assert _lines_needing_312('x = f"""{g("a")}"""\n') == []


def test_no_source_file_needs_python_312():
    found = []
    for path in sorted(ROOT.rglob("*.py")):
        if _SKIP_PARTS & set(path.relative_to(ROOT).parts):
            continue
        for line in _lines_needing_312(path.read_text(encoding="utf-8-sig")):
            found.append(f"{path.relative_to(ROOT)}:{line}")
    assert found == [], f"Diese f-Strings brechen unter Python 3.11 (CI, requires-python), Anführungszeichen wechseln: {found}"


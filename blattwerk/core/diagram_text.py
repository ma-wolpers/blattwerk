"""Gemeinsame Textbausteine aller Diagrammblöcke: Quellzeilen, Zellen, Arbeitsblatt/Lösung.

Einzige Quelle für drei Regeln, die jeder Diagrammblock gleich braucht:

* **Quellzeilen** (`iter_source_lines`): Leerzeilen und reine `%%Kommentar%%`-
  Zeilen zählen nicht, die Zeilennummer bleibt die im Block sichtbare. Der
  Marker `§`/`%`/`&` steht *nach* der Einrückung (Einrückung ist Syntax).
* **Zellen** (`make_cell`, `Cell`): angezeigter Text als Marker-Segmente,
  Inline-Tokens `%{…}` usw. über `answer_line_markers`.
* **Darstellung** (`render_cell`): Lösungstext ist im Arbeitsblatt unsichtbar,
  aber platzhaltend (`diagram-hidden`), in der Lösung farbig markiert.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from html import escape
from typing import Iterator

from .answer_line_markers import (
    MARKER_SHOW_MODE,
    _extract_leading_line_marker,
    _render_inline_markdown_fragment,
    _wrap_solution_fragment,
    parse_answer_line_visibility,
)
from .blatt_kern_shared_blocks import _alpha_label
from .derived_block_catalog import DERIVED_BLOCKS_BY_NAME
from .flag_values import option_flag  # noqa: F401  (Re-Export für die Blockmodule)
from .diagram_block_catalog import DIAGRAM_BLOCKS_BY_NAME, LABEL_STYLES  # noqa: F401  (Re-Export für die Blockmodule)
from .inline_markup.spans import blank_comment_only_lines

TAB_WIDTH = 4
_INNER_MARK_RE = re.compile(r"(?<=[^\W_])([*_])(?=[^\W_])")
"""`*` und `_` mitten im Wort (Buchstabe oder Ziffer davor und danach): `Kund*in`,
`Kund_innen_nr`. Sie sind immer Zeichen, nie Formatierung (`render_cell` escapt sie)."""


@dataclass(frozen=True)
class Cell:
    """Angezeigter Text eines Elements als Marker-Segmente (`text`, `show`)."""

    segments: tuple[dict, ...]

    @property
    def text(self) -> str:
        """Gesamttext aller Segmente unabhängig von der Sichtbarkeit."""
        return "".join(segment["text"] for segment in self.segments)


@dataclass(frozen=True)
class ParseIssue:
    """Strukturfehler mit Validator-Code und 1-basierter Zeile im Blockinhalt."""

    code: str
    severity: str
    line: int
    message: str


@dataclass(frozen=True)
class SourceLine:
    """Eine inhaltlich relevante Quellzeile eines Diagrammblocks.

    Attributes:
        number: 1-basierte Zeile im Blockinhalt (für Meldungen).
        width: Breite der Einrückung in Leerzeichen (Tab = `TAB_WIDTH`).
        show: Sichtbarkeit aus dem Zeilenmarker (`both`, `worksheet`, `solution`).
        text: Text ohne Einrückung und ohne Zeilenmarker.
    """

    number: int
    width: int
    show: str
    text: str


def _indent_width(raw_line: str) -> int:
    """Breite des führenden Leerraums, Tab = `TAB_WIDTH` Leerzeichen."""
    leading = raw_line[: len(raw_line) - len(raw_line.lstrip())]
    return len(leading.expandtabs(TAB_WIDTH))


def iter_source_lines(content) -> Iterator[SourceLine]:
    """Liefert die relevanten Zeilen eines Blockinhalts.

    Args:
        content: *Roher* Blockinhalt, nie durch `normalize_markdown` geschickt.

    Yields:
        `SourceLine` je Zeile, ohne Leerzeilen und reine Kommentarzeilen.
    """
    for number, raw in enumerate(blank_comment_only_lines(str(content or "")).splitlines(), start=1):
        stripped = raw.strip()
        if not stripped:
            continue
        marker, after = _extract_leading_line_marker(stripped)
        yield SourceLine(number, _indent_width(raw), MARKER_SHOW_MODE.get(marker, "both"), after)


def make_cell(text: str, show: str = "both", prefix: str = "", suffix: str = "") -> Cell:
    """Baut eine Zelle; Inline-Tokens im Text werden per Marker-Logik zerlegt.

    Args:
        text: Anzeigetext, darf `%{…}`/`§{…}`/`&{…}` enthalten; `<-` wird `←`.
        show: Sichtbarkeit des Texts außerhalb von Inline-Tokens.
        prefix: Fester Text davor, mit derselben Sichtbarkeit wie die Zeile.
        suffix: Fester Text dahinter, mit derselben Sichtbarkeit wie die Zeile.
    """
    parsed = parse_answer_line_visibility(text, default_show=show) if text else {"segments": []}
    segments = [{"text": seg["text"].replace("<-", "←"), "show": seg["show"]} for seg in parsed["segments"]]
    if prefix:
        segments.insert(0, {"text": prefix, "show": show})
    if suffix:
        segments.append({"text": suffix, "show": show})
    return Cell(tuple(segments))


def plain_cell(text: str) -> Cell:
    """Zelle aus festem Text: `&`, `%` und `§` bleiben Zeichen, keine Marker (Gatter `&`, Terminale)."""
    return Cell(({"text": text, "show": "both"},))


def _merged_segments(segments) -> list[tuple[str, str]]:
    """Fasst benachbarte Segmente gleicher Sichtbarkeit zu `(show, text)` zusammen.

    So wird `% rückgabe x` (Präfix, Ausdruck, Suffix) *eine* Lücke statt drei
    einzelner Spans, und Markdown sieht zusammenhängenden Text.
    """
    merged: list[tuple[str, str]] = []
    for segment in segments:
        if merged and merged[-1][0] == segment["show"]:
            merged[-1] = (segment["show"], merged[-1][1] + segment["text"])
        else:
            merged.append((segment["show"], segment["text"]))
    return merged


def render_cell(cell: Cell, include_solutions: bool) -> tuple[str, bool]:
    """Rendert eine Zelle; liefert `(html, ist_lücke)`.

    Segmente nur fürs Arbeitsblatt (`§`) fehlen in der Lösung; Segmente nur
    für die Lösung (`%`) sind in der Lösung farbig markiert (wie in anderen
    Antwortblöcken) und im Arbeitsblatt unsichtbar, aber platzhaltend.
    """
    parts: list[str] = []
    has_gap = False
    for show, text in _merged_segments(cell.segments):
        # Vor Markdown escapen: Bedingungen wie `a<b` dürfen nie als HTML-Tag gelesen werden.
        # Gendersternchen und -unterstrich bekommen den Backslash-Escape erst hier, weil die
        # Marker-Zerlegung in `make_cell` Backslashes schluckt. Sonst würde `Lehrer*innen und
        # Schüler*innen` kursiv und `__Kund_innen_nr__` verlöre die Unterstreichung.
        safe = _INNER_MARK_RE.sub(r"\\\1", escape(text, quote=False))
        fragment = _render_inline_markdown_fragment(safe, inline_only=True)
        if not fragment:
            continue
        if include_solutions:
            if show == "worksheet":
                continue
            parts.append(_wrap_solution_fragment(fragment) if show == "solution" else fragment)
        elif show == "solution":
            has_gap = True
            parts.append(f"<span class='diagram-hidden'>{fragment}</span>")
        else:
            parts.append(fragment)
    return "".join(parts), has_gap


def option_int(options, key: str, default: int | None) -> int | None:
    """Liest eine ganzzahlige Blockoption ab 0 eines Diagrammblocks.

    Ungültige Werte meldet der Validator aus dem Katalog; der Renderer nimmt dann `default`.

    Args:
        options: Blockoptionen.
        key: Optionsname.
        default: Ergebnis bei fehlendem, negativem oder unlesbarem Wert; ``None`` lässt
            den Aufrufer „fehlt/unlesbar“ von einer echten Zahl unterscheiden (z. B. `PV007`).

    Example:
        >>> option_int({"count": "4"}, "count", 3), option_int({"count": "viele"}, "count", 3)
        (4, 3)
    """
    raw = str((options or {}).get(key) or "").strip()
    return int(raw) if raw.isdigit() else default


def option_count(options, key: str, default: int, minimum: int, maximum: int) -> int | None:
    """Liest eine Anzahl-Option mit festem Bereich (etwa Personen, Ringe, Stationen je Zeile).

    Gemeinsam für Blöcke, deren Prüfung einen Wert außerhalb des Bereichs als Fehler meldet
    und deren Renderer dann den Standard nimmt: ``None`` heißt „ungültig“.

    Args:
        options: Blockoptionen.
        key: Optionsname.
        default: Ergebnis ohne Angabe.
        minimum: Kleinster erlaubter Wert.
        maximum: Größter erlaubter Wert.

    Returns:
        Die Zahl, `default` ohne Angabe oder ``None`` bei unlesbarem Wert oder außerhalb des Bereichs.

    Example:
        >>> [option_count(o, "n", 4, 2, 6) for o in ({}, {"n": "3"}, {"n": "9"}, {"n": "x"})]
        [4, 3, None, None]
    """
    if str((options or {}).get(key) or "").strip() == "":
        return default
    value = option_int(options, key, None)
    return value if value is not None and minimum <= value <= maximum else None


def option_choice(options, key: str, allowed: tuple[str, ...], default: str | None) -> str | None:
    """Liest eine Enum-Blockoption eines Diagrammblocks, klein geschrieben.

    Ungültige Werte meldet der Validator aus dem Katalog (`OP002`); der Renderer fällt
    dann still auf den Standard zurück, damit er nie wegen Nutzereingaben wirft.

    Args:
        options: Blockoptionen.
        key: Optionsname.
        allowed: Erlaubte Werte (klein geschrieben).
        default: Ergebnis bei fehlendem oder unbekanntem Wert.

    Example:
        >>> option_choice({"gaps": "Digits"}, "gaps", ("none", "digits"), "none"), option_choice({}, "gaps", ("none",), "none")
        ('digits', 'none')
    """
    value = str((options or {}).get(key) or "").strip().lower()
    return value if value in allowed else default


def catalog_choice(options, block: str, key: str) -> str | None:
    """Liest eine Enum-Option mit Werten und Standard aus dem Katalogeintrag des Blocks.

    So stehen erlaubte Werte und Standard nur im Katalog (SSOT); das Modul fragt nur noch
    nach dem Ergebnis. Gesucht wird in `diagram_block_catalog` und, für abgeleitete Blöcke
    wie `sumtable`, in `derived_block_catalog` (dort zählen nur die eigenen Optionen des
    Blocks, geerbte Enum-Optionen liest der Elternblock selbst). Ein Standard, der kein
    Text ist (``MISSING``), wird zu ``None``.

    Args:
        options: Blockoptionen.
        block: Blockname in einem der beiden Kataloge, z. B. ``"chart"`` oder ``"sumtable"``.
        key: Optionsname; muss dort als ``enum`` stehen.

    Example:
        >>> catalog_choice({"type": "Pie"}, "chart", "type"), catalog_choice({"type": "x"}, "chart", "type")
        ('pie', 'bar')
    """
    entry = DIAGRAM_BLOCKS_BY_NAME.get(block) or DERIVED_BLOCKS_BY_NAME[block]
    spec = next(spec for spec in entry.options if spec.name == key)
    default = spec.default if isinstance(spec.default, str) else None
    return option_choice(options, key, tuple(spec.allowed_values or ()), default)


def row_label(index: int, style: str) -> str:
    """Beschriftung ``1)`` oder ``a)`` für die 0-basierte Position `index`.

    Buchstaben nach dem Tabellenschema von `_alpha_label` (nach ``z)`` weiter mit ``aa)``),
    klein geschrieben, weil Großbuchstaben in Blattwerk Hilfen und Ränge benennen.

    Example:
        >>> row_label(0, "numbers"), row_label(1, "letters"), row_label(26, "letters")
        ('1)', 'b)', 'aa)')
    """
    if style == "numbers":
        return f"{index + 1})"
    return f"{_alpha_label(index + 1).lower()})"

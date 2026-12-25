"""Quelle eines Material-Dokuments: Frontmatter, Unterart und `---`-Abschnitte.

* **Trennung:** Der Rumpf nach dem Frontmatter wird an jeder Zeile getrennt,
  die (nach `strip()`) exakt `---` ist. Jedes nicht-leere Stück ist ein
  Abschnitt (`Section`) mit seiner Zeilennummer im Gesamtdokument. Ein
  leeres Stück nach einem Trenner wird übersprungen und für `MBW003` gemerkt.
* **Unterart:** `art:` im Frontmatter (`kinds.kind_for`); ohne gültige
  Unterart sind die Optionen nicht auflösbar (`options is None`).
"""

from __future__ import annotations

from dataclasses import dataclass

import yaml

from ..frontmatter import frontmatter_bounds, load_frontmatter_yaml
from .kinds import KIND_KEY, MaterialKind, kind_for
from .model import Section
from .options import MaterialOptions, resolve_options

SEPARATOR = "---"


@dataclass(frozen=True)
class ParsedMaterial:
    """Ergebnis von `parse_material`.

    Attributes:
        meta: Rohes Frontmatter-Mapping (`{}` ohne bzw. bei kaputtem YAML).
        kind: Die Unterart aus `art:` oder ``None`` (fehlt/unbekannt).
        options: Aufgelöste Optionen der Unterart; ``None`` ohne Unterart.
        sections: Alle nicht-leeren Abschnitte in Dokumentreihenfolge.
        empty_segment_lines: Zeilennummern der `---`-Trenner, auf die ein
            leeres Stück folgt (z. B. doppeltes `---`).
    """

    meta: dict
    kind: MaterialKind | None
    options: MaterialOptions | None
    sections: tuple[Section, ...]
    empty_segment_lines: tuple[int, ...]

    @property
    def title(self) -> str:
        """Der `Titel` aus dem Frontmatter oder „Material“ (nur HTML-Titel, nie gedruckt)."""
        raw = self.meta.get("Titel")
        return raw if isinstance(raw, str) and raw.strip() else "Material"


def split_frontmatter(text: str) -> tuple[dict, str, int]:
    """Trennt Frontmatter und Rumpf nach der einen Grenzregel (`frontmatter.py`).

    Returns:
        ``(meta, body, body_start_line)``. ``body_start_line`` ist die
        1-basierte Zeilennummer der ersten Rumpfzeile, damit Diagnosen auf
        das Gesamtdokument zeigen. Kaputtes YAML ergibt ``{}``.
    """
    source = text or ""
    bounds = frontmatter_bounds(source)
    if bounds is None:
        return {}, source.removeprefix("﻿"), 1
    try:
        meta = load_frontmatter_yaml(bounds.body(source))
    except yaml.YAMLError:
        meta = {}
    meta = meta if isinstance(meta, dict) else {}
    return meta, source[bounds.end :], bounds.content_start_line


def split_sections(body: str, first_line: int) -> tuple[tuple[Section, ...], tuple[int, ...]]:
    """Zerlegt den Rumpf an `---`-Zeilen in Abschnitte.

    Args:
        body: Rumpf nach dem Frontmatter.
        first_line: Zeilennummer der ersten Rumpfzeile im Gesamtdokument.

    Returns:
        ``(abschnitte, leere_nach_trenner)``.
    """
    sections: list[Section] = []
    empty_after: list[int] = []
    current: list[tuple[int, str]] = []
    separator_line: int | None = None

    def flush() -> None:
        """Schließt das laufende Stück ab und merkt leere Stücke nach `---`."""
        content = [(number, line) for number, line in current if line.strip()]
        if content:
            start, end = content[0][0], content[-1][0]
            lines = [line.strip() for number, line in current if start <= number <= end]
            sections.append(Section(text="\n".join(lines), line_number=start))
        elif separator_line is not None:
            empty_after.append(separator_line)

    for offset, line in enumerate(body.splitlines()):
        number = first_line + offset
        if line.strip() == SEPARATOR:
            flush()
            current, separator_line = [], number
            continue
        current.append((number, line))
    flush()
    return tuple(sections), tuple(empty_after)


def parse_material(text: str) -> ParsedMaterial:
    """Zerlegt ein `.mbw`-Dokument in Unterart, Optionen und Abschnitte.

    Beispiel::

        >>> doc = parse_material("---\\nart: schilder\\nfett: nein\\n---\\nA\\n---\\nB b\\n")
        >>> [s.text for s in doc.sections], doc.kind.id, doc.options.fett
        (['A', 'B b'], 'schilder', False)
    """
    meta, body, first_line = split_frontmatter(text)
    kind = kind_for(meta.get(KIND_KEY))
    options = resolve_options(meta, kind.layout, kind.options) if kind is not None else None
    sections, empty_after = split_sections(body, first_line)
    return ParsedMaterial(meta, kind, options, sections, empty_after)

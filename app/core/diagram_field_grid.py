"""Gemeinsames 2×2-Feldraster für Methodenblöcke (`swot`, `frayer`).

Jede Zeile eines solchen Blocks ist ein Eintrag mit Feldkürzel (`S: …`, `beispiel: …`);
mehrere Zeilen je Feld werden zur Liste, Felder ohne Eintrag sind Schreibraum. Gesetzt
wird HTML statt SVG: Schreibraum soll echte Längen haben und mit dem Text wachsen, nicht
mit einer Zeichenfläche skalieren. Lücken nutzen die gemeinsame Regel `.diagram-gap > span`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import escape

from ..styles.css_length import parse_css_length
from .diagram_svg import width_style
from .diagram_text import Cell, ParseIssue, iter_source_lines, make_cell, render_cell

_LINE_RE = re.compile(r"^([^:]+?)\s*:\s*(.*)$")


@dataclass(frozen=True)
class FieldSpec:
    """Ein Feld des Rasters.

    Attributes:
        key: Kürzel für CSS und Modell (`S`, `definition`).
        title: Überschrift im Feldkopf.
        hint: Kleine Einordnung hinter dem Titel, leer für keine.
        aliases: Weitere Schreibweisen am Zeilenanfang (ohne Groß-/Kleinschreibung).
    """

    key: str
    title: str
    hint: str = ""
    aliases: tuple[str, ...] = ()


@dataclass
class FieldEntries:
    """Einträge je Feldkürzel in Quellreihenfolge; falsy ohne jeden Eintrag."""

    entries: dict[str, list[Cell]] = field(default_factory=dict)

    def __bool__(self) -> bool:
        """Wahr, sobald irgendein Feld einen Eintrag hat.

        So funktioniert die Leerprüfung des Diagrammvertrags (`not modell`) auch für Feldraster.

        Example:
            >>> bool(FieldEntries({'a': []})), bool(FieldEntries({'a': [make_cell('x')]}))
            (False, True)
        """
        return any(self.entries.values())


def parse_fields(content, fields: tuple[FieldSpec, ...], code: str) -> tuple[FieldEntries, list[ParseIssue]]:
    """Ordnet jede Zeile ihrem Feld zu.

    Args:
        content: Roher Blockinhalt.
        fields: Felder des Blocks.
        code: Fehlercode für eine Zeile ohne bekanntes Feldkürzel.
    """
    lookup = {name.lower(): spec.key for spec in fields for name in (spec.key, spec.title, *spec.aliases)}
    model = FieldEntries({spec.key: [] for spec in fields})
    issues: list[ParseIssue] = []
    expected = ", ".join(f"`{spec.key}: …`" for spec in fields)
    for source in iter_source_lines(content):
        match = _LINE_RE.match(source.text)
        key = lookup.get(match.group(1).strip().lower()) if match else None
        if key is None:
            issues.append(ParseIssue(code, "error", source.number, f"Erwartet eine Zeile mit Feld vorn: {expected}."))
            continue
        if match.group(2).strip():
            model.entries[key].append(make_cell(match.group(2).strip(), source.show))
    return model, issues


def _field_html(index: int, spec: FieldSpec, cells: list[Cell], include_solutions: bool, height: str) -> str:
    """HTML eines Felds: Kopf mit Titel und Hinweis, darunter die Einträge als Liste.

    Ohne Einträge bleibt das Feld leerer Schreibraum mit Mindesthöhe `height`.

    Args:
        index: Feldnummer, für die Feldklasse (`field-0` …) und damit Farbe und Lage.
        spec: Titel und Hinweis des Felds.
        cells: Einträge.
        include_solutions: Lösungsfassung.
        height: Mindesthöhe als CSS-Länge.
    """
    items = []
    for cell in cells:
        html, has_gap = render_cell(cell, include_solutions)
        gap = " class='diagram-gap'" if has_gap else ""
        items.append(f"<li{gap}><span>{html}</span></li>")
    hint = f" <span class='field-hint'>({escape(spec.hint)})</span>" if spec.hint else ""
    return (
        f"<div class='field-cell field-{index}' style='min-height:{escape(height)}'>"
        f"<div class='field-head'>{escape(spec.title)}{hint}</div>"
        f"{f'<ul>{chr(10).join(items)}</ul>' if items else ''}</div>"
    )


def render_field_grid(name: str, options, fields: tuple[FieldSpec, ...], model: FieldEntries, include_solutions: bool, *, default_height: str, header: str = "", center: str = "") -> str:
    """Setzt das Raster.

    Args:
        name: Blockname (CSS-Klasse `diagram-<name>`).
        options: Blockoptionen (`width`, `height`).
        fields: Felder in Rasterreihenfolge (links oben, rechts oben, links unten, rechts unten).
        model: Einträge aus `parse_fields`.
        include_solutions: Lösungsfassung.
        default_height: Mindesthöhe je Feld ohne `height=`.
        header: Fertiges HTML über dem Raster.
        center: Fertiges HTML, das mittig über den Feldern liegt (Frayer-Begriff).
    """
    height = parse_css_length((options or {}).get("height"), default_height)
    cells = "".join(_field_html(index, spec, model.entries[spec.key], include_solutions, height) for index, spec in enumerate(fields, start=1))
    middle = f"<div class='field-center'>{center}</div>" if center else ""
    style = f" style='{width_style(options)}'" if width_style(options) else ""
    return f"<div class='diagram diagram-{escape(name)}'{style}>{header}<div class='field-grid'>{cells}{middle}</div></div>"

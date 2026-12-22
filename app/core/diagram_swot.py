"""`:::swot`: SWOT-Analyse als 2×2-Raster (Stärken, Schwächen, Chancen, Risiken).

Syntax: je Zeile ein Eintrag mit Feldkürzel, `S: …`, `W: …`, `O: …`, `T: …` oder deutsch
`Stärken: …`, `Schwächen: …`, `Chancen: …`, `Risiken: …`; mehrere Zeilen je Feld werden
zur Liste. Felder ohne Eintrag sind Schreibraum. `%` am Zeilenanfang macht einen Eintrag
im Arbeitsblatt zur Lücke. `height=` ist die Mindesthöhe jedes Felds, `topic=` steht als
Überschrift darüber.

Gesetzt wird HTML statt SVG: Die Felder sind Schreibraum in echten Längen und sollen mit
dem Text wachsen, nicht mit der Zeichenfläche skalieren.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import escape

from ..styles.css_length import parse_css_length
from .diagram_svg import width_style
from .diagram_text import Cell, ParseIssue, iter_source_lines, make_cell, render_cell

FIELDS = (
    ("S", "Stärken", "intern, hilfreich"),
    ("W", "Schwächen", "intern, hinderlich"),
    ("O", "Chancen", "extern, hilfreich"),
    ("T", "Risiken", "extern, hinderlich"),
)
"""Felder in Rasterreihenfolge: Kürzel, deutscher Titel, Einordnung."""
_ALIASES = {key.lower(): key for key, _title, _hint in FIELDS} | {title.lower(): key for key, title, _hint in FIELDS}
_LINE_RE = re.compile(r"^([^:]+?)\s*:\s*(.*)$")
_DEFAULT_HEIGHT = "3cm"


@dataclass
class Swot:
    """Einträge je Feldkürzel in Quellreihenfolge."""

    entries: dict[str, list[Cell]] = field(default_factory=lambda: {key: [] for key, _t, _h in FIELDS})

    def __bool__(self) -> bool:
        """Wahr, sobald irgendein Feld einen Eintrag hat."""
        return any(self.entries.values())


def parse(content) -> tuple[Swot, list[ParseIssue]]:
    """Ordnet jede Zeile ihrem Feld zu; unbekannte Kürzel ergeben `SW002`."""
    model = Swot()
    issues: list[ParseIssue] = []
    for source in iter_source_lines(content):
        match = _LINE_RE.match(source.text)
        key = _ALIASES.get(match.group(1).strip().lower()) if match else None
        if key is None:
            issues.append(ParseIssue("SW002", "error", source.number, "Erwartet `S: …`, `W: …`, `O: …` oder `T: …` (auch `Stärken:`, `Schwächen:`, `Chancen:`, `Risiken:`)."))
            continue
        if match.group(2).strip():
            model.entries[key].append(make_cell(match.group(2).strip(), source.show))
    return model, issues


def is_empty(_options, _model) -> bool:
    """Nie leer: Ein Block ohne Einträge ist die leere Vorlage zum Ausfüllen."""
    return False


def _field_html(key: str, title: str, hint: str, cells: list[Cell], include_solutions: bool, height: str) -> str:
    """Ein Feld mit Kopf (Kürzel, Titel, Einordnung) und Liste bzw. Schreibraum."""
    items = []
    for cell in cells:
        html, has_gap = render_cell(cell, include_solutions)
        gap = " class='diagram-gap'" if has_gap else ""
        items.append(f"<li{gap}><span>{html}</span></li>")  # `.diagram-gap > span` zieht die Schreiblinie
    body = f"<ul>{''.join(items)}</ul>" if items else ""
    return (
        f"<div class='swot-field swot-{key.lower()}' style='min-height:{escape(height)}'>"
        f"<div class='swot-head'><b>{key}</b> {escape(title)} <span class='swot-hint'>({escape(hint)})</span></div>"
        f"{body}</div>"
    )


def render(options, content, include_solutions=False) -> str:
    """Setzt das Raster; ohne Einträge entsteht die leere Vorlage."""
    model, _issues = parse(content)
    options = options or {}
    height = parse_css_length(options.get("height"), _DEFAULT_HEIGHT)
    topic = str(options.get("topic") or "").strip()
    header = f"<div class='swot-topic'>{escape(topic)}</div>" if topic else ""
    fields = "".join(_field_html(key, title, hint, model.entries[key], include_solutions, height) for key, title, hint in FIELDS)
    style = f" style='{width_style(options)}'" if width_style(options) else ""
    return f"<div class='diagram diagram-swot'{style}>{header}<div class='swot-grid'>{fields}</div></div>"

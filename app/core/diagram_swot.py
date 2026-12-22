"""`:::swot`: SWOT-Analyse als 2×2-Raster (Stärken, Schwächen, Chancen, Risiken).

Syntax: je Zeile ein Eintrag mit Feldkürzel, `S: …`, `W: …`, `O: …`, `T: …` oder deutsch
`Stärken: …`, `Schwächen: …`, `Chancen: …`, `Risiken: …`; mehrere Zeilen je Feld werden
zur Liste. Felder ohne Eintrag sind Schreibraum. `%` am Zeilenanfang macht einen Eintrag
im Arbeitsblatt zur Lücke. `height=` ist die Mindesthöhe jedes Felds, `topic=` steht als
Überschrift darüber. Raster und Parser: `diagram_field_grid`.
"""

from __future__ import annotations

from html import escape

from .diagram_field_grid import FieldEntries, FieldSpec, parse_fields, render_field_grid
from .diagram_text import ParseIssue

FIELDS = (
    FieldSpec("S", "Stärken", "S, intern, hilfreich"),
    FieldSpec("W", "Schwächen", "W, intern, hinderlich"),
    FieldSpec("O", "Chancen", "O, extern, hilfreich"),
    FieldSpec("T", "Risiken", "T, extern, hinderlich"),
)
"""Felder in Rasterreihenfolge; Kürzel und deutscher Titel sind beide als Zeilenanfang erlaubt."""


def parse(content) -> tuple[FieldEntries, list[ParseIssue]]:
    """Ordnet jede Zeile ihrem Feld zu; unbekannte Kürzel ergeben `SW002`."""
    return parse_fields(content, FIELDS, "SW002")


def is_empty(_options, _model) -> bool:
    """Nie leer: Ein Block ohne Einträge ist die leere Vorlage zum Ausfüllen."""
    return False


def render(options, content, include_solutions=False) -> str:
    """Setzt das Raster; ohne Einträge entsteht die leere Vorlage."""
    model, _issues = parse(content)
    topic = str((options or {}).get("topic") or "").strip()
    header = f"<div class='field-topic'>{escape(topic)}</div>" if topic else ""
    return render_field_grid("swot", options, FIELDS, model, include_solutions, default_height="3cm", header=header)

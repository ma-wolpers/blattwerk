"""`:::frayer`: Frayer-Modell, ein Begriff in der Mitte von vier Feldern.

Syntax: `term="Primzahl"` ist der Begriff. Je Zeile ein Eintrag mit Feld vorn:
`definition: …`, `eigenschaften: …`, `beispiele: …`, `gegenbeispiele: …` (Einzahl geht
auch). Felder ohne Eintrag sind Schreibraum, `%` am Zeilenanfang macht einen Eintrag im
Arbeitsblatt zur Lücke. Raster und Parser: `diagram_field_grid`.
"""

from __future__ import annotations

from .diagram_field_grid import FieldEntries, FieldSpec, parse_fields, render_field_grid
from .diagram_text import ParseIssue, make_cell, render_cell

FIELDS = (
    FieldSpec("definition", "Definition"),
    FieldSpec("eigenschaften", "Eigenschaften", aliases=("eigenschaft",)),
    FieldSpec("beispiele", "Beispiele", aliases=("beispiel",)),
    FieldSpec("gegenbeispiele", "Gegenbeispiele", aliases=("gegenbeispiel",)),
)


def parse(content) -> tuple[FieldEntries, list[ParseIssue]]:
    """Ordnet jede Zeile ihrem Feld zu; unbekannte Felder ergeben `FY002`."""
    return parse_fields(content, FIELDS, "FY002")


def is_empty(_options, _model) -> bool:
    """Nie leer: Ein Block ohne Einträge ist die Vorlage zum Ausfüllen."""
    return False


def check(collect, options, _model) -> None:
    """Warnt ohne Begriff (`FY003`): Ohne `term` fehlt die Mitte des Modells."""
    if not str((options or {}).get("term") or "").strip():
        collect.add("FY003", 'Das Frayer-Modell braucht einen Begriff, etwa `term="Primzahl"`.', anchor="FY003")


def render(options, content, include_solutions=False) -> str:
    """Setzt die vier Felder mit dem Begriff (Inline-Lücken erlaubt) in der Mitte."""
    model, _issues = parse(content)
    term = str((options or {}).get("term") or "").strip()
    center = render_cell(make_cell(term), include_solutions)[0] if term else ""
    return render_field_grid("frayer", options, FIELDS, model, include_solutions, default_height="3.5cm", center=f"<span>{center}</span>" if center else "")

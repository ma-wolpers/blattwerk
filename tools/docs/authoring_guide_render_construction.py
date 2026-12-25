"""Abschnitt „Konstruktionen“ der Arbeitsblatt-Anleitung, erzeugt aus der Befehlstabelle.

Die Befehle, ihre Formen, Beschreibungen und Beispiele stehen genau einmal in
`blattwerk/core/construction_commands*.py`; hier werden sie nur als Tabellen ausgegeben. Jedes
Beispiel ist durch `tests/test_construction_eval.py` geprüft (läuft nach
`EXAMPLE_PRELUDE` ohne Meldung), die Anleitung kann also kein kaputtes Beispiel zeigen.
"""

from __future__ import annotations

from blattwerk.core.construction_command_types import EXAMPLE_PRELUDE, KEYWORD_ALIASES
from blattwerk.core.construction_commands import COMMANDS, GROUPS, INDEX_KEYWORD
from blattwerk.core.construction_syntax import STYLE_KEYS

from authoring_guide_render_shared import _prose

_EXAMPLE = """```markdown
:::geometry width=12 height=8 scale=1cm unit=cm
construction: |
  A = (2, 1.5)
  B = (9, 1.5)
  C = Dreieckspunkt(A, B, a=5, b=6)
  V = Vieleck(A, B, C)
  c = Strecke(A, B) | label==
  α = Winkel(B, A, C) | label=?
  % U = Umkreismittelpunkt(A, B, C)
  % u = Umkreis(A, B, C) | line=dashed
:::
```"""


def _cell(text: str) -> str:
    """Tabellenzelle: senkrechte Striche maskiert, damit Stile wie ``| hidden`` die Tabelle nicht zerlegen."""
    return text.replace("|", "\\|")


def _group_table(group: str) -> str:
    """Tabelle aller Formen einer Befehlsgruppe (Form, Beschreibung, Beispiel)."""
    rows = ["| Form | Bedeutung | Beispiel |", "| --- | --- | --- |"]
    for spec in COMMANDS:
        if spec.group != group:
            continue
        for overload in spec.overloads:
            rows.append(f"| `{_cell(overload.form)}` | {_cell(overload.doc)} | `{_cell(overload.example)}` |")
    return "\n".join(rows)


def render_construction_section() -> str:
    """Abschnitt `construction` mit Sprache, Stil, Befehlstabellen je Gruppe und Beispiel.

    Returns:
        Markdown mit Unterüberschriften der Ebene 4 (unter `### construction`).
    """
    aliases = ", ".join(f"`{alias}` = `{key}`" for alias, key in KEYWORD_ALIASES.items())
    styles = ", ".join(f"`{key}`" for key in STYLE_KEYS)
    prelude = "\n".join(EXAMPLE_PRELUDE)
    parts = [
        _prose("geometry:construction"),
        f"Benannte Angaben dürfen griechisch geschrieben werden ({aliases}); die Nummer einer Lösung "
        f"steht als letztes Argument oder als `{INDEX_KEYWORD}=`.",
        f"#### Darstellung hinter `|`\n\n{_prose('geometry:construction_style')}\n\nStilangaben: {styles}.",
        f"#### Befehle\n\nDie Beispiele setzen diese Objekte voraus:\n\n```text\n{prelude}\n```",
    ]
    parts.extend(f"##### {group}\n\n{_group_table(group)}" for group in GROUPS)
    parts.append(f"#### Beispiel\n\n{_EXAMPLE}")
    return "\n\n".join(parts)

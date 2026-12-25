"""Kleine, von beiden Anleitungs-Renderern (Arbeitsblatt/Präsentation, Kurzentwurf)
gemeinsam genutzte Bausteine: der Autogen-Header, das Nachschlagen einzelner
Prosa-Abschnitte und das Fencen von Markdown-Beispielen.

`_prose()` greift bewusst über `import authoring_guide_prose` qualifiziert auf
`authoring_guide_prose.PROSE_SECTIONS` zu (nicht `from ... import PROSE_SECTIONS`)
-- nur so liest jeder Aufruf den aktuellen Stand des Moduls, auch wenn Tests
`authoring_guide_prose.PROSE_SECTIONS` per `monkeypatch` ersetzen.
"""

from __future__ import annotations

from blattwerk.core import authoring_guide_prose
from blattwerk.core.text_block_html import LETTER_LIST_PREFERENCE
from blattwerk.storage.user_preferences_specs import PREFERENCE_SPECS, TAB_LABELS

_AUTOGEN_HEADER = (
    "<!--\n"
    "Automatisch generiert aus blattwerk/core/markdown_conventions.py.\n"
    "NICHT VON HAND BEARBEITEN.\n"
    "Neu erzeugen: python tools/docs/generate_authoring_guides.py\n"
    "-->\n\n"
)


def _prose(key: str) -> str:
    return authoring_guide_prose.PROSE_SECTIONS[key]


def _letter_list_hint() -> str:
    """Satz zur Einstellung „Buchstabenliste“ für Kurzentwurf- und Material-Anleitung.

    Reiter, Beschriftung, Werte und Standard kommen aus `PREFERENCE_SPECS`,
    damit die Anleitung nicht veraltet, wenn die Einstellung umbenannt oder
    um einen Wert ergänzt wird.

    Returns:
        Ein Markdown-Satz mit führendem Leerzeichen, zum Anhängen an einen Absatz.
    """
    spec = PREFERENCE_SPECS[LETTER_LIST_PREFERENCE]
    values = " oder ".join(f"`{value} …`" for value in spec["values"])
    return (
        f" Ob eine Buchstabenliste (`a)`, `b)` … in der Quelle) als {values} gedruckt wird, stellst du unter "
        f"*Einstellungen → {TAB_LABELS[spec['tab']]} → {spec['label']}* ein (Standard `{spec['default']}`)."
    )


def _fenced(content: str) -> str:
    return f"```markdown\n{content.strip()}\n```"


def _render_inline_marks_section(catalog, document_type: str) -> str:
    """Rendert die Inline-Formatierungs-Referenz, gefiltert nach Dokumenttyp.

    Gemeinsam von beiden Anleitungs-Renderern genutzt (Arbeitsblatt/
    Präsentation UND Kurzentwurf) -- dieselbe `catalog.inline_marks`-Tabelle
    (`blattwerk/core/inline_markup/syntax.py`), nirgends ein zweites Mal
    aufgelistet. `document_type` filtert über `MarkerSpec.applies_to`; ein
    künftiger, wirklich dokumenttyp-spezifischer Marker würde hier
    automatisch nur in der passenden Anleitung erscheinen.
    """
    parts = []
    for mark in catalog.inline_marks:
        if document_type not in mark.applies_to:
            continue
        levels = " -> ".join(level.example for level in mark.levels)
        parts.append(f"- **{levels}**: {_prose(f'inline_mark:{mark.name}')}")
    return "\n".join(parts)

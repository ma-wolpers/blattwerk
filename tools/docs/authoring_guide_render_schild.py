"""Rendert die Schilder-Anleitung (`docs/nutzer/ANLEITUNG_SCHILD.md`).

Schilder (`.sbw`) haben keinen Blockdialekt, deshalb steht die Prosa hier
direkt statt in `authoring_guide_prose.PROSE_SECTIONS`. Alle *Fakten* --
erlaubte Werte, Standardwerte, Schnellstart -- kommen aber aus dem Code
(`schild_render`, `document_type_templates`), damit die Anleitung nicht
veralten kann: `generate_authoring_guides.py --check` schlägt an, sobald sich
dort etwas ändert.
"""

from __future__ import annotations

from app.core.document_type_registry import DOCUMENT_TYPE_SCHILD
from app.core.document_type_templates import build_new_document_content
from app.core.markdown_conventions import MarkdownConventionCatalog
from app.core.schild_render import (
    DEFAULT_GRID_MARGIN_MM,
    DEFAULT_MARGIN_MM,
    FONT_SIZE_MODES,
    MAX_COPIES,
    MAX_MARGIN_MM,
    ORIENTATIONS,
    PER_PAGE_CHOICES,
    SEPARATOR,
    SchildOptions,
    grid_shape,
)

from authoring_guide_render_shared import _AUTOGEN_HEADER, _fenced


def _values(values: tuple[str, ...]) -> str:
    """Formatiert erlaubte Werte als `a` / `b` (ein `|` bräche die Tabelle)."""
    return " / ".join(f"`{value}`" for value in values)


def _options_table() -> str:
    """Tabelle der Frontmatter-Optionen mit Standardwerten aus `SchildOptions`."""
    defaults = SchildOptions()
    rows = [
        ("ausrichtung", _values(ORIENTATIONS), f"`{defaults.ausrichtung}`", "A4 hochkant oder quer."),
        ("fett", "`ja` / `nein`", "`ja`" if defaults.fett else "`nein`", "Schrift fett oder normal."),
        (
            "rand",
            f"Zahl in mm (0–{MAX_MARGIN_MM:g})",
            f"`{DEFAULT_MARGIN_MM:g}`, bei mehreren pro Seite `{DEFAULT_GRID_MARGIN_MM:g}`",
            "Abstand zwischen Text und Schildrand auf allen Seiten (bei einem Schild pro Seite der Blattrand).",
        ),
        (
            "schriftgroesse",
            _values(FONT_SIZE_MODES),
            f"`{defaults.schriftgroesse}`",
            "`einheitlich`: alle Schilder gleich groß – so groß, dass auch das längste passt. "
            "`maximal`: jedes Schild für sich so groß wie möglich.",
        ),
        ("pro_seite", " / ".join(f"`{count}`" for count in PER_PAGE_CHOICES), f"`{defaults.pro_seite}`",
         "Schilder pro A4-Seite (siehe Abschnitt 4)."),
        ("kopien", f"ganze Zahl (1–{MAX_COPIES})", f"`{defaults.kopien}`",
         "Wie oft jedes Schild hintereinander gedruckt wird."),
    ]
    header = "| Option | Werte | Standard | Wirkung |\n| --- | --- | --- | --- |\n"
    return header + "\n".join(f"| `{key}` | {values} | {default} | {effect} |" for key, values, default, effect in rows)


def _grid_table() -> str:
    """Tabelle Anzahl → Raster hochkant/quer, berechnet über `grid_shape`."""
    rows = []
    for count in PER_PAGE_CHOICES:
        portrait = grid_shape(SchildOptions(pro_seite=count))
        landscape = grid_shape(SchildOptions(pro_seite=count, ausrichtung="quer"))
        rows.append(f"| `{count}` | {portrait[0]} × {portrait[1]} | {landscape[0]} × {landscape[1]} |")
    return "| `pro_seite` | hoch (Spalten × Zeilen) | quer (Spalten × Zeilen) |\n| --- | --- | --- |\n" + "\n".join(rows)


def render_schild_guide(catalog: MarkdownConventionCatalog) -> str:
    """Rendert die Schilder-Anleitung, deterministisch.

    Args:
        catalog: Wird nicht gebraucht (Schilder nutzen keine Katalogfakten);
            Signatur wie bei den anderen Anleitungs-Renderern.
    """
    del catalog
    example = build_new_document_content(DOCUMENT_TYPE_SCHILD, {})
    sections = [
        "# Schilder erstellen\n\n"
        "Ein Schilder-Dokument (`.sbw`) macht aus jedem Schild eine eigene A4-Seite, auf der nur "
        "der Text steht – mittig und so groß wie möglich. Typisch: Begriffe für eine Sortier- oder "
        "Zuordnungsaufgabe, Stationsschilder, Tafelüberschriften. Mit `pro_seite` passen auch "
        "mehrere Schilder auf eine Seite, z. B. als Kartenbogen zum Ausschneiden.",
        "## 1. Schnellstart\n\n" + _fenced(example),
        "## 2. Schilder trennen und formatieren\n\n"
        f"Schilder werden durch eine Zeile getrennt, die nur `{SEPARATOR}` enthält. Leerzeilen um "
        "den Trenner sind egal. Ein Zeilenumbruch *innerhalb* eines Schilds bleibt als Umbruch "
        "erhalten; sonst bricht Blattwerk nur zwischen Wörtern um – Wörter werden nie getrennt.\n\n"
        "Der Text kennt dieselbe Formatierung wie eine Kurzentwurf-Zelle: `**fett**`, `*kursiv*`, "
        "`==markiert==` usw., eine Zeile mit `- ` am Anfang ist ein Aufzählungspunkt, `1.` oder `a)` "
        "beginnen eine nummerierte Liste, eine Leerzeile beginnt einen neuen Absatz mit Abstand, "
        "`%% … %%` ist ein Kommentar, der nicht gedruckt wird. Reiner Text steht mittig; ein Schild "
        "mit Liste steht linksbündig als Block in der Mitte. Formeln (`$…$`) werden in Schildern "
        "nicht gesetzt und erscheinen wörtlich.",
        "## 3. Optionen im Frontmatter\n\n" + _options_table() + "\n\n"
        "Ungültige Werte gelten als Standardwert und werden gemeldet (`SBW003`).",
        "## 4. Mehrere Schilder pro Seite\n\n"
        "Mit `pro_seite` teilt Blattwerk jede A4-Seite in gleich große Felder. Ab zwei Schildern pro "
        "Seite trennen gestrichelte Schnittlinien die Felder, am Blattrand gibt es keine Linie. "
        "Mit `kopien` wird jedes Schild mehrmals direkt hintereinander gedruckt, z. B. "
        "`pro_seite: 12` und `kopien: 12` für einen vollen Bogen mit derselben Karte. Die letzte "
        "Seite darf unvollständig sein.\n\n" + _grid_table() + "\n\n"
        "Viele Drucker drucken die äußersten Millimeter des Blatts nicht. Bei kleinem `rand` können "
        "die äußeren Karten dort angeschnitten werden; dann `rand` etwas größer wählen.",
        "## 5. Wie die Schriftgröße bestimmt wird\n\n"
        "Blattwerk probiert für jedes Schild aus, wie groß der Text werden kann, ohne über den Rand "
        "zu laufen. Begrenzt wird das meist vom längsten einzelnen Wort (es muss in eine Zeile "
        "passen) oder bei langen Texten von der Höhe des Schilds. Vorschau und PDF sind dabei identisch.",
        "## 6. Warnungen\n\n"
        "- `SBW001`: Das Dokument enthält kein Schild.\n"
        f"- `SBW002`: Leeres Schild – meist ein doppeltes oder abschließendes `{SEPARATOR}`.\n"
        "- `SBW003`: Ungültige Option im Frontmatter.",
    ]
    return _AUTOGEN_HEADER + "\n\n" + "\n\n".join(sections) + "\n"

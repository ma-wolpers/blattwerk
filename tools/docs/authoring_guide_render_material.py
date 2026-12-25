"""Rendert die Material-Anleitung (`docs/nutzer/ANLEITUNG_MATERIAL.md`).

Material (`.mbw`) hat keinen Blockdialekt, deshalb steht die Prosa hier
direkt statt in `authoring_guide_prose.PROSE_SECTIONS`. Alle *Fakten* --
Unterarten, erlaubte Werte, Standardwerte, Raster, Schnellstart -- kommen aus
dem Code (`material.kinds`, `material.options`, `document_type_templates`),
damit die Anleitung nicht veralten kann: `generate_authoring_guides.py
--check` schlägt an, sobald sich dort etwas ändert.
"""

from __future__ import annotations

from blattwerk.core.document_type_registry import (
    DOCUMENT_TYPE_MATERIAL,
    PREVIEW_VARIANT_OVERVIEW,
    PREVIEW_VARIANT_WORKSHEET,
    VIEW_FILE_SUFFIXES,
    preview_variant_label,
)
from blattwerk.core.document_type_templates import build_new_document_content
from blattwerk.core.markdown_conventions import MarkdownConventionCatalog
from blattwerk.core.material.kind_domino import MIN_PAIRS
from blattwerk.core.material.kinds import DOMINO, KIND_KEY, KINDS, SCHILDER, MaterialKind
from blattwerk.core.material.options import (
    ALL_OPTIONS,
    FONT_SIZE_MODES,
    OPTION_BOLD,
    OPTION_COPIES,
    OPTION_FONT_SIZE,
    OPTION_MARGIN,
    OPTION_ORIENTATION,
    OPTION_PER_PAGE,
    OPTION_SHUFFLE,
    ORIENTATIONS,
    allowed_values_text,
    grid_shape,
    resolve_options,
)
from blattwerk.core.material.pairs import BLOCK_SEPARATOR, ESCAPED_SEPARATOR, PAIR_SEPARATOR
from blattwerk.core.material.source import SEPARATOR
from blattwerk.ui.export_content_choices import export_content_choices

from authoring_guide_render_shared import _AUTOGEN_HEADER, _fenced, _letter_list_hint

_EFFECTS = {
    OPTION_ORIENTATION: "A4 hochkant oder quer.",
    OPTION_BOLD: "Schrift fett oder normal.",
    OPTION_FONT_SIZE: "`einheitlich`: alle Felder gleich groß – so groß, dass auch das längste passt. "
    "`maximal`: jedes Feld für sich so groß wie möglich.",
    OPTION_PER_PAGE: "Karten pro A4-Seite (siehe Abschnitt 5).",
    OPTION_COPIES: "Wie oft jede Karte hintereinander gedruckt wird.",
    OPTION_MARGIN: "Abstand zwischen Text und Kartenrand auf allen Seiten (bei einer Karte pro Seite der Blattrand).",
    OPTION_SHUFFLE: "Startwert für die Reihenfolge: gleiche Zahl = gleiches Ergebnis, andere Zahl = neu gemischt "
    "(siehe Abschnitt 6).",
}
"""Wirkung je Option (redaktionell); die Werte selbst kommen aus `material.options`."""


def _code_values(values: tuple[str, ...]) -> str:
    """Formatiert Werte als `a` / `b` (ein `|` bräche die Tabelle)."""
    return " / ".join(f"`{value}`" for value in values)


def _option_values(name: str, kind: MaterialKind) -> str:
    """Erlaubte Werte einer Option für die Tabelle."""
    if name == OPTION_ORIENTATION:
        return _code_values(ORIENTATIONS)
    if name == OPTION_FONT_SIZE:
        return _code_values(FONT_SIZE_MODES)
    if name == OPTION_BOLD:
        return _code_values(("ja", "nein"))
    if name == OPTION_PER_PAGE:
        return _code_values(tuple(str(count) for count in kind.layout.per_page_choices))
    return allowed_values_text(name, kind.layout)


def _default_text(name: str, kind: MaterialKind) -> str:
    """Standardwert einer Option für eine Unterart, aus `resolve_options` ohne Frontmatter."""
    defaults = resolve_options({}, kind.layout, kind.options)
    if name == OPTION_MARGIN:
        layout = kind.layout
        if layout.default_per_page == 1 and layout.default_margin_mm != layout.default_grid_margin_mm:
            return f"`{layout.default_margin_mm:g}`, bei mehreren pro Seite `{layout.default_grid_margin_mm:g}`"
        return f"`{defaults.rand_mm:g}`"
    value = {
        OPTION_ORIENTATION: defaults.ausrichtung,
        OPTION_BOLD: "ja" if defaults.fett else "nein",
        OPTION_FONT_SIZE: defaults.schriftgroesse,
        OPTION_PER_PAGE: defaults.pro_seite,
        OPTION_COPIES: defaults.kopien,
        OPTION_SHUFFLE: defaults.mischen,
    }[name]
    return f"`{value}`"


def _kinds_table() -> str:
    """Tabelle der Unterarten (`art:`-Wert, Name, Zweck) aus der Registry."""
    rows = "\n".join(f"| `{kind.id}` | {kind.label} | {kind.description} |" for kind in KINDS)
    return f"| `{KIND_KEY}:` | Unterart | Wofür |\n| --- | --- | --- |\n" + rows


def _options_table() -> str:
    """Optionen mit Werten und je Unterart einer Spalte für den Standardwert.

    Gilt eine Option für eine Unterart nicht, steht dort „–“ (der Validator
    meldet sie dann mit `MBW005`).
    """
    header = "| Option | Werte | " + " | ".join(f"Standard {kind.label}" for kind in KINDS) + " | Wirkung |\n"
    header += "| --- | --- | " + " | ".join("---" for _kind in KINDS) + " | --- |\n"
    rows = []
    for name in ALL_OPTIONS:
        first = next(kind for kind in KINDS if name in kind.options)
        defaults = " | ".join(_default_text(name, kind) if name in kind.options else "–" for kind in KINDS)
        rows.append(f"| `{name}` | {_option_values(name, first)} | {defaults} | {_EFFECTS[name]} |")
    return header + "\n".join(rows)


def _grid_table(kind: MaterialKind) -> str:
    """Tabelle Anzahl → Raster einer Unterart, berechnet über `grid_shape`.

    Die Spalte „quer“ erscheint nur, wenn die Unterart `ausrichtung` kennt
    (Domino druckt immer hochkant).
    """
    landscape = OPTION_ORIENTATION in kind.options
    rows = []
    for count in kind.layout.per_page_choices:
        meta = {OPTION_PER_PAGE: count}
        cols, lines = grid_shape(resolve_options(meta, kind.layout, kind.options), kind.layout)
        row = f"| `{count}` | {cols} × {lines} |"
        if landscape:
            quer = grid_shape(resolve_options({**meta, OPTION_ORIENTATION: "quer"}, kind.layout, kind.options), kind.layout)
            row += f" {quer[0]} × {quer[1]} |"
        rows.append(row)
    if landscape:
        header = "| `pro_seite` | hoch (Spalten × Zeilen) | quer (Spalten × Zeilen) |\n| --- | --- | --- |\n"
    else:
        header = "| `pro_seite` | Spalten × Zeilen |\n| --- | --- |\n"
    return header + "\n".join(rows)


_DOMINO_EXAMPLE = f"""2,349 auf Zehntel {PAIR_SEPARATOR} 2,3
4,96 auf Ganze {PAIR_SEPARATOR} 5
0,451 auf Zehntel {PAIR_SEPARATOR} 0,5
{SEPARATOR}
**Runde** $\\frac{{7}}{{4}}$ auf Ganze.
{BLOCK_SEPARATOR}
2"""


def _domino_section() -> str:
    """Abschnitt zum Domino: Paar-Schreibweisen, Kette, Mischen, Raster; Fakten aus dem Code."""
    return (
        f"## 6. Domino: Paare schreiben\n\n"
        f"Ein Domino (`{KIND_KEY}: {DOMINO.id}`) besteht aus Paaren aus Aufgabe und Antwort. Blattwerk mischt "
        "sie zu einer geschlossenen Kette: Jede Karte zeigt links die Antwort der vorigen Karte und rechts "
        "eine neue Aufgabe, getrennt durch eine durchgezogene Linie; die Antwort der letzten Aufgabe steht "
        "auf der ersten Karte. Man kann also bei jeder Karte anfangen.\n\n"
        f"Ein Paar steht entweder in einer Zeile als `Aufgabe {PAIR_SEPARATOR} Antwort` (beliebig viele "
        f"Zeilen pro Abschnitt) oder als eigener Abschnitt mit einer Zeile `{BLOCK_SEPARATOR}`: darüber die "
        "Aufgabe, darunter die Antwort – so dürfen beide mehrzeilig sein und Listen enthalten. Beides lässt "
        f"sich mischen. Ein `{PAIR_SEPARATOR}` in einer Formel (`$|x|$`) trennt nicht; ein wörtliches "
        f"`{PAIR_SEPARATOR}` außerhalb einer Formel schreibt man `{ESCAPED_SEPARATOR}`.\n\n"
        + _fenced(_DOMINO_EXAMPLE)
        + "\n\n"
        f"`{OPTION_SHUFFLE}` bestimmt die Kette: Dieselbe Zahl ergibt immer dieselben Karten, Vorschau und "
        "Druck stimmen also überein; eine andere Zahl mischt neu, z. B. für eine zweite Gruppe. Auf dem "
        "Bogen stehen die Karten noch einmal anders gemischt, damit die Lösung nicht schon nebeneinander "
        f"liegt. `{OPTION_COPIES}` gibt es beim Domino nicht (jede Karte direkt hintereinander zerreißt die "
        "Sätze); für mehrere Sätze die PDF mehrfach drucken. Domino druckt immer hochkant in zwei Spalten:"
        "\n\n" + _grid_table(DOMINO) + "\n\n"
        f"Ein Domino braucht mindestens {MIN_PAIRS} Paare. Steht eine Aufgabe oder Antwort doppelt da, "
        "passen zwei Karten an dieselbe Stelle; das meldet Blattwerk als Warnung."
    )


def _views_section() -> str:
    """Abschnitt zu den Ansichten; Beschriftungen und Suffix aus der Registry, Tasten aus dem Exportdialog."""
    choices = export_content_choices(DOCUMENT_TYPE_MATERIAL, {})
    labels = ", ".join(choice.label for choice in choices[:-1]) + f" oder {choices[-1].label}"
    keys = ", ".join(choice.key.upper() for choice in choices)
    sheets = preview_variant_label(DOCUMENT_TYPE_MATERIAL, PREVIEW_VARIANT_WORKSHEET)
    overview = preview_variant_label(DOCUMENT_TYPE_MATERIAL, PREVIEW_VARIANT_OVERVIEW)
    suffix = VIEW_FILE_SUFFIXES[PREVIEW_VARIANT_OVERVIEW]
    return (
        f"## 8. Ansichten: {sheets} und {overview}\n\n"
        f"Die Vorschau schaltet zwischen **{sheets}** (zum Ausschneiden, wie gedruckt) und **{overview}** um "
        "(Tab-Taste oder Menü „Ansicht“). Die Übersicht ist das Blatt für die Lehrkraft: jede verschiedene "
        "Karte einmal, nummeriert und verkleinert, mit der Angabe, wie oft sie gedruckt wird, und darüber, "
        "wie viele Karten auf wie viele Druckbögen kommen. Beim Domino zeigt sie die Lösungskette: alle "
        "Karten in Kettenreihenfolge mit der Lösung jeder Aufgabe und der Nummer der nächsten Karte.\n\n"
        f"Im Export (Strg+E) wählt „Inhalt“ {labels} (Tasten {keys}). Die Übersicht "
        f"bekommt den Namenszusatz `{suffix}`, z. B. `karten.pdf` und `karten{suffix}.pdf`."
    )


def render_material_guide(catalog: MarkdownConventionCatalog) -> str:
    """Rendert die Material-Anleitung, deterministisch.

    Args:
        catalog: Wird nicht gebraucht (Material nutzt keine Katalogfakten);
            Signatur wie bei den anderen Anleitungs-Renderern.
    """
    del catalog
    example = build_new_document_content(DOCUMENT_TYPE_MATERIAL, {})
    sections = [
        "# Material erstellen\n\n"
        "Ein Material-Dokument (`.mbw`) erzeugt Druckbögen zum Ausschneiden. Jedes Material-Dokument "
        f"hat eine **Unterart**, die im Frontmatter unter `{KIND_KEY}:` steht und Pflicht ist. Ohne "
        "gültige Unterart wird nichts gedruckt. (Nicht zu verwechseln mit dem Block `:::material` "
        "in Arbeitsblättern.)",
        "## 1. Schnellstart\n\n" + _fenced(example),
        "## 2. Unterarten\n\n" + _kinds_table(),
        "## 3. Abschnitte trennen und formatieren\n\n"
        f"Abschnitte werden durch eine Zeile getrennt, die nur `{SEPARATOR}` enthält. Leerzeilen um "
        "den Trenner sind egal. Bei Schildern und Karten ist jeder Abschnitt eine Karte. Ein Zeilenumbruch "
        "*innerhalb* eines Abschnitts bleibt als Umbruch erhalten; sonst bricht Blattwerk nur zwischen "
        "Wörtern um – Wörter werden nie getrennt.\n\n"
        "Der Text kennt dieselbe Formatierung wie eine Kurzentwurf-Zelle: `**fett**`, `*kursiv*`, "
        "`==markiert==` usw., eine Zeile mit `- ` am Anfang ist ein Aufzählungspunkt, `1.` oder `a)` "
        "beginnen eine nummerierte Liste, eine Leerzeile beginnt einen neuen Absatz mit Abstand, "
        "`%% … %%` ist ein Kommentar, der nicht gedruckt wird. Reiner Text steht mittig; ein Feld "
        "mit Liste steht linksbündig als Block in der Mitte."
        + _letter_list_hint()
        + "\n\n"
        "Formeln in LaTeX-Schreibweise (`$\\frac{7}{4}$`, `$2{,}35 \\approx 2{,}4$`) werden gesetzt wie im "
        "Kurzentwurf: auch `$$…$$` steht im Text, nicht als eigene Zeile. Eine Formel wird nie umbrochen; "
        "passt sie nicht in die Zeile, wird die Schrift kleiner, wie bei einem langen Wort.",
        "## 4. Optionen im Frontmatter\n\n" + _options_table() + "\n\n"
        "Ungültige Werte gelten als Standardwert und werden gemeldet (`MBW004`).",
        "## 5. Mehrere Karten pro Seite\n\n"
        "Mit `pro_seite` teilt Blattwerk jede A4-Seite in gleich große Felder. Ab zwei Karten pro "
        "Seite trennen gestrichelte Schnittlinien die Felder, am Blattrand gibt es keine Linie. "
        "Mit `kopien` wird jede Karte mehrmals direkt hintereinander gedruckt, z. B. "
        "`pro_seite: 12` und `kopien: 12` für einen vollen Bogen mit derselben Karte. Die letzte "
        "Seite darf unvollständig sein. Schilder und Karten teilen dasselbe Raster (Domino: Abschnitt 6):\n\n" + _grid_table(SCHILDER) + "\n\n"
        "Viele Drucker drucken die äußersten Millimeter des Blatts nicht. Bei kleinem `rand` können "
        "die äußeren Karten dort angeschnitten werden; dann `rand` etwas größer wählen.",
        _domino_section(),
        "## 7. Wie die Schriftgröße bestimmt wird\n\n"
        "Blattwerk probiert für jedes Feld aus, wie groß der Text werden kann, ohne über den Rand "
        "zu laufen. Begrenzt wird das meist vom längsten einzelnen Wort (es muss in eine Zeile "
        "passen) oder bei langen Texten von der Höhe des Felds. Vorschau und PDF sind dabei identisch.",
        _views_section(),
        "## 9. Meldungen\n\n"
        f"- `MBW001`: `{KIND_KEY}:` fehlt oder nennt keine bekannte Unterart (Fehler).\n"
        "- `MBW002`: Das Dokument enthält keinen Inhalt (Fehler).\n"
        f"- `MBW003`: Leerer Abschnitt – meist ein doppeltes oder abschließendes `{SEPARATOR}`.\n"
        "- `MBW004`: Ungültiger Wert einer Option im Frontmatter.\n"
        "- `MBW005`: Option, die die gewählte Unterart nicht kennt.\n"
        "- `MBW006`: Das Dokument enthält Formeln. Vorschau und PDF setzen sie auch ohne Internet; nur eine "
        "exportierte HTML-Datei braucht beim Öffnen Internet (erscheint nur beim HTML-Export).\n"
        f"- `MBW007`: Aus einer Zeile oder einem Block wird kein Domino-Paar (kein oder mehr als ein "
        f"`{PAIR_SEPARATOR}`, leere Hälfte, mehrere `{BLOCK_SEPARATOR}`) (Fehler).\n"
        f"- `MBW008`: Weniger als {MIN_PAIRS} Domino-Paare (Fehler).\n"
        "- `MBW009`: Eine Domino-Aufgabe oder -Antwort kommt doppelt vor.",
        "## 10. Alte Schilder-Dateien (`.sbw`) umstellen\n\n"
        "Die Endung `.sbw` gibt es nicht mehr; Schilder sind jetzt Material mit "
        f"`{KIND_KEY}: {SCHILDER.id}`. Öffnet man eine `.sbw` in Blattwerk, bietet eine Leiste über der "
        "Vorschau die Umstellung an („Jetzt migrieren“, danach „Rückgängig“). Ganze Ordner stellt "
        "`python tools/migrate_file_extensions.py --root <Ordner>` um (erst Probelauf, dann mit "
        "`--write --run <Lauf>`; `--undo` macht es rückgängig). Dabei ändert sich nur das Frontmatter "
        f"(`document_type: material`, `{KIND_KEY}: {SCHILDER.id}`) und die Endung.",
    ]
    return _AUTOGEN_HEADER + "\n\n" + "\n\n".join(sections) + "\n"

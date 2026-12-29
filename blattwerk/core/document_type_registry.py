"""Dokumenttyp-Registry: reine Daten- und Capability-Beschreibung je Dokumenttyp.

Die Dateiendung ist die einzige Typidentität einer gespeicherten Datei
(Invariante I1, siehe `document_semantics.py`). Diese Registry beschreibt nur,
*was* ein Typ kann -- sie enthält bewusst keine Builder, keine Renderer und
keine UI-Importe (keine Importzyklen, kein God Object). Templates liegen in
`document_type_templates.py`, Renderer fragen hier nur Capabilities ab.

Typbedingtes Verhalten, das früher am Frontmatter-Feld `mode` hing
(`presentation`, `test`), steht ausschließlich hier als benannte Capability:

* `slide_layout` -- Folien-Layout (früher `mode: presentation`).
* `solution_display` -- wie Lösungsinhalt erscheint: als eigene
  Lösungsfassung mit Umschalter (Arbeitsblatt, Klausur), pro Block nach
  dessen `mode` (Präsentation: alles sichtbar, lösungsfähige Blöcke zeigen
  ihre Lösungen nur mit `mode=solution`) oder gar nicht.
* `work_hints` -- ob Sozialform-Icons gerendert werden (früher fehlten sie
  bei `mode: test`; jetzt nur bei Klausuren).
* `help_cards`, `evaluation`, `operator_legend`, `points` -- ob es
  Lernhilfen, Bewertungstabelle, Operatorentabelle bzw. Punkte/Erwartungen
  gibt. Welche Blöcke davon abhängen, steht in `block_availability`.
* `points_entry` -- ob Punkte in einem Kasten mit Schreibfeld stehen (Klausur).
* `design_defaults` -- welche Gestaltungs-Voreinstellungen (Farbprofil, Tönung)
  ein Tab dieses Typs bekommt: `general` oder eigene für `exam` (meist s/w gedruckt).

`export_formats` beschreibt nur, welche Formate ein Typ unterstützt, in
UI-Reihenfolge. Das ist ausdrücklich **keine** Export-Format-Registry: die
Format-Implementierungen bleiben in den Exportdialogen.
"""

from __future__ import annotations

from dataclasses import dataclass

DOCUMENT_TYPE_WORKSHEET = "worksheet"
DOCUMENT_TYPE_PRESENTATION = "presentation"
DOCUMENT_TYPE_EXAM = "exam"
DOCUMENT_TYPE_KURZENTWURF = "kurzentwurf"
DOCUMENT_TYPE_MATERIAL = "material"
DOCUMENT_TYPE_MARKDOWN = "markdown"

PIPELINE_WORKSHEET = "worksheet"
PIPELINE_KURZENTWURF = "kurzentwurf"
PIPELINE_MATERIAL = "material"
PIPELINE_MARKDOWN = "markdown"

PREVIEW_VARIANT_WORKSHEET = "worksheet"
PREVIEW_VARIANT_SOLUTION = "solution"
PREVIEW_VARIANT_EXPECTATION = "expectation"
PREVIEW_VARIANT_OVERVIEW = "overview"
"""Ansichten der Vorschau. Dieselben Tokens nutzt der Exportdialog als Inhalts-Modus
(`export_dialog_worksheet.py`), damit die Vorschau-Ansicht direkt als Vorauswahl taugt."""

PREVIEW_VARIANT_LABELS = {
    PREVIEW_VARIANT_WORKSHEET: "Aufgabe",
    PREVIEW_VARIANT_SOLUTION: "Lösung",
    PREVIEW_VARIANT_EXPECTATION: "Erwartungshorizont",
    PREVIEW_VARIANT_OVERVIEW: "Übersicht",
}
"""Beschriftungen der Vorschau-Ansichten: einzige Quelle für Toolbar-Radios, Menü „Ansicht“ und
Exportdialog. Die Hauptansicht `worksheet` beschriftet jeder Typ selbst (`main_view_label`), deshalb
immer über `preview_variant_label` lesen."""

VIEW_FILE_SUFFIXES = {
    PREVIEW_VARIANT_EXPECTATION: "_erwartungshorizont",
    PREVIEW_VARIANT_OVERVIEW: "_uebersicht",
}
"""Feste Dateinamen-Suffixe der Ansichten im Export. Die Lösung fehlt hier mit Absicht: ihr Suffix
ist eine Einstellung (`solution_suffix`, Standard `DEFAULT_SOLUTION_SUFFIX`, gelesen über
`solution_file_suffix`)."""

SOLUTION_SUFFIX_PREFERENCE = "solution_suffix"
DEFAULT_SOLUTION_SUFFIX = "_loesung"


def solution_file_suffix(preferences) -> str:
    """Dateinamen-Suffix der Lösungs-PDF aus den Einstellungen; leer oder fehlend ergibt den Standard.

    Die eine Regel für Exportdialog und Klausur-Manifest (``solution_layout``), damit
    beide dieselbe Datei meinen.

    Example:
        >>> solution_file_suffix({})
        '_loesung'
        >>> solution_file_suffix({"solution_suffix": "_L"})
        '_L'
    """
    return str((preferences or {}).get(SOLUTION_SUFFIX_PREFERENCE) or DEFAULT_SOLUTION_SUFFIX)

VIEW_EXPORT_FORMATS = {
    PREVIEW_VARIANT_EXPECTATION: ("pdf", "html"),
}
"""Ansichten, die nur einen Teil der Exportformate haben; alle anderen haben alle Formate ihres Typs."""

SOLUTION_DISPLAY_VERSION = "version"
SOLUTION_DISPLAY_PER_BLOCK = "per_block"
SOLUTION_DISPLAY_NONE = "none"
"""Werte von `DocumentTypeSpec.solution_display`: eigene Lösungsfassung (Umschalter in
Vorschau/Export), Lösungen pro Block nach `mode` (ohne Umschalter) oder keine Lösungen."""

DESIGN_DEFAULTS_GENERAL = "general"
DESIGN_DEFAULTS_EXAM = "exam"
"""Werte von `DocumentTypeSpec.design_defaults`: allgemeine oder Klausur-Voreinstellungen."""


@dataclass(frozen=True)
class DocumentTypeSpec:
    """Daten und Capabilities eines Dokumenttyps.

    Attributes:
        id: Kanonischer Typname (auch kanonischer `document_type`-Wert).
        extension: Dateiendung inkl. Punkt, kleingeschrieben.
        label: Anzeigename in der UI.
        pipeline: Welche Render-/Validierungs-Pipeline zuständig ist.
        export_formats: Unterstützte Exportformate in UI-Reihenfolge.
        default_filename: Vorschlag im Neu-Dialog.
        new_document_title: Titel im Template eines neuen Dokuments.
        new_dialog_title: Titel des Speichern-Dialogs beim Neu-Anlegen.
        blocks: Ob `:::`-Blöcke und Kontrollmarker Blattwerk-Semantik haben.
        solution_display: `SOLUTION_DISPLAY_*` -- eigene Lösungsfassung,
            Lösungen pro Block oder keine.
        slide_layout: Ob das Folien-Layout gilt.
        work_hints: Ob Sozialform-Icons gerendert werden.
        aid_split: Ob der Hilfsmittel-Trenner `--hm` wirkt.
        evaluation: Ob `:::evaluation` verfügbar ist.
        marker_required: Ob der Konsistenzmarker `document_type` Pflicht ist.
        expectation_horizon: Ob ein Erwartungshorizont exportiert werden kann.
        empty_answer_hint: Ob leere Antwortblöcke als Best-Practice-Hinweis
            (AN005) gemeldet werden. In Klausuren nicht: Antwortfelder sind dort
            absichtlich leer, die Lösung steht in `:::solution`.
        operator_legend: Ob `:::operators:::` eine Operatorentabelle rendert
            und fehlende Tabellen gemeldet werden (OPR004–OPR008). Sonst
            rendert der Block nichts und es gibt OPR007.
        help_cards: Ob Lernhilfen (`:::help`) vorgesehen sind; sonst BL012.
        points: Ob Punkte und Erwartungen (`:::expectation`) geprüft werden
            (PK-/SL-Codes); sonst meldet ein Erwartungsblock BL018.
        points_entry: Ob die Punkte am Aufgaben- und Teilaufgabenkopf in einem
            Kasten mit Schreibfeld stehen (`  / 2 P`), damit die Lehrkraft die
            erreichten Punkte direkt davor einträgt. Nur in Klausuren; im
            Arbeitsblatt bleibt die schlichte Angabe.
        overview: Ob es die Ansicht `overview` gibt (Material: Lehrkraftblatt
            neben den Druckbögen, z. B. alle Karten einmal klein oder die
            Domino-Lösungskette).
        main_view_label: Beschriftung der Hauptansicht `worksheet` in
            Toolbar, Menü und Exportdialog („Aufgabe“, bei Material
            „Druckbögen“).
        design_defaults: Gruppe der Gestaltungs-Voreinstellungen
            (`DESIGN_DEFAULTS_*`). Klausuren haben eigene (Standard schwarz-weiß
            ohne Tönung), weil sie meist gedruckt werden; die Zuordnung zu den
            Einstellungsschlüsseln steht in `blattwerk/ui/design_defaults.py`.
    """

    id: str
    extension: str
    label: str
    pipeline: str
    export_formats: tuple[str, ...]
    default_filename: str
    new_document_title: str
    new_dialog_title: str
    blocks: bool
    solution_display: str
    slide_layout: bool
    work_hints: bool
    aid_split: bool
    evaluation: bool
    marker_required: bool
    expectation_horizon: bool = False
    empty_answer_hint: bool = True
    operator_legend: bool = False
    help_cards: bool = False
    points: bool = False
    points_entry: bool = False
    overview: bool = False
    main_view_label: str = PREVIEW_VARIANT_LABELS[PREVIEW_VARIANT_WORKSHEET]
    design_defaults: str = DESIGN_DEFAULTS_GENERAL


DOCUMENT_TYPE_SPECS: tuple[DocumentTypeSpec, ...] = (
    DocumentTypeSpec(
        id=DOCUMENT_TYPE_WORKSHEET,
        extension=".abw",
        label="Arbeitsblatt",
        pipeline=PIPELINE_WORKSHEET,
        export_formats=("pdf", "html", "png", "pngzip"),
        default_filename="arbeitsblatt.abw",
        new_document_title="Neues Arbeitsblatt",
        new_dialog_title="Neues Aufgabenblatt anlegen",
        blocks=True,
        solution_display=SOLUTION_DISPLAY_VERSION,
        help_cards=True,
        points=True,
        slide_layout=False,
        work_hints=True,
        aid_split=False,
        evaluation=True,
        marker_required=True,
        operator_legend=True,
    ),
    DocumentTypeSpec(
        id=DOCUMENT_TYPE_PRESENTATION,
        extension=".pbw",
        label="Präsentation",
        pipeline=PIPELINE_WORKSHEET,
        export_formats=("pdf", "html", "png", "pngzip", "pptx"),
        default_filename="praesentation.pbw",
        new_document_title="Neue Präsentation",
        new_dialog_title="Neue Präsentation anlegen",
        blocks=True,
        solution_display=SOLUTION_DISPLAY_PER_BLOCK,
        slide_layout=True,
        work_hints=True,
        aid_split=False,
        evaluation=False,
        marker_required=True,
    ),
    DocumentTypeSpec(
        id=DOCUMENT_TYPE_EXAM,
        extension=".kbw",
        label="Klausur",
        pipeline=PIPELINE_WORKSHEET,
        export_formats=("pdf", "html", "png", "pngzip"),
        default_filename="klausur.kbw",
        new_document_title="Neue Klausur",
        new_dialog_title="Neue Klausur anlegen",
        blocks=True,
        solution_display=SOLUTION_DISPLAY_VERSION,
        help_cards=True,
        points=True,
        points_entry=True,
        design_defaults=DESIGN_DEFAULTS_EXAM,
        slide_layout=False,
        work_hints=False,
        aid_split=True,
        evaluation=True,
        marker_required=True,
        expectation_horizon=True,
        empty_answer_hint=False,
        operator_legend=True,
    ),
    DocumentTypeSpec(
        id=DOCUMENT_TYPE_KURZENTWURF,
        extension=".ebw",
        label="Kurzentwurf",
        pipeline=PIPELINE_KURZENTWURF,
        export_formats=("pdf", "html", "png", "pngzip"),
        default_filename="kurzentwurf.ebw",
        new_document_title="Neuer Kurzentwurf",
        new_dialog_title="Neuen Kurzentwurf anlegen",
        blocks=False,
        solution_display=SOLUTION_DISPLAY_NONE,
        slide_layout=False,
        work_hints=True,
        aid_split=False,
        evaluation=False,
        marker_required=True,
    ),
    DocumentTypeSpec(
        id=DOCUMENT_TYPE_MATERIAL,
        extension=".mbw",
        label="Material",
        pipeline=PIPELINE_MATERIAL,
        export_formats=("pdf", "html", "png", "pngzip"),
        default_filename="material.mbw",
        new_document_title="Neues Material",
        new_dialog_title="Neues Material anlegen",
        blocks=False,
        solution_display=SOLUTION_DISPLAY_NONE,
        slide_layout=False,
        work_hints=False,
        aid_split=False,
        evaluation=False,
        marker_required=True,
        overview=True,
        main_view_label="Druckbögen",
    ),
    DocumentTypeSpec(
        id=DOCUMENT_TYPE_MARKDOWN,
        extension=".md",
        label="Markdown",
        pipeline=PIPELINE_MARKDOWN,
        export_formats=("pdf", "html", "png", "pngzip"),
        default_filename="dokument.md",
        new_document_title="Neues Dokument",
        new_dialog_title="Neues Markdown-Dokument anlegen",
        blocks=False,
        solution_display=SOLUTION_DISPLAY_NONE,
        slide_layout=False,
        work_hints=True,
        aid_split=False,
        evaluation=False,
        marker_required=False,
    ),
)

_SPECS_BY_ID = {spec.id: spec for spec in DOCUMENT_TYPE_SPECS}
_SPECS_BY_EXTENSION = {spec.extension: spec for spec in DOCUMENT_TYPE_SPECS}

KNOWN_DOCUMENT_TYPES: tuple[str, ...] = tuple(spec.id for spec in DOCUMENT_TYPE_SPECS)
BLATTWERK_DOCUMENT_TYPES: tuple[str, ...] = tuple(
    spec.id for spec in DOCUMENT_TYPE_SPECS if spec.marker_required
)
"""Die fünf Blattwerk-Typen (alle außer schlichtem Markdown), in UI-Reihenfolge."""
BLATTWERK_EXTENSIONS: tuple[str, ...] = tuple(
    spec.extension for spec in DOCUMENT_TYPE_SPECS if spec.marker_required
)


def spec_for_type(document_type: str) -> DocumentTypeSpec:
    """Liefert die Spec eines kanonischen Typnamens.

    Raises:
        KeyError: bei unbekanntem Typ -- Aufrufer müssen kanonische Typen
            aus `document_semantics` übergeben, nie Rohwerte.
    """
    return _SPECS_BY_ID[document_type]


def spec_for_extension(extension: str) -> DocumentTypeSpec | None:
    """Liefert die Spec zu einer Dateiendung (ohne Rücksicht auf Groß/Klein) oder ``None``."""
    return _SPECS_BY_EXTENSION.get(str(extension or "").lower())


def has_slide_layout(document_type: str) -> bool:
    """Ob für den Typ das Folien-Layout gilt (unbekannte Typen: nein)."""
    spec = _SPECS_BY_ID.get(document_type)
    return bool(spec and spec.slide_layout)


BELOW_TITLE_HEADING_OFFSET = 1
"""Versatz, mit dem `#` im Inhalt unter einem ``<h1>``-Dokumenttitel landet (``<h2>``)."""


def content_heading_offset(document_type: str) -> int:
    """Um wie viele Ebenen Markdown-Überschriften im Blockinhalt tiefer gesetzt werden.

    Ohne Folien-Layout setzt `blatt_kern_layout_render.render_html` den `Titel` als
    ``<h1>``; ein ``#`` im Inhalt wird dann ``<h2>`` usw., damit es nicht wie der
    Dokumenttitel aussieht. Folien zeigen den Titel nur in der Kopfzeile, dort bleibt
    ``#`` die oberste Folienüberschrift. Abgeleitet aus `has_slide_layout`, damit
    Titel-Regel und Versatz nicht auseinanderlaufen.
    """
    return 0 if has_slide_layout(document_type) else BELOW_TITLE_HEADING_OFFSET


def shows_work_hints(document_type: str) -> bool:
    """Ob Sozialform-Icons gerendert werden (unbekannte Typen: ja, wie Arbeitsblatt)."""
    spec = _SPECS_BY_ID.get(document_type)
    return True if spec is None else spec.work_hints


def design_defaults_group(document_type: str | None) -> str:
    """Gruppe der Gestaltungs-Voreinstellungen eines Typs (unbekannt/``None``: allgemein)."""
    spec = _SPECS_BY_ID.get(document_type)
    return DESIGN_DEFAULTS_GENERAL if spec is None else spec.design_defaults


def shows_points_entry(document_type: str | None) -> bool:
    """Ob Punkte in einem Kasten mit Schreibfeld stehen (unbekannte Typen: nein, wie Arbeitsblatt)."""
    spec = _SPECS_BY_ID.get(document_type)
    return False if spec is None else spec.points_entry


def shows_empty_answer_hint(document_type: str | None) -> bool:
    """Ob leere Antwortblöcke gemeldet werden (AN005; unbekannte Typen: ja, wie Arbeitsblatt)."""
    spec = _SPECS_BY_ID.get(document_type)
    return True if spec is None else spec.empty_answer_hint


def shows_operator_legend(document_type: str | None) -> bool:
    """Ob `:::operators:::` eine Operatorentabelle rendert (unbekannte Typen: nein)."""
    spec = _SPECS_BY_ID.get(document_type)
    return bool(spec and spec.operator_legend)


def solutions_renderable(document_type: str) -> bool:
    """Ob es eine eigene Lösungsfassung mit Umschalter gibt (unbekannte Typen: ja)."""
    spec = _SPECS_BY_ID.get(document_type)
    return True if spec is None else spec.solution_display == SOLUTION_DISPLAY_VERSION


def solutions_per_block(document_type: str | None) -> bool:
    """Ob jeder Block selbst über seine Lösungen entscheidet (Präsentation; unbekannte Typen: nein).

    Dann sind alle Blöcke sichtbar, `:::solution` eingeschlossen; lösungsfähige
    Blöcke zeigen ihre Lösungen nur mit `mode=solution`
    (`blatt_kern_shared_blocks.block_shows_solutions`).
    """
    spec = _SPECS_BY_ID.get(document_type)
    return bool(spec and spec.solution_display == SOLUTION_DISPLAY_PER_BLOCK)


def has_help_cards(document_type: str | None) -> bool:
    """Ob Lernhilfen vorgesehen sind (unbekannte Typen: ja, wie bisher ohne BL012)."""
    spec = _SPECS_BY_ID.get(document_type)
    return True if spec is None else spec.help_cards


def has_evaluation(document_type: str | None) -> bool:
    """Ob `:::evaluation` verfügbar ist (unbekannte Typen: nein)."""
    spec = _SPECS_BY_ID.get(document_type)
    return bool(spec and spec.evaluation)


def has_points(document_type: str | None) -> bool:
    """Ob Punkte und Erwartungen geprüft werden (unbekannte Typen: nein)."""
    spec = _SPECS_BY_ID.get(document_type)
    return bool(spec and spec.points)


def preview_variants(document_type: str | None) -> tuple[str, ...]:
    """Die Vorschau-Ansichten eines Typs in UI- und Tab-Reihenfolge -- einzige Quelle dafür.

    Immer `worksheet` (die normale Ansicht); dazu `solution`, wenn der Typ über
    die Worksheet-Pipeline läuft und eine Lösungsfassung hat, `expectation`,
    wenn er einen Erwartungshorizont hat (Klausur), und `overview`, wenn er
    eine Übersicht hat (Material). Toolbar, Tab-Taste, Tab-Zustand,
    Vorschau-Rendering und Exportdialog fragen alle hier bzw. über
    `coerce_preview_variant`/`next_preview_variant`.

    Args:
        document_type: kanonischer Typ; ``None`` oder unbekannt ergibt nur
            `worksheet` (ohne bekannten Typ gibt es keine Lösungsfassung).
    """
    spec = _SPECS_BY_ID.get(document_type)
    if spec is None:
        return (PREVIEW_VARIANT_WORKSHEET,)
    variants = [PREVIEW_VARIANT_WORKSHEET]
    worksheet_pipeline = spec.pipeline == PIPELINE_WORKSHEET
    if worksheet_pipeline and spec.solution_display == SOLUTION_DISPLAY_VERSION:
        variants.append(PREVIEW_VARIANT_SOLUTION)
    if worksheet_pipeline and spec.expectation_horizon:
        variants.append(PREVIEW_VARIANT_EXPECTATION)
    if spec.overview:
        variants.append(PREVIEW_VARIANT_OVERVIEW)
    return tuple(variants)


def preview_variant_label(document_type: str | None, variant: str) -> str:
    """Beschriftung einer Ansicht für einen Typ -- einzige Stelle, die Ansichten beschriftet.

    Die Hauptansicht `worksheet` heißt je Typ anders (`main_view_label`:
    „Aufgabe“, bei Material „Druckbögen“); alle anderen Ansichten haben eine
    feste Beschriftung (`PREVIEW_VARIANT_LABELS`). Ein unbekannter Typ bekommt
    die Standardbeschriftung.
    """
    spec = _SPECS_BY_ID.get(document_type)
    if variant == PREVIEW_VARIANT_WORKSHEET and spec is not None:
        return spec.main_view_label
    return PREVIEW_VARIANT_LABELS[variant]


def export_pair(document_type: str | None) -> tuple[str, str] | None:
    """Die zwei Ansichten, die „Beides“ im Export schreibt, oder ``None`` ohne „Beides“.

    Aufgabe + Lösung bei Typen mit Lösungsfassung, Druckbögen + Übersicht bei
    Material. Der Erwartungshorizont gehört nie zu „Beides“ (eigener Export).
    """
    variants = preview_variants(document_type)
    for second in (PREVIEW_VARIANT_SOLUTION, PREVIEW_VARIANT_OVERVIEW):
        if second in variants:
            return (PREVIEW_VARIANT_WORKSHEET, second)
    return None


def coerce_preview_variant(document_type: str | None, variant: str | None) -> str:
    """`variant`, wenn der Typ diese Vorschau-Ansicht hat, sonst `worksheet`.

    Ersetzt die früher an vier UI-Stellen wiederholte Regel „ohne
    Lösungsfassung zurück auf Aufgabe“ und deckt den Erwartungshorizont mit ab.
    """
    return variant if variant in preview_variants(document_type) else PREVIEW_VARIANT_WORKSHEET


def next_preview_variant(document_type: str | None, variant: str | None) -> str:
    """Die zyklisch nächste Vorschau-Ansicht (Tab-Taste); bei nur einer Ansicht bleibt sie.

    Eine für den Typ unbekannte `variant` zählt wie `worksheet`, die Antwort
    ist dann die zweite Ansicht.
    """
    variants = preview_variants(document_type)
    current = variants.index(coerce_preview_variant(document_type, variant))
    return variants[(current + 1) % len(variants)]

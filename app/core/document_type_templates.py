"""Inhalte neuer Dokumente je Dokumenttyp (getrennt von der reinen Daten-Registry).

Jedes Blattwerk-Template schreibt den kanonischen Konsistenzmarker
`document_type` (Invariante I2) -- schlichtes Markdown bekommt keinen. Ein
Frontmatter-Feld `mode` gibt es nicht mehr (I3): ob z. B. Sozialform-Icons
erscheinen oder das Folien-Layout gilt, folgt allein aus dem Typ.
"""

from __future__ import annotations

from typing import Callable, Mapping

from .document_type_registry import (
    DOCUMENT_TYPE_EXAM,
    DOCUMENT_TYPE_KURZENTWURF,
    DOCUMENT_TYPE_MARKDOWN,
    DOCUMENT_TYPE_PRESENTATION,
    DOCUMENT_TYPE_MATERIAL,
    DOCUMENT_TYPE_WORKSHEET,
    spec_for_type,
)
from .inline_markup.syntax import marker_spec_by_name
from .material.kinds import KIND_IDS, KIND_KEY, SCHILDER

_COMMENT_DELIMITER = marker_spec_by_name("comment").levels[0].delimiter
"""`%%` aus der Inline-Syntax-Registry (eine Quelle mit Parser und Editor-Taste)."""

_EXPORT_HIDDEN_NOTE = "Kommentar: nur im Quelltext sichtbar, erscheint nicht im Export."
"""Beispielkommentar der Vorlagen, deren Kommentare nirgends ausgegeben werden."""


def _comment_line(text: str) -> str:
    """Eine eigenständige Kommentarzeile im Blattwerk-Dialekt (``%% text %%`` + Zeilenumbruch).

    Jede Vorlage, deren Format `%%`-Kommentare kennt, zeigt so ein Beispiel
    (Arbeitsblatt, Präsentation, Klausur, Kurzentwurf). Eine Zeile, die nur
    aus einem Kommentar besteht, verschwindet beim Rendern spurlos
    (`drop_comment_only_lines`) und ist nie Struktur
    (`comment_only_line_indices`), darf also überall stehen.

    Example:
        >>> _comment_line("Notiz")
        '%% Notiz %%\\n'
    """
    return f"{_COMMENT_DELIMITER} {text} {_COMMENT_DELIMITER}\n"


def get_new_document_title(document_type: str, preferences: Mapping[str, object] | None = None) -> str:
    """Titel eines neuen Dokuments, optional mit dem Präfix aus den Einstellungen."""
    user_preferences = preferences if isinstance(preferences, Mapping) else {}
    title_prefix = str(user_preferences.get("new_doc_title_prefix", "") or "").strip()
    base_title = spec_for_type(document_type).new_document_title
    if title_prefix:
        return f"{title_prefix} {base_title}".strip()
    return base_title


def build_new_document_content(document_type: str, preferences: Mapping[str, object] | None = None) -> str:
    """Startinhalt eines neuen Dokuments des gegebenen (kanonischen) Typs."""
    user_preferences = preferences if isinstance(preferences, Mapping) else {}
    return TEMPLATE_BUILDERS[spec_for_type(document_type).id](user_preferences)


def get_new_document_dialog_defaults(document_type: str) -> tuple[str, str]:
    """Titel des Speichern-Dialogs und vorgeschlagener Dateiname (mit Typ-Endung)."""
    spec = spec_for_type(document_type)
    return spec.new_dialog_title, spec.default_filename


def _common_metadata_lines(document_type: str, preferences: Mapping[str, object]) -> list[str]:
    """Gemeinsamer Frontmatter-Kopf der Arbeitsblatt-Pipeline-Typen."""
    default_subject = str(preferences.get("default_subject", "") or "").strip() or "Fach eintragen"
    lines = [
        "---",
        f"document_type: {document_type}",
        f"Titel: {get_new_document_title(document_type, preferences)}",
        f"Fach: {default_subject}",
        "Thema: Thema eintragen",
    ]
    for pref_key, meta_key in (
        ("default_document_author", "Autor"),
        ("default_school_name", "Schule"),
        ("default_grade_level", "Klassenstufe"),
    ):
        value = str(preferences.get(pref_key, "") or "").strip()
        if value:
            lines.append(f"{meta_key}: {value}")
    return lines


def _build_worksheet_template(preferences: Mapping[str, object]) -> str:
    metadata_lines = _common_metadata_lines(DOCUMENT_TYPE_WORKSHEET, preferences)
    for pref_key, meta_key in (
        ("language_variant", "Sprache"),
        ("date_format", "Datumsformat"),
        ("worksheet_label", "LabelAufgaben"),
    ):
        value = str(preferences.get(pref_key, "") or "").strip()
        if value:
            metadata_lines.append(f"{meta_key}: {value}")
    metadata_lines.append("---")
    return (
        "\n".join(metadata_lines)
        + "\n\n"
        + _comment_line(_EXPORT_HIDDEN_NOTE)
        + ":::material title=\"Hinweis\"\n"
        + "Arbeite sauber und lies jede Aufgabe genau.\n"
        + ":::\n\n"
        + ":::task points=2 work=single action=read\n"
        + "Formuliere hier deine erste Aufgabe.\n"
        + ":::\n"
    )


def _build_presentation_template(preferences: Mapping[str, object]) -> str:
    metadata_lines = _common_metadata_lines(DOCUMENT_TYPE_PRESENTATION, preferences)
    metadata_lines.insert(2, "presentation_layout: presentation_16_9")
    metadata_lines.append("---")
    return (
        "\n".join(metadata_lines)
        + "\n\n"
        + "--# Einstieg\n"
        + ":::task title=\"Einstieg\"\n"
        + "Starte hier mit der ersten Folie.\n"
        + ":::\n"
        + _comment_line("Sprechernotiz: steht im PPTX-Export als Notiz dieser Folie (Präsentatormodus).")
        + "\n"
        + "--!\n"
        + ":::task title=\"Weiterführung\"\n"
        + "Führe hier den nächsten Gedanken aus.\n"
        + ":::\n"
    )


DATE_PLACEHOLDER = "Datum eintragen"
LEARNER_GROUP_PLACEHOLDER = "Lerngruppe eintragen"
HEADER_PLACEHOLDERS = frozenset({DATE_PLACEHOLDER, LEARNER_GROUP_PLACEHOLDER})
"""Template-Platzhalter, die die Schülerkopfzeile als „leer“ behandelt (`student_header`)."""


def _build_exam_template(preferences: Mapping[str, object]) -> str:
    metadata_lines = _common_metadata_lines(DOCUMENT_TYPE_EXAM, preferences)
    metadata_lines.extend([
        f"Lerngruppe: {LEARNER_GROUP_PLACEHOLDER}",
        f"Datum: {DATE_PLACEHOLDER}",
        "Dauer: 90 Minuten",
        "Hilfsmittel: Hilfsmittel eintragen",
    ])
    metadata_lines.append("---")
    return (
        "\n".join(metadata_lines)
        + "\n\n"
        + _comment_line(_EXPORT_HIDDEN_NOTE)
        + ":::task points=4 afb=1\n"
        + "Formuliere hier die erste Aufgabe.\n"
        + ":::\n\n"
        + ":::solution\n"
        + "1. Erwarteter Lösungsschritt (2P)\n"
        + "2. Zweiter Lösungsschritt (2P)\n"
        + ":::\n\n"
        + ":::info\n"
        + "**Was möchtest du mir noch mitteilen?** Zum Beispiel, was du noch weißt oder kannst, "
        + "aber nicht gefragt wurde, ein Meme zum Thema oder was du besonders interessant fandest.\n"
        + ":::\n\n"
        # Abschlussfeld: mindestens 4 cm, am Seitenende bis zum Seitenende (`page_fill_blocks`).
        + ":::dots height=4cm fill=page\n"
        + ":::\n"
    )


def _build_kurzentwurf_template(preferences: Mapping[str, object]) -> str:
    """Neuer Kurzentwurf: Frontmatter und ein kurzes Muster aus Gesprächs- und Arbeitsphase.

    Die Vorlage ist zugleich der Schnellstart in `ANLEITUNG_KURZENTWURF.md` und
    wird gern kopiert. Sie folgt deshalb `EMPFEHLUNGEN_STIL_KURZENTWURF.md`:
    `S>` nennt den fachlichen Lernschritt, jedes Segment nennt in `U>` seine
    Sozialform, und nur Gesprächsphasen tragen `ant<`. Sie validiert ohne
    jede Diagnose (Test in `tests/test_document_types.py`).
    """
    default_grade = str(preferences.get("default_grade_level", "") or "").strip()
    default_subject = str(preferences.get("default_subject", "") or "").strip()

    learner_group = default_grade or "Klasse eintragen"
    if default_subject:
        learner_group = f"{default_subject} {learner_group}".strip()

    metadata_lines = [
        "---",
        f"document_type: {DOCUMENT_TYPE_KURZENTWURF}",
        f"Stundenthema: {get_new_document_title(DOCUMENT_TYPE_KURZENTWURF, preferences)}",
        f"Lerngruppe: {learner_group}",
        "start: 08:00",
        "Material:",
        "    - Material eintragen",
        "---",
    ]

    return (
        "\n".join(metadata_lines)
        + "\n\n"
        + "#einstieg t=10\n"
        + "S> Leitfrage als Problem, das mit dem Vorwissen noch nicht lösbar ist\n"
        + "A>\n"
        + "s< formulieren erste Vermutungen zur Leitfrage.\n"
        + "ant< - Ich vermute, dass ...\n"
        + "      - Das liegt bestimmt an ...\n"
        + "U> LSG; Tafel\n\n"
        + "#erarbeitung t=20\n"
        + "S> Fachlichen Lernschritt eintragen\n"
        + _comment_line(_EXPORT_HIDDEN_NOTE)
        + "A>\n"
        + "s< bearbeiten die Leitfrage mithilfe des Materials.\n"
        + "U> GA; Arbeitsblatt eintragen\n\n"
        + "---\n"
        + "S> Lösungswege vergleichen\n"
        + "A>\n"
        + "s< vergleichen ihre Ergebnisse mit einer Nachbargruppe.\n"
        + "ant< Wir haben das anders gelöst, weil ...\n"
        + "U> SSG\n"
    )


def _build_material_template(preferences: Mapping[str, object]) -> str:
    """Neues Material-Dokument: Marker, Unterart Schilder mit allen Optionen, zwei Schilder.

    Es gibt eine Vorlage für alle Unterarten (Entscheidung 2026-12-14): Die
    Zeile `art:` nennt im Kommentar alle Unterarten aus der Registry
    (`material.kinds`), umgestellt wird im Editor (Vervollständigung über
    `kinds.frontmatter_fields`). Die Optionen stehen mit den Standardwerten
    der Schilder drin, damit man sie ohne Nachschlagen findet. `rand` steht
    nur als Kommentar da: Sein Standard hängt von `pro_seite` ab
    (`KindLayout.default_margin_for`), ein fest eingetragener Wert würde
    kleine Karten nach dem Umstellen von `pro_seite` winzig machen.
    """
    layout = SCHILDER.layout
    per_page = " | ".join(str(count) for count in layout.per_page_choices)
    return (
        "---\n"
        f"document_type: {DOCUMENT_TYPE_MATERIAL}\n"
        f"Titel: {get_new_document_title(DOCUMENT_TYPE_MATERIAL, preferences)}\n"
        f"{KIND_KEY}: {SCHILDER.id}              # Unterart: {' | '.join(KIND_IDS)}\n"
        "ausrichtung: hoch          # hoch | quer\n"
        f"fett: {'ja' if layout.default_bold else 'nein'}                   # ja | nein\n"
        "schriftgroesse: einheitlich  # einheitlich | maximal\n"
        f"pro_seite: {layout.default_per_page}               # Karten pro Seite: {per_page}\n"
        "kopien: 1                  # wie oft jede Karte gedruckt wird\n"
        f"# rand: {layout.default_margin_mm:g}                # Abstand Text–Kartenrand in mm; ohne Angabe "
        f"{layout.default_margin_mm:g}, bei mehreren pro Seite {layout.default_grid_margin_mm:g}\n"
        "---\n\n"
        "Erstes Schild\n\n"
        "---\n\n"
        "Zweites Schild\n"
    )


def _build_markdown_template(preferences: Mapping[str, object]) -> str:
    """Neues schlichtes Markdown: Überschrift, HTML-Kommentar als Beispiel, Platzhaltertext.

    Schlichtes Markdown rendert ohne Blattwerk-Inline-Markup
    (`plain_markdown_render`), `%%` wäre dort sichtbarer Text. Der
    Markdown-eigene Kommentar ist ``<!-- … -->``; er wird als rohes HTML
    durchgereicht und bleibt unsichtbar.
    """
    title = get_new_document_title(DOCUMENT_TYPE_MARKDOWN, preferences)
    return f"# {title}\n\n<!-- {_EXPORT_HIDDEN_NOTE} -->\nText eintragen.\n"


TEMPLATE_BUILDERS: dict[str, Callable[[Mapping[str, object]], str]] = {
    DOCUMENT_TYPE_WORKSHEET: _build_worksheet_template,
    DOCUMENT_TYPE_PRESENTATION: _build_presentation_template,
    DOCUMENT_TYPE_EXAM: _build_exam_template,
    DOCUMENT_TYPE_KURZENTWURF: _build_kurzentwurf_template,
    DOCUMENT_TYPE_MATERIAL: _build_material_template,
    DOCUMENT_TYPE_MARKDOWN: _build_markdown_template,
}

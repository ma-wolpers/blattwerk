"""Kleine Meta-/Formatierungs-Helfer: Bool-Normalisierung, Copyright, Schuljahr, Abschnitts-HTML.

Eigenständige Funktionen ohne Abhängigkeit auf den Parser oder die
Block-Nachbearbeitung — bewusst getrennt gehalten, damit z. B.
`get_copyright_text` ohne den restlichen Kernparser importiert werden kann.
Ein Frontmatter-Feld `mode` gibt es nicht mehr (Invariante I3); typbedingtes
Verhalten steht in `document_type_registry.py`.
"""

from __future__ import annotations

import re
from datetime import datetime

from .blatt_kern_shared_data import (
    AUTO_SECTION_BREAK_MARKER,
    JA_NEIN_TRUE_TOKENS,
    JA_NEIN_BOOLEAN_TOKENS,
    SECTION_BREAK_MARKER,
    TASK_ACTION_MAP,
    TASK_HINT_MAP,
    WORK_MODE_MAP,
)
from .document_language import DEFAULT_LANGUAGE, label

_SECTION_BREAK_SPLIT_PATTERN = re.compile(
    f"{re.escape(SECTION_BREAK_MARKER)}|{re.escape(AUTO_SECTION_BREAK_MARKER)}", flags=re.IGNORECASE
)


def _normalize_keyword(value, default=""):
    """Normalisiert Optionswerte für Lookup-Tabellen."""
    return (value or default).strip().lower()


def _safe_int(value, default):
    """Konvertiert robust nach int und fällt bei Fehlern auf default zurück."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _option_is_enabled(value, default=True):
    """Interpretiert optionale true/false-ähnliche Blockoptionen."""
    if value is None:
        return default

    normalized = str(value).strip().lower()
    if normalized in {"0", "false", "no", "off", "none"}:
        return False
    if normalized in {"1", "true", "yes", "on"}:
        return True
    return default


def _meta_bool_ja_nein(value, default=False):
    """Interpretiert Meta-Felder robust als bool inkl. `ja`/`nein`.

    Akzeptiertes Vokabular ist `JA_NEIN_BOOLEAN_TOKENS`
    (`blatt_kern_shared_data.py`) — dieselbe Konstante, gegen die
    `FM006` (`blatt_validator_document.py`) `show_student_header`/
    `show_document_header` validiert, damit Lese- und Prüf-Seite nicht
    auseinanderlaufen können.
    """
    if value is None:
        return default

    if isinstance(value, bool):
        return value

    normalized = str(value).strip().lower()
    if normalized not in JA_NEIN_BOOLEAN_TOKENS:
        return default
    return normalized in JA_NEIN_TRUE_TOKENS


def is_hole_punch_layout_enabled(meta):
    """Liest aus Front-Matter, ob ein vergrößerter linker Lochrand aktiv ist."""
    if not isinstance(meta, dict):
        return False

    if "lochen" in meta:
        return _meta_bool_ja_nein(meta.get("lochen"), default=False)

    return False


def _resolve_help_level(options):
    """Liest optionale Hilfestufe aus Blockoptionen (`level`)."""

    if not isinstance(options, dict):
        return None

    if "level" in options:
        level_value = _safe_int(options.get("level"), default=None)
        if level_value is not None:
            return max(1, min(level_value, 99))

    return None


def format_meta_line(meta):
    """Formatiert die Meta-Zeile aus Fach und Thema."""
    fach = meta.get("Fach", "").strip()
    thema = meta.get("Thema", "").strip()

    if fach and thema:
        return f"{fach} – {thema}"
    if fach:
        return fach
    return thema


def get_current_school_year_label(reference_date=None, language=DEFAULT_LANGUAGE):
    """Liefert das aktuelle Schuljahr in Niedersachsen als Label.

    Regel: Bis einschließlich Juli läuft das Schuljahr vom Vorjahr ins aktuelle Jahr,
    ab August vom aktuellen ins nächste Jahr. Der Text kommt in der Dokumentsprache
    ``language`` (Standard: ``Schuljahr 2026/2027``); die Jahresregel bleibt dieselbe.
    """

    date_value = reference_date or datetime.now()
    year = date_value.year

    if date_value.month <= 7:
        start_year = year - 1
        end_year = year
    else:
        start_year = year
        end_year = year + 1

    return label("school_year", language, start=start_year, end=end_year)


def get_copyright_text(meta=None):
    """Liefert Footer-Copyright aus YAML oder Standard-Lizenztext."""

    if isinstance(meta, dict):
        value = meta.get("copyright")
        if value is not None:
            text = str(value).strip()
            if text:
                return text

    generation_year = datetime.now().year
    return f"OER (CC BY-SA 4.0) · Alex Wolpers · {generation_year}"


def get_work_info(work_mode_raw):
    """Liefert Symbol, Label und CSS-Klasse für Arbeitsformen."""
    work_mode = _normalize_keyword(work_mode_raw, default="single")
    return WORK_MODE_MAP.get(work_mode, WORK_MODE_MAP["single"])


def get_task_action_info(action_raw):
    """Liefert Symbolinformationen für Aktionshinweise bei Aufgaben."""
    action = _normalize_keyword(action_raw)

    if not action:
        return None
    return TASK_ACTION_MAP.get(action)


def get_task_hint_info(hint_raw):
    """Liefert Symbolinformationen für Hinweis-/Hilfemarkierungen."""
    hint = _normalize_keyword(hint_raw)

    if not hint:
        return None
    return TASK_HINT_MAP.get(hint)


def split_sections(body_html):
    """Teilt den Body an Abschnittswechseln in Abschnittscontainer (`<section class='ab-section'>`).

    Regeln:
    - `---` bleibt normale Markdown-HR und wird hier nicht als Layoutsteuerung behandelt.
    - `--` (`SECTION_BREAK_MARKER`) und von Blattwerk eingefügte Wechsel
      (`AUTO_SECTION_BREAK_MARKER`, z. B. vor einer Operatorenliste) trennen gleich,
      ohne Zusatzabstand.
    - Zusammenhalten (`break-inside: avoid-page`, CSS `.ab-section`) gibt es nur, wenn der
      Autor mindestens ein `--` gesetzt hat. Sonst bekommt jeder Abschnitt zusätzlich
      `ab-section-flow` und fließt frei über Seiten. Ohne diese Regel wäre ein Blatt ganz
      ohne `--` ein einziger Abschnitt, und war er länger als eine Seite, schob Chromium ihn
      komplett auf Seite 2, sodass Seite 1 nur den Titel trug.

    GRENZE: Ein vom Autor gesetzter Abschnitt, der länger als eine Seite ist, wird weiterhin
    erst auf die nächste Seite geschoben (Chromium bricht lieber davor als darin um).

    Args:
        body_html: Gerendeter Body mit Abschnittsmarkern.

    Returns:
        Aneinandergereihte `<section>`-Container (leere Teile entfallen).
    """
    parts = [part.strip() for part in _SECTION_BREAK_SPLIT_PATTERN.split(body_html)]
    classes = "ab-section" if SECTION_BREAK_MARKER.lower() in body_html.lower() else "ab-section ab-section-flow"
    return "".join(f"<section class='{classes}'>{part}</section>" for part in parts if part)

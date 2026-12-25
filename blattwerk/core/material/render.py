"""Material-Dokument als HTML oder PDF: der eine Renderpfad für Vorschau und Export.

Vorschau (`document_preview_build`), HTML-, PDF- und PNG-Export
(`document_export_build`) nutzen alle `render_material_html`, damit Vorschau
und PDF identisch bleiben. Ohne gültige Unterart (`art:`) wird nichts
gerendert: Das ist ein Fehler (`MBW001`), kein stiller Rückfall.

Zwei Ansichten (`document_type_registry.preview_variants`): `worksheet` sind
die Druckbögen, `overview` die Übersicht der Unterart (`overview.py`).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from ..core_files import core_files
from ..blatt_kern_io_pdf import write_pdf_from_html
from ..export_path_guardrails import validate_export_output_path
from ..document_type_registry import PREVIEW_VARIANT_OVERVIEW, PREVIEW_VARIANT_WORKSHEET
from ..export_staging import write_document_output
from .kinds import KIND_IDS, KIND_KEY
from .overview import OverviewInput
from .settings import resolve_material_options
from .sheet import render_sheets_html
from .source import parse_material


def missing_kind_message(value: object) -> str:
    """Meldung für fehlendes oder unbekanntes `art:` (Validator `MBW001` und Renderer)."""
    allowed = ", ".join(KIND_IDS)
    if value is None or str(value).strip() == "":
        return f"Die Unterart fehlt: Bitte im Frontmatter `{KIND_KEY}:` setzen (erlaubt: {allowed})."
    return f"Unbekannte Unterart `{KIND_KEY}: {value}` (erlaubt: {allowed})."


def render_material_html(
    text: str,
    view: str = PREVIEW_VARIANT_WORKSHEET,
    material_options: Mapping[str, object] | None = None,
) -> str:
    """Rendert ein `.mbw`-Dokument zu einem vollständigen HTML-Dokument.

    Args:
        text: Quelltext des Dokuments.
        view: `worksheet` (Druckbögen) oder `overview` (Übersicht).
        material_options: Laufzeit-Optionen aus den Einstellungen
            (`material.settings`, z. B. Buchstabenliste „a)“/„a.“).

    Raises:
        ValueError: ohne gültige Unterart (die Meldung nennt die erlaubten
            Werte) oder bei einer Ansicht, die Material nicht hat.
    """
    if view not in (PREVIEW_VARIANT_WORKSHEET, PREVIEW_VARIANT_OVERVIEW):
        raise ValueError(f"Material hat keine Ansicht {view!r}.")
    parsed = parse_material(text)
    if parsed.kind is None or parsed.options is None:
        raise ValueError(missing_kind_message(parsed.meta.get(KIND_KEY)))
    kind = parsed.kind
    runtime = resolve_material_options(material_options)
    options = replace(parsed.options, buchstabenliste=runtime["letter_list_style"])
    cards = kind.build_cards(parsed.sections, options)
    if view == PREVIEW_VARIANT_OVERVIEW:
        return kind.overview(OverviewInput(parsed.title, kind.label, parsed.sections, cards, options, kind.layout))
    return render_sheets_html(parsed.title, cards, options, kind.layout)


def build_material(
    input_path: str | Path,
    output_path: str | Path,
    *,
    view: str = PREVIEW_VARIANT_WORKSHEET,
    target_policy=None,
    material_options: Mapping[str, object] | None = None,
) -> Path:
    """Schreibt eine `.mbw`-Datei als HTML oder PDF (Endung von `output_path`).

    Args:
        input_path: Quelldatei (UTF-8).
        output_path: Ziel mit Endung `.html` oder `.pdf`.
        view: `worksheet` (Druckbögen) oder `overview` (Übersicht).
        target_policy: `ExportTargetPolicy`; das Ziel wird vor dem Rendern geprüft.
        material_options: Laufzeit-Optionen aus den Einstellungen (`material.settings`).

    Returns:
        Den tatsächlich geschriebenen Pfad (unter Ausweich-Policy ggf. ``… (neu).pdf``).

    Raises:
        ValueError: ohne gültige Unterart (siehe `render_material_html`).
    """
    target = validate_export_output_path(output_path, allowed_suffixes={".pdf", ".html"}, target_policy=target_policy)
    html = render_material_html(core_files().read_text(Path(input_path)), view, material_options)
    return write_document_output(html, target, target_policy, render_pdf=write_pdf_from_html)

"""Material-Dokument als HTML oder PDF: der eine Renderpfad für Vorschau und Export.

Vorschau (`document_preview_build`), HTML-, PDF- und PNG-Export
(`document_export_build`) nutzen alle `render_material_html`, damit Vorschau
und PDF identisch bleiben. Ohne gültige Unterart (`art:`) wird nichts
gerendert: Das ist ein Fehler (`MBW001`), kein stiller Rückfall.
"""

from __future__ import annotations

from pathlib import Path

from ..blatt_kern_io_pdf import write_pdf_from_html
from ..export_path_guardrails import validate_export_output_path
from ..export_staging import write_document_output
from .kinds import KIND_IDS, KIND_KEY
from .sheet import render_sheets_html
from .source import parse_material


def missing_kind_message(value: object) -> str:
    """Meldung für fehlendes oder unbekanntes `art:` (Validator `MBW001` und Renderer)."""
    allowed = ", ".join(KIND_IDS)
    if value is None or str(value).strip() == "":
        return f"Die Unterart fehlt: Bitte im Frontmatter `{KIND_KEY}:` setzen (erlaubt: {allowed})."
    return f"Unbekannte Unterart `{KIND_KEY}: {value}` (erlaubt: {allowed})."


def render_material_html(text: str) -> str:
    """Rendert ein `.mbw`-Dokument zu einem vollständigen HTML-Dokument (Druckbögen).

    Raises:
        ValueError: ohne gültige Unterart; die Meldung nennt die erlaubten Werte.
    """
    parsed = parse_material(text)
    if parsed.kind is None or parsed.options is None:
        raise ValueError(missing_kind_message(parsed.meta.get(KIND_KEY)))
    cards = parsed.kind.build_cards(parsed.sections, parsed.options)
    return render_sheets_html(parsed.title, cards, parsed.options, parsed.kind.layout)


def build_material(input_path: str | Path, output_path: str | Path, *, target_policy=None) -> Path:
    """Schreibt eine `.mbw`-Datei als HTML oder PDF (Endung von `output_path`).

    Args:
        input_path: Quelldatei (UTF-8).
        output_path: Ziel mit Endung `.html` oder `.pdf`.
        target_policy: `ExportTargetPolicy`; das Ziel wird vor dem Rendern geprüft.

    Returns:
        Den tatsächlich geschriebenen Pfad (unter Ausweich-Policy ggf. ``… (neu).pdf``).

    Raises:
        ValueError: ohne gültige Unterart (siehe `render_material_html`).
    """
    target = validate_export_output_path(output_path, allowed_suffixes={".pdf", ".html"}, target_policy=target_policy)
    html = render_material_html(Path(input_path).read_text(encoding="utf-8"))
    return write_document_output(html, target, target_policy, render_pdf=write_pdf_from_html)

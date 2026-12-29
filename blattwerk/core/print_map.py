"""Druckkarte `blattwerk.print-map`: die Lage der Aufgaben, unsichtbar ins exportierte Klausur-PDF eingebettet.

Beim normalen PDF-Export einer Klausur misst Blattwerk am letzten Druck, wo jede
aufgabe steht (`task_region_probes`, `exam_layout`), und legt das Ergebnis als
JSON-Datenstrom unter dem eigenen Schlüssel `CATALOG_KEY` in den PDF-Katalog
(`PrintMapRecorder`). Kein Betrachter zeigt ihn (anders als eine Dateianlage, die im
Anlagen-Bereich erschiene), Drucken und Speichern lassen ihn stehen. Die Karte
beschreibt genau dieses PDF; es gibt keinen zweiten Druck beim Verknüpfen.

Vertrag (Version 1, `SCHEMA`/`VERSION`)::

    {"schema", "version", "variant": "task"|"solution", "print_digest",
     "pages": [{"width", "height"}],
     "task_regions": [{"code", "page", "box": [x0, y0, x1, y1]}],
     "answer_fields": [{"kind": "mc"|"checkgrid"|"choice", "code", "part", "block",
                        "group", "option", "correct", "page", "box"}]}

Seiten zählen ab 1, Maße in pt mit Ursprung oben links, auf 0,1 pt gerundet. Die
Karte enthält nur Geometrie und Codes: keine Namen, keine Lerngruppen, keine Pfade.
``answer_fields`` (`answer_field_probes`): je Ankreuzkästchen eines. ``code`` ist die
(Teil-)Aufgabe (``null`` beim Wahlteil-Kästchen ``choice``, das ``part`` trägt), ``block``
der Quellindex des Blocks, ``group``/``option`` Frage bzw. Zeile und Kästchen bzw.
Spalte, ``correct`` richtig laut Renderer (``null`` bei ``choice``). Versionsregel wie
beim Manifest: neue Felder ohne Versionssprung.

Zwei Fingerabdrücke mit verschiedenem Zweck:

* `print_digest` (hier): nur das, was eine Fassung **druckt**. Der Manifest-Status
  `outdated` (`exam_layout_status`) vergleicht ihn mit der .kbw. Ändern sich nur
  Erwartungen (``:::expectation`` druckt nie, `should_render_block`) oder Leerzeilen
  zwischen Blöcken, bleibt das Aufgaben-PDF gültig.
* ``digest`` der Erwartungs-Bearbeitung (`blattwerk.api.exams`): SHA-256 der
  Dateibytes, Schutz vor gleichzeitigem Ändern.

GRENZE: Der Druck-Fingerabdruck zählt das ganze Frontmatter und den ganzen Inhalt
gedruckter Blöcke, auch Lösungsteile darin (z. B. Lückentext) und Kommentare; ein
Ändern dort meldet das Aufgaben-PDF als veraltet. Bilddateien und
Programm-Vorgaben für fehlende Felder zählen nicht.
"""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

from .blatt_kern_shared import parse_blocks, should_render_block
from .answer_field_probes import answer_fields, measure_answer_boxes
from .core_files import core_files
from .document_type_registry import DOCUMENT_TYPE_EXAM
from .exam_layout import PageFrame, TaskLayout, build_task_layout
from .frontmatter import content_after_frontmatter, parse_frontmatter
from .page_end_probes import content_area
from .pdf_documents import open_pdf, replacing_pdf
from .task_region_probes import measure_layout

_LOG = logging.getLogger(__name__)
SCHEMA = "blattwerk.print-map"
VERSION = 1
CATALOG_KEY = "BlattwerkPrintMap"
"""Eigener Schlüssel im PDF-Katalog; sein Wert verweist auf den Datenstrom der Karte."""
VARIANT_TASK = "task"
VARIANT_SOLUTION = "solution"
STATUS_OK = "ok"
STATUS_MISSING = "missing"
STATUS_OUTDATED = "outdated"


def variant_for(include_solutions: bool) -> str:
    """Fassung eines Drucks: Lösung oder Aufgabe."""
    return VARIANT_SOLUTION if include_solutions else VARIANT_TASK


def print_digest(text: str, variant: str) -> str:
    """Fingerabdruck dessen, was die Fassung ``variant`` einer Klausur druckt (SHA-256, hex).

    Gezählt werden Frontmatter und die in dieser Fassung sichtbaren Blöcke
    (`should_render_block`, dieselbe Regel wie der Renderer); leere Freitext-Blöcke
    (Leerzeilen) zählen nicht. Dieselbe Funktion beim Export und im Manifest.
    """
    meta, _rest = parse_frontmatter(text)
    content, _line = content_after_frontmatter(text)
    include_solutions = variant == VARIANT_SOLUTION
    printed = [
        [block_type, options, block_content]
        for block_type, options, block_content in parse_blocks(content.strip())
        if should_render_block(block_type, options, include_solutions, DOCUMENT_TYPE_EXAM)
        and not (block_type == "raw" and not str(block_content).strip())
    ]
    payload = json.dumps({"meta": meta, "blocks": printed}, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _rounded(value: float) -> float:
    return round(float(value), 1)


def print_map_payload(*, digest: str, variant: str, frames: list[PageFrame], layout: TaskLayout, fields: list[dict] = ()) -> dict:
    """Die Karte als JSON-Objekt (Vertrag im Modul-Docstring); ``fields`` aus `answer_field_probes.answer_fields`."""
    return {
        "schema": SCHEMA,
        "version": VERSION,
        "variant": variant,
        "print_digest": digest,
        "pages": [{"width": _rounded(frame.width), "height": _rounded(frame.height)} for frame in frames],
        "task_regions": [
            {"code": region.code, "page": region.page + 1, "box": [_rounded(value) for value in region.box]}
            for region in layout.regions
        ],
        "answer_fields": [{**field, "box": [_rounded(value) for value in field["box"]]} for field in fields],
    }


def _map_xref(doc) -> int | None:
    """Objektnummer des Karten-Datenstroms oder ``None`` (Katalog ohne `CATALOG_KEY`)."""
    kind, value = doc.xref_get_key(doc.pdf_catalog(), CATALOG_KEY)
    return int(value.split()[0]) if kind == "xref" else None


def embed_print_map(pdf_path: Path, payload: dict) -> None:
    """Legt die Karte als Datenstrom unter `CATALOG_KEY` in den PDF-Katalog (eine vorhandene wird ersetzt)."""
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    with replacing_pdf(pdf_path, garbage=3) as save, open_pdf(pdf_path) as doc:
        xref = _map_xref(doc)
        if xref is None:
            xref = doc.get_new_xref()
            doc.update_object(xref, "<<>>")
        doc.update_stream(xref, data)
        doc.xref_set_key(doc.pdf_catalog(), CATALOG_KEY, f"{xref} 0 R")
        save(doc)


def read_print_map(pdf_path: Path) -> dict | None:
    """Die Karte eines PDFs oder ``None`` (keine, anderes Schema, andere Version).

    Raises:
        CoreFileError, RuntimeError: PDF nicht lesbar (der Aufrufer meldet das).
    """
    with open_pdf(pdf_path) as doc:
        xref = _map_xref(doc)
        if xref is None:
            return None
        raw = doc.xref_stream(xref)
    try:
        payload = json.loads(raw.decode("utf-8"))
    except ValueError:
        return None
    if not isinstance(payload, dict) or payload.get("schema") != SCHEMA or payload.get("version") != VERSION:
        return None
    return payload


def exam_layout_status(kbw_path: Path, text: str, *, variant: str = VARIANT_TASK, solution_suffix: str = "") -> dict:
    """Felder ``layout``/``solution_layout`` des Klausur-Manifests: Lage der Aufgaben aus dem PDF neben der .kbw.

    Args:
        kbw_path: Die Klausur.
        text: Ihr Text (für `print_digest`).
        variant: `VARIANT_TASK` liest ``<stem>.pdf``, `VARIANT_SOLUTION`
            ``<stem><solution_suffix>.pdf`` (der Name, unter dem der Exportdialog die
            Lösung vorschlägt, `document_type_registry.solution_file_suffix`).
        solution_suffix: Suffix der Lösungs-PDF; nur für `VARIANT_SOLUTION`.

    Returns:
        ``{"status", "message", "pages", "regions", "answer_fields", "template_pdf"}``. ``ok``: Karte
        der Aufgabenfassung passt zum Text (``template_pdf`` = Pfad des PDFs, nur ein
        Hinweis zum Kopieren). ``missing``: kein PDF, keine Karte (älterer Export) oder
        nicht lesbar. ``outdated``: Das PDF druckt nicht mehr, was die .kbw enthält.
        Außer bei ``ok`` sind ``pages``/``regions``/``answer_fields`` leer; die Meldung sagt,
        was zu tun ist.
    """
    is_solution = variant == VARIANT_SOLUTION
    pdf_path = kbw_path.with_name(f"{kbw_path.stem}{solution_suffix if is_solution else ''}.pdf")
    if not core_files().is_file(pdf_path):
        what = "der Lösung" if is_solution else "der Klausur"
        return _layout(STATUS_MISSING, f"Kein PDF {what} gefunden ({pdf_path.name}). Bitte in Blattwerk als PDF exportieren.")
    try:
        payload = read_print_map(pdf_path)
    except Exception:  # noqa: BLE001 - ein kaputtes PDF ist eine Meldung, kein Absturz
        _LOG.info("Druckkarte: %s nicht lesbar", pdf_path.name, exc_info=True)
        return _layout(STATUS_MISSING, f"{pdf_path.name} ist nicht lesbar. Bitte in Blattwerk neu exportieren.")
    if payload is None or payload.get("variant") != variant:
        return _layout(STATUS_MISSING, f"{pdf_path.name} enthält keine Lage der Aufgaben (älterer Export). Bitte in Blattwerk neu exportieren.")
    if payload.get("print_digest") != print_digest(text, variant):
        return _layout(STATUS_OUTDATED, f"{pdf_path.name} ist älter als die Klausur. Bitte in Blattwerk neu exportieren.")
    layout = _layout(STATUS_OK, "")
    layout.update(
        pages=payload.get("pages", []),
        regions=payload.get("task_regions", []),
        answer_fields=payload.get("answer_fields", []),
        template_pdf=str(pdf_path),
    )
    return layout


def _layout(status: str, message: str) -> dict:
    return {"status": status, "message": message, "pages": [], "regions": [], "answer_fields": [], "template_pdf": None}


class PrintMapRecorder:
    """Misst beim Export einer Klausur die Lage und bettet die Karte ein; Best-effort, nie ein Exportfehler.

    Ablauf in `build_worksheet`: `measure` am fertigen Druck vor dem Entfernen der
    Marken (`page_end_placement`), `embed` am Ende, nach Kopf-/Fußzeile und Anhang.
    Scheitert etwas, fehlt nur die Karte (Manifest-Status ``missing``) und das Log
    nennt den Grund.
    """

    def __init__(self, *, text: str, blocks, include_solutions: bool, page_format: str, hole_punch_enabled: bool) -> None:
        """Hält, was die Messung braucht: Text (Fingerabdruck), Blockliste (Codes), Fassung, Satzspiegel."""
        self._text = text
        self._blocks = blocks
        self._variant = variant_for(include_solutions)
        self._page_format = page_format
        self._hole_punch_enabled = hole_punch_enabled
        self._payload: dict | None = None

    @classmethod
    def for_export(cls, document_type: str | None, **kwargs) -> PrintMapRecorder | None:
        """Ein Recorder für den PDF-Export einer Klausur; ``None`` für jeden anderen Typ (nichts wird gemessen)."""
        return cls(**kwargs) if document_type == DOCUMENT_TYPE_EXAM else None

    def _frame_for_page(self, page) -> PageFrame:
        """Seitenrahmen mit demselben Satzspiegel wie das Stylesheet (`page_end_probes.content_area`)."""
        area = content_area(page.rect, self._page_format, self._hole_punch_enabled)
        return PageFrame(page.rect.width, page.rect.height, area.top, area.bottom)

    def measure(self, doc) -> None:
        """Berechnet die Karte aus dem gedruckten PDF ``doc`` (Marken noch drin)."""
        marks = measure_layout(doc)
        frames = [self._frame_for_page(page) for page in doc]
        layout = build_task_layout(self._blocks, marks, frames)
        unclear = list(marks.unclear)
        fields = answer_fields(self._blocks, measure_answer_boxes(doc, unclear))
        if unclear or layout.unplaced:
            _LOG.info("Druckkarte: unklare Marken %s, ohne Bereich %s", unclear, list(layout.unplaced))
        self._payload = print_map_payload(
            digest=print_digest(self._text, self._variant), variant=self._variant, frames=frames, layout=layout, fields=fields
        )

    def embed(self, pdf_path: Path) -> None:
        """Legt die gemessene Karte ins PDF; ohne Messung oder bei einem Fehler bleibt das PDF ohne Karte."""
        if self._payload is None:
            return
        try:
            embed_print_map(pdf_path, self._payload)
        except Exception:  # noqa: BLE001 - die Karte ist Zusatz, das PDF bleibt gültig
            _LOG.warning("Druckkarte konnte nicht eingebettet werden", exc_info=True)

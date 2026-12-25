"""Staging for exported files: build privately, publish to the target in one step.

Why: Chromium's ``--print-to-pdf`` writes straight to the path it is given. With the
target still open in a viewer that write fails *silently*, the old PDF stays on disk,
and every later step (operator legends, running elements) worked on - or reported
success with - that stale file. Now every PDF is printed and post-processed in a
private temp folder; only `publish_export_file` touches the real target.

Publishing goes through the core's file port (`core_files().publish_export`, backed by
bw-gui's ``ExportService``): it applies the locked-target setting again (a lock may
appear during a long build), retries a short lock and replaces the target atomically
from a hidden sibling, so sync clients never see a half-written file. Building in a
private folder first and copying once stays deliberate (bw-gui plan, speed check S4):
the many writes of printing and post-processing never happen next to the target.
"""

from __future__ import annotations

import io
import os
import zipfile
from collections.abc import Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from .blatt_kern_io_pdf import write_pdf_from_html
from .core_files import CoreFileMissingError, core_files

_KIND_BY_SUFFIX = {".pdf": "pdf", ".html": "html", ".png": "png", ".pptx": "pptx", ".zip": "png"}
"""Content kind of an export target for the file layer; the core's ZIP exports hold PNG pages."""


@dataclass
class StagedExport:
    """Work file of one staged export; `published_path` is set after a successful exit."""

    work_path: Path
    target: Path
    published_path: Path | None = None


def export_kind(target: Path) -> str:
    """Return the content kind of *target* (``"pdf"``, ``"html"``, ``"png"``, ``"pptx"``).

    Raises:
        ValueError: the suffix is no export format of Blattwerk.

    Example:
        >>> export_kind(Path("blatt.PDF")), export_kind(Path("seiten.zip"))
        ('pdf', 'png')
    """
    try:
        return _KIND_BY_SUFFIX[Path(target).suffix.lower()]
    except KeyError:
        raise ValueError(f"Kein Exportformat: {Path(target).name}") from None


def html_export_bytes(html: str) -> bytes:
    """Return the bytes of an exported HTML page, exactly as ``Path.write_text`` wrote them.

    UTF-8, every ``\\n`` as the platform's line end (CRLF on Windows), so an HTML export
    keeps its former bytes now that it is published through the file port.

    Example:
        >>> html_export_bytes("<p>a</p>\\n") == ("<p>a</p>" + os.linesep).encode("utf-8")
        True
    """
    return html.replace("\n", os.linesep).encode("utf-8")


@contextmanager
def staged_export(target):
    """Yield a `StagedExport` whose ``work_path`` lives in a private temp folder.

    On normal exit the work file is published to ``target`` (see
    `publish_export_file`); on an exception nothing is published. The temp folder is
    always removed.

    Example:
        >>> with staged_export(Path("out.pdf")) as staged:  # doctest: +SKIP
        ...     render(staged.work_path)
        >>> staged.published_path  # doctest: +SKIP
    """
    target = Path(target)
    with core_files().scratch_dir("blattwerk-export-") as temp_dir:
        staged = StagedExport(work_path=temp_dir / f"export{target.suffix}", target=target)
        yield staged
        staged.published_path = publish_export_file(staged.work_path, target)


def publish_export_file(work_path, target) -> Path:
    """Put the finished ``work_path`` onto ``target``; returns the path actually written.

    Raises:
        RuntimeError: The build produced no file.
        CoreFileLockedError: Target stays locked under „Fehler melden“ (or no alternate
            name is free).
        CoreFileError: The target cannot be written for another reason.
    """
    work_path, target = Path(work_path), Path(target)
    try:
        data = core_files().read_bytes(work_path)
    except CoreFileMissingError as error:
        raise RuntimeError("Export-Datei wurde nicht erstellt.") from error
    return core_files().publish_export(target, data, kind=export_kind(target))


def write_document_output(html: str, target, render_pdf=None) -> Path:
    """Write ``html`` as HTML or (via staging) PDF, chosen by the target's suffix.

    The shared tail of every HTML->PDF exporter (Material, Markdown, Erwartungshorizont).

    Args:
        html: Complete HTML document.
        target: Already validated target path (``.html`` or ``.pdf``).
        render_pdf: ``(html, pdf_path) -> path`` printer. Callers pass their own module's
            `write_pdf_from_html`, so tests can keep patching it there; ``None`` uses the
            Chromium printer (resolved at call time, not import time).
    """
    render_pdf = render_pdf or write_pdf_from_html
    target = Path(target)
    if target.suffix.lower() == ".html":
        return core_files().publish_export(target, html_export_bytes(html), kind="html")
    with staged_export(target) as staged:
        render_pdf(html, staged.work_path)
    return staged.published_path


def _png_bytes(image) -> bytes:
    """Return the Pillow *image* encoded as PNG (same encoder as ``image.save("x.png")``)."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def publish_png_pages(target, images: Sequence) -> list[Path]:
    """Publish Pillow *images* as PNG files; returns the paths actually written.

    One image: ``target``; several: ``<stem>_01.png``, ``<stem>_02.png`` ... next to it.
    Every file goes through ``core_files().publish_export`` (setting „Gesperrte
    Zieldatei“). Shared by the page export of documents and the help-card export.

    Raises:
        ValueError: *images* is empty (nothing to export is no success).
        CoreFileLockedError: a target stays locked under „Fehler melden“.
        CoreFileError: a file cannot be written for another reason.
    """
    if not images:
        raise ValueError("Export erzeugte keine Seiten.")
    target = Path(target)
    if len(images) == 1:
        return [core_files().publish_export(target, _png_bytes(images[0]), kind="png")]
    return [
        core_files().publish_export(
            target.with_name(f"{target.stem}_{index:02d}{target.suffix}"), _png_bytes(image), kind="png"
        )
        for index, image in enumerate(images, start=1)
    ]


def publish_png_zip(target, images: Sequence, *, member_prefix: str) -> Path:
    """Publish Pillow *images* as one ZIP of PNGs (``<prefix>_001.png`` ...); returns the path written.

    The archive is built in memory and goes onto ``target`` in one step
    (``core_files().publish_export``), so no half archive is ever visible.

    Args:
        target: The validated ``.zip`` target.
        images: The pages or cards, in order.
        member_prefix: Name stem of the entries (``"page"``, ``"lernhilfe"``).

    Raises:
        ValueError: *images* is empty.
        CoreFileLockedError: the target stays locked under „Fehler melden“.
        CoreFileError: it cannot be written for another reason.
    """
    if not images:
        raise ValueError("Export erzeugte keine Seiten.")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for index, image in enumerate(images, start=1):
            archive.writestr(f"{member_prefix}_{index:03d}.png", _png_bytes(image))
    return core_files().publish_export(Path(target), buffer.getvalue(), kind="png")

"""PDF-Seiten als Bilder und temporäre PDF-Arbeitsdateien.

Einzige Stelle für das Rastern: Vorschau, Kurzentwurf, Lernhilfen und PPTX nutzen diese
Funktionen. Neue PyMuPDF-Aufrufe zum Rastern gehören hierher.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from PIL import Image

from .core_files import core_files
from .pdf_documents import open_pdf
from .render_job import stage
from .render_stages import STAGE_RASTER

PREVIEW_DPI = 150
"""Vorschau von Arbeitsblatt, Präsentation, Klausur, Material, Markdown, Erwartungshorizont."""

KURZENTWURF_PREVIEW_DPI = 145
HELP_CARD_EXPORT_DPI = 200


def page_to_image(page, dpi: int) -> Image.Image:
    """Rastert eine PyMuPDF-Seite als RGB-Bild.

    Args:
        page: Geladene `fitz.Page`.
        dpi: Auflösung.
    """
    pixmap = page.get_pixmap(dpi=dpi, alpha=False)
    return Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)


def rasterize_pdf(pdf_path, dpi: int = PREVIEW_DPI) -> list[Image.Image]:
    """Öffnet eine PDF-Datei und rastert alle Seiten.

    Args:
        pdf_path: Pfad der PDF.
        dpi: Auflösung, Standard ist die der Vorschau.
    """
    # `open_pdf` importiert PyMuPDF erst beim Aufruf: der Kurzentwurf behandelt fehlendes PyMuPDF selbst (KZF200).
    with stage(STAGE_RASTER), open_pdf(pdf_path) as document:
        return [page_to_image(page, dpi) for page in document]


@contextmanager
def temp_pdf_path() -> Iterator[Path]:
    """Liefert einen PDF-Pfad in einem privaten Temp-Ordner und löscht den Ordner danach.

    Die Datei existiert anfangs nicht; erst der Druck legt sie an (`write_pdf_from_html`
    prüft das). Ein Löschfehler nach Erfolg wird nur geloggt (``core_files().scratch_dir``),
    eine kurz gesperrte Datei überdeckt das Ergebnis also nicht.

    Example:
        >>> with temp_pdf_path() as path:
        ...     path.suffix
        '.pdf'
    """
    with core_files().scratch_dir("blattwerk-raster-") as folder:
        yield folder / "vorschau.pdf"

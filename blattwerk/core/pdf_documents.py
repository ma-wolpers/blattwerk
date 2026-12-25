"""PDF files of the core: open from memory, save in place - all through the file port.

The one place where the core turns a PDF file into a PyMuPDF document and back
(Prinzip F, bw-gui plan B7/B8):

* :func:`open_pdf` reads the bytes through ``core_files()`` and opens them in memory.
  The file is never held open, so it can be replaced, renamed or deleted while the
  document is in use (on Windows an open ``fitz.open(path)`` blocked that).
* :func:`replacing_pdf` is the single "post-process a PDF in place" step (running
  elements, help-card appendix, handout, probe links). The new content is serialised
  with ``Document.tobytes`` and written atomically by ``core_files().write_bytes``.

PyMuPDF is imported inside the functions: the Kurzentwurf preview reports a missing
PyMuPDF itself (KZF200), so importing this module must not need it.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from .core_files import core_files

__all__ = ["open_pdf", "replacing_pdf"]


def open_pdf(path):
    """Return the PDF at *path* as an in-memory ``fitz.Document`` (the caller closes it).

    Args:
        path: The PDF file.

    Raises:
        CoreFileMissingError: *path* does not exist.
        CoreFileError: it cannot be read.
        RuntimeError: PyMuPDF cannot parse the content (``fitz`` errors).

    Example:
        >>> with open_pdf(Path("blatt.pdf")) as document:  # doctest: +SKIP
        ...     document.page_count
    """
    import fitz

    return fitz.open(stream=core_files().read_bytes(Path(path)), filetype="pdf")


@contextmanager
def replacing_pdf(pdf_path, *, garbage: int = 4) -> Iterator[Callable[[object], None]]:
    """Replace ``pdf_path`` by a document saved inside the block, in one step at its end.

    ``save(doc)`` serialises ``doc`` (``garbage``, ``deflate``) into memory; the source
    document may still be open. Only when the block ends normally is the saved content
    written over ``pdf_path`` (atomically, ``core_files().write_bytes``). If ``save`` is
    never called (e.g. nothing to change) or the block raises, ``pdf_path`` stays as it
    was. The last ``save`` wins.

    Args:
        pdf_path: The PDF to replace.
        garbage: PyMuPDF clean-up level of the saved file (``4`` = deduplicate objects).

    Yields:
        ``save(doc)``: keeps ``doc`` as the future content of ``pdf_path``.

    Raises:
        CoreFileLockedError: ``pdf_path`` is open in another program at the end.
        CoreFileError: it cannot be written for another reason.

    Example:
        >>> with replacing_pdf(path) as save:  # doctest: +SKIP
        ...     with open_pdf(path) as doc:
        ...         doc.insert_pdf(other)
        ...         save(doc)
    """
    pdf_path = Path(pdf_path)
    saved: list[bytes] = []

    def save(doc) -> None:
        saved[:] = [doc.tobytes(garbage=garbage, deflate=True)]

    yield save
    if saved:
        core_files().write_bytes(pdf_path, saved[0])

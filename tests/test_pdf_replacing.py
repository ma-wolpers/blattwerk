"""Tests fuer `pdf_documents`: `replacing_pdf` (gemeinsames In-place-Speichern) und `open_pdf`."""

from __future__ import annotations

import fitz
import pytest

from blattwerk.core.pdf_documents import open_pdf, replacing_pdf


def _write_pdf(path, page_count):
    with fitz.open() as doc:
        for _ in range(page_count):
            doc.new_page()
        doc.save(path)


def _page_count(path):
    with fitz.open(path) as doc:
        return doc.page_count


def test_replacing_pdf_replaces_target_with_saved_document(tmp_path):
    target = tmp_path / "work.pdf"
    _write_pdf(target, 1)

    with replacing_pdf(target) as save:
        with fitz.open(target) as doc:
            doc.new_page()
            save(doc)

    assert _page_count(target) == 2
    assert sorted(p.name for p in tmp_path.glob("*.pdf")) == ["work.pdf"]


def test_replacing_pdf_keeps_target_and_cleans_up_on_error(tmp_path):
    target = tmp_path / "work.pdf"
    _write_pdf(target, 1)

    with pytest.raises(RuntimeError):
        with replacing_pdf(target) as save:
            with fitz.open(target) as doc:
                doc.new_page()
                save(doc)
            raise RuntimeError("boom")

    assert _page_count(target) == 1
    assert sorted(p.name for p in tmp_path.glob("*.pdf")) == ["work.pdf"]


def test_replacing_pdf_without_save_leaves_target_untouched(tmp_path):
    target = tmp_path / "work.pdf"
    _write_pdf(target, 3)

    with replacing_pdf(target):
        pass

    assert _page_count(target) == 3
    assert sorted(p.name for p in tmp_path.glob("*.pdf")) == ["work.pdf"]


def test_open_pdf_leaves_the_file_free(tmp_path):
    """Opened from memory: the file can be renamed while the document is open (Windows)."""
    target = tmp_path / "work.pdf"
    _write_pdf(target, 2)

    with open_pdf(target) as doc:
        target.rename(tmp_path / "moved.pdf")
        assert doc.page_count == 2

    assert (tmp_path / "moved.pdf").is_file()


def test_replacing_pdf_replaces_a_document_opened_with_open_pdf(tmp_path):
    target = tmp_path / "work.pdf"
    _write_pdf(target, 1)

    with replacing_pdf(target, garbage=3) as save, open_pdf(target) as doc:
        doc.new_page()
        save(doc)

    assert _page_count(target) == 2

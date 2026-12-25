"""One document, one key: spellings of the same file must not open two tabs (bw-gui plan 4.3)."""

from __future__ import annotations

from pathlib import Path

from blattwerk.ui.blatt_ui_document_tabs import BlattwerkDocumentTabsMixin
from blattwerk.ui.blatt_ui_document_type import BlattwerkDocumentTypeMixin
from blattwerk.ui.document_path_key import document_path_key
from blattwerk.ui.preview_page_cache import _file_state


def test_two_spellings_of_one_file_share_the_key(tmp_path: Path) -> None:
    document = tmp_path / "blatt.abw"
    document.write_text("x", encoding="utf-8")
    detour = tmp_path / "sub" / ".." / "blatt.abw"

    assert document_path_key(detour) == document_path_key(document)
    assert document_path_key(str(document)) == str(document.resolve())


def test_tab_key_and_document_type_key_are_the_same_function(tmp_path: Path) -> None:
    document = tmp_path / "noch nicht gespeichert.abw"

    assert BlattwerkDocumentTabsMixin._normalize_document_path(document) == document_path_key(document)
    assert BlattwerkDocumentTypeMixin._document_type_path_key(document) == document_path_key(document)


def test_preview_dependency_state_tracks_time_and_size(tmp_path: Path) -> None:
    picture = tmp_path / "bild.png"
    assert _file_state(picture) is None

    picture.write_bytes(b"1234")
    state = _file_state(picture)

    assert state is not None and state[1] == 4

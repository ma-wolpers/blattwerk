"""Speichern aus dem Editor: Bytes wie bisher, Sicherungsfehler sichtbar (bw-gui-Plan B10/B11). Nur ``tmp_path``."""

from __future__ import annotations

import os

from blattwerk.ui import blatt_ui_editor_source as source_module
from blattwerk.ui.blatt_ui_editor_source import BlattwerkAppEditorSourceMixin


class _Var:
    def __init__(self):
        self.value = ""

    def set(self, value):
        self.value = value


class _Widget:
    def __init__(self, text):
        self.text = text

    def get(self, _start, _end):
        return self.text


class _Host(BlattwerkAppEditorSourceMixin):
    """Nur, was `_save_editor_content` braucht."""

    def __init__(self, path, text, preferences=None):
        self.editor_widget = _Widget(text)
        self.status_var = _Var()
        self.user_preferences = preferences or {}
        self._path = path
        self._editor_save_after_id = None
        self._editor_has_unsaved_changes = True

    def _validate_input(self):
        return self._path

    def _requires_markdown_save_as(self, _path):
        return False

    def _record_editor_manual_block_type_usage(self, _content):
        pass

    def _update_editor_source_snapshot(self, _path):
        pass

    def _queue_editor_highlighting(self, immediate=False):
        pass

    _queue_editor_diagnostics = _queue_editor_outline = _queue_editor_highlighting


def test_save_writes_platform_line_endings_like_path_write_text(tmp_path):
    target = tmp_path / "blatt.abw"
    host = _Host(target, "Zeile 1\nZeile ä\n")

    host._save_editor_content()

    assert target.read_bytes() == "Zeile 1\nZeile ä\n".replace("\n", os.linesep).encode("utf-8")
    assert host.status_var.value == "Gespeichert"
    assert not host._editor_has_unsaved_changes


def test_failing_backup_is_shown_and_the_document_is_still_saved(tmp_path, monkeypatch):
    target = tmp_path / "blatt.abw"
    target.write_text("alt", encoding="utf-8")

    def broken_backup(_document, _preferences):
        from bw_gui.files import FileAccessError

        raise FileAccessError("Sicherungsordner ist schreibgeschützt.", path=tmp_path)

    monkeypatch.setattr(source_module, "backup_if_enabled", broken_backup)
    host = _Host(target, "neu", {"backup_on_save": True})

    host._save_editor_content()

    assert target.read_text(encoding="utf-8") == "neu"
    assert host.status_var.value.startswith("Gespeichert – Sicherung fehlgeschlagen")


def test_external_change_age_is_formatted_from_mtime():
    """Sichert den Import von ``datetime`` im Modul ab (Konflikt-Rückfrage bei fremder Änderung)."""
    import time

    text = BlattwerkAppEditorSourceMixin._format_external_change_age(time.time_ns())

    assert isinstance(text, str) and text

"""Speichern aus dem Editor: Bytes wie bisher, Sicherungsfehler sichtbar (bw-gui-Plan B10/B11), nie still über eine
fremde Änderung (Schulpilot: der Korrektor schreibt Erwartungen in die .kbw). Nur ``tmp_path``."""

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
        self._editor_loading_content = False
        self._editor_source_sync_in_progress = False
        self._editor_last_known_source_path = None
        self._editor_last_known_source_mtime_ns = None
        self.dialog_answers = []
        self.dialogs = 0
        self.loaded = []

    def _validate_input(self):
        return self._path

    _get_input_path_if_exists = _validate_input

    def _show_editor_source_conflict_dialog(self, *, input_path, age_text):
        self.dialogs += 1
        return self.dialog_answers.pop(0)

    def _load_editor_content(self, path):
        self.loaded.append(path)
        self._editor_has_unsaved_changes = False

    def remember_disk_state(self):
        """Wie nach dem Laden: der jetzige Stand der Datei ist der bekannte."""
        self._editor_last_known_source_path = self._path
        self._editor_last_known_source_mtime_ns = os.stat(self._path).st_mtime_ns

    def _requires_markdown_save_as(self, _path):
        return False

    def _record_editor_manual_block_type_usage(self, _content):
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


def _changed_from_outside(target, text="von außen"):
    """Schreibt wie ein anderes Programm und rückt die Änderungszeit sicher vor."""
    before = os.stat(target).st_mtime_ns
    target.write_text(text, encoding="utf-8")
    os.utime(target, ns=(before + 2_000_000_000, before + 2_000_000_000))


def _external_host(tmp_path, answers):
    target = tmp_path / "klausur.kbw"
    target.write_text("alt", encoding="utf-8")
    host = _Host(target, "eigene Änderung")
    host.remember_disk_state()
    host.dialog_answers = list(answers)
    _changed_from_outside(target)
    return host, target


def test_save_after_an_outside_change_asks_and_cancel_writes_nothing(tmp_path):
    host, target = _external_host(tmp_path, ["cancel"])

    host._save_editor_content()

    assert host.dialogs == 1
    assert target.read_text(encoding="utf-8") == "von außen"
    assert host._editor_has_unsaved_changes


def test_overwrite_in_the_dialog_saves_the_editor_text(tmp_path):
    host, target = _external_host(tmp_path, ["overwrite"])

    host._save_editor_content()

    assert target.read_text(encoding="utf-8") == "eigene Änderung"
    assert not host._editor_has_unsaved_changes and host.dialogs == 1


def test_discard_in_the_dialog_reloads_the_outside_version(tmp_path):
    host, target = _external_host(tmp_path, ["discard"])

    host._save_editor_content()

    assert host.loaded == [target] and target.read_text(encoding="utf-8") == "von außen"


def test_autosave_while_the_dialog_is_open_writes_nothing(tmp_path):
    host, target = _external_host(tmp_path, [])
    host._editor_source_sync_in_progress = True  # der Dialog wartet gerade auf die Wahl

    host._save_editor_content()

    assert host.dialogs == 0 and target.read_text(encoding="utf-8") == "von außen"
    assert host._editor_has_unsaved_changes


def test_own_saves_are_not_outside_changes(tmp_path):
    target = tmp_path / "klausur.kbw"
    target.write_text("alt", encoding="utf-8")
    host = _Host(target, "eins")
    host.remember_disk_state()

    host._save_editor_content()
    host.editor_widget.text = "zwei"
    host._editor_has_unsaved_changes = True
    host._save_editor_content()

    assert host.dialogs == 0 and target.read_text(encoding="utf-8") == "zwei"

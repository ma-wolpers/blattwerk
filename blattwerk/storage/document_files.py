"""Blattwerk-Dokumente als Text schreiben: atomar, Zeilenenden wie bisher.

Der eine Schreibweg für Dokumenttext aus dem Editor (Speichern, Neu, Speichern
unter). Früher schrieb jede Stelle per ``Path.write_text``; das übersetzt ``\\n`` in
das Zeilenende des Systems (unter Windows CRLF). Dieses Verhalten bleibt, jetzt
aber atomar über ``bw_gui.files`` (nie eine halbe Datei, Hilfsdatei im selben Ordner).
"""

from __future__ import annotations

import os
from pathlib import Path

from bw_gui.files import OnExisting, atomic_write_text


def write_document_text(path: Path, content: str, *, on_existing: OnExisting = OnExisting.REPLACE) -> None:
    """Schreibt Editor-Text (Zeilen mit ``\\n``) atomar mit den Zeilenenden des Systems.

    Args:
        path: Zieldatei; fehlende Elternordner werden angelegt.
        content: Text mit ``\\n`` als Zeilenende (so liefert ihn das Textfeld).
        on_existing: ``REPLACE`` (Speichern) oder ``REFUSE`` (neues Dokument: nie überschreiben).

    Raises:
        FileServiceError: Nicht geschrieben; ``FileAlreadyExistsError`` bei ``REFUSE`` und
            vorhandenem Ziel.
    """
    atomic_write_text(path, content.replace("\n", os.linesep), on_existing=on_existing)

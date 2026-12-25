"""Aufgaben ohne Antwortfeld dürfen keine Umbruch-Kette bilden (PDF-Layout).

`.task`/`.subtask` tragen `break-after: avoid-page`, damit ein Aufgabenkopf bei seinem
Antwortfeld bleibt (`assets/worksheet.css`). Fehlt das Antwortfeld (Jahrgang 11 arbeitet
im Heft, die Lösung ist in der Aufgabenfassung ausgeblendet), folgt direkt die nächste
Aufgabe bzw. endet der `--`-Abschnitt. Ohne Gegenregel reichte Chromium das `avoid` weiter:
Alle Aufgaben bis zur nächsten großen Grafik klebten zu einer Kette zusammen, die
geschlossen auf die nächste Seite rutschte, und Seite 1 blieb bis auf Kopf und Merkkasten leer.
"""

from __future__ import annotations

import pytest

FILLER_PARAGRAPHS = 18
"""So viele Absätze lassen auf Seite 1 Platz für einen Aufgabenkopf, nicht aber für 12 cm Antwortfeld."""
MATERIAL_LINES ="\n\n".join(f"Merksatz {index}: ein Satz, der eine Zeile füllt." for index in range(1, 15))
TASKS = [
    ":::task title=\"Erste\"\nAufgabe eins ohne Antwortfeld.\n:::\n:::solution\nLösung eins\n:::\n",
    ":::task title=\"Zweite\"\nAufgabe zwei ohne Antwortfeld.\n:::\n:::solution\nLösung zwei\n:::\n",
    ":::task title=\"Dritte\"\nAufgabe drei ohne Antwortfeld.\n:::\n:::solution\nLösung drei\n:::\n",
    ":::task title=\"Vierte\"\nAufgabe vier mit Grafik.\n:::\n"
    ":::geometry width=14 height=24 background=lines axis=true origin=\"7,12\"\n"
    "functions:\n  - {expr: \"x^3\"}\n:::\n",
]


def _first_page_text(tmp_path, separator):
    """Rendert ein Blatt mit Merkkasten und vier Aufgaben, getrennt durch `separator`.

    Args:
        tmp_path: pytest-Temp-Ordner für Quelle und PDF.
        separator: Text zwischen den Aufgaben, z. B. ``"--\\n"`` (Autor-Abschnitte) oder ``""``.

    Returns:
        Der Text der ersten PDF-Seite.
    """
    body = f":::material title=\"Merkkasten\"\n{MATERIAL_LINES}\n:::\n{separator}" + separator.join(TASKS)
    return _render_first_page(tmp_path, body)


def _render_first_page(tmp_path, body):
    """Rendert `body` als Arbeitsblatt-PDF und liefert den Text der ersten Seite.

    Args:
        tmp_path: pytest-Temp-Ordner für Quelle und PDF.
        body: Dokumentinhalt ohne Frontmatter.

    Returns:
        Der Text der ersten PDF-Seite.
    """
    fitz = pytest.importorskip("fitz")
    from blattwerk.core.blatt_kern_io_build import build_worksheet
    from blattwerk.core.blatt_kern_io_pdf import find_chromium_executable

    if find_chromium_executable() is None:
        pytest.skip("kein Chromium-Browser fuer den PDF-Druck")
    source = tmp_path / "blatt.abw"
    source.write_text(f"---\nTitel: Kette\nFach: M\nThema: T\n---\n{body}", encoding="utf-8")
    out = tmp_path / "blatt.pdf"
    build_worksheet(source, out, document_type="worksheet", block_on_critical=False)
    with fitz.open(out) as doc:
        return doc[0].get_text()


@pytest.mark.parametrize("separator", ["--\n", ""], ids=["mit-abschnitten", "ohne-abschnitte"])
def test_tasks_without_answer_fields_start_on_first_page(tmp_path, separator):
    """Die erste Aufgabe passt unter den Merkkasten und muss dort auch stehen."""
    assert "Erste" in _first_page_text(tmp_path, separator)


def test_task_head_still_stays_with_its_answer_field(tmp_path):
    """Gegenprobe zum ursprünglichen Zweck: Passt das Antwortfeld nicht mehr auf Seite 1,
    wandert der Aufgabenkopf mit auf Seite 2, statt allein unten stehen zu bleiben."""
    filler = "\n\n".join(f"Fülltext {index}." for index in range(1, FILLER_PARAGRAPHS + 1))
    body = f"{filler}\n\n:::task title=\"Kopf\"\nAufgabe mit Antwortfeld.\n:::\n:::space height=12cm\n:::\n"
    first_page = _render_first_page(tmp_path, body)
    assert f"Fülltext {FILLER_PARAGRAPHS}." in first_page  # Platz für den Kopf wäre da
    assert "Kopf" not in first_page

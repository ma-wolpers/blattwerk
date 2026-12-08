"""Selbsteinschätzung mit Erklärung und Aufgabenverweisen (`:::selfcheck`, `id=`).

Geprüft werden Parser (`selfcheck_items.parse_selfcheck_items`), die Auflösung der
ids in sichtbare Aufgabennummern, das gerenderte HTML (Erklärung, Spalte
„Aufgaben“, Dokumentsprache) und die Validator-Codes `TR001`/`TR002`.
"""

from __future__ import annotations

from app.core.blatt_kern_layout_render import render_html
from app.core.blatt_kern_shared import parse_blocks
from app.core.blatt_validator import inspect_markdown_text
from app.core.selfcheck_items import parse_selfcheck_items

DOC_BODY = (
    ":::task title=\"Eins\" id=eins\nA\n:::\n"
    ":::task title=\"Zwei\"\nB\n:::\n"
    ":::subtask\nB a\n:::\n"
    ":::subtask id=zwei_b\nB b\n:::\n"
    ":::selfcheck scale=smiley steps=3\n"
    "- Ich kann Eins. -> eins, zwei_b\n"
    "  Das heißt: ganz einfach erklärt.\n"
    "- Ich kann ohne Verweis.\n"
    ":::\n"
)


def _render(body, meta=None):
    """Rendert `body` als Arbeitsblatt-HTML (ohne Lösungen)."""
    return render_html(meta or {"Titel": "T"}, parse_blocks(body))


def _codes(body):
    """Diagnosecodes des Validators für ein Arbeitsblatt mit `body`."""
    document = inspect_markdown_text(f"---\nTitel: T\nFach: M\nThema: T\n---\n{body}")
    return [diagnostic.code for diagnostic in document.diagnostics]


def test_parser_reads_statement_explanation_and_refs():
    """Aussage, eingerückte Erklärung und `-> ids` landen in getrennten Feldern."""
    items = parse_selfcheck_items("- Ich kann X. -> a, b\n  Erste Zeile\n  zweite Zeile\n- Ohne")
    assert [(item.statement, item.explanation, item.task_ids) for item in items] == [
        ("Ich kann X.", "Erste Zeile zweite Zeile", ("a", "b")),
        ("Ohne", "", ()),
    ]


def test_parser_keeps_legacy_lines_without_bullets_as_statements():
    """Nicht eingerückte Zeilen ohne Aufzählungszeichen bleiben eigene Aussagen (Altbestand)."""
    items = parse_selfcheck_items("Erste Aussage\nZweite Aussage")
    assert [item.statement for item in items] == ["Erste Aussage", "Zweite Aussage"]


def test_refs_resolve_to_current_task_numbers():
    """`eins` ist Aufgabe 1, `zwei_b` die Teilaufgabe 2b -- Spalte „Aufgaben“ zeigt „1, 2b“."""
    html = _render(DOC_BODY)
    assert "<span class='selfcheck-refs'>1, 2b</span>" in html
    assert "<span class='selfcheck-refs'>Aufgaben</span>" in html
    assert "<span class='selfcheck-explanation'>" in html


def test_refs_follow_reordering():
    """Steht eine neue Aufgabe davor, verschieben sich die Verweise mit."""
    html = _render(":::task title=\"Neu\"\nN\n:::\n" + DOC_BODY)
    assert "<span class='selfcheck-refs'>2, 3b</span>" in html


def test_header_uses_document_language():
    """Die Spaltenüberschrift kommt aus den Dokument-Labels (pt-BR: „Questões“)."""
    html = _render(DOC_BODY, meta={"Titel": "T", "Sprache": "pt-BR"})
    assert "<span class='selfcheck-refs'>Questões</span>" in html


def test_selfcheck_without_refs_renders_as_before():
    """Ohne Verweise gibt es weder Verweisspalte noch Kopfzeile."""
    html = _render(":::selfcheck\n- Ich kann A.\n:::\n")
    assert "<span class='selfcheck-refs'>" not in html
    assert "<div class='selfcheck-header-row'>" not in html


def test_valid_references_produce_no_tr_codes():
    """Alle ids bekannt und eindeutig: keine `TR`-Diagnose."""
    assert not [code for code in _codes(DOC_BODY) if code.startswith("TR")]


def test_unknown_reference_is_tr001():
    """Ein Verweis auf eine nicht vorhandene id ist `TR001`."""
    assert "TR001" in _codes(":::task id=a\nA\n:::\n:::selfcheck\n- X -> b\n:::\n")


def test_duplicate_id_is_tr002():
    """Zwei Aufgaben mit derselben id sind `TR002`."""
    assert "TR002" in _codes(":::task id=a\nA\n:::\n:::task id=a\nB\n:::\n")

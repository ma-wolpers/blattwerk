"""Erwartungshorizont (Phase 6): Inhalt, Fehlerverhalten, Export."""

import fitz
import pytest

from blattwerk.core.exam_expectation_horizon import build_expectation_horizon, build_expectation_horizon_html

HEAD = "---\ndocument_type: exam\nTitel: Klausur 1\nFach: Mathe\nDatum: 1.10.\n---\n"


def _html(body):
    return build_expectation_horizon_html(HEAD + body)


def test_contains_expectations_but_neither_task_text_nor_solution():
    """Nur `:::expectation` erscheint; Aufgabentext und Musterlösung nie, auch nicht mit Punkten darin."""
    html, diagnostics = _html(
        ":::task points=3 afb=1\nGEHEIMER AUFGABENTEXT\n:::\n:::solution\nGEHEIME LÖSUNG (3P)\n:::\n"
        ":::expectation\nAnsatz\nmit zweiter Zeile (1P)\nErgebnis (2P)\n:::\n"
    )
    assert "GEHEIMER AUFGABENTEXT" not in html and "GEHEIME LÖSUNG" not in html
    assert "Ansatz mit zweiter Zeile" in html and "Ergebnis" in html
    assert diagnostics == []


def test_number_column_shows_only_written_numbers():
    """Die Spalte „Nr.“ zeigt selbst geschriebene Nummern und bleibt sonst leer -- nie automatisch gezählt."""
    html, _ = _html(":::task points=3 afb=1\nA\n:::\n:::expectation\n2. Schritt (1P)\nohne Nummer (2P)\n:::\n")
    assert "<td class='num'>2</td><td>Schritt</td>" in html and "<td class='num'></td><td>ohne Nummer</td>" in html
    assert "<td class='num'>1</td>" not in html


def test_merged_solutions_and_targets_are_listed_per_subtask():
    body = (
        ":::task afb=2\nA\n:::\n:::subtask points=2\na\n:::\n:::subtask points=1,5\nb\n:::\n"
        ":::expectation\n1. zu b (1,5P)\n:::\n:::expectation target=a\n1. zu a (1P)\n:::\n:::expectation target=a\n1. auch zu a (1P)\n:::\n"
    )
    html, _ = _html(body)
    a_pos, b_pos = html.index("Aufgabe 1a (2 P)"), html.index("Aufgabe 1b (1,5 P)")
    assert a_pos < html.index("zu a") < html.index("auch zu a") < b_pos < html.index("zu b")
    assert "<td class='pts'>1,5</td>" in html


def test_missing_points_and_missing_expectations_are_warnings():
    html, diagnostics = _html(":::task points=2 afb=1\nA\n:::\n:::expectation\n1. ohne Punkte\n:::\n:::task points=1 afb=1\nB\n:::\n")
    codes = [d.code for d in diagnostics]
    assert codes == ["SL005", "SL007"]
    assert "keine Erwartung hinterlegt" in html


def test_parts_subtotals_and_no_afb_statistics():
    """Teilsummen je Hilfsmittel-Teil; die AFB-Statistik ist intern und fehlt im Horizont."""
    html, _ = _html(":::task points=4 afb=1\nA\n:::\n:::expectation\n1. x (4P)\n:::\n--hm\n:::task points=6 afb=3\nB\n:::\n:::expectation\n1. y (6P)\n:::\n")
    assert html.index("Teil A – hilfsmittelfrei") < html.index("Summe Teil A: 4 P") < html.index("Teil B – mit Hilfsmitteln")
    assert "Summe Teil B: 6 P" in html
    assert "Anforderungsbereich" not in html and "AFB" not in html and "%" not in html.split("<body>")[1]


def test_no_parts_without_aid_split():
    """Ohne `--hm` keine Teilüberschriften und keine Teilsummen."""
    html, _ = _html(":::task points=4\nA\n:::\n:::expectation\n1. x (4P)\n:::\n")
    assert "Teil A" not in html and "Summe Teil" not in html


@pytest.mark.parametrize(
    "body",
    [
        ":::task points=10\nA\n:::\n:::subtask points=3\na\n:::\n:::subtask points=4\nb\n:::\n",  # PK001
        ":::task points=4\nA\n:::\n:::expectation\n1. x (3P)\n:::\n",  # PK002
        ":::task\nA\n:::\n:::subtask points=1\na\n:::\n:::subtask\nb\n:::\n",  # PK004
        ":::task\nA\n:::\n:::subtask points=1\na\n:::\n:::subtask points=1\nb\n:::\n:::expectation target=task\n1. x (2P)\n:::\n",  # PK005
        ":::task\nA\n:::\n:::subtask\na\n:::\n:::subtask\nb\n:::\n:::expectation target=z\n1. x\n:::\n",  # SL008
    ],
)
def test_point_errors_block_export(tmp_path, body):
    source = tmp_path / "k.kbw"
    source.write_text(HEAD + body, encoding="utf-8")
    with pytest.raises(ValueError):
        build_expectation_horizon(source, tmp_path / "ewh.html")
    assert not (tmp_path / "ewh.html").exists()


def test_html_and_pdf_export(tmp_path):
    source = tmp_path / "k.kbw"
    source.write_text(HEAD + ":::task points=2 afb=1\nA\n:::\n:::expectation\n1. Formel $x^2$ (2P)\n:::\n", encoding="utf-8")
    diagnostics = []

    html_out = build_expectation_horizon(source, tmp_path / "ewh.html", diagnostics_out=diagnostics)
    pdf_out = build_expectation_horizon(source, tmp_path / "ewh.pdf")

    assert "Erwartungshorizont" in html_out.read_text(encoding="utf-8") and diagnostics == []
    with fitz.open(pdf_out) as doc:
        assert "Erwartungshorizont" in doc[0].get_text()


def test_export_dialog_offers_expectation_horizon_only_as_pdf_or_html():
    from blattwerk.ui.export_dialog_worksheet import WorksheetExportDialog

    class _Var:
        def __init__(self, value):
            self.value = value

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    dialog = WorksheetExportDialog.__new__(WorksheetExportDialog)
    dialog.mode_var = _Var("expectation")
    assert dialog._allowed_formats() == ["pdf", "html"]
    dialog.mode_var = _Var("worksheet")
    assert "png" in dialog._allowed_formats()


def test_horizon_uses_the_smaller_base_font():
    """Kompakter Druck: Grundschrift 9 pt, Überschriften proportional kleiner."""
    html, _diagnostics = _html(":::task points=1 afb=1\nA\n:::\n:::expectation\n1. x (1P)\n:::\n")
    assert "font-size: 9pt" in html and "h1 { font-size: 14pt" in html


def _preview(source, document_type="exam"):
    from blattwerk.core.build_requests import WorksheetDesignOptions
    from blattwerk.core.document_preview_build import build_preview_images_for_document

    return build_preview_images_for_document(
        source,
        document_type=document_type,
        include_solutions=False,
        page_format="a4",
        contrast_profile="standard",
        worksheet_design=WorksheetDesignOptions("default", "default", "normal"),
        preview_variant="expectation",
    )


def test_preview_variant_expectation_rasterizes_the_horizon(tmp_path):
    source = tmp_path / "k.kbw"
    source.write_text(HEAD + ":::task points=2\nA\n:::\n:::expectation\n1. ohne Punkte\n:::\n:::task points=1\nB\n:::\n", encoding="utf-8")

    pages, diagnostics = _preview(source)

    assert len(pages) >= 1
    assert [diag.code for diag in diagnostics] == ["SL005", "SL007"]  # Hinweise des Horizonts kommen mit


def test_preview_variant_expectation_blocks_on_point_errors(tmp_path):
    source = tmp_path / "k.kbw"
    source.write_text(HEAD + ":::task points=4\nA\n:::\n:::expectation\n1. x (3P)\n:::\n", encoding="utf-8")

    with pytest.raises(ValueError):
        _preview(source)


def test_preview_variant_expectation_requires_a_type_with_horizon(tmp_path):
    source = tmp_path / "a.abw"
    source.write_text("---\ndocument_type: worksheet\n---\n:::task\nA\n:::\n", encoding="utf-8")

    with pytest.raises(ValueError, match="keinen Erwartungshorizont"):
        _preview(source, document_type="worksheet")

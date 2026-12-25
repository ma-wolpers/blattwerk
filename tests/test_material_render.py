"""Tests für den Dokumenttyp Material (`.mbw`): Unterart, Parser, HTML, Validator, Dispatch, Fit."""

from pathlib import Path

import fitz
import pytest

from blattwerk.core.blatt_kern_io_pdf import find_chromium_executable
from blattwerk.core.build_requests import WorksheetBuildRequest, WorksheetDesignOptions
from blattwerk.core.document_diagnostics import inspect_document_text
from blattwerk.core.document_export_build import export_document_html, export_document_pdf
from blattwerk.core.document_preview_build import build_preview_images_for_document
from blattwerk.core.document_type_registry import DOCUMENT_TYPE_MATERIAL
from blattwerk.core.document_type_templates import build_new_document_content
from blattwerk.core.material.kinds import KARTEN, KIND_IDS, SCHILDER, frontmatter_fields, kind_for
from blattwerk.core.material.render import build_material, render_material_html
from blattwerk.core.material.source import parse_material
from blattwerk.core.material.validator import inspect_material_text

HEAD = "---\ndocument_type: material\nart: schilder\n{extra}---\n"


def _doc(body: str, extra: str = "") -> str:
    """Baut ein `.mbw`-Dokument (Unterart Schilder) mit optionalen Frontmatter-Zeilen."""
    return HEAD.format(extra=extra) + body


# -- Unterart ----------------------------------------------------------------------


def test_kind_is_read_case_insensitively_and_unknown_is_none():
    assert kind_for("Schilder") is SCHILDER
    assert kind_for("domino-x") is None and kind_for(None) is None and kind_for(True) is None


def test_missing_or_unknown_kind_blocks_rendering_with_allowed_values():
    for head in ("---\ndocument_type: material\n---\n", "---\ndocument_type: material\nart: zettel\n---\n"):
        with pytest.raises(ValueError, match="erlaubt: " + ", ".join(KIND_IDS)):
            render_material_html(head + "A\n")
        assert [d.code for d in inspect_material_text(head + "A\n")] == ["MBW001"]


def test_frontmatter_fields_offer_kind_then_its_options():
    assert [spec.name for spec in frontmatter_fields(None)] == ["art"]
    fields = {spec.name: spec for spec in frontmatter_fields(SCHILDER)}
    assert set(fields) == {"art", "ausrichtung", "fett", "schriftgroesse", "pro_seite", "kopien", "rand"}
    assert fields["pro_seite"].allowed_values == frozenset({"1", "2", "4", "6", "8", "9", "12", "16"})


def test_karten_share_card_building_with_schilder_but_not_defaults():
    assert KARTEN.build_cards is SCHILDER.build_cards
    assert KARTEN.layout.portrait_grid is SCHILDER.layout.portrait_grid
    options = parse_material(_doc("A").replace("art: schilder", "art: karten")).options
    assert (options.pro_seite, options.fett, options.rand_mm) == (8, False, 5.0)
    assert {spec.name: spec.default for spec in frontmatter_fields(KARTEN)}["pro_seite"] == "8"


def test_karten_fill_a_two_by_four_sheet_with_normal_weight():
    html = render_material_html(_doc("".join(f"K{n}\n---\n" for n in range(8))).replace("art: schilder", "art: karten"))
    assert html.count('<section class="bogen">') == 1 and html.count('<div class="karte">') == 8
    assert "grid-template-columns: repeat(2, 105mm); grid-template-rows: repeat(4, 74.25mm)" in html
    assert "font-weight: normal" in html and "padding: 5mm" in html
    assert inspect_material_text(_doc("A\n").replace("art: schilder", "art: karten")) == []


# -- Parser ------------------------------------------------------------------------


def test_parse_splits_on_separator_and_keeps_inner_line_breaks():
    doc = parse_material(_doc("\nZweckbindung\n\n---\n\nTreu und\nGlauben\n---\nC\n"))
    assert [s.text for s in doc.sections] == ["Zweckbindung", "Treu und\nGlauben", "C"]
    assert doc.sections[0].line_number == 6  # Zeile im Gesamtdokument (5 ist die Leerzeile)
    assert doc.empty_segment_lines == ()


def test_frontmatter_fence_is_not_a_section_separator():
    doc = parse_material("---\nart: schilder\n---\nNur eins\n")
    assert [s.text for s in doc.sections] == ["Nur eins"]


def test_empty_segments_are_skipped_and_reported_by_line():
    doc = parse_material(_doc("A\n---\n\n---\nB\n---\n"))
    assert [s.text for s in doc.sections] == ["A", "B"]
    assert doc.empty_segment_lines == (6, 10)


def test_options_defaults_and_values():
    assert parse_material(_doc("A")).options.ausrichtung == "hoch"
    options = parse_material(_doc("A", "ausrichtung: quer\nfett: nein\nrand: 7,5\nschriftgroesse: maximal\n")).options
    assert (options.ausrichtung, options.fett, options.rand_mm, options.schriftgroesse) == ("quer", False, 7.5, "maximal")


def test_invalid_options_fall_back_to_defaults():
    options = parse_material(_doc("A", "ausrichtung: schräg\nfett: vielleicht\nrand: 500\nschriftgroesse: riesig\n")).options
    assert (options.ausrichtung, options.fett, options.rand_mm, options.schriftgroesse) == ("hoch", True, 15.0, "einheitlich")


def test_margin_default_depends_on_grid_and_explicit_value_wins():
    assert parse_material(_doc("A")).options.rand_mm == 15.0
    assert parse_material(_doc("A", "pro_seite: 12\n")).options.rand_mm == 5.0
    assert parse_material(_doc("A", "pro_seite: 12\nrand: 8\n")).options.rand_mm == 8.0
    assert parse_material(_doc("A", "pro_seite: 12\nrand: 999\n")).options.rand_mm == 5.0


# -- HTML --------------------------------------------------------------------------


def test_html_has_one_page_per_sign_by_default_and_escapes_text():
    html = render_material_html(_doc("a < b\n---\nZwei\nZeilen\n"))
    assert html.count('<section class="bogen">') == 2
    assert html.count('<div class="karte">') == 2
    assert "repeat(1, 210mm)" in html and "repeat(1, 297mm)" in html
    assert "dashed" not in html  # keine Schnittlinien bei einer Karte pro Seite
    assert "a &lt; b" in html
    assert "Zwei<br>Zeilen" in html


def test_copies_fill_grid_pages_and_last_page_may_be_partial():
    html = render_material_html(_doc("A\n---\nB\n", "pro_seite: 4\nkopien: 7\n"))
    assert html.count('<div class="karte">') == 14
    assert html.count('<section class="bogen">') == 4  # 14 Zellen / 4 je Seite
    first_page = html.split('<section class="bogen">')[1]
    assert first_page.count(">A</p>") == 4  # Kopien stehen direkt hintereinander


@pytest.mark.parametrize(
    ("extra", "columns", "rows"),
    [("pro_seite: 12\n", "repeat(3, 70mm)", "repeat(4, 74.25mm)"),
     ("pro_seite: 12\nausrichtung: quer\n", "repeat(4, 74.25mm)", "repeat(3, 70mm)"),
     ("pro_seite: 2\n", "repeat(1, 210mm)", "repeat(2, 148.5mm)")],
)
def test_grid_shape_follows_per_page_and_orientation(extra, columns, rows):
    html = render_material_html(_doc("A", extra))
    assert f"grid-template-columns: {columns}; grid-template-rows: {rows}" in html


def test_cut_lines_only_on_inner_cell_edges():
    html = render_material_html(_doc("A", "pro_seite: 12\n"))
    assert ".karte { border-right: 0.3mm dashed #888; border-bottom: 0.3mm dashed #888; }" in html
    assert ".karte:nth-child(3n) { border-right: none; }" in html
    assert ".karte:nth-child(n+10) { border-bottom: none; }" in html  # letzte Zeile: Zellen 10-12


def test_html_formats_text_with_shared_short_text_renderer():
    html = render_material_html(_doc("**Wer** bin ich?\n- Auf **Zehntel**\n- zwei\n\na) eins\nb) zwei\n---\nNur Text\n"))
    assert "<strong>Wer</strong> bin ich?" in html
    assert '<ul class="cell-list"><li>Auf <strong>Zehntel</strong></li><li>zwei</li></ul>' in html
    assert '<ol type="a" class="cell-list cell-list--alpha cell-gap">' in html
    assert html.count('class="fit-text fit-text--block"') == 1  # nur die Karte mit Liste
    assert '<div class="fit-text"><p class="cell-paragraph">Nur Text</p></div>' in html


def test_formulas_reach_mathjax_inline_and_are_noted_for_html_export():
    html = render_material_html(_doc("Runde $\\frac{7}{4}$\n---\n$$x^2$$\n"))
    assert "$\\frac{7}{4}$" in html and "$$x^2$$" in html  # Formelquelle unverändert für MathJax
    assert "inlineMath: [['$$', '$$'], ['$', '$']]" in html and "displayMath: []" in html
    assert "linebreaks: { inline: false }" in html  # Formel wird kleiner, nie umbrochen
    assert "MathJax.startup.promise" in html  # Fit misst nach dem Formelsatz erneut
    notices = [d for d in inspect_material_text(_doc("A\n---\nB\nRunde $x$\n---\n$y$\n")) if d.code == "MBW006"]
    assert [(d.line_number, d.severity) for d in notices] == [(8, "warning")]  # nur die erste Formel


def test_html_page_geometry_and_weight_follow_options():
    portrait = render_material_html(_doc("A"))
    landscape = render_material_html(_doc("A", "ausrichtung: quer\nfett: nein\nrand: 20\n"))
    assert "size: A4 portrait" in portrait and "width: 210mm; height: 297mm" in portrait
    assert "font-weight: bold" in portrait
    assert "size: A4 landscape" in landscape and "width: 297mm; height: 210mm" in landscape
    assert "padding: 20mm" in landscape and "font-weight: normal" in landscape


def test_fit_script_mode_follows_schriftgroesse():
    assert "var uniform = true;" in render_material_html(_doc("A"))
    assert "var uniform = false;" in render_material_html(_doc("A", "schriftgroesse: maximal\n"))


# -- Validator ---------------------------------------------------------------------


def test_validator_codes():
    assert [d.code for d in inspect_material_text(_doc("A\n---\nB\n"))] == []
    assert [d.code for d in inspect_material_text(_doc("\n"))] == ["MBW002"]
    empty = inspect_material_text(_doc("A\n---\n---\nB\n"))
    assert [(d.code, d.line_number) for d in empty] == [("MBW003", 6)]
    bad = inspect_material_text(_doc("A", "ausrichtung: schräg\nrand: x\n"))
    assert [d.code for d in bad] == ["MBW004", "MBW004"]
    grid = inspect_material_text(_doc("A", "pro_seite: 5\nkopien: 0\n"))
    assert [d.code for d in grid] == ["MBW004", "MBW004"]
    assert "pro_seite: '5' (erlaubt: 1, 2, 4, 6, 8, 9, 12, 16)" in grid[0].message
    options = parse_material(_doc("A", "pro_seite: 5\nkopien: ja\n")).options
    assert (options.pro_seite, options.kopien) == (1, 1)


def test_document_diagnostics_dispatches_to_material_validator():
    result = inspect_document_text(_doc("\n"), document_type=DOCUMENT_TYPE_MATERIAL)
    assert "MBW002" in [d.code for d in result.diagnostics]


def test_new_document_template_is_valid_and_names_all_kinds():
    text = build_new_document_content(DOCUMENT_TYPE_MATERIAL, {})
    assert inspect_document_text(text, document_type=DOCUMENT_TYPE_MATERIAL).diagnostics == ()
    assert len(parse_material(text).sections) == 2
    assert f"art: schilder              # Unterart: {' | '.join(KIND_IDS)}" in text


# -- Übersicht ---------------------------------------------------------------------


def test_overview_shows_each_distinct_card_once_with_print_count():
    html = render_material_html(_doc("A\n---\nB\n---\nA\n", "pro_seite: 4\nkopien: 3\n"), view="overview")
    assert html.count('<div class="karte">') == 2  # A nur einmal
    assert "<b>1</b> · 6×" in html and "<b>2</b> · 3×" in html  # Vorkommen × kopien
    assert "Übersicht · Schilder · 2 verschiedene · 9 Karten auf 3 Druckbögen (4 pro Seite)" in html
    assert "size: A4 portrait" in html and "dashed" not in html  # Lehrkraftblatt, keine Schnittlinien


def test_overview_scales_cells_and_margin_from_the_print_grid():
    # pro_seite 4 hoch: Zelle 105 × 148,5 mm; Übersichtskarte (180 - 3·4) / 4 = 42 mm breit → Faktor 0,4
    html = render_material_html(_doc("A", "pro_seite: 4\nrand: 10\n"), view="overview")
    assert "width: 42mm; height: 59.4mm" in html
    assert "padding: 4mm" in html
    assert "<b>1</b></figcaption>" in html  # einmal gedruckt: keine Anzahl


def test_unknown_view_is_rejected():
    with pytest.raises(ValueError, match="keine Ansicht"):
        render_material_html(_doc("A"), view="solution")


# -- Dispatch (PDF-Erzeugung gestubbt) ---------------------------------------------


def _fake_pdf_writer(calls):
    """Ersatz für `write_pdf_from_html`: merkt das HTML, schreibt eine 1-Seiten-PDF."""

    def _write(html, target):
        calls.append(html)
        doc = fitz.open()
        doc.new_page()
        doc.save(str(target))
        return Path(target)

    return _write


def _request(tmp_path) -> WorksheetBuildRequest:
    """Minimaler Worksheet-Request; die Material-Pipeline darf ihn nicht nutzen."""
    return WorksheetBuildRequest(input_path=tmp_path / "x.mbw", output_path=tmp_path / "x.pdf")


def test_preview_and_exports_use_material_pipeline(monkeypatch, tmp_path):
    calls: list[str] = []
    monkeypatch.setattr("blattwerk.core.material.render.write_pdf_from_html", _fake_pdf_writer(calls))
    source = tmp_path / "x.mbw"
    source.write_text(_doc("Zweckbindung\n"), encoding="utf-8")

    pages, diagnostics = build_preview_images_for_document(
        source,
        document_type=DOCUMENT_TYPE_MATERIAL,
        include_solutions=False,
        page_format="a4_portrait",
        contrast_profile="standard",
        worksheet_design=WorksheetDesignOptions("indigo", "segoe", "normal"),
    )
    assert len(pages) == 1 and diagnostics == []

    pdf = export_document_pdf(input_path=source, output_path=tmp_path / "out", document_type=DOCUMENT_TYPE_MATERIAL,
                              include_solutions=False, worksheet_request=_request(tmp_path))
    html = export_document_html(input_path=source, output_path=tmp_path / "out", document_type=DOCUMENT_TYPE_MATERIAL,
                                include_solutions=False, worksheet_request=_request(tmp_path))
    assert pdf.suffix == ".pdf" and pdf.exists()
    assert html.suffix == ".html" and 'class="karte"' in html.read_text(encoding="utf-8")
    assert len(calls) == 2 and all("Zweckbindung" in c for c in calls)


def test_overview_view_reaches_preview_and_every_export(monkeypatch, tmp_path):
    calls: list[str] = []
    monkeypatch.setattr("blattwerk.core.material.render.write_pdf_from_html", _fake_pdf_writer(calls))
    source = tmp_path / "x.mbw"
    source.write_text(_doc("Zweckbindung\n"), encoding="utf-8")
    common = dict(document_type=DOCUMENT_TYPE_MATERIAL, include_solutions=False)

    build_preview_images_for_document(
        source, **common, page_format="a4_portrait", contrast_profile="standard",
        worksheet_design=WorksheetDesignOptions("indigo", "segoe", "normal"), preview_variant="overview",
    )
    export_document_pdf(input_path=source, output_path=tmp_path / "out", worksheet_request=_request(tmp_path),
                        view="overview", **common)
    html = export_document_html(input_path=source, output_path=tmp_path / "out", worksheet_request=_request(tmp_path),
                                view="overview", **common)
    assert len(calls) == 2 and all("Übersicht · Schilder" in c for c in calls)
    assert "Übersicht · Schilder" in html.read_text(encoding="utf-8")


# -- Integration (echtes Chromium) -------------------------------------------------

needs_chromium = pytest.mark.skipif(find_chromium_executable() is None, reason="kein Chromium-Browser installiert")
LONG = "Rechtmäßigkeit, Verarbeitung nach Treu und Glauben, Transparenz"
MM = 72 / 25.4


def _span_sizes(page) -> list[tuple[float, fitz.Rect]]:
    """Alle Text-Spans einer PDF-Seite als (Schriftgröße, Bounding-Box)."""
    return [
        (span["size"], fitz.Rect(span["bbox"]))
        for block in page.get_text("dict")["blocks"]
        for line in block.get("lines", [])
        for span in line["spans"]
        if span["text"].strip()
    ]


def _build_pdf(tmp_path, extra=""):
    """Baut drei Schilder als echte PDF und liefert das geöffnete Dokument."""
    source = tmp_path / "s.mbw"
    source.write_text(_doc(f"Zweckbindung\n---\nRechenschaftspflicht\n---\n{LONG}\n", extra), encoding="utf-8")
    return fitz.open(build_material(source, tmp_path / "s.pdf"))


@needs_chromium
def test_uniform_signs_share_one_size_and_stay_inside_margins(tmp_path):
    doc = _build_pdf(tmp_path)
    assert len(doc) == 3
    sizes = set()
    for page in doc:
        assert round(page.rect.width) == 595 and round(page.rect.height) == 842
        usable = fitz.Rect(15 * MM, 15 * MM, page.rect.width - 15 * MM, page.rect.height - 15 * MM)
        for size, box in _span_sizes(page):
            sizes.add(round(size, 1))
            assert usable + (-1, -1, 1, 1) & box == box  # 1pt Toleranz für Rundung
    assert len(sizes) == 1
    # Das breiteste Wort bestimmt die Größe und füllt die Nutzbreite fast ganz.
    widest = _span_sizes(doc[1])[0][1].width
    assert widest >= 0.85 * (595 - 30 * MM)


@needs_chromium
def test_multiline_formatted_sign_stays_inside_margins(tmp_path):
    # Viele kurze Zeilen: die Höhe begrenzt, nicht das breiteste Wort. Das Fit
    # muss gegen die Inhaltsbox (ohne Rand) messen.
    lines = "\n".join(f"- Punkt {n}" for n in range(1, 15))
    source = tmp_path / "m.mbw"
    source.write_text(_doc(f"**Liste**\n{lines}\n"), encoding="utf-8")
    page = fitz.open(build_material(source, tmp_path / "m.pdf"))[0]
    usable = fitz.Rect(15 * MM, 15 * MM, page.rect.width - 15 * MM, page.rect.height - 15 * MM)
    spans = _span_sizes(page)
    # Span-Boxen enthalten die volle Ober-/Unterlänge der Schrift, die bei
    # line-height 1.2 über die Zeilenbox hinausragt: Toleranz wächst mit der Größe.
    assert spans and all(usable + (-0.1 * s, -0.1 * s, 0.1 * s, 0.1 * s) & box == box for s, box in spans)
    assert max(box.y1 for _s, box in spans) >= usable.y1 - 0.15 * usable.height  # füllt die Höhe fast ganz


@needs_chromium
def test_twelve_copies_fill_one_page_and_stay_inside_their_cells(tmp_path):
    source = tmp_path / "k.mbw"
    source.write_text(_doc("**Wer bin ich?**\n- Auf **Zehntel** 3,5\n- Auf Ganze 4\n\na) Findet alle.\n",
                           "pro_seite: 12\nkopien: 12\nfett: nein\n"), encoding="utf-8")
    doc = fitz.open(build_material(source, tmp_path / "k.pdf"))
    assert len(doc) == 1
    spans = _span_sizes(doc[0])
    cell_w, cell_h = 70 * MM, 74.25 * MM
    cells = {}
    for size, box in spans:
        col, row = int(box.x0 // cell_w), int(box.y0 // cell_h)
        cells.setdefault((col, row), []).append(box)
        tol = 0.1 * size
        inner = fitz.Rect(col * cell_w + 5 * MM, row * cell_h + 5 * MM, (col + 1) * cell_w - 5 * MM, (row + 1) * cell_h - 5 * MM)
        assert inner + (-tol, -tol, tol, tol) & box == box
    assert len(cells) == 12 and len({round(s, 1) for s, _box in spans}) == 1


@needs_chromium
def test_maximal_sizes_each_sign_and_landscape_turns_page(tmp_path):
    doc = _build_pdf(tmp_path, "ausrichtung: quer\nschriftgroesse: maximal\n")
    assert round(doc[0].rect.width) == 842
    short = _span_sizes(doc[0])[0][0]
    long = _span_sizes(doc[2])[0][0]
    assert short > long


@needs_chromium
def test_overview_pdf_keeps_every_card_text_inside_its_mini_card(tmp_path):
    source = tmp_path / "k.mbw"
    source.write_text(_doc("".join(f"Karte {n}\n---\n" for n in range(10)), "pro_seite: 12\nkopien: 12\n"), encoding="utf-8")
    doc = fitz.open(build_material(source, tmp_path / "k_uebersicht.pdf", view="overview"))
    assert doc.page_count == 1
    spans = _span_sizes(doc[0])
    for _size, rect in spans:
        assert 15 * MM - 1 <= rect.x0 and rect.x1 <= 195 * MM + 1  # alles innerhalb des Seitenrands
    texts = {span["text"].strip() for block in doc[0].get_text("dict")["blocks"]
             for line in block.get("lines", []) for span in line["spans"]}
    assert {str(n) for n in range(1, 11)} <= texts  # zehn verschiedene Karten, nummeriert


@needs_chromium
def test_fraction_is_typeset_and_fitted_inside_the_card(tmp_path):
    source = tmp_path / "f.mbw"
    source.write_text(_doc("**Runde** $\\frac{7}{4}$ auf Ganze\n---\nZwei\n", "pro_seite: 2\n"), encoding="utf-8")
    page = fitz.open(build_material(source, tmp_path / "f.pdf"))[0]
    text = page.get_text()
    assert "Runde" in text and "frac" not in text and "$" not in text  # MathJax hat gesetzt
    # Obere Zelle: 210 × 148,5 mm, Rand 5 mm; der Bruch ist SVG (Pfade), keine Schrift.
    cell = fitz.Rect(5 * MM, 5 * MM, 205 * MM, 143.5 * MM)
    glyphs = [d["rect"] for d in page.get_drawings() if d["rect"].y1 < 148 * MM and d["rect"].width < 100 * MM]
    assert glyphs, "keine Formel-Pfade gefunden"
    for rect in glyphs:
        assert cell.contains(rect), rect

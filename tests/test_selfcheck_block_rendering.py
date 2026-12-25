"""`:::selfcheck` als von `table` abgeleiteter Block: Zeilen, Skalen, Kopfzeile, Optionen."""

import re

from blattwerk.core.blatt_validator_constants import BLOCK_ALLOWED_OPTIONS
from blattwerk.core.block_insert_menu_families import BLOCK_INSERT_FAMILIES
from blattwerk.core.block_mode_policy import SOLUTION_VARIANT_BLOCK_TYPES
from blattwerk.core.derived_block_dispatch import render_derived_block, validate_derived_blocks

_CONTENT = "- Ich kann das Thema erklaeren.\n- Ich kann Aufgaben dazu loesen.\n"


def render_selfcheck_block(options, content):
    """Rendert wie der Kern: über den Tabellenrenderer des Elternblocks."""
    return render_derived_block("selfcheck", options, content)


def _body_rows(html):
    """Die `<tr>` im Tabellenkörper."""
    body = re.search(r"<tbody>(.*)</tbody>", html, re.DOTALL).group(1)
    return re.findall(r"<tr>.*?</tr>", body, re.DOTALL)


def _scale_groups_in_first_row(html):
    """Symbole der ersten Zeile, eine Liste je Skalenspalte (zwei bei `dual=true`)."""
    cells = re.findall(r"<td class='selfcheck-scale-cell'[^>]*>(.*?)</td>", _body_rows(html)[0], re.DOTALL)
    return [re.findall(r"<span class='selfcheck-glyph'>(.*?)</span>", cell) for cell in cells]


def _glyphs_in_first_row(html):
    """Alle Symbole der ersten Zeile."""
    return [glyph for group in _scale_groups_in_first_row(html) for glyph in group]


def test_render_selfcheck_block_empty_content_returns_empty_string():
    assert render_selfcheck_block({}, "") == ""
    assert render_selfcheck_block({}, "   \n  ") == ""


def test_render_selfcheck_block_is_a_table_answer_with_own_class():
    """Gesetzt vom Tabellenrenderer, eigene Optik über `selfcheck-table`."""
    html = render_selfcheck_block({}, _CONTENT)
    assert "class='answer table-answer selfcheck-table'" in html and "<table class='answer-table'>" in html


def test_render_selfcheck_block_renders_one_row_per_statement():
    html = render_selfcheck_block({}, _CONTENT)
    assert len(_body_rows(html)) == 2


def test_render_selfcheck_block_default_scale_and_steps():
    html = render_selfcheck_block({}, "- Aussage\n")
    assert len(_glyphs_in_first_row(html)) == 3


def test_render_selfcheck_block_respects_custom_steps():
    html = render_selfcheck_block({"steps": "5"}, "- Aussage\n")
    assert len(_glyphs_in_first_row(html)) == 5


def test_render_selfcheck_block_clamps_steps_to_valid_range():
    assert len(_glyphs_in_first_row(render_selfcheck_block({"steps": "0"}, "- A\n"))) == 2
    assert len(_glyphs_in_first_row(render_selfcheck_block({"steps": "99"}, "- A\n"))) == 7


def test_render_selfcheck_block_ampel_scale_has_curated_glyphs():
    html = render_selfcheck_block({"scale": "ampel", "steps": "3"}, "- Aussage\n")
    glyphs = _glyphs_in_first_row(html)
    assert glyphs == ["\U0001F534", "\U0001F7E1", "\U0001F7E2"]


def test_render_selfcheck_block_unknown_scale_falls_back_to_smiley():
    known_smiley = _glyphs_in_first_row(render_selfcheck_block({"scale": "smiley"}, "- A\n"))
    fallback = _glyphs_in_first_row(render_selfcheck_block({"scale": "unbekannt"}, "- A\n"))
    assert fallback == known_smiley


def test_render_selfcheck_block_scale_without_curated_preset_falls_back_to_numbers():
    glyphs = _glyphs_in_first_row(render_selfcheck_block({"scale": "ampel", "steps": "5"}, "- A\n"))
    assert glyphs == ["1", "2", "3", "4", "5"]


def test_render_selfcheck_block_statement_text_supports_markdown():
    html = render_selfcheck_block({}, "- Ich kann **fett** schreiben.\n")
    assert "<strong>fett</strong>" in html


def test_render_selfcheck_block_dual_false_is_the_default_and_unchanged():
    # dual=false / nicht gesetzt: eine Skalenspalte, keine Kopfzeile.
    without_option = render_selfcheck_block({}, _CONTENT)
    with_explicit_false = render_selfcheck_block({"dual": "false"}, _CONTENT)
    assert without_option == with_explicit_false
    assert len(_scale_groups_in_first_row(without_option)) == 1
    assert "<thead>" not in without_option


def test_render_selfcheck_block_dual_renders_two_independent_scale_columns():
    html = render_selfcheck_block({"dual": "true", "steps": "3"}, "- Aussage\n")
    groups = _scale_groups_in_first_row(html)
    assert len(groups) == 2
    assert len(groups[0]) == 3
    assert len(groups[1]) == 3
    assert groups[0] == groups[1]  # same scale definition rendered twice


def test_render_selfcheck_block_dual_without_labels_has_no_header_row():
    html = render_selfcheck_block({"dual": "true"}, _CONTENT)
    assert "<thead>" not in html


def test_render_selfcheck_block_dual_with_labels_renders_one_header_row():
    html = render_selfcheck_block({"dual": "true", "label1": "Ich", "label2": "Lehrkraft"}, _CONTENT)
    assert html.count("<thead>") == 1
    header = re.search(r"<thead>.*?</thead>", html, re.DOTALL).group(0)
    assert re.findall(r"<th>(.*?)</th>", header) == ["", "Ich", "Lehrkraft"]


def test_render_selfcheck_block_dual_with_only_one_label_still_shows_header():
    html = render_selfcheck_block({"dual": "true", "label1": "Ich"}, _CONTENT)
    assert "<thead>" in html
    assert "<th>Ich</th>" in html


def test_render_selfcheck_block_labels_without_dual_are_ignored():
    html = render_selfcheck_block({"label1": "Ich", "label2": "Lehrkraft"}, _CONTENT)
    assert "<thead>" not in html
    assert len(_scale_groups_in_first_row(html)) == 1


def test_selfcheck_inherits_table_sizes_but_not_cols_or_headers():
    """Wunsch: sinnvolle Tabellenoptionen erben, `cols`/`rows`/Kopfzeilen nicht."""
    allowed = BLOCK_ALLOWED_OPTIONS["selfcheck"]
    assert {"width", "widths", "row_height", "alignment", "scale", "steps", "dual", "align", "mode"} <= allowed
    assert not {"rows", "cols", "column_headers", "row_headers"} & allowed
    html = render_selfcheck_block({"widths": "4 1", "width": "12cm", "row_height": "2cm"}, "- A\n")
    assert "--table-width:12cm" in html and "--table-row-height:2cm" in html and "<colgroup>" in html


def test_selfcheck_has_no_solution_variant_and_keeps_menu_letter():
    """Keine Lösungsfassung (wie bisher); Menüplatz „Offen/Reflexion“ mit „Ü“ bleibt."""
    assert "selfcheck" not in SOLUTION_VARIANT_BLOCK_TYPES
    entries = [entry for _family, items in BLOCK_INSERT_FAMILIES for entry in items if entry[1] == "selfcheck"]
    assert entries == [("Selbsteinschätzung", "selfcheck", "Ü")]


def test_selfcheck_widths_mismatch_is_reported_with_selfcheck_title():
    """`AN020` vom Elternblock, Meldung mit dem Namen der Selbsteinschätzung."""
    diagnostics = validate_derived_blocks([("selfcheck", {"widths": "1 2 3"}, "- A\n")])
    assert [d.code for d in diagnostics] == ["AN020"]
    assert diagnostics[0].message.startswith("Selbsteinschätzung:")


def test_selfcheck_empty_and_label_checks_keep_their_codes():
    """`AN050`/`AN051` wie bisher, jetzt aus dem Blockmodul."""
    assert [d.code for d in validate_derived_blocks([("selfcheck", {}, "")])] == ["AN050"]
    labels = validate_derived_blocks([("selfcheck", {"label1": "Ich"}, "- A\n")])
    assert [d.code for d in labels] == ["AN051"]

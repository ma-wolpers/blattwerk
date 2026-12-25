from blattwerk.core.blatt_kern_layout_render import render_columns_container
from blattwerk.core.blatt_kern_shared import parse_blocks, split_sections
from blattwerk.core.blatt_kern_shared_data import AUTO_SECTION_BREAK_MARKER, SECTION_BREAK_MARKER


def test_parse_blocks_maps_double_dash_to_soft_section_break_marker():
    blocks = parse_blocks("Einleitung\n--\nFortsetzung\n")

    assert len(blocks) == 1
    block_type, _, content = blocks[0]
    assert block_type == "raw"
    assert "<!--BLATTWERK_SECTION_BREAK-->" in content


def test_split_sections_keeps_hr_as_regular_markdown_content():
    html = split_sections("<p>A</p><hr><p>B</p>")

    assert html.count("<section class='ab-section ab-section-flow'>") == 1
    assert "<hr>" in html


def test_split_sections_uses_soft_break_and_keeps_author_sections_together():
    html = split_sections(f"<p>A</p>{SECTION_BREAK_MARKER}<p>B</p>")

    assert html.count("<section class='ab-section'>") == 2


def test_split_sections_without_author_break_flows_freely_even_with_auto_breaks():
    # Ein Blatt ohne `--` darf nicht als ein einziger Zusammenhalt-Block auf Seite 2 rutschen.
    html = split_sections(f"<p>A</p>{AUTO_SECTION_BREAK_MARKER}<p>Liste</p>")

    assert html == (
        "<section class='ab-section ab-section-flow'><p>A</p></section>"
        "<section class='ab-section ab-section-flow'><p>Liste</p></section>"
    )


def test_split_sections_auto_break_counts_as_section_when_author_also_split():
    html = split_sections(f"<p>A</p>{SECTION_BREAK_MARKER}<p>B</p>{AUTO_SECTION_BREAK_MARKER}<p>Liste</p>")

    assert html.count("<section class='ab-section'>") == 3


def test_render_columns_container_supports_gap_option():
    columns_blocks = [[("raw", {}, "Spalte 1")], [("raw", {}, "Spalte 2")]]

    html = render_columns_container(
        columns_blocks,
        {"widths": "1 1", "gap": "1cm"},
        include_solutions=False,
    )

    assert "--col-template:1fr 1fr" in html
    assert "--col-gap:1cm" in html


def test_render_columns_container_ignores_invalid_gap_option():
    columns_blocks = [[("raw", {}, "Spalte 1")], [("raw", {}, "Spalte 2")]]

    html = render_columns_container(
        columns_blocks,
        {"widths": "1 1", "gap": "invalid"},
        include_solutions=False,
    )

    assert "--col-template:1fr 1fr" in html
    assert "--col-gap:" not in html


def test_render_columns_container_supports_align_option_wrapper():
    columns_blocks = [[("raw", {}, "Spalte 1")], [("raw", {}, "Spalte 2")]]

    html = render_columns_container(
        columns_blocks,
        {"widths": "1 1", "align": "center"},
        include_solutions=False,
    )

    assert "bw-object-align bw-object-align-center" in html

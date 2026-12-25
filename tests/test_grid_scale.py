import re

from blattwerk.core.blatt_kern_answer_dispatch import _render_answer_block
from blattwerk.styles.blatt_styles import resolve_printable_width_cm


def test_grid_scale_option_sets_cell_size_variable():
    html = _render_answer_block(
        {"type": "grid", "rows": "2", "cols": "2", "scale": "0.4cm"},
        "",
        include_solutions=False,
    )

    assert "--cell-size:0.4cm" in html
    assert "class='grid-overlay-bg'" in html


def test_grid_scale_defaults_to_half_centimeter():
    html = _render_answer_block(
        {"type": "grid", "rows": "2", "cols": "2"},
        "",
        include_solutions=False,
    )

    assert "--cell-size:0.5cm" in html


def test_grid_scale_invalid_value_falls_back_to_default():
    html = _render_answer_block(
        {"type": "grid", "rows": "2", "cols": "2", "scale": "gross"},
        "",
        include_solutions=False,
    )

    assert "--cell-size:0.5cm" in html


def test_grid_without_cols_uses_auto_computed_column_count_for_default_scale():
    html = _render_answer_block(
        {"type": "grid", "rows": "8"},
        "",
        include_solutions=False,
    )

    assert "--cell-size:0.5cm" in html
    assert "--cols:36" in html


def test_grid_without_cols_uses_auto_computed_column_count_for_custom_scale():
    html = _render_answer_block(
        {"type": "grid", "rows": "8", "scale": "1cm"},
        "",
        include_solutions=False,
    )

    assert "--cell-size:1cm" in html
    assert "--cols:18" in html


def test_geometry_without_width_keeps_default_column_count():
    html = _render_answer_block(
        {"type": "geometry", "height": "8"},
        "",
        include_solutions=False,
    )

    assert "--cell-size:0.5cm" in html
    assert "--cols:21.0000" in html  # 20 Spalten plus je ½ Zelle Randbereich


def test_grid_without_cols_uses_layout_context_for_page_format_and_hole_punch():
    a4_default_width = resolve_printable_width_cm("a4_portrait", hole_punch_enabled=False)
    a4_hole_width = resolve_printable_width_cm("a4_portrait", hole_punch_enabled=True)
    a5_landscape_width = resolve_printable_width_cm("a5_landscape", hole_punch_enabled=False)

    html_a4_default = _render_answer_block(
        {"type": "grid", "rows": "8", "_printable_width_cm": a4_default_width},
        "",
        include_solutions=False,
    )
    html_a4_hole = _render_answer_block(
        {
            "type": "grid",
            "rows": "8",
            "_printable_width_cm": a4_hole_width,
        },
        "",
        include_solutions=False,
    )
    html_a5_landscape = _render_answer_block(
        {"type": "grid", "rows": "8", "_printable_width_cm": a5_landscape_width},
        "",
        include_solutions=False,
    )

    assert "--cols:36" in html_a4_default
    assert "--cols:35" in html_a4_hole
    assert "--cols:39" in html_a5_landscape


def test_resolve_printable_width_cm_reflects_page_and_margin_profiles():
    assert resolve_printable_width_cm("a4_portrait", hole_punch_enabled=False) == 18.0
    assert resolve_printable_width_cm("a4_portrait", hole_punch_enabled=True) == 17.8
    assert round(resolve_printable_width_cm("a5_landscape", hole_punch_enabled=False), 4) == 19.8


def test_grid_axis_renders_ticks_and_labels_by_default():
    html = _render_answer_block(
        {
            "type": "geometry",
            "width": "10",
            "height": "10",
            "background": "lines",
            "axis": "true",
            "origin": "5,5",
            "step_x": "1",
            "step_y": "1",
        },
        "",
        include_solutions=False,
    )

    assert "grid-axis" in html
    assert "grid-axis-tick" in html
    assert "grid-axis-label" in html
    assert "class='grid-overlay-bg'" in html


def test_grid_axis_label_density_is_reduced_for_large_grids():
    html = _render_answer_block(
        {
            "type": "geometry",
            "width": "40",
            "height": "40",
            "axis": "true",
            "origin": "20,20",
            "step_x": "1",
            "step_y": "1",
        },
        "",
        include_solutions=False,
    )

    x_label_count = html.count("class='grid-axis-label'")
    y_label_count = html.count("class='grid-axis-label grid-axis-label-y'")

    assert x_label_count <= 12
    assert y_label_count <= 12
    assert x_label_count > 0
    assert y_label_count > 0


def test_grid_axis_origin_outside_grid_clamps_visual_axis_only():
    html = _render_answer_block(
        {
            "type": "geometry",
            "width": "10",
            "height": "10",
            "axis": "true",
            "origin": "-3,-4",  # Zeile von unten (frueher von oben: 14)
            "step_x": "1",
            "step_y": "1",
        },
        "",
        include_solutions=False,
    )

    assert "<line class='grid-axis' x1='-0.5000' y1='10.0000' x2='10.5000' y2='10.0000' />" in html
    assert "<line class='grid-axis' x1='0.0000' y1='-0.5000' x2='0.0000' y2='10.5000' />" in html
    assert ">3</text>" in html
    assert ">14</text>" in html


def test_grid_axis_positive_y_points_upward():
    html = _render_answer_block(
        {
            "type": "geometry",
            "width": "10",
            "height": "10",
            "axis": "true",
            "origin": "5,5",
            "step_x": "1",
            "step_y": "1",
        },
        """
points:
  - {x: 0, y: 1, label: P}
  - {x: 0, y: -1, label: N}
""",
        include_solutions=False,
    )

    p_match = re.search(
        r"<text class='grid-point-label grid-mode-both' x='[0-9.\-]+' y='([0-9.\-]+)'>P</text>",
        html,
    )
    n_match = re.search(
        r"<text class='grid-point-label grid-mode-both' x='[0-9.\-]+' y='([0-9.\-]+)'>N</text>",
        html,
    )

    assert p_match is not None
    assert n_match is not None
    assert float(p_match.group(1)) < float(n_match.group(1))


def test_grid_axis_border_keeps_labels_and_arrowheads_visible():
    html = _render_answer_block(
        {
            "type": "geometry",
            "width": "10",
            "height": "10",
            "axis": "true",
            "origin": "0,0",  # linke untere Ecke (frueher von oben: 10)
            "step_x": "1",
            "step_y": "1",
            "axis_label_x": "t",
            "axis_label_y": "Amplitude",
        },
        "",
        include_solutions=False,
    )

    assert "class='grid-system-bleed' style='--grid-bleed-top:" in html
    assert "cm;--grid-bleed-right:" in html
    assert re.search(r"class='grid-axis-label' x='0\.0000' y='[0-9.\-]+'\>0</text>", html)
    assert "class='grid-axis-label grid-axis-label-y' x='-0.2800' y='10.0400'>0</text>" in html
    assert re.search(r"class='grid-axis-label' x='1\.0000' y='[0-9.\-]+'\>1</text>", html)
    assert "class='grid-axis-label grid-axis-label-y' x='-0.2800' y='9.0400'>1</text>" in html
    assert "viewBox='-" in html
    # Pfeilspitzen 0.34 hinter dem Achsenende, das mit dem Randbereich bei 10.5 liegt.
    assert "10.8400,10.0000" in html
    assert "0.0000,-0.8400" in html
    assert re.search(r"class='grid-axis-label grid-axis-name' x='[0-9.\-]+' y='[0-9.\-]+' text-anchor='end'\>Amplitude</text>", html)


def test_grid_line_dashed_option_adds_dashed_class():
    html = _render_answer_block(
        {"type": "grid", "rows": "2", "cols": "2", "line": "dashed"},
        "",
        include_solutions=False,
    )

    assert "grid-background-line-dashed" in html


def test_grid_line_defaults_to_solid_without_option():
    html = _render_answer_block(
        {"type": "grid", "rows": "2", "cols": "2"},
        "",
        include_solutions=False,
    )

    assert "grid-background-line-dashed" not in html


def test_geometry_line_dashed_option_adds_dashed_class():
    html = _render_answer_block(
        {"type": "geometry", "width": "2", "height": "2", "background": "lines", "line": "dashed"},
        "",
        include_solutions=False,
    )

    assert "grid-background-line-dashed" in html


def test_grid_line_invalid_value_falls_back_to_solid_rendering():
    html = _render_answer_block(
        {"type": "grid", "rows": "2", "cols": "2", "line": "wavy"},
        "",
        include_solutions=False,
    )

    assert "grid-background-line-dashed" not in html


def test_geometry_point_color_and_thickness_are_rendered_inline():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "10", "axis": "true", "origin": "5,5"},
        "points:\n  - {x: 1, y: 1, color: '#ff0000', thickness: 3}\n",
        include_solutions=True,
    )

    assert "style='stroke:#ff0000;stroke-width:3.0000'" in html


def test_geometry_invalid_color_is_not_emitted_into_style_attribute():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "10", "axis": "true", "origin": "5,5"},
        "points:\n  - {x: 1, y: 1, color: 'red;}body{display:none'}\n",
        include_solutions=True,
    )

    assert "red;}body{display:none" not in html
    assert "display:none" not in html


def test_geometry_invalid_thickness_falls_back_to_default_rendering():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "10", "axis": "true", "origin": "5,5"},
        "points:\n  - {x: 1, y: 1, thickness: -3}\n",
        include_solutions=True,
    )

    assert "stroke-width:-3" not in html


def test_geometry_function_label_is_rendered_and_escaped():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "10", "axis": "true", "origin": "5,5"},
        "functions:\n  - {expr: 'x', domain: '-1:1', label: '<script>bad</script>'}\n",
        include_solutions=True,
    )

    assert "grid-function-label" in html
    assert "<script>bad</script>" not in html
    assert "&lt;script&gt;bad&lt;/script&gt;" in html


def test_geometry_segment_label_is_rendered_at_midpoint():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "10", "axis": "true", "origin": "5,5"},
        "pairs:\n  - {x1: 0, y1: 0, x2: 2, y2: 0, label: 'AB'}\n",
        include_solutions=True,
    )

    assert "grid-segment-label" in html
    assert ">AB</text>" in html


def test_geometry_width_height_options_set_box_css_vars_including_margin():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "8", "axis": "true", "origin": "5,4"},
        "points:\n  - {x: 1, y: 1, label: A}\n",
        include_solutions=False,
    )
    assert "--cols:11.0000" in html
    assert "--rows:9.0000" in html


def test_geometry_legacy_rows_cols_options_are_now_inert_and_fall_back_to_defaults():
    html = _render_answer_block(
        {"type": "geometry", "rows": "8", "cols": "10", "axis": "true", "origin": "5,4"},
        "points:\n  - {x: 1, y: 1, label: A}\n",
        include_solutions=False,
    )
    assert "--cols:21.0000" in html
    assert "--rows:6.0000" in html


def test_geometry_pairs_without_axis_renders_bottom_left_fallback():
    html = _render_answer_block(
        {"type": "geometry", "width": "9", "height": "6"},
        "pairs:\n  - {x1: 1, y1: 1, x2: 1, y2: 4, label: '3'}\n",
        include_solutions=True,
    )
    assert "grid-segment" in html
    assert "grid-axis" not in html
    # (0,0) bottom-left, y up -> canvas_height=6: y1=1 -> gy=5, y2=4 -> gy=2.
    assert "y1='5.0000'" in html
    assert "y2='2.0000'" in html


def test_geometry_sequence_without_axis_renders_bottom_left_fallback():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "10"},
        "sequence:\n  - {x: 1, y: 1}\n  - {x: 5, y: 9}\n",
        include_solutions=False,
    )
    assert "grid-sequence-line" in html
    assert "grid-axis" not in html


def test_geometry_pairs_axis_mode_unchanged_after_no_axis_fallback_added():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "10", "axis": "true", "origin": "5,5"},
        "pairs:\n  - {x1: 0, y1: 0, x2: 2, y2: 0, label: 'AB'}\n",
        include_solutions=True,
    )
    assert "grid-segment-label" in html
    assert ">AB</text>" in html


def test_geometry_background_defaults_to_none_and_renders_no_background_svg():
    html = _render_answer_block(
        {"type": "geometry", "width": "4", "height": "4"},
        "",
        include_solutions=False,
    )
    assert "class='grid-overlay-bg'" not in html


def test_geometry_background_lines_renders_grid_lines():
    html = _render_answer_block(
        {"type": "geometry", "width": "4", "height": "4", "background": "lines"},
        "",
        include_solutions=False,
    )
    assert "grid-background-line" in html
    assert "grid-background-dot" not in html


def test_geometry_background_dots_renders_dot_grid():
    html = _render_answer_block(
        {"type": "geometry", "width": "2", "height": "2", "background": "dots"},
        "",
        include_solutions=False,
    )
    assert "grid-background-dot" in html
    assert "grid-background-line" not in html
    # 2x2 canvas -> 3x3 = 9 grid intersections, one dot each.
    assert html.count("grid-background-dot") == 9


def test_geometry_background_invalid_value_falls_back_to_none_rendering():
    html = _render_answer_block(
        {"type": "geometry", "width": "4", "height": "4", "background": "wavy"},
        "",
        include_solutions=False,
    )
    assert "class='grid-overlay-bg'" not in html


def test_geometry_axis_true_with_broken_origin_renders_no_geometry_overlay():
    html = _render_answer_block(
        {"type": "geometry", "width": "5", "height": "5", "axis": "true", "origin": "not-a-pair", "background": "lines"},
        "points:\n  - {x: 1, y: 1}\n",
        include_solutions=False,
    )
    assert "class='grid-overlay-bg'" in html  # background is independent of axis state
    assert "class='grid-overlay'" not in html  # no primitives overlay at all
    assert "grid-point" not in html
    assert "grid-axis" not in html


def test_geometry_broken_axis_never_silently_falls_back_to_no_axis_coordinates():
    # Same payload once with a broken axis=true, once with axis omitted entirely.
    # If the "broken" state silently fell back to no-axis rendering, both would
    # produce the same point coordinates. They must not.
    payload = "points:\n  - {x: 1, y: 1}\n"
    html_broken = _render_answer_block(
        {"type": "geometry", "width": "5", "height": "5", "axis": "true", "origin": "bad"},
        payload,
        include_solutions=False,
    )
    html_disabled = _render_answer_block(
        {"type": "geometry", "width": "5", "height": "5"},
        payload,
        include_solutions=False,
    )
    assert "grid-point" not in html_broken
    assert "grid-point" in html_disabled


def test_geometry_zorder_follows_yaml_declaration_order_pairs_before_points():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "10", "axis": "true", "origin": "5,5"},
        "pairs:\n  - {x1: 1, y1: 1, x2: 3, y2: 1}\n"
        "points:\n  - {x: 2, y: 2}\n",
        include_solutions=False,
    )
    pairs_index = html.index("class='grid-segment ")
    points_index = html.index("class='grid-point ")
    assert pairs_index < points_index


def test_geometry_zorder_follows_yaml_declaration_order_points_before_pairs():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "10", "axis": "true", "origin": "5,5"},
        "points:\n  - {x: 2, y: 2}\n"
        "pairs:\n  - {x1: 1, y1: 1, x2: 3, y2: 1}\n",
        include_solutions=False,
    )
    points_index = html.index("class='grid-point ")
    pairs_index = html.index("class='grid-segment ")
    assert points_index < pairs_index


def test_geometry_zorder_axis_stays_bottom_regardless_of_section_order():
    html = _render_answer_block(
        {"type": "geometry", "width": "10", "height": "10", "axis": "true", "origin": "5,5"},
        "pairs:\n  - {x1: 0, y1: 0, x2: 2, y2: 0}\n",
        include_solutions=False,
    )
    axis_index = html.index("class='grid-axis'")
    segment_index = html.index("class='grid-segment ")
    assert axis_index < segment_index


def test_geometry_zorder_labels_stay_above_all_shapes_including_axis_labels():
    html = _render_answer_block(
        {
            "type": "geometry",
            "width": "10",
            "height": "10",
            "axis": "true",
            "origin": "5,5",
            "axis_label_x": "t",
        },
        "pairs:\n  - {x1: 0, y1: 0, x2: 2, y2: 0, label: 'AB'}\n",
        include_solutions=True,
    )
    last_shape_index = max(
        html.rindex("class='grid-axis'"),
        html.rindex("class='grid-axis-tick'"),
        html.rindex("class='grid-segment "),
    )
    axis_name_label_index = html.index("class='grid-axis-label grid-axis-name'")
    segment_label_index = html.index("class='grid-segment-label")
    assert axis_name_label_index > last_shape_index
    assert segment_label_index > last_shape_index


def test_grid_background_is_unaffected_by_geometry_background_option():
    html = _render_answer_block(
        {"type": "grid", "rows": "2", "cols": "2"},
        "",
        include_solutions=False,
    )
    assert "class='grid-overlay-bg'" in html
    assert "grid-background-line" in html

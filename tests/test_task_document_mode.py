import re

from blattwerk.core.blatt_kern_layout_render import render_html
from blattwerk.core.blatt_kern_help_render import collect_labeled_help_blocks, render_help_cards_html
from blattwerk.core.blatt_kern_task_render import render_block
from blattwerk.core.blatt_kern_shared import parse_blocks


def test_task_work_hint_is_hidden_in_test_mode():
    options = {"work": "single", "_show_task_label": "1"}

    worksheet_html = render_block(
        "task",
        options,
        "Rechne aus.",
        include_solutions=False,
        document_type="worksheet",
    )
    test_html = render_block(
        "task",
        options,
        "Rechne aus.",
        include_solutions=False,
        document_type="exam",
    )

    assert "task-work-symbol single" in worksheet_html
    assert "task-work-symbol single" not in test_html


def test_task_icons_live_in_margin_block_not_in_header_left():
    options = {
        "work": "partner",
        "action": "read",
        "hint": "tip",
        "_show_task_label": "1",
        "_auto_number": "1",
    }

    html = render_block(
        "task", options, "Rechne aus.", include_solutions=False, document_type="worksheet"
    )

    margin_block = re.search(r"<div class='task-margin-icons'>(.*?)</div>", html)
    header_left = re.search(r"<div class='task-header-left'>(.*?)</div>", html)
    assert margin_block is not None
    assert margin_block.group(1).count("task-work-symbol") == 3
    assert "task-work-symbol" not in header_left.group(1)
    assert header_left.group(1).startswith("<span class='task-id'>")
    assert "Einzelarbeit" not in html and "task-work-hint" not in html


def test_task_without_any_icon_renders_no_margin_block():
    html = render_block(
        "task",
        {"work": "single", "_show_task_label": "1"},
        "Rechne aus.",
        include_solutions=False,
        document_type="exam",
    )

    assert "task-margin-icons" not in html


def test_task_action_symbol_stays_visible_in_test_mode():
    options = {"work": "single", "action": "read", "_show_task_label": "1"}

    html = render_block(
        "task",
        options,
        "Lies den Text.",
        include_solutions=False,
        document_type="exam",
    )

    assert "task-work-symbol action" in html
    assert "task-work-symbol single" not in html


def test_subtask_work_symbol_is_hidden_in_test_mode():
    options = {
        "work": "partner",
        "_parent_work": "single",
        "_subtask_index": "0",
        "_subtask_total": "1",
    }

    worksheet_html = render_block(
        "subtask",
        options,
        "Vergleicht eure Ergebnisse.",
        include_solutions=False,
        document_type="worksheet",
    )
    test_html = render_block(
        "subtask",
        options,
        "Vergleicht eure Ergebnisse.",
        include_solutions=False,
        document_type="exam",
    )

    assert "task-work-symbol partner" in worksheet_html
    assert "task-work-symbol partner" not in test_html


def test_exam_points_stand_in_entry_box_with_slash():
    """Klausur: Punkte von Aufgabe und Teilaufgabe im Kasten mit Schreibfeld vor `/ 2 P`."""
    task_options = {"points": "3", "_show_task_label": "1", "_auto_number": "1"}
    subtask_options = {"points": "2", "_subtask_index": "0", "_subtask_total": "2"}

    exam_task = render_block("task", task_options, "Rechne.", include_solutions=False, document_type="exam")
    exam_subtask = render_block("subtask", subtask_options, "Rechne.", include_solutions=False, document_type="exam")

    assert "task-points points-entry'><span class='points-entry-field'></span><span class='points-entry-max'>/ 3 P</span>" in exam_task
    assert "task-points subtask-points points-entry'><span class='points-entry-field'></span>" in exam_subtask
    assert "/ 2 P" in exam_subtask


def test_worksheet_points_stay_plain_without_entry_box():
    """Arbeitsblatt: Punkte bleiben schlicht `2 P`, ohne Kasten und Schrägstrich."""
    html = render_block("task", {"points": "2", "_show_task_label": "1"}, "Rechne.", include_solutions=False, document_type="worksheet")

    assert "<span class='task-points'>2 P</span>" in html
    assert "points-entry" not in html


def test_render_html_exam_type_hides_work_icons_in_both_output_modes():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X"}
    blocks = [("task", {"work": "single", "action": "read"}, "Lies den Text.")]

    worksheet_html = render_html(meta, blocks, include_solutions=False, document_type="exam")
    solution_html = render_html(meta, blocks, include_solutions=True, document_type="exam")

    assert "title='Einzelarbeit'" not in worksheet_html
    assert "title='Einzelarbeit'" not in solution_html
    assert "- Einzelarbeit" not in worksheet_html
    assert "- Einzelarbeit" not in solution_html
    assert "title='lesen'" in worksheet_html
    assert "title='lesen'" in solution_html


def test_render_html_presentation_uses_slide_counter_and_shows_every_block():
    """Präsentationen zeigen jeden Block; `mode` an `task` ist dort wirkungslos (OP004)."""
    meta = {
        "Titel": "T",
        "Fach": "M",
        "Thema": "X",
    }
    blocks = [
        ("sectionmark", {"title": "Einstieg"}, ""),
        ("task", {"mode": "solution"}, "Nur Loesung"),
        ("task", {"title": "Visible"}, "Task body"),
        ("pagebreak", {}, ""),
        ("task", {"title": "Zweite"}, "Folie zwei body"),
    ]

    html = render_html(meta, blocks, include_solutions=False, document_type="presentation")

    assert "Folie 1/2" in html
    assert "Folie 2/2" in html
    assert "Nur Loesung" in html
    assert re.search(r"Aufgabe\s+\d+\s+-\s+Visible", html)
    assert re.search(r"Aufgabe\s+\d+\s+-\s+Zweite", html)
    assert "presentation-section-item active" in html


def test_render_html_presentation_footer_keeps_repeated_sections_in_order():
    meta = {
        "Titel": "T",
        "Fach": "M",
        "Thema": "X",
    }
    blocks = [
        ("sectionmark", {"title": "Einstieg"}, ""),
        ("task", {}, "A"),
        ("pagebreak", {}, ""),
        ("sectionmark", {"title": "Sicherung"}, ""),
        ("task", {}, "B"),
        ("pagebreak", {}, ""),
        ("sectionmark", {"title": "Einstieg"}, ""),
        ("task", {}, "C"),
    ]

    html = render_html(meta, blocks, include_solutions=False, document_type="presentation")

    footer_match = re.search(
        r"<div class='presentation-section-footer'>(.*?)</div>",
        html,
        flags=re.DOTALL,
    )

    assert footer_match is not None
    footer_html = footer_match.group(1)
    assert footer_html.count(">Einstieg</span>") == 2
    assert footer_html.count(">Sicherung</span>") == 1
    assert "presentation-section-separator' aria-hidden='true'>·</span>" in html


def test_render_html_presentation_footer_can_use_arrow_separators():
    meta = {
        "Titel": "T",
        "Fach": "M",
        "Thema": "X",
    }
    blocks = [
        ("sectionmark", {"title": "A"}, ""),
        ("task", {}, "One"),
        ("pagebreak", {}, ""),
        ("sectionmark", {"title": "B"}, ""),
        ("task", {}, "Two"),
    ]

    html = render_html(
        meta,
        blocks,
        include_solutions=False,
        presentation_section_separator="arrow",
        document_type="presentation",
    )

    assert "presentation-section-separator' aria-hidden='true'>-&gt;</span>" in html


def test_render_html_presentation_footer_can_hide_future_sections():
    meta = {
        "Titel": "T",
        "Fach": "M",
        "Thema": "X",
    }
    blocks = [
        ("sectionmark", {"title": "A"}, ""),
        ("task", {}, "One"),
        ("pagebreak", {}, ""),
        ("sectionmark", {"title": "B"}, ""),
        ("task", {}, "Two"),
        ("pagebreak", {}, ""),
        ("sectionmark", {"title": "C"}, ""),
        ("task", {}, "Three"),
    ]

    html = render_html(
        meta,
        blocks,
        include_solutions=False,
        presentation_section_separator="arrow",
        presentation_hide_future_sections=True,
        document_type="presentation",
    )
    slide_bodies = re.findall(
        r"<section class='ab-slide'>(.*?)</section>",
        html,
        flags=re.DOTALL,
    )

    assert "A</span><span class='presentation-section-separator' aria-hidden='true'>-&gt;</span>" in slide_bodies[0]
    assert "presentation-section-item presentation-section-item-ellipsis" in slide_bodies[0]
    assert ">C</span>" not in slide_bodies[0]
    assert "A</span><span class='presentation-section-separator' aria-hidden='true'>-&gt;</span>" in slide_bodies[1]
    assert "B</span><span class='presentation-section-separator' aria-hidden='true'>-&gt;</span>" in slide_bodies[1]
    assert "presentation-section-item presentation-section-item-ellipsis" in slide_bodies[1]
    assert "presentation-section-item presentation-section-item-ellipsis" not in slide_bodies[2]


def test_render_html_presentation_black_screen_before_and_after_is_inserted():
    meta = {
        "Titel": "T",
        "Fach": "M",
        "Thema": "X",
    }
    blocks = [("task", {}, "Inhalt")]

    html = render_html(meta, blocks, include_solutions=False, black_screen_mode="both", document_type="presentation")

    assert html.count("class='ab-slide ab-slide-black'") == 2
    assert "margin: 0;" in html
    assert ".presentation-document .ab-slide-black" in html
    assert "min-height: 100vh;" in html


def test_render_html_presentation_framebreak_builds_incremental_frames():
    meta = {
        "Titel": "T",
        "Fach": "M",
        "Thema": "X",
    }
    blocks = parse_blocks(
        ":::task\n"
        "Alpha\n"
        ":::\n"
        "-+\n"
        ":::task\n"
        "Beta\n"
        ":::\n"
    )

    html = render_html(meta, blocks, include_solutions=False, document_type="presentation")
    slide_bodies = re.findall(
        r"<section class='ab-slide'>(.*?)</section>",
        html,
        flags=re.DOTALL,
    )

    assert len(slide_bodies) == 2
    assert html.count("Folie 1/1") == 2
    assert "Alpha" in slide_bodies[0]
    assert "Beta" not in slide_bodies[0]
    assert "Alpha" in slide_bodies[1]
    assert "Beta" in slide_bodies[1]


def test_render_html_presentation_ignore_framebreaks_merges_into_one_slide():
    meta = {
        "Titel": "T",
        "Fach": "M",
        "Thema": "X",
    }
    blocks = parse_blocks(
        ":::task\n"
        "Alpha\n"
        ":::\n"
        "-+\n"
        ":::task\n"
        "Beta\n"
        ":::\n"
    )

    html = render_html(
        meta, blocks, include_solutions=False, presentation_ignore_framebreaks=True, document_type="presentation"
    )
    slide_bodies = re.findall(
        r"<section class='ab-slide'>(.*?)</section>",
        html,
        flags=re.DOTALL,
    )

    assert len(slide_bodies) == 1
    assert "Alpha" in slide_bodies[0]
    assert "Beta" in slide_bodies[0]


def test_render_html_presentation_default_framebreak_behavior_is_unchanged():
    # Regressionsschutz: presentation_ignore_framebreaks=False (impliziter
    # Default, kein Parameter uebergeben) darf das bestehende Verhalten aus
    # test_render_html_presentation_framebreak_builds_incremental_frames
    # nicht veraendern.
    meta = {
        "Titel": "T",
        "Fach": "M",
        "Thema": "X",
    }
    blocks = parse_blocks(
        ":::task\n"
        "Alpha\n"
        ":::\n"
        "-+\n"
        ":::task\n"
        "Beta\n"
        ":::\n"
    )

    html = render_html(meta, blocks, include_solutions=False, document_type="presentation")
    slide_bodies = re.findall(
        r"<section class='ab-slide'>(.*?)</section>",
        html,
        flags=re.DOTALL,
    )

    assert len(slide_bodies) == 2


def test_render_html_presentation_framebreak_keeps_raw_markdown_line_spacing():
    meta = {
        "Titel": "T",
        "Fach": "M",
        "Thema": "X",
    }
    blocks = parse_blocks(
        "> A\n"
        "-+\n"
        "> B\n"
    )

    html = render_html(meta, blocks, include_solutions=False, document_type="presentation")
    slide_bodies = re.findall(
        r"<section class='ab-slide'>(.*?)</section>",
        html,
        flags=re.DOTALL,
    )

    assert len(slide_bodies) == 2
    assert "A" in slide_bodies[0]
    assert "B" not in slide_bodies[0]
    assert "A" in slide_bodies[1]
    assert "B" in slide_bodies[1]
    # `.count("<blockquote")` (not the bare literal "<blockquote>") tolerates
    # the block's `data-block-type="raw"` attribute (added by
    # render_block()'s root-element tagging for the experimental editable-
    # PPTX export).
    assert slide_bodies[1].count("<blockquote") == 1
    assert '<blockquote data-block-type="raw">' in slide_bodies[1]


def test_parse_blocks_supports_slide_chrome_off_marker():
    blocks = parse_blocks(
        "A\n"
        "--hf\n"
        "B\n"
    )

    assert blocks[1] == ("slidechromeoff", {}, "")


def test_render_html_presentation_slide_chrome_off_hides_header_and_footer_only_for_current_slide():
    meta = {
        "Titel": "T",
        "Fach": "M",
        "Thema": "X",
    }
    blocks = parse_blocks(
        "--# Einstieg\n"
        ":::task\n"
        "Slide 1\n"
        ":::\n"
        "--hf\n"
        "--!\n"
        "--# Sicherung\n"
        ":::task\n"
        "Slide 2\n"
        ":::\n"
    )

    html = render_html(meta, blocks, include_solutions=False, document_type="presentation")
    slide_bodies = re.findall(
        r"<section class='ab-slide'>(.*?)</section>",
        html,
        flags=re.DOTALL,
    )

    assert len(slide_bodies) == 2
    assert "presentation-mini-header" not in slide_bodies[0]
    assert "presentation-section-footer" not in slide_bodies[0]
    assert "presentation-slide-counter" not in slide_bodies[0]
    assert "Slide 1" in slide_bodies[0]

    assert "presentation-mini-header" in slide_bodies[1]
    assert "presentation-section-footer" in slide_bodies[1]
    assert "presentation-slide-counter" in slide_bodies[1]
    assert "Slide 2" in slide_bodies[1]


def test_presentation_slide_chrome_is_wrapped_in_exactly_two_data_block_type_chrome_regions():
    # For the experimental editable-PPTX export: mini-header (before
    # .ab-slide-body) and footer+counter (after it) must each be wrapped in
    # a `data-block-type="chrome"` region -- two regions, not three
    # fragmented ones (footer and counter share one region).
    meta = {"Titel": "T", "Fach": "M", "Thema": "X"}
    blocks = parse_blocks(
        "--# Einstieg\n"
        ":::task\n"
        "Slide 1\n"
        ":::\n"
    )

    html = render_html(meta, blocks, include_solutions=False, document_type="presentation")
    slide_bodies = re.findall(r"<section class='ab-slide'>(.*?)</section>", html, flags=re.DOTALL)

    assert len(slide_bodies) == 1
    body = slide_bodies[0]

    # Exactly two chrome-wrapper openings (nested divs inside each region
    # make naive regex extraction of their *content* unreliable, so this
    # checks structural ordering by string position instead).
    assert body.count("<div data-block-type='chrome'>") == 2

    mini_header_pos = body.index("presentation-mini-header")
    slide_body_pos = body.index("ab-slide-body")
    section_footer_pos = body.index("presentation-section-footer")
    slide_counter_pos = body.index("presentation-slide-counter")
    first_chrome_pos = body.index("<div data-block-type='chrome'>")
    second_chrome_pos = body.rindex("<div data-block-type='chrome'>")

    # Mini-header sits inside the FIRST chrome region, before the body;
    # footer+counter sit inside the SECOND chrome region, after the body.
    assert first_chrome_pos < mini_header_pos < slide_body_pos
    assert slide_body_pos < second_chrome_pos < section_footer_pos < slide_counter_pos


def test_presentation_slide_without_chrome_has_no_chrome_regions():
    # `slidechromeoff` hides all three chrome pieces -- no empty
    # `data-block-type="chrome"` wrapper should appear for nothing.
    meta = {"Titel": "T", "Fach": "M", "Thema": "X"}
    blocks = parse_blocks(
        "--!\n"
        ":::slidechromeoff\n"
        ":::\n"
        ":::task\n"
        "Slide 1\n"
        ":::\n"
    )

    html = render_html(meta, blocks, include_solutions=False, document_type="presentation")
    slide_bodies = re.findall(r"<section class='ab-slide'>(.*?)</section>", html, flags=re.DOTALL)

    assert len(slide_bodies) == 1
    assert "data-block-type='chrome'" not in slide_bodies[0]


def test_task_content_supports_marker_visibility_by_output_mode():
    content = "§ Nur Arbeitsblatt\n% Nur Loesung\nIn beiden"
    options = {"work": "single", "_show_task_label": "1"}

    worksheet_html = render_block(
        "task",
        options,
        content,
        include_solutions=False,
        document_type="worksheet",
    )
    solution_html = render_block(
        "task",
        options,
        content,
        include_solutions=True,
        document_type="worksheet",
    )

    assert "Nur Arbeitsblatt" in worksheet_html
    assert "Nur Loesung" not in worksheet_html
    assert "In beiden" in worksheet_html

    assert "Nur Arbeitsblatt" not in solution_html
    assert "Nur Loesung" in solution_html
    assert "In beiden" in solution_html


def test_subtask_content_supports_marker_visibility_by_output_mode():
    options = {
        "work": "partner",
        "_parent_work": "single",
        "_subtask_index": "0",
        "_subtask_total": "1",
    }
    content = "§ Nur Arbeitsblatt\n% Nur Loesung\nIn beiden"

    worksheet_html = render_block(
        "subtask",
        options,
        content,
        include_solutions=False,
        document_type="worksheet",
    )
    solution_html = render_block(
        "subtask",
        options,
        content,
        include_solutions=True,
        document_type="worksheet",
    )

    assert "Nur Arbeitsblatt" in worksheet_html
    assert "Nur Loesung" not in worksheet_html
    assert "In beiden" in worksheet_html

    assert "Nur Arbeitsblatt" not in solution_html
    assert "Nur Loesung" in solution_html
    assert "In beiden" in solution_html


def test_task_time_is_rendered_as_minutes_in_header_right():
    options = {
        "work": "single",
        "time": "3",
        "_show_task_label": "1",
    }

    html = render_block(
        "task",
        options,
        "Rechne aus.",
        include_solutions=False,
        document_type="worksheet",
    )

    assert "task-header-right" in html
    assert "<span class='task-time'>3 min</span>" in html


def test_subtask_time_is_rendered_as_minutes_on_right_meta():
    options = {
        "time": "2",
        "_parent_work": "single",
        "_subtask_index": "0",
        "_subtask_total": "1",
    }

    html = render_block(
        "subtask",
        options,
        "Teilaufgabe",
        include_solutions=False,
        document_type="worksheet",
    )

    assert "subtask-meta" in html
    assert "<span class='subtask-time'>2 min</span>" in html


def test_render_html_shows_single_help_reference_without_key():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X"}
    blocks = [
        ("task", {"work": "single"}, "Bearbeite die Aufgabe."),
        ("help", {"title": "Starthilfe"}, "Denke an die Regel."),
    ]

    worksheet_html = render_html(meta, blocks, include_solutions=False)

    assert "→ Lernhilfe" in worksheet_html


def test_render_html_shows_single_help_reference_with_tag_only():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X", "tag": "A"}
    blocks = [
        ("task", {"work": "single"}, "Aufgabe 1"),
        ("help", {"title": "H1"}, "Hinweis 1"),
    ]

    worksheet_html = render_html(meta, blocks, include_solutions=False)

    assert "→ Lernhilfe A" in worksheet_html


def test_render_html_shows_multiple_help_labels_for_numeric_tag():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X", "tag": "1"}
    blocks = [
        ("task", {"work": "single"}, "Aufgabe 1"),
        ("help", {"title": "H1"}, "Hinweis 1"),
        ("help", {"title": "H2"}, "Hinweis 2"),
    ]

    worksheet_html = render_html(meta, blocks, include_solutions=False)

    assert "→ Lernhilfen 1A, 1B" in worksheet_html


def test_render_html_shows_multiple_help_labels_for_letter_tag():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X", "tag": "A"}
    blocks = [
        ("task", {"work": "single"}, "Aufgabe 1"),
        ("help", {"title": "H1"}, "Hinweis 1"),
        ("help", {"title": "H2"}, "Hinweis 2"),
    ]

    worksheet_html = render_html(meta, blocks, include_solutions=False)

    assert "→ Lernhilfen 1A, 2A" in worksheet_html


def test_render_html_shows_multiple_help_labels_for_text_tag_ending_with_letter():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X", "tag": "TAG"}
    blocks = [
        ("task", {"work": "single"}, "Aufgabe 1"),
        ("help", {"title": "H1"}, "Hinweis 1"),
        ("help", {"title": "H2"}, "Hinweis 2"),
        ("help", {"title": "H3"}, "Hinweis 3"),
    ]

    worksheet_html = render_html(meta, blocks, include_solutions=False)

    assert "→ Lernhilfen TAG1, TAG2, TAG3" in worksheet_html


def test_render_html_help_local_tag_overrides_global_tag_for_that_help():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X", "tag": "1"}
    blocks = [
        ("task", {"work": "single"}, "Aufgabe 1"),
        ("help", {"title": "H1", "tag": "LOKAL"}, "Hinweis 1"),
        ("help", {"title": "H2"}, "Hinweis 2"),
    ]

    worksheet_html = render_html(meta, blocks, include_solutions=False)

    assert "→ Lernhilfen LOKAL, 1" in worksheet_html


def test_render_html_local_help_tags_are_not_counted_for_auto_suffixes():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X", "tag": "1"}
    blocks = [
        ("task", {"work": "single"}, "Aufgabe 1"),
        ("help", {"title": "H1", "tag": "X"}, "Hinweis 1"),
        ("help", {"title": "H2"}, "Hinweis 2"),
        ("help", {"title": "H3"}, "Hinweis 3"),
    ]

    worksheet_html = render_html(meta, blocks, include_solutions=False)

    assert "→ Lernhilfen X, 1A, 1B" in worksheet_html


def test_render_html_shows_help_reference_on_subtask():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X", "tag": "X"}
    blocks = [
        ("task", {"work": "single"}, "Oberaufgabe"),
        ("subtask", {}, "Teilaufgabe"),
        ("help", {"title": "Hilfe"}, "Zusatz"),
    ]

    worksheet_html = render_html(meta, blocks, include_solutions=False)

    assert "subtask-help-reference" in worksheet_html
    assert "→ Lernhilfe X" in worksheet_html


def test_task_title_is_rendered_in_task_label_and_work_mode_in_margin_block():
    options = {
        "work": "single",
        "title": "Titel hier",
        "_show_task_label": "1",
        "_auto_number": "1",
    }

    worksheet_html = render_block(
        "task",
        options,
        "Rechne aus.",
        include_solutions=False,
        document_type="worksheet",
    )

    assert "Aufgabe 1 - Titel hier" in worksheet_html
    assert worksheet_html.index("task-margin-icons") < worksheet_html.index("Aufgabe 1 - Titel hier")
    assert "title='Einzelarbeit'" in worksheet_html


def test_task_points_and_time_render_together_in_header_right():
    options = {
        "work": "single",
        "points": "4",
        "time": "7",
        "_show_task_label": "1",
    }

    html = render_block(
        "task",
        options,
        "Rechne aus.",
        include_solutions=False,
        document_type="worksheet",
    )

    assert "<span class='task-points'>4 P</span>" in html
    assert "<span class='task-time'>7 min</span>" in html


def test_task_supports_object_alignment_wrapper():
    html = render_block(
        "task",
        {
            "work": "single",
            "align": "center",
            "_show_task_label": "1",
        },
        "Inhalt",
        include_solutions=False,
        document_type="worksheet",
    )

    assert "bw-object-align bw-object-align-center" in html


def test_render_help_cards_html_prefixes_card_titles_with_global_tag_labels():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X", "tag": "1"}
    blocks = [
        ("help", {"title": "Erster Schritt"}, "Hinweis 1"),
        ("help", {"title": "Zweiter Schritt"}, "Hinweis 2"),
    ]

    html = render_help_cards_html(meta, blocks, include_solutions=False)

    assert '<h2 class="help-card-title">1A - Erster Schritt</h2>' in html
    assert '<h2 class="help-card-title">1B - Zweiter Schritt</h2>' in html


def test_render_help_cards_html_uses_local_tag_in_card_title():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X", "tag": "1"}
    blocks = [
        ("help", {"title": "Starthilfe", "tag": "LOKAL"}, "Hinweis 1"),
        ("help", {"title": "Weiterdenken"}, "Hinweis 2"),
    ]

    html = render_help_cards_html(meta, blocks, include_solutions=False)

    assert '<h2 class="help-card-title">LOKAL - Starthilfe</h2>' in html
    assert '<h2 class="help-card-title">1 - Weiterdenken</h2>' in html


def test_render_help_cards_html_uses_fixed_a6_card_width_regardless_of_page_format():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X"}
    blocks = [("help", {"title": "Hilfe"}, "Inhalt")]

    for page_format in ("a4_portrait", "a5_landscape", "a6_portrait"):
        html = render_help_cards_html(meta, blocks, include_solutions=False, page_format=page_format)
        card_rule_start = html.find(".help-card {")
        card_rule_end = html.find("}", card_rule_start)
        card_rule = html[card_rule_start:card_rule_end]
        assert "width: 10.5cm" in card_rule
        assert "box-sizing: border-box" in card_rule


def test_render_help_cards_html_card_has_no_horizontal_margin():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X"}
    blocks = [("help", {"title": "Hilfe"}, "Inhalt")]

    html = render_help_cards_html(meta, blocks, include_solutions=False)

    card_rule_start = html.find(".help-card {")
    card_rule_end = html.find("}", card_rule_start)
    card_rule = html[card_rule_start:card_rule_end]
    assert "margin: 0 0 0.45cm 0" in card_rule


def test_render_help_cards_html_wraps_multiple_cards_in_two_column_container():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X"}
    blocks = [
        ("help", {"title": "Erste"}, "Inhalt A"),
        ("help", {"title": "Zweite"}, "Inhalt B"),
        ("help", {"title": "Dritte"}, "Inhalt C"),
    ]

    html = render_help_cards_html(meta, blocks, include_solutions=False, page_format="a4_portrait")

    assert '<div class="help-cards-columns">' in html
    assert "column-width: 10.5cm" in html
    assert "column-fill: auto" in html


def test_render_help_cards_html_single_card_is_not_wrapped_in_columns():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X"}
    blocks = [("help", {"title": "Einzige"}, "Inhalt")]

    html = render_help_cards_html(meta, blocks, include_solutions=False, page_format="a4_portrait")

    assert '<div class="help-cards-columns">' not in html


def test_render_help_cards_html_a6_single_card_export_is_not_wrapped_in_columns():
    meta = {"Titel": "T", "Fach": "M", "Thema": "X"}
    blocks = [
        ("help", {"title": "Erste"}, "Inhalt A"),
        ("help", {"title": "Zweite"}, "Inhalt B"),
    ]

    # Der Einzelkarten-Renderpfad (page_format=a6_portrait, siehe C4) rendert
    # immer nur eine Karte pro Aufruf in der Praxis, aber selbst mit
    # mehreren Bloecken darf hier kein Spalten-Layout aktiviert werden.
    html = render_help_cards_html(meta, blocks, include_solutions=False, page_format="a6_portrait")

    assert '<div class="help-cards-columns">' not in html


def test_collect_labeled_help_blocks_assigns_labels_in_visible_order():
    meta = {"tag": "1"}
    blocks = [
        ("help", {"title": "A"}, "Eins"),
        ("help", {"title": "B", "tag": "LOKAL"}, "Zwei"),
        ("help", {"title": "C"}, "Drei"),
    ]

    labeled = collect_labeled_help_blocks(meta, blocks, include_solutions=False)

    assert [entry["label"] for entry in labeled] == ["1A", "LOKAL", "1B"]
    assert [entry["block_type"] for entry in labeled] == ["help", "help", "help"]

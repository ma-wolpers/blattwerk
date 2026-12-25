"""Konsistenz der Editor-Farbtabelle `blattwerk/ui/editor_syntax_palette.py`."""

from __future__ import annotations

from blattwerk.core.block_line_scan import scan_block_lines
from blattwerk.core.highlight_document import document_highlight_spans
from blattwerk.core.kurzentwurf_runtime.highlight import band_tag, column_tag, marker_tag
from blattwerk.core.kurzentwurf_runtime.model import LINE_MARKER_SPECS, PHASE_SPECS
from blattwerk.ui.editor_syntax_palette import SYNTAX_TAG_STYLES, THEME_TOKEN_PREFIX
from blattwerk.ui.ui_theme import THEME_ORDER, get_theme


def test_dark_and_light_set_the_same_option_keys():
    """Ein Theme-Wechsel darf keine Option des vorigen Themes stehen lassen."""
    for tag_name, dark_options, light_options in SYNTAX_TAG_STYLES:
        assert set(dark_options) == set(light_options), tag_name


def test_tag_names_are_unique():
    names = [tag_name for tag_name, _dark, _light in SYNTAX_TAG_STYLES]
    assert len(names) == len(set(names))


def test_every_derived_kurzentwurf_tag_has_a_color():
    """Marker-, Spalten- und Band-Tags entstehen aus den Katalogen; jeder braucht eine Farbe."""
    names = {tag_name for tag_name, _dark, _light in SYNTAX_TAG_STYLES}
    for spec in LINE_MARKER_SPECS:
        assert column_tag(spec.target_field) in names
        if not spec.rejected:
            assert marker_tag(spec.token) in names
    for spec in PHASE_SPECS:
        assert band_tag(spec.hashtag) in names


def test_every_emitted_tag_has_a_color():
    """Alle Tags, die die Highlighter für umfangreiche Beispiele liefern, stehen in der Farbtabelle."""
    names = {tag_name for tag_name, _dark, _light in SYNTAX_TAG_STYLES}
    worksheet = "---\nTitel: x\n---\n:::task points=1\n§ - **a** !!b!! ==c== $d$ `e` %%f%% x^2 -<#rot> g -<>\n:::x\n"
    kurzentwurf = "#einstieg t=1\nS> - a \\\nA> b\ns< c\nant< d (e)\nant> f\nU> LSG EA\n---\n|\ng | h\n"
    for text, pipeline in ((worksheet, "worksheet"), (kurzentwurf, "kurzentwurf")):
        for span in document_highlight_spans(text, scan_block_lines(text), pipeline):
            assert span.tag in names, span.tag


def test_theme_tokens_resolve_in_both_themes():
    for theme_name in THEME_ORDER:
        theme = get_theme(theme_name)
        for _tag, dark_options, light_options in SYNTAX_TAG_STYLES:
            for value in (*dark_options.values(), *light_options.values()):
                if value.startswith(THEME_TOKEN_PREFIX):
                    assert value[len(THEME_TOKEN_PREFIX):] in theme

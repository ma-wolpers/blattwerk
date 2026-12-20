"""Konsistenz der Editor-Farbtabelle `app/ui/editor_syntax_palette.py`."""

from __future__ import annotations

from app.ui.editor_syntax_palette import SYNTAX_TAG_STYLES, THEME_TOKEN_PREFIX
from app.ui.ui_theme import THEME_ORDER, get_theme


def test_dark_and_light_set_the_same_option_keys():
    """Ein Theme-Wechsel darf keine Option des vorigen Themes stehen lassen."""
    for tag_name, dark_options, light_options in SYNTAX_TAG_STYLES:
        assert set(dark_options) == set(light_options), tag_name


def test_tag_names_are_unique():
    names = [tag_name for tag_name, _dark, _light in SYNTAX_TAG_STYLES]
    assert len(names) == len(set(names))


def test_theme_tokens_resolve_in_both_themes():
    for theme_name in THEME_ORDER:
        theme = get_theme(theme_name)
        for _tag, dark_options, light_options in SYNTAX_TAG_STYLES:
            for value in (*dark_options.values(), *light_options.values()):
                if value.startswith(THEME_TOKEN_PREFIX):
                    assert value[len(THEME_TOKEN_PREFIX):] in theme

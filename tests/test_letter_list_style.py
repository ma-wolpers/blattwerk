"""Einstellung „Buchstabenliste: a) | a.“ für Kurzentwurf und Material.

Eine Quelle (`text_block_html`: Werte, Standard, Einstellungsschlüssel, CSS),
durchgereicht über `kurzentwurf_settings` und `material.settings`.
"""

import fitz
import pytest

from blattwerk.core.blatt_kern_io_pdf import find_chromium_executable
from blattwerk.core.kurzentwurf_runtime.build import render_html_from_source
from blattwerk.core.kurzentwurf_settings import kurzentwurf_runtime_options_from_preferences
from blattwerk.core.material.render import build_material, render_material_html
from blattwerk.core.material.settings import material_options_from_preferences
from blattwerk.core.text_block_html import (
    DEFAULT_LETTER_LIST_STYLE,
    LETTER_LIST_PREFERENCE,
    coerce_letter_list_style,
    letter_list_css,
)
from blattwerk.storage.user_preferences_specs import PREFERENCE_SPECS

_PAREN = "blattwerk-alpha-paren"
_MATERIAL = "---\ndocument_type: material\nart: karten\npro_seite: 1\n---\nAufgabe\na) erste\nb) zweite\n"
_KURZENTWURF = "---\nStundenthema: T\nLerngruppe: X\nstart: 08:00\n---\n#einstieg t=10\nS> s\na) eins\nb) zwei\nA>\ns< x\nU> u\n"


def test_default_is_paren_and_only_paren_needs_css():
    assert DEFAULT_LETTER_LIST_STYLE == "a)"
    assert coerce_letter_list_style("a.") == "a." and coerce_letter_list_style("x") == "a)"
    assert _PAREN in letter_list_css("a)") and "ol.cell-list--alpha-upper" in letter_list_css("a)")
    assert letter_list_css("a.") == ""  # Browser-Standard


def test_preference_lives_in_document_types_tab():
    spec = PREFERENCE_SPECS[LETTER_LIST_PREFERENCE]
    assert (spec["tab"], spec["type"], spec["default"], spec["values"]) == ("document_types", "enum", "a)", ["a)", "a."])


@pytest.mark.parametrize(("preference", "expected"), [({}, True), ({LETTER_LIST_PREFERENCE: "a."}, False)])
def test_kurzentwurf_follows_the_preference(preference, expected):
    options = kurzentwurf_runtime_options_from_preferences(preference)
    html, _inspection = render_html_from_source(_KURZENTWURF, **options)
    assert '<ol type="a"' in html
    assert (_PAREN in html) is expected


@pytest.mark.parametrize(("preference", "expected"), [({}, True), ({LETTER_LIST_PREFERENCE: "a."}, False)])
def test_material_sheets_and_overview_follow_the_preference(preference, expected):
    options = material_options_from_preferences(preference)
    for view in ("worksheet", "overview"):
        assert (_PAREN in render_material_html(_MATERIAL, view, options)) is expected


@pytest.mark.skipif(find_chromium_executable() is None, reason="kein Chromium-Browser installiert")
@pytest.mark.parametrize(("style", "shown", "hidden"), [("a)", "a)", "a."), ("a.", "a.", "a)")])
def test_printed_marker_matches_the_preference(tmp_path, style, shown, hidden):
    source = tmp_path / "k.mbw"
    source.write_text(_MATERIAL, encoding="utf-8")
    pdf = build_material(source, tmp_path / "k.pdf", material_options={"letter_list_style": style})
    text = fitz.open(pdf)[0].get_text()
    assert shown in text and hidden not in text

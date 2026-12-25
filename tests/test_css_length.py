"""Eine Regel für CSS-Längen (`blattwerk/styles/css_length.py`): Validator und Renderer lesen gleich.

Einheit Pflicht, Dezimalkomma erlaubt (normalisiert zu Punkt), `auto` nur, wo die Option es
im Katalog (`allowed_values`) führt.
"""

import pytest

from blattwerk.core.blatt_kern_answer_dispatch import _render_answer_block
from blattwerk.core.blatt_kern_io_html import apply_image_size_options
from blattwerk.core.blatt_kern_shared_data import PRESENTATION_SPACER_MARK_PATTERN
from blattwerk.core.blatt_kern_task_render import render_block
from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.qrcode_block import _build_image_title_options
from blattwerk.styles.css_length import css_length_to_cm, normalize_css_length, parse_css_length
from validator_doc_support import build_document


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("3cm", "3cm"),
        (" 2,5CM ", "2.5cm"),
        ("70%", "70%"),
        ("1.2em", "1.2em"),
        ("10vmin", "10vmin"),
        ("3", None),
        ("auto", None),
        ("-1cm", None),
        ("", None),
        (None, None),
    ],
)
def test_normalize_css_length(raw, expected):
    assert normalize_css_length(raw) == expected


def test_auto_only_when_allowed():
    assert normalize_css_length("AUTO", allow_auto=True) == "auto"
    assert parse_css_length("auto", "1cm") == "1cm"


def test_css_length_to_cm_handles_absolute_units_only():
    assert css_length_to_cm("1in") == pytest.approx(2.54)
    assert css_length_to_cm("2,5cm") == pytest.approx(2.5)
    assert css_length_to_cm("50%") is None


def _codes(block):
    return [diagnostic.code for diagnostic in inspect_markdown_text(build_document(block)).diagnostics]


@pytest.mark.parametrize(
    ("block", "has_op006"),
    [
        (":::space height=3\n:::", True),
        (":::space height=2,5cm\n:::", False),
        (":::space height=auto\n:::", True),
        (":::numberline min=0 max=10 height=auto\n:::", False),
        (":::qrcode url=https://example.org w=auto maxw=2,5cm\n:::", False),
        (":::columns gap=1\n:::", True),
        (":::numberline min=0 max=10 width=12\n:::", True),
        (":::numberline min=0 max=10 width=12cm\n:::", False),
    ],
)
def test_validator_uses_the_shared_rule(block, has_op006):
    assert ("OP006" in _codes(block)) is has_op006


def test_numberline_width_is_a_known_option():
    """`width` wirkt im Zahlenstrahl-Renderer, also kennt der Katalog sie auch (kein OP001)."""
    assert "OP001" not in _codes(":::numberline min=0 max=10 width=auto\n:::")


def test_space_renders_decimal_comma_as_point():
    html = _render_answer_block({"type": "space", "height": "2,5cm"}, "", include_solutions=False)

    assert "min-height:2.5cm" in html.replace(" ", "")


def test_vspacer_marker_and_block_share_the_rule():
    assert PRESENTATION_SPACER_MARK_PATTERN.match("-= 2,5cm").group(1) == "2,5cm"
    assert PRESENTATION_SPACER_MARK_PATTERN.match("-=3") is None

    assert "height:2.5cm" in render_block("vspacer", {"height": "2,5cm"}, "")
    assert "height:1cm" in render_block("vspacer", {"height": "riesig"}, "")


def test_image_title_requires_a_unit():
    with_unit = apply_image_size_options("<img src='a.png' title='w=3cm'>")
    without_unit = apply_image_size_options("<img src='a.png' title='w=3'>")

    assert "width:3cm" in with_unit.replace(" ", "")
    assert "style=" not in without_unit


def test_qrcode_passes_normalized_sizes_to_the_image_title():
    """Der Bildtitel trennt an Kommas, deshalb muss `2,5cm` schon als `2.5cm` ankommen."""
    assert _build_image_title_options({"w": "2,5cm", "h": "auto", "maxw": "3"}) == "w=2.5cm h=auto"

"""Objekt-Ausrichtung: eine Tabelle (`blattwerk/core/object_alignment.py`) für Validator und Renderer.

Früher kannte nur der Validator die Kurzformen (`align=c`): die Prüfung war still, im Blatt
wirkte nichts.
"""

import pytest

from blattwerk.core.blatt_kern_io_html import apply_image_size_options
from blattwerk.core.blatt_kern_layout_columns import render_columns_container
from blattwerk.core.blatt_kern_task_render import render_block
from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.blatt_validator_constants import KNOWN_ALIGN_VALUES
from blattwerk.core.object_alignment import OBJECT_ALIGN_ALIASES, normalize_object_alignment
from validator_doc_support import build_document


def test_validator_accepts_exactly_what_renderers_understand():
    assert KNOWN_ALIGN_VALUES == set(OBJECT_ALIGN_ALIASES)


@pytest.mark.parametrize(("raw", "expected"), [("c", "center"), ("Rechtsbündig", "right"), ("b", "block"), ("", "")])
def test_normalize_object_alignment(raw, expected):
    assert normalize_object_alignment(raw) == expected


def test_short_form_works_in_block_render_and_validator():
    html = render_block("qrcode", {"url": "https://example.org", "align": "m"}, "")
    codes = {d.code for d in inspect_markdown_text(build_document(":::qrcode url=https://example.org align=m\n:::")).diagnostics}

    assert "bw-object-align-center" in html
    assert "OP002" not in codes


def test_short_form_works_for_columns_and_image_titles():
    columns = render_columns_container([[], []], {"align": "r"}, include_solutions=False)
    image = apply_image_size_options("<img src='a.png' title='align=c'>")

    assert "bw-object-align-right" in columns
    assert "margin-left:auto" in image.replace(" ", "")

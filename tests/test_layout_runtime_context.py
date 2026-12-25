"""Tests für den Laufzeit-Layoutkontext (`layout_runtime_context`)."""

from blattwerk.core.layout_runtime_context import DEFAULT_PRINTABLE_WIDTH_CM, PRINTABLE_WIDTH_KEY, printable_width_cm


def test_reads_width_from_layout_context():
    assert printable_width_cm({PRINTABLE_WIDTH_KEY: 16.5}) == 16.5
    assert printable_width_cm({PRINTABLE_WIDTH_KEY: "12"}) == 12.0


def test_falls_back_for_missing_or_unusable_width():
    for options in (None, {}, {PRINTABLE_WIDTH_KEY: None}, {PRINTABLE_WIDTH_KEY: "breit"}, {PRINTABLE_WIDTH_KEY: 0}, {PRINTABLE_WIDTH_KEY: -3}):
        assert printable_width_cm(options) == DEFAULT_PRINTABLE_WIDTH_CM

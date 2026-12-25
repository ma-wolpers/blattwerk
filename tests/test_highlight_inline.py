"""Inline-Ebene der Editor-Hervorhebung (`blattwerk/core/highlight_inline.py`), ohne Tk."""

from __future__ import annotations

from blattwerk.core.highlight_inline import inline_highlight_spans


def _tagged(text: str, pipeline: str = "worksheet") -> list[tuple[str, str]]:
    """`(Tag, gefärbter Text)` je Span, zum lesbaren Vergleich."""
    lines = text.split("\n")
    result = []
    for span in inline_highlight_spans(text, pipeline):
        line = lines[span.line - 1]
        result.append((span.tag, line[span.start:len(line) if span.end is None else span.end]))
    return result


def test_bold_colors_content_and_dims_delimiters():
    assert _tagged("Ein **fettes** Wort") == [
        ("syn_markup_delim", "**"),
        ("syn_markup_text", "fettes"),
        ("syn_markup_delim", "**"),
    ]


def test_operator_gets_its_own_color():
    assert ("syn_operator", "Bestimme") in _tagged("!!Bestimme!! die Nullstellen.")


def test_multiline_comment_is_split_per_line_and_hides_markup():
    tagged = _tagged("a %%eins\n**zwei**%% b")
    assert tagged == [("syn_comment", "%%eins"), ("syn_comment", "**zwei**%%")]


def test_math_and_code_protect_their_content():
    tagged = _tagged("$a*b*c$ und `x*y*z`")
    assert tagged == [("syn_math", "$a*b*c$"), ("syn_code", "`x*y*z`")]


def test_underscore_inside_a_word_is_no_emphasis():
    assert _tagged("snake_case_name und _kursiv_") == [
        ("syn_markup_delim", "_"),
        ("syn_markup_text", "kursiv"),
        ("syn_markup_delim", "_"),
    ]


def test_prefix_markers_color_superscript_content():
    assert ("syn_markup_text", "23") in _tagged("x^{23}")


def test_word_note_only_where_its_pipeline_renders_it():
    assert ("syn_markup_text", "Begriff|Erklärung") in _tagged("??Begriff|Erklärung??", "worksheet")
    assert _tagged("??Begriff|Erklärung??", "kurzentwurf") == []

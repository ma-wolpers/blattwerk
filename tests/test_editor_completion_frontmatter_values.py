"""Tests for frontmatter enum-value completion (`Stufe:`, `document_type:`)
in `blatt_ui_editor_completion_context.py`.
"""

from blattwerk.core.material.kinds import KIND_IDS
from blattwerk.ui.blatt_ui_editor_completion_context import BlattwerkAppEditorCompletionContextMixin
from editor_text_fake import FakeEditorText


class _DummyContextEditor(BlattwerkAppEditorCompletionContextMixin):
    def __init__(self, text, cursor_line, cursor_col):
        self.editor_widget = FakeEditorText(text, cursor_line, cursor_col)
        self.user_preferences = {}


def test_stufe_value_completion_suggests_all_allowed_values():
    text = "---\nTitel: T\nStufe: "
    editor = _DummyContextEditor(text, cursor_line=3, cursor_col=len("Stufe: "))

    context = editor._collect_editor_completion_context(auto=False)

    assert context is not None
    assert context["kind"] == "frontmatter_value"
    labels = {item["label"] for item in context["suggestions"]}
    assert labels == {"5", "6", "7", "8", "9", "10", "11", "12", "13", "e", "q1", "q2", "sek1", "sek2"}


def test_stufe_value_completion_filters_by_prefix():
    text = "---\nTitel: T\nStufe: q"
    editor = _DummyContextEditor(text, cursor_line=3, cursor_col=len("Stufe: q"))

    context = editor._collect_editor_completion_context(auto=False)

    assert context is not None
    labels = {item["label"] for item in context["suggestions"]}
    assert labels == {"q1", "q2"}


def test_document_type_value_completion_still_works_after_adding_stufe():
    text = "---\nTitel: T\ndocument_type: "
    editor = _DummyContextEditor(text, cursor_line=3, cursor_col=len("document_type: "))

    context = editor._collect_editor_completion_context(auto=False)

    assert context is not None
    assert context["kind"] == "frontmatter_value"
    labels = {item["label"] for item in context["suggestions"]}
    assert labels == {"exam", "kurzentwurf", "markdown", "material", "presentation", "worksheet"}


def test_non_enum_frontmatter_field_has_no_value_completion():
    text = "---\nTitel: T\ncopyright: "
    editor = _DummyContextEditor(text, cursor_line=3, cursor_col=len("copyright: "))

    context = editor._collect_editor_completion_context(auto=False)

    assert context is None


class _MaterialContextEditor(_DummyContextEditor):
    """Wie `_DummyContextEditor`, aber der aktive Tab ist ein Material-Dokument (`.mbw`)."""

    def _editor_active_document_type(self):
        return "material"


def test_material_kind_value_completion_offers_all_kinds():
    text = "---\ndocument_type: material\nart: "
    editor = _MaterialContextEditor(text, cursor_line=3, cursor_col=len("art: "))

    context = editor._collect_editor_completion_context(auto=False)

    assert context is not None and context["kind"] == "frontmatter_value"
    assert [item["label"] for item in context["suggestions"]] == sorted(KIND_IDS)


def test_material_option_values_follow_the_chosen_kind_in_numeric_order():
    text = "---\ndocument_type: material\nart: schilder\npro_seite: \n---\nA\n"
    editor = _MaterialContextEditor(text, cursor_line=4, cursor_col=len("pro_seite: "))

    context = editor._collect_editor_completion_context(auto=False)

    assert [item["label"] for item in context["suggestions"]] == ["1", "2", "4", "6", "8", "9", "12", "16"]


def test_material_key_completion_offers_kind_options_instead_of_worksheet_keys():
    text = "---\ndocument_type: material\nart: schilder\n{}\n---\nA\n"
    editor = _MaterialContextEditor(text.format("pr"), cursor_line=4, cursor_col=len("pr"))

    context = editor._collect_editor_completion_context(auto=False)

    assert [item["label"] for item in context["suggestions"]] == ["pro_seite"]
    worksheet_only = _MaterialContextEditor(text.format("Fa"), cursor_line=4, cursor_col=len("Fa"))
    assert worksheet_only._collect_editor_completion_context(auto=False)["suggestions"] == []

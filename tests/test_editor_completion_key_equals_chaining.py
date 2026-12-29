from blattwerk.ui.blatt_ui_editor_completion_context import BlattwerkAppEditorCompletionContextMixin
from blattwerk.ui.blatt_ui_editor_completion_popup import BlattwerkAppEditorCompletionPopupMixin
from editor_text_fake import FakeEditorText


class _FakeEditorWidget:
    def __init__(self):
        self.deleted = []
        self.inserted = []
        self.marks = []
        self.focused = False

    def delete(self, start, end):
        self.deleted.append((start, end))

    def insert(self, index, text):
        self.inserted.append((index, text))

    def mark_set(self, name, index):
        self.marks.append((name, index))

    def focus_set(self):
        self.focused = True


class _DummyAcceptEditor(BlattwerkAppEditorCompletionPopupMixin):
    """Takes one candidate the way the list reports it (it has closed itself by then)."""

    def __init__(self):
        self.editor_widget = _FakeEditorWidget()
        self.open_calls = []

    def take(self, candidate):
        self._insert_editor_completion(self._editor_suggestion(candidate, "1.0", "1.0"))

    def _record_editor_completion_usage(self, candidate):
        pass

    def _queue_editor_highlighting(self, immediate=False):
        pass

    def _queue_editor_diagnostics(self, immediate=False):
        pass

    def _queue_editor_outline(self, immediate=False):
        pass

    def _open_editor_completion(self, auto):
        self.open_calls.append(auto)


def test_accepting_block_option_key_reopens_completion_for_value():
    editor = _DummyAcceptEditor()

    editor.take({"label": "rows", "insert_text": "rows=", "kind": "block_option"})

    assert editor.editor_widget.inserted == [("1.0", "rows=")]
    assert editor.open_calls == [True]


def test_accepting_block_type_does_not_reopen_completion():
    editor = _DummyAcceptEditor()

    editor.take({"label": "lines", "insert_text": "lines", "kind": "block_type", "block_type": "lines"})

    assert editor.open_calls == []


def test_accepting_option_value_does_not_reopen_completion():
    editor = _DummyAcceptEditor()

    editor.take({"label": "worksheet", "insert_text": "worksheet", "kind": "option_value"})

    assert editor.open_calls == []


def test_should_chain_completion_after_accept_true_for_key_equals():
    assert BlattwerkAppEditorCompletionPopupMixin._should_chain_completion_after_accept(
        {"kind": "block_option"}, "rows="
    )


def test_should_chain_completion_after_accept_false_when_insert_text_lacks_equals():
    assert not BlattwerkAppEditorCompletionPopupMixin._should_chain_completion_after_accept(
        {"kind": "block_option"}, "rows"
    )


def test_should_chain_completion_after_accept_false_for_other_kinds():
    assert not BlattwerkAppEditorCompletionPopupMixin._should_chain_completion_after_accept(
        {"kind": "block_type"}, "lines="
    )


class _DummyContextEditor(BlattwerkAppEditorCompletionContextMixin):
    def __init__(self, text, cursor_line, cursor_col):
        self.editor_widget = FakeEditorText(text, cursor_line, cursor_col)
        self.user_preferences = {}


def test_block_option_key_suggestions_include_trailing_equals_sign():
    # Direkt nach ":::grid " (Leerzeichen) sollen alle Optionen von grid
    # bereits mit angehaengtem "=" vorgeschlagen werden.
    editor = _DummyContextEditor(":::grid ", cursor_line=1, cursor_col=8)

    context = editor._collect_editor_completion_context(auto=False)

    assert context is not None
    assert context["suggestions"]
    for item in context["suggestions"]:
        assert item["insert_text"] == f"{item['label']}="


def test_block_option_key_suggestions_carry_detail_right_after_block_header():
    editor = _DummyContextEditor(":::task ", cursor_line=1, cursor_col=8)

    context = editor._collect_editor_completion_context(auto=False)

    work_item = next(item for item in context["suggestions"] if item["label"] == "work")
    assert work_item["detail"] is not None
    assert work_item["detail"]["title"] == "work"


def test_block_option_key_suggestions_carry_detail_for_partial_key():
    editor = _DummyContextEditor(":::task wo", cursor_line=1, cursor_col=10)

    context = editor._collect_editor_completion_context(auto=False)

    assert context is not None
    labels = {item["label"] for item in context["suggestions"]}
    assert "work" in labels
    work_item = next(item for item in context["suggestions"] if item["label"] == "work")
    assert work_item["detail"] is not None


def test_block_option_key_suggestions_exclude_already_used_keys_on_the_line():
    editor = _DummyContextEditor(":::task work=einzel ", cursor_line=1, cursor_col=21)

    context = editor._collect_editor_completion_context(auto=False)

    assert context is not None
    labels = {item["label"] for item in context["suggestions"]}
    assert "work" not in labels
    assert "points" in labels  # a still-unused task option stays offered


def _all_task_option_names():
    from blattwerk.core.completion_catalogs import get_completion_options_for_block

    return set(get_completion_options_for_block("task"))


def test_block_option_key_suggestions_fall_back_to_full_list_when_all_keys_used():
    all_options = _all_task_option_names()
    used_up_line = ":::task " + " ".join(f"{name}=x" for name in all_options) + " "
    editor = _DummyContextEditor(used_up_line, cursor_line=1, cursor_col=len(used_up_line))

    context = editor._collect_editor_completion_context(auto=False)

    assert context is not None
    labels = {item["label"] for item in context["suggestions"]}
    assert labels == all_options  # fallback: re-offer everything instead of an empty popup


def test_option_value_suggestions_carry_detail():
    editor = _DummyContextEditor(":::info type=", cursor_line=1, cursor_col=13)

    context = editor._collect_editor_completion_context(auto=False)

    assert context is not None
    assert context["kind"] == "option_value"
    default_item = next(item for item in context["suggestions"] if item["insert_text"] == "default")
    assert default_item["detail"] is not None
    assert default_item["detail"]["value_hint"] == "Standard: default"


def test_frontmatter_value_suggestions_carry_detail():
    text = "---\nTitel: T\ndocument_type: "
    editor = _DummyContextEditor(text, cursor_line=3, cursor_col=len("document_type: "))

    context = editor._collect_editor_completion_context(auto=False)

    assert context is not None
    assert context["kind"] == "frontmatter_value"
    worksheet_item = next(item for item in context["suggestions"] if item["insert_text"] == "worksheet")
    assert worksheet_item["detail"] is not None
    assert worksheet_item["detail"]["value_hint"] == "Standard: worksheet"

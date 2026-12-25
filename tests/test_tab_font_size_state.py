from pathlib import Path

from blattwerk.ui.blatt_ui_base import BlattwerkAppBase
from blattwerk.ui.blatt_ui_document_type import BlattwerkDocumentTypeMixin
from blattwerk.ui.ui_constants import EDITOR_DOCUMENT_LOADED


class _Var:
    def __init__(self, value=None):
        self._value = value

    def get(self):
        return self._value

    def set(self, value):
        self._value = value


class _DummyBase(BlattwerkDocumentTypeMixin):
    _normalize_document_path = staticmethod(BlattwerkAppBase._normalize_document_path)
    _build_document_tab_state = BlattwerkAppBase._build_document_tab_state
    _persist_active_document_tab_state = BlattwerkAppBase._persist_active_document_tab_state
    _apply_document_tab_state = BlattwerkAppBase._apply_document_tab_state

    _font_size_profile_is_per_tab = BlattwerkAppBase._font_size_profile_is_per_tab

    def __init__(self, *, font_size_profile_per_tab=True):
        self.input_var = _Var("")
        self.preview_mode_var = _Var("worksheet")
        self.preview_page_format_var = _Var("a4_portrait")
        self.preview_section_separator_var = _Var("dot")
        self.preview_hide_future_sections_var = _Var(False)
        self.preview_contrast_var = _Var("standard")
        self.preview_help_appendix_var = _Var("none")
        self.design_color_profile_var = _Var("indigo")
        self.design_tint_var = _Var(True)
        self.design_font_profile_var = _Var("segoe")
        self.design_font_size_profile_var = _Var("normal")
        self.preview_fit_mode_var = _Var("fit_width")
        self.preview_layout_mode_var = _Var("single")
        self.status_var = _Var("")
        self.zoom_percent = 100
        self.current_page_index = 0
        self.preview_canvas = None
        self.document_tabs = {}
        self._active_document_tab_id = None
        self._tab_switch_in_progress = False
        self._editor_document_state = EDITOR_DOCUMENT_LOADED
        self.user_preferences = {"font_size_profile_per_tab": font_size_profile_per_tab}

    @staticmethod
    def _clean_path_text(value: str) -> str:
        return str(value or "").strip()

    def _sync_font_profile_combo(self):
        return None

    def _sync_font_size_profile_combo(self):
        return None

    def _refresh_color_profile_swatches(self):
        return None

    def _load_editor_content(self, _path: Path):
        return None

    def _warn_if_bw_mode_has_color_mentions(self):
        return None

    def _refresh_preview_for_active_tab(self):
        return None


# -- font_size_profile_per_tab=True (default): mirrors the font_profile pattern --


def test_new_document_tab_state_stores_font_size_profile_by_default(tmp_path):
    dummy = _DummyBase()
    md_file = tmp_path / "doc.abw"
    md_file.write_text("# x\n", encoding="utf-8")

    tab_state = dummy._build_document_tab_state(md_file)

    assert tab_state["font_size_profile"] == "normal"


def test_apply_document_tab_state_restores_font_size_profile_by_default(tmp_path):
    dummy = _DummyBase()
    md_file = tmp_path / "doc.abw"
    md_file.write_text("# x\n", encoding="utf-8")
    normalized = dummy._normalize_document_path(md_file)

    dummy.design_font_size_profile_var.set("large")
    dummy.document_tabs["tab-1"] = {
        "path": normalized,
        "preview_mode": "worksheet",
        "page_format": "a4_portrait",
        "section_separator": "dot",
        "hide_future_sections": False,
        "contrast": "standard",
        "color_profile": "indigo",
        "font_profile": "segoe",
        "font_size_profile": "small",
        "fit_mode": "fit_width",
        "layout_mode": "single",
        "zoom_percent": 110,
        "current_page_index": 0,
    }

    dummy._apply_document_tab_state("tab-1")

    assert dummy.design_font_size_profile_var.get() == "small"


def test_persist_active_tab_state_rewrites_font_size_profile_by_default(tmp_path):
    dummy = _DummyBase()
    md_file = tmp_path / "doc.abw"
    md_file.write_text("# x\n", encoding="utf-8")
    normalized = dummy._normalize_document_path(md_file)

    dummy.input_var.set(str(md_file))
    dummy._active_document_tab_id = "tab-1"
    dummy.document_tabs["tab-1"] = {
        "path": normalized,
        "font_size_profile": "small",
    }
    dummy.design_font_size_profile_var.set("large")

    dummy._persist_active_document_tab_state()

    assert dummy.document_tabs["tab-1"].get("font_size_profile") == "large"


# -- font_size_profile_per_tab=False (opt-out): byte-identical to the historical
# fallback behavior from commit 6b0bd6c ("keep font-size class stable across
# tab switches") -- kept as an escape hatch if the old flip ever recurs.


def test_new_document_tab_state_does_not_store_font_size_profile_when_opted_out(tmp_path):
    dummy = _DummyBase(font_size_profile_per_tab=False)
    md_file = tmp_path / "doc.abw"
    md_file.write_text("# x\n", encoding="utf-8")

    tab_state = dummy._build_document_tab_state(md_file)

    assert "font_size_profile" not in tab_state


def test_apply_document_tab_state_ignores_legacy_font_size_profile_when_opted_out(tmp_path):
    dummy = _DummyBase(font_size_profile_per_tab=False)
    md_file = tmp_path / "doc.abw"
    md_file.write_text("# x\n", encoding="utf-8")
    normalized = dummy._normalize_document_path(md_file)

    dummy.design_font_size_profile_var.set("large")
    dummy.document_tabs["tab-1"] = {
        "path": normalized,
        "preview_mode": "worksheet",
        "page_format": "a4_portrait",
        "section_separator": "dot",
        "hide_future_sections": False,
        "contrast": "standard",
        "color_profile": "indigo",
        "font_profile": "segoe",
        "font_size_profile": "small",
        "fit_mode": "fit_width",
        "layout_mode": "single",
        "zoom_percent": 110,
        "current_page_index": 0,
    }

    dummy._apply_document_tab_state("tab-1")

    assert dummy.design_font_size_profile_var.get() == "large"


def test_persist_active_tab_state_does_not_rewrite_legacy_font_size_profile_when_opted_out(tmp_path):
    dummy = _DummyBase(font_size_profile_per_tab=False)
    md_file = tmp_path / "doc.abw"
    md_file.write_text("# x\n", encoding="utf-8")
    normalized = dummy._normalize_document_path(md_file)

    dummy.input_var.set(str(md_file))
    dummy._active_document_tab_id = "tab-1"
    dummy.document_tabs["tab-1"] = {
        "path": normalized,
        "font_size_profile": "small",
    }
    dummy.design_font_size_profile_var.set("large")

    dummy._persist_active_document_tab_state()

    assert dummy.document_tabs["tab-1"].get("font_size_profile") == "small"

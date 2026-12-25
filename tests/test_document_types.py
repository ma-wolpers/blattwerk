"""Tests für Typidentität (I1), Konsistenzmarker (I2), Registry und Templates."""

import pytest

from blattwerk.core.frontmatter import parse_frontmatter
from blattwerk.core.document_semantics import (
    Absent,
    Canonical,
    Invalid,
    canonicalize_document_type,
    marker_diagnostics,
    type_for_path,
    type_for_tab,
)
from blattwerk.core.document_type_registry import (
    BLATTWERK_EXTENSIONS,
    DOCUMENT_TYPE_EXAM,
    DOCUMENT_TYPE_KURZENTWURF,
    DOCUMENT_TYPE_MATERIAL,
    DOCUMENT_TYPE_MARKDOWN,
    DOCUMENT_TYPE_PRESENTATION,
    DOCUMENT_TYPE_WORKSHEET,
    KNOWN_DOCUMENT_TYPES,
    coerce_preview_variant,
    export_pair,
    has_slide_layout,
    next_preview_variant,
    preview_variant_label,
    preview_variants,
    shows_work_hints,
    solutions_renderable,
    spec_for_type,
)
from blattwerk.core.document_type_templates import build_new_document_content, get_new_document_dialog_defaults
from blattwerk.ui.blatt_ui_base import BlattwerkAppBase
from blattwerk.ui.blatt_ui_document_type import BlattwerkDocumentTypeMixin
from blattwerk.ui.blatt_ui_preview import BlattwerkAppPreviewMixin


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("blatt.abw", DOCUMENT_TYPE_WORKSHEET),
        ("folien.PBW", DOCUMENT_TYPE_PRESENTATION),
        ("klausur.kbw", DOCUMENT_TYPE_EXAM),
        ("entwurf.ebw", DOCUMENT_TYPE_KURZENTWURF),
        ("material.MBW", DOCUMENT_TYPE_MATERIAL),
        ("notiz.md", DOCUMENT_TYPE_MARKDOWN),
        ("alt.kwe.md", DOCUMENT_TYPE_MARKDOWN),
        ("notiz.txt", None),
        ("ohne_endung", None),
    ],
)
def test_type_comes_only_from_extension(name, expected):
    assert type_for_path(name) == expected


def test_type_for_tab_path_wins_over_cache_and_unknown_uses_explicit_type():
    assert type_for_tab("blatt.abw", DOCUMENT_TYPE_EXAM) == DOCUMENT_TYPE_WORKSHEET
    assert type_for_tab("notiz.txt", DOCUMENT_TYPE_MARKDOWN) == DOCUMENT_TYPE_MARKDOWN
    assert type_for_tab("notiz.txt", None) is None
    assert type_for_tab(None, DOCUMENT_TYPE_PRESENTATION) == DOCUMENT_TYPE_PRESENTATION


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, Absent()),
        ("", Absent()),
        ("   ", Absent()),
        ("worksheet", Canonical(DOCUMENT_TYPE_WORKSHEET)),
        (" Exam ", Canonical(DOCUMENT_TYPE_EXAM)),
        ("arbeitsblatt", Canonical(DOCUMENT_TYPE_WORKSHEET)),
        ("slide_deck", Canonical(DOCUMENT_TYPE_PRESENTATION)),
        ("lesson_plan", Canonical(DOCUMENT_TYPE_KURZENTWURF)),
        ("banana", Invalid("banana")),
        (3, Invalid(3)),
        (True, Invalid(True)),
        (["worksheet"], Invalid(["worksheet"])),
        ({"a": 1}, Invalid({"a": 1})),
    ],
)
def test_canonicalize_document_type(raw, expected):
    assert canonicalize_document_type(raw) == expected


def test_alias_counts_as_matching_marker():
    assert marker_diagnostics({"document_type": "slide_deck"}, DOCUMENT_TYPE_PRESENTATION) == []


def test_registry_capabilities_replace_former_mode_semantics():
    assert has_slide_layout(DOCUMENT_TYPE_PRESENTATION)
    assert not has_slide_layout(DOCUMENT_TYPE_EXAM)
    assert not solutions_renderable(DOCUMENT_TYPE_PRESENTATION)
    assert solutions_renderable(DOCUMENT_TYPE_EXAM)
    assert not shows_work_hints(DOCUMENT_TYPE_EXAM)
    assert shows_work_hints(DOCUMENT_TYPE_WORKSHEET)


def test_registry_extensions_and_ordered_export_formats():
    assert BLATTWERK_EXTENSIONS == (".abw", ".pbw", ".kbw", ".ebw", ".mbw")
    assert spec_for_type(DOCUMENT_TYPE_PRESENTATION).export_formats[-1] == "pptx"
    assert all(isinstance(spec_for_type(t).export_formats, tuple) for t in KNOWN_DOCUMENT_TYPES)


def test_evaluation_capability_only_for_worksheet_and_exam():
    available = {t for t in KNOWN_DOCUMENT_TYPES if spec_for_type(t).evaluation}
    assert available == {DOCUMENT_TYPE_WORKSHEET, DOCUMENT_TYPE_EXAM}


@pytest.mark.parametrize("document_type", KNOWN_DOCUMENT_TYPES)
def test_templates_write_canonical_marker_only_for_blattwerk_types(document_type):
    content = build_new_document_content(document_type, {"default_subject": "Mathe"})
    meta, _rest = parse_frontmatter(content)

    if spec_for_type(document_type).marker_required:
        assert meta.get("document_type") == document_type
        assert marker_diagnostics(meta, document_type) == []
    else:
        assert "document_type" not in meta
    assert "mode" not in meta


def test_dialog_defaults_use_type_extension():
    for document_type in KNOWN_DOCUMENT_TYPES:
        _title, filename = get_new_document_dialog_defaults(document_type)
        assert type_for_path(filename) == document_type


def test_worksheet_template_ignores_removed_work_emoji_preference():
    content = build_new_document_content(DOCUMENT_TYPE_WORKSHEET, {"default_work_emoji_visible": False})

    assert "mode:" not in content


def test_build_presentation_template_uses_pagebreak_not_framebreak_between_distinct_tasks():
    """Regressionstest: `-+` (Framebreak) baut denselben Gedanken schrittweise auf und ist kein
    Folientrenner -- zwischen den beiden inhaltlich verschiedenen Beispiel-Tasks gehört `--!`."""
    content = build_new_document_content(DOCUMENT_TYPE_PRESENTATION, {})

    assert "\n--!\n" in content
    assert "-+" not in content


@pytest.mark.parametrize(
    "document_type",
    [DOCUMENT_TYPE_WORKSHEET, DOCUMENT_TYPE_PRESENTATION, DOCUMENT_TYPE_EXAM, DOCUMENT_TYPE_KURZENTWURF],
)
def test_templates_with_comment_syntax_show_an_example_comment(document_type):
    """Jede Vorlage, deren Format `%%`-Kommentare kennt, zeigt eine eigene Kommentarzeile."""
    from blattwerk.core.inline_markup.spans import COMMENT_PATTERN, comment_only_line_indices

    content = build_new_document_content(document_type, {})

    assert COMMENT_PATTERN.search(content)
    assert comment_only_line_indices(content)


def test_presentation_template_comment_is_a_speaker_note_on_the_first_slide():
    content = build_new_document_content(DOCUMENT_TYPE_PRESENTATION, {})
    first_slide = content.split("\n--!\n")[0]

    assert "%% Sprechernotiz:" in first_slide


def test_markdown_template_uses_html_comment_and_material_keeps_frontmatter_comments():
    """Schlichtes Markdown kennt kein `%%` (dort ``<!-- -->``); Material hat nur YAML-`#`."""
    markdown = build_new_document_content(DOCUMENT_TYPE_MARKDOWN, {})
    material = build_new_document_content(DOCUMENT_TYPE_MATERIAL, {})

    assert "<!--" in markdown and "-->" in markdown
    assert "%%" not in markdown
    assert "# hoch | quer" in material
    assert "%%" not in material


@pytest.mark.parametrize("document_type", [DOCUMENT_TYPE_WORKSHEET, DOCUMENT_TYPE_PRESENTATION])
def test_worksheet_and_presentation_templates_validate_without_errors(document_type):
    from blattwerk.core.blatt_validator import inspect_markdown_text

    content = build_new_document_content(document_type, {})
    inspected = inspect_markdown_text(content, document_type=document_type)

    assert [d.code for d in inspected.diagnostics if d.severity == "error"] == []


def test_exam_template_validates_and_ends_with_page_filling_closing_field():
    """Die Klausurvorlage endet mit „Was möchtest du mir noch mitteilen?“ und einem `fill=page`-Feld."""
    from blattwerk.core.blatt_validator import inspect_markdown_text

    content = build_new_document_content(DOCUMENT_TYPE_EXAM, {})
    inspected = inspect_markdown_text(content, document_type=DOCUMENT_TYPE_EXAM)

    assert [d.code for d in inspected.diagnostics if d.severity == "error"] == []
    assert "Was möchtest du mir noch mitteilen?" in content
    assert content.rstrip().endswith(":::dots height=4cm fill=page\n:::")


def test_build_kurzentwurf_template_contains_yaml_identity_keys():
    content = build_new_document_content(DOCUMENT_TYPE_KURZENTWURF, {"default_subject": "Informatik"})

    assert "document_type: kurzentwurf" in content
    assert "Stundenthema: Neuer Kurzentwurf" in content
    assert "Lerngruppe: Informatik Klasse eintragen" in content
    assert "#einstieg t=10" in content


def test_kurzentwurf_template_validates_without_any_diagnostic():
    """Die Vorlage ist zugleich der Schnellstart in ANLEITUNG_KURZENTWURF.md und wird
    gern als Muster kopiert -- sie darf deshalb auch keine Warnung (z. B. KZF152/KZF154)
    auslösen."""
    from blattwerk.core.kurzentwurf_runtime.validator import inspect_kurzentwerfer_text

    content = build_new_document_content(DOCUMENT_TYPE_KURZENTWURF, {})
    result = inspect_kurzentwerfer_text(content)

    assert [(d.code, d.line) for d in result.diagnostics] == []
    assert result.document is not None


def test_kurzentwurf_template_names_a_social_form_in_every_segment():
    """Die Vorlage soll die Stilregel "U> in jedem Segment" vorleben; Antizipationen
    stehen nur dort, wo eine Gesprächsform genannt ist (siehe `expects_anticipation`)."""
    from blattwerk.core.kurzentwurf_runtime.dsl_segments import expects_anticipation
    from blattwerk.core.kurzentwurf_runtime.model import SOCIAL_FORM_SPECS
    from blattwerk.core.kurzentwurf_runtime.validator import inspect_kurzentwerfer_text

    known = {token for spec in SOCIAL_FORM_SPECS for token in spec.tokens}
    document = inspect_kurzentwerfer_text(build_new_document_content(DOCUMENT_TYPE_KURZENTWURF, {})).document
    segments = [segment for phase in document.phases for segment in phase.segments]

    assert segments
    for segment in segments:
        words = {word.casefold() for word in segment.umgebung.replace(";", " ").split()}
        assert words & known, segment.umgebung
        assert bool(segment.antizipiert) == expects_anticipation(segment.umgebung), segment


def test_removed_preferences_are_dropped_and_have_no_effect():
    from blattwerk.storage.user_preferences_adapter import normalize_user_preferences

    normalized = normalize_user_preferences(
        {"document_type_detection_mode": "hybrid", "default_work_emoji_visible": False}
    )

    assert "document_type_detection_mode" not in normalized
    assert "default_work_emoji_visible" not in normalized


class _DummyVar:
    def __init__(self, value):
        self._value = value

    def get(self):
        return self._value


def test_preview_cache_key_changes_for_kurzentwurf_runtime_options(tmp_path):
    document = tmp_path / "kurzentwurf.ebw"
    document.write_text("---\nStundenthema: T\nLerngruppe: 6a\n---\n", encoding="utf-8")

    dummy = type(
        "DummyPreview",
        (),
        {
            "preview_black_screen_var": _DummyVar("none"),
            "preview_section_separator_var": _DummyVar("dot"),
            "preview_hide_future_sections_var": _DummyVar(False),
            "design_color_profile_var": _DummyVar("indigo"),
            "design_tint_var": _DummyVar(True),
            "design_font_profile_var": _DummyVar("segoe"),
            "design_font_size_profile_var": _DummyVar("normal"),
            "_normalize_presentation_section_separator": staticmethod(
                BlattwerkAppPreviewMixin._normalize_presentation_section_separator
            ),
            "_parse_bool_setting": staticmethod(BlattwerkAppPreviewMixin._parse_bool_setting),
            "_effective_help_appendix": lambda self: "none",
            "_worksheet_design_options": lambda self: "design",
            "_preview_build_options": BlattwerkAppPreviewMixin._preview_build_options,
            "user_preferences": {"kurzentwurf_column_widths_text": "10 20 60 10"},
        },
    )()

    def key():
        return BlattwerkAppPreviewMixin._build_preview_cache_key(
            dummy, document, False, "a4_portrait", "standard", document_type=DOCUMENT_TYPE_KURZENTWURF
        )

    cache_key_a = key()
    dummy.user_preferences = {"kurzentwurf_column_widths_text": "1 2 3 2"}
    assert cache_key_a != key()


class _TypeDummy(BlattwerkDocumentTypeMixin):
    pass


def test_read_document_type_uses_extension_not_content(tmp_path):
    document = tmp_path / "eigentlich_kurzentwurf.md"
    document.write_text("---\nStundenthema: A\nLerngruppe: 6a\nstart: 08:00\n---\n", encoding="utf-8")

    assert _TypeDummy()._read_document_type(document) == DOCUMENT_TYPE_MARKDOWN


def test_unknown_extension_is_markdown_only_after_explicit_interpretation(tmp_path, monkeypatch):
    document = tmp_path / "notiz.txt"
    document.write_text("Text", encoding="utf-8")
    dummy = _TypeDummy()

    assert dummy._read_document_type(document) is None
    monkeypatch.setattr("blattwerk.ui.blatt_ui_document_type.messagebox.askyesno", lambda *a, **k: False)
    assert dummy._confirm_open_unknown_extension(document) is False
    assert dummy._read_document_type(document) is None

    monkeypatch.setattr("blattwerk.ui.blatt_ui_document_type.messagebox.askyesno", lambda *a, **k: True)
    assert dummy._confirm_open_unknown_extension(document) is True
    assert dummy._read_document_type(document) == DOCUMENT_TYPE_MARKDOWN
    assert dummy._requires_markdown_save_as(document) is True


def test_known_extension_never_asks(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "blattwerk.ui.blatt_ui_document_type.messagebox.askyesno",
        lambda *a, **k: pytest.fail("darf nicht fragen"),
    )
    assert _TypeDummy()._confirm_open_unknown_extension(tmp_path / "blatt.abw") is True
    assert _TypeDummy()._requires_markdown_save_as(tmp_path / "blatt.abw") is False


def test_build_document_tab_state_forces_worksheet_preview_for_kurzentwurf(tmp_path):
    document = tmp_path / "kurzentwurf.ebw"
    document.write_text("", encoding="utf-8")

    dummy = type(
        "DummyBase",
        (BlattwerkDocumentTypeMixin,),
        {
            "_normalize_document_path": staticmethod(BlattwerkAppBase._normalize_document_path),
            "_font_size_profile_is_per_tab": BlattwerkAppBase._font_size_profile_is_per_tab,
            "preview_mode_var": _DummyVar("solution"),
            "preview_page_format_var": _DummyVar("a4_portrait"),
            "preview_section_separator_var": _DummyVar("dot"),
            "preview_hide_future_sections_var": _DummyVar(False),
            "preview_contrast_var": _DummyVar("standard"),
            "preview_help_appendix_var": _DummyVar("none"),
            "design_color_profile_var": _DummyVar("indigo"),
            "design_tint_var": _DummyVar(True),
            "design_font_profile_var": _DummyVar("segoe"),
            "design_font_size_profile_var": _DummyVar("normal"),
            "preview_fit_mode_var": _DummyVar("fit_width"),
            "preview_layout_mode_var": _DummyVar("single"),
            "zoom_percent": 100,
            "current_page_index": 0,
        },
    )()

    state = BlattwerkAppBase._build_document_tab_state(dummy, document)

    assert "document_mode" not in state
    assert state["document_type"] == DOCUMENT_TYPE_KURZENTWURF
    assert state["preview_mode"] == "worksheet"


# Sichtbarkeit je Dokumenttyp: (Loesung, Seitenformat, Phasen, Black-Screen, Gestaltung, Lernhilfen-Anhang)
_TOOLBAR_VISIBILITY = {
    DOCUMENT_TYPE_WORKSHEET: (True, True, False, False, True, True),
    DOCUMENT_TYPE_PRESENTATION: (False, True, True, True, True, False),
    DOCUMENT_TYPE_EXAM: (True, True, False, False, True, True),
    DOCUMENT_TYPE_KURZENTWURF: (False, False, False, False, False, False),
    DOCUMENT_TYPE_MATERIAL: (True, False, False, False, False, False),
    DOCUMENT_TYPE_MARKDOWN: (False, False, False, False, False, False),
    None: (False, False, False, False, False, False),
}
_TOOLBAR_KEYS = (
    "show_solution_toggle",
    "show_page_format",
    "show_phase_controls",
    "show_black_screen",
    "show_design_controls",
    "show_help_appendix",
)


@pytest.mark.parametrize("document_type", list(_TOOLBAR_VISIBILITY))
def test_preview_toolbar_shows_only_options_for_the_document_type(document_type):
    """Black-Screen und Phasen nur bei Praesentationen; nichts Typfremdes wird angezeigt."""
    caps = BlattwerkAppPreviewMixin._preview_toolbar_capabilities(document_type)
    assert tuple(caps[key] for key in _TOOLBAR_KEYS) == _TOOLBAR_VISIBILITY[document_type]
    assert set(caps) == set(_TOOLBAR_KEYS)


class _SettableVar(_DummyVar):
    def set(self, value):
        self._value = value


class _GateHost(BlattwerkAppPreviewMixin):
    """Minimal host for the shortcut gates: records refreshes instead of rendering."""

    def __init__(self, document_type):
        self._current_preview_document_type = document_type
        self.preview_black_screen_var = _SettableVar("none")
        self.preview_page_format_var = _SettableVar("a4_portrait")
        self.refresh_count = 0

    def refresh_preview(self, force_rebuild=False):
        self.refresh_count += 1


def _gate_host(document_type):
    from blattwerk.ui.blatt_ui_document_tabs import BlattwerkDocumentTabsMixin

    host_type = type("_Host", (BlattwerkDocumentTabsMixin, _GateHost), {})
    return host_type(document_type)


@pytest.mark.parametrize(
    "document_type, applies",
    [
        (DOCUMENT_TYPE_PRESENTATION, True),
        (DOCUMENT_TYPE_WORKSHEET, False),
        (DOCUMENT_TYPE_EXAM, False),
        (DOCUMENT_TYPE_KURZENTWURF, False),
        (None, False),
    ],
)
def test_black_screen_shortcut_only_acts_on_presentations(document_type, applies):
    """K setzt Black-Screen nur dort, wo die Option sichtbar ist."""
    host = _gate_host(document_type)
    host._set_preview_black_screen_both()
    assert host.preview_black_screen_var.get() == ("both" if applies else "none")
    assert host.refresh_count == (1 if applies else 0)


@pytest.mark.parametrize(
    "document_type, applies",
    [
        (DOCUMENT_TYPE_WORKSHEET, True),
        (DOCUMENT_TYPE_EXAM, True),
        (DOCUMENT_TYPE_KURZENTWURF, False),
        (DOCUMENT_TYPE_MATERIAL, False),
        (DOCUMENT_TYPE_MARKDOWN, False),
    ],
)
def test_page_format_shortcut_only_acts_where_page_format_is_shown(document_type, applies):
    """4/5 aendern das Seitenformat nur bei Typen mit Seitenformat-Auswahl."""
    host = _gate_host(document_type)
    host._set_page_format("a5_landscape")
    assert host.preview_page_format_var.get() == ("a5_landscape" if applies else "a4_portrait")


def test_page_format_keys_do_nothing_on_presentations_but_slide_formats_apply():
    """4/Q/5 setzen bei Präsentationen kein A4/A5 (Toolbar zeigt nur Folienformate); ein Folienformat wirkt."""
    host = _gate_host(DOCUMENT_TYPE_PRESENTATION)
    for page_format in ("a4_portrait", "a4_landscape", "a5_landscape"):
        host.preview_page_format_var.set("presentation_16_9")
        host._set_page_format(page_format)
        assert host.preview_page_format_var.get() == "presentation_16_9"
    host._set_page_format("presentation_4_3")
    assert host.preview_page_format_var.get() == "presentation_4_3" and host.refresh_count == 1


# Vorschau-Ansichten je Dokumenttyp (einzige Quelle: `preview_variants`).
_PREVIEW_VARIANTS = {
    DOCUMENT_TYPE_WORKSHEET: ("worksheet", "solution"),
    DOCUMENT_TYPE_PRESENTATION: ("worksheet",),
    DOCUMENT_TYPE_EXAM: ("worksheet", "solution", "expectation"),
    DOCUMENT_TYPE_KURZENTWURF: ("worksheet",),
    DOCUMENT_TYPE_MATERIAL: ("worksheet", "overview"),
    DOCUMENT_TYPE_MARKDOWN: ("worksheet",),
    None: ("worksheet",),
    "unbekannt": ("worksheet",),
}


@pytest.mark.parametrize("document_type", list(_PREVIEW_VARIANTS))
def test_preview_variants_per_document_type(document_type):
    assert preview_variants(document_type) == _PREVIEW_VARIANTS[document_type]


def test_view_labels_and_export_pairs_per_type():
    assert preview_variant_label(DOCUMENT_TYPE_WORKSHEET, "worksheet") == "Aufgabe"
    assert preview_variant_label(DOCUMENT_TYPE_MATERIAL, "worksheet") == "Druckbögen"
    assert preview_variant_label(DOCUMENT_TYPE_MATERIAL, "overview") == "Übersicht"
    assert preview_variant_label(None, "worksheet") == "Aufgabe"
    assert export_pair(DOCUMENT_TYPE_EXAM) == ("worksheet", "solution")
    assert export_pair(DOCUMENT_TYPE_MATERIAL) == ("worksheet", "overview")
    assert export_pair(DOCUMENT_TYPE_KURZENTWURF) is None


def test_coerce_preview_variant_falls_back_to_worksheet():
    assert coerce_preview_variant(DOCUMENT_TYPE_EXAM, "expectation") == "expectation"
    assert coerce_preview_variant(DOCUMENT_TYPE_WORKSHEET, "expectation") == "worksheet"
    assert coerce_preview_variant(DOCUMENT_TYPE_PRESENTATION, "solution") == "worksheet"
    assert coerce_preview_variant(None, "solution") == "worksheet"
    assert coerce_preview_variant(DOCUMENT_TYPE_EXAM, None) == "worksheet"


def test_next_preview_variant_cycles_through_the_type_variants():
    assert next_preview_variant(DOCUMENT_TYPE_EXAM, "worksheet") == "solution"
    assert next_preview_variant(DOCUMENT_TYPE_EXAM, "solution") == "expectation"
    assert next_preview_variant(DOCUMENT_TYPE_EXAM, "expectation") == "worksheet"
    assert next_preview_variant(DOCUMENT_TYPE_WORKSHEET, "solution") == "worksheet"
    assert next_preview_variant(DOCUMENT_TYPE_WORKSHEET, "expectation") == "solution"
    assert next_preview_variant(DOCUMENT_TYPE_KURZENTWURF, "worksheet") == "worksheet"

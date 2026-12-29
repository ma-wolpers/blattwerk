"""Druckkarte einer Klausur (`exam_layout`, `task_region_probes`, `print_map`), Schulpilot Stufe 2.3.

Reine Regeltests mit erfundenen Marken; Integration mit echtem Chromium an einer
synthetischen Klausur (Wortlage unverändert, Karte = Manifest, Status).
"""

from __future__ import annotations

from pathlib import Path

import fitz
import pytest

import blattwerk.api as api
from blattwerk.core import blatt_kern_layout_render
from blattwerk.core.blatt_kern_io_build import build_worksheet
from blattwerk.core.blatt_kern_io_pdf import find_chromium_executable
from blattwerk.core.blatt_kern_shared import parse_blocks
from blattwerk.core.exam_layout import (
    ColumnBox,
    LayoutMarks,
    MarkPoint,
    PageFrame,
    build_task_layout,
    region_starts,
)
from blattwerk.core.exam_manifest import build_exam_manifest
from blattwerk.core.print_map import (
    VARIANT_SOLUTION,
    VARIANT_TASK,
    print_digest,
    read_print_map,
)
from blattwerk.core.task_region_probes import LAYOUT_PROBE_KEY, annotate_layout_probes, with_layout_probe

A4 = PageFrame(595.0, 842.0, 56.7, 799.5)


def _blocks(body: str):
    return parse_blocks(body.strip())


def _index(blocks, block_type: str, occurrence: int = 0) -> int:
    return [i for i, (t, _o, _c) in enumerate(blocks) if t == block_type][occurrence]


# -- Regeln 1, 3, 4: wo ein Bereich beginnt ---------------------------------------------


def test_header_without_answer_field_starts_no_region():
    blocks = _blocks(":::task\nKopf\n:::\n:::subtask points=1\na\n:::\n:::subtask points=1\nb\n:::\n")
    starts = region_starts(blocks)
    assert _index(blocks, "task") not in starts
    assert [starts[_index(blocks, "subtask", n)] for n in (0, 1)] == ["1A", "1B"]


def test_header_with_visible_answer_field_belongs_to_a():
    blocks = _blocks(":::task\nKopf\n:::\n:::lines\n\n:::\n:::subtask points=1\na\n:::\n:::subtask points=1\nb\n:::\n")
    assert region_starts(blocks)[_index(blocks, "task")] == "1A"


def test_single_subtask_region_starts_at_task():
    blocks = _blocks(":::task\nKopf\n:::\n:::subtask points=1\nnur eine\n:::\n")
    starts = region_starts(blocks)
    assert starts[_index(blocks, "task")] == "1" and starts[_index(blocks, "subtask")] == "1"


# -- Regeln 2, 5, 6, 7, 8: Rechtecke ----------------------------------------------------


def _layout(blocks, boundaries, frames=(A4,), columns=None):
    return build_task_layout(blocks, LayoutMarks(boundaries, columns or {}), list(frames))


def test_region_runs_to_next_mark_and_over_page_break_dropping_margin_strips():
    blocks = _blocks(":::task\nA\n:::\n:::task\nB\n:::\n:::task\nC\n:::\n")
    first, second, third = (_index(blocks, "task", n) for n in range(3))
    marks = {first: MarkPoint(0, 79.0, 100.0), second: MarkPoint(1, 79.0, 300.0), third: MarkPoint(2, 79.0, 40.0)}
    layout = _layout(blocks, marks, frames=(A4, A4, A4))
    boxes = [(r.code, r.page, r.box) for r in layout.regions]
    assert ("1", 0, (0.0, 100.0, 595.0, 842.0)) in boxes
    assert ("1", 1, (0.0, 0.0, 595.0, 300.0)) in boxes
    assert ("2", 1, (0.0, 300.0, 595.0, 842.0)) in boxes
    assert all(page != 2 or code == "3" for code, page, _box in boxes), "Streifen 0-40 pt liegt ganz im Rand"
    assert ("3", 2, (0.0, 40.0, 595.0, 842.0)) in boxes


def test_columns_split_in_gap_middle_and_content_below_belongs_to_running_task():
    blocks = _blocks(":::task\nVorher\n:::\n:::columns cols=2 :::\n:::task\nL\n:::\n:::nextcol :::\n:::task\nR\n:::\n:::endcolumns :::\nUnten\n:::evaluation:::\n")
    tasks = [_index(blocks, "task", n) for n in range(3)]
    columns = _index(blocks, "columns")
    marks = {
        tasks[0]: MarkPoint(0, 79.0, 100.0),
        tasks[1]: MarkPoint(0, 79.0, 300.0),
        tasks[2]: MarkPoint(0, 330.0, 300.0),
        _index(blocks, "evaluation"): MarkPoint(0, 79.0, 600.0),
    }
    boxes = (ColumnBox(MarkPoint(0, 79.0, 300.0), MarkPoint(0, 79.0, 450.0), 300.0),
             ColumnBox(MarkPoint(0, 330.0, 300.0), MarkPoint(0, 330.0, 500.0), 553.0))
    layout = _layout(blocks, marks, columns={columns: boxes})
    regions = {(r.code, r.box) for r in layout.regions}
    assert ("1", (0.0, 100.0, 595.0, 300.0)) in regions
    assert ("2", (0.0, 300.0, 315.0, 500.0)) in regions, "links bis zur Mitte der Lücke, unten bis zum Bereichsende"
    assert ("3", (315.0, 300.0, 595.0, 500.0)) in regions
    assert ("3", (0.0, 500.0, 595.0, 600.0)) in regions, "Inhalt unter den Spalten gehört zur laufenden Aufgabe"
    assert layout.unplaced == ()


def test_pieces_of_one_code_merge_unless_they_would_cover_another():
    blocks = _blocks(":::task\nKopf\n:::\n:::lines\n\n:::\n:::subtask points=1\na\n:::\n:::subtask points=1\nb\n:::\n")
    marks = {_index(blocks, "task"): MarkPoint(0, 79.0, 100.0), _index(blocks, "subtask"): MarkPoint(0, 95.0, 200.0),
             _index(blocks, "subtask", 1): MarkPoint(0, 95.0, 400.0)}
    regions = [(r.code, r.box) for r in _layout(blocks, marks).regions]
    assert ("1A", (0.0, 100.0, 595.0, 400.0)) in regions and len([c for c, _b in regions if c == "1A"]) == 1


def test_mark_out_of_reading_order_places_no_region():
    blocks = _blocks(":::task\nA\n:::\n:::task\nB\n:::\n")
    marks = {_index(blocks, "task"): MarkPoint(0, 79.0, 500.0), _index(blocks, "task", 1): MarkPoint(0, 79.0, 100.0)}
    layout = _layout(blocks, marks)
    assert "1" in layout.unplaced and all(r.code != "1" for r in layout.regions)


def test_code_without_mark_is_unplaced():
    blocks = _blocks(":::task\nA\n:::\n:::task\nB\n:::\n")
    layout = _layout(blocks, {_index(blocks, "task"): MarkPoint(0, 79.0, 100.0)})
    assert layout.unplaced == ("2",)


# -- Marken nur in Klausuren ------------------------------------------------------------


def test_only_exams_are_annotated_and_breaks_are_skipped():
    blocks = _blocks(":::task\nA\n:::\n")
    assert annotate_layout_probes(blocks, "worksheet") is blocks
    options = annotate_layout_probes(blocks, "exam")[0][1]
    html = with_layout_probe("<div class='ab-pagebreak' aria-hidden='true'></div><h2 class='aid-part'>B</h2>", options)
    assert html.startswith("<div class='ab-pagebreak' aria-hidden='true'></div><h2 class='aid-part'><a class='layout-probe'")
    assert LAYOUT_PROBE_KEY not in blocks[0][1]


# -- Druck-Fingerabdruck ----------------------------------------------------------------

EXAM = "---\ndocument_type: exam\nTitel: Probe\n---\n:::task points=2\nGib an.\n:::\n:::expectation\nEins (2P)\n:::\n:::solution\nLösung\n:::\n"


def test_print_digest_counts_only_what_the_version_prints():
    task = print_digest(EXAM, VARIANT_TASK)
    assert print_digest(EXAM.replace("Eins (2P)", "Anders (2P)"), VARIANT_TASK) == task
    assert print_digest(EXAM.replace(":::\n:::expectation", ":::\n\n\n:::expectation"), VARIANT_TASK) == task
    assert print_digest(EXAM.replace("Lösung", "Andere Lösung"), VARIANT_TASK) == task
    assert print_digest(EXAM.replace("Lösung", "Andere Lösung"), VARIANT_SOLUTION) != print_digest(EXAM, VARIANT_SOLUTION)
    assert print_digest(EXAM.replace("Gib an.", "Nenne."), VARIANT_TASK) != task


# -- Integration (echtes Chromium) ------------------------------------------------------

needs_chromium = pytest.mark.skipif(find_chromium_executable() is None, reason="kein Chromium-Browser installiert")
HEAD = "---\ndocument_type: exam\nTitel: Probe\nFach: Informatik\n---\n"
BODY = """:::task points=3 afb=1 title="Ohne Teile"
Beschreibe kurz.
:::
:::expectation
Ein Punkt (3P)
:::
:::lines rows=3
:::
:::task afb=2 title="Mit Teilen"
Einleitung zum Material.
:::
:::subtask points=2
Erste Teilaufgabe.
:::
:::lines rows=4
:::
:::subtask points=2
Zweite Teilaufgabe.
:::
:::lines rows=12
:::
--hm
:::columns cols=2 :::
:::task points=2 afb=1 title="Links"
Text links.
:::
:::lines rows=3
:::
:::nextcol :::
:::task points=2 afb=2 title="Rechts"
Text rechts.
:::
:::lines rows=5
:::
:::endcolumns :::
Unter den Spalten.
:::evaluation:::
"""


def _export(tmp_path, body=BODY, *, name="probe", suffix=".kbw", document_type="exam", solutions=False) -> Path:
    source = tmp_path / f"{name}{suffix}"
    source.write_text(HEAD.replace("exam", document_type) + body, encoding="utf-8")
    target = tmp_path / f"{name}{'_loesung' if solutions else ''}.pdf"
    return Path(build_worksheet(str(source), str(target), include_solutions=solutions, document_type=document_type))


def _words(pdf: Path) -> list[tuple]:
    with fitz.open(pdf) as doc:
        return sorted((n, round(w[0], 2), round(w[1], 2), w[4]) for n, page in enumerate(doc) for w in page.get_text("words"))


def _code_at(payload: dict, page: int, x: float, y: float) -> str | None:
    hits = [r["code"] for r in payload["task_regions"] if r["page"] == page
            and r["box"][0] <= x < r["box"][2] and r["box"][1] <= y < r["box"][3]]
    assert len(hits) <= 1, hits
    return hits[0] if hits else None


@needs_chromium
def test_marks_move_no_word(tmp_path, monkeypatch):
    marked = _words(_export(tmp_path, name="mit"))
    monkeypatch.setattr(blatt_kern_layout_render, "annotate_layout_probes", lambda blocks, _type: blocks)
    assert _words(_export(tmp_path, name="ohne")) == marked


@needs_chromium
def test_exported_exam_carries_a_map_that_matches_the_manifest(tmp_path):
    pdf = _export(tmp_path)
    payload = read_print_map(pdf)
    with fitz.open(pdf) as doc:
        assert sum(len(page.get_links()) for page in doc) == 0
        assert doc.embfile_names() == [], "keine sichtbare Dateianlage"
        labels = sorted((n + 1, w[1] + 1, w[0] + 1, w[4]) for n, page in enumerate(doc) for w in page.get_text("words")
                        if w[4] in ("Aufgabe", "a.", "b.", "Unter"))
    manifest = build_exam_manifest(tmp_path / "probe.kbw")
    assert manifest["layout"]["status"] == "ok" and manifest["layout"]["template_pdf"] == str(pdf)
    assert {r["code"] for r in payload["task_regions"]} == {t["code"] for t in manifest["tasks"]}
    found = [_code_at(payload, page, x, y) for page, y, x, _text in labels]
    # Aufgabe 1, Kopf von 2 (ohne Antwortfeld: kein Bereich), a., b., Spalten 3 und 4, darunter (4), Tabellenkopf (Ende).
    assert found == ["1", None, "2A", "2B", "3", "4", "4", None], (labels, found)


@needs_chromium
def test_layout_status_follows_the_printed_text(tmp_path):
    _export(tmp_path)
    source = tmp_path / "probe.kbw"
    source.write_text(source.read_text(encoding="utf-8").replace("Ein Punkt (3P)", "Ein anderer Punkt (3P)"), encoding="utf-8")
    assert build_exam_manifest(source)["layout"]["status"] == "ok", "Erwartungen druckt die Aufgabenfassung nicht"
    source.write_text(source.read_text(encoding="utf-8").replace("Beschreibe kurz.", "Beschreibe."), encoding="utf-8")
    outdated = build_exam_manifest(source)["layout"]
    assert outdated["status"] == "outdated" and outdated["regions"] == [] and "neu exportieren" in outdated["message"]
    (tmp_path / "probe.pdf").unlink()
    assert build_exam_manifest(source)["layout"]["status"] == "missing"


@needs_chromium
def test_solution_export_is_marked_as_solution_and_read_under_the_suffix(tmp_path):
    pdf = _export(tmp_path, solutions=True)
    assert read_print_map(pdf)["variant"] == VARIANT_SOLUTION
    source = tmp_path / "probe.kbw"
    manifest = api.exam_manifest(source)  # Suffix aus der (leeren Test-)Einstellung: Standard `_loesung`
    assert manifest["solution_layout"]["status"] == "ok" and manifest["solution_layout"]["template_pdf"] == str(pdf)
    assert manifest["layout"]["status"] == "missing", "die Lösung ist kein Aufgaben-PDF"
    assert build_exam_manifest(source, solution_suffix="_L")["solution_layout"]["status"] == "missing"


@needs_chromium
def test_other_documents_get_no_map(tmp_path):
    pdf = _export(tmp_path, ":::task\nA\n:::\n:::columns cols=2 :::\nL\n:::nextcol :::\nR\n:::endcolumns :::\n", suffix=".abw", document_type="worksheet")
    assert read_print_map(pdf) is None


BOXES = """:::task points=2 afb=1 title="Kreuze"
Kreuze an.
:::
:::mc
- [ ] Falsch
- [x] Richtig
:::
:::mc tf=true correct=false
Die Erde ist eine Scheibe.
Wasser ist trocken.
:::
:::task points=2 afb=1 title="Tabelle"
Kreuze in der Tabelle an.
:::
:::checkgrid
columns: [stimmt, stimmt nicht]
rows:
  - text: Eins
    correct: 1
  - text: Zwei
:::
--w[1] Erster Weg
:::task points=2 afb=2
Weg eins.
:::
:::lines rows=2
:::
--w Zweiter Weg
:::task points=2 afb=2
Weg zwei.
:::
:::lines rows=2
:::
"""


def _glyphs_in(pdf: Path, field: dict) -> list[str]:
    """Kästchen-Zeichen, deren Mitte im Feldrechteck liegt."""
    x0, y0, x1, y1 = field["box"]
    with fitz.open(pdf) as doc:
        chars = [c for block in doc[field["page"] - 1].get_text("rawdict")["blocks"] for line in block.get("lines", [])
                 for span in line["spans"] for c in span["chars"]]
    return [c["c"] for c in chars if c["c"] in "☐☑"
            and x0 <= (c["bbox"][0] + c["bbox"][2]) / 2 <= x1 and y0 <= (c["bbox"][1] + c["bbox"][3]) / 2 <= y1]


@needs_chromium
def test_answer_marks_move_no_word(tmp_path, monkeypatch):
    marked = _words(_export(tmp_path, BOXES, name="mit"))
    monkeypatch.setattr(blatt_kern_layout_render, "annotate_layout_probes", lambda blocks, _type: blocks)
    assert _words(_export(tmp_path, BOXES, name="ohne")) == marked


@needs_chromium
def test_every_box_is_in_the_map_with_identity_and_correctness(tmp_path):
    pdf = _export(tmp_path, BOXES)
    fields = read_print_map(pdf)["answer_fields"]
    with fitz.open(pdf) as doc:
        assert sum(len(page.get_links()) for page in doc) == 0
    identity = [(f["kind"], f["code"], f["part"], f["group"], f["option"], f["correct"]) for f in fields]
    assert identity == [
        ("mc", "1", None, 0, 0, False), ("mc", "1", None, 0, 1, True),
        ("mc", "1", None, 0, 0, False), ("mc", "1", None, 0, 1, True),  # tf: erste Aussage, „falsch“ ist richtig
        ("mc", "1", None, 1, 0, False), ("mc", "1", None, 1, 1, True),
        ("checkgrid", "2", None, 0, 0, True), ("checkgrid", "2", None, 0, 1, False),
        ("checkgrid", "2", None, 1, 0, False), ("checkgrid", "2", None, 1, 1, False),
        ("choice", None, "Wahlteil 1", 0, 0, None), ("choice", None, "Wahlteil 2", 0, 0, None),
    ]
    assert all(_glyphs_in(pdf, field) == ["☐"] for field in fields), [(f, _glyphs_in(pdf, f)) for f in fields]
    manifest = build_exam_manifest(tmp_path / "probe.kbw")
    assert manifest["layout"]["answer_fields"] == fields


@needs_chromium
def test_solution_map_marks_the_same_boxes(tmp_path):
    task = read_print_map(_export(tmp_path, BOXES))["answer_fields"]
    pdf = _export(tmp_path, BOXES, solutions=True)
    solution = read_print_map(pdf)["answer_fields"]
    key = lambda f: (f["kind"], f["block"], f["group"], f["option"], f["correct"])  # noqa: E731
    assert [key(f) for f in solution] == [key(f) for f in task]
    assert [_glyphs_in(pdf, f) for f in solution if f["kind"] != "choice"] == [["☑"] if f["correct"] else ["☐"] for f in solution if f["kind"] != "choice"]


def test_doctests_of_the_mark_modules():
    import doctest

    from blattwerk.core import answer_field_probes, task_region_probes

    assert doctest.testmod(task_region_probes).failed == 0
    assert doctest.testmod(answer_field_probes).failed == 0

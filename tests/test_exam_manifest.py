"""Klausur-Manifest (`exam_manifest`, CLI `exam_manifest_cli`): der JSON-Vertrag für den Korrektor."""

from __future__ import annotations

import json
from pathlib import Path

from blattwerk.cli import exam_manifest_cli
from blattwerk.core.blatt_kern_shared import parse_blocks
from blattwerk.core.blatt_kern_shared_blocks import annotate_standalone_subtasks, assign_task_numbers
from blattwerk.core.exam_manifest import SCHEMA, VERSION, build_exam_manifest, build_exam_manifest_from_text
from blattwerk.core.frontmatter import content_after_frontmatter

EXAM = """---
document_type: exam
Titel: Probe
Fach: Informatik
---

:::task title="Erste" :::

:::subtask points=2 afb=1
Gib an.
:::

:::expectation
Schleife: *wiederhole fortlaufend* (1P Fs)
!!Nenne!! den Block (1P)
:::

:::subtask points=3 afb=2 bonus=true
Bonus.
:::

:::expectation
Weg eins (3aP Be)
Weg zwei, Teil 1 (1bP)
Weg zwei, Teil 2 (2bP)
Falsche Schreibweise (−0,5P Fo)
:::

:::task points=2 title="Zweite" afb=3
Ohne Teilaufgaben.
:::

:::expectation
Beispiel A (1/2P Bg)
Beispiel B (1/2P Bg)
Beispiel C (1/2P Bg)
:::

:::task title="Dritte" :::

:::subtask points=1
Nur eine Teilaufgabe.
:::

:::expectation
Alles richtig (1P)
:::
"""


def _rendered_codes(text: str) -> list[str]:
    """Codes so, wie das Blatt sie beschriftet: Nummer der Aufgabe + Buchstabe der Teilaufgabe (Render-Annotation)."""
    content, _line = content_after_frontmatter(text)
    blocks = annotate_standalone_subtasks(assign_task_numbers(parse_blocks(content.strip())))
    codes, number, has_subtasks = [], None, {}
    for block_type, options, _content in blocks:
        if block_type == "task":
            number = options.get("_auto_number", "1")
            has_subtasks[number] = False
            codes.append(number)
        elif block_type == "subtask":
            if not has_subtasks[number]:
                codes.remove(number)
                has_subtasks[number] = True
            codes.append(number + options.get("_subtask_letter", "").upper())
    return codes


def test_codes_points_and_titles_follow_the_sheet():
    manifest = build_exam_manifest_from_text(EXAM)
    assert (manifest["schema"], manifest["version"], manifest["title"], manifest["subject"]) == (SCHEMA, VERSION, "Probe", "Informatik")
    assert manifest["errors"] == []
    tasks = manifest["tasks"]
    assert [task["code"] for task in tasks] == ["1A", "1B", "2", "3"] == _rendered_codes(EXAM)
    assert [(task["points"], task["bonus"], task["afb"]) for task in tasks] == [("2", False, 1), ("3", True, 2), ("2", False, 3), ("1", False, None)]
    assert [task["task_title"] for task in tasks] == ["Erste", "Erste", "Zweite", "Dritte"]
    assert [task["subtask"] for task in tasks] == ["a", "b", None, None]


def test_expectations_carry_paths_options_deductions_kinds_and_runs():
    first, bonus, options, _single = build_exam_manifest_from_text(EXAM)["tasks"]
    schleife, nenne = first["expectations"]
    assert schleife["kind"] == "fachsprache" and schleife["kind_symbol"] and schleife["points"] == "1"
    assert [(run["text"], run["italic"]) for run in schleife["runs"]] == [("Schleife: ", False), ("wiederhole fortlaufend", True)]
    assert schleife["plain"] == "Schleife: wiederhole fortlaufend"
    assert [run["bold"] for run in nenne["runs"]][0] is True  # !!Operator!! wie gedruckt fett
    assert [(e["points"], e["path"], e["deduction"]) for e in bonus["expectations"]] == [
        ("3", "a", False), ("1", "b", False), ("2", "b", False), ("-0.5", None, True),
    ]
    assert bonus["expectations_max"] == "3"
    assert [(e["points"], e["cap"]) for e in options["expectations"]] == [("1", "2")] * 3
    assert options["expectations_max"] == "2"
    assert [e["index"] for e in bonus["expectations"]] == [0, 1, 2, 3]


def test_task_level_expectations_of_a_task_with_subtasks_belong_to_no_code():
    text = EXAM.replace(':::task title="Erste" :::\n', ':::task title="Erste" :::\n\n:::expectation\nSauber gearbeitet\n:::\n')
    manifest = build_exam_manifest_from_text(text)
    assert manifest["errors"] == []
    assert [entry["task"] for entry in manifest["task_expectations"]] == ["1"]
    note = manifest["task_expectations"][0]["expectations"][0]
    assert (note["plain"], note["points"]) == ("Sauber gearbeitet", None)
    assert all("Sauber" not in e["plain"] for task in manifest["tasks"] for e in task["expectations"])


def test_numbers_run_on_across_exam_parts():
    text = EXAM.replace(':::task points=2 title="Zweite"', '--hm\n\n:::task points=2 title="Zweite"')
    manifest = build_exam_manifest_from_text(text)
    assert [task["code"] for task in manifest["tasks"]] == ["1A", "1B", "2", "3"] == _rendered_codes(text)
    assert [task["part"] for task in manifest["tasks"]][0] != [task["part"] for task in manifest["tasks"]][2]


def test_blocking_errors_leave_no_tasks():
    manifest = build_exam_manifest_from_text(EXAM.replace(":::task points=2 title=\"Zweite\"", ":::task points=5 title=\"Zweite\"").replace(
        "Ohne Teilaufgaben.\n:::", "Ohne Teilaufgaben.\n:::\n\n:::subtask points=1\nx\n:::"))
    assert manifest["errors"] and manifest["tasks"] == []


def test_cli_prints_json_and_reports_wrong_files(tmp_path: Path, capsys):
    exam = tmp_path / "k.kbw"
    exam.write_text(EXAM, encoding="utf-8")
    assert exam_manifest_cli.main(["--file", str(exam)]) == 0
    assert [task["code"] for task in json.loads(capsys.readouterr().out)["tasks"]] == ["1A", "1B", "2", "3"]
    sheet = tmp_path / "a.abw"
    sheet.write_text("x", encoding="utf-8")
    assert build_exam_manifest(sheet)["errors"][0]["code"] == "MF001"
    assert exam_manifest_cli.main(["--file", str(tmp_path / "fehlt.kbw")]) == 1
    assert json.loads(capsys.readouterr().out)["errors"][0]["code"] == "MF002"

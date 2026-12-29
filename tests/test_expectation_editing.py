"""Erwartungen ändern (`expectation_source`, `expectation_editing`) und die JSON-Brücke dafür (`exam_expectations_cli`)."""

from __future__ import annotations

import json
from dataclasses import replace
from decimal import Decimal

import pytest

from blattwerk.cli import exam_expectations_cli as cli
from blattwerk.core.exam_manifest import build_exam_manifest_from_text
from blattwerk.core.expectation_editing import ExpectationEditError, ItemEdit, TargetEdit, edit_expectations
from blattwerk.core.expectation_source import TargetKey, read_source_targets
from blattwerk.core.points_suffix import format_points_suffix, parse_points_suffix
from blattwerk.storage import local_config_store

EXAM = """---
document_type: exam
Titel: Probe
Fach: Informatik
---

:::task title="Erste" :::

:::expectation
Hinweis zur ganzen Aufgabe
:::

:::subtask points=2 afb=1
Gib an.
:::

%% bleibt stehen %%

:::expectation
Schleife: *wiederhole* $a_1$ ( 1 P Fachsprache )

1. Nenne den Block (1P) %% intern %%
:::

:::subtask points=3 afb=2
Entscheide.
:::

:::expectation
Weg eins (3aP Be)
Weg zwei, Teil 1 (1bP)
Weg zwei,
Teil 2
(2bP)
Falsche Schreibweise (−0,5P Fo)
:::

:::expectation
Hinweis ohne Punkte
:::

:::task points=2 title="Zweite"
Ohne Erwartungen.
:::

:::task points=2 title="Dritte"
Auswahl.
:::

:::expectation
Beispiel A (1/2P)
Beispiel B (1/2P)
Beispiel C (1/2P)
:::
"""

A, B, TWO, THREE, NOTES = TargetKey("1A"), TargetKey("1B"), TargetKey("2"), TargetKey("3"), TargetKey("1", notes=True)


def _items(text: str, key: TargetKey) -> list[ItemEdit]:
    """Die vorhandenen Einträge eines Ziels als unveränderte Wunschliste."""
    target = next(target for target in read_source_targets(text) if target.key == key)
    return [ItemEdit(index, e.text, e.item.points, e.item.path, e.item.cap, e.item.kind) for index, e in enumerate(target.entries)]


def _edit(text: str, key: TargetKey, *items: ItemEdit) -> str:
    return edit_expectations(text, [TargetEdit(key, items)]).text


def _points(value: str) -> Decimal:
    return Decimal(value)


@pytest.mark.parametrize(("value", "options", "written"), [
    ("2", {}, "(2P)"), ("0.50", {"path": "a", "kind_token": "An"}, "(0,5aP An)"),
    ("-0.5", {"kind_token": "Fo"}, "(−0,5P Fo)"), ("1", {"cap": Decimal(2)}, "(1/2P)"), ("10", {}, "(10P)"),
])
def test_the_suffix_formatter_is_the_inverse_of_the_parser(value, options, written):
    suffix = format_points_suffix(Decimal(value), **options)
    parsed = parse_points_suffix(suffix)
    assert suffix == written
    assert (parsed.value, parsed.path, parsed.cap, parsed.kind_token) == (
        Decimal(value), options.get("path"), options.get("cap"), options.get("kind_token"))


def test_the_suffix_formatter_refuses_what_the_grammar_does_not_know():
    for value, path in (("1", "a"), ("-1", None)):
        with pytest.raises(ValueError):
            format_points_suffix(Decimal(value), path=path, cap=Decimal(2))


def test_targets_carry_raw_text_and_match_the_manifest():
    targets = {target.key: target for target in read_source_targets(EXAM)}
    assert list(targets) == [NOTES, A, B, TWO, THREE]
    assert [entry.text for entry in targets[A].entries] == ["Schleife: *wiederhole* $a_1$", "Nenne den Block %% intern %%"]
    assert targets[B].entries[2].text == "Weg zwei,\nTeil 2"
    manifest = build_exam_manifest_from_text(EXAM)
    for task in manifest["tasks"]:
        assert len(targets[TargetKey(task["code"])].entries) == len(task["expectations"])


@pytest.mark.parametrize("key", [NOTES, A, B, TWO, THREE])
def test_an_unchanged_list_leaves_the_text_untouched(key):
    assert _edit(EXAM, key, *_items(EXAM, key)) == EXAM


def test_only_the_line_of_a_changed_entry_changes():
    first, second = _items(EXAM, A)
    changed = _edit(EXAM, A, replace(first, text="Schleife **neu**"), second)
    assert changed == EXAM.replace("Schleife: *wiederhole* $a_1$ ( 1 P Fachsprache )", "Schleife **neu** ( 1 P Fachsprache )")


def test_points_keep_the_kind_token_the_number_and_the_comment():
    first, second = _items(EXAM, A)
    changed = _edit(EXAM, A, replace(first, points=_points("1.5")), replace(second, points=_points("0.5")))
    assert "$a_1$ (1,5P Fachsprache)\n\n1. Nenne den Block %% intern %% (0,5P)\n" in changed


def test_a_suffix_on_its_own_line_stays_there():
    items = _items(EXAM, B)
    items[0], items[1], items[2] = replace(items[0], points=_points("3")), replace(items[1], points=_points("0.5")), replace(items[2], points=_points("2.5"))
    assert "Weg zwei,\nTeil 2\n(2,5bP)\n" in _edit(EXAM, B, *items)


def test_a_new_entry_goes_behind_the_last_one_and_a_deleted_one_disappears():
    items = _items(EXAM, A)
    changed = _edit(EXAM, A, items[0], ItemEdit(None, "Neu", _points("1")))
    assert "( 1 P Fachsprache )\nNeu (1P)\n:::" in changed
    assert "Nenne den Block" not in changed and "%% bleibt stehen %%" in changed


def test_entries_behind_a_note_without_points_get_their_own_block():
    items = _items(EXAM, B)
    changed = _edit(EXAM, B, *items, ItemEdit(None, "Abzug neu", _points("-1")), ItemEdit(None, "Noch ein Hinweis"), ItemEdit(None, "Und einer"))
    assert "Hinweis ohne Punkte\n:::\n\n:::expectation\nAbzug neu (−1P)\nNoch ein Hinweis\n:::\n\n:::expectation\nUnd einer\n:::" in changed
    assert [entry.text for entry in next(t for t in read_source_targets(changed) if t.key == B).entries][-4:] == [
        "Hinweis ohne Punkte", "Abzug neu", "Noch ein Hinweis", "Und einer"]


def test_a_task_without_a_block_gets_one_right_behind_it():
    changed = _edit(EXAM, TWO, ItemEdit(None, "Erste", _points("2")))
    assert "Ohne Erwartungen.\n:::\n\n:::expectation\nErste (2P)\n:::\n\n:::task" in changed


def test_an_emptied_block_disappears_and_can_come_back():
    without = _edit(EXAM, THREE)
    assert "Beispiel" not in without and without.count(":::expectation") == EXAM.count(":::expectation") - 1
    options = [ItemEdit(None, f"Beispiel {letter}", _points("1"), cap=_points("2")) for letter in "ABC"]
    assert _edit(without, THREE, *options).rstrip() == EXAM.rstrip()


def test_removing_a_block_between_free_text_is_not_mistaken_for_a_foreign_change():
    text = EXAM.replace("%% bleibt stehen %%\n", "Freier Text davor.\n").replace(":::subtask points=3", "Freier Text danach.\n\n:::subtask points=3")
    assert "Freier Text davor.\n\nFreier Text danach." in _edit(text, A)


def test_task_level_notes_can_be_added_changed_and_removed():
    changed = _edit(EXAM, NOTES, replace(_items(EXAM, NOTES)[0], text="Anders"), ItemEdit(None, "Zweiter Hinweis"))
    assert [e["plain"] for e in build_exam_manifest_from_text(changed)["task_expectations"][0]["expectations"]] == ["Anders", "Zweiter Hinweis"]
    assert build_exam_manifest_from_text(_edit(EXAM, NOTES))["task_expectations"] == []


def test_comments_between_entries_survive_a_neighbour_without_points():
    text = EXAM.replace("Beispiel C (1/2P)\n", "Beispiel C (1/2P)\n%% am Ende %%\n")
    changed = _edit(text, THREE, *_items(text, THREE), ItemEdit(None, "Hinweis"))
    assert "Hinweis\n:::\n\n:::expectation\n%% am Ende %%\n:::" in changed


@pytest.mark.parametrize("text", [EXAM, EXAM.rstrip("\n")])
def test_windows_line_endings_stay_consistent(text):
    windows = text.replace("\n", "\r\n")
    options = _items(text, THREE)
    options[2] = replace(options[2], text="Mehr\r\nzeilig")
    changed = _edit(windows, THREE, *options)
    assert changed == _edit(text, THREE, *options).replace("\n", "\r\n") and "Mehr\r\nzeilig (1/2P)" in changed


def test_a_file_without_line_break_at_the_end_keeps_that_after_the_last_block_is_gone():
    assert not _edit(EXAM.rstrip("\n").replace("\n", "\r\n"), THREE).endswith("\r")


@pytest.mark.parametrize(("text", "position"), [("Text\n:::\nmehr", 0), ("1. Nummer", 0), ("Erst (1P)\ndann", 0)])
def test_text_that_blattwerk_would_read_differently_is_refused(text, position):
    first, second = _items(EXAM, A)
    with pytest.raises(ExpectationEditError) as caught:
        _edit(EXAM, A, replace(first, text=text), second)
    assert caught.value.key == A and caught.value.position == position


def test_a_sum_that_does_not_match_the_task_is_refused_with_blattwerks_message():
    with pytest.raises(ExpectationEditError, match="2"):
        _edit(EXAM, A, _items(EXAM, A)[0])


@pytest.mark.parametrize("items", [
    (ItemEdit(1, "b"), ItemEdit(0, "a")), (ItemEdit(None, "neu"), ItemEdit(0, "a")), (ItemEdit(9, "x"),), (ItemEdit(None, "  "),),
    (ItemEdit(None, "x", path="a"),), (ItemEdit(None, "x", Decimal(1), "a", Decimal(2)),), (ItemEdit(None, "x", Decimal(1), "Ab"),),
    (ItemEdit(None, "x", Decimal(1), kind="gibtsnicht"),),
])
def test_impossible_requests_are_refused(items):
    with pytest.raises(ExpectationEditError):
        _edit(EXAM, A, *items)


def test_an_unknown_or_repeated_target_is_refused():
    for edits in ([TargetEdit(TargetKey("9"), ())], [TargetEdit(A, tuple(_items(EXAM, A)))] * 2):
        with pytest.raises(ExpectationEditError):
            edit_expectations(EXAM, edits)


def test_only_new_warnings_are_reported():
    assert edit_expectations(EXAM, [TargetEdit(A, tuple(_items(EXAM, A)))]).warnings == ()
    items = [item for item in _items(EXAM, B) if item.path != "b"]
    warnings = edit_expectations(EXAM, [TargetEdit(B, tuple(items))]).warnings
    assert len(warnings) == 1 and "Weg" in warnings[0]


@pytest.fixture
def exam_file(tmp_path, monkeypatch):
    """Eine synthetische Klausur; die Einstellungen kommen nie aus der echten Konfiguration."""
    path = tmp_path / "probe.kbw"
    path.write_bytes(EXAM.replace("\n", "\r\n").encode("utf-8"))
    monkeypatch.setattr(local_config_store, "load_user_preferences", lambda: {"backup_on_save": False})
    return path


def _run(capsys, *argv) -> tuple[int, dict]:
    code = cli.main([str(value) for value in argv])
    return code, json.loads(capsys.readouterr().out)


def test_cli_reads_edits_and_never_writes_the_exam(exam_file, tmp_path, capsys):
    before = exam_file.read_bytes()
    code, view = _run(capsys, "--file", exam_file)
    assert code == 0 and view["errors"] == [] and view["backup"] is False
    assert [(t["code"], t["notes"]) for t in view["targets"]] == [("1", True), ("1A", False), ("1B", False), ("2", False), ("3", False)]
    assert view["manifest"] == build_exam_manifest_from_text(EXAM)
    entries = next(t["entries"] for t in view["targets"] if t["code"] == "3")
    items = [{"index": index, **entry} for index, entry in enumerate(entries)]
    items[0]["text"] = "Änderung"
    request = tmp_path / "request.json"
    request.write_text(json.dumps({"digest": view["digest"], "edits": [{"code": "3", "notes": False, "items": items}]}), encoding="utf-8")
    code, answer = _run(capsys, "--file", exam_file, "--request", request)
    assert code == 0 and answer["errors"] == [] and answer["warnings"] == []
    assert answer["text"].encode("utf-8") == before.replace("Beispiel A".encode(), "Änderung".encode())
    assert answer["manifest"]["tasks"][-1]["expectations"][0]["plain"] == "Änderung"
    assert exam_file.read_bytes() == before


def test_cli_reports_a_refused_edit_and_a_changed_file(exam_file, tmp_path, capsys):
    _code, view = _run(capsys, "--file", exam_file)
    request = tmp_path / "request.json"
    edit = {"code": "2", "notes": False, "items": [{"index": None, "text": "x", "points": "1"}]}
    request.write_text(json.dumps({"digest": view["digest"], "edits": [edit]}), encoding="utf-8")
    assert _run(capsys, "--file", exam_file, "--request", request)[1]["errors"][0]["code"] == "EE004"
    exam_file.write_text(EXAM, encoding="utf-8", newline="\n")
    assert _run(capsys, "--file", exam_file, "--request", request)[1]["errors"][0]["code"] == "EE003"


def test_cli_backs_up_only_when_the_setting_is_on(exam_file, monkeypatch, capsys):
    assert _run(capsys, "--file", exam_file, "--backup")[1]["backup_path"] is None
    assert not (exam_file.parent / "Sicherungen").exists()
    monkeypatch.setattr(local_config_store, "load_user_preferences", lambda: {"backup_on_save": True, "backup_versions_keep": 2})
    copy = _run(capsys, "--file", exam_file, "--backup")[1]["backup_path"]
    assert (exam_file.parent / "Sicherungen").is_dir() and open(copy, "rb").read() == exam_file.read_bytes()


def test_cli_names_a_missing_or_foreign_file(tmp_path, capsys):
    code, answer = _run(capsys, "--file", tmp_path / "fehlt.kbw")
    assert (code, answer["errors"][0]["code"]) == (1, "EE002")
    code, answer = _run(capsys, "--file", tmp_path / "blatt.abw")
    assert (code, answer["errors"][0]["code"]) == (1, "EE001")

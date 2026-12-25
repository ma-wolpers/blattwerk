"""Ablenker `~` in `ordering`, `matching` und der `cloze`-Wortbank (`split_distractor`)."""

from __future__ import annotations

import re

from blattwerk.core.answer_special_ordering import parse_ordering_entries, render_ordering_answer
from blattwerk.core.blatt_kern_answer_choice import _render_cloze_answer
from blattwerk.core.blatt_kern_shared import _new_markdown_converter
from blattwerk.core.blatt_validator_answers import check_cloze, check_matching, check_ordering
from blattwerk.core.diagram_validation import DiagnosticCollector

ORDERING = "- Teig anrühren\n- Backen\n- ~ Auto waschen\n- Servieren"
MATCHING = 'left:\n  - "Hund"\n  - "Katze"\n  - "~ Einhorn"\nright:\n  - "miaut"\n  - "bellt"\nmatches:\n  - "1-2"\n  - "2-1"\n'


def _codes(check, content, options=None):
    """Diagnosecodes einer Inhaltsprüfung."""
    collect = DiagnosticCollector(0, "x", {}, "Block")
    check(collect, options or {}, content)
    return [diagnostic.code for diagnostic in collect.diagnostics]


def test_ordering_distractor_has_no_rank():
    """Ablenker zählen beim Nummerieren nicht mit."""
    assert [(entry.text, entry.rank) for entry in parse_ordering_entries(ORDERING)] == [
        ("Teig anrühren", 1),
        ("Backen", 2),
        ("Auto waschen", None),
        ("Servieren", 3),
    ]


def test_ordering_solution_leaves_distractor_box_empty():
    """In der Lösung tragen nur die echten Elemente eine Nummer, `~` ist nicht zu sehen."""
    html = render_ordering_answer({}, ORDERING, include_solutions=True)
    assert "~" not in html
    assert sorted(re.findall(r"ordering-rank-filled'>(\d)<", html)) == ["1", "2", "3"]
    assert html.count("ordering-item") == 4


def test_ordering_without_distractors_keeps_old_shuffle():
    """Ohne Ablenker bleibt die Mischung bestehender Dokumente unverändert."""
    html = render_ordering_answer({}, "- A\n- B\n- C\n- D", include_solutions=True)
    labels = re.findall(r"ordering-label'>(?:<p>)?(\w)", html)
    assert labels != ["A", "B", "C", "D"] and sorted(labels) == ["A", "B", "C", "D"]


def test_ordering_strikethrough_is_not_a_distractor():
    """`~~alt~~` am Anfang ist Formatierung."""
    assert parse_ordering_entries("- ~~alt~~ neu\n- B")[0].rank == 1


def test_ordering_only_one_real_item_warns():
    """Ein echtes Element plus Ablenker: nichts zu ordnen."""
    assert "AN047" in _codes(check_ordering, "- A\n- ~ B\n- ~ C")
    assert _codes(check_ordering, ORDERING) == []


def test_matching_distractor_without_partner_is_fine():
    """Ein `~`-Eintrag ohne Verbindung löst kein AN029 aus und erscheint ohne `~`."""
    assert _codes(check_matching, MATCHING) == []


def test_matching_distractor_in_matches_is_error():
    """Ablenker in einer Verbindung ist ein Widerspruch."""
    assert "AN057" in _codes(check_matching, MATCHING.replace('"2-1"', '"3-1"'))


def test_cloze_distractor_only_in_wordbank():
    """Ablenker stehen gemischt in der Wortbank, nie im Text und nie in der Lösung."""
    content = "Der {{Hund}} bellt.\n~ Katze"
    worksheet = _render_cloze_answer(_new_markdown_converter(), {"words": "below"}, content, False)
    solution = _render_cloze_answer(_new_markdown_converter(), {"words": "below"}, content, True)
    assert "<span class='cloze-word'>Katze</span>" in worksheet
    assert "Katze" not in solution and "~" not in worksheet


def test_cloze_distractor_without_wordbank_warns():
    """Ohne Wortbank sieht man die Ablenker nicht."""
    assert "AN058" in _codes(check_cloze, "Der {{Hund}}.\n~ Katze")
    assert _codes(check_cloze, "Der {{Hund}}.\n~ Katze", {"words": "below"}) == []

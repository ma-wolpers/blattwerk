"""Eine Quelle für Ja/Nein-Werte: Validator und Renderer sehen dieselben Schreibweisen."""

from __future__ import annotations

import doctest

import pytest

from blattwerk.core import flag_values
from blattwerk.core.answer_special_selfcheck import expand, parse
from blattwerk.core.blatt_kern_answer_choice import is_true_false_mode
from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.points_model import is_bonus

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def test_doctests():
    """Die Beispiele in den Docstrings stimmen."""
    assert doctest.testmod(flag_values).failed == 0


@pytest.mark.parametrize("value", sorted(flag_values.BLOCK_FLAG_TOKENS))
def test_every_valid_value_is_read(value):
    """Was der Validator für `boolean`-Optionen gelten lässt, versteht auch der Leser."""
    assert flag_values.parse_flag(value) is not None


def test_validator_accepts_exactly_the_block_tokens():
    """`OP008` meldet nur Werte, die der Leser nicht versteht."""
    def codes(value):
        text = f"{HEAD}:::selfcheck dual={value}\n- Ich kann das.\n:::\n"
        return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]

    assert "OP008" not in codes("ja") and "OP008" not in codes("none")
    assert "OP008" in codes("vielleicht")


def test_dual_ja_switches_selfcheck_to_two_columns():
    """Früherer Fehler: `dual=ja` war gültig, der Renderer blieb aber einspaltig."""
    items, _issues = parse("- Ich kann das.")
    single = expand({}, items, False)
    dual = expand({"dual": "ja"}, items, False)
    assert dual != single
    assert dual == expand({"dual": "true"}, items, False)


def test_bonus_on_marks_bonus_task():
    """Früherer Fehler: `bonus=on` war gültig, zählte aber nicht als Bonusaufgabe."""
    assert is_bonus({"bonus": "on"}) and is_bonus({"bonus": "j"})
    assert not is_bonus({"bonus": "nein"}) and not is_bonus({})


def test_true_false_mode_one_rule():
    """`tf=` hat eine Auswertung für Renderer und Validator."""
    assert is_true_false_mode({"tf": "richtigfalsch"}) and is_true_false_mode({"true_false": "on"})
    assert not is_true_false_mode({"tf": "false"}) and not is_true_false_mode({})

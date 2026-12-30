"""`KL019`: Punkte einer Klausur neben dem kleinsten Punkteschritt (Regel aus ``stammbuch.point_step``).

Nur erfundene Klausurtexte. Geprüft wird über ``inspect_markdown_text`` wie im Editor;
ohne Schritt (Export, Manifest, Kommandozeile) und außerhalb einer Klausur bleibt es still.
"""

from __future__ import annotations

from decimal import Decimal

from stammbuch.point_step import POINT_STEP_KEY

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.blatt_validator_point_step import point_step_setting
from blattwerk.storage.user_preferences_adapter import normalize_user_preferences

HEAD = "---\nTitel: Probe\n---\n\n"
HALF = Decimal("0.5")


def _kl019(text: str, step: Decimal | None = HALF, document_type: str = "exam") -> list[str]:
    diagnostics = inspect_markdown_text(text, document_type=document_type, point_step=step).diagnostics
    return [d.message for d in diagnostics if d.code == "KL019"]


def _mc(points, correct: int, boxes: int = 4, scoring: str = "je_kreuz") -> str:
    lines = "\n".join(f"- [{'x' if i < correct else ' '}] Antwort {i}" for i in range(boxes))
    return f"{HEAD}:::task points={points} afb=1\nKreuze an.\n:::\n\n:::mc scoring={scoring}\n{lines}\n:::\n"


def test_a_share_off_the_step_is_named_with_its_numbers():
    (message,) = _kl019(_mc(2, correct=3))
    assert message == (
        "Aufgabe 1: 2 P auf 3 richtige Kästchen sind 0,67 P je Kreuz, Punkte gehen in Schritten von 0,5 P. "
        "Der Korrektor liest diese Kreuze nicht."
    )


def test_shares_on_the_step_and_all_or_nothing_are_quiet():
    assert _kl019(_mc(3, correct=3)) == []
    assert _kl019(_mc(2, correct=4)) == []
    assert _kl019(_mc(2, correct=3, scoring="alles")) == []  # one share: the full points


def test_task_points_off_the_step_are_named():
    assert _kl019(f"{HEAD}:::task points=2,25 afb=1\nRechne.\n:::\n") == [
        "Aufgabe 1 ist 2,25 P wert, Punkte gehen in Schritten von 0,5 P."
    ]
    assert _kl019(f"{HEAD}:::task points=2,25 afb=1\nRechne.\n:::\n", step=Decimal("0.25")) == []


def test_expectation_points_and_caps_off_the_step_are_named():
    text = f"{HEAD}:::task points=2 afb=1\nBegründe.\n:::\n:::expectation\n1. Grund (0,75P)\n2. Beispiel (1/1,5P)\n:::\n"
    messages = _kl019(text)
    assert len(messages) == 1 and "Grund" in messages[0] and "0,75 P" in messages[0]
    assert _kl019(text, step=Decimal("0.25")) == []


def test_without_a_step_or_outside_an_exam_nothing_is_checked():
    assert _kl019(_mc(2, correct=3), step=None) == []
    assert _kl019(_mc(2, correct=3), document_type="worksheet") == []


def test_an_unreadable_step_switches_the_check_off_and_says_so_never_the_default():
    step, hints = point_step_setting("0,3", "exam")
    assert step is None and [h.code for h in hints] == ["KL019"]
    assert "Einstellungen → Bewertung" in hints[0].message
    assert point_step_setting("0,3", "worksheet") == (None, [])
    assert point_step_setting(None, "exam") == (HALF, [])


def test_the_setting_keeps_an_unreadable_value_instead_of_the_default():
    assert normalize_user_preferences({})[POINT_STEP_KEY] == "0,5"
    assert normalize_user_preferences({POINT_STEP_KEY: "0,3"})[POINT_STEP_KEY] == "0,3"
    assert normalize_user_preferences({POINT_STEP_KEY: "0,25"})[POINT_STEP_KEY] == "0,25"

"""Tests für `:::gantt` (Projektplan)."""

from __future__ import annotations

import datetime as dt

import pytest

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.diagram_block_dispatch import render_diagram_block
from blattwerk.core.diagram_gantt import _ticks, parse_tasks

HEAD = "---\nTitel: T\nFach: M\nThema: X\n---\n"


def _codes(content: str) -> list[str]:
    """Validator-Codes eines Dokuments mit genau diesem Projektplan."""
    text = f"{HEAD}:::gantt year=2026\n{content}\n:::\n"
    return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]


def test_dates_milestones_and_year_change():
    """Zeitraum, Meilenstein und Jahreswechsel ohne Jahreszahl."""
    tasks, issues = parse_tasks("Recherche: 3.12. - 14.12.\nAbgabe: 14.1.\nAlt: 1.6.2025 - 2.6.2025", {"year": "2026"})
    assert not issues
    assert (tasks[0].start, tasks[0].end) == (dt.date(2026, 12, 3), dt.date(2026, 12, 14))
    assert (tasks[1].start, tasks[1].end) == (dt.date(2027, 1, 14), None)
    assert tasks[2].start == dt.date(2025, 6, 1)


@pytest.mark.parametrize(("content", "code"), [("Recherche ab Montag", "GT002"), ("X: 31.2.", "GT002"), ("X: 9.11. - 2.11.", "GT003"), ("", "GT001")])
def test_errors(content, code):
    """Unlesbar oder unmögliches Datum `GT002`, Ende vor Beginn `GT003`, leer `GT001`."""
    assert code in _codes(content)


def test_leap_day_follows_the_year_option():
    """Den 29.2. prüft die Validierung mit `year`, nicht mit dem laufenden Jahr.

    Früher prüfte sie ohne Optionen: Mit `year=2028` meldete sie `GT002`, obwohl das
    Datum gültig ist, und das Ergebnis hing vom Prüftag ab.
    """

    def codes(year: str) -> list[str]:
        """Codes für einen Meilenstein am 29.2. im Jahr `year`."""
        text = f"{HEAD}:::gantt year={year}\nAbgabe: 29.2.\n:::\n"
        return [d.code for d in inspect_markdown_text(text, document_type="worksheet").diagnostics]

    assert "GT002" not in codes("2028")
    assert "GT002" in codes("2027")


def test_impossible_date_is_not_reported_as_empty():
    """Eine Zeile mit unmöglichem Datum ist `GT002`, der Block gilt nicht zusätzlich als leer."""
    assert _codes("X: 31.2.").count("GT001") == 0


def test_too_many_tasks():
    """Mehr als 30 Aufgaben ergeben `GT004`."""
    assert "GT004" in _codes("\n".join(f"A{index}: 1.3." for index in range(31)))


def test_ticks_are_mondays_or_month_starts():
    """Kurze Pläne: Montage; lange: Monatserste."""
    assert all(day.weekday() == 0 for day in _ticks(dt.date(2026, 11, 4), dt.date(2026, 12, 20)))
    assert all(day.day == 1 for day in _ticks(dt.date(2026, 1, 1), dt.date(2026, 9, 1)))


def test_hidden_bar_only_in_solution():
    """`%` lässt den Balken im Arbeitsblatt weg, der Name bleibt."""
    content = "A: 2.11. - 9.11.\n% B: 10.11. - 12.11."
    worksheet = render_diagram_block("gantt", {"year": "2026"}, content, include_solutions=False)
    solution = render_diagram_block("gantt", {"year": "2026"}, content, include_solutions=True)
    assert ">B<" in worksheet and worksheet.count("<rect") < solution.count("<rect")

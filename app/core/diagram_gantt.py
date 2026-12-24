"""`:::gantt`: Projektplan, Aufgaben als Balken über die Zeit.

Syntax: je Zeile eine Aufgabe `Recherche: 2.11. - 9.11.`; ein einzelnes Datum
(`Abgabe: 20.11.`) ist ein Meilenstein (Raute). Datum als `T.M.` oder `T.M.JJJJ`. Ohne
Jahr gilt `year=` (Standard: das laufende Jahr), und der Jahreswechsel wird erkannt: Liegt
ein Datum mehr als ein halbes Jahr vor dem ersten, gehört es ins Folgejahr.
`%` am Zeilenanfang lässt den Balken im Arbeitsblatt weg (die Aufgabe bleibt stehen, die
Schüler:innen tragen den Zeitraum selbst ein).

Die Zeitachse oben zeigt die Montage (bei mehr als vier Monaten die Monatsersten).

GRENZE: Ohne Jahreszahl entscheidet das halbe Jahr; ein Plan über mehr als sechs Monate
braucht Jahreszahlen.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

from .diagram_svg import DATA_TONES, LINE_HEIGHT, Canvas, text_width
from .diagram_text import ParseIssue, iter_source_lines

MAX_TASKS = 30
_DATE = r"(\d{1,2})\.(\d{1,2})\.(\d{4})?"
_LINE = re.compile(rf"^(?P<name>.+?):\s*{_DATE}(?:\s*[-–]\s*{_DATE})?\s*$")
_WIDTH = 640.0
_ROW = 1.8 * LINE_HEIGHT
"""Zeilenhöhe; genug Raum, um einen fehlenden Balken selbst einzuzeichnen."""
_AXIS = 1.6 * LINE_HEIGHT
_HALF_YEAR = dt.timedelta(days=183)


@dataclass(frozen=True)
class Task:
    """Eine Aufgabe; `end is None` heißt Meilenstein. `hidden`: Balken nur in der Lösung."""

    line: int
    name: str
    start: dt.date
    end: dt.date | None
    hidden: bool


def _base_year(options) -> int:
    """Jahr für Daten ohne Jahreszahl aus `year`, sonst das laufende."""
    raw = str((options or {}).get("year") or "").strip()
    return int(raw) if raw.isdigit() and len(raw) == 4 else dt.date.today().year


def _date(day: str, month: str, year: str | None, base: int, first: dt.date | None) -> dt.date:
    """Datum; ohne Jahr `base` oder das Folgejahr, wenn es sonst ein halbes Jahr vor `first` läge."""
    value = dt.date(int(year) if year else base, int(month), int(day))
    if not year and first is not None and value < first - _HALF_YEAR:
        value = value.replace(year=value.year + 1)
    return value


def parse_tasks(content, options) -> tuple[list[Task], list[ParseIssue]]:
    """Aufgaben mit echten Daten.

    `GT002` (Fehler): Zeile passt nicht oder Datum gibt es nicht. `GT003` (Fehler): Ende vor
    Beginn. `GT004` (Fehler): mehr als `MAX_TASKS` Aufgaben.
    """
    tasks: list[Task] = []
    issues: list[ParseIssue] = []
    base = _base_year(options)
    first: dt.date | None = None
    for source in iter_source_lines(content):
        if len(tasks) == MAX_TASKS:
            issues.append(ParseIssue("GT004", "error", source.number, f"Höchstens {MAX_TASKS} Aufgaben passen in einen Projektplan."))
            break
        match = _LINE.match(source.text)
        try:
            if match is None:
                raise ValueError
            parts = match.groups()
            start = _date(*parts[1:4], base, first)
            first = first or start
            end = _date(*parts[4:7], base, first) if parts[4] else None
        except ValueError:
            issues.append(ParseIssue("GT002", "error", source.number, "Erwartet `Aufgabe: 2.11. - 9.11.` oder für einen Meilenstein `Abgabe: 20.11.`."))
            continue
        if end is not None and end < start:
            issues.append(ParseIssue("GT003", "error", source.number, f"`{match.group('name').strip()}` endet vor dem Beginn."))
            continue
        tasks.append(Task(source.number, match.group("name").strip(), start, end, source.show == "solution"))
    return tasks, issues


def parse(content) -> tuple[list[Task], list[ParseIssue]]:
    """Vertragsfunktion ohne Optionen (Jahr = laufendes); die Prüfung braucht nur Form und Reihenfolge."""
    return parse_tasks(content, {})


def _ticks(first: dt.date, last: dt.date) -> list[dt.date]:
    """Achsenmarken: Montage, bei mehr als vier Monaten die Monatsersten."""
    if (last - first).days > 120:
        ticks, day = [], first.replace(day=1)
        while day <= last:
            if day >= first:
                ticks.append(day)
            day = (day.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        return ticks
    monday = first + dt.timedelta(days=(7 - first.weekday()) % 7)
    return [monday + dt.timedelta(weeks=week) for week in range((last - monday).days // 7 + 1)]


def render(options, content, include_solutions=False) -> str:
    """Zeichnet Zeitachse, Raster, Aufgabennamen, Balken und Meilensteine; leer ergibt nichts."""
    tasks, _issues = parse_tasks(content, options)
    if not tasks:
        return ""
    first = min(task.start for task in tasks)
    last = max(task.end or task.start for task in tasks)
    days = (last - first).days + 1
    names_width = min(max(text_width(task.name) for task in tasks) + 16, 200.0)
    left, right = names_width, _WIDTH - 8
    per_day = (right - left) / days
    height = _AXIS + len(tasks) * _ROW + 4
    canvas = Canvas(include_solutions)
    for tick in _ticks(first, last):
        x = left + (tick - first).days * per_day
        canvas.line(x, _AXIS - 4, x, height, dashed=True)
        canvas.label(f"{tick.day}.{tick.month}.", x, _AXIS / 2 - 2, 44, LINE_HEIGHT)
    canvas.line(left, _AXIS, right, _AXIS)
    for row, task in enumerate(tasks):
        y = _AXIS + (row + 0.5) * _ROW
        canvas.label(task.name, names_width / 2 - 4, y, names_width - 12, _ROW, align="right")
        if task.hidden and not include_solutions:
            continue
        x = left + (task.start - first).days * per_day
        if task.end is None:
            half = _ROW * 0.32
            canvas.polygon([(x + per_day / 2, y - half), (x + per_day / 2 + half, y), (x + per_day / 2, y + half), (x + per_day / 2 - half, y)], DATA_TONES[row % len(DATA_TONES)])
        else:
            width = ((task.end - task.start).days + 1) * per_day
            canvas.rect(x + width / 2, y, width, _ROW * 0.6, radius=3.0, css=DATA_TONES[row % len(DATA_TONES)])
    return canvas.finish("gantt", options, _WIDTH, height)

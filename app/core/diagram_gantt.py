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
    """Eine Aufgabe mit echten Daten; `end is None` heißt Meilenstein.

    `hidden`: Der Balken erscheint nur in der Lösung (Zeile mit `%`).
    """

    line: int
    name: str
    start: dt.date
    end: dt.date | None
    hidden: bool


DateParts = tuple[int, int, "int | None"]
"""Tag, Monat und Jahr wie geschrieben; ``None`` heißt: Jahr folgt aus `year` und Jahreswechsel."""


@dataclass(frozen=True)
class TaskLine:
    """Eine gelesene Zeile, die Daten noch ohne aufgelöstes Jahr.

    Das Modell der Prüfung: Welches Jahr ein Datum ohne Jahreszahl bekommt, hängt von der
    Option `year` ab, die `parse` nicht kennt. `resolve` macht daraus echte `Task`-Daten,
    mit denselben Optionen in Prüfung und Darstellung.
    """

    line: int
    name: str
    start: DateParts
    end: DateParts | None
    hidden: bool


def _base_year(options) -> int:
    """Jahr für Daten ohne Jahreszahl: `year`, wenn vierstellig, sonst das laufende.

    Args:
        options: Blockoptionen.

    Example:
        >>> _base_year({'year': '2027'})
        2027
    """
    raw = str((options or {}).get("year") or "").strip()
    return int(raw) if raw.isdigit() and len(raw) == 4 else dt.date.today().year


def _parts(day: str, month: str, year: str | None) -> DateParts:
    """Datumsteile aus den Gruppen von `_DATE`.

    Example:
        >>> _parts('2', '11', None), _parts('2', '11', '2027')
        ((2, 11, None), (2, 11, 2027))
    """
    return int(day), int(month), int(year) if year else None


def _date(parts: DateParts, base: int, first: dt.date | None) -> dt.date:
    """Baut ein Datum; ohne Jahr gilt `base` oder das Folgejahr.

    Das Folgejahr gilt, wenn das Datum sonst mehr als ein halbes Jahr vor dem ersten Datum
    läge: So wird `20.12. - 15.1.` zum Jahreswechsel, ohne dass man Jahre schreiben muss.

    Args:
        parts: Tag, Monat, Jahr oder ``None``.
        base: Jahr für Daten ohne Jahreszahl.
        first: Erstes Datum des Blocks oder ``None`` beim ersten.

    Raises:
        ValueError: Das Datum gibt es nicht (z. B. 31.2. oder 29.2. außerhalb von Schaltjahren).

    Example:
        >>> _date((15, 1, None), 2026, dt.date(2026, 12, 20))
        datetime.date(2027, 1, 15)
    """
    day, month, year = parts
    value = dt.date(year or base, month, day)
    if year is None and first is not None and value < first - _HALF_YEAR:
        value = value.replace(year=value.year + 1)
    return value


def parse(content) -> tuple[list[TaskLine], list[ParseIssue]]:
    """Liest die Zeilen der Form nach; die Daten löst erst `resolve` auf.

    `GT002` (Fehler): Zeile passt nicht zu `Aufgabe: 2.11. - 9.11.` bzw. `Abgabe: 20.11.`.
    `GT004` (Fehler): mehr als `MAX_TASKS` Aufgaben. Ob es ein Datum gibt, hängt beim 29.2.
    vom Jahr ab und damit von `year`; das prüft deshalb `check` über `resolve`.

    Args:
        content: Blockinhalt.

    Returns:
        ``(zeilen, issues)``.
    """
    lines: list[TaskLine] = []
    issues: list[ParseIssue] = []
    for source in iter_source_lines(content):
        if len(lines) == MAX_TASKS:
            issues.append(ParseIssue("GT004", "error", source.number, f"Höchstens {MAX_TASKS} Aufgaben passen in einen Projektplan."))
            break
        match = _LINE.match(source.text)
        if match is None:
            issues.append(ParseIssue("GT002", "error", source.number, "Erwartet `Aufgabe: 2.11. - 9.11.` oder für einen Meilenstein `Abgabe: 20.11.`."))
            continue
        groups = match.groups()
        end = _parts(*groups[4:7]) if groups[4] else None
        lines.append(TaskLine(source.number, match.group("name").strip(), _parts(*groups[1:4]), end, source.show == "solution"))
    return lines, issues


def resolve(lines: list[TaskLine], options) -> tuple[list[Task], list[ParseIssue]]:
    """Macht aus den gelesenen Zeilen Aufgaben mit echten Daten.

    Prüfung und Darstellung rufen dies mit denselben Optionen auf, damit sie dasselbe Jahr
    verwenden. `GT002` (Fehler): Datum gibt es nicht. `GT003` (Fehler): Ende vor Beginn.
    Fehlerhafte Zeilen fallen weg.

    Args:
        lines: Zeilen aus `parse`.
        options: Blockoptionen (`year`).

    Returns:
        ``(aufgaben, issues)``.

    Example:
        >>> tasks, issues = resolve(parse("Abgabe: 29.2.")[0], {"year": "2028"})
        >>> tasks[0].start, issues
        (datetime.date(2028, 2, 29), [])
    """
    base = _base_year(options)
    first: dt.date | None = None
    tasks: list[Task] = []
    issues: list[ParseIssue] = []
    for entry in lines:
        try:
            start = _date(entry.start, base, first)
            first = first or start
            end = _date(entry.end, base, first) if entry.end else None
        except ValueError:
            issues.append(ParseIssue("GT002", "error", entry.line, f"`{entry.name}`: Dieses Datum gibt es im Jahr {entry.start[2] or base} nicht."))
            continue
        if end is not None and end < start:
            issues.append(ParseIssue("GT003", "error", entry.line, f"`{entry.name}` endet vor dem Beginn."))
            continue
        tasks.append(Task(entry.line, entry.name, start, end, entry.hidden))
    return tasks, issues


def parse_tasks(content, options) -> tuple[list[Task], list[ParseIssue]]:
    """Liest und löst in einem Schritt auf: alle Meldungen von `parse` und `resolve`.

    Args:
        content: Blockinhalt.
        options: Blockoptionen (`year`).

    Returns:
        ``(aufgaben, issues)``.
    """
    lines, issues = parse(content)
    tasks, resolved = resolve(lines, options)
    return tasks, issues + resolved


def check(collect, options, lines: list[TaskLine]) -> None:
    """Meldet unmögliche Daten (`GT002`) und Enden vor dem Beginn (`GT003`) mit dem Jahr aus `year`.

    Args:
        collect: Diagnose-Sammler.
        options: Blockoptionen.
        lines: Zeilen aus `parse`.
    """
    for issue in resolve(lines, options)[1]:
        collect.add_issue(issue)


def _ticks(first: dt.date, last: dt.date) -> list[dt.date]:
    """Achsenmarken: Montage, bei mehr als vier Monaten die Monatsersten.

    Wochenmarken passen zur Unterrichtsplanung in Wochen; bei langen Zeiträumen würden sie
    zu dicht.

    Args:
        first: Erstes Datum.
        last: Letztes Datum.

    Example:
        >>> _ticks(dt.date(2026, 11, 2), dt.date(2026, 11, 20))
        [datetime.date(2026, 11, 2), datetime.date(2026, 11, 9), datetime.date(2026, 11, 16)]
    """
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
    """Zeichnet Zeitachse, Raster, Aufgabennamen, Balken und Meilensteine.

    Jede Aufgabe hat eine Zeile; Balken reichen vom ersten bis einschließlich zum letzten
    Tag, Meilensteine sind Rauten. Ist eine Zeile per `%` verborgen, fehlt ihr Balken im
    Arbeitsblatt (zum Eintragen).

    Args:
        options: Blockoptionen (`year`).
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML; leer bei leerem Block.
    """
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

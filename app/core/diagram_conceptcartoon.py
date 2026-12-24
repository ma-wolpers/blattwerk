"""`:::conceptcartoon`: Concept Cartoon, konkurrierende Meinungen zu einer Aussage.

Syntax: `statement="Schwere Körper fallen schneller."` steht oben als Ausgangssituation;
je Zeile eine Person `Name: Meinung`, ihre Meinung erscheint in einer Sprechblase über
einer schlichten Figur. `own=true` ergänzt eine Figur „Ich“ mit leerer Blase „Und du?“ zum
Schreiben. `%` macht eine Meinung im Arbeitsblatt zur Lücke. Bis zu sechs Personen, drei
nebeneinander. Als HTML gesetzt, damit lange Meinungen umbrechen und die Blase mitwächst.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

from .diagram_svg import width_style
from .diagram_text import Cell, ParseIssue, iter_source_lines, make_cell, render_cell

MAX_SPEAKERS = 6
_TRUE_VALUES = ("1", "true", "yes", "on", "ja")
_HAIR = (
    "",
    "<path d='M11 13 Q20 2 29 13' class='cartoon-hair'/>",
    "<path d='M10 15 Q10 3 20 4 Q30 3 30 15 L30 24 M10 15 L10 24' class='cartoon-hair'/>",
    "<path d='M12 9 L14 4 L17 8 L20 3 L23 8 L26 4 L28 9' class='cartoon-hair'/>",
)
"""Frisuren, damit sich die Figuren unterscheiden (reihum)."""


@dataclass(frozen=True)
class Speaker:
    """Eine Person mit Namen und Meinung."""

    name: str
    opinion: Cell


def parse(content) -> tuple[list[Speaker], list[ParseIssue]]:
    """Personen aus `Name: Meinung`.

    `CC002` (Fehler): Zeile ohne Namen und Doppelpunkt. `CC003` (Fehler): mehr als
    `MAX_SPEAKERS` Personen.
    """
    speakers: list[Speaker] = []
    issues: list[ParseIssue] = []
    for source in iter_source_lines(content):
        name, colon, opinion = source.text.partition(":")
        if not colon or not name.strip() or not opinion.strip():
            issues.append(ParseIssue("CC002", "error", source.number, "Erwartet `Name: Meinung`, z. B. `Lea: Der Stein fällt schneller.`"))
            continue
        if len(speakers) == MAX_SPEAKERS:
            issues.append(ParseIssue("CC003", "error", source.number, f"Höchstens {MAX_SPEAKERS} Personen passen in einen Concept Cartoon."))
            break
        speakers.append(Speaker(name.strip(), make_cell(opinion.strip(), source.show)))
    return speakers, issues


def check(collect, options, _model) -> None:
    """Warnung `CC004`, wenn die Aussage `statement` fehlt."""
    if not str((options or {}).get("statement") or "").strip():
        collect.add("CC004", "Die Ausgangssituation fehlt: `statement=\"…\"` steht über den Sprechblasen.", anchor="CC004")


def _figure(index: int) -> str:
    """Schlichte Figur als SVG: Kopf, Rumpf, Frisur reihum; Farbe aus der Datenpalette."""
    return (
        "<svg class='cartoon-figure' viewBox='0 0 40 58' aria-hidden='true'>"
        f"<path d='M6 58 Q6 27 20 27 Q34 27 34 58 Z' class='cartoon-body'/>"
        f"<circle cx='20' cy='17' r='10' class='cartoon-head'/>{_HAIR[index % len(_HAIR)]}</svg>"
    )


def _person(index: int, name: str, bubble_html: str, gap: bool = False, own: bool = False) -> str:
    """Eine Person: Sprechblase (bei `own` leer zum Schreiben), Figur, Name."""
    css = "cartoon-bubble" + (" diagram-gap" if gap else "") + (" cartoon-own" if own else "")
    tone = f"--cartoon-tone: var(--diagram-data-{index % 8 + 1}, var(--diagram-tone-fallback))"
    return (
        f"<figure class='cartoon-person' style='{tone}'>"
        f"<div class='{css}'><span>{bubble_html}</span></div>{_figure(index)}"
        f"<figcaption>{escape(name)}</figcaption></figure>"
    )


def render(options, content, include_solutions=False) -> str:
    """Setzt Aussage, Personen mit Sprechblasen und optional die eigene Blase; leer ergibt nichts."""
    speakers, _issues = parse(content)
    options = options or {}
    own = str(options.get("own") or "").strip().lower() in _TRUE_VALUES
    if not speakers and not own:
        return ""
    people = []
    for index, speaker in enumerate(speakers):
        html, gap = render_cell(speaker.opinion, include_solutions)
        people.append(_person(index, speaker.name, html, gap))
    if own:
        people.append(_person(len(speakers), "Ich", "<em>Und du?</em>", own=True))
    statement = str(options.get("statement") or "").strip()
    statement_html = ""
    if statement:
        html, _gap = render_cell(make_cell(statement), include_solutions)
        statement_html = f"<div class='cartoon-statement'>{html}</div>"
    columns = min(len(people), 3)
    style = f" style='{width_style(options)}'" if width_style(options) else ""
    return (
        f"<div class='diagram diagram-conceptcartoon'{style}>{statement_html}"
        f"<div class='cartoon-people' style='grid-template-columns: repeat({columns}, 1fr)'>{''.join(people)}</div></div>"
    )

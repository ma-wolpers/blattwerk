"""`:::learningladder`: Lernleiter, Stufen von einfach (unten) bis anspruchsvoll (oben).

Syntax wie `:::selfcheck` (gemeinsamer Parser `selfcheck_items.parse_selfcheck_items`):
eine Zeile je Stufe, die *erste* ist die einfachste und steht unten. Eingerückte
Folgezeilen sind eine Erklärung, ``-> id1, id2`` am Zeilenende verweist auf
Aufgaben; deren Nummern setzt `annotate_selfcheck_task_references`, so bleiben sie beim
Umsortieren richtig (`TR001`/`TR002` prüft `blatt_validator_task_references`).
`goal="…"` steht als Ziel über der obersten Stufe.

Jede Stufe hat ein Kästchen zum Abhaken; die Stufen steigen nach rechts an, damit der Weg
nach oben sichtbar ist. Als HTML gesetzt, damit lange Aussagen umbrechen.
"""

from __future__ import annotations

from html import escape

from .answer_special_shared import _new_markdown_converter, convert_markdown_with_math
from .diagram_svg import width_style
from .diagram_text import ParseIssue
from .selfcheck_items import TASK_REF_LABELS_OPTION, SelfcheckItem, parse_selfcheck_items

MAX_STEPS = 10
_RISE = 40.0
"""Gesamter Versatz der obersten Stufe nach rechts in Prozent der Breite."""


def parse(content) -> tuple[list[SelfcheckItem], list[ParseIssue]]:
    """Die Stufen in Quellreihenfolge (einfachste zuerst); mehr als `MAX_STEPS` ist `LL002`."""
    items = parse_selfcheck_items(content)
    if len(items) > MAX_STEPS:
        return items[:MAX_STEPS], [ParseIssue("LL002", "error", 1, f"Höchstens {MAX_STEPS} Stufen passen auf eine Lernleiter.")]
    return items, []


def _inline(md, text: str) -> str:
    """Markdown einer Zeile ohne umschließenden Absatz."""
    html = convert_markdown_with_math(md, text).strip()
    if html.startswith("<p>") and html.endswith("</p>") and html.count("<p>") == 1:
        return html[3:-4]
    return html


def _rung_html(md, index: int, count: int, item: SelfcheckItem, refs: str) -> str:
    """Eine Stufe: Nummer, Kästchen, Aussage mit Erklärung, rechts die Aufgabennummern (`→ 2, 4b`)."""
    offset = _RISE * index / (count - 1) if count > 1 else 0.0
    hint = f"<div class='ladder-hint'>{_inline(md, item.explanation)}</div>" if item.explanation else ""
    ref_html = f"<span class='ladder-refs'>→ {escape(refs)}</span>" if refs else ""
    return (
        f"<li class='ladder-rung' style='margin-left: {offset:.1f}%'>"
        f"<span class='ladder-number'>{index + 1}</span><span class='ladder-check'></span>"
        f"<div class='ladder-text'>{_inline(md, item.statement)}{hint}</div>{ref_html}</li>"
    )


def render(options, content, include_solutions=False) -> str:
    """Setzt die Leiter von oben (anspruchsvollste Stufe) nach unten.

    `include_solutions` ändert nichts: Eine Lernleiter hat keine Lösung.
    """
    del include_solutions
    options = options or {}
    items, _issues = parse(content)
    labels = tuple(options.get(TASK_REF_LABELS_OPTION) or ())
    md = _new_markdown_converter()
    rungs = [
        _rung_html(md, index, len(items), item, labels[index] if index < len(labels) else "")
        for index, item in enumerate(items)
    ]
    goal = str(options.get("goal") or "").strip()
    goal_html = f"<div class='ladder-goal' style='margin-left: {_RISE:.1f}%'>{_inline(md, goal)}</div>" if goal else ""
    style = f" style='{width_style(options)}'" if width_style(options) else ""
    return f"<div class='diagram diagram-learningladder'{style}>{goal_html}<ol class='ladder'>{''.join(reversed(rungs))}</ol></div>"

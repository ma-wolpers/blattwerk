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
from .markdown_factory import unwrap_single_paragraph
from .selfcheck_items import TASK_REF_LABELS_OPTION, SelfcheckItem, parse_selfcheck_items

MAX_STEPS = 10
_RISE = 40.0
"""Gesamter Versatz der obersten Stufe nach rechts in Prozent der Breite."""


def parse(content) -> tuple[list[SelfcheckItem], list[ParseIssue]]:
    """Liest die Stufen in Quellreihenfolge, die einfachste zuerst (unten auf der Leiter).

    Die Zeilen haben dieselbe Form wie beim `:::selfcheck` (Aussage, Erklärung nach `|`,
    Aufgabenverweis `-> id`), darum derselbe Parser.

    Args:
        content: Blockinhalt.

    Returns:
        ``(stufen, issues)``; mehr als `MAX_STEPS` ergibt `LL002` (Fehler).
    """
    items = parse_selfcheck_items(content)
    if len(items) > MAX_STEPS:
        return items[:MAX_STEPS], [ParseIssue("LL002", "error", 1, f"Höchstens {MAX_STEPS} Stufen passen auf eine Lernleiter.")]
    return items, []


def _inline(md, text: str) -> str:
    """Markdown einer Zeile als Inline-HTML, mit Formelschutz.

    Args:
        md: Markdown-Konverter.
        text: Zeilentext.
    """
    return unwrap_single_paragraph(convert_markdown_with_math(md, text))


def _rung_html(md, index: int, count: int, item: SelfcheckItem, refs: str) -> str:
    """HTML einer Stufe: Nummer, Kästchen, Aussage mit Erklärung, rechts die Aufgabennummern.

    Jede Stufe rückt etwas weiter nach rechts ein, damit die Liste als ansteigende Leiter
    erscheint.

    Args:
        md: Markdown-Konverter.
        index: Position von unten, 0-basiert.
        count: Zahl der Stufen.
        item: Stufe.
        refs: Aufgabennummern, etwa ``2, 4b``, oder leer.
    """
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

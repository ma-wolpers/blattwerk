"""`:::fishbone`: Fischgräten-Diagramm (Ishikawa) für Ursachen einer Wirkung.

Syntax: `effect="Pflanze wächst schlecht"` steht im Kopf rechts. Eine Zeile ohne Einrückung
ist eine Kategorie (Gräte), eingerückte Zeilen darunter sind ihre Ursachen. Die Gräten
stehen abwechselnd oben und unten am Rückgrat, die erste oben links. Eine Kategorie ohne
Ursachen ist Schreibraum. `%` macht eine Ursache, Kategorie oder (`effect="%{…}"`) die
Wirkung im Arbeitsblatt zur Lücke.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .diagram_conceptmap import box_size
from .diagram_svg import LINE_HEIGHT, Canvas
from .diagram_text import Cell, ParseIssue, iter_source_lines, make_cell

MAX_CATEGORIES = 8
_WIDTH = 640.0
_SLANT = 0.55
"""Waagerechter Versatz der Grätenspitze je Einheit Höhe (nach links)."""
_CAUSE_STEP = 1.6 * LINE_HEIGHT
_MIN_CAUSES = 2
"""So viele Ursachen hat jede Gräte mindestens Platz (Schreibraum)."""


@dataclass
class Category:
    """Eine Gräte mit ihren Ursachen."""

    cell: Cell
    causes: list[Cell] = field(default_factory=list)


def parse(content) -> tuple[list[Category], list[ParseIssue]]:
    """Kategorien und Ursachen nach Einrückung.

    `FB002` (Fehler): Ursache vor der ersten Kategorie. `FB003` (Fehler): mehr als
    `MAX_CATEGORIES` Kategorien.
    """
    categories: list[Category] = []
    issues: list[ParseIssue] = []
    sources = list(iter_source_lines(content))
    base = min((source.width for source in sources), default=0)
    for source in sources:
        cell = make_cell(source.text, source.show)
        if source.width > base:
            if not categories:
                issues.append(ParseIssue("FB002", "error", source.number, "Eine eingerückte Ursache braucht eine Kategorie darüber."))
                continue
            categories[-1].causes.append(cell)
        elif len(categories) == MAX_CATEGORIES:
            issues.append(ParseIssue("FB003", "error", source.number, f"Höchstens {MAX_CATEGORIES} Kategorien passen an eine Fischgräte."))
            break
        else:
            categories.append(Category(cell))
    return categories, issues


def check(collect, options, _model) -> None:
    """Warnt mit `FB004`, wenn die Wirkung `effect` fehlt; sie steht im Kopf der Fischgräte.

    Args:
        collect: Diagnose-Sammler.
        options: Blockoptionen.
        _model: Kategorien (ungenutzt).
    """
    if not str((options or {}).get("effect") or "").strip():
        collect.add("FB004", "Die Wirkung fehlt: `effect=\"…\"` steht im Kopf der Fischgräte.", anchor="FB004")


def render(options, content, include_solutions=False) -> str:
    """Zeichnet Rückgrat, Kopf mit der Wirkung, Gräten mit Kategorien und Ursachen.

    Gräten wechseln oben und unten; alle sind gleich lang, nach der Kategorie mit den meisten
    Ursachen (mindestens `_MIN_CAUSES` Plätze, damit Schreibraum für eigene Ursachen
    bleibt). Ursachen stehen rechtsbündig vor der Gräte, damit die Gräte keine Wörter
    kreuzt.

    Args:
        options: Blockoptionen (`effect`, `width`).
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML; leer bei leerem Block.
    """
    categories, _issues = parse(content)
    if not categories:
        return ""
    effect = make_cell(str((options or {}).get("effect") or "").strip())
    head_w, head_h = box_size(effect.text or "Wirkung")
    head_w = max(head_w, 110.0)
    most = max(_MIN_CAUSES, *(len(category.causes) for category in categories))
    bone = (most + 1) * _CAUSE_STEP
    label_h = box_size("X")[1]
    spine_y = label_h + bone + 6
    height = 2 * spine_y
    columns = math.ceil(len(categories) / 2)
    spine_right = _WIDTH - head_w - 4
    spine_left = 8.0
    step = (spine_right - spine_left - bone * _SLANT) / columns
    canvas = Canvas(include_solutions)
    canvas.line(spine_left, spine_y, spine_right, spine_y, css="diagram-accent")
    canvas.arrow((spine_right, spine_y), (spine_left, spine_y), "solid")
    canvas.rect(_WIDTH - head_w / 2 - 2, spine_y, head_w, max(head_h, 2 * LINE_HEIGHT), radius=6.0, css="diagram-tone-3")
    canvas.label(effect, _WIDTH - head_w / 2 - 2, spine_y, head_w - 10, max(head_h, 2 * LINE_HEIGHT), wrap=True, weight="bold")
    for index, category in enumerate(categories):
        up = index % 2 == 0
        base_x = spine_left + bone * _SLANT + (index // 2 + 1) * step - 8
        direction = -1 if up else 1
        tip = (base_x - bone * _SLANT, spine_y + direction * bone)
        canvas.line(base_x, spine_y, *tip)
        label_y = tip[1] + direction * label_h / 2
        canvas.rect(tip[0], label_y, step - 10, label_h, radius=4.0, css="diagram-tone-1")
        canvas.label(category.cell, tip[0], label_y, step - 16, label_h, weight="bold")
        for number, cause in enumerate(category.causes, start=1):
            share = number / (most + 1)
            x = tip[0] + (base_x - tip[0]) * share
            y = tip[1] + (spine_y - tip[1]) * share
            length = step * 0.8
            canvas.line(x - length, y, x, y)
            # Rechtsbündig mit Abstand zur Gräte, sonst kreuzt sie das letzte Wort.
            canvas.label(cause, x - length / 2 - 8, y - LINE_HEIGHT / 2 - 1, length - 12, LINE_HEIGHT, align="right")
    return canvas.finish("fishbone", options, _WIDTH, height)

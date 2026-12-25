"""Prüfungen der Sektion `construction` in `:::geometry` und unbekannter Geometry-Sektionen.

Die Auswertung ist dieselbe wie beim Zeichnen (`evaluate_construction`); ihre Meldungen
`GK001`-`GK009`/`GK012` tragen Zeilen der Konstruktion und werden hier in Zeilen des Blocks
umgerechnet (Lage des YAML-Literals). Dazu kommen die Prüfungen, die Optionen brauchen:
`GK010` (Punkt außerhalb der Fläche, mit `resolve_geometry_frame` wie im Renderer) und
`GK011` (ungleiche Schritte verzerren Kreise und Winkel). `AN059` meldet Sektionen, die der
Renderer nicht kennt (die Liste kommt aus `_SECTION_RENDERERS`, damit beide nie
auseinanderlaufen).
"""

from __future__ import annotations

import yaml

from .answer_grid_frame import resolve_coordinate_system, resolve_geometry_frame
from .answer_grid_primitives import _SECTION_RENDERERS
from .construction_eval import evaluate_construction
from .construction_objects import GAngle, GCircle, GPoint
from .diagram_text import ParseIssue

CONSTRUCTION_SECTION = "construction"


def construction_line_offset(content: str) -> int | None:
    """Abstand zwischen Zeile 1 der Konstruktion und Zeile 1 des Blocks.

    Bei ``construction: |`` beginnt der Text eine Zeile unter dem Schlüssel, bei einem
    einzeiligen Wert in derselben Zeile.

    Args:
        content: Rohinhalt des Blocks (YAML).

    Returns:
        Den Abstand oder ``None``, wenn die Sektion fehlt oder das YAML nicht lesbar ist.

    Example:
        >>> construction_line_offset("points: []\\nconstruction: |\\n  A = (1, 1)\\n")
        2
    """
    try:
        root = yaml.compose(content or "")
    except yaml.YAMLError:
        return None
    if not isinstance(root, yaml.MappingNode):
        return None
    for key, value in root.value:
        if getattr(key, "value", None) == CONSTRUCTION_SECTION:
            return value.start_mark.line + (1 if getattr(value, "style", None) in ("|", ">") else 0)
    return None


def check_geometry_sections(collect, payload: dict) -> None:
    """Meldet Sektionen, die der Renderer nicht kennt (`AN059`, Warnung); sie würden still fehlen.

    Args:
        collect: Diagnose-Sammler des Blocks.
        payload: Gelesenes YAML des Blocks.
    """
    known = sorted(_SECTION_RENDERERS)
    for section in payload:
        if section not in _SECTION_RENDERERS:
            collect.add("AN059", f"Die Sektion `{section}` gibt es nicht; sie wird nicht gezeichnet. Bekannt sind: {', '.join(known)}.", anchor=f"AN059:{section}")


def check_construction(collect, options, payload: dict, content: str) -> None:
    """Prüft die Sektion `construction`.

    Args:
        collect: Diagnose-Sammler des Blocks.
        options: Blockoptionen (Fläche, Achse, Schritte).
        payload: Gelesenes YAML des Blocks.
        content: Rohinhalt (für die Zeilen).
    """
    raw = payload.get(CONSTRUCTION_SECTION)
    if raw is None:
        return
    offset = construction_line_offset(content) or 0
    if not isinstance(raw, str):
        collect.add_issue(ParseIssue("GK001", "error", offset + 1, "`construction` erwartet Text: `construction: |` und darunter eine Anweisung je Zeile."))
        return
    result = evaluate_construction(raw)
    for issue in result.issues:
        collect.add_issue(ParseIssue(issue.code, issue.severity, issue.line + offset, issue.message))
    coord_system = resolve_coordinate_system(options)
    if coord_system is None:
        return
    frame = resolve_geometry_frame(options)
    for built in result.objects:
        if not isinstance(built.value, GPoint) or built.style.hidden:
            continue
        grid = coord_system.point(*built.value.xy)
        if frame.is_in_main_area(*grid):
            continue
        where = "im Randbereich und damit außerhalb der Fläche" if frame.is_visible(*grid) else "außerhalb der Fläche und wird nicht gezeichnet"
        name = f"`{built.name}`" if built.name else "Ein Punkt"
        collect.add_issue(ParseIssue("GK010", "warning", built.line + offset, f"{name} liegt {where}."))
    distorted = coord_system.axis_active and abs(coord_system.step_x - coord_system.step_y) > 1e-12
    if distorted and any(isinstance(built.value, (GCircle, GAngle)) for built in result.objects):
        collect.add("GK011", "`step_x` und `step_y` sind verschieden: Kreise werden zu Ellipsen und Winkel verzerrt gezeichnet (die berechneten Maße stimmen).")

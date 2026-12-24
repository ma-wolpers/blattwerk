"""`:::solid`: Körpernetze und Schrägbilder, maßstabsgetreu wie `grid`/`geometry`.

Syntax: eine Zeile je Körper.

* `würfel 3`
* `quader 4 x 3 x 2` (Länge x Breite x Höhe, auch `×`)
* `prisma dreieck 3 4 5 h=6` (Dreiecksseiten, `h` = Körperhöhe)
* `zylinder r=2 h=5`

`view=both` (Standard) zeichnet Netz und Schrägbild, `net` nur das Netz, `oblique` nur das
Schrägbild (Kavalierperspektive, verdeckte Kanten gestrichelt). `scale=1cm` ist die Länge
einer Maßeinheit; damit sind Maße auf dem Papier echte Zentimeter. `unit=cm` steht an den
Maßen. `%` am Zeilenanfang macht die Maße im Arbeitsblatt zu Lücken (messen lassen).
Passt eine Zeichnung nicht in die Satzbreite, wird sie verkleinert und ist nicht mehr
maßstabsgetreu (Warnung `SO004`).

GRENZE: keine Pyramiden und Kegel (nicht gewünscht).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

from ..styles.css_length import css_length_to_cm
from .diagram_numbers import format_number, parse_number
from .diagram_solid_geometry import (
    LABEL_ROOM,
    SIDE_ROOM,
    Drawing,
    cuboid_net,
    cuboid_oblique,
    cylinder_net,
    cylinder_oblique,
    prism_net,
    prism_oblique,
)
from .diagram_svg import Canvas
from .diagram_text import ParseIssue, iter_source_lines, catalog_choice, make_cell

PX_PER_CM = 96 / 2.54
"""CSS-Pixel je Zentimeter; im Druck sind CSS-Pixel absolute Längen."""
PAGE_CM = 17.0
"""Satzbreite, bis zu der eine Zeichnung maßstabsgetreu bleibt."""
_NUMBER = r"(\d+(?:[.,]\d+)?)"
_PATTERNS = (
    ("cube", re.compile(rf"^w(?:ü|ue)rfel\s+{_NUMBER}$", re.IGNORECASE)),
    ("cuboid", re.compile(rf"^quader\s+{_NUMBER}\s*[x×*]\s*{_NUMBER}\s*[x×*]\s*{_NUMBER}$", re.IGNORECASE)),
    ("prism", re.compile(rf"^prisma\s+dreieck\s+{_NUMBER}\s+{_NUMBER}\s+{_NUMBER}\s+h\s*=\s*{_NUMBER}$", re.IGNORECASE)),
    ("cylinder", re.compile(rf"^zylinder\s+r\s*=\s*{_NUMBER}\s+h\s*=\s*{_NUMBER}$", re.IGNORECASE)),
)


@dataclass(frozen=True)
class Solid:
    """Ein Körper: Art, Maße in Maßeinheiten, Quellzeile, Maße verborgen."""

    kind: str
    sizes: tuple[Fraction, ...]
    line: int
    hidden: bool


def parse(content) -> tuple[list[Solid], list[ParseIssue]]:
    """Liest die Körper aus den Blockzeilen.

    Ein Würfel wird zum Quader mit drei gleichen Maßen, damit Netz und Schrägbild nur eine
    Rechnung brauchen. Ein Prisma, dessen Seiten kein Dreieck ergeben, wird abgelehnt, weil
    sich weder Netz noch Schrägbild zeichnen ließe. `%` am Zeilenanfang verbirgt die Maße.

    Args:
        content: Blockinhalt.

    Returns:
        ``(körper, issues)``; `SO002` für unlesbare Zeilen oder Maße ≤ 0, `SO003` für ein
        unmögliches Dreieck (beides Fehler, die Zeile fällt weg).
    """
    solids: list[Solid] = []
    issues: list[ParseIssue] = []
    for source in iter_source_lines(content):
        text = source.text.strip()
        found = next(((kind, match) for kind, pattern in _PATTERNS if (match := pattern.match(text))), None)
        sizes = tuple(parse_number(group) for group in found[1].groups()) if found else ()
        if not found or not all(sizes) or any(size <= 0 for size in sizes):
            issues.append(ParseIssue("SO002", "error", source.number, "Erwartet `würfel 3`, `quader 4 x 3 x 2`, `prisma dreieck 3 4 5 h=6` oder `zylinder r=2 h=5` (Maße größer als 0)."))
            continue
        kind = found[0]
        if kind == "cube":
            kind, sizes = "cuboid", sizes * 3
        if kind == "prism" and 2 * max(sizes[:3]) >= sum(sizes[:3]):
            issues.append(ParseIssue("SO003", "error", source.number, "Aus diesen drei Seiten lässt sich kein Dreieck bilden; die längste muss kürzer sein als die beiden anderen zusammen."))
            continue
        solids.append(Solid(kind, sizes, source.number, source.show == "solution"))
    return solids, issues


def _unit_px(options) -> float:
    """Zeichen-Einheiten (CSS-Pixel) je Maßeinheit.

    `scale` ist die gedruckte Länge einer Maßeinheit; mit dem Standard `1cm` sind die Maße
    also echte Zentimeter auf dem Blatt.

    Args:
        options: Blockoptionen.
    """
    return (css_length_to_cm((options or {}).get("scale")) or 1.0) * PX_PER_CM


def _cells(solid: Solid, unit: str) -> list:
    """Maßbeschriftungen eines Körpers in der Reihenfolge seiner Maße.

    Beim Zylinder `r =`/`h =`, beim Prisma `h =` vor der Körperhöhe, sonst nur Zahl und
    Einheit. Bei verborgenen Maßen ist jede Beschriftung eine Lücke, die nur die Lösung zeigt.

    Args:
        solid: Körper.
        unit: Einheit aus `unit=` (Standard `cm`).
    """
    prefixes = ("r = ", "h = ") if solid.kind == "cylinder" else ("",) * len(solid.sizes)
    if solid.kind == "prism":
        prefixes = ("", "", "", "h = ")
    texts = [f"{prefix}{format_number(size)} {unit}".strip() for prefix, size in zip(prefixes, solid.sizes)]
    return [make_cell(f"%{{{text}}}" if solid.hidden else text) for text in texts]


def drawings(options, solids: list[Solid]) -> list[Drawing]:
    """Alle Zeichnungen des Blocks in Reihenfolge: je Körper das Netz, dann das Schrägbild.

    `view` wählt aus, was gezeichnet wird. Die Maße werden hier einmal in Zeichen-Einheiten
    umgerechnet; die Geometrie in `diagram_solid_geometry` kennt keine Maßeinheiten.

    Args:
        options: Blockoptionen (`view`, `scale`, `unit`).
        solids: Körper aus `parse`.
    """
    view = catalog_choice(options, "solid", "view")
    unit_px = _unit_px(options)
    unit = str((options or {}).get("unit") or "cm").strip()
    result: list[Drawing] = []
    for solid in solids:
        sizes = [float(size) * unit_px for size in solid.sizes]
        cells = _cells(solid, unit)
        builders = {
            "cuboid": (cuboid_net, cuboid_oblique),
            "prism": (prism_net, prism_oblique),
            "cylinder": (cylinder_net, cylinder_oblique),
        }[solid.kind]
        if view in ("both", "net"):
            result.append(builders[0](*sizes, cells))
        if view in ("both", "oblique"):
            result.append(builders[1](*sizes, cells))
    return result


def check(collect, options, solids: list[Solid]) -> None:
    """Warnt mit `SO004`, wenn eine Zeichnung samt Seitenrand breiter als die Satzbreite ist.

    Dann verkleinert der Browser sie, und die Maße stimmen auf dem Papier nicht mehr.

    Args:
        collect: Diagnose-Sammler des Validators.
        options: Blockoptionen.
        solids: Körper aus `parse`.
    """
    limit = PAGE_CM * PX_PER_CM
    if any(drawing.width + 2 * SIDE_ROOM > limit for drawing in drawings(options, solids)):
        collect.add("SO004", f"Eine Zeichnung ist breiter als {PAGE_CM:g} cm und wird verkleinert, ist also nicht mehr maßstabsgetreu. Wähle ein kleineres `scale` oder kleinere Maße.", anchor="SO004")


def _rows(options, solids: list[Solid]) -> list[list[Drawing]]:
    """Verteilt die Zeichnungen auf Zeilen, die in die Satzbreite passen.

    Eine Zeichnung, die allein schon zu breit ist, bekommt eine eigene Zeile (dazu warnt
    `check`).

    Args:
        options: Blockoptionen.
        solids: Körper aus `parse`.
    """
    limit = PAGE_CM * PX_PER_CM
    rows: list[list[Drawing]] = [[]]
    used = 0.0
    for drawing in drawings(options, solids):
        box = drawing.width + 2 * SIDE_ROOM
        if rows[-1] and used + box > limit:
            rows.append([])
            used = 0.0
        rows[-1].append(drawing)
        used += box
    return rows


def render(options, content, include_solutions=False) -> str:
    """Rendert den Block: je Zeile ein eigenes SVG.

    Getrennte SVGs, damit der Seitenumbruch zwischen zwei Zeilen fallen kann; ein einziges
    hohes SVG rutschte sonst ganz auf die nächste Seite und ließ eine fast leere zurück.

    Args:
        options: Blockoptionen.
        content: Blockinhalt.
        include_solutions: Lösungsfassung (verborgene Maße sichtbar).

    Returns:
        HTML; leer, wenn kein Körper lesbar ist.
    """
    solids, _issues = parse(content)
    if not solids:
        return ""
    parts = []
    for row in _rows(options, solids):
        canvas = Canvas(include_solutions)
        x, height = 0.0, max(drawing.height for drawing in row) + 2 * LABEL_ROOM
        for drawing in row:
            drawing.draw(canvas, x + SIDE_ROOM, LABEL_ROOM)
            x += drawing.width + 2 * SIDE_ROOM
        parts.append(canvas.finish("solid", options, x, height))
    return "".join(parts)

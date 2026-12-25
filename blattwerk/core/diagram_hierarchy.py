"""`:::hierarchy`: Organigramm, Stammbaum oder Taxonomie von oben nach unten.

Syntax: eine Zeile je Kasten, Einrückung macht ihn zum Kind der Zeile darüber; genau eine
Zeile steht ganz links (die Wurzel). `Anna + Bernd` setzt ein Paar: zwei Kästen mit einer
Verbindungslinie, die Kinder hängen an der Mitte dieser Linie (Stammbaum). `%` macht einen
Kasten im Arbeitsblatt zur Lücke. Verbunden wird rechtwinklig wie im Organigramm.

GRENZE: Jeder Kasten hat genau einen Elternkasten; eine Person, die aus zwei Zweigen
stammt (Paar aus zwei gezeichneten Familien), lässt sich nicht doppelt verbinden.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .diagram_conceptmap import box_size
from .diagram_layout_tree import tree_layout
from .diagram_svg import LINE_HEIGHT, Canvas
from .diagram_text import Cell, ParseIssue, iter_source_lines, make_cell

PAIR_SEPARATOR = " + "
_PAIR_GAP = 18.0
_GAP_MAJOR = 2.6 * LINE_HEIGHT


@dataclass
class Node:
    """Ein Kasten oder ein Paar (`members` mit zwei Zellen) und seine Kinder (Schlüssel)."""

    key: str
    members: list[Cell]
    children: list[str] = field(default_factory=list)


def parse(content) -> tuple[dict[str, Node], list[ParseIssue]]:
    """Knoten nach Einrückung; Wurzel ist der erste Schlüssel.

    `HI002` (Fehler): eingerückte Zeile ohne Zeile darüber, die weniger eingerückt ist.
    `HI003` (Fehler): eine weitere Zeile ganz links (zweite Wurzel).
    """
    nodes: dict[str, Node] = {}
    issues: list[ParseIssue] = []
    sources = list(iter_source_lines(content))
    base = min((source.width for source in sources), default=0)
    stack: list[tuple[int, str]] = []
    for source in sources:
        parts = [part.strip() for part in source.text.split(PAIR_SEPARATOR) if part.strip()][:2]
        node = Node(f"n{source.number}", [make_cell(part, source.show) for part in parts])
        while stack and stack[-1][0] >= source.width:
            stack.pop()
        if stack:
            nodes[stack[-1][1]].children.append(node.key)
        elif source.width > base:
            issues.append(ParseIssue("HI002", "error", source.number, "Eingerückte Zeile ohne Kasten darüber."))
            continue
        elif nodes:
            issues.append(ParseIssue("HI003", "error", source.number, "Nur eine Zeile darf ganz links stehen; alle anderen hängen eingerückt darunter."))
            continue
        nodes[node.key] = node
        stack.append((source.width, node.key))
    return nodes, issues


def _member_sizes(node: Node) -> list[tuple[float, float]]:
    """Kastengrößen der Mitglieder eines Knotens; ein Paar bekommt die gleiche Höhe.

    Gleiche Höhe hält die Verbindungslinie des Paars waagerecht.

    Args:
        node: Knoten mit einem oder zwei Mitgliedern.
    """
    sizes = [box_size(cell.text) for cell in node.members]
    height = max(size[1] for size in sizes)
    return [(width, height) for width, _height in sizes]


def _size(node: Node) -> tuple[float, float]:
    """Gesamtgröße eines Knotens für das Baumlayout (Paar: beide Kästen plus Lücke).

    Args:
        node: Knoten.
    """
    sizes = _member_sizes(node)
    return sum(width for width, _height in sizes) + _PAIR_GAP * (len(sizes) - 1), sizes[0][1]


def _draw_node(canvas: Canvas, node: Node, cx: float, cy: float) -> None:
    """Zeichnet einen Kasten oder ein Paar aus zwei Kästen mit Verbindungslinie.

    Args:
        canvas: Zeichenfläche.
        node: Knoten.
        cx: Mittelpunkt x des ganzen Knotens.
        cy: Mittelpunkt y.
    """
    sizes = _member_sizes(node)
    left = cx - _size(node)[0] / 2
    for index, (cell, (width, height)) in enumerate(zip(node.members, sizes)):
        center = left + width / 2
        canvas.rect(center, cy, width, height, radius=4.0, css="diagram-tone-3")
        canvas.label(cell, center, cy, width - 8, height, wrap=True)
        if index == 0 and len(sizes) == 2:
            canvas.line(left + width, cy, left + width + _PAIR_GAP, cy)
        left += width + _PAIR_GAP


def render(options, content, include_solutions=False) -> str:
    """Rendert den Baum von oben nach unten mit rechtwinkligen Verbindungen.

    Je Elternknoten führt eine Linie zu einem Querbalken auf halber Höhe, von dort je eine
    Linie zu den Kindern. Bei einem Paar beginnt sie an der Mitte der Paarlinie wie im
    Stammbaum.

    Args:
        options: Blockoptionen.
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML; leer bei leerem Block.
    """
    nodes, _issues = parse(content)
    if not nodes:
        return ""
    sizes = {key: _size(node) for key, node in nodes.items()}
    layout = tree_layout(sizes, {key: node.children for key, node in nodes.items()}, next(iter(nodes)), gap_major=_GAP_MAJOR, gap_minor=24.0, margin=8.0)
    canvas = Canvas(include_solutions)
    for key, node in nodes.items():
        if not node.children:
            continue
        px, py = layout.centers[key]
        # Paar: Die Linie geht von der Mitte der Verbindungslinie aus, sonst vom unteren Rand.
        start = py if len(node.members) == 2 else py + sizes[key][1] / 2
        tops = [layout.centers[child][1] - sizes[child][1] / 2 for child in node.children]
        bar = (py + sizes[key][1] / 2 + min(tops)) / 2
        canvas.line(px, start, px, bar)
        xs = [layout.centers[child][0] for child in node.children]
        if len(xs) > 1 or xs[0] != px:
            canvas.line(min(xs + [px]), bar, max(xs + [px]), bar)
        for child in node.children:
            cx, cy = layout.centers[child]
            canvas.line(cx, bar, cx, cy - sizes[child][1] / 2)
    for key, node in nodes.items():
        _draw_node(canvas, node, *layout.centers[key])
    return canvas.finish("hierarchy", options, layout.width, layout.height)

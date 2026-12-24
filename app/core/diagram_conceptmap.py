"""`:::conceptmap`: Begriffsnetz, Begriffe in Kästen mit beschrifteten Verbindungen.

Syntax wie `:::graph` (gemeinsam: `diagram_edges`, `GraphModel.add_edge_line`):
`Pflanze -> Sauerstoff: produziert` (gerichtet), `Sonne - Pflanze: Licht` (ungerichtet),
eine Zeile mit nur einem Begriff ist ein Kasten ohne Verbindung. Anders als die Mindmap
ist das Netz nicht auf eine Hierarchie beschränkt. `%{…}` in der Beschriftung macht sie zur
Lücke, `%` am Zeilenanfang die ganze Zeile (Begriffe, die erst hier vorkommen, und
Beschriftung). Angeordnet wird in Ebenen von oben nach unten, der erste Begriff oben.
"""

from __future__ import annotations

from .diagram_edges import DIRECTED_OR_UNDIRECTED, parse_edge_line
from .diagram_graph_edges import DrawnEdge, draw_edge
from .diagram_graph_model import GraphModel
from .diagram_layout import layered_layout
from .diagram_layout_tree import circle_layout
from .diagram_route import Box, box_exit, curve_points, rects_overlap, segment_hits_rect
from .diagram_svg import LINE_HEIGHT, Canvas, balanced_lines, text_width
from .diagram_text import ParseIssue, iter_source_lines

_MAX_TEXT = 150.0
"""Höchste Textbreite in einem Kasten; längere Begriffe brechen um."""
_PAD = 10.0
_BENDS = (0.0, 30.0, -30.0, 60.0, -60.0, 95.0, -95.0, 140.0, -140.0)
"""Ausbuchtungen, die nacheinander probiert werden, bis eine Kante keinen fremden Kasten trifft."""
_LABEL_AT = (0.42, 0.3, 0.55, 0.2, 0.68)
"""Lagen der Beschriftung auf der Linie, erste zuerst: etwas näher am Ausgangsbegriff, weil
zusammenlaufende Kanten dort weiter auseinander liegen; die übrigen, falls sie eine frühere trifft."""


def parse(content) -> tuple[GraphModel, list[ParseIssue]]:
    """Liest Begriffe und beschriftete Verbindungen.

    `A -> B: Text` ist gerichtet, `A - B: Text` ungerichtet, eine Zeile ohne Operator ein
    einzelner Begriff. Eine Zeile mit Doppelpunkt, aber ohne Verbindung, ist vermutlich eine
    Verbindung mit Tippfehler und wird gemeldet statt als Begriff `A: Text` gezeichnet.

    Args:
        content: Blockinhalt.

    Returns:
        ``(modell, issues)``; `CM002` für solche Zeilen (Fehler).
    """
    model = GraphModel()
    issues: list[ParseIssue] = []
    for source in iter_source_lines(content):
        edge = parse_edge_line(source.text, DIRECTED_OR_UNDIRECTED)
        if edge is not None:
            model.add_edge_line(edge, source.number, source.show)
        elif ":" in source.text:
            issues.append(ParseIssue("CM002", "error", source.number, "Erwartet `Begriff -> Begriff: Beschriftung`, `Begriff - Begriff: …` oder einen einzelnen Begriff."))
        else:
            model.add_node(source.text.strip(), source.show)
    return model, issues


def check(collect, _options, model: GraphModel) -> None:
    """Warnt bei Verbindungen ohne Beschriftung (`CM003`) und doppelten Verbindungen (`CM004`).

    Im Begriffsnetz trägt die Beschriftung die Aussage; ohne sie ist es eine Mindmap.
    Ungerichtete Verbindungen gelten in beiden Richtungen als dieselbe.

    Args:
        collect: Diagnose-Sammler.
        _options: Blockoptionen (ungenutzt).
        model: Modell aus `parse`.
    """
    seen = set()
    for edge in model.edges:
        if edge.label is None:
            collect.add("CM003", f"Die Verbindung `{edge.source}`–`{edge.target}` hat keine Beschriftung; im Begriffsnetz sagt sie, wie die Begriffe zusammenhängen.", anchor=f"CM003:{edge.line}")
        key = (edge.source, edge.target) if edge.directed else frozenset((edge.source, edge.target))
        if key in seen:
            collect.add("CM004", f"Die Verbindung `{edge.source}`–`{edge.target}` steht doppelt.", anchor=f"CM004:{edge.line}")
        seen.add(key)


def box_size(text: str) -> tuple[float, float]:
    """Kastengröße für einen Begriff: Text ab `_MAX_TEXT` ausgewogen umbrochen, plus Polster.

    Args:
        text: Begriff.

    Returns:
        ``(breite, höhe)``; mindestens 40 Einheiten breit, damit kurze Begriffe lesbar bleiben.
    """
    lines = balanced_lines(text, _MAX_TEXT)
    width = max(text_width(line) for line in lines) if lines else 0.0
    return max(width, 40.0) + 2 * _PAD, len(lines or [""]) * LINE_HEIGHT + _PAD


def _clear(start, end, bend: float, others) -> bool:
    """Ob die gerade oder gebogene Linie zwischen zwei Mittelpunkten keinen der Kästen trifft.

    Die Kurve wird in zwölf Strecken angenähert; das reicht bei Kastengrößen weit über dem
    Kurvenradius.

    Args:
        start: Mittelpunkt des Anfangskastens.
        end: Mittelpunkt des Endkastens.
        bend: Ausbuchtung (0 = gerade).
        others: Kästen, die nicht getroffen werden dürfen.
    """
    control = curve_points(start, end, bend)[0] if bend else None
    points = [DrawnEdge(start, end, start, start, control).point(step / 12) for step in range(13)]
    return not any(segment_hits_rect(segment, (box.cx, box.cy, box.width, box.height), pad=4.0) for segment in zip(points, points[1:]) for box in others)


def _choose_bend(first: Box, second: Box, boxes, reverse: bool) -> float:
    """Kleinste Ausbuchtung aus `_BENDS`, bei der die Kante keinen fremden Kasten trifft.

    Gegenkanten (`A -> B` und `B -> A`) biegen immer, und zwar nur positiv: Weil die
    Richtung umgekehrt ist, landen beide so auf verschiedenen Seiten. Trifft jede
    Ausbuchtung etwas, bleibt die erste.

    Args:
        first: Anfangskasten.
        second: Endkasten.
        boxes: Alle Kästen.
        reverse: Ob es die Gegenkante gibt.
    """
    others = [box for box in boxes if box is not first and box is not second]
    start, end = (first.cx, first.cy), (second.cx, second.cy)
    candidates = [bend for bend in _BENDS if bend > 0] if reverse else _BENDS
    return next((bend for bend in candidates if _clear(start, end, bend, others)), candidates[0])


def _draw_labels(canvas: Canvas, labels, boxes) -> None:
    """Beschriftungen nach allen Linien, auf Papiergrund mitten auf der Linie.

    Jede nimmt die erste Lage aus `_LABEL_AT` mit den wenigsten Treffern auf frühere
    Beschriftungen und Kästen (ein Kasten zählt doppelt, er verdeckt einen Begriff).
    """
    placed: list[tuple[float, float, float, float]] = []
    blocked = [(box.cx, box.cy, box.width, box.height) for box in boxes]
    for label, drawn in labels:
        width = text_width(label.text) * 1.1 + 12
        spots = [(*drawn.point(share), width, LINE_HEIGHT) for share in _LABEL_AT]
        rect = min(spots, key=lambda spot: sum(rects_overlap(spot, other, pad=2.0) for other in placed) + 2 * sum(rects_overlap(spot, box) for box in blocked))
        placed.append(rect)
        canvas.rect(*rect, css="diagram-knockout")
        canvas.label(label, rect[0], rect[1], width)


def draw_boxed_graph(name: str, options, model: GraphModel, include_solutions: bool, *, circle: bool = False, signs=None, decorate=None) -> str:
    """Zeichnet Kästen und Kanten; gemeinsam mit `causalloop`.

    Args:
        name: Blockname für die SVG-Klasse.
        options: Blockoptionen (Breite).
        model: Begriffe und Kanten.
        include_solutions: Lösungsfassung.
        circle: Kästen auf einem Kreis statt in Ebenen von oben nach unten.
        signs: Optional ``callable(canvas, edge, drawn)`` je Kante, etwa für ein Zeichen an der
            Spitze; dann entfallen die Beschriftungen in der Linienmitte.
        decorate: Optional ``callable(canvas, boxes)`` vor den Kästen, etwa für Schleifenmarken.
    """
    sizes = {node: box_size(cell.text) for node, cell in model.nodes.items()}
    edges = [(edge.source, edge.target) for edge in model.edges if edge.source != edge.target]
    if circle:
        layout = circle_layout(sizes, margin=24.0, gap=150.0)
    else:
        layout = layered_layout(sizes, edges, gap_major=5.0 * LINE_HEIGHT, gap_minor=90.0, margin=16.0)
    boxes = {node: Box(*layout.centers[node], *sizes[node]) for node in model.nodes}
    canvas = Canvas(include_solutions)
    pairs = {(edge.source, edge.target) for edge in model.edges}
    labels = []
    for edge in model.edges:
        if edge.source == edge.target:
            continue
        first, second = boxes[edge.source], boxes[edge.target]
        reverse = edge.directed and (edge.target, edge.source) in pairs
        bend = _choose_bend(first, second, boxes.values(), reverse)
        exits = (lambda toward, box=first: box_exit(box, toward), lambda toward, box=second: box_exit(box, toward))
        drawn = draw_edge(canvas, ((first.cx, first.cy), (second.cx, second.cy)), exits, directed=edge.directed, label=None, bend=bend)
        if signs is not None:
            signs(canvas, edge, drawn)
        elif edge.label is not None:
            labels.append((edge.label, drawn))
    _draw_labels(canvas, labels, list(boxes.values()))
    if decorate is not None:
        decorate(canvas, boxes)
    for node, cell in model.nodes.items():
        box = boxes[node]
        canvas.rect(box.cx, box.cy, box.width, box.height, radius=6.0, css="diagram-tone-3")
        canvas.label(cell, box.cx, box.cy, box.width - _PAD, box.height, wrap=True)
    return canvas.finish(name, options, layout.width, layout.height)


def render(options, content, include_solutions=False) -> str:
    """Rendert das Begriffsnetz in Ebenen von oben nach unten.

    Args:
        options: Blockoptionen.
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML; leer bei leerem Block.
    """
    model, _issues = parse(content)
    if not model:
        return ""
    return draw_boxed_graph("conceptmap", options, model, include_solutions)

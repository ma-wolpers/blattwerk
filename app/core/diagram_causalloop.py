"""`:::causalloop`: Wirkungsgefüge, Ursache-Wirkungs-Pfeile mit `+` oder `−`.

Syntax: je Zeile eine Wirkung `Preis -> Nachfrage: -`; hinter dem Doppelpunkt steht nur
das Zeichen `+` (je mehr, desto mehr) oder `-`/`−` (je mehr, desto weniger). Es erscheint
an der Pfeilspitze; `%{-}` macht es zur Lücke. Die Begriffe stehen auf einem Kreis
(`layout=circle`, Standard) oder in Ebenen von oben nach unten (`layout=layers`).
`loops=true` markiert jede Rückkopplungsschleife in ihrer Mitte: gerade Zahl von `−` heißt
verstärkend, ungerade ausgleichend; steckt in der Schleife eine Lücke, ist auch die Marke eine.

Kästen, Bögen um fremde Kästen und Layout teilt der Block mit `:::conceptmap`.
"""

from __future__ import annotations

from dataclasses import replace

from .diagram_conceptmap import draw_boxed_graph
from .diagram_edges import parse_edge_line
from .diagram_graph_model import GraphModel
from .diagram_route import rects_overlap
from .diagram_svg import LINE_HEIGHT, text_width
from .diagram_text import Cell, ParseIssue, iter_source_lines, make_cell

MINUS = "−"
_SIGNS = {"+": "+", "-": MINUS, MINUS: MINUS}
_TRUE_VALUES = ("1", "true", "yes", "on", "ja")
MAX_LOOPS = 12
"""Höchstens so viele Schleifen werden markiert (Übersicht bleibt erhalten)."""


def _sign_core(label: str) -> str:
    """Das Zeichen ohne Lückenklammern: `%{-}` → `-`."""
    return label.replace("%{", "").replace("}", "").strip()


def parse(content) -> tuple[GraphModel, list[ParseIssue]]:
    """Wirkungen; ohne Pfeil `CL002`, ohne gültiges Zeichen `CL003`."""
    model = GraphModel()
    issues: list[ParseIssue] = []
    for source in iter_source_lines(content):
        edge = parse_edge_line(source.text, ("->",))
        if edge is None:
            issues.append(ParseIssue("CL002", "error", source.number, "Erwartet eine Wirkung wie `Preis -> Nachfrage: -`."))
            continue
        core = _sign_core(edge.label)
        if core not in _SIGNS:
            issues.append(ParseIssue("CL003", "error", source.number, "Hinter dem Doppelpunkt steht genau ein Zeichen: `+` (je mehr, desto mehr) oder `-` (je mehr, desto weniger)."))
            continue
        model.add_edge_line(replace(edge, label=edge.label.replace(core, _SIGNS[core])), source.number, source.show)
    return model, issues


def check(collect, _options, model: GraphModel) -> None:
    """Warnung `CL004`, wenn eine Wirkung doppelt steht."""
    seen = set()
    for edge in model.edges:
        if (edge.source, edge.target) in seen:
            collect.add("CL004", f"Die Wirkung `{edge.source}` → `{edge.target}` steht doppelt.", anchor=f"CL004:{edge.line}")
        seen.add((edge.source, edge.target))


def _hidden(cell: Cell | None) -> bool:
    """Ob ein Teil der Zelle im Arbeitsblatt fehlt (Lücke oder Zeilenmarker)."""
    return cell is not None and any(segment.get("show", "both") != "both" for segment in cell.segments)


def find_loops(model: GraphModel) -> list[list[str]]:
    """Alle einfachen Kreise, je Kreis beginnend beim frühesten Begriff (höchstens `MAX_LOOPS`)."""
    order = {name: index for index, name in enumerate(model.nodes)}
    following: dict[str, list[str]] = {}
    for edge in model.edges:
        following.setdefault(edge.source, []).append(edge.target)
    loops: list[list[str]] = []

    def walk(start: str, path: list[str]) -> None:
        for target in following.get(path[-1], []):
            if len(loops) >= MAX_LOOPS:
                return
            if target == start:
                loops.append(list(path))
            elif order[target] > order[start] and target not in path:
                walk(start, path + [target])

    for name in model.nodes:
        walk(name, [name])
    return loops


def _loop_marks(model: GraphModel):
    """Marken je Schleife: Zelle (ggf. Lücke) und beteiligte Begriffe."""
    signs = {}
    for edge in model.edges:
        signs.setdefault((edge.source, edge.target), edge.label)
    marks = []
    for loop in find_loops(model):
        cells = [signs[(first, second)] for first, second in zip(loop, loop[1:] + loop[:1])]
        negative = sum(MINUS in cell.text for cell in cells)
        text = "ausgleichend (−)" if negative % 2 else "verstärkend (+)"
        marks.append((make_cell(f"%{{{text}}}" if any(_hidden(cell) for cell in cells) else text), loop))
    return marks


def render(options, content, include_solutions=False) -> str:
    """Rendert das Wirkungsgefüge; ein leerer Block ergibt nichts."""
    model, _issues = parse(content)
    if not model:
        return ""
    options = options or {}
    taken: list[tuple[float, float, float, float]] = []
    """Schon belegte Flächen (Zeichen, Marken), damit Marken nichts verdecken."""

    def sign(canvas, edge, drawn):
        """Zeichen neben der Pfeilspitze, auf der linken Seite der Laufrichtung."""
        (x, y), (ex, ey) = drawn.point(0.8), drawn.end
        dx, dy = ex - x, ey - y
        length = (dx * dx + dy * dy) ** 0.5 or 1.0
        center = (x + dy / length * 11, y - dx / length * 11)
        taken.append((*center, 18, LINE_HEIGHT))
        canvas.label(edge.label, *center, 18, LINE_HEIGHT, weight="bold")

    def loops(canvas, boxes):
        """Schleifenmarken auf Papiergrund in die Mitte der beteiligten Kästen, überlappende versetzt."""
        for cell, loop in _loop_marks(model):
            width = text_width(cell.text) * 1.1 + 12
            x = sum(boxes[name].cx for name in loop) / len(loop)
            y = sum(boxes[name].cy for name in loop) / len(loop)
            while any(rects_overlap((x, y, width, LINE_HEIGHT), other, pad=2.0) for other in taken):
                y += LINE_HEIGHT * 1.3
            taken.append((x, y, width, LINE_HEIGHT))
            canvas.rect(x, y, width, LINE_HEIGHT, css="diagram-knockout")
            canvas.label(cell, x, y, width, LINE_HEIGHT)

    show_loops = str(options.get("loops") or "").strip().lower() in _TRUE_VALUES
    circle = str(options.get("layout") or "circle").strip().lower() != "layers"
    return draw_boxed_graph("causalloop", options, model, include_solutions, circle=circle, signs=sign, decorate=loops if show_loops else None)

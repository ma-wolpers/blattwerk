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
from .diagram_text import Cell, ParseIssue, catalog_choice, iter_source_lines, make_cell, option_flag

MINUS = "−"
_SIGNS = {"+": "+", "-": MINUS, MINUS: MINUS}
MAX_LOOPS = 12
"""Höchstens so viele Schleifen werden markiert (Übersicht bleibt erhalten)."""


def _sign_core(label: str) -> str:
    """Das Wirkungszeichen ohne Lückenklammern, zum Prüfen und Normalisieren.

    Args:
        label: Beschriftung hinter dem Doppelpunkt, etwa `-` oder `%{-}`.

    Example:
        >>> _sign_core(' %{-} ')
        '-'
    """
    return label.replace("%{", "").replace("}", "").strip()


def parse(content) -> tuple[GraphModel, list[ParseIssue]]:
    """Liest die Wirkungen `Ursache -> Wirkung: Zeichen`.

    Nur gerichtete Pfeile, weil eine Wirkung eine Richtung hat. `-` wird als echtes
    Minuszeichen `−` gespeichert, damit Druck und Schleifenzählung dasselbe Zeichen sehen.

    Args:
        content: Blockinhalt.

    Returns:
        ``(modell, issues)``; `CL002` ohne Pfeil, `CL003` ohne gültiges Zeichen (Fehler).
    """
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
    """Warnt mit `CL004`, wenn dieselbe Wirkung (gleiche Ursache und Wirkung) doppelt steht.

    Args:
        collect: Diagnose-Sammler.
        _options: Blockoptionen (ungenutzt).
        model: Modell aus `parse`.
    """
    seen = set()
    for edge in model.edges:
        if (edge.source, edge.target) in seen:
            collect.add("CL004", f"Die Wirkung `{edge.source}` → `{edge.target}` steht doppelt.", anchor=f"CL004:{edge.line}")
        seen.add((edge.source, edge.target))


def _hidden(cell: Cell | None) -> bool:
    """Ob ein Teil der Zelle im Arbeitsblatt fehlt (Lücke oder Zeilenmarker).

    Dann darf auch die Schleifenmarke nicht verraten, ob die Schleife verstärkt oder
    ausgleicht; sie wird selbst zur Lücke.

    Args:
        cell: Zeichen-Zelle einer Kante oder ``None``.
    """
    return cell is not None and any(segment.get("show", "both") != "both" for segment in cell.segments)


def find_loops(model: GraphModel) -> list[list[str]]:
    """Alle einfachen Kreise des Wirkungsgefüges.

    Jeder Kreis wird genau einmal gefunden: Die Suche startet bei jedem Begriff und geht nur
    zu Begriffen, die später im Modell stehen, sodass ein Kreis immer bei seinem frühesten
    Begriff beginnt. Bei `MAX_LOOPS` Kreisen hört sie auf, damit dichte Gefüge übersichtlich
    und schnell bleiben.

    Args:
        model: Modell aus `parse`.

    Returns:
        Kreise als Begriffslisten in Laufrichtung (ohne den Startbegriff am Ende).
    """
    order = {name: index for index, name in enumerate(model.nodes)}
    following: dict[str, list[str]] = {}
    for edge in model.edges:
        following.setdefault(edge.source, []).append(edge.target)
    loops: list[list[str]] = []

    def walk(start: str, path: list[str]) -> None:
        """Tiefensuche von `path[-1]` aus; schließt sich der Weg bei `start`, ist es ein Kreis.

        Args:
            start: Erster (frühester) Begriff des gesuchten Kreises.
            path: Bisheriger Weg ab `start`.
        """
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
    """Schleifenmarken: „verstärkend (+)“ bei gerader, „ausgleichend (−)“ bei ungerader Zahl von `−`.

    Ist ein Zeichen der Schleife im Arbeitsblatt verborgen, wird die Marke zur Lücke.

    Args:
        model: Modell aus `parse`.

    Returns:
        ``[(zelle, begriffe), …]`` je Schleife.
    """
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
    """Rendert das Wirkungsgefüge über `draw_boxed_graph` mit Zeichen an den Pfeilspitzen.

    Mit `loops=true` kommen Schleifenmarken in die Mitte ihrer Begriffe; sie weichen schon
    gesetzten Zeichen und Marken nach unten aus.

    Args:
        options: Blockoptionen (`layout`, `loops`).
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML; leer bei leerem Block.
    """
    model, _issues = parse(content)
    if not model:
        return ""
    options = options or {}
    # Schon belegte Flächen (Zeichen, Marken), damit Marken nichts verdecken.
    taken: list[tuple[float, float, float, float]] = []

    def sign(canvas, edge, drawn):
        """Setzt das Zeichen einer Kante neben die Pfeilspitze, links der Laufrichtung.

        Args:
            canvas: Zeichenfläche.
            edge: Kante mit dem Zeichen als Beschriftung.
            drawn: Lage der gezeichneten Kante.
        """
        (x, y), (ex, ey) = drawn.point(0.8), drawn.end
        dx, dy = ex - x, ey - y
        length = (dx * dx + dy * dy) ** 0.5 or 1.0
        center = (x + dy / length * 11, y - dx / length * 11)
        taken.append((*center, 18, LINE_HEIGHT))
        canvas.label(edge.label, *center, 18, LINE_HEIGHT, weight="bold")

    def loops(canvas, boxes):
        """Setzt die Schleifenmarken auf Papiergrund in die Mitte der beteiligten Kästen.

        Args:
            canvas: Zeichenfläche.
            boxes: Kasten je Begriff (Mittelpunkt `cx`/`cy`).
        """
        for cell, loop in _loop_marks(model):
            width = text_width(cell.text) * 1.1 + 12
            x = sum(boxes[name].cx for name in loop) / len(loop)
            y = sum(boxes[name].cy for name in loop) / len(loop)
            while any(rects_overlap((x, y, width, LINE_HEIGHT), other, pad=2.0) for other in taken):
                y += LINE_HEIGHT * 1.3
            taken.append((x, y, width, LINE_HEIGHT))
            canvas.rect(x, y, width, LINE_HEIGHT, css="diagram-knockout")
            canvas.label(cell, x, y, width, LINE_HEIGHT)

    show_loops = option_flag(options, "loops") is True
    circle = catalog_choice(options, "causalloop", "layout") == "circle"
    return draw_boxed_graph("causalloop", options, model, include_solutions, circle=circle, signs=sign, decorate=loops if show_loops else None)

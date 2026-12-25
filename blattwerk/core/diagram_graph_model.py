"""Gemeinsames Modell für `:::graph` und `:::networkdiagram`: Knoten und Kanten aus kurzen Zeilen.

Beide Blöcke lesen dieselbe Schreibweise und wählen das Layout nach derselben Regel: Ein
Baum wird als Baum gezeichnet, alles andere frei.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .diagram_edges import EdgeLine
from .diagram_layout import Layout
from .diagram_layout_tree import free_layout, tree_children, tree_layout
from .diagram_text import Cell, make_cell


@dataclass(frozen=True)
class GraphEdge:
    """Eine Kante; `directed` kommt vom Operator `->`."""

    line: int
    source: str
    target: str
    directed: bool
    label: Cell | None


@dataclass
class GraphModel:
    """Knoten in Schreibreihenfolge und Kanten; `nodes` bildet den Namen auf die Zelle ab."""

    nodes: dict[str, Cell] = field(default_factory=dict)
    edges: list[GraphEdge] = field(default_factory=list)

    def __bool__(self) -> bool:
        """Leer heißt: keine Knoten."""
        return bool(self.nodes)

    def add_node(self, name: str, show: str = "both") -> None:
        """Merkt sich einen Knoten; der erste Eintrag bestimmt die Sichtbarkeit."""
        if name not in self.nodes:
            self.nodes[name] = make_cell(name, show)

    def add_edge_line(self, edge: EdgeLine, line: int, show: str = "both", placeholder: str | None = None) -> None:
        """Übernimmt eine zerlegte Beziehungszeile (`A -> B - C: Text`) als Knoten und Kanten.

        Args:
            edge: Ergebnis von `diagram_edges.parse_edge_line`.
            line: Quellzeile für Meldungen.
            show: Sichtbarkeit aus dem Zeilenmarker, gilt für neue Knoten und die Beschriftung.
            placeholder: Name, der kein Knoten wird (leeres Kind im Binärbaum), sonst ``None``.
        """
        label = make_cell(edge.label, show) if edge.label else None
        for index, operator in enumerate(edge.operators):
            first, second = edge.names[index], edge.names[index + 1]
            self.add_node(first, show)
            if second != placeholder:
                self.add_node(second, show)
            self.edges.append(GraphEdge(line, first, second, operator == "->", label))


def auto_layout(sizes, edges, first_is_root: bool = False, **tree_options) -> Layout:
    """Baum als Baum, sonst freie Anordnung.

    Args:
        sizes: `{knoten: (breite, höhe)}`.
        edges: Kanten `(a, b)`.
        first_is_root: Der erste Knoten ist die Wurzel (siehe `tree_children`).
        **tree_options: Weitergabe an `tree_layout` (z. B. `gap_major`).
    """
    tree = tree_children(sizes, edges, first_is_root)
    if tree is not None and len(sizes) > 1:
        root, children = tree
        return tree_layout(sizes, children, root, **tree_options)
    return free_layout(sizes, edges)

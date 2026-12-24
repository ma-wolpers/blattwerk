"""Rendert die optionalen Geometrie-Objekte (Achsen, Punkte, Strecken, Funktionsgraphen, Polygone) als SVG-Overlay.

Konsumiert die geparsten Einträge aus `answer_grid_entries.py`/
`answer_grid_shapes.py` sowie die Achsen-Rendering-Bausteine aus
`answer_grid_axis.py`/`answer_grid_axis_names.py` und setzt sie zu einem
einzigen SVG-Overlay zusammen, das über dem Hintergrund-Raster
(`answer_grid_svg_frame.py`) liegt.

Die Sektionsrenderer liegen in `answer_grid_sections.py` (Punkte, Folgen, Strecken,
Funktionen), `answer_grid_shapes.py`/`answer_grid_circles.py` und
`answer_grid_construction.py` (Konstruktionen). Jeder liefert
`(shapes, label_specs, obstacles)`: SVG der
Objekte, Beschreibungen ihrer Labels (`LabelSpec`, Standardposition = bisheriger
fester Versatz) und die Hindernisse fürs Label-Layout
(`answer_grid_label_model`). `layout_geometry_scene` ist der eine Szenenaufbau
samt Label-Layout für Renderer, Validator (AN019) und Tests. Alle Maße kommen aus
dem `GeometryFrame` (`answer_grid_frame.py`): gezeichnet wird bis an den Rand
des Randbereichs, Ticks gibt es nur auf der Hauptfläche.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .answer_grid_axis import (
    _clamp_axis_origin,
    _render_axis_ticks_and_labels,
    _resolve_axis_name,
)
from .answer_grid_axis_names import _render_axis_arrowheads_and_names
from .answer_grid_circles import _render_circles_section
from .answer_grid_construction import render_construction_section
from .answer_grid_coords import to_svg
from .answer_grid_frame import resolve_coordinate_system
from .answer_grid_label_layout import LabelPlacement, layout_labels
from .answer_grid_label_model import TIER_AXIS, LabelSpec, Obstacle, emit_label, stroke_pad
from .answer_grid_sections import (
    render_functions_section,
    render_pairs_section,
    render_points_section,
    render_sequence_section,
)
from .answer_grid_shapes import _render_polygons_section

_SECTION_RENDERERS = {
    "points": render_points_section,
    "sequence": render_sequence_section,
    "pairs": render_pairs_section,
    "polygons": _render_polygons_section,
    "circles": _render_circles_section,
    "functions": render_functions_section,
    "construction": render_construction_section,
}
"""Dispatch-Tabelle Sektionsname -> `(raw_entries, coord_system, frame, include_solutions, options) -> (shapes, label_specs, obstacles)`.

`build_geometry_scene` iteriert `payload.items()` in YAML-Dokumentreihenfolge
und schlägt hier nach, statt die Sektionen in einer im Code fest verdrahteten
Reihenfolge zu rendern -- die Zeichen-Reihenfolge im Ergebnis-SVG folgt
dadurch der Reihenfolge, in der die Sektionen im `:::geometry`-Payload
tatsächlich stehen. Dieselbe Reihenfolge bestimmt die Label- und
Hindernisreihenfolge des (deterministischen) Layouts.
"""


@dataclass
class GeometryScene:
    """Alle Bestandteile eines Geometry-Overlays vor dem Label-Layout."""

    bottom: list[str] = field(default_factory=list)
    shapes: list[str] = field(default_factory=list)
    labels: list[LabelSpec] = field(default_factory=list)
    obstacles: list[Obstacle] = field(default_factory=list)


def _add_axes(scene, options, coord_system, frame):
    """Achsenkreuz, Pfeilspitzen, Achsennamen und Ticks in die Szene legen.

    Die Achsen laufen über den sichtbaren Bereich (`frame.visible_extent`,
    inklusive Randbereich); ihre Lage klemmt `_clamp_axis_origin` auf die
    Hauptfläche, und Ticks samt Tick-Zahlen gibt es nur dort.
    """
    cols, rows = frame.width_units, frame.height_units
    axis_ox, axis_oy = _clamp_axis_origin(coord_system.origin[0], coord_system.origin[1], cols, rows)
    logical_ox, logical_oy = coord_system.origin
    axis_label_x = _resolve_axis_name(options, "axis_label_x", aliases=("x_label", "axis_x_label"), default="x")
    axis_label_y = _resolve_axis_name(options, "axis_label_y", aliases=("y_label", "axis_y_label"), default="y")
    left, bottom, right, top = frame.visible_extent
    _x, svg_axis_y = to_svg(axis_ox, axis_oy, rows)
    _x, svg_top = to_svg(axis_ox, top, rows)
    _x, svg_bottom = to_svg(axis_ox, bottom, rows)
    scene.bottom.append(f"<line class='grid-axis' x1='{left:.4f}' y1='{svg_axis_y:.4f}' x2='{right:.4f}' y2='{svg_axis_y:.4f}' />")
    scene.bottom.append(f"<line class='grid-axis' x1='{axis_ox:.4f}' y1='{svg_top:.4f}' x2='{axis_ox:.4f}' y2='{svg_bottom:.4f}' />")
    axis_pad = stroke_pad(0.9)
    scene.obstacles.append(Obstacle(TIER_AXIS, "segment", (left, svg_axis_y, right, svg_axis_y), axis_pad))
    scene.obstacles.append(Obstacle(TIER_AXIS, "segment", (axis_ox, svg_top, axis_ox, svg_bottom), axis_pad))
    for part_shapes, part_labels, part_obstacles in (
        _render_axis_arrowheads_and_names(axis_ox, axis_oy, frame, axis_label_x, axis_label_y),
        _render_axis_ticks_and_labels(
            logical_ox, logical_oy, axis_ox, axis_oy, cols, rows, coord_system.step_x, coord_system.step_y
        ),
    ):
        scene.bottom.extend(part_shapes)
        scene.labels.extend(part_labels)
        scene.obstacles.extend(part_obstacles)


def build_geometry_scene(options, payload, frame, include_solutions):
    """Baut Achse, Objekte, Label-Beschreibungen und Hindernisse; ``None`` im Achsenzustand `"broken"`.

    Im Achsenzustand `"broken"` (`axis=true` mit ungültigem/fehlendem
    `origin`) wird **sofort** ``None`` geliefert, bevor irgendein
    `_parse_*`/Section-Dispatch läuft -- kein stiller Rückfall auf
    Rasterkoordinaten; der Validator meldet diesen Zustand separat (`OP005`).
    Label-Reihenfolge: Achsennamen, Tick-Zahlen, dann die Sektionen in
    YAML-Reihenfolge (wie bisher die Ausgabereihenfolge).
    """
    coord_system = resolve_coordinate_system(options)
    if coord_system is None:
        return None

    scene = GeometryScene()
    if coord_system.axis_active:
        _add_axes(scene, options, coord_system, frame)

    if isinstance(payload, dict):
        for section, raw_entries in payload.items():
            renderer = _SECTION_RENDERERS.get(section)
            if renderer is None:
                continue
            section_shapes, section_labels, section_obstacles = renderer(raw_entries, coord_system, frame, include_solutions, options)
            scene.shapes.extend(section_shapes)
            scene.labels.extend(section_labels)
            scene.obstacles.extend(section_obstacles)
    return scene


def layout_geometry_scene(options, payload, frame, include_solutions) -> tuple[GeometryScene, LabelPlacement] | None:
    """Szene bauen und ihre Labels platzieren -- der eine Weg für Renderer, Validator (AN019) und Tests.

    Die Label-Zone ist die Hauptfläche plus `frame.zone_units` (Randbereich und
    Bleed); `labels=fixed` lässt alle Labels an ihrer Standardposition.
    ``None`` im Achsenzustand `"broken"` (siehe `build_geometry_scene`).
    """
    scene = build_geometry_scene(options, payload, frame, include_solutions)
    if scene is None:
        return None
    placement = layout_labels(
        scene.labels, scene.obstacles, frame.width_units, frame.height_units, frame.zone_units, options.get("labels")
    )
    return scene, placement


def _render_grid_primitives_svg(options, payload, frame, include_solutions):
    """Rendert optionale geometrische Primitive innerhalb des Rasters als SVG.

    Z-Reihenfolge: (1) Achse ganz unten (nur im Achsenzustand `"active"`,
    siehe `_resolve_axis_state`), (2) alle übrigen Geometry-Objekte in
    exakt der Reihenfolge ihres Auftretens im YAML-Payload, (3) alle Labels
    (inkl. Achsennamen und Tick-Zahlenwerte) ganz oben, sektionsübergreifend
    zusammengefasst. Die Label-Positionen bestimmt `layout_labels` (Block-Option
    `labels=auto|fixed`). Gibt einen leeren String zurück, wenn kein einziges
    sichtbares Element übrig bleibt, und ebenso im Achsenzustand `"broken"`.
    """
    laid_out = layout_geometry_scene(options, payload, frame, include_solutions)
    if laid_out is None:
        return ""
    scene, placement = laid_out
    label_markup = [emit_label(spec, x, y) for spec, (x, y) in zip(scene.labels, placement.positions)]

    all_markup = scene.bottom + scene.shapes + label_markup
    if not all_markup:
        return ""

    view_box, frame_style = frame.viewport()

    return (
        f"<svg class='grid-overlay' viewBox='{view_box}' preserveAspectRatio='none' aria-hidden='true' style='{frame_style}'>"
        f"{''.join(all_markup)}"
        "</svg>"
    )

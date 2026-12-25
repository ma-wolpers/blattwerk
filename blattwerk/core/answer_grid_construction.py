"""Sektion `construction` der Geometry: wertet die Konstruktion aus und zeichnet ihre Objekte.

Die Auswertung kommt aus `construction_eval.evaluate_construction` (dieselbe wie im
Validator). Gezeichnet wird mit den Bausteinen der übrigen Sektionen (`draw_point`,
`draw_segment`, `draw_circle`, `draw_polygon`), damit Punkte, Strecken, Kreise und Vielecke
genauso aussehen wie von Hand eingetragene; nur Konstruktionsformen (gekürzte Geraden,
Vektorspitzen, Winkel, Markierungen, Sektoren, Zirkelbögen) kommen aus
`answer_grid_construction_marks`.

Beschriftungen: Punkte zeigen ihren Namen, alle anderen Objekte nur mit `label=`.
``label==`` schreibt das Maß hin, ``label=?`` macht es im Arbeitsblatt zur Lücke; ein Text
darf Lücken ``%{…}`` enthalten. Lücken erscheinen im Arbeitsblatt als Schreiblinie aus
Unterstrichen: so behält das Label seine Breite fürs Layout und sieht in jedem Renderer
gleich aus. In der Lösung steht ein Label mit Lösungsteil in der Lösungsfarbe.
"""

from __future__ import annotations

import math

from .answer_grid_circles import ParsedCircle, draw_circle
from .answer_grid_construction_marks import (
    ANGLE_RADIUS,
    angle_label_area,
    angle_label_fit,
    angle_mark,
    arrow_head,
    clip_line,
    compass_span,
    sector_path,
    segment_marks,
    svg_heading,
    svg_polar,
)
from .answer_grid_coords import to_svg
from .answer_grid_label_model import (
    LABEL_ANCHORS,
    TEXT_HEIGHT_FACTOR,
    TIER_LINE,
    LabelSpec,
    estimate_text_width,
    polyline_obstacles,
    stroke_pad,
)
from .answer_grid_sections import draw_point, draw_segment
from .answer_grid_shapes import ParsedPolygon, draw_polygon
from .answer_grid_svg_style import _svg_fill_style_attr, _svg_shape_style_attr
from .answer_line_markers import parse_answer_line_visibility, show_mode_visible
from .construction_eval import Built, evaluate_construction
from .construction_math import add, direction, dist
from .construction_objects import GAngle, GCircle, GLine, GPoint, GPolygon, measure_of
from .construction_syntax import LABEL_SHOW, LABEL_SOLVE
from .diagram_numbers import format_decimal

_GAP_MIN = 4


def measure_text(value, unit: str) -> str:
    """Das Maß eines Objekts als Text: Winkel ganzzahlig in Grad, sonst eine Nachkommastelle.

    Args:
        value: Konstruktionsobjekt.
        unit: Längeneinheit aus der Blockoption `unit` (leer: ohne Einheit). Flächen
            bekommen die Einheit zum Quadrat.

    Returns:
        Etwa ``"3,5 cm"``, ``"12 cm²"`` oder ``"37°"``; leer bei Objekten ohne Maß.

    Example:
        >>> measure_text(GLine((0.0, 0.0), (3.0, 4.0), "segment"), "cm")
        '5 cm'
        >>> measure_text(GAngle((0.0, 0.0), 0.0, 36.87), "cm")
        '37°'
    """
    number = measure_of(value)
    if number is None:
        return ""
    if isinstance(value, GAngle):
        return f"{format_decimal(number, 0)}°"
    suffix = (f" {unit}²" if isinstance(value, GPolygon) else f" {unit}") if unit else ""
    return format_decimal(number, 1) + suffix


def label_for(built: Built, include_solutions: bool, unit: str) -> tuple[str, str | None]:
    """Text und Label-Sichtbarkeit eines Objekts im aktuellen Renderlauf.

    Args:
        built: Das Objekt samt Stil.
        include_solutions: ``True`` für die Lösung.
        unit: Längeneinheit für Maße.

    Returns:
        ``(text, label_mode)``: ``label_mode`` ist ``"solution"``, wenn das Label in der
        Lösung einen Lösungsteil zeigt (dann in Lösungsfarbe), sonst ``None``.

    Example:
        >>> from blattwerk.core.construction_syntax import Style
        >>> segment = Built("s", GLine((0.0, 0.0), (2.5, 0.0), "segment"), 1, "both", Style(label="?"))
        >>> label_for(segment, False, "cm"), label_for(segment, True, "cm")
        (('_______', None), ('2,5 cm', 'solution'))
    """
    raw = built.style.label
    if raw is None:
        raw = built.name if isinstance(built.value, GPoint) and built.name else ""
    elif raw == LABEL_SHOW:
        raw = measure_text(built.value, unit)
    elif raw == LABEL_SOLVE:
        value = measure_text(built.value, unit)
        raw = f"%{{{value}}}" if value else ""
    if not raw:
        return "", None
    parts, solution_part = [], False
    for segment in parse_answer_line_visibility(raw, default_show="both")["segments"]:
        show, text = segment["show"], segment["text"]
        if show == "solution":
            solution_part = True
            parts.append(text if include_solutions else "_" * max(_GAP_MIN, round(len(text) * 1.2)))
        elif show_mode_visible(show, include_solutions):
            parts.append(text)
    return "".join(parts).strip(), ("solution" if include_solutions and solution_part else None)


def names_measure(label) -> bool:
    """Ob eine Beschriftung das Maß nennt oder erfragt (dann kein Punkt am rechten Winkel).

    Args:
        label: Rohwert der Stilangabe `label` (``None``, ``LABEL_SHOW``, ``LABEL_SOLVE`` oder Text).

    Returns:
        ``True`` bei `label==`, `label=?` und bei Text mit Lösungsteil (`%{…}`).

    Example:
        >>> names_measure(LABEL_SHOW), names_measure("γ"), names_measure("%{90°}"), names_measure(None)
        (True, False, True, False)
    """
    if label in (LABEL_SHOW, LABEL_SOLVE):
        return True
    if not label:
        return False
    segments = parse_answer_line_visibility(label, default_show="both")["segments"]
    return any(segment["show"] == "solution" for segment in segments)


class _Painter:
    """Sammelt Markup, Labels und Hindernisse der Konstruktion für einen Renderlauf."""

    def __init__(self, coord_system, frame, include_solutions, unit, objects):
        """Merkt alles, was das Zeichnen eines Laufs braucht.

        Args:
            coord_system: Umrechnung Objekt- → Mathe-Rasterkoordinaten.
            frame: Rahmen (sichtbarer Bereich, Höhe für `to_svg`).
            include_solutions: ``True`` für die Lösung.
            unit: Längeneinheit für Maße (leer: ohne).
            objects: Alle Objekte der Konstruktion; ihre in diesem Lauf sichtbaren Punkte
                (auch versteckte) bestimmen, wo Zirkelbögen (`arcs`) stehen.
        """
        self.coords, self.frame, self.include_solutions, self.unit = coord_system, frame, include_solutions, unit
        self.rows = frame.height_units
        self.points = [b.value.xy for b in objects if isinstance(b.value, GPoint) and show_mode_visible(b.show, include_solutions)]
        self.shapes, self.labels, self.obstacles = [], [], []

    def svg(self, point):
        """Rechnet eine Objektkoordinate in SVG-Koordinaten um (über Mathe-Raster und `to_svg`).

        Args:
            point: Punkt in Objektkoordinaten (wie in der Konstruktion geschrieben).

        Returns:
            Den Punkt im SVG-Raum.
        """
        return to_svg(*self.coords.point(*point), self.rows)

    def add(self, part):
        """Übernimmt das Ergebnis eines Zeichenbausteins.

        Args:
            part: ``(shapes, labels, obstacles)`` aus `draw_point`, `draw_segment`, `draw_circle`
                oder `draw_polygon`.
        """
        shapes, labels, obstacles = part
        self.shapes.extend(shapes)
        self.labels.extend(labels)
        self.obstacles.extend(obstacles)

    def draw(self, built: Built) -> None:
        """Zeichnet ein Objekt der Konstruktion, wenn es in diesem Lauf sichtbar und nicht versteckt ist.

        Punkte außerhalb des sichtbaren Bereichs entfallen (der Validator warnt mit `GK010`).
        Mit `line=dashed` kommen Kreise, Vielecke, Sektoren und Winkel in eine Gruppe
        ``grid-dashed``, weil ihre Bausteine keine eigene Linienart kennen; Strecken und Geraden
        stricheln über ihre Linienklasse.

        Args:
            built: Das Objekt samt Stil und Sichtbarkeit.
        """
        if built.style.hidden or not show_mode_visible(built.show, self.include_solutions):
            return
        text, label_mode = label_for(built, self.include_solutions, self.unit)
        style, value = built.style, built.value
        first_shape = len(self.shapes)
        if isinstance(value, GPoint):
            grid = self.coords.point(*value.xy)
            if self.frame.is_visible(*grid):
                self.add(draw_point(*to_svg(*grid, self.rows), text, style.color, style.thickness, built.show, label_mode))
        elif isinstance(value, GLine):
            self._line(value, built, text, label_mode)
        elif isinstance(value, GCircle):
            self._circle(value, built, text, label_mode)
        elif isinstance(value, GPolygon):
            corners = tuple(self.coords.point(*corner) for corner in value.corners)
            self.add(draw_polygon(ParsedPolygon(corners, text, style.color, style.thickness, style.fill, built.show), self.rows, label_mode))
        elif isinstance(value, GAngle):
            self._angle(value, built, text, label_mode)
        if style.line == "dashed" and not isinstance(value, (GPoint, GLine)) and len(self.shapes) > first_shape:
            # Kreise, Vielecke, Sektoren und Winkel haben keine eigene Linienklasse: eine Gruppe
            # strichelt alle Formen des Objekts gleich (Strecken/Geraden über ihre Klasse).
            self.shapes[first_shape:] = ["<g class='grid-dashed'>", *self.shapes[first_shape:], "</g>"]

    def _line(self, line: GLine, built: Built, text: str, label_mode) -> None:
        """Zeichnet Strecke, Vektor, Gerade oder Strahl.

        Strecken und Vektoren sehen aus wie `pairs` (``grid-segment``), Vektoren mit Spitze und
        verkürztem Schaft. Geraden und Strahlen werden auf den sichtbaren Bereich gekürzt und
        dünner gezeichnet (``grid-line``), weil sie meist Hilfslinien sind. Markierungsstriche
        stehen in der Mitte des gezeichneten Stücks.

        Args:
            line: Die Linie.
            built: Objekt samt Stil.
            text: Label-Text.
            label_mode: Sichtbarkeit nur fürs Label (siehe `label_for`).
        """
        style, mode = built.style, built.show
        start, end = self.coords.point(*line.a), self.coords.point(*line.b)
        if line.kind in ("line", "ray"):
            clipped = clip_line(start, end, line.kind, self.frame.visible_extent)
            if clipped is None:
                return
            start, end = clipped
        svg_start, svg_end = to_svg(*start, self.rows), to_svg(*end, self.rows)
        shaft_end = svg_end
        if line.kind == "vector":
            head, shaft_end = arrow_head(svg_start, svg_end, mode, style.color)
        css_class = "grid-line" if line.kind in ("line", "ray") else "grid-segment"
        self.add(draw_segment(svg_start, shaft_end, text, style.color, style.thickness, mode, style.line or "solid", label_mode, css_class))
        if line.kind == "vector":
            self.shapes.extend(head)
        self.shapes.extend(segment_marks(svg_start, svg_end, style.marks, mode, style.color, style.thickness))

    def _circle(self, circle: GCircle, built: Built, text: str, label_mode) -> None:
        """Zeichnet Kreis, Bogen oder Sektor.

        Mit `arcs` stehen statt des Vollkreises kurze Zirkelbögen an allen Punkten, die auf dem
        Kreis liegen (wie beim Konstruieren mit dem Zirkel). Liegt kein Punkt darauf, erscheint
        der Vollkreis, damit das Objekt nicht still verschwindet.

        Args:
            circle: Der Kreis.
            built: Objekt samt Stil.
            text: Label-Text (bei Zirkelbögen am ersten Bogen).
            label_mode: Sichtbarkeit nur fürs Label.
        """
        style, mode = built.style, built.show
        cx, cy = self.coords.point(*circle.center)
        rx, ry = self.coords.radius(circle.radius)

        def parsed(start, end, label):
            """Kreis bzw. Bogen als `ParsedCircle` mit dem Stil des Objekts.

            Args:
                start: Startwinkel oder ``None`` (Vollkreis).
                end: Endwinkel oder ``None``.
                label: Label-Text.

            Returns:
                Den Kreis für `draw_circle`; Füllung nur beim Vollkreis (ein gefüllter offener Bogen
                wäre eine Sehnenfläche, die niemand meint).
            """
            return ParsedCircle(cx, cy, rx, ry, start, end, label, style.color, style.thickness, style.fill if start is None else None, mode)

        if circle.sector:
            self._sector(circle, built, text, label_mode, (cx, cy, rx, ry))
            return
        if style.arcs and circle.is_full:
            on_circle = [p for p in self.points if abs(dist(p, circle.center) - circle.radius) < 1e-6 * max(1.0, circle.radius)]
            if on_circle:
                span = compass_span(circle.radius)
                for index, point in enumerate(on_circle):
                    heading = math.degrees(math.atan2(point[1] - circle.center[1], point[0] - circle.center[0]))
                    self.add(draw_circle(parsed(heading - span, heading + span, text if index == 0 else ""), self.rows, label_mode))
                return
        self.add(draw_circle(parsed(circle.start, circle.end, text), self.rows, label_mode))

    def _sector(self, circle: GCircle, built: Built, text: str, label_mode, grid) -> None:
        """Zeichnet einen Kreissektor als geschlossene Form aus beiden Radien und dem Bogen.

        Args:
            circle: Der Sektor.
            built: Objekt samt Stil.
            text: Label-Text, steht auf der Mittellinie bei 0,6 des Radius.
            label_mode: Sichtbarkeit nur fürs Label.
            grid: ``(cx, cy, rx, ry)`` in Mathe-Rasterkoordinaten.
        """
        style, mode = built.style, built.show
        cx, cy, rx, ry = grid
        center = to_svg(cx, cy, self.rows)
        first = self.svg(add(circle.center, _scaled(direction(circle.start), circle.radius)))
        second = self.svg(add(circle.center, _scaled(direction(circle.end), circle.radius)))
        sweep = (circle.end - circle.start) % 360.0 or 360.0
        path = sector_path(center, rx, ry, first, second, 1 if sweep > 180.0 else 0)
        self.shapes.append(f"<path class='grid-sector grid-mode-{mode}'{_svg_shape_style_attr(style.color, style.thickness, style.fill)} d='{path}' />")
        middle = self.svg(add(circle.center, _scaled(direction(circle.start + sweep / 2), circle.radius * 0.6)))
        self.obstacles.extend(polyline_obstacles((center, first, second), TIER_LINE, stroke_pad(style.thickness or 1.1), closed=True))
        if text:
            self.labels.append(LabelSpec(
                text=text, css_class=f"grid-circle-label grid-mode-{label_mode or mode}", x=middle[0], y=middle[1],
                kind="area", anchor=middle, style_attr=_svg_fill_style_attr(style.color),
            ))

    def _angle(self, angle: GAngle, built: Built, text: str, label_mode) -> None:
        """Zeichnet einen Winkelbogen.

        Die Richtungen der Schenkel werden im gezeichneten Raum bestimmt, damit der Bogen auch bei
        ungleichen Schritten zwischen den gezeichneten Schenkeln liegt. Ein rechter Winkel (nach
        dem gerechneten Maß) trägt entweder den Punkt oder sein Maß: Steht das Maß da oder ist
        es eine Lücke (`names_measure`), entfällt der Punkt, der sonst die Lücke verriete. Ein
        anderes Label (etwa ein Name) steht hinter dem kleinen Bogen mit Punkt.

        Args:
            angle: Der Winkel.
            built: Objekt samt Stil.
            text: Label-Text. Er steht im Winkel: auf der Winkelhalbierenden, im Bogen, wenn
                der dafür nicht zu groß wird (`angle_label_fit`), und als Flächenlabel im
                Winkelsektor, damit das Label-Layout ihn nicht aus dem Winkel schiebt.
            label_mode: Sichtbarkeit nur fürs Label.
        """
        style, mode = built.style, built.show
        vertex = self.svg(angle.vertex)
        first = self.svg(add(angle.vertex, direction(angle.start)))
        second = self.svg(add(angle.vertex, direction(angle.start + angle.measure)))
        start = svg_heading(vertex, first)
        sweep = (svg_heading(vertex, second) - start) % 360.0
        dot = abs(angle.measure - 90.0) < 1e-6 and not names_measure(style.label)
        radius, distance = ANGLE_RADIUS, 0.0
        if text:
            font = LABEL_ANCHORS["grid-angle-label"][2]
            size = (estimate_text_width(text, font) / 2, font * TEXT_HEIGHT_FACTOR / 2)
            radius, distance = angle_label_fit(start, sweep, *size, style.marks, inside=not dot)
        shapes, obstacles = angle_mark(vertex, start, sweep, style.marks, mode, style.color, style.thickness, style.fill, dot, radius)
        self.shapes.extend(shapes)
        self.obstacles.extend(obstacles)
        if text:
            position = svg_polar(vertex, distance, start + sweep / 2)
            self.labels.append(LabelSpec(
                text=text, css_class=f"grid-angle-label grid-mode-{label_mode or mode}", x=position[0], y=position[1],
                kind="area", anchor=position, style_attr=_svg_fill_style_attr(style.color),
                area=angle_label_area(vertex, start, sweep, distance),
            ))


def _scaled(vector, factor):
    """Vektor mal Zahl.

    Args:
        vector: Der Vektor.
        factor: Der Faktor.

    Returns:
        Den gestreckten Vektor.
    """
    return vector[0] * factor, vector[1] * factor


def render_construction_section(raw_entries, coord_system, frame, include_solutions, options=None):
    """Sektionsrenderer für `construction`: liefert `(shapes, label_specs, obstacles)`.

    Fehlerhafte Zeilen zeichnen nichts (ihre Diagnosen kommen vom Validator); der Renderer
    wirft nie. Kein Text (etwa eine YAML-Liste statt ``|``-Literal) ergibt nichts.

    Args:
        raw_entries: Inhalt der Sektion (Text, eine Anweisung je Zeile).
        coord_system: Umrechnung Objekt- → Mathe-Rasterkoordinaten.
        frame: Rahmen (sichtbarer Bereich, Höhe).
        include_solutions: ``True`` für die Lösung.
        options: Blockoptionen (`unit`).

    Returns:
        SVG-Formen, Label-Beschreibungen und Hindernisse fürs Label-Layout.
    """
    if not isinstance(raw_entries, str):
        return [], [], []
    unit = str((options or {}).get("unit") or "").strip()
    result = evaluate_construction(raw_entries)
    painter = _Painter(coord_system, frame, include_solutions, unit, result.objects)
    for built in result.objects:
        painter.draw(built)
    return painter.shapes, painter.labels, painter.obstacles

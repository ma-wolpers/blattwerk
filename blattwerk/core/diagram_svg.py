"""Zeichenfläche der Diagrammblöcke: SVG-Formen und HTML-Beschriftungen.

Warum `foreignObject` für Beschriftungen: Text soll Inline-Markup, Formeln und
Lücken beherrschen wie überall in Blattwerk (`diagram_text.render_cell`) und trotzdem
mit dem Diagramm mitskalieren. Der Spike in Chromium-PDF hat das bestätigt.

Farben sind flache Abstufungen aus dem Farbprofil (`.diagram-tone-1` bis `-4` in
`worksheet.css`), dazu ein flacher farbiger Versatz in Form des Objekts, ohne Verläufe und
ohne Unschärfe. Wo Farben Dinge auseinanderhalten, gibt es
mehrere (`DATA_TONES`). Text und Lücken stehen immer auf hellem Grund. Im Schwarz-Weiß-Profil
ist alles grau, und keine Farbe trägt allein Bedeutung. Der Hintergrund von Formen, die Linien überdecken, ist `--diagram-paper`.
"""

from __future__ import annotations

import itertools
import math
import re
from html import escape

from ..styles.css_length import normalize_css_length
from .answer_grid_label_model import estimate_text_width
from .diagram_text import Cell, plain_cell, render_cell

FONT_PX = 13.0
LINE_HEIGHT = 17.0
"""Zeilenhöhe in Einheiten der Zeichenfläche (`.diagram-label` setzt dieselbe Schrift)."""
DATA_TONES = tuple(f"diagram-data-{index}" for index in range(1, 9))
"""Mehrere Farben für Blöcke, in denen Farben Dinge auseinanderhalten (`diagram_palette`)."""
OFFSET = 3.0
"""Farbiger Versatz getönter Formen nach rechts unten."""
_DATA_TONE_RE = re.compile(r"diagram-data-(\d)")
_TONE_RE = re.compile(r"diagram-tone-(\d)")
ARROW_LENGTH = 10.0
ARROW_HALF_WIDTH = 4.5
_MATH_RE = re.compile(r"\$+([^$]*)\$+")


def _visible_math(match: re.Match) -> str:
    """Formelquelltext ohne Befehle und Klammern, ungefähr das, was man davon sieht."""
    return re.sub(r"\\[a-zA-Z]+|[{}^_]", "", match.group(1))


def text_width(text: str) -> float:
    """Geschätzte Breite von `text` auf der Zeichenfläche (eher zu groß als zu klein).

    Formeln zählen ohne ihre LaTeX-Befehle, sonst säßen Beschriftungen wie `$\\frac{1}{2}$`
    weit neben ihrer Kante.
    """
    return estimate_text_width(_MATH_RE.sub(_visible_math, str(text)), FONT_PX)


def balanced_lines(text: str, limit: float, max_lines: int = 3) -> list[str]:
    """Bricht `text` an Leerzeichen in möglichst wenige, möglichst gleich breite Zeilen.

    Eine weitere Zeile kommt erst hinzu, wenn sonst eine Zeile breiter als `limit` wäre,
    höchstens `max_lines`. Wörter bleiben ganz. Gleich breite Zeilen sehen in Rauten und
    Ovalen ruhiger aus als der gierige Umbruch, der die erste Zeile vollstopft.

    Die Zeilen dienen der Größenschätzung; gesetzt wird der ganze Text mit `wrap=True`
    in der Breite der breitesten Zeile. Weil `text_width` eher zu groß schätzt, bricht
    der Browser höchstens so oft um wie geschätzt.
    """
    words = str(text).split()
    best = [" ".join(words)]
    for count in range(2, min(max_lines, len(words)) + 1):
        if max(text_width(line) for line in best) <= limit:
            break
        cuts = itertools.combinations(range(1, len(words)), count - 1)
        splits = ([" ".join(words[a:b]) for a, b in zip((0, *cut), (*cut, len(words)))] for cut in cuts)
        best = min(splits, key=lambda lines: max(text_width(line) for line in lines))
    return best


def width_style(options) -> str:
    """CSS-Fragment für die Option `width`, leer bei fehlendem oder ungültigem Wert.

    Gültig ist, was `styles.css_length` als CSS-Länge liest; alles andere landet nie im `style`.
    """
    width = normalize_css_length((options or {}).get("width"))
    return f"width:{width};" if width else ""


def _attr(value: float) -> str:
    """Koordinate kompakt und stabil formatieren (gleiche Eingabe, gleiche Ausgabe)."""
    return f"{value:.1f}".rstrip("0").rstrip(".")


def _points(points) -> str:
    """Punktliste für `points=`."""
    return " ".join(f"{_attr(x)},{_attr(y)}" for x, y in points)


def _offset_class(css: str) -> str:
    """Klasse des farbigen Versatzes zu einer Form, leer ohne Versatz.

    `diagram-flat` schließt Teile aus, die in einer anderen Form liegen. `diagram-lift` gibt auch
    ungetönten Formen einen Versatz.
    """
    if "diagram-flat" in css:
        return ""
    data = _DATA_TONE_RE.search(css)
    if data:
        return f"diagram-offset diagram-offset-data-{data.group(1)}"
    tone = _TONE_RE.search(css)
    if tone:
        return f"diagram-offset diagram-offset-{'second' if int(tone.group(1)) % 2 == 0 else 'main'}"
    return "diagram-offset diagram-offset-main" if "diagram-lift" in css else ""


class Canvas:
    """Sammelt Formen und Beschriftungen und erzeugt daraus den fertigen Block.

    Args:
        include_solutions: Lösungsfassung (entscheidet über die Lückendarstellung).
    """

    def __init__(self, include_solutions: bool = False):
        """Legt eine leere Zeichenfläche an; die Größe ergibt sich beim Abschluss."""
        self.include_solutions = include_solutions
        self.parts: list[str] = []
        self.has_gap = False

    def _shape(self, tag: str, attributes: str, css: str = "diagram-line") -> None:
        """Hängt ein SVG-Element an, getönte Formen mit ihrem farbigen Versatz dahinter.

        Der Versatz ist dieselbe Form mit denselben Maßen und Ecken, nur verschoben.
        """
        offset = _offset_class(css)
        if offset:
            self.parts.append(f"<{tag} class='{offset}' {attributes} transform='translate({_attr(OFFSET)} {_attr(OFFSET)})' />")
        self.parts.append(f"<{tag} class='{css}' {attributes} />")

    def standing_offset(self, cx, top, width, bottom, data_tone: str) -> None:
        """Versatz einer Form, die auf einer Grundlinie steht, etwa eines Balkens.

        Er rückt nach rechts und unten, endet aber an `bottom` und ragt nie unter die Achse.
        """
        height = bottom - top - OFFSET
        if height > 0:
            self.parts.append(
                f"<rect class='{_offset_class(data_tone)}' x='{_attr(cx - width / 2 + OFFSET)}' y='{_attr(top + OFFSET)}' "
                f"width='{_attr(width)}' height='{_attr(height)}' />"
            )

    def line(self, x1, y1, x2, y2, dashed: bool = False, css: str = "") -> None:
        """Gerade Linie, optional gestrichelt oder mit eigener Klasse (`diagram-accent`)."""
        css = css or ("diagram-line diagram-dashed" if dashed else "diagram-line")
        self._shape("line", f"x1='{_attr(x1)}' y1='{_attr(y1)}' x2='{_attr(x2)}' y2='{_attr(y2)}'", css)

    def polyline(self, points, dashed: bool = False) -> None:
        """Streckenzug durch `points`."""
        css = "diagram-line diagram-dashed" if dashed else "diagram-line"
        self._shape("polyline", f"points='{_points(points)}'", css)

    def sector(self, cx, cy, radius, start, end, css: str) -> None:
        """Kreissektor von Winkel `start` bis `end` im Bogenmaß."""
        x1, y1 = cx + radius * math.cos(start), cy + radius * math.sin(start)
        x2, y2 = cx + radius * math.cos(end), cy + radius * math.sin(end)
        large = 1 if end - start > math.pi else 0
        data = f"M {_attr(cx)} {_attr(cy)} L {_attr(x1)} {_attr(y1)} A {_attr(radius)} {_attr(radius)} 0 {large} 1 {_attr(x2)} {_attr(y2)} Z"
        self.path(data, css=f"{css} diagram-flat")

    def path(self, data: str, dashed: bool = False, css: str = "") -> None:
        """Beliebiger SVG-Pfad (z. B. Kurven für Schleifen), optional mit eigener Füllklasse."""
        css = css or ("diagram-line diagram-dashed" if dashed else "diagram-line")
        self._shape("path", f"d='{data}'", css)

    def rect(self, cx, cy, width, height, radius: float = 0.0, css: str = "diagram-line") -> None:
        """Rechteck um den Mittelpunkt `(cx, cy)`."""
        corner = f" rx='{_attr(radius)}'" if radius else ""
        self._shape(
            "rect",
            f"x='{_attr(cx - width / 2)}' y='{_attr(cy - height / 2)}' width='{_attr(width)}' height='{_attr(height)}'{corner}",
            css,
        )

    def ellipse(self, cx, cy, rx, ry, css: str = "diagram-shape") -> None:
        """Ellipse (mit Papierfüllung, damit sie Linien überdeckt)."""
        self._shape("ellipse", f"cx='{_attr(cx)}' cy='{_attr(cy)}' rx='{_attr(rx)}' ry='{_attr(ry)}'", css)

    def polygon(self, points, css: str = "diagram-shape") -> None:
        """Geschlossenes Vieleck (mit Papierfüllung)."""
        self._shape("polygon", f"points='{_points(points)}'", css)

    def arrow(self, tip, tail, kind: str = "open") -> None:
        """Pfeilspitze an `tip`, ausgerichtet von `tail` nach `tip`.

        Args:
            tip: Spitze.
            tail: Punkt auf der Linie davor (bestimmt nur die Richtung).
            kind: `open` (zwei Striche), `solid` (gefüllt) oder `hollow` (Dreieck mit
                Papierfüllung, für Vererbung).
        """
        angle = math.atan2(tip[1] - tail[1], tip[0] - tail[0])
        base_x = tip[0] - ARROW_LENGTH * math.cos(angle)
        base_y = tip[1] - ARROW_LENGTH * math.sin(angle)
        left = (base_x + ARROW_HALF_WIDTH * math.sin(angle), base_y - ARROW_HALF_WIDTH * math.cos(angle))
        right = (base_x - ARROW_HALF_WIDTH * math.sin(angle), base_y + ARROW_HALF_WIDTH * math.cos(angle))
        if kind == "open":
            self.polyline([left, tip, right])
        elif kind == "solid":
            self.polygon([left, tip, right], "diagram-solid")
        else:
            self.polygon([left, tip, right], "diagram-shape")

    def label(self, content, cx, cy, width, height=LINE_HEIGHT, align: str = "center", wrap: bool = False, weight: str = "", anchor: str = "", rotate: float = 0.0, css: str = "") -> None:
        """Beschriftung als `foreignObject`, zentriert um `(cx, cy)`.

        Args:
            content: `Cell` oder reiner Text (wird zur Zelle ohne Marker).
            cx: Mittelpunkt x.
            cy: Mittelpunkt y.
            width: Breite des Felds.
            height: Höhe des Felds.
            align: `center`, `left` oder `right`.
            wrap: Text darf umbrechen (sonst bleibt er einzeilig und läuft über).
            weight: `bold` für Überschriften.
            anchor: `top` oder `bottom` hält den Text an dieser Feldkante, damit
                Beschriftungen auf gleicher Höhe beginnen, auch wenn das Feld höher ist als nötig.
            rotate: Drehung in Grad um `(cx, cy)` im Uhrzeigersinn, etwa damit Text zum Rand hin
                lesbar ist (Placemat); `width`/`height` gelten vor der Drehung.
            css: Zusätzliche Klassen des Felds, etwa `written-ghost` für grau gesetzte Ziffern.
        """
        cell = content if isinstance(content, Cell) else plain_cell(str(content))
        html, has_gap = render_cell(cell, self.include_solutions)
        if not html:
            return
        self.has_gap = self.has_gap or has_gap
        classes = ["diagram-label", f"diagram-{align}"]
        if wrap:
            classes.append("diagram-wrap")
        if weight == "bold":
            classes.append("diagram-bold")
        if anchor:
            classes.append(f"diagram-anchor-{anchor}")
        if has_gap:
            classes.append("diagram-gap")
        if css:
            classes.append(css)
        turn = f"<g transform='rotate({_attr(rotate)} {_attr(cx)} {_attr(cy)})'>" if rotate else ""
        self.parts.append(
            f"{turn}<foreignObject x='{_attr(cx - width / 2)}' y='{_attr(cy - height / 2)}' width='{_attr(width)}' height='{_attr(height)}'>"
            f"<div xmlns='http://www.w3.org/1999/xhtml' class='{' '.join(classes)}'><span>{html}</span></div></foreignObject>{'</g>' if rotate else ''}"
        )

    def shift(self, dx: float, dy: float) -> None:
        """Verschiebt alles bisher Gezeichnete, etwa um oben Platz für einen Titel zu schaffen.

        Spätere Formen und Beschriftungen liegen wieder im unverschobenen Koordinatensystem.

        Args:
            dx: Verschiebung nach rechts.
            dy: Verschiebung nach unten.
        """
        self.parts = [f"<g transform='translate({_attr(dx)} {_attr(dy)})'>", *self.parts, "</g>"]

    def finish(self, name: str, options, width: float, height: float, header: str = "") -> str:
        """Schließt den Block ab.

        Args:
            name: Blockname (für die CSS-Klasse).
            options: Blockoptionen (`width`).
            width: Breite der Zeichenfläche; so breit wird das Diagramm höchstens.
            height: Höhe der Zeichenfläche.
            header: Fertiges HTML über dem Diagramm.
        """
        # Nie größer als die natürliche Breite, sonst wüchse die Schrift mit.
        size = f"{width_style(options) or f'width:{_attr(width)}px;'}max-width:min(100%,{_attr(width)}px);"
        return (
            f"<div class='diagram diagram-{escape(name)}'>{header}"
            f"<svg class='diagram-svg' style='{size}' viewBox='0 0 {_attr(width)} {_attr(height)}' xmlns='http://www.w3.org/2000/svg'>"
            f"{''.join(self.parts)}</svg></div>"
        )

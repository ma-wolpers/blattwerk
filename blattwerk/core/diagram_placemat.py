"""`:::placemat`: Placemat (Platzdeckchen) für 2 bis 6 Personen, volle Breite.

Syntax: Der Blockinhalt ist der Text im Mittelfeld (Arbeitsauftrag oder Platz für das
gemeinsame Ergebnis); ohne Inhalt bleibt die Mitte leer. `students=4` (2 bis 6) teilt den
Rand in so viele Felder, jedes mit „Person 1“ … zum Rand hin lesbar beschriftet.
`height=12cm` ist die Höhe bei voller Seitenbreite.

Geometrie: Das Mittelfeld ist das verkleinerte Außenrechteck. Eine Feldgrenze verbindet
auf beiden Rechtecken den Punkt mit demselben Umfangsanteil, deshalb treffen bei vier
Personen die Grenzen genau die Ecken; bei anderen Zahlen beginnt die erste Grenze oben mittig.
"""

from __future__ import annotations

from ..styles.css_length import css_length_to_cm
from .diagram_svg import LINE_HEIGHT, Canvas
from .diagram_text import ParseIssue, iter_source_lines, make_cell, option_count

MIN_STUDENTS, MAX_STUDENTS = 2, 6
_DEFAULT_STUDENTS = 4
_PAGE_CM = 17.0
"""Angenommene Satzbreite in cm: daraus folgt das Seitenverhältnis für `height`."""
_DEFAULT_HEIGHT_CM = 12.0
_WIDTH = 640.0
"""Ungefähr die Satzbreite in px, damit die Schrift beim Einpassen nicht schrumpft."""
_INNER = 0.4
"""Mittelfeld als Anteil des Außenrechtecks."""


def parse(content) -> tuple[list, list[ParseIssue]]:
    """Liest die Zeilen des Mittelfelds als Zellen, mit Lücken und Zeilenmarkern.

    Args:
        content: Blockinhalt (Arbeitsauftrag oder Leitfrage in der Mitte).

    Returns:
        ``(zellen, [])``; der Parser kennt keine Fehler.
    """
    return [make_cell(source.text, source.show) for source in iter_source_lines(content)], []


def is_empty(_options, _model) -> bool:
    """Nie leer: Ein Placemat ohne Mitteltext ist die leere Vorlage und wird gezeichnet.

    Args:
        _options: Blockoptionen (ungenutzt).
        _model: Zellen (ungenutzt).
    """
    return False


def _students(options) -> int | None:
    """Personenzahl aus `students`, ohne Angabe der Standard.

    Args:
        options: Blockoptionen.

    Returns:
        Zahl von `MIN_STUDENTS` bis `MAX_STUDENTS` oder ``None`` bei ungültiger Angabe
        (dann meldet `check` `PM002`, und der Renderer nimmt den Standard).

    Example:
        >>> _students({'students': '4'}), _students({'students': '9'})
        (4, None)
    """
    return option_count(options, "students", _DEFAULT_STUDENTS, MIN_STUDENTS, MAX_STUDENTS)


def check(collect, options, _model) -> None:
    """Meldet `PM002` (Fehler), wenn `students` keine Zahl von 2 bis 6 ist.

    Args:
        collect: Diagnose-Sammler.
        options: Blockoptionen.
        _model: Zellen (ungenutzt).
    """
    if _students(options) is None:
        collect.add("PM002", f"`students` muss eine Zahl von {MIN_STUDENTS} bis {MAX_STUDENTS} sein.", anchor="PM002")


def _height(options) -> float:
    """Höhe der Zeichenfläche in SVG-Einheiten aus `height` (CSS-Länge).

    Die Fläche ist `_WIDTH` breit und füllt die Satzbreite; die Höhe wird im selben
    Verhältnis umgerechnet und auf 4 bis 25 cm begrenzt, damit das Placemat auf eine Seite
    passt und die Außenfelder Schreibraum behalten.

    Args:
        options: Blockoptionen.
    """
    centimeters = css_length_to_cm((options or {}).get("height")) or _DEFAULT_HEIGHT_CM
    return _WIDTH * min(max(centimeters, 4.0), 25.0) / _PAGE_CM


def _perimeter_point(left, top, width, height, fraction):
    """Punkt auf dem Rechteckrand beim Umfangsanteil `fraction` (0 = links oben, im Uhrzeigersinn).

    Liefert außerdem die Seite (`top`, `right`, `bottom`, `left`) für die Textdrehung.
    """
    distance = (fraction % 1.0) * 2 * (width + height)
    for side, length in (("top", width), ("right", height), ("bottom", width), ("left", height)):
        if distance <= length:
            break
        distance -= length
    if side == "top":
        return (left + distance, top), side
    if side == "right":
        return (left + width, top + distance), side
    if side == "bottom":
        return (left + width - distance, top + height), side
    return (left, top + height - distance), side


_ROTATION = {"top": 180.0, "right": -90.0, "bottom": 0.0, "left": 90.0}
"""Drehung je Seite, damit die Beschriftung für die Person an dieser Seite aufrecht steht."""


def _boundaries(count: int, width: float, height: float) -> list[float]:
    """Umfangsanteile der Feldgrenzen.

    Bei vier Personen genau die Ecken (beim Rechteck liegen sie nicht bei Vierteln),
    sonst gleich lange Randstücke ab oben mittig.
    """
    perimeter = 2 * (width + height)
    if count == 4:
        return [0.0, width / perimeter, (width + height) / perimeter, (2 * width + height) / perimeter]
    return [width / 2 / perimeter + index / count for index in range(count)]


def render(options, content, include_solutions=False) -> str:
    """Zeichnet Rand, Mittelfeld, Feldgrenzen und die Beschriftungen „Person n“.

    Die Feldgrenzen laufen von den Ecken des Mittelfelds zum Rand, verteilt nach Umfang;
    jede Beschriftung ist zur nächsten Außenkante gedreht, damit jede Person ihr Feld von
    ihrem Platz aus lesen kann.

    Args:
        options: Blockoptionen (`students`, `height`).
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        SVG-HTML.
    """
    cells, _issues = parse(content)
    count = _students(options) or _DEFAULT_STUDENTS
    height = _height(options)
    inner_w, inner_h = _WIDTH * _INNER, height * _INNER
    inner_left, inner_top = (_WIDTH - inner_w) / 2, (height - inner_h) / 2
    outer = (1.0, 1.0, _WIDTH - 2, height - 2)
    inner = (inner_left, inner_top, inner_w, inner_h)
    canvas = Canvas(include_solutions)
    canvas.rect(_WIDTH / 2, height / 2, _WIDTH - 2, height - 2, radius=12.0)
    canvas.rect(_WIDTH / 2, height / 2, inner_w, inner_h, radius=8.0, css="diagram-tone-1")
    bounds = _boundaries(count, _WIDTH, height)
    for index, fraction in enumerate(bounds):
        (x1, y1), _side = _perimeter_point(*inner, fraction)
        (x2, y2), _side = _perimeter_point(*outer, fraction)
        canvas.line(x1, y1, x2, y2)
        following = bounds[(index + 1) % count] + (1.0 if index + 1 == count else 0.0)
        middle = (fraction + following) / 2
        (ox, oy), side = _perimeter_point(*outer, middle)
        (ix, iy), _side = _perimeter_point(*inner, middle)
        # Ein Drittel vom Rand zur Mitte: sicher im Feld, auch nahe einer Ecke.
        canvas.label(f"Person {index + 1}", ox + (ix - ox) / 3, oy + (iy - oy) / 3, 160, LINE_HEIGHT * 1.4, rotate=_ROTATION[side])
    line_height = LINE_HEIGHT * 1.3
    first = height / 2 - (len(cells) - 1) * line_height / 2
    for row, cell in enumerate(cells):
        canvas.label(cell, _WIDTH / 2, first + row * line_height, inner_w - 24, line_height, wrap=True)
    return canvas.finish("placemat", options, _WIDTH, height)

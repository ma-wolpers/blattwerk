"""Zeichnen und gemeinsame Prüfungen der schriftlichen Rechenblöcke auf `diagram_svg.Canvas`.

Gemeinsam für `:::longdivision` und `:::longmultiplication`: Die Blöcke liefern je
Aufgabe ein `diagram_written_model.Scheme`, `diagram_written_gaps` entscheidet, was im
Arbeitsblatt fehlt, und dieses Modul zeichnet Kästchen, Zeichen, Striche, Tönung und Pfeile.

* Ein Kästchen ist `DEFAULT_GRID_SCALE` groß (0,5 cm wie im Rechenheft und bei `:::grid`).
  Die Aufgaben werden zeilenweise nach Druckbreite gepackt (oder `cols` je Zeile).
* Ziffernlücken bekommen einen Kästchenrahmen. Bei ``steps``/``all`` fehlen im Arbeitsblatt
  auch Striche, Tönung und Pfeile (sie verrieten die Struktur); das leere Feld ist dann für
  alle Aufgaben des Blocks gleich groß, damit es die Länge nicht verrät.
* `colors` tönt die Kästchen je Schritt mit den Datenfarben (im S/W-Profil Grau), `arrows`
  zeichnet die senkrechten Pfeile des Schemas.
"""

from __future__ import annotations

from typing import Callable

from ..styles.css_length import css_length_to_cm
from .blatt_validator_constants import DEFAULT_GRID_SCALE
from .diagram_block_catalog import WRITTEN_DEFAULT_COUNT
from .diagram_svg import DATA_TONES, Canvas
from .diagram_text import Cell, catalog_choice, option_flag, option_int, row_label
from .diagram_written_gaps import MAX_CHECKED_GAPS, STRUCTURE_HIDING, Hidden, ambiguity, digit_candidates, hidden_for, task_mode
from .diagram_written_model import MAX_DIGITS, Glyph, Scheme, Task
from .layout_runtime_context import printable_width_cm

CELL_CM = css_length_to_cm(DEFAULT_GRID_SCALE) or 0.5
CELL = CELL_CM / 2.54 * 96.0
"""Kästchenseite in Einheiten der Zeichenfläche (CSS-Pixel), damit 1 Kästchen = 0,5 cm."""
_TASK_GAP = 2
_LABEL_COLS = 2


def _center(x0: float, y0: float, glyph: Glyph) -> tuple[float, float]:
    """Mittelpunkt des Kästchens einer Glyphe."""
    return x0 + (glyph.col + 0.5) * CELL, y0 + (glyph.row + 0.5) * CELL


def _draw_decorations(canvas: Canvas, scheme: Scheme, x0: float, y0: float, options, hidden: Hidden, structure_hidden: bool, include_solutions: bool) -> None:
    """Tönung je Schritt, Striche und Pfeile (unter den Zeichen)."""
    if option_flag(options, "colors") and not structure_hidden:
        for glyph in scheme.glyphs:
            if glyph.step is not None and not glyph.is_comma and glyph.part != "ghost":
                canvas.rect(*_center(x0, y0, glyph), CELL, CELL, css=f"{DATA_TONES[glyph.step % len(DATA_TONES)]} diagram-flat")
    for rule in scheme.rules:
        if include_solutions or rule.part not in hidden.parts:
            y = y0 + (rule.row + 1) * CELL
            canvas.line(x0 + rule.col_from * CELL, y, x0 + (rule.col_to + 1) * CELL, y, css="diagram-line written-rule")
    if option_flag(options, "arrows") and not structure_hidden:
        for arrow in scheme.arrows:
            x = x0 + (arrow.col + 0.5) * CELL
            top, tip = y0 + (arrow.row_from + 1) * CELL + 1, y0 + arrow.row_to * CELL + 1
            canvas.line(x, top, x, tip, css="diagram-line written-arrow")
            canvas.arrow((x, tip), (x, tip - 1), "solid")


def _draw_task(canvas: Canvas, scheme: Scheme, x0: float, y0: float, options, mode: str, hidden: Hidden, include_solutions: bool) -> None:
    """Zeichnet ein Schema mit linker oberer Ecke `(x0, y0)`.

    Lücken laufen über `render_cell`: im Arbeitsblatt unsichtbar und platzhaltend, in der
    Lösung farbig. Kommas sitzen unten rechts im Kästchen ihrer Ziffer.
    """
    _draw_decorations(canvas, scheme, x0, y0, options, hidden, mode in STRUCTURE_HIDING and not include_solutions, include_solutions)
    for glyph in scheme.glyphs:
        hide = hidden.hides(glyph)
        cell = Cell(({"text": glyph.text, "show": "solution" if hide else "both"},))
        cx, cy = _center(x0, y0, glyph)
        if hide and not include_solutions and not glyph.is_comma and glyph.part not in hidden.parts:
            canvas.rect(cx, cy, CELL - 3, CELL - 3, css="written-gap diagram-flat")
        if glyph.is_comma:
            canvas.label(cell, cx + CELL * 0.3, cy + CELL * 0.15, CELL * 0.4, CELL, css=_glyph_css(glyph))
        else:
            canvas.label(cell, cx, cy, CELL, CELL, css=_glyph_css(glyph))


def _glyph_css(glyph: Glyph) -> str:
    """Zusatzklassen: Zeichen in Kästchengröße, gedachte Nullen grau, Kommas fett."""
    css = "written-glyph written-ghost" if glyph.part == "ghost" else "written-glyph"
    return f"{css} written-comma" if glyph.is_comma else css


def _positions(options, sizes: list[tuple[int, int]], label_cols: int) -> tuple[list[tuple[int, int]], int, int]:
    """Packt die Aufgaben zeilenweise nach Druckbreite (oder `cols` je Zeile).

    Returns:
        (linke obere Kästchen je Aufgabe, Breite, Höhe der Fläche in Kästchen), mit einem
        Kästchen Rand rundherum.
    """
    per_row = option_int(options, "cols", 0)
    available = max(1, int(printable_width_cm(options) / CELL_CM)) - 2
    positions, x, y, row_height, in_row, width = [], 1, 1, 0, 0, 0
    for w, h in sizes:
        w += label_cols
        if in_row and ((per_row and in_row >= per_row) or (not per_row and x + w > available + 1)):
            x, y, row_height, in_row = 1, y + row_height + 1, 0, 0
        positions.append((x, y))
        width = max(width, x + w)
        x, row_height, in_row = x + w + _TASK_GAP, max(row_height, h), in_row + 1
    return positions, width + 1, y + row_height + 1


def render_common(name: str, options, tasks: list[Task], schemes: list[Scheme | None], include_solutions: bool) -> str:
    """Rendert alle rechenbaren Aufgaben eines Blocks als eine Kästchenfläche.

    Args:
        name: Blockname (CSS-Klasse).
        options: Blockoptionen.
        tasks: Aufgaben in Blockreihenfolge.
        schemes: Schema je Aufgabe, ``None`` für nicht rechenbare (fallen weg).
        include_solutions: Lösungsfassung.
    """
    items = [(task, scheme) for task, scheme in zip(tasks, schemes) if scheme is not None]
    if not items:
        return ""
    style = catalog_choice(options, name, "labels")
    label_cols = _LABEL_COLS if style != "none" else 0
    full = (max(s.cols for _t, s in items), max(s.rows for _t, s in items))
    modes = [task_mode(options, task) for task, _s in items]
    sizes = [full if mode == "all" else (scheme.cols, scheme.rows) for mode, (_t, scheme) in zip(modes, items)]
    positions, width, height = _positions(options, sizes, label_cols)
    canvas = Canvas(include_solutions)
    if option_flag(options, "grid") is not False:
        for col in range(width + 1):
            canvas.line(col * CELL, 0, col * CELL, height * CELL, css="written-grid")
        for row in range(height + 1):
            canvas.line(0, row * CELL, width * CELL, row * CELL, css="written-grid")
    for index, ((task, scheme), mode, (x, y)) in enumerate(zip(items, modes, positions)):
        if label_cols:
            canvas.label(row_label(index, style), (x + 0.75) * CELL, (y + 0.5) * CELL, 1.5 * CELL, CELL, align="right")
        _draw_task(canvas, scheme, (x + label_cols) * CELL, y * CELL, options, mode, hidden_for(options, task, scheme), include_solutions)
    return canvas.finish(name, options, width * CELL, height * CELL)


def check_common(collect, options, tasks: list[Task], build: Callable[[Task], Scheme | None], codes: dict[str, str]) -> None:
    """Gemeinsame Prüfungen beider Rechenblöcke.

    Args:
        collect: `DiagnosticCollector`.
        options: Blockoptionen.
        tasks: Aufgaben.
        build: Baut das Schema einer Aufgabe wie der Block.
        codes: Codes je Prüfung: ``wrong`` falsches ``= …``, ``ambiguous`` mehrdeutige
            Operandenlücken, ``count`` zu großes `count`, ``length`` zu lange Zahlen,
            ``unchecked`` zu viele Operandenlücken zum Prüfen.
    """
    count = option_int(options, "count", WRITTEN_DEFAULT_COUNT)
    for task in tasks:
        line = f":{task.line}"
        numbers = [task.left, task.right] + ([task.given] if task.given else [])
        if any(len(number.digits) > MAX_DIGITS for number in numbers):
            collect.add(codes["length"], f"`{task.text}`: Zahlen mit mehr als {MAX_DIGITS} Ziffern passen nicht aufs Blatt.", "error", codes["length"] + line)
        scheme = build(task)
        if scheme is None:
            continue
        given_remainder = task.given_remainder.value if task.given_remainder else 0
        if task.given is not None and not scheme.open_end and (task.given.value != scheme.value or given_remainder != scheme.remainder):
            collect.add(codes["wrong"], f"`{task.text}`: Das angegebene Ergebnis stimmt nicht mit der Rechnung überein.", "error", codes["wrong"] + line)
        candidates = len(digit_candidates(scheme))
        if task_mode(options, task) == "digits" and count > candidates:
            collect.add(codes["count"], f"`{task.text}` hat nur {candidates} Ziffern zum Ausblenden, `count={count}` blendet alle aus.", "warning", codes["count"] + line)
        if task.operand_gaps > MAX_CHECKED_GAPS:
            collect.add(codes["unchecked"], f"`{task.text}`: Mehr als {MAX_CHECKED_GAPS} Lücken in den Zahlen der Aufgabe; Blattwerk prüft nicht, ob sie eindeutig lösbar sind.", "warning", codes["unchecked"] + line)
        else:
            matches = ambiguity(options, task, build)
            if matches is not None and matches > 1:
                collect.add(codes["ambiguous"], f"`{task.text}`: Die Lücken in den Zahlen der Aufgabe haben {matches} mögliche Lösungen.", "warning", codes["ambiguous"] + line)


def render_block(name: str, options, content, include_solutions: bool, parse, builder) -> str:
    """Einstieg `render` eines schriftlichen Rechenblocks: lesen, Schemata bauen, zeichnen.

    Args:
        name: Blockname für CSS und Beschriftung (`longdivision`, `longmultiplication`).
        options: Blockoptionen.
        content: Blockinhalt.
        include_solutions: Lösungsfassung.
        parse: `parse(content) -> (tasks, issues)` des Blocks.
        builder: `builder(options) -> (task -> Scheme | None)`, der Rechenweg des Blocks.
    """
    options = options or {}
    tasks, _issues = parse(content)
    return render_common(name, options, tasks, [builder(options)(task) for task in tasks], include_solutions)


def estimate_block(options, content, parse, builder) -> float:
    """Einstieg `estimate_weight` eines schriftlichen Rechenblocks, gemeinsam für alle Verfahren.

    Args:
        options: Blockoptionen.
        content: Blockinhalt.
        parse: Parser des Verfahrens, ``parse(content) -> (aufgaben, issues)``.
        builder: ``builder(options)`` liefert eine Funktion Aufgabe → Schema (oder ``None``).

    Returns:
        Layoutgewicht über alle Aufgaben.
    """
    options = options or {}
    tasks, _issues = parse(content)
    return estimate_common(options, [builder(options)(task) for task in tasks])


def estimate_common(options, schemes: list[Scheme | None]) -> float:
    """Layoutgewicht: wächst mit der Kästchenhöhe aller Aufgaben, grob untereinander gerechnet.

    Args:
        options: Blockoptionen (derzeit ungenutzt, für einheitliche Signaturen).
        schemes: Schemata der Aufgaben; ``None`` (nicht darstellbar) zählt nicht.

    Example:
        >>> estimate_common({}, [None])
        0.6
    """
    rows = sum(scheme.rows + 1 for scheme in schemes if scheme is not None)
    return 0.6 + 0.12 * rows

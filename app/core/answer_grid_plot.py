"""Grid-Antwort-Renderer: Schreibraster und Koordinatensysteme (öffentliche API).

Orchestriert die Renderer für `:::grid` (`render_grid_answer`) und
`:::geometry` (`render_geometry_answer`) sowie das einfache `:::dots`-Feld
(`render_dots_answer`). Die eigentliche Geometrie-/SVG-Detailarbeit lebt in
den Nachbarmodulen `answer_grid_svg_frame.py` (Viewport/Hintergrundraster),
`answer_grid_axis.py` (Achsen-Geometrie), `answer_grid_entries.py`
(Geometrie-Objekt-Parsing) und `answer_grid_primitives.py`
(Geometrie-Objekt-Rendering) — dieses Modul bleibt bewusst der schlanke
öffentliche Einstiegspunkt, den `blatt_kern_answer_dispatch.py` importiert.
"""

from __future__ import annotations

import math
import re

from .answer_area_markup import flow_text_html, wrap_answer_with_solution
from .answer_special_shared import _safe_int
from .blatt_kern_answer_table import _parse_css_size
from .answer_yaml_payload import parse_yaml_answer_payload_with_solution
from .answer_grid_frame import DEFAULT_GEOMETRY_COLS, resolve_geometry_frame
from .answer_grid_primitives import _render_grid_primitives_svg
from .answer_grid_svg_frame import _render_geometry_background_dots_svg, _render_grid_background_svg
from .blatt_validator_constants import KNOWN_GEOMETRY_BACKGROUND_STYLES, KNOWN_GRID_LINE_STYLES


_DEFAULT_GEOMETRY_COLS = DEFAULT_GEOMETRY_COLS
_DEFAULT_PRINTABLE_WIDTH_CM = 18.0
_GRID_GROW_MAX_HEIGHT_CM = 29.7
"""Bis zu dieser Höhe (A4) zeichnet das wachsende `:::grid` Kästchen vor; mehr fasst keine Seite."""


def _resolve_grid_line_style(options):
    """Liest die `line=solid|dashed`-Option und normalisiert auf einen bekannten Wert.

    Ein fehlender oder ungültiger Wert fällt auf `"solid"` zurück — das
    entspricht dem Rasterverhalten vor Einführung dieser Option, damit
    bestehende Dokumente ohne `line=...` unverändert weiter durchgezogen
    gerendert werden. Ungültige Werte werden separat vom Validator
    (`OP002`) gemeldet; hier gilt nur der sichere Rendering-Fallback.
    """
    raw_value = str(options.get("line", "solid")).strip().lower()
    return raw_value if raw_value in KNOWN_GRID_LINE_STYLES else "solid"


def _resolve_geometry_background_mode(options):
    """Liest `:::geometry background=none|lines|dots` (Standard `none`) mit sicherem Fallback.

    Analog zu `_resolve_grid_line_style()` -- ein fehlender oder ungültiger
    Wert fällt auf den sicheren Default zurück; die eigentliche Diagnose
    für ungültige Werte übernimmt der Validator (`OP002`, generischer
    Enum-Pfad). Nur bei `:::geometry` aufgerufen -- `:::grid` behält seinen
    eigenen, immer aktiven Hintergrund-Renderpfad unverändert.
    """
    raw_value = str(options.get("background", "none")).strip().lower()
    return raw_value if raw_value in KNOWN_GEOMETRY_BACKGROUND_STYLES else "none"


def _parse_grid_scale(raw_value):
    """Parst den Grid-Maßstab als sichere CSS-Länge."""
    if raw_value is None:
        return "0.5cm"

    text = str(raw_value).strip()
    if re.fullmatch(r"\d+(?:\.\d+)?(cm|mm|px|pt|em|rem|%)", text, flags=re.IGNORECASE):
        return text
    return "0.5cm"


def _grid_cell_size_to_cm(scale_value):
    """Konvertiert einen geparsten Grid-Zellwert nach cm für deterministisches Bleed-Padding.

    `em`/`rem`/`%` sind kontextabhängig und lassen sich ohne Layout-Engine
    nicht exakt in cm umrechnen; dafür ein stabiler Fallback (`0.5`) statt
    einer Fehlberechnung.
    """
    text = str(scale_value or "").strip().lower()
    match = re.fullmatch(r"(\d+(?:\.\d+)?)(cm|mm|px|pt|em|rem|%)", text)
    if not match:
        return 0.5

    value = float(match.group(1))
    unit = match.group(2)

    if unit == "cm":
        return value
    if unit == "mm":
        return value / 10.0
    if unit == "px":
        return value * (2.54 / 96.0)
    if unit == "pt":
        return value * (2.54 / 72.0)

    # em/rem/% are context-dependent; keep a stable fallback.
    return 0.5


def _resolve_runtime_printable_width_cm(options):
    """Löst die druckbare Breite aus dem vom Layout-Rendering übergebenen Laufzeitkontext auf."""
    raw_value = (options or {}).get("_printable_width_cm")
    parsed = _as_float(raw_value)
    if parsed is None or parsed <= 0:
        return _DEFAULT_PRINTABLE_WIDTH_CM
    return parsed


def _as_float(value):
    """Konvertiert einen Wert nach `float`, liefert `None` statt einer Exception.

    Lokale Kopie statt Import aus `answer_grid_entries`, da dort nur
    private (`_`-präfixierte) Helper für die Geometry-Entry-Domäne liegen
    sollen und dieses Modul eine unabhängige, sehr kleine Konvertierung
    benötigt (kein Grund für eine Modul-übergreifende Abhängigkeit nur für
    eine Ein-Zeilen-Funktion).
    """
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _estimate_grid_auto_cols(scale_value, printable_width_cm):
    """Schätzt die Standard-Spaltenzahl aus druckbarer Breite und Zellgröße zur Laufzeit."""
    cell_size_cm = max(0.01, _grid_cell_size_to_cm(scale_value))
    return max(1, int(math.floor(printable_width_cm / cell_size_cm)))


def render_dots_answer(options, content, include_solutions, render_solution_text):
    """Rendert ein Punktraster-Antwortfeld mit Mindesthöhe `height`, das mit dem Text wächst.

    Die Punkte sind ein kachelnder Hintergrund und setzen sich deshalb über jede Höhe
    fort. Der Text liegt im Fluss (`flow_text_html`), siehe `answer_area_markup`.

    Args:
        options: Blockoptionen (`height` = Mindesthöhe, Standard 4cm).
        content: Rohinhalt mit Sichtbarkeitsmarkern.
        include_solutions: Lösungsmodus.
        render_solution_text: `_render_answer_solution_text` des Dispatchers.

    Returns:
        HTML des Felds.
    """
    min_height = _parse_css_size(options.get("height"), "4cm")
    text_html = flow_text_html(render_solution_text(content, include_solutions))
    return f"<div class='answer dots' style='min-height:{min_height}'>{text_html}</div>"


def render_grid_answer(options, content, include_solutions, render_solution_text):
    """Rendert ein Schreibraster mit mindestens `rows` Kästchenreihen, das mit dem Text wächst.

    Das Hintergrund-SVG hat feste Zellmaße und reicht bis `_GRID_GROW_MAX_HEIGHT_CM`
    (`frame_style_override`). Die Box (`min-height: rows × cell`, CSS) zeigt davon nur so
    viel, wie sie hoch ist. Der Text liegt im Fluss, und seine `line-height` ist auf
    ganze Kästchen gerundet. Die Box endet daher auf einer Rasterlinie.

    GRENZE: Blockinhalte mit eigener Höhe (Display-Mathe, Bilder) können die letzte
    Kästchenreihe anschneiden. Die Box wächst trotzdem ausreichend. Ebenso endet das
    Raster bei `_GRID_GROW_MAX_HEIGHT_CM`, falls ein Feld je höher als eine Seite wird.

    Args:
        options: Blockoptionen (`rows` = Mindestreihen, `cols`, `scale`, `line`).
        content: Rohinhalt mit Sichtbarkeitsmarkern.
        include_solutions: Lösungsmodus.
        render_solution_text: `_render_answer_solution_text` des Dispatchers.

    Returns:
        HTML des Rasters.
    """
    rows = max(1, _safe_int(options.get("rows", 5), 5))
    scale = _parse_grid_scale(options.get("scale"))
    printable_width_cm = _resolve_runtime_printable_width_cm(options)
    cols_option = options.get("cols")
    has_explicit_cols = cols_option is not None and str(cols_option).strip() != ""
    cols = (
        max(1, _safe_int(cols_option, _DEFAULT_GEOMETRY_COLS))
        if has_explicit_cols
        else _estimate_grid_auto_cols(scale, printable_width_cm)
    )

    svg_rows = max(rows, math.ceil(_GRID_GROW_MAX_HEIGHT_CM / max(0.01, _grid_cell_size_to_cm(scale))))
    grid_svg = _render_grid_background_svg(
        cols,
        svg_rows,
        line_style=_resolve_grid_line_style(options),
        frame_style_override=f"left:0; top:0; width:100%; height:calc({svg_rows} * var(--cell-size))",
    )
    text_html = flow_text_html(render_solution_text(content, include_solutions))
    style_html = f"--rows:{rows}; --cell-size:{scale}; --cols:{cols}"
    return f"<div class='answer grid answer-overlay-container' style='{style_html}'>{grid_svg}{text_html}</div>"


def render_geometry_answer(options, content, include_solutions, render_solution_text):
    """Rendert ein Koordinaten-/Raster-System mit optionalen YAML-definierten Overlays.

    Nutzt die Blockoptionen `width`/`height` (Rastereinheiten) -- eigene,
    von `:::grid`s `rows`/`cols` entkoppelte Namen, seit `:::geometry` kein
    Karopapier-Modell mehr teilt. Die intern gemeinsam mit `:::grid`
    genutzten Low-Level-Funktionen (`_render_grid_background_svg`,
    `_render_grid_primitives_svg`, `_estimate_geometry_bleed_units`)
    behalten ihre `cols`/`rows`-Parameternamen unverändert (reine
    Viewport-Mathematik, kein DSL-Konzept) -- nur hier, am Options-Rand,
    heißen die lokalen Variablen `width_units`/`height_units`.

    Die Box (`.answer.grid`) umfasst Hauptfläche plus Randbereich
    (`frame.box_units`); ihr Rahmen ist nur mit `frame=true` sichtbar
    (Klasse `geometry-framed`, wie `numberline-framed` beim Zahlenstrahl).
    """
    frame = resolve_geometry_frame(options)
    height_units, width_units = frame.height_units, frame.width_units
    box_width_units, box_height_units = frame.box_units
    scale = _parse_grid_scale(options.get("scale"))
    cell_size_cm = _grid_cell_size_to_cm(scale)
    bleed_top_units, bleed_right_units, bleed_bottom_units, bleed_left_units = frame.bleed_units

    payload, fallback_solution_text = _parse_grid_payload(content)
    background_mode = _resolve_geometry_background_mode(options)
    if background_mode == "lines":
        grid_background_svg = _render_grid_background_svg(
            width_units,
            height_units,
            bleed_units=frame.bleed_units,
            line_style=_resolve_grid_line_style(options),
            margin=frame.margin_units,
        )
    elif background_mode == "dots":
        grid_background_svg = _render_geometry_background_dots_svg(
            width_units, height_units, bleed_units=frame.bleed_units, margin=frame.margin_units
        )
    else:
        grid_background_svg = ""
    primitives_svg = _render_grid_primitives_svg(options, payload, frame, include_solutions)

    grid_classes = ["answer", "grid", "geometry"]
    if frame.framed:
        grid_classes.append("geometry-framed")
    style_parts = [f"--rows:{box_height_units:.4f}", f"--cell-size:{scale}", f"--cols:{box_width_units:.4f}"]

    # Freier Lösungstext steht über der Zeichnung: Ihre Maße sind Teil des
    # Koordinatensystems, sie wächst also nicht mit (siehe `answer_area_markup`).
    solution_text_html = ""
    if include_solutions and fallback_solution_text.strip():
        solution_text_html = render_solution_text(fallback_solution_text)

    overlay_parts = [grid_background_svg] if grid_background_svg else []
    if primitives_svg:
        overlay_parts.append(primitives_svg)

    classes_html = " ".join(grid_classes)
    style_html = "; ".join(style_parts)
    if not overlay_parts:
        return wrap_answer_with_solution(f"<div class='{classes_html}' style='{style_html}'></div>", solution_text_html)

    grid_html = f"<div class='{classes_html} answer-overlay-container' style='{style_html}'>{''.join(overlay_parts)}</div>"
    if primitives_svg:
        bleed_top_cm = bleed_top_units * cell_size_cm
        bleed_right_cm = bleed_right_units * cell_size_cm
        bleed_bottom_cm = bleed_bottom_units * cell_size_cm
        bleed_left_cm = bleed_left_units * cell_size_cm
        bleed_style = (
            f"--grid-bleed-top:{bleed_top_cm:.4f}cm;"
            f"--grid-bleed-right:{bleed_right_cm:.4f}cm;"
            f"--grid-bleed-bottom:{bleed_bottom_cm:.4f}cm;"
            f"--grid-bleed-left:{bleed_left_cm:.4f}cm"
        )
        grid_html = f"<div class='grid-system-bleed' style='{bleed_style}'>{grid_html}</div>"
    return wrap_answer_with_solution(grid_html, solution_text_html)


def _parse_grid_payload(content):
    """Parst den YAML-Payload für Grid-Overlays und liefert `(payload, fallback_solution_text)`."""
    return parse_yaml_answer_payload_with_solution(content)

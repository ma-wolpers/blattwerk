"""Gemeinsames Markup der wachsenden Antwortflächen (`lines`, `writebox`, `grid`, `dots`, `space`).

Modell: **Text im normalen Fluss + Mindesthöhe + eine Liniatur, die sich über jede Höhe
fortsetzt.** Höhenoptionen (`rows`, `height`) sind deshalb immer nur Mindestmaße: Braucht
der Inhalt mehr Platz (etwa ein Lösungssatz, der auf zwei Zeilen umbricht), wird die Fläche
größer, statt dass der Text in die nächste Aufgabe läuft. Die Einrastung auf ganze
Einheiten (Linie, Kästchen) erledigt das CSS über `line-height` (`assets/worksheet.css`,
Abschnitt „Wachsende Antwortflächen“). Es gibt dafür weder JavaScript noch eine
Höhenschätzung in Python, und Vorschau und PDF teilen denselben Pfad.

Früher lag der Text in einem `position:absolute`-Overlay über einer festen Fläche und trug
nichts zur Höhe bei. Absolut gelegt sind jetzt nur noch Zeichnungsebenen *unter* dem Text:
die Liniatur von `lines`/`writebox` und das Raster von `grid` (beide SVG mit festen
Abständen bis Seitenhöhe, die Fläche schneidet ab) sowie die Ebenen von `geometry`.
"""

from __future__ import annotations

from html import escape

RULING_LINES_PER_AREA = 60
"""So viele Linien zeichnet jede linierte Fläche vor (mindestens `rows`): eine A4-Seite bei
Linienabständen ab 0,5 cm; der Standardabstand (1,7em) liegt darüber. Mehr zeigt keine
Seite, die Fläche schneidet den Rest ab."""


def _ruling_svg_html(line_count):
    """Zeichnet `line_count` waagrechte Linien im Abstand `--answer-line-pitch` als SVG.

    Die viewBox zählt in Linienabständen (Linie k liegt auf y = k, also am unteren Rand der
    k-ten Zeile). Die Höhe des SVG ist in CSS `line_count × pitch` (`--ruling-lines`), es
    wird also nie gestreckt. `vector-effect: non-scaling-stroke` (CSS) hält die Strichstärke
    fest. Als Vektor bleibt jede Linie im PDF scharf. Ein CSS-Gradient wäre hier
    ungeeignet: Chromium legt ihn als Schattierung ab, und dünne Linien verschwinden dann je
    nach Subpixel-Lage oder verschmieren.
    """
    lines = "".join(
        f"<line class='ruling-line' x1='0' y1='{k}' x2='1' y2='{k}' />" for k in range(1, line_count + 1)
    )
    return (
        f"<svg class='ruling-bg' viewBox='0 0 1 {line_count}' preserveAspectRatio='none'"
        f" aria-hidden='true' style='--ruling-lines:{line_count}'>{lines}</svg>"
    )


def ruled_lines_html(rows, classes, inner_html="", pitch=""):
    """Baut eine linierte Fläche mit mindestens `rows` Linien, die mit dem Inhalt wächst.

    Die Liniatur ist ein SVG mit festen Abständen (`_ruling_svg_html`), das oben an der
    Fläche (Klasse `ruled-lines`) hängt und bis `RULING_LINES_PER_AREA` Linien reicht. Die
    Fläche zeigt davon so viel, wie sie hoch ist. Jede weitere Textzeile, auch eine
    umgebrochene, legt also eine weitere Linie frei. `--rows` steuert nur die Mindesthöhe
    (`min-height: rows × pitch`).

    GRENZE: Bei Linienabständen unter 0,5 cm reicht die Liniatur nicht über eine ganze
    Seite (`RULING_LINES_PER_AREA`).

    Args:
        rows: Mindestanzahl Linien (ganzzahlig, ≥ 1; der Aufrufer normalisiert).
        classes: Zusätzliche Klassen der Fläche, z. B. ``"answer lines"`` oder
            ``"writebox-lines"``. `ruled-lines` wird immer ergänzt.
        inner_html: Bereits gerenderter Inhalt (Zeilenstapel) oder leer.
        pitch: Bereits validierte CSS-Länge für den Linienabstand (`height`-Option von
            `:::lines`); leer = CSS-Standard.

    Returns:
        HTML-Fragment eines einzelnen `<div>`.

    Example:
        >>> ruled_lines_html(2, "answer lines").startswith(
        ...     "<div class='answer lines ruled-lines' style='--rows:2'><svg class='ruling-bg'")
        True
    """
    rows = int(rows)
    style = f"--rows:{rows}"
    if pitch:
        style += f"; --answer-line-pitch:{escape(pitch)}"
    ruling = _ruling_svg_html(max(rows, RULING_LINES_PER_AREA))
    return f"<div class='{classes} ruled-lines' style='{style}'>{ruling}{inner_html}</div>"


def flow_text_html(text_html):
    """Legt Antworttext als Fluss-Ebene in eine wachsende Fläche (`grid`, `dots`, `space`).

    Die Ebene `answer-flow-text` liegt im normalen Fluss und bestimmt damit die Höhe der
    Fläche mit. Die Mindesthöhe der Fläche bleibt davon unberührt.

    Args:
        text_html: Gerenderter Antworttext (`_render_answer_solution_text`); leer = nichts.

    Returns:
        Das Fragment oder ``""``, wenn kein Text da ist.
    """
    if not text_html:
        return ""
    return f"<div class='answer-flow-text'>{text_html}</div>"


def wrap_answer_with_solution(base_answer_html, solution_text_html):
    """Stellt Antworttext *über* eine Fläche, die selbst keinen Text aufnehmen kann.

    Genutzt von Flächen, deren Maße Teil der Zeichnung sind (`table`-Zusatztext,
    `numberline`, `geometry`): Sie wachsen nicht, der Text steht deshalb darüber.

    Args:
        base_answer_html: Fertiges HTML der Fläche.
        solution_text_html: Gerenderter Text; leer = Fläche unverändert.

    Returns:
        Die Fläche, bei vorhandenem Text in `answer-with-solution` gehüllt.
    """
    if not solution_text_html:
        return base_answer_html

    return f"<div class='answer-with-solution'>{solution_text_html}{base_answer_html}</div>"

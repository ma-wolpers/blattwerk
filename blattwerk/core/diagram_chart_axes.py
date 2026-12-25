"""Achsentitel für `:::chart`: `axis_label_x` und `axis_label_y`.

Die Titel stehen wie im Koordinatensystem von `geometry` (`answer_grid_axis_names`) an
den Achsenenden: der Titel der waagerechten Achse rechtsbündig unter ihrem Ende, der
Titel der senkrechten Achse oben über der linken Spalte (Skala oder Beschriftungen).
So passt dieselbe Regel zu jeder Darstellung mit Achsen, ohne dass die einzelnen
Renderer ihre Achsenlage melden müssen: Sie zeichnen wie bisher, danach rückt
`add_axis_titles` die Zeichnung nach unten und setzt die Titel in den freien Rand.

`waagerecht`/`senkrecht` meint die gezeichnete Achse: Bei waagerechten Balken
(`orientation=horizontal`) beschriftet `axis_label_y` also die Kategorien links und
`axis_label_x` die Zahlenachse unten. Kreisdiagramme haben keine Achsen (`CH013`).
"""

from __future__ import annotations

from .diagram_svg import LINE_HEIGHT, Canvas, text_width

AXIS_TYPES = frozenset({"bar", "histogram", "box", "scatter", "dot"})
"""Darstellungen mit Achsen; nur dort wirken die Achsentitel."""
_MARGIN = 12.0
_PADDING = 8.0
_TOP_ROW = LINE_HEIGHT + 8.0
"""Platz über der Zeichnung. Die Zahl über dem höchsten Balken ragt bis knapp über den
oberen Rand der bisherigen Zeichnung hinaus; die Zeile muss sie mit Abstand freihalten."""
_BOTTOM_ROW = LINE_HEIGHT + 2.0


def axis_titles(options) -> tuple[str, str]:
    """Liest die Achsentitel aus den Blockoptionen.

    Args:
        options: Blockoptionen des `chart`-Blocks (darf `None` sein).

    Returns:
        `(waagerecht, senkrecht)`; ein fehlender oder leerer Titel ist `""`.
    """
    options = options or {}
    return tuple(str(options.get(key) or "").strip() for key in ("axis_label_x", "axis_label_y"))


def check_axis_titles(collect, options, kind: str) -> None:
    """Warnt (`CH013`), wenn eine Darstellung ohne Achsen Achsentitel bekommt.

    Args:
        collect: Diagnosesammler des Blocks (`collect.add`).
        options: Blockoptionen.
        kind: Gewählte Darstellung (`type`).
    """
    if kind not in AXIS_TYPES and any(axis_titles(options)):
        collect.add("CH013", f"`type={kind}` hat keine Achsen; `axis_label_x` und `axis_label_y` werden nicht gezeichnet.")


def add_axis_titles(canvas: Canvas, options, width: float, height: float) -> tuple[float, float]:
    """Setzt die Achsentitel an die fertige Zeichnung und vergrößert sie passend.

    Der Titel der senkrechten Achse braucht oben eine eigene Zeile; dafür rückt alles
    bisher Gezeichnete um diese Zeile nach unten (`Canvas.shift`). Der Titel der
    waagerechten Achse kommt in eine Zeile unter die Zahlen der Achse, rechtsbündig am
    rechten Rand, wo die Achse endet. Ist ein Titel breiter als die Zeichnung, wird sie
    breiter statt den Titel abzuschneiden.

    Args:
        canvas: Zeichenfläche mit dem fertig gezeichneten Diagramm.
        options: Blockoptionen (`axis_label_x`, `axis_label_y`).
        width: Bisherige Breite der Zeichnung.
        height: Bisherige Höhe der Zeichnung.

    Returns:
        Neue Breite und Höhe; ohne Titel unverändert.
    """
    x_title, y_title = axis_titles(options)
    if y_title:
        title_width = text_width(y_title) + _PADDING
        canvas.shift(0.0, _TOP_ROW)
        canvas.label(y_title, _MARGIN + title_width / 2, LINE_HEIGHT / 2 + 2, title_width, align="left")
        width = max(width, title_width + 2 * _MARGIN)
        height += _TOP_ROW
    if x_title:
        title_width = text_width(x_title) + _PADDING
        width = max(width, title_width + 2 * _MARGIN)
        row_center = height - _MARGIN + LINE_HEIGHT / 2 + 1
        canvas.label(x_title, width - _MARGIN - title_width / 2, row_center, title_width, align="right")
        height += _BOTTOM_ROW
    return width, height

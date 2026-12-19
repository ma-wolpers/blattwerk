"""Bogen-Engine: verteilt Karten auf A4-Seiten mit Raster, Schnittlinien und Auto-Fit.

* **Raster:** Eine `section.bogen` ist eine A4-Seite als CSS-Grid aus
  `pro_seite` gleich großen Zellen (`div.karte`, feste mm-Maße, `grid_shape`).
  Ab zwei Karten pro Seite trennen gestrichelte Schnittlinien die Zellen innen.
* **Kopien:** `expand_copies` wiederholt jede Karte `kopien`-mal direkt
  hintereinander; erst hier, damit Diagnosen auf die Quellstelle zeigen.
* **Felder:** Jede Karte trägt ihre Felder (`Face`) als `div.karte-feld` mit
  dem Innenabstand `rand`; darin steht genau ein `div.fit-text`. Mehrere
  Felder stehen nebeneinander, getrennt durch eine durchgezogene Linie
  (`FACE_DIVIDER`, Domino); jedes Feld bekommt seine eigene Schriftgröße.

**Warum das Auto-Fit im Browser läuft und nicht in Python:** Die größte
passende Schriftgröße hängt davon ab, wo der Browser umbricht. Eine
Python-Schätzung über Font-Metriken kann von Chromiums Umbruch abweichen und
den Text dann überlaufen lassen. Deshalb misst ein Inline-Script mit der
echten Layout-Engine (Binärsuche über ganze px) jedes `.fit-text` gegen die
Inhaltsbox seines Felds. Headless Edge führt es vor dem Drucken aus
(`write_pdf_from_html`); ein exportiertes HTML passt sich im Browser genauso
an. `word-break: keep-all` macht ein zu langes Wort als horizontalen Überlauf
messbar, statt es zu trennen; `hyphens: none` hält die weichen Trennstriche
aus `print_hyphenation` wirkungslos -- ein Begriff wird kleiner gesetzt, nie
getrennt.

`GRENZE(material-druckrand)`: Viele Drucker drucken die äußersten ~4 mm nicht;
bei kleinem `rand` können äußere Karten dort angeschnitten werden.

**Formeln:** `$…$` und `$$…$$` setzt MathJax inline (`PROFILE_MATERIAL`: wie im
Kurzentwurf, aber ohne Umbruch innerhalb einer Formel -- eine zu breite Formel
wird wie ein langes Wort kleiner gesetzt). MathJax setzt
asynchron und braucht Schriften; deshalb misst das Fit-Script erneut nach
`document.fonts.ready` und nach `MathJax.startup.promise` (Muster aus
`print_hyphenation`). Die SVG-Formeln sind in `ex` bemessen und wachsen mit
der Schriftgröße mit. Ohne Formel entfernt `prepare_html_for_print` MathJax
vor dem Druck, der Bogen kostet dann nichts extra.
"""

from __future__ import annotations

from html import escape

from ..mathjax_support import PROFILE_MATERIAL, mathjax_head
from ..text_block_html import CELL_GAP_CLASS, letter_list_css, render_cell_text
from .model import Card, Face
from .options import ORIENTATIONS, KindLayout, MaterialOptions, grid_shape

PAGE_MM = {"hoch": (210, 297), "quer": (297, 210)}
CUT_LINE = "0.3mm dashed #888"
FACE_DIVIDER = "0.4mm solid #000"
"""Durchgezogene Linie zwischen zwei Feldern einer Karte (Domino-Mitte); wird nicht geschnitten."""

_STYLESHEET = """
@page {{ size: A4 {page_orientation}; margin: 0; }}
html, body {{ margin: 0; padding: 0; background: #fff; }}
.bogen {{
    width: {width}mm; height: {height}mm; overflow: hidden; display: grid;
    grid-template-columns: repeat({cols}, {cell_width}mm); grid-template-rows: repeat({rows}, {cell_height}mm);
    break-after: page; page-break-after: always;
}}
.bogen:last-child {{ break-after: auto; page-break-after: auto; }}
.karte {{ box-sizing: border-box; overflow: hidden; display: flex; }}{cut_lines}
"""

_FIELD_CSS = """
.karte-feld {{
    box-sizing: border-box; flex: 1 1 0; min-width: 0; padding: {margin}mm; overflow: hidden;
    display: flex; align-items: center; justify-content: center;
}}
.fit-text {{
    width: 100%; text-align: center; color: #000;
    font-family: Arial, "Segoe UI", sans-serif; font-weight: {weight};
    line-height: 1.2; overflow-wrap: normal; word-break: keep-all; hyphens: none;
}}
.karte-feld + .karte-feld {{ border-left: {divider}; }}
.fit-text--block {{ width: auto; max-width: 100%; text-align: left; }}
.fit-text p, .fit-text ul, .fit-text ol {{ margin: 0.25em 0 0 0; }}
.fit-text > :first-child {{ margin-top: 0; }}
.fit-text ul, .fit-text ol {{ padding-left: 1.2em; }}
.fit-text .{gap_class} {{ margin-top: 1.2em; }}
"""
"""Felder und Text einer Karte; gemeinsam für Druckbögen und Übersicht (`overview.py`)."""

# Binärsuche je Feld; danach im Modus "einheitlich" das Minimum für alle.
# Sofort am Ende von <body> (vor `load`, reicht ohne Formel) und erneut, sobald
# Schriften und MathJax fertig sind -- erst dann stimmen die Maße der Formeln.
_FIT_SCRIPT = """<script>
(function () {
  var uniform = %s;
  function fit() {
  var texts = Array.prototype.slice.call(document.querySelectorAll('.fit-text'));
  // Maße subpixelgenau (getBoundingClientRect): clientWidth/offsetWidth sind
  // gerundete Ganzzahlen, die Felder aus mm nicht -- ein Feld mit voller Breite
  // galt sonst je nach Raster nie als passend und fiel auf die kleinste Größe.
  function contentBox(box) {
    var cs = window.getComputedStyle(box);
    var rect = box.getBoundingClientRect();
    function sum(a, b, c, d) { return parseFloat(cs[a]) + parseFloat(cs[b]) + parseFloat(cs[c]) + parseFloat(cs[d]); }
    return {
      w: rect.width - sum('paddingLeft', 'paddingRight', 'borderLeftWidth', 'borderRightWidth'),
      h: rect.height - sum('paddingTop', 'paddingBottom', 'borderTopWidth', 'borderBottomWidth')
    };
  }
  function fits(el) {
    var inner = contentBox(el.parentNode);
    var rect = el.getBoundingClientRect();
    // scrollWidth > clientWidth: ein Wort ragt seitlich heraus (keep-all);
    // scrollHeight fängt Inhalt, der unten aus dem Kasten ragt (ganze px, daher +1).
    return el.scrollWidth <= el.clientWidth && rect.width <= inner.w + 0.5
      && rect.height <= inner.h + 0.5 && el.scrollHeight <= inner.h + 1;
  }
  var sizes = texts.map(function (el) {
    var lo = 4, hi = 2000;
    while (lo < hi) {
      var mid = Math.ceil((lo + hi) / 2);
      el.style.fontSize = mid + 'px';
      if (fits(el)) { lo = mid; } else { hi = mid - 1; }
    }
    return lo;
  });
  var common = sizes.length ? Math.min.apply(null, sizes) : 0;
  texts.forEach(function (el, i) { el.style.fontSize = (uniform ? common : sizes[i]) + 'px'; });
  }
  fit();
  window.addEventListener('load', function () {
    if (document.fonts) { document.fonts.ready.then(fit); }
    var mathjax = window.MathJax && window.MathJax.startup && window.MathJax.startup.promise;
    if (mathjax) { mathjax.then(fit); }
  });
})();
</script>"""


def face_from_text(text: str) -> Face:
    """Formatiert einen Kurztext zu einem Kartenfeld.

    Der Text geht durch `render_cell_text` (Absätze, `<br>`, Listen,
    Inline-Markup; Escaping übernimmt `inline_markup` pro Run). Enthält das
    Ergebnis eine Liste, steht das Feld als linksbündiger Block mittig.
    """
    html = render_cell_text(text)
    return Face(html=html, block="<ul" in html or "<ol" in html)


def expand_copies(cards: tuple[Card, ...], copies: int) -> tuple[Card, ...]:
    """Alle zu druckenden Karten: jede `copies`-mal direkt hintereinander."""
    return tuple(card for card in cards for _copy in range(copies))


def face_html(face: Face) -> str:
    """Ein Feld als `div.karte-feld` mit genau einem `div.fit-text`."""
    classes = "fit-text fit-text--block" if face.block else "fit-text"
    return f'<div class="karte-feld"><div class="{classes}">{face.html}</div></div>'


def card_html(card: Card) -> str:
    """Eine Karte als Rasterzelle `div.karte` mit ihren Feldern nebeneinander."""
    return '<div class="karte">' + "".join(face_html(face) for face in card.faces) + "</div>"


def _cut_line_css(options: MaterialOptions, layout: KindLayout) -> str:
    """CSS für gestrichelte Schnittlinien auf den inneren Zellgrenzen.

    Ab zwei Karten pro Seite bekommt jede Zelle eine Linie rechts und unten
    -- außer in der letzten Spalte bzw. Zeile, weil dort der Blattrand liegt.
    Die Linie liegt in der Zelle (`border-box`); das Fit misst gegen die
    Inhaltsbox des Felds und bleibt dadurch korrekt.

    Returns:
        Leerer String bei einer Karte pro Seite, sonst die CSS-Regeln.
    """
    if options.pro_seite == 1:
        return ""
    cols, rows = grid_shape(options, layout)
    return (
        f"\n.karte {{ border-right: {CUT_LINE}; border-bottom: {CUT_LINE}; }}"
        f"\n.karte:nth-child({cols}n) {{ border-right: none; }}"
        f"\n.karte:nth-child(n+{(rows - 1) * cols + 1}) {{ border-bottom: none; }}"
    )


def _pages_html(cards: tuple[Card, ...], per_page: int) -> str:
    """Verteilt die Karten auf `section.bogen`-Seiten zu je `per_page` Zellen.

    Die letzte Seite darf unvollständig sein; leere Zellen werden gar nicht
    erst ausgegeben (kein Rahmen, keine Schnittlinie).
    """
    pages = (cards[start : start + per_page] for start in range(0, len(cards), per_page))
    return "\n".join(
        '<section class="bogen">' + "".join(card_html(card) for card in page) + "</section>" for page in pages
    )


def field_stylesheet(margin_mm: float, options: MaterialOptions) -> str:
    """CSS für Kartenfelder und Text (`.karte-feld`, `.fit-text`), in Druckbögen und Übersicht gleich.

    Args:
        margin_mm: Innenabstand des Felds (`rand`, in der Übersicht verkleinert).
        options: Optionen (Schriftstärke `fett`, Buchstabenliste).
    """
    weight = "bold" if options.fett else "normal"
    field_css = _FIELD_CSS.format(
        margin=f"{margin_mm:g}", weight=weight, gap_class=CELL_GAP_CLASS, divider=FACE_DIVIDER
    )
    return field_css + letter_list_css(options.buchstabenliste)


def cell_size_mm(options: MaterialOptions, layout: KindLayout) -> tuple[float, float]:
    """Breite und Höhe einer Rasterzelle auf dem Druckbogen in mm."""
    width, height = PAGE_MM[options.ausrichtung]
    cols, rows = grid_shape(options, layout)
    return width / cols, height / rows


def sheets_stylesheet(options: MaterialOptions, layout: KindLayout) -> str:
    """Das Stylesheet der Druckbögen für Optionen und Raster einer Unterart."""
    width, height = PAGE_MM[options.ausrichtung]
    cols, rows = grid_shape(options, layout)
    cell_width, cell_height = cell_size_mm(options, layout)
    page_css = _STYLESHEET.format(
        page_orientation="portrait" if options.ausrichtung == ORIENTATIONS[0] else "landscape",
        width=width,
        height=height,
        cols=cols,
        rows=rows,
        cell_width=f"{cell_width:g}",
        cell_height=f"{cell_height:g}",
        cut_lines=_cut_line_css(options, layout),
    )
    return page_css + field_stylesheet(options.rand_mm, options)


def fit_script(options: MaterialOptions) -> str:
    """Das Fit-Script; `schriftgroesse: einheitlich` setzt alle Felder auf das Minimum."""
    return _FIT_SCRIPT % ("true" if options.schriftgroesse == "einheitlich" else "false")


def html_document(title: str, css: str, body: str, script: str = "") -> str:
    """Vollständiges HTML eines Material-Dokuments (Druckbögen oder Übersicht) mit MathJax im Kopf.

    Args:
        title: HTML-Titel (wird nie gedruckt).
        css: Stylesheet.
        body: Fertiger Inhalt von `<body>`.
        script: Script am Ende von `<body>` (das Fit-Script).
    """
    return (
        "<!DOCTYPE html>\n<html lang=\"de\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{escape(title)}</title>\n<style>{css}</style>\n{mathjax_head(PROFILE_MATERIAL)}\n</head>\n"
        f"<body>\n{body}\n{script}\n</body>\n</html>\n"
    )


def render_sheets_html(title: str, cards: tuple[Card, ...], options: MaterialOptions, layout: KindLayout) -> str:
    """Rendert die Druckbögen als vollständiges HTML-Dokument.

    Args:
        title: HTML-Titel (wird nie gedruckt).
        cards: Die Karten der Unterart, noch ohne Kopien.
        options: Aufgelöste Optionen.
        layout: Raster der Unterart.

    Returns:
        HTML mit einer `section.bogen` je A4-Seite und dem Fit-Script.
    """
    sections = _pages_html(expand_copies(cards, options.kopien), options.pro_seite)
    return html_document(title, sheets_stylesheet(options, layout), sections, fit_script(options))

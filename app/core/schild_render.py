"""Schilder (`.sbw`): ein oder mehrere Schilder pro A4-Seite, Text so groß wie möglich.

* **Raster:** `pro_seite` (1, 2, 4, …, 16) teilt eine Seite in gleich große
  Zellen (`grid_shape`), ab zwei mit gestrichelten Schnittlinien innen;
  `kopien` wiederholt jedes Schild (`expand_copies`). Standard 1/1 = eine
  Seite pro Schild wie früher.

Semantik (Dokumenttyp `schild`, Pipeline `PIPELINE_SCHILD`):

* **Trennung:** Der Rumpf nach dem Frontmatter wird an jeder Zeile getrennt,
  die (nach `strip()`) exakt `---` ist. Jedes nicht-leere Stück ist ein
  Schild. Ein Zeilenumbruch *innerhalb* eines Schilds bleibt als erzwungener
  Umbruch erhalten (`<br>`); sonst bricht der Browser nur zwischen Wörtern um.
* **Formatierung:** Der Schildtext läuft durch denselben Kurztext-Renderer wie
  Kurzentwurf-Zellen (`text_block_html.render_cell_text`): Inline-Markup aus
  dem zentralen `inline_markup` (`**fett**`, `*kursiv*`, `==…==` …),
  `-`/`1.`/`a)`-Listen, Leerzeile = Absatz mit Abstand, `%%`-Kommentare.
  Ein Schild mit Liste steht als linksbündiger Block mittig im Schild
  (Klasse `schild-text--block`), reiner Text bleibt zentriert.
  `GRENZE(schild-formeln)`: `$…$` bleibt wörtlicher Text -- Schilder laden
  kein MathJax, und das Fit-Script liefe vor dem Formelsatz.
* **Frontmatter** (Standardwert in Klammern, ungültige Werte fallen still auf
  den Standard zurück -- der Validator `schild_validator.py` meldet sie):
  `ausrichtung: hoch|quer` (hoch), `fett: ja|nein` (ja), `rand: <mm>` (15,
  bei mehreren pro Seite 5), `schriftgroesse: einheitlich|maximal`
  (einheitlich), `pro_seite` (1), `kopien` (1). `Titel` wird nur HTML-Titel
  und nie gedruckt.

**Warum das Auto-Fit im Browser läuft und nicht in Python:** Die größte
passende Schriftgröße hängt davon ab, wo der Browser umbricht. Eine
Python-Schätzung über Font-Metriken kann von Chromiums Umbruch abweichen und
den Text dann überlaufen lassen. Deshalb misst ein Inline-Script mit der
echten Layout-Engine (Binärsuche über ganze px). Headless Edge führt es vor
dem Drucken aus (geprüft über `write_pdf_from_html`, dasselbe Verhalten
nutzt MathJax). Ein exportiertes HTML passt sich im Browser genauso an.
`word-break: keep-all` sorgt dafür, dass ein zu langes Wort als horizontaler
Überlauf messbar wird statt getrennt zu werden. `hyphens: none` hält dazu die
weichen Trennstriche aus `print_hyphenation` wirkungslos: ein Schild-Begriff
wird kleiner gesetzt, nie getrennt.

Preview, HTML-, PDF- und PNG-Export nutzen alle `render_schild_html`, damit
Vorschau und PDF identisch bleiben.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path

import yaml

from .blatt_kern_io_pdf import write_pdf_from_html
from .export_staging import write_document_output
from .export_path_guardrails import validate_export_output_path
from .frontmatter import frontmatter_bounds, load_frontmatter_yaml
from .text_block_html import CELL_GAP_CLASS, render_cell_text

ORIENTATIONS = ("hoch", "quer")
FONT_SIZE_MODES = ("einheitlich", "maximal")
BOOL_TRUE = ("ja", "true", "1", "an")
BOOL_FALSE = ("nein", "false", "0", "aus")
DEFAULT_MARGIN_MM = 15.0
DEFAULT_GRID_MARGIN_MM = 5.0
MAX_MARGIN_MM = 80.0
SEPARATOR = "---"
PER_PAGE_CHOICES = (1, 2, 4, 6, 8, 9, 12, 16)
MAX_COPIES = 100

_PAGE_MM = {"hoch": (210, 297), "quer": (297, 210)}
# Raster (Spalten, Zeilen) je Anzahl für hochkant; quer vertauscht beides.
_PORTRAIT_GRID = {1: (1, 1), 2: (1, 2), 4: (2, 2), 6: (2, 3), 8: (2, 4), 9: (3, 3), 12: (3, 4), 16: (4, 4)}
_CUT_LINE = "0.3mm dashed #888"

_STYLESHEET = """
@page {{ size: A4 {page_orientation}; margin: 0; }}
html, body {{ margin: 0; padding: 0; background: #fff; }}
.bogen {{
    width: {width}mm; height: {height}mm; overflow: hidden; display: grid;
    grid-template-columns: repeat({cols}, {cell_width}mm); grid-template-rows: repeat({rows}, {cell_height}mm);
    break-after: page; page-break-after: always;
}}
.bogen:last-child {{ break-after: auto; page-break-after: auto; }}
.schild {{
    box-sizing: border-box; padding: {margin}mm; overflow: hidden;
    display: flex; align-items: center; justify-content: center;
}}{cut_lines}
.schild-text {{
    width: 100%; text-align: center; color: #000;
    font-family: Arial, "Segoe UI", sans-serif; font-weight: {weight};
    line-height: 1.2; overflow-wrap: normal; word-break: keep-all; hyphens: none;
}}
.schild-text--block {{ width: auto; max-width: 100%; text-align: left; }}
.schild-text p, .schild-text ul, .schild-text ol {{ margin: 0.25em 0 0 0; }}
.schild-text > :first-child {{ margin-top: 0; }}
.schild-text ul, .schild-text ol {{ padding-left: 1.2em; }}
.schild-text .{gap_class} {{ margin-top: 1.2em; }}
"""

# Binärsuche je Schild; danach im Modus "einheitlich" das Minimum für alle.
# Synchron am Ende von <body>: läuft vor `load` und damit vor dem PDF-Druck.
_FIT_SCRIPT = """<script>
(function () {
  var uniform = %s;
  var texts = Array.prototype.slice.call(document.querySelectorAll('.schild-text'));
  function contentBox(box) {
    var cs = window.getComputedStyle(box);
    return {
      w: box.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight),
      h: box.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom)
    };
  }
  function fits(el) {
    var inner = contentBox(el.parentNode);
    return el.scrollWidth <= el.clientWidth && el.offsetWidth <= inner.w && el.scrollHeight <= inner.h;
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
})();
</script>"""


@dataclass(frozen=True)
class SchildOptions:
    """Gestaltungsoptionen eines Schilder-Dokuments (aus dem Frontmatter).

    Attributes:
        ausrichtung: `"hoch"` (A4 hochkant) oder `"quer"` (A4 quer).
        fett: Ob der Schildtext fett gesetzt wird.
        rand_mm: Abstand zwischen Text und Schildrand in Millimetern, auf
            allen vier Seiten. Bei einem Schild pro Seite ist das der
            Seitenrand. Ohne Angabe im Frontmatter: `DEFAULT_MARGIN_MM`
            bei einem, `DEFAULT_GRID_MARGIN_MM` bei mehreren Schildern pro
            Seite (siehe `resolve_options`).
        schriftgroesse: `"einheitlich"` -- alle Schilder bekommen dieselbe
            Größe (die größte, bei der *jedes* Schild passt) -- oder
            `"maximal"` -- jedes Schild wird für sich so groß wie möglich.
        pro_seite: Schilder pro A4-Seite, einer der Werte aus
            `PER_PAGE_CHOICES`; das Raster ergibt sich aus `grid_shape`.
        kopien: Wie oft jedes Schild hintereinander gedruckt wird (1..`MAX_COPIES`).
    """

    ausrichtung: str = "hoch"
    fett: bool = True
    rand_mm: float = DEFAULT_MARGIN_MM
    schriftgroesse: str = "einheitlich"
    pro_seite: int = 1
    kopien: int = 1


@dataclass(frozen=True)
class Schild:
    """Ein einzelnes Schild.

    Attributes:
        text: Schildtext ohne führende/abschließende Leerzeilen; innere
            Zeilenumbrüche sind erzwungene Umbrüche.
        line_number: 1-basierte Zeile im Gesamtdokument, in der der Text
            beginnt (für Diagnosen).
    """

    text: str
    line_number: int


@dataclass(frozen=True)
class ParsedSchildDocument:
    """Ergebnis von `parse_schild`.

    Attributes:
        meta: Rohes Frontmatter-Mapping (`{}` ohne bzw. bei kaputtem YAML).
        options: Aufgelöste Optionen; ungültige Werte sind schon durch den
            Standard ersetzt.
        schilder: Alle nicht-leeren Schilder in Dokumentreihenfolge.
        empty_segment_lines: Zeilennummern der `---`-Trenner, auf die ein
            leeres Stück folgt (z. B. doppeltes `---`); für Diagnose SBW002.
    """

    meta: dict
    options: SchildOptions
    schilder: tuple[Schild, ...]
    empty_segment_lines: tuple[int, ...]


def parse_bool_option(value: object) -> bool | None:
    """Liest einen Ja/Nein-Wert; `None`, wenn er nicht eindeutig ist.

    YAML macht aus `ja` einen String, aus `true` aber schon ein `bool`;
    beides wird akzeptiert, damit Nutzer nicht über YAML-Details stolpern.
    """
    if isinstance(value, bool):
        return value
    normalized = str(value).strip().lower()
    if normalized in BOOL_TRUE:
        return True
    if normalized in BOOL_FALSE:
        return False
    return None


def parse_margin_option(value: object) -> float | None:
    """Liest den Rand in mm; `None` bei Nicht-Zahl oder außerhalb 0..80 mm."""
    if isinstance(value, bool):
        return None
    try:
        margin = float(str(value).strip().replace(",", "."))
    except ValueError:
        return None
    return margin if 0 <= margin <= MAX_MARGIN_MM else None


def parse_per_page_option(value: object) -> int | None:
    """Liest `pro_seite`; `None`, wenn der Wert keiner aus `PER_PAGE_CHOICES` ist."""
    count = _parse_int(value)
    return count if count in PER_PAGE_CHOICES else None


def parse_copies_option(value: object) -> int | None:
    """Liest `kopien`; `None` bei Nicht-Ganzzahl oder außerhalb 1..`MAX_COPIES`."""
    count = _parse_int(value)
    return count if count is not None and 1 <= count <= MAX_COPIES else None


def _parse_int(value: object) -> int | None:
    """Ganzzahl aus YAML-Wert oder Text; `bool` und Kommazahlen zählen nicht."""
    if isinstance(value, bool):
        return None
    try:
        return int(str(value).strip())
    except ValueError:
        return None


def resolve_options(meta: dict) -> SchildOptions:
    """Baut `SchildOptions` aus dem Frontmatter; Unbekanntes wird Standard.

    Der Standard für `rand` hängt vom Raster ab: Ohne gültiges `rand` gilt
    bei einem Schild pro Seite `DEFAULT_MARGIN_MM`, bei mehreren
    `DEFAULT_GRID_MARGIN_MM` -- sonst würden kleine Karten winzig.

    Args:
        meta: Frontmatter-Mapping; fehlende Keys ergeben den Standardwert.

    Returns:
        Vollständig aufgelöste, gültige Optionen.
    """
    defaults = SchildOptions()
    orientation = str(meta.get("ausrichtung", defaults.ausrichtung)).strip().lower()
    size_mode = str(meta.get("schriftgroesse", defaults.schriftgroesse)).strip().lower()
    bold = parse_bool_option(meta.get("fett", defaults.fett))
    per_page = parse_per_page_option(meta.get("pro_seite", defaults.pro_seite)) or defaults.pro_seite
    copies = parse_copies_option(meta.get("kopien", defaults.kopien)) or defaults.kopien
    margin = parse_margin_option(meta["rand"]) if "rand" in meta else None
    default_margin = DEFAULT_MARGIN_MM if per_page == 1 else DEFAULT_GRID_MARGIN_MM
    return SchildOptions(
        ausrichtung=orientation if orientation in ORIENTATIONS else defaults.ausrichtung,
        fett=defaults.fett if bold is None else bold,
        rand_mm=default_margin if margin is None else margin,
        schriftgroesse=size_mode if size_mode in FONT_SIZE_MODES else defaults.schriftgroesse,
        pro_seite=per_page,
        kopien=copies,
    )


def grid_shape(options: SchildOptions) -> tuple[int, int]:
    """Raster `(Spalten, Zeilen)` einer Seite; quer vertauscht das Hochkant-Raster.

    Beispiel: 12 pro Seite hochkant = 3 Spalten × 4 Zeilen, quer = 4 × 3.
    """
    cols, rows = _PORTRAIT_GRID[options.pro_seite]
    return (cols, rows) if options.ausrichtung == "hoch" else (rows, cols)


def split_schild_frontmatter(text: str) -> tuple[dict, str, int]:
    """Trennt Frontmatter und Rumpf nach der einen Grenzregel (`frontmatter.py`).

    Returns:
        ``(meta, body, body_start_line)``. ``body_start_line`` ist die
        1-basierte Zeilennummer der ersten Rumpfzeile, damit Diagnosen auf
        das Gesamtdokument zeigen.
    """
    source = text or ""
    bounds = frontmatter_bounds(source)
    if bounds is None:
        return {}, source.removeprefix("﻿"), 1
    try:
        meta = load_frontmatter_yaml(bounds.body(source))
    except yaml.YAMLError:
        meta = {}
    meta = meta if isinstance(meta, dict) else {}
    return meta, source[bounds.end :], bounds.content_start_line


def parse_schild(text: str) -> ParsedSchildDocument:
    """Zerlegt ein `.sbw`-Dokument in Optionen und Schilder.

    Beispiel::

        >>> doc = parse_schild("---\\nfett: nein\\n---\\nA\\n---\\nB b\\n")
        >>> [s.text for s in doc.schilder], doc.options.fett
        (['A', 'B b'], False)
    """
    meta, body, first_line = split_schild_frontmatter(text)
    schilder: list[Schild] = []
    empty_after: list[int] = []
    current: list[tuple[int, str]] = []
    separator_line: int | None = None

    def flush() -> None:
        """Schließt das laufende Stück ab und merkt leere Stücke nach `---`."""
        content = [(number, line) for number, line in current if line.strip()]
        if content:
            start, end = content[0][0], content[-1][0]
            lines = [line.strip() for number, line in current if start <= number <= end]
            schilder.append(Schild(text="\n".join(lines), line_number=start))
        elif separator_line is not None:
            empty_after.append(separator_line)

    for offset, line in enumerate(body.splitlines()):
        number = first_line + offset
        if line.strip() == SEPARATOR:
            flush()
            current, separator_line = [], number
            continue
        current.append((number, line))
    flush()
    return ParsedSchildDocument(meta, resolve_options(meta), tuple(schilder), tuple(empty_after))


def _schild_html(schild: Schild) -> str:
    """Ein Schild als `<section>` mit formatiertem Text.

    Der Text geht durch `render_cell_text` (Absätze, `<br>`, Listen,
    Inline-Markup; Escaping übernimmt `inline_markup` pro Run). Enthält das
    Ergebnis eine Liste, bekommt der Textcontainer `schild-text--block` und
    steht dadurch linksbündig, als Block mittig im Schild.

    Args:
        schild: Das zu rendernde Schild.

    Returns:
        HTML eines `div.schild` (eine Rasterzelle) mit genau einem `div.schild-text`.
    """
    inner = render_cell_text(schild.text)
    has_list = "<ul" in inner or "<ol" in inner
    classes = "schild-text schild-text--block" if has_list else "schild-text"
    return f'<div class="schild"><div class="{classes}">{inner}</div></div>'


def expand_copies(parsed: ParsedSchildDocument) -> tuple[Schild, ...]:
    """Alle zu druckenden Schilder: jedes `kopien`-mal direkt hintereinander.

    Kopien entstehen erst hier (nicht im Parser), damit Diagnosen weiter auf
    genau eine Quellstelle je Schild zeigen.
    """
    return tuple(schild for schild in parsed.schilder for _copy in range(parsed.options.kopien))


def _cut_line_css(options: SchildOptions) -> str:
    """CSS für gestrichelte Schnittlinien auf den inneren Zellgrenzen.

    Ab zwei Schildern pro Seite bekommt jede Zelle eine Linie rechts und
    unten -- außer in der letzten Spalte bzw. Zeile, weil dort der Blattrand
    liegt. Die Linie liegt in der Zelle (`border-box`); das Fit misst gegen
    die Inhaltsbox und bleibt dadurch korrekt.

    Returns:
        Leerer String bei einem Schild pro Seite, sonst die CSS-Regeln.
    """
    if options.pro_seite == 1:
        return ""
    cols, rows = grid_shape(options)
    return (
        f"\n.schild {{ border-right: {_CUT_LINE}; border-bottom: {_CUT_LINE}; }}"
        f"\n.schild:nth-child({cols}n) {{ border-right: none; }}"
        f"\n.schild:nth-child(n+{(rows - 1) * cols + 1}) {{ border-bottom: none; }}"
    )


def _pages_html(schilder: tuple[Schild, ...], per_page: int) -> str:
    """Verteilt die Schilder auf `section.bogen`-Seiten zu je `per_page` Zellen.

    Die letzte Seite darf unvollständig sein; leere Zellen werden gar nicht
    erst ausgegeben (kein Rahmen, keine Schnittlinie).
    """
    pages = (schilder[start : start + per_page] for start in range(0, len(schilder), per_page))
    return "\n".join(
        '<section class="bogen">' + "".join(_schild_html(schild) for schild in page) + "</section>"
        for page in pages
    )


def render_schild_html(text: str) -> str:
    """Rendert ein `.sbw`-Dokument zu einem vollständigen HTML-Dokument.

    Die Seitengeometrie steckt im CSS: eine `section.bogen` = eine A4-Seite
    als Raster aus `pro_seite` Zellen (`div.schild`, feste mm-Maße), bei
    `pro_seite: 1` genau ein Schild über die ganze Seite wie bisher. Die
    Schriftgröße setzt erst das eingebettete Fit-Script je Zelle.

    `GRENZE(schild-druckrand)`: Viele Drucker drucken die äußersten ~4 mm
    nicht; bei kleinem `rand` können äußere Karten dort angeschnitten werden.
    """
    parsed = parse_schild(text)
    options = parsed.options
    width, height = _PAGE_MM[options.ausrichtung]
    cols, rows = grid_shape(options)
    stylesheet = _STYLESHEET.format(
        page_orientation="portrait" if options.ausrichtung == "hoch" else "landscape",
        width=width,
        height=height,
        cols=cols,
        rows=rows,
        cell_width=f"{width / cols:g}",
        cell_height=f"{height / rows:g}",
        margin=f"{options.rand_mm:g}",
        cut_lines=_cut_line_css(options),
        weight="bold" if options.fett else "normal",
        gap_class=CELL_GAP_CLASS,
    )
    raw_title = parsed.meta.get("Titel")
    title = raw_title if isinstance(raw_title, str) and raw_title.strip() else "Schilder"
    sections = _pages_html(expand_copies(parsed), options.pro_seite)
    script = _FIT_SCRIPT % ("true" if options.schriftgroesse == "einheitlich" else "false")
    return (
        "<!DOCTYPE html>\n<html lang=\"de\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{escape(title)}</title>\n<style>{stylesheet}</style>\n</head>\n"
        f"<body>\n{sections}\n{script}\n</body>\n</html>\n"
    )


def build_schild(input_path: str | Path, output_path: str | Path, *, target_policy=None) -> Path:
    """Schreibt eine `.sbw`-Datei als HTML oder PDF (Endung von `output_path`).

    Args:
        input_path: Quelldatei (UTF-8).
        output_path: Ziel mit Endung `.html` oder `.pdf`.
        target_policy: `ExportTargetPolicy`; das Ziel wird vor dem Rendern geprüft.

    Returns:
        Den tatsächlich geschriebenen Pfad (unter Ausweich-Policy ggf. ``… (neu).pdf``).
    """
    target = validate_export_output_path(
        output_path, allowed_suffixes={".pdf", ".html"}, target_policy=target_policy
    )
    source_path = Path(input_path)
    html = render_schild_html(source_path.read_text(encoding="utf-8"))
    return write_document_output(html, target, target_policy, render_pdf=write_pdf_from_html)

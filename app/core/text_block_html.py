"""Kurztext mit Absätzen, Listen und Leerzeilen als HTML (Kurzentwurf-Zellen, Material-Karten).

Einziger Renderpfad für kurze, zeilenorientierte Texte außerhalb des
`:::`-Blockdialekts: jede Kurzentwurf-Tabellenzelle (`kurzentwurf_runtime`)
und jedes Feld einer Material-Karte (`material.sheet`). Vorschau und PDF nutzen dasselbe HTML.
Konvention wie im Arbeitsblatt:

- einfacher Zeilenumbruch = `<br>` im selben Absatz,
- `- `/`* `/`• `/`1.`/`a)` am Zeilenanfang = Listenpunkt,
- Leerzeile = neuer Absatz **mit sichtbarer Leerzeile** davor: der folgende
  Block trägt die Klasse `cell-gap` (Abstand einer Zeile, CSS beim
  jeweiligen Aufrufer). Ein Listenwechsel ohne Leerzeile setzt nur den
  kleinen Blockabstand.
- ein einzelnes abschließendes `\\` ist ein harter Umbruch und wird nie
  sichtbar ausgegeben (`strip_hard_break`); ein doppeltes `\\\\` bleibt Text.

Reine Kommentarzeilen (`%%...%%`) zählen gar nicht. Wie die Inline-Inhalte
einer Zeile dargestellt werden, lässt sich per `line_renderer` ersetzen --
z. B. setzt `kurzentwurf_runtime.activity_cell.render_utterance`
Antizipationen in Anführungszeichen. Inline-Formatierung kommt
ausschließlich aus dem zentralen `inline_markup`-Paket.

Buchstabenlisten (`a)`/`a.` in der Quelle, `<ol type="a">`) erscheinen
einheitlich nach der Einstellung `LETTER_LIST_PREFERENCE`: „a)“ oder „a.“.
`letter_list_css` liefert das CSS dafür; Kurzentwurf und Material binden es
in ihr Stylesheet ein.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from .inline_markup import render_inline_markup
from .inline_markup.spans import drop_comment_only_lines

_ORDERED_DIGIT_RE = re.compile(r"^\d+[.)]\s+(.+)$")
_ORDERED_ALPHA_RE = re.compile(r"^([a-zA-Z])[.)]\s+(.+)$")

CELL_GAP_CLASS = "cell-gap"
"""CSS-Klasse für einen Block, vor dem in der Quelle eine Leerzeile stand."""

LETTER_LIST_PREFERENCE = "letter_list_style"
"""Einstellungsschlüssel (Reiter Dokumenttypen) für die Schreibweise von Buchstabenlisten."""

LETTER_LIST_STYLES = ("a)", "a.")
"""Erlaubte Schreibweisen: „a)“ (wie meist in Aufgaben) oder „a.“ (Browser-Standard)."""

DEFAULT_LETTER_LIST_STYLE = LETTER_LIST_STYLES[0]

_LETTER_LIST_CLASSES = {"a": "cell-list--alpha", "A": "cell-list--alpha-upper"}
"""Klasse je Buchstabenliste am `<ol>`; das CSS hängt daran statt am `type`-Attribut (siehe `letter_list_css`)."""

_LETTER_LIST_PAREN_CSS = """
@counter-style blattwerk-alpha-paren { system: extends lower-alpha; suffix: ") "; }
@counter-style blattwerk-alpha-paren-upper { system: extends upper-alpha; suffix: ") "; }
ol.cell-list--alpha { list-style-type: blattwerk-alpha-paren; }
ol.cell-list--alpha-upper { list-style-type: blattwerk-alpha-paren-upper; }
"""


def coerce_letter_list_style(value: object) -> str:
    """Eine erlaubte Schreibweise (`LETTER_LIST_STYLES`); alles andere ergibt den Standard „a)“."""
    text = str(value or "").strip()
    return text if text in LETTER_LIST_STYLES else DEFAULT_LETTER_LIST_STYLE


def letter_list_css(style: object) -> str:
    """CSS für Buchstabenlisten in der gewählten Schreibweise.

    „a.“ ist der Browser-Standard für `<ol type="a">`, dafür braucht es kein
    CSS. „a)“ setzt eigene Zählweisen mit Klammer (klein und groß). Die
    Regeln hängen an Klassen (`cell-list--alpha`, `cell-list--alpha-upper`),
    nicht an `ol[type=…]`: HTML vergleicht `type` ohne Rücksicht auf
    Groß/Klein, und Chromium kennt den Selektor-Schalter `s` dagegen nicht.

    Args:
        style: Schreibweise; ungültige Werte gelten als „a)“.
    """
    return _LETTER_LIST_PAREN_CSS if coerce_letter_list_style(style) == "a)" else ""


HARD_BREAK_SUFFIX = "\\"


def ends_with_hard_break(line: str) -> bool:
    """Prüft, ob `line` mit genau einem `\\` endet (harter Umbruch).

    Ein doppeltes `\\\\` am Zeilenende zählt bewusst **nicht** als Umbruch,
    sondern bleibt als wörtlicher Text stehen (Escape eines Backslashs).

    Args:
        line: Eine Quellzeile; Leerzeichen am Ende werden ignoriert.

    Returns:
        `True`, wenn die Zeile mit genau einem Backslash endet.
    """
    text = line.rstrip()
    return text.endswith(HARD_BREAK_SUFFIX) and not text.endswith(HARD_BREAK_SUFFIX * 2)


def strip_hard_break(line: str) -> str:
    """Entfernt einen einzelnen abschließenden `\\` (harter Umbruch) von `line`.

    Wird beim Rendern jeder Absatz-/Listenzeile angewandt, damit das
    Umbruchzeichen nie sichtbar in der Ausgabe landet.

    Args:
        line: Eine Quellzeile.

    Returns:
        Die rechts getrimmte Zeile ohne einzelnen Schluss-Backslash.
    """
    text = line.rstrip()
    if ends_with_hard_break(text):
        return text[: -len(HARD_BREAK_SUFFIX)].rstrip()
    return text


def render_inline_line(line: str) -> str:
    """Standard-Darstellung einer Zeile: harter Umbruch weg, Inline-Markup gerendert.

    Escaping (inkl. `&`/`<`/`>`) übernimmt das zentrale `inline_markup`-Paket
    pro Run; hier darf NICHT zusätzlich vorab escaped werden.
    """
    return render_inline_markup(strip_hard_break(line))


def render_cell_text(text: str, line_renderer: Callable[[str], str] | None = None) -> str:
    """Rendert einen Zellentext zu `<p>`/`<ul>`/`<ol>`-Blöcken.

    `line_renderer` bekommt jede Absatzzeile bzw. jeden Listenpunkt (ohne
    Aufzählungszeichen) und liefert dessen HTML; Standard ist
    `render_inline_line`. Leere Zeilen nach `strip_hard_break` entfallen.
    """
    render_line = line_renderer or render_inline_line
    normalized = drop_comment_only_lines(str(text or "").replace("\r\n", "\n").replace("\r", "\n"))

    blocks: list[str] = []
    paragraph_lines: list[str] = []
    list_items: list[str] = []
    list_ordered_type: str | None = None  # None=unordered, '1'/'a'/'A'=ordered
    gap_before = False

    def append_block(tag: str, base_class: str, inner_html: str, extra_attrs: str = "") -> None:
        nonlocal gap_before
        classes = f"{base_class} {CELL_GAP_CLASS}" if gap_before else base_class
        blocks.append(f"<{tag}{extra_attrs} class=\"{classes}\">{inner_html}</{tag}>")
        gap_before = False

    def flush_paragraph() -> None:
        rendered = [render_line(line) for line in paragraph_lines if strip_hard_break(line)]
        if rendered:
            append_block("p", "cell-paragraph", "<br>".join(rendered))
        paragraph_lines.clear()

    def flush_list() -> None:
        items_html = "".join(f"<li>{render_line(item)}</li>" for item in list_items if strip_hard_break(item))
        if items_html:
            if list_ordered_type is None:
                append_block("ul", "cell-list", items_html)
            else:
                type_attr = f" type=\"{list_ordered_type}\"" if list_ordered_type != "1" else ""
                letter_class = _LETTER_LIST_CLASSES.get(list_ordered_type)
                append_block("ol", f"cell-list {letter_class}" if letter_class else "cell-list", items_html, type_attr)
        list_items.clear()

    for raw_line in normalized.split("\n"):
        stripped = raw_line.strip()

        extracted = extract_bullet_text(stripped)
        if extracted is not None:
            item_text, ordered_type = extracted
            flush_paragraph()
            if list_items and list_ordered_type != ordered_type:
                flush_list()
            list_ordered_type = ordered_type
            list_items.append(item_text)
            continue

        if not stripped:
            flush_paragraph()
            flush_list()
            gap_before = bool(blocks)
            continue

        flush_list()
        paragraph_lines.append(stripped)

    flush_paragraph()
    flush_list()
    return "".join(blocks)


def _match_bullet(line: str) -> tuple[int, str, str | None] | None:
    """Einzige Erkennung eines Aufzählungs-/Nummernzeichens am Anfang von `line`.

    Returns:
        ``(Ende des Zeichens samt Leerraum, Text, ordered_type)`` oder ``None``;
        `ordered_type` wie bei `extract_bullet_text`.
    """
    if not line:
        return None

    for marker in ("- ", "* ", "• "):
        if line.startswith(marker):
            return len(marker), line[len(marker):].strip(), None

    digit_match = _ORDERED_DIGIT_RE.match(line)
    if digit_match:
        return digit_match.start(1), digit_match.group(1).strip(), "1"

    alpha_match = _ORDERED_ALPHA_RE.match(line)
    if alpha_match:
        ordered_type = "a" if alpha_match.group(1).islower() else "A"
        return alpha_match.start(2), alpha_match.group(2).strip(), ordered_type

    return None


def extract_bullet_text(line: str) -> tuple[str, str | None] | None:
    """Returns (text, ordered_type) or None.

    ordered_type is None for bullet lists, '1' for digit-ordered,
    'a'/'A' for lower-/upper-alpha ordered lists.
    """
    matched = _match_bullet(line)
    return None if matched is None else (matched[1], matched[2])


def bullet_marker_end(line: str) -> int | None:
    """Spalte hinter dem Aufzählungszeichen (samt Leerraum) einer schon links getrimmten Zeile.

    Gleiche Erkennung wie beim Rendern (`extract_bullet_text`), aber mit
    Position, z. B. für die Editor-Hervorhebung von `- `, `1.` und `a)`.

    Returns:
        Endspalte des Zeichens oder ``None``, wenn die Zeile kein Listenpunkt ist.
    """
    matched = _match_bullet(line)
    return None if matched is None else matched[0]

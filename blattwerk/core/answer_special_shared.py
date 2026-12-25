"""Shared helpers for special answer renderers."""

from __future__ import annotations

import re

from .blatt_kern_shared_parsing import insert_blank_lines_before_lists
from .flag_values import flag_or
from .markdown_factory import new_markdown
from .math_span_protection import convert_markdown_with_math as _convert_markdown_with_math

MARKDOWN_EXTENSIONS = ["tables"]


def _new_markdown_converter():
    """Erzeugt eine frische Markdown-Instanz für einen einzelnen Renderlauf.

    Ohne `nl2br`. Aufbau, Inline-Marker und Listenverhalten kommen aus
    `markdown_factory.new_markdown`.
    """
    return new_markdown(MARKDOWN_EXTENSIONS)


def convert_markdown_with_math(md, text):
    """Rendert `text` per `md.convert(normalize_markdown(...))`, mit Mathe-Schutz.

    Duenner Wrapper um `math_span_protection.convert_markdown_with_math`, der
    dieses Moduls eigenes `normalize_markdown` injiziert -- die
    Mathe-Schutz-Logik selbst lebt in einem eigenen, von beiden
    `_new_markdown_converter()`-Fabriken geteilten Modul (siehe dort), da sie
    unabhaengig davon ist, welche der beiden Fabriken den Konverter erzeugt
    hat; nur die Duplikation der Fabriken selbst ist eine bestehende,
    bewusste Entscheidung.
    """
    return _convert_markdown_with_math(md, text, normalize_markdown)


def _normalize_keyword(value, default=""):
    """Normalisiert optionale Schlüsselwörter für robuste Vergleiche."""
    return (value or default).strip().lower()


def _safe_int(value, default):
    """Konvertiert robust nach int und fällt bei Fehlern auf `default` zurück.

    Einzige Quelle für das nachsichtige Lesen ganzzahliger Optionen in Renderern: Der
    Validator meldet unlesbare Werte, der Renderer zeichnet dann mit dem Standard statt
    abzubrechen. ``OverflowError`` gehört dazu, weil ``int(float("inf"))`` ihn auslöst.

    Args:
        value: Rohwert, etwa ``"12"``, ``12``, ``None`` oder ``"viele"``.
        default: Ergebnis bei fehlendem oder unlesbarem Wert (auch ``None``).

    Example:
        >>> _safe_int("12", 0), _safe_int("viele", 0), _safe_int(None, None), _safe_int(float("inf"), 3)
        (12, 0, None, 3)
    """
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def _safe_float(value, default=None):
    """Konvertiert robust nach float und fällt bei Fehlern auf `default` zurück (Standard ``None``).

    Einzige Kopie für die Antwortblöcke (vorher je eine in `answer_grid_entries`,
    `answer_numberline_values` und `answer_special_crossword`).

    Example:
        >>> _safe_float("2.5"), _safe_float("x"), _safe_float(None, 0.0)
        (2.5, None, 0.0)
    """
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def frame_requested(options):
    """Liest die Block-Option `frame` (Standard: aus) für alle Blöcke mit optionalem Rahmen.

    Eine Stelle für die Regel „Rahmen nur auf ausdrücklichen Wunsch“, die
    `:::numberline` und `:::geometry` teilen (Spec: `_OPT_FRAME` in
    `blatt_validator_constants.py`). Die Blöcke setzen damit eine eigene
    `…-framed`-Klasse; ihr CSS hält den Rahmen sonst transparent, damit die Box
    in beiden Fällen gleich groß bleibt.
    """
    return flag_or((options or {}).get("frame"), default=False)


def normalize_markdown(text):
    """Ergänzt Leerzeilen vor Listen für stabiles Markdown-Rendering.

    Anders als `blatt_kern_shared_parsing.normalize_markdown` fasst diese
    Variante Leerzeilenläufe nicht zusammen; die Listenregel selbst ist
    dieselbe (`insert_blank_lines_before_lists`).
    """
    return "\n".join(insert_blank_lines_before_lists(text.splitlines()))


def _parse_option_list(raw_value):
    """Parst Listenwerte aus `a|b|c` oder `a,b,c` in getrimmte Einträge."""
    if not raw_value:
        return []

    normalized = str(raw_value).replace(",", "|")
    return [item.strip() for item in normalized.split("|") if item.strip()]


_SVG_COLOR_MAX_LENGTH = 64

_SVG_COLOR_PATTERN = re.compile(
    r"#[0-9a-fA-F]{3}"
    r"|#[0-9a-fA-F]{4}"
    r"|#[0-9a-fA-F]{6}"
    r"|#[0-9a-fA-F]{8}"
    r"|(?:rgb|rgba|hsl|hsla)\(\s*[0-9.%,\s]+\)"
    r"|[a-zA-Z]+"
)
"""Whitelist-Muster für als SVG-`style`-Attribut sichere Farbwerte.

Deckt Hex (`#rgb`/`#rrggbb`/`#rrggbbaa`), die Funktionsschreibweisen
`rgb()`/`rgba()`/`hsl()`/`hsla()` (Innenleben nur Ziffern/Punkt/Prozent/
Komma/Whitespace) sowie reine CSS-Farbnamen ab — genau eine dieser Formen,
keine Wiederholung/Verkettung (kein `+`/`{n,m}` um die gesamte Alternation,
sonst liesse sich z. B. `"redred"` oder eine Aneinanderreihung mehrerer
Teilformen durchschleusen). Absichtlich **kein** `match()`+`$`, sondern
`fullmatch()` in `parse_svg_color` — `$` würde in Python-Regex ohne
`re.MULTILINE` auch direkt vor einem abschließenden `\n` matchen und
liesse z. B. `"red\n; javascript:..."` durch. Die Gesamtlänge wird separat
in `parse_svg_color` über `_SVG_COLOR_MAX_LENGTH` begrenzt (Defense-in-Depth
gegen überlange Payloads im generierten Markup) statt im Regex-Pattern
selbst, um die Alternation nicht versehentlich wiederholbar zu machen.
"""


def parse_svg_color(raw_value):
    """Validiert/sanitized einen rohen Farbwert für die Verwendung in einem SVG-`style`-Attribut.

    Liefert `None` bei leerem/fehlendem/zu langem Wert oder wenn der Wert
    nicht dem engen Whitelist-Pattern entspricht — Aufrufer (Renderer wie
    Validator) behandeln `None` einheitlich als "kein gültiger Farbwert
    gesetzt" und fallen auf den bisherigen Theme-Default zurück. Dies ist
    die **einzige** Stelle im Code, die entscheidet, was eine gültige Farbe
    ist; Renderer und Validator rufen exakt diese Funktion auf, damit beide
    Seiten nie auseinanderlaufen können. Sicherheitsrelevant: der
    zurückgegebene Wert wird roh in generiertes SVG-Markup interpoliert,
    daher `fullmatch` (kein `search`/`match`) gegen ein enges
    Zeichen-Whitelist-Pattern statt einer Blacklist gefährlicher Zeichen.
    """
    text = str(raw_value or "").strip()
    if not text or len(text) > _SVG_COLOR_MAX_LENGTH:
        return None
    if not _SVG_COLOR_PATTERN.fullmatch(text):
        return None
    return text


def parse_svg_thickness(raw_value):
    """Validiert einen rohen Dicke-Wert (SVG-`stroke-width`, unitless) für Geometrie-Objekte.

    Liefert `None` bei fehlendem, nicht als `float` parsebarem oder
    nicht-positivem Wert — Aufrufer fallen dann auf die bisherige,
    Theme-abhängige Standarddicke zurück. Einzige Quelle für "was ist eine
    gültige Dicke", von Renderer und Validator gemeinsam genutzt.
    """
    if raw_value is None:
        return None
    try:
        parsed = float(raw_value)
    except (TypeError, ValueError):
        return None
    if parsed <= 0:
        return None
    return parsed


def parse_bullet_list_lines(content):
    """Parses simple `- item`/`* item`/`+ item` (or bare) lines into a plain
    list of item strings, in source order. Shared by any block whose content
    is just a list of items with no further structure (`ordering`; `selfcheck`
    reads explanations and task refs via `selfcheck_items`) -- not `wordsearch`'s tokenizing variant, which additionally
    splits on `,;|` and normalizes to uppercase letters."""
    items = []
    for raw_line in (content or "").splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        bullet_match = re.match(r"^[-*+]\s+(.*)$", stripped)
        text = bullet_match.group(1).strip() if bullet_match else stripped
        if text:
            items.append(text)
    return items


DISTRACTOR_PREFIX_RE = re.compile(r"^~\s+")
"""Ablenker-Markierung `~ ` vor einem Eintrag (`ordering`, `matching`, `cloze`-Wortbank).

Das Leerzeichen ist Pflicht: `~~durchgestrichen~~` am Eintragsanfang ist Formatierung,
kein Ablenker."""


def split_distractor(text) -> tuple[str, bool]:
    """Trennt die Ablenker-Markierung `~ ` vom Eintrag.

    Einzige Regel für Ablenker in allen Antwortblöcken: Ein Ablenker steht mit im
    Arbeitsblatt, gehört aber zu keiner Lösung (keine Nummer, kein Partner, keine Lücke).

    Args:
        text: Eintrag, wie er im Blockinhalt steht (ohne Listenzeichen).

    Returns:
        ``(anzeigetext, ist_ablenker)``.

    Example:
        >>> split_distractor("~ Auto waschen"), split_distractor("~~alt~~ neu"), split_distractor("Backen")
        (('Auto waschen', True), ('~~alt~~ neu', False), ('Backen', False))
    """
    value = str(text)
    match = DISTRACTOR_PREFIX_RE.match(value)
    if match:
        return value[match.end():].strip(), True
    return value, False


def _as_text_list(value):
    """Normalisiert Werte zu einer nicht-leeren Liste aus Strings."""
    if value is None:
        return []

    if isinstance(value, list):
        items = value
    else:
        items = _parse_option_list(str(value))

    normalized = []
    for item in items:
        text = str(item).strip()
        if text:
            normalized.append(text)
    return normalized

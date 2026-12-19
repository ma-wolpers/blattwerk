"""Gestaltungsoptionen eines Material-Dokuments: Werte, Parser, Standardwerte je Unterart.

Jede Unterart beschreibt ihr Raster und ihre Standardwerte in einem
`KindLayout` (`kinds.py`); `resolve_options` baut daraus zusammen mit dem
Frontmatter die gültigen `MaterialOptions`. Ungültige oder für die Unterart
nicht vorgesehene Werte fallen still auf den Standard zurück -- der Validator
(`validator.py`) meldet sie über `option_problems`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ..text_block_html import DEFAULT_LETTER_LIST_STYLE

OPTION_ORIENTATION = "ausrichtung"
OPTION_BOLD = "fett"
OPTION_MARGIN = "rand"
OPTION_FONT_SIZE = "schriftgroesse"
OPTION_PER_PAGE = "pro_seite"
OPTION_COPIES = "kopien"
OPTION_SHUFFLE = "mischen"
ALL_OPTIONS = (
    OPTION_ORIENTATION,
    OPTION_BOLD,
    OPTION_FONT_SIZE,
    OPTION_PER_PAGE,
    OPTION_COPIES,
    OPTION_MARGIN,
    OPTION_SHUFFLE,
)
"""Alle Gestaltungsoptionen in Vorlagen- und Anleitungsreihenfolge; welche eine Unterart kennt, sagt `MaterialKind.options`."""

ORIENTATIONS = ("hoch", "quer")
FONT_SIZE_MODES = ("einheitlich", "maximal")
BOOL_TRUE = ("ja", "true", "1", "an")
BOOL_FALSE = ("nein", "false", "0", "aus")
MAX_MARGIN_MM = 80.0
MAX_COPIES = 100
DEFAULT_SHUFFLE = 1
MAX_SHUFFLE = 9999


@dataclass(frozen=True)
class KindLayout:
    """Raster und Standardwerte einer Unterart.

    Attributes:
        per_page_choices: Erlaubte Werte für `pro_seite`, aufsteigend.
        portrait_grid: Raster `(Spalten, Zeilen)` je `pro_seite` für
            hochkant; quer vertauscht beides (`grid_shape`).
        default_per_page: Standard für `pro_seite`.
        default_bold: Standard für `fett`.
        default_margin_mm: Standard für `rand` bei einer Karte pro Seite.
        default_grid_margin_mm: Standard für `rand` bei mehreren Karten pro
            Seite -- sonst würden kleine Karten winzig.
    """

    per_page_choices: tuple[int, ...]
    portrait_grid: Mapping[int, tuple[int, int]]
    default_per_page: int
    default_bold: bool
    default_margin_mm: float
    default_grid_margin_mm: float

    def default_margin_for(self, per_page: int) -> float:
        """Standard-`rand` für ein Raster mit `per_page` Karten pro Seite."""
        return self.default_margin_mm if per_page == 1 else self.default_grid_margin_mm


@dataclass(frozen=True)
class MaterialOptions:
    """Aufgelöste, gültige Gestaltungsoptionen eines Material-Dokuments.

    Attributes:
        ausrichtung: `"hoch"` (A4 hochkant) oder `"quer"` (A4 quer).
        fett: Ob der Kartentext fett gesetzt wird.
        rand_mm: Abstand zwischen Text und Kartenrand in Millimetern, auf
            allen vier Seiten; bei einer Karte pro Seite der Seitenrand.
        schriftgroesse: `"einheitlich"` -- alle Felder bekommen dieselbe
            Größe (die größte, bei der *jedes* passt) -- oder `"maximal"` --
            jedes Feld wird für sich so groß wie möglich.
        pro_seite: Karten pro A4-Seite, einer der Werte aus
            `KindLayout.per_page_choices`.
        kopien: Wie oft jede Karte hintereinander gedruckt wird (1..`MAX_COPIES`).
        mischen: Startwert der Zufallsreihenfolge (1..`MAX_SHUFFLE`), z. B.
            für die Domino-Kette: gleiche Zahl = gleiches Ergebnis, damit
            Vorschau und Export übereinstimmen.
        buchstabenliste: Schreibweise von Buchstabenlisten („a)“/„a.“). Kommt
            nicht aus dem Frontmatter, sondern aus der App-Einstellung
            (`material.settings`); `render_material_html` setzt sie.
    """

    ausrichtung: str
    fett: bool
    rand_mm: float
    schriftgroesse: str
    pro_seite: int
    kopien: int
    mischen: int = DEFAULT_SHUFFLE
    buchstabenliste: str = DEFAULT_LETTER_LIST_STYLE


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
    """Liest den Rand in mm (Komma oder Punkt); `None` bei Nicht-Zahl oder außerhalb 0..80 mm."""
    if isinstance(value, bool):
        return None
    try:
        margin = float(str(value).strip().replace(",", "."))
    except ValueError:
        return None
    return margin if 0 <= margin <= MAX_MARGIN_MM else None


def parse_int_option(value: object) -> int | None:
    """Ganzzahl aus YAML-Wert oder Text; `bool` und Kommazahlen zählen nicht."""
    if isinstance(value, bool):
        return None
    try:
        return int(str(value).strip())
    except ValueError:
        return None


def parse_copies_option(value: object) -> int | None:
    """Liest `kopien`; `None` bei Nicht-Ganzzahl oder außerhalb 1..`MAX_COPIES`."""
    count = parse_int_option(value)
    return count if count is not None and 1 <= count <= MAX_COPIES else None


def _choice(value: object, choices: tuple[str, ...]) -> str | None:
    """Normalisierter Wert, wenn er in `choices` steht, sonst `None`."""
    normalized = str(value).strip().lower()
    return normalized if normalized in choices else None


def _parse_option(name: str, value: object, layout: KindLayout):
    """Liest eine Option; `None` heißt ungültig. Einzige Stelle für die Werteregeln.

    `resolve_options` und `option_problems` nutzen beide diese Funktion, damit
    Renderer und Validator nie verschieden entscheiden.
    """
    if name == OPTION_ORIENTATION:
        return _choice(value, ORIENTATIONS)
    if name == OPTION_FONT_SIZE:
        return _choice(value, FONT_SIZE_MODES)
    if name == OPTION_BOLD:
        return parse_bool_option(value)
    if name == OPTION_MARGIN:
        return parse_margin_option(value)
    if name == OPTION_PER_PAGE:
        count = parse_int_option(value)
        return count if count in layout.per_page_choices else None
    if name == OPTION_COPIES:
        return parse_copies_option(value)
    if name == OPTION_SHUFFLE:
        seed = parse_int_option(value)
        return seed if seed is not None and 1 <= seed <= MAX_SHUFFLE else None
    raise KeyError(name)


def allowed_values_text(name: str, layout: KindLayout) -> str:
    """Erlaubte Werte einer Option als kurzer Text für Meldungen und Anleitung."""
    texts = {
        OPTION_ORIENTATION: ", ".join(ORIENTATIONS),
        OPTION_FONT_SIZE: ", ".join(FONT_SIZE_MODES),
        OPTION_BOLD: "ja, nein",
        OPTION_MARGIN: f"Zahl in mm von 0 bis {MAX_MARGIN_MM:g}",
        OPTION_PER_PAGE: ", ".join(str(count) for count in layout.per_page_choices),
        OPTION_COPIES: f"ganze Zahl von 1 bis {MAX_COPIES}",
        OPTION_SHUFFLE: f"ganze Zahl von 1 bis {MAX_SHUFFLE}",
    }
    return texts[name]


def resolve_options(meta: Mapping, layout: KindLayout, allowed: tuple[str, ...]) -> MaterialOptions:
    """Baut `MaterialOptions` aus Frontmatter und Unterart-Vorgaben.

    Args:
        meta: Frontmatter-Mapping; fehlende Keys ergeben den Standardwert.
        layout: Raster und Standardwerte der Unterart.
        allowed: Optionen, die die Unterart kennt; andere werden ignoriert.

    Returns:
        Vollständig aufgelöste, gültige Optionen. Der `rand`-Standard hängt
        vom aufgelösten `pro_seite` ab (`KindLayout.default_margin_for`).
    """

    def value(name: str, default):
        """Gültiger Frontmatter-Wert der Option oder `default`."""
        if name not in allowed or name not in meta:
            return default
        parsed = _parse_option(name, meta[name], layout)
        return default if parsed is None else parsed

    per_page = value(OPTION_PER_PAGE, layout.default_per_page)
    return MaterialOptions(
        ausrichtung=value(OPTION_ORIENTATION, ORIENTATIONS[0]),
        fett=value(OPTION_BOLD, layout.default_bold),
        rand_mm=value(OPTION_MARGIN, layout.default_margin_for(per_page)),
        schriftgroesse=value(OPTION_FONT_SIZE, FONT_SIZE_MODES[0]),
        pro_seite=per_page,
        kopien=value(OPTION_COPIES, 1),
        mischen=value(OPTION_SHUFFLE, DEFAULT_SHUFFLE),
    )


def option_problems(meta: Mapping, layout: KindLayout, allowed: tuple[str, ...]) -> tuple[list[str], list[str]]:
    """Ungültige und für die Unterart nicht vorgesehene Optionen im Frontmatter.

    Returns:
        ``(ungueltig, nicht_vorgesehen)``: je eine Liste kurzer Texte. Nicht
        gesetzte Optionen sind kein Problem -- dann gilt der Standard.
    """
    invalid: list[str] = []
    unexpected: list[str] = []
    for name in ALL_OPTIONS:
        if name not in meta:
            continue
        if name not in allowed:
            unexpected.append(name)
        elif _parse_option(name, meta[name], layout) is None:
            invalid.append(f"{name}: '{meta[name]}' (erlaubt: {allowed_values_text(name, layout)})")
    return invalid, unexpected


def grid_shape(options: MaterialOptions, layout: KindLayout) -> tuple[int, int]:
    """Raster `(Spalten, Zeilen)` einer Seite; quer vertauscht das Hochkant-Raster.

    Beispiel: 12 pro Seite hochkant = 3 Spalten × 4 Zeilen, quer = 4 × 3.
    """
    cols, rows = layout.portrait_grid[options.pro_seite]
    return (cols, rows) if options.ausrichtung == ORIENTATIONS[0] else (rows, cols)

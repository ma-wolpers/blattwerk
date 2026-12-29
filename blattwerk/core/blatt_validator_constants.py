"""Bekannte Blocktypen, erlaubte Optionen und Wertemengen für den Blattwerk-Validator.

Reine Datendatei (Sets/Dicts ohne Logik) — als Datenmodul vom 300-Zeilen-Limit ausgenommen;
die Spec-Datentypen und `MISSING` stehen in `blatt_validator_specs.py` und werden re-exportiert.
`BLOCK_ALLOWED_OPTIONS` ist die normative Quelle für "welche `key=value`-
Optionen darf ein `:::blocktyp ...`-Header haben"; analog zur
Geometry-Objekt-Ebene (`GEOMETRY_ENTRY_ALLOWED_KEYS` in
`answer_grid_entries.py`) lebt dieses Wissen nur hier, nicht zusätzlich
verteilt über Validierungscode.
"""

# line-limit: data-only
from __future__ import annotations

from .answer_scoring import DEFAULT_SCORING, SCORING_ALIASES, SCORING_OPTION
from .blatt_kern_shared_data import CONTROL_MARKERS, JA_NEIN_BOOLEAN_TOKENS
from .crossword_symbol_presets import SYMBOL_THEME_NAMES
from .derived_block_catalog import DERIVED_BLOCK_NAMES, DERIVED_BLOCKS, derive_option_specs
from .diagram_block_catalog import DIAGRAM_BLOCK_NAMES, DIAGRAM_BLOCKS
from .object_alignment import OBJECT_ALIGN_ALIASES
from .page_fill_blocks import FILL_OPTION, FILL_VALUES
from .wordbank_position import WORDBANK_POSITIONS
from .document_labels_data import LANGUAGES
from .document_type_registry import KNOWN_DOCUMENT_TYPES
from ..styles.blatt_styles_data import FONT_PROFILE_ORDER
from .blatt_validator_specs import ID_OPTION, MISSING, BlockOptionSpec, FrontmatterFieldSpec  # noqa: F401 -- re-exportiert

REQUIRED_FRONTMATTER_FIELDS = ("Titel", "Fach", "Thema")


TRUTHY_META_BOOLEAN_TOKENS = frozenset(
    {
        "1", "true", "wahr", "ja", "yes", "on",
        "0", "false", "falsch", "nein", "no", "off",
    }
)
"""Das von `_is_truthy_meta_bool` (`blatt_validator_value_helpers.py`, genutzt von
`FM005`) akzeptierte Boolean-Vokabular; die Funktion liest genau diese Menge. **Nicht** identisch mit
`JA_NEIN_BOOLEAN_TOKENS` (`blatt_kern_shared_data.py`, genutzt von `FM006`/
`_meta_bool_ja_nein`: ohne `wahr`/`falsch`, dafür mit `j`/`n`) -- zwei echte,
unterschiedliche Boolean-Parser im Code, absichtlich getrennt geführt statt
künstlich vereinheitlicht."""


KNOWN_BLOCK_TYPES = {
    "raw",
    "material",
    "info",
    "task",
    "subtask",
    "lines",
    "grid",
    "geometry",
    "dots",
    "space",
    "table",
    "numberline",
    "mc",
    "cloze",
    "matching",
    "wordsearch",
    "crossword",
    "ordering",
    "checkgrid",
    "mindmap",
    "writebox",
    "solution",
    "expectation",
    "columns",
    "nextcol",
    "endcolumns",
    "help",
    "qrcode",
    "pagebreak",
    "framebreak",
    "slidechromeoff",
    "sectionmark",
    "vspacer",
    "aidsplit",
    "choicesplit",
    "evaluation",
    "operators",
}
REMOVED_BLOCK_NAMES = {"hilfe": "help", "struktogramm": "structogram"}
"""Frühere deutsche Blocknamen und ihr Ersatz (Fehler `BL013`, Umstellung per
`tools/migrate_block_names.py`). Blocknamen sind einheitlich englisch, ohne Aliase."""
KNOWN_BLOCK_TYPES |= DIAGRAM_BLOCK_NAMES | DERIVED_BLOCK_NAMES
BODYLESS_BLOCK_TYPES = frozenset(
    {spec.block_type for spec in CONTROL_MARKERS if spec.block_type}
    | {"columns", "nextcol", "endcolumns", "evaluation", "operators", "qrcode"}
)
"""Blocktypen ohne Inhalt: immer einzeilig als `:::name … :::` geschrieben.

Ohne `:::` am Zeilenende würde der Parser auf einen Inhalt bis zum nächsten
`:::` warten und folgenden Text verschlucken. Die Pseudo-Blöcke der
Kontrollmarker kommen aus `CONTROL_MARKERS`. Nutzer: Completion (setzt
`name :::` ein) und das Block-Einfügen (übernimmt keine Markierung);
`tests/test_block_insert_snippets.py` prüft, dass ihre Snippets einzeilig sind."""
KNOWN_SHOW_VALUES = {"worksheet", "solution", "both"}
KNOWN_BLOCK_MODE_VALUES = {"worksheet", "solution"}
KNOWN_PRESENTATION_LAYOUTS = {
    "presentation_16_9",
    "presentation_16_10",
    "presentation_4_3",
}
GRID_MARKER_SHOW_VALUES = {"&", "§", "%"}
KNOWN_GRID_LINE_STYLES = {"solid", "dashed"}
"""Erlaubte Werte für die Block-Option `line=...` bei `:::grid`/`:::geometry`.

Steuert den Linienstil des Rasterhintergrunds selbst. Dieselbe Wertemenge gilt
für das gleichnamige Objekt-Feld `pairs[].line`/`functions[].line` in der
Geometry-YAML-DSL (Linienstil einzelner Strecken bzw. Graphen, Standards in
`GEOMETRY_LINE_STYLE_DEFAULTS`); geprüft wird es dort separat als `AN012`
(`_validate_geometry_entry_fields`), die Block-Option als `OP002`.
"""
KNOWN_GEOMETRY_BACKGROUND_STYLES = {"none", "lines", "dots"}
"""Erlaubte Werte für die Block-Option `background=...` bei `:::geometry` (nur dort, nicht `:::grid`).

`:::grid` (reines Karopapier) behält seinen eigenen, immer aktiven
Hintergrund-Renderpfad unverändert -- diese Option existiert nur für
`:::geometry`, das seit der Entkopplung von `:::grid`s Modell standardmäßig
(`none`) *kein* Hintergrundraster mehr zeichnet.
"""
GEOMETRY_MARGIN_DEFAULT = 0.5
"""Standard-Randbereich von `:::geometry` (`margin=`) in Rasterzellen je Seite.

Der Randbereich ist ein Saum um die Hauptfläche: Hintergrund, Achsen und
Objekte laufen dort weiter, Ticks und Tick-Zahlen nicht, und er zählt nicht zur
Fläche (`AN040`). `height=13` mit Standardrand ist also 14 Zellen hoch.
"""
GEOMETRY_MARGIN_LIMIT = 1.0
"""Exklusive Obergrenze für `margin=` -- ab einer ganzen Zelle wäre der Saum eine weitere Rasterzeile."""
KNOWN_ALIGN_VALUES = set(OBJECT_ALIGN_ALIASES)
"""Erlaubte Werte für die Objekt-Ausrichtungsoption `align`/`alignment`
(deutsche und englische Schreibweisen), abgeleitet aus `object_alignment.OBJECT_ALIGN_ALIASES`,
das auch die Renderer lesen. Normative Quelle für
`_is_valid_object_align` (`blatt_validator_value_helpers.py`) -- lebt hier
statt als Inline-Literal, damit `BLOCK_OPTION_SPECS` (unten) dieselbe
Menge referenzieren kann, ohne sie zu duplizieren. Gilt **nicht** für
`table`/`matching`, die ihre eigene, abweichende `align`-Semantik haben
(siehe `BLOCK_OPTION_SPECS`-Eintrag dort)."""

NUMBERLINE_ANSWER_TYPES = {"numberline"}
MARKER_SHOW_SECTIONS_BY_ANSWER_TYPE = {
    "geometry": ("points", "pairs", "functions", "polygons", "circles"),
    "numberline": ("labels", "answers", "arcs", "jumps", "arrows", "boxes", "blanks"),
}
"""`sequence` bleibt hier bewusst ausgenommen (vorbestehende, hier nicht behobene Lücke)."""
KNOWN_WORK_VALUES = {
    "single",
    "sgl",
    "ea",
    "einzel",
    "partner",
    "pa",
    "group",
    "grp",
    "ga",
    "gruppe",
}
KNOWN_ACTION_VALUES = {
    "exchange",
    "exc",
    "austauschen",
    "aus",
    "decide",
    "dec",
    "entscheiden",
    "ent",
    "experiment",
    "experimentieren",
    "exp",
    "reflect",
    "reflektieren",
    "ref",
    "read",
    "rd",
    "lesen",
    "les",
    "calculate",
    "calc",
    "rechnen",
    "rech",
    "match",
    "mat",
    "zuordnen",
    "zuo",
    "write",
    "wrt",
    "schreiben",
    "schr",
    "draw",
    "drw",
    "zeichnen",
    "zei",
}
KNOWN_HINT_VALUES = {
    "tip",
    "tipp",
    "tp",
    "hint",
    "definition",
    "def",
    "remember",
    "rem",
    "reminder",
    "erinnerung",
    "eri",
    "term",
    "tm",
    "fachwort",
    "fw",
    "expert",
    "experte",
    "exp",
}
"""`gruppenarbeit`/`einzelarbeit`/`partnerarbeit`/`expertenaufgabe` sind
bewusst entfernt (nicht nur aus der Completion): Data-noise-Langformen ohne
kürzeres eigenständiges Konzept, ersetzt durch `gruppe`/`einzel`/`partner`/
`experte`. Alte Werte lösen künftig `OP002` aus -- echte Syntaxänderung,
siehe `OPTION_VALUE_STYLE_CATALOGS`-Migrationsnotiz unten."""

_WORK_VALUE_STYLES = (
    {"english": "single", "abbreviation_english": "sgl", "german": "einzel", "abbreviation_german": "ea"},
    {"english": "partner", "abbreviation_english": "pa", "german": "partner", "abbreviation_german": "pa"},
    {"english": "group", "abbreviation_english": "grp", "german": "gruppe", "abbreviation_german": "ga"},
)
_ACTION_VALUE_STYLES = (
    {"english": "exchange", "abbreviation_english": "exc", "german": "austauschen", "abbreviation_german": "aus"},
    {"english": "decide", "abbreviation_english": "dec", "german": "entscheiden", "abbreviation_german": "ent"},
    {"english": "experiment", "abbreviation_english": "exp", "german": "experimentieren", "abbreviation_german": "exp"},
    {"english": "reflect", "abbreviation_english": "ref", "german": "reflektieren", "abbreviation_german": "ref"},
    {"english": "read", "abbreviation_english": "rd", "german": "lesen", "abbreviation_german": "les"},
    {"english": "calculate", "abbreviation_english": "calc", "german": "rechnen", "abbreviation_german": "rech"},
    {"english": "match", "abbreviation_english": "mat", "german": "zuordnen", "abbreviation_german": "zuo"},
    {"english": "write", "abbreviation_english": "wrt", "german": "schreiben", "abbreviation_german": "schr"},
    {"english": "draw", "abbreviation_english": "drw", "german": "zeichnen", "abbreviation_german": "zei"},
)
_ALIGN_VALUE_STYLES = (
    {"english": "left", "abbreviation_english": "l", "german": "links", "abbreviation_german": "l"},
    {"english": "right", "abbreviation_english": "r", "german": "rechts", "abbreviation_german": "r"},
    {"english": "center", "abbreviation_english": "c", "german": "mitte", "abbreviation_german": "m"},
    {"english": "justify", "abbreviation_english": "j", "german": "blocksatz", "abbreviation_german": "b"},
)
_HINT_VALUE_STYLES = (
    {"english": "tip", "german": "tipp", "abbreviation_german": "tp"},
    {"english": "definition", "abbreviation_english": "def", "german": "definition", "abbreviation_german": "def"},
    {"english": "remember", "abbreviation_english": "rem", "german": "erinnerung", "abbreviation_german": "eri"},
    {"english": "term", "abbreviation_english": "tm", "german": "fachwort", "abbreviation_german": "fw"},
    {"english": "expert", "abbreviation_english": "exp", "german": "experte", "abbreviation_german": "exp"},
)

OPTION_VALUE_STYLE_CATALOGS = (
    (KNOWN_WORK_VALUES, _WORK_VALUE_STYLES),
    (KNOWN_ACTION_VALUES, _ACTION_VALUE_STYLES),
    (KNOWN_ALIGN_VALUES, _ALIGN_VALUE_STYLES),
    (KNOWN_HINT_VALUES, _HINT_VALUE_STYLES),
)
"""Kuratierter Katalog: pro Konzept je ein deutscher und englischer Wert samt
sprachspezifischer Abkürzung (`abbreviation_english`/`abbreviation_german`).
Handverlesene Daten, **keine automatisch aus der Wortlänge abgeleitete
Abkürzung** -- der Resolver (`completion_catalogs.py`) liest diese Tabellen
nur aus, er berechnet nichts selbst. Zuordnung zur jeweiligen `KNOWN_*_VALUES`-
Menge erfolgt über Mengengleichheit (nicht über den Optionsnamen-String),
damit z. B. `table`s eigene, abweichende `alignment`-Menge unberührt bleibt.
Jeder hier referenzierte Wert (Sprachform wie Abkürzung) muss in der
zugehörigen `KNOWN_*_VALUES`-Menge enthalten sein -- per Guardrail-Test
abgesichert (`tests/test_blatt_validator_constants.py`)."""

BLOCK_OPTION_KEY_ALIASES = {
    "numberline": frozenset({"minimum", "maximum", "signed_positive"}),
    "mc": frozenset({"true_false"}),
    "matching": frozenset({"orientation", "links"}),
    "columns": frozenset({"ratio"}),
    "qrcode": frozenset({"width", "height", "max-width"}),
}
"""Je Blocktyp ausschließlich die aus der Editor-Completion **auszublendenden
Alias-Schlüssel** (nicht die kanonische Form -- die ergibt sich implizit
daraus, dass sie in `BLOCK_ALLOWED_OPTIONS[block_type]` bleibt und hier
nicht aufgeführt ist). Rein Completion-seitig: Alias-Schlüssel bleiben in
`BLOCK_OPTION_SPECS`/`BLOCK_ALLOWED_OPTIONS` vollständig gültig und werden
vom Validator weiterhin akzeptiert -- im Gegensatz zu den oben entfernten
`work`/`hint`-Werten ist dies **keine** Syntaxänderung. Absichtlich
blockbezogen (nicht global), da z. B. `qrcode`s `width` ein Alias von `w`
ist, `table`s eigenes `width` aber primär/kanonisch. `tick_spacing_mm`/
`tick_spacing_cm`/`tick_spacing`, `max_width_mm`/`max_width_cm` (numberline)
sowie `matches`/`worksheet_matches` (matching) sind bewusst NICHT hier
aufgeführt: unterschiedliche Einheiten bzw. Konzepte, keine austauschbaren
Namen für denselben Wert."""

ANSWER_BLOCK_TYPES = {
    "lines",
    "grid",
    "geometry",
    "dots",
    "space",
    "table",
    "numberline",
    "mc",
    "cloze",
    "matching",
    "wordsearch",
    "crossword",
    "ordering",
    "checkgrid",
}
KNOWN_ANSWER_TYPES = ANSWER_BLOCK_TYPES
YAML_ANSWER_TYPES = {
    "geometry",
    "numberline",
    "table",
    "matching",
    "crossword",
    "checkgrid",
}


# -- Wiederverwendete Optionskonzepte (identische Bedeutung über mehrere Blöcke) --
# Instanzen werden in mehreren Block-Tupeln unten referenziert statt dupliziert.

_OPT_SHOW = BlockOptionSpec("show", "enum", frozenset(KNOWN_SHOW_VALUES), True, "both")
_OPT_MODE = BlockOptionSpec("mode", "enum", frozenset(KNOWN_BLOCK_MODE_VALUES), True, MISSING)
_OPT_ALIGN = BlockOptionSpec("align", "enum", frozenset(KNOWN_ALIGN_VALUES), True, MISSING)
# Schreibfelder (`page_fill_blocks.PAGE_FILL_BLOCK_TYPES`): ohne Angabe feste Höhe.
_OPT_FILL = BlockOptionSpec(FILL_OPTION, "enum", FILL_VALUES, True, None)
# Ankreuz-Wertung in Klausuren (`answer_scoring`). Eigener Prüfzweig statt `OP002` (nur ein
# Hinweis): einen unbekannten Wert meldet `blatt_validator_scoring` als Fehler `KL018`.
_OPT_SCORING = BlockOptionSpec(SCORING_OPTION, "enum", frozenset(SCORING_ALIASES), True, DEFAULT_SCORING)
_OPT_ALIGNMENT_GENERIC = BlockOptionSpec(
    "alignment", "enum", frozenset(KNOWN_ALIGN_VALUES), True, MISSING
)
_OPT_WORK = BlockOptionSpec("work", "enum", frozenset(KNOWN_WORK_VALUES), True, "single")
_OPT_ACTION = BlockOptionSpec("action", "enum", frozenset(KNOWN_ACTION_VALUES), True, None)
_OPT_HINT = BlockOptionSpec("hint", "enum", frozenset(KNOWN_HINT_VALUES), True, None)
_OPT_LINE = BlockOptionSpec("line", "enum", frozenset(KNOWN_GRID_LINE_STYLES), True, "solid")
_OPT_TITLE = BlockOptionSpec("title", "text", None, False, MISSING)
_OPT_AFB = BlockOptionSpec("afb", "enum", frozenset({"1", "2", "3"}), True, MISSING)
_OPT_BONUS = BlockOptionSpec("bonus", "boolean", None, False, False)
_OPT_ID = ID_OPTION
_OPT_WIDTHS = BlockOptionSpec("widths", "text", None, False, MISSING)
_CSS_AUTO = frozenset({"auto"})
"""`allowed_values` einer `css_length`-Option = zusätzlich erlaubte Schlüsselwörter (nur dort, wo der Renderer `auto` versteht)."""
DEFAULT_GRID_SCALE = "0.5cm"
"""Kästchengröße des Rechenhefts: Standard von `scale=` bei `grid`/`geometry` und Kästchen der schriftlichen Rechenblöcke."""
_OPT_SCALE = BlockOptionSpec("scale", "css_length", None, False, DEFAULT_GRID_SCALE)
_OPT_FRAME = BlockOptionSpec("frame", "boolean", None, False, False)
_DIAGRAM_COMMON_OPTIONS = (
    BlockOptionSpec("width", "css_length", None, False, "100%"),
    _OPT_SHOW,
    _OPT_MODE,
    _OPT_ALIGN,
)
"""Optionen jedes Diagrammblocks, hinter dessen eigenen aus `diagram_block_catalog`."""
_COMMON_OPTION_SPECS = {spec.name: spec for spec in (_OPT_ALIGN, _OPT_ID)}
"""Blockübergreifende Optionen, die ein abgeleiteter Block über `DerivedBlockSpec.common` beim Namen nennt."""


BLOCK_OPTION_SPECS: dict[str, tuple[BlockOptionSpec, ...]] = {
    "material": (_OPT_TITLE, _OPT_SHOW, _OPT_MODE, _OPT_ALIGN),
    "info": (
        BlockOptionSpec("type", "enum", frozenset({"default", "warning", "note"}), True, "default"),
        _OPT_SHOW,
        _OPT_MODE,
        _OPT_ALIGN,
    ),
    "task": (
        BlockOptionSpec("points", "text", None, False, MISSING),
        BlockOptionSpec("time", "text", None, False, MISSING),
        _OPT_WORK,
        _OPT_ACTION,
        _OPT_HINT,
        _OPT_AFB,
        _OPT_BONUS,
        _OPT_SHOW,
        _OPT_MODE,
        _OPT_TITLE,
        _OPT_ID,
        _OPT_ALIGN,
    ),
    "subtask": (
        BlockOptionSpec("points", "text", None, False, MISSING),
        BlockOptionSpec("time", "text", None, False, MISSING),
        _OPT_AFB,
        _OPT_BONUS,
        _OPT_WORK,
        _OPT_ACTION,
        _OPT_SHOW,
        _OPT_MODE,
        _OPT_ID,
        _OPT_ALIGN,
    ),
    "lines": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("rows", "integer", None, False, 3),
        BlockOptionSpec("height", "css_length", None, False, MISSING),
        _OPT_FILL,
        _OPT_ALIGN,
    ),
    "grid": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("rows", "integer", None, False, 5),
        BlockOptionSpec(
            "cols", "integer", None, False, MISSING
        ),  # ohne Angabe automatisch aus Druckbreite/scale berechnet
        _OPT_SCALE,
        _OPT_LINE,
        _OPT_FILL,
        _OPT_ALIGN,
    ),
    "geometry": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("width", "integer", None, False, 20),
        BlockOptionSpec("height", "integer", None, False, 5),
        _OPT_SCALE,
        _OPT_LINE,
        BlockOptionSpec("background", "enum", frozenset(KNOWN_GEOMETRY_BACKGROUND_STYLES), True, "none"),
        BlockOptionSpec("axis", "boolean", None, False, False),
        BlockOptionSpec("axis_label_x", "text", None, False, "x"),
        BlockOptionSpec("axis_label_y", "text", None, False, "y"),
        BlockOptionSpec("labels", "enum", frozenset({"auto", "fixed"}), True, "auto"),
        BlockOptionSpec("origin", "text", None, False, MISSING),  # Format "col,row"
        BlockOptionSpec("step_x", "number", None, False, 1.0),
        BlockOptionSpec("step_y", "number", None, False, 1.0),
        BlockOptionSpec("margin", "number", None, False, GEOMETRY_MARGIN_DEFAULT),
        BlockOptionSpec("unit", "text", None, False, MISSING),  # Einheit der Maße in `construction` (label==)
        _OPT_FRAME,
        _OPT_ALIGN,
    ),
    "dots": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("height", "css_length", None, False, "4cm"),
        _OPT_FILL,
        _OPT_ALIGN,
    ),
    "space": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("height", "css_length", None, False, "3cm"),
        _OPT_FILL,
        _OPT_ALIGN,
    ),
    "table": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("rows", "integer", None, False, MISSING),
        BlockOptionSpec("cols", "integer", None, False, MISSING),
        BlockOptionSpec("width", "css_length", None, False, MISSING),
        _OPT_WIDTHS,
        BlockOptionSpec(
            "alignment",
            "enum",
            frozenset({"left", "right", "center", "justify", "l", "r", "c", "j"}),
            False,
            MISSING,
        ),  # eigene Semantik (auch pro Spalte, Kurzformen l/r/c/j) -- NICHT über _is_valid_object_align geprüft
        BlockOptionSpec("row_height", "css_length", None, False, MISSING),
        BlockOptionSpec("column_headers", "text", None, False, MISSING),
        BlockOptionSpec("row_headers", "text", None, False, MISSING),
    ),
    "numberline": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("height", "css_length", _CSS_AUTO, False, "2.7cm"),
        BlockOptionSpec("width", "css_length", _CSS_AUTO, False, MISSING),  # ohne Angabe: full_width bzw. natürliche Breite
        BlockOptionSpec("min", "number", None, False, MISSING),
        BlockOptionSpec("max", "number", None, False, MISSING),
        BlockOptionSpec("minimum", "number", None, False, MISSING),  # Alias von min
        BlockOptionSpec("maximum", "number", None, False, MISSING),  # Alias von max
        BlockOptionSpec("tick_step", "number", None, False, MISSING),
        BlockOptionSpec("ticks", "text", None, False, MISSING),
        BlockOptionSpec("tick_spacing_mm", "number", None, False, MISSING),
        BlockOptionSpec("tick_spacing_cm", "number", None, False, MISSING),
        BlockOptionSpec("tick_spacing", "number", None, False, MISSING),
        BlockOptionSpec("major_every", "integer", None, False, 0),
        BlockOptionSpec("max_width_mm", "number", None, False, MISSING),
        BlockOptionSpec("max_width_cm", "number", None, False, MISSING),
        BlockOptionSpec("full_width", "boolean", None, False, MISSING),
        BlockOptionSpec("positive_sign", "boolean", None, False, MISSING),
        BlockOptionSpec("signed_positive", "boolean", None, False, MISSING),  # Alias von positive_sign
        _OPT_FRAME,
        _OPT_ALIGN,
    ),
    "mc": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("inline", "boolean", None, False, False),
        BlockOptionSpec("tf", "boolean", None, False, False),
        BlockOptionSpec("true_false", "boolean", None, False, False),  # Alias von tf
        BlockOptionSpec("correct", "text", None, False, MISSING),
        BlockOptionSpec("options", "text", None, False, MISSING),
        _OPT_SCORING,
        _OPT_WIDTHS,
        _OPT_ALIGN,
    ),
    "cloze": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec(
            "gap", "enum", frozenset({"fixed", "equal", "same", "uniform", "gleich", "approx"}), False, "approx"
        ),
        BlockOptionSpec("gap_length", "integer", None, False, 10),
        BlockOptionSpec("words", "text", None, False, MISSING),  # Wortbank-Position, nicht die Lückenwörter selbst
        BlockOptionSpec("words_multi", "boolean", None, False, True),
        BlockOptionSpec("layout", "text", None, False, MISSING),
        _OPT_ALIGN,
    ),
    "matching": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("layout", "text", None, False, MISSING),
        BlockOptionSpec("orientation", "text", None, False, MISSING),  # Alias von layout
        BlockOptionSpec("left", "text", None, False, MISSING),
        BlockOptionSpec("right", "text", None, False, MISSING),
        BlockOptionSpec("top", "text", None, False, MISSING),
        BlockOptionSpec("bottom", "text", None, False, MISSING),
        BlockOptionSpec("matches", "text", None, False, MISSING),
        BlockOptionSpec("links", "text", None, False, MISSING),  # Alias von left
        BlockOptionSpec("worksheet_matches", "text", None, False, MISSING),
        BlockOptionSpec("height_mode", "enum", frozenset({"content", "uniform"}), False, "content"),
        BlockOptionSpec(
            "align", "enum", frozenset({"center"}), False, "center"
        ),  # eigene, engere Semantik -- NICHT über _is_valid_object_align geprüft
        BlockOptionSpec("show_guides", "boolean", None, False, False),
        BlockOptionSpec("lane_align", "enum", frozenset({"start", "center", "end"}), False, "center"),
    ),
    "wordsearch": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("min_size", "text", None, False, MISSING),
        BlockOptionSpec("min_rows", "integer", None, False, MISSING),
        BlockOptionSpec("min_cols", "integer", None, False, MISSING),
        BlockOptionSpec("diagonal", "boolean", None, False, False),
        BlockOptionSpec("horizontal", "boolean", None, False, False),  # akzeptiert auch Richtungslisten
        BlockOptionSpec("vertical", "boolean", None, False, False),  # akzeptiert auch Richtungslisten
        BlockOptionSpec("words", "text", None, False, MISSING),
        BlockOptionSpec("position", "enum", WORDBANK_POSITIONS, True, "below"),
        _OPT_ALIGN,
    ),
    "crossword": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("maxw", "integer", None, False, MISSING),  # Default aus Printable-Width, siehe crossword_placement.py
        BlockOptionSpec("maxh", "integer", None, False, MISSING),  # Default aus Printable-Height, siehe crossword_placement.py
        BlockOptionSpec("scale", "css_length", None, False, "0.72cm"),
        BlockOptionSpec("prefill", "integer", None, False, 0),
        BlockOptionSpec("position", "enum", WORDBANK_POSITIONS, True, "auto"),
        BlockOptionSpec("code", "text", None, False, MISSING),
        BlockOptionSpec("code_row", "boolean", None, False, False),
        BlockOptionSpec("numbering", "enum", frozenset({"numeric", "letters", "symbols"}), True, "numeric"),
        BlockOptionSpec("symbol_set", "enum", SYMBOL_THEME_NAMES, True, "fruits"),
        BlockOptionSpec("code_numbering", "enum", frozenset({"none", "numeric", "letters", "symbols"}), True, "none"),
        BlockOptionSpec("code_symbol_set", "enum", SYMBOL_THEME_NAMES, True, "fruits"),
        _OPT_ALIGN,
    ),
    "ordering": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("numbering", "enum", frozenset({"numeric", "letters"}), True, "numeric"),
        _OPT_ALIGN,
    ),
    "checkgrid": (
        _OPT_SHOW,
        _OPT_MODE,
        _OPT_SCORING,
        _OPT_ALIGN,
    ),
    "mindmap": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("branches", "integer", None, False, 6),
        BlockOptionSpec("shape", "enum", frozenset({"oval", "rect", "cloud"}), False, "oval"),
        BlockOptionSpec("subbranches", "integer", None, False, 0),
        _OPT_ALIGN,
    ),
    "writebox": (
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("style", "enum", frozenset({"bubble", "cloud", "frame", "letter"}), False, "frame"),
        BlockOptionSpec("lines", "integer", None, False, 5),
        _OPT_ALIGN,
    ),
    "solution": (
        BlockOptionSpec("label", "boolean", None, False, True),
        _OPT_ALIGN,
    ),
    "expectation": (
        BlockOptionSpec("target", "text", None, False, MISSING),
    ),
    "columns": (
        BlockOptionSpec("cols", "integer", None, False, 2),
        _OPT_WIDTHS,
        BlockOptionSpec("ratio", "text", None, False, MISSING),  # Alias von widths
        BlockOptionSpec("gap", "css_length", None, False, MISSING),
        _OPT_ALIGN,
    ),
    "nextcol": (),
    "endcolumns": (),
    "help": (
        _OPT_TITLE,
        BlockOptionSpec("level", "integer", None, False, MISSING),
        _OPT_SHOW,
        _OPT_MODE,
        BlockOptionSpec("tag", "text", None, False, MISSING),
    ),
    "qrcode": (
        BlockOptionSpec("url", "url", None, True, MISSING),
        BlockOptionSpec("w", "css_length", _CSS_AUTO, True, MISSING),
        BlockOptionSpec("h", "css_length", _CSS_AUTO, True, MISSING),
        BlockOptionSpec("maxw", "css_length", _CSS_AUTO, True, MISSING),
        BlockOptionSpec("width", "css_length", _CSS_AUTO, True, MISSING),  # Alias von w
        BlockOptionSpec("height", "css_length", _CSS_AUTO, True, MISSING),  # Alias von h
        BlockOptionSpec("max-width", "css_length", _CSS_AUTO, True, MISSING),  # Alias von maxw
        _OPT_ALIGN,
        _OPT_ALIGNMENT_GENERIC,
        _OPT_SHOW,
        _OPT_MODE,
    ),
    "pagebreak": (),
    "framebreak": (),
    "slidechromeoff": (),
    "aidsplit": (),
    "choicesplit": (BlockOptionSpec("k", "text", None, False, MISSING), _OPT_TITLE),
    "evaluation": (
        BlockOptionSpec("level", "enum", frozenset({"task", "subtask"}), True, "task"),
        _OPT_TITLE,
        BlockOptionSpec("parts", "boolean", None, False, False),
        BlockOptionSpec("grade", "boolean", None, False, False),
    ),
    "operators": (
        BlockOptionSpec("scope", "enum", frozenset({"previous", "all", "part"}), True, "previous"),
        _OPT_TITLE,
        _OPT_MODE,
        _OPT_SHOW,
    ),  # Sichtbarkeits-Standard `worksheet` (blocktypspezifisch, `should_render_block`)
    "sectionmark": (_OPT_TITLE,),
    "vspacer": (
        BlockOptionSpec("height", "css_length", None, False, MISSING),
    ),  # als `:::vspacer height=...`-Blockoption unvalidiert; nur die `-=<länge>`-Kurzform (Control-Marker) wird per `BL006` geprüft
}
BLOCK_OPTION_SPECS |= {spec.name: spec.options + _DIAGRAM_COMMON_OPTIONS for spec in DIAGRAM_BLOCKS}
BLOCK_OPTION_SPECS |= {
    spec.name: derive_option_specs(BLOCK_OPTION_SPECS[spec.parent], spec)
    + tuple(_COMMON_OPTION_SPECS[name] for name in spec.common)
    for spec in DERIVED_BLOCKS
}
# Abgeleitete Blöcke: geerbte Optionen (mit eigenem Standard) plus eigene, siehe `derived_block_catalog`.
"""Vollständiger normativer Optionskatalog je Blocktyp (alle `KNOWN_BLOCK_TYPES`
außer `"raw"`, inklusive optionsloser Blöcke als leere Tupel). `kind`/
`validated`/`default` sind für die validierten Optionen (`show`, `mode`,
`align` außer bei `table`/`matching`, `work`, `action`, `hint`, `line`,
`type` bei `info`, `qrcode`s `url`/Größenoptionen) direkt am Validierungscode verifiziert;
für alle anderen Optionen an der tatsächlichen Renderer-Verarbeitung
(`_safe_int`-Aufrufe -> `"integer"`, CSS-Längen-Parsing -> `"css_length"`,
`flag_values.flag_or`-Aufrufe -> `"boolean"`) oder, wo auch das nicht
eindeutig belegt ist, als ehrlicher `"text"`-Rückfall."""

BLOCK_ALLOWED_OPTIONS = {
    block: frozenset(spec.name for spec in specs) for block, specs in BLOCK_OPTION_SPECS.items()
}
"""Abgeleitet aus `BLOCK_OPTION_SPECS` (s. o.) -- keine zweite, separat
gepflegte Quelle mehr. Bestehende Konsumenten (`blatt_validator_block_options.py`,
`completion_catalogs.py`, `markdown_conventions.py`) brauchen nur die
Namensmenge und bleiben unverändert lauffähig."""

OBJECT_ALIGN_VALUE_HINT = "left|right|center|block"

CRITICAL_DIAGNOSTIC_CODES = {
    "AN003",  # Invalid YAML in schema-driven answer blocks.
}

OPTIONAL_FRONTMATTER_FIELDS = (
    FrontmatterFieldSpec(
        "presentation_layout", "enum", frozenset(KNOWN_PRESENTATION_LAYOUTS), MISSING, True
    ),
    FrontmatterFieldSpec(
        "presentation_show_mini_header", "boolean", TRUTHY_META_BOOLEAN_TOKENS, True, True
    ),
    FrontmatterFieldSpec(
        "presentation_show_section_footer", "boolean", TRUTHY_META_BOOLEAN_TOKENS, True, True
    ),
    FrontmatterFieldSpec("tag", "scalar_nonempty", None, MISSING, True),
    FrontmatterFieldSpec(
        "show_student_header", "boolean", JA_NEIN_BOOLEAN_TOKENS, False, True
    ),
    FrontmatterFieldSpec(
        "show_document_header", "boolean", JA_NEIN_BOOLEAN_TOKENS, True, True
    ),
    FrontmatterFieldSpec(
        "document_type", "enum", frozenset(KNOWN_DOCUMENT_TYPES), "worksheet", False
    ),
    FrontmatterFieldSpec("lochen", "boolean", JA_NEIN_BOOLEAN_TOKENS, False, False),
    FrontmatterFieldSpec("copyright", "free_text", None, MISSING, False),
    FrontmatterFieldSpec(
        "Stufe", "enum",
        frozenset({"5", "6", "7", "8", "9", "10", "11", "12", "13", "e", "q1", "q2", "sek1", "sek2"}),
        MISSING, True,
    ),
    FrontmatterFieldSpec("worksheet_type", "free_text", None, MISSING, False),
    FrontmatterFieldSpec("font_profile", "enum", frozenset(FONT_PROFILE_ORDER), MISSING, True),
    FrontmatterFieldSpec("Lerngruppe", "header_text", None, MISSING, True),
    FrontmatterFieldSpec("Datum", "header_date", None, MISSING, True),
    FrontmatterFieldSpec("Sprache", "enum", frozenset(spec["tag"] for spec in LANGUAGES.values()), MISSING, True),
)
"""Vollständiger normativer Katalog optionaler Frontmatter-Felder.

`show_student_header`/`show_document_header` referenzieren bewusst
`JA_NEIN_BOOLEAN_TOKENS` (nicht `TRUTHY_META_BOOLEAN_TOKENS`), weil sie
über `_meta_bool_ja_nein` gelesen werden (siehe `FM006` in
`blatt_validator_document.py`) -- ein anderes Vokabular als das der
bereits bestehenden `FM005`-Felder. `document_type`/`lochen` sind
funktional genutzt, aber bewusst `validated=False` (siehe
`docs/nutzer/ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md`, Vier-Zustands-Raster).
`worksheet_type` ist `validated=False` **und** wird aktuell an keiner
Stelle aus dem Dokument-Meta gelesen -- toter, aber weiterhin syntaktisch
akzeptierter Frontmatter-Inhalt. `font_profile` ist dagegen wirksam
(`blattwerk/core/document_font.py`, Vorrang vor der App-Auswahl) und als Enum
ueber alle Schriftprofile validiert; ein unbekannter Wert ist die Warnung
`FM012` (Rueckfall auf die App-Schrift, Build laeuft weiter). `Sprache` folgt demselben
Muster (`blattwerk/core/document_language.py`, Werte aus `document_labels_data.LANGUAGES`):
ohne Wert gilt der Programm-Standard Deutsch, ein unbekannter Wert ist die Warnung
`FM013`.`Stufe` ist dagegen jetzt `validated=True` mit einem
festen (aber inhaltlich bedeutungslosen) Wertebereich und wird von
`blattwerk/core/operator_legend.py` gelesen, um Operatoren-Definitionen
(`data/operatoren/*.json`) nach den dort selbst definierten
Stufengruppen zu filtern -- der Kern kennt hier nur, dass dies gültige
Strings sind, nicht wofür sie stehen (siehe DEVELOPMENT_LOG.md,
Haus/Garage-Prinzip)."""

"""Einzige Registrierung der abgeleiteten Blöcke (Blöcke, die von einem anderen erben).

Ein abgeleiteter Block ist genau ein Eintrag in `DERIVED_BLOCKS` plus sein Modul.
Daraus folgen, ohne zweite Pflege: `KNOWN_BLOCK_TYPES` und `BLOCK_OPTION_SPECS`
(geerbte Optionen mit eigenem Standard plus eigene Optionen), die Kategorie
„Lösungsfassung je Block“ (`block_mode_policy`), Einfüge-Snippets, Menü, Doku
(„erbt von `table`“), Rendering, Layoutschätzung und Validierung.

Reine Daten und reine Hilfsfunktionen ohne Renderer-Importe, damit
`blatt_validator_constants` diese Datei ohne Importzyklus lesen kann. Die Module
löst `derived_block_dispatch` auf.

Vertrag eines Moduls `blattwerk.core.<module>`:

* `parse(content) -> (modell, issues)`: fehlertolerant; ein leeres Modell ist falsy.
* `expand(options, modell, include_solutions) -> payload`: übersetzt das Modell in das
  Modell des Elternblocks (für `table`: `TableLayout`). Rein, wirft nie wegen
  Nutzereingaben. `None` heißt: nichts zu setzen (der Block erscheint nicht). Die
  vollständigen Blockoptionen kommen an, auch vom Kern ergänzte (Aufgabenverweise).
* optional `check(collect, options, modell)`: fachliche Prüfungen des Blocks.
* optional `is_empty(options, modell) -> bool`, sonst gilt ``not modell``.

Die Elternprüfungen (für `table`: `AN020`) laufen danach auf dem übersetzten Modell;
ihre Meldungen tragen den Namen des abgeleiteten Blocks.
"""

from __future__ import annotations

from dataclasses import replace

from .blatt_validator_specs import MISSING, BlockOptionSpec, DerivedBlockSpec


_TABLE_LOOK = ("show", "mode", "width", "widths", "alignment", "row_height", "column_headers", "row_headers")
"""Tabellenoptionen, die Aussehen und Sichtbarkeit bestimmen; Größe und Zellen kommen vom Kind."""

DERIVED_BLOCKS: tuple[DerivedBlockSpec, ...] = (
    DerivedBlockSpec(
        name="sumtable",
        parent="table",
        title="Summentabelle",
        module="derived_sumtable",
        snippet=(
            ':::sumtable column_headers="B|nicht B|Summe" row_headers="A|nicht A|Summe"\n'
            "12|%{8}|20\n"
            "?|15|=\n"
            "=|?|50[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="SU001",
        inherit=_TABLE_LOOK,
        defaults=(("alignment", "center"), ("row_height", "1.1cm")),
        options=(BlockOptionSpec("totals", "enum", frozenset({"both", "rows", "columns"}), True, "both"),),
    ),
    DerivedBlockSpec(
        name="tracetable",
        parent="table",
        title="Belegungstabelle",
        module="derived_tracetable",
        snippet=(
            ':::tracetable start="n=3"\n'
            "summe <- 0\n"
            "für i von 1 bis n\n"
            "    summe <- summe + i\n"
            "rückgabe summe[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="BT001",
        # Spalten und Kopfzeile folgen aus den Variablen des Ablaufs.
        inherit=("show", "mode", "width", "widths", "alignment", "row_height"),
        defaults=(("alignment", "center"), ("row_height", "0.9cm")),
        options=(
            BlockOptionSpec("of", "text", None, False, MISSING),
            BlockOptionSpec("start", "text", None, False, MISSING),
            BlockOptionSpec("signature", "text", None, False, MISSING),
            BlockOptionSpec("prefill", "enum", frozenset({"start", "none"}), True, "start"),
            BlockOptionSpec("extra_rows", "integer", None, False, 0),
        ),
    ),
    DerivedBlockSpec(
        name="selfcheck",
        parent="table",
        title="Selbsteinschätzung",
        module="answer_special_selfcheck",
        snippet=(
            ":::selfcheck scale=smiley steps=3\n"
            "[[CURSOR]]- Ich kann das Thema erklären.\n"
            "- Ich kann Aufgaben dazu lösen.\n"
            ":::\n"
        ),
        empty_code="AN050",
        # Spaltenzahl und Kopfzeile folgen aus `dual`, `label1/2` und den Verweisen.
        inherit=("show", "mode", "width", "widths", "alignment", "row_height"),
        defaults=(("row_height", "0.5cm"),),  # Mindesthöhe; die Zeilenhöhe ergibt sich aus der Polsterung wie früher
        options=(
            BlockOptionSpec("scale", "enum", frozenset({"smiley", "ampel", "sterne", "zahlen"}), False, "smiley"),
            BlockOptionSpec("steps", "integer", None, False, 3),
            BlockOptionSpec("dual", "boolean", None, False, False),
            BlockOptionSpec("label1", "text", None, False, MISSING),
            BlockOptionSpec("label2", "text", None, False, MISSING),
        ),
        common=("align",),
        solution_variant=False,
    ),
)
"""Alle abgeleiteten Blöcke, in Menü-Reihenfolge."""

DERIVED_BLOCKS_BY_NAME = {spec.name: spec for spec in DERIVED_BLOCKS}
DERIVED_BLOCK_NAMES = frozenset(DERIVED_BLOCKS_BY_NAME)


def base_block_type(block_type: str) -> str:
    """Der Elternblock eines abgeleiteten Blocks, sonst der Block selbst.

    Für Stellen, die eine Regel am Blocknamen festmachen (etwa die eigene
    `alignment`-Semantik von `table`), damit ein abgeleiteter Block sie erbt.

    Example:
        >>> base_block_type("lines")
        'lines'
    """
    spec = DERIVED_BLOCKS_BY_NAME.get(block_type)
    return spec.parent if spec else block_type


def derive_option_specs(
    parent_specs: tuple[BlockOptionSpec, ...], spec: DerivedBlockSpec
) -> tuple[BlockOptionSpec, ...]:
    """Optionskatalog eines abgeleiteten Blocks: geerbte Optionen, dann eigene.

    Geerbt werden genau die Elternoptionen in `spec.inherit`, in der Reihenfolge des
    Elternkatalogs; ein Eintrag in `spec.defaults` ersetzt dabei den Standardwert.

    Args:
        parent_specs: Optionskatalog des Elternblocks (`BLOCK_OPTION_SPECS[parent]`).
        spec: Der abgeleitete Block.

    Returns:
        Der vollständige Optionskatalog des abgeleiteten Blocks.

    Raises:
        ValueError: Der Katalog nennt eine Option, die der Elternblock nicht hat, setzt
            einen Standard für eine nicht geerbte Option oder überschreibt eine geerbte
            Option mit einer eigenen. Das ist ein Programmierfehler im Katalog.

    Example:
        >>> parent = (BlockOptionSpec("rows", "integer", None, False, 4),
        ...           BlockOptionSpec("width", "css_length", None, False, None))
        >>> child = DerivedBlockSpec("demo", "table", "Demo", "m", "", "XX000",
        ...                          inherit=("width",), defaults=(("width", "8cm"),))
        >>> [(s.name, s.default) for s in derive_option_specs(parent, child)]
        [('width', '8cm')]
    """
    parent_names = {option.name for option in parent_specs}
    defaults = dict(spec.defaults)
    problems = sorted(set(spec.inherit) - parent_names) + sorted(set(defaults) - set(spec.inherit))
    problems += sorted({option.name for option in spec.options} & parent_names)
    if problems:
        raise ValueError(f"Abgeleiteter Block `{spec.name}`: unpassende Optionen {problems}")
    inherited = tuple(
        replace(option, default=defaults[option.name]) if option.name in defaults else option
        for option in parent_specs
        if option.name in spec.inherit
    )
    return inherited + spec.options


def parent_options(spec: DerivedBlockSpec, options) -> dict:
    """Optionen, die der Elternblock beim Rendern erhält.

    Nur geerbte Optionen gehen weiter (eigene Optionen kennt der Elternblock nicht);
    fehlt eine Option mit eigenem Standard, wird dieser eingesetzt.
    """
    given = {key: value for key, value in (options or {}).items() if key in spec.inherit}
    return {**dict(spec.defaults), **given}

"""Datentypen des normativen Validator-Katalogs: Frontmatter-Felder und Block-Optionen.

Die Kataloge selbst (reine Daten) stehen in `blatt_validator_constants.py`, das diese
Namen re-exportiert.
"""

from __future__ import annotations

from dataclasses import dataclass


MISSING = object()
"""Sentinel für `FrontmatterFieldSpec.default`: "kein Default vorhanden" --
unterscheidbar von einem tatsächlichen Default-Wert `None`."""


@dataclass(frozen=True)
class FrontmatterFieldSpec:
    """Normativer Fakt über ein optionales Frontmatter-Feld -- Validator-Eigentum, keine Prosa.

    `kind` ∈ {"free_text", "scalar_nonempty", "enum", "boolean", "header_text",
    "header_date"}; die beiden `header_*`-Arten sind die vorbefüllbaren Felder
    der Schülerkopfzeile (Typregeln in `student_header.py`, Diagnose `FM011`).
    `validated=False` heißt: das Feld existiert (und wird ggf. an anderer
    Stelle im Code funktional gelesen), aber der Validator prüft seinen
    Wert aktuell nicht -- eine ehrliche normative Aussage, kein
    Versäumnis im Katalog. Redaktionelle Beschreibungen/Erklärungen
    gehören bewusst **nicht** hierher, sondern in die
    `PROSE_SECTIONS`-Registry des Doku-Generators
    (`tools/docs/generate_authoring_guides.py`).
    """

    name: str
    kind: str
    allowed_values: frozenset[str] | None
    default: object
    validated: bool


FORM_CHECKED_KINDS = frozenset({"css_length", "integer", "boolean"})
"""Optionsarten, deren Format der Validator bei *jeder* Option prüft (`OP006`-`OP008`,
`blatt_validator_block_options._validate_option_value_form`)."""


@dataclass(frozen=True)
class BlockOptionSpec:
    """Normativer Fakt über eine `:::blocktyp key=value`-Option -- Validator-Eigentum, keine Prosa.

    **`kind` und `validated` sind unabhängige Dimensionen, nicht gekoppelt:**
    `kind` beschreibt, welche Art von Wert der Code an dieser Stelle
    tatsächlich erwartet/verarbeitet -- auch wenn das nur im *Renderer*
    steckt (z. B. `rows` wird über `_safe_int(...)` gelesen -> `kind=
    "integer"`, unabhängig davon, ob der Validator das prüft). `validated`
    sagt ausschließlich, ob der **Validator** dieses Format/diese Werte
    aktuell durchsetzt (d. h. ein falscher Wert eine Diagnose auslöst).
    Für die Arten in `FORM_CHECKED_KINDS` prüft der Validator das Format
    immer (`OP006`-`OP008`); dort heißt `validated=False` nur "keine
    zusätzliche Werteprüfung". Ob eine Option überhaupt geprüft wird, sagt
    deshalb `checked` (abgeleitet, nicht von Hand gepflegt). `kind` ∈ {"enum", "boolean", "integer", "number",
    "css_length", "url", "text"}; `"text"` ist der ehrliche Rückfall, wenn
    der Code den Wert nur als Rohstring durchreicht bzw. keine spezifischere
    Klassifizierung im Code belegt ist.

    **`allowed_values` bei `kind="css_length"`:** zusätzlich zur Länge erlaubte
    Schlüsselwörter (heute nur `auto`, und nur, wo der Renderer es versteht).
    Die Längenregel selbst (Zahl mit Pflichteinheit, Dezimalkomma erlaubt) steht
    allein in `blattwerk/styles/css_length.py`; Validator (`OP006`) und Renderer lesen dort.

    **`default`-Sentinel:** `MISSING` = kein dokumentierbarer expliziter
    Default im Code gefunden; ein konkreter Wert = der Code verwendet
    exakt diesen Default; `None` wird nur gesetzt, wenn im Code
    tatsächlich semantisch "nichts" der Default ist (z. B. `action`/`hint`
    bei `task`: ohne Angabe wird schlicht kein Symbol gerendert). Ein
    dynamischer Theme-/Renderer-Fallback (kein fester Wert, z. B. Geometry-
    `color`/`thickness` ohne gültigen Wert) wird **nicht** hier codiert,
    sondern bleibt `MISSING` und wird in der redaktionellen Prosa als
    dynamisches Verhalten beschrieben.
    """

    name: str
    kind: str
    allowed_values: frozenset[str] | None
    validated: bool
    default: object

    @property
    def checked(self) -> bool:
        """True, wenn der Validator einen falschen Wert dieser Option meldet.

        Entweder hat die Option eine eigene Werteprüfung (`validated`, z. B. Enums
        über `OP002`), oder ihre Art gehört zu `FORM_CHECKED_KINDS`. Doku-Tabelle
        ("Geprüft?") und Prosa-Zuordnung lesen diese Eigenschaft, damit sie nie
        hinter dem tatsächlichen Validatorverhalten zurückbleiben.

        Example:
            >>> BlockOptionSpec("height", "css_length", None, False, "3cm").checked
            True
            >>> BlockOptionSpec("title", "text", None, False, None).checked
            False
        """
        return self.validated or self.kind in FORM_CHECKED_KINDS


ID_OPTION = BlockOptionSpec("id", "text", None, False, MISSING)
"""Name eines Blocks für Verweise: Aufgaben für `-> id` (Selbsteinschätzung, Lernleiter),
Struktogramme für `:::tracetable of=id`. Hier statt im Validator-Katalog, damit auch der
Diagrammkatalog ihn nutzt."""


@dataclass(frozen=True)
class DiagramBlockSpec:
    """Ein Diagrammblock.

    Attributes:
        name: Blockname (englisch, ohne Alias).
        title: Deutscher Anzeigename für Menü und Meldungen.
        module: Modulname unter `blattwerk.core` (Vertrag siehe Moduldoku).
        snippet: Einfügevorlage mit `[[CURSOR]]` als Cursor-Platzhalter (`insert_placeholders.py`).
        empty_code: Warnungscode für einen leeren Block.
        keywords: Schlüsselwörter am Zeilenanfang (für die Hervorhebung).
        options: Blockeigene Optionen; `width`, `show`, `mode`, `align` kommen immer dazu.
        family: Untermenü im Einfügemenü (`DIAGRAM_FAMILIES`); so bleibt „Diagramme“ überschaubar.
    """

    name: str
    title: str
    module: str
    snippet: str
    empty_code: str
    keywords: tuple[str, ...] = ()
    options: tuple[BlockOptionSpec, ...] = ()
    family: str = "Diagramme"


@dataclass(frozen=True)
class DerivedBlockSpec:
    """Ein Block, der von einem bestehenden Block erbt (Mechanismus: `derived_block_catalog`).

    Der abgeleitete Block hat eigene Syntax im Inhalt, wird aber vom Elternblock gesetzt:
    sein Modul übersetzt den Inhalt in das Modell des Elternblocks (bei `table` ein
    `TableLayout`). Dadurch gelten Rendering, Optionsbedeutung und Elternprüfungen
    (etwa `AN020` für `widths`) ohne Kopie.

    Attributes:
        name: Blockname (englisch, ohne Alias).
        parent: Name des Elternblocks; muss in `derived_block_dispatch` einen Anschluss haben.
        title: Deutscher Anzeigename für Menü und Meldungen.
        module: Modulname unter `blattwerk.core` (Vertrag siehe `derived_block_catalog`).
        snippet: Einfügevorlage mit `[[CURSOR]]` als Cursor-Platzhalter.
        empty_code: Warnungscode für einen leeren Block.
        inherit: Namen der Elternoptionen, die gelten; alle anderen sind gesperrt
            (eine gesperrte Option meldet der Validator als unbekannt, `OP001`).
        defaults: Paare ``(option, wert)``: eigener Standard einer geerbten Option. Er
            steht in der Doku und wird dem Elternblock übergeben, wenn die Option fehlt.
        options: Blockeigene Optionen, die der Elternblock nicht kennt.
        common: Namen blockübergreifender Optionen (etwa `align`), deren gemeinsame Spec
            `blatt_validator_constants` einsetzt; so gibt es sie nur einmal.
        solution_variant: Ob der Block wie sein Elternblock Lösungen eintragen kann
            (`SOLUTION_VARIANT_BLOCK_TYPES`). `False` für Blöcke ohne Lösung, etwa
            `selfcheck`: dort bleibt `mode` in Präsentationen wirkungslos (`OP004`).
    """

    name: str
    parent: str
    title: str
    module: str
    snippet: str
    empty_code: str
    inherit: tuple[str, ...] = ()
    defaults: tuple[tuple[str, object], ...] = ()
    options: tuple[BlockOptionSpec, ...] = ()
    common: tuple[str, ...] = ()
    solution_variant: bool = True

"""Einzige Registrierung der Diagrammblöcke (Name, Optionen, Snippet, Schlüsselwörter).

Ein neuer Diagrammblock ist genau ein Eintrag in `DIAGRAM_BLOCKS` plus sein Modul.
Daraus abgeleitet werden: `KNOWN_BLOCK_TYPES`/`BLOCK_OPTION_SPECS`, die Einfüge-
Snippets und das Menü, die Liste der PPTX-Bildblöcke, Rendering, Layoutschätzung,
Validierung, die Editor-Hervorhebung und über `tools/docs/sync_diagram_grammar.py`
die VS-Code-Grammatik.

Reine Daten ohne Renderer-Importe, damit `blatt_validator_constants` diese Datei
ohne Importzyklus lesen kann. Die Funktionen löst `diagram_block_dispatch` auf.

Vertrag eines Moduls `blattwerk.core.<module>`:

* `render(options, content, include_solutions) -> str`: rein und deterministisch,
  wirft nie wegen Nutzereingaben. Erhält den rohen Inhalt.
* `parse(content) -> (modell, issues)`: fehlertolerant; ein leeres Modell ist falsy.
* optional `check(collect, options, modell)`: fachliche Prüfungen.
* optional `is_empty(options, modell) -> bool`, sonst gilt ``not modell``: für Blöcke,
  deren Inhalt auch aus Optionen entstehen kann (leere Stellenwerttafel mit `rows=`).
* optional `estimate_weight(options, content) -> float`, sonst die gemeinsame Schätzung.
"""

# line-limit: data-only
from __future__ import annotations

from .blatt_validator_specs import ID_OPTION, MISSING, BlockOptionSpec, DiagramBlockSpec


LABEL_STYLES = ("none", "numbers", "letters")
"""Werte der Option `labels` (Beschriftung 1) bzw. a) links außerhalb); `diagram_text.row_label` setzt sie."""

NUMBERWALL_OPERATIONS = ("plus", "mal")
"""Rechenarten der Zahlenmauer (`op`), Standard zuerst; `diagram_numberwall` liest sie von hier."""

WRITTEN_GAP_MODES = ("none", "result", "steps", "all", "digits")
"""Werte von `gaps` der schriftlichen Rechenblöcke (`diagram_written_gaps`)."""
WRITTEN_COMMA_MODES = ("show", "gap")
"""Werte von `comma`: Komma im Ergebnis immer sichtbar oder immer offen."""
WRITTEN_DEFAULT_COUNT = 3
"""Standard von `count`: so viele Ziffern blendet `gaps=digits` je Aufgabe aus."""
LONGDIVISION_DEFAULT_PLACES = 3
"""Standard von `places`: höchstens so viele Nachkommastellen bei `result=decimal`."""

WRITTEN_CALC_OPTIONS = (
    BlockOptionSpec("gaps", "enum", frozenset(WRITTEN_GAP_MODES), True, "none"),
    BlockOptionSpec("comma", "enum", frozenset(WRITTEN_COMMA_MODES), True, "show"),
    BlockOptionSpec("count", "integer", None, False, WRITTEN_DEFAULT_COUNT),
    BlockOptionSpec("seed", "integer", None, False, 0),
    BlockOptionSpec("colors", "boolean", None, False, False),
    BlockOptionSpec("arrows", "boolean", None, False, False),
    BlockOptionSpec("grid", "boolean", None, False, True),
    BlockOptionSpec("labels", "enum", frozenset(LABEL_STYLES), True, "none"),
    BlockOptionSpec("cols", "integer", None, False, MISSING),
)
"""Gemeinsame Optionen der schriftlichen Rechenblöcke (`diagram_written_render`)."""

_STRUCTOGRAM_KEYWORDS = ("wenn", "sonst", "auswahl", "fall", "solange", "für", "wiederhole", "bis", "rückgabe", "eingabe")

METHODS_FAMILY = "Methoden/Vorlagen"
"""Menügruppe für Unterrichtsmethoden und Vorlagen (SWOT, Placemat, Lernleiter …)."""
DIAGRAM_FAMILIES = ("Diagramme", METHODS_FAMILY)
"""Untermenüs der Diagrammblöcke in Menüreihenfolge; `DiagramBlockSpec.family` nennt eines davon."""

DIAGRAM_BLOCKS: tuple[DiagramBlockSpec, ...] = (
    DiagramBlockSpec(
        name="structogram",
        title="Struktogramm",
        module="diagram_structogram",
        snippet=(
            ':::structogram signature="istEnthalten(d: dyn. Reihung vom Inhaltstyp Ganzzahl, v: Ganzzahl): Wahrheitswert"\n'
            "für alle x aus d\n"
            "    wenn x = v\n"
            "        rückgabe wahr\n"
            "% rückgabe falsch[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="SG007",
        keywords=_STRUCTOGRAM_KEYWORDS,
        options=(BlockOptionSpec("signature", "text", None, False, MISSING), ID_OPTION),
    ),
    DiagramBlockSpec(
        name="classdiagram",
        title="Klassendiagramm",
        module="diagram_class",
        snippet=(
            ":::classdiagram\n"
            "klasse Person\n"
            "    - name: Zeichenkette\n"
            "    c Person()\n"
            "    + getName(): Zeichenkette\n"
            "klasse Schueler\n"
            "    - jahrgang: Ganzzahl\n"
            "Schueler -|> Person[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="CD001",
        keywords=("klasse", "objekt"),
    ),
    DiagramBlockSpec(
        name="erdiagram",
        title="ER-Diagramm",
        module="diagram_er",
        snippet=(
            ":::erdiagram\n"
            "entität Klasse\n"
            "    __Bezeichnung__\n"
            "entität Schueler\n"
            "    __Name__\n"
            "Klasse 1 - gehoertZu - n Schueler[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="ER001",
        keywords=("entität",),
    ),
    DiagramBlockSpec(
        name="statediagram",
        title="Zustandsdiagramm",
        module="diagram_state",
        snippet=(
            ':::statediagram kind=dfa input="a, b"\n'
            "start -> S0\n"
            "ende: S1\n"
            "S0 -> S0: a\n"
            "S0 -> S1: b\n"
            "S1 -> S1: a, b[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="ST001",
        keywords=("start", "ende"),
        options=(
            BlockOptionSpec("kind", "enum", frozenset({"dfa", "mealy", "pda"}), True, MISSING),
            BlockOptionSpec("input", "text", None, False, MISSING),
            BlockOptionSpec("output", "text", None, False, MISSING),
            BlockOptionSpec("stack", "text", None, False, MISSING),
        ),
    ),
    DiagramBlockSpec(
        name="graph",
        title="Graph/Baum",
        module="diagram_graph",
        snippet=(
            ":::graph\n"
            "A - B: 5\n"
            "B - C: 2\n"
            "A - C: %{7}[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="GR001",
        options=(
            BlockOptionSpec("layout", "enum", frozenset({"auto", "tree", "circle"}), True, "auto"),
            BlockOptionSpec("binary", "boolean", None, False, False),
        ),
    ),
    DiagramBlockSpec(
        name="networkdiagram",
        title="Netzwerkplan",
        module="diagram_network",
        snippet=(
            ":::networkdiagram\n"
            "PC1 - Switch - Router - Internet\n"
            "PC2 - Switch[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="NW001",
    ),
    DiagramBlockSpec(
        name="flowchart",
        title="Flussdiagramm",
        module="diagram_flow",
        snippet=(
            ":::flowchart\n"
            "wenn x > 0\n"
            "    rückgabe x\n"
            "sonst\n"
            "    % rückgabe 0[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="FC001",
        keywords=_STRUCTOGRAM_KEYWORDS,
        options=(BlockOptionSpec("signature", "text", None, False, MISSING),),
    ),
    DiagramBlockSpec(
        name="sequencediagram",
        title="Sequenzdiagramm",
        module="diagram_sequence",
        snippet=(
            ":::sequencediagram\n"
            "Client -> Server: anfrage()\n"
            "Server --> Client: %{antwort}[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="SQ001",
        keywords=("teilnehmer",),
    ),
    DiagramBlockSpec(
        name="syntaxdiagram",
        title="Syntaxdiagramm",
        module="diagram_syntax",
        snippet=(
            ":::syntaxdiagram\n"
            'Zahl = [ "-" ] Ziffer { Ziffer }\n'
            'Ziffer = "0" | "1" | "2"[[CURSOR]]\n'
            ":::\n"
        ),
        empty_code="SY001",
    ),
    DiagramBlockSpec(
        name="logicgates",
        title="Logikgatter",
        module="diagram_logic",
        snippet=(
            ":::logicgates truthtable=true\n"
            "Q = (A und B) oder nicht C[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="LG001",
        options=(
            BlockOptionSpec("norm", "enum", frozenset({"iec", "ansi"}), True, "iec"),
            BlockOptionSpec("truthtable", "boolean", None, False, False),
            BlockOptionSpec("gaps", "boolean", None, False, False),
        ),
    ),
    DiagramBlockSpec(
        name="probabilitytree",
        title="Baumdiagramm",
        module="diagram_probability",
        snippet=(
            ":::probabilitytree\n"
            "Rot: 1/3\n"
            "    Rot: 1/4\n"
            "    Blau: 3/4\n"
            "Blau: %{2/3}[[CURSOR]]\n"
            ":::\n"
        ),
        empty_code="PB001",
    ),
    DiagramBlockSpec(
        name="termtree",
        title="Rechenbaum",
        module="diagram_term",
        snippet=":::termtree gaps=results\n(3+4)*2[[CURSOR]]\n:::\n",
        empty_code="TT001",
        options=(BlockOptionSpec("gaps", "enum", frozenset({"none", "results", "leaves", "all"}), True, "none"),),
    ),
    DiagramBlockSpec(
        name="timeline",
        title="Zeitstrahl",
        module="diagram_timeline",
        snippet=":::timeline\n1789: Französische Revolution\n1848: Märzrevolution[[CURSOR]]\n:::\n",
        empty_code="TL001",
        options=(BlockOptionSpec("scale", "enum", frozenset({"even", "proportional"}), True, "even"),),
    ),
    DiagramBlockSpec(
        name="cycle",
        title="Kreislauf",
        module="diagram_cycle",
        snippet=':::cycle center="Wasserkreislauf"\nVerdunstung\nKondensation\nNiederschlag\n% Versickerung[[CURSOR]]\n:::\n',
        empty_code="CY001",
        options=(BlockOptionSpec("center", "text", None, False, MISSING),),
    ),
    DiagramBlockSpec(
        name="pyramid",
        title="Pyramide/Stufen",
        module="diagram_pyramid",
        snippet=":::pyramid\nSelbstverwirklichung\nAnerkennung\nSoziale Bedürfnisse\nSicherheit\n% Grundbedürfnisse[[CURSOR]]\n:::\n",
        empty_code="PY001",
        options=(BlockOptionSpec("shape", "enum", frozenset({"pyramid", "stairs"}), True, "pyramid"),),
    ),
    DiagramBlockSpec(
        name="conceptmap",
        title="Begriffsnetz",
        module="diagram_conceptmap",
        snippet=":::conceptmap\nPflanze -> Sauerstoff: produziert\nPflanze -> Kohlenstoffdioxid: nimmt auf\nSonne -> Pflanze: %{liefert Energie}[[CURSOR]]\n:::\n",
        empty_code="CM001",
        keywords=("concept map", "begriffslandkarte", "netz"),
    ),
    DiagramBlockSpec(
        name="causalloop",
        title="Wirkungsgefüge",
        module="diagram_causalloop",
        snippet=":::causalloop loops=true\nPreis -> Nachfrage: -\nNachfrage -> Preis: +\nPreis -> Angebot: %{+}[[CURSOR]]\n:::\n",
        empty_code="CL001",
        options=(
            BlockOptionSpec("layout", "enum", frozenset({"circle", "layers"}), True, "circle"),
            BlockOptionSpec("loops", "boolean", None, False, False),
        ),
        keywords=("ursache", "wirkung", "rückkopplung", "regelkreis", "mystery"),
    ),
    DiagramBlockSpec(
        name="hierarchy",
        title="Hierarchie/Stammbaum",
        module="diagram_hierarchy",
        snippet=":::hierarchy\nSchulleitung\n  Stufenleitung 5-7\n    Klassenleitungen\n  Stufenleitung 8-10\n    % Klassenleitungen[[CURSOR]]\n:::\n",
        empty_code="HI001",
        keywords=("organigramm", "stammbaum", "taxonomie", "baum"),
    ),
    DiagramBlockSpec(
        name="chart",
        title="Statistikdiagramm",
        module="diagram_chart",
        snippet=":::chart type=bar\nÄpfel: 12\nBirnen: 7\n% Kirschen: 3[[CURSOR]]\n:::\n",
        empty_code="CH001",
        options=(
            BlockOptionSpec("type", "enum", frozenset({"bar", "pie", "box", "histogram", "scatter", "dot"}), True, "bar"),
            BlockOptionSpec("gaps", "enum", frozenset({"none", "values"}), True, "none"),
            BlockOptionSpec("measures", "enum", frozenset({"none", "location", "spread", "all"}), True, "none"),
            BlockOptionSpec("orientation", "enum", frozenset({"vertical", "horizontal"}), True, "vertical"),
            BlockOptionSpec("axis_label_x", "text", None, False, None),
            BlockOptionSpec("axis_label_y", "text", None, False, None),
        ),
    ),
    DiagramBlockSpec(
        name="venn",
        title="Venn-Diagramm",
        module="diagram_venn",
        snippet=":::venn\nA: 2, 4\nA B: 6\nB: %{3, 9}[[CURSOR]]\n:::\n",
        empty_code="VN001",
        keywords=("rest",),
        options=(BlockOptionSpec("variant", "enum", frozenset({"plain", "compare"}), True, "plain"),),
    ),
    DiagramBlockSpec(
        name="arrowdiagram",
        title="Pfeildiagramm",
        module="diagram_arrow",
        snippet=":::arrowdiagram left=x right=y\n1 -> 2\n2 -> 4\n% 3 -> 6[[CURSOR]]\n:::\n",
        empty_code="AR001",
        options=(
            BlockOptionSpec("left", "text", None, False, MISSING),
            BlockOptionSpec("right", "text", None, False, MISSING),
            BlockOptionSpec("kind", "enum", frozenset({"relation", "function"}), True, "relation"),
        ),
    ),
    DiagramBlockSpec(
        name="fractions",
        title="Bruchdarstellung",
        module="diagram_fractions",
        snippet=":::fractions shape=circle\n3/4\n% 2/3[[CURSOR]]\n:::\n",
        empty_code="FR001",
        options=(
            BlockOptionSpec("shape", "enum", frozenset({"circle", "bar"}), True, "circle"),
            BlockOptionSpec("filled", "boolean", None, False, True),
        ),
    ),
    DiagramBlockSpec(
        name="placevalue",
        title="Stellenwerttafel",
        module="diagram_placevalue",
        snippet=":::placevalue from=Z to=h\n2,8\n52,34\n% 8,25[[CURSOR]]\n:::\n",
        empty_code="PV001",
        options=(
            BlockOptionSpec("from", "text", None, False, MISSING),
            BlockOptionSpec("to", "text", None, False, MISSING),
            BlockOptionSpec("rows", "integer", None, False, MISSING),
            BlockOptionSpec("values", "boolean", None, False, MISSING),
            BlockOptionSpec("colors", "enum", frozenset({"none", "decimals", "all"}), True, "decimals"),
            BlockOptionSpec("comma", "boolean", None, False, True),
            BlockOptionSpec("labels", "enum", frozenset(LABEL_STYLES), True, "none"),
            BlockOptionSpec("fraction", "enum", frozenset({"mixed", "improper"}), True, None),
            BlockOptionSpec("fraction_gap", "boolean", None, False, False),
            BlockOptionSpec("fraction_reduced", "boolean", None, False, False),
            BlockOptionSpec("decimal", "boolean", None, False, False),
            BlockOptionSpec("decimal_gap", "boolean", None, False, False),
        ),
    ),
    DiagramBlockSpec(
        name="numberwall",
        title="Zahlenmauer",
        module="diagram_numberwall",
        snippet=":::numberwall\n?\n? ?\n3 %{5} 4[[CURSOR]]\n:::\n",
        empty_code="ZM001",
        options=(BlockOptionSpec("op", "enum", frozenset(NUMBERWALL_OPERATIONS), True, "plus"),),
        keywords=("rechenmauer", "zahlenmauer", "addieren"),
    ),
    DiagramBlockSpec(
        name="longdivision",
        title="Schriftliche Division",
        module="diagram_longdivision",
        snippet=":::longdivision result=decimal gaps=digits\n433 : 4\n% 756 : 8[[CURSOR]]\n:::\n",
        empty_code="LD001",
        options=(
            *WRITTEN_CALC_OPTIONS,
            BlockOptionSpec("result", "enum", frozenset({"remainder", "decimal"}), True, "remainder"),
            BlockOptionSpec("places", "integer", None, False, LONGDIVISION_DEFAULT_PLACES),
        ),
    ),
    DiagramBlockSpec(
        name="longmultiplication",
        title="Schriftliche Multiplikation",
        module="diagram_longmultiplication",
        snippet=":::longmultiplication gaps=digits\n234 · 12\n% 4,5 · 0,3[[CURSOR]]\n:::\n",
        empty_code="MU001",
        options=WRITTEN_CALC_OPTIONS,
    ),
    DiagramBlockSpec(
        name="solid",
        title="Körpernetz/Schrägbild",
        module="diagram_solid",
        snippet=":::solid view=both scale=1cm\nquader 4 x 2 x 3[[CURSOR]]\n:::\n",
        empty_code="SO001",
        options=(
            BlockOptionSpec("view", "enum", frozenset({"both", "net", "oblique"}), True, "both"),
            BlockOptionSpec("scale", "css_length", None, False, "1cm"),
            BlockOptionSpec("unit", "text", None, False, "cm"),
        ),
        keywords=("körper", "netz", "schrägbild", "würfel", "quader", "prisma", "zylinder"),
    ),
    DiagramBlockSpec(
        name="memorydiagram",
        title="Speicherbild",
        module="diagram_memory",
        snippet=":::memorydiagram\nreihung r: 3, 5, 7\nvariable x: %{5}\nreferenz p -> r[[CURSOR]]\n:::\n",
        empty_code="MM001",
        keywords=("reihung", "variable", "referenz", "stapel", "schlange"),
    ),
    DiagramBlockSpec(
        name="swot",
        title="SWOT-Analyse",
        module="diagram_swot",
        snippet=':::swot topic="Schulkiosk"\nS: günstige Preise\nW: kleine Auswahl\nO: Pausenverkauf ausweiten\n% T: Supermarkt nebenan[[CURSOR]]\n:::\n',
        empty_code="SW001",
        options=(
            BlockOptionSpec("topic", "text", None, False, MISSING),
            BlockOptionSpec("height", "css_length", None, False, "3cm"),
        ),
        family=METHODS_FAMILY,
    ),
    DiagramBlockSpec(
        name="fishbone",
        title="Fischgräte (Ishikawa)",
        module="diagram_fishbone",
        snippet=':::fishbone effect="Pflanze wächst schlecht"\nLicht\n  zu dunkler Standort\nWasser\n  % zu selten gegossen\nBoden\nTemperatur[[CURSOR]]\n:::\n',
        empty_code="FB001",
        options=(BlockOptionSpec("effect", "text", None, False, MISSING),),
        keywords=("ishikawa", "ursache", "wirkung"),
        family=METHODS_FAMILY,
    ),
    DiagramBlockSpec(
        name="frayer",
        title="Frayer-Modell",
        module="diagram_frayer",
        snippet=':::frayer term="Primzahl"\ndefinition: hat genau zwei Teiler\neigenschaften: größer als 1\nbeispiele: 2, 3, 5, 7\n% gegenbeispiele: 1, 4, 9[[CURSOR]]\n:::\n',
        empty_code="FY001",
        options=(
            BlockOptionSpec("term", "text", None, False, MISSING),
            BlockOptionSpec("height", "css_length", None, False, "3.5cm"),
        ),
        family=METHODS_FAMILY,
    ),
    DiagramBlockSpec(
        name="placemat",
        title="Placemat",
        module="diagram_placemat",
        snippet=":::placemat students=4\nWas wisst ihr schon über Vulkane?\nEinigt euch auf drei Punkte.[[CURSOR]]\n:::\n",
        empty_code="PM001",
        options=(
            BlockOptionSpec("students", "integer", None, False, 4),
            BlockOptionSpec("height", "css_length", None, False, "12cm"),
        ),
        family=METHODS_FAMILY,
    ),
    DiagramBlockSpec(
        name="feedbacktarget",
        title="Feedback-Zielscheibe",
        module="diagram_feedbacktarget",
        snippet=":::feedbacktarget steps=4\nIch habe mitgearbeitet.\nIch habe anderen geholfen.\nIch habe das Ziel erreicht.[[CURSOR]]\n:::\n",
        empty_code="FT001",
        options=(
            BlockOptionSpec("steps", "integer", None, False, 4),
            BlockOptionSpec("levels", "text", None, False, MISSING),
        ),
        family=METHODS_FAMILY,
    ),
    DiagramBlockSpec(
        name="learningladder",
        title="Lernleiter",
        module="diagram_learningladder",
        snippet=':::learningladder goal="Ich kann Brüche addieren."\n- Ich kann Brüche erweitern.\n- Ich addiere gleichnamige Brüche.\n- Ich addiere ungleichnamige Brüche.[[CURSOR]]\n:::\n',
        empty_code="LL001",
        options=(BlockOptionSpec("goal", "text", None, False, MISSING),),
        family=METHODS_FAMILY,
    ),
    DiagramBlockSpec(
        name="learningmap",
        title="Lernlandkarte",
        module="diagram_learningmap",
        snippet=":::learningmap per_row=4\nZahlen ordnen\nAddieren\n  Knobelaufgaben\nSubtrahieren\nTest[[CURSOR]]\n:::\n",
        empty_code="LK001",
        options=(BlockOptionSpec("per_row", "integer", None, False, 4),),
        family=METHODS_FAMILY,
    ),
    DiagramBlockSpec(
        name="gantt",
        title="Projektplan (Gantt)",
        module="diagram_gantt",
        snippet=":::gantt\nRecherche: 2.11. - 9.11.\nPlakat gestalten: 10.11. - 18.11.\n% Probevortrag: 19.11. - 20.11.\nPräsentation: 23.11.[[CURSOR]]\n:::\n",
        empty_code="GT001",
        options=(BlockOptionSpec("year", "integer", None, False, MISSING),),
        keywords=("projekt", "zeitplan", "gruppenarbeit", "balken"),
        family=METHODS_FAMILY,
    ),
    DiagramBlockSpec(
        name="conceptcartoon",
        title="Concept Cartoon",
        module="diagram_conceptcartoon",
        snippet=':::conceptcartoon statement="Ein Schneemann schmilzt im Mantel schneller." own=true\nLea: Der Mantel wärmt ihn, also schmilzt er schneller.\nTim: Der Mantel hält die Wärme draußen.\nAli: Das macht keinen Unterschied.[[CURSOR]]\n:::\n',
        empty_code="CC001",
        options=(
            BlockOptionSpec("statement", "text", None, False, MISSING),
            BlockOptionSpec("own", "boolean", None, False, False),
        ),
        keywords=("sprechblase", "fehlvorstellung", "meinung"),
        family=METHODS_FAMILY,
    ),
)

DIAGRAM_BLOCKS_BY_NAME = {spec.name: spec for spec in DIAGRAM_BLOCKS}
DIAGRAM_BLOCK_NAMES = frozenset(DIAGRAM_BLOCKS_BY_NAME)

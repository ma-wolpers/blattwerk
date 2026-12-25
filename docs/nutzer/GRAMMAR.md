# Blattwerk Grammar (Canonical)

Diese Datei definiert die kanonische Grammatik fuer Blattwerk-Markdown.
`docs/nutzer/ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md` (automatisch generiert aus `blattwerk/core/markdown_conventions.py`) bleibt die normative Fachreferenz; diese Datei fokussiert die formale Sprache.

## 1. Lexer-Ebene (vereinfacht)

- `FRONTMATTER_DELIM` := `---` am Zeilenanfang
- `BLOCK_OPEN` := `:::` gefolgt von Blockname und optionalen Optionen
- `BLOCK_CLOSE` := `:::` auf eigener Zeile
- `SECTION_BREAK` := `---` oder `--` ausserhalb des Frontmatters
- `SELF_CLOSING_BLOCK` := `:::name ... :::`
- Inline-Formatierungs-Marker (zentral in `blattwerk/core/inline_markup/`, siehe Abschnitt 10 der
  Arbeitsblatt-Anleitung fuer alle Details/Beispiele):
    - `EMPHASIS_STAR` := `*text*` | `**text**` | `***text***`
    - `EMPHASIS_UNDERSCORE` := `_text_` | `__text__`
    - `HIGHLIGHT` := `==text==`
    - `STRIKE` := `~~text~~`
    - `SUBSCRIPT` := `~x` | `~{text}`
    - `SUPERSCRIPT` := `^x` | `^{text}`
    - `CODE_SPAN` := `` `text` ``
    - `FENCED_CODE` := ` ``` ` auf eigener Zeile ... ` ``` ` auf eigener Zeile
    - `SPOILER` := `||text||`
    - `COMMENT` := `%%text%%` (kein sichtbarer Output; escaped `\%\%` innerhalb einer Formel
      ist KEIN Kommentar-Trenner)
    - `OPERATOR` := `!!text!!` (sichtbar wie `**text**`, zusätzlich semantisch als
      Aufgaben-Operator markiert -- siehe `operator_legend.py`)
    - `INLINE_STYLE` := `-<SPEC>` text `-<>` mit `SPEC` := Token (`-` Token)*; Token = Zahl
      (pt) | `#farbe`/`#rgb`/`#rrggbb` | Schriftname (mit `-` in Anfuehrungszeichen); je Art
      hoechstens einmal, verschachtelbar (erbt pro Eigenschaft), endet spaetestens an Leerzeile,
      Listenpunkt, Tabellenzelle oder Blockende; `\-<` ist ein woertliches `-<`
      (`blattwerk/core/inline_markup/style_spans.py`)

Hinweise:
- Optionen werden als `key=value` gelesen; Trennzeichen ist Leerraum.
- Alles ausserhalb erkannter Bloecke bleibt Raw-Markdown.
- Auswertungsreihenfolge fuer Inline-Formatierung (autoritativ in
  `blattwerk/core/inline_markup/syntax.py`): `COMMENT` zuerst verworfen, danach
  `$...$`/`$$...$$`-Mathematik geschuetzt, danach `CODE_SPAN`/`FENCED_CODE`
  geschuetzt, erst danach die restlichen Marker geparst -- Mathematik und
  Code-Inhalt werden dadurch nie als Formatierung fehlinterpretiert.

## 2. Dokument-Grammatik (EBNF-nahe)

```ebnf
document          = frontmatter, newline*, element* ;
element           = block | self_closing_block | section_break | raw_markdown ;

frontmatter       = delim, newline, yaml_lines, delim, newline* ;
delim             = "---" ;
section_break     = "--", newline ;            (* "---" ist kein Trenner, sondern eine Trennlinie *)

block             = block_open, block_content, block_close ;
block_open        = ":::", block_name, (ws, options)?, newline ;   (* kein Leerzeichen nach ":::" (BL002) *)
block_content     = { content_line } ;          (* keine Kopf-, Schluss- oder Trennzeile (BL004, BL005) *)
block_close       = ":::", newline? ;           (* allein auf der Zeile; offen am Ende: BL017 *)
self_closing_block= ":::", block_name, (ws, options)?, ws?, ":::", newline? ;

options           = option, (ws, option)* ;
option            = key, "=", value ;
key               = identifier ;
value             = non_whitespace_token ;

(* BEGIN generiert aus KNOWN_BLOCK_TYPES *)
block_name        = "aidsplit"
                  | "arrowdiagram"
                  | "causalloop"
                  | "chart"
                  | "checkgrid"
                  | "choicesplit"
                  | "classdiagram"
                  | "cloze"
                  | "columns"
                  | "conceptcartoon"
                  | "conceptmap"
                  | "crossword"
                  | "cycle"
                  | "dots"
                  | "endcolumns"
                  | "erdiagram"
                  | "evaluation"
                  | "expectation"
                  | "feedbacktarget"
                  | "fishbone"
                  | "flowchart"
                  | "fractions"
                  | "framebreak"
                  | "frayer"
                  | "gantt"
                  | "geometry"
                  | "graph"
                  | "grid"
                  | "help"
                  | "hierarchy"
                  | "info"
                  | "learningladder"
                  | "learningmap"
                  | "lines"
                  | "logicgates"
                  | "longdivision"
                  | "longmultiplication"
                  | "matching"
                  | "material"
                  | "mc"
                  | "memorydiagram"
                  | "mindmap"
                  | "networkdiagram"
                  | "nextcol"
                  | "numberline"
                  | "numberwall"
                  | "operators"
                  | "ordering"
                  | "pagebreak"
                  | "placemat"
                  | "placevalue"
                  | "probabilitytree"
                  | "pyramid"
                  | "qrcode"
                  | "sectionmark"
                  | "selfcheck"
                  | "sequencediagram"
                  | "slidechromeoff"
                  | "solid"
                  | "solution"
                  | "space"
                  | "statediagram"
                  | "structogram"
                  | "subtask"
                  | "sumtable"
                  | "swot"
                  | "syntaxdiagram"
                  | "table"
                  | "task"
                  | "termtree"
                  | "timeline"
                  | "tracetable"
                  | "venn"
                  | "vspacer"
                  | "wordsearch"
                  | "writebox" ;
(* END generiert *)
```

## 3. Strukturelle Regeln

- Frontmatter ist verpflichtend.
- Pflichtfelder im Frontmatter: `Titel`, `Fach`, `Thema`.
- `subtask` ist nur als Folgeblock zu einem vorherigen `task` gueltig (nicht geschachtelt).
- Sichtbarkeit ist nur ueber `show=worksheet|solution|both` definiert.
- Legacy-Syntax `:::answer type=...` ist ungueltig; Antwortflaechen werden nur noch ueber dedizierte Blocktypen beschrieben.
- `grid` ist textbasiert und nutzt normale Marker-/Inline-Sichtbarkeit wie andere textbasierte Antwortbloecke.
- YAML-basierte Antwort-Blocktypen (`geometry`, `numberline`, `table`, `matching`) erwarten Mapping-YAML als Inhalt.
- In YAML-Double-Quotes muessen LaTeX-Backslashes escaped werden (z. B. `"$\\dfrac{1}{2}$"`); alternativ Single-Quotes verwenden (`'$\dfrac{1}{2}$'`).
- LaTeX-Gruppierung nutzt normale geschweifte Klammern (`{}`); `\{`/`\}` ist nur fuer sichtbare Literal-Klammern gedacht.
- In Geometry-YAML (`points`, `sequence`, `pairs`, `functions`) ist Element-Sichtbarkeit nur als `show: "§"|"%"|"&"` erlaubt.
- `sequence`-Einträge haben `x`, `y` (und optional `label`); alle Einträge werden als sortierte Polylinie verbunden.
- `pairs`-Einträge haben `x1`, `y1`, `x2`, `y2`; jeder Eintrag wird als eigene Strecke gerendert. Optionaler Key `line`: `solid` | `dashed` (Standard: `dashed`).
- In Numberline-YAML (`labels`, `answers`, `arcs`) ist Element-Sichtbarkeit nur als `show: "§"|"%"|"&"` erlaubt.
- Geometry-Sektion `construction` ist Text (`construction: |`), eine Anweisung je Zeile; Sichtbarkeit über den Zeilenmarker `§`/`%`/`&` vor der Anweisung. Befehle und Formen stehen in der Anleitung (Abschnitt `construction`, aus der Befehlstabelle erzeugt):

```ebnf
statement   = [ marker ] [ names "=" ] expr [ "|" style ] ;
names       = name { "," name } ;
expr        = term { ( "+" | "-" ) term } ;
term        = power { ( "*" | "/" ) power } ;
power       = unary [ "^" power ] ;                       (* rechtsassoziativ *)
unary       = [ "-" ] atom ;
atom        = number [ "°" ] | name | call | "(" expr ")" | "(" expr "," expr ")" ;
call        = name "(" [ argument { "," argument } ] ")" ;
argument    = expr | name "=" expr ;                      (* benannte Angabe, z. B. a=5, α=40° *)
style       = item { "," item } ;
item        = key [ "=" ( quoted | value ) ] ;            (* hidden, arcs, line, color, thickness, fill, marks, label *)
number      = digit { digit } [ "." digit { digit } ] ;   (* Dezimalpunkt: das Komma trennt Argumente *)
name        = letter { letter | digit | "_" | "'" } ;
```
- In textbasierten Antwort-Blockinhalten sind zwei Marker-Varianten erlaubt:
    - Legacy-Zeilenmarker als eigenes Token am absoluten Zeilenanfang:
        - `§` -> worksheet
        - `%` -> solution
        - `&` -> both
    - Inline-Token fuer Teilbereiche einer Zeile:
        - `§{...}` -> nur Arbeitsblatt
        - `%{...}` -> nur Loesung
        - `&{...}` -> Arbeitsblatt und Loesung
- Inline-Token (`§{...}`, `%{...}`, `&{...}`) duerfen auch in der Zeilenmitte stehen.
- Ausnahme Diagrammbloecke (`structogram`, `classdiagram` usw.): Dort ist die Einrueckung Teil der Syntax, deshalb steht der Zeilenmarker *nach* der Einrueckung (`    % rückgabe wahr`) und gilt fuer den angezeigten Text dieses Elements; die Struktur bleibt im Arbeitsblatt sichtbar.
- Text ohne Token ist standardmaessig in beiden Modi sichtbar.
- Escape-Sequenzen fuer Literale: `\%\{`, `\§\{`, `\&`, `\}`.
- Syntaxkonflikte (`AN006`) entstehen bei ungeschlossenen Inline-Tokens (z. B. `%{Text`).

## 4. Kanonische Werte (Auszug)

- `work`: `single|partner|group` (+ dokumentierte Aliase)
- `action`: `exchange|decide|experiment|reflect|read|calculate|match|write|draw` (+ dokumentierte Aliase)
- `hint`: `tip|definition|remember|term|expert` (+ dokumentierte Aliase)
- `time` (task/subtask): freie Minutenangabe, gerendert als `X min`
- `show` (Blockoption): `worksheet|solution|both`
- Grid-System-/Numberline-Elemente in YAML: `show: "§"|"%"|"&"`

Die vollstaendige Optionsmatrix und Aliasliste steht in `docs/nutzer/ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md`.

## 5. Diagnose-Codes und Stabilitaet

Der Validator liefert stabile, oeffentliche Codes (z. B. `FM001`, `BL001`, `OP001`, `OP002`, `AN003`, `AN004`, `AN008`, `AN009`).
Neue Codes duerfen nur additiv eingefuehrt werden; bestehende Codes bleiben stabil.

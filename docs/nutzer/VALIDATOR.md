# Blattwerk Validator

Der Validator prueft Blattwerk-Markdown vor dem Build und liefert stabile Diagnosecodes.

Dieses Dokument deckt zwei unabhaengige Diagnosesysteme ab: den Blattwerk-Markdown-Validator
(`FM`/`BL`/`OP`/`AN`/`MA`/`PT`/`QR`-Codes, siehe unten) und die separate Kurzentwurf-DSL
(`KZF`-Codes, siehe [Kurzentwurf-DSL (KZF)](#kurzentwurf-dsl-kzf)) -- beide haben eigene
Einstiegspunkte und eigene Coderaeume, teilen sich aber dieses Referenzdokument.

## Ziel

- einheitliche Diagnosen fuer UI, CLI und VS Code Extension
- klarer Schweregrad pro Diagnose (`warning` oder `error`)
- teilweise blockierender Build bei kritischen Fehlern

## Einstiegspunkte

- Python API: `blattwerk/core/blatt_validator.py`
  - `inspect_markdown_text(...)`
  - `inspect_markdown_document(...)`
  - `has_blocking_diagnostics(...)`
  - `summarize_blocking_diagnostics(...)`
- Build-Orchestrierung: `blattwerk/core/blatt_kern_io_build.py`
  - `build_worksheet(..., block_on_critical=True)`
  - `build_help_cards(..., block_on_critical=True)`
  - Exportziel-Guardrails: `blattwerk/core/export_path_guardrails.py`
- CLI Bridge (JSON): `python -m blattwerk.cli.blatt_diagnostics_cli --file <datei.md>`

## Headless-Nutzung (ohne GUI)

Für Skripte, CI oder Agents, die eine `.md`-Datei pruefen oder exportieren wollen, ohne die
Qt-App zu starten:

```bash
# Nur validieren, Diagnosen als JSON auf stdout
python -m blattwerk.cli.blatt_diagnostics_cli --file datei.md --pretty --mode standard
# --fail-on-blocking gibt Exit-Code 3 zurueck, wenn `mode` blockierende Diagnosen enthaelt
```

```python
# Programmatisch validieren
from pathlib import Path
from app.core.blatt_validator import inspect_markdown_document, has_blocking_diagnostics

result = inspect_markdown_document(Path("datei.md"))
for d in result.diagnostics:
    print(d.code, d.severity, d.message)
print("blocking:", has_blocking_diagnostics(result.diagnostics))
```

```python
# Headless nach PDF exportieren (nutzt intern per subprocess einen lokal installierten
# Chromium/Edge/Chrome/Brave im --headless=new-Modus, kein Qt/GUI noetig; endet der
# out_path auf .html statt .pdf, wird gar kein Browser gebraucht)
from app.core.blatt_kern_io_build import build_worksheet

diagnostics = []
build_worksheet(
    "datei.md", "ausgabe.pdf",
    include_solutions=False,   # True fuer die Loesungsansicht
    diagnostics_out=diagnostics,
    block_on_critical=True,     # wirft bei blockierenden Diagnosen eine Exception
)
```

Analog existiert `build_help_cards(...)` fuer den Hilfekarten-Export. Aufrufmuster ohne
Subprozess siehe `tests/test_blatt_diagnostics_cli.py` (Validator) sowie
`tests/test_operator_legend.py`/`tests/test_core_wiring.py` (`build_worksheet`).

## Stabiler Diagnosekatalog

- `FM001`: Pflichtfeld im Frontmatter fehlt oder ist leer (`Titel`/`Fach`/`Thema`).
- `FM002`: **entfallen.** Pruefte frueher Werte des Frontmatter-Felds `mode`, das es nicht mehr gibt (der Dokumenttyp kommt aus der Dateiendung). Eine stehengebliebene `mode`-Zeile wird wie jeder unbekannte Key still ignoriert.
- `FM003`: Ungueltiger Frontmatter-Wert fuer `tag` (kein einfacher, nicht-leerer Textwert).
- `FM004`: Ungueltiger Frontmatter-Wert fuer `presentation_layout`.
- `FM005`: Ungueltiger boolescher Frontmatter-Wert fuer `presentation_show_mini_header`/`presentation_show_section_footer`.
- `FM006`: Ungueltiger boolescher Frontmatter-Wert fuer `show_student_header`/`show_document_header`. Eigenes Boolean-Vokabular (`_meta_bool_ja_nein`/`JA_NEIN_BOOLEAN_TOKENS`), getrennt von `FM005` (`_is_truthy_meta_bool`/`TRUTHY_META_BOOLEAN_TOKENS`) -- beide akzeptieren nicht exakt dieselben Schreibweisen.
- `FM007`: Ungueltiger Frontmatter-Wert fuer `Stufe` (erlaubt, gross-/kleinschreibungsunabhaengig: `5`-`13`, `E`, `Q1`, `Q2`, `Sek1`, `Sek2`). Nicht gesetzt bleibt gueltig (Warnung, kein Pflichtfeld).
- `FM008`: `document_type` passt nicht zur Dateiendung (gueltiger Wert, anderer Typ). Warnung; es gilt immer die Endung. Gilt fuer alle Endungen, auch `.md` (z. B. nach Speichern-unter nach `.md`, das den Marker bewusst unveraendert laesst).
- `FM009`: `document_type` fehlt in einer Blattwerk-Datei (`.abw`, `.pbw`, `.kbw`, `.ebw`, `.mbw`). Warnung. In `.md` ist der Marker optional, dort gibt es kein `FM009`.
- `FM010`: Ungueltiger Wert fuer `document_type` (kein bekannter Typ oder Alias, oder kein Text). Warnung.
- `FM012`: Unbekanntes Schriftprofil in `font_profile` (die Meldung nennt alle erlaubten Werte). Warnung; gerendert wird mit der Schrift der App-Einstellung.
- `FM013`: Unbekannte Sprache in `Sprache` (die Meldung nennt alle erlaubten Werte). Warnung; die Labels erscheinen im Programm-Standard Deutsch.
- `FM011`: `Lerngruppe`/`Datum` hat einen YAML-Typ, der nicht in die Schuelerkopfzeile uebernommen wird (z. B. `Lerngruppe: 11.6` wird als Zahl gelesen -- in Anfuehrungszeichen setzen). Warnung; das Feld bleibt leer. `Datum` darf Text oder ein ISO-Datum sein.
- `EV001`: Bewertungstabelle `:::evaluation` vorhanden, aber Aufgaben ohne Punkte (Zelle `–`). Warnung.
- `EV002`: Bewertungstabelle in einem Dokumenttyp ohne diese Funktion (z. B. Praesentation); sie wird nicht angezeigt. Warnung.
- `KL001`: `--hm` kommt in einer Klausur mehr als zweimal vor (erlaubt: einmal fuer Teil A | Teil B, zweimal fuer Deckblatt | Teil A | Teil B). Fehler.
- `KL002`: `--hm` ausserhalb einer Klausur (`.kbw`); ohne Wirkung. Warnung.
- `KL003`: Bepunktete Aufgabe bzw. Teilaufgabe einer Klausur ohne Anforderungsbereich (`afb=1|2|3`); die AFB-Auswertung ist dann unvollstaendig. Warnung.
- `KL004`: Ein Teil-Trenner steht falsch: `--hm` nicht zwischen zwei Aufgaben auf oberster Ebene, oder ein Wahlteil (`--w`) enthaelt keine Aufgabe, oder der Trenner steht innerhalb von `:::columns`. Fuer `--hm`: `--hm` steht nicht zwischen zwei Aufgaben auf oberster Ebene (keine Aufgabe davor oder danach, oder innerhalb von `:::columns`). Bei zwei Markern muss zwischen ihnen (Teil A) mindestens eine Aufgabe (`:::task`) stehen -- eine Teilaufgabe allein zaehlt nicht. Fehler.
- `KL005`: Nach `--hm` bzw. `--w` folgt keine neue Aufgabe, sondern eine Teilaufgabe oder Loesung (sie wuerde von ihrer Aufgabe getrennt). Fehler.
- `KL007`: Vor dem ersten von zwei `--hm` (Deckblatt) steht eine Aufgabe, Teilaufgabe oder Loesung. Das Deckblatt darf alles andere enthalten (Hinweise, `:::info`, `:::evaluation` ...), aber keine Aufgaben. Fehler.
- `KL006`: `afb` an einer Teilaufgabe wirkt nicht, weil die Teilaufgaben keine eigenen Punkte haben. Warnung.
- `KL008`: `--w` ohne offenen Wahlbereich -- der erste Wahlteil eines Bereichs braucht die Anzahl (`--w[1] Titel`). Fehler.
- `KL009`: `--w[k]` in einem bereits offenen Wahlbereich; weitere Wahlteile ohne `[k]`, ein neuer Bereich erst nach `--hm`. Fehler.
- `KL010`: Ungueltiges k in `--w[k]` (keine ganze Zahl oder nicht 1 <= k < Anzahl der Wahlteile). Fehler.
- `KL011`: Die Wahlteile eines Bereichs haben unterschiedlich viele Punkte (geprueft, wenn alle Punkte gueltig sind). Fehler.
- `KL012`: `--w` ausserhalb einer Klausur (`.kbw`). Fehler.
- `KL014`: Ein Wahlteil hat keinen Titel (`--w` statt `--w Titel`); die Ueberschrift zeigt dann nur die Nummer. Warnung.
- `KL015`: `scoring` steht an einem `:::mc` mit einer Frage ohne richtige Antwort bzw. an einem `:::checkgrid`, in dem keine Zeile `correct:` hat; der Korrektor koennte nichts werten. Nur in Klausuren. Fehler.
- `KL016`: `scoring` steht ausserhalb einer Klausur (`.kbw`) und wirkt dort nicht. Warnung.
- `KL017`: Zwei Ankreuzbloecke derselben (Teil-)Aufgabe werten verschieden (ohne `scoring` gilt `je_kreuz_mit_abzug`). Nur in Klausuren. Fehler.
- `KL018`: Unbekannter Wert fuer `scoring` (erlaubt: `alles`/`all_or_nothing`, `je_kreuz`/`per_box`, `je_kreuz_mit_abzug`/`per_box_penalty`). Nur in Klausuren; ein stiller Rueckfall auf den Standard wuerde anders werten. Fehler.
- `KL019`: Punkte passen nicht zum kleinsten Punkteschritt (Einstellungen → Bewertung, Standard 0,5): eine (Teil-)Aufgabe (`2,25 P` bei Schritt 0,5), eine Erwartung oder ihr Deckel `(x/kP)` (Abzuege mit ihrem Betrag) oder der Anteil je Kaestchen eines Ankreuzblocks (Punkte geteilt durch die richtigen Kaestchen, wie der Korrektor rechnet; `alles` hat nur die volle Punktzahl). Gerundet wird nie; solche Kreuze liest der Korrektor nicht. Ist der eingestellte Schritt unlesbar, steht im Editor einmal ein Hinweis, und es wird nicht geprueft (nie still der Standard). Nur in Klausuren und nur im Editor und im Diagnosedialog der Vorschau (Export, Manifest und Kommandozeile pruefen den Schritt nicht). Warnung.
- `KL013`: Eine (Teil-)Aufgabe hat eine Lernhilfe, aber weder ihre Erwartungen (`:::expectation`) noch die der zugehoerigen Aufgabe enthalten einen Lernhilfe-Abzug, z. B. `Lernhilfe genutzt (−1P Lh)`. Nur in Klausuren. Warnung.
- `PK001`: Aufgabe hat `points`, die nicht der Summe ihrer (vollstaendig bepunkteten) Teilaufgaben entsprechen. Fehler (blockiert den Export).
- `PK002`: Summe der Teilpunkte `(xP)` in den Erwartungen (`:::expectation`) einer (Teil-)Aufgabe weicht von deren Punktzahl ab (nur wenn alle Erwartungen annotiert sind). Bei alternativen Wegen (`(0,5aP)`/`(1bP)`) zaehlt gemeinsam (ohne Buchstabe) + bester Weg, bei summativen Optionen (`(1/2P)`) zusaetzlich deren Summe bis zum Hoechstwert; Abzuege je Fehler (`(−0,5P)`) zaehlen nie mit; der Vergleich ist exakt. Fehler.
- `PK003`: Punktangabe ist keine Zahl (erlaubt: `2`, `2,5`, `2.5`). Warnung; der Text wird trotzdem angezeigt.
- `PK004`: Nur ein Teil der Teilaufgaben einer Aufgabe ist bepunktet. Fehler.
- `PK005`: Teilpunkte `(xP)` auf Aufgabenebene (auch per `target=task`), obwohl die Teilaufgaben bepunktet sind. Fehler.
- `PK006`: Teilpunkte `(xP)` vergeben, aber die (Teil-)Aufgabe hat keine eigene Punktzahl. Warnung.
- `SL001`: `:::expectation` ohne vorangehende Aufgabe (bzw. erster Erwartungsblock hinter `--hm`); wird keiner Aufgabe zugeordnet. Warnung.
- `SL004`: **entfallen.** Pruefte `(xP)` an Unterpunkten von Loesungspunkten `1. …`. Seit `:::expectation` beendet jede Punktklammer am Zeilenende eine Erwartung, Nummern sind freiwillig.
- `SL005`: Erwartungshorizont: Eine (Teil-)Aufgabe hat Erwartungen, aber keine einzige Teilpunkt-Angabe `(xP)`; die Punktspalte bleibt leer. Warnung beim Export des Erwartungshorizonts.
- `SL006`: Nur ein Teil der Erwartungen einer (Teil-)Aufgabe hat `(xP)` (z. B. Text nach der letzten Punktklammer); keine Summenpruefung. Warnung.
- `SL007`: Erwartungshorizont: Eine (Teil-)Aufgabe hat keine Erwartung (`:::expectation`); es erscheint "keine Erwartung hinterlegt". Warnung beim Export des Erwartungshorizonts.
- `SL008`: Ungueltiges `target=` an `:::expectation` (kein Subtask mit diesem Bezeichner in derselben Aufgabe bzw. keine Aufgabe davor). Fehler.
- `SL009`-`SL014`: **entfallen.** Prueften frueher die nicht summative Teilpunkt-Schreibweise `(x/nP)`. Alternative Wege tragen heute einen Buchstaben (`(0,5aP)`); `(x/kP)` bedeutet jetzt eine summative Option (siehe `SL019`-`SL022`).
- `SL015`: In einer (Teil-)Aufgabe ist nur ein Weg-Buchstabe vergeben (angezeigt als „Weg A“) -- ohne zweiten Weg gibt es keine Alternative. Warnung. Die Buchstaben gelten je (Teil-)Aufgabe (auch ueber mehrere `:::expectation`-Bloecke derselben Teilaufgabe); eine (Teil-)Aufgabe hat genau eine Wahlentscheidung -- zwei unabhaengige Entscheidungen auf zwei Teilaufgaben verteilen.
- `SL016`: Abzug je Fehler mit Weg-Buchstabe (z. B. `(−0,5aP)`). Warnung; Abzuege gelten fuer die ganze (Teil-)Aufgabe, der Buchstabe wird ignoriert.
- `SL017`: Unbekannter Erwartungstyp im Punkt-Suffix (z. B. `(1P Xy)`). Warnung mit Liste der gueltigen Typen (Name oder Kuerzel); Punktwert und Weg zaehlen trotzdem, nur Symbol und Legende entfallen fuer diesen Punkt.
- `SL018`: Punktangabe am Ende einer Erwartung ist nicht lesbar (beginnt mit einer Zahl und enthaelt `P`, passt aber zu keiner erlaubten Form, z. B. `(0,5abP)`). Fehler; fuer diese (Teil-)Aufgabe entfallen `SL006`, `SL015` und `PK002`.
- `SL019`: Summative Optionen `(x/kP)` mit verschiedenen Hoechstwerten k in derselben (Teil-)Aufgabe. Fehler; alle Optionen eines Ziels brauchen dasselbe k (eine Optionsgruppe je (Teil-)Aufgabe).
- `SL020`: Eine einzelne Option `(x/kP)` bringt mehr als den Hoechstwert (x > k). Fehler.
- `SL021`: Die Optionen einer (Teil-)Aufgabe ergeben zusammen weniger als den Hoechstwert k -- er ist nicht erreichbar. Fehler.
- `SL022`: Die Optionen ergeben genau den Hoechstwert -- jede wird gebraucht, `(xP)` genuegt statt `(x/kP)`. Warnung.
- `SL023`: Ein Erwartungstyp, der nur als Abzug gilt (Lernhilfe `Lh`), steht ohne Minuszeichen, z. B. `(1P Lh)` statt `(−1P Lh)`. Warnung.
- `SL024`: Ein `:::solution`-Block enthaelt eine Punktangabe wie `(1P)`. Loesungen sind reiner Text und werden nie bewertet; Erwartungen mit Teilpunkten gehoeren in `:::expectation`. Warnung.
- `BL001`: Unbekannter Blocktyp.
- `BL002`: Nach `:::` folgt ein Leerzeichen oder anderer Text statt eines Blocknamens (`::: block`, `::: Ende`, `:::-`). Erlaubt sind nur `:::blocktyp` oder `:::` allein.
- `BL003`: Schliessender Marker `:::` ohne passenden offenen Block.
- `BL004`: Ungueltiger Blockwechsel: Ein neuer `:::`-Block startet, bevor der aktuell offene Block geschlossen wurde; Marker muessen strikt als Oeffnen/Schliessen abwechseln.
- `BL005`: Abschnittstrenner `---` oder `--` innerhalb eines offenen `:::`-Blocks sind ungueltig; sie sind nur auf Top-Level erlaubt.
- `BL006`: Ungueltiger Abschnitts- (`--#`), Vertikalabstands- (`-=`) oder Folien-Chrome-Marker (`--hf`) -- Syntax entspricht nicht der erwarteten Form.
- `BL017`: Ein Block wird nicht mit einer eigenen Zeile `:::` geschlossen (Fehler, gemeldet an seiner Kopfzeile). Ohne Schluss würde er als Text ausgegeben.
- `BL007`: `nextcol` ausserhalb eines offenen `columns`-Blocks.
- `BL008`: `endcolumns` ohne passenden offenen `columns`-Block.
- `BL009`: `columns`-Block wird bis Dokument- bzw. Folienende nicht mit `endcolumns` geschlossen.
- `BL010`: Verschachtelter `columns`-Block (ein neuer `columns` startet, bevor der vorherige mit `endcolumns` geschlossen wurde).
- `BL011`: Anzahl `nextcol`-Marker zwischen `columns` und `endcolumns` weicht von `cols - 1` ab (Warnung).
- `BL012`: `:::help` in einer Praesentation (`.pbw`) -- Lernhilfen sind dort veraltet und gibt es nur noch in Arbeitsblaettern und Klausuren. Der Block wird noch dargestellt. Warnung.
- `BL018`: `:::expectation` in einem Dokumenttyp ohne Punkte und Erwartungen (z. B. Praesentation) -- der Block wird dort weder angezeigt noch ausgewertet. Warnung.
- `BL012`, `BL018`, `EV002` und `OPR007` kommen aus einer gemeinsamen Tabelle (`block_availability`): Jeder dieser Bloecke haengt an einer Faehigkeit des Dokumenttyps (Lernhilfen, Punkte, Bewertungstabelle, Operatorentabelle) und wird gemeldet, wenn der Typ sie nicht hat.
- `BL013`: Früherer Blockname `hilfe` oder `struktogramm` -- die Blöcke heißen jetzt `help` und `structogram`. `tools/migrate_block_names.py` stellt ganze Ordner um. Fehler.
- `OPR001`: Ein `!!...!!`-Operator-Marker passt zu keinem bekannten Operator des Fachs. Warnung.
- `OPR002`: **entfallen** (frueher Laufzeitpruefung der Operatoren-Daten; jetzt Test der Daten-Dateien).
- `OPR003`: Operator-Marker verwendet, aber keine Operatoren-Datei fuer `Fach` in `data/operatoren/`. Warnung.
- `OPR004`: Operatoren verwendet, aber keine Operatorentabelle `:::operators:::` im Dokument (sie wird nicht mehr automatisch angehaengt). Warnung.
- `OPR005`: Operatoren, die keine Operatorentabelle abdeckt (z. B. nach der letzten Tabelle mit `scope=previous`). Warnung; eine Fundstelle ist abgedeckt, sobald mindestens eine Tabelle sie einschliesst.
- `OPR006`: Operatorentabelle ohne einen einzigen Operator-Marker in ihrem Bereich -- sie bliebe leer. Fehler.
- `OPR007`: Operatorentabelle in einem Dokumenttyp ohne diese Funktion (z. B. Praesentation); sie wird nicht angezeigt. Warnung.
- `OPR008`: Die Bereiche zweier Operatorentabellen ueberschneiden sich (dieselben Operatoren stehen in mehreren Tabellen). Warnung, einmal je beteiligter Tabelle.
- `OP001`: Unbekannte Option fuer einen bekannten Block.
- `OP002`: Ungueltiger Wert einer bekannten Option. Auch `:::geometry margin=` ausserhalb von 0 bis unter 1 (dann gilt der Standardrand 0.5).
- `OP003`: Option `show` in einem Block ist veraltet; `mode=worksheet|solution` verwenden.
- `OP004`: Veraltete Option, die ignoriert wird. Warnung. Faelle (eine Quelle: `block_mode_policy.deprecated_ignored_options`, auch die Editor-Vorschlaege richten sich danach):
  - `mode`, `show` oder `target` bei `:::solution` -- Loesungen erscheinen nur in der Loesungsfassung (in Praesentationen immer), `target=` ordnet nur noch `:::expectation` zu.
  - In Praesentationen (`.pbw`): `mode` bzw. `show` an einem Block ohne Loesungsvariante (`task`, `subtask`, `info`, `material`, `help`, `mindmap`, `operators`, `qrcode`, `selfcheck`, `writebox`). Dort ist jeder Block sichtbar; `mode` entscheidet nur an Antwort- und Diagrammbloecken, ob ihre Loesungen eingetragen erscheinen.
- `OP005`: `:::geometry axis=true` ohne gueltiges `origin` (Format `"col,row"`). Fehler -- der gesamte Geometry-Payload des Blocks (alle Sektionen) wird dadurch nicht gerendert, kein stiller Ruecksfall auf Rasterkoordinaten.
- `AN003`: YAML-Fehler in YAML-basiertem `answer`.
- `AN004`: YAML-Root hat falschen Typ (kein Mapping).
- `AN005`: `answer`-Block ist leer (Best-Practice-Warnung). Nicht in Klausuren (`.kbw`): dort sind Antwortfelder absichtlich leer, die Loesung steht in `:::solution` (Registry-Capability `empty_answer_hint`).
- `AN006`: Marker-Syntaxfehler in textbasierten `answer`-Inhalten (ungeschlossene Inline-Tokens wie `%{...`).
- `AN007`: Ungueltiger YAML-`show`-Sichtbarkeitswert (erlaubt: `&`, `§`, `%`).
- `AN008`: Legacy-Syntax `:::answer type=...` ist nicht mehr erlaubt; dedizierten Blocktyp nutzen (z. B. `:::grid`, `:::lines`).
- `AN009`: Option `type` ist bei dedizierten Antwort-Blocktypen unzulaessig (der Blocktyp selbst definiert bereits den Antworttyp).
- `AN010`: Ein `task`-/`subtask`- oder textbasierter `answer`-Block nutzt explizite `§`-Marker ohne sichtbares Loesungs-Gegenstueck; pruefe die Paarung von Arbeitsblatt- und Loesungsinhalt.
- `AN055`: In einer Praesentation (`.pbw`) enthaelt ein `task`-/`subtask`-Block `%`-markierte Loesungsteile. Aufgabenbloecke zeigen dort immer die Aufgabenfassung, die Teile erschienen also nie. Loesungen gehoeren in `:::solution` oder in einen Antwortblock mit `mode=solution`. Warnung.
- `AN011`: Unbekannter YAML-Key in einem `geometry`-Objekt-Eintrag (`points`/`sequence`/`pairs`/`polygons`/`circles`/`functions`), z. B. ein Tippfehler wie `lable` statt `label`.
- `AN012`: Ungueltiger `line`-Wert in einem `pairs`- oder `functions`-Eintrag (erlaubt: `solid`, `dashed`). Objekt-Feld-Ebene, getrennt von der gleichnamigen Block-Option `line=solid|dashed` bei `:::grid`/`:::geometry` (dort `OP002`).
- `AN013`: Ungueltiger `color`- oder `fill`-Wert in einem `geometry`-Objekt-Eintrag (kein von `parse_svg_color` akzeptiertes CSS-Farbformat).
- `AN014`: Ungueltiger `thickness`-Wert in einem `geometry`-Objekt-Eintrag (keine positive Zahl).
- `AN015`: `functions`-Eintraege ohne aktiven Achsenmodus (`axis=true` mit gueltigem `origin`) -- rendern nie etwas, da Funktionsgraphen ohne mathematisches Koordinatensystem nicht definiert sind.
- `AN019`: Eine `geometry`-Beschriftung findet bei `labels=auto` keinen Platz, an dem sie kein Punktkreuz und keine andere Beschriftung ueberdeckt (auch nicht nach erweiterter Suche). Warnung; die Beschriftung steht dann an der am wenigsten stoerenden Stelle. Abhilfe: Zeichnung groesser, Punkte weiter auseinander, Text kuerzer -- oder bewusst `labels=fixed`.
- `AN020`: `widths=` einer `table` (oder eines davon abgeleiteten Blocks wie `sumtable`, `selfcheck`; die Meldung nennt dann dessen Namen) hat die falsche Anzahl Werte. Erlaubt sind so viele Werte wie Datenspalten (`cols`, mindestens die Anzahl `column_headers` bzw. der laengsten `cells:`-Zeile) und -- mit `row_headers` -- ein Wert mehr, dessen erster fuer die Kopfspalte gilt. Warnung; ueberzaehlige Werte werden ignoriert, zu wenige heben `widths` ganz auf.
- `AN017`: Ungueltiges Polygon in einem `polygons`-Eintrag (`vertices` mit weniger als 3 Eintraegen, oder mindestens ein Eckpunkt ohne numerisches `x`/`y`) -- das gesamte Polygon wird nicht gerendert, keine Teil-Reparatur einzelner Eckpunkte.
- `AN018`: Ungueltiger Kreis/Bogen in einem `circles`-Eintrag (`cx`/`cy`/`r` fehlt/nicht positiv, ODER genau einer von `start_angle`/`end_angle` gesetzt, ODER beide gesetzt aber mindestens einer nicht numerisch parsebar) -- der gesamte Eintrag wird nicht gerendert.
- `CW001`: `crossword`-Block konnte mit den gegebenen Woertern nicht innerhalb der `maxw`x`maxh`-Rastergroesse platziert werden.
- `CW002`: `crossword`-Block: das `code=`-Loesungswort kann aus den Buchstaben der platzierten Woerter nicht gebildet werden.
- `CW003`: `crossword`-Block: `code_row=true` ohne `code=`-Angabe, oder das Codewort ist kuerzer als die Anzahl der Raetselwoerter.
- `CW004`: `crossword`-Block enthaelt dasselbe Wort mehrfach (nach Normalisierung) -- wird weiterhin platziert (kein Verwerfen), reiner Hinweis, falls das ein Versehen ist (Warnung).
- `CW005`: `crossword`-Block: `numbering=symbols`/`code_numbering=symbols` braucht mehr Positionen (Hinweis-Nummern bzw. Codewort-Stellen), als das gewaehlte `symbol_set`/`code_symbol_set` Symbole enthaelt. Kein Fallback auf Zahlen, kein Wiederverwenden von Symbolen -- anderes Set waehlen oder `numeric`/`letters` verwenden.
- `IM002`: Fehlerhafte Worterklaerung `??Begriff|Erklaerung??` -- fehlendes oder mehrfaches `|` oder leerer Begriff/leere Erklaerung (Fehler, blockiert den Export). Ein woertliches `|` schreibt man `\|`, ein woertliches `??` schreibt man `\??`. Der fehlerhafte Text bleibt unveraendert als Text stehen.
- `IM004`: Fehlerhafter Inline-Stil `-<…>`: unbekannte Schrift oder Farbe, doppelte Angabe, Groesse ausserhalb 4-120 pt, `-<>` ohne offenen Bereich oder ein Bereich, der vor einer Leerzeile, einem Listenpunkt, einer Tabellenzelle oder am Blockende nicht geschlossen ist (Fehler, blockiert den Export).
- `PPTX003`: Die editierbare PPTX nutzt mitgelieferte Schriften, die PowerPoint nur anzeigt, wenn sie installiert sind; die Meldung nennt die Ersatzschrift (Warnung).
- `IM003`: Worterklaerung steht im gerenderten PDF nicht (vollstaendig) in der rechten Randspalte -- entweder weil sie in einer Tabellenzelle oder in einer nicht-letzten Spalte steht, oder weil sie nicht mehr auf die Seite ihres Absatzes passt und im Rand der Folgeseite weiterlaeuft (Warnung, nur nach dem PDF-Export messbar; Best-Effort-Pruefung).
- `MA001`: `matching`-Block mit nur einem Element auf einer Seite (1↔N) -- didaktisch nicht sinnvoll (Warnung).
- `MJ001`: Block-Inhalt enthaelt `$...$`/`$$...$$`-Formel-Syntax -- Vorschau und PDF setzen Formeln auch ohne Internet; eine exportierte HTML-Datei laedt MathJax beim Oeffnen von einem CDN und zeigt ohne Internet die rohe Formel-Quelle als Text (Warnung, blocktyp-unabhaengig, erscheint nur beim HTML-Export).
- `PT001`: Absolute lokale Bildpfade in Markdown/HTML-Bildquellen gefunden (Portabilitätswarnung).
- `PT002`: Gerenderte PDF-Seitenzahl groesser als erwartete Folienzahl -- Hinweis auf vertikalen Folien-Overflow (Warnung).
- `QR001`: `qrcode`-Block ohne Pflichtoption `url`.
- `QR002`: `qrcode`-Block mit ungueltiger `url` (erlaubt: http/https oder relativer Pfad ohne Leerzeichen).
- `SG001`-`SG008` (`structogram`-Block, Fehler; Meldung nennt die Zeile im Block): `SG001` Einrueckung passt nicht zur Einheit der ersten eingerueckten Zeile, `SG002` eingerueckte Zeile ohne Kopf (z. B. unter einer Anweisung), `SG003` `sonst`/`fall`/`bis` ohne passenden Kopf, `SG004` `wiederhole` ohne abschliessendes `bis …`, `SG005` Schleife ohne Rumpf bzw. `auswahl` ohne `fall`, `SG006` Schluesselwort ohne Text dahinter (z. B. `wenn` ohne Bedingung, `rückgabe` ohne Ausdruck), `SG008` in `auswahl` steht etwas anderes als `fall …`/ein abschliessendes `sonst`. `SG007`: Block ist leer (Warnung).
- `SG010`-`SG013` (`structogram`, Fehler): `signature=` folgt nicht der GO-Form `Bezeichnung(Parameter: Typ, ...): Rückgabetyp` -- `SG010` Klammerung/Rest nach `)`, `SG011` ungueltiger oder leerer Bezeichner, `SG012` Parameter ohne Typ, `SG013` leerer oder ungueltiger (Rueckgabe-)Typ.
- `SG020`: `structogram` ohne `signature=` (Warnung; GO-Struktogramme haben immer einen Methodenkopf).
- `SG021`: `rückgabe` im Struktogramm, aber die Signatur hat keinen Rueckgabetyp (Fehler).
- `SG022`: Signatur mit Rueckgabetyp, aber nicht jeder Ablauf endet mit `rückgabe` (Warnung). Verzweigung zaehlt nur mit Rueckgabe in beiden Zweigen, Auswahl nur mit `sonst`, kopfgesteuerte Schleifen nie (koennen 0-mal laufen), fussgesteuerte ueber ihren Rumpf. Steht `gib … zurück` woertlich als Anweisung da, nennt die Meldung `rückgabe …` als Schreibweise.
- `SG023`: Ein Parameter der Signatur kommt im Struktogramm nicht als Wort vor (Warnung).
- `CD001`-`CD007` (`classdiagram`): `CD001` leerer Block (Warnung); `CD002` Zeile passt nicht zur Syntax, `CD003` eingerückte Zeile ohne Klasse, `CD004` doppelter Name (Fehler); `CD005` Klasse nur in einer Beziehung, `CD006` fehlende Sichtbarkeit, `CD007` beschriftete Assoziation, `CD008` Objektkarte ohne Klasse, `CD009` Objektattribut fehlt in der Klasse (Warnungen, GO S. 7); `CD010` Vererbungskreis (Fehler).
- `ER001`-`ER007` (`erdiagram`): `ER001` leerer Block (Warnung); `ER002` Zeile passt nicht zur Syntax, `ER003` Attribut ohne Knoten, `ER004` doppelter Name (Fehler); `ER005` Entität nur in einer Beziehung, `ER006` kein Schlüsselattribut, `ER007` fehlende Kardinalität (Warnungen, GO S. 8).
- `ST001`-`ST007` (`statediagram`): `ST001` leerer Block (Warnung); `ST002` Zeile passt nicht zur Syntax, `ST003` zweiter Startzustand (Fehler); `ST005` mehrere Pfeile je Eingabe bei `dfa`/`mealy`, `ST007` Beschriftung passt nicht zu `kind`, `ST008` Zeichen fehlt im Alphabet, `ST010` ε-Übergang bei `dfa`/`mealy` (Fehler); `ST004` kein Startzustand, `ST006` fehlender Pfeil bei `dfa`/`mealy`, `ST009` ungenutztes Alphabetzeichen, `ST011` nicht erreichbarer Zustand (Warnungen, GO S. 12).
- `GR001`-`GR006` (`graph`): `GR001` leerer Block (Warnung); `GR002` Einrückung, `GR003` Zeile passt nicht zur Syntax (Fehler); `GR004` mehr als zwei Kinder, `GR005` kein Binärbaum, `GR006` `layout=tree` ohne Baum (Warnungen).
- `NW001`-`NW003` (`networkdiagram`): `NW001` leerer Block (Warnung); `NW002` Zeile passt nicht zur Syntax, `NW003` unbekanntes Symbol (Fehler).
- `FC001` (`flowchart`): leerer Block (Warnung). Struktur und `signature=` melden `SG`-Codes wie beim Struktogramm.
- `SQ001`-`SQ003` (`sequencediagram`): `SQ001` leerer Block (Warnung); `SQ002` Zeile passt nicht zur Syntax (Fehler); `SQ003` Teilnehmer ohne Nachricht (Warnung).
- `SY001`-`SY003` (`syntaxdiagram`): `SY001` leerer Block (Warnung); `SY002` keine Regel, `SY003` falscher Ausdruck oder falsche Klammern (Fehler).
- `LG001`-`LG004` (`logicgates`): `LG001` leerer Block (Warnung); `LG002` keine Formel, `LG003` falscher Ausdruck (Fehler); `LG004` zu viele Variablen für die Tabelle (Warnung).
- `PB001`-`PB005` (`probabilitytree`): `PB001` leerer Block (Warnung); `PB002` Zeile passt nicht zur Syntax, `PB003` Ast ohne Ast darüber, `PB004` keine Wahrscheinlichkeit (Fehler); `PB005` Äste ergeben nicht 1 (Warnung).
- `TT001`-`TT004` (`termtree`): `TT001` leerer Block (Warnung); `TT002` falscher Term, `TT003` Division durch 0 (Fehler); `TT004` Variablen ohne Ergebnis (Warnung).
- `TL001`-`TL003` (`timeline`): `TL001` leerer Block (Warnung); `TL002` Zeile ohne Zeitangabe (Fehler); `TL003` Ereignisse nicht aufsteigend (Warnung).
- `CY001`-`CY003` (`cycle`): `CY001` leerer Block, `CY002` nur ein Schritt (Warnungen); `CY003` mehr als 12 Schritte (Fehler).
- `PY001`-`PY002` (`pyramid`): `PY001` leerer Block (Warnung); `PY002` mehr als 10 Ebenen (Fehler).
- `SW002` (`swot`): Zeile ohne Feldkürzel `S:`/`W:`/`O:`/`T:` (Fehler). Ein leerer Block ist die leere Vorlage und wird nicht gemeldet.
- `FY002`-`FY003` (`frayer`): `FY002` Zeile ohne Feld `definition:`/`eigenschaften:`/`beispiele:`/`gegenbeispiele:` (Fehler); `FY003` kein Begriff `term` (Warnung). Ein Block ohne Zeilen ist die leere Vorlage.
- `PM002` (`placemat`): `students` nicht zwischen 2 und 6 (Fehler). Ein Block ohne Inhalt ist die leere Vorlage.
- `FT001`-`FT004` (`feedbacktarget`): `FT001` leerer Block (Warnung); `FT002` mehr als 12 Kriterien, `FT003` `steps` nicht zwischen 2 und 10 oder `levels` passt nicht dazu (Fehler); `FT004` nur ein Kriterium (Warnung).
- `LL001`-`LL002` (`learningladder`): `LL001` leerer Block (Warnung); `LL002` mehr als 10 Stufen (Fehler). Verweise `-> id` prüfen `TR001`/`TR002` wie bei `selfcheck`.
- `LK001`-`LK004` (`learningmap`): `LK001` leerer Block (Warnung); `LK002` Abzweig vor dem ersten Thema oder tiefer als eine Ebene eingerückt, `LK003` mehr als 24 Themen, `LK004` `per_row` nicht zwischen 2 und 6 (Fehler).
- `CM001`-`CM004` (`conceptmap`): `CM001` leerer Block (Warnung); `CM002` Zeile passt nicht zur Syntax (Fehler); `CM003` Verbindung ohne Beschriftung, `CM004` Verbindung doppelt (Warnungen).
- `CL001`-`CL004` (`causalloop`): `CL001` leerer Block (Warnung); `CL002` Zeile ohne Wirkung `A -> B: …`, `CL003` Zeichen fehlt oder ist nicht `+`/`-` (Fehler); `CL004` Wirkung doppelt (Warnung).
- `HI001`-`HI003` (`hierarchy`): `HI001` leerer Block (Warnung); `HI002` eingerückte Zeile ohne Kasten darüber, `HI003` mehr als eine Zeile ganz links (Fehler).
- `FB001`-`FB004` (`fishbone`): `FB001` leerer Block (Warnung); `FB002` Ursache vor der ersten Kategorie, `FB003` mehr als 8 Kategorien (Fehler); `FB004` keine Wirkung `effect` (Warnung).
- `GT001`-`GT004` (`gantt`): `GT001` leerer Block (Warnung); `GT002` Zeile passt nicht oder das Datum gibt es nicht, `GT003` Ende vor Beginn, `GT004` mehr als 30 Aufgaben (Fehler).
- `ZM001`-`ZM006` (`numberwall`): `ZM001` leerer Block (Warnung); `ZM002` Stein ist weder Zahl noch `%{…}`, `?` oder `=`, `ZM003` Schicht mit falscher Steinzahl, `ZM004` die Mauer geht nicht auf, `ZM006` mehr als 8 Schichten (Fehler); `ZM005` ein `?`/`=`-Stein folgt nicht eindeutig und bleibt leer (Warnung).
- `CC001`-`CC004` (`conceptcartoon`): `CC001` leerer Block (Warnung); `CC002` Zeile ohne `Name: Meinung`, `CC003` mehr als 6 Personen (Fehler); `CC004` keine Aussage `statement` (Warnung).
- `BT001`-`BT004` (`tracetable`): `BT001` weder Code im Block noch `of` (Warnung); `BT002` `of` und Code zugleich, `BT003` kein Struktogramm mit dieser `id`, `BT004` Startwerte fehlen oder der Ablauf ist nicht möglich, etwa eine Anweisung, die keine Zuweisung ist, ein unbekannter Name oder mehr als 400 Schritte (Fehler). Als von `table` abgeleiteter Block gilt zusätzlich `AN020` für `widths`. Fehler im Struktogramm-Code melden die `SG`-Codes.
- `SO001`-`SO004` (`solid`): `SO001` leerer Block (Warnung); `SO002` Zeile passt nicht oder ein Maß ist nicht größer als 0, `SO003` aus den drei Prismaseiten entsteht kein Dreieck (Fehler); `SO004` eine Zeichnung ist breiter als 17 cm und nicht mehr maßstabsgetreu (Warnung).
- `CH001`-`CH006` (`chart`): `CH001` leerer Block (Warnung); `CH002` keine Zahlen, `CH003` Zeile passt nicht zu `type`, `CH004` negative Werte oder Summe 0, `CH005` keine Klasse der Form `0-10` (Fehler); `CH006` Klassen nicht lückenlos (Warnung).
- `VN001`-`VN005` (`venn`): `VN001` leerer Block (Warnung); `VN002` Zeile passt nicht zur Syntax, `VN003` nicht 2 oder 3 Mengen, `VN004` Bereich doppelt (Fehler); `VN005` Element in zwei Bereichen (Warnung).
- `AR001`-`AR004` (`arrowdiagram`): `AR001` leerer Block (Warnung); `AR002` Zeile passt nicht zur Syntax (Fehler); `AR003` Pfeil doppelt, `AR004` bei `kind=function` nicht genau ein Pfeil (Warnungen).
- `FR001`-`FR003` (`fractions`): `FR001` leerer Block (Warnung); `FR002` kein Bruch, `FR003` Nenner außerhalb von 1 bis 60 (Fehler).
- `LD001`-`LD010` (`longdivision`): `LD001` leerer Block (Warnung); `LD002` Zeile ist keine Division, `LD003` Division durch 0, `LD004` Divisor mit Komma, `LD005` angegebenes Ergebnis stimmt nicht, `LD009` Zahl mit mehr als 12 Ziffern (Fehler); `LD006` Lücken in der Aufgabe haben mehrere Lösungen, `LD007` geht nach `places` Nachkommastellen nicht auf, `LD008` `count` größer als die ausblendbaren Ziffern, `LD010` mehr als 4 Lücken in der Aufgabe, Eindeutigkeit nicht geprüft (Warnungen).
- `MU001`-`MU010` (`longmultiplication`, Nummern wie bei `longdivision`): `MU001` leerer Block (Warnung); `MU002` Zeile ist keine Multiplikation, `MU005` angegebenes Ergebnis stimmt nicht, `MU009` Zahl mit mehr als 12 Ziffern (Fehler); `MU006` Lücken in der Aufgabe haben mehrere Lösungen, `MU008` `count` größer als die ausblendbaren Ziffern, `MU010` mehr als 4 Lücken in der Aufgabe, Eindeutigkeit nicht geprüft (Warnungen). `MU003`, `MU004` und `MU007` gibt es nicht.
- `PV001`-`PV007` (`placevalue`): `PV001` leerer Block ohne `rows` (Warnung); `PV002` Zeile ist keine Zahl und keine Zellenzeile, `PV003` Zellenzahl passt nicht zu den Spalten, `PV004` unbekanntes Spaltenkürzel oder `from` rechts von `to` (Fehler); `PV005` Ziffern außerhalb von `from`/`to` fallen weg, `PV006` Zellenzeilen ohne `from` und `to`, `PV007` `rows` keine ganze Zahl (Warnungen).
- `SU001`-`SU007` (`sumtable`): `SU001` leerer Block (Warnung); `SU002` Zelle ist weder Zahl noch `%{…}`, `?` oder `=`, `SU003` Zeilen mit verschieden vielen Zellen, `SU004` zu klein für die gewählten Summen (`totals`), `SU005` eine Summe geht nicht auf (nennt die Zellen), `SU007` Zeilenmarker vor einer ganzen Zeile (Fehler); `SU006` eine `?`/`=`-Zelle folgt nicht eindeutig aus den übrigen Zahlen und bleibt leer (Warnung). Als von `table` abgeleiteter Block gilt zusätzlich `AN020` für `widths`; `rows`/`cols` sind gesperrt (`OP001`).
- `MM001`-`MM005` (`memorydiagram`): `MM001` leerer Block (Warnung); `MM002` Zeile passt nicht zur Syntax, `MM003` unbekanntes Referenzziel, `MM004` doppelter Name, `MM005` Variable ohne genau einen Wert (Fehler).
- `AN021`-`AN024` (`mc`): `AN021` keine richtige Antwort (je Frage, so wie gedruckt: `correct=` wirkt nur bei genau einer Frage, auch `options=` wird geprüft), `AN022` doppelte Antwort (Warnungen); `AN023` `tf=true` mit Checkboxen, `AN024` `correct=` außerhalb (Fehler).
- `AN025`, `AN026` (`checkgrid`): `AN025` `correct` zeigt auf keine Spalte (Fehler); `AN026` Spalten oder Zeilen fehlen (Warnung).
- `AN027`-`AN031` (`matching`): `AN027` Verbindung auf fehlenden Eintrag, `AN031` `worksheet_matches` nicht in `matches` (Fehler); `AN028` keine `matches`, `AN029` Eintrag ohne Verbindung, `AN030` Lösung allein über die Position (Warnungen).
- `AN032`, `AN033`, `AN049` (`table`, Warnungen): `AN032` `cells:` größer als `rows`/`cols`, `AN049` Kopfzeilen passen nicht zur Spalten- oder Zeilenzahl, `AN033` Tabelle ohne `rows=` wird aufgefüllt.
- `AN037`-`AN039` (`numberline`): `AN037` Wert außerhalb des Bereichs (Warnung); `AN038` `min` nicht kleiner als `max`, `AN039` `tick_step` nicht positiv (Fehler).
- `AN040`, `AN041` (`geometry`): `AN040` Punkt außerhalb der Fläche (Warnung) -- auch ein Punkt im Randbereich (`margin`), der zwar gezeichnet wird, aber nicht zur Fläche zählt; Größe und Koordinaten wie im Renderer, also auch mit Standardgröße 20×5; `AN041` Term nicht auswertbar (Fehler).
- `AN059` (`geometry`, Warnung): Sektion, die es nicht gibt (etwa ein Tippfehler wie `constructoin:`); sie würde still fehlen. Die Liste der bekannten Sektionen kommt aus dem Renderer.
- `GK001`-`GK012` (`geometry`, Sektion `construction`): `GK001` Zeile nicht lesbar oder `construction` ist kein Text, `GK002` unbekannter Befehl (mit Vorschlag bei Tippfehlern), `GK003` Argumente passen zu keiner Form des Befehls (auch unbekannte oder nicht-zahlige benannte Angabe; bei `2,5` der Hinweis auf `2.5`), `GK004` Name noch nicht definiert, `GK005` Name schon vergeben (Fehler; als Warnung, wenn ein Bildpunkt `A'` doppelt entstünde und unbeschriftet bleibt), `GK006` Schnitt- oder Lösungsauswahl ohne Ergebnis (parallel, keine Schnittpunkte, Nummer zu groß, zu wenige/viele Namen), `GK007` Dreieck nicht konstruierbar, `GK008` entartete Figur (gleiche Punkte, Punkte auf einer Linie, Radius 0, Division durch 0) -- alle Fehler. Warnungen: `GK009` ungültige oder zum Objekt unpassende Stilangabe, `GK010` Punkt außerhalb der Fläche, `GK011` ungleiche `step_x`/`step_y` verzerren Kreise und Winkel, `GK012` im Arbeitsblatt sichtbares Objekt hängt von einem Objekt nur der Lösung ab (verrät die Lösung). Zeilen, die einen fehlerhaften Namen benutzen, werden still übersprungen: gemeldet wird nur die Ursache.
- `AN043`, `AN044` (`wordsearch`): `AN043` Wort doppelt (Warnung); `AN044` alle Richtungen aus (Fehler).
- `AN045`, `AN046` (`cloze`): `AN045` keine Lücke (Warnung); `AN046` Lücke nicht geschlossen oder geschweifte Klammer außerhalb einer Formel (Fehler); `{{$\frac{6}{10}$}}` ist gültig. `AN058` (`cloze`, Warnung): Wortbank-Ablenker `~ Wort` ohne Wortbank.
- `AN047`, `AN048` (`ordering`, Warnungen): weniger als zwei Elemente (Ablenker `- ~ Text` zählen nicht); Element doppelt, auch gleich einem Ablenker.
- `AN057` (`matching`, Fehler): ein mit `~` markierter Ablenker steht in `matches` oder `worksheet_matches`. Ablenker ohne Verbindung lösen kein `AN029` aus.
- `AN050`, `AN051` (`selfcheck`, Warnungen): keine Aussagen; `label1`/`label2` ohne `dual=true`.
- `AN052`, `AN053` (`mindmap`, Warnungen): kein Thema; Zweigzahl außerhalb des Bereichs. `AN054` (`help`, Warnung): `level` außerhalb von 1 bis 99.
- `BL014`: `widths` passt nicht zu `cols` bei `columns`. `BL015`: Teilaufgabe ohne Aufgabe davor. `BL016`: Nummer im Aufgabentitel (Warnungen).
- `OP006`-`OP008` (alle Blöcke, Warnungen): `OP006` keine CSS-Länge (Zahl mit Einheit wie `3cm` oder `2,5cm`; `auto` nur bei Optionen, die es erlauben; gilt auch für die Größen von `qrcode`), `OP007` keine oder keine positive ganze Zahl, `OP008` kein Wahrheitswert.
- Diagramme, weitere Prüfungen: `CD011` Mitglied doppelt, `CD013` Typ ohne Beziehung (Warnungen), `CD012` falscher Konstruktorname, `CD014` Objektkarte erbt (Fehler); `ER008` Entität ohne Beziehung, `ER009` Attribut doppelt; `ST012` Option passt nicht zu `kind`, `ST013` Mealy mit Endzustand, `ST014` kein Endzustand, `ST015` Pfeil ohne oder mit doppelter Beschriftung; `GR007` Kante doppelt, `GR008` Kantenarten gemischt; `NW004` Verbindung doppelt, `NW005` Gerät an sich selbst, `NW006` Gerät ohne Verbindung; `SQ004` Antwort ohne Aufruf; `SY004` Regel doppelt (Fehler), `SY005` Name ohne Regel, `SY006` Regel unbenutzt; `LG005` Ausgang doppelt (Fehler), `LG006` Rückkopplung, `LG007` `gaps` ohne Tabelle; `PB006` Ergebnis doppelt; `TT005` Potenz nicht berechenbar (Fehler); `TL004` ungültiges Datum (Fehler); `CH007` Beschriftung doppelt, `CH008` Boxplot mit zu wenig Werten, `CH009` Prozente nicht 100, `CH010` Klassen ungleich breit, `CH011` `measures` ohne `type=dot`, `CH012` `orientation=horizontal` ohne `type=bar`, `CH013` Achsentitel bei `type=pie`; `FR004` zu viele Ganze (Fehler); `MM006` keine Werte, `MM007` Referenz auf sich selbst. Ohne Zusatz sind es Warnungen.
<!-- diagramm-codes -->
- `SC001`: `selfcheck`-Block: `steps=` liegt ausserhalb des gueltigen Bereichs (2-7) oder ausserhalb der fuer die gewaehlte `scale=` kuratierten Werte (z. B. `smiley` nur bei `steps=3`/`5`) -- wird begrenzt bzw. faellt auf nummerierte Kreise zurueck, reiner Hinweis (Warnung).
- `TR001` (Fehler): Ein `selfcheck`-Eintrag verweist mit `-> id` auf eine id, die keine `:::task`/`:::subtask` trägt. Im Blatt erschiene `?` statt einer Aufgabennummer; Abhilfe: `id=` an die gemeinte Aufgabe setzen oder den Namen korrigieren.
- `TR002` (Fehler): Dieselbe `id=` steht an mehreren Aufgaben/Teilaufgaben, Verweise aus `selfcheck` wären nicht eindeutig.
- `SC002`: `selfcheck`-Block mit `scale=ampel` im Schwarz-Weiß-Farbprofil. Dort erscheinen alle Emojis ohne Farbe (Outline-Darstellung), die Ampel-Kreise sind kaum zu unterscheiden. Warnung beim Bauen/Export (das Farbprofil kennt erst der Build, nicht der Validator); Abhilfe z. B. `scale=smiley` oder `scale=zahlen`.

## Kurzentwurf-DSL (KZF)

Eigenes Diagnosesystem fuer den Kurzentwurf-Dokumenttyp (`blattwerk/core/kurzentwurf_runtime/`,
nicht der Blattwerk-`:::`-Blockdialekt). Einstiegspunkt: `inspect_kurzentwerfer_text(...)`
in `blattwerk/core/kurzentwurf_runtime/validator.py`. Ein Dokument mit mindestens einer
`error`-Diagnose liefert kein validiertes `KurzentwurfDocument` (siehe
`InspectionResult.has_errors`).

- `KZF010` (error): Ein Blattwerk-`:::`-Blockdialekt-Marker (`:::`, `§{`, `%{`, `&{`) wurde im Kurzentwurf-Dokument gefunden -- diese gehoeren nicht zur Kurzentwurf-DSL.
- `KZF011` (error): Ungueltiger `#phase`-Hashtag -- entspricht keinem der sechs erlaubten Phasen-Hashtags (siehe `docs/nutzer/ANLEITUNG_KURZENTWURF.md`, Abschnitt "Phasen").
- `KZF041` (error): Leerer Segmenttrenner `---` ohne Inhalt.
- `KZF042` (error): Ungueltige Inline-Pipe-Syntax -- nur ein alleinstehendes `|` auf einer eigenen Zeile markiert einen Spaltenwechsel.
- `KZF045` (error): YAML-Frontmatter wurde nicht mit einem schliessenden `---` beendet.
- `KZF046` (error): `#phase`-Zeile ohne Phasenname nach dem `#`.
- `KZF047` (error): `t=...` ist keine positive Ganzzahl (Minuten).
- `KZF048` (error): `#phase`-Abschnitt enthaelt keine Segmente.
- `KZF049` (warning): Die `Didaktische Reserve` beendet den Stundenverlauf (eine folgende `Hausaufgabe` zaehlt nicht mit). Sie gehoert an die Stelle, an der sie inhaltlich stattfinden wuerde. Abhakbar, falls eine Reserve am Ende wirklich gewollt ist.
- `KZF100` (error): Legacy-`[row]`-Blocksyntax ist in der aktuellen DSL (V2) nicht mehr erlaubt.
- `KZF101` (error): Marker mit Doppelpunkt (z. B. `S:`) sind ungueltig -- `S>`/`A>`/`U>`/`s<`/`ant<` verwenden.
- `KZF102` (error): `#phase`-Abschnitt enthaelt kein einziges Segment.
- `KZF115` (error): Erstes Segment einer Phase ist eine reine Vollbreitenzeile ohne Spaltenmarker (`S>`/`A>`/`U>`/`s<`/`ant<`) -- unzulaessig, da es die Phasenzelle der Tabelle verankert.
- `KZF130` (error): Dauer-Modus (`t=...`) erfordert eine globale Startzeit im Frontmatter (`start: HH:MM`).
- `KZF131` (error): Globale Startzeit im Frontmatter ist kein gueltiges `HH:MM`-Format.
- `KZF132` (error): Im Dauer-Modus muss jede zeitpflichtige Phase `t=...` setzen (`Hausaufgabe`/`Didaktische Reserve` ausgenommen).
- `KZF134` (error): `start=...` im `#phase`-Header ist kein gueltiges `HH:MM`-Format.
- `KZF136` (warning): `start=...` weicht von der aus `t=...` fortlaufend berechneten Startzeit ab und wird ignoriert.
- `KZF150` (error): `A>` mit Inhalt auf derselben Zeile -- `A>` markiert nur die Spalte Lernaktivitaeten, Inhalt gehoert auf eine folgende `s<`-Zeile.
- `KZF151` (error): Inhalt in der Spalte Lernaktivitaeten vor dem ersten `s<`.
- `KZF152` (warning): `s<` ohne ein folgendes `ant<` -- Antizipation fehlt. Gilt nur fuer Segmente mit Unterrichtsgespraech oder ohne erkennbare Sozialform; nennt `U>` nur Arbeitsformen (`EA`/`PA`/`GA`, Liste in `ANLEITUNG_KURZENTWURF.md` unter "Sozialformen in `U>`"), entfaellt die Warnung.
- `KZF153` (error): `ant>` ist kein gueltiger Marker (kein Alias von `ant<`) -- `ant<` verwenden.
- `KZF154` (warning): `ant<` steht ausserhalb eines `A>`-Blocks -- vor dem ersten `s<` des Segments oder hinter `S>`-/`U>`-Inhalt bzw. einem `|`-Spaltenwechsel. Antizipationen gehoeren direkt hinter das zugehoerige `s<`; ein erneutes `A>` macht die Lernaktivitaeten wieder zur aktiven Spalte. Gerendert wird die Antizipation trotzdem (unter den Lernaktivitaeten).
- `KZF155` (warning, abhakbar): Eine Antizipation steht in Anfuehrungszeichen (`„…“`, `"…"`, `'…'` u. a.). Antizipationen werden ohne Anfuehrungszeichen geschrieben, Blattwerk setzt „…“ selbst; vorhandene Zeichen werden beim Rendern ignoriert. Eine Warnung pro `ant<`-Block (erste betroffene Zeile).
- `KZF160` (warning): Dokument enthaelt `$...$`/`$$...$$`-Formel-Syntax -- Vorschau und PDF setzen Formeln auch ohne Internet; eine exportierte HTML-Datei laedt MathJax beim Oeffnen von einem CDN und zeigt ohne Internet die rohe Formel-Quelle als Text (einmal pro Dokument, an der ersten Fundstelle; erscheint nur beim HTML-Export; Gegenstueck zu `MJ001`).
- `KZF161` (warning): Hinweis pro `$$...$$`-Formel -- sie wird korrekt gesetzt, im Kurzentwurf aber im Fliesstext (wie `$...$`) statt als eigene, zentrierte Formelzeile.
- `KZF200` (error): PyMuPDF ist nicht verfuegbar -- PDF-Vorschau kann nicht gerendert werden.
- `KZF220` (error): Dokument enthaelt keine renderbaren Phasen/Zeilen.

## Material (MBW)

Diagnosen des Material-Dokumenttyps (`.mbw`, `blattwerk/core/material/validator.py`,
Einstiegspunkt `inspect_material_text(...)`). Der Renderer ist bei Optionen tolerant; der
Validator macht sichtbar, was er stillschweigend ueberspringt oder ersetzt. Die Codes
`SBW001`-`SBW003` der frueheren Schilder (`.sbw`) entfallen.

- `MBW001` (error): `art:` fehlt oder nennt keine bekannte Unterart (`blattwerk/core/material/kinds.py`); ohne Unterart wird nichts gerendert.
- `MBW002` (error): Das Dokument enthaelt keinen Abschnitt.
- `MBW003` (warning): Auf einen `---`-Trenner folgt ein leerer Abschnitt (doppelter oder abschliessender Trenner); mit Zeilennummer des Trenners.
- `MBW004` (warning): Ungueltiger Wert fuer `ausrichtung`, `fett`, `schriftgroesse`, `pro_seite`, `kopien`, `rand` oder `mischen` (0-80 mm) -- es gilt der Standardwert der Unterart.
- `MBW005` (warning): Option, die die gewaehlte Unterart nicht kennt; sie wird ignoriert.
- `MBW007` (error, Domino): Zeile oder Block, aus dem kein Paar wird -- kein oder mehr als ein `|` (ausserhalb von Formeln, `\|` zaehlt nicht), leere Haelfte, mehrere `--`-Zeilen; mit Zeilennummer.
- `MBW008` (error, Domino): weniger als drei Paare.
- `MBW009` (warning, Domino): Aufgabe oder Antwort steht schon in einem frueheren Paar -- die Kette waere mehrdeutig; mit Zeilennummer des zweiten Vorkommens.
- `MBW006` (warning): Dokument enthaelt `$...$`/`$$...$$`-Formel-Syntax -- Vorschau und PDF setzen Formeln auch ohne Internet; eine exportierte HTML-Datei laedt MathJax beim Oeffnen von einem CDN (einmal pro Dokument, an der ersten Formel; erscheint nur beim HTML-Export, wie `MJ001`/`KZF160`).

## Blocking-Regel

Der Build wird blockiert, wenn mindestens eine Diagnose die Schwere `error` hat.
Aktuell ist insbesondere `AN003` als kritisch zu behandeln. Fuer Kurzentwurf gilt generell:
jede `error`-Diagnose (siehe Liste oben) blockiert die Dokumentvalidierung.

## JSON-Bridge Format

Beispielausgabe:

```json
{
  "source": "blattwerk-validator",
  "file": "A:/.../beispiel.md",
  "diagnostics": [
    {
      "code": "AN001",
      "message": "Answer-Block ohne Pflichtoption `type` wird nicht gerendert.",
      "severity": "warning",
      "blockIndex": 3,
      "blockType": "answer",
      "range": {
        "start": { "line": 10, "character": 0 },
        "end": { "line": 10, "character": 18 }
      }
    }
  ]
}
```

Hinweis: Ranges sind fuer Editor-Markierung gedacht und koennen bei unvollstaendigen Blöcken angenaehert sein.

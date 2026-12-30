<!--
Automatisch generiert aus blattwerk/core/markdown_conventions.py.
NICHT VON HAND BEARBEITEN.
Neu erzeugen: python tools/docs/generate_authoring_guides.py
-->

# Arbeitsblatt & Präsentation erstellen

Diese Anleitung ist die normative Referenz für den Blattwerk-Markdown-Dialekt, den Arbeitsblätter und Präsentationen gemeinsam nutzen (dieselben `:::`-Blöcke, dasselbe Frontmatter). Sie wird automatisch aus dem Code erzeugt (`blattwerk/core/markdown_conventions.py`) -- Blocktypen, Optionen und Frontmatter-Felder können hier nicht veralten, weil sie direkt aus den Konstanten stammen, die der Validator selbst zur Prüfung verwendet. Reine Stilpräferenzen (keine Korrektheitsregeln) stehen separat in [`docs/nutzer/EMPFEHLUNGEN_STIL_ARBEITSBLATT_PRAESENTATION.md`](EMPFEHLUNGEN_STIL_ARBEITSBLATT_PRAESENTATION.md).

## 1. Grundidee

Ein Blattwerk-Dokument besteht aus YAML-Frontmatter (Pflicht) gefolgt von einer Folge semantischer `:::blocktyp ...` ... `:::`-Blöcke. Ob ein Dokument als Arbeitsblatt, Präsentation oder Klausur gerendert wird, entscheidet allein die Dateiendung (`.abw`, `.pbw`, `.kbw`) -- der Blockdialekt selbst ist identisch. Sichtbarkeit pro Block wird über die Block-Option `mode=worksheet|solution` gesteuert (Standard: in beiden Ausgaben sichtbar).

**Jeder Block braucht sein eigenes `:::`, bevor der nächste Block beginnt -- Verschachtelung ist nicht erlaubt.** Das gilt uneingeschränkt auch für `columns`/`nextcol`/`endcolumns`: das sind ganz normale Blocktypen wie jeder andere, kein syntaktischer Sonderfall. Bei fehlendem Inhalt kann die Kurzform `:::blockname ... :::` (öffnendes und schließendes `:::` auf derselben Zeile) verwendet werden, z. B. `:::nextcol :::`.

**Längenangaben** (`height`, `width`, `gap`, `scale`, `-=` ...) sind CSS-Längen: eine Zahl **mit Einheit**, z. B. `3cm`, `2,5cm`, `12mm`, `70%`, `1.5em` (erlaubt: `cm`, `mm`, `in`, `pt`, `px`, `%`, `em`, `rem`, `vw`, `vh`, `vmin`, `vmax`). Dezimalkomma und -punkt sind gleichwertig. Eine Zahl ohne Einheit (`height=3`) ist keine Länge und wird als `OP006` gemeldet; der Block nutzt dann seinen Standardwert. `auto` gilt nur dort, wo die Blockreferenz es unter "Erlaubte Werte" nennt.

Überall, wo `**fett**`/`*kursiv*` funktioniert, funktioniert auch `$formel$` (Inline) und `$$formel$$` (freistehend) für mathematische Formeln (LaTeX-Syntax, z. B. `$\frac{a}{b}$`, `$x_i$`). Vorschau und PDF setzen Formeln auch ohne Internet. Eine exportierte HTML-Datei lädt MathJax beim Öffnen von einem CDN nach; ohne Internet zeigt sie die rohe Formel-Quelle als lesbaren Text -- der HTML-Export weist nicht-blockierend darauf hin (`MJ001`). Ein einzelnes, nicht als Formel gemeintes `$`-Zeichen (z. B. `$5`) wird nicht fälschlich als Formelbeginn erkannt, solange kein passendes zweites `$` unmittelbar danach folgt. `**$formel$**`/`**$$formel$$**` setzt die Formel selbst fett (nicht nur Text drumherum) -- praktisch, um z. B. ein Endergebnis hervorzuheben. Das funktioniert nicht für eine ganze mehrzeilige LaTeX-Umgebung in Fett (z. B. `$$\begin{aligned}...\end{aligned}$$`); dort stattdessen nur Teile der Formel oder den umgebenden Text fett setzen.

## 2. Schnellstart: Arbeitsblatt

```markdown
---
document_type: worksheet
Titel: Neues Arbeitsblatt
Fach: Fach eintragen
Thema: Thema eintragen
---

%% Kommentar: nur im Quelltext sichtbar, erscheint nicht im Export. %%
:::material title="Hinweis"
Arbeite sauber und lies jede Aufgabe genau.
:::

:::task points=2 work=single action=read
Formuliere hier deine erste Aufgabe.
:::
```

## 3. Schnellstart: Präsentation

```markdown
---
document_type: presentation
presentation_layout: presentation_16_9
Titel: Neue Präsentation
Fach: Fach eintragen
Thema: Thema eintragen
---

--# Einstieg
:::task title="Einstieg"
Starte hier mit der ersten Folie.
:::
%% Sprechernotiz: steht im PPTX-Export als Notiz dieser Folie (Präsentatormodus). %%

--!
:::task title="Weiterführung"
Führe hier den nächsten Gedanken aus.
:::
```

`--#` setzt den Abschnittsnamen für die Footer-Navigation, `--!` erzwingt eine neue Folie -- siehe Control-Marker-Referenz unten für alle Marker (inkl. `-+`, das im Gegensatz zu `--!` **keine** neue Folie erzeugt, siehe dortige Warnung).

### Sichtbarkeit in Präsentationen

Eine Präsentation (`.pbw`) ist Aufgabenblatt und Lösung zugleich: Es gibt **keinen Lösungs-Umschalter**, und **jeder Block wird angezeigt** -- auch `:::solution`, im gewohnten Lösungsdesign (z. B. auf einer Auflösungsfolie nach `--!`). Ob Lösungen *in* einem Block eingetragen sind, entscheidet `mode` an Antwort- und Diagrammblöcken (`cloze`, `table`, `mc`, `grid`, `chart` …): ohne Angabe bzw. `mode=worksheet` bleiben Lücken und Felder leer, `mode=solution` trägt die Lösungen (`%`-Teile, Lösungszellen) ein. Derselbe Lückentext kann also auf einer Folie leer und auf der nächsten mit `mode=solution` ausgefüllt stehen. An allen anderen Blöcken (`task`, `subtask`, `info`, `material` …) wirkt `mode`/`show` in Präsentationen nicht und wird gemeldet (`OP004`); `%`-Teile im Aufgabentext erscheinen dort nie (`AN055`) -- Lösungen gehören in `:::solution` oder einen Antwortblock mit `mode=solution`.

## 4. Frontmatter-Referenz

| Feld | Pflicht | Art | Erlaubte Werte | Geprüft? |
|---|---|---|---|---|
| `Titel` | ja | Text | -- | ja |
| `Fach` | ja | Text | -- | ja |
| `Thema` | ja | Text | -- | ja |
| `presentation_layout` | nein | enum | `presentation_16_10`, `presentation_16_9`, `presentation_4_3` | ja |
| `presentation_show_mini_header` | nein | boolean | `0`, `1`, `falsch`, `false`, `ja`, `nein`, `no`, `off`, `on`, `true`, `wahr`, `yes` | ja |
| `presentation_show_section_footer` | nein | boolean | `0`, `1`, `falsch`, `false`, `ja`, `nein`, `no`, `off`, `on`, `true`, `wahr`, `yes` | ja |
| `tag` | nein | scalar_nonempty | -- | ja |
| `show_student_header` | nein | boolean | `0`, `1`, `false`, `j`, `ja`, `n`, `nein`, `no`, `off`, `on`, `true`, `yes` | ja |
| `show_document_header` | nein | boolean | `0`, `1`, `false`, `j`, `ja`, `n`, `nein`, `no`, `off`, `on`, `true`, `yes` | ja |
| `document_type` | nein | enum | `exam`, `kurzentwurf`, `markdown`, `material`, `presentation`, `worksheet` | nein |
| `lochen` | nein | boolean | `0`, `1`, `false`, `j`, `ja`, `n`, `nein`, `no`, `off`, `on`, `true`, `yes` | nein |
| `copyright` | nein | free_text | -- | nein |
| `Stufe` | nein | enum | `10`, `11`, `12`, `13`, `5`, `6`, `7`, `8`, `9`, `e`, `q1`, `q2`, `sek1`, `sek2` | ja |
| `worksheet_type` | nein | free_text | -- | nein |
| `font_profile` | nein | enum | `andika`, `arial`, `bahnschrift`, `book_antiqua`, `calibri`, `cambria`, `candara`, `century_gothic`, `comic_neue`, `comic_sans_ms`, `constantia`, `corbel`, `franklin_gothic_medium`, `fredoka`, `garamond`, `georgia`, `gloria_hallelujah`, `indie_flower`, `lucida_sans`, `patrick_hand`, `rockwell`, `segoe`, `short_stack`, `tahoma`, `times_new_roman`, `trebuchet_ms`, `verdana` | ja |
| `Lerngruppe` | nein | header_text | -- | ja |
| `Datum` | nein | header_date | -- | ja |
| `Sprache` | nein | enum | `de`, `pt-BR` | ja |

- **`Titel`** (Pflichtfeld): Der Titel des Dokuments, erscheint im Dokumentkopf und in der Fensterleiste.
- **`Fach`** (Pflichtfeld): Das Unterrichtsfach, erscheint zusammen mit `Thema` in der Metazeile des Dokumentkopfs.
- **`Thema`** (Pflichtfeld): Das konkrete Unterrichtsthema, erscheint zusammen mit `Fach` in der Metazeile des Dokumentkopfs.
- **`presentation_layout`** (optional): Wählt das Seitenverhältnis der Folien einer Präsentation (`.pbw`; `presentation_16_9`, `presentation_16_10` oder `presentation_4_3`). In anderen Dokumenttypen ohne Wirkung.
- **`presentation_show_mini_header`** (optional): Blendet in Präsentationen den kleinen Kopfbereich pro Folie (Phasenübersicht) ein/aus. Standard: an.
- **`presentation_show_section_footer`** (optional): Blendet in Präsentationen den Abschnittsfooter (Folienzähler) pro Folie ein/aus. Standard: an.
- **`tag`** (optional): Freier Kurzbezeichner, der z. B. als Präfix für automatisch generierte Lernhilfe-Label verwendet werden kann (siehe `help`-Block-Option `tag`). Muss ein einfacher, nicht-leerer Textwert sein -- kein YAML-Mapping oder -Liste.
- **`show_student_header`** (optional): Blendet die Schülerkopfzeile (Name/Lerngruppe/Datum-Felder) am Dokumentanfang ein/aus. Standard: aus. Erwartet einen booleschen Wert im Format `ja`/`nein` (auch `true`/`false`, `1`/`0`, `j`/`n` werden akzeptiert). Stehen `Lerngruppe` bzw. `Datum` im Frontmatter, sind die Felder vorausgefüllt. In Klausuren mit `--hm` steht dieselbe Kopfzeile zusätzlich oben auf jedem Teil, der auf einer neuen Seite beginnt (Teil B, mit Deckblatt auch Teil A).
- **`show_document_header`** (optional): Blendet den Dokumentkopf (Titel, Fach/Thema-Metazeile) ein/aus. Standard: an. Erwartet denselben booleschen Werttyp wie `show_student_header`.
- **`document_type`** (optional): Konsistenzmarker für den Dokumenttyp: muss zur Dateiendung passen (`.abw` → `worksheet`, `.pbw` → `presentation`, `.kbw` → `exam`, `.ebw` → `kurzentwurf`, `.mbw` → `material`, `.md` → `markdown`). Der Typ selbst kommt immer aus der Endung; ein abweichender Wert erzeugt eine Warnung (`FM008`), ein ungültiger `FM010`, ein fehlender in Blattwerk-Dateien `FM009`. Blattwerk setzt ihn beim Anlegen und bei Speichern-unter in einen anderen Blattwerk-Typ automatisch.
- **`lochen`** (optional): Aktiviert einen vergrößerten linken Rand für Lochung beim Ausdrucken (`ja`/`nein`, Standard: `nein`). Aktuell nicht durch den Markdown-Validator wertgeprüft; ungültige Werte werden beim Rendern stillschweigend als `nein` behandelt.
- **`copyright`** (optional): Ersetzt den Standard-Copyright-Text im Footer durch einen eigenen Text. Ohne dieses Feld wird automatisch ein Standardtext mit aktuellem Jahr eingesetzt.
- **`Stufe`** (optional): Die Jahrgangsstufe -- schränkt ein, welche `!!Operator!!`-Bezeichnungen für dieses Dokument gültig sind und im Editor vorgeschlagen werden (siehe `data/operatoren/<fach>.json`, `stufengruppen`). Ohne `Stufe` gelten alle für `Fach` hinterlegten Operatoren als verfügbar, unabhängig von ihrer Stufenzuordnung. Hat aktuell keine Wirkung außerhalb der Operatoren-Verfügbarkeit (kein Einfluss auf Layout/Rendering).
- **`worksheet_type`** (optional): Rein informatives Feld für eine Dokumentart-Bezeichnung. **Hinweis:** wird aktuell an keiner Stelle aus dem Dokument gelesen oder angezeigt -- ohne Wirkung im Build-/Render-Pfad.
- **`font_profile`** (optional): Legt die Schrift des Dokuments fest und hat Vorrang vor der Schriftwahl der App. Erlaubt sind die Schlüssel der Schriftprofile, z. B. `segoe`, `arial`, `comic_sans_ms` oder die mitgelieferten Schriften `comic_neue`, `andika`, `fredoka`, `patrick_hand`, `indie_flower`, `gloria_hallelujah`, `short_stack`. Das Schriftmenü der Vorschau schreibt diesen Eintrag selbst; "Standard (App-Einstellung)" entfernt ihn. Ein unbekannter Wert ergibt die Warnung `FM012`, gerendert wird dann mit der App-Schrift.
- **`Lerngruppe`** (optional): Füllt das Feld „Lerngruppe“ der Schülerkopfzeile vor (nur sichtbar mit `show_student_header: ja`). Muss Text sein: Werte, die YAML als Zahl liest, bitte in Anführungszeichen setzen, z. B. `Lerngruppe: "11.6"` (sonst Warnung `FM011`, das Feld bleibt leer). Der Vorlagen-Platzhalter `Lerngruppe eintragen` zählt als leer.
- **`Datum`** (optional): Füllt das Feld „Datum“ der Schülerkopfzeile vor (nur sichtbar mit `show_student_header: ja`) und erscheint im Erwartungshorizont. Freier Text wie `25.09.26` wird unverändert übernommen, ein ISO-Datum wie `2026-09-25` als `25.09.2026` angezeigt. Der Vorlagen-Platzhalter `Datum eintragen` zählt als leer.
- **`Sprache`** (optional): Sprache der Texte, die Blattwerk selbst ins Dokument schreibt (Schülerkopfzeile, "Aufgabe N", Punkte, "Lösung", Lösungs-Badge, Schuljahr, Seitenzahlen, Klausurteile, Bewertungstabelle, Lernhilfen-Verweise). Ohne Angabe gilt der Programm-Standard Deutsch. Erlaubt: `de`, `pt-BR` (Groß-/Kleinschreibung egal); ein unbekannter Wert ergibt die Warnung `FM013`, gerendert wird dann deutsch. Den Inhalt selbst übersetzt das Feld nicht. Deutsch bleiben Erwartungshorizont und Operatorentabelle (ihre Definitionen sind deutsche Fachdaten).

## 5. Blockreferenz

### `aidsplit`

Hilfsmittel-Trenner einer Klausur -- siehe Control-Marker `--hm`.

Keine Optionen.

### `arrowdiagram`

Pfeildiagramm für Relationen, Zuordnungen und Funktionen: `1 -> 2`. `3 -> _` zeigt ein Element ohne Pfeil, `_ -> 4` eines auf der rechten Seite. `%` am Zeilenanfang lässt den Pfeil im Arbeitsblatt weg.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `kind` | Enum | `function`, `relation` | ja | `relation` | `function` prüft, dass jedes Element links genau einen Pfeil hat. |
| `left` | Text | -- | nein | -- | Überschrift der linken Seite. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `right` | Text | -- | nein | -- | Überschrift der rechten Seite. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::arrowdiagram left=x right=y
1 -> 2
2 -> 4
% 3 -> 6
:::
```

### `causalloop`

Wirkungsgefüge: je Zeile eine Wirkung wie `Preis -> Nachfrage: -`. Hinter dem Doppelpunkt steht nur das Zeichen: `+` heißt „je mehr, desto mehr“, `-` (gesetzt als −) „je mehr, desto weniger“. Es steht an der Pfeilspitze; `%{-}` macht es zur Lücke, etwa als Weiterarbeit nach einem Mystery.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `layout` | Enum | `circle`, `layers` | ja | `circle` | `circle` (Standard) setzt die Begriffe auf einen Kreis, `layers` in Ebenen von oben nach unten. |
| `loops` | Bool | -- | ja | `False` | Markiert jede Rückkopplungsschleife in ihrer Mitte als „verstärkend (+)“ (gerade Zahl von −) oder „ausgleichend (−)“ (ungerade). Enthält die Schleife eine Lücke, ist auch die Marke eine. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::causalloop loops=true
Preis -> Nachfrage: -
Nachfrage -> Preis: +
Preis -> Angebot: %{+}
:::
```

### `chart`

Statistikdiagramme aus kurzen Datenzeilen. `%` am Zeilenanfang lässt einen Wert im Arbeitsblatt weg. Beim Boxplot sind die Quartile die Mediane der unteren und oberen Hälfte ohne den Median, die übliche Schulmethode. Beim Punktdiagramm rechnet Blattwerk arithmetisches Mittel, Median und die empirische Standardabweichung σ (Teiler n, wie `stDevPop` am GTR) selbst aus den Daten.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `axis_label_x` | Text | -- | nein | *(keiner)* | Titel der waagerechten Achse als Text; mit Leerzeichen in Anführungszeichen (`axis_label_x="Alter in Jahren"`). *Besonderheit bei `chart`:* Steht rechtsbündig unter dem Ende der Achse, ohne Angabe gibt es keinen Titel. Bei waagerechten Balken ist das die Zahlenachse. Nicht bei `type=pie` (`CH013`). |
| `axis_label_y` | Text | -- | nein | *(keiner)* | Titel der senkrechten Achse als Text; mit Leerzeichen in Anführungszeichen (`axis_label_y="Anzahl"`). *Besonderheit bei `chart`:* Steht oben über der linken Spalte, ohne Angabe gibt es keinen Titel. Bei waagerechten Balken beschriftet er die Kategorien. Nicht bei `type=pie` (`CH013`). |
| `gaps` | Enum | `none`, `values` | ja | `none` | `values` blendet nur die Zahlen aus, Balken und Sektoren bleiben stehen. |
| `measures` | Enum | `all`, `location`, `none`, `spread` | ja | `none` | Nur bei `type=dot`: `location` zeichnet die Lagemaße ein (arithmetisches Mittel x̄ gestrichelt, Median durchgezogen), `spread` die Streumaße (x̄ und σ als Pfeile von x̄ − σ bis x̄ + σ), `all` beides. Werte, die nicht aufgehen, stehen gerundet mit ≈. Mit `gaps=values` bleiben die Zahlen offen. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `orientation` | Enum | `horizontal`, `vertical` | ja | `vertical` | Nur bei `type=bar`: `vertical` stellt die Balken als Säulen auf, `horizontal` legt sie quer (Beschriftungen links, Zahlenachse unten), wie der GTR, wenn die Spalte an der senkrechten Achse hinzugefügt wird. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `type` | Enum | `bar`, `box`, `dot`, `histogram`, `pie`, `scatter` | ja | `bar` | `bar` (`Äpfel: 12`), `pie` (`Äpfel: 12`, Anteile werden berechnet), `box` (`8a: 3, 5, 7`, Rohdaten), `histogram` (`0-10: 4`), `scatter` (`1,5; 3`) oder `dot` (`schulweg: 5, 7, 7`, Rohdaten, gleiche Werte stapeln sich wie im Punktdiagramm des GTR). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::chart type=bar
Äpfel: 12
Birnen: 7
% Kirschen: 3
:::
```

### `checkgrid`

Kompakte Ankreuz-Tabelle. Der Blockinhalt ist YAML mit `columns:` (Liste der Spaltenüberschriften, z. B. `richtig`/`falsch`) und `rows:` (Liste aus `text`/`correct`, `correct` ist der 1-basierte Index der richtigen Spalte). Anders als `:::mc` mit `tf=true` stehen die Spaltenköpfe nur einmal, nicht pro Aussage wiederholt -- kompakter bei vielen Aussagen mit denselben Spalten.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `scoring` | Enum | `all_or_nothing`, `alles`, `je_kreuz`, `je_kreuz_mit_abzug`, `per_box`, `per_box_penalty` | ja | `per_box_penalty` | Nur in Klausuren (`.kbw`), an `:::mc` (auch mit `tf=true`) und `:::checkgrid`: wie der Korrektor (im Schulpilot) die Kreuze der Aufgabe wertet. `alles` (auch `all_or_nothing`): Punkte nur, wenn alle Kästchen stimmen. `je_kreuz` (auch `per_box`): Punkte je richtiges Kästchen. `je_kreuz_mit_abzug` (auch `per_box_penalty`), der Standard: ebenso, aber ein falsches Kreuz zieht ab. Wie viele Punkte ein Kästchen bringt, rechnet der Korrektor aus den Punkten der (Teil-)Aufgabe. Der Erwartungshorizont nennt die Wertung unter der Aufgabe. Fehler blockieren den Export: ein unbekannter Wert (`KL018`), eine Frage ohne richtige Antwort (`KL015`) und zwei Ankreuzblöcke derselben (Teil-)Aufgabe mit verschiedener Wertung (`KL017`). In `:::checkgrid` bleiben Zeilen ohne `correct:` ungewertet. Außerhalb einer Klausur wirkt `scoring` nicht (Hinweis `KL016`). Ergeben die Punkte geteilt durch die richtigen Kästchen keinen Wert im kleinsten Punkteschritt (Einstellungen → Bewertung, Standard 0,5), warnt `KL019`: 2 P auf 3 Kästchen wären 0,67 P je Kreuz, und solche Kreuze liest der Korrektor nicht. Gerundet wird nie. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann V) im Editor):

```markdown
:::checkgrid
columns:
  - "richtig"
  - "falsch"
rows:
  - text: "Die Erde ist eine Scheibe."
    correct: 2
  - text: "Wasser besteht aus H2O."
    correct: 1
:::
```

### `choicesplit`

Wahlteil-Trenner einer Klausur -- siehe Control-Marker `--w[k] Titel`.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `k` | Text | -- | nein | -- | Anzahl der zu bearbeitenden Wahlteile, als `[k]` direkt hinter `--w` am ersten Wahlteil eines Bereichs (z. B. `--w[1] Analysis`). |
| `title` | Text | -- | nein | -- | Überschreibt die automatisch erzeugte Standardbeschriftung des Blocks mit einem eigenen Text. |

### `classdiagram`

Klassendiagramm und Objektkarten in der Gestalt der zentralen Prüfungsaufgaben (Ergänzende Hinweise zur GO Informatik, S. 7). `klasse Name` beginnt eine Klasse, die eingerückten Zeilen darunter sind ihre Attribute und Operationen: `- id: Ganzzahl`, `+ getName(): Zeichenkette`, `c Person()` für Konstruktoren, `...` für nicht aufgeführte Mitglieder. Zeilen mit Klammern oder `c` zählen als Operationen. Beziehungen stehen in kurzen Zeilen: `Schueler -|> Person` für Vererbung (der Pfeil zeigt zur Oberklasse), `Person - Adresse` für eine Assoziation, auch `Person - Person`. `objekt p42 : Person` beginnt eine Objektkarte mit eingerückten Belegungen wie `id = 123`. Die Anordnung entsteht automatisch. Lücken: `%` nach der Einrückung blendet eine Zeile im Arbeitsblatt aus, der Platz bleibt erhalten; `%{…}` wirkt auf Teiltexte.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::classdiagram
klasse Person
    - name: Zeichenkette
    c Person()
    + getName(): Zeichenkette
klasse Schueler
    - jahrgang: Ganzzahl
Schueler -|> Person
:::
```

### `cloze`

Lückentext-Antwortfeld. `gap`/`gap_length` steuert den Lückenmodus/-länge, `words`/`words_multi` die Wortbank-Optionen, `layout` das Layout der Wortbank-Position. Eine Lücke darf eine Formel enthalten: `{{$\frac{6}{10}$}}`; geschweifte Klammern sind in einer Lücke nur innerhalb von `$…$` erlaubt. Eine eigene Zeile `~ Wort` ist ein Wortbank-Ablenker: Er erscheint nur gemischt in der Wortbank (`words=below` o. Ä.), nie im Text und nie in der Lösung; ohne Wortbank warnt `AN058`.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `gap` | Enum | `approx`, `equal`, `fixed`, `gleich`, `same`, `uniform` | nein | `approx` | Lückenlängen-Modus: `fixed`/`equal`/`same`/`uniform`/`gleich` erzwingt gleich lange Lücken, jeder andere Wert (Standard) berechnet die Lückenlänge approximativ aus der Wortlänge. |
| `gap_length` | Ganzzahl | -- | ja | `10` | Feste Lückenlänge in Zeichen bei `gap=fixed` (Standard `10`). |
| `layout` | Text | -- | nein | -- | Steuert ein Layout-Detail des Blocks -- die genaue Bedeutung ist blocktyp-abhängig, siehe Besonderheit unten. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `words` | Text | -- | nein | -- | Blocktyp-abhängige Bedeutung, siehe Besonderheit unten. *Besonderheit bei `cloze`:* Position der Wortbank relativ zum Lückentext -- nicht die Lückenwörter selbst (die stehen im Blockinhalt). `none` (Standard) zeigt keine Wortbank; `above`/`below`/`left`/`right` schalten sie ein und legen die Position fest. |
| `words_multi` | Bool | -- | ja | `True` | Erlaubt Mehrfachauswahl in der Wortbank (Standard: an). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann K) im Editor):

```markdown
:::cloze gap=fixed words=below
Text mit {{Lücke}} hier.
:::
```

### `columns`

Spaltenlayout für nebeneinander angeordnete Inhalte. `cols=2..6` (Standard 2) setzt die Spaltenzahl, `widths`/`ratio` die relativen Breiten, `gap=<css-länge>` den Spaltenabstand. Muss mit `:::nextcol` (Spaltenwechsel) und `:::endcolumns` (Ende) strukturiert werden.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `cols` | Ganzzahl | -- | ja | `2` | Anzahl Spalten des Rasters. Der genaue Standardwert und ob eine fehlende Angabe automatisch aus verfügbarer Breite berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). |
| `gap` | CSS-Länge | -- | ja | -- | Horizontaler Abstand zwischen den Spalten als CSS-Länge (z. B. `1cm`). |
| `ratio` | Text | -- | nein | -- | Alias von `widths` -- relative Spaltengewichte. |
| `widths` | Text | -- | nein | -- | Relative Breiten (Gewichte, z. B. `"2 1"`) oder feste CSS-Breiten für die Spalten/Elemente dieses Blocks. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann C) im Editor):

```markdown
:::columns cols=2 widths="1 1" :::

:::nextcol :::

:::endcolumns :::
```

### `conceptcartoon`

Concept Cartoon: Sprechblasen mit konkurrierenden Meinungen zu einer Aussage, um Fehlvorstellungen sichtbar zu machen. Je Zeile eine Person `Name: Meinung`; die Meinung steht in einer Blase über einer schlichten Figur, drei nebeneinander, höchstens sechs. `%` macht eine Meinung zur Lücke.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `own` | Bool | -- | ja | `False` | Ergänzt eine Figur „Ich“ mit leerer Blase „Und du?“ für die eigene Meinung. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `statement` | Text | -- | nein | -- | Die Ausgangssituation über den Blasen, z. B. `statement="Schwere Körper fallen schneller."`. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::conceptcartoon statement="Ein Schneemann schmilzt im Mantel schneller." own=true
Lea: Der Mantel wärmt ihn, also schmilzt er schneller.
Tim: Der Mantel hält die Wärme draußen.
Ali: Das macht keinen Unterschied.
:::
```

### `conceptmap`

Begriffsnetz (Concept Map): Begriffe in Kästen, verbunden durch beschriftete Linien, z. B. `Pflanze -> Sauerstoff: produziert` (Pfeil) oder `Sonne - Pflanze: Licht` (ohne Pfeil). Anders als die Mindmap darf jeder Begriff mit jedem verbunden sein. Eine Zeile mit nur einem Begriff setzt einen Kasten ohne Verbindung. `%{…}` macht eine Beschriftung zur Lücke, `%` am Zeilenanfang die ganze Zeile. Angeordnet wird in Ebenen von oben nach unten, der erste Begriff steht oben.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::conceptmap
Pflanze -> Sauerstoff: produziert
Pflanze -> Kohlenstoffdioxid: nimmt auf
Sonne -> Pflanze: %{liefert Energie}
:::
```

### `crossword`

Kreuzworträtsel-Antwortfeld. Der Inhalt ist eine YAML-Liste unter `words:` mit je `word`/`clue` (bzw. `lösung`/`hinweis`) pro Rätselwort; die Wörter werden automatisch so platziert, dass sie sich möglichst oft kreuzen. `maxw`/`maxh` begrenzen die Rastergröße (Standard: aus der Seitenbreite/-höhe abgeleitet), `prefill` gibt die Anzahl zufällig vorausgefüllter Buchstaben an, `position` steuert, ob die Hinweisliste links/rechts/unterhalb des Rasters steht (Standard `auto`). Optional `code` (ein frei gewähltes Lösungswort ohne eigenen Hinweis, das sich aus Buchstaben der platzierten Wörter zusammensetzen lassen muss) und `code_row=true` (das Codewort läuft als eigene Zeile, alle anderen Wörter kreuzen es senkrecht).

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `code` | Text | -- | nein | -- | Frei gewähltes Lösungscodewort ohne eigenen Hinweis in der Liste; muss sich aus Buchstaben der platzierten Rätselwörter zusammensetzen lassen. |
| `code_numbering` | Enum | `letters`, `none`, `numeric`, `symbols` | ja | `none` | Optionale Positionsmarkierung je Codewort-Zelle (die wievielte Stelle im Lösungswort), unabhängig vom Stil der Hinweis-Nummern wählbar: `none` (keine Markierung, Standard), `numeric`, `letters` oder `symbols` (siehe `code_symbol_set`). |
| `code_row` | Bool | -- | ja | `False` | Wenn aktiv, läuft `code` als eigene waagerechte Zeile, die alle anderen Wörter senkrecht kreuzen müssen (Standard: aus). |
| `code_symbol_set` | Enum | `animals`, `fruits`, `plants` | ja | `fruits` | Emoji-Thema für `code_numbering=symbols`: `fruits`, `animals` oder `plants` (Standard `fruits`); ohne Wirkung bei anderen `code_numbering`-Werten. |
| `maxh` | Ganzzahl | -- | ja | -- | Maximale Zeilenzahl des Rätselrasters (Standard: aus der Seitenhöhe abgeleitet). |
| `maxw` | Ganzzahl | -- | ja | -- | Maximale Spaltenzahl des Rätselrasters (Standard: aus der Seitenbreite abgeleitet). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `numbering` | Enum | `letters`, `numeric`, `symbols` | ja | `numeric` | Darstellungsstil der Hinweis-Nummern: `numeric` (1, 2, 3, ...), `letters` (A, B, C, ...) oder `symbols` (kindgerechte Emoji-Reihe, siehe `symbol_set`); Standard `numeric`. |
| `position` | Enum | `above`, `auto`, `below`, `left`, `right` | ja | `auto` | Position einer Sekundärliste (Hinweisliste, Wortbank o. Ä.) relativ zum Hauptinhalt: `left`/`links`, `right`/`rechts`, `above`/`oben`, `below`/`unten` oder `auto` (positioniert rechts, wenn genug Platz neben dem Hauptinhalt bleibt, sonst darunter). *Besonderheit bei `crossword`:* Standard `auto` -- rechts, wenn genug Platz neben dem Raster ist, sonst darunter. |
| `prefill` | Ganzzahl | -- | ja | `0` | Anzahl zufällig vorausgefüllter Buchstaben im Arbeitsblatt-Modus (Standard `0`). |
| `scale` | CSS-Länge | -- | ja | `0.72cm` | Zellgröße als CSS-Länge, z. B. `scale=0.4cm` oder `scale=6mm` (Standard variiert je Blocktyp, siehe Besonderheit unten). *Besonderheit bei `crossword`:* Standard `0.72cm`. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `symbol_set` | Enum | `animals`, `fruits`, `plants` | ja | `fruits` | Emoji-Thema für `numbering=symbols`: `fruits`, `animals` oder `plants` (Standard `fruits`); ohne Wirkung bei `numbering=numeric`/`letters`. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann X) im Editor):

```markdown
:::crossword maxw=15 maxh=15
words:
  - word: "SONNE"
    clue: "Scheint tagsüber am Himmel"
  - word: "MOND"
    clue: "Scheint nachts am Himmel"
  - word: "STERN"
    clue: "Funkelt nachts am Himmel"
:::
```

### `cycle`

Kreislauf mit einem Schritt pro Zeile, der erste oben, die übrigen im Uhrzeigersinn; der letzte Pfeil führt zurück zum ersten. `%` am Zeilenanfang blendet einen Schritt im Arbeitsblatt aus, `%{…}` nur einen Teil. Höchstens 12 Schritte.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `center` | Text | -- | nein | -- | Titel in der Mitte des Kreises, etwa `center="Wasserkreislauf"`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::cycle center="Wasserkreislauf"
Verdunstung
Kondensation
Niederschlag
% Versickerung
:::
```

### `dots`

Punktraster-Schreibfeld (z. B. für Übungen zur Feinmotorik/Schrift). `height` ist die Mindesthöhe; längerer Text vergrößert das Feld.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `fill` | Enum | `page` | ja | *(keiner)* | `fill=page` lässt das Schreibfeld bis zum Seitenende wachsen, wenn es das Letzte auf seiner Seite ist, z. B. für ein Abschlussfeld „Was möchtest du mir noch mitteilen?“. `height` bzw. `rows` bleibt die Mindesthöhe. Steht darunter noch etwas auf derselben Seite, bleibt das Feld so hoch wie angegeben. Passt es mit seiner Mindesthöhe nicht mehr auf die Seite, beginnt es auf der nächsten und füllt diese. Linien und Kästchen enden auf einer ganzen Linie bzw. Reihe. Wirkt im PDF (und damit in Vorschau und Bildexport), nicht im HTML-Export und nicht in Präsentationen. |
| `height` | CSS-Länge | -- | ja | `4cm` | Höhe des Antwortfelds als CSS-Länge mit Einheit (z. B. `4cm`, `2,5cm`, `120px`). Bei Schreibfeldern ist sie nur die Mindesthöhe: Braucht der Inhalt mehr Platz, wird das Feld größer. Der genaue Standardwert hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann D) im Editor):

```markdown
:::dots height=4cm

:::
```

### `endcolumns`

Schließt einen `:::columns`-Block ab. Keine eigenen Optionen.

Keine Optionen.

### `erdiagram`

ER-Diagramm in der Gestalt der zentralen Prüfungsaufgaben (GO Informatik, S. 8). `entität Name` beginnt eine Entität, die eingerückten Zeilen sind ihre Attribute; `__Name__` unterstreicht ein Schlüsselattribut. Beziehungen stehen in kurzen Zeilen wie beim Klassendiagramm: `Klasse 1 - gehoertZu - n Schueler`, eingerückte Zeilen darunter sind Attribute der Beziehung. Rekursive Beziehungen schreibt man `Schueler 1 - istPateVon - 1 Schueler`. Die Anordnung entsteht automatisch: kompakt und eher flach (passend für A4-Arbeitsblätter), ohne Kreuzungen, mit rechtwinkligen Linien, die an den Rautenecken enden. Mehrere Beziehungen zwischen denselben Entitäten stehen nebeneinander. Lange Namen brechen an Leerzeichen um. Gendergerechte Schreibweisen gehen in allen Namen: `Mitarbeiter*in`, `Mitarbeiter:in`, `Mitarbeiter_in`; Stern und Unterstrich mitten im Wort sind immer Zeichen, nie Formatierung. Lücken: `%` nach der Einrückung bei Attributen, `%{1}` bei Kardinalitäten.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::erdiagram
entität Klasse
    __Bezeichnung__
entität Schueler
    __Name__
Klasse 1 - gehoertZu - n Schueler
:::
```

### `evaluation`

Bewertungstabelle (selbstschließend: `:::evaluation:::`) mit den Zeilen Aufgaben, maximale Punkte und leeren Feldern für die erreichten Punkte, rechts die Summe. Nur in Arbeitsblättern und Klausuren. Aufgaben ohne Punkte erscheinen mit `–` (Warnung `EV001`), widersprüchliche mit `?`; die Summe wird nur ausgewiesen, wenn alle Punktzahlen bekannt sind.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `grade` | Bool | -- | ja | `False` | `true` ergänzt unter der Tabelle rechtsbündig leere Felder „Dies sind ___ %“ und „Note: ___“ (auch bei `parts=true` nur einmal). Gilt nur für diesen Block: Bei mehreren Bewertungstabellen bekommt jede mit `grade=true` ihre eigenen Felder. |
| `level` | Enum | `subtask`, `task` | ja | `task` | `task` (Standard): eine Spalte je Aufgabe; `subtask`: bei bepunkteten Teilaufgaben je Teilaufgabe eine Spalte (1a, 1b, ...). |
| `parts` | Bool | -- | ja | `False` | `true` teilt die Tabelle in Klausuren mit `--hm` in Teil A und Teil B (je mit Summe) und weist zusätzlich die Gesamtsumme aus. Ohne `--hm` ohne Wirkung. Mit Wahlteilen (`--w`) ist die Tabelle immer nach Teilen gruppiert ("Wahlteile: k aus n"), die Gesamtsumme zählt k Wahlteile. |
| `title` | Text | -- | nein | -- | Überschreibt die automatisch erzeugte Standardbeschriftung des Blocks mit einem eigenen Text. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::evaluation level=task:::
```

### `expectation`

Erwartungen mit Teilpunkten für den Erwartungshorizont -- nie im Aufgabenblatt und nie in der Lösung sichtbar. Gehört zur nächsten vorangehenden Aufgabe bzw. Teilaufgabe (nie über `--hm` hinweg); mit `target=task` bzw. `target=b` lässt er sich gezielt der Aufgabe bzw. Teilaufgabe b derselben Aufgabe zuordnen. Jede Erwartung endet mit ihrer Punktklammer am Zeilenende, z. B. `Ansatz aufgestellt (2P)` oder `(1,5P)`; danach beginnt die nächste. Eine Erwartung darf über mehrere Zeilen gehen; Klammern in Formeln, Kommentaren `%%…%%` und Codeblöcken zählen nie. Nummern sind freiwillig: Eine Zeile `1. …` beginnt eine neue Erwartung, und die Nummer steht im Erwartungshorizont in der Spalte „Nr.“ (z. B. für Lösungsschritte); ohne Nummer bleibt die Spalte leer. Sind alle Erwartungen einer Aufgabe annotiert, muss ihre Summe zur Punktzahl der Aufgabe passen (sonst Fehler `PK002`). Für alternative Lösungswege steht ein Buchstabe vor dem P: `(0,5aP)` gehört zu Weg A, `(1bP)` zu Weg B, Punkte ohne Buchstabe gelten für alle Wege. Erreichbar sind dann die gemeinsamen Punkte plus der beste Weg, und genau das muss die Punktzahl ergeben; im Erwartungshorizont steht „Weg A:“ vor dem Text. Die Buchstaben gelten je (Teil-)Aufgabe; zwei voneinander unabhängige Wahlmöglichkeiten gehören in zwei Teilaufgaben. Zählen dagegen mehrere Möglichkeiten zusammen („von diesen vier Begründungen brauchst du zwei“), steht statt des Buchstabens ein Höchstwert: `(1/2P)` ist eine Option mit 1 Punkt, alle Optionen zusammen bringen höchstens 2 Punkte. Erreichbar sind dann gemeinsame Punkte + bester Weg + Optionen bis zum Höchstwert; im Erwartungshorizont steht „Option:“ vor dem Text. Alle Optionen einer (Teil-)Aufgabe brauchen denselben Höchstwert (`SL019`), keine darf ihn allein übersteigen (`SL020`), zusammen müssen sie ihn erreichen (`SL021`); ergeben sie genau den Höchstwert, genügt `(xP)` (Hinweis `SL022`). Eine unlesbare Punktangabe wie `(0,5abP)` ist Fehler `SL018`. Ein Minuszeichen macht eine Erwartung zum Abzug je Fehler, z. B. `Je falsches Kreuz (−0,5P)` oder `(-1P)` (`-`, `−` und `–` gelten gleich): Abzüge zählen nicht zur Summe, gelten für die ganze (Teil-)Aufgabe (ein Weg-Buchstabe daran wird ignoriert, Hinweis `SL016`) und stehen im Erwartungshorizont als „Abzug je Fehler“ am Ende der Tabelle. Optional benennt ein Wort nach dem P, was für eine Leistung erwartet wird (Erwartungstyp, Name oder Kürzel): Ansatz (An), Anwendung (Aw), Antwortsatz (Sa), Fachsprache (Fs), Entscheidung (En), Ergebnis (Er), Beobachtung (Be), Begründung (Bg), Einheit/Größe (Ei), Darstellung (Da), Formales (Fo), Lernhilfe (Lh, nur als Abzug: „Abzug bei Nutzung der Lernhilfe“, sonst `SL023`) -- z. B. `(0,5P An)`, `(1aP Anwendung)`, `(−1P Bg)`. Der Erwartungshorizont zeigt dafür ein Symbol vor dem Text und eine Legende der verwendeten Typen. Ein unbekannter Typ ist eine Warnung (`SL017`). Was jeder Typ bedeutet, erklärt die Klausur-Anleitung im Abschnitt „Erwartungstypen“.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `target` | Text | -- | nein | -- | Ordnet die Erwartungen gezielt zu: `task` = die Aufgabe selbst, `a`/`b`/... = die so bezeichnete Teilaufgabe derselben Aufgabe. Ohne `target` gilt die nächste vorangehende (Teil-)Aufgabe. Ein ungültiges Ziel ist ein Fehler (`SL008`). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann J) im Editor):

```markdown
:::expectation
Erwartung hier… (1P)
:::
```

### `feedbacktarget`

Feedback-Zielscheibe: eine Zeile je Kriterium, jedes bekommt einen Sektor (das erste oben, dann im Uhrzeigersinn). Schüler:innen markieren je Sektor einen Punkt: Die Ringe sind von außen (1) nach innen nummeriert, die Mitte heißt „trifft voll zu“. `%` macht ein Kriterium zur Lücke.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `levels` | Text | -- | nein | -- | Namen der Stufen von außen nach innen, z. B. `levels="nie, selten, oft, immer"`; sie stehen als Legende unter der Scheibe. Ohne `steps` folgt die Ringzahl aus der Skala, mit `steps` muss sie passen. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `steps` | Ganzzahl | -- | ja | `4` | Anzahl der Stufen einer Skala (Standard und erlaubter Bereich je Blocktyp, siehe Besonderheit unten). *Besonderheit bei `feedbacktarget`:* Anzahl der Ringe, 2 bis 10. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::feedbacktarget steps=4
Ich habe mitgearbeitet.
Ich habe anderen geholfen.
Ich habe das Ziel erreicht.
:::
```

### `fishbone`

Fischgräten-Diagramm (Ishikawa): Die Wirkung steht im Kopf rechts, die Ursachen hängen an schrägen Gräten. Eine Zeile ohne Einrückung ist eine Kategorie, eingerückte Zeilen darunter sind ihre Ursachen; die Gräten stehen abwechselnd oben und unten. Eine Kategorie ohne Ursachen ist Schreibraum. `%` macht einen Eintrag zur Lücke.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `effect` | Text | -- | nein | -- | Die Wirkung im Kopf, z. B. `effect="Pflanze wächst schlecht"`; `effect="%{…}"` macht sie zur Lücke. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::fishbone effect="Pflanze wächst schlecht"
Licht
  zu dunkler Standort
Wasser
  % zu selten gegossen
Boden
Temperatur
:::
```

### `flowchart`

Flussdiagramm für logische Abläufe, mit genau derselben Syntax wie `structogram`: Derselbe Text lässt sich als beide Diagramme darstellen. Bedingungen und Schleifen werden zu Rauten, Anweisungen zu Rechtecken, dazu Start- und Endmarke. `signature=` ist hier freiwillig.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `signature` | Text | -- | nein | -- | Methodenkopf in GO-Notation `Bezeichnung(Parameter: Typ, ...): Rückgabetyp`, fett über dem Diagramm, z. B. `signature="minimum(a, b: Fließkommazahl): Fließkommazahl"`. Parameter ohne eigenen Typ gehören zur nächsten getypten Gruppe; ohne Rückgabewert entfällt `: Rückgabetyp`. Wird streng geprüft; fehlt die Option bei `structogram`, gibt es eine Warnung, bei `flowchart` ist sie freiwillig. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::flowchart
wenn x > 0
    rückgabe x
sonst
    % rückgabe 0
:::
```

### `fractions`

Brüche als Kreise oder Balken mit gefärbten Teilen, eine Zeile pro Bruch: `3/4`. `5/4` zeigt mehrere Ganze. `%` am Zeilenanfang lässt Färbung und Zahl im Arbeitsblatt offen.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `filled` | Bool | -- | ja | `True` | `false` lässt alle Teile leer, zum Selbstausmalen. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `shape` | Enum | `bar`, `circle` | ja | `circle` | Form: `circle` oder `bar`. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::fractions shape=circle
3/4
% 2/3
:::
```

### `framebreak`

Erzeugt im Präsentationsmodus einen neuen Frame mit dem bisherigen plus neuem Inhalt -- siehe Control-Marker `-+`.

Keine Optionen.

### `frayer`

Frayer-Modell zum Klären eines Begriffs: Der Begriff steht in der Mitte, darum vier Felder. Je Zeile ein Eintrag mit Feld vorn: `definition: …`, `eigenschaften: …`, `beispiele: …`, `gegenbeispiele: …` (Einzahl geht auch). Felder ohne Eintrag sind Schreibraum, `%` am Zeilenanfang macht einen Eintrag zur Lücke.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `height` | CSS-Länge | -- | ja | `3.5cm` | Höhe des Antwortfelds als CSS-Länge mit Einheit (z. B. `4cm`, `2,5cm`, `120px`). Bei Schreibfeldern ist sie nur die Mindesthöhe: Braucht der Inhalt mehr Platz, wird das Feld größer. Der genaue Standardwert hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). *Besonderheit bei `frayer`:* Mindesthöhe jedes Felds, z. B. `height=5cm`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `term` | Text | -- | nein | -- | Der Begriff in der Mitte, etwa `term="Primzahl"`; `term="%{Primzahl}"` macht ihn zur Lücke (Begriff erraten). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::frayer term="Primzahl"
definition: hat genau zwei Teiler
eigenschaften: größer als 1
beispiele: 2, 3, 5, 7
% gegenbeispiele: 1, 4, 9
:::
```

### `gantt`

Projektplan: je Zeile eine Aufgabe als Balken über die Zeit, z. B. `Recherche: 2.11. - 9.11.`; ein einzelnes Datum (`Abgabe: 20.11.`) ist ein Meilenstein. Oben stehen die Montage, bei mehr als vier Monaten die Monatsersten. Ohne Jahreszahl erkennt Blattwerk den Jahreswechsel: Ein Datum mehr als ein halbes Jahr vor dem ersten gehört ins Folgejahr. `%` am Zeilenanfang lässt den Balken im Arbeitsblatt weg, die Schüler:innen tragen den Zeitraum selbst ein.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |
| `year` | Ganzzahl | -- | ja | -- | Jahr für Daten ohne Jahreszahl, z. B. `year=2027` (Standard: das laufende Jahr). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::gantt
Recherche: 2.11. - 9.11.
Plakat gestalten: 10.11. - 18.11.
% Probevortrag: 19.11. - 20.11.
Präsentation: 23.11.
:::
```

### `geometry`

Koordinatensystem für Punkte, Polylinien, Strecken, Vielecke, Kreise/Bögen und Funktionsgraphen (siehe Geometry-Abschnitt unten für die YAML-Payload-Struktur). `width`/`height` setzen die Größe in Rastereinheiten. `axis=true` aktiviert echte Achsen mit `origin`/`step_x`/`step_y` zur Umrechnung mathematischer Koordinaten in Rasterzellen -- `axis=true` OHNE gültiges `origin` ist ein Fehler (`OP005`) und lässt den gesamten Payload unsichtbar, statt still auf Rasterkoordinaten zurückzufallen; `axis_label_x`/`axis_label_y` beschriften die Achsen (Standard `x`/`y`). Objekte werden in genau der Reihenfolge übereinander gezeichnet, in der ihre Abschnitte (`points`, `pairs`, ...) im YAML-Payload stehen -- die Achse liegt dabei immer ganz unten, alle Beschriftungen immer ganz oben. Um die Fläche liegt ein Randbereich (`margin`, Standard ½ Zelle je Seite), in dem Hintergrund, Achsen und Objekte weiterlaufen, aber keine Ticks mehr stehen; einen Rahmen gibt es nur mit `frame=true`. Freier Lösungstext (`solution:`) steht über dem Koordinatensystem, dessen Größe dadurch unverändert bleibt.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `axis` | Bool | -- | ja | `False` | Aktiviert ein mathematisches Koordinatensystem mit x-/y-Achse, Tick-Marks und Achsenbeschriftung (Standard: aus, dann gelten reine Rasterkoordinaten mit Ursprung unten links, `(0, 0)` = linke untere Ecke). **Wichtig:** `axis=true` OHNE gültiges `origin` ist ein Fehler (`OP005`) -- der gesamte Geometry-Payload des Blocks (alle Sektionen) wird dann gar nicht gerendert, kein stiller Rückfall auf Rasterkoordinaten. `origin` bei `axis=true` immer korrekt setzen. |
| `axis_label_x` | Text | -- | nein | `x` | Titel der waagerechten Achse als Text; mit Leerzeichen in Anführungszeichen (`axis_label_x="Alter in Jahren"`). *Besonderheit bei `geometry`:* Standard `x`, nur wirksam bei aktivem Achsenmodus (siehe `axis`). |
| `axis_label_y` | Text | -- | nein | `y` | Titel der senkrechten Achse als Text; mit Leerzeichen in Anführungszeichen (`axis_label_y="Anzahl"`). *Besonderheit bei `geometry`:* Standard `y`, nur wirksam bei aktivem Achsenmodus (siehe `axis`). |
| `background` | Enum | `dots`, `lines`, `none` | ja | `none` | Hintergrund des Koordinatensystems: `none` (Standard, leere Fläche), `lines` (Karo-Raster, identisch zu `:::grid`) oder `dots` (Punktraster an jedem Gitter-Schnittpunkt -- klassische "Konstruktionspapier"-Optik). |
| `frame` | Bool | -- | ja | `False` | Zeichnet einen Rahmen um den Block (Standard: ohne Rahmen); die Box ist mit und ohne Rahmen gleich groß. *Besonderheit bei `geometry`:* Bei `:::geometry` umschließt der Rahmen auch den Randbereich (`margin`). |
| `height` | Ganzzahl | -- | ja | `5` | Höhe des Koordinatensystems in Rastereinheiten (Standard `5`). |
| `labels` | Enum | `auto`, `fixed` | ja | `auto` | `auto` (Standard): Beschriftungen suchen sich automatisch einen Platz, an dem sie keinen Punkt, keine Linie und keine andere Beschriftung überdecken -- eine Beschriftung, die schon frei steht, bleibt an ihrer gewohnten Stelle. Findet eine Beschriftung keinen freien Platz, gibt es die Warnung `AN019`. `fixed`: alle Beschriftungen an der festen Standardposition (früheres Verhalten). |
| `line` | Enum | `dashed`, `solid` | ja | `solid` | Linienstil des Rasterhintergrunds: `solid` (Standard) oder `dashed`. Nur bei `:::grid`/`:::geometry` vorhanden -- nicht zu verwechseln mit dem gleichnamigen `line`-Feld von `pairs`/`functions` in der Geometry-YAML-Payload (dort eigene, unabhängige Einstellung pro Strecke bzw. Graph). |
| `margin` | Zahl | -- | nein | `0.5` | Randbereich um die Fläche in Zellen je Seite, Zahl von `0` bis unter `1` (Standard `0.5`): `height=13` ist mit Standardrand also 14 Zellen hoch. Hintergrund, Achsen, Funktionsgraphen und Punkte laufen dort weiter, Ticks und Tick-Zahlen nicht; die Pfeilspitzen sitzen am Ende des Randbereichs. Der Randbereich zählt nicht zur Fläche -- ein Punkt dort wird gezeichnet, aber als `AN040` gemeldet. `margin=0` endet wie früher genau an der Fläche. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `origin` | Text | -- | nein | -- | Ursprung des Koordinatensystems im Raster, Format `"spalte,zeile"`, gezählt von der **linken unteren Ecke** aus (`"0,0"` = unten links, die Zeile zählt nach oben; z. B. `"10,5"` bei `width=20 height=10` = Mitte). **Pflicht, sobald `axis=true` gesetzt ist** -- fehlt `origin` oder ist es ungültig, wird das als Fehler gemeldet (`OP005`) und der gesamte Block bleibt ungerendert, siehe Besonderheit bei `axis`. |
| `scale` | CSS-Länge | -- | ja | `0.5cm` | Zellgröße als CSS-Länge, z. B. `scale=0.4cm` oder `scale=6mm` (Standard variiert je Blocktyp, siehe Besonderheit unten). *Besonderheit bei `geometry`:* Standard `0.5cm`. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `step_x` | Zahl | -- | nein | `1.0` | Skalierung zwischen mathematischer x-Koordinate und Rasterzellen (Standard `1`), nur bei `axis=true`. |
| `step_y` | Zahl | -- | nein | `1.0` | Skalierung zwischen mathematischer y-Koordinate und Rasterzellen (Standard `1`), nur bei `axis=true`. |
| `unit` | Text | -- | nein | -- | Einheit der Maße, die eine Konstruktion mit `label==` bzw. `label=?` hinschreibt (z. B. `unit=cm`: `3,5 cm`, Flächen `12 cm²`; Winkel immer in Grad). Ohne Angabe stehen die Zahlen ohne Einheit. Damit Zahl und gezeichnete Länge übereinstimmen, passt `scale` dazu (`unit=cm` mit `scale=1cm`). |
| `width` | Ganzzahl | -- | ja | `20` | Breite des Koordinatensystems in Rastereinheiten (Standard `20`) -- eigene, von `:::grid`s gleichnamiger, ggf. automatisch aus der Druckbreite berechneter `cols`-Option entkoppelte Option; bei `:::geometry` ist die Größe immer explizit oder Standard, nie automatisch. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann E) im Editor):

```markdown
:::geometry scale=0.5cm width=20 height=10 axis=true origin="10,5"
points:
  - {x: 0, y: 0, label: "A", show: "&"}
:::
```

### `graph`

Graph oder Baum aus kurzen Zeilen, zum Beispiel für Graphalgorithmen: `A - B: 5` ist eine ungerichtete Kante mit Gewicht, `A -> B: 5` eine gerichtete, `A` allein ein einzelner Knoten. Die Anordnung entsteht automatisch, ein Baum wird als Baum gezeichnet. Lücken: `%{5}` beim Gewicht.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `binary` | Bool | -- | ja | `False` | Liest die Kanten als Binärbaum: Die Kinder gelten in Zeilenreihenfolge als links und rechts, ein einzelnes Kind ist das linke, `8 - _` lässt das linke Kind frei. |
| `layout` | Enum | `auto`, `circle`, `tree` | ja | `auto` | Anordnung: `auto` (Baum als Baum, sonst frei), `tree` oder `circle`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::graph
A - B: 5
B - C: 2
A - C: %{7}
:::
```

### `grid`

Kästchen-/Schreibfeld mit einem Textraster. `rows`/`cols` setzen die Rastergröße (ohne `cols` wird die Spaltenzahl automatisch aus verfügbarer Breite und `scale` berechnet), `scale=<css-länge>` die Zellgröße (Standard `0.5cm`). `rows` ist eine Mindestanzahl: Braucht der Text mehr Platz, wächst das Raster um ganze Kästchenreihen. `line=solid|dashed` steuert den Linienstil des Rasters. Marker-/Inline-Text wird wie bei `lines` nach Arbeitsblatt/Lösung gefiltert.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `cols` | Ganzzahl | -- | ja | -- | Anzahl Spalten des Rasters. Der genaue Standardwert und ob eine fehlende Angabe automatisch aus verfügbarer Breite berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). |
| `fill` | Enum | `page` | ja | *(keiner)* | `fill=page` lässt das Schreibfeld bis zum Seitenende wachsen, wenn es das Letzte auf seiner Seite ist, z. B. für ein Abschlussfeld „Was möchtest du mir noch mitteilen?“. `height` bzw. `rows` bleibt die Mindesthöhe. Steht darunter noch etwas auf derselben Seite, bleibt das Feld so hoch wie angegeben. Passt es mit seiner Mindesthöhe nicht mehr auf die Seite, beginnt es auf der nächsten und füllt diese. Linien und Kästchen enden auf einer ganzen Linie bzw. Reihe. Wirkt im PDF (und damit in Vorschau und Bildexport), nicht im HTML-Export und nicht in Präsentationen. |
| `line` | Enum | `dashed`, `solid` | ja | `solid` | Linienstil des Rasterhintergrunds: `solid` (Standard) oder `dashed`. Nur bei `:::grid`/`:::geometry` vorhanden -- nicht zu verwechseln mit dem gleichnamigen `line`-Feld von `pairs`/`functions` in der Geometry-YAML-Payload (dort eigene, unabhängige Einstellung pro Strecke bzw. Graph). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `rows` | Ganzzahl | -- | ja | `5` | Anzahl Zeilen des Rasters/der Linien. Der genaue Standardwert und ob eine fehlende Angabe automatisch berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). |
| `scale` | CSS-Länge | -- | ja | `0.5cm` | Zellgröße als CSS-Länge, z. B. `scale=0.4cm` oder `scale=6mm` (Standard variiert je Blocktyp, siehe Besonderheit unten). *Besonderheit bei `grid`:* Standard `0.5cm`. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann G) im Editor):

```markdown
:::grid scale=0.5cm

:::
```

### `help`

Separate Hilfekarte: Im Arbeitsblatt steht an der vorangehenden (Teil-)Aufgabe nur der Verweis „→ Lernhilfe A“; die Karte selbst erscheint im Lernhilfen-Fenster bzw. dessen Export oder -- über „Lernhilfen“ in der Vorschau bzw. „Lernhilfen mit exportieren“ im Exportdialog -- hinter den Arbeitsblattseiten (alle auf einer Seite oder jede auf einer eigenen Seite in DIN A6/A5/A4). `level` (1-99) gruppiert Hilfen nach Schwierigkeitsstufe, `tag` beeinflusst die automatische Beschriftung (z. B. `1A`, `1B`), `title` überschreibt den Standardtitel "Hilfe". In Klausuren braucht die zugehörige Lösung einen Lernhilfe-Abzug `(−1P Lh)` (`KL013`). In Präsentationen sind Lernhilfen veraltet (Warnung `BL012`) -- sie werden noch dargestellt, sollten aber als normaler Folieninhalt umgesetzt werden. Kanonischer Blockname;

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `level` | Ganzzahl | -- | ja | -- | Schwierigkeitsstufe der Hilfekarte (1-99) -- rein organisatorisch, ohne Einfluss auf Sichtbarkeit oder Reihenfolge. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `tag` | Text | -- | nein | -- | Beeinflusst die automatische Beschriftung mehrerer Hilfekarten zum selben Bezugspunkt (z. B. `tag=1` erzeugt `1A`, `1B`, ...; ein einzelner Buchstabe erzeugt `1<tag>`, `2<tag>`, ...). |
| `title` | Text | -- | nein | -- | Überschreibt die automatisch erzeugte Standardbeschriftung des Blocks mit einem eigenen Text. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann H) im Editor):

```markdown
:::help title="Hilfe" level=1
Hilfetext hier…
:::
```

### `hierarchy`

Hierarchie von oben nach unten für Organigramme, Stammbäume und Taxonomien: eine Zeile je Kasten, Einrückung macht ihn zum Kind der Zeile darüber, genau eine Zeile steht ganz links. `Anna + Bernd` setzt ein Paar, die Kinder hängen an seiner Verbindungslinie. `%` macht einen Kasten zur Lücke. Jeder Kasten hat genau einen Elternkasten; wer aus zwei gezeichneten Familien stammt, lässt sich nicht doppelt verbinden.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::hierarchy
Schulleitung
  Stufenleitung 5-7
    Klassenleitungen
  Stufenleitung 8-10
    % Klassenleitungen
:::
```

### `info`

Hinweisbox mit `type=default|warning|note` für unterschiedliche Hervorhebungsstile.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `type` | Enum | `default`, `note`, `warning` | ja | `default` | Hervorhebungsstil der Hinweisbox: `default` (Standard), `warning` oder `note`. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann F) im Editor):

```markdown
:::info type=note
Hinweis hier…
:::
```

### `learningladder`

Lernleiter: eine Zeile je Stufe, die erste ist die einfachste und steht unten, die Stufen steigen nach rechts oben an. Jede Stufe hat ein Kästchen zum Abhaken. Schreibweise wie bei `:::selfcheck`: eingerückte Folgezeilen sind eine Erklärung, `-> id1, id2` am Zeilenende verweist auf Aufgaben mit `id=`; Blattwerk setzt deren Nummern ein, sie bleiben beim Umsortieren richtig.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `goal` | Text | -- | nein | -- | Ziel über der obersten Stufe, z. B. `goal="Ich kann Brüche addieren."`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::learningladder goal="Ich kann Brüche addieren."
- Ich kann Brüche erweitern.
- Ich addiere gleichnamige Brüche.
- Ich addiere ungleichnamige Brüche.
:::
```

### `learningmap`

Lernlandkarte: eine Zeile je Thema in der Reihenfolge der Einheit. Die Themen liegen als Stationen auf einem Weg, der Zeile für Zeile schlangenförmig läuft; jede Station ist ein Kreis zum Abhaken, die letzte ist als Ziel doppelt umrandet. Eine eingerückte Zeile ist ein Abzweig (Zusatz- oder Wahlthema) unter der Station davor. `%` macht ein Thema zur Lücke.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `per_row` | Ganzzahl | -- | ja | `4` | Stationen nebeneinander, 2 bis 6. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::learningmap per_row=4
Zahlen ordnen
Addieren
  Knobelaufgaben
Subtrahieren
Test
:::
```

### `lines`

Textbasiertes Antwortfeld mit Linien zum Beschriften. `rows=<n>` setzt die Mindestanzahl sichtbarer Linien (Standard 3); braucht der Inhalt mehr Platz (weitere Zeilen oder ein langer Satz, der umbricht), kommen ganze Linien hinzu, statt dass Text überläuft. `height=<css-länge>` steuert die Linienhöhe. Markdown ist im Inhalt erlaubt; `§`/`%`/`&`-Zeilenmarker (bzw. `§{...}`/`%{...}`/`&{...}` inline) steuern, ob eine Zeile nur im Arbeitsblatt, nur in der Lösung oder in beiden erscheint.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `fill` | Enum | `page` | ja | *(keiner)* | `fill=page` lässt das Schreibfeld bis zum Seitenende wachsen, wenn es das Letzte auf seiner Seite ist, z. B. für ein Abschlussfeld „Was möchtest du mir noch mitteilen?“. `height` bzw. `rows` bleibt die Mindesthöhe. Steht darunter noch etwas auf derselben Seite, bleibt das Feld so hoch wie angegeben. Passt es mit seiner Mindesthöhe nicht mehr auf die Seite, beginnt es auf der nächsten und füllt diese. Linien und Kästchen enden auf einer ganzen Linie bzw. Reihe. Wirkt im PDF (und damit in Vorschau und Bildexport), nicht im HTML-Export und nicht in Präsentationen. |
| `height` | CSS-Länge | -- | ja | -- | Höhe des Antwortfelds als CSS-Länge mit Einheit (z. B. `4cm`, `2,5cm`, `120px`). Bei Schreibfeldern ist sie nur die Mindesthöhe: Braucht der Inhalt mehr Platz, wird das Feld größer. Der genaue Standardwert hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `rows` | Ganzzahl | -- | ja | `3` | Anzahl Zeilen des Rasters/der Linien. Der genaue Standardwert und ob eine fehlende Angabe automatisch berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann L) im Editor):

```markdown
:::lines rows=3

:::
```

### `logicgates`

Logikschaltung aus einer Formel wie `Q = (A und B) oder nicht C`, mit `und`, `oder`, `xoder`, `nand`, `nor` und `nicht`. Kommt eine Variable mehrfach vor, erscheint sie je Vorkommen als eigener Eingang.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `gaps` | Bool | -- | ja | `False` | Lässt die Ergebnisspalte der Wahrheitstabelle im Arbeitsblatt offen. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `norm` | Enum | `ansi`, `iec` | ja | `iec` | Symbole: `iec` (rechteckig, Standard) oder `ansi` (geschwungen). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `truthtable` | Bool | -- | ja | `False` | Ergänzt die aus der Formel berechnete Wahrheitstabelle. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::logicgates truthtable=true
Q = (A und B) oder nicht C
:::
```

### `longdivision`

Schriftliche Division im Rechenkästchen-Raster (ein Kästchen = 5 mm): eine Zeile pro Aufgabe, `433 : 4` (auch `/` oder `÷`). Blattwerk rechnet das ganze Schema selbst: Start mit der kürzesten Ziffernfolge, in die der Divisor passt, Produkte mit Minus, Differenzen, heruntergeholte Ziffern, Zwischennullen. Der Dividend darf ein Komma haben, der Divisor nicht (Komma vorher verschieben). `= 108 R 1` hinter der Aufgabe wird geprüft. Einzelne Ziffern der Aufgabe als Lücke mit `%{…}` (`4%{3}2 : 4`), `%` am Zeilenanfang zeigt die ganze Rechnung erst in der Lösung. Die Schreibweise bleibt auch bei `Sprache: pt-BR` deutsch.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `arrows` | Bool | -- | ja | `False` | `true` zeichnet senkrechte Pfeile, die zeigen, wohin eine Ziffer wirkt. *Besonderheit bei `longdivision`:* Beim Herunterholen: von der Ziffer zu ihrem neuen Platz. |
| `colors` | Bool | -- | ja | `False` | `true` tönt zusammengehörige Kästchen in einer eigenen Farbe, im Schwarz-Weiß-Profil in Grautönen. *Besonderheit bei `longdivision`:* Je Runde: Ergebnisziffer, Produkt und Differenz. |
| `cols` | Ganzzahl | -- | ja | -- | Anzahl Spalten des Rasters. Der genaue Standardwert und ob eine fehlende Angabe automatisch aus verfügbarer Breite berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). *Besonderheit bei `longdivision`:* Aufgaben je Zeile; ohne Angabe so viele, wie in die Druckbreite passen. |
| `comma` | Enum | `gap`, `show` | ja | `show` | `gap` lässt das Komma im Ergebnis immer offen (ohne Rahmen), `show` zeigt es immer. |
| `count` | Ganzzahl | -- | ja | `3` | Wie viele Ziffern `gaps=digits` je Aufgabe ausblendet. |
| `gaps` | Enum | `all`, `digits`, `none`, `result`, `steps` | ja | `none` | Was im Arbeitsblatt fehlt: `result` das Ergebnis, `steps` die Zwischenrechnung, `all` beides (das Kästchenfeld ist dann für alle Aufgaben gleich groß), `digits` einzelne Ziffern aus Zwischenrechnung und Ergebnis (umrandet). Bei `steps`/`all` fehlen auch Striche, Farben und Pfeile. *Besonderheit bei `longdivision`:* Bei `steps`/`all` fehlen auch die gedachten Nullen. |
| `grid` | Bool | -- | ja | `True` | `false` lässt das Kästchenraster weg. |
| `labels` | Enum | `letters`, `none`, `numbers` | ja | `none` | `numbers` beschriftet die Zeilen bzw. Aufgaben mit 1), 2) …, `letters` mit a), b) …, `none` gar nicht. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `places` | Ganzzahl | -- | ja | `3` | Höchstens so viele Nachkommastellen bei `result=decimal`; geht es dann nicht auf, endet das Ergebnis mit `…`. |
| `result` | Enum | `decimal`, `remainder` | ja | `remainder` | `remainder` schreibt den Rest als `R 1`, `decimal` rechnet mit Komma weiter: grau gedachte Nullen im Dividenden, aus denen je eine Null heruntergeholt wird. |
| `seed` | Ganzzahl | -- | ja | `0` | Andere Zahl, andere Auswahl der Ziffern bei `gaps=digits` (gleiche Zahl, gleiche Auswahl). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::longdivision result=decimal gaps=digits
433 : 4
% 756 : 8
:::
```

### `longmultiplication`

Schriftliche Multiplikation im Rechenkästchen-Raster (ein Kästchen = 5 mm): eine Zeile pro Aufgabe, `234 · 12` (auch `*`, `x` oder `×`). Blattwerk rechnet das ganze Schema selbst: ein Teilprodukt je Ziffer des zweiten Faktors, von der höchsten an, jedes endet unter seiner Ziffer; eine Null bekommt eine volle Nullzeile. Unter dem Strich steht die Summe. Ist der zweite Faktor einstellig, steht das Ergebnis direkt unter dem Strich. Beide Faktoren dürfen ein Komma haben; das Ergebnis bekommt so viele Nachkommastellen wie beide zusammen. `= 2808` hinter der Aufgabe wird geprüft, `%{…}` und `%` wie bei `longdivision`. Überträge zeichnet Blattwerk nicht.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `arrows` | Bool | -- | ja | `False` | `true` zeichnet senkrechte Pfeile, die zeigen, wohin eine Ziffer wirkt. *Besonderheit bei `longmultiplication`:* Von jeder Ziffer des zweiten Faktors zum Ende ihres Teilprodukts; dafür rückt die Rechnung eine Zeile unter die Aufgabe. |
| `colors` | Bool | -- | ja | `False` | `true` tönt zusammengehörige Kästchen in einer eigenen Farbe, im Schwarz-Weiß-Profil in Grautönen. *Besonderheit bei `longmultiplication`:* Je Ziffer des zweiten Faktors: die Ziffer und ihr Teilprodukt. |
| `cols` | Ganzzahl | -- | ja | -- | Anzahl Spalten des Rasters. Der genaue Standardwert und ob eine fehlende Angabe automatisch aus verfügbarer Breite berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). *Besonderheit bei `longmultiplication`:* Aufgaben je Zeile; ohne Angabe so viele, wie in die Druckbreite passen. |
| `comma` | Enum | `gap`, `show` | ja | `show` | `gap` lässt das Komma im Ergebnis immer offen (ohne Rahmen), `show` zeigt es immer. |
| `count` | Ganzzahl | -- | ja | `3` | Wie viele Ziffern `gaps=digits` je Aufgabe ausblendet. |
| `gaps` | Enum | `all`, `digits`, `none`, `result`, `steps` | ja | `none` | Was im Arbeitsblatt fehlt: `result` das Ergebnis, `steps` die Zwischenrechnung, `all` beides (das Kästchenfeld ist dann für alle Aufgaben gleich groß), `digits` einzelne Ziffern aus Zwischenrechnung und Ergebnis (umrandet). Bei `steps`/`all` fehlen auch Striche, Farben und Pfeile. |
| `grid` | Bool | -- | ja | `True` | `false` lässt das Kästchenraster weg. |
| `labels` | Enum | `letters`, `none`, `numbers` | ja | `none` | `numbers` beschriftet die Zeilen bzw. Aufgaben mit 1), 2) …, `letters` mit a), b) …, `none` gar nicht. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `seed` | Ganzzahl | -- | ja | `0` | Andere Zahl, andere Auswahl der Ziffern bei `gaps=digits` (gleiche Zahl, gleiche Auswahl). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::longmultiplication gaps=digits
234 · 12
% 4,5 · 0,3
:::
```

### `matching`

Zuordnungs-Antwortfeld (YAML-only) mit zwei Seiten (`left`/`right` oder `top`/`bottom`, je nach `layout`/`orientation`) und den Verbindungen in `matches`. `worksheet_matches` zeigt optional Beispielverbindungen bereits im Arbeitsblatt. `height_mode=content|uniform`, `lane_align` und `show_guides` steuern das Layout; ein Seiten-Verhältnis von genau einem Element (1↔N) löst die Warnung `MA001` aus. Ein Eintrag mit `~ ` davor (`"~ Einhorn"`) ist ein Ablenker ohne Partner: Er erscheint ohne `~`, und die Warnung `AN029` entfällt; steht er doch in einer Verbindung, ist das ein Fehler (`AN057`).

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `center` | nein | `center` | Bei `matching` deutlich enger als die generische `align`-Option: einziger unterstützter Wert ist `center` (Standard) -- zentriert Inhalte in den Zuordnungs-Blöcken horizontal und vertikal. Andere Werte werden aktuell nicht geprüft. |
| `bottom` | Text | -- | nein | -- | Untere-Seite-Einträge bei vertikalem Layout, `|`-getrennt. |
| `height_mode` | Enum | `content`, `uniform` | nein | `content` | `content` (Standard) richtet jeden Block nach eigenem Inhalt aus; `uniform` macht alle Blöcke gleich hoch. |
| `lane_align` | Enum | `center`, `end`, `start` | nein | `center` | Richtet beide Seiten entlang ihrer gemeinsamen Mittelachse aus: `start`, `center` (Standard) oder `end`. |
| `layout` | Text | -- | nein | -- | Steuert ein Layout-Detail des Blocks -- die genaue Bedeutung ist blocktyp-abhängig, siehe Besonderheit unten. *Besonderheit bei `matching`:* Legt fest, ob die beiden Seiten horizontal (`left`/`right`) oder vertikal (`top`/`bottom`) angeordnet werden. |
| `left` | Text | -- | nein | -- | Überschrift der linken Seite. *Besonderheit bei `matching`:* Linke-Seite-Einträge bei horizontalem Layout, `|`-getrennt. |
| `links` | Text | -- | nein | -- | Alias von `left`. |
| `matches` | Text | -- | nein | -- | Definiert die korrekten Verbindungen zwischen beiden Seiten. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `orientation` | Text | -- | nein | -- | Alias von `layout`. |
| `right` | Text | -- | nein | -- | Überschrift der rechten Seite. *Besonderheit bei `matching`:* Rechte-Seite-Einträge bei horizontalem Layout, `|`-getrennt. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `show_guides` | Bool | -- | ja | `False` | Blendet gestrichelte Platzhalterblöcke und Canvas-Rand ein (Standard: aus). |
| `top` | Text | -- | nein | -- | Obere-Seite-Einträge bei vertikalem Layout, `|`-getrennt. |
| `worksheet_matches` | Text | -- | nein | -- | Zeigt zusätzlich Beispielverbindungen bereits im Arbeitsblatt (nicht nur in der Lösung). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann Z) im Editor):

```markdown
:::matching layout=horizontal height_mode=uniform lane_align=center show_guides=false
left:
  - "Begriff A"
  - "Begriff B"
right:
  - "Erklärung A"
  - "Erklärung B"
matches:
  - "1-1"
  - "2-2"
:::
```

### `material`

Kontext- und Erklärmaterial, das vor einer Aufgabe eingeblendet wird. Optionale `title` beschriftet die Box.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `title` | Text | -- | nein | -- | Überschreibt die automatisch erzeugte Standardbeschriftung des Blocks mit einem eigenen Text. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann M) im Editor):

```markdown
:::material title="Titel"
Inhalt hier…
:::
```

### `mc`

Multiple-Choice-/Wahr-Falsch-Antwortfeld. **Primärer Weg:** die Antwortmöglichkeiten stehen als Markdown-Checkbox-Liste im Blockinhalt (`- [x] Richtige Antwort`, `- [ ] Falsche Antwort`) -- siehe Beispiel unten. `tf`/`true_false` schaltet auf Wahr-Falsch-Layout um, `inline` und `widths` steuern das Layout. Die Header-Optionen `options=`/`correct=` sind ein **Fallback**, der nur greift, wenn der Blockinhalt keine Checkbox-Liste enthält (siehe deren Erklärungen unten) -- für neue Dokumente die Checkbox-Liste bevorzugen.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `correct` | Text | -- | nein | -- | **Nur relevant im Fallback-Modus** (kein `- [x]`/`- [ ]` im Blockinhalt): 1-basierter Index bzw. `|`-getrennte Indexliste der richtigen Antwortoption(en) aus `options=`. Im Wahr-Falsch-Modus (`tf`) stattdessen einfach `true`/`false` (welche Seite richtig ist). |
| `inline` | Bool | -- | ja | `False` | Schaltet auf ein kompaktes, horizontal fließendes Layout der Antwortoptionen um (Standard: aus). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `options` | Text | -- | nein | -- | **Nur relevant im Fallback-Modus** (kein `- [x]`/`- [ ]` im Blockinhalt): `|`-getrennte Liste der Antwortmöglichkeiten als Header-Option, Alternative zur primären Checkbox-Liste im Blockinhalt. |
| `scoring` | Enum | `all_or_nothing`, `alles`, `je_kreuz`, `je_kreuz_mit_abzug`, `per_box`, `per_box_penalty` | ja | `per_box_penalty` | Nur in Klausuren (`.kbw`), an `:::mc` (auch mit `tf=true`) und `:::checkgrid`: wie der Korrektor (im Schulpilot) die Kreuze der Aufgabe wertet. `alles` (auch `all_or_nothing`): Punkte nur, wenn alle Kästchen stimmen. `je_kreuz` (auch `per_box`): Punkte je richtiges Kästchen. `je_kreuz_mit_abzug` (auch `per_box_penalty`), der Standard: ebenso, aber ein falsches Kreuz zieht ab. Wie viele Punkte ein Kästchen bringt, rechnet der Korrektor aus den Punkten der (Teil-)Aufgabe. Der Erwartungshorizont nennt die Wertung unter der Aufgabe. Fehler blockieren den Export: ein unbekannter Wert (`KL018`), eine Frage ohne richtige Antwort (`KL015`) und zwei Ankreuzblöcke derselben (Teil-)Aufgabe mit verschiedener Wertung (`KL017`). In `:::checkgrid` bleiben Zeilen ohne `correct:` ungewertet. Außerhalb einer Klausur wirkt `scoring` nicht (Hinweis `KL016`). Ergeben die Punkte geteilt durch die richtigen Kästchen keinen Wert im kleinsten Punkteschritt (Einstellungen → Bewertung, Standard 0,5), warnt `KL019`: 2 P auf 3 Kästchen wären 0,67 P je Kreuz, und solche Kreuze liest der Korrektor nicht. Gerundet wird nie. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `tf` | Bool | -- | ja | `False` | Schaltet auf Wahr-Falsch-Layout um (akzeptiert u. a. `1`/`true`/`yes`/`on`/`tf`/`richtigfalsch`/`richtig_false` als "an"; Standard: aus). |
| `true_false` | Bool | -- | ja | `False` | Alias von `tf`. |
| `widths` | Text | -- | nein | -- | Relative Breiten (Gewichte, z. B. `"2 1"`) oder feste CSS-Breiten für die Spalten/Elemente dieses Blocks. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann A) im Editor):

```markdown
:::mc inline=true
Frage oder Einleitung…
- [x] Richtige Antwort
- [ ] Falsche Antwort A
- [ ] Falsche Antwort B
:::
```

### `memorydiagram`

Speicherbild, um Code nachzuvollziehen: `reihung r: 3, 5, 7` mit Indizes, `variable x: 5`, `referenz p -> r` (auch `-> null`), `stapel s: 1, 2` mit dem letzten Wert oben und `schlange q: 1, 2`. Lücken: `%{5}` oder `%` am Zeilenanfang.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::memorydiagram
reihung r: 3, 5, 7
variable x: %{5}
referenz p -> r
:::
```

### `mindmap`

Offene Cluster-/Ideensammlung ohne feste Lösung: der Blockinhalt ist das zentrale Thema, gerendert als radiales SVG-Diagramm mit `branches` leeren Zweig-Feldern für eigene Assoziationen. Optional (`subbranches=`, Standard aus) bekommt jeder Hauptzweig zusätzlich eine eigene kleine Fächer aus Unterzweig-Feldern für ein zweistufiges Mindmap. Kein Arbeitsblatt-/Lösungs-Unterschied -- der Block sieht in beiden Modi gleich aus.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `branches` | Ganzzahl | -- | ja | `6` | Anzahl der radial angeordneten Zweig-Felder (2-12, Standard `6`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `shape` | Enum | `cloud`, `oval`, `rect` | nein | `oval` | Form der Zweig-Felder: `oval` (Standard), `rect` oder `cloud`. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `subbranches` | Ganzzahl | -- | ja | `0` | Anzahl kleinerer Unterzweig-Felder je Hauptzweig (0-4, Standard `0` -- aus). Ab `subbranches > 0` wird das Diagramm zweistufig gezeichnet. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann U) im Editor):

```markdown
:::mindmap branches=6 shape=oval
Thema
:::
```

### `networkdiagram`

Netzwerkplan mit einfachen Symbolen aus kurzen Verbindungszeilen: `PC1 - Switch - Router`. Das Symbol ergibt sich aus dem Namensanfang (`PC`, `Laptop`, `Tablet`, `Handy`, `Switch`, `Router`, `WLAN`, `Server`, `Internet`, `Drucker`); `Kasse1: rechner` setzt es ausdrücklich.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::networkdiagram
PC1 - Switch - Router - Internet
PC2 - Switch
:::
```

### `nextcol`

Spaltenwechsel innerhalb eines `:::columns`-Blocks. Keine eigenen Optionen.

Keine Optionen.

### `numberline`

Zahlenstrahl-Antwortfeld mit YAML-Payload (`labels`/`answers`/`arcs`/... je Element mit `show: "§"|"%"|"&"` für Sichtbarkeit). Optionen wie `min`/`max`, `tick_step`, `major_every` und `positive_sign` steuern Wertebereich und Beschriftung.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `frame` | Bool | -- | ja | `False` | Zeichnet einen Rahmen um den Block (Standard: ohne Rahmen); die Box ist mit und ohne Rahmen gleich groß. |
| `full_width` | Bool | -- | ja | -- | Erzwingt volle verfügbare Breite für den Zahlenstrahl. |
| `height` | CSS-Länge | `auto` | ja | `2.7cm` | Höhe des Zahlenstrahl-Felds als CSS-Länge (Standard `2.7cm`) oder `auto` (Höhe nach Inhalt). |
| `major_every` | Ganzzahl | -- | ja | `0` | Jede n-te Tick-Marke wird als Hauptmarkierung hervorgehoben. |
| `max` | Zahl | -- | nein | -- | Obere Grenze des dargestellten Zahlenbereichs. |
| `max_width_cm` | Zahl | -- | nein | -- | Maximale Darstellungsbreite des Zahlenstrahls in Zentimetern. |
| `max_width_mm` | Zahl | -- | nein | -- | Maximale Darstellungsbreite des Zahlenstrahls in Millimetern. |
| `maximum` | Zahl | -- | nein | -- | Alias von `max`. |
| `min` | Zahl | -- | nein | -- | Untere Grenze des dargestellten Zahlenbereichs. |
| `minimum` | Zahl | -- | nein | -- | Alias von `min`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `positive_sign` | Bool | -- | ja | -- | Zeigt bei positiven Zahlen explizit ein `+`-Vorzeichen an (Standard: aus). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `signed_positive` | Bool | -- | ja | -- | Alias von `positive_sign`. |
| `tick_spacing` | Zahl | -- | nein | -- | Physischer Abstand zwischen Tick-Marken (Einheit im Wert enthalten). |
| `tick_spacing_cm` | Zahl | -- | nein | -- | Physischer Abstand zwischen Tick-Marken in Zentimetern. |
| `tick_spacing_mm` | Zahl | -- | nein | -- | Physischer Abstand zwischen Tick-Marken in Millimetern. |
| `tick_step` | Zahl | -- | nein | -- | Abstand zwischen zwei Tick-Marken in Zahlenraum-Einheiten. |
| `ticks` | Text | -- | nein | -- | Explizite Liste anzuzeigender Tick-Werte. |
| `width` | CSS-Länge | `auto` | ja | -- | Breite des Zahlenstrahl-Felds als CSS-Länge (z. B. `12cm`, `80%`) oder `auto`; höchstens `max_width_mm`/`max_width_cm`. Ohne Angabe nimmt der Zahlenstrahl die volle Breite (`full_width`) bzw. mit `full_width=false` die Breite, die seine Striche brauchen. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann N) im Editor):

```markdown
:::numberline min=0 max=10 tick_step=1 major_every=5 height=2cm
labels:
  - {value: 0, show: "&"}
  - {value: 10, show: "&"}
answers:
  - {value: 5}
:::
```

### `numberwall`

Zahlenmauer: eine Zeile je Schicht von oben nach unten, oben ein Stein, jede Schicht einen mehr; Steine durch Leerzeichen getrennt. Jeder Stein ist die Summe (bei `op=mal` das Produkt) der beiden darunter. Je Stein steht wie in der Summentabelle eine Zahl, `%{12}` (Lücke, Wert wird geprüft), `?` (Lücke, Blattwerk rechnet) oder `=` (Blattwerk rechnet, sichtbar). Blattwerk prüft, ob die Mauer aufgeht.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `op` | Enum | `mal`, `plus` | ja | `plus` | `plus` (Standard): Summe der beiden Steine darunter; `mal`: ihr Produkt. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::numberwall
?
? ?
3 %{5} 4
:::
```

### `operators`

Operatorentabelle (selbstschließend: `:::operators:::`) mit den Definitionen der mit `!!…!!` markierten Operatoren. Nur in Arbeitsblättern und Klausuren, standardmäßig nur im Arbeitsblatt (nicht in der Lösung; `mode=solution` kehrt das um). Im PDF rutscht die Tabelle ans Seitenende, wenn über ihr schon Inhalt steht -- typisch direkt vor `--!` oder `--hm`; steht sie als Erstes auf einer Seite oder folgt auf derselben Seite noch Inhalt (z. B. Aufgabe 1 unter einer Tabelle auf der ersten Seite), bleibt sie an ihrer Stelle. `title="Operatoren"` setzt eine Überschrift. Ohne Tabelle meldet Blattwerk verwendete Operatoren (`OPR004`) bzw. Operatoren hinter der letzten Tabelle (`OPR005`); eine Tabelle ohne Operatoren ist ein Fehler (`OPR006`), sich überschneidende Bereiche eine Warnung (`OPR008`).

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `scope` | Enum | `all`, `part`, `previous` | ja | `previous` | `previous` (Standard): Operatoren seit der vorigen Operatorentabelle bzw. seit Dokumentanfang; `all`: alle Operatoren des Dokuments, auch solche nach der Tabelle; `part`: alle Operatoren des Klausurteils (`--hm`), in dem die Tabelle steht -- Deckblatt und Teil A zählen zusammen, ohne `--hm` das ganze Dokument. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `title` | Text | -- | nein | -- | Überschreibt die automatisch erzeugte Standardbeschriftung des Blocks mit einem eigenen Text. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::operators:::
```

### `ordering`

Sortier-/Reihenfolge-Antwortfeld. Der Blockinhalt ist eine Liste der Elemente in der *richtigen* Reihenfolge; im Arbeitsblatt erscheinen sie gemischt mit leeren Nummernfeldern, in der Lösung mit der korrekten Rangnummer -- in derselben (gemischten) Reihenfolge wie im Arbeitsblatt, damit Zeile für Zeile verglichen werden kann. `numbering=numeric|letters` (Standard `numeric`) wählt Zahlen oder Buchstaben (A, B, C, ...) als Rangbezeichnung. Ablenker, die nicht in die Reihenfolge gehören, stehen mit `- ~ Text` in der Liste: Sie werden mitgemischt, zählen beim Nummerieren nicht mit und behalten in der Lösung ein leeres Kästchen.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `numbering` | Enum | `letters`, `numeric` | ja | `numeric` | Rangbezeichnung in der Lösung: `numeric` (1, 2, 3, ...) oder `letters` (A, B, C, ..., Standard `numeric`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann O) im Editor):

```markdown
:::ordering numbering=numeric
- Zuerst das Ei kaufen
- Dann den Teig anrühren
- Dann backen
- Zum Schluss servieren
:::
```

### `pagebreak`

Erzwingt einen harten Seiten-/Folienumbruch -- siehe Control-Marker `--!`.

Keine Optionen.

### `placemat`

Placemat (Platzdeckchen) über die volle Breite: ein Feld je Person am Rand, zum Rand hin lesbar beschriftet, dazu ein Mittelfeld für das gemeinsame Ergebnis. Der Blockinhalt steht in der Mitte (etwa der Arbeitsauftrag); ohne Inhalt bleibt sie frei. `%{…}` macht Text in der Mitte zur Lücke.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `height` | CSS-Länge | -- | ja | `12cm` | Höhe des Antwortfelds als CSS-Länge mit Einheit (z. B. `4cm`, `2,5cm`, `120px`). Bei Schreibfeldern ist sie nur die Mindesthöhe: Braucht der Inhalt mehr Platz, wird das Feld größer. Der genaue Standardwert hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). *Besonderheit bei `placemat`:* Höhe des Placemats, z. B. `height=15cm` für mehr Schreibraum. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `students` | Ganzzahl | -- | ja | `4` | Anzahl der Personen, 2 bis 6. Bei 4 laufen die Grenzen in die Ecken. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::placemat students=4
Was wisst ihr schon über Vulkane?
Einigt euch auf drei Punkte.
:::
```

### `placevalue`

Stellenwerttafel wie im Schulbuch: dicker Strich nach den Einern, Komma hinter jeder Einerziffer. Eine Zeile pro Zahl, `52,34` oder `52.34`; einzelne Ziffern als Lücke mit `%{…}` (`5%{2},3%{4}`), die ganze Zeile mit `%`. Für Sonderfälle wie 13 Zehntel stehen die Zellen einzeln da: `| 1 | 8 | 13 | |` (eine Zelle je Spalte, braucht `from` und `to`). Spaltenkürzel, Groß-/Kleinschreibung zählt: `HT ZT T H Z E` und `z h t zt ht`. Die Kürzel bleiben auch bei `Sprache: pt-BR` deutsch.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `colors` | Enum | `all`, `decimals`, `none` | ja | `decimals` | `decimals` färbt die Nachkommaspalten wie im Buch, `all` alle Spalten, `none` keine. Zehntel sind immer rot, Hundertstel blau, Tausendstel grün; weitere Spalten bekommen Töne aus dem Farbprofil (im Schwarz-Weiß-Profil alles Grau). |
| `comma` | Bool | -- | ja | `True` | `false` lässt das Komma in leeren Einerzellen weg (sonst vorgedruckt). |
| `decimal` | Bool | -- | ja | `False` | Erste Spalte mit dem Wert als Kommazahl (`true`). Hat die Zeile eine Lücke, ist auch die Kommazahl offen. |
| `decimal_gap` | Bool | -- | ja | `False` | `true` lässt die ganze Kommazahl-Spalte im Arbeitsblatt offen. |
| `fraction` | Enum | `improper`, `mixed` | ja | *(keiner)* | Zusatzspalte mit dem Wert als Bruch mit Nenner 10, 100, 1000 …: `mixed` gemischt (2,02 als 2 2/100), `improper` als ein Bruch (202/100). Hat die Zeile eine Lücke, ist auch der Bruch offen. |
| `fraction_gap` | Bool | -- | ja | `False` | `true` lässt die ganze Bruchspalte im Arbeitsblatt offen (Tafel gegeben, Bruch gesucht). |
| `fraction_reduced` | Bool | -- | ja | `False` | `true` nimmt im Nenner die kleinstmögliche Zehnerpotenz (2,20 als 22/10 statt 220/100). |
| `from` | Text | -- | nein | -- | Erste (größte) Spalte, z. B. `Z`; ohne Angabe passend zu den Zahlen. |
| `labels` | Enum | `letters`, `none`, `numbers` | ja | `none` | `numbers` beschriftet die Zeilen bzw. Aufgaben mit 1), 2) …, `letters` mit a), b) …, `none` gar nicht. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `rows` | Ganzzahl | -- | ja | -- | Anzahl Zeilen des Rasters/der Linien. Der genaue Standardwert und ob eine fehlende Angabe automatisch berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). *Besonderheit bei `placevalue`:* Mindestzahl an Zeilen; fehlende bleiben leer. Mit `from`/`to` ohne Inhalt eine leere Vorlage. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `to` | Text | -- | nein | -- | Letzte (kleinste) Spalte, z. B. `t`; ohne Angabe passend zu den Zahlen. |
| `values` | Bool | -- | ja | -- | Stellenwertzeile im Kopf (… 10, 1, 1/10 …). Ohne Angabe nur, wenn die Tafel Nachkommastellen hat. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::placevalue from=Z to=h
2,8
52,34
% 8,25
:::
```

### `probabilitytree`

Baumdiagramm für Wahrscheinlichkeiten: Ergebnisse eingerückt, die Wahrscheinlichkeit hinter dem Doppelpunkt, als `1/3`, `0,5` oder `50%`. Blattwerk rechnet nach, ob die Äste einer Verzweigung zusammen 1 ergeben. Lücken: `%{1/3}` bei einem Wert, `%` am Zeilenanfang für den ganzen Ast.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::probabilitytree
Rot: 1/3
    Rot: 1/4
    Blau: 3/4
Blau: %{2/3}
:::
```

### `pyramid`

Pyramide oder Stufen mit einer Ebene pro Zeile, von oben nach unten: Die erste Zeile ist die Spitze. `%` am Zeilenanfang blendet eine Ebene im Arbeitsblatt aus, `%{…}` nur einen Teil. Höchstens 10 Ebenen.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `shape` | Enum | `pyramid`, `stairs` | ja | `pyramid` | `pyramid` teilt ein Dreieck in Bänder, `stairs` zeichnet eine Treppe, die nach rechts oben steigt. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::pyramid
Selbstverwirklichung
Anerkennung
Soziale Bedürfnisse
Sicherheit
% Grundbedürfnisse
:::
```

### `qrcode`

Klickbarer QR-Code-Link. `url` ist Pflicht (http/https-Link oder relativer Pfad ohne Leerzeichen). Größenoptionen `w`/`h`/`maxw` (auch `width`/`height`/`max-width`) folgen derselben CSS-Größen-Logik wie Markdown-Bilder (z. B. `3cm`, `120px`, `60%`, `auto`).

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `alignment` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Alias von `align` bei `qrcode` -- identische generische Objekt-Ausrichtung (`left|right|center|block`), nur andere Schreibweise. |
| `h` | CSS-Länge | `auto` | ja | -- | Höhe des QR-Codes als CSS-Größe, gleiche Regeln wie `w`. |
| `height` | CSS-Länge | `auto` | ja | -- | Alias von `h` -- Höhe des QR-Codes, folgt derselben CSS-Größen-Logik wie Bildgrößen in Markdown (z. B. `3cm`, `120px`, `60%`, `auto`); ungültige Werte werden als `OP006` gemeldet. |
| `max-width` | CSS-Länge | `auto` | ja | -- | Alias von `maxw`. |
| `maxw` | CSS-Länge | `auto` | ja | -- | Maximale Breite des QR-Codes als CSS-Größe, gleiche Regeln wie `w`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `url` | URL | -- | ja | -- | Pflichtoption: Ziel-Link des QR-Codes (http/https-URL oder relativer Pfad ohne Leerzeichen). Ungültige Werte werden als `QR002` gemeldet, ein fehlender Wert als `QR001`. |
| `w` | CSS-Länge | `auto` | ja | -- | Breite des QR-Codes als CSS-Länge (z. B. `3cm`, `120px`, `60%`) oder `auto`; ungültige Werte werden als `OP006` gemeldet. |
| `width` | CSS-Länge | `auto` | ja | -- | Alias von `w` -- Breite des QR-Codes, siehe `height`/`w`/`h`/`maxw`. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann Q) im Editor):

```markdown
:::qrcode url=https://example.org w=3cm h=3cm maxw=45% :::
```

### `sectionmark`

Setzt den aktuellen Abschnittsnamen für die Präsentations-Footer-Navigation -- siehe Control-Marker `--#`.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `title` | Text | -- | nein | -- | Überschreibt die automatisch erzeugte Standardbeschriftung des Blocks mit einem eigenen Text. |

### `selfcheck`

Offene Selbsteinschätzung ohne feste Lösung: der Blockinhalt ist eine Liste von Aussagen (eine pro Zeile), jede mit einer `steps`-stufigen Symbol-Skala ohne markierte "richtige" Antwort. Optional (`dual=true`, Standard aus) zwei unabhängige Skalen-Spalten pro Aussage (z. B. Selbst-/Fremdeinschätzung oder früher/später), über `label1=`/`label2=` beschriftbar (Standard: keine Beschriftung). Kein Arbeitsblatt-/Lösungs-Unterschied.

Gesetzt wird die Selbsteinschätzung als Tabelle (sie erbt von `table`). Ihre Spalten sind Aussage, Skala (bei `dual=true` zwei Skalen) und, falls es Verweise gibt, "Aufgaben"; `widths` nennt einen Wert je Spalte, z. B. `widths="5 2 1"`. Ohne `widths` nimmt die Aussage den freien Platz, Skalen und Verweise sind so schmal wie ihr Inhalt.

Eine eingerückte Zeile ohne Aufzählungszeichen direkt unter einer Aussage ist deren Erklärung in einfacher Sprache und erscheint etwas kleiner darunter. `-> id1, id2` am Ende einer Aussage verweist auf Aufgaben mit dieser `id=` (`:::task`/`:::subtask`): Rechts erscheint dann eine Spalte "Aufgaben" mit deren aktuellen Nummern (z. B. `2, 4b`), passend zum Motto „Wenn du diese Aufgaben kannst, kannst du das“. Eine unbekannte `id` ist ein Fehler (`TR001`) und erscheint als `?`. Beispiel einer Zeile: `- Graphen zuordnen. -> zuordnen, steckbrief`, darunter eingerückt `  Du erkennst am Exponenten, wie der Graph aussieht.`

Erbt von [`table`](#table): gesetzt wird der Block wie `table`, geerbte Optionen bedeuten dasselbe wie dort (`show`, `mode`, `width`, `widths`, `alignment`, `row_height`). Ein abweichender Standard steht in der Optionstabelle.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `alignment` | Enum | `c`, `center`, `j`, `justify`, `l`, `left`, `r`, `right` | nein | -- | Eigene, von der generischen `align`-Option unabhängige Semantik: steuert die Textausrichtung je Tabellenspalte, auch als Kurzform pro Spalte (z. B. `alignment="l r c c"` mit `l`/`r`/`c`/`j` für links/rechts/zentriert/Blocksatz). Aktuell nicht vom Validator geprüft. |
| `dual` | Bool | -- | ja | `False` | Zeigt zwei unabhängige Skalen-Spalten je Aussage statt einer (Standard: aus). |
| `label1` | Text | -- | nein | -- | Beschriftung der ersten Skalen-Spalte, nur wirksam bei `dual=true` (Standard: keine Beschriftung). |
| `label2` | Text | -- | nein | -- | Beschriftung der zweiten Skalen-Spalte, nur wirksam bei `dual=true` (Standard: keine Beschriftung). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `row_height` | CSS-Länge | -- | ja | `0.5cm` | Zeilenhöhe als CSS-Länge. |
| `scale` | Enum | `ampel`, `smiley`, `sterne`, `zahlen` | nein | `smiley` | Symbolsatz der Skala: `smiley` (Standard), `ampel`, `sterne` oder `zahlen`. Im Schwarz-Weiß-Profil sind die Ampelfarben kaum unterscheidbar (Warnung `SC002`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `steps` | Ganzzahl | -- | ja | `3` | Anzahl der Stufen einer Skala (Standard und erlaubter Bereich je Blocktyp, siehe Besonderheit unten). *Besonderheit bei `selfcheck`:* Anzahl der Skalenstufen (2-7, Standard `3`). |
| `width` | CSS-Länge | -- | ja | -- | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. *Besonderheit bei `table`:* Gesamtbreite der Tabelle als CSS-Länge (z. B. `12cm`, `60%`); ohne Angabe die volle Breite. Breiter als die Zeile wird die Tabelle nie, `widths` teilt die Breite auf die Spalten auf. |
| `widths` | Text | -- | nein | -- | Relative Breiten (Gewichte, z. B. `"2 1"`) oder feste CSS-Breiten für die Spalten/Elemente dieses Blocks. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann Ü) im Editor):

```markdown
:::selfcheck scale=smiley steps=3
- Ich kann das Thema erklären.
- Ich kann Aufgaben dazu lösen.
:::
```

### `sequencediagram`

Sequenzdiagramm aus kurzen Zeilen: `A -> B: Nachricht` für einen Aufruf, `A --> B: Antwort` für die gestrichelte Rückgabe, `A -> A: Text` an sich selbst. Die Teilnehmer erscheinen in der Reihenfolge ihres Auftretens, `teilnehmer B` am Anfang legt sie fest. Lücken: `%{Nachricht}`. Vorlage zum Selbstzeichnen: `% teilnehmer B` lässt den Kasten im Arbeitsblatt leer (alle leeren Kästen gleich breit), `% A -> B: Nachricht` zeigt die ganze Nachricht samt Pfeil nur in der Lösung; ihre Zeile bleibt als Platz frei. Sobald eine Nachricht so versteckt ist, stehen alle Kästen gleich weit auseinander, damit die Abstände nicht verraten, wo lange Nachrichten stehen.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::sequencediagram
Client -> Server: anfrage()
Server --> Client: %{antwort}
:::
```

### `slidechromeoff`

Blendet Mini-Header/Footer auf der aktuellen Folie aus -- siehe Control-Marker `--hf`.

Keine Optionen.

### `solid`

Körpernetze und Schrägbilder, eine Zeile je Körper: `würfel 3`, `quader 4 x 3 x 2` (Länge x Breite x Höhe), `prisma dreieck 3 4 5 h=6` (Dreiecksseiten und Körperhöhe) oder `zylinder r=2 h=5`. Das Schrägbild ist eine Kavalierperspektive (Tiefe unter 45°, halbiert), verdeckte Kanten sind gestrichelt. Gezeichnet wird maßstabsgetreu wie bei `grid` und `geometry`: Mit `scale=1cm` ist jede Maßeinheit ein echter Zentimeter, zum Nachmessen und Ausschneiden. `%` am Zeilenanfang macht die Maße zu Lücken. Pyramiden und Kegel gibt es nicht.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `scale` | CSS-Länge | -- | ja | `1cm` | Zellgröße als CSS-Länge, z. B. `scale=0.4cm` oder `scale=6mm` (Standard variiert je Blocktyp, siehe Besonderheit unten). *Besonderheit bei `solid`:* Länge einer Maßeinheit auf dem Papier (Standard `1cm`, also Maße in echten Zentimetern); breiter als 17 cm wird verkleinert (`SO004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `unit` | Text | -- | nein | `cm` | Einheit der Maße, die eine Konstruktion mit `label==` bzw. `label=?` hinschreibt (z. B. `unit=cm`: `3,5 cm`, Flächen `12 cm²`; Winkel immer in Grad). Ohne Angabe stehen die Zahlen ohne Einheit. Damit Zahl und gezeichnete Länge übereinstimmen, passt `scale` dazu (`unit=cm` mit `scale=1cm`). *Besonderheit bei `solid`:* Einheit an den Maßen (Standard `cm`), z. B. `unit=m` für ein verkleinertes Modell. |
| `view` | Enum | `both`, `net`, `oblique` | ja | `both` | `both` (Standard) Netz und Schrägbild, `net` nur das Netz, `oblique` nur das Schrägbild. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::solid view=both scale=1cm
quader 4 x 2 x 3
:::
```

### `solution`

Musterlösungstext, im Arbeitsblatt und in der Klausur nur in der Lösungsfassung sichtbar, in Präsentationen immer (dort gibt es keine eigene Lösungsfassung). `label=true|false` (Standard `true`) blendet das Label "Lösung" ein/aus. Der Inhalt ist gewöhnliches Markdown (Rechenwege, Sätze, Listen) und wird nie bewertet: Teilpunkte und Erwartungen gehören in `:::expectation`. Steht in einer Lösung noch eine Punktangabe wie `(1P)`, warnt `SL024`; `target=` ist an `:::solution` veraltet und wird ignoriert (`OP004`).

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `label` | Bool | -- | ja | `True` | Blendet das Label "Lösung" vor dem Text ein/aus (Standard: an). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann R) im Editor):

```markdown
:::solution
Musterlösung hier…
:::
```

### `space`

Freier Leerraum ohne Linien/Raster, z. B. für Zeichnungen. Text steht im Kasten; `height` ist die Mindesthöhe, längerer Text vergrößert den Kasten.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `fill` | Enum | `page` | ja | *(keiner)* | `fill=page` lässt das Schreibfeld bis zum Seitenende wachsen, wenn es das Letzte auf seiner Seite ist, z. B. für ein Abschlussfeld „Was möchtest du mir noch mitteilen?“. `height` bzw. `rows` bleibt die Mindesthöhe. Steht darunter noch etwas auf derselben Seite, bleibt das Feld so hoch wie angegeben. Passt es mit seiner Mindesthöhe nicht mehr auf die Seite, beginnt es auf der nächsten und füllt diese. Linien und Kästchen enden auf einer ganzen Linie bzw. Reihe. Wirkt im PDF (und damit in Vorschau und Bildexport), nicht im HTML-Export und nicht in Präsentationen. |
| `height` | CSS-Länge | -- | ja | `3cm` | Höhe des Antwortfelds als CSS-Länge mit Einheit (z. B. `4cm`, `2,5cm`, `120px`). Bei Schreibfeldern ist sie nur die Mindesthöhe: Braucht der Inhalt mehr Platz, wird das Feld größer. Der genaue Standardwert hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann P) im Editor):

```markdown
:::space height=3cm

:::
```

### `statediagram`

Automaten in der Gestalt der zentralen Prüfungsaufgaben (GO Informatik, S. 12): eine kurze Zeile pro Übergang, `S0 -> S1: c`. `start -> S0` setzt den Startzustand, `ende: S1, S2` die Endzustände. Mehrere Übergänge zwischen denselben Zuständen teilen sich eine Kante mit gestapelter Beschriftung. `S0` erscheint als tiefgestellter Index, `eps` als ε. Lücken: `%{c}` in der Beschriftung.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `input` | Text | -- | nein | -- | Eingabealphabet, z. B. `input="a, b, c"`, erscheint als Zeile über dem Graphen und wird mit den Pfeilen abgeglichen. |
| `kind` | Enum | `dfa`, `mealy`, `pda` | ja | -- | Prüft die Notation aus der GO: `dfa` und `mealy` verlangen von jedem Zustand genau einen Pfeil je Eingabezeichen (Mealy schreibt `Eingabe / Ausgabe`), `pda` schreibt `(oben, Eingabe) : Kellerwort`. Ohne `input` ergibt sich das Alphabet aus den Pfeilen. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `output` | Text | -- | nein | -- | Ausgabealphabet eines Mealy-Automaten, erscheint als Zeile über dem Graphen und wird mit den Pfeilen abgeglichen. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `stack` | Text | -- | nein | -- | Kelleralphabet eines Kellerautomaten, erscheint als Zeile über dem Graphen und wird mit den Pfeilen abgeglichen. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::statediagram kind=dfa input="a, b"
start -> S0
ende: S1
S0 -> S0: a
S0 -> S1: b
S1 -> S1: a, b
:::
```

### `structogram`

Struktogramm in der Gestalt der zentralen Prüfungsaufgaben (Ergänzende Hinweise zur GO Informatik, S. 5-6). Eine Zeile ist ein Element, die Einrückung (4 Leerzeichen oder Tab) die Schachtelung. Schlüsselwörter am Zeilenanfang: `wenn B` (+ optional `sonst`) für die Verzweigung, `auswahl A` mit `fall W`-Zeilen (+ optional `sonst`) für die Mehrfachauswahl, `solange …`/`für …`/`wiederhole 100-mal` für kopfgesteuerte Schleifen, `wiederhole` allein + Rumpf + `bis B` für die fußgesteuerte Schleife, `rückgabe X` (angezeigt als „gib X zurück“) und `eingabe x` (angezeigt als „lies x ein“). Jede andere Zeile ist eine Anweisung; `<-` wird als `←` gesetzt, `//`-Kommentare bleiben Text, `\` am Zeilenanfang hebt ein Schlüsselwort auf. Lücken-Struktogramm: `%` nach der Einrückung blendet den Text eines Elements im Arbeitsblatt aus (Struktur bleibt, Zelle bleibt mindestens so hoch wie in der Lösung), `%{…}` einen Teiltext. Der Validator prüft Struktur, Signatur und ob Rückgaben, Rückgabetyp und Parameter zueinander passen.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `id` | Text | -- | nein | -- | Name des Blocks für Verweise; er wird nicht angezeigt. Bei Aufgaben und Teilaufgaben ist er das Ziel von `-> id` in einer Selbsteinschätzung oder Lernleiter: Dort erscheint die aktuelle Nummer (`4`, `4b`), auch nach dem Umsortieren; jede Aufgaben-`id` darf nur einmal vorkommen (`TR002`). Bei einem Struktogramm ist er das Ziel von `:::tracetable of=id`. *Besonderheit bei `structogram`:* Name für `:::tracetable of=id`, z. B. `id=summe`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `signature` | Text | -- | nein | -- | Methodenkopf in GO-Notation `Bezeichnung(Parameter: Typ, ...): Rückgabetyp`, fett über dem Diagramm, z. B. `signature="minimum(a, b: Fließkommazahl): Fließkommazahl"`. Parameter ohne eigenen Typ gehören zur nächsten getypten Gruppe; ohne Rückgabewert entfällt `: Rückgabetyp`. Wird streng geprüft; fehlt die Option bei `structogram`, gibt es eine Warnung, bei `flowchart` ist sie freiwillig. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::structogram signature="istEnthalten(d: dyn. Reihung vom Inhaltstyp Ganzzahl, v: Ganzzahl): Wahrheitswert"
für alle x aus d
    wenn x = v
        rückgabe wahr
% rückgabe falsch
:::
```

### `subtask`

Teilaufgabe zu einem vorangehenden `task`. Muss unmittelbar nach dem zugehörigen `task` als eigener Top-Level-Block folgen (nicht verschachtelt); mehrere `subtask`-Blöcke werden automatisch a), b), c) ... nummeriert. Unterstützt `time`/`work`/`action` wie `task`.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `action` | Enum | `aus`, `austauschen`, `calc`, `calculate`, `dec`, `decide`, `draw`, `drw`, `ent`, `entscheiden`, `exc`, `exchange`, `exp`, `experiment`, `experimentieren`, `les`, `lesen`, `mat`, `match`, `rd`, `read`, `rech`, `rechnen`, `ref`, `reflect`, `reflektieren`, `schr`, `schreiben`, `write`, `wrt`, `zei`, `zeichnen`, `zuo`, `zuordnen` | ja | *(keiner)* | Tätigkeits-Hinweis, wird als Emoji + Label gerendert (`read`/`lesen` 📖, `write`/`schreiben` ✍️, `calculate`/`rechnen` 🔢, `draw`/`zeichnen` 📐, `match`/`zuordnen` ↔️, `exchange`/`austauschen` 💬, `decide`/`entscheiden` ⚖️, `experiment`/`experimentieren` 🧪, `reflect`/`reflektieren` 🤔). Ohne Angabe wird kein Aktions-Symbol angezeigt. |
| `afb` | Enum | `1`, `2`, `3` | ja | -- | Anforderungsbereich der Aufgabe bzw. Teilaufgabe (`1`, `2` oder `3`). Rein informativ: wird nicht im Schülerdokument angezeigt, sondern in der Klausur-Übersicht des Editors ausgewertet (interne Statistik, nicht im Erwartungshorizont). Bonuspunkte zählen nicht mit. Eine Teilaufgabe ohne eigene Angabe erbt die AFB ihrer Aufgabe. |
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `bonus` | Bool | -- | ja | `False` | `bonus=true` an einer Aufgabe oder Teilaufgabe macht ihre Punkte zu Bonuspunkten: Sie zählen nicht zur Gesamtpunktzahl (= 100 %), können aber zusätzlich erreicht werden. Am Kopf steht „+2 Bonuspunkte“ statt „2 P“; die Bewertungstabelle `:::evaluation` lässt Bonuspunkte weg, der Erwartungshorizont weist sie getrennt aus (z. B. „Aufgabe 3 (2 P + 2 Bonuspunkte)“). Eine Lösung zu einer Bonus-Teilaufgabe wird wie üblich gegen deren Punkte geprüft. |
| `id` | Text | -- | nein | -- | Name des Blocks für Verweise; er wird nicht angezeigt. Bei Aufgaben und Teilaufgaben ist er das Ziel von `-> id` in einer Selbsteinschätzung oder Lernleiter: Dort erscheint die aktuelle Nummer (`4`, `4b`), auch nach dem Umsortieren; jede Aufgaben-`id` darf nur einmal vorkommen (`TR002`). Bei einem Struktogramm ist er das Ziel von `:::tracetable of=id`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `points` | Text | -- | nein | -- | Punktzahl der Aufgabe bzw. Teilaufgabe, wird rechts am Zeilenrand als `X P` angezeigt (Zahl, Komma oder Punkt als Dezimaltrenner). Halbe Punkte sind möglich: `points=0,5` oder `points=1.5` erscheinen einheitlich als `0,5 P` bzw. `1,5 P`. Sind alle Teilaufgaben bepunktet, ergibt ihre Summe die Punktzahl der Aufgabe; ein zusätzlich gesetztes `points` an der Aufgabe muss genau dieser Summe entsprechen (`PK001`). Nur einen Teil der Teilaufgaben zu bepunkten ist ein Fehler (`PK004`). In Klausuren warnt `KL019`, wenn eine Punktzahl oder eine Erwartung `(xP)` nicht zum kleinsten Punkteschritt passt (Einstellungen → Bewertung, Standard 0,5). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `time` | Text | -- | nein | -- | Geschätzte Bearbeitungszeit, wird als `X min` ausgegeben. Freier Textwert -- üblich, aber nicht erzwungen, ist eine reine Zahl (Minuten). |
| `work` | Enum | `ea`, `einzel`, `ga`, `group`, `grp`, `gruppe`, `pa`, `partner`, `sgl`, `single` | ja | `single` | Empfohlene Arbeitsform, wird als Emoji + Label gerendert: `single`/`einzel` (👤), `partner` (👥) oder `group`/`gruppe` (👪). Deutsche und englische Schreibweisen sind gleichwertig. Ohne Angabe gilt `single`. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann S) im Editor):

```markdown
:::subtask work=single
Teilaufgabe hier…
:::
```

### `sumtable`

Tabelle mit Summenzeile und/oder Summenspalte, etwa die Vierfeldertafel. Eine Zeile pro Tabellenzeile, Zellen mit `|` getrennt; Summenzeile und -spalte stehen mit im Raster (Vierfeldertafel = 3 × 3). Jede Zelle ist eine Zahl (`12`, `0,25`, `3/4`, `50%`), eine Lücke mit Wert `%{8}` (der Wert wird gegen die Summen geprüft), `?` (Lücke, Blattwerk rechnet den Wert für die Lösung aus) oder `=` (Blattwerk rechnet, die Zahl steht auf beiden Fassungen). Geht eine Summe nicht auf, ist das ein Fehler (`SU005`); folgt ein Wert nicht eindeutig, eine Warnung (`SU006`). Beschriftet wird mit `column_headers` und `row_headers` wie bei `table`; `rows`/`cols` gibt es nicht, die Größe folgt aus dem Raster.

Erbt von [`table`](#table): gesetzt wird der Block wie `table`, geerbte Optionen bedeuten dasselbe wie dort (`show`, `mode`, `width`, `widths`, `alignment`, `row_height`, `column_headers`, `row_headers`). Ein abweichender Standard steht in der Optionstabelle.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `alignment` | Enum | `c`, `center`, `j`, `justify`, `l`, `left`, `r`, `right` | nein | `center` | Eigene, von der generischen `align`-Option unabhängige Semantik: steuert die Textausrichtung je Tabellenspalte, auch als Kurzform pro Spalte (z. B. `alignment="l r c c"` mit `l`/`r`/`c`/`j` für links/rechts/zentriert/Blocksatz). Aktuell nicht vom Validator geprüft. |
| `column_headers` | Text | -- | nein | -- | Spaltenüberschriften, `|`-getrennt (z. B. `column_headers="A|B|C"`); leere Positionen (z. B. `"A||C"`) lassen einzelne Kopfzellen bewusst leer. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `row_headers` | Text | -- | nein | -- | Zeilenbeschriftungen in einer eigenen, zusätzlichen ersten Spalte, `|`-getrennt (z. B. `row_headers="Zeile 1|Zeile 2"`); zählt zusätzlich zur Spaltenanzahl und kollidiert nie mit `cells:`-Inhalten. Sind `column_headers` und `row_headers` beide gesetzt, bleibt die Eck-Zelle oben links automatisch leer. |
| `row_height` | CSS-Länge | -- | ja | `1.1cm` | Zeilenhöhe als CSS-Länge. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `totals` | Enum | `both`, `columns`, `rows` | ja | `both` | Welche Summen gelten: `both` (letzte Zeile und letzte Spalte), `rows` (letzte Spalte = Summe ihrer Zeile) oder `columns` (letzte Zeile = Summe ihrer Spalte). |
| `width` | CSS-Länge | -- | ja | -- | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. *Besonderheit bei `table`:* Gesamtbreite der Tabelle als CSS-Länge (z. B. `12cm`, `60%`); ohne Angabe die volle Breite. Breiter als die Zeile wird die Tabelle nie, `widths` teilt die Breite auf die Spalten auf. |
| `widths` | Text | -- | nein | -- | Relative Breiten (Gewichte, z. B. `"2 1"`) oder feste CSS-Breiten für die Spalten/Elemente dieses Blocks. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::sumtable column_headers="B|nicht B|Summe" row_headers="A|nicht A|Summe"
12|%{8}|20
?|15|=
=|?|50
:::
```

### `swot`

SWOT-Analyse als 2×2-Raster: Stärken und Schwächen (intern), Chancen und Risiken (extern). Je Zeile ein Eintrag mit Feldkürzel, `S: …`, `W: …`, `O: …`, `T: …` oder deutsch `Stärken: …`, `Schwächen: …`, `Chancen: …`, `Risiken: …`. Felder ohne Eintrag sind Schreibraum; ein Block ganz ohne Zeilen ist die leere Vorlage. `%` am Zeilenanfang macht einen Eintrag im Arbeitsblatt zur Lücke.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `height` | CSS-Länge | -- | ja | `3cm` | Höhe des Antwortfelds als CSS-Länge mit Einheit (z. B. `4cm`, `2,5cm`, `120px`). Bei Schreibfeldern ist sie nur die Mindesthöhe: Braucht der Inhalt mehr Platz, wird das Feld größer. Der genaue Standardwert hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). *Besonderheit bei `swot`:* Mindesthöhe jedes Felds, z. B. `height=5cm` für mehr Schreibraum. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `topic` | Text | -- | nein | -- | Überschrift über dem Raster, etwa `topic="Schulkiosk"`. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::swot topic="Schulkiosk"
S: günstige Preise
W: kleine Auswahl
O: Pausenverkauf ausweiten
% T: Supermarkt nebenan
:::
```

### `syntaxdiagram`

Syntaxdiagramme aus EBNF-ähnlichen Zeilen wie `Zahl = [ "-" ] Ziffer { Ziffer }`. `"x"` ist ein Terminal (rund), ein Name ein Nichtterminal (eckig), `|` trennt Alternativen, `[ … ]` ist optional, `{ … }` wiederholt sich, `( … )` gruppiert.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::syntaxdiagram
Zahl = [ "-" ] Ziffer { Ziffer }
Ziffer = "0" | "1" | "2"
:::
```

### `table`

Tabellen-Antwortfeld. **Zellinhalte müssen als `cells:`-YAML-Liste-von-Listen im Blockinhalt stehen** (siehe Beispiel unten) -- eine native Markdown-Tabelle (`| A | B |`) im Blockinhalt wird **nicht** geparst und bleibt unwirksam. `column_headers="A|B|C"` setzt Spaltenüberschriften, `row_headers="..."` beschriftet Zeilen in einer eigenen, zusätzlichen ersten Spalte (zählt nicht zu `cols`, überschreibt nie `cells:`-Inhalte); sind beide gesetzt, bleibt die Eck-Zelle oben links automatisch leer. Beide unterstützen `|`-getrennt gezielt leere Zellen (z. B. `column_headers="A||C"` lässt die zweite Kopfzelle leer). `widths=...` steuert die Breite der Datenspalten (so viele Werte wie Datenspalten); mit `row_headers` bekommt die Kopfspalte bei relativen Gewichten das mittlere Gewicht, oder du gibst einen Wert mehr an -- der erste gilt dann für die Kopfspalte (z. B. `widths="1.5 3 1"` bei zwei Datenspalten). Eine andere Anzahl ergibt die Warnung `AN020`. `alignment=left|center|right|justify` (auch Kurzformen `l`/`r`/`c`/`j`, auch pro Spalte) deren Ausrichtung, `row_height=<css-länge>` die Zeilenhöhe. Zellinhalt ist Fließtext: `1. Frage` oder `2025. Jahr` am Zellanfang bleibt wörtlich stehen (keine Liste).

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `alignment` | Enum | `c`, `center`, `j`, `justify`, `l`, `left`, `r`, `right` | nein | -- | Eigene, von der generischen `align`-Option unabhängige Semantik: steuert die Textausrichtung je Tabellenspalte, auch als Kurzform pro Spalte (z. B. `alignment="l r c c"` mit `l`/`r`/`c`/`j` für links/rechts/zentriert/Blocksatz). Aktuell nicht vom Validator geprüft. |
| `cols` | Ganzzahl | -- | ja | -- | Anzahl Spalten des Rasters. Der genaue Standardwert und ob eine fehlende Angabe automatisch aus verfügbarer Breite berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). |
| `column_headers` | Text | -- | nein | -- | Spaltenüberschriften, `|`-getrennt (z. B. `column_headers="A|B|C"`); leere Positionen (z. B. `"A||C"`) lassen einzelne Kopfzellen bewusst leer. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `row_headers` | Text | -- | nein | -- | Zeilenbeschriftungen in einer eigenen, zusätzlichen ersten Spalte, `|`-getrennt (z. B. `row_headers="Zeile 1|Zeile 2"`); zählt zusätzlich zur Spaltenanzahl und kollidiert nie mit `cells:`-Inhalten. Sind `column_headers` und `row_headers` beide gesetzt, bleibt die Eck-Zelle oben links automatisch leer. |
| `row_height` | CSS-Länge | -- | ja | -- | Zeilenhöhe als CSS-Länge. |
| `rows` | Ganzzahl | -- | ja | -- | Anzahl Zeilen des Rasters/der Linien. Der genaue Standardwert und ob eine fehlende Angabe automatisch berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | -- | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. *Besonderheit bei `table`:* Gesamtbreite der Tabelle als CSS-Länge (z. B. `12cm`, `60%`); ohne Angabe die volle Breite. Breiter als die Zeile wird die Tabelle nie, `widths` teilt die Breite auf die Spalten auf. |
| `widths` | Text | -- | nein | -- | Relative Breiten (Gewichte, z. B. `"2 1"`) oder feste CSS-Breiten für die Spalten/Elemente dieses Blocks. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann B) im Editor):

```markdown
:::table rows=3 cols=3 column_headers="A|B|C"
cells:
  - ["", "", ""]
  - ["", "", ""]
  - ["", "", ""]
:::
```

### `task`

Die Hauptaufgabe -- der zentrale Blocktyp eines Arbeitsblatts. `points` vergibt eine Punktzahl, `time` eine Bearbeitungszeit in Minuten (Ausgabe als `X min`). `work` zeigt die empfohlene Arbeitsform (`single`/`partner`/`group`, auch deutsche Aliase wie `einzel`), `action` einen Tätigkeits-Hinweis (`read`/`write`/`calculate`/...) und `hint` einen Lernhinweis (`tip`/`definition`/`remember`/...) -- jeweils mit passendem Emoji gerendert. `title` beschriftet die Aufgabe zusätzlich zur automatischen Nummerierung.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `action` | Enum | `aus`, `austauschen`, `calc`, `calculate`, `dec`, `decide`, `draw`, `drw`, `ent`, `entscheiden`, `exc`, `exchange`, `exp`, `experiment`, `experimentieren`, `les`, `lesen`, `mat`, `match`, `rd`, `read`, `rech`, `rechnen`, `ref`, `reflect`, `reflektieren`, `schr`, `schreiben`, `write`, `wrt`, `zei`, `zeichnen`, `zuo`, `zuordnen` | ja | *(keiner)* | Tätigkeits-Hinweis, wird als Emoji + Label gerendert (`read`/`lesen` 📖, `write`/`schreiben` ✍️, `calculate`/`rechnen` 🔢, `draw`/`zeichnen` 📐, `match`/`zuordnen` ↔️, `exchange`/`austauschen` 💬, `decide`/`entscheiden` ⚖️, `experiment`/`experimentieren` 🧪, `reflect`/`reflektieren` 🤔). Ohne Angabe wird kein Aktions-Symbol angezeigt. |
| `afb` | Enum | `1`, `2`, `3` | ja | -- | Anforderungsbereich der Aufgabe bzw. Teilaufgabe (`1`, `2` oder `3`). Rein informativ: wird nicht im Schülerdokument angezeigt, sondern in der Klausur-Übersicht des Editors ausgewertet (interne Statistik, nicht im Erwartungshorizont). Bonuspunkte zählen nicht mit. Eine Teilaufgabe ohne eigene Angabe erbt die AFB ihrer Aufgabe. |
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `bonus` | Bool | -- | ja | `False` | `bonus=true` an einer Aufgabe oder Teilaufgabe macht ihre Punkte zu Bonuspunkten: Sie zählen nicht zur Gesamtpunktzahl (= 100 %), können aber zusätzlich erreicht werden. Am Kopf steht „+2 Bonuspunkte“ statt „2 P“; die Bewertungstabelle `:::evaluation` lässt Bonuspunkte weg, der Erwartungshorizont weist sie getrennt aus (z. B. „Aufgabe 3 (2 P + 2 Bonuspunkte)“). Eine Lösung zu einer Bonus-Teilaufgabe wird wie üblich gegen deren Punkte geprüft. |
| `hint` | Enum | `def`, `definition`, `eri`, `erinnerung`, `exp`, `expert`, `experte`, `fachwort`, `fw`, `hint`, `rem`, `remember`, `reminder`, `term`, `tip`, `tipp`, `tm`, `tp` | ja | *(keiner)* | Siehe `option:hint` -- bei `task` zusätzlich mit passendem Emoji direkt neben der Aufgabe gerendert. |
| `id` | Text | -- | nein | -- | Name des Blocks für Verweise; er wird nicht angezeigt. Bei Aufgaben und Teilaufgaben ist er das Ziel von `-> id` in einer Selbsteinschätzung oder Lernleiter: Dort erscheint die aktuelle Nummer (`4`, `4b`), auch nach dem Umsortieren; jede Aufgaben-`id` darf nur einmal vorkommen (`TR002`). Bei einem Struktogramm ist er das Ziel von `:::tracetable of=id`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `points` | Text | -- | nein | -- | Punktzahl der Aufgabe bzw. Teilaufgabe, wird rechts am Zeilenrand als `X P` angezeigt (Zahl, Komma oder Punkt als Dezimaltrenner). Halbe Punkte sind möglich: `points=0,5` oder `points=1.5` erscheinen einheitlich als `0,5 P` bzw. `1,5 P`. Sind alle Teilaufgaben bepunktet, ergibt ihre Summe die Punktzahl der Aufgabe; ein zusätzlich gesetztes `points` an der Aufgabe muss genau dieser Summe entsprechen (`PK001`). Nur einen Teil der Teilaufgaben zu bepunkten ist ein Fehler (`PK004`). In Klausuren warnt `KL019`, wenn eine Punktzahl oder eine Erwartung `(xP)` nicht zum kleinsten Punkteschritt passt (Einstellungen → Bewertung, Standard 0,5). *Besonderheit bei `task`:* Vergibt eine Punktzahl für die Aufgabe, wird neben der Aufgabe angezeigt. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `time` | Text | -- | nein | -- | Geschätzte Bearbeitungszeit, wird als `X min` ausgegeben. Freier Textwert -- üblich, aber nicht erzwungen, ist eine reine Zahl (Minuten). |
| `title` | Text | -- | nein | -- | Überschreibt die automatisch erzeugte Standardbeschriftung des Blocks mit einem eigenen Text. |
| `work` | Enum | `ea`, `einzel`, `ga`, `group`, `grp`, `gruppe`, `pa`, `partner`, `sgl`, `single` | ja | `single` | Empfohlene Arbeitsform, wird als Emoji + Label gerendert: `single`/`einzel` (👤), `partner` (👥) oder `group`/`gruppe` (👪). Deutsche und englische Schreibweisen sind gleichwertig. Ohne Angabe gilt `single`. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann T) im Editor):

```markdown
:::task work=single action=write
Aufgabentext hier…
:::
```

### `termtree`

Rechenbaum aus einem getippten Term wie `(3+4)*2`, eine Zeile pro Term. Er zeigt die Rechenreihenfolge, die Ergebnisse berechnet Blattwerk exakt. `·`, `:` und `^` gehen ebenfalls.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `gaps` | Enum | `all`, `leaves`, `none`, `results` | ja | `none` | Was im Arbeitsblatt offen bleibt: `results` (Zwischenergebnisse), `leaves` (Zahlen), `all` oder `none`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::termtree gaps=results
(3+4)*2
:::
```

### `timeline`

Zeitstrahl mit einem Ereignis pro Zeile: `1789: Französische Revolution`, auch `44 v. Chr.: Caesar` oder `14.07.1789: Sturm auf die Bastille`. `%` am Zeilenanfang blendet den Text im Arbeitsblatt aus, die Marke bleibt.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `scale` | Enum | `even`, `proportional` | ja | `even` | `even` verteilt die Ereignisse gleichmäßig, `proportional` maßstäblich. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::timeline
1789: Französische Revolution
1848: Märzrevolution
:::
```

### `tracetable`

Belegungstabelle aus einem Struktogramm: Blattwerk führt den Ablauf selbst aus, die Lösung kann deshalb keinen Fehler enthalten. Quelle ist entweder ein `:::structogram id=…` im Dokument (`of=id`) oder Struktogramm-Code direkt im Block, genau eins von beiden. Je Variable eine Spalte (Parameter zuerst, zuletzt „Rückgabe“), je Zuweisung eine Zeile, in der nur die geänderte Zelle steht. Im Arbeitsblatt sind die Werte Lücken. Ausführbar sind Zuweisungen `x <- …` (auch `d[i] <- …`), `wenn`/`sonst`, `auswahl`/`fall`, `solange`, `für i von A bis E` (optional `mit Schrittweite S`), `für alle x aus d`, `wiederhole N-mal`, `wiederhole … bis` und `rückgabe`; Ausdrücke mit `+ - * /`, `div`, `mod`, Vergleichen, `und`/`oder`/`nicht`, `wahr`/`falsch`, Reihungen `[1, 2]`, `d[i]` (ab 0) und `länge(d)`. Mehr als 400 Schritte gelten als Endlosschleife (`BT004`).

Erbt von [`table`](#table): gesetzt wird der Block wie `table`, geerbte Optionen bedeuten dasselbe wie dort (`show`, `mode`, `width`, `widths`, `alignment`, `row_height`). Ein abweichender Standard steht in der Optionstabelle.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `alignment` | Enum | `c`, `center`, `j`, `justify`, `l`, `left`, `r`, `right` | nein | `center` | Eigene, von der generischen `align`-Option unabhängige Semantik: steuert die Textausrichtung je Tabellenspalte, auch als Kurzform pro Spalte (z. B. `alignment="l r c c"` mit `l`/`r`/`c`/`j` für links/rechts/zentriert/Blocksatz). Aktuell nicht vom Validator geprüft. |
| `extra_rows` | Ganzzahl | -- | ja | `0` | Leere Zusatzzeilen, damit die Zeilenzahl die Lösung nicht verrät, z. B. `extra_rows=3`. |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `of` | Text | -- | nein | -- | `id` des Struktogramms, z. B. `of=summe` zu `:::structogram id=summe`. |
| `prefill` | Enum | `none`, `start` | ja | `start` | `start` (Standard) zeigt die Startwerte im Arbeitsblatt, `none` lässt auch sie leer. |
| `row_height` | CSS-Länge | -- | ja | `0.9cm` | Zeilenhöhe als CSS-Länge. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `signature` | Text | -- | nein | -- | Methodenkopf in GO-Notation `Bezeichnung(Parameter: Typ, ...): Rückgabetyp`, fett über dem Diagramm, z. B. `signature="minimum(a, b: Fließkommazahl): Fließkommazahl"`. Parameter ohne eigenen Typ gehören zur nächsten getypten Gruppe; ohne Rückgabewert entfällt `: Rückgabetyp`. Wird streng geprüft; fehlt die Option bei `structogram`, gibt es eine Warnung, bei `flowchart` ist sie freiwillig. *Besonderheit bei `tracetable`:* Signatur, wenn der Code im Block steht; bei `of=id` gilt die des Struktogramms. |
| `start` | Text | -- | nein | -- | Startwerte aller Parameter der Signatur, z. B. `start="n=3"` oder `start="d=[3, 5, 7], v=5"`. |
| `width` | CSS-Länge | -- | ja | -- | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. *Besonderheit bei `table`:* Gesamtbreite der Tabelle als CSS-Länge (z. B. `12cm`, `60%`); ohne Angabe die volle Breite. Breiter als die Zeile wird die Tabelle nie, `widths` teilt die Breite auf die Spalten auf. |
| `widths` | Text | -- | nein | -- | Relative Breiten (Gewichte, z. B. `"2 1"`) oder feste CSS-Breiten für die Spalten/Elemente dieses Blocks. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::tracetable start="n=3"
summe <- 0
für i von 1 bis n
    summe <- summe + i
rückgabe summe
:::
```

### `venn`

Venn-Diagramm für 2 oder 3 Mengen, eine Zeile pro Bereich: `A: 2, 4`, `A B: 6`, `rest: 9` außerhalb aller Mengen. Blattwerk prüft, dass jedes Element nur in einem Bereich steht. Lücken: `%{6}` oder `%` am Zeilenanfang.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `variant` | Enum | `compare`, `plain` | ja | `plain` | `compare` macht daraus einen Schreibrahmen mit größeren Feldern, zum Beispiel `Hund: bellt` und `Hund Katze: Haustier`. |
| `width` | CSS-Länge | -- | ja | `100%` | Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I) im Editor):

```markdown
:::venn
A: 2, 4
A B: 6
B: %{3, 9}
:::
```

### `vspacer`

Erzeugt vertikalen Abstand in voller Breite -- siehe Control-Marker `-=`.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `height` | CSS-Länge | -- | ja | -- | Höhe des Antwortfelds als CSS-Länge mit Einheit (z. B. `4cm`, `2,5cm`, `120px`). Bei Schreibfeldern ist sie nur die Mindesthöhe: Braucht der Inhalt mehr Platz, wird das Feld größer. Der genaue Standardwert hängt vom Blocktyp ab (siehe Tabelle: Spalte "Standard"). |

### `wordsearch`

Wortsuchrätsel-Antwortfeld. `words` listet die zu versteckenden Wörter, `diagonal`/`horizontal`/`vertical` steuern erlaubte Richtungen, `min_size`/`min_rows`/`min_cols` die Mindestrastergröße.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `diagonal` | Bool | -- | ja | `False` | Erlaubt diagonale Wortplatzierung im Rätsel (Standard: aus). Akzeptiert auch eine Richtungsliste statt eines einfachen Ein/Aus-Werts. |
| `horizontal` | Bool | -- | ja | `False` | Erlaubt horizontale Wortplatzierung (Standard: aus). Akzeptiert auch eine Richtungsliste. |
| `min_cols` | Ganzzahl | -- | ja | -- | Mindestanzahl Spalten des Rätselrasters. |
| `min_rows` | Ganzzahl | -- | ja | -- | Mindestanzahl Zeilen des Rätselrasters. |
| `min_size` | Text | -- | nein | -- | Mindestrastergröße (Zeilen und Spalten gemeinsam). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `position` | Enum | `above`, `auto`, `below`, `left`, `right` | ja | `below` | Position einer Sekundärliste (Hinweisliste, Wortbank o. Ä.) relativ zum Hauptinhalt: `left`/`links`, `right`/`rechts`, `above`/`oben`, `below`/`unten` oder `auto` (positioniert rechts, wenn genug Platz neben dem Hauptinhalt bleibt, sonst darunter). *Besonderheit bei `wordsearch`:* Standard `below`, damit bestehende Dokumente ohne diese Option optisch unverändert bleiben. |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `vertical` | Bool | -- | ja | `False` | Erlaubt vertikale Wortplatzierung (Standard: aus). Akzeptiert auch eine Richtungsliste. |
| `words` | Text | -- | nein | -- | Blocktyp-abhängige Bedeutung, siehe Besonderheit unten. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann W) im Editor):

```markdown
:::wordsearch min_size=10x12 diagonal=false
- Wort1
- Wort2
- Wort3
:::
```

### `writebox`

Offener Rahmen für freies Schreiben ohne feste Lösung: der Blockinhalt ist ein optionaler Schreibimpuls, gefolgt von einem dekorativ umrahmten Bereich mit `lines` Schreiblinien (`style=bubble|cloud|frame|letter`). Kein Arbeitsblatt-/Lösungs-Unterschied.

| Option | Art | Erlaubte Werte | Geprüft? | Standard | Erklärung |
|---|---|---|---|---|---|
| `align` | Enum | `b`, `block`, `blocksatz`, `c`, `center`, `centre`, `j`, `justify`, `l`, `left`, `links`, `linksbuendig`, `linksbundig`, `m`, `middle`, `mitte`, `r`, `rechts`, `rechtsbuendig`, `rechtsbundig`, `right`, `zentriert` | ja | -- | Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, `center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`). |
| `lines` | Ganzzahl | -- | ja | `5` | Anzahl der Schreiblinien im Rahmen (1-20, Standard `5`). |
| `mode` | Enum | `solution`, `worksheet` | ja | -- | Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: `worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne `mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), und ist an allen anderen Blöcken wirkungslos (`OP004`). |
| `show` | Enum | `both`, `solution`, `worksheet` | ja | `both` | Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung `OP003` aus, bleibt aber weiterhin funktionsfähig). |
| `style` | Enum | `bubble`, `cloud`, `frame`, `letter` | nein | `frame` | Dekorativer Rahmenstil: `bubble`, `cloud`, `frame` (Standard) oder `letter`. |

**Beispiel** (identisch mit dem Menü "Einfügen" (Alt+I, dann Y) im Editor):

```markdown
:::writebox style=frame lines=5
Schreibimpuls hier…
:::
```

## 6. Wertlisten für `work`/`action`/`hint`

**work (Arbeitsform bei task/subtask):** `ea`, `einzel`, `ga`, `group`, `grp`, `gruppe`, `pa`, `partner`, `sgl`, `single`

**action (Tätigkeits-Hinweis bei task):** `aus`, `austauschen`, `calc`, `calculate`, `dec`, `decide`, `draw`, `drw`, `ent`, `entscheiden`, `exc`, `exchange`, `exp`, `experiment`, `experimentieren`, `les`, `lesen`, `mat`, `match`, `rd`, `read`, `rech`, `rechnen`, `ref`, `reflect`, `reflektieren`, `schr`, `schreiben`, `write`, `wrt`, `zei`, `zeichnen`, `zuo`, `zuordnen`

**hint (Lernhinweis bei task):** `def`, `definition`, `eri`, `erinnerung`, `exp`, `expert`, `experte`, `fachwort`, `fw`, `hint`, `rem`, `remember`, `reminder`, `term`, `tip`, `tipp`, `tm`, `tp`

## 7. Control-Marker-Referenz

- **aidsplit**: `--hm` auf einer eigenen Zeile trennt in einer Klausur (`.kbw`) den hilfsmittelfreien Teil vom Teil mit Hilfsmitteln: davor erscheint "Teil A – hilfsmittelfrei", am Marker beginnt eine neue Seite mit "Teil B – mit Hilfsmitteln"; die Aufgabennummern laufen weiter, Punkte und AFB werden je Teil ausgewertet. Nur zwischen zwei Aufgaben; in anderen Dokumenttypen ohne Wirkung. Ein zweites `--hm` davor trennt ein Deckblatt ab: Alles vor dem ersten `--hm` (Hinweise, Bewertungstabelle …, aber keine Aufgaben) steht auf der ersten Seite ohne Teilüberschrift, "Teil A" beginnt dann auf einer neuen Seite. Mehr als zwei `--hm` sind ein Fehler. Mit `show_student_header: ja` trägt jeder Teil, der auf einer neuen Seite beginnt, oben die Schülerkopfzeile (Name, Lerngruppe, Datum), damit getrennt eingesammelte Teile beschriftet sind.
- **choicesplit**: Wahlteile in einer Klausur (`.kbw`): `--w[k] Titel` auf einer eigenen Zeile eröffnet einen Wahlbereich, jedes weitere `--w Titel` startet den nächsten Wahlteil desselben Bereichs. Von den n Wahlteilen wählen die Schülerinnen und Schüler k (1 ≤ k < n); gewertet werden die angekreuzten, auch wenn mehr bearbeitet wurde. Der Bereich endet am nächsten `--hm` oder am Dokumentende; nach `--hm` kann ein weiterer Bereich mit `--w[k]` beginnen. Jeder Wahlteil beginnt auf einer neuen Seite mit der Überschrift "Wahlteil 1 – Titel" (ohne Titel nur "Wahlteil 1") und einem Ankreuzfeld "Diesen Wahlteil wähle ich."; über dem ersten steht "Wähle k der n Wahlteile; gewertet werden die angekreuzten.". Alle Wahlteile eines Bereichs müssen gleich viele Punkte haben; die erreichbare Gesamtpunktzahl zählt k Wahlteile. Aufgabennummern laufen durch. Bewertungstabelle und Erwartungshorizont gruppieren nach Teilen mit "k aus n"; die AFB-Verteilung steht dann nur je Teil. Aufgaben vor dem ersten Bereich (ohne `--hm`) bilden den Pflichtteil (ohne Überschrift). Fehler blockieren den Export: `--w` ohne offenen Bereich (`KL008`), `--w[k]` in einem offenen Bereich (`KL009`), ungültiges k (`KL010`), ungleiche Punkte (`KL011`), `--w` außerhalb von Klausuren (`KL012`); jeder Wahlteil braucht eine Aufgabe (`KL004`). Ein Wahlteil ohne Titel ergibt nur eine Warnung (`KL014`).
- **framebreak**: `-+` auf einer eigenen Zeile erzeugt im Präsentationsmodus einen neuen Frame, der den bisherigen Folieninhalt beibehält und um den folgenden Inhalt ergänzt -- für das schrittweise Aufbauen **desselben** Gedankens auf **derselben** Folie (z. B. Punkt für Punkt aufdecken). Der Präsentations-Exportdialog bietet eine Option, diese schrittweisen Folien beim Export zu einer einzigen finalen Folie zusammenzufassen; sie gilt auch für ein Handout-PDF (2, 4 oder 6 Folien pro A4-Seite). **`-+` ist kein Folientrenner:** wird er anstelle von `--!` verwendet, um inhaltlich neue/andere Folien einzuleiten, sammelt sich der gesamte bisherige Inhalt auf einer einzigen, zunehmend überfüllten Folie an, statt eine neue zu beginnen -- für einen echten Folienwechsel immer `--!` verwenden.
- **pagebreak**: `--!` auf einer eigenen Zeile erzwingt einen harten Seiten-/Folienumbruch an dieser Stelle -- der Marker, um in einer Präsentation gezielt eine **neue** Folie zu beginnen.
- **sectionmark**: `--# Abschnittsname` setzt den aktuellen Abschnittsnamen für die Footer-Navigation in Präsentationen. Alles nach `--# ` bis Zeilenende wird als Abschnittstitel übernommen.
- **slidechromeoff**: `--hf` auf einer eigenen Zeile blendet auf der aktuellen Folie Mini-Header und Footer (Phasenübersicht + Folienzähler) aus, ohne das globale Präsentationslayout zu verändern -- nützlich für Folien mit wenig Platz.
- **soft_section_break**: `--` auf einer eigenen Zeile markiert einen Abschnittswechsel ohne zusätzlichen vertikalen Abstand. Abschnitte halten im Druck zusammen: Passt ein Abschnitt nicht mehr auf die Seite, beginnt er auf der nächsten. Ohne ein einziges `--` fließt das Blatt frei über die Seiten; Aufgaben bleiben dabei bei ihrem Antwortfeld. Ein Abschnitt, der länger als eine Seite ist, beginnt trotzdem auf einer neuen Seite -- lange Abschnitte deshalb mit weiteren `--` teilen. Die normale Markdown-Trennlinie `---` ist demgegenüber **kein** Blattwerk-Kontrollmarker, sondern gewöhnliches Markdown: eine sichtbare Linie mit etwas Abstand, ohne Abschnittswechsel.
- **vspacer**: `-=<css-länge>` (z. B. `-=0.5cm`, `-=2,5mm`, `-=20px`) erzeugt vertikalen Abstand in voller Seiten-/Spaltenbreite -- nützlich zum manuellen Feintuning des Layouts.

## 8. Geometry im Detail (`:::geometry`)

### Blockoptionen

`:::grid` und `:::geometry` unterstützen die Option `line=solid|dashed` (Standard: `solid`), die den Linienstil des Rasterhintergrunds selbst steuert -- unabhängig vom gleichnamigen `line`-Feld von `pairs`/`functions` auf Objektebene (siehe unten), das nur die einzelne Strecke bzw. den einzelnen Graphen betrifft. Nur `:::geometry` hat zusätzlich `background=none|lines|dots` (Standard `none`) -- ohne Angabe bleibt die Fläche leer, `lines` zeichnet dasselbe Karoraster wie `:::grid`, `dots` ein Punktraster.

Erlaubte `line`-Werte: `dashed`, `solid`.

### `circles`

Ein Vollkreis (bzw. eine Ellipse) oder ein Kreisbogen um den Mittelpunkt `cx`/`cy` mit Radius `r` (kein `col`/`row`-Alias für `cx`/`cy`). Im Achsenmodus mathematische Koordinaten, mit `step_x`/`step_y`-Skalierung je Achse -- bei unterschiedlichem `step_x`/`step_y` entsteht dadurch bewusst eine Ellipse statt eines verzerrten Kreises; ohne Achse direkte Rasterkoordinaten mit Ursprung unten links, genau wie bei `pairs`/`polygons`. Ohne `start_angle`/`end_angle` wird ein voller Kreis gezeichnet; sind beide gesetzt (Grad, `0°` = Osten/positive x-Achse, wachsend entgegen dem Uhrzeigersinn -- wie der Einheitskreis in der Schulmathematik), wird stattdessen nur der Bogen von `start_angle` bis `end_angle` gezeichnet, immer aufsteigend; ist `end_angle` kleiner als `start_angle`, läuft der Bogen über 360° hinweg weiter (der "lange Weg" um den Kreis). Sind `start_angle`/`end_angle` gleich (auch modulo 360°, z. B. `0`/`360`), wird ebenfalls ein voller Kreis gezeichnet. Ist NUR einer der beiden Winkel gesetzt (oder ist einer von beiden zwar gesetzt, aber kein gültiger Zahlenwert), wird der gesamte Eintrag nicht gerendert (Validator-Warnung `AN018`). Der Bogenpfad selbst wird nicht geschlossen -- eine gesetzte `fill`-Farbe erzeugt daher ein Kreissegment (Bogen plus gerade Sehne zwischen den Endpunkten), kein Tortenstück. `label`, `color`, `thickness`, `fill` wie bei `polygons`. Ein Eintrag mit fehlendem oder ungültigem `cx`/`cy`/`r` (`r` muss positiv sein) wird ebenfalls nicht gerendert (`AN018`).

Erlaubte Keys: `color`, `cx`, `cy`, `end_angle`, `fill`, `label`, `r`, `show`, `start_angle`, `thickness`.

### `functions`

Funktionsgraphen (nur im Achsenmodus -- anders als `pairs`/`sequence` bleibt `functions` bewusst axis-only, da ein Funktionsgraph ohne mathematisches Koordinatensystem nicht definiert ist; ohne aktiven Achsenmodus wird `functions` als Warnung `AN015` gemeldet). `expr` ist der auszuwertende Funktionsterm, `domain` der Definitionsbereich als `min:max` (Standard `-10:10`, auch `min..max` erlaubt). `label` beschriftet den Graphen am rechten (letzten sichtbaren) Kurvenende. `line: dashed` zeichnet den Graphen gestrichelt (Standard `solid`; ungültige Werte meldet `AN012`, wie bei `pairs`). `color`/`thickness` wie bei `points`.

Erlaubte Keys: `color`, `domain`, `expr`, `label`, `line`, `show`, `thickness`.

### `pairs`

Einzelne Strecken zwischen zwei Punkten (`x1,y1` nach `x2,y2`). Im Achsenmodus (`axis=true`) mathematische Koordinaten, sonst Rasterkoordinaten mit Ursprung unten links (`(0, 0)`, y nach oben) -- praktisch z. B. für Flächenmodell-Skizzen (Rechtecke mit beschrifteten Seiten), die kein echtes Koordinatensystem brauchen. `label` beschriftet die Strecke am Streckenmittelpunkt. `line=solid|dashed` (Standard bei fehlendem/ungültigem Wert: `dashed`) steuert den Linienstil dieser einzelnen Strecke -- eine eigene, von der Block-Option `line` unabhängige Ebene; ein ungültiger Wert wird als `AN012` gemeldet. `color`/`thickness` wie bei `points`.

Erlaubte Keys: `color`, `label`, `line`, `show`, `thickness`, `x1`, `x2`, `y1`, `y2`.

### `points`

Einzelne markierte Punkte im Raster. Im Achsenmodus (`axis=true`) werden `x`/`y` als mathematische Koordinaten interpretiert, sonst `col`/`row` (bzw. `x`/`y` als Alias) als Rasterkoordinaten mit Ursprung unten links (`(0, 0)`, `row` zählt nach oben) -- wie bei allen anderen Sektionen. `label` beschriftet den Punkt. `color` (beliebiger CSS-Farbwert) und `thickness` (positive Zahl) sind optional -- fehlt einer der beiden oder ist er ungültig, fällt der Punkt auf den bisherigen Theme-Standard zurück, ohne den Build zu blockieren (Warnung `AN013`/`AN014`).

Erlaubte Keys: `col`, `color`, `label`, `row`, `show`, `thickness`, `x`, `y`.

### `polygons`

Beliebige geschlossene Vielecke über `vertices:` (Liste von mindestens 3 `{x, y}`-Objekten -- kein `col`/`row`-Alias auf Eckpunkt-Ebene). Im Achsenmodus mathematische Koordinaten je Eckpunkt, sonst Rasterkoordinaten mit Ursprung unten links, genau wie bei `pairs`. Ist auch nur EIN Eckpunkt fehlerhaft (fehlendes/nicht-numerisches `x`/`y`) oder hat `vertices` weniger als 3 Einträge, wird das GESAMTE Polygon nicht gerendert (keine automatische Reparatur einzelner Eckpunkte) -- der Validator meldet das als `AN017`. Das Polygon wird immer geschlossen gezeichnet (letzter Eckpunkt verbindet sich automatisch mit dem ersten); für offene Linienzüge siehe `sequence`. `label` wird am echten Flächenschwerpunkt platziert (nicht am Eckpunkt-Mittelwert -- bei konkaven Vielecken ein spürbarer Unterschied). Selbstüberschneidende Polygone werden ohne weitere Prüfung genau so gezeichnet, wie angegeben; der Flächenschwerpunkt ist für solche Konturen kein physikalisch eindeutiger Wert, sondern nur ein konsistenter Label-Anker. `fill` (beliebiger CSS-Farbwert, Standard: keine Füllung) füllt die Fläche; `color`/`thickness` wie bei `points`.

Erlaubte Keys: `color`, `fill`, `label`, `show`, `thickness`, `vertices`.

### `sequence`

Eine Liste aus `x`/`y`-Punkten, die als sortierte Polylinie verbunden werden. Im Achsenmodus (`axis=true`) mathematische Koordinaten, sonst Rasterkoordinaten mit Ursprung unten links (`(0, 0)`, y nach oben), ganz ohne sichtbares Koordinatenkreuz. `color`/`thickness` gelten für die Verbindungslinie selbst, nicht für einzelne Punktmarkierungen.

Erlaubte Keys: `color`, `label`, `show`, `thickness`, `x`, `y`.

### `construction`

Konstruktionen wie in GeoGebra: Unter `construction: |` steht je Zeile eine Anweisung `Name = Befehl(Argumente)`, Blattwerk rechnet und zeichnet. Freie Punkte sind Koordinaten `A = (1, 2)` (mit Achse mathematisch, sonst Rasterzellen ab links unten), Zahlen stehen für sich (`r = 3`, Winkel `40°`), Dezimalzahlen mit Punkt (`2.5`), weil das Komma Argumente trennt. Ohne Namen wird ein Objekt nur gezeichnet (`Strecke(A, B)`). Namen gelten ab ihrer Zeile, Befehle sind deutsch, Groß-/Kleinschreibung egal, Umlaute dürfen als ae/oe/ue/ss stehen. Wo eine Zahl erwartet wird, darf auch eine Strecke (ihre Länge) oder ein Winkel (sein Gradmaß) stehen, und es lässt sich rechnen: `Kreis(M, Länge(A, B) / 2)`. Winkel zählen gegen den Uhrzeigersinn: `Winkel(B, A, C)` ist im Dreieck ABC der Innenwinkel α. Gibt es mehrere Lösungen (Schnittpunkte, Tangenten, Dreieck im SsW-Fall), sind sie von links nach rechts geordnet (bei gleichem x von unten nach oben): `S, T = Schneide(k, g)` verteilt sie auf Namen, `Schneide(k, g, 2)` wählt die zweite, ohne Namen erscheinen alle. Das Bild eines benannten Vielecks unter einer Abbildung bekommt Bildpunkte `A'`, `B'` …, die danach benutzbar sind. `%` vor einer Zeile zeigt das Objekt nur in der Lösung, `§` nur im Arbeitsblatt. Fehlerhafte Zeilen werden nicht gezeichnet; der Validator nennt die Zeile im Block und nur die Ursache, Folgezeilen schweigen (`GK001`-`GK012`). Grenzen: keine Ortslinien und keine Kegelschnitte außer Kreisen; Namen gelten nur im eigenen Block; bei ungleichen `step_x`/`step_y` werden Kreise zu Ellipsen (Warnung `GK011`).

Benannte Angaben dürfen griechisch geschrieben werden (`α` = `alpha`, `β` = `beta`, `γ` = `gamma`); die Nummer einer Lösung steht als letztes Argument oder als `n=`.

#### Darstellung hinter `|`

`hidden` rechnet ein Hilfsobjekt, ohne es zu zeichnen. `arcs` zeichnet einen Kreis nur als kurze Zirkelbögen an den Punkten, die auf ihm liegen. `line=dashed` strichelt, `color=`, `thickness=` und `fill=` wie bei den übrigen Sektionen. `marks=1`, `2` oder `3` setzt Querstriche auf Strecken bzw. Bögen an Winkeln (gleich lange Strecken, gleiche Winkel). Punkte tragen ihren Namen; `label=""` blendet ihn aus, `label="Text"` beschriftet jedes Objekt. `label==` schreibt das Maß hin (Länge, Winkel ganzzahlig in Grad, Fläche, Radius), `label=?` macht es im Arbeitsblatt zur Schreiblinie und zeigt es in der Lösung; ein Text darf Lücken enthalten (`label="b = %{6 cm}"`). Die Einheit setzt die Blockoption `unit`. Ein Winkelmaß steht immer im Winkel, zwischen den Schenkeln; der Bogen wächst dafür so weit, dass das Maß in ihm steht (nur bei sehr spitzen Winkeln steht es dahinter). Rechte Winkel erscheinen als Bogen mit Punkt, außer ihr Maß steht da oder ist eine Lücke (der Punkt würde die Lücke verraten). Passt eine Angabe nicht zum Objekt (etwa `marks` an einem Kreis), warnt `GK009`.

Stilangaben: `hidden`, `arcs`, `line`, `color`, `thickness`, `fill`, `marks`, `label`.

#### Befehle

Die Beispiele setzen diese Objekte voraus:

```text
A = (1, 1)
B = (7, 1)
C = (3, 5)
P = (8, 4)
M = (4, 3)
g = Gerade(A, B)
s = Strecke(A, C)
k = Kreis(M, 2)
V = Vieleck(A, B, C)
```

##### Punkte

| Form | Bedeutung | Beispiel |
| --- | --- | --- |
| `Punkt(P, länge, winkel)` | Punkt im Abstand `länge` von P in Richtung `winkel` (0° nach rechts, gegen den Uhrzeigersinn). | `Q = Punkt(A, 4, 30°)` |
| `Punkt(k, winkel)` | Punkt auf dem Kreis k in Richtung `winkel` vom Mittelpunkt aus. | `Q = Punkt(k, 45°)` |
| `Punkt(s, anteil)` | Punkt auf der Strecke s beim Anteil 0 (Anfang) bis 1 (Ende). | `Q = Punkt(s, 0.25)` |
| `Mittelpunkt(A, B)` | Mitte der Strecke AB. | `Mab = Mittelpunkt(A, B)` |
| `Mittelpunkt(s)` | Mitte der Strecke s. | `Ms = Mittelpunkt(s)` |
| `Mittelpunkt(k)` | Mittelpunkt des Kreises oder Bogens k. | `Mk = Mittelpunkt(k)` |
| `Schneide(a, b)` | Schnittpunkte zweier Linien, Kreise oder Vielecke; Strecken, Strahlen und Bögen nur innerhalb ihrer Grenzen. Mehrere Schnittpunkte: von links nach rechts (bei gleichem x von unten), wählen mit `Schneide(a, b, 2)` oder `S, T = Schneide(a, b)`. | `S, T = Schneide(k, Gerade(A, M))` |
| `Lotfußpunkt(P, g)` | Fußpunkt des Lots von P auf die Gerade durch g. | `F = Lotfußpunkt(C, g)` |
| `Schwerpunkt(A, B, C)` | Schnittpunkt der Seitenhalbierenden des Dreiecks ABC. | `S = Schwerpunkt(A, B, C)` |
| `Umkreismittelpunkt(A, B, C)` | Schnittpunkt der Mittelsenkrechten des Dreiecks ABC. | `U = Umkreismittelpunkt(A, B, C)` |
| `Inkreismittelpunkt(A, B, C)` | Schnittpunkt der Winkelhalbierenden des Dreiecks ABC. | `I = Inkreismittelpunkt(A, B, C)` |
| `Höhenschnittpunkt(A, B, C)` | Schnittpunkt der Höhen des Dreiecks ABC. | `H = Höhenschnittpunkt(A, B, C)` |
| `Dreieckspunkt(A, B, …)` | Dritte Ecke C des Dreiecks über der Grundseite c = AB aus genau zwei der Angaben `a`, `b`, `α`, `β`, `γ` (auch `alpha`, `beta`, `gamma`); C liegt links von A→B. Hat SsW zwei Lösungen, wählt `n=2` die zweite. | `Q = Dreieckspunkt(A, B, a=5, b=4)` |

##### Linien

| Form | Bedeutung | Beispiel |
| --- | --- | --- |
| `Strecke(A, B)` | Strecke von A nach B. | `c = Strecke(A, B)` |
| `Gerade(A, B)` | Gerade durch A und B (über die ganze Zeichenfläche). | `h = Gerade(A, C)` |
| `Strahl(A, B)` | Strahl ab A durch B. | `r = Strahl(A, C)` |
| `Vektor(A, B)` | Pfeil von A nach B (auch für `Verschiebe`). | `v = Vektor(A, M)` |
| `Senkrechte(P, g)` | Gerade durch P, senkrecht zu g. | `l = Senkrechte(C, g)` |
| `Parallele(P, g)` | Gerade durch P, parallel zu g. | `p = Parallele(C, g)` |
| `Parallele(g, abstand)` | Parallele zu g im Abstand `abstand`, links der Richtung von g (negativ: rechts). | `p = Parallele(g, 2)` |
| `Mittelsenkrechte(A, B)` | Mittelsenkrechte der Strecke AB. | `m = Mittelsenkrechte(A, B)` |
| `Mittelsenkrechte(s)` | Mittelsenkrechte der Strecke s. | `m = Mittelsenkrechte(s)` |
| `Winkelhalbierende(A, S, B)` | Winkelhalbierende des Winkels bei S von SA gegen den Uhrzeigersinn bis SB, als Strahl ab S. | `w = Winkelhalbierende(B, A, C)` |
| `Tangente(P, k)` | Tangenten von P an den Kreis k: zwei von außen (Reihenfolge nach ihren Berührpunkten), eine, wenn P auf k liegt. | `t1, t2 = Tangente(P, k)` |
| `Höhe(A, B, C)` | Höhe von A auf die Gerade BC, als Strecke bis zum Fußpunkt. | `ha = Höhe(A, B, C)` |
| `Seitenhalbierende(A, B, C)` | Strecke von A zur Mitte von BC. | `sa = Seitenhalbierende(A, B, C)` |

##### Kreise

| Form | Bedeutung | Beispiel |
| --- | --- | --- |
| `Kreis(M, r)` | Kreis um M mit Radius r (auch eine Strecke als Radius). | `k1 = Kreis(A, 3)` |
| `Kreis(M, A)` | Kreis um M durch A. | `k1 = Kreis(M, A)` |
| `Kreis(A, B, C)` | Kreis durch A, B und C. | `k1 = Kreis(A, B, C)` |
| `Umkreis(A, B, C)` | Umkreis des Dreiecks ABC. | `u = Umkreis(A, B, C)` |
| `Inkreis(A, B, C)` | Inkreis des Dreiecks ABC. | `i = Inkreis(A, B, C)` |
| `Thaleskreis(A, B)` | Kreis mit der Strecke AB als Durchmesser. | `th = Thaleskreis(A, B)` |
| `Kreisbogen(M, A, B)` | Bogen um M mit Radius MA, gegen den Uhrzeigersinn von A bis zur Richtung von B. | `b1 = Kreisbogen(A, B, C)` |
| `Kreissektor(M, A, B)` | Wie `Kreisbogen`, mit den Radien zum Mittelpunkt (Tortenstück). | `ks = Kreissektor(A, B, C)` |

##### Flächen

| Form | Bedeutung | Beispiel |
| --- | --- | --- |
| `Vieleck(A, B, C, …)` | Vieleck mit den Ecken in dieser Reihenfolge (mindestens drei). | `D = Vieleck(A, B, P, C)` |
| `Vieleck(A, B, n)` | Regelmäßiges n-Eck über der Seite AB, links von A→B. | `Q6 = Vieleck(A, B, 6)` |

##### Abbildungen

| Form | Bedeutung | Beispiel |
| --- | --- | --- |
| `Spiegle(objekt, g)` | Achsenspiegelung an der Geraden durch g. | `V2 = Spiegle(V, Gerade(C, P))` |
| `Spiegle(objekt, Z)` | Punktspiegelung am Punkt Z. | `A2 = Spiegle(A, M)` |
| `Drehe(objekt, winkel, Z)` | Drehung um Z gegen den Uhrzeigersinn. | `V2 = Drehe(V, 90°, A)` |
| `Verschiebe(objekt, v)` | Verschiebung um den Vektor v. | `k2 = Verschiebe(k, Vektor(A, B))` |
| `Verschiebe(objekt, A, B)` | Verschiebung um den Pfeil von A nach B. | `k2 = Verschiebe(k, A, C)` |
| `Streckung(objekt, Z, k)` | Zentrische Streckung an Z mit dem Faktor k (negativ: über Z hinaus). | `V2 = Streckung(V, A, 0.5)` |

##### Maße

| Form | Bedeutung | Beispiel |
| --- | --- | --- |
| `Winkel(A, S, B)` | Winkel bei S von SA gegen den Uhrzeigersinn bis SB, mit Winkelbogen (90° als Quadrat mit Punkt). | `α = Winkel(B, A, C)` |
| `Länge(A, B)` | Abstand der Punkte A und B (Zahl). | `d = Länge(A, B)` |
| `Länge(s)` | Länge der Strecke s (Zahl). | `d = Länge(s)` |
| `Abstand(P, Q)` | Abstand zweier Punkte (Zahl). | `d = Abstand(A, C)` |
| `Abstand(P, g)` | Abstand von P zur Geraden durch g (Zahl). | `d = Abstand(C, g)` |
| `Fläche(V)` | Flächeninhalt des Vielecks V (Zahl). | `f = Fläche(V)` |
| `Fläche(k)` | Flächeninhalt des Kreises k (Zahl). | `f = Fläche(k)` |
| `Umfang(V)` | Umfang des Vielecks V (Zahl). | `u1 = Umfang(V)` |
| `Umfang(k)` | Umfang des Kreises k (Zahl). | `u1 = Umfang(k)` |

##### Zahlen

| Form | Bedeutung | Beispiel |
| --- | --- | --- |
| `x(P)` | x-Koordinate von P. | `q = x(A)` |
| `y(P)` | y-Koordinate von P. | `q = y(A)` |
| `wurzel(z)` | Quadratwurzel. | `q = wurzel(2)` |
| `sin(winkel)` | Sinus (Winkel in Grad). | `q = sin(30°)` |
| `cos(winkel)` | Kosinus (Winkel in Grad). | `q = cos(60°)` |
| `tan(winkel)` | Tangens (Winkel in Grad). | `q = tan(45°)` |

#### Beispiel

```markdown
:::geometry width=12 height=8 scale=1cm unit=cm
construction: |
  A = (2, 1.5)
  B = (9, 1.5)
  C = Dreieckspunkt(A, B, a=5, b=6)
  V = Vieleck(A, B, C)
  c = Strecke(A, B) | label==
  α = Winkel(B, A, C) | label=?
  % U = Umkreismittelpunkt(A, B, C)
  % u = Umkreis(A, B, C) | line=dashed
:::
```

### Repräsentatives Beispiel

```markdown
:::geometry width=20 height=20 background=lines axis=true origin="10,10"
points:
  - {x: 2, y: 3, label: "A", color: "#2563eb", thickness: 2}
pairs:
  - {x1: 0, y1: 0, x2: 4, y2: 4, line: dashed, label: "Strecke g"}
functions:
  - {expr: "x^2", domain: "-3:3", label: "f(x) = x^2", color: "#dc2626", thickness: 1.5}
:::
```

Flow-Style-YAML (`{key: value, ...}` auf einer Zeile) ist die in den Blattwerk-Beispielen übliche Schreibweise für Geometry-Einträge -- Block-Style (`key:` mit eingerückten Folgezeilen) ist gleichwertig und wird identisch geparst. `axis=true` **und** ein gültiges `origin` sind zusammen nötig, damit `functions` überhaupt gerendert wird und `points`/`pairs` als Mathe-Koordinaten statt Rasterkoordinaten interpretiert werden (siehe Besonderheit bei `axis`/`origin` oben).

## 9. Sichtbarkeitsmarker in Antwortinhalten

Für textbasierte Antwort-Blocktypen (`lines`, `grid`, ...) steuern Zeilenmarker `§`/`%`/`&` (am Zeilenanfang) bzw. Inline-Token `§{...}`/`%{...}`/`&{...}` (mitten in der Zeile), ob ein Textteil nur im Arbeitsblatt, nur in der Lösung oder in beiden erscheint. Text ohne Marker ist standardmäßig in beiden Modi sichtbar.

## 10. Inline-Formatierung

Text im Editor markieren und eine Marker-Taste drücken formatiert die Auswahl direkt -- ohne Auswahl tippt dieselbe Taste normalen Text. Dieselbe Syntax funktioniert überall, wo Markdown-Text vorkommt (Absätze, Antwortfelder, Kurzentwurf-Zellen), da sie zentral in `blattwerk/core/inline_markup/` interpretiert wird.

- ***kursiv* -> **fett** -> ***fett und kursiv*****: `*text*` kursiv, `**text**` fett, `***text***` fett und kursiv zugleich -- im Editor per Auswahl markieren und wiederholt `*` drücken: erster Druck kursiv, zweiter fett, dritter fett+kursiv, vierter entfernt die Formatierung wieder.
- **_kursiv_ -> __unterstrichen__**: `_text_` kursiv (Alias zu `*text*`), `__text__` unterstrichen -- im Editor per Auswahl markieren und wiederholt `_` drücken: erster Druck kursiv, zweiter unterstrichen, dritter entfernt die Formatierung wieder. Anders als bei `*` bedeutet der doppelte Marker hier **nicht** Fett, sondern Unterstreichung.
- **==Hervorhebung==**: `==text==` hebt Text farbig hervor (`<mark>`). Im Editor markiert ein Tastendruck auf `=` die Auswahl direkt mit `==...==`; erneutes Drücken entfernt die Hervorhebung wieder. Die Farbe richtet sich im Arbeitsblatt/in der Präsentation nach dem aktiven Farbprofil, in Kurzentwurf-Dokumenten ist sie fest (Kurzentwurf hat kein eigenes Farbprofil).
- **~tief~ / ~{tief}**: `~x` (einzelnes Zeichen) oder `~{mehrere Zeichen}` stellt Text tief -- z. B. für chemische Formeln wie `H~2` oder `H~{2}O`. Im Editor fügt ein Tastendruck auf `~` bei einzeichiger Auswahl das Präfix ohne Klammern ein, bei mehrzeichiger Auswahl automatisch mit Klammern.
- **~~durchgestrichen~~**: `~~text~~` streicht Text durch. Im Editor: dieselbe `~`-Taste wie für Tiefstellung, aber ein zweiter Druck auf eine bereits tiefgestellte Auswahl eskaliert zu Durchstreichen; erneutes Drücken entfernt die Formatierung wieder.
- **^hoch^ / ^{hoch}**: `^x` (einzelnes Zeichen) oder `^{mehrere Zeichen}` stellt Text hoch -- z. B. für Exponenten wie `x^2` oder `x^{23}`. Im Editor fügt ein Tastendruck auf `^` bei einzeichiger Auswahl das Präfix ohne Klammern ein, bei mehrzeichiger Auswahl automatisch mit Klammern; erneutes Drücken entfernt die Formatierung wieder.
- **`code`**: `` `code` `` stellt kurzen Text als Inline-Code dar (Monospace-Schrift). Markup-Zeichen innerhalb der Backticks (`*`, `_`, `==`, ...) werden dabei **nicht** ausgewertet.
- **``` / code / ```**: Ein mit ` ``` ` auf eigener Zeile eingeleiteter und beendeter Block stellt mehrzeiligen Text als Codeblock dar. Im Editor fügt ein Tastendruck auf `` ` `` bei mehrzeiliger Auswahl automatisch die Fence-Zeilen vor und nach der Auswahl ein.
- **||spoiler||**: `||text||` versteckt Text hinter einer Markierung derselben Farbe wie der Text selbst -- lesbar erst, wenn die Stelle im PDF markiert/kopiert wird. Im Editor markiert ein Tastendruck auf `|` die Auswahl direkt mit `||...||`; erneutes Drücken entfernt den Spoiler wieder.
- **%%Kommentar%%**: `%%Text%%` markiert einen Autor:innen-Kommentar: der eingeschlossene Text erscheint in **keiner** Ausgabe (weder Vorschau noch PDF) und darf beliebiges Markup oder Formeln enthalten, ohne dass diese ausgewertet werden. Einzige Ausnahme: Im PPTX-Export einer Präsentation werden alle Kommentare einer Folie zu ihren **Sprechernotizen** (im Präsentatormodus sichtbar), auch bei Bild-Folien; jede Schrittfolie (`-+`) zeigt die Notizen der ganzen Folie. Steht in einer Zeile nur ein Kommentar (auch ein mehrzeiliger), zählt diese Zeile gar nicht: Sie trennt keinen Absatz und hinterlässt keine Leerzeile -- auch nicht im Kurzentwurf. Solche Zeilen sind auch nie Struktur: Ein mehrzeiliger Kommentar darf ganze Blöcke samt `:::`-Zeilen, Kontrollmarker wie `-+` oder `--!` und im Kurzentwurf `#phase`-, `S>`- oder `---`-Zeilen auskommentieren. Ein `%%` ohne passendes schließendes `%%` wird als normaler Text behandelt (keine Formatierung, aber auch kein Verschlucken nachfolgenden Inhalts) und als Diagnose-Hinweis gemeldet. Im Editor kommentiert ein Tastendruck auf `%` die Auswahl direkt mit `%%...%%` aus; erneutes Drücken entfernt den Kommentar wieder. Sind mehrere Zeilen markiert, wird jede Zeile einzeln aus- bzw. -- wenn sie schon auskommentiert war -- wieder einkommentiert; ohne Auswahl tippt `%` ein normales Zeichen.
- **!!Bestimme!!**: `!!Text!!` markiert einen Aufgaben-Operator (z. B. `!!Bestimme!! die Nullstellen.`) -- sichtbar identisch zu `**fett**`, aber zusätzlich semantisch als Operator erkennbar. Wird im Frontmatter ein `Fach` mit passender Operatoren-Datei (`data/operatoren/`) verwendet, erklärt eine Operatorentabelle `:::operators:::` die verwendeten Operatoren -- sie wird nicht mehr automatisch angehängt, sondern steht dort, wo du den Block setzt (Warnung `OPR004`, wenn Operatoren ohne Tabelle bleiben). Aktuell ohne eigene Editor-Taste -- von Hand eingetippt.
- **??Begriff|Erklärung??**: `??Begriff|Erklärung??` ist eine Worterklärung als sprachliche Hilfe: der Begriff bleibt normal im Text (mit gepunkteter Unterstreichung), die Erklärung erscheint klein am rechten Seitenrand des Arbeitsblatts, ungefähr auf Höhe des Absatzes, in dem der Begriff steht (keine zeilengenaue Zuordnung; mehrere Erklärungen im selben Absatz stehen in Textreihenfolge untereinander). Sobald ein Arbeitsblatt mindestens eine Worterklärung enthält, wird rechts eine Randspalte reserviert und der Text entsprechend schmaler. Begriff und Erklärung sind reiner Text -- innerhalb von `??...??` wird kein weiteres Markup ausgewertet (`*x*` bleibt `*x*`). `|` trennt Begriff und Erklärung und muss genau einmal vorkommen; ein wörtliches `|` schreibt man `\|`, ein wörtliches `??` schreibt man `\??` (auch außerhalb einer Worterklärung). Fehlendes oder doppeltes `|` sowie ein leerer Begriff oder eine leere Erklärung sind ein Fehler (`IM002`) und blockieren den Export. Passt eine Erklärung nicht mehr vollständig auf die Seite ihres Absatzes, wird sie nicht abgeschnitten, sondern setzt sich im Rand der Folgeseite fort (endet das Dokument dort, entsteht dafür eine zusätzliche Seite); der Export meldet nach dem Rendern eine Warnung (`IM003`). Worterklärungen in Tabellenzellen werden nicht unterstützt (die Erklärung erscheint dort nicht, der Export warnt mit `IM003`); in `:::columns` funktioniert sie in der letzten Spalte (sie erreicht den rechten Seitenrand), in allen anderen Spalten erscheint sie nicht (ebenfalls `IM003`). In Präsentationen und im Kurzentwurf wird nur der Begriff angezeigt. Aktuell ohne eigene Editor-Taste -- von Hand eingetippt.
- **`-<Comic Neue-#rot-14> Text -<>`**: `-<…>` setzt Schrift, Größe und Farbe für einen Textbereich, `-<>` beendet ihn. Die Angaben stehen durch `-` getrennt in beliebiger Reihenfolge: eine Zahl ist die Größe in Punkt (`12`, `10,5`), `#rot`/`#red`, `#blau`, `#gruen`, `#gelb`, `#orange`, `#lila`, `#rosa`, `#braun`, `#grau`, `#schwarz`, `#weiss`, `#tuerkis` (auch englisch) oder ein Hex-Wert wie `#c62828` ist die Farbe, alles andere ist eine Schrift mit ihrem Namen aus dem Schriftmenü (`Arial`, `Times New Roman`, `Comic Neue` …; Namen mit `-` in Anführungszeichen). Beispiele: `-<20> groß -<>`, `-<Andika-#blau> Aufgabe 1 -<>`. Bereiche lassen sich verschachteln; ein innerer Bereich übernimmt alles, was er nicht selbst festlegt (`-<Arial-#rot> a -<20> b -<> -<>`: b ist Arial, rot und 20 pt). Je Art ist nur eine Angabe erlaubt. Ein Bereich muss im selben Absatz enden -- vor einer Leerzeile, einem neuen Listenpunkt, einer Tabellenzelle oder dem Blockende. In Code, Formeln und Kommentaren bleibt `-<…>` wörtlich; ein wörtliches `-<` außerhalb davon schreibt man `\-<`. Formeln innerhalb eines Bereichs werden mit eingefärbt und vergrößert. Fehler (unbekannte Schrift oder Farbe, doppelte Angabe, nicht geschlossener Bereich) meldet `IM004`.

<!--
Automatisch generiert aus blattwerk/core/markdown_conventions.py.
NICHT VON HAND BEARBEITEN.
Neu erzeugen: python tools/docs/generate_authoring_guides.py
-->

# Kurzentwurf erstellen

Kurzentwurf ist ein eigener Blattwerk-Dokumenttyp mit einer **eigenen DSL** -- nicht dem `:::`-Blockdialekt aus der Arbeitsblatt-/Präsentations-Anleitung. Diese Anleitung wird automatisch aus dem Code erzeugt (`blattwerk/core/markdown_conventions.py`). Fehlermeldungen tragen stabile Codes wie `KZF011`/`KZF152` -- die vollständige Liste steht in [`docs/nutzer/VALIDATOR.md`](VALIDATOR.md#kurzentwurf-dsl-kzf). Reine Schreibkonventionen und didaktische Empfehlungen (keine Korrektheitsregeln) stehen separat in [`docs/nutzer/EMPFEHLUNGEN_STIL_KURZENTWURF.md`](EMPFEHLUNGEN_STIL_KURZENTWURF.md).

## 1. Schnellstart

```markdown
---
document_type: kurzentwurf
Stundenthema: Neuer Kurzentwurf
Lerngruppe: Klasse eintragen
start: 08:00
Material:
    - Material eintragen
---

#einstieg t=10
S> Leitfrage als Problem, das mit dem Vorwissen noch nicht lösbar ist
A>
s< formulieren erste Vermutungen zur Leitfrage.
ant< - Ich vermute, dass ...
      - Das liegt bestimmt an ...
U> LSG; Tafel

#erarbeitung t=20
S> Fachlichen Lernschritt eintragen
%% Kommentar: nur im Quelltext sichtbar, erscheint nicht im Export. %%
A>
s< bearbeiten die Leitfrage mithilfe des Materials.
U> GA; Arbeitsblatt eintragen

---
S> Lösungswege vergleichen
A>
s< vergleichen ihre Ergebnisse mit einer Nachbargruppe.
ant< Wir haben das anders gelöst, weil ...
U> SSG
```

## 2. Frontmatter/Identitäts-Metadaten

Titel, Untertitel und globale Startzeit können sowohl im YAML-Frontmatter (`---`-Block) als auch als einzelne `@title:`/`@subtitle:`/`@start:`-Metazeilen im Dokument gesetzt werden -- beide Varianten verstehen dieselben deutschen/englischen Alias-Schreibweisen (z. B. `Stundenthema` für den Titel, `Lerngruppe` für den Untertitel).

Akzeptierte Schlüssel (alle gleichwertig, case-insensitiv): `lerngruppe`, `start`, `start_time`, `startuhrzeit`, `startzeit`, `stundenthema`, `subtitle`, `title`.

## 3. Phasen

Ein Kurzentwurf gliedert sich in `#phase`-Abschnitte. Wichtig: der nach `#` getippte Hashtag ist **nicht** derselbe Text wie der Anzeigename der Phase (siehe Tabelle unten) -- z. B. heißt die Phase `Ergebnissicherung`, aber der Hashtag lautet `#sicherung`, und `Didaktische Reserve` ist `#reserve`. `t=<minuten>` gibt die Dauer der Phase an und ist optional; ohne Zeitangaben wird die Phase ohne Zeitlabel gerendert. `Hausaufgabe` und `Didaktische Reserve` benötigen nie ein `t=...` (fließen nicht in die Zeitrechnung ein). Zusätzlich gibt es `start=HH:MM` als optionales Attribut im `#phase`-Header: das steuert **nicht** die Zeitberechnung, sondern ist nur ein Plausibilitäts-Check gegen die aus `t=` fortlaufend berechnete Startzeit -- weicht `start=` davon ab, wird es ignoriert und es erscheint lediglich die Warnung `KZF136`. Jede Phase darf mehrfach im selben Dokument vorkommen (Wiederholungen werden automatisch mit römischen Ziffern durchnummeriert, z. B. "Erarbeitung I"/"Erarbeitung II") und es gibt **keine** vorgeschriebene Reihenfolge der Phasen -- sie können in beliebiger, auch wiederholter Abfolge auftreten. Einzige Ausnahme (Spalte "Platz im Verlauf"): Die `Didaktische Reserve` gehört an die Stelle, an der sie inhaltlich stattfinden würde, und darf den Verlauf nicht beenden -- sonst erscheint die Warnung `KZF049`. Eine `Hausaufgabe` danach zählt dabei nicht mit.

| Anzeigename | Hashtag | Braucht `t=`? | Platz im Verlauf |
|---|---|---|---|
| `Einstieg` | `#einstieg` | ja | beliebig |
| `Erarbeitung` | `#erarbeitung` | ja | beliebig |
| `Ergebnissicherung` | `#sicherung` | ja | beliebig |
| `Vertiefung` | `#vertiefung` | ja | beliebig |
| `Hausaufgabe` | `#hausaufgabe` | nein | nach der Stunde |
| `Didaktische Reserve` | `#reserve` | nein | chronologisch im Verlauf, nie am Ende (`KZF049`) |

## 4. Zeilenmarker innerhalb einer Phase

Innerhalb einer Phase gliedern Zeilenmarker den Inhalt in drei Spalten (Lernschritte/Lernaktivitäten/Lernumgebung) plus eine Antizipations-Spur -- siehe die einzelnen Marker unten. Zusätzlich: `---` allein auf einer Zeile trennt zwei Segmente innerhalb derselben Phase; `|` allein auf einer Zeile springt ohne Werteingabe zur nächsten Spalte.

- **`S>`**: Beginnt die Spalte Lernschritte; der Inhalt steht direkt hinter `S>` auf derselben Zeile.
- **`A>`**: Schaltet die aktive Spalte auf Lernaktivitäten um, trägt aber selbst **keinen** Inhalt -- Inhalt direkt hinter `A>` auf derselben Zeile ist ungültig und löst `KZF150` aus. Der eigentliche Inhalt gehört auf eine folgende `s<`-Zeile.
- **`s<`**: Lernaktivität der Lernenden -- der eigentliche Inhalt der Spalte Lernaktivitäten, folgt typischerweise auf `A>`. Inhalt in dieser Spalte vor dem ersten `s<` löst `KZF151` aus.
- **`U>`**: Beginnt die Spalte Lernumgebung/Sozialform; Inhalt direkt hinter `U>`. Materialangaben (z. B. welches Arbeitsblatt verwendet wird) gehören strukturell ausschließlich hierhin -- keine andere Spalte ist dafür vorgesehen.
- **`ant<`**: Markiert eine antizipierte Schüler:innen-Antwort/-Reaktion zum jeweiligen Lernschritt -- **nicht nur Fehlvorstellungen**, sondern gute, neutrale wie falsche erwartete Antworten gleichermaßen. Antizipationen sind **mündliche Äußerungen im Unterrichtsgespräch**, wörtlich so, wie Lernende sie sagen würden -- keine Arbeitsergebnisse. In einem Segment mit Gesprächsform oder ohne erkennbare Sozialform sollte nach jedem `s<` ein `ant<` stehen, sonst erscheint die Warnung `KZF152`. Nennt `U>` nur Arbeitsformen (siehe Sozialformen unten), entfällt die Warnung. Gehört ausschließlich in einen `A>`-Block, direkt hinter das zugehörige `s<`: steht `ant<` vor dem ersten `s<` eines Segments oder hinter `S>`-/`U>`-Inhalt (bzw. nach einem `|`-Spaltenwechsel), erscheint die Warnung `KZF154`. Im Rendering steht jede Antizipation direkt unter dem `s<`, hinter dem sie im Quelltext steht. Jede Zeile eines `ant<`-Blocks ist eine Äußerung und wird **ohne Anführungszeichen** geschrieben (z. B. `ant< - Das sind Hundertstel.`); Blattwerk setzt „…“ selbst. Eine Klammer am Zeilenende ist eine Anmerkung: sie steht hinter dem schließenden Anführungszeichen und erscheint grau (z. B. `- Das sind Zehntel. (Fehlvorstellung)`). Trotzdem gesetzte Anführungszeichen werden ignoriert und einmal pro `ant<`-Block mit der Warnung `KZF155` gemeldet.
- **`ant>`**: **Kein** gültiger Alias von `ant<`, obwohl es vom Zeilenmarker-Muster erkannt wird -- führt immer zum Fehler `KZF153` ("Bitte ant< verwenden"). Nur `ant<` verwenden.

### Sozialformen in `U>`

Die Sozialform in `U>` entscheidet, ob ein Segment Antizipationen erwartet. Blattwerk erkennt die Kürzel und Schreibweisen aus der Tabelle als einzelne Wörter, Groß/Klein egal. Nennt `U>` nur Arbeitsformen, findet kein Unterrichtsgespräch statt und `KZF152` entfällt. Steht dort eine Gesprächsform (auch gemischt wie `EA → LSG`) oder keine erkennbare Sozialform, bleibt die Erinnerung an `ant<` bestehen.

| Kürzel | Bedeutung | Weitere Schreibweisen | Unterrichtsgespräch (`ant<` erwartet) |
|---|---|---|---|
| `LSG` | Lehrer-Schüler-Gespräch: die Lehrkraft moderiert, Lernende antworten | `Lehrer-Schüler-Gespräch`, `Unterrichtsgespräch`, `UG` | ja |
| `SSG` | Schüler-Schüler-Gespräch: Lernende geben sich gegenseitig Feedback, ohne Moderation der Lehrkraft | `Schüler-Schüler-Gespräch` | ja |
| `Plenum` | Gespräch der ganzen Lerngruppe; unscharf, besser LSG oder SSG | `Diskussion` | ja |
| `EA` | Einzelarbeit: Lernende arbeiten allein | `Einzelarbeit`, `Stillarbeit` | nein |
| `PA` | Partnerarbeit: Lernende arbeiten zu zweit | `Partnerarbeit` | nein |
| `GA` | Gruppenarbeit: Lernende arbeiten in Kleingruppen | `Gruppenarbeit` | nein |

## 5. Legacy-Erkennungs-Felder (nicht aktiv verwenden)

Diese Felder werden derzeit ausschließlich zur Erkennung älterer Kurzentwurf-Dokumente berücksichtigt (falls kein explizites `document_type: kurzentwurf` gesetzt ist). Sie steuern weder Inhalt noch Darstellung des gerenderten Kurzentwurfs und sollten für neue Dokumente nicht als funktionale DSL-Felder verwendet, sondern höchstens als rein organisatorische Notiz betrachtet werden.

- **`Dauer`**: Historische Freitext-Angabe zur geplanten Stundendauer.
- **`Kompetenzen`**: Historische Freitext-Auflistung angesprochener Kompetenzen.
- **`Material`**: Historische Materialliste. Für neue Dokumente stattdessen das YAML-Frontmatter-Feld `Material` im Schnellstart-Beispiel oben verwenden (dort aktiv gerendert).
- **`Oberthema`**: Historisches Feld für ein übergeordnetes Reihenthema.
- **`Stundentyp`**: Historisches Feld für eine Stundentyp-Bezeichnung (z. B. Einführung).
- **`Stundenziel`**: Historisches Feld für das übergeordnete Stundenziel.
- **`Teilziele`**: Historische Freitext-Auflistung von Teilzielen der Stunde.
- **`Unterrichtsbesuch`**: Historisches Feld, ursprünglich zur Kennzeichnung von Unterrichtsbesuchs-Kurzentwürfen.

## 6. Inline-Formatierung in Zellentext

Innerhalb von Zelleninhalten (Schritte/Aktivitäten/Umgebung) gilt dieselbe zentrale Inline-Formatierung wie im Arbeitsblatt-Editor -- Text markieren und eine Marker-Taste drücken. Die Hervorhebungsfarbe (`==...==`) ist in Kurzentwurf-Dokumenten fest, da Kurzentwurf kein eigenes Farbprofil hat.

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

## 7. Zeilenumbrüche und Formeln in Zellen

Zeilenumbrüche funktionieren in allen Zellen wie im Arbeitsblatt: eine Folgezeile ohne Marker erscheint in derselben Zelle in einer neuen Zeile, eine **Leerzeile** beginnt einen neuen Absatz und bleibt als Leerzeile sichtbar. Leerzeilen direkt vor einem neuen Marker, vor `---` oder vor der nächsten `#phase` bleiben wirkungslos. Ausnahme Lernaktivitäten: nach `s<` gilt jede Folgezeile als **eigener** "S:innen"-Eintrag. Soll ein Eintrag stattdessen nur in einer neuen Zeile weiterlaufen, endet die Zeile davor mit einem `\` (z. B. `s< beschreiben die Grafik \` und darunter `und vergleichen sie`). In den anderen Spalten ist das `\` unnötig und wird einfach entfernt; ein doppeltes `\\` bleibt als Text stehen.

Eine Zeile mit `- ` beginnt einen Aufzählungspunkt, `1.` oder `a)` eine nummerierte Liste. Ob eine Buchstabenliste (`a)`, `b)` … in der Quelle) als `a) …` oder `a. …` gedruckt wird, stellst du unter *Einstellungen → Dokumenttypen → Buchstabenliste (Kurzentwurf, Material)* ein (Standard `a)`).

In jeder Zelle funktionieren Formeln `$formel$` in LaTeX-Syntax (z. B. `$\frac{a}{b}$`, `$x^2$`) wie im Arbeitsblatt. `$$formel$$` ist ebenfalls erlaubt, wird im Kurzentwurf aber genauso **im Fließtext** gesetzt wie `$formel$` (keine eigene, zentrierte Formelzeile -- dafür sind die Tabellenzellen zu schmal; der Editor weist mit dem abhakbaren Hinweis `KZF161` darauf hin). Vorschau und PDF setzen Formeln auch ohne Internet. Eine exportierte HTML-Datei lädt MathJax beim Öffnen von einem CDN nach; ohne Internet zeigt sie die rohe Formel-Quelle als Text -- der HTML-Export weist einmal pro Dokument darauf hin (`KZF160`). Ein einzelnes `$` wie in `$5` wird nicht als Formelbeginn erkannt.

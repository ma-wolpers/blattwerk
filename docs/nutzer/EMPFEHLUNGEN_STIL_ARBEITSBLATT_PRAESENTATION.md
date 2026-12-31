# Stilempfehlungen: Arbeitsblatt & Präsentation

Dieses Dokument sammelt reine Autor:innen-Stilpräferenzen für den `:::`-Blockdialekt --
im Unterschied zu [`docs/nutzer/ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md`](ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md)
handelt es sich hier **nicht** um Regeln, die der Validator durchsetzt oder die für ein
korrekt funktionierendes Dokument nötig sind. Nichts hier ist "falsch", wenn man es
anders macht -- es ist einfach die empfohlene Schreibweise für konsistente, gut lesbare
Blattwerk-Quelltexte.

Nicht codegeneriert (rein redaktionell) und nicht Teil der `assert_prose_coverage`-Prüfung.

## Kompakte Schreibweise für inhaltslose Blöcke

Blöcke ohne Inhalt (`nextcol`, `endcolumns`, `pagebreak`-artige Marker o. ä.) auf einer
einzigen Zeile schreiben, öffnendes und schließendes `:::` zusammen:

```markdown
:::nextcol :::
```

statt der mehrzeiligen Form

```markdown
:::nextcol
:::
```

Beide Formen sind vom Parser gleichwertig akzeptiert (siehe Grundregel in der
Hauptanleitung) -- die einzeilige Form ist einfach kompakter und macht auf einen Blick
sichtbar, dass hier bewusst kein Inhalt folgt.

## Immer den passendsten Blocktyp wählen

Blattwerk hat für die meisten Aufgabentypen einen dedizierten Blocktyp -- diesen nutzen,
statt ihn mit einem generischeren Block nachzubauen. Zum Beispiel:

- Multiple-Choice-/Wahr-Falsch-Fragen → `:::mc`, nicht `:::task` mit handgeschriebener Liste.
- Zuordnungsaufgaben → `:::matching`, nicht `:::table` mit zwei Spalten.
- Lückentexte → `:::cloze`, nicht `:::task` mit Freitext-Lücken.
- Ankreuzlisten mit gemeinsamen Spalten (auch Bewertungskriterien mit „nicht/teilweise/voll“) → `:::checkgrid`, nicht eine Markdown-Tabelle mit ☐-Zeichen. Ohne `correct` bleibt eine Zeile ungewertet; die Textspalte hat keinen Kopf, eine Einleitung wie „In eurer Präsentation …“ steht deshalb als fette Zeile darüber.
- Mehrteilige a)/b)/c)-Aufgaben → mehrere `:::subtask`-Blöcke direkt nach dem `:::task` (werden automatisch gelettert), nicht eine handgeschriebene Liste (`- a) ... b) ...`) innerhalb eines einzelnen `:::task`-Blocks.

Die dedizierten Blocktypen bringen automatisches Layout, konsistente Lösungsdarstellung
und (wo zutreffend) Validierung mit -- ein nachgebauter Block über einen generischeren
Typ verliert diese Vorteile, auch wenn er optisch ähnlich aussehen mag.

## `:::task` nur für echte Arbeitsaufträge

`:::task` sollte reserviert bleiben für das, was SuS tatsächlich tun sollen (lesen,
schreiben, entscheiden, ausprobieren, ...). Reine Übersichten, Ablaufzusammenfassungen
oder Zwischenansagen ohne eigene Handlung sind kein Arbeitsauftrag und gehören in
`:::info` (oder `:::material`, wenn es sich um Kontext/Beispielmaterial vor einer
Aufgabe handelt). Besonders relevant in Präsentationen: eine Folie wie "Unser Ablauf"
oder "Weiter geht's mit Arbeitsblatt 3" ist eine Übersicht, kein Auftrag -- auch wenn
sie wie ein `:::task` aussehen könnte, weil sie in einer Aufgaben-lastigen Präsentation
steht. Faustregel: Steht in der Folie ein Verb, das SuS jetzt konkret ausführen sollen
("Lest", "Notiert", "Diskutiert"), ist es `:::task`. Steht dort nur, was gerade passiert
oder was als Nächstes kommt, ist es `:::info`.

## Abschnitts- und Folientitel inhaltlich benennen

Abschnittsnamen (`--#`) und Folientitel benennen das fachliche Thema oder die Tätigkeit,
nie die didaktische Phase: "Kartensätze zuordnen" statt "Erarbeitung I", "Daten oder
Informationen" statt "Einstieg".

## Präsentationsfolien nur mit Inhalt, der nicht mündlich ersetzbar ist

Eine Folie sollte nur enthalten, was die Lehrkraft nicht ohnehin selbst mündlich sagen
kann/würde, oder was SuS später noch einmal nachlesen wollen (Definitionen, Graphen,
konkrete Aufgabentexte, Tabellen zum Ausfüllen). Reine Moderations-/Ablaufschritte, die
live angesagt werden ("Vergleicht jetzt in der Klasse", "Wir sichern das Ergebnis"),
gehören **nicht** als eigener Block in die Folie -- auch nicht als `:::info`. Das ist
eine Stufe strenger als die vorherige Regel: Dort geht es darum, *welcher Blocktyp*
richtig ist, wenn etwas auf der Folie steht; hier geht es darum, ob der Moderationsschritt
überhaupt als Folieninhalt nötig ist. Solche Schritte gehören höchstens in den eigenen
Kurzentwurf/Sequenzplan der Lehrkraft, nicht in die Schüler:innen-Präsentation.

## Graph + Erklärtext: 2-Spalten-Layout

Folien, die einen `:::geometry`-Graphen zusammen mit begleitendem Erklärtext
(`:::material`, `:::info`, ...) zeigen, als `:::columns cols=2 widths="1 1" :::` aufbauen:
Graph in der ersten Spalte, Text in der zweiten Spalte -- nicht Text unter dem Graphen
anordnen.

## Zusammengehörige Aufgabe und Tabelle nicht durch Folienwechsel trennen

Wenn eine `:::task`-Aufgabe und eine direkt dazugehörige Tabelle/Antwortstruktur (SuS
sollen dort unmittelbar eintragen, was die Aufgabe verlangt) inhaltlich eine Einheit
bilden, beide auf derselben Folie belassen -- keinen `--!`-Folienwechsel dazwischensetzen.
`--!` bleibt reserviert für inhaltlich neue Schritte/Phasen.

## Aufgaben für Schnelle auf der Folie der Hauptaufgabe

Eine Zusatzaufgabe für Schnelle steht auf **derselben** Folie wie die Hauptaufgabe, zu der
sie gehört -- nicht auf einer eigenen Folie danach. Wer früher fertig ist, sieht den
nächsten Auftrag sofort, ohne dass die Lehrkraft für die übrigen Lernenden die Folie
wechseln muss. Gekennzeichnet wird sie wie im Arbeitsblatt mit einem kursiven
`*für Schnelle:*` im Aufgabentext (siehe `docs/intern/ARBEITSBLATT_NOTIZEN.md`).

## Symbole für Kartensätze

Arbeiten bis zu fünf Gruppen mit unterschiedlichen Kartensätzen, bekommen die Sätze diese
Symbole, in dieser Reihenfolge: ❎ 🔺 🔷 ☀️ 🟪. Dasselbe Symbol steht auf der Folie, auf den
Karten und im Kurzentwurf (`U>`), damit Gruppen ihr Material auf einen Blick
wiederfinden.

## Höchstens eine Folie pro 15 Minuten

Eine Präsentation für den Unterricht hat höchstens eine Folie (`--!`) pro 15 Minuten
Unterrichtszeit, also z. B. bis zu drei Folien in einer 45-Minuten-Stunde und bis zu sechs
in einer Doppelstunde. Ausnahme: Ein Vortrag (Lehrkraft oder Lernende), der Folien als
Grundlage braucht, darf mehr Folien haben. Die Regel verstärkt die Empfehlung, Folien nur
mit Inhalt zu füllen, der nicht mündlich ersetzbar ist (siehe oben).

## Kein Doppelpunkt zwischen Formeln

Steht ein `:` unmittelbar neben einer `$formel$` (davor oder danach direkt angrenzend),
verschmilzt er beim Rendern optisch mit der Formel -- er sieht dann aus, als gehöre er
zur Formel selbst. Beispiel: `für $n=-4$: $3n+8=$` liest sich auf den ersten Blick wie
`$n=-4:3n+8=$`. Stattdessen umformulieren, sodass zwischen Doppelpunkt und Formel(n)
immer normaler Fließtext steht -- oder den Doppelpunkt ganz weglassen:
`für $n=-4$ den Term $3n+8=$`, `$x$ aus der Gleichung $5x=45$`.

## Operator-Passung vor dem Einsetzen prüfen

Der Pflicht-Operator (`!!Operator!!`, ab Oberstufe siehe `ARBEITSBLATT_NOTIZEN.md`)
muss zur Aufgabe auch inhaltlich passen -- die Pflicht, überhaupt einen offiziellen
Operator zu verwenden, ist kein Freibrief, einen unpassenden zu erzwingen. Beispiel:
`!!Bestimme!! $r$` bei einer Gleichung mit zwei Variablen (z. B. `$r-3=s+2$`) klingt nach
einem eindeutigen Zahlenwert, obwohl das Ergebnis ein Term in Abhängigkeit von der
zweiten Variable ist -- hier zusätzlich `in Abhängigkeit von $s$` ergänzen, damit der
Operator nicht in die Irre führt. Passt kein Operator der offiziellen Liste inhaltlich
(z. B. bei rein mechanischen Instruktionen wie "kürzen"), die Formulierung frei lassen
(ggf. **fett** statt `!!...!!`), statt einen unpassenden Operator zu erzwingen oder die
Anweisung ganz ohne Verb zu lassen. **In Klausuren (`.kbw`) gilt das nicht:** Dort läuft jede
Handlungsanweisung über einen Operator der Liste, notfalls umformuliert, z. B.
`!!Gib!! … an, ob … wahr oder falsch ist` statt „Entscheide“ oder
`!!Gib!! mit Verbindungslinien an, …` statt „Verbinde“.

## Material genau dort, wo es gebraucht wird

Ein `:::material` steht direkt vor der ersten (Teil-)Aufgabe, die es braucht -- nicht
früher (z. B. alle Materialien gesammelt am Aufgabenanfang) und nicht später. Gilt für
Arbeitsblätter, Klausuren und Präsentationen gleichermaßen. Material verrät die Antwort
nicht: Was SuS herauslesen sollen, steht dort ohne Fettdruck oder andere Hervorhebung.

## Teilaufgaben unabhängig und sprachlich eindeutig

- **Keine Teilaufgabe setzt das Ergebnis einer früheren voraus.** Sonst wird dieselbe
  Lücke doppelt bestraft. Beispiel: Erst „Nenne die vier Netzwerktopologien“, dann
  „Ordne eine Topologie zu“ -- besser die Namen in der Zuordnungsaufgabe vorgeben und
  das Wissen separat abfragen (z. B. „Zeichne die Topologie Ring“), ans Ende gestellt.
- **Sprachlich muss immer klar sein, was erwartet wird.** Keine Sammelfragen, die mehrere
  Leistungen in einen Satz packen, keine unpräzisen Bezüge („in Mias Ablauf“), keine
  Lösungshinweise in Klammern (`(URL → IP-Adresse)`).
- **Fachbegriffe nur, wenn sie behandelt wurden** (z. B. „redundant“, „Datenschutzrichtlinie“);
  sonst in einfacher Sprache umschreiben.

## Fehlerhafte Aussagen richtig angeben statt Wahr/Falsch

Statt Wahr/Falsch-Aufgaben nur falsche Aussagen vorgeben: „Jede Aussage enthält genau
einen Fehler. !!Gib!! sie jeweils richtig an.“ Darunter je Aussage ein `:::lines`. So gibt
es bei jeder Aussage etwas Fachliches zu tun, niemand rät per Kreuz, und alle Aussagen
kosten ähnlich viel Zeit. Wahre Aussagen taugen dafür nicht: Verlangt man zu ihnen ein
bestätigendes Beispiel oder eine Begründung, gibt es keinen naheliegenden Lösungsweg
(„Wie soll ich darauf kommen?“), und viele wahre Aussagen sind bloße Festlegungen, die
sich nicht begründen lassen. Jede Aussage enthält genau einen echten Denkfehler, keinen
Fehler, der nur an einer Konvention hängt (siehe `docs/intern/ARBEITSBLATT_NOTIZEN.md`
zu Fehlersuche-Aufgaben). Im Erwartungshorizont je Aussage den erkannten Fehler und die
richtige Angabe bepunkten.

## Klausuren: Punkte nach Arbeitszeit

1 Punkt entspricht etwa 1 Minute Arbeitszeit einer durchschnittlichen Schülerin bzw.
eines durchschnittlichen Schülers. Die Lesezeit für Materialien, Skripte, Bilder und
Fallbeschreibungen kommt dazu und wird je Aufgabe geschätzt (oft 1-3 Minuten pro Aufgabe);
dazu kommen rund 10 Minuten Puffer für Trinken, Orientierung und Durchsehen. Eine
75-Minuten-Klausur hat also je nach Materialmenge etwa 50-60 Punkte. Bei der Zeitprüfung
eine Tabelle „Lesen | Bearbeiten | zusammen“ je Aufgabe aufstellen. Auch innerhalb einer
Teilaufgabe richten sich die Teilpunkte nach dem Aufwand (Ankreuzen 0,5 P, ein
ausformuliertes Beispiel 1,5 P). Teilaufgaben bekommen ganze Punkte (`points=`), halbe
Punkte gibt es nur bei einzelnen Erwartungen im `:::expectation`. Die Gewichtung der
Aufgaben orientiert sich an der Unterrichtszeit laut Kompetenzhorizont.

Die Punkte folgen der Zeit, nie umgekehrt: Fehlt nach Kürzungen Arbeitszeit, kommen Aufgaben
dazu -- die Punkte werden nicht auf eine Zielsumme hochgerechnet, sonst stimmt
„1 P ≈ 1 min“ nicht mehr.

## Klausuren: Länge nach Arbeitszeit, nicht nach Seitenzahl

Ob eine Klausur zu lang ist, entscheidet die geschätzte Arbeitszeit, nicht die Seitenzahl.
Seiten füllen sich vor allem mit Material, Antwortlinien und Vorlagen, Zeit kosten vor allem
Begründungen -- wer nach Seiten kürzt, streicht deshalb meist genau den Anspruch. Zu viele
Seiten zuerst über das Layout lösen (Operatorentabelle auf die Titelseite ohne `--!` danach,
kürzere Kastentexte, passende Antwortflächen), erst dann über Inhalt.

## Klausuren: Gesamtcheck nach jeder Kürzung

Nach jeder Kürzungs- oder Änderungsrunde drei Dinge neu prüfen, nicht nur die geänderte Stelle:

- **Arbeitszeit:** passt die Summe noch zur Dauer (siehe oben)?
- **AFB-Verteilung, neu bewertet:** Wird aus „Nenne und begründe“ ein „Nenne“, sinkt auch die
  AFB der Teilaufgabe -- `afb=` anpassen, statt die alte Angabe stehen zu lassen.
- **Kompetenzhorizont:** Ist jede geprüfte Kompetenz noch durch mindestens eine Teilaufgabe
  abgedeckt?

## Klausuren: Begründungen mit Gerüst kürzen statt streichen

Begründungen tragen den Anspruch (AFB 2/3). Kosten sie zu viel Zeit, sie mit einem Gerüst
verkürzen (Satzanfang wie `§ …, weil …`, „in einem Satz“, eine statt drei Begründungen), statt
sie ganz zu streichen.

## Klausuren: Erwartungen folgen dem Operator

Der Erwartungshorizont bepunktet nur, was der Operator laut Operatorenliste des Fachs
verlangt. Vor dem Schreiben der Erwartungen die Definition nachlesen und jede Erwartung
daran prüfen: Wer den Auftrag vollständig erfüllt, muss alle Punkte erreichen können.

- **Beurteilen:** ein Urteil und seine Begründung. Pro **und** Contra, eine Abwägung oder ein
  Verbesserungsvorschlag werden nicht erwartet.
- **Erörtern:** Argumente gegenüberstellen und abwägen. Nur hier gibt es Punkte für beide Seiten.
- **Entscheiden** (Mathematik, Oberstufe): nur die Entscheidung, keine Begründung.

Soll eine Beurteilen-Aufgabe mehr als zwei Punkte bringen, die Begründung in ihre fachlichen
Bestandteile gliedern, statt weitere Argumente zu verlangen. Beispiel „!!Beurteile!!, ob die
Redaktion die Überschrift ‚Unsere Schule ist sportlich …‘ so veröffentlichen kann“ (4 P):
Fachbegriff „repräsentativ“ (1 P), Begründung mithilfe der Größe oder Zusammensetzung der
Stichprobe (1 P), klarer Bezug zur Formulierung der Überschrift (1 P), Urteil (1 P).

## Klausuren: Beurteilen-Aufgaben mit beiden Urteilsrichtungen

Bei Beurteilen- und Bewerten-Aufgaben antizipiert die Musterlösung **beide** möglichen Urteile
mit ihrer typischen Begründung („eher erfüllt, weil …“ und „eher nicht erfüllt, weil …“),
nicht nur das Urteil, das die Lehrkraft selbst fällen würde. Das hilft bei der Korrektur;
von den Lernenden wird nur **ein** begründetes Urteil erwartet (siehe „Erwartungen folgen dem
Operator“). Die Erwartungen sind so formuliert, dass beide Richtungen alle Punkte erreichen
können. Prüfen, ob die Situation das Urteil überhaupt trägt: Ein Kriterium wie „fair“ setzt
zum Beispiel mehrere Projekte voraus, die verglichen werden, und passt nicht zu einer
einzelnen Gruppe mit nur einem Projekt.

## Klausuren: Endkontrolle vor der Übergabe

Am Ende jedes Klausurentwurfs jede Teilaufgabe gegen diese Fragen prüfen und das Ergebnis
als Liste zeigen:

- **Fachkompetenz statt Nebenleistung:** Prüft die Teilaufgabe eine Fachkompetenz aus dem
  Unterricht? Reines Leseverständnis (Textabschnitten eine Kategorie zuordnen, die schon
  im Text steckt, eine Stelle im Material wiederfinden) oder Bedienwissen ohne Praxiswert
  (Namen von Programmbereichen) zählt nicht. Einträge in die Reihenfolge eines fachlichen
  Ablaufs bringen (z. B. Dokumentation: Idee, Planung, Entwicklung, Reflexion) setzt
  dagegen Fachwissen über den Ablauf voraus.
- **AFB I mit Fachwissen:** Der AFB-I-Anteil allein reicht nicht. Mindestens eine
  Teilaufgabe fragt Fachwissen direkt ab, statt es nur anwenden zu lassen, z. B. die
  Fachbegriffe aus Checkliste und Übung am vorhandenen Material: „!!Gib!! zu jedem
  Fachbegriff ein Beispiel aus dem Skript an.“ (Schleife, Verzweigung, Bedingung, Variable).
- **Antwort nicht im Aufgabentext:** Steckt die erwartete Antwort schon in der Frage (z. B.
  „Welche Angaben fehlen, damit man Problem und Lösung nachvollziehen kann?“ → „Problem und
  Lösung“)? Was nur abgeschrieben werden kann, bekommt höchstens einen kleinen Punktanteil.
  Auch Signalwörter verraten die Antwort: „Sonst sagt sie …“ zeigt direkt auf
  *falls … dann … sonst*, neutral ist „Wenn nicht, sagt sie …“. Ebenso verrät „sendet eine
  Nachricht an alle“ den Block *sende … an alle*; „sendet eine Nachricht“ genügt.
- **Textbausteine:** Ein Satzanfang oder Etikett im Antwortfeld steht nur dort, wo es der
  Antwort näher bringt: Er steht so auch in der Musterlösung, nimmt nichts vorweg und lässt
  sich direkt ergänzen, z. B. „Es fehlt …“ bei einer Fehlersuche, „Dafür spricht … /
  Dagegen spricht … / Mein Fazit: …“ bei Abwägungen oder „Wespe:“ / „Biene:“, wenn zwei
  Teile gefordert sind. Reine Satzgerüste wie „Wenn …, hilft die Doku, weil …“ nehmen nur
  Platz weg. Kein Baustein verrät einen bepunkteten Teil der Antwort (z. B. die Position
  einer Ergänzung).
- **Gerüst nur, wo nötig:** Ein starkes Gerüst wie ein Lückenbild der Blöcke (Bedingung und
  Befehl einsetzen statt frei konstruieren) gehört zu Teilaufgaben, die eigentlich nicht
  besonders schwer sein sollen, aber an der freien Konstruktion scheitern würden. Wo gerade
  das Konstruieren geprüft werden soll, bleibt es weg.
- **Erkennbarer Zweck:** Fragt eine Aufgabe nach dem Nutzen von etwas (Dokumentation,
  Kommentare, Tests), zeigt der Fall einen Moment, in dem es wirklich gebraucht wird, und
  sagt, wobei es hilft. Ein Beispiel, in dem es auch ohne ginge, lässt die Sache überflüssig
  wirken.
- **Nur Behandeltes:** Kommt jeder Inhalt in den Stunden oder Materialien vor? Was nur in
  einem optionalen Tutorial stand, gilt nicht als behandelt. Zwei Begriffe gegeneinander
  abfragen (z. B. „AGB oder Datenschutzrichtlinie?“) nur, wenn ihre Unterscheidung im
  Unterricht vorkam. Dass beide im Kompetenzhorizont oder auf dem Übungsblatt stehen,
  reicht nicht.
- **Besondere Formate höchstens einmal:** Ein besonderes Aufgabenformat (z. B. fehlerhafte
  Aussagen richtig angeben, Zuordnung, Skala) kommt in einer Klausur höchstens einmal vor.
  Braucht es weitere Teile im AFB I, ein anderes Format wählen. Textaufgaben (Beschreiben,
  Begründen, Erläutern …) dürfen mehrfach vorkommen.
- **Teilaufgaben verraten sich nicht:** Fragt eine Teilaufgabe die Erklärung eines Begriffs
  ab, stehen in einer Zuordnung zu diesem Begriff nur Fall-Beispiele, keine Definitionen.
- **Übung und Klausur:** Die Klausur prüft dieselben Kompetenzen wie das Übungsblatt, aber
  nicht in derselben Aufgabenform (z. B. Übung: Doku-Einträge in die richtige Reihenfolge
  bringen; Klausur: Notizen nach „gehört hinein / gehört nicht hinein“ zuordnen). Eine 1:1
  übernommene Übungsaufgabe prüft nur das Gedächtnis.
- **Hilfsmittel:** Was dürfen die Lernenden nachschlagen (z. B. eine Befehlsliste)? Keine
  Aufgabe verlangt Auswendigwissen, das nicht vorausgesetzt werden kann.
- **Aussagen:** nur fehlerhafte Aussagen, die richtig anzugeben sind (siehe oben).
- **Auswahl nach fachlichem Unterschied:** Bei Auswahlaufgaben („Welcher Block passt?“)
  trennt ein fachlicher Unterschied die Optionen, den man durchdenken muss, z. B. absoluter
  gegen relativen Block (*wechsle zu Kostüm 2* gegen *wechsle zum nächsten Kostüm*,
  *gehe zu* gegen *ändere … um*). Sprechende Namen (ein Kostüm „Flügel oben“, das auch in
  der Situation steht) oder Zusätze, die den Unterschied ausbuchstabieren, machen daraus
  eine Leseaufgabe.
- **Operator und Erwartungen:** Verlangt der Operator jede bepunktete Leistung (siehe
  „Erwartungen folgen dem Operator“)? Bei Beurteilen kein Pro und Contra.
- **Beurteilen:** beide Urteilsrichtungen antizipiert, und die Situation trägt das Urteil
  (siehe oben). Das Urteil hat einen Anlass, z. B. „… ob sie das Spiel so veröffentlichen
  können oder vorher etwas ändern sollten“, statt nur „ob das Kriterium erfüllt ist“. Was
  ein begründetes Urteil schon enthält (z. B. eine nötige Änderung), wird nicht zusätzlich
  als eigene Teilaufgabe verlangt.
- **Gleiche Chancen:** keine Differenzierung innerhalb der Klausur, z. B. keine Pflicht,
  das eigene Expertenthema zu bearbeiten. Eine freie Wahl, die allen offensteht, ist in
  Ordnung.
- **AFB-Verteilung in Sek I:** AFB II mindestens 50 %, AFB III der kleinste Bereich. Die
  Verteilung ändert sich nur über die Aufgaben selbst (Gerüst, Teilaufgaben, weniger
  Schritte), nie durch bloßes Umetikettieren oder Umverteilen von Punkten.
- **Fälle und Namen:** Fallbeispiele erfunden und neu, keine Projekte oder Namen, die es in
  der Lerngruppe tatsächlich gibt; im Zweifel bei der Lehrkraft nachfragen.
- **Material knapp:** Jede Materialzeile kostet Lesezeit und macht die Aufgabe schwerer.
  Nur behalten, was für die Lösung gebraucht wird; Kontext, der nur Atmosphäre schafft,
  streichen.
- **Abschluss:** Am Ende steht ein Kasten „Was möchtest du mir noch mitteilen?“ (z. B. was
  man noch weiß oder kann, aber nicht abgefragt wurde, ein Meme zum Thema oder was besonders
  interessant war) mit Schreibfläche (`:::dots`).
- Dazu wie immer: Arbeitszeit, AFB-Verteilung, Kompetenzabdeckung (siehe „Gesamtcheck
  nach jeder Kürzung“).

## Klausuren: Transfer statt Unterrichtsfall

Klausuraufgaben übernehmen nicht 1:1 die Fälle, die im Unterricht durchgespielt wurden. Der
Fall ist neu; zusammengehörige Hinweise dürfen aber nah beieinanderstehen, damit die
Schwierigkeit im Übertragen liegt und nicht im Zusammensuchen.

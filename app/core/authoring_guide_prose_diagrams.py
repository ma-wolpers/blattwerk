"""Redaktionelle Prosa der Diagrammblöcke, gemergt in `authoring_guide_prose.PROSE_SECTIONS`."""

# line-limit: data-only
from __future__ import annotations

_WRITTEN_COLS = "Aufgaben je Zeile; ohne Angabe so viele, wie in die Druckbreite passen."
"""`cols` der schriftlichen Rechenblöcke (Besonderheit zu `option:cols`, gleich für beide)."""

DIAGRAM_PROSE_SECTIONS: dict[str, str] = {
    "block:probabilitytree": (
        "Baumdiagramm für Wahrscheinlichkeiten: Ergebnisse eingerückt, die Wahrscheinlichkeit hinter dem "
        "Doppelpunkt, als `1/3`, `0,5` oder `50%`. Blattwerk rechnet nach, ob die Äste einer Verzweigung "
        "zusammen 1 ergeben. Lücken: `%{1/3}` bei einem Wert, `%` am Zeilenanfang für den ganzen Ast."
    ),
    "block:termtree": (
        "Rechenbaum aus einem getippten Term wie `(3+4)*2`, eine Zeile pro Term. Er zeigt die "
        "Rechenreihenfolge, die Ergebnisse berechnet Blattwerk exakt. `·`, `:` und `^` gehen ebenfalls."
    ),
    "block:termtree.gaps": (
        "Was im Arbeitsblatt offen bleibt: `results` (Zwischenergebnisse), `leaves` (Zahlen), `all` oder `none`."
    ),
    "block:timeline": (
        "Zeitstrahl mit einem Ereignis pro Zeile: `1789: Französische Revolution`, auch `44 v. Chr.: Caesar` "
        "oder `14.07.1789: Sturm auf die Bastille`. `%` am Zeilenanfang blendet den Text im Arbeitsblatt aus, "
        "die Marke bleibt."
    ),
    "block:timeline.scale": ("`even` verteilt die Ereignisse gleichmäßig, `proportional` maßstäblich."),
    "block:cycle": (
        "Kreislauf mit einem Schritt pro Zeile, der erste oben, die übrigen im Uhrzeigersinn; der letzte "
        "Pfeil führt zurück zum ersten. `%` am Zeilenanfang blendet einen Schritt im Arbeitsblatt aus, "
        "`%{…}` nur einen Teil. Höchstens 12 Schritte."
    ),
    "block:cycle.center": ("Titel in der Mitte des Kreises, etwa `center=\"Wasserkreislauf\"`."),
    "block:pyramid": (
        "Pyramide oder Stufen mit einer Ebene pro Zeile, von oben nach unten: Die erste Zeile ist die Spitze. "
        "`%` am Zeilenanfang blendet eine Ebene im Arbeitsblatt aus, `%{…}` nur einen Teil. Höchstens 10 Ebenen."
    ),
    "block:pyramid.shape": ("`pyramid` teilt ein Dreieck in Bänder, `stairs` zeichnet eine Treppe, die nach rechts oben steigt."),
    "block:swot": (
        "SWOT-Analyse als 2×2-Raster: Stärken und Schwächen (intern), Chancen und Risiken (extern). Je Zeile ein "
        "Eintrag mit Feldkürzel, `S: …`, `W: …`, `O: …`, `T: …` oder deutsch `Stärken: …`, `Schwächen: …`, "
        "`Chancen: …`, `Risiken: …`. Felder ohne Eintrag sind Schreibraum; ein Block ganz ohne Zeilen ist die leere "
        "Vorlage. `%` am Zeilenanfang macht einen Eintrag im Arbeitsblatt zur Lücke."
    ),
    "block:swot.topic": ("Überschrift über dem Raster, etwa `topic=\"Schulkiosk\"`."),
    "block:swot.height": ("Mindesthöhe jedes Felds, z. B. `height=5cm` für mehr Schreibraum."),
    "block:frayer": (
        "Frayer-Modell zum Klären eines Begriffs: Der Begriff steht in der Mitte, darum vier Felder. Je Zeile ein "
        "Eintrag mit Feld vorn: `definition: …`, `eigenschaften: …`, `beispiele: …`, `gegenbeispiele: …` (Einzahl "
        "geht auch). Felder ohne Eintrag sind Schreibraum, `%` am Zeilenanfang macht einen Eintrag zur Lücke."
    ),
    "block:frayer.term": ("Der Begriff in der Mitte, etwa `term=\"Primzahl\"`; `term=\"%{Primzahl}\"` macht ihn zur Lücke (Begriff erraten)."),
    "block:frayer.height": ("Mindesthöhe jedes Felds, z. B. `height=5cm`."),
    "block:placemat": (
        "Placemat (Platzdeckchen) über die volle Breite: ein Feld je Person am Rand, zum Rand hin lesbar "
        "beschriftet, dazu ein Mittelfeld für das gemeinsame Ergebnis. Der Blockinhalt steht in der Mitte "
        "(etwa der Arbeitsauftrag); ohne Inhalt bleibt sie frei. `%{…}` macht Text in der Mitte zur Lücke."
    ),
    "block:placemat.students": ("Anzahl der Personen, 2 bis 6. Bei 4 laufen die Grenzen in die Ecken."),
    "block:placemat.height": ("Höhe des Placemats, z. B. `height=15cm` für mehr Schreibraum."),
    "block:feedbacktarget": (
        "Feedback-Zielscheibe: eine Zeile je Kriterium, jedes bekommt einen Sektor (das erste oben, dann im "
        "Uhrzeigersinn). Schüler:innen markieren je Sektor einen Punkt: Die Ringe sind von außen (1) nach "
        "innen nummeriert, die Mitte heißt „trifft voll zu“. `%` macht ein Kriterium zur Lücke."
    ),
    "block:feedbacktarget.steps": ("Anzahl der Ringe, 2 bis 10."),
    "block:feedbacktarget.levels": (
        "Namen der Stufen von außen nach innen, z. B. `levels=\"nie, selten, oft, immer\"`; sie stehen als "
        "Legende unter der Scheibe. Ohne `steps` folgt die Ringzahl aus der Skala, mit `steps` muss sie passen."
    ),
    "block:learningladder": (
        "Lernleiter: eine Zeile je Stufe, die erste ist die einfachste und steht unten, die Stufen steigen "
        "nach rechts oben an. Jede Stufe hat ein Kästchen zum Abhaken. Schreibweise wie bei `:::selfcheck`: "
        "eingerückte Folgezeilen sind eine Erklärung, `-> id1, id2` am Zeilenende verweist auf Aufgaben mit "
        "`id=`; Blattwerk setzt deren Nummern ein, sie bleiben beim Umsortieren richtig."
    ),
    "block:learningladder.goal": ("Ziel über der obersten Stufe, z. B. `goal=\"Ich kann Brüche addieren.\"`."),
    "block:learningmap": (
        "Lernlandkarte: eine Zeile je Thema in der Reihenfolge der Einheit. Die Themen liegen als Stationen auf "
        "einem Weg, der Zeile für Zeile schlangenförmig läuft; jede Station ist ein Kreis zum Abhaken, die letzte "
        "ist als Ziel doppelt umrandet. Eine eingerückte Zeile ist ein Abzweig (Zusatz- oder Wahlthema) unter der "
        "Station davor. `%` macht ein Thema zur Lücke."
    ),
    "block:learningmap.per_row": ("Stationen nebeneinander, 2 bis 6."),
    "block:conceptmap": (
        "Begriffsnetz (Concept Map): Begriffe in Kästen, verbunden durch beschriftete Linien, z. B. "
        "`Pflanze -> Sauerstoff: produziert` (Pfeil) oder `Sonne - Pflanze: Licht` (ohne Pfeil). Anders als die "
        "Mindmap darf jeder Begriff mit jedem verbunden sein. Eine Zeile mit nur einem Begriff setzt einen Kasten "
        "ohne Verbindung. `%{…}` macht eine Beschriftung zur Lücke, `%` am Zeilenanfang die ganze Zeile. "
        "Angeordnet wird in Ebenen von oben nach unten, der erste Begriff steht oben."
    ),
    "block:causalloop": (
        "Wirkungsgefüge: je Zeile eine Wirkung wie `Preis -> Nachfrage: -`. Hinter dem Doppelpunkt steht nur das "
        "Zeichen: `+` heißt „je mehr, desto mehr“, `-` (gesetzt als −) „je mehr, desto weniger“. Es steht an der "
        "Pfeilspitze; `%{-}` macht es zur Lücke, etwa als Weiterarbeit nach einem Mystery."
    ),
    "block:causalloop.layout": ("`circle` (Standard) setzt die Begriffe auf einen Kreis, `layers` in Ebenen von oben nach unten."),
    "block:causalloop.loops": (
        "Markiert jede Rückkopplungsschleife in ihrer Mitte als „verstärkend (+)“ (gerade Zahl von −) oder "
        "„ausgleichend (−)“ (ungerade). Enthält die Schleife eine Lücke, ist auch die Marke eine."
    ),
    "block:hierarchy": (
        "Hierarchie von oben nach unten für Organigramme, Stammbäume und Taxonomien: eine Zeile je Kasten, "
        "Einrückung macht ihn zum Kind der Zeile darüber, genau eine Zeile steht ganz links. `Anna + Bernd` "
        "setzt ein Paar, die Kinder hängen an seiner Verbindungslinie. `%` macht einen Kasten zur Lücke. "
        "Jeder Kasten hat genau einen Elternkasten; wer aus zwei gezeichneten Familien stammt, lässt sich "
        "nicht doppelt verbinden."
    ),
    "block:fishbone": (
        "Fischgräten-Diagramm (Ishikawa): Die Wirkung steht im Kopf rechts, die Ursachen hängen an schrägen "
        "Gräten. Eine Zeile ohne Einrückung ist eine Kategorie, eingerückte Zeilen darunter sind ihre Ursachen; "
        "die Gräten stehen abwechselnd oben und unten. Eine Kategorie ohne Ursachen ist Schreibraum. `%` macht "
        "einen Eintrag zur Lücke."
    ),
    "block:fishbone.effect": ("Die Wirkung im Kopf, z. B. `effect=\"Pflanze wächst schlecht\"`; `effect=\"%{…}\"` macht sie zur Lücke."),
    "block:gantt": (
        "Projektplan: je Zeile eine Aufgabe als Balken über die Zeit, z. B. `Recherche: 2.11. - 9.11.`; ein "
        "einzelnes Datum (`Abgabe: 20.11.`) ist ein Meilenstein. Oben stehen die Montage, bei mehr als vier Monaten "
        "die Monatsersten. Ohne Jahreszahl erkennt Blattwerk den Jahreswechsel: Ein Datum mehr als ein halbes Jahr "
        "vor dem ersten gehört ins Folgejahr. `%` am Zeilenanfang lässt den Balken im Arbeitsblatt weg, die "
        "Schüler:innen tragen den Zeitraum selbst ein."
    ),
    "block:gantt.year": ("Jahr für Daten ohne Jahreszahl, z. B. `year=2027` (Standard: das laufende Jahr)."),
    "block:numberwall": (
        "Zahlenmauer: eine Zeile je Schicht von oben nach unten, oben ein Stein, jede Schicht einen mehr; Steine "
        "durch Leerzeichen getrennt. Jeder Stein ist die Summe (bei `op=mal` das Produkt) der beiden darunter. Je "
        "Stein steht wie in der Summentabelle eine Zahl, `%{12}` (Lücke, Wert wird geprüft), `?` (Lücke, Blattwerk "
        "rechnet) oder `=` (Blattwerk rechnet, sichtbar). Blattwerk prüft, ob die Mauer aufgeht."
    ),
    "block:numberwall.op": ("`plus` (Standard): Summe der beiden Steine darunter; `mal`: ihr Produkt."),
    "block:conceptcartoon": (
        "Concept Cartoon: Sprechblasen mit konkurrierenden Meinungen zu einer Aussage, um Fehlvorstellungen "
        "sichtbar zu machen. Je Zeile eine Person `Name: Meinung`; die Meinung steht in einer Blase über einer "
        "schlichten Figur, drei nebeneinander, höchstens sechs. `%` macht eine Meinung zur Lücke."
    ),
    "block:conceptcartoon.statement": ("Die Ausgangssituation über den Blasen, z. B. `statement=\"Schwere Körper fallen schneller.\"`."),
    "block:conceptcartoon.own": ("Ergänzt eine Figur „Ich“ mit leerer Blase „Und du?“ für die eigene Meinung."),
    "block:solid": (
        "Körpernetze und Schrägbilder, eine Zeile je Körper: `würfel 3`, `quader 4 x 3 x 2` (Länge x Breite x "
        "Höhe), `prisma dreieck 3 4 5 h=6` (Dreiecksseiten und Körperhöhe) oder `zylinder r=2 h=5`. Das Schrägbild "
        "ist eine Kavalierperspektive (Tiefe unter 45°, halbiert), verdeckte Kanten sind gestrichelt. Gezeichnet "
        "wird maßstabsgetreu wie bei `grid` und `geometry`: Mit `scale=1cm` ist jede Maßeinheit ein echter "
        "Zentimeter, zum Nachmessen und Ausschneiden. `%` am Zeilenanfang macht die Maße zu Lücken. Pyramiden und "
        "Kegel gibt es nicht."
    ),
    "block:solid.view": ("`both` (Standard) Netz und Schrägbild, `net` nur das Netz, `oblique` nur das Schrägbild."),
    "block:solid.scale": ("Länge einer Maßeinheit auf dem Papier (Standard `1cm`, also Maße in echten Zentimetern); breiter als 17 cm wird verkleinert (`SO004`)."),
    "block:solid.unit": ("Einheit an den Maßen (Standard `cm`), z. B. `unit=m` für ein verkleinertes Modell."),
    "block:chart": (
        "Statistikdiagramme aus kurzen Datenzeilen. `%` am Zeilenanfang lässt einen Wert im Arbeitsblatt "
        "weg. Beim Boxplot sind die Quartile die Mediane der unteren und oberen Hälfte ohne den Median, "
        "die übliche Schulmethode. Beim Punktdiagramm rechnet Blattwerk arithmetisches Mittel, Median und die "
        "empirische Standardabweichung σ (Teiler n, wie `stDevPop` am GTR) selbst aus den Daten."
    ),
    "block:chart.type": (
        "`bar` (`Äpfel: 12`), `pie` (`Äpfel: 12`, Anteile werden berechnet), `box` (`8a: 3, 5, 7`, "
        "Rohdaten), `histogram` (`0-10: 4`), `scatter` (`1,5; 3`) oder `dot` (`schulweg: 5, 7, 7`, "
        "Rohdaten, gleiche Werte stapeln sich wie im Punktdiagramm des GTR)."
    ),
    "block:chart.gaps": ("`values` blendet nur die Zahlen aus, Balken und Sektoren bleiben stehen."),
    "block:chart.measures": (
        "Nur bei `type=dot`: `location` zeichnet die Lagemaße ein (arithmetisches Mittel x̄ gestrichelt, Median "
        "durchgezogen), `spread` die Streumaße (x̄ und σ als Pfeile von x̄ − σ bis x̄ + σ), `all` beides. "
        "Werte, die nicht aufgehen, stehen gerundet mit ≈. Mit `gaps=values` bleiben die Zahlen offen."
    ),
    "block:chart.axis_label_x": (
        "Steht rechtsbündig unter dem Ende der Achse, ohne Angabe gibt es keinen Titel. Bei waagerechten "
        "Balken ist das die Zahlenachse. Nicht bei `type=pie` (`CH013`)."
    ),
    "block:chart.axis_label_y": (
        "Steht oben über der linken Spalte, ohne Angabe gibt es keinen Titel. Bei waagerechten Balken "
        "beschriftet er die Kategorien. Nicht bei `type=pie` (`CH013`)."
    ),
    "block:chart.orientation": (
        "Nur bei `type=bar`: `vertical` stellt die Balken als Säulen auf, `horizontal` legt sie quer "
        "(Beschriftungen links, Zahlenachse unten), wie der GTR, wenn die Spalte an der senkrechten "
        "Achse hinzugefügt wird."
    ),
    "block:venn": (
        "Venn-Diagramm für 2 oder 3 Mengen, eine Zeile pro Bereich: `A: 2, 4`, `A B: 6`, `rest: 9` außerhalb "
        "aller Mengen. Blattwerk prüft, dass jedes Element nur in einem Bereich steht. Lücken: `%{6}` oder "
        "`%` am Zeilenanfang."
    ),
    "block:venn.variant": (
        "`compare` macht daraus einen Schreibrahmen mit größeren Feldern, zum Beispiel `Hund: bellt` und "
        "`Hund Katze: Haustier`."
    ),
    "block:arrowdiagram": (
        "Pfeildiagramm für Relationen, Zuordnungen und Funktionen: `1 -> 2`. `3 -> _` zeigt ein Element ohne "
        "Pfeil, `_ -> 4` eines auf der rechten Seite. `%` am Zeilenanfang lässt den Pfeil im Arbeitsblatt weg."
    ),
    "option:left": ("Überschrift der linken Seite."),
    "option:right": ("Überschrift der rechten Seite."),
    "block:arrowdiagram.kind": ("`function` prüft, dass jedes Element links genau einen Pfeil hat."),
    "block:fractions": (
        "Brüche als Kreise oder Balken mit gefärbten Teilen, eine Zeile pro Bruch: `3/4`. `5/4` zeigt mehrere "
        "Ganze. `%` am Zeilenanfang lässt Färbung und Zahl im Arbeitsblatt offen."
    ),
    "block:fractions.shape": ("Form: `circle` oder `bar`."),
    "block:fractions.filled": ("`false` lässt alle Teile leer, zum Selbstausmalen."),
    "block:sumtable": (
        "Tabelle mit Summenzeile und/oder Summenspalte, etwa die Vierfeldertafel. Eine Zeile pro Tabellenzeile, "
        "Zellen mit `|` getrennt; Summenzeile und -spalte stehen mit im Raster (Vierfeldertafel = 3 × 3). "
        "Jede Zelle ist eine Zahl (`12`, `0,25`, `3/4`, `50%`), eine Lücke mit Wert `%{8}` (der Wert wird gegen "
        "die Summen geprüft), `?` (Lücke, Blattwerk rechnet den Wert für die Lösung aus) oder `=` (Blattwerk "
        "rechnet, die Zahl steht auf beiden Fassungen). Geht eine Summe nicht auf, ist das ein Fehler (`SU005`); "
        "folgt ein Wert nicht eindeutig, eine Warnung (`SU006`). Beschriftet wird mit `column_headers` und "
        "`row_headers` wie bei `table`; `rows`/`cols` gibt es nicht, die Größe folgt aus dem Raster."
    ),
    "block:sumtable.totals": (
        "Welche Summen gelten: `both` (letzte Zeile und letzte Spalte), `rows` (letzte Spalte = Summe ihrer "
        "Zeile) oder `columns` (letzte Zeile = Summe ihrer Spalte)."
    ),
    "block:tracetable": (
        "Belegungstabelle aus einem Struktogramm: Blattwerk führt den Ablauf selbst aus, die Lösung kann deshalb "
        "keinen Fehler enthalten. Quelle ist entweder ein `:::structogram id=…` im Dokument (`of=id`) oder "
        "Struktogramm-Code direkt im Block, genau eins von beiden. Je Variable eine Spalte (Parameter zuerst, "
        "zuletzt „Rückgabe“), je Zuweisung eine Zeile, in der nur die geänderte Zelle steht. Im Arbeitsblatt sind "
        "die Werte Lücken. Ausführbar sind Zuweisungen `x <- …` (auch `d[i] <- …`), `wenn`/`sonst`, "
        "`auswahl`/`fall`, `solange`, `für i von A bis E` (optional `mit Schrittweite S`), `für alle x aus d`, "
        "`wiederhole N-mal`, `wiederhole … bis` und `rückgabe`; Ausdrücke mit `+ - * /`, `div`, `mod`, "
        "Vergleichen, `und`/`oder`/`nicht`, `wahr`/`falsch`, Reihungen `[1, 2]`, `d[i]` (ab 0) und `länge(d)`. "
        "Mehr als 400 Schritte gelten als Endlosschleife (`BT004`)."
    ),
    "block:tracetable.of": ("`id` des Struktogramms, z. B. `of=summe` zu `:::structogram id=summe`."),
    "block:tracetable.start": (
        "Startwerte aller Parameter der Signatur, z. B. `start=\"n=3\"` oder `start=\"d=[3, 5, 7], v=5\"`."
    ),
    "block:tracetable.signature": ("Signatur, wenn der Code im Block steht; bei `of=id` gilt die des Struktogramms."),
    "block:tracetable.prefill": ("`start` (Standard) zeigt die Startwerte im Arbeitsblatt, `none` lässt auch sie leer."),
    "block:tracetable.extra_rows": ("Leere Zusatzzeilen, damit die Zeilenzahl die Lösung nicht verrät, z. B. `extra_rows=3`."),
    "block:structogram.id": ("Name für `:::tracetable of=id`, z. B. `id=summe`."),
    "block:placevalue": (
        "Stellenwerttafel wie im Schulbuch: dicker Strich nach den Einern, Komma hinter jeder Einerziffer. "
        "Eine Zeile pro Zahl, `52,34` oder `52.34`; einzelne Ziffern als Lücke mit `%{…}` (`5%{2},3%{4}`), "
        "die ganze Zeile mit `%`. Für Sonderfälle wie 13 Zehntel stehen die Zellen einzeln da: `| 1 | 8 | 13 | |` "
        "(eine Zelle je Spalte, braucht `from` und `to`). Spaltenkürzel, Groß-/Kleinschreibung zählt: "
        "`HT ZT T H Z E` und `z h t zt ht`. Die Kürzel bleiben auch bei `Sprache: pt-BR` deutsch."
    ),
    "block:placevalue.from": ("Erste (größte) Spalte, z. B. `Z`; ohne Angabe passend zu den Zahlen."),
    "block:placevalue.to": ("Letzte (kleinste) Spalte, z. B. `t`; ohne Angabe passend zu den Zahlen."),
    "block:placevalue.rows": ("Mindestzahl an Zeilen; fehlende bleiben leer. Mit `from`/`to` ohne Inhalt eine leere Vorlage."),
    "block:placevalue.values": (
        "Stellenwertzeile im Kopf (… 10, 1, 1/10 …). Ohne Angabe nur, wenn die Tafel Nachkommastellen hat."
    ),
    "block:placevalue.colors": (
        "`decimals` färbt die Nachkommaspalten wie im Buch, `all` alle Spalten, `none` keine. Zehntel sind immer "
        "rot, Hundertstel blau, Tausendstel grün; weitere Spalten bekommen Töne aus dem Farbprofil (im "
        "Schwarz-Weiß-Profil alles Grau)."
    ),
    "block:placevalue.comma": ("`false` lässt das Komma in leeren Einerzellen weg (sonst vorgedruckt)."),
    "block:placevalue.fraction": (
        "Zusatzspalte mit dem Wert als Bruch mit Nenner 10, 100, 1000 …: `mixed` gemischt (2,02 als 2 2/100), "
        "`improper` als ein Bruch (202/100). Hat die Zeile eine Lücke, ist auch der Bruch offen."
    ),
    "block:placevalue.fraction_gap": ("`true` lässt die ganze Bruchspalte im Arbeitsblatt offen (Tafel gegeben, Bruch gesucht)."),
    "block:longdivision": (
        "Schriftliche Division im Rechenkästchen-Raster (ein Kästchen = 5 mm): eine Zeile pro Aufgabe, "
        "`433 : 4` (auch `/` oder `÷`). Blattwerk rechnet das ganze Schema selbst: Start mit der kürzesten "
        "Ziffernfolge, in die der Divisor passt, Produkte mit Minus, Differenzen, heruntergeholte Ziffern, "
        "Zwischennullen. Der Dividend darf ein Komma haben, der Divisor nicht (Komma vorher verschieben). "
        "`= 108 R 1` hinter der Aufgabe wird geprüft. Einzelne Ziffern der Aufgabe als Lücke mit `%{…}` "
        "(`4%{3}2 : 4`), `%` am Zeilenanfang zeigt die ganze Rechnung erst in der Lösung. Die Schreibweise "
        "bleibt auch bei `Sprache: pt-BR` deutsch."
    ),
    "block:longdivision.result": (
        "`remainder` schreibt den Rest als `R 1`, `decimal` rechnet mit Komma weiter: grau gedachte Nullen im "
        "Dividenden, aus denen je eine Null heruntergeholt wird."
    ),
    "block:longdivision.places": ("Höchstens so viele Nachkommastellen bei `result=decimal`; geht es dann nicht auf, endet das Ergebnis mit `…`."),
    "block:longmultiplication": (
        "Schriftliche Multiplikation im Rechenkästchen-Raster (ein Kästchen = 5 mm): eine Zeile pro Aufgabe, "
        "`234 · 12` (auch `*`, `x` oder `×`). Blattwerk rechnet das ganze Schema selbst: ein Teilprodukt je "
        "Ziffer des zweiten Faktors, von der höchsten an, jedes endet unter seiner Ziffer; eine Null bekommt "
        "eine volle Nullzeile. Unter dem Strich steht die Summe. Ist der zweite Faktor einstellig, steht das "
        "Ergebnis direkt unter dem Strich. Beide Faktoren dürfen ein Komma haben; das Ergebnis bekommt so "
        "viele Nachkommastellen wie beide zusammen. `= 2808` hinter der Aufgabe wird geprüft, `%{…}` und `%` "
        "wie bei `longdivision`. Überträge zeichnet Blattwerk nicht."
    ),
    "option:gaps": (
        "Was im Arbeitsblatt fehlt: `result` das Ergebnis, `steps` die Zwischenrechnung, `all` beides (das "
        "Kästchenfeld ist dann für alle Aufgaben gleich groß), `digits` einzelne Ziffern aus Zwischenrechnung "
        "und Ergebnis (umrandet). Bei `steps`/`all` fehlen auch Striche, Farben und Pfeile."
    ),
    "block:longdivision.gaps": ("Bei `steps`/`all` fehlen auch die gedachten Nullen."),
    "option:comma": ("`gap` lässt das Komma im Ergebnis immer offen (ohne Rahmen), `show` zeigt es immer."),
    "option:count": ("Wie viele Ziffern `gaps=digits` je Aufgabe ausblendet."),
    "option:seed": ("Andere Zahl, andere Auswahl der Ziffern bei `gaps=digits` (gleiche Zahl, gleiche Auswahl)."),
    "option:colors": ("`true` tönt zusammengehörige Kästchen in einer eigenen Farbe, im Schwarz-Weiß-Profil in Grautönen."),
    "block:longdivision.colors": ("Je Runde: Ergebnisziffer, Produkt und Differenz."),
    "block:longmultiplication.colors": ("Je Ziffer des zweiten Faktors: die Ziffer und ihr Teilprodukt."),
    "option:arrows": ("`true` zeichnet senkrechte Pfeile, die zeigen, wohin eine Ziffer wirkt."),
    "block:longdivision.arrows": ("Beim Herunterholen: von der Ziffer zu ihrem neuen Platz."),
    "block:longmultiplication.arrows": (
        "Von jeder Ziffer des zweiten Faktors zum Ende ihres Teilprodukts; dafür rückt die Rechnung eine Zeile "
        "unter die Aufgabe."
    ),
    "option:grid": ("`false` lässt das Kästchenraster weg."),
    "block:longdivision.cols": (_WRITTEN_COLS),
    "block:longmultiplication.cols": (_WRITTEN_COLS),
    "block:placevalue.fraction_reduced": (
        "`true` nimmt im Nenner die kleinstmögliche Zehnerpotenz (2,20 als 22/10 statt 220/100)."
    ),
    "block:placevalue.decimal": (
        "Erste Spalte mit dem Wert als Kommazahl (`true`). Hat die Zeile eine Lücke, ist auch die Kommazahl offen."
    ),
    "block:placevalue.decimal_gap": ("`true` lässt die ganze Kommazahl-Spalte im Arbeitsblatt offen."),
    "block:memorydiagram": (
        "Speicherbild, um Code nachzuvollziehen: `reihung r: 3, 5, 7` mit Indizes, `variable x: 5`, "
        "`referenz p -> r` (auch `-> null`), `stapel s: 1, 2` mit dem letzten Wert oben und `schlange q: 1, 2`. "
        "Lücken: `%{5}` oder `%` am Zeilenanfang."
    ),
    "block:flowchart": (
        "Flussdiagramm für logische Abläufe, mit genau derselben Syntax wie `structogram`: Derselbe Text "
        "lässt sich als beide Diagramme darstellen. Bedingungen und Schleifen werden zu Rauten, Anweisungen "
        "zu Rechtecken, dazu Start- und Endmarke. `signature=` ist hier freiwillig."
    ),
    "block:sequencediagram": (
        "Sequenzdiagramm aus kurzen Zeilen: `A -> B: Nachricht` für einen Aufruf, `A --> B: Antwort` für "
        "die gestrichelte Rückgabe, `A -> A: Text` an sich selbst. Die Teilnehmer erscheinen in der "
        "Reihenfolge ihres Auftretens, `teilnehmer B` am Anfang legt sie fest. Lücken: `%{Nachricht}`. "
        "Vorlage zum Selbstzeichnen: `% teilnehmer B` lässt den Kasten im Arbeitsblatt leer (alle leeren "
        "Kästen gleich breit), `% A -> B: Nachricht` zeigt die ganze Nachricht samt Pfeil nur in der "
        "Lösung; ihre Zeile bleibt als Platz frei. Sobald eine Nachricht so versteckt ist, stehen alle "
        "Kästen gleich weit auseinander, damit die Abstände nicht verraten, wo lange Nachrichten stehen."
    ),
    "block:syntaxdiagram": (
        "Syntaxdiagramme aus EBNF-ähnlichen Zeilen wie `Zahl = [ \"-\" ] Ziffer { Ziffer }`. `\"x\"` ist ein "
        "Terminal (rund), ein Name ein Nichtterminal (eckig), `|` trennt Alternativen, `[ … ]` ist optional, "
        "`{ … }` wiederholt sich, `( … )` gruppiert."
    ),
    "block:logicgates": (
        "Logikschaltung aus einer Formel wie `Q = (A und B) oder nicht C`, mit `und`, `oder`, `xoder`, "
        "`nand`, `nor` und `nicht`. Kommt eine Variable mehrfach vor, erscheint sie je Vorkommen als eigener "
        "Eingang."
    ),
    "block:logicgates.norm": ("Symbole: `iec` (rechteckig, Standard) oder `ansi` (geschwungen)."),
    "block:logicgates.truthtable": ("Ergänzt die aus der Formel berechnete Wahrheitstabelle."),
    "block:logicgates.gaps": ("Lässt die Ergebnisspalte der Wahrheitstabelle im Arbeitsblatt offen."),
    "block:graph": (
        "Graph oder Baum aus kurzen Zeilen, zum Beispiel für Graphalgorithmen: `A - B: 5` ist eine "
        "ungerichtete Kante mit Gewicht, `A -> B: 5` eine gerichtete, `A` allein ein einzelner Knoten. Die "
        "Anordnung entsteht automatisch, ein Baum wird als Baum gezeichnet. Lücken: `%{5}` beim Gewicht."
    ),
    "block:graph.layout": ("Anordnung: `auto` (Baum als Baum, sonst frei), `tree` oder `circle`."),
    "block:graph.binary": (
        "Liest die Kanten als Binärbaum: Die Kinder gelten in Zeilenreihenfolge als links und rechts, ein "
        "einzelnes Kind ist das linke, `8 - _` lässt das linke Kind frei."
    ),
    "block:networkdiagram": (
        "Netzwerkplan mit einfachen Symbolen aus kurzen Verbindungszeilen: `PC1 - Switch - Router`. Das "
        "Symbol ergibt sich aus dem Namensanfang (`PC`, `Laptop`, `Tablet`, `Handy`, `Switch`, `Router`, "
        "`WLAN`, `Server`, `Internet`, `Drucker`); `Kasse1: rechner` setzt es ausdrücklich."
    ),
    "block:erdiagram": (
        "ER-Diagramm in der Gestalt der zentralen Prüfungsaufgaben (GO Informatik, S. 8). `entität Name` "
        "beginnt eine Entität, die eingerückten Zeilen sind ihre Attribute; `__Name__` unterstreicht ein "
        "Schlüsselattribut. Beziehungen stehen in kurzen Zeilen wie beim Klassendiagramm: "
        "`Klasse 1 - gehoertZu - n Schueler`, eingerückte Zeilen darunter sind Attribute der Beziehung. "
        "Rekursive Beziehungen schreibt man `Schueler 1 - istPateVon - 1 Schueler`. Die Anordnung entsteht "
        "automatisch: kompakt und eher flach (passend für A4-Arbeitsblätter), ohne Kreuzungen, mit rechtwinkligen Linien, die an den Rautenecken "
        "enden. Mehrere Beziehungen zwischen denselben Entitäten stehen nebeneinander. Lange Namen brechen "
        "an Leerzeichen um. Gendergerechte Schreibweisen gehen in allen Namen: `Mitarbeiter*in`, "
        "`Mitarbeiter:in`, `Mitarbeiter_in`; Stern und Unterstrich mitten im Wort sind immer Zeichen, "
        "nie Formatierung. "
        "Lücken: `%` nach der Einrückung bei Attributen, `%{1}` bei Kardinalitäten."
    ),
    "block:statediagram": (
        "Automaten in der Gestalt der zentralen Prüfungsaufgaben (GO Informatik, S. 12): eine kurze Zeile "
        "pro Übergang, `S0 -> S1: c`. `start -> S0` setzt den Startzustand, `ende: S1, S2` die Endzustände. "
        "Mehrere Übergänge zwischen denselben Zuständen teilen sich eine Kante mit gestapelter Beschriftung. "
        "`S0` erscheint als tiefgestellter Index, `eps` als ε. Lücken: `%{c}` in der Beschriftung."
    ),
    "block:statediagram.kind": (
        "Prüft die Notation aus der GO: `dfa` und `mealy` verlangen von jedem Zustand genau einen Pfeil je "
        "Eingabezeichen (Mealy schreibt `Eingabe / Ausgabe`), `pda` schreibt `(oben, Eingabe) : Kellerwort`. "
        "Ohne `input` ergibt sich das Alphabet aus den Pfeilen."
    ),
    "block:statediagram.input": ("Eingabealphabet, z. B. `input=\"a, b, c\"`, erscheint als Zeile über dem Graphen und wird mit den Pfeilen abgeglichen."),
    "block:statediagram.output": ("Ausgabealphabet eines Mealy-Automaten, erscheint als Zeile über dem Graphen und wird mit den Pfeilen abgeglichen."),
    "block:statediagram.stack": ("Kelleralphabet eines Kellerautomaten, erscheint als Zeile über dem Graphen und wird mit den Pfeilen abgeglichen."),
    "block:classdiagram": (
        "Klassendiagramm und Objektkarten in der Gestalt der zentralen Prüfungsaufgaben (Ergänzende "
        "Hinweise zur GO Informatik, S. 7). `klasse Name` beginnt eine Klasse, die eingerückten Zeilen "
        "darunter sind ihre Attribute und Operationen: `- id: Ganzzahl`, `+ getName(): Zeichenkette`, "
        "`c Person()` für Konstruktoren, `...` für nicht aufgeführte Mitglieder. Zeilen mit Klammern oder "
        "`c` zählen als Operationen. Beziehungen stehen in kurzen Zeilen: `Schueler -|> Person` für "
        "Vererbung (der Pfeil zeigt zur Oberklasse), `Person - Adresse` für eine Assoziation, auch "
        "`Person - Person`. `objekt p42 : Person` beginnt eine Objektkarte mit eingerückten Belegungen "
        "wie `id = 123`. Die Anordnung entsteht automatisch. Lücken: `%` nach der Einrückung blendet eine "
        "Zeile im Arbeitsblatt aus, der Platz bleibt erhalten; `%{…}` wirkt auf Teiltexte."
    ),
    "block:structogram": (
        "Struktogramm in der Gestalt der zentralen Prüfungsaufgaben (Ergänzende Hinweise zur GO "
        "Informatik, S. 5-6). Eine Zeile ist ein Element, die Einrückung (4 Leerzeichen oder Tab) "
        "die Schachtelung. Schlüsselwörter am Zeilenanfang: `wenn B` (+ optional `sonst`) für die "
        "Verzweigung, `auswahl A` mit `fall W`-Zeilen (+ optional `sonst`) für die Mehrfachauswahl, "
        "`solange …`/`für …`/`wiederhole 100-mal` für kopfgesteuerte Schleifen, `wiederhole` allein "
        "+ Rumpf + `bis B` für die fußgesteuerte Schleife, `rückgabe X` (angezeigt als „gib X "
        "zurück“) und `eingabe x` (angezeigt als „lies x ein“). Jede andere Zeile ist eine "
        "Anweisung; `<-` wird als `←` gesetzt, `//`-Kommentare bleiben Text, `\\` am Zeilenanfang "
        "hebt ein Schlüsselwort auf. Lücken-Struktogramm: `%` nach der Einrückung blendet den Text "
        "eines Elements im Arbeitsblatt aus (Struktur bleibt, Zelle bleibt mindestens so hoch wie in "
        "der Lösung), `%{…}` einen Teiltext. Der Validator prüft Struktur, Signatur und ob "
        "Rückgaben, Rückgabetyp und Parameter zueinander passen."
    ),
    "option:signature": (
        "Methodenkopf in GO-Notation `Bezeichnung(Parameter: Typ, ...): Rückgabetyp`, fett über "
        "dem Diagramm, z. B. `signature=\"minimum(a, b: Fließkommazahl): Fließkommazahl\"`. "
        "Parameter ohne eigenen Typ gehören zur nächsten getypten Gruppe; ohne Rückgabewert "
        "entfällt `: Rückgabetyp`. Wird streng geprüft; fehlt die Option bei `structogram`, gibt es eine Warnung, bei `flowchart` ist sie freiwillig."
    ),
}

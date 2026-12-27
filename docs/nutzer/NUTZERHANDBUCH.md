# Blattwerk – Nutzerhandbuch

Dieses Dokument beschreibt die Bedienung und Funktionalität der App im Alltag.
Installation/Setup steht bewusst in `README.md`.

## 1) Grundidee der Oberfläche

- **Links/oben**: Eingabe und Steuerung (Datei, Modus, Format, Profil)
- **Mitte**: Navigation, Zoom, Aktualisieren
- **Rechts**: Export starten
- **Unten**: Vorschau-Canvas mit Scrollbars und Seitenstatus
- **Schreibbereich** (wenn aktiv): Markdown-Editor mit Live-Speichern und Live-Diagnostik
- **Dokument-Tabs**: Jede geöffnete Datei ist ein Tab. Bei vielen Tabs scrollt die Leiste horizontal (Scrollleiste darunter oder Mausrad über der Leiste); der Schließen-Button (×) rechts davon schließt den aktiven Tab und bleibt immer sichtbar.
- **Fenster**: Blattwerk startet maximiert. Ist „Fenstergröße merken“ (Einstellungen → Darstellung) aktiv und eine Größe gespeichert, öffnet es stattdessen in dieser Größe, sofern sie auf einem Bildschirm liegt.

## 1b) Dokumenttypen und Dateiendungen

Der Typ eines Dokuments steckt in seiner Dateiendung:

| Endung | Typ | Besonderheit |
|---|---|---|
| `.abw` | Arbeitsblatt | Arbeitsblatt- und Lösungsfassung |
| `.pbw` | Präsentation | Folien, keine Lösungsfassung |
| `.kbw` | Klausur | wie Arbeitsblatt, aber ohne Sozialform-Symbole |
| `.ebw` | Kurzentwurf | Unterrichtsentwurf mit eigener Phasen-Schreibweise |
| `.mbw` | Material | Druckbögen zum Ausschneiden mit Pflicht-Unterart `art:` (z. B. Schilder: Text mittig und so groß wie möglich); Anleitung: `ANLEITUNG_MATERIAL.md`. Alte `.sbw`-Dateien stellt die Migrationsleiste um |
| `.md` | schlichtes Markdown | Tabellen, Code und Formeln; Blattwerk-Blöcke werden nicht interpretiert |

- **Neu anlegen:** `Neu` fragt nach dem Typ und schlägt die passende Endung vor.
- **Typ wechseln:** `Speichern unter` mit einer anderen Endung. Blattwerk fragt nach und passt den Eintrag `document_type` im Kopf automatisch an. Beim Speichern als `.md` bleibt `document_type` unverändert (danach erscheint ggf. die Warnung `FM008`).
- **`document_type` im Kopf** ist nur eine Kontrolle: Passt er nicht zur Endung, warnt Blattwerk (`FM008`), es gilt aber immer die Endung. Fehlt er in einer Blattwerk-Datei, warnt Blattwerk ebenfalls (`FM009`).
- **Unbekannte Endung** (z. B. `.txt`): Blattwerk fragt, ob die Datei als Markdown gelesen werden soll. Speichern legt dann eine neue `.md`-Datei an; das Original bleibt unverändert.
- **Lösung anzeigen** wählst du in Vorschau und Exportdialog; im Dokument selbst gibt es dafür keinen Eintrag mehr (das frühere Feld `mode` wirkt nicht mehr).

## 1c) Alte `.md`-Dateien umstellen (Migration)

Blattwerk-Dateien aus der Zeit vor den neuen Endungen tragen noch `.md`. So stellst du sie um (Blattwerk vorher schließen):

1. **Planen:** `python tools/migrate_file_extensions.py --root "A:\Pfad\zum\Ordner"` -- ändert nichts, zeigt aber, welche Datei zu welcher Endung wird, was unklar ist und was übersprungen wird. Dateien, die nur an ihrer Struktur erkannt wurden („sicher nur per Struktur“), werden extra aufgelistet.
2. **Ausführen:** `python tools/migrate_file_extensions.py --write --run <Run-ID>` -- die Run-ID steht in der Ausgabe von Schritt 1. Ausgeführt wird genau der geplante Stand; Dateien, die sich seitdem geändert haben, werden übersprungen.
3. **Bei Bedarf rückgängig:** `python tools/migrate_file_extensions.py --undo <Run-ID>`. Hast du eine umgestellte Datei inzwischen bearbeitet, fragt das Werkzeug: behalten, Original zusätzlich wiederherstellen (`…restored-….md`) oder abbrechen.

Sicherheiten: Jede Datei wird vorher gesichert (`%APPDATA%\Blattwerk\migrations`), eine schon vorhandene Zieldatei wird nie überschrieben, Ordner mit „Lerngruppen“ im Namen werden nicht angefasst, und ein abgebrochener Lauf lässt sich mit `--resume <Run-ID>` fortsetzen. Erhalten bleiben Inhalt, Zeilenenden, Schreibschutz, Änderungs- und Zugriffszeit, Versteckt-/Archiv-Attribut und (wenn möglich) das Erstellungsdatum; Freigaben/Berechtigungen und alternative Datenströme werden nicht übertragen.

## 2) Grundablauf

1. Dokument laden
2. Vorschau prüfen
3. Einstellungen anpassen (Format/Modus/Profil)
4. Exportdialog öffnen und Ausgabe erzeugen

## 2b) Dateien aus dem Explorer öffnen („Öffnen mit")

Nach einer einmaligen Einrichtung (`register-blattwerk-file-association.ps1`) lassen sich Blattwerk-Dateien (`.abw`, `.pbw`, `.kbw`, `.ebw`, `.mbw`) und `.md`-Dateien per Rechtsklick → **Öffnen mit** → **Blattwerk** öffnen. Läuft Blattwerk schon, erscheint die Datei als neuer Tab im bestehenden Fenster. Was das Skript ändert, wann man es erneut ausführt und wie man es rückgängig macht, steht in `docs/nutzer/OEFFNEN_MIT_EINRICHTEN.md`.

## 2a) Einstellungen (Registerkarten)

- Einstellungen öffnen: `Datei > Einstellungen` oder `Strg+,`. „Einstellungen“ und „Beenden“ stehen immer am Ende des Menüs „Datei“.
- Die Einstellungen sind in Registerkarten organisiert (links scrollbare Tab-Liste, rechts scrollbare Inhalte).
- Es gibt `Anwenden` (speichert sofort und bleibt offen), `Speichern` (speichert und schließt), `Abbrechen` (verwirft nicht gespeicherte Änderungen).
- Wichtige Bereiche:
	- Allgemein (z. B. maximale Zahl zuletzt geöffneter Dateien, Startverhalten)
	- Darstellung (gleich in allen Programmen): Theme, Farbstärke, Skalierung (wirkt beim nächsten Start), Schrift der Textfelder, Bewegung reduzieren, Fenstergröße merken
	- Editor (Snippets, Diagnostik, Outline)
	- Ansicht/Layout, Design (Gestaltung der Dokumente), Export
	- Export-Defaults sind nach Dokumentfamilie getrennt: Arbeitsblatt und Praesentation haben jeweils eigene Standardwerte fuer Dateiformat und Seitenformat.
	- „Folien pro Seite (Präsentations-PDF)“ legt fest, welche Stufe (`1` / `2` / `4` / `6`) der Präsentations-Export vorauswählt; Standard ist `1`.
	- Identität/Copyright und Dokument-Defaults
	- Dokumenttypen: u. a. „Buchstabenliste (Kurzentwurf, Material)“ – ob eine Liste `a) … b) …` als `a)` (Standard) oder als `a.` gedruckt wird.
	- Backup, Shortcut-Gruppen
- Der frühere `Root-Anker (Verlauf)` existiert nicht mehr. Zuletzt geöffnete Dateien werden direkt als normale Dateipfade verwaltet.

## 3) Vorschau – was passiert bei welcher Einstellung?

Die Leiste „Vorschau-Optionen“ über der Vorschau startet eingeklappt; mit ▸ klappst du sie bei Bedarf auf (gilt bis zum Beenden). Sie zeigt nur Optionen, die zur Dokumentart passen (die Dokumentart steht in der Dateiendung):

| Option | Arbeitsblatt `.abw` | Klausur `.kbw` | Präsentation `.pbw` | Material `.mbw` | Kurzentwurf, Markdown |
|---|---|---|---|---|---|
| Aufgabe / Lösung | ja | ja | – | – | – |
| Erwartungshorizont | – | ja | – | – | – |
| Druckbögen / Übersicht | – | – | – | ja | – |
| Seitenformat | ja | ja (nicht beim Erwartungshorizont) | ja (Folienformate) | – | – |
| Black-Screen, Phasen | – | – | ja | – | – |
| Gestaltung (Druckprofil, Farbe, Schrift, Größe) | ja | ja (nicht beim Erwartungshorizont) | ja | – | – |
| Lernhilfen (Aus / Eine Seite / Einzeln) | ja | ja (nicht beim Erwartungshorizont) | – | – | – |

- **Seitenformat** (`DIN A4` / `A4 quer` / `DIN A5` bzw. `16:9` / `16:10` / `4:3`) steuert die Seitengröße. Der Export übernimmt das Format, das in der Vorschau des Dokuments gewählt ist; die Einstellung *Export Seitenformat* gilt nur als Startwert. Bei `A4 quer` werden Antwortfelder wie Zahlenstrahl und Raster entsprechend breiter.
- **Modus** (`Aufgabe` / `Lösung`) steuert bei Arbeitsblättern und Klausuren, welche Inhalte in der Vorschau gerendert werden. Klausuren haben zusätzlich `Erwartungshorizont`: Die Vorschau zeigt dann genau die PDF, die auch der Export „Erwartungshorizont“ erzeugt (eigenes Layout, daher ohne Seitenformat und Gestaltung). Der Exportdialog übernimmt die gewählte Ansicht als Vorauswahl.
- Material hat statt Aufgabe/Lösung **Druckbögen** (zum Ausschneiden) und **Übersicht** (Blatt für die Lehrkraft: jede verschiedene Karte einmal, nummeriert und verkleinert). Der Export „Beides“ schreibt `name.pdf` und `name_uebersicht.pdf`.
- Präsentationen werden immer als Folien gerendert (kein Aufgaben/Lösung-Umschalter).
- **Lernhilfen** (`Aus` / `Eine Seite` / `Einzeln`) hängt die Lernhilfen des Dokuments in ihrer Reihenfolge hinter die Arbeitsblattseiten – so, wie sie auch exportiert werden. `Eine Seite`: alle Karten gemeinsam auf einer Zusatzseite im Format des Arbeitsblatts (bei vielen oder langen Karten geht es auf weiteren Seiten weiter). `Einzeln`: jede Karte auf einer eigenen Seite im kleinsten Format, auf das sie vollständig passt (DIN A6, A5 oder A4); passt eine Karte selbst auf A4 nicht, läuft sie über mehrere A4-Seiten. Die Vorschau zeigt alle Seiten maßstabsgetreu, eine A6-Karte erscheint also kleiner als die A4-Seite. Ohne Lernhilfen im Dokument sind die Knöpfe ausgegraut. **GRENZE:** Die angehängten Seiten haben keine Kopf- und Fußzeile; „Seite X von Y“ zählt nur die Arbeitsblattseiten.
- **Black-Screen** (`Aus` / `Vorher` / `Nachher` / `Beides`) fügt bei Präsentationen schwarze Folien vor und/oder nach dem Deck ein. Standard ist `Beides`; den Startwert stellst du unter *Einstellungen → Export → Black-Screen (Praesentation)* ein. Der Präsentations-Export übernimmt die Auswahl aus der Vorschau.
- **Phasen** steuert bei Präsentationen den Abschnitts-Footer der Folien (Trenner `·` oder `→`, künftige Abschnitte ausblenden).
- Die Tastenkürzel wirken nur, wenn die Option für die Dokumentart angezeigt wird (z. B. `K` nur bei Präsentationen, `4`/`5` nur bei Arbeitsblatt und Klausur).
- **Druckprofil** (`Standard` / `Stärker`) erhöht bzw. reduziert den Kontrast für den Ausdruck.
- **Farbprofil** wählt die Farben des Dokuments, `S/W` druckt nur in Grau. **Flächen tönen** daneben legt für jedes Profil fest, ob Kästen und Diagrammflächen hell getönt oder weiß sind. Ausgeschaltet spart es beim Drucken Farbe; der farbige Versatz der Diagramme und die Köpfe im Klassendiagramm bleiben. Das frühere Profil „Grau“ ist jetzt `S/W` mit Tönung.
- **Schrift** steuert die Schriftfamilie des Dokuments und wird als `font_profile` im Frontmatter gespeichert (gilt damit auch beim Export und auf anderen Rechnern). `Standard (App-Einstellung)` entfernt den Eintrag; dann gilt die Schrift aus *Einstellungen → Design*. Neben Systemschriften gibt es mitgelieferte freie Schriften (Comic Neue, Andika, Fredoka, Patrick Hand, Indie Flower, Gloria Hallelujah, Short Stack), die in Vorschau, PDF und HTML auf jedem Rechner gleich aussehen.
- **Größe** steuert die Grundschriftgröße (`Klein` / `Normal` / `Groß`). Dabei passen sich die Puffer von Antwortboxen automatisch an (kleiner = enger, größer = luftiger).
- **Ansicht** (`Seitenbreite` / `Ganze Seite`) setzt Fit-Presets; bei manuellem Zoom wird auf Custom gewechselt.
- **Layout** (`Einzelseite` / `Nebeneinander` / `Untereinander`) betrifft nur die Vorschau-Darstellung.
- Ein Frontmatter-Feld `mode` gibt es nicht mehr: Die Dokumentart folgt aus der Dateiendung, die Fassung (Aufgabe/Lösung) wählst du in der Vorschau bzw. beim Export.

## 4) Wichtige Shortcuts (Vorschau)

Alle Tasten stehen auch im Menü „Shortcuts“. Die Vorschau-Tasten gibt es zusätzlich als Einträge im Menü „Ansicht“, jeweils mit der Taste in Klammern; dort wirken sie auch, wenn die Vorschau nicht den Fokus hat. Was für das aktive Dokument nichts zu wählen bietet (z. B. das Seitenformat beim Kurzentwurf), ist im Menü grau.

- `← / →`: Seitenwechsel
- `↑ / ↓`: Scrollen
- `S`: Kontrast wechseln (Normal / Hoch)
- `F`: Farbprofil wechseln
- `4 / Q / 5`: DIN A4 / A4 quer / DIN A5 (nicht bei Präsentationen: dort nur die Folienformate über die Vorschau-Optionen oder das Menü „Ansicht“)
- `K`: Black-Screen vorher und nachher (nur Präsentationen)
- `0 / 1`: Seitenbreite / ganze Seite
- `E / N / U`: Einzel / nebeneinander / untereinander
- `- / +`: Zoom
- `Tab`: nächste Ansicht – bei Arbeitsblättern Aufgabe/Lösung, bei Klausuren Aufgabe/Lösung/Erwartungshorizont, bei Material Druckbögen/Übersicht (reihum); ohne Wirkung bei Präsentation, Kurzentwurf und Markdown
- `Leertaste`: Vorschau aktualisieren
- `Strg+E`: Exportdialog öffnen
- `O`: Markdown öffnen
- `Strg+O`: Markdown öffnen
- `Strg+N`: neue Markdown-Datei
- `Z`: zuletzt geladenes Markdown öffnen
- `Strg+,`: Einstellungen öffnen
- `Strg+1 / Strg+2 / Strg+3`: Nur Vorschau / Vorschau+Schreibbereich / Nur Schreibbereich
- `Strg+T`: Theme wechseln
- `Strg+Shift+F`: Schriftprofil wechseln
- `Strg+Shift+H`: Lernhilfenansicht öffnen
- `Esc`: zurück – schließt ein offenes Fenster oder die Vorschlagsliste, sonst wechselt es zu „Nur Vorschau“

## 5) Exportdialog-Shortcuts

- Es gibt zwei Dialoge: Arbeitsblatt-Export und Praesentations-Export (automatisch je nach Dokumentmodus).
- **PDF danach öffnen:** Nach einem erfolgreichen Export öffnet Blattwerk die erzeugte PDF (bei „Aufgabe + Lösung“ beide) im Standardprogramm. Abschalten unter *Einstellungen → Export → PDFs nach dem Export automatisch öffnen*. HTML, PNG und ZIP öffnen sich nie von selbst.
- **Zieldatei noch geöffnet** (z. B. die PDF im Viewer): Blattwerk prüft das *vor* dem Erstellen und bricht sofort mit einem Hinweis ab, statt erst nach dem Build zu scheitern. Unter *Einstellungen → Export → Gesperrte Zieldatei* kannst du stattdessen „Als ‚Name (neu)‘ speichern“ wählen: Dann wird als „Name (neu).pdf" gespeichert (ist auch die geöffnet, „Name (neu 2).pdf" usw.), und die Erfolgsmeldung nennt die tatsächliche Datei. Bei „Aufgabe + Lösung" prüft jeder Teil seine eigene Datei; ist nur die Lösungs-PDF geöffnet, kann die Aufgaben-PDF also schon geschrieben sein.
- **Lernhilfen mit exportieren** (Arbeitsblatt und Klausur, nur wenn das Dokument Lernhilfen hat): hängt die Lernhilfen in ihrer Reihenfolge hinter die Arbeitsblattseiten – „Alle Lernhilfen auf einer Seite“ oder „Jede Lernhilfe auf eigener Seite“ (kleinstes passendes Format DIN A6/A5/A4). Vorausgewählt ist immer die Variante, die gerade in der Vorschau zu sehen ist. Bei „Beides“ bekommen Aufgaben- und Lösungsdatei je ihren Anhang. Der separate Lernhilfen-Export aus dem Lernhilfen-Fenster bleibt unverändert. **GRENZE:** Nicht für HTML und nicht beim Erwartungshorizont; eine PDF mit A4- und A6-Seiten druckt dein Drucker je nach Druckdialog verkleinert auf A4 oder auf passendem Papier.
- **Folien pro Seite** (Präsentation, nur PDF: `1` / `2` / `4` / `6`): Ab `2` entsteht ein Handout auf DIN A4 – `2` untereinander auf A4 hoch, `4` als 2×2 auf A4 quer, `6` zweispaltig auf A4 hoch; jede Folie in einem dünnen Rahmen mit leicht abgerundeten Ecken und mit ihrer Foliennummer darunter. Black-Screens fallen dabei weg (die Option ist dann ausgegraut); ob schrittweise Folien (`-+`) einzeln erscheinen oder zusammengefasst werden, entscheidet weiter die Checkbox. `1` ist das normale Folien-PDF. Vorausgewählt ist die Stufe aus *Einstellungen → Export → Folien pro Seite*. **GRENZE:** Die Vorschau zeigt weiter Einzelfolien. Läuft eine Folie über (Warnung PT002), zählt das Handout ihre Überlaufseite als eigene Folie mit.
- **Sprechernotizen im PPTX** (Präsentation): Alle `%%Kommentare%%` einer Folie landen als Notiz dieser Folie in der PowerPoint-Datei (Präsentatormodus), auch bei Bild-Folien. Schrittfolien (`-+`) zeigen die Notizen der ganzen Folie, Black-Screens haben keine. **GRENZE:** Läuft eine Folie über (PT002), entfallen im Bild-Export alle Notizen (Warnung PPTX004); Kommentare hinter dem letzten Folieninhalt gehören zu keiner Folie.
- `Strg+E`: Exportieren
- `Esc`: Abbrechen
- `A / L / B`: Aufgaben / Lösung / Beides (nur im Arbeitsblatt-Dialog)
- `G`: Lernhilfen-Anhang umschalten – aus → alle auf einer Seite → jede auf eigener Seite (nur im Arbeitsblatt-Dialog, wenn das Dokument Lernhilfen hat)
- `K`: Black-Screen im Exportdialog schnell auf `Beides` setzen (nur im Praesentations-Dialog)
- `P`: Format wechseln (Arbeitsblatt: PDF/PNG/PNG-ZIP/HTML, Praesentation: zusaetzlich PPTX)
- `D`: Durchsuchen öffnen
- `?`: Shortcut-Hilfe im Dialog ein/ausblenden

## 5b) Klausuren

- Neue Klausur über `Neu` → „Klausur (.kbw)“. Klausuren zeigen keine Sozialform-Symbole.
- `afb=1|2|3` an Aufgaben/Teilaufgaben, `--hm` als eigene Zeile zwischen zwei Aufgaben für Teil A (hilfsmittelfrei) und Teil B, Teilpunkte in Lösungen als `(2P)`.
- In der Punktklammer einer Lösungszeile außerdem: Weg-Buchstabe für alternative Lösungswege (`(0,5aP)`, `(1bP)`, angezeigt als „Weg A/B“; Zeilen ohne Buchstabe gelten für alle Wege), Höchstwert für summative Optionen (`(1/2P)` = Option mit 1 Punkt, alle Optionen zusammen höchstens 2), Minus für Abzüge je Fehler (`(−0,5P)`) und ein Erwartungstyp (`(0,5P An)` = Ansatz; Kürzel An, Aw, Sa, Fs, En, Er, Be, Bg, Ei, Da, Fo). Der Erwartungshorizont zeigt Wege, Abzüge und Typ-Symbole mit Legende.
- Mit einem zweiten `--hm` davor bekommt die Klausur ein **Deckblatt**: Alles vor dem ersten `--hm` (Hinweise, Bewertungstabelle …, aber keine Aufgaben) steht auf der ersten Seite ohne Teilüberschrift; „Teil A“ beginnt auf einer neuen Seite.
- **Wahlteile:** `--w[k] Titel` eröffnet einen Wahlbereich, jedes weitere `--w Titel` startet den nächsten Wahlteil; die Schüler:innen wählen k der Wahlteile, gewertet werden die angekreuzten. Jeder Wahlteil beginnt auf einer neuen Seite mit Überschrift „Wahlteil 1 – Titel“ und Ankreuzfeld, über dem ersten steht „Wähle k der n Wahlteile; gewertet werden die angekreuzten.“. Alle Wahlteile eines Bereichs brauchen gleich viele Punkte; Bewertungstabelle und Erwartungshorizont zeigen „k aus n“, die AFB-Verteilung steht dann nur je Teil. Mit `--hm` kombinierbar (z. B. Wahlbereich in Teil B).
- Mit `show_student_header: ja` steht die **Schülerkopfzeile** (Name, Lerngruppe, Datum) zusätzlich oben auf jedem Teil, der auf einer neuen Seite beginnt – so tragen auch getrennt eingesammelte Teile Name und Datum.
- **Bonuspunkte:** `bonus=true` an Aufgabe oder Teilaufgabe (z. B. `:::subtask points=2 bonus=true`) – am Kopf steht „+2 Bonuspunkte“; die Punkte zählen nicht zur Gesamtpunktzahl und erscheinen nicht in der Bewertungstabelle, im Erwartungshorizont stehen sie getrennt.
- Unter der Diagnostik zeigt die **Klausur-Übersicht** Punkte und AFB-Verteilung (Prozent bezogen auf die Gesamtpunkte, ohne Bonuspunkte). Die AFB-Verteilung ist eine interne Statistik und steht nicht im Erwartungshorizont.
- Im Exportdialog unter „Inhalt“ → **Erwartungshorizont** (PDF/HTML, Taste `H`).
- `:::evaluation:::` fügt eine Bewertungstabelle ein (auch in Arbeitsblättern).
- Ausführlich: `docs/nutzer/ANLEITUNG_KLAUSUR.md`.

## 6) Hinweise zur Druckfreundlichkeit

- Vorschau immer kurz gegenprüfen (Umbrüche, Seitenwechsel, Lesbarkeit).
- Für stärkeren Ausdruck `Stärker` nutzen.
- Bei Bedarf CSS in `assets/worksheet.css` anpassen.

## 7) Farb- und Druckprofile (praktisch erklärt)

- In der GUI steuerst du den Druckkontrast über `Standard` und `Stärker`.
- `Standard` ist für normale Ausdrucke gedacht.
- `Stärker` erhöht Kontrast und Linienstärke (z. B. für schwächere Drucker, Kopien oder schlechte Lichtverhältnisse).
- Empfehlung: Bei knappen Linien, blassen Gittern oder schwer lesbaren Symbolen direkt auf `Stärker` wechseln.

## 8) CSS-Nutzung – was passiert dabei?

- Die Basisgestaltung liegt in `assets/worksheet.css`.
- Beim Export ergänzt Blattwerk dynamische CSS-Overrides (Seitenformat + Druckprofil) automatisch.
- Zusätzlich werden Schriftfamilie und Schriftgröße aus der GUI als CSS-Variablen gesetzt.
- Deshalb gilt praktisch: **GUI-Auswahl hat Vorrang** gegenüber widersprüchlichen Werten in der CSS-Datei.
- Sinnvolle Aufteilung:
	- Layout/Look allgemein in `worksheet.css` pflegen
	- Format und Druckstärke über die GUI steuern
- Für tiefergehende CSS-Anpassungen: `docs/nutzer/CSS_ANLEITUNG.md`.

## 9) Wo finde ich was?

- Setup/Installation: `README.md`
- Markdown-Syntax (Arbeitsblatt/Präsentation, automatisch generiert): `docs/nutzer/ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md`
- Kurzentwurf-Syntax (automatisch generiert): `docs/nutzer/ANLEITUNG_KURZENTWURF.md`
- Klausur-Funktionen (automatisch generiert): `docs/nutzer/ANLEITUNG_KLAUSUR.md`
- CSS-Anpassung: `docs/nutzer/CSS_ANLEITUNG.md`
- Arbeitsblatt-Regeln (Praxis): `docs/intern/ARBEITSBLATT_NOTIZEN.md`
- Fachkonventionen Mathematik (Schreibweisen, Definitionen): `docs/intern/FACHKONVENTIONEN_MATHEMATIK.md`

## 9a) Blöcke einfügen (Alt+I)

- `Alt+I` öffnet das Menü „Einfügen“. Ein Buchstabe fügt den Block sofort ein, auch wenn er in einem Untermenü steht. Alt darf dabei gedrückt bleiben. Der Buchstabe steht rechts neben jedem Eintrag.
- Buchstaben: `T` Aufgabe, `S` Teilaufgabe, `R` Musterlösung, `F` Info, `M` Material, `H` Hilfe, `A` Auswahlaufgabe, `K` Lückentext, `O` Reihenfolge, `W` Wortsuchrätsel, `B` Tabelle, `E` Koordinatensystem, `N` Zahlengerade, `V` Ankreuztabelle, `X` Kreuzworträtsel, `Z` Zuordnung, `L` Linien, `G` Gitter, `D` Punkte, `P` freier Platz, `U` Mindmap, `Ü` Selbsteinschätzung, `Y` Schreibrahmen, `C` Spalten, `Q` QR-Code, `I` Bild. Bewertungs- und Operatorentabelle sowie die Diagramme haben keinen Buchstaben.
- **Ohne Markierung** steht der Block auf eigenen Zeilen am Cursor. Mitten in einer Zeile wird die Zeile dort geteilt. Der Cursor steht danach im Inhalt.
- **Mit Markierung** wird der markierte Text der Inhalt des Blocks.
  - Steht in der Markierung ein Trenner (`--`, `--!`, `-+` und andere) oder eine einzeilige Blockzeile, entstehen mehrere Blöcke, und die Trenner bleiben dazwischen stehen.
  - Ganz markierte Blöcke werden nicht verschachtelt, sondern bekommen nur den neuen Blocktyp. Optionen, die der neue Typ nicht kennt, fallen weg; die Statusleiste nennt sie.
  - Bei `C` (Spalten) wird jeder durch `--` getrennte Teil eine eigene Spalte, höchstens 6. Ohne `--` kommt die Markierung in die erste von zwei Spalten.
- Ein `Strg+Z` macht das Einfügen ganz rückgängig.
- Nicht möglich, mit Hinweis in der Statusleiste: ein Block in einem anderen Block, Spalten in Spalten, eine Markierung, die einen Block nur teilweise erfasst oder eine Formel `$…$` schneidet, eine Markierung für Blöcke ohne Inhalt (z. B. Bewertungstabelle) und das Einfügen mit mehreren Cursorn.

## 9b) Markdown-Tabellen automatisch umwandeln

- Menü `Extras > Markdown-Tabellen in Blattwerk-Tabellen umwandeln` erkennt gewöhnliche GFM-Markdown-Tabellen (Kopfzeile, `---`-Trennzeile, Datenzeilen) im gerade geöffneten Tab und wandelt sie automatisch in native `:::table`-Blöcke um -- ungewöhnlich formatierte oder sehr exotische Tabellen werden dabei bewusst übersprungen statt riskant falsch umgewandelt (eine Meldung nennt dann den Grund).
- **Ein einziges Ctrl+Z macht den gesamten Umwandlungsvorgang in einem Schritt rückgängig**, egal wie viele Tabellen dabei umgewandelt wurden.
- Betrifft nur Tabellen außerhalb von `:::`-Blöcken. Eine Tabelle mitten im Text eines `:::task`/`:::info`/`:::material`/`:::solution`/`:::help`-Blocks bleibt unangetastet -- sie ließe sich nicht ohne Aufsplitten des umschließenden Blocks umwandeln.

## 10) Schreibbereich mit Live-Diagnostik

- Beim Tippen im Schreibbereich wird die Diagnostik automatisch mit kurzer Verzögerung aktualisiert.
- Warnungen und Fehler werden zeilenweise farbig markiert.
- Unter dem Editor steht eine Diagnostikliste mit Zeile, Code und Meldung.
- Die Bereiche **Diagnostik**, **Klausur-Übersicht** (nur bei Klausuren) und **Struktur** lassen sich einzeln über den Pfeil (▾/▸) bzw. einen Klick auf ihren Titel ein- und ausklappen; Blattwerk merkt sich das für den nächsten Start.
- Klick auf einen Eintrag springt direkt zur betroffenen Zeile (auch bei erneutem Klick auf denselben Eintrag).
- Beim Laden und Speichern einer Datei wird die Diagnostik ebenfalls neu berechnet.
- Warnungen (nicht Fehler) lassen sich per Klick auf die Checkbox links in der Liste als gelesen abhaken; Rechtsklick auf einen Eintrag bietet zusätzlich "Als gelesen markieren"/"Wieder anzeigen" sowie "Alle in diesem Dokument wieder anzeigen". Abgehakte Warnungen bleiben sichtbar (nur grau dargestellt), erscheinen aber beim Kompilieren/Exportieren nicht mehr als Popup -- außer die Warnung verschwindet zwischenzeitlich (z. B. weil die Ursache behoben wurde) und tritt später erneut auf, dann gilt sie wieder als neu.
- Der Abhak-Zustand ist an "Zuletzt geöffnet" gekoppelt: fällt ein Dokument aus dieser Liste, kann sein Abhak-Zustand verschwinden. Ein noch nie gespeichertes Dokument merkt sich Abgehaktes nur bis zum Schließen des Tabs.

## 11) Syntax-Highlighting und Completion im Schreibbereich

- Blattwerk-Syntax wird im Editor farbig dargestellt (Frontmatter, `:::`-Blockkopf, `key=value`-Optionen, Marker `§/%/&`, Listenzeichen).
- In allen Dokumenttypen: `%%Kommentare%%` grau, Formeln `$…$`, Code `` `…` ``, Betonungen wie `**fett**` oder `==markiert==` (Zeichen gedimmt, Inhalt farbig) und Operatoren `!!…!!` in eigener Farbe. Die Schrift bleibt dabei gleich, nur die Farbe ändert sich.
- Im **Kurzentwurf** (`.ebw`): jede `#phase`-Zeile mit eigenem Farbband je Phase und farbigem `t=`/`start=`; jeder Marker (`S>`, `A>`, `s<`, `U>`, `ant<`) in eigener Farbe; jede Zeile im Ton der Spalte, in die sie gehört, auch Folgezeilen ohne Marker und nach einem `|`-Wechsel; Sozialformen in `U>` getrennt nach Gespräch (`LSG`, `SSG`, `Plenum`) und Arbeitsform (`EA`, `PA`, `GA`); die Anmerkung `( … )` am Ende einer Antizipation grau; `---`, `|` und `\` gedimmt. Rot unterlegt sind `ant>`, Text hinter `A>` und ein `|` mitten in einer Zeile.
- Für Vervollständigung im aktuellen Kontext `Strg+Leertaste` drücken.
- Direkt nach `:::` (ohne Leerzeichen) werden automatisch alle möglichen Blocktypen vorgeschlagen.
- `Strg+:` (auf deutscher Tastatur `Strg+Shift+.`) fügt `::: :::` ein, setzt den Cursor dazwischen und öffnet die normale Completion. Auch über `Bearbeiten > Blockpaar ::: ::: einfügen`.
- Snippet-Vorlagen im Schreibbereich sind deaktiviert.
- Als passender Kontext gilt aktuell insbesondere:
	- in öffnenden `:::`-Blockkopfzeilen (nicht bei schließenden `:::`)
	- nach `Enter` innerhalb eines Blocks
	- in Frontmatter-Zeilen
	- direkt nach `key=` in Blockoptionen
- Vorschläge orientieren sich am Cursor-Kontext:
	- Blocktyp nach `:::`
	- Blockoptionen nach Blocktyp (z. B. direkt nach `:::grid ` oder `:::geometry `)
	- Frontmatter-Feldnamen
- Bei Eingaben mit gedrückter `Shift`-Taste bleibt die geöffnete Vorschlagsliste stabil (kein sofortiges Schließen beim Loslassen von `Shift`).
- Nach `key=` in Blockoptionen erscheinen Vorschläge auch automatisch (nicht nur per `Strg+Leertaste`).
- In Klausuren (`.kbw`): In jeder Zeile eines `:::expectation`-Blocks erscheinen nach der Punktzahl und einem Leerzeichen, z. B. `(0,5P `, automatisch die Erwartungstypen mit Symbol, Kürzel und Erklärung. Weitertippen filtert (auch über das Kürzel, z. B. `Bg`); übernommen wird immer der volle Name (`Begründung`).
- Wert-Vorschläge nach `key=` nutzen dieselbe lokale Gewichtungsmechanik wie Blocktyp-Vorschläge.
- In Blockkopfzeilen wird nur ergänzend eingefügt (z. B. Key nach `:::grid `), kein zusätzlicher Block-Wrapper.
- Auf einer reinen `:::`-Zeile im bereits offenen Block (typischer Blockabschluss) öffnet kein Auto-Popup.
- Blocktyp-Vorschläge werden lokal pro Installation gewichtet (häufiger und zuletzt genutzt zuerst).
- Gleichstand bei Blocktypen wird über die feste Blattwerk-Standardreihenfolge aufgelöst.
- Vorschlag mit Doppelklick oder `Enter` übernehmen.
- Solange die Vorschlagsliste offen ist, funktionieren `Pfeil hoch/runter`, `Enter` und `Tab` direkt im Editor.
- `Strg+Enter` oder `Shift+Enter` lehnen eine offene Vorschlagsliste ab und fügen stattdessen einen normalen Zeilenumbruch ein (wie `Enter` ohne offene Vorschlagsliste).
- Die lokale Completion-Gewichtung kann in den Einstellungen über `Ranking zurücksetzen` gelöscht werden.

## 11a) Suchen & Ersetzen im Schreibbereich

- `Strg+F` öffnet die Suchleiste, `Strg+H` öffnet zusätzlich die Ersetzen-Zeile.
- Ist beim Öffnen Text im Schreibbereich markiert, wird er als Suchbegriff übernommen; ohne Markierung bleibt das Suchfeld leer.
- Groß-/Kleinschreibung wird standardmäßig ignoriert; über die Checkbox in der Suchleiste umschaltbar (löst sofort eine neue Suche aus).
- Die Suche ist literal (kein Regex) und zyklisch: "Weiter" am Dokumentende springt zum Anfang, "Zurück" am Anfang zum Ende.
- Die Suche startet ab dem aktuellen Cursor bzw. aktuellen Treffer, nicht immer vom Dokumentanfang.
- Alle Treffer werden markiert, der aktuelle Treffer zusätzlich hervorgehoben. Trefferzähler im Format `3/12`, bei keinen Treffern `0/0`.
- `Enter` im Suchfeld springt zum nächsten Treffer, `Shift+Enter` zum vorherigen.
- `Esc` schließt die Suchleiste und stellt den Fokus im Schreibbereich wieder her.
- Bei leerer Suchanfrage werden keine Treffer markiert und `Ersetzen`/`Alle ersetzen` haben keine Wirkung.
- `Ersetzen` ersetzt nur den aktuellen Treffer und springt danach zum nächsten; `Alle ersetzen` ersetzt alle aktuellen Treffer auf einmal.

## 11b) Mehrere Cursor im Schreibbereich

- `Strg+Klick` setzt einen weiteren Cursor; `Strg+Ziehen` markiert eine weitere Stelle. `Strg+Klick` auf einen vorhandenen Cursor oder in eine vorhandene Markierung entfernt ihn wieder.
- `Strg+Alt+↑ / ↓` setzt einen Cursor über den obersten bzw. unter den untersten.
- Tippen, Rücktaste, Entf, Enter und Tab wirken an allen Cursorn gleichzeitig, ebenso Marker-Tasten wie `*` oder `_` auf Markierungen und `Strg+Rücktaste` / `Strg+Entf`.
- `← / →`, `↑ / ↓`, `Pos1` und `Ende` bewegen alle Cursor, mit `Shift` erweitern sie jede Markierung. Ohne `Shift` geht die Markierung verloren, der Cursor läuft von ihrem aktiven Ende aus weiter.
- `Strg+C` kopiert alle Markierungen zeilenweise. `Strg+V` fügt je Cursor eine Zeile ein, wenn Zeilen- und Cursorzahl übereinstimmen, sonst an jedem Cursor den ganzen Text.
- `Strg+Z` macht einen Tastendruck an allen Cursorn in einem Schritt rückgängig und stellt die Cursor wieder her, auch nachdem du den Modus schon verlassen hast.
- `Esc` oder ein normaler Klick beenden den Modus. Solange mehrere Cursor aktiv sind, öffnet sich keine Vorschlagsliste.
- `Bearbeiten > Formatieren` gibt jedem Cursor ohne Markierung ein leeres Paar (ein Rückgängig-Schritt). Liegen Cursor so dicht, dass sich die Änderungen überschneiden würden, ändert sich nichts und die Statusleiste sagt es. `Bearbeiten > Aus-/Einkommentieren` braucht bei mehreren Cursorn an jedem Cursor eine Markierung.

## 11c) Menü „Bearbeiten“ (Alt+B)

- Enthält alles, was der Schreibbereich per Taste kann, jeweils mit der Taste in Klammern: Rückgängig/Wiederholen, Ausschneiden/Kopieren/Einfügen/Alles auswählen, Suchen/Ersetzen, Aus-/Einkommentieren, das Untermenü „Formatieren“ (Kursiv/Fett, Unterstrichen, Hervorheben, Spoiler, Formel, Code, Hoch- und Tiefstellen/Durchstreichen), „Vorschläge anzeigen“ und „Blockpaar ::: ::: einfügen“.
- **Mit Markierung** wirkt ein Menüeintrag wie seine Taste.
- **Ohne Markierung** schaltet „Aus-/Einkommentieren“ die Zeile des Cursors um. „Formatieren“ fügt ein leeres Paar ein (z. B. `**`) und setzt den Cursor in die Mitte; ein zweiter Aufruf an derselben Stelle steigert bzw. entfernt es wie die Taste. Die Taste selbst tippt ohne Markierung weiter nur ihr Zeichen.
- „Bearbeiten“ und „Einfügen“ sind grau, solange nur die Vorschau sichtbar ist oder kein Dokument geladen ist.
- Die Tasten in Klammern folgen der Einstellung „Shortcut-Hinweise im Menü anzeigen“. Sind die Editor-Kürzel in den Einstellungen ausgeschaltet, fehlen die Hinweise der Editor-Einträge; Rückgängig und Zwischenablage behalten ihren.

## 12) Struktur-Outline

- Unter der Diagnostik gibt es eine Struktur-Liste mit Frontmatter und Blattwerk-Blockköpfen.
- Sie zeigt die Blöcke so, wie sie gedruckt werden. Ein Blockkopf innerhalb eines anderen Blocks ist dort Inhalt und erscheint nicht in der Liste (Diagnose `BL004`).
- Klick auf einen Eintrag springt direkt zur passenden Zeile im Schreibbereich (auch bei erneutem Klick auf denselben Eintrag).
- Die Struktur-Liste wird beim Tippen, Laden und Speichern automatisch aktualisiert.

## 13) Block-Markierung und Blockabschluss

- Öffnende und schließende `:::`-Marker werden farblich hervorgehoben.
- Wenn der Cursor innerhalb eines `:::`-Blocks steht, werden Start- und Endmarker des Blocks als Paar markiert.
- Nach einem schließenden `:::` darf kein weiterer Text in derselben Zeile stehen.
- Falls doch, erscheint der Fehler `BL002`, und der Text hinter `:::` wird markiert. So eine Zeile schließt den Block nicht.
- Ein Block ohne schließende Zeile `:::` meldet den Fehler `BL017` an seiner Kopfzeile.

# Blattwerk Architektur (einfach)

Diese Datei erklärt die Architektur in einfacher Sprache.

Wichtig:
Sie muss immer zusammen mit [docs/intern/ARCHITEKTUR.md](docs/intern/ARCHITEKTUR.md) geändert werden.

Dokumentrollen:
- Die beiden Architekturdateien zeigen nur den aktuellen Zustand.
- Der Aenderungsverlauf steht nur in [docs/intern/DEVELOPMENT_LOG.md](docs/intern/DEVELOPMENT_LOG.md).

## Die Grundidee

Blattwerk hat klare Schichten.
Jede Schicht hat eine Aufgabe.
So vermeiden wir Klebercode und Verwirrung.

## Wer macht was?

- `blattwerk/core`
  - Das ist der Programmkern.
  - Hier werden fachliche Entscheidungen getroffen.
  - Parse, Validate, Render und Build passieren hier.
  - Dokumenttyp-Routing fuer Arbeitsblatt, Praesentation, Klausur, Kurzentwurf und schlichtes Markdown passiert ebenfalls hier.
  - Ein gemeinsamer Cache (`block_computation_cache.py`) sorgt dafuer, dass teure Blockberechnungen (z. B. ein Kreuzworträtsel-Raster) nicht doppelt gerechnet werden, wenn Validate und Render kurz hintereinander laufen.
  - `operator_legend.py` weiss als einzige Stelle, was ein `!!Operator!!`-Marker fachlich bedeutet (Fach-Operatorenliste, Stufen-Verfuegbarkeit) und versorgt Validierung, Arbeitsblatt-Legende und Editor-Autocomplete aus denselben Daten.

- `blattwerk/ui`
  - Hier ist die Oberfläche.
  - Sie nimmt Eingaben an und zeigt Ergebnisse.
  - Sie soll keine Fachregeln erfinden.
  - Tasten stehen nur dort, wo sie gebunden werden: Fenster-Tasten in `blattwerk/ui/blatt_shortcuts.py`, Tasten des Schreibbereichs in `blattwerk/ui/editor_commands.py`, Rückgängig und Zwischenablage in bw-gui. Menütexte mit Taste in Klammern und die Liste im Menü „Shortcuts“ werden daraus erzeugt.
  - Die Menüs „Bearbeiten“ und „Einfügen“ sind grau, solange der Schreibbereich nicht benutzbar ist (nur Vorschau oder kein Dokument).
  - Pop-ups (Dialoge) kommen aus bw-gui; eine eigene Pop-up-Regelung hat Blattwerk nicht. Escape schließt zuerst, was gerade offen ist (auch die Vorschlagsliste), und führt erst danach zur reinen Vorschau zurück.
  - HSM-Vertragslogik (Intent-Katalog, Escape-Prioritaet, Transition-Regeln) liegt zentral in bw-gui (`bw_gui.contracts.hsm`) und `blattwerk/ui/ui_intents.py`.
  - Geoeffnete Markdown-Dateien laufen als Tabs in einer Dokumentleiste; jedes Blatt bleibt als eigener UI-Zustand erhalten.
  - Bereichsauswahl und Tabs sitzen in einer gemeinsamen modernen Steuerleiste; Segment- und Tab-Stile kommen aus bw-gui; `blattwerk/ui/ui_theme.py` definiert keine eigenen ttk-Stile (bw-gui THEME_CONTRACT „Style ownership“).
  - Beim Tab-Wechsel stellt die UI dokumentbezogene Vorschau-Einstellungen wieder her (z. B. Ansicht Aufgabe/Loesung/Erwartungshorizont, DIN A4/A5, Kontrast und Gestaltung).
  - Dazu gehoeren auch Praesentationsoptionen wie Folienformat und Black-Screen-Modus.
  - Beim Tab-Wechsel werden auch Zoom, aktive Seite und Scrollposition des jeweiligen Blatts wiederhergestellt.
  - Vorschauseiten werden pro Tab zwischengespeichert und bei unveraenderten Dateien/Optionen ohne erneutes Kompilieren wiederverwendet.
  - Die Lernhilfen lassen sich in der Vorschau hinter das Blatt haengen (eine Sammelseite oder jede Karte einzeln in A6/A5/A4); der Export uebernimmt diese Wahl als Vorauswahl. Alle Seiten erscheinen im selben Massstab.
  - Tabs werden ueber den festen `×`-Button rechts der Tab-Leiste geschlossen (aktiver Tab); bei vielen Tabs scrollt die Leiste horizontal, der Button bleibt sichtbar.
  - Das Hauptfenster startet maximiert; eine gemerkte Fenstergroesse hat Vorrang.
  - Dateien aus dem Explorer ("Oeffnen mit") oder von der Kommandozeile landen als Tab im bereits laufenden Fenster; ein zweites Fenster entsteht nicht.
  - Alle Oeffnungswege (Dateidialog, Recent-Menue, Shortcut `Z`) laufen ueber denselben UI-Dispatcher; bereits offene Dateien werden fokussiert statt doppelt geoeffnet.
  - Das Hauptfenster kann Vorschau und Schreibbereich einzeln oder zusammen anzeigen.
  - Der Schreibbereich ist gesperrt und deaktiviert dargestellt, solange kein Dokument geladen ist -- er bekommt dann weder beim Wechsel der Ansicht noch per Mausklick Tastaturfokus, und ein bereits vorhandener Fokus wird ihm aktiv entzogen, sobald kein Dokument mehr geladen ist. Damit funktionieren globale Kurzbefehle wie "Datei oeffnen" zuverlaessig. Ein neues Dokument wird erst dann als geladen angezeigt, wenn Inhalt und die zugehoerigen internen Vergleichsdaten vollstaendig bereitstehen -- schlaegt das fehl, bleibt der Schreibbereich sauber leer statt einen falschen oder veralteten Stand zu zeigen.
  - Der Schreibbereich speichert Aenderungen debounced direkt in die Markdown-Datei.
  - Der Schreibbereich zeigt Live-Diagnostik aus dem Programmkern passend zum Dokumenttyp und markiert nur betroffene Zeilen in der UI.
  - Warnungen in dieser Diagnostik-Liste koennen einzeln als gelesen abgehakt werden (Checkbox, Rechtsklick-Menue; das Menue kommt wie die Menueleiste aus bw-gui). Der Abhak-Zustand wird in `blattwerk/storage` gespeichert und ist an "Zuletzt geoeffnet" gekoppelt. Der Programmkern greift auf diesen Speicher nur ueber eine kleine Schnittstelle zu, nie direkt -- so bleibt die Regel "Kern kennt keine Speicherdetails" auch hier eingehalten.
  - Syntax-Highlighting und Completion sind UI-Funktionen; ihre fachlichen Vorschlagsquellen kommen weiterhin aus dem Programmkern.
  - Completion-Kandidaten kommen zentral aus `blattwerk/core/completion_catalogs.py`; die UI hält dafür keine eigenen statischen Fachlisten.
  - Die Vorschlagsliste als Fenster kommt aus bw-gui (`SuggestionPopup`); Blattwerk entscheidet nur, was darin steht, was beim Übernehmen in den Text kommt und welche Tasten sie bedienen.
  - Als Folding-Ersatz gibt es eine Struktur-Outline im UI, die direkt zu Frontmatter/Blockstellen springt.
  - Die Vorschau wird weiterhin bewusst manuell aktualisiert.

- `blattwerk/storage`
  - Hier werden Daten gespeichert und geladen.
  - Pfade und Konfigurationswerte werden hier normalisiert.

- `blattwerk/styles`
  - Hier werden Profile und Designregeln aufgelöst.
  - Hier gehört das Aussehen hin, nicht die Fachlogik.
  - Die Breiten der Randspalten (links Aufgabensymbole, rechts Worterklärungen) stehen an genau einer Stelle (`page_geometry.py`) und speisen sowohl das CSS als auch die Inhaltsbreite für die Spaltenschätzung.

- `blattwerk/cli`
  - Das ist ein Adapter für Werkzeuge wie die Diagnostik-CLI.
  - Der Korrektor holt hier die Bewertungsdaten einer Klausur und lässt Erwartungen ändern. Blattwerk rechnet dabei nur den neuen Text aus; die Datei schreibt der Korrektor.

## Feste Regeln fuer Dokumente

- Welcher Dokumenttyp eine Datei ist, steht nur in der Dateiendung: `.abw` Arbeitsblatt, `.pbw` Praesentation, `.kbw` Klausur, `.ebw` Kurzentwurf, `.mbw` Material, `.md` schlichtes Markdown. Der Inhalt entscheidet das nie.
- Der Eintrag `document_type` im Kopf ist nur eine Kontrolle. Passt er nicht zur Endung, gibt es eine Warnung, aber es gilt die Endung.
- Ein Feld `mode` gibt es nicht mehr. Ob etwas als Folien gezeigt wird oder ohne Sozialform-Symbole, sagt die Typbeschreibung in `document_type_registry.py`. Ob die Loesung sichtbar ist, waehlt man in Vorschau und Export.
- Bei einer unbekannten Endung fragt Blattwerk, ob es die Datei als Markdown lesen soll. Gespeichert wird dann nur eine neue `.md`-Datei.
- `.md`-Dateien werden als normales Markdown gezeigt (mit Tabellen, Code und Formeln), Blattwerk-Bloecke darin nicht.
- Wo das Frontmatter (der `---`-Kopf mit `Titel`, `Fach` usw.) anfaengt und aufhoert, entscheidet nur `blattwerk/core/frontmatter.py`. Die erste Zeile muss genau `---` sein, Schluss ist die naechste Zeile `---` oder `...`. Ein `---` mitten in einer Zeile beendet den Kopf nicht.
- Wer Frontmatter-Eintraege aendern will (z. B. spaeter die Migration oder Schnellkorrekturen), benutzt nur `blattwerk/core/frontmatter_edit.py`. Es aendert nur die betroffenen Zeilen und prueft danach, dass alles andere Zeichen fuer Zeichen gleich geblieben ist. Ist das nicht sicher moeglich, bricht es ab, statt etwas kaputt zu machen.
- Der Kopf von Kurzentwuerfen hat einen eigenen, toleranten Leser und ist davon ausgenommen.

## Umstellung alter `.md`-Dateien (Migration)

- `blattwerk/core/migration/` stellt alte Blattwerk-Dateien mit Endung `.md` auf die neuen Endungen um. Es migriert nur Dateien, deren Typ eindeutig erkennbar ist; alles Unklare oder Widersprüchliche bleibt liegen und wird gemeldet.
- Zuerst wird nur geplant (Dry-Run). Erst ein zweiter Aufruf führt genau diesen Plan aus.
- Jede Datei wird vorher gesichert, das Ziel wird nie überschrieben, jeder Schritt wird in einem Journal festgehalten. Bricht etwas ab, lässt sich der Lauf fortsetzen oder rückgängig machen.
- Während einer Migration startet Blattwerk nicht, und während Blattwerk läuft, startet keine Migration.

## Was heißt Programmkern konkret?

Im Kern läuft immer dieselbe Reihenfolge:
1. Dokument lesen und parsen
2. Dokument prüfen (validieren)
3. Dokument rendern
4. Ausgabe bauen (HTML/PDF)

Der Render-Schritt haengt vom Dokumenttyp ab (also von der Dateiendung):
- Arbeitsblatt-/Loesungspfad fuer Arbeitsblaetter (`.abw`) und Klausuren (`.kbw`)
- Folienpfad fuer Praesentationen (`.pbw`) mit Markersteuerung (z. B. Folienwechsel/Frame/Abschnitt)
- Kurzentwurf-Pfad fuer die integrierte DSL-Runtime (`.ebw`)
- Material-Pfad (`.mbw`) und schlichter Markdown-Pfad (`.md`)

Zusatz im Kern:
- Warntexte aufbereiten (`diagnostic_warnings.py`)
- Typisierte Build-Anfragen (`build_requests.py`)
- Dokumenttyp-Routing und Diagnostikadapter (`document_types.py`, `document_preview_build.py`, `document_export_build.py`, `document_diagnostics.py`)
- Eingebettete Kurzentwurf-Runtime (`blattwerk/core/kurzentwurf_runtime`)
- Material: Druckbögen zum Ausschneiden; jede Datei nennt ihre Unterart (`art: schilder` …), die Unterarten stehen in einer Registry (`blattwerk/core/material/kinds.py`), alle teilen dieselbe Bogen-Engine (`blattwerk/core/material/sheet.py`)
- Zentrale Inline-Formatierung -- fett/kursiv/unterstrichen/Hervorhebung/durchgestrichen/Hoch-/
  Tiefstellung/Code/Spoiler/Kommentar/Worterklärung (`blattwerk/core/inline_markup`); alle Renderpfade und der
  Editor lesen dieselbe Marker-Tabelle statt eigenen Code dafür zu besitzen
- Fachregel für BW/Farbhinweise (`color_mentions.py`)
- Generische Identitaet fuer abgehakte Warnungen (`diagnostic_identity.py`/`diagnostic_acknowledgment.py`) -- kennt keine Blocktypen oder Dokumentarten, jede Diagnosequelle liefert ihre eigene Region/Anker selbst

## Was ist verboten?

- Blindes Retry mit pauschalem Sleep
- Doppelte Parser-Logik in verschiedenen Modulen
- Stille Fallbacks ohne klaren Vertrag
- Fachentscheidungen in der UI

## Was ist als Ausnahme erlaubt?

Retries sind erlaubt, wenn alle Punkte gelten:
- nur an I/O-Grenzen
- nur bei transienten, klassifizierten Fehlern
- begrenzt und mit klarer Fehlermeldung bei Abbruch

## Wie prüfen wir, ob die Architektur gut ist?

Frage 1: Macht die GUI nur Input/Output und View-State?
- Soll: Ja.

Frage 2: Werden Speichermodule konsequent benutzt?
- Soll: Ja, pro Ressource eine führende API.

Frage 3: Weiß jedes Modul nur das Nötige?
- Soll: Ja, nach Schichtgrenzen.

## Dokumentgrenze

Diese Datei ist kein Aenderungsprotokoll.
"Was wurde wann geaendert" steht nur im Development-Log.

## Guardrails (Build, Export, CI)

1. Die Diagnostik-CLI hat klare Modi:
  - `--mode standard`: blockiert kritische Diagnostik
  - `--mode strict`: blockiert jede Diagnostik
  - `--mode permissive`: blockiert nur Fehler (`severity=error`)
2. Export-Regeln bleiben im Kern:
  - Die UI liefert nur Eingaben
  - Ob ein Build blockiert, entscheidet nicht die UI
  - Exportziele werden vor dem Schreiben zentral geprüft
  - interne Technikordner wie `.git` oder `.venv` sind als Ziel gesperrt
3. Persistierte JSON-Pfade im Repo bleiben portabel:
  - keine absoluten Systempfade in getrackten State-JSON-Dateien
  - CI prüft das über `tools/repo_ci/check_no_absolute_paths.py`
4. Bildpfade in Markdown bleiben portabel:
  - der Validator meldet absolute lokale Bildpfade als `PT001`
  - relative Pfade und Web-URLs bleiben erlaubt
5. Development-Log ist Pflicht:
  - keine Feature- oder Architekturänderung ohne Eintrag in [docs/intern/DEVELOPMENT_LOG.md](docs/intern/DEVELOPMENT_LOG.md)
  - der Eintrag passiert im gleichen Arbeitszyklus

## Regel vor jedem Merge

1. Wer entscheidet fachlich?
2. Passen die Schichtgrenzen?
3. Wird eine Brute-Force-Regel verletzt?
4. Wurden beide Architekturdateien zusammen aktualisiert?
5. Wurde bei Feature- oder Architekturänderung [docs/intern/DEVELOPMENT_LOG.md](docs/intern/DEVELOPMENT_LOG.md) aktualisiert?

## Diagramme

- Jeder Diagrammblock steht genau einmal in `blattwerk/core/diagram_block_catalog.py`. Menü, Prüfungen, Hervorhebung und Export lesen von dort.
- Der Text eines Blocks wird von seinem Modul gelesen. Dieselbe Lesung nutzen Vorschau und Prüfung.
- Farben kommen nur aus dem Farbprofil. Im Schwarz-Weiß-Profil sind sie grau.

"""Redaktionelle Prosa-Bausteine für die generierten Blattwerk-Autoren-Anleitungen.

Reine Datendatei (ein Dict aus Textkonstanten, keine Logik) -- vom
300-Zeilen-Limit ausgenommen, analog zu `blatt_validator_constants.py`.

Diese Texte sind **redaktionell**, nicht aus Code abgeleitet: sie erklären
Autor:innen, wozu ein Blocktyp/Feld/Marker gedacht ist und wie man ihn
sinnvoll einsetzt. Die **normativen Fakten** (welche Optionen/Werte
tatsächlich erlaubt sind) kommen ausschließlich aus
`blattwerk/core/markdown_conventions.py`; diese Datei darf ihnen nicht
widersprechen, sie nur erklären.

`assert_prose_coverage()` in `generate_authoring_guides.py` erzwingt, dass
jeder Katalogeintrag (Blocktyp, Frontmatter-Feld, Control-Marker, Geometry-
Sektion, Kurzentwurf-Aspekt) hier einen Eintrag hat -- neue DSL-Elemente im
Code zwingen dadurch zu einem manuellen Doku-Update, bevor CI grün wird.
Geprüft wird nur *Existenz*, nicht inhaltliche Korrektheit (keine
Automatisierung natürlicher Sprache).

Lebt bewusst in `blattwerk/core` statt in `tools/docs` (wo diese Datei ursprünglich
lag): `tools/docs/generate_authoring_guides.py` konsumiert `PROSE_SECTIONS`
für die generierten Anleitungen, aber inzwischen auch die Editor-Completion
(`blattwerk/ui/blatt_ui_editor_completion_context.py`, über
`get_completion_frontmatter_field_detail`/`get_completion_block_type_detail`
in `completion_catalogs.py`) für die Erklärungs-Overlay-Spalte im
Autocomplete-Popup. `blattwerk/core` darf nie von `tools/docs` abhängen -- nur
umgekehrt --, deshalb muss die gemeinsam genutzte Prosa hier liegen, nicht dort.
"""

# line-limit: data-only
from __future__ import annotations

from .authoring_guide_prose_diagrams import DIAGRAM_PROSE_SECTIONS

PROSE_SECTIONS: dict[str, str] = {
    **DIAGRAM_PROSE_SECTIONS,
    # -- Frontmatter: Pflichtfelder --------------------------------------
    "frontmatter:Titel": "Der Titel des Dokuments, erscheint im Dokumentkopf und in der Fensterleiste.",
    "frontmatter:Fach": "Das Unterrichtsfach, erscheint zusammen mit `Thema` in der Metazeile des Dokumentkopfs.",
    "frontmatter:Thema": "Das konkrete Unterrichtsthema, erscheint zusammen mit `Fach` in der Metazeile des Dokumentkopfs.",
    # -- Frontmatter: optionale Felder ------------------------------------
    "frontmatter:presentation_layout": (
        "Wählt das Seitenverhältnis der Folien einer Präsentation (`.pbw`; `presentation_16_9`, "
        "`presentation_16_10` oder `presentation_4_3`). In anderen Dokumenttypen ohne Wirkung."
    ),
    "frontmatter:presentation_show_mini_header": (
        "Blendet in Präsentationen den kleinen Kopfbereich pro Folie (Phasenübersicht) ein/aus. "
        "Standard: an."
    ),
    "frontmatter:presentation_show_section_footer": (
        "Blendet in Präsentationen den Abschnittsfooter (Folienzähler) pro Folie ein/aus. Standard: an."
    ),
    "frontmatter:tag": (
        "Freier Kurzbezeichner, der z. B. als Präfix für automatisch generierte Lernhilfe-Label "
        "verwendet werden kann (siehe `help`-Block-Option `tag`). Muss ein einfacher, "
        "nicht-leerer Textwert sein -- kein YAML-Mapping oder -Liste."
    ),
    "frontmatter:show_student_header": (
        "Blendet die Schülerkopfzeile (Name/Lerngruppe/Datum-Felder) am Dokumentanfang ein/aus. "
        "Standard: aus. Erwartet einen booleschen Wert im Format `ja`/`nein` (auch `true`/`false`, "
        "`1`/`0`, `j`/`n` werden akzeptiert). Stehen `Lerngruppe` bzw. `Datum` im Frontmatter, sind "
        "die Felder vorausgefüllt. In Klausuren mit `--hm` steht dieselbe Kopfzeile zusätzlich oben "
        "auf jedem Teil, der auf einer neuen Seite beginnt (Teil B, mit Deckblatt auch Teil A)."
    ),
    "frontmatter:Lerngruppe": (
        "Füllt das Feld „Lerngruppe“ der Schülerkopfzeile vor (nur sichtbar mit "
        "`show_student_header: ja`). Muss Text sein: Werte, die YAML als Zahl liest, bitte in "
        "Anführungszeichen setzen, z. B. `Lerngruppe: \"11.6\"` (sonst Warnung `FM011`, das Feld "
        "bleibt leer). Der Vorlagen-Platzhalter `Lerngruppe eintragen` zählt als leer."
    ),
    "frontmatter:Datum": (
        "Füllt das Feld „Datum“ der Schülerkopfzeile vor (nur sichtbar mit `show_student_header: ja`) "
        "und erscheint im Erwartungshorizont. Freier Text wie `25.09.26` wird unverändert übernommen, "
        "ein ISO-Datum wie `2026-09-25` als `25.09.2026` angezeigt. Der Vorlagen-Platzhalter "
        "`Datum eintragen` zählt als leer."
    ),
    "frontmatter:show_document_header": (
        "Blendet den Dokumentkopf (Titel, Fach/Thema-Metazeile) ein/aus. Standard: an. Erwartet "
        "denselben booleschen Werttyp wie `show_student_header`."
    ),
    "frontmatter:document_type": (
        "Konsistenzmarker für den Dokumenttyp: muss zur Dateiendung passen (`.abw` → `worksheet`, "
        "`.pbw` → `presentation`, `.kbw` → `exam`, `.ebw` → `kurzentwurf`, `.mbw` → `material`, `.md` → `markdown`). "
        "Der Typ selbst kommt immer aus der Endung; ein abweichender Wert erzeugt eine Warnung "
        "(`FM008`), ein ungültiger `FM010`, ein fehlender in Blattwerk-Dateien `FM009`. Blattwerk "
        "setzt ihn beim Anlegen und bei Speichern-unter in einen anderen Blattwerk-Typ automatisch."
    ),
    "frontmatter:lochen": (
        "Aktiviert einen vergrößerten linken Rand für Lochung beim Ausdrucken (`ja`/`nein`, Standard: "
        "`nein`). Aktuell nicht durch den Markdown-Validator wertgeprüft; ungültige Werte werden beim "
        "Rendern stillschweigend als `nein` behandelt."
    ),
    "frontmatter:copyright": (
        "Ersetzt den Standard-Copyright-Text im Footer durch einen eigenen Text. Ohne dieses Feld wird "
        "automatisch ein Standardtext mit aktuellem Jahr eingesetzt."
    ),
    "frontmatter:Stufe": (
        "Die Jahrgangsstufe -- schränkt ein, welche `!!Operator!!`-Bezeichnungen für dieses Dokument "
        "gültig sind und im Editor vorgeschlagen werden (siehe `data/operatoren/<fach>.json`, "
        "`stufengruppen`). Ohne `Stufe` gelten alle für `Fach` hinterlegten Operatoren als verfügbar, "
        "unabhängig von ihrer Stufenzuordnung. Hat aktuell keine Wirkung außerhalb der "
        "Operatoren-Verfügbarkeit (kein Einfluss auf Layout/Rendering)."
    ),
    "frontmatter:worksheet_type": (
        "Rein informatives Feld für eine Dokumentart-Bezeichnung. **Hinweis:** wird aktuell an keiner "
        "Stelle aus dem Dokument gelesen oder angezeigt -- ohne Wirkung im Build-/Render-Pfad."
    ),
    "frontmatter:font_profile": (
        "Legt die Schrift des Dokuments fest und hat Vorrang vor der Schriftwahl der App. Erlaubt sind "
        "die Schlüssel der Schriftprofile, z. B. `segoe`, `arial`, `comic_sans_ms` oder die mitgelieferten "
        "Schriften `comic_neue`, `andika`, `fredoka`, `patrick_hand`, `indie_flower`, `gloria_hallelujah`, "
        "`short_stack`. Das Schriftmenü der Vorschau schreibt diesen Eintrag selbst; \"Standard "
        "(App-Einstellung)\" entfernt ihn. Ein unbekannter Wert ergibt die Warnung `FM012`, gerendert wird "
        "dann mit der App-Schrift."
    ),
    "frontmatter:Sprache": (
        "Sprache der Texte, die Blattwerk selbst ins Dokument schreibt (Schülerkopfzeile, "
        "\"Aufgabe N\", Punkte, \"Lösung\", Lösungs-Badge, Schuljahr, Seitenzahlen, Klausurteile, "
        "Bewertungstabelle, Lernhilfen-Verweise). Ohne Angabe gilt der Programm-Standard Deutsch. "
        "Erlaubt: `de`, `pt-BR` (Groß-/Kleinschreibung egal); ein unbekannter Wert ergibt die Warnung "
        "`FM013`, gerendert wird dann deutsch. Den Inhalt selbst übersetzt das Feld nicht. Deutsch "
        "bleiben Erwartungshorizont und Operatorentabelle (ihre Definitionen sind deutsche Fachdaten)."
    ),
    # -- Control-Marker ----------------------------------------------------
    "marker:pagebreak": (
        "`--!` auf einer eigenen Zeile erzwingt einen harten Seiten-/Folienumbruch an dieser Stelle "
        "-- der Marker, um in einer Präsentation gezielt eine **neue** Folie zu beginnen."
    ),
    "marker:framebreak": (
        "`-+` auf einer eigenen Zeile erzeugt im Präsentationsmodus einen neuen Frame, der den "
        "bisherigen Folieninhalt beibehält und um den folgenden Inhalt ergänzt -- für das "
        "schrittweise Aufbauen **desselben** Gedankens auf **derselben** Folie (z. B. Punkt für "
        "Punkt aufdecken). Der Präsentations-Exportdialog bietet eine Option, diese schrittweisen "
        "Folien beim Export zu einer einzigen finalen Folie zusammenzufassen; sie gilt auch für ein "
        "Handout-PDF (2, 4 oder 6 Folien pro A4-Seite). **`-+` ist kein "
        "Folientrenner:** wird er anstelle von `--!` verwendet, um inhaltlich neue/andere Folien "
        "einzuleiten, sammelt sich der gesamte bisherige Inhalt auf einer einzigen, zunehmend "
        "überfüllten Folie an, statt eine neue zu beginnen -- für einen echten Folienwechsel immer "
        "`--!` verwenden."
    ),
    "marker:slidechromeoff": (
        "`--hf` auf einer eigenen Zeile blendet auf der aktuellen Folie Mini-Header und Footer "
        "(Phasenübersicht + Folienzähler) aus, ohne das globale Präsentationslayout zu verändern -- "
        "nützlich für Folien mit wenig Platz."
    ),
    "exam:intro": (
        "Eine Klausur ist eine Blattwerk-Datei mit der Endung `.kbw`. Sie nutzt denselben "
        "`:::`-Blockdialekt wie ein Arbeitsblatt (siehe "
        "[`ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md`](ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md)), "
        "zeigt aber keine Sozialform-Symbole und bietet zusätzlich Anforderungsbereiche, den "
        "Hilfsmittel-Trenner `--hm`, die Klausur-Übersicht und den Erwartungshorizont. Die "
        "Diagnose-Codes (`KL…`, `PK…`, `SL…`, `EV…`) stehen in [`VALIDATOR.md`](VALIDATOR.md)."
    ),
    "exam:overview": (
        "Unter der Diagnostik zeigt der Editor bei Klausuren live die Gesamtpunkte und ihre Verteilung "
        "auf AFB I/II/III, mit `--hm` zusätzlich je Teil. Die Prozentangaben beziehen sich immer auf "
        "die Gesamtpunktzahl der Klausur. Fehlen Punkte oder Anforderungsbereiche, steht dort "
        "„unvollständig“ mit dem Grund statt einer Prozentzahl."
    ),
    "exam:expectation_kinds": (
        "Ein Wort nach dem P einer Erwartung (`:::expectation`) benennt, was für eine Leistung erwartet "
        "wird, z. B. `Ableitung gebildet (0,5P Anwendung)` oder kurz `(0,5P Aw)`; Groß-/Kleinschreibung ist "
        "egal. Der Erwartungshorizont zeigt das Symbol vor dem Text und erklärt am Ende die verwendeten "
        "Typen mit genau den Sätzen aus dieser Tabelle. Im Editor "
        "erscheinen die Typen als Vorschläge, sobald nach dem P ein Leerzeichen steht; übernommen wird der "
        "volle Name. Lernhilfen sind in Klausuren erlaubt, ihre Nutzung soll aber Punkte kosten: Jede "
        "(Teil-)Aufgabe mit Lernhilfe braucht in ihren Erwartungen (oder denen der zugehörigen Aufgabe) "
        "einen Abzug vom Typ Lernhilfe, z. B. `Lernhilfe genutzt (−1P Lh)`, sonst warnt `KL013`. Der "
        "Erwartungshorizont beschriftet ihn als „Abzug bei Nutzung der Lernhilfe“; ohne Minuszeichen ist "
        "der Typ die Warnung `SL023`."
    ),
    "exam:print_map": (
        "Beim PDF-Export einer Klausur merkt sich Blattwerk unsichtbar im PDF, wo jede Aufgabe und "
        "Teilaufgabe und jedes Ankreuzkästchen steht (aus `:::mc`, `:::checkgrid` und „Diesen Wahlteil "
        "wähle ich.“): nur Seiten, Rechtecke, Aufgabennummern und welches Kästchen richtig ist, keine "
        "Namen. Der Korrektor (im Schulpilot) nutzt das, um die Scans der Abgaben aufzuteilen und Kreuze "
        "zu lesen; er liest es aus `<Name>.pdf` neben "
        "der `.kbw`, also aus dem Export unter dem vorgeschlagenen Namen. Ändert sich danach etwas, das "
        "auf dem Aufgabenblatt steht, gilt dieses PDF als veraltet, und der Korrektor bittet darum, neu "
        "zu exportieren. Geänderte Erwartungen (`:::expectation`) und Musterlösungen (`:::solution`) "
        "machen das Aufgaben-PDF nicht veraltet. Die Lösungs-PDF trägt dieselbe Angabe für die "
        "Lösungsfassung; der Korrektor sucht sie unter dem Namen, den der Exportdialog vorschlägt "
        "(Einstellung „Lösungs-Suffix“, Standard `_loesung`)."
    ),
    "exam:expectation_horizon": (
        "Im Exportdialog einer Klausur gibt es unter „Inhalt“ den Punkt „Erwartungshorizont“ (PDF oder "
        "HTML); in der Vorschau ist er die dritte Ansicht neben Aufgabe und Lösung (`Tab` schaltet reihum). Er listet je (Teil-)Aufgabe nur die Erwartungen aus `:::expectation` mit ihren Teilpunkten, "
        "ohne Aufgabentext und ohne Musterlösung, mit einer leeren Spalte „erreicht“ (die Spalte „Nr.“ "
        "zeigt nur selbst geschriebene Nummern), dazu Teilsummen je Hilfsmittel-Teil "
        "(Bonuspunkte getrennt, z. B. „17 P + 2 Bonuspunkte“). Die AFB-Verteilung ist eine interne "
        "Statistik und steht nur in der Klausur-Übersicht des Editors. Alternative Wege stehen mit „Weg A:“ "
        "vor dem Text, Optionen mit „Option:“ (dazu eine Zeile mit ihrem Höchstwert), Abzüge je Fehler "
        "und Abzüge bei Nutzung der Lernhilfe am "
        "Tabellenende, Erwartungstypen als Symbol vor dem Text; am Ende erklärt eine Legende die "
        "verwendeten Typen mit je einem kurzen Satz. "
        "Widersprüchliche Punkte verhindern den Export; fehlende Teilpunkte "
        "(`SL005`) oder Erwartungen (`SL007`) werden nur angemerkt."
    ),
    "marker:aidsplit": (
        "`--hm` auf einer eigenen Zeile trennt in einer Klausur (`.kbw`) den hilfsmittelfreien Teil "
        "vom Teil mit Hilfsmitteln: davor erscheint \"Teil A – hilfsmittelfrei\", am Marker beginnt "
        "eine neue Seite mit \"Teil B – mit Hilfsmitteln\"; die Aufgabennummern laufen weiter, Punkte "
        "und AFB werden je Teil ausgewertet. Nur zwischen zwei Aufgaben; in anderen Dokumenttypen "
        "ohne Wirkung. Ein zweites `--hm` davor trennt ein Deckblatt ab: Alles vor dem ersten `--hm` "
        "(Hinweise, Bewertungstabelle …, aber keine Aufgaben) steht auf der ersten Seite ohne "
        "Teilüberschrift, \"Teil A\" beginnt dann auf einer neuen Seite. Mehr als zwei `--hm` sind ein Fehler. "
        "Mit `show_student_header: ja` trägt jeder Teil, der auf einer neuen Seite beginnt, oben "
        "die Schülerkopfzeile (Name, Lerngruppe, Datum), damit getrennt eingesammelte Teile beschriftet sind."
    ),
    "marker:choicesplit": (
        "Wahlteile in einer Klausur (`.kbw`): `--w[k] Titel` auf einer eigenen Zeile eröffnet einen "
        "Wahlbereich, jedes weitere `--w Titel` startet den nächsten Wahlteil desselben Bereichs. Von den "
        "n Wahlteilen wählen die Schülerinnen und Schüler k (1 ≤ k < n); gewertet werden die angekreuzten, auch wenn mehr bearbeitet wurde. Der Bereich endet am nächsten "
        "`--hm` oder am Dokumentende; nach `--hm` kann ein weiterer Bereich mit `--w[k]` beginnen. Jeder "
        "Wahlteil beginnt auf einer neuen Seite mit der Überschrift \"Wahlteil 1 – Titel\" (ohne Titel nur "
        "\"Wahlteil 1\") und einem Ankreuzfeld \"Diesen Wahlteil wähle ich.\"; über dem ersten steht "
        "\"Wähle k der n Wahlteile; gewertet werden die angekreuzten.\". Alle Wahlteile eines Bereichs müssen gleich viele Punkte haben; "
        "die erreichbare Gesamtpunktzahl zählt k Wahlteile. Aufgabennummern laufen durch. Bewertungstabelle "
        "und Erwartungshorizont gruppieren nach Teilen mit \"k aus n\"; die AFB-Verteilung steht dann nur "
        "je Teil. Aufgaben vor dem ersten Bereich (ohne `--hm`) bilden den Pflichtteil (ohne Überschrift). "
        "Fehler blockieren den Export: `--w` ohne offenen Bereich (`KL008`), `--w[k]` in einem offenen "
        "Bereich (`KL009`), ungültiges k (`KL010`), ungleiche Punkte (`KL011`), `--w` außerhalb von "
        "Klausuren (`KL012`); jeder Wahlteil braucht eine Aufgabe (`KL004`). Ein Wahlteil ohne Titel "
        "ergibt nur eine Warnung (`KL014`)."
    ),
    "marker:sectionmark": (
        "`--# Abschnittsname` setzt den aktuellen Abschnittsnamen für die Footer-Navigation in "
        "Präsentationen. Alles nach `--# ` bis Zeilenende wird als Abschnittstitel übernommen."
    ),
    "marker:vspacer": (
        "`-=<css-länge>` (z. B. `-=0.5cm`, `-=2,5mm`, `-=20px`) erzeugt vertikalen Abstand in voller Seiten-/"
        "Spaltenbreite -- nützlich zum manuellen Feintuning des Layouts."
    ),
    "marker:soft_section_break": (
        "`--` auf einer eigenen Zeile markiert einen Abschnittswechsel ohne zusätzlichen vertikalen "
        "Abstand. Abschnitte halten im Druck zusammen: Passt ein Abschnitt nicht mehr auf die Seite, "
        "beginnt er auf der nächsten. Ohne ein einziges `--` fließt das Blatt frei über die Seiten; "
        "Aufgaben bleiben dabei bei ihrem Antwortfeld. Ein Abschnitt, der länger als eine Seite ist, "
        "beginnt trotzdem auf einer neuen Seite -- lange Abschnitte deshalb mit weiteren `--` "
        "teilen. Die normale Markdown-Trennlinie `---` ist demgegenüber **kein** Blattwerk-"
        "Kontrollmarker, sondern gewöhnliches Markdown: eine sichtbare Linie mit etwas Abstand, "
        "ohne Abschnittswechsel."
    ),
    "blocks:closing_rule": (
        "**Jeder Block braucht sein eigenes `:::`, bevor der nächste Block beginnt -- Verschachtelung "
        "ist nicht erlaubt.** Das gilt uneingeschränkt auch für `columns`/`nextcol`/`endcolumns`: das "
        "sind ganz normale Blocktypen wie jeder andere, kein syntaktischer Sonderfall. Bei fehlendem "
        "Inhalt kann die Kurzform `:::blockname ... :::` (öffnendes und schließendes `:::` auf "
        "derselben Zeile) verwendet werden, z. B. `:::nextcol :::`."
    ),
    "blocks:css_lengths": (
        "**Längenangaben** (`height`, `width`, `gap`, `scale`, `-=` ...) sind CSS-Längen: eine Zahl "
        "**mit Einheit**, z. B. `3cm`, `2,5cm`, `12mm`, `70%`, `1.5em` (erlaubt: `cm`, `mm`, `in`, "
        "`pt`, `px`, `%`, `em`, `rem`, `vw`, `vh`, `vmin`, `vmax`). Dezimalkomma und -punkt sind "
        "gleichwertig. Eine Zahl ohne Einheit (`height=3`) ist keine Länge und wird als `OP006` "
        "gemeldet; der Block nutzt dann seinen Standardwert. `auto` gilt nur dort, wo die "
        "Blockreferenz es unter \"Erlaubte Werte\" nennt."
    ),
    "markdown:math_formulas": (
        "Überall, wo `**fett**`/`*kursiv*` funktioniert, funktioniert auch `$formel$` (Inline) und "
        "`$$formel$$` (freistehend) für mathematische Formeln (LaTeX-Syntax, z. B. `$\\frac{a}{b}$`, "
        "`$x_i$`). Vorschau und PDF setzen Formeln auch ohne Internet. Eine exportierte HTML-Datei "
        "lädt MathJax beim Öffnen von einem CDN nach; ohne Internet zeigt sie die rohe Formel-Quelle "
        "als lesbaren Text -- der HTML-Export weist nicht-blockierend darauf hin (`MJ001`). Ein "
        "einzelnes, nicht als Formel gemeintes `$`-Zeichen (z. B. `$5`) wird nicht fälschlich als "
        "Formelbeginn erkannt, solange kein passendes zweites `$` unmittelbar danach folgt. "
        "`**$formel$**`/`**$$formel$$**` setzt die Formel selbst fett (nicht nur Text drumherum) -- "
        "praktisch, um z. B. ein Endergebnis hervorzuheben. Das funktioniert nicht für eine ganze "
        "mehrzeilige LaTeX-Umgebung in Fett (z. B. `$$\\begin{aligned}...\\end{aligned}$$`); dort "
        "stattdessen nur Teile der Formel oder den umgebenden Text fett setzen."
    ),
    "presentation:visibility": (
        "Eine Präsentation (`.pbw`) ist Aufgabenblatt und Lösung zugleich: Es gibt **keinen "
        "Lösungs-Umschalter**, und **jeder Block wird angezeigt** -- auch `:::solution`, im "
        "gewohnten Lösungsdesign (z. B. auf einer Auflösungsfolie nach `--!`). Ob Lösungen *in* "
        "einem Block eingetragen sind, entscheidet `mode` an Antwort- und Diagrammblöcken "
        "(`cloze`, `table`, `mc`, `grid`, `chart` …): ohne Angabe bzw. `mode=worksheet` bleiben "
        "Lücken und Felder leer, `mode=solution` trägt die Lösungen (`%`-Teile, Lösungszellen) ein. "
        "Derselbe Lückentext kann also auf einer Folie leer und auf der nächsten mit "
        "`mode=solution` ausgefüllt stehen. An allen anderen Blöcken (`task`, `subtask`, `info`, "
        "`material` …) wirkt `mode`/`show` in Präsentationen nicht und wird gemeldet (`OP004`); "
        "`%`-Teile im Aufgabentext erscheinen dort nie (`AN055`) -- Lösungen gehören in "
        "`:::solution` oder einen Antwortblock mit `mode=solution`."
    ),
    # -- Kurzentwurf ---------------------------------------------------------
    "kurzentwurf:phases": (
        "Ein Kurzentwurf gliedert sich in `#phase`-Abschnitte. Wichtig: der nach `#` getippte Hashtag "
        "ist **nicht** derselbe Text wie der Anzeigename der Phase (siehe Tabelle unten) -- z. B. "
        "heißt die Phase `Ergebnissicherung`, aber der Hashtag lautet `#sicherung`, und "
        "`Didaktische Reserve` ist `#reserve`. `t=<minuten>` gibt die Dauer der Phase an und ist "
        "optional; ohne Zeitangaben wird die Phase ohne Zeitlabel gerendert. `Hausaufgabe` und "
        "`Didaktische Reserve` benötigen nie ein `t=...` (fließen nicht in die Zeitrechnung ein). "
        "Zusätzlich gibt es `start=HH:MM` als optionales Attribut im `#phase`-Header: das steuert "
        "**nicht** die Zeitberechnung, sondern ist nur ein Plausibilitäts-Check gegen die aus `t=` "
        "fortlaufend berechnete Startzeit -- weicht `start=` davon ab, wird es ignoriert und es "
        "erscheint lediglich die Warnung `KZF136`. Jede Phase darf mehrfach im selben Dokument "
        "vorkommen (Wiederholungen werden automatisch mit römischen Ziffern durchnummeriert, z. B. "
        "\"Erarbeitung I\"/\"Erarbeitung II\") und es gibt **keine** vorgeschriebene Reihenfolge der "
        "Phasen -- sie können in beliebiger, auch wiederholter Abfolge auftreten. Einzige Ausnahme "
        "(Spalte \"Platz im Verlauf\"): Die `Didaktische Reserve` gehört an die Stelle, an der sie "
        "inhaltlich stattfinden würde, und darf den Verlauf nicht beenden -- sonst erscheint die "
        "Warnung `KZF049`. Eine `Hausaufgabe` danach zählt dabei nicht mit."
    ),
    "kurzentwurf:phase:einstieg": (
        "Aktiviert Vorwissen, schafft Zieltransparenz und weckt Interesse am neuen Thema."
    ),
    "kurzentwurf:phase:erarbeitung": (
        "Kernphase, in der sich die Lernenden aktiv mit dem neuen Inhalt auseinandersetzen (z. B. in "
        "Einzel-, Partner- oder Gruppenarbeit)."
    ),
    "kurzentwurf:phase:sicherung": (
        "Hält die Ergebnisse der Erarbeitung fest und macht sie für alle sichtbar/verfügbar, z. B. "
        "im Plenum oder an der Tafel."
    ),
    "kurzentwurf:phase:vertiefung": (
        "Wendet das Gelernte in einem neuen Kontext an oder festigt es durch Übung/Transfer."
    ),
    "kurzentwurf:phase:hausaufgabe": (
        "Beschreibt die Hausaufgabe. Läuft außerhalb der Unterrichtszeit und fließt deshalb nicht in "
        "die `t=`-Zeitrechnung der Stunde ein. **Braucht trotzdem die volle Segment-/"
        "Zeilenmarker-Struktur** (mindestens ein Segment mit `S>`/`A>`/`s<`/`U>`) -- nur das fehlende "
        "`t=` ist optional, nicht die Struktur selbst (sonst `KZF048`/`KZF102`)."
    ),
    "kurzentwurf:phase:reserve": (
        "Optionaler Puffer für den Fall, dass mehr Zeit übrig bleibt als geplant. Fließt wie "
        "`Hausaufgabe` nicht in die `t=`-Zeitrechnung ein, braucht aber ebenso die volle "
        "Segment-/Zeilenmarker-Struktur (sonst `KZF048`/`KZF102`). Steht chronologisch an der Stelle, "
        "an der sie stattfinden würde, z. B. vor der Phase, deren Aufgabe auf sie folgt -- nie am "
        "Ende des Verlaufs (`KZF049`)."
    ),
    "kurzentwurf:identity_meta": (
        "Titel, Untertitel und globale Startzeit können sowohl im YAML-Frontmatter (`---`-Block) als "
        "auch als einzelne `@title:`/`@subtitle:`/`@start:`-Metazeilen im Dokument gesetzt werden -- "
        "beide Varianten verstehen dieselben deutschen/englischen Alias-Schreibweisen (z. B. "
        "`Stundenthema` für den Titel, `Lerngruppe` für den Untertitel)."
    ),
    "kurzentwurf:legacy_detection_only": (
        "Diese Felder werden derzeit ausschließlich zur Erkennung älterer Kurzentwurf-Dokumente "
        "berücksichtigt (falls kein explizites `document_type: kurzentwurf` gesetzt ist). Sie steuern "
        "weder Inhalt noch Darstellung des gerenderten Kurzentwurfs und sollten für neue Dokumente "
        "nicht als funktionale DSL-Felder verwendet, sondern höchstens als rein organisatorische "
        "Notiz betrachtet werden."
    ),
    "kurzentwurf:legacy:Dauer": ("Historische Freitext-Angabe zur geplanten Stundendauer."),
    "kurzentwurf:legacy:Kompetenzen": ("Historische Freitext-Auflistung angesprochener Kompetenzen."),
    "kurzentwurf:legacy:Material": (
        "Historische Materialliste. Für neue Dokumente stattdessen das YAML-Frontmatter-Feld "
        "`Material` im Schnellstart-Beispiel oben verwenden (dort aktiv gerendert)."
    ),
    "kurzentwurf:legacy:Oberthema": ("Historisches Feld für ein übergeordnetes Reihenthema."),
    "kurzentwurf:legacy:Stundentyp": ("Historisches Feld für eine Stundentyp-Bezeichnung (z. B. Einführung)."),
    "kurzentwurf:legacy:Stundenziel": ("Historisches Feld für das übergeordnete Stundenziel."),
    "kurzentwurf:legacy:Teilziele": ("Historische Freitext-Auflistung von Teilzielen der Stunde."),
    "kurzentwurf:legacy:Unterrichtsbesuch": (
        "Historisches Feld, ursprünglich zur Kennzeichnung von Unterrichtsbesuchs-Kurzentwürfen."
    ),
    "kurzentwurf:markers": (
        "Innerhalb einer Phase gliedern Zeilenmarker den Inhalt in drei Spalten (Lernschritte/"
        "Lernaktivitäten/Lernumgebung) plus eine Antizipations-Spur -- siehe die einzelnen Marker "
        "unten. Zusätzlich: `---` allein auf einer Zeile trennt zwei Segmente innerhalb derselben "
        "Phase; `|` allein auf einer Zeile springt ohne Werteingabe zur nächsten Spalte."
    ),
    "kurzentwurf:social_forms": (
        "Die Sozialform in `U>` entscheidet, ob ein Segment Antizipationen erwartet. Blattwerk "
        "erkennt die Kürzel und Schreibweisen aus der Tabelle als einzelne Wörter, Groß/Klein egal. "
        "Nennt `U>` nur Arbeitsformen, findet kein Unterrichtsgespräch statt und `KZF152` "
        "entfällt. Steht dort eine Gesprächsform (auch gemischt wie `EA → LSG`) oder keine "
        "erkennbare Sozialform, bleibt die Erinnerung an `ant<` bestehen."
    ),
    "kurzentwurf:marker:S>": ("Beginnt die Spalte Lernschritte; der Inhalt steht direkt hinter `S>` auf derselben Zeile."),
    "kurzentwurf:marker:A>": (
        "Schaltet die aktive Spalte auf Lernaktivitäten um, trägt aber selbst **keinen** Inhalt -- "
        "Inhalt direkt hinter `A>` auf derselben Zeile ist ungültig und löst `KZF150` aus. Der "
        "eigentliche Inhalt gehört auf eine folgende `s<`-Zeile."
    ),
    "kurzentwurf:marker:s<": (
        "Lernaktivität der Lernenden -- der eigentliche Inhalt der Spalte Lernaktivitäten, folgt "
        "typischerweise auf `A>`. Inhalt in dieser Spalte vor dem ersten `s<` löst `KZF151` aus."
    ),
    "kurzentwurf:marker:U>": (
        "Beginnt die Spalte Lernumgebung/Sozialform; Inhalt direkt hinter `U>`. Materialangaben "
        "(z. B. welches Arbeitsblatt verwendet wird) gehören strukturell ausschließlich hierhin -- "
        "keine andere Spalte ist dafür vorgesehen."
    ),
    "kurzentwurf:marker:ant<": (
        "Markiert eine antizipierte Schüler:innen-Antwort/-Reaktion zum jeweiligen Lernschritt -- "
        "**nicht nur Fehlvorstellungen**, sondern gute, neutrale wie falsche erwartete Antworten "
        "gleichermaßen. Antizipationen sind **mündliche Äußerungen im Unterrichtsgespräch**, "
        "wörtlich so, wie Lernende sie sagen würden -- keine Arbeitsergebnisse. In einem Segment "
        "mit Gesprächsform oder ohne erkennbare Sozialform sollte nach jedem `s<` ein `ant<` "
        "stehen, sonst erscheint die Warnung `KZF152`. Nennt `U>` nur Arbeitsformen (siehe "
        "Sozialformen unten), entfällt die Warnung. Gehört ausschließlich in einen `A>`-Block, direkt hinter das zugehörige `s<`: "
        "steht `ant<` vor dem ersten `s<` eines Segments oder hinter `S>`-/`U>`-Inhalt (bzw. nach "
        "einem `|`-Spaltenwechsel), erscheint die Warnung `KZF154`. Im Rendering steht jede "
        "Antizipation direkt unter dem `s<`, hinter dem sie im Quelltext steht. Jede Zeile eines "
        "`ant<`-Blocks ist eine Äußerung und wird **ohne Anführungszeichen** geschrieben "
        "(z. B. `ant< - Das sind Hundertstel.`); Blattwerk setzt „…“ selbst. Eine Klammer am "
        "Zeilenende ist eine Anmerkung: sie steht hinter dem schließenden Anführungszeichen und "
        "erscheint grau (z. B. `- Das sind Zehntel. (Fehlvorstellung)`). Trotzdem gesetzte "
        "Anführungszeichen werden ignoriert und einmal pro `ant<`-Block mit der Warnung `KZF155` "
        "gemeldet."
    ),
    "kurzentwurf:line_breaks": (
        "Zeilenumbrüche funktionieren in allen Zellen wie im Arbeitsblatt: eine Folgezeile ohne "
        "Marker erscheint in derselben Zelle in einer neuen Zeile, eine **Leerzeile** beginnt einen "
        "neuen Absatz und bleibt als Leerzeile sichtbar. Leerzeilen direkt vor einem neuen Marker, vor `---` oder "
        "vor der nächsten `#phase` bleiben wirkungslos. Ausnahme Lernaktivitäten: nach `s<` gilt "
        "jede Folgezeile als **eigener** \"S:innen\"-Eintrag. Soll ein Eintrag stattdessen nur in "
        "einer neuen Zeile weiterlaufen, endet die Zeile davor mit einem `\\` (z. B. "
        "`s< beschreiben die Grafik \\` und darunter `und vergleichen sie`). In den anderen Spalten "
        "ist das `\\` unnötig und wird einfach entfernt; ein doppeltes `\\\\` bleibt als Text stehen."
    ),
    "kurzentwurf:math_formulas": (
        "In jeder Zelle funktionieren Formeln `$formel$` in LaTeX-Syntax (z. B. "
        "`$\\frac{a}{b}$`, `$x^2$`) wie im Arbeitsblatt. `$$formel$$` ist ebenfalls erlaubt, wird im "
        "Kurzentwurf aber genauso **im Fließtext** gesetzt wie `$formel$` (keine eigene, zentrierte "
        "Formelzeile -- dafür sind die Tabellenzellen zu schmal; der Editor weist mit dem abhakbaren "
        "Hinweis `KZF161` darauf hin). Vorschau und PDF setzen Formeln auch ohne Internet. Eine "
        "exportierte HTML-Datei lädt MathJax beim Öffnen von einem CDN nach; ohne Internet zeigt "
        "sie die rohe Formel-Quelle als Text -- der HTML-Export weist einmal pro Dokument darauf hin "
        "(`KZF160`). Ein einzelnes `$` wie in `$5` wird nicht als Formelbeginn erkannt."
    ),
    "kurzentwurf:marker:ant>": (
        "**Kein** gültiger Alias von `ant<`, obwohl es vom Zeilenmarker-Muster erkannt wird -- führt "
        "immer zum Fehler `KZF153` (\"Bitte ant< verwenden\"). Nur `ant<` verwenden."
    ),
    # -- Geometry --------------------------------------------------------
    "geometry:block_options": (
        "`:::grid` und `:::geometry` unterstützen die Option `line=solid|dashed` (Standard: `solid`), "
        "die den Linienstil des Rasterhintergrunds selbst steuert -- unabhängig vom gleichnamigen "
        "`line`-Feld von `pairs`/`functions` auf Objektebene (siehe unten), das nur die einzelne "
        "Strecke bzw. den einzelnen Graphen betrifft. "
        "Nur `:::geometry` hat zusätzlich `background=none|lines|dots` (Standard `none`) -- ohne "
        "Angabe bleibt die Fläche leer, `lines` zeichnet dasselbe Karoraster wie `:::grid`, `dots` "
        "ein Punktraster."
    ),
    "geometry:points": (
        "Einzelne markierte Punkte im Raster. Im Achsenmodus (`axis=true`) werden `x`/`y` als "
        "mathematische Koordinaten interpretiert, sonst `col`/`row` (bzw. `x`/`y` als Alias) als "
        "Rasterkoordinaten mit Ursprung unten links (`(0, 0)`, `row` zählt nach oben) -- wie bei allen "
        "anderen Sektionen. `label` beschriftet den Punkt. `color` (beliebiger CSS-Farbwert) "
        "und `thickness` (positive Zahl) sind optional -- fehlt einer der beiden oder ist er ungültig, "
        "fällt der Punkt auf den bisherigen Theme-Standard zurück, ohne den Build zu blockieren "
        "(Warnung `AN013`/`AN014`)."
    ),
    "geometry:sequence": (
        "Eine Liste aus `x`/`y`-Punkten, die als sortierte Polylinie verbunden werden. Im "
        "Achsenmodus (`axis=true`) mathematische Koordinaten, sonst Rasterkoordinaten mit "
        "Ursprung unten links (`(0, 0)`, y nach oben), ganz ohne sichtbares Koordinatenkreuz. "
        "`color`/`thickness` gelten für die Verbindungslinie selbst, nicht für einzelne "
        "Punktmarkierungen."
    ),
    "geometry:pairs": (
        "Einzelne Strecken zwischen zwei Punkten (`x1,y1` nach `x2,y2`). Im Achsenmodus "
        "(`axis=true`) mathematische Koordinaten, sonst Rasterkoordinaten mit Ursprung unten "
        "links (`(0, 0)`, y nach oben) -- praktisch z. B. für Flächenmodell-Skizzen (Rechtecke "
        "mit beschrifteten Seiten), die kein echtes Koordinatensystem brauchen. `label` "
        "beschriftet die Strecke am Streckenmittelpunkt. `line=solid|dashed` (Standard bei "
        "fehlendem/ungültigem Wert: `dashed`) steuert den Linienstil dieser einzelnen Strecke -- "
        "eine eigene, von der Block-Option `line` unabhängige Ebene; ein ungültiger Wert wird als "
        "`AN012` gemeldet. `color`/`thickness` wie bei `points`."
    ),
    "geometry:polygons": (
        "Beliebige geschlossene Vielecke über `vertices:` (Liste von mindestens 3 `{x, y}`-"
        "Objekten -- kein `col`/`row`-Alias auf Eckpunkt-Ebene). Im Achsenmodus mathematische "
        "Koordinaten je Eckpunkt, sonst Rasterkoordinaten mit Ursprung unten links, genau wie "
        "bei `pairs`. Ist auch nur EIN Eckpunkt fehlerhaft (fehlendes/nicht-numerisches `x`/`y`) "
        "oder hat `vertices` weniger als 3 Einträge, wird das GESAMTE Polygon nicht gerendert "
        "(keine automatische Reparatur einzelner Eckpunkte) -- der Validator meldet das als "
        "`AN017`. Das Polygon wird immer geschlossen gezeichnet (letzter Eckpunkt verbindet sich "
        "automatisch mit dem ersten); für offene Linienzüge siehe `sequence`. `label` wird am "
        "echten Flächenschwerpunkt platziert (nicht am Eckpunkt-Mittelwert -- bei konkaven "
        "Vielecken ein spürbarer Unterschied). Selbstüberschneidende Polygone werden ohne "
        "weitere Prüfung genau so gezeichnet, wie angegeben; der Flächenschwerpunkt ist für "
        "solche Konturen kein physikalisch eindeutiger Wert, sondern nur ein konsistenter "
        "Label-Anker. `fill` (beliebiger CSS-Farbwert, Standard: keine Füllung) füllt die "
        "Fläche; `color`/`thickness` wie bei `points`."
    ),
    "geometry:circles": (
        "Ein Vollkreis (bzw. eine Ellipse) oder ein Kreisbogen um den Mittelpunkt `cx`/`cy` mit "
        "Radius `r` (kein `col`/`row`-Alias für `cx`/`cy`). Im Achsenmodus mathematische "
        "Koordinaten, mit `step_x`/`step_y`-Skalierung je Achse -- bei unterschiedlichem "
        "`step_x`/`step_y` entsteht dadurch bewusst eine Ellipse statt eines verzerrten Kreises; "
        "ohne Achse direkte Rasterkoordinaten mit Ursprung unten links, genau wie bei `pairs`/"
        "`polygons`. Ohne `start_angle`/`end_angle` wird ein voller Kreis gezeichnet; sind beide "
        "gesetzt (Grad, `0°` = Osten/positive x-Achse, wachsend entgegen dem Uhrzeigersinn -- wie "
        "der Einheitskreis in der Schulmathematik), wird stattdessen nur der Bogen von "
        "`start_angle` bis `end_angle` gezeichnet, immer aufsteigend; ist `end_angle` kleiner als "
        "`start_angle`, läuft der Bogen über 360° hinweg weiter (der \"lange Weg\" um den Kreis). "
        "Sind `start_angle`/`end_angle` gleich (auch modulo 360°, z. B. `0`/`360`), wird ebenfalls "
        "ein voller Kreis gezeichnet. Ist NUR einer der beiden Winkel gesetzt (oder ist einer von "
        "beiden zwar gesetzt, aber kein gültiger Zahlenwert), wird der gesamte Eintrag nicht "
        "gerendert (Validator-Warnung `AN018`). Der Bogenpfad selbst wird nicht geschlossen -- "
        "eine gesetzte `fill`-Farbe erzeugt daher ein Kreissegment (Bogen plus gerade Sehne "
        "zwischen den Endpunkten), kein Tortenstück. `label`, `color`, `thickness`, `fill` wie "
        "bei `polygons`. Ein Eintrag mit fehlendem oder ungültigem `cx`/`cy`/`r` (`r` muss "
        "positiv sein) wird ebenfalls nicht gerendert (`AN018`)."
    ),
    "geometry:functions": (
        "Funktionsgraphen (nur im Achsenmodus -- anders als `pairs`/`sequence` bleibt `functions` "
        "bewusst axis-only, da ein Funktionsgraph ohne mathematisches Koordinatensystem nicht "
        "definiert ist; ohne aktiven Achsenmodus wird `functions` als Warnung `AN015` gemeldet). "
        "`expr` ist der auszuwertende Funktionsterm, `domain` der Definitionsbereich als `min:max` "
        "(Standard `-10:10`, auch `min..max` erlaubt). `label` beschriftet den Graphen am rechten "
        "(letzten sichtbaren) Kurvenende. `line: dashed` zeichnet den Graphen gestrichelt "
        "(Standard `solid`; ungültige Werte meldet `AN012`, wie bei `pairs`). `color`/`thickness` "
        "wie bei `points`."
    ),
    "geometry:construction": (
        "Konstruktionen wie in GeoGebra: Unter `construction: |` steht je Zeile eine Anweisung "
        "`Name = Befehl(Argumente)`, Blattwerk rechnet und zeichnet. Freie Punkte sind Koordinaten "
        "`A = (1, 2)` (mit Achse mathematisch, sonst Rasterzellen ab links unten), Zahlen stehen "
        "für sich (`r = 3`, Winkel `40°`), Dezimalzahlen mit Punkt (`2.5`), weil das Komma Argumente "
        "trennt. Ohne Namen wird ein Objekt nur gezeichnet (`Strecke(A, B)`). Namen gelten ab ihrer "
        "Zeile, Befehle sind deutsch, Groß-/Kleinschreibung egal, Umlaute dürfen als ae/oe/ue/ss "
        "stehen. Wo eine Zahl erwartet wird, darf auch eine Strecke (ihre Länge) oder ein Winkel "
        "(sein Gradmaß) stehen, und es lässt sich rechnen: `Kreis(M, Länge(A, B) / 2)`. Winkel "
        "zählen gegen den Uhrzeigersinn: `Winkel(B, A, C)` ist im Dreieck ABC der Innenwinkel α. "
        "Gibt es mehrere Lösungen (Schnittpunkte, Tangenten, Dreieck im SsW-Fall), sind sie von "
        "links nach rechts geordnet (bei gleichem x von unten nach oben): `S, T = Schneide(k, g)` "
        "verteilt sie auf Namen, `Schneide(k, g, 2)` wählt die zweite, ohne Namen erscheinen alle. "
        "Das Bild eines benannten Vielecks unter einer Abbildung bekommt Bildpunkte `A'`, `B'` …, "
        "die danach benutzbar sind. `%` vor einer Zeile zeigt das Objekt nur in der Lösung, `§` nur "
        "im Arbeitsblatt. Fehlerhafte Zeilen werden nicht gezeichnet; der Validator nennt die Zeile "
        "im Block und nur die Ursache, Folgezeilen schweigen (`GK001`-`GK012`). Grenzen: keine "
        "Ortslinien und keine Kegelschnitte außer Kreisen; Namen gelten nur im eigenen Block; bei "
        "ungleichen `step_x`/`step_y` werden Kreise zu Ellipsen (Warnung `GK011`)."
    ),
    "geometry:construction_style": (
        "`hidden` rechnet ein Hilfsobjekt, ohne es zu zeichnen. `arcs` zeichnet einen Kreis nur als "
        "kurze Zirkelbögen an den Punkten, die auf ihm liegen. `line=dashed` strichelt, `color=`, "
        "`thickness=` und `fill=` wie bei den übrigen Sektionen. `marks=1`, `2` oder `3` setzt "
        "Querstriche auf Strecken bzw. Bögen an Winkeln (gleich lange Strecken, gleiche Winkel). "
        "Punkte tragen ihren Namen; `label=\"\"` blendet ihn aus, `label=\"Text\"` beschriftet jedes "
        "Objekt. `label==` schreibt das Maß hin (Länge, Winkel ganzzahlig in Grad, Fläche, Radius), "
        "`label=?` macht es im Arbeitsblatt zur Schreiblinie und zeigt es in der Lösung; ein Text "
        "darf Lücken enthalten (`label=\"b = %{6 cm}\"`). Die Einheit setzt die Blockoption `unit`. "
        "Ein Winkelmaß steht immer im Winkel, zwischen den Schenkeln; der Bogen wächst dafür so weit, "
        "dass das Maß in ihm steht (nur bei sehr spitzen Winkeln steht es dahinter). "
        "Rechte Winkel erscheinen als Bogen mit Punkt, außer ihr Maß steht da oder ist eine Lücke "
        "(der Punkt würde die Lücke verraten). Passt eine Angabe nicht zum Objekt (etwa "
        "`marks` an einem Kreis), warnt `GK009`."
    ),
    # -- Blocktypen ----------------------------------------------------
    "block:material": (
        "Kontext- und Erklärmaterial, das vor einer Aufgabe eingeblendet wird. Optionale `title` "
        "beschriftet die Box."
    ),
    "block:info": (
        "Hinweisbox mit `type=default|warning|note` für unterschiedliche Hervorhebungsstile."
    ),
    "block:task": (
        "Die Hauptaufgabe -- der zentrale Blocktyp eines Arbeitsblatts. `points` vergibt eine "
        "Punktzahl, `time` eine Bearbeitungszeit in Minuten (Ausgabe als `X min`). `work` zeigt die "
        "empfohlene Arbeitsform (`single`/`partner`/`group`, auch deutsche Aliase wie `einzel`), "
        "`action` einen Tätigkeits-Hinweis (`read`/`write`/`calculate`/...) und `hint` einen "
        "Lernhinweis (`tip`/`definition`/`remember`/...) -- jeweils mit passendem Emoji gerendert. "
        "`title` beschriftet die Aufgabe zusätzlich zur automatischen Nummerierung."
    ),
    "block:subtask": (
        "Teilaufgabe zu einem vorangehenden `task`. Muss unmittelbar nach dem zugehörigen `task` als "
        "eigener Top-Level-Block folgen (nicht verschachtelt); mehrere `subtask`-Blöcke werden "
        "automatisch a), b), c) ... nummeriert. Unterstützt `time`/`work`/`action` wie `task`."
    ),
    "block:lines": (
        "Textbasiertes Antwortfeld mit Linien zum Beschriften. `rows=<n>` setzt die Mindestanzahl "
        "sichtbarer Linien (Standard 3); braucht der Inhalt mehr Platz (weitere Zeilen oder ein "
        "langer Satz, der umbricht), kommen ganze Linien hinzu, statt dass Text überläuft. "
        "`height=<css-länge>` steuert die Linienhöhe. Markdown ist im Inhalt erlaubt; "
        "`§`/`%`/`&`-Zeilenmarker (bzw. `§{...}`/`%{...}`/`&{...}` inline) steuern, ob eine Zeile nur "
        "im Arbeitsblatt, nur in der Lösung oder in beiden erscheint."
    ),
    "block:grid": (
        "Kästchen-/Schreibfeld mit einem Textraster. `rows`/`cols` setzen die Rastergröße (ohne "
        "`cols` wird die Spaltenzahl automatisch aus verfügbarer Breite und `scale` berechnet), "
        "`scale=<css-länge>` die Zellgröße (Standard `0.5cm`). `rows` ist eine Mindestanzahl: Braucht "
        "der Text mehr Platz, wächst das Raster um ganze Kästchenreihen. `line=solid|dashed` steuert "
        "den Linienstil des Rasters. Marker-/Inline-Text wird wie bei `lines` nach Arbeitsblatt/Lösung "
        "gefiltert."
    ),
    "block:geometry": (
        "Koordinatensystem für Punkte, Polylinien, Strecken, Vielecke, Kreise/Bögen und Funktionsgraphen (siehe Geometry-"
        "Abschnitt unten für die YAML-Payload-Struktur). `width`/`height` setzen die Größe in "
        "Rastereinheiten. `axis=true` aktiviert echte Achsen mit `origin`/`step_x`/`step_y` zur "
        "Umrechnung mathematischer Koordinaten in Rasterzellen -- `axis=true` OHNE gültiges "
        "`origin` ist ein Fehler (`OP005`) und lässt den gesamten Payload unsichtbar, statt still "
        "auf Rasterkoordinaten zurückzufallen; `axis_label_x`/`axis_label_y` beschriften die "
        "Achsen (Standard `x`/`y`). Objekte werden in genau der Reihenfolge übereinander "
        "gezeichnet, in der ihre Abschnitte (`points`, `pairs`, ...) im YAML-Payload stehen -- die "
        "Achse liegt dabei immer ganz unten, alle Beschriftungen immer ganz oben. Um die Fläche "
        "liegt ein Randbereich (`margin`, Standard ½ Zelle je Seite), in dem Hintergrund, Achsen "
        "und Objekte weiterlaufen, aber keine Ticks mehr stehen; einen Rahmen gibt es nur mit "
        "`frame=true`. Freier Lösungstext (`solution:`) steht über dem Koordinatensystem, dessen "
        "Größe dadurch unverändert bleibt."
    ),
    "block:dots": (
        "Punktraster-Schreibfeld (z. B. für Übungen zur Feinmotorik/Schrift). `height` ist die "
        "Mindesthöhe; längerer Text vergrößert das Feld."
    ),
    "block:space": (
        "Freier Leerraum ohne Linien/Raster, z. B. für Zeichnungen. Text steht im Kasten; `height` "
        "ist die Mindesthöhe, längerer Text vergrößert den Kasten."
    ),
    "block:table": (
        "Tabellen-Antwortfeld. **Zellinhalte müssen als `cells:`-YAML-Liste-von-Listen im "
        "Blockinhalt stehen** (siehe Beispiel unten) -- eine native Markdown-Tabelle "
        "(`| A | B |`) im Blockinhalt wird **nicht** geparst und bleibt unwirksam. "
        "`column_headers=\"A|B|C\"` setzt Spaltenüberschriften, `row_headers=\"...\"` beschriftet "
        "Zeilen in einer eigenen, zusätzlichen ersten Spalte (zählt nicht zu `cols`, überschreibt "
        "nie `cells:`-Inhalte); sind beide gesetzt, bleibt die Eck-Zelle oben links automatisch leer. "
        "Beide unterstützen `|`-getrennt gezielt leere Zellen (z. B. `column_headers=\"A||C\"` lässt "
        "die zweite Kopfzelle leer). `widths=...` steuert die Breite der Datenspalten (so viele "
        "Werte wie Datenspalten); mit `row_headers` bekommt die Kopfspalte bei relativen Gewichten "
        "das mittlere Gewicht, oder du gibst einen Wert mehr an -- der erste gilt dann für die "
        "Kopfspalte (z. B. `widths=\"1.5 3 1\"` bei zwei Datenspalten). Eine andere Anzahl ergibt "
        "die Warnung `AN020`. "
        "`alignment=left|center|right|justify` (auch Kurzformen `l`/`r`/`c`/`j`, auch pro Spalte) "
        "deren Ausrichtung, `row_height=<css-länge>` die Zeilenhöhe. Zellinhalt ist Fließtext: "
        "`1. Frage` oder `2025. Jahr` am Zellanfang bleibt wörtlich stehen (keine Liste)."
    ),
    "block:numberline": (
        "Zahlenstrahl-Antwortfeld mit YAML-Payload (`labels`/`answers`/`arcs`/... je Element mit "
        "`show: \"§\"|\"%\"|\"&\"` für Sichtbarkeit). Optionen wie `min`/`max`, `tick_step`, "
        "`major_every` und `positive_sign` steuern Wertebereich und Beschriftung."
    ),
    "block:mc": (
        "Multiple-Choice-/Wahr-Falsch-Antwortfeld. **Primärer Weg:** die Antwortmöglichkeiten stehen "
        "als Markdown-Checkbox-Liste im Blockinhalt (`- [x] Richtige Antwort`, `- [ ] Falsche "
        "Antwort`) -- siehe Beispiel unten. `tf`/`true_false` schaltet auf Wahr-Falsch-Layout um, "
        "`inline` und `widths` steuern das Layout. Die Header-Optionen `options=`/`correct=` sind "
        "ein **Fallback**, der nur greift, wenn der Blockinhalt keine Checkbox-Liste enthält (siehe "
        "deren Erklärungen unten) -- für neue Dokumente die Checkbox-Liste bevorzugen."
    ),
    "block:cloze": (
        "Lückentext-Antwortfeld. `gap`/`gap_length` steuert den Lückenmodus/-länge, `words`/"
        "`words_multi` die Wortbank-Optionen, `layout` das Layout der Wortbank-Position. "
        "Eine Lücke darf eine Formel enthalten: `{{$\\frac{6}{10}$}}`; geschweifte Klammern "
        "sind in einer Lücke nur innerhalb von `$…$` erlaubt. Eine eigene Zeile `~ Wort` ist ein "
        "Wortbank-Ablenker: Er erscheint nur gemischt in der Wortbank (`words=below` o. Ä.), nie im Text "
        "und nie in der Lösung; ohne Wortbank warnt `AN058`."
    ),
    "block:matching": (
        "Zuordnungs-Antwortfeld (YAML-only) mit zwei Seiten (`left`/`right` oder `top`/`bottom`, je "
        "nach `layout`/`orientation`) und den Verbindungen in `matches`. `worksheet_matches` zeigt "
        "optional Beispielverbindungen bereits im Arbeitsblatt. `height_mode=content|uniform`, "
        "`lane_align` und `show_guides` steuern das Layout; ein Seiten-Verhältnis von genau einem "
        "Element (1↔N) löst die Warnung `MA001` aus. Ein Eintrag mit `~ ` davor (`\"~ Einhorn\"`) ist ein "
        "Ablenker ohne Partner: Er erscheint ohne `~`, und die Warnung `AN029` entfällt; steht er "
        "doch in einer Verbindung, ist das ein Fehler (`AN057`)."
    ),
    "block:wordsearch": (
        "Wortsuchrätsel-Antwortfeld. `words` listet die zu versteckenden Wörter, "
        "`diagonal`/`horizontal`/`vertical` steuern erlaubte Richtungen, `min_size`/`min_rows`/"
        "`min_cols` die Mindestrastergröße."
    ),
    "block:checkgrid": (
        "Kompakte Ankreuz-Tabelle. Der Blockinhalt ist YAML mit `columns:` (Liste der "
        "Spaltenüberschriften, z. B. `richtig`/`falsch`) und `rows:` (Liste aus `text`/`correct`, "
        "`correct` ist der 1-basierte Index der richtigen Spalte). Anders als `:::mc` mit "
        "`tf=true` stehen die Spaltenköpfe nur einmal, nicht pro Aussage wiederholt -- kompakter bei "
        "vielen Aussagen mit denselben Spalten."
    ),
    "block:ordering": (
        "Sortier-/Reihenfolge-Antwortfeld. Der Blockinhalt ist eine Liste der Elemente in der "
        "*richtigen* Reihenfolge; im Arbeitsblatt erscheinen sie gemischt mit leeren Nummernfeldern, "
        "in der Lösung mit der korrekten Rangnummer -- in derselben (gemischten) Reihenfolge wie im "
        "Arbeitsblatt, damit Zeile für Zeile verglichen werden kann. `numbering=numeric|letters` "
        "(Standard `numeric`) wählt Zahlen oder Buchstaben (A, B, C, ...) als Rangbezeichnung. "
        "Ablenker, die nicht in die Reihenfolge gehören, stehen mit `- ~ Text` in der Liste: Sie werden "
        "mitgemischt, zählen beim Nummerieren nicht mit und behalten in der Lösung ein leeres Kästchen."
    ),
    "block:crossword": (
        "Kreuzworträtsel-Antwortfeld. Der Inhalt ist eine YAML-Liste unter `words:` mit je "
        "`word`/`clue` (bzw. `lösung`/`hinweis`) pro Rätselwort; die Wörter werden automatisch "
        "so platziert, dass sie sich möglichst oft kreuzen. `maxw`/`maxh` begrenzen die Rastergröße "
        "(Standard: aus der Seitenbreite/-höhe abgeleitet), `prefill` gibt die Anzahl zufällig "
        "vorausgefüllter Buchstaben an, `position` steuert, ob die Hinweisliste links/rechts/unterhalb "
        "des Rasters steht (Standard `auto`). Optional `code` (ein frei gewähltes Lösungswort ohne "
        "eigenen Hinweis, das sich aus Buchstaben der platzierten Wörter zusammensetzen lassen muss) "
        "und `code_row=true` (das Codewort läuft als eigene Zeile, alle anderen Wörter kreuzen es "
        "senkrecht)."
    ),
    "block:mindmap": (
        "Offene Cluster-/Ideensammlung ohne feste Lösung: der Blockinhalt ist das zentrale Thema, "
        "gerendert als radiales SVG-Diagramm mit `branches` leeren Zweig-Feldern für eigene "
        "Assoziationen. Optional (`subbranches=`, Standard aus) bekommt jeder Hauptzweig zusätzlich "
        "eine eigene kleine Fächer aus Unterzweig-Feldern für ein zweistufiges Mindmap. Kein "
        "Arbeitsblatt-/Lösungs-Unterschied -- der Block sieht in beiden Modi gleich aus."
    ),
    "block:selfcheck": (
        "Offene Selbsteinschätzung ohne feste Lösung: der Blockinhalt ist eine Liste von Aussagen "
        "(eine pro Zeile), jede mit einer `steps`-stufigen Symbol-Skala ohne markierte \"richtige\" "
        "Antwort. Optional (`dual=true`, Standard aus) zwei unabhängige Skalen-Spalten pro Aussage "
        "(z. B. Selbst-/Fremdeinschätzung oder früher/später), über `label1=`/`label2=` beschriftbar "
        "(Standard: keine Beschriftung). Kein Arbeitsblatt-/Lösungs-Unterschied.\n\n"
        "Gesetzt wird die Selbsteinschätzung als Tabelle (sie erbt von `table`). Ihre Spalten sind "
        "Aussage, Skala (bei `dual=true` zwei Skalen) und, falls es Verweise gibt, \"Aufgaben\"; "
        "`widths` nennt einen Wert je Spalte, z. B. `widths=\"5 2 1\"`. Ohne `widths` nimmt die "
        "Aussage den freien Platz, Skalen und Verweise sind so schmal wie ihr Inhalt.\n\n"
        "Eine eingerückte Zeile ohne Aufzählungszeichen direkt unter einer Aussage ist deren Erklärung "
        "in einfacher Sprache und erscheint etwas kleiner darunter. `-> id1, id2` am Ende einer "
        "Aussage verweist auf Aufgaben mit dieser `id=` (`:::task`/`:::subtask`): Rechts erscheint dann "
        "eine Spalte \"Aufgaben\" mit deren aktuellen Nummern (z. B. `2, 4b`), passend zum Motto „Wenn "
        "du diese Aufgaben kannst, kannst du das“. Eine unbekannte `id` ist ein Fehler (`TR001`) und "
        "erscheint als `?`. Beispiel einer Zeile: `- Graphen zuordnen. -> zuordnen, steckbrief`, "
        "darunter eingerückt `  Du erkennst am Exponenten, wie der Graph aussieht.`"
    ),
    "block:writebox": (
        "Offener Rahmen für freies Schreiben ohne feste Lösung: der Blockinhalt ist ein optionaler "
        "Schreibimpuls, gefolgt von einem dekorativ umrahmten Bereich mit `lines` Schreiblinien "
        "(`style=bubble|cloud|frame|letter`). Kein Arbeitsblatt-/Lösungs-Unterschied."
    ),
    "block:solution": (
        "Musterlösungstext, im Arbeitsblatt und in der Klausur nur in der Lösungsfassung sichtbar, in "
        "Präsentationen immer (dort gibt es keine eigene Lösungsfassung). `label=true|false` (Standard `true`) "
        "blendet das Label \"Lösung\" ein/aus. Der Inhalt ist gewöhnliches Markdown (Rechenwege, Sätze, "
        "Listen) und wird nie bewertet: Teilpunkte und Erwartungen gehören in `:::expectation`. Steht in "
        "einer Lösung noch eine Punktangabe wie `(1P)`, warnt `SL024`; `target=` ist an `:::solution` "
        "veraltet und wird ignoriert (`OP004`)."
    ),
    "block:expectation": (
        "Erwartungen mit Teilpunkten für den Erwartungshorizont -- nie im Aufgabenblatt und nie in der "
        "Lösung sichtbar. Gehört zur nächsten vorangehenden Aufgabe bzw. Teilaufgabe (nie über `--hm` "
        "hinweg); mit `target=task` bzw. `target=b` lässt er sich gezielt der Aufgabe bzw. Teilaufgabe b "
        "derselben Aufgabe zuordnen. Jede Erwartung endet mit ihrer Punktklammer am Zeilenende, z. B. "
        "`Ansatz aufgestellt (2P)` oder `(1,5P)`; danach beginnt die nächste. Eine Erwartung darf über "
        "mehrere Zeilen gehen; Klammern in Formeln, Kommentaren `%%…%%` und Codeblöcken zählen nie. "
        "Nummern sind freiwillig: Eine Zeile `1. …` beginnt eine neue Erwartung, und die Nummer steht im "
        "Erwartungshorizont in der Spalte „Nr.“ (z. B. für Lösungsschritte); ohne Nummer bleibt die Spalte "
        "leer. Sind alle Erwartungen einer Aufgabe annotiert, muss ihre Summe zur Punktzahl der Aufgabe "
        "passen (sonst Fehler `PK002`). Für alternative Lösungswege steht ein Buchstabe vor dem P: `(0,5aP)` "
        "gehört zu Weg A, `(1bP)` zu Weg B, Punkte ohne Buchstabe gelten für alle Wege. Erreichbar sind dann "
        "die gemeinsamen Punkte plus der beste Weg, und genau das muss die Punktzahl ergeben; im "
        "Erwartungshorizont steht „Weg A:“ vor dem Text. Die Buchstaben gelten je (Teil-)Aufgabe; zwei "
        "voneinander unabhängige Wahlmöglichkeiten gehören in zwei Teilaufgaben. Zählen dagegen mehrere "
        "Möglichkeiten zusammen („von diesen vier Begründungen brauchst du zwei“), steht statt des "
        "Buchstabens ein Höchstwert: `(1/2P)` ist eine Option mit 1 Punkt, alle Optionen zusammen bringen "
        "höchstens 2 Punkte. Erreichbar sind dann gemeinsame Punkte + bester Weg + Optionen bis zum "
        "Höchstwert; im Erwartungshorizont steht „Option:“ vor dem Text. Alle Optionen einer (Teil-)Aufgabe "
        "brauchen denselben Höchstwert (`SL019`), keine darf ihn allein übersteigen (`SL020`), zusammen "
        "müssen sie ihn erreichen (`SL021`); ergeben sie genau den Höchstwert, genügt `(xP)` (Hinweis "
        "`SL022`). Eine unlesbare Punktangabe wie `(0,5abP)` ist Fehler `SL018`. Ein Minuszeichen macht "
        "eine Erwartung zum Abzug je Fehler, z. B. `Je falsches Kreuz (−0,5P)` oder `(-1P)` (`-`, `−` und "
        "`–` gelten gleich): Abzüge zählen nicht zur Summe, gelten für die ganze (Teil-)Aufgabe (ein "
        "Weg-Buchstabe daran wird ignoriert, Hinweis `SL016`) und stehen im Erwartungshorizont als „Abzug "
        "je Fehler“ am Ende der Tabelle. Optional benennt ein Wort nach dem P, was für eine Leistung "
        "erwartet wird (Erwartungstyp, Name oder Kürzel): Ansatz (An), Anwendung (Aw), Antwortsatz (Sa), "
        "Fachsprache (Fs), Entscheidung (En), Ergebnis (Er), Beobachtung (Be), Begründung (Bg), "
        "Einheit/Größe (Ei), Darstellung (Da), Formales (Fo), Lernhilfe (Lh, nur als Abzug: „Abzug bei "
        "Nutzung der Lernhilfe“, sonst `SL023`) -- z. B. `(0,5P An)`, `(1aP Anwendung)`, `(−1P Bg)`. Der "
        "Erwartungshorizont zeigt dafür ein Symbol vor dem Text und eine Legende der verwendeten Typen. Ein "
        "unbekannter Typ ist eine Warnung (`SL017`). Was jeder Typ bedeutet, erklärt die Klausur-Anleitung "
        "im Abschnitt „Erwartungstypen“."
    ),
    "block:columns": (
        "Spaltenlayout für nebeneinander angeordnete Inhalte. `cols=2..6` (Standard 2) setzt die "
        "Spaltenzahl, `widths`/`ratio` die relativen Breiten, `gap=<css-länge>` den Spaltenabstand. "
        "Muss mit `:::nextcol` (Spaltenwechsel) und `:::endcolumns` (Ende) strukturiert werden."
    ),
    "block:nextcol": ("Spaltenwechsel innerhalb eines `:::columns`-Blocks. Keine eigenen Optionen."),
    "block:endcolumns": ("Schließt einen `:::columns`-Block ab. Keine eigenen Optionen."),
    "block:help": (
        "Separate Hilfekarte: Im Arbeitsblatt steht an der vorangehenden (Teil-)Aufgabe nur der Verweis "
        "„→ Lernhilfe A“; die Karte selbst erscheint im Lernhilfen-Fenster bzw. dessen Export oder -- über "
        "„Lernhilfen“ in der Vorschau bzw. „Lernhilfen mit exportieren“ im Exportdialog -- hinter den "
        "Arbeitsblattseiten (alle auf einer Seite oder jede auf einer eigenen Seite in DIN A6/A5/A4). "
        "`level` (1-99) gruppiert Hilfen nach Schwierigkeitsstufe, `tag` beeinflusst die automatische "
        "Beschriftung (z. B. `1A`, `1B`), `title` überschreibt den Standardtitel \"Hilfe\". In Klausuren "
        "braucht die zugehörige Lösung einen Lernhilfe-Abzug `(−1P Lh)` (`KL013`). In Präsentationen "
        "sind Lernhilfen veraltet (Warnung `BL012`) -- sie werden noch dargestellt, sollten aber als "
        "normaler Folieninhalt umgesetzt werden. Kanonischer Blockname;"
    ),
    "block:qrcode": (
        "Klickbarer QR-Code-Link. `url` ist Pflicht (http/https-Link oder relativer Pfad ohne "
        "Leerzeichen). Größenoptionen `w`/`h`/`maxw` (auch `width`/`height`/`max-width`) folgen "
        "derselben CSS-Größen-Logik wie Markdown-Bilder (z. B. `3cm`, `120px`, `60%`, `auto`)."
    ),
    "block:evaluation": (
        "Bewertungstabelle (selbstschließend: `:::evaluation:::`) mit den Zeilen Aufgaben, maximale "
        "Punkte und leeren Feldern für die erreichten Punkte, rechts die Summe. Nur in Arbeitsblättern "
        "und Klausuren. Aufgaben ohne Punkte erscheinen mit `–` (Warnung `EV001`), widersprüchliche mit "
        "`?`; die Summe wird nur ausgewiesen, wenn alle Punktzahlen bekannt sind."
    ),
    "block:evaluation.level": (
        "`task` (Standard): eine Spalte je Aufgabe; `subtask`: bei bepunkteten Teilaufgaben je Teilaufgabe "
        "eine Spalte (1a, 1b, ...)."
    ),
    "block:evaluation.parts": (
        "`true` teilt die Tabelle in Klausuren mit `--hm` in Teil A und Teil B (je mit Summe) und weist "
        "zusätzlich die Gesamtsumme aus. Ohne `--hm` ohne Wirkung. Mit Wahlteilen (`--w`) ist die Tabelle "
        "immer nach Teilen gruppiert (\"Wahlteile: k aus n\"), die Gesamtsumme zählt k Wahlteile."
    ),
    "block:evaluation.grade": (
        "`true` ergänzt unter der Tabelle rechtsbündig leere Felder „Dies sind ___ %“ und „Note: ___“ "
        "(auch bei `parts=true` nur einmal). Gilt nur für diesen Block: Bei mehreren Bewertungstabellen "
        "bekommt jede mit `grade=true` ihre eigenen Felder."
    ),
    "block:operators": (
        "Operatorentabelle (selbstschließend: `:::operators:::`) mit den Definitionen der mit "
        "`!!…!!` markierten Operatoren. Nur in Arbeitsblättern und Klausuren, standardmäßig nur im "
        "Arbeitsblatt (nicht in der Lösung; `mode=solution` kehrt das um). Im PDF rutscht die "
        "Tabelle ans Seitenende, wenn über ihr schon Inhalt steht -- typisch direkt vor `--!` oder "
        "`--hm`; steht sie als Erstes auf einer Seite oder folgt auf derselben Seite noch Inhalt "
        "(z. B. Aufgabe 1 unter einer Tabelle auf der ersten Seite), bleibt sie an ihrer Stelle. "
        "`title=\"Operatoren\"` setzt "
        "eine Überschrift. Ohne Tabelle meldet Blattwerk verwendete Operatoren (`OPR004`) bzw. "
        "Operatoren hinter der letzten Tabelle (`OPR005`); eine Tabelle ohne Operatoren ist ein "
        "Fehler (`OPR006`), sich überschneidende Bereiche eine Warnung (`OPR008`)."
    ),
    "block:operators.scope": (
        "`previous` (Standard): Operatoren seit der vorigen Operatorentabelle bzw. seit "
        "Dokumentanfang; `all`: alle Operatoren des Dokuments, auch solche nach der Tabelle; "
        "`part`: alle Operatoren des Klausurteils (`--hm`), in dem die Tabelle steht -- Deckblatt "
        "und Teil A zählen zusammen, ohne `--hm` das ganze Dokument."
    ),
    "block:aidsplit": ("Hilfsmittel-Trenner einer Klausur -- siehe Control-Marker `--hm`."),
    "block:choicesplit": ("Wahlteil-Trenner einer Klausur -- siehe Control-Marker `--w[k] Titel`."),
    "block:choicesplit.k": (
        "Anzahl der zu bearbeitenden Wahlteile, als `[k]` direkt hinter `--w` am ersten Wahlteil eines "
        "Bereichs (z. B. `--w[1] Analysis`)."
    ),
    "block:pagebreak": ("Erzwingt einen harten Seiten-/Folienumbruch -- siehe Control-Marker `--!`."),
    "block:framebreak": (
        "Erzeugt im Präsentationsmodus einen neuen Frame mit dem bisherigen plus neuem Inhalt -- "
        "siehe Control-Marker `-+`."
    ),
    "block:slidechromeoff": (
        "Blendet Mini-Header/Footer auf der aktuellen Folie aus -- siehe Control-Marker `--hf`."
    ),
    "block:sectionmark": (
        "Setzt den aktuellen Abschnittsnamen für die Präsentations-Footer-Navigation -- siehe "
        "Control-Marker `--#`."
    ),
    "block:vspacer": ("Erzeugt vertikalen Abstand in voller Breite -- siehe Control-Marker `-=`."),
    # -- Geteilte Optionskonzepte (option:<name>) -- gelten identisch über mehrere Blöcke --
    "option:show": (
        "Steuert die Sichtbarkeit des Blocks: `worksheet` (nur Arbeitsblatt), `solution` (nur "
        "Lösung) oder `both` (Standard, in beiden Ausgaben sichtbar). **Veraltet:** Neue Dokumente "
        "sollten stattdessen `mode=worksheet|solution` verwenden (`show` löst dafür die Warnung "
        "`OP003` aus, bleibt aber weiterhin funktionsfähig)."
    ),
    "option:mode": (
        "Blockweite Fassung, Nachfolger von `show`. In Arbeitsblatt und Klausur Sichtbarkeit: "
        "`worksheet` blendet den Block nur im Arbeitsblatt ein, `solution` nur in der Lösung; ohne "
        "`mode` **und** ohne `show` ist der Block in beiden Ausgaben sichtbar. In Präsentationen ist "
        "jeder Block sichtbar; dort wählt `mode` nur an Antwort- und Diagrammblöcken, ob ihre "
        "Lösungen eingetragen erscheinen (`solution`) oder leer bleiben (`worksheet`, Standard), "
        "und ist an allen anderen Blöcken wirkungslos (`OP004`)."
    ),
    "option:align": (
        "Horizontale Ausrichtung des Blockinhalts: `left`/`links`, `right`/`rechts`, "
        "`center`/`mitte`/`zentriert` oder `block`/`blocksatz` (deutsche und englische "
        "Schreibweisen gleichwertig, Kurzformen `l`, `r`, `c`/`m`, `j`/`b`)."
    ),
    "option:width": (
        "Breite des Blocks als CSS-Länge (`70%`, `12cm`, ...); Standard ist die volle Zeilenbreite."
    ),
    "option:axis_label_x": (
        "Titel der waagerechten Achse als Text; mit Leerzeichen in Anführungszeichen "
        "(`axis_label_x=\"Alter in Jahren\"`)."
    ),
    "option:axis_label_y": (
        "Titel der senkrechten Achse als Text; mit Leerzeichen in Anführungszeichen "
        "(`axis_label_y=\"Anzahl\"`)."
    ),
    "option:position": (
        "Position einer Sekundärliste (Hinweisliste, Wortbank o. Ä.) relativ zum Hauptinhalt: "
        "`left`/`links`, `right`/`rechts`, `above`/`oben`, `below`/`unten` oder `auto` (positioniert "
        "rechts, wenn genug Platz neben dem Hauptinhalt bleibt, sonst darunter)."
    ),
    "option:work": (
        "Empfohlene Arbeitsform, wird als Emoji + Label gerendert: `single`/`einzel` (👤), "
        "`partner` (👥) oder `group`/`gruppe` (👪). Deutsche und englische Schreibweisen sind "
        "gleichwertig. Ohne Angabe gilt `single`."
    ),
    "option:action": (
        "Tätigkeits-Hinweis, wird als Emoji + Label gerendert (`read`/`lesen` 📖, `write`/"
        "`schreiben` ✍️, `calculate`/`rechnen` 🔢, `draw`/`zeichnen` 📐, `match`/`zuordnen` ↔️, "
        "`exchange`/`austauschen` 💬, `decide`/`entscheiden` ⚖️, `experiment`/`experimentieren` 🧪, "
        "`reflect`/`reflektieren` 🤔). Ohne Angabe wird kein Aktions-Symbol angezeigt."
    ),
    "option:hint": (
        "Lernhinweis, wird als Emoji + Label gerendert (`tip`/`tipp` 💡, `definition` 📘, "
        "`remember`/`erinnerung` 💭, `term`/`fachwort` 📖, `expert`/`experte` 🚀). Ohne "
        "Angabe wird kein Hinweis-Symbol angezeigt."
    ),
    "option:line": (
        "Linienstil des Rasterhintergrunds: `solid` (Standard) oder `dashed`. Nur bei `:::grid`/"
        "`:::geometry` vorhanden -- nicht zu verwechseln mit dem gleichnamigen `line`-Feld von "
        "`pairs`/`functions` in der Geometry-YAML-Payload (dort eigene, unabhängige Einstellung pro "
        "Strecke bzw. Graph)."
    ),
    "option:title": (
        "Überschreibt die automatisch erzeugte Standardbeschriftung des Blocks mit einem eigenen Text."
    ),
    "option:widths": (
        "Relative Breiten (Gewichte, z. B. `\"2 1\"`) oder feste CSS-Breiten für die Spalten/Elemente "
        "dieses Blocks."
    ),
    "option:frame": (
        "Zeichnet einen Rahmen um den Block (Standard: ohne Rahmen); die Box ist mit und ohne Rahmen "
        "gleich groß."
    ),
    "option:scale": (
        "Zellgröße als CSS-Länge, z. B. `scale=0.4cm` oder `scale=6mm` (Standard variiert je Blocktyp, "
        "siehe Besonderheit unten)."
    ),
    "option:unit": (
        "Einheit der Maße, die eine Konstruktion mit `label==` bzw. `label=?` hinschreibt (z. B. `unit=cm`: "
        "`3,5 cm`, Flächen `12 cm²`; Winkel immer in Grad). Ohne Angabe stehen die Zahlen ohne Einheit. Damit "
        "Zahl und gezeichnete Länge übereinstimmen, passt `scale` dazu (`unit=cm` mit `scale=1cm`)."
    ),
    "option:steps": (
        "Anzahl der Stufen einer Skala (Standard und erlaubter Bereich je Blocktyp, siehe Besonderheit unten)."
    ),
    "option:rows": (
        "Anzahl Zeilen des Rasters/der Linien. Der genaue Standardwert und ob eine fehlende Angabe "
        "automatisch berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte \"Standard\")."
    ),
    "option:cols": (
        "Anzahl Spalten des Rasters. Der genaue Standardwert und ob eine fehlende Angabe automatisch "
        "aus verfügbarer Breite berechnet wird, hängt vom Blocktyp ab (siehe Tabelle: Spalte "
        "\"Standard\")."
    ),
    "option:labels": ("`numbers` beschriftet die Zeilen bzw. Aufgaben mit 1), 2) …, `letters` mit a), b) …, `none` gar nicht."),
    "option:height": (
        "Höhe des Antwortfelds als CSS-Länge mit Einheit (z. B. `4cm`, `2,5cm`, `120px`). Bei Schreibfeldern ist sie nur "
        "die Mindesthöhe: Braucht der Inhalt mehr Platz, wird das Feld größer. Der genaue "
        "Standardwert hängt vom Blocktyp ab (siehe Tabelle: Spalte \"Standard\")."
    ),
    "option:fill": (
        "`fill=page` lässt das Schreibfeld bis zum Seitenende wachsen, wenn es das Letzte auf "
        "seiner Seite ist, z. B. für ein Abschlussfeld „Was möchtest du mir noch mitteilen?“. "
        "`height` bzw. `rows` bleibt die Mindesthöhe. Steht darunter noch etwas auf derselben "
        "Seite, bleibt das Feld so hoch wie angegeben. Passt es mit seiner Mindesthöhe nicht mehr "
        "auf die Seite, beginnt es auf der nächsten und füllt diese. Linien und Kästchen enden "
        "auf einer ganzen Linie bzw. Reihe. Wirkt im PDF (und damit in Vorschau und Bildexport), "
        "nicht im HTML-Export und nicht in Präsentationen."
    ),
    "option:afb": (
        "Anforderungsbereich der Aufgabe bzw. Teilaufgabe (`1`, `2` oder `3`). Rein informativ: wird "
        "nicht im Schülerdokument angezeigt, sondern in der Klausur-Übersicht des Editors ausgewertet "
        "(interne Statistik, nicht im Erwartungshorizont). Bonuspunkte zählen nicht mit. Eine "
        "Teilaufgabe ohne eigene Angabe erbt die AFB ihrer Aufgabe."
    ),
    "option:scoring": (
        "Nur in Klausuren (`.kbw`), an `:::mc` (auch mit `tf=true`) und `:::checkgrid`: wie der "
        "Korrektor (im Schulpilot) die Kreuze der Aufgabe wertet. `alles` (auch `all_or_nothing`): "
        "Punkte nur, wenn alle Kästchen stimmen. `je_kreuz` (auch `per_box`): Punkte je richtiges "
        "Kästchen. `je_kreuz_mit_abzug` (auch `per_box_penalty`), der Standard: ebenso, aber ein "
        "falsches Kreuz zieht ab. Wie viele Punkte ein Kästchen bringt, rechnet der Korrektor aus den "
        "Punkten der (Teil-)Aufgabe. Der Erwartungshorizont nennt die Wertung unter der Aufgabe. "
        "Fehler blockieren den Export: ein unbekannter Wert (`KL018`), eine Frage ohne richtige "
        "Antwort (`KL015`) und zwei Ankreuzblöcke derselben (Teil-)Aufgabe mit verschiedener Wertung "
        "(`KL017`). In `:::checkgrid` bleiben Zeilen ohne `correct:` ungewertet. Außerhalb einer "
        "Klausur wirkt `scoring` nicht (Hinweis `KL016`). Ergeben die Punkte geteilt durch die "
        "richtigen Kästchen keinen Wert im kleinsten Punkteschritt (Einstellungen → Bewertung, "
        "Standard 0,5), warnt `KL019`: 2 P auf 3 Kästchen wären 0,67 P je Kreuz, und solche Kreuze "
        "liest der Korrektor nicht. Gerundet wird nie."
    ),
    "option:bonus": (
        "`bonus=true` an einer Aufgabe oder Teilaufgabe macht ihre Punkte zu Bonuspunkten: Sie zählen "
        "nicht zur Gesamtpunktzahl (= 100 %), können aber zusätzlich erreicht werden. Am Kopf steht "
        "„+2 Bonuspunkte“ statt „2 P“; die Bewertungstabelle `:::evaluation` lässt Bonuspunkte weg, "
        "der Erwartungshorizont weist sie getrennt aus (z. B. „Aufgabe 3 (2 P + 2 Bonuspunkte)“). Eine "
        "Lösung zu einer Bonus-Teilaufgabe wird wie üblich gegen deren Punkte geprüft."
    ),
    "option:points": (
        "Punktzahl der Aufgabe bzw. Teilaufgabe, wird rechts am Zeilenrand als `X P` angezeigt (Zahl, "
        "Komma oder Punkt als Dezimaltrenner). Halbe Punkte sind möglich: `points=0,5` oder `points=1.5` "
        "erscheinen einheitlich als `0,5 P` bzw. `1,5 P`. Sind alle Teilaufgaben bepunktet, ergibt ihre Summe die Punktzahl "
        "der Aufgabe; ein zusätzlich gesetztes `points` an der Aufgabe muss genau dieser Summe "
        "entsprechen (`PK001`). Nur einen Teil der Teilaufgaben zu bepunkten ist ein Fehler (`PK004`). "
        "In Klausuren warnt `KL019`, wenn eine Punktzahl oder eine Erwartung `(xP)` nicht zum "
        "kleinsten Punkteschritt passt (Einstellungen → Bewertung, Standard 0,5)."
    ),
    "option:id": (
        "Name des Blocks für Verweise; er wird nicht angezeigt. Bei Aufgaben und Teilaufgaben ist er das Ziel "
        "von `-> id` in einer Selbsteinschätzung oder Lernleiter: Dort erscheint die aktuelle Nummer (`4`, `4b`), "
        "auch nach dem Umsortieren; jede Aufgaben-`id` darf nur einmal vorkommen (`TR002`). Bei einem "
        "Struktogramm ist er das Ziel von `:::tracetable of=id`."
    ),
    "option:time": (
        "Geschätzte Bearbeitungszeit, wird als `X min` ausgegeben. Freier Textwert -- üblich, aber "
        "nicht erzwungen, ist eine reine Zahl (Minuten)."
    ),
    "block:help.tag": (
        "Beeinflusst die automatische Beschriftung mehrerer Hilfekarten zum selben Bezugspunkt (z. B. "
        "`tag=1` erzeugt `1A`, `1B`, ...; ein einzelner Buchstabe erzeugt `1<tag>`, `2<tag>`, ...)."
    ),
    "block:help.level": (
        "Schwierigkeitsstufe der Hilfekarte (1-99) -- rein organisatorisch, ohne Einfluss auf "
        "Sichtbarkeit oder Reihenfolge."
    ),
    "option:layout": (
        "Steuert ein Layout-Detail des Blocks -- die genaue Bedeutung ist blocktyp-abhängig, siehe "
        "Besonderheit unten."
    ),
    "option:words": (
        "Blocktyp-abhängige Bedeutung, siehe Besonderheit unten."
    ),
    # -- Divergente Optionen: block-eigene Erklärungen (block:<block>.<name>) --
    "block:matching.align": (
        "Bei `matching` deutlich enger als die generische `align`-Option: einziger unterstützter "
        "Wert ist `center` (Standard) -- zentriert Inhalte in den Zuordnungs-Blöcken horizontal und "
        "vertikal. Andere Werte werden aktuell nicht geprüft."
    ),
    "block:qrcode.alignment": (
        "Alias von `align` bei `qrcode` -- identische generische Objekt-Ausrichtung "
        "(`left|right|center|block`), nur andere Schreibweise."
    ),
    "block:table.alignment": (
        "Eigene, von der generischen `align`-Option unabhängige Semantik: steuert die Textausrichtung "
        "je Tabellenspalte, auch als Kurzform pro Spalte (z. B. `alignment=\"l r c c\"` mit `l`/`r`/"
        "`c`/`j` für links/rechts/zentriert/Blocksatz). Aktuell nicht vom Validator geprüft."
    ),
    "block:cloze.gap": (
        "Lückenlängen-Modus: `fixed`/`equal`/`same`/`uniform`/`gleich` erzwingt gleich lange Lücken, "
        "jeder andere Wert (Standard) berechnet die Lückenlänge approximativ aus der Wortlänge."
    ),
    "block:columns.gap": (
        "Horizontaler Abstand zwischen den Spalten als CSS-Länge (z. B. `1cm`)."
    ),
    "block:qrcode.height": (
        "Alias von `h` -- Höhe des QR-Codes, folgt derselben CSS-Größen-Logik wie Bildgrößen in "
        "Markdown (z. B. `3cm`, `120px`, `60%`, `auto`); ungültige Werte werden als `OP006` gemeldet."
    ),
    "block:table.width": (
        "Gesamtbreite der Tabelle als CSS-Länge (z. B. `12cm`, `60%`); ohne Angabe die volle Breite. "
        "Breiter als die Zeile wird die Tabelle nie, `widths` teilt die Breite auf die Spalten auf."
    ),
    "block:qrcode.width": ("Alias von `w` -- Breite des QR-Codes, siehe `height`/`w`/`h`/`maxw`."),
    # -- Block-spezifische Optionen ohne geteiltes Konzept ------------------
    "block:info.type": (
        "Hervorhebungsstil der Hinweisbox: `default` (Standard), `warning` oder `note`."
    ),
    "block:task.points": ("Vergibt eine Punktzahl für die Aufgabe, wird neben der Aufgabe angezeigt."),
    "block:task.hint": (
        "Siehe `option:hint` -- bei `task` zusätzlich mit passendem Emoji direkt neben der Aufgabe "
        "gerendert."
    ),
    "block:grid.scale": ("Standard `0.5cm`."),
    "block:geometry.width": (
        "Breite des Koordinatensystems in Rastereinheiten (Standard `20`) -- eigene, von `:::grid`s "
        "gleichnamiger, ggf. automatisch aus der Druckbreite berechneter `cols`-Option entkoppelte "
        "Option; bei `:::geometry` ist die Größe immer explizit oder Standard, nie automatisch."
    ),
    "block:geometry.height": (
        "Höhe des Koordinatensystems in Rastereinheiten (Standard `5`)."
    ),
    "block:geometry.background": (
        "Hintergrund des Koordinatensystems: `none` (Standard, leere Fläche), `lines` (Karo-Raster, "
        "identisch zu `:::grid`) oder `dots` (Punktraster an jedem Gitter-Schnittpunkt -- klassische "
        "\"Konstruktionspapier\"-Optik)."
    ),
    "block:geometry.scale": ("Standard `0.5cm`."),
    "block:geometry.axis": (
        "Aktiviert ein mathematisches Koordinatensystem mit x-/y-Achse, Tick-Marks und "
        "Achsenbeschriftung (Standard: aus, dann gelten reine Rasterkoordinaten mit Ursprung unten "
        "links, `(0, 0)` = linke untere Ecke). **Wichtig:** `axis=true` OHNE "
        "gültiges `origin` ist ein Fehler (`OP005`) -- der gesamte Geometry-Payload des Blocks "
        "(alle Sektionen) wird dann gar nicht gerendert, kein stiller Rückfall auf "
        "Rasterkoordinaten. `origin` bei `axis=true` immer korrekt setzen."
    ),
    "block:geometry.axis_label_x": ("Standard `x`, nur wirksam bei aktivem Achsenmodus (siehe `axis`)."),
    "block:geometry.axis_label_y": ("Standard `y`, nur wirksam bei aktivem Achsenmodus (siehe `axis`)."),
    "block:geometry.labels": (
        "`auto` (Standard): Beschriftungen suchen sich automatisch einen Platz, an dem sie keinen Punkt, "
        "keine Linie und keine andere Beschriftung überdecken -- eine Beschriftung, die schon frei steht, "
        "bleibt an ihrer gewohnten Stelle. Findet eine Beschriftung keinen freien Platz, gibt es die "
        "Warnung `AN019`. `fixed`: alle Beschriftungen an der festen Standardposition (früheres Verhalten)."
    ),
    "block:geometry.origin": (
        "Ursprung des Koordinatensystems im Raster, Format `\"spalte,zeile\"`, gezählt von der "
        "**linken unteren Ecke** aus (`\"0,0\"` = unten links, die Zeile zählt nach oben; z. B. "
        "`\"10,5\"` bei `width=20 height=10` = Mitte). "
        "**Pflicht, sobald `axis=true` gesetzt ist** -- fehlt `origin` oder ist es ungültig, wird "
        "das als Fehler gemeldet (`OP005`) und der gesamte Block bleibt ungerendert, siehe "
        "Besonderheit bei `axis`."
    ),
    "block:geometry.step_x": (
        "Skalierung zwischen mathematischer x-Koordinate und Rasterzellen (Standard `1`), nur bei "
        "`axis=true`."
    ),
    "block:geometry.step_y": (
        "Skalierung zwischen mathematischer y-Koordinate und Rasterzellen (Standard `1`), nur bei "
        "`axis=true`."
    ),
    "block:geometry.margin": (
        "Randbereich um die Fläche in Zellen je Seite, Zahl von `0` bis unter `1` (Standard `0.5`): "
        "`height=13` ist mit Standardrand also 14 Zellen hoch. Hintergrund, Achsen, Funktionsgraphen "
        "und Punkte laufen dort weiter, Ticks und Tick-Zahlen nicht; die Pfeilspitzen sitzen am Ende "
        "des Randbereichs. Der Randbereich zählt nicht zur Fläche -- ein Punkt dort wird gezeichnet, "
        "aber als `AN040` gemeldet. `margin=0` endet wie früher genau an der Fläche."
    ),
    "block:geometry.frame": ("Bei `:::geometry` umschließt der Rahmen auch den Randbereich (`margin`)."),
    "block:table.column_headers": (
        "Spaltenüberschriften, `|`-getrennt (z. B. `column_headers=\"A|B|C\"`); leere Positionen "
        "(z. B. `\"A||C\"`) lassen einzelne Kopfzellen bewusst leer."
    ),
    "block:table.row_headers": (
        "Zeilenbeschriftungen in einer eigenen, zusätzlichen ersten Spalte, `|`-getrennt "
        "(z. B. `row_headers=\"Zeile 1|Zeile 2\"`); zählt zusätzlich zur Spaltenanzahl und "
        "kollidiert nie mit `cells:`-Inhalten. Sind `column_headers` und `row_headers` beide "
        "gesetzt, bleibt die Eck-Zelle oben links automatisch leer."
    ),
    "block:table.row_height": ("Zeilenhöhe als CSS-Länge."),
    "block:mc.inline": (
        "Schaltet auf ein kompaktes, horizontal fließendes Layout der Antwortoptionen um "
        "(Standard: aus)."
    ),
    "block:mc.tf": (
        "Schaltet auf Wahr-Falsch-Layout um (akzeptiert u. a. `1`/`true`/`yes`/`on`/`tf`/"
        "`richtigfalsch`/`richtig_false` als \"an\"; Standard: aus)."
    ),
    "block:mc.true_false": ("Alias von `tf`."),
    "block:mc.correct": (
        "**Nur relevant im Fallback-Modus** (kein `- [x]`/`- [ ]` im Blockinhalt): 1-basierter Index "
        "bzw. `|`-getrennte Indexliste der richtigen Antwortoption(en) aus `options=`. Im "
        "Wahr-Falsch-Modus (`tf`) stattdessen einfach `true`/`false` (welche Seite richtig ist)."
    ),
    "block:mc.options": (
        "**Nur relevant im Fallback-Modus** (kein `- [x]`/`- [ ]` im Blockinhalt): `|`-getrennte "
        "Liste der Antwortmöglichkeiten als Header-Option, Alternative zur primären "
        "Checkbox-Liste im Blockinhalt."
    ),
    "block:wordsearch.diagonal": (
        "Erlaubt diagonale Wortplatzierung im Rätsel (Standard: aus). Akzeptiert auch eine "
        "Richtungsliste statt eines einfachen Ein/Aus-Werts."
    ),
    "block:wordsearch.horizontal": (
        "Erlaubt horizontale Wortplatzierung (Standard: aus). Akzeptiert auch eine Richtungsliste."
    ),
    "block:wordsearch.vertical": (
        "Erlaubt vertikale Wortplatzierung (Standard: aus). Akzeptiert auch eine Richtungsliste."
    ),
    "block:wordsearch.position": (
        "Standard `below`, damit bestehende Dokumente ohne diese Option optisch unverändert bleiben."
    ),
    "block:wordsearch.min_size": ("Mindestrastergröße (Zeilen und Spalten gemeinsam)."),
    "block:wordsearch.min_rows": ("Mindestanzahl Zeilen des Rätselrasters."),
    "block:wordsearch.min_cols": ("Mindestanzahl Spalten des Rätselrasters."),
    "block:ordering.numbering": (
        "Rangbezeichnung in der Lösung: `numeric` (1, 2, 3, ...) oder `letters` (A, B, C, ..., "
        "Standard `numeric`)."
    ),
    "block:crossword.scale": ("Standard `0.72cm`."),
    "block:crossword.maxw": (
        "Maximale Spaltenzahl des Rätselrasters (Standard: aus der Seitenbreite abgeleitet)."
    ),
    "block:crossword.maxh": (
        "Maximale Zeilenzahl des Rätselrasters (Standard: aus der Seitenhöhe abgeleitet)."
    ),
    "block:crossword.prefill": (
        "Anzahl zufällig vorausgefüllter Buchstaben im Arbeitsblatt-Modus (Standard `0`)."
    ),
    "block:crossword.position": (
        "Standard `auto` -- rechts, wenn genug Platz neben dem Raster ist, sonst darunter."
    ),
    "block:crossword.code": (
        "Frei gewähltes Lösungscodewort ohne eigenen Hinweis in der Liste; muss sich aus "
        "Buchstaben der platzierten Rätselwörter zusammensetzen lassen."
    ),
    "block:crossword.code_row": (
        "Wenn aktiv, läuft `code` als eigene waagerechte Zeile, die alle anderen Wörter "
        "senkrecht kreuzen müssen (Standard: aus)."
    ),
    "block:crossword.numbering": (
        "Darstellungsstil der Hinweis-Nummern: `numeric` (1, 2, 3, ...), `letters` "
        "(A, B, C, ...) oder `symbols` (kindgerechte Emoji-Reihe, siehe `symbol_set`); "
        "Standard `numeric`."
    ),
    "block:crossword.symbol_set": (
        "Emoji-Thema für `numbering=symbols`: `fruits`, `animals` oder `plants` "
        "(Standard `fruits`); ohne Wirkung bei `numbering=numeric`/`letters`."
    ),
    "block:crossword.code_numbering": (
        "Optionale Positionsmarkierung je Codewort-Zelle (die wievielte Stelle im "
        "Lösungswort), unabhängig vom Stil der Hinweis-Nummern wählbar: `none` "
        "(keine Markierung, Standard), `numeric`, `letters` oder `symbols` (siehe "
        "`code_symbol_set`)."
    ),
    "block:crossword.code_symbol_set": (
        "Emoji-Thema für `code_numbering=symbols`: `fruits`, `animals` oder `plants` "
        "(Standard `fruits`); ohne Wirkung bei anderen `code_numbering`-Werten."
    ),
    "block:mindmap.branches": (
        "Anzahl der radial angeordneten Zweig-Felder (2-12, Standard `6`)."
    ),
    "block:mindmap.shape": (
        "Form der Zweig-Felder: `oval` (Standard), `rect` oder `cloud`."
    ),
    "block:mindmap.subbranches": (
        "Anzahl kleinerer Unterzweig-Felder je Hauptzweig (0-4, Standard `0` -- aus). "
        "Ab `subbranches > 0` wird das Diagramm zweistufig gezeichnet."
    ),
    "block:selfcheck.scale": (
        "Symbolsatz der Skala: `smiley` (Standard), `ampel`, `sterne` oder `zahlen`. "
        "Im Schwarz-Weiß-Profil sind die Ampelfarben kaum unterscheidbar (Warnung `SC002`)."
    ),
    "block:selfcheck.steps": (
        "Anzahl der Skalenstufen (2-7, Standard `3`)."
    ),
    "block:selfcheck.dual": (
        "Zeigt zwei unabhängige Skalen-Spalten je Aussage statt einer (Standard: aus)."
    ),
    "block:selfcheck.label1": (
        "Beschriftung der ersten Skalen-Spalte, nur wirksam bei `dual=true` (Standard: keine "
        "Beschriftung)."
    ),
    "block:selfcheck.label2": (
        "Beschriftung der zweiten Skalen-Spalte, nur wirksam bei `dual=true` (Standard: keine "
        "Beschriftung)."
    ),
    "block:writebox.style": (
        "Dekorativer Rahmenstil: `bubble`, `cloud`, `frame` (Standard) oder `letter`."
    ),
    "block:writebox.lines": (
        "Anzahl der Schreiblinien im Rahmen (1-20, Standard `5`)."
    ),
    "block:solution.label": ('Blendet das Label "Lösung" vor dem Text ein/aus (Standard: an).'),
    "block:expectation.target": (
        "Ordnet die Erwartungen gezielt zu: `task` = die Aufgabe selbst, `a`/`b`/... = die so bezeichnete "
        "Teilaufgabe derselben Aufgabe. Ohne `target` gilt die nächste vorangehende (Teil-)Aufgabe. "
        "Ein ungültiges Ziel ist ein Fehler (`SL008`)."
    ),
    "block:columns.ratio": ("Alias von `widths` -- relative Spaltengewichte."),
    "block:cloze.gap_length": ("Feste Lückenlänge in Zeichen bei `gap=fixed` (Standard `10`)."),
    "block:cloze.words_multi": (
        "Erlaubt Mehrfachauswahl in der Wortbank (Standard: an)."
    ),
    "block:matching.left": ("Linke-Seite-Einträge bei horizontalem Layout, `|`-getrennt."),
    "block:matching.right": ("Rechte-Seite-Einträge bei horizontalem Layout, `|`-getrennt."),
    "block:matching.top": ("Obere-Seite-Einträge bei vertikalem Layout, `|`-getrennt."),
    "block:matching.bottom": ("Untere-Seite-Einträge bei vertikalem Layout, `|`-getrennt."),
    "block:matching.matches": ("Definiert die korrekten Verbindungen zwischen beiden Seiten."),
    "block:matching.links": ("Alias von `left`."),
    "block:matching.worksheet_matches": (
        "Zeigt zusätzlich Beispielverbindungen bereits im Arbeitsblatt (nicht nur in der Lösung)."
    ),
    "block:matching.layout": (
        "Legt fest, ob die beiden Seiten horizontal (`left`/`right`) oder vertikal (`top`/`bottom`) "
        "angeordnet werden."
    ),
    "block:matching.orientation": ("Alias von `layout`."),
    "block:matching.height_mode": (
        "`content` (Standard) richtet jeden Block nach eigenem Inhalt aus; `uniform` macht alle "
        "Blöcke gleich hoch."
    ),
    "block:matching.show_guides": (
        "Blendet gestrichelte Platzhalterblöcke und Canvas-Rand ein (Standard: aus)."
    ),
    "block:matching.lane_align": (
        "Richtet beide Seiten entlang ihrer gemeinsamen Mittelachse aus: `start`, `center` (Standard) "
        "oder `end`."
    ),
    "block:cloze.words": (
        "Position der Wortbank relativ zum Lückentext -- nicht die Lückenwörter selbst (die stehen "
        "im Blockinhalt). `none` (Standard) zeigt keine Wortbank; `above`/`below`/`left`/`right` "
        "schalten sie ein und legen die Position fest."
    ),
    "block:numberline.height": (
        "Höhe des Zahlenstrahl-Felds als CSS-Länge (Standard `2.7cm`) oder `auto` (Höhe nach Inhalt)."
    ),
    "block:numberline.width": (
        "Breite des Zahlenstrahl-Felds als CSS-Länge (z. B. `12cm`, `80%`) oder `auto`; höchstens "
        "`max_width_mm`/`max_width_cm`. Ohne Angabe nimmt der Zahlenstrahl die volle Breite "
        "(`full_width`) bzw. mit `full_width=false` die Breite, die seine Striche brauchen."
    ),
    "block:numberline.min": ("Untere Grenze des dargestellten Zahlenbereichs."),
    "block:numberline.max": ("Obere Grenze des dargestellten Zahlenbereichs."),
    "block:numberline.minimum": ("Alias von `min`."),
    "block:numberline.maximum": ("Alias von `max`."),
    "block:numberline.tick_step": ("Abstand zwischen zwei Tick-Marken in Zahlenraum-Einheiten."),
    "block:numberline.ticks": ("Explizite Liste anzuzeigender Tick-Werte."),
    "block:numberline.tick_spacing_mm": ("Physischer Abstand zwischen Tick-Marken in Millimetern."),
    "block:numberline.tick_spacing_cm": ("Physischer Abstand zwischen Tick-Marken in Zentimetern."),
    "block:numberline.tick_spacing": ("Physischer Abstand zwischen Tick-Marken (Einheit im Wert enthalten)."),
    "block:numberline.major_every": ("Jede n-te Tick-Marke wird als Hauptmarkierung hervorgehoben."),
    "block:numberline.max_width_mm": ("Maximale Darstellungsbreite des Zahlenstrahls in Millimetern."),
    "block:numberline.max_width_cm": ("Maximale Darstellungsbreite des Zahlenstrahls in Zentimetern."),
    "block:numberline.full_width": ("Erzwingt volle verfügbare Breite für den Zahlenstrahl."),
    "block:numberline.positive_sign": (
        "Zeigt bei positiven Zahlen explizit ein `+`-Vorzeichen an (Standard: aus)."
    ),
    "block:numberline.signed_positive": ("Alias von `positive_sign`."),
    "block:qrcode.url": (
        "Pflichtoption: Ziel-Link des QR-Codes (http/https-URL oder relativer Pfad ohne "
        "Leerzeichen). Ungültige Werte werden als `QR002` gemeldet, ein fehlender Wert als `QR001`."
    ),
    "block:qrcode.w": (
        "Breite des QR-Codes als CSS-Länge (z. B. `3cm`, `120px`, `60%`) oder `auto`; ungültige Werte "
        "werden als `OP006` gemeldet."
    ),
    "block:qrcode.h": (
        "Höhe des QR-Codes als CSS-Größe, gleiche Regeln wie `w`."
    ),
    "block:qrcode.maxw": ("Maximale Breite des QR-Codes als CSS-Größe, gleiche Regeln wie `w`."),
    "block:qrcode.max-width": ("Alias von `maxw`."),
    # -- Inline-Formatierung -------------------------------------------------
    "inline_mark:emphasis_star": (
        "`*text*` kursiv, `**text**` fett, `***text***` fett und kursiv zugleich -- im Editor per "
        "Auswahl markieren und wiederholt `*` drücken: erster Druck kursiv, zweiter fett, dritter "
        "fett+kursiv, vierter entfernt die Formatierung wieder."
    ),
    "inline_mark:emphasis_underscore": (
        "`_text_` kursiv (Alias zu `*text*`), `__text__` unterstrichen -- im Editor per Auswahl "
        "markieren und wiederholt `_` drücken: erster Druck kursiv, zweiter unterstrichen, dritter "
        "entfernt die Formatierung wieder. Anders als bei `*` bedeutet der doppelte Marker hier "
        "**nicht** Fett, sondern Unterstreichung."
    ),
    "inline_mark:highlight": (
        "`==text==` hebt Text farbig hervor (`<mark>`). Im Editor markiert ein Tastendruck auf `=` "
        "die Auswahl direkt mit `==...==`; erneutes Drücken entfernt die Hervorhebung wieder. Die "
        "Farbe richtet sich im Arbeitsblatt/in der Präsentation nach dem aktiven Farbprofil, in "
        "Kurzentwurf-Dokumenten ist sie fest (Kurzentwurf hat kein eigenes Farbprofil)."
    ),
    "inline_mark:subscript": (
        "`~x` (einzelnes Zeichen) oder `~{mehrere Zeichen}` stellt Text tief -- z. B. für chemische "
        "Formeln wie `H~2` oder `H~{2}O`. Im Editor fügt ein Tastendruck auf `~` bei einzeichiger "
        "Auswahl das Präfix ohne Klammern ein, bei mehrzeichiger Auswahl automatisch mit Klammern."
    ),
    "inline_mark:strike": (
        "`~~text~~` streicht Text durch. Im Editor: dieselbe `~`-Taste wie für Tiefstellung, aber "
        "ein zweiter Druck auf eine bereits tiefgestellte Auswahl eskaliert zu Durchstreichen; "
        "erneutes Drücken entfernt die Formatierung wieder."
    ),
    "inline_mark:superscript": (
        "`^x` (einzelnes Zeichen) oder `^{mehrere Zeichen}` stellt Text hoch -- z. B. für Exponenten "
        "wie `x^2` oder `x^{23}`. Im Editor fügt ein Tastendruck auf `^` bei einzeichiger Auswahl das "
        "Präfix ohne Klammern ein, bei mehrzeichiger Auswahl automatisch mit Klammern; erneutes "
        "Drücken entfernt die Formatierung wieder."
    ),
    "inline_mark:code": (
        "`` `code` `` stellt kurzen Text als Inline-Code dar (Monospace-Schrift). Markup-Zeichen "
        "innerhalb der Backticks (`*`, `_`, `==`, ...) werden dabei **nicht** ausgewertet."
    ),
    "inline_mark:fenced_code": (
        "Ein mit ` ``` ` auf eigener Zeile eingeleiteter und beendeter Block stellt mehrzeiligen Text "
        "als Codeblock dar. Im Editor fügt ein Tastendruck auf `` ` `` bei mehrzeiliger Auswahl "
        "automatisch die Fence-Zeilen vor und nach der Auswahl ein."
    ),
    "inline_mark:spoiler": (
        "`||text||` versteckt Text hinter einer Markierung derselben Farbe wie der Text selbst -- "
        "lesbar erst, wenn die Stelle im PDF markiert/kopiert wird. Im Editor markiert ein "
        "Tastendruck auf `|` die Auswahl direkt mit `||...||`; erneutes Drücken entfernt den Spoiler "
        "wieder."
    ),
    "inline_mark:comment": (
        "`%%Text%%` markiert einen Autor:innen-Kommentar: der eingeschlossene Text erscheint in "
        "**keiner** Ausgabe (weder Vorschau noch PDF) und darf beliebiges Markup oder Formeln "
        "enthalten, ohne dass diese ausgewertet werden. Einzige Ausnahme: Im PPTX-Export einer "
        "Präsentation werden alle Kommentare einer Folie zu ihren **Sprechernotizen** (im "
        "Präsentatormodus sichtbar), auch bei Bild-Folien; jede Schrittfolie (`-+`) zeigt die Notizen der "
        "ganzen Folie. Steht in einer Zeile nur ein Kommentar (auch "
        "ein mehrzeiliger), zählt diese Zeile gar nicht: Sie trennt keinen Absatz und hinterlässt keine "
        "Leerzeile -- auch nicht im Kurzentwurf. Solche Zeilen sind auch nie Struktur: Ein "
        "mehrzeiliger Kommentar darf ganze Blöcke samt `:::`-Zeilen, Kontrollmarker wie `-+` "
        "oder `--!` und im Kurzentwurf `#phase`-, `S>`- oder `---`-Zeilen auskommentieren. "
        "Ein `%%` ohne passendes schließendes `%%` "
        "wird als normaler Text behandelt (keine Formatierung, aber auch kein Verschlucken "
        "nachfolgenden Inhalts) und als Diagnose-Hinweis gemeldet. Im Editor kommentiert ein "
        "Tastendruck auf `%` die Auswahl direkt mit `%%...%%` aus; erneutes Drücken entfernt den "
        "Kommentar wieder. Sind mehrere Zeilen markiert, wird jede Zeile einzeln aus- bzw. -- wenn sie "
        "schon auskommentiert war -- wieder einkommentiert; ohne Auswahl tippt `%` ein normales Zeichen."
    ),
    "inline_mark:operator": (
        "`!!Text!!` markiert einen Aufgaben-Operator (z. B. `!!Bestimme!! die Nullstellen.`) -- "
        "sichtbar identisch zu `**fett**`, aber zusätzlich semantisch als Operator erkennbar. Wird "
        "im Frontmatter ein `Fach` mit passender Operatoren-Datei (`data/operatoren/`) verwendet, "
        "erklärt eine Operatorentabelle `:::operators:::` die verwendeten Operatoren -- sie wird nicht "
        "mehr automatisch angehängt, sondern steht dort, wo du den Block setzt (Warnung `OPR004`, wenn "
        "Operatoren ohne Tabelle bleiben). Aktuell ohne eigene Editor-Taste -- von Hand eingetippt."
    ),
    "inline_mark:inline_style": (
        "`-<…>` setzt Schrift, Größe und Farbe für einen Textbereich, `-<>` beendet ihn. Die Angaben "
        "stehen durch `-` getrennt in beliebiger Reihenfolge: eine Zahl ist die Größe in Punkt (`12`, "
        "`10,5`), `#rot`/`#red`, `#blau`, `#gruen`, `#gelb`, `#orange`, `#lila`, `#rosa`, `#braun`, `#grau`, "
        "`#schwarz`, `#weiss`, `#tuerkis` (auch englisch) oder ein Hex-Wert wie `#c62828` ist die Farbe, "
        "alles andere ist eine Schrift mit ihrem Namen aus dem Schriftmenü (`Arial`, `Times New Roman`, "
        "`Comic Neue` …; Namen mit `-` in Anführungszeichen). Beispiele: `-<20> groß -<>`, "
        "`-<Andika-#blau> Aufgabe 1 -<>`. Bereiche lassen sich verschachteln; ein innerer Bereich übernimmt "
        "alles, was er nicht selbst festlegt (`-<Arial-#rot> a -<20> b -<> -<>`: b ist Arial, rot und 20 pt). "
        "Je Art ist nur eine Angabe erlaubt. Ein Bereich muss im selben Absatz enden -- vor einer Leerzeile, "
        "einem neuen Listenpunkt, einer Tabellenzelle oder dem Blockende. In Code, Formeln und Kommentaren "
        "bleibt `-<…>` wörtlich; ein wörtliches `-<` außerhalb davon schreibt man `\\-<`. Formeln innerhalb "
        "eines Bereichs werden mit eingefärbt und vergrößert. Fehler (unbekannte Schrift oder Farbe, doppelte "
        "Angabe, nicht geschlossener Bereich) meldet `IM004`."
    ),
    "inline_mark:word_note": (
        "`??Begriff|Erklärung??` ist eine Worterklärung als sprachliche Hilfe: der Begriff bleibt normal "
        "im Text (mit gepunkteter Unterstreichung), die Erklärung erscheint klein am rechten Seitenrand "
        "des Arbeitsblatts, ungefähr auf Höhe des Absatzes, in dem der Begriff steht (keine "
        "zeilengenaue Zuordnung; mehrere Erklärungen im selben Absatz stehen in Textreihenfolge "
        "untereinander). Sobald ein Arbeitsblatt mindestens eine Worterklärung enthält, wird rechts eine "
        "Randspalte reserviert und der Text entsprechend schmaler. Begriff und Erklärung sind reiner "
        "Text -- innerhalb von `??...??` wird kein weiteres Markup ausgewertet (`*x*` bleibt `*x*`). "
        "`|` trennt Begriff und Erklärung und muss genau einmal vorkommen; ein wörtliches `|` schreibt "
        "man `\\|`, ein wörtliches `??` schreibt man `\\??` (auch außerhalb einer Worterklärung). "
        "Fehlendes oder doppeltes `|` sowie ein leerer Begriff oder eine leere Erklärung sind ein "
        "Fehler (`IM002`) und blockieren den Export. Passt eine Erklärung nicht mehr vollständig auf die "
        "Seite ihres Absatzes, wird sie nicht abgeschnitten, sondern setzt sich im Rand der Folgeseite "
        "fort (endet das Dokument dort, entsteht dafür eine zusätzliche Seite); der Export meldet nach "
        "dem Rendern eine Warnung (`IM003`). Worterklärungen in "
        "Tabellenzellen werden nicht unterstützt (die Erklärung erscheint dort nicht, der Export "
        "warnt mit `IM003`); in `:::columns` funktioniert sie in der letzten Spalte (sie erreicht den "
        "rechten Seitenrand), in allen anderen Spalten erscheint sie nicht (ebenfalls `IM003`). In "
        "Präsentationen und im Kurzentwurf wird nur der Begriff angezeigt. Aktuell ohne eigene "
        "Editor-Taste -- von Hand eingetippt."
    ),
}

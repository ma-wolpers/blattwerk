<!--
Automatisch generiert aus app/core/markdown_conventions.py.
NICHT VON HAND BEARBEITEN.
Neu erzeugen: python tools/docs/generate_authoring_guides.py
-->



# Material erstellen

Ein Material-Dokument (`.mbw`) erzeugt Druckbögen zum Ausschneiden. Jedes Material-Dokument hat eine **Unterart**, die im Frontmatter unter `art:` steht und Pflicht ist. Ohne gültige Unterart wird nichts gedruckt. (Nicht zu verwechseln mit dem Block `:::material` in Arbeitsblättern.)

## 1. Schnellstart

```markdown
---
document_type: material
Titel: Neues Material
art: schilder              # Unterart: schilder | karten
ausrichtung: hoch          # hoch | quer
fett: ja                   # ja | nein
schriftgroesse: einheitlich  # einheitlich | maximal
pro_seite: 1               # Karten pro Seite: 1 | 2 | 4 | 6 | 8 | 9 | 12 | 16
kopien: 1                  # wie oft jede Karte gedruckt wird
# rand: 15                # Abstand Text–Kartenrand in mm; ohne Angabe 15, bei mehreren pro Seite 5
---

Erstes Schild

---

Zweites Schild
```

## 2. Unterarten

| `art:` | Unterart | Wofür |
| --- | --- | --- |
| `schilder` | Schilder | Ein Schild pro Abschnitt, Text mittig und so groß wie möglich. |
| `karten` | Karten | Kartenbogen zum Ausschneiden: ein Abschnitt pro Karte, mehrere Karten pro Seite, normale Schrift. |

## 3. Abschnitte trennen und formatieren

Abschnitte werden durch eine Zeile getrennt, die nur `---` enthält. Leerzeilen um den Trenner sind egal. Bei Schildern und Karten ist jeder Abschnitt eine Karte. Ein Zeilenumbruch *innerhalb* eines Abschnitts bleibt als Umbruch erhalten; sonst bricht Blattwerk nur zwischen Wörtern um – Wörter werden nie getrennt.

Der Text kennt dieselbe Formatierung wie eine Kurzentwurf-Zelle: `**fett**`, `*kursiv*`, `==markiert==` usw., eine Zeile mit `- ` am Anfang ist ein Aufzählungspunkt, `1.` oder `a)` beginnen eine nummerierte Liste, eine Leerzeile beginnt einen neuen Absatz mit Abstand, `%% … %%` ist ein Kommentar, der nicht gedruckt wird. Reiner Text steht mittig; ein Feld mit Liste steht linksbündig als Block in der Mitte. Ob eine Buchstabenliste (`a)`, `b)` … in der Quelle) als `a) …` oder `a. …` gedruckt wird, stellst du unter *Einstellungen → Dokumenttypen → Buchstabenliste (Kurzentwurf, Material)* ein (Standard `a)`).

Formeln in LaTeX-Schreibweise (`$\frac{7}{4}$`, `$2{,}35 \approx 2{,}4$`) werden gesetzt wie im Kurzentwurf: auch `$$…$$` steht im Text, nicht als eigene Zeile. Eine Formel wird nie umbrochen; passt sie nicht in die Zeile, wird die Schrift kleiner, wie bei einem langen Wort.

## 4. Optionen im Frontmatter

| Option | Werte | Standard Schilder | Standard Karten | Wirkung |
| --- | --- | --- | --- | --- |
| `ausrichtung` | `hoch` / `quer` | `hoch` | `hoch` | A4 hochkant oder quer. |
| `fett` | `ja` / `nein` | `ja` | `nein` | Schrift fett oder normal. |
| `schriftgroesse` | `einheitlich` / `maximal` | `einheitlich` | `einheitlich` | `einheitlich`: alle Felder gleich groß – so groß, dass auch das längste passt. `maximal`: jedes Feld für sich so groß wie möglich. |
| `pro_seite` | `1` / `2` / `4` / `6` / `8` / `9` / `12` / `16` | `1` | `8` | Karten pro A4-Seite (siehe Abschnitt 5). |
| `kopien` | ganze Zahl von 1 bis 100 | `1` | `1` | Wie oft jede Karte hintereinander gedruckt wird. |
| `rand` | Zahl in mm von 0 bis 80 | `15`, bei mehreren pro Seite `5` | `5` | Abstand zwischen Text und Kartenrand auf allen Seiten (bei einer Karte pro Seite der Blattrand). |

Ungültige Werte gelten als Standardwert und werden gemeldet (`MBW004`).

## 5. Mehrere Karten pro Seite

Mit `pro_seite` teilt Blattwerk jede A4-Seite in gleich große Felder. Ab zwei Karten pro Seite trennen gestrichelte Schnittlinien die Felder, am Blattrand gibt es keine Linie. Mit `kopien` wird jede Karte mehrmals direkt hintereinander gedruckt, z. B. `pro_seite: 12` und `kopien: 12` für einen vollen Bogen mit derselben Karte. Die letzte Seite darf unvollständig sein. Schilder und Karten teilen dasselbe Raster:

| `pro_seite` | hoch (Spalten × Zeilen) | quer (Spalten × Zeilen) |
| --- | --- | --- |
| `1` | 1 × 1 | 1 × 1 |
| `2` | 1 × 2 | 2 × 1 |
| `4` | 2 × 2 | 2 × 2 |
| `6` | 2 × 3 | 3 × 2 |
| `8` | 2 × 4 | 4 × 2 |
| `9` | 3 × 3 | 3 × 3 |
| `12` | 3 × 4 | 4 × 3 |
| `16` | 4 × 4 | 4 × 4 |

Viele Drucker drucken die äußersten Millimeter des Blatts nicht. Bei kleinem `rand` können die äußeren Karten dort angeschnitten werden; dann `rand` etwas größer wählen.

## 6. Wie die Schriftgröße bestimmt wird

Blattwerk probiert für jedes Feld aus, wie groß der Text werden kann, ohne über den Rand zu laufen. Begrenzt wird das meist vom längsten einzelnen Wort (es muss in eine Zeile passen) oder bei langen Texten von der Höhe des Felds. Vorschau und PDF sind dabei identisch.

## 7. Ansichten: Druckbögen und Übersicht

Die Vorschau schaltet zwischen **Druckbögen** (zum Ausschneiden, wie gedruckt) und **Übersicht** um (Tab-Taste oder Menü „Ansicht“). Die Übersicht ist das Blatt für die Lehrkraft: jede verschiedene Karte einmal, nummeriert und verkleinert, mit der Angabe, wie oft sie gedruckt wird, und darüber, wie viele Karten auf wie viele Druckbögen kommen.

Im Export (Strg+E) wählt „Inhalt“ Druckbögen, Übersicht oder Beides (Tasten A, Ü, B). Die Übersicht bekommt den Namenszusatz `_uebersicht`, z. B. `karten.pdf` und `karten_uebersicht.pdf`.

## 8. Meldungen

- `MBW001`: `art:` fehlt oder nennt keine bekannte Unterart (Fehler).
- `MBW002`: Das Dokument enthält keinen Inhalt (Fehler).
- `MBW003`: Leerer Abschnitt – meist ein doppeltes oder abschließendes `---`.
- `MBW004`: Ungültiger Wert einer Option im Frontmatter.
- `MBW005`: Option, die die gewählte Unterart nicht kennt.
- `MBW006`: Das Dokument enthält Formeln. Vorschau und PDF setzen sie auch ohne Internet; nur eine exportierte HTML-Datei braucht beim Öffnen Internet (erscheint nur beim HTML-Export).

## 9. Alte Schilder-Dateien (`.sbw`) umstellen

Die Endung `.sbw` gibt es nicht mehr; Schilder sind jetzt Material mit `art: schilder`. Öffnet man eine `.sbw` in Blattwerk, bietet eine Leiste über der Vorschau die Umstellung an („Jetzt migrieren“, danach „Rückgängig“). Ganze Ordner stellt `python tools/migrate_file_extensions.py --root <Ordner>` um (erst Probelauf, dann mit `--write --run <Lauf>`; `--undo` macht es rückgängig). Dabei ändert sich nur das Frontmatter (`document_type: material`, `art: schilder`) und die Endung.

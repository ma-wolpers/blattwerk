<!--
Automatisch generiert aus app/core/markdown_conventions.py.
NICHT VON HAND BEARBEITEN.
Neu erzeugen: python tools/docs/generate_authoring_guides.py
-->



# Schilder erstellen

Ein Schilder-Dokument (`.sbw`) macht aus jedem Schild eine eigene A4-Seite, auf der nur der Text steht – mittig und so groß wie möglich. Typisch: Begriffe für eine Sortier- oder Zuordnungsaufgabe, Stationsschilder, Tafelüberschriften. Mit `pro_seite` passen auch mehrere Schilder auf eine Seite, z. B. als Kartenbogen zum Ausschneiden.

## 1. Schnellstart

```markdown
---
document_type: schild
Titel: Neue Schilder
ausrichtung: hoch          # hoch | quer
fett: ja                   # ja | nein
schriftgroesse: einheitlich  # einheitlich | maximal
pro_seite: 1               # Schilder pro Seite: 1 | 2 | 4 | 6 | 8 | 9 | 12 | 16
kopien: 1                  # wie oft jedes Schild gedruckt wird
# rand: 15                # Abstand Text–Schildrand in mm; ohne Angabe 15, bei mehreren pro Seite 5
---

Erstes Schild

---

Zweites Schild
```

## 2. Schilder trennen und formatieren

Schilder werden durch eine Zeile getrennt, die nur `---` enthält. Leerzeilen um den Trenner sind egal. Ein Zeilenumbruch *innerhalb* eines Schilds bleibt als Umbruch erhalten; sonst bricht Blattwerk nur zwischen Wörtern um – Wörter werden nie getrennt.

Der Text kennt dieselbe Formatierung wie eine Kurzentwurf-Zelle: `**fett**`, `*kursiv*`, `==markiert==` usw., eine Zeile mit `- ` am Anfang ist ein Aufzählungspunkt, `1.` oder `a)` beginnen eine nummerierte Liste, eine Leerzeile beginnt einen neuen Absatz mit Abstand, `%% … %%` ist ein Kommentar, der nicht gedruckt wird. Reiner Text steht mittig; ein Schild mit Liste steht linksbündig als Block in der Mitte. Formeln (`$…$`) werden in Schildern nicht gesetzt und erscheinen wörtlich.

## 3. Optionen im Frontmatter

| Option | Werte | Standard | Wirkung |
| --- | --- | --- | --- |
| `ausrichtung` | `hoch` / `quer` | `hoch` | A4 hochkant oder quer. |
| `fett` | `ja` / `nein` | `ja` | Schrift fett oder normal. |
| `rand` | Zahl in mm (0–80) | `15`, bei mehreren pro Seite `5` | Abstand zwischen Text und Schildrand auf allen Seiten (bei einem Schild pro Seite der Blattrand). |
| `schriftgroesse` | `einheitlich` / `maximal` | `einheitlich` | `einheitlich`: alle Schilder gleich groß – so groß, dass auch das längste passt. `maximal`: jedes Schild für sich so groß wie möglich. |
| `pro_seite` | `1` / `2` / `4` / `6` / `8` / `9` / `12` / `16` | `1` | Schilder pro A4-Seite (siehe Abschnitt 4). |
| `kopien` | ganze Zahl (1–100) | `1` | Wie oft jedes Schild hintereinander gedruckt wird. |

Ungültige Werte gelten als Standardwert und werden gemeldet (`SBW003`).

## 4. Mehrere Schilder pro Seite

Mit `pro_seite` teilt Blattwerk jede A4-Seite in gleich große Felder. Ab zwei Schildern pro Seite trennen gestrichelte Schnittlinien die Felder, am Blattrand gibt es keine Linie. Mit `kopien` wird jedes Schild mehrmals direkt hintereinander gedruckt, z. B. `pro_seite: 12` und `kopien: 12` für einen vollen Bogen mit derselben Karte. Die letzte Seite darf unvollständig sein.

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

## 5. Wie die Schriftgröße bestimmt wird

Blattwerk probiert für jedes Schild aus, wie groß der Text werden kann, ohne über den Rand zu laufen. Begrenzt wird das meist vom längsten einzelnen Wort (es muss in eine Zeile passen) oder bei langen Texten von der Höhe des Schilds. Vorschau und PDF sind dabei identisch.

## 6. Warnungen

- `SBW001`: Das Dokument enthält kein Schild.
- `SBW002`: Leeres Schild – meist ein doppeltes oder abschließendes `---`.
- `SBW003`: Ungültige Option im Frontmatter.

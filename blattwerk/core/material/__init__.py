"""Dokumenttyp Material (`.mbw`): Druckbögen zum Ausschneiden mit Pflicht-Unterart.

Ein Material-Dokument nennt seine Unterart im Frontmatter (`art: schilder`).
Alle Unterarten teilen Pipeline, Vorschau, Export und die Bogen-Engine; sie
unterscheiden sich nur darin, wie aus der Quelle Karten werden.

Module (Abhängigkeiten nur von oben nach unten):

* `model` -- reine Datentypen (`Section`, `Face`, `Card`).
* `options` -- Optionen, Parser, Raster-Vorgaben je Unterart (`KindLayout`).
* `sheet` -- Bogen-Engine: Karten auf A4-Seiten, Schnittlinien, Fit-Script.
* `kind_*` -- Kartenbildung der Unterarten (`kind_text` für Schilder und Karten).
* `kinds` -- Unterart-Registry (`MaterialKind`), die einzige Quelle für
  erlaubte Unterarten, ihre Optionen, Standardwerte und Feldkataloge.
* `source` -- Frontmatter und `---`-Abschnitte mit Zeilennummern.
* `render` -- vollständiges HTML und HTML/PDF-Ausgabe (`build_material`).
* `validator` -- Diagnosen `MBW…`.
"""

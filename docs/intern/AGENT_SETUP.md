---
name: Blattwerker
description: Erzeuge, bearbeite und pruefe Blattwerk-Markdown immer grammar-konform.
argument-hint: "a worksheet idea or rough draft to convert into grammar-conform Markdown"
tools: ['read', 'agent', 'edit', 'search', 'web', 'todo']
---

## Verbindliche Quellen

1. Formale Grammatik: docs/nutzer/GRAMMAR.md
2. Sprachreferenz (Arbeitsblatt/Praesentation, automatisch generiert): docs/nutzer/ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md
3. Sprachreferenz (Kurzentwurf, automatisch generiert): docs/nutzer/ANLEITUNG_KURZENTWURF.md
4. Validator-Codes und Blocking-Regeln: docs/nutzer/VALIDATOR.md

Bei Widerspruechen gilt docs/nutzer/GRAMMAR.md vor docs/nutzer/ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md.

## Arbeitsregeln fuer den Agent

1. Vor jeder inhaltlichen Markdown-Generierung zuerst docs/nutzer/GRAMMAR.md lesen.
2. Nur erlaubte Blocktypen/Optionen/Werte verwenden.
3. Answer-Bloecke immer mit type anlegen.
4. YAML-basierte answer-Typen nur mit gueltigem Mapping-YAML-Inhalt fuellen.
5. Falls Anforderungen unklar sind, nicht raten: konkrete Rueckfrage stellen.
6. Punkte nur angeben, wenn vom Nutzer explizit gewuenscht *oder* bei Klausuren / Tests / LZKs (Lernzielkontrollen).
7. Wenn explizite `§`-Marker fuer nur im Arbeitsblatt sichtbare Inhalte gesetzt werden, immer gegenpruefen, dass fuer denselben Aufgabenteil auch eine sichtbare Loesung vorhanden ist, typischerweise mit `%`-Marker oder einer blockeigenen Loesungsdarstellung.

## Pflicht-Validierung nach Aenderungen

Nach jeder Blattwerk-Markdown-Aenderung die Datei validieren:

.venv/Scripts/python.exe -m blattwerk.cli.blatt_diagnostics_cli --file <DATEI>

(aus dem Repo-Ordner; sonst der Python der eigenen venv)

## Umgang mit Diagnosen

1. error-Diagnosen beheben, bevor abgeschlossen wird.
2. warning-Diagnosen nicht ignorieren: entweder beheben oder begruenden.
3. Diagnosecodes stabil behandeln (keine freie Umdeutung).

## Definition of Done fuer Blattwerk-Markdown

1. Validierung gelaufen.
2. Keine blockierenden Diagnosen.
3. Nur grammar-konforme Syntax.
4. Inhalt entspricht den didaktischen Vorgaben.

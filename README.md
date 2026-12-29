# Blattwerk

Blattwerk erzeugt aus strukturierten Markdown-Dateien druckfreundliche Arbeitsblaetter, Praesentationen und Kurzentwuerfe.

## Was dieses README abdeckt

- Zweck des Tools
- Installation & Setup
- Start/Update/Grund-Fehlerbehebung
- Verweise auf weiterführende Doku

## Voraussetzungen

- Windows (die Startpfade hier sind Windows-orientiert)
- Python 3.10+ (empfohlen 3.11+)
- Internetzugang für die Erstinstallation der Pakete
- **bw-gui als Nachbarordner**: `bw-gui` (https://github.com/ma-wolpers/bw-gui) muss direkt neben `blattwerk` liegen, z. B. `<Code>\blattwerk` und `<Code>\bw-gui`. `pip install -r requirements.txt` installiert sie von dort bearbeitbar (`-e ../bw-gui`; kein Submodul, keine Versionsbindung – es gilt der aktuelle Stand von bw-gui). Nach einem Update, das bw-gui neu einbindet, diesen Befehl einmal erneut ausführen.

## Installation (Ersteinrichtung)

Im Ordner `blattwerk` ausführen:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Danach kannst du normalerweise direkt per Doppelklick starten.

## Start

### Option A (empfohlen)

- `start-blattwerk.bat` per Doppelklick

### Option B (Terminal)

```powershell
.\.venv\Scripts\Activate.ps1
python blattwerk.py
```

## VS Code Extension (Blattwerk Language Tools)

Die Extension liegt im Projekt unter `vscode-extension/blattwerk-language`.

### Dev Host (lokale Entwicklung)

```powershell
cd vscode-extension/blattwerk-language
npm install
npm run build
```

Danach in VS Code `F5` starten (Extension Development Host).

### VSIX (lokale Installation)

```powershell
cd vscode-extension/blattwerk-language
npm install
npm run build
npx @vscode/vsce package
```

Dann in VS Code: `Extensions: Install from VSIX...`.

### Python-Bridge fuer Diagnosen

Die Extension ruft den Validator ueber Python auf:

```powershell
python -m blattwerk.cli.blatt_diagnostics_cli --file <datei.md>
```

### Python-Bridge fuer den Korrektor

Der Korrektor liest Aufgaben, Punkte und Erwartungen einer Klausur als JSON (Vertrag in `blattwerk/core/exam_manifest.py`):

```powershell
python -m blattwerk.cli.exam_manifest_cli --file <klausur.kbw> --pretty
```

Zum Bearbeiten der Erwartungen gibt es eine zweite Brücke (Vertrag in `blattwerk/api/exams.py`, dem Eingang für den Schulpilot). Sie liefert den neuen Dateitext und ändert die Klausur nie selbst:

```powershell
python -m blattwerk.cli.exam_expectations_cli --file <klausur.kbw> --pretty
python -m blattwerk.cli.exam_expectations_cli --file <klausur.kbw> --request <aenderung.json>
```

Empfohlene VS Code Setting in diesem Repo:

- `blattwerk.diagnostics.pythonCommand = ${workspaceFolder}/.venv/Scripts/python.exe` (bzw. der Pfad zur eigenen venv)

## Kurzer Nutzerfluss

1. App starten.
2. Dokument oeffnen oder neu anlegen.
3. Dokumenttyp und Vorschau pruefen (z. B. Arbeitsblatt, Praesentation, Kurzentwurf).
4. Exportieren.

## Lokale Konfiguration

- Blattwerk speichert lokale, systemnahe Einstellungen im Datenordner: unter Windows `%APPDATA%\Blattwerk\blattwerk_local_config.json`. Liegt über dem Programmordner eine Datei `.portable`, nimmt Blattwerk stattdessen `.appdata\Blattwerk\` daneben (z. B. für Testkopien).
- Der Datenordner gehört zum Rechner und Benutzer, nicht zum Repo. Den früheren Ordner `app/storage/.state/` übernimmt Blattwerk beim ersten Start einmalig.
- Bestehende Altdateien (`blattwerk_recent.json`, `blattwerk_ui_settings.json`) werden beim Start automatisch migriert und danach entfernt.

Einstellungen aendern:

1. In der App `Datei > Einstellungen...` oeffnen.
2. `Maximal zuletzt geöffnete Dateien` und weitere Nutzeroptionen anpassen.
3. Speichern.

## Update auf neuem Rechner / nach frischem Clone

1. Ordner kopieren/auschecken – `blattwerk` **und** `bw-gui` nebeneinander (`git clone https://github.com/ma-wolpers/bw-gui`)
2. Installation wie oben ausführen
3. Start über `start-blattwerk.bat`

Hinweis: `.venv` nicht zwischen Rechnern kopieren, immer lokal neu erstellen.

## Kurzentwurf in Blattwerk

Kurzentwurf ist im Blattwerk-Alltag ein integrierter Dokumenttyp und kein separater Produktpfad mehr.

Wichtige Regeln:

1. Kurzentwurf-Funktionen werden direkt im Blattwerk-Repo gepflegt.
2. Der eingebettete Runtime-Pfad liegt unter `blattwerk/core/kurzentwurf_runtime`.
3. Aenderungen daran laufen ueber denselben Guardrail-/Test-/PR-Fluss wie der restliche Blattwerk-Kern.

Kurzroutine fuer Integrationsarbeit auf `main`:

```powershell
Push-Location <Code>/blattwerk
git fetch origin
git merge origin/main
.\.venv\Scripts\python.exe tools/ci/check_ai_guardrails.py
.\.venv\Scripts\python.exe -m pytest -q
Pop-Location
```

## Häufige Probleme

### `py` wird nicht erkannt

- Python ist nicht installiert oder nicht im PATH.
- Python neu installieren und „Add Python to PATH“ aktivieren.

### PowerShell blockiert Skripte

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Start klappt nicht

- Einmal im Terminal starten, um Fehlermeldung zu sehen:

```powershell
.\.venv\Scripts\Activate.ps1
python blattwerk.py
```

## Dokumentation

- Nutzerhandbuch (Funktionen/Bedienlogik): `docs/nutzer/NUTZERHANDBUCH.md`
- Markdown-Syntax (Arbeitsblatt/Präsentation, automatisch generiert): `docs/nutzer/ANLEITUNG_ARBEITSBLATT_PRAESENTATION.md`
- Kurzentwurf-Syntax (automatisch generiert): `docs/nutzer/ANLEITUNG_KURZENTWURF.md`
- Material-Syntax (Schilder und weitere Unterarten, automatisch generiert): `docs/nutzer/ANLEITUNG_MATERIAL.md`
- Formale Grammatik: `docs/nutzer/GRAMMAR.md`
- Validator und Diagnosecodes: `docs/nutzer/VALIDATOR.md`
- Agent-Setup und Agent-Erstellung: `docs/intern/AGENT_SETUP.md`
- Setup Zweiter PC (Blattwerk inkl. integriertem Kurzentwurf): `docs/SETUP_ZWEITER_PC.md`
- CSS-Anleitung: `docs/nutzer/CSS_ANLEITUNG.md`
- Architektur (intern): `docs/intern/ARCHITEKTUR.md`
- Architektur (einfach): `docs/intern/ARCHITEKTUR_EINFACH.md`
- Development-Log (technischer Verlauf): `docs/intern/DEVELOPMENT_LOG.md`
- Changelog (oeffentliche Aenderungen): `CHANGELOG.md`
- Copilot-Workflow (Prompt- und Review-Standard): `docs/intern/COPILOT_WORKFLOW.md`

## Lizenz

Dieses Material ist als Open Educational Resource (OER) veröffentlicht unter
Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0):
https://creativecommons.org/licenses/by-sa/4.0/

Copyright (c) 2026 Alex Wolpers

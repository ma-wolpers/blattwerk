# Copilot Instructions (blattwerk)

Arbeite in klarer Dokumenttrennung und halte Guardrails strikt ein.

Pflichtregeln:

1. Architektur-Referenz
- `docs/intern/ARCHITEKTUR.md` und `docs/intern/ARCHITEKTUR_EINFACH.md` beschreiben nur den aktuellen Zustand.
- Keine Abschluss-/Historienlisten in Architekturdokumenten.

2. Development-Log
- Bei Feature- und Architektur-Aenderungen immer `docs/intern/DEVELOPMENT_LOG.md` im selben Zyklus aktualisieren.
- Bugfix-Only-Aenderungen sind davon ausgenommen.

3. Public Changelog
- Nutzerrelevante Aenderungen in `CHANGELOG.md` eintragen.

4. PR-Disziplin
- `.github/pull_request_template.md` verwenden und Checkliste vollstaendig pflegen.

5. Guardrails sind bindend
- `tools/ci/check_ai_guardrails.py` muss lokal und in CI bestehen.

6. Marker-/Tokenizer-Aenderungen immer synchron halten
- Bei Aenderungen an Markierungen/Token (z. B. `§/%/&`, Regex, Syntax-Highlighting, Validator-Diagnostik) muessen Core-Parser/Validator, Blattwerk-Editor und VSCode-Extension im selben Zyklus angepasst werden.
- Nach solchen Aenderungen immer mindestens `pytest-verify` und `guardrails-verify` ausfuehren.

7. Zentrale UI-Module
- Tasten nur in den Tabellen, die sie binden: `app/ui/blatt_shortcuts.py` (Fenster), `app/ui/editor_commands.py` (Schreibbereich, Menue „Bearbeiten“), bw-gui `MULTICURSOR_COMMANDS` (Rueckgaengig/Zwischenablage).
- Menuehinweise und Kuerzeluebersicht daraus ableiten (`_intent_command`/`_intent_radio`, `app/ui/shortcut_overview.py`), nie Tastentext von Hand schreiben.
- Pop-ups mit bw-gui-Dialogbausteinen bauen; `bw_libs/ui_contract/popup.py` ist derzeit ungenutzt.

8. Strict bw-gui-only-Policy
- Keine lokale tkinter/ttk-Widgetimplementierung in Repos.
- Neue wiederverwendbare GUI-Bausteine zuerst in bw-gui implementieren und erst danach in Repos anbinden.

9. Commit-/Push-Workflow
- Feature-Aenderungen als eigene Commits strukturieren.
- Kein automatisches Pushen; Push bleibt bewusst manuell.

10. Kurzentwurf ist in Blattwerk integriert
- Kurzentwurf wird in Blattwerk als eigener Dokumenttyp und lokaler Runtime-Pfad gepflegt.
- Aenderungen daran muessen weiterhin Guardrails und Tests bestehen.
- Die PR-Checkliste ist vollstaendig zu pflegen, inklusive Changelog-/Dokumentationspflichten bei nutzerrelevanten Aenderungen.

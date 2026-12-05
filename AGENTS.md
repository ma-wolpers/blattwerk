# Agent Guardrails (blattwerk)

Dieses Repository hat verbindliche Leitplanken fuer KI-Programmierer.

Ziel in einfachen Worten:
- Architektur als stabilen Ist-Zustand dokumentieren.
- Aenderungsverlauf getrennt und nachvollziehbar fuehren.
- Oeffentliche Kommunikation konsistent ueber Changelog und Releases.

Verbindliche Regeln:

1. Architektur-Dokumentrollen
- `docs/intern/ARCHITEKTUR.md` und `docs/intern/ARCHITEKTUR_EINFACH.md` enthalten nur den aktuellen Zustand.
- Historie/Abschluesse gehoeren nicht in diese Dateien.

2. Development-Log-Pflicht
- Bei Feature- und Architektur-Aenderungen muss `docs/intern/DEVELOPMENT_LOG.md` im selben Zyklus aktualisiert werden.
- Reine Bugfix-Only-Aenderungen koennen ohne Development-Log-Eintrag erfolgen.

3. Public-Kommunikation
- Nutzerrelevante Aenderungen werden in `CHANGELOG.md` gepflegt.
- Rein interne Aenderungen unter `app/` oder `bw_libs/` (Refactor, Tooling, Tests) bekommen keinen Changelog-Eintrag; ihr Eintrag in `docs/intern/DEVELOPMENT_LOG.md` enthaelt dann den Satz `Kein CHANGELOG-Eintrag` (vom Guardrail geprueft).
- PRs verwenden die Checkliste in `.github/pull_request_template.md`.

4. Automatische Gates
- Lokaler Check und CI pruefen die Guardrails ueber `tools/ci/check_ai_guardrails.py`.
- Ein Verstoß blockiert den Build.

5. Marker-/Tokenizer-Konsistenz
- Bei Aenderungen an Marker-/Tokenlogik (z. B. `§/%/&`, Regexe, Syntax-Highlighting, Validator-Diagnostik) muessen Core/Validator, Blattwerk-Editor und VSCode-Extension im selben Zyklus synchron angepasst werden.
- Nach solchen Aenderungen sind mindestens `pytest-verify` und `guardrails-verify` verpflichtend.

6. Zentrale UI-Steuerung
- Tasten stehen nur in den Tabellen, die sie binden: Fenster-Tasten (modusabhaengig) in `app/ui/blatt_shortcuts.py`, Tasten des Schreibbereichs (inkl. Menue „Bearbeiten“) in `app/ui/editor_commands.py`, Rueckgaengig/Wiederholen/Zwischenablage in bw-guis `MULTICURSOR_COMMANDS`. Vertrag: bw-gui `KeyBindingDefinition`/`KeySpec` (Bruecke `bw_libs/ui_contract/keybinding.py`).
- Neue Shortcuts kommen zuerst in eine dieser Tabellen. Menueeintraege mit Taste entstehen daraus (`_intent_command`/`_intent_radio` bzw. die Befehlstabelle), die Kuerzeluebersicht ueber `app/ui/shortcut_overview.py`; Tastentext wird nie von Hand geschrieben.
- Pop-ups: bw-gui-Dialogbausteine (Regel 7). Der Pop-up-Vertrag `bw_gui.contracts.popup` (Bruecke `bw_libs/ui_contract/popup.py`) wird derzeit nicht genutzt.

7. Strict bw-gui-only-Policy
- Keine lokale tkinter/ttk-Widgetimplementierung in Repos.
- Neue wiederverwendbare GUI-Bausteine zuerst in bw-gui implementieren und erst danach in Repos anbinden.

8. Feature-Commit und Push-Disziplin
- Feature-Aenderungen werden in eigenstaendigen Commits gebuendelt (ein Feature = ein klarer Commit-Block).
- Push erfolgt manuell durch den Nutzer nach eigener Freigabe; kein Auto-Push.

9. Kurzentwurf ist Teil von Blattwerk
- Kurzentwurf wird in Blattwerk als eigener Dokumenttyp und lokaler Runtime-Pfad gepflegt.
- Aenderungen an Kurzentwurf-Funktionen folgen derselben Qualitaets- und Governance-Pruefung wie Blattwerk-Kernarbeit.
- Neue Abhaengigkeiten auf ein separates Kurzentwerfer-Produkt oder Pointer-/Submodule-Workflows sind nicht mehr erlaubt.

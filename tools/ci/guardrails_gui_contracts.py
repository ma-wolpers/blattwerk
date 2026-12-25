"""GUI-Contract-Guardrails: Blattwerker-Loesungsregel, Shared-UI-Vertrag, GUI-Einstiegs-
und Repo-weite bw-gui-Vertraege, Migrations-Backlog, Laufkern-Sunset und Bridge-Abbau.
"""

from __future__ import annotations

import ast
import re

from guardrails_config import (
    BLAETTWERKER_SOLUTION_RULE,
    FUTURE_GUI_ENTRY_BASELINES,
    FUTURE_GUI_REQUIRED_SHARED_SNIPPETS,
    GUI_MIGRATION_BACKLOG_PATH,
    LAUFKERN_FALLBACK_SCAN_ROOTS,
    LEGACY_UI_BASECLASS_ALLOWLIST,
    ROOT,
    SHARED_CONTRACT_SCAN_EXCLUDE_PREFIX,
    SHARED_CONTRACT_SCAN_FILES,
    SHARED_CONTRACT_SCAN_ROOTS,
    SHARED_PRIMITIVE_CLASS_ALLOWLIST,
    SHARED_PRIMITIVE_CLASS_NAMES,
)
from guardrails_common import (
    _contains_direct_tkinter_import,
    _forbid_substring,
    _iter_future_gui_entry_candidates,
    _iter_python_files_under,
    _iter_repo_gui_python_files,
    _local_ui_bases,
    _read,
    _require_substring,
)


def _check_blattwerker_solution_rule(errors: list[str]) -> None:
    """Ensure Blattwerker docs keep the worksheet/solution pairing rule."""
    for rel_path in (
        ".github/agents/Blattwerker.agent.md",
        "docs/intern/AGENT_SETUP.md",
    ):
        _require_substring(
            _read(rel_path),
            BLAETTWERKER_SOLUTION_RULE,
            rel_path,
            errors,
        )

    validator_doc = _read("docs/nutzer/VALIDATOR.md")
    _require_substring(validator_doc, "AN010", "docs/nutzer/VALIDATOR.md", errors)


def _check_shared_ui_contract_hardening(errors: list[str]) -> None:
    """Require shared menu/shortcut contracts in Blattwerk UI modules.

    Der Menu-Vertrag lebt tatsaechlich in `blattwerk/ui/blatt_ui_base.py`:
    `BlattwerkAppBase` erbt von `bw_gui.runtime.BwBaseWindow` und
    ueberschreibt `build_menu()`, das `bw_gui.menu.section_spec(...)`-
    Eintraege liefert -- `BwBaseWindow` instanziiert die geteilte
    `CustomMenuBar` bereits selbst. Dieser Check prueft rein textuell
    gegen diese Datei (kein `bw_gui`-Import, keine Abhaengigkeit vom
    Schwester-Repo `bw-gui`), analog zu allen anderen Checks hier.
    """

    base_module = _read("blattwerk/ui/blatt_ui_base.py")
    for snippet in (
        "from bw_gui.runtime import BwBaseWindow",
        "from bw_gui.menu import section_spec",
        "def build_menu(self) -> list:",
    ):
        _require_substring(base_module, snippet, "blattwerk/ui/blatt_ui_base.py", errors)
    # Seit dem UI-Split erbt `BlattwerkAppBase` zusaetzlich von Mixins; Vertrag ist
    # nur, dass `BwBaseWindow` (als letzte Basis) in der Klassendefinition steht.
    if not re.search(r"^class BlattwerkAppBase\([^)]*\bBwBaseWindow\s*,?\s*\):", base_module, re.MULTILINE):
        errors.append(
            "blattwerk/ui/blatt_ui_base.py: missing required text -> class BlattwerkAppBase(... BwBaseWindow):"
        )

    # Der Hover-Text-Vertrag lebt seit dem Split in `export_dialog_base.py`.
    export_base_path = "blattwerk/ui/export_dialog_base.py"
    export_module = _read(export_base_path)
    for snippet in (
        "from bw_gui.shortcuts import compose_hover_text as compose_shared_hover_text",
        "merged = compose_shared_hover_text(desc, shortcut)",
    ):
        _require_substring(export_module, snippet, export_base_path, errors)

    for rel_path in ("blattwerk/ui/export_dialog.py", export_base_path):
        _forbid_substring(_read(rel_path), "except ModuleNotFoundError", rel_path, errors)


def _check_future_gui_entry_contracts(errors: list[str]) -> None:
    """Require shared GUI bootstrap contracts for newly added entrypoint files."""

    for rel_path in _iter_future_gui_entry_candidates():
        if rel_path in FUTURE_GUI_ENTRY_BASELINES:
            continue

        text = _read(rel_path)
        for snippet in FUTURE_GUI_REQUIRED_SHARED_SNIPPETS:
            _require_substring(text, snippet, rel_path, errors)

        _forbid_substring(text, "import tkinter", rel_path, errors)
        _forbid_substring(text, "from tkinter import", rel_path, errors)


def _check_repo_wide_gui_contracts(errors: list[str]) -> None:
    """Enforce repo-wide GUI contract: no direct tkinter imports and no new local widget bases."""

    for rel_path in _iter_repo_gui_python_files():
        try:
            source = _read(rel_path).lstrip("\ufeff")
            module = ast.parse(source, filename=rel_path)
        except Exception as exc:
            errors.append(f"{rel_path}: failed to parse Python AST -> {exc}")
            continue

        if _contains_direct_tkinter_import(module):
            errors.append(
                f"{rel_path}: direct tkinter/ttk import is forbidden; use bw_gui.runtime and shared bw_gui modules"
            )

        for node in ast.walk(module):
            if not isinstance(node, ast.ClassDef):
                continue

            if node.name in SHARED_PRIMITIVE_CLASS_NAMES:
                marker = f"{rel_path}:{node.name}"
                if marker not in SHARED_PRIMITIVE_CLASS_ALLOWLIST:
                    errors.append(
                        f"{rel_path}:{node.lineno} class '{node.name}' redefines a reserved shared primitive; "
                        "import it from bw_gui.runtime/dialogs/widgets instead"
                    )

            bases = _local_ui_bases(node)
            if not bases:
                continue
            marker = f"{rel_path}:{node.name}"
            if marker in LEGACY_UI_BASECLASS_ALLOWLIST:
                continue
            errors.append(
                f"{rel_path}:{node.lineno} class '{node.name}' uses local UI base {bases}; "
                "move reusable widget implementation to bw-gui"
            )


def _check_gui_migration_backlog(errors: list[str]) -> None:
    """Require explicit backlog tracking for all active GUI exemption baselines/allowlists."""

    backlog = _read(GUI_MIGRATION_BACKLOG_PATH)
    _require_substring(backlog, "## Active Exemptions", GUI_MIGRATION_BACKLOG_PATH, errors)
    _require_substring(backlog, "remove_by:", GUI_MIGRATION_BACKLOG_PATH, errors)

    for rel_path in sorted(FUTURE_GUI_ENTRY_BASELINES):
        _require_substring(backlog, f"- {rel_path}", GUI_MIGRATION_BACKLOG_PATH, errors)

    for marker in sorted(LEGACY_UI_BASECLASS_ALLOWLIST):
        _require_substring(backlog, f"- {marker}", GUI_MIGRATION_BACKLOG_PATH, errors)


def _check_laufkern_fallback_sunset(errors: list[str]) -> None:
    """Wave-3 sunset gate: no ModuleNotFoundError fallback branches remain."""

    for rel_path in _iter_python_files_under(LAUFKERN_FALLBACK_SCAN_ROOTS):
        if "except ModuleNotFoundError" in _read(rel_path):
            errors.append(
                f"{rel_path}: ModuleNotFoundError fallback is forbidden in Wave-3; require shared imports without local fallback branches"
            )


def _check_shared_contracts_come_from_bw_gui(errors: list[str]) -> None:
    """Haelt die gemeinsamen UI-Vertraege in genau einer Quelle: dem installierten bw-gui.

    Die fruehere lokale Kopie ``bw_libs`` (Pfad-Bootstrap ``ensure_bw_gui_on_path`` plus
    Weiterleitungen fuer HSM, Keybinding, LaufKern, AppShell und ``app_paths``) ist
    entfallen: bw-gui ist per ``-e ../bw-gui`` (``requirements.txt``) bearbeitbar
    installiert, der Code importiert ``bw_gui`` direkt. In Schulpilot teilen sich mehrere
    Programme einen Prozess, dort wuerden sich gleichnamige ``bw_libs``-Kopien gegenseitig
    verdecken; Ordner und Importe duerfen deshalb nicht zurueckkommen. Geprueft werden
    Importe und der Bootstrap-Aufruf, nicht das blosse Wort, weil Kommentare ``bw_libs``
    als frueheres Verhalten nennen duerfen. ``tools/ci`` nennt die Marker selbst und wird
    nicht gescannt.

    Args:
        errors: Fehlerliste; je zurueckgekehrtem Ordner oder Fund ein Eintrag.
    """
    if (ROOT / "bw_libs").exists():
        errors.append("bw_libs/: removed for good; import shared contracts from bw_gui directly")
    scanned = [*_iter_python_files_under(SHARED_CONTRACT_SCAN_ROOTS), *SHARED_CONTRACT_SCAN_FILES]
    for rel_path in scanned:
        if rel_path.startswith(SHARED_CONTRACT_SCAN_EXCLUDE_PREFIX):
            continue
        source = _read(rel_path)
        for marker in ("from bw_libs", "import bw_libs", "ensure_bw_gui_on_path"):
            if marker in source:
                errors.append(f"{rel_path}: '{marker}' is gone; bw-gui is an installed package (-e ../bw-gui)")



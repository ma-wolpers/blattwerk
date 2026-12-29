"""Guards of the hub model: ``blattwerk.api`` stays Tk-free, Blattwerk never imports Schulpilot.

Schulpilot imports the apps, never the other way round (Schulpilot plan,
Stufe 0.5). These checks keep Blattwerk runnable on its own and keep its public
entry usable from a process that has not set up Tk yet. The checks themselves
live in bw-gui (``bw_gui.testing.hub_guards``), shared by every embedded app.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from bw_gui.files import app_context, configure_app
from bw_gui.files.context import context_state, restore_context_state
from bw_gui.testing.hub_guards import assert_import_loads_no_tk, find_imports_of

import blattwerk.api as api

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAM = """---
document_type: exam
Titel: Probe
Fach: Informatik
---

:::task points=2 title="Erste"
Gib an.
:::

:::expectation
Ein Punkt (1P)
Noch einer (1P)
:::
"""
_FRESH_PROCESS = """
import json, sys
from pathlib import Path
folder = Path(sys.argv[1])
from blattwerk.storage import state_location
state_location._state_dir = folder / "state"  # never the real data folder
from bw_gui.files import app_context, configure_app
from blattwerk.core.core_files import CoreFilesNotConfigured, core_files
configure_app("Korrektor", ["pdf"])
import blattwerk.api as api
try:
    core_files()
    port_before = True
except CoreFilesNotConfigured:
    port_before = False
manifest = api.exam_manifest(folder / "probe.kbw")
view = api.expectation_view(folder / "probe.kbw")
print(json.dumps({"port_before": port_before, "app_id": app_context().app_id,
                  "codes": [task["code"] for task in manifest["tasks"]], "errors": manifest["errors"] + view["errors"],
                  "targets": [target["code"] for target in view["targets"]]}))
"""


def test_api_import_does_not_load_tk():
    """A fresh interpreter importing ``blattwerk.api`` has no ``tkinter`` module loaded."""
    assert_import_loads_no_tk("blattwerk.api", cwd=REPO_ROOT)


def test_blattwerk_never_imports_schulpilot():
    """No module of the package and not the start script import ``schulpilot``."""
    offenders = find_imports_of(REPO_ROOT / "blattwerk", "schulpilot", extra_files=[REPO_ROOT / "blattwerk.py"])
    assert offenders == []


def test_api_answers_without_changing_the_app_context(tmp_path):
    """Schulpilot's bridge calls ``blattwerk.api`` while another module owns bw-gui's app context; it stays theirs.

    bw-gui keeps one app context per process and the module host hands it to the module
    shown (``MODULE_HOST_CONTRACT.md``, invariant 4). Reading, the editing view, an edit
    and a backup run on Blattwerk's core port only.
    """
    exam = tmp_path / "probe.kbw"
    exam.write_text(EXAM, encoding="utf-8")
    saved = context_state()
    try:
        configure_app("Fremdes Programm", ["pdf"])
        assert [task["code"] for task in api.exam_manifest(exam)["tasks"]] == ["1"]
        view = api.expectation_view(exam)
        items = [{"index": index, **entry} for index, entry in enumerate(view["targets"][0]["entries"])]
        items[0]["text"] = "Anders"
        answer = api.apply_expectation_edit(exam, {"digest": view["digest"], "edits": [{"code": "1", "notes": False, "items": items}]})
        assert answer["errors"] == [] and "Anders (1P)" in answer["text"]
        assert api.backup_exam(exam)["errors"] == []
        assert app_context().app_id == "Fremdes Programm"
        assert exam.read_text(encoding="utf-8") == EXAM
    finally:
        restore_context_state(saved)


def test_api_sets_only_the_core_port_when_blattwerk_never_started(tmp_path):
    """In a process where Blattwerk never started, the first call sets its core port and nothing else.

    A fresh interpreter plays the hub: the app context belongs to "Korrektor" and
    Blattwerk's core has no file port yet (``install_core_files`` never ran).
    """
    (tmp_path / "probe.kbw").write_text(EXAM, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-c", _FRESH_PROCESS, str(tmp_path)],
        cwd=REPO_ROOT, capture_output=True, text=True, encoding="utf-8", timeout=120, check=False,
    )
    assert result.returncode == 0, result.stderr
    outcome = json.loads(result.stdout.strip().splitlines()[-1])
    assert outcome == {"port_before": False, "app_id": "Korrektor", "codes": ["1"], "errors": [], "targets": ["1"]}


def test_api_answers_problems_and_never_raises(tmp_path):
    """A missing or foreign file is an answer with the code of the contract, as on the command line."""
    assert api.exam_manifest(tmp_path / "fehlt.kbw")["errors"][0]["code"] == "MF002"
    assert api.exam_manifest(tmp_path / "blatt.abw")["errors"][0]["code"] == "MF002"
    (tmp_path / "blatt.abw").write_text("# Blatt\n", encoding="utf-8")
    assert api.exam_manifest(tmp_path / "blatt.abw")["errors"][0]["code"] == "MF001"
    assert api.expectation_view(tmp_path / "blatt.abw")["errors"][0]["code"] == "EE001"
    assert api.backup_exam(tmp_path / "fehlt.kbw")["errors"][0]["code"] == "EE002"

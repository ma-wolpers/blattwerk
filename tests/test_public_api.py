"""Guards of the hub model: ``blattwerk.api`` stays Tk-free, Blattwerk never imports Schulpilot.

Schulpilot imports the apps, never the other way round (Schulpilot plan,
Stufe 0.5). These checks keep Blattwerk runnable on its own and keep its public
entry usable from a process that has not set up Tk yet. The checks themselves
live in bw-gui (``bw_gui.testing.hub_guards``), shared by every embedded app.
"""

from __future__ import annotations

from pathlib import Path

from bw_gui.testing.hub_guards import assert_import_loads_no_tk, find_imports_of

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_api_import_does_not_load_tk():
    """A fresh interpreter importing ``blattwerk.api`` has no ``tkinter`` module loaded."""
    assert_import_loads_no_tk("blattwerk.api", cwd=REPO_ROOT)


def test_blattwerk_never_imports_schulpilot():
    """No module of the package and not the start script import ``schulpilot``."""
    offenders = find_imports_of(REPO_ROOT / "blattwerk", "schulpilot", extra_files=[REPO_ROOT / "blattwerk.py"])
    assert offenders == []

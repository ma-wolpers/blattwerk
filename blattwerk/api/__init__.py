"""Public, Tk-free entry point of Blattwerk for other programs (Schulpilot).

Schulpilot (the hub that shows several apps in one window) imports exactly two
things from Blattwerk: this package (domain data, no Tk) and
``blattwerk.gui_module`` (``build_window``, the GUI entry for the module window,
following bw-gui's ``MODULE_HOST_CONTRACT.md``).
Everything else in ``blattwerk`` is internal and may change without notice.

Rules, enforced by ``tests/test_public_api.py``:

* importing ``blattwerk.api`` never loads ``tkinter``;
* no function here ever changes bw-gui's app context (one per process; in a
  ``ModuleHost`` it belongs to the module shown). Blattwerk's core gets only its
  file port, set on first use if Blattwerk itself has not started
  (`exams.ensure_core_files`);
* nothing in Blattwerk imports ``schulpilot``: the hub depends on the apps,
  never the other way round, so Blattwerk keeps running on its own;
* a name is added here only when a Schulpilot bridge needs it, each with a
  docstring stating its contract.

Names (Schulpilot Stufe 2, bridge Blattwerk → Korrektor; contract in `exams`):
`exam_manifest`, `expectation_view`, `apply_expectation_edit`, `backup_exam`, and
``MISSING_CODES``/``FAILURE_CODES`` - the error codes that name a problem of the program
(file missing, unexpected failure) rather than of the exam, so the bridge can tell them
apart. The bridge is the only caller; the former command lines were removed with it.
"""

from __future__ import annotations

from blattwerk.api.exams import FAILURE_CODES, MISSING_CODES, apply_expectation_edit, backup_exam, exam_manifest, expectation_view
from blattwerk.app_info import APP_INFO, AppInfo

__all__ = [
    "APP_INFO",
    "AppInfo",
    "FAILURE_CODES",
    "MISSING_CODES",
    "apply_expectation_edit",
    "backup_exam",
    "exam_manifest",
    "expectation_view",
]

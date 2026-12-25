"""Public, Tk-free entry point of Blattwerk for other programs (Schulpilot).

Schulpilot (the hub that shows several apps in one window) imports exactly two
things from Blattwerk: this package (domain data, no Tk) and
``blattwerk.gui_module`` (``build_window``, the GUI entry for the module window,
following bw-gui's ``MODULE_HOST_CONTRACT.md``).
Everything else in ``blattwerk`` is internal and may change without notice.

Rules, enforced by ``tests/test_public_api.py``:

* importing ``blattwerk.api`` never loads ``tkinter``;
* nothing in Blattwerk imports ``schulpilot``: the hub depends on the apps,
  never the other way round, so Blattwerk keeps running on its own;
* a name is added here only when a Schulpilot bridge needs it (Stufe 2: the
  exam manifest for Korrektor's grading catalog), each with a docstring stating
  its contract.
"""

from __future__ import annotations

from blattwerk.app_info import APP_INFO, AppInfo

__all__ = ["APP_INFO", "AppInfo"]

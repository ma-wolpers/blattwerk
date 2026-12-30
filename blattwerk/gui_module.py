"""Public GUI entry of Blattwerk: the main window as a module of the Schulpilot window.

Besides ``blattwerk.api`` (Tk-free) this is the only module other programs may import
(hub model: Schulpilot imports the programs, never the other way round). It holds the
one composition root of the main window *without* the event loop, shared by the
standalone start (``blattwerk.py``) and bw-gui's ``ModuleHost``
(``MODULE_HOST_CONTRACT.md``).

What happens once per process stays in ``blattwerk.py`` (contract invariant 4): the
Windows process identity, the single-instance port ("Öffnen mit" hands files to the
running standalone Blattwerk; a Blattwerk inside Schulpilot does not claim the port, by
user decision) and stopping the print browser early after the loop. Cleanup that must
happen however Blattwerk runs registers itself where the resource is created: the print
service and the session caches each register their ``atexit`` handler on first use.

Blattwerk finds its data folder from its own program folder
(``storage.state_location.PROGRAM_ROOT``), so it needs no program root handed in.

Jump target: `open_file` shows a file in a built window. The host shows the module
first (``ModuleHost.show`` returns the window), then calls it.
"""

from __future__ import annotations

from blattwerk.bootstrap.process_locks import claim_app_instance
from blattwerk.bootstrap.wiring import AppDependencies, build_gui_dependencies
from blattwerk.core.blatt_kern_io_pdf import prewarm_pdf_printing
from blattwerk.core.print_service import set_fallback_listener
from blattwerk.ui.blatt_ui import BlattwerkApp
from blattwerk.ui.dialog_services import messagebox

__all__ = ["build_window", "open_file"]


def build_window(*, startup_file: str | None = None, dependencies: AppDependencies | None = None) -> BlattwerkApp:
    """Build Blattwerk's main window: standalone a window of its own, inside a ``ModuleHost`` a module.

    Order: claim the app instance (mutual exclusion with the file extension
    migration), build the dependencies (also installs the core's file port and the
    bw-gui app context, so a module built by a host configures it while it is built),
    start the print browser in the background so the first preview is fast, then the
    window. A slow print fallback is shown as a dialog (prints run in the Tk thread).

    Args:
        startup_file: Absolute path of a file to open at start (command line), or ``None``.
        dependencies: Composition-root payload; default ``build_gui_dependencies()``.

    Returns:
        The window, not yet running (standalone: ``run()``; embedded: the host runs the loop).

    Raises:
        AppStartBlocked: Blattwerk must not start now (old state folder in conflict, or a
            migration is running); the German message is meant for the user. Inside a
            ``ModuleHost`` it is shown in the module's place.
    """
    claim_app_instance()
    resolved = dependencies or build_gui_dependencies()
    prewarm_pdf_printing()
    app = BlattwerkApp(deps=resolved, startup_file=startup_file)
    set_fallback_listener(lambda message: messagebox.showwarning("PDF-Druck langsamer", message))
    return app

def open_file(window: BlattwerkApp, path: str) -> None:
    """Jump target: open ``path`` in Blattwerk's ``window`` as a tab, or bring its open tab to the front.

    The same way as a file handed to Blattwerk by "Öffnen mit" (`open_path_reporting_errors`):
    an unknown file type is asked about, a file already open is only brought to the front
    (without the "Bereits geöffnet" message). Nothing is raised: a missing or unreadable
    file is shown as a message in Blattwerk's window, so a caller in another module needs
    no error handling of Blattwerk's.

    Contract for the caller (Schulpilot's bridges): show the module first
    (``ModuleHost.show("blattwerk")``, which also switches the app context to Blattwerk),
    and never call this while a modal dialog is open; close it first. A modal dialog
    holds Tk's grab for the whole window (bw-gui ``MODULE_HOST_CONTRACT.md`` invariant 10)
    and would stay above a module that is no longer shown.

    Args:
        window: The window `build_window` returned (inside a host: ``ModuleHost.show``).
        path: Absolute path of the file.
    """
    window.open_path_reporting_errors(str(path), raise_window=False)

"""Startskript für die grafische Blattwerk-Anwendung."""

from __future__ import annotations

import sys



def _show_start_error(message: str) -> None:
    """Zeigt Startfehler im Dialog (pythonw) und in der Konsole an."""
    try:
        from bw_gui.dialogs import MessageDialogService

        MessageDialogService().showerror("Blattwerk Startfehler", message)
    except Exception:
        pass
    print(message, file=sys.stderr)


def _report_missing_package(exc: ModuleNotFoundError) -> int:
    """Zeigt den Installationshinweis für ein fehlendes Python-Paket und liefert den Exit-Code."""
    missing_name = str(getattr(exc, "name", "") or "").strip() or "unbekannt"
    _show_start_error(
        "Blattwerk konnte nicht gestartet werden, weil ein Python-Paket fehlt.\n\n"
        f"Fehlendes Paket: {missing_name}\n\n"
        "Bitte im Ordner Code/blattwerk die Abhängigkeiten installieren:\n"
        "1) .venv aktivieren\n"
        "2) pip install -r requirements.txt"
    )
    return 1


def main() -> int:
    """Startet die GUI (oder übergibt die Datei an ein laufendes Fenster).

    Reihenfolge ist Absicht: Port belegen bzw. Datei an die laufende Instanz übergeben
    passiert *vor* dem Import der schweren GUI-Module -- die Übergabe eines Folgestarts
    (z. B. "Öffnen mit") soll sich sofort anfühlen, und es entsteht kein zweites Fenster.
    """
    try:
        from blattwerk.bootstrap.single_instance import InstanceServer, forward_to_running_instance, startup_file_from_argv
    except ModuleNotFoundError as exc:
        return _report_missing_package(exc)

    startup_file = startup_file_from_argv(sys.argv[1:])

    # Claim the port *before* the slow GUI import: "Öffnen mit" on several files starts
    # several processes at once, and all of them must see the same single winner. Binding
    # first (instead of probing with a connection) also costs nothing: Windows needs ~1 s
    # to refuse a connection to a port nobody listens on.
    server: InstanceServer | None = InstanceServer()
    if not server.start():
        # Someone else holds the port: hand the file over (if it is a Blattwerk that answers).
        if forward_to_running_instance(startup_file):
            return 0
        server = None

    from blattwerk.bootstrap.process_locks import AppStartBlocked, claim_app_instance

    # Vor dem schweren GUI-Import: Datenordner uebernehmen (ein Konflikt blockiert mit
    # Meldung, statt still eine Seite zu waehlen) und gegenseitiger Ausschluss mit der
    # Dateiendungs-Migration. ``gui_module.build_window`` bekommt dieselbe Sperre zurueck.
    try:
        claim_app_instance()
    except AppStartBlocked as blocked:
        if server is not None:
            server.stop()
        _show_start_error(str(blocked))
        return 1

    try:
        from blattwerk.gui_module import build_window
        from blattwerk.ui.window_identity import configure_windows_process_identity
    except ModuleNotFoundError as exc:
        if server is not None:
            server.stop()
        return _report_missing_package(exc)

    _run_window(build_window, configure_windows_process_identity, startup_file, server)
    return 0


def _run_window(build_window, configure_identity, startup_file: str | None, server) -> None:
    """Allein gestartet: Prozess-Identitaet, Fenster, Dateiuebergabe, Ereignisschleife.

    Prozessweites (bw-gui ``MODULE_HOST_CONTRACT.md``, Invariante 4) steht hier und nicht
    in ``gui_module``: die Windows-Prozessidentitaet vor dem ersten Fenster, der Port fuer
    "Oeffnen mit" und nach der Schleife das fruehe Beenden des Druckbrowsers (sonst erst
    bei ``atexit``).

    Args:
        build_window: ``blattwerk.gui_module.build_window``.
        configure_identity: ``configure_windows_process_identity``.
        startup_file: Beim Start zu oeffnende Datei (Kommandozeile) oder ``None``.
        server: Gestarteter ``InstanceServer`` oder ``None`` (Port nicht belegt).
    """
    from blattwerk.core.print_service import set_fallback_listener, shutdown_default_print_service

    configure_identity()
    try:
        app = build_window(startup_file=startup_file)
        app.start_external_open_listener(server)
        app.run()
    finally:
        set_fallback_listener(None)
        shutdown_default_print_service()
        if server is not None:
            server.stop()


if __name__ == "__main__":
    raise SystemExit(main())

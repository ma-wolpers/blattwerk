"""Modal selection dialog for new Blattwerk document types."""

from __future__ import annotations

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.contracts.key_spec import KeySpec
from bw_gui.runtime import WindowShortcutBinder, ui, widgets
from bw_gui.runtime.overlay_stack import OverlayCategory, register_overlay

from .local_keys import bind_actions
from ..core.material.kinds import KINDS
from ..core.document_type_registry import (
    DOCUMENT_TYPE_EXAM,
    DOCUMENT_TYPE_KURZENTWURF,
    DOCUMENT_TYPE_MARKDOWN,
    DOCUMENT_TYPE_PRESENTATION,
    DOCUMENT_TYPE_MATERIAL,
    DOCUMENT_TYPE_WORKSHEET,
    KNOWN_DOCUMENT_TYPES,
    spec_for_type,
)

_TYPE_HINTS = {
    DOCUMENT_TYPE_WORKSHEET: "Aufgaben mit Arbeitsblatt- und Lösungsfassung.",
    DOCUMENT_TYPE_PRESENTATION: "Folien mit Abschnitten und Folienumbrüchen.",
    DOCUMENT_TYPE_EXAM: "Klausur mit Punkten und Lösungen, ohne Sozialform-Symbole.",
    DOCUMENT_TYPE_KURZENTWURF: "Unterrichtsentwurf mit Phasen-DSL (`Stundenthema`, `Lerngruppe`, `start`).",
    DOCUMENT_TYPE_MATERIAL: (
        "Druckbögen zum Ausschneiden, Unterart über `art:` (" + ", ".join(kind.label for kind in KINDS) + ")."
    ),
    DOCUMENT_TYPE_MARKDOWN: "Schlichtes Markdown ohne Blattwerk-Blöcke.",
}
"""Erklärtexte im Neu-Dialog; Reihenfolge und Endungen kommen aus der Registry."""


def _initial_document_type(value: str) -> str:
    candidate = str(value or "").strip().lower()
    return candidate if candidate in KNOWN_DOCUMENT_TYPES else DOCUMENT_TYPE_WORKSHEET


def prompt_new_document_type(app, *, initial_value: str = DOCUMENT_TYPE_WORKSHEET) -> str | None:
    """Fragt den Typ des neuen Dokuments ab; die Endung folgt daraus (I1)."""
    selected_document_type = ui.StringVar(value=_initial_document_type(initial_value))
    result: dict[str, str | None] = {"value": None}

    window = ui.Toplevel(app.root)
    window.title("Neues Dokument")
    window.transient(app.root)
    window.resizable(False, False)

    try:
        window.grab_set()
    except Exception:
        pass

    register_overlay(window, OverlayCategory.MODAL_DIALOG, toplevel=window)

    container = widgets.Frame(window, padding=14)
    container.grid(row=0, column=0, sticky="nsew")
    container.columnconfigure(0, weight=1)

    widgets.Label(
        container,
        text="Was moechtest du erstellen?",
        font=("Segoe UI", 11, "bold"),
        anchor="w",
        justify="left",
    ).grid(row=0, column=0, sticky="ew")

    widgets.Label(
        container,
        text="Der Dokumenttyp steckt in der Dateiendung und bestimmt, welche Funktionen das Dokument hat.",
        anchor="w",
        justify="left",
        wraplength=360,
    ).grid(row=1, column=0, sticky="ew", pady=(6, 10))

    option_frame = widgets.Frame(container)
    option_frame.grid(row=2, column=0, sticky="ew")
    option_frame.columnconfigure(0, weight=1)

    for row, document_type in enumerate(KNOWN_DOCUMENT_TYPES):
        spec = spec_for_type(document_type)
        _build_option(
            option_frame,
            row=row,
            variable=selected_document_type,
            value=document_type,
            label=f"{spec.label} ({spec.extension})",
            hint=_TYPE_HINTS[document_type],
        )

    button_row = widgets.Frame(container)
    button_row.grid(row=3, column=0, sticky="ew", pady=(12, 0))
    button_row.columnconfigure(0, weight=1)

    def _confirm(_event=None):
        result["value"] = _initial_document_type(selected_document_type.get())
        window.destroy()

    def _cancel(_event=None):
        result["value"] = None
        window.destroy()

    widgets.Button(button_row, text="Abbrechen", command=_cancel).grid(row=0, column=1, sticky="e")
    widgets.Button(button_row, text="Weiter", style="PrimaryAction.TButton", command=_confirm).grid(
        row=0,
        column=2,
        sticky="e",
        padx=(8, 0),
    )

    bind_actions(
        WindowShortcutBinder(window),
        (
            (KeySpec.parse("Escape (tolerate: Shift)"), "cancel", _cancel),
            (KeySpec.parse("Enter (tolerate: Shift)"), "confirm", _confirm),
        ),
        text=True,
        prefix="document_type",
    )

    window.update_idletasks()
    _center_modal_on_root(window, app.root)
    window.focus_force()
    window.wait_window()
    return result["value"]


def _build_option(parent, *, row: int, variable, value: str, label: str, hint: str) -> None:
    frame = widgets.Frame(parent, padding=(0, 0, 0, 8))
    frame.grid(row=row, column=0, sticky="ew")
    frame.columnconfigure(1, weight=1)

    widgets.Radiobutton(frame, variable=variable, value=value).grid(row=0, column=0, sticky="nw", pady=(2, 0))
    widgets.Label(frame, text=label, font=("Segoe UI", 10, "bold"), anchor="w", justify="left").grid(
        row=0,
        column=1,
        sticky="ew",
    )
    widgets.Label(frame, text=hint, anchor="w", justify="left", wraplength=340).grid(
        row=1,
        column=1,
        sticky="ew",
        pady=(2, 0),
    )


def _center_modal_on_root(window, root) -> None:
    try:
        root.update_idletasks()
        window_width = max(window.winfo_width(), 420)
        window_height = max(window.winfo_height(), 220)
        x = root.winfo_rootx() + max((root.winfo_width() - window_width) // 2, 24)
        y = root.winfo_rooty() + max((root.winfo_height() - window_height) // 3, 24)
        window.geometry(f"{window_width}x{window_height}+{x}+{y}")
    except Exception:
        pass
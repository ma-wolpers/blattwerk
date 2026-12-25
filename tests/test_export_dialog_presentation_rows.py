"""Tests for the format-dependent rows in `PresentationExportDialog`.

"Editierbare Text-/Bildelemente": only visible for the PPTX format, stays
correctly positioned (not jumping to the bottom of the dialog) when the
format radio buttons are toggled back and forth, and disabled with a
hint when the experimental export isn't available.

"Folien pro Seite" (Handout): only visible for PDF; an active handout greys
out the Black-Screen radios and the -+ checkbox, which the core overrides.

Uses a real (withdrawn) Tk root -- `PresentationExportDialog.__init__`
itself calls `_show_window()` (`focus_force()`/`lift()` on a real,
non-withdrawn Toplevel), which was found to hang in this headless
environment during implementation; these tests bypass `__init__`
(`object.__new__` + manually setting the handful of attributes
`_build_ui()`/`_refresh_output_suggestion()` actually touch) and keep the
dialog's own `window` withdrawn throughout, exactly like the manual
verification run during implementation.

`winfo_manager()` (`"pack"` vs. `""`), not `winfo_ismapped()`, is the
correct visibility check here -- `winfo_ismapped()` depends on the whole
window hierarchy being mapped to the display, which a deliberately
withdrawn window never is, regardless of `pack()` state.
"""

import pytest
from bw_gui.testing.tk_root import create_tk_root

from blattwerk.ui.export_dialog import PresentationExportDialog


@pytest.fixture
def tk_root():
    root = create_tk_root()
    root.withdraw()
    yield root
    root.destroy()


def _build_dialog(tk_root, *, editable_pptx_available: bool, monkeypatch):
    from bw_gui.runtime import ui

    monkeypatch.setattr(
        "blattwerk.ui.export_dialog_presentation.is_editable_pptx_available", lambda: editable_pptx_available
    )

    dialog = object.__new__(PresentationExportDialog)
    dialog.parent = tk_root
    dialog.input_path = __import__("pathlib").Path("test.md")
    dialog.theme_key = "light"
    dialog.initial_output_dir = None
    dialog.result = None
    dialog.shortcuts_visible = False
    dialog.output_var = ui.StringVar()
    dialog.window = ui.Toplevel(tk_root)
    dialog.window.withdraw()
    dialog.window.resizable(False, False)
    dialog.window.transient(tk_root)

    dialog.format_var = ui.StringVar(value="pdf")
    dialog.black_screen_var = ui.StringVar(value="none")
    dialog.ignore_framebreaks_var = ui.BooleanVar(value=False)
    dialog.editable_pptx_var = ui.BooleanVar(value=False)
    dialog.handout_var = ui.StringVar(value="1")
    dialog._editable_pptx_available = editable_pptx_available

    dialog._build_ui()
    dialog.window.update_idletasks()
    return dialog


def test_row_hidden_by_default_for_pdf_format(tk_root, monkeypatch):
    dialog = _build_dialog(tk_root, editable_pptx_available=True, monkeypatch=monkeypatch)

    assert dialog.editable_pptx_row.winfo_manager() == ""

    dialog.window.destroy()


def test_row_visible_for_pptx_format(tk_root, monkeypatch):
    dialog = _build_dialog(tk_root, editable_pptx_available=True, monkeypatch=monkeypatch)

    dialog.format_var.set("pptx")
    dialog._refresh_output_suggestion()
    dialog.window.update_idletasks()

    assert dialog.editable_pptx_row.winfo_manager() == "pack"

    dialog.window.destroy()


def test_row_stays_visible_after_toggling_formats_back_and_forth(tk_root, monkeypatch):
    # Regression: pack_forget() followed by a bare pack() re-appends a
    # widget at the END of the current pack order instead of restoring
    # its original slot -- without the `before=` anchor, this row would
    # visibly jump below the output/action rows after the first toggle.
    dialog = _build_dialog(tk_root, editable_pptx_available=True, monkeypatch=monkeypatch)

    for fmt in ["pdf", "pptx", "html", "pdf", "pptx"]:
        dialog.format_var.set(fmt)
        dialog._refresh_output_suggestion()
        dialog.window.update_idletasks()

    assert dialog.editable_pptx_row.winfo_manager() == "pack"

    dialog.window.destroy()


def test_checkbutton_disabled_with_hint_when_export_unavailable(tk_root, monkeypatch):
    dialog = _build_dialog(tk_root, editable_pptx_available=False, monkeypatch=monkeypatch)

    assert str(dialog.editable_pptx_checkbutton["state"]) == "disabled"
    assert dialog.editable_pptx_hint_label.winfo_manager() == "pack"

    dialog.window.destroy()


def test_checkbutton_enabled_without_hint_when_export_available(tk_root, monkeypatch):
    dialog = _build_dialog(tk_root, editable_pptx_available=True, monkeypatch=monkeypatch)

    assert str(dialog.editable_pptx_checkbutton["state"]) == "normal"
    assert dialog.editable_pptx_hint_label.winfo_manager() == ""

    dialog.window.destroy()


def _set_format(dialog, fmt):
    dialog.format_var.set(fmt)
    dialog._refresh_output_suggestion()
    dialog.window.update_idletasks()


def _locked_states(dialog):
    return {str(widget["state"]) for widget in dialog._handout_locked_widgets}


def test_handout_row_only_visible_for_pdf(tk_root, monkeypatch):
    dialog = _build_dialog(tk_root, editable_pptx_available=True, monkeypatch=monkeypatch)

    assert dialog.handout_row.winfo_manager() == "pack"
    for fmt in ["pptx", "png", "html"]:
        _set_format(dialog, fmt)
        assert dialog.handout_row.winfo_manager() == ""
    _set_format(dialog, "pdf")
    assert dialog.handout_row.winfo_manager() == "pack"

    dialog.window.destroy()


def test_active_handout_greys_out_only_black_screen(tk_root, monkeypatch):
    dialog = _build_dialog(tk_root, editable_pptx_available=True, monkeypatch=monkeypatch)
    assert _locked_states(dialog) == {"normal"}
    assert len(dialog._handout_locked_widgets) == 4  # nur die Black-Screen-Radios, nicht -+
    off_hint = str(dialog.handout_hint_label["text"])

    dialog.handout_var.set("4")
    dialog._sync_handout_row()

    assert _locked_states(dialog) == {"disabled"}
    assert str(dialog.handout_hint_label["text"]) != off_hint
    assert "A4 quer" in str(dialog.handout_hint_label["text"])

    # Format ohne Handout: Optionen wieder frei, auch wenn die Stufe stehen bleibt.
    _set_format(dialog, "pptx")
    assert _locked_states(dialog) == {"normal"}

    dialog.window.destroy()


def test_confirm_reports_handout_only_for_pdf(tk_root, monkeypatch):
    dialog = _build_dialog(tk_root, editable_pptx_available=True, monkeypatch=monkeypatch)
    dialog.output_var.set("C:/tmp/praesentation.pdf")
    dialog.handout_var.set("6")
    assert dialog._selected_handout() == 6

    _set_format(dialog, "pptx")
    assert dialog._selected_handout() == 1

    dialog.window.destroy()

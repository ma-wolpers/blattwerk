"""Blattwerk-specific theme configuration.

Delegates to bw_gui.theming for the canonical theme registry, color math, the
shared ttk baseline and the window theme (background + title bar). Only Blattwerk's
canvas helpers live here.

``THEME_ORDER``, ``apply_window_theme``, ``get_theme`` and ``normalize_theme_key`` are
bw-gui's, re-exported so the callers keep one theme module. ``get_theme`` comes from
bw-gui's private path, which bw-gui allows for exactly this layer (``bw_gui.theming``
module docstring).
"""

from __future__ import annotations

from bw_gui.runtime import ui
from bw_gui.theming import THEME_ORDER, apply_window_theme, normalize_theme_key
from bw_gui.theming import configure_ttk_theme as _configure_base
from bw_gui.theming._theme_manager import get_theme, is_dark_color

__all__ = [
    "DEFAULT_THEME",
    "THEME_ORDER",
    "apply_window_theme",
    "configure_ttk_theme",
    "get_theme",
    "is_dark_theme",
    "normalize_theme_key",
    "style_canvas",
    "style_preview_placeholder",
]

DEFAULT_THEME = "slate_indigo"


def is_dark_theme(theme_key: str | None = None) -> bool:
    """Return True if the background of *theme_key* is perceptually dark.

    Used by the editor to decide whether to load a dark or light syntax
    highlighting preset.
    """
    return is_dark_color(get_theme(theme_key)["bg_main"])


def configure_ttk_theme(root: ui.Misc, theme_key: str | None = None) -> None:
    """Apply bw-gui's ttk theme; Blattwerk adds no styles of its own.

    Every style comes from ``bw_gui.theming.configure_ttk_theme``, standalone too
    (bw-gui ``THEME_CONTRACT.md``, "Style ownership"; guarded by
    ``tests/test_style_ownership.py``). Until 2026-12-25 Blattwerk overrode
    ``TLabelframe``, ``TSeparator``, ``TRadiobutton``, ``TEntry`` (read-only like
    editable) and ``TCombobox`` (incl. its list colours); bw-gui themes all of them,
    the combobox list through the option database of every ``Listbox``. Kept as a
    function so the callers keep one theme entry point.

    Args:
        root:      Any Tk widget; passed to bw_gui.
        theme_key: Active theme key, falls back to bw_gui's DEFAULT_THEME.
    """
    _configure_base(root, theme_key)


def style_canvas(canvas: ui.Canvas, theme_key: str | None = None) -> None:
    """Set the preview canvas background to ``bg_main`` with no highlight border.

    Uses ``bg_main`` (not ``bg_surface``) so the canvas blends into the main
    panel rather than appearing raised.  The ``highlightthickness=0`` removes
    the default focus border, which would create a visible outline around the
    preview area.

    For generic non-preview canvases use ``bw_gui.theming.theme_canvas()``
    instead, which uses ``bg_surface`` and a 1-pixel border.
    """
    theme = get_theme(theme_key)
    canvas.configure(background=theme["bg_main"], highlightthickness=0)


def style_preview_placeholder(
    canvas: ui.Canvas,
    text_item_id: int,
    theme_key: str | None = None,
) -> None:
    """Update the fill color of a placeholder text canvas item to ``fg_muted``.

    Called when a preview canvas has no content yet; the placeholder text
    should read as secondary/muted against the ``bg_main`` canvas background.

    Args:
        canvas:       The canvas widget containing the placeholder text item.
        text_item_id: Canvas item ID returned by ``canvas.create_text()``.
        theme_key:    Active theme key.
    """
    theme = get_theme(theme_key)
    canvas.itemconfig(text_item_id, fill=theme["fg_muted"])

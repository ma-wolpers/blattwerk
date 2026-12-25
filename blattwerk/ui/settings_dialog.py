"""Tabbed settings dialog wired to the shared bw_gui settings renderer."""

from __future__ import annotations

from ..storage.user_preferences_adapter import get_tab_specs, normalize_user_preferences

from bw_gui.dialogs import (
    TEXT_FONT_FAMILY_KEY,
    TEXT_FONT_SIZE_KEY,
    SettingsDialogSpec,
    SettingsFieldSpec,
    SettingsSectionSpec,
    TabbedSettingsDialog,
)
from bw_gui.runtime import ui, widgets

WINDOW_WIDE_PREFERENCE_KEYS = frozenset({
    "default_theme_key",
    "ui_scale_percent",
    "ui_density",
    TEXT_FONT_FAMILY_KEY,
    TEXT_FONT_SIZE_KEY,
    "remember_window_geometry",
})
"""Preferences that act on the whole window: theme, Tk scaling, base ttk paddings, the shared
text font, the window geometry. Embedded in a bw-gui ``ModuleHost`` the hub decides them
(bw-gui ``MODULE_HOST_CONTRACT.md``, invariant 5), so the dialog leaves them out."""


def _resolve_field_type(raw_type: object) -> str:
    """Normalize local preference types to shared settings field types."""

    text = str(raw_type or "string").strip().lower()
    if text == "str":
        return "string"
    if text in {"string", "bool", "int", "float", "enum"}:
        return text
    return "string"


def _build_dialog_spec(hidden_keys: frozenset[str] = frozenset()) -> SettingsDialogSpec:
    """Build shared dialog spec from Blattwerk preference tab metadata.

    Args:
        hidden_keys: Preferences left out; a tab without any remaining field is left out too.
    """

    sections: list[SettingsSectionSpec] = []
    for tab_key, tab_label, tab_items in get_tab_specs():
        fields: list[SettingsFieldSpec] = []
        for pref_key, spec in tab_items:
            if pref_key in hidden_keys:
                continue
            field_type = _resolve_field_type(spec.get("type"))
            enum_values = tuple(str(value) for value in list(spec.get("values", []))) if field_type == "enum" else tuple()
            hint_parts: list[str] = []
            if field_type == "int":
                hint_parts.append("Ganzzahl")
            if field_type == "float":
                hint_parts.append("Dezimalzahl")
            if spec.get("min") is not None or spec.get("max") is not None:
                hint_parts.append(f"min={spec.get('min')} max={spec.get('max')}")
            if spec.get("hint"):
                hint_parts.append(str(spec["hint"]))

            fields.append(
                SettingsFieldSpec(
                    key=pref_key,
                    label=str(spec.get("label", pref_key)),
                    field_type=field_type,
                    default=spec.get("default", ""),
                    enum_values=enum_values,
                    enum_labels=tuple(str(label) for label in spec.get("enum_labels", ())) if field_type == "enum" else (),
                    enum_hints=tuple(str(hint) for hint in spec.get("enum_hints", ())) if field_type == "enum" else (),
                    min_value=spec.get("min"),
                    max_value=spec.get("max"),
                    hint=" | ".join(hint_parts),
                    live_apply=bool(spec.get("live_apply", False)),
                )
            )

        if not fields:
            continue
        sections.append(
            SettingsSectionSpec(
                key=tab_key,
                label=tab_label,
                fields=tuple(fields),
            )
        )

    return SettingsDialogSpec(sections=tuple(sections))


class _BlattwerkTabbedSettingsDialog(TabbedSettingsDialog):
    """Shared dialog wrapper with Blattwerk-specific reset buttons.

    Apply, Save and Cancel are bw-gui's own: Cancel discards staged fields and
    keeps live-applied ones, reporting them through ``on_commit``
    (bw-gui ``docs/TOGGLE_CONTRACT.md``).
    """

    def _build_buttons(self, root) -> None:
        buttons = widgets.Frame(root)
        buttons.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        buttons.columnconfigure(0, weight=1)

        widgets.Button(buttons, text="Tab-Standard", style="Dialog.TButton", command=self._reset_active_section_defaults).grid(row=0, column=0, sticky="w")
        widgets.Button(buttons, text="Alle Standard", style="Dialog.TButton", command=self._reset_all_defaults).grid(row=0, column=1, sticky="w", padx=(8, 0))
        widgets.Button(buttons, text="Abbrechen", style="Dialog.TButton", command=self._on_cancel).grid(row=0, column=2, sticky="e")
        widgets.Button(buttons, text="Anwenden", style="Dialog.TButton", command=self._on_apply).grid(row=0, column=3, sticky="e", padx=(8, 0))
        widgets.Button(buttons, text="Speichern", style="Dialog.Action.Primary.TButton", command=self._on_save).grid(
            row=0,
            column=4,
            sticky="e",
            padx=(8, 0),
        )

    def _reset_active_section_defaults(self) -> None:
        defaults = normalize_user_preferences({})
        active_section = next((item for item in self.spec.sections if item.key == self._active_section_key), None)
        if active_section is None:
            return

        for field in active_section.fields:
            var = self._field_vars.get(field.key)
            if var is None:
                continue
            value = defaults.get(field.key, field.default)
            if isinstance(var, ui.BooleanVar):
                var.set(bool(value))
            else:
                var.set(str(value))

    def _reset_all_defaults(self) -> None:
        defaults = normalize_user_preferences({})
        for key, var in self._field_vars.items():
            value = defaults.get(key, "")
            if isinstance(var, ui.BooleanVar):
                var.set(bool(value))
            else:
                var.set(str(value))


class SettingsDialog:
    """Compatibility wrapper preserving existing Blattwerk settings callsite API."""

    def __init__(
        self,
        parent,
        *,
        theme_key: str,
        preferences: dict[str, object],
        initial_tab: str | None = None,
        on_live_apply=None,
        on_commit=None,
        hidden_keys: frozenset[str] = frozenset(),
    ):
        """Open the dialog (modal) and keep its result.

        Args:
            parent: Owner window.
            theme_key: Theme of the dialog.
            preferences: Current preferences (normalized here).
            initial_tab: Tab shown first.
            on_live_apply: Called with the values while the user changes a live field.
            on_commit: Called with the values on Apply/Save (and Cancel after a live change).
            hidden_keys: Preferences without a field (``WINDOW_WIDE_PREFERENCE_KEYS`` when
                embedded). The callbacks still get them, with their current values, so a
                hidden preference is never reset to its default.
        """
        normalized_preferences = normalize_user_preferences(preferences)
        kept = {key: normalized_preferences[key] for key in hidden_keys if key in normalized_preferences}

        def with_kept(callback):
            return None if callback is None else (lambda values: callback({**kept, **values}))

        dialog = _BlattwerkTabbedSettingsDialog(
            parent,
            title="Einstellungen",
            theme_key=theme_key,
            spec=_build_dialog_spec(hidden_keys),
            initial_values=normalized_preferences,
            initial_section=initial_tab,
            on_live_apply=with_kept(on_live_apply),
            on_commit=with_kept(on_commit),
        )
        self.parent = parent
        self.result = dialog.result


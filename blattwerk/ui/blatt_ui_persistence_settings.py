"""Einstellungen: Einstellungsdialog, Nutzerpraeferenzen live anwenden, UI-Einstellungen
laden und speichern, lokale Systemeinstellungen.
"""

from __future__ import annotations


from bw_gui.runtime import BwBaseWindow, widgets
from bw_gui.files import apply_export_settings
from .blatt_ui_editor_panels import (
    EDITOR_PANELS_SETTINGS_KEY,
    normalize_editor_panels_collapsed,
)
from .dialog_services import messagebox
from .ui_theme import normalize_theme_key
from ..storage.local_config_store import (
    load_system_settings,
    load_ui_settings,
    load_user_preferences,
    migrate_legacy_config,
    save_system_settings,
    save_ui_settings,
    save_user_preferences,
)
from ..storage.local_config_file import take_config_notices
from ..storage.system_settings_adapter import normalize_system_settings_payload
from ..storage.user_preferences_adapter import normalize_user_preferences
from ..storage.history_paths_adapter import normalize_recent_entries
from ..styles.ui_profile_adapter import (
    normalize_design_profiles_for_persistence,
    resolve_persisted_design_profiles,
)
from ..styles.worksheet_design import COLOR_PROFILE_ORDER
from .design_defaults import design_preference_keys, design_vars_document_type, stored_design, writes_general_design
from .settings_dialog import WINDOW_WIDE_PREFERENCE_KEYS, SettingsDialog


class BlattwerkAppPersistenceSettingsMixin:
    """Laedt, speichert und wendet Nutzer- und UI-Einstellungen an."""


    def _open_local_settings_dialog(self, initial_tab: str | None = None):
            """Öffnet den zentralen tab-basierten Einstellungsdialog."""
            current = self._build_current_user_preferences_payload()

            dialog = SettingsDialog(
                self.root,
                theme_key=self.theme_var.get(),
                preferences=current,
                initial_tab=initial_tab,
                on_live_apply=self._apply_user_preferences_live,
                on_commit=self._commit_user_preferences,
                hidden_keys=WINDOW_WIDE_PREFERENCE_KEYS if self.is_embedded else frozenset(),
            )


    def _build_current_user_preferences_payload(self) -> dict[str, object]:
            payload = normalize_user_preferences(getattr(self, "user_preferences", {}))
            payload["max_recent_files"] = int(str(getattr(self, "max_recent_files", payload.get("max_recent_files", 5))))
            payload["default_theme_key"] = self._theme_to_store(payload.get("default_theme_key"))
            payload["default_contrast_profile"] = self.preview_contrast_var.get()
            # Die Regler zeigen die Gestaltung ihrer Gruppe (allgemein/Klausur); nur die gehört
            # in deren Schlüssel, die andere Gruppe behält ihren gespeicherten Wert.
            vars_type = design_vars_document_type(self)
            if not writes_general_design(vars_type):
                payload["default_color_profile"], payload["default_tint"] = stored_design(None, payload, self.ui_settings)
            color_key, tint_key = design_preference_keys(vars_type)
            payload[color_key] = self.design_color_profile_var.get()
            payload[tint_key] = bool(self.design_tint_var.get())
            payload["default_font_profile"] = self.design_font_profile_var.get()
            payload["default_font_size_profile"] = self.design_font_size_profile_var.get()
            payload["startup_fit_mode"] = self.preview_fit_mode_var.get()
            payload["startup_layout_mode"] = self.preview_layout_mode_var.get()
            payload["startup_editor_view_mode"] = self.editor_view_mode_var.get()
            payload["diagnostics_debounce_ms"] = int(str(getattr(self, "_editor_diagnostics_delay_ms", payload.get("diagnostics_debounce_ms", 350))))
            payload["outline_debounce_ms"] = int(str(getattr(self, "_editor_outline_delay_ms", payload.get("outline_debounce_ms", 220))))
            payload["preview_auto_refresh_on_edit_idle_enabled"] = bool(
                getattr(
                    self,
                    "_preview_auto_refresh_on_edit_idle_enabled",
                    payload.get("preview_auto_refresh_on_edit_idle_enabled", False),
                )
            )
            payload["preview_auto_refresh_on_edit_idle_delay_ms"] = int(
                str(
                    getattr(
                        self,
                        "_preview_auto_refresh_on_edit_idle_delay_ms",
                        payload.get("preview_auto_refresh_on_edit_idle_delay_ms", 1200),
                    )
                )
            )
            return normalize_user_preferences(payload)


    def _apply_user_preferences_live(self, preferences: dict[str, object]):
            normalized = normalize_user_preferences(preferences)
            self.user_preferences = dict(normalized)
            if not self.is_embedded:  # embedded the hub owns the window theme (bw-gui invariant 5)
                self.theme_var.set(normalized["default_theme_key"])
                # This path changes the theme independently of apply_theme(), so it must
                # sync the shell itself (shell theme storage + menu-bar radio refresh +
                # window chrome) — otherwise self.theme_key silently drifts from theme_var.
                BwBaseWindow.apply_theme(self, self.theme_var.get())
            color_key, tint_key = design_preference_keys(design_vars_document_type(self))
            self.design_color_profile_var.set(normalized[color_key])
            self.design_tint_var.set(bool(normalized[tint_key]))
            self.design_font_profile_var.set(normalized["default_font_profile"])
            self.design_font_size_profile_var.set(normalized["default_font_size_profile"])
            self.preview_contrast_var.set(normalized["default_contrast_profile"])
            self._apply_presentation_preview_defaults(normalized)
            self._apply_editor_font(normalized)
            apply_export_settings(normalized)
            self._responsive_controls_wrap_enabled = bool(normalized.get("responsive_controls_wrap", True))
            self._reduce_motion = bool(normalized.get("reduce_motion", False))
            self._ui_density = str(normalized.get("ui_density", "comfort") or "comfort")

            self._editor_diagnostics_delay_ms = int(str(normalized["diagnostics_debounce_ms"]))
            self._editor_outline_delay_ms = int(str(normalized["outline_debounce_ms"]))
            self._preview_auto_refresh_on_edit_idle_enabled = bool(
                normalized.get("preview_auto_refresh_on_edit_idle_enabled", False)
            )
            self._preview_auto_refresh_on_edit_idle_delay_ms = int(
                str(normalized.get("preview_auto_refresh_on_edit_idle_delay_ms", 1200))
            )
            if not self._preview_auto_refresh_on_edit_idle_enabled and hasattr(
                self, "_cancel_editor_auto_preview_refresh"
            ):
                self._cancel_editor_auto_preview_refresh()

            editor_mode = str(normalized["startup_editor_view_mode"])
            fit_mode = str(normalized["startup_fit_mode"])
            layout_mode = str(normalized["startup_layout_mode"])

            self.editor_view_mode_var.set(editor_mode)
            self.preview_fit_mode_var.set(fit_mode)
            self.preview_layout_mode_var.set(layout_mode)

            if getattr(self, "editor_preview_paned", None) is not None:
                self._set_editor_view_mode(editor_mode)
            if getattr(self, "preview_canvas", None) is not None:
                self.set_view_fit_mode(fit_mode)
                self.set_preview_layout_mode(layout_mode)

            if not self.is_embedded:
                self._apply_window_wide_preferences(normalized)

            self._sync_font_profile_combo()
            self._sync_font_size_profile_combo()
            self._apply_theme(redraw_preview=True)
            if hasattr(self, "_reflow_responsive_sections"):
                self.root.after_idle(self._reflow_responsive_sections)
            if hasattr(self, "_hide_swatch_tooltip") and not bool(normalized.get("tooltips_enabled", True)):
                self._hide_swatch_tooltip()
            if getattr(self, "root", None) is not None:
                self._refresh_custom_menu_model()


    def _apply_presentation_preview_defaults(self, normalized: dict[str, object]) -> None:
            """Set the presentation preview options from the user preferences.

            Black-Screen starts at `default_black_screen_presentation` (default
            ``both``: black slides before and after the deck). The preview variable
            also seeds the presentation export dialog, so preview and export start
            from the same choice. The core build functions keep ``none`` as their
            own default; only the GUI applies this preference.

            Args:
                normalized: Output of `normalize_user_preferences`.
            """
            self.preview_black_screen_var.set(str(normalized["default_black_screen_presentation"]))

    def _apply_editor_font(self, normalized: dict[str, object]) -> None:
            """Set the font of the Schreibbereich from the user preferences, live.

            The editor is a classic ``Text`` without its own font, so it uses
            bw-gui's shared text font (``BwTextFont``, default Consolas 10 pt).
            ``apply_text_font_settings`` reconfigures that named font; Tk redraws
            every field using it at once, so start, the settings dialog's live
            apply and its commit (also the one Cancel sends after a live change,
            bw-gui ``TOGGLE_CONTRACT.md``) need no widget access here. Blattwerk's
            other text fields without an own font follow the same choice on
            purpose (one text font per app). Embedded in a ``ModuleHost`` the font
            belongs to the whole window and nothing is applied.

            Args:
                normalized: Output of `normalize_user_preferences`; reads the
                    bw-gui keys ``text_font_family`` and ``text_font_size``.
            """
            if getattr(self, "root", None) is None:
                return
            self.apply_text_font_settings(normalized)  # embedded a no-op: the window's font (bw-gui invariant 5)

    def _theme_to_store(self, stored: object) -> str:
            """The theme to store as Blattwerk's own.

            Standalone the window's theme. Embedded in a ``ModuleHost`` the hub owns the
            window theme (bw-gui ``MODULE_HOST_CONTRACT.md``, invariant 5), so the stored
            value is kept unchanged and Blattwerk started alone still finds its own.

            Args:
                stored: The value currently stored (``ui_settings["theme"]`` or the
                    preference ``default_theme_key``).
            """
            return normalize_theme_key(stored if self.is_embedded else self.theme_var.get())

    def _apply_window_wide_preferences(self, normalized: dict[str, object]) -> None:
            """Apply UI scaling and density; standalone only.

            Both act on the whole Tk interpreter (``tk scaling``, padding of the base ttk
            styles), so embedded in a ``ModuleHost`` they would change every module; there
            the hub decides them (bw-gui invariant 5) and the settings dialog hides them.

            Args:
                normalized: Output of `normalize_user_preferences`.
            """
            ui_scale_percent = int(str(normalized.get("ui_scale_percent", 100)))
            try:
                base_scaling = float(getattr(self, "_default_tk_scaling", 1.0) or 1.0)
                self.root.tk.call("tk", "scaling", max(0.7, base_scaling * (ui_scale_percent / 100.0)))
            except Exception:
                pass
            # BAUSTELLE(darstellung-einstellungen): Blattwerks eigene Dichte setzt bw-gui-Stile
            # (TButton, TRadiobutton, TCheckbutton) und übersteuert im Alleinbetrieb bw-guis
            # kompakte Knöpfe. Entfällt mit dem Plan "gleiche Darstellungs-Einstellungen in allen
            # Programmen" (Dichte aus bw-gui); bis dahin bleibt die Einstellung (Feature nicht still streichen).
            try:
                style = widgets.Style(self.root)
                compact = self._ui_density == "compact"
                style.configure("TButton", padding=(8, 3) if compact else (12, 6))
                option_padding = (2, 1) if compact else (6, 2)
                style.configure("TRadiobutton", padding=option_padding)
                style.configure("TCheckbutton", padding=option_padding)
            except Exception:
                pass

    def _commit_user_preferences(self, preferences: dict[str, object]):
            normalized = normalize_user_preferences(preferences)

            self._apply_local_system_settings(
                max_recent_files=int(str(normalized["max_recent_files"])),
            )
            self._apply_user_preferences_live(normalized)

            self.user_preferences = normalized
            save_user_preferences(self.user_preferences)
            self._save_ui_settings()


    def _maybe_apply_startup_file_preference(self):
            """Öffnet beim Start die übergebene Datei, sonst optional die zuletzt verwendete.

            Eine explizit übergebene Datei (Kommandozeile, "Öffnen mit") hat Vorrang vor
            ``start_with_last_file``: wer eine Datei öffnet, will genau diese sehen.
            """
            if getattr(self, "_startup_file", None):
                # Not opened here: opening renders a preview, and a start that is still inside
                # its constructor cannot yet accept files handed over by parallel starts
                # ("Öffnen mit" on several files at once). The first poll of
                # ``start_external_open_listener`` opens it once the event loop runs.
                return
            preferences = normalize_user_preferences(getattr(self, "user_preferences", {}))
            if not bool(preferences.get("start_with_last_file", False)):
                return
            if not getattr(self, "recent_files", []):
                return
            self._open_recent_file(self.recent_files[0])


    def _apply_local_system_settings(self, *, max_recent_files: int):
            """Übernimmt neue lokale Systemsettings und persistiert sie konsistent."""
            normalized_recent = normalize_recent_entries(
                list(getattr(self, "recent_files", [])),
                max_recent_files,
            )

            self.max_recent_files = max_recent_files
            self.recent_files = normalized_recent
            self._save_recent_files()
            self._refresh_recent_menu()

            saved = save_system_settings(
                max_recent_files=max_recent_files,
            )
            self.system_settings = dict(saved.get("system", {}))


    def _load_ui_settings(self):
            """Lädt persistierte UI-Einstellungen (z. B. Theme)."""

            migrate_legacy_config(delete_legacy_files=True)

            system_settings = normalize_system_settings_payload(load_system_settings())
            self.system_settings = system_settings
            self.max_recent_files = int(system_settings["max_recent_files"])
            self.ui_settings = load_ui_settings()

            saved_theme = normalize_theme_key(self.ui_settings.get("theme"))
            self.theme_var.set(self.theme_key if self.is_embedded else saved_theme)
            resolved_profiles = resolve_persisted_design_profiles(
                self.ui_settings,
                color_profile_order=COLOR_PROFILE_ORDER,
            )
            # Die Vorschau-Optionsleiste startet immer eingeklappt; ein frueher
            # gespeicherter Zustand (`preview_controls_collapsed`) wird ignoriert.
            self.preview_controls_collapsed_var.set(True)
            self.preview_contrast_var.set(resolved_profiles["worksheet_contrast"])
            self.design_color_profile_var.set(resolved_profiles["worksheet_color_profile"])
            self.design_tint_var.set(resolved_profiles["worksheet_tint"])
            self.design_font_profile_var.set(resolved_profiles["worksheet_font_profile"])
            self.design_font_size_profile_var.set(resolved_profiles["worksheet_font_size_profile"])

            loaded_preferences = load_user_preferences()
            self.user_preferences = normalize_user_preferences(loaded_preferences)
            self._restore_window_geometry_if_enabled(self.user_preferences)
            self._apply_user_preferences_live(self.user_preferences)


    def _show_local_config_notices(self):
            """Zeigt beim Start einmal, was mit der Einstellungsdatei passiert ist.

            Hinweise entstehen, wenn die Datei kaputt war (beiseitegelegt) oder sich nicht
            lesen ließ (bleibt unverändert, wird nicht ersetzt), siehe
            ``storage.local_config_file``. Ohne Hinweis passiert nichts.
            """
            notices = take_config_notices()
            if notices:
                messagebox.showwarning("Einstellungen", "\n\n".join(notices))


    def _save_ui_settings(self):
            """Speichert aktuelle UI-Einstellungen."""

            self.ui_settings["theme"] = self._theme_to_store(self.ui_settings.get("theme"))
            # Veralteten Schluessel nicht mehr schreiben und aus alten Dateien entfernen.
            self.ui_settings.pop("preview_controls_collapsed", None)
            # Kanonisches Schema auch für alte/kaputte Werte (siehe blatt_ui_editor_panels).
            self.ui_settings[EDITOR_PANELS_SETTINGS_KEY] = normalize_editor_panels_collapsed(
                self.ui_settings.get(EDITOR_PANELS_SETTINGS_KEY)
            )
            # Klausur-Reglerstellungen schreiben die allgemeine Gestaltung nicht fort.
            general_color, general_tint = (
                (self.design_color_profile_var.get(), self.design_tint_var.get())
                if writes_general_design(design_vars_document_type(self))
                else stored_design(None, {}, self.ui_settings)
            )
            self.ui_settings.update(
                normalize_design_profiles_for_persistence(
                    worksheet_contrast=self.preview_contrast_var.get(),
                    worksheet_color_profile=general_color,
                    worksheet_tint=general_tint,
                    worksheet_font_profile=self.design_font_profile_var.get(),
                    worksheet_font_size_profile=self.design_font_size_profile_var.get(),
                )
            )

            preferences = normalize_user_preferences(getattr(self, "user_preferences", {}))
            if bool(preferences.get("remember_window_geometry", False)):
                geometry = self.window_geometry()  # None embedded: the host owns the window
                if geometry is not None:
                    self.ui_settings["window_geometry"] = geometry
            else:
                self.ui_settings.pop("window_geometry", None)

            save_ui_settings(self.ui_settings)

            merged_preferences = self._build_current_user_preferences_payload()
            self.user_preferences = normalize_user_preferences(
                {
                    **getattr(self, "user_preferences", {}),
                    **merged_preferences,
                }
            )
            save_user_preferences(self.user_preferences)

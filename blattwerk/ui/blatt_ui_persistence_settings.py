"""Einstellungen: Einstellungsdialog, Nutzerpraeferenzen live anwenden, UI-Einstellungen
laden und speichern, lokale Systemeinstellungen.
"""

from __future__ import annotations


from bw_gui.dialogs import THEME_KEY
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
from .settings_dialog import SettingsDialog


class BlattwerkAppPersistenceSettingsMixin:
    """Laedt, speichert und wendet Nutzer- und UI-Einstellungen an."""


    def _open_local_settings_dialog(self, initial_tab: str | None = None):
            """Öffnet den zentralen tab-basierten Einstellungsdialog."""
            current = self._build_current_user_preferences_payload()

            SettingsDialog(
                self.root,
                theme_key=self.theme_var.get(),
                preferences=current,
                initial_tab=initial_tab,
                on_live_apply=self._apply_user_preferences_live,
                on_commit=self._commit_user_preferences,
                embedded=self.is_embedded,
            )


    def _build_current_user_preferences_payload(self) -> dict[str, object]:
            payload = normalize_user_preferences(getattr(self, "user_preferences", {}))
            payload["max_recent_files"] = int(str(getattr(self, "max_recent_files", payload.get("max_recent_files", 5))))
            payload[THEME_KEY] = self._theme_to_store(payload.get(THEME_KEY))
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
            # Abschnitt "Darstellung" (bw-gui): Farbstärke, Textschrift, Bewegung, dann das Theme über
            # apply_theme wie im Ansicht-Menü; eingebettet wirkungslos (der Host entscheidet, bw-gui
            # Invariante 5). Vor dem Übernehmen der Werte: apply_theme speichert dabei
            # (_on_theme_changed), und solange user_preferences den gespeicherten Stand hat, landet nur
            # das Theme in der Datei, keine erst vorgemerkten Felder des offenen Dialogs.
            self.apply_appearance_settings(normalized)
            self.user_preferences = dict(normalized)
            color_key, tint_key = design_preference_keys(design_vars_document_type(self))
            self.design_color_profile_var.set(normalized[color_key])
            self.design_tint_var.set(bool(normalized[tint_key]))
            self.design_font_profile_var.set(normalized["default_font_profile"])
            self.design_font_size_profile_var.set(normalized["default_font_size_profile"])
            self.preview_contrast_var.set(normalized["default_contrast_profile"])
            self._apply_presentation_preview_defaults(normalized)
            apply_export_settings(normalized)
            self._responsive_controls_wrap_enabled = bool(normalized.get("responsive_controls_wrap", True))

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

            self._sync_font_profile_combo()
            self._sync_font_size_profile_combo()
            self._apply_theme(redraw_preview=True)
            if hasattr(self, "_reflow_responsive_sections"):
                self.root.after_idle(self._reflow_responsive_sections)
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

    def _theme_to_store(self, stored: object) -> str:
            """The theme to store as Blattwerk's own.

            Standalone the window's theme. Embedded in a ``ModuleHost`` the hub owns the
            window theme (bw-gui ``MODULE_HOST_CONTRACT.md``, invariant 5), so the stored
            value is kept unchanged and Blattwerk started alone still finds its own.

            Args:
                stored: The value currently stored (the preference ``theme``; until
                    2026-12-27 also ``ui_settings["theme"]``, now dropped on save).
            """
            return normalize_theme_key(stored if self.is_embedded else self.theme_var.get())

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

            # The window already shows the stored theme (BwBaseWindow(theme_key=...) in blatt_ui_base);
            # embedded the host's.
            self.theme_var.set(self.theme_key)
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
            self._restore_window_geometry()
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

            # Veraltete Schluessel nicht mehr schreiben und aus alten Dateien entfernen. Das Theme
            # steht seit 2026-12-27 nur noch in den Nutzereinstellungen ("theme").
            self.ui_settings.pop("preview_controls_collapsed", None)
            self.ui_settings.pop("theme", None)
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

            self._flush_window_geometry()  # bw-gui: aktuelle Größe merken bzw. vergessen (Einstellung aus)
            save_ui_settings(self.ui_settings)

            merged_preferences = self._build_current_user_preferences_payload()
            self.user_preferences = normalize_user_preferences(
                {
                    **getattr(self, "user_preferences", {}),
                    **merged_preferences,
                }
            )
            save_user_preferences(self.user_preferences)

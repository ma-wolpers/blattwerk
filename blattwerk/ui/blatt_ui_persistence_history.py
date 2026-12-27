"""Verlauf und Fensterzustand: zuletzt geoeffnete Dateien, letzte Dialogordner und
Fenstergeometrie.
"""

from __future__ import annotations

from bw_gui.dialogs import REMEMBER_WINDOW_GEOMETRY_KEY, normalize_appearance_settings
from bw_gui.files import query as file_query

from pathlib import Path
from ..storage.local_config_store import (
    add_recent_file,
    load_recent_files,
    remove_recent_file,
    save_recent_files,
    save_ui_settings,
)
from ..storage.user_preferences_adapter import normalize_user_preferences
from ..storage.history_paths_adapter import (
    normalize_recent_entries,
    normalize_recent_path,
)

WINDOW_GEOMETRY_KEY = "window_geometry"
"""Gemerkte Fenstergröße in den UI-Einstellungen (Inhalt bestimmt bw-gui ``WindowGeometryMemory``)."""


class BlattwerkAppPersistenceHistoryMixin:
    """Persistiert Verlauf, Dialogordner und Fenstergeometrie."""


    def _load_recent_files(self):
            """Lädt die Liste zuletzt geöffneter Markdown-Dateien."""
            loaded_entries = load_recent_files()
            normalized_entries = normalize_recent_entries(loaded_entries, self.max_recent_files)
            self.recent_files = normalized_entries
            if normalized_entries != loaded_entries:
                self._save_recent_files()


    def _save_recent_files(self):
            """Speichert die Liste zuletzt geöffneter Dateien."""
            saved = save_recent_files(self.recent_files)
            self.recent_files = list(saved.get("recent_files", self.recent_files))


    def _refresh_recent_menu(self):
            """Aktualisiert Menüeinträge der zuletzt geöffneten Dateien."""

            if hasattr(self, "_refresh_custom_menu_model"):
                self._refresh_custom_menu_model()

            if self.recent_menu is None:
                return

            self.recent_menu.delete(0, "end")

            if not self.recent_files:
                self.recent_menu.add_command(label="(leer)", state="disabled")
                return

            for file_path in self.recent_files:
                self.recent_menu.add_command(
                    label=file_path,
                    command=lambda p=file_path: self._open_recent_file(p),
                )


    def _add_recent_file(self, path: Path):
            """Fügt eine Datei zur Verlaufsliste hinzu (max. 5, ohne Duplikat)."""
            history_entry = normalize_recent_path(path)
            self.recent_files = add_recent_file(self.recent_files, history_entry, self.max_recent_files)
            self._save_recent_files()
            self._refresh_recent_menu()


    def _remove_recent_file(self, path_text: str):
            """Entfernt eine Datei aus der Verlaufsliste."""
            self.recent_files = remove_recent_file(self.recent_files, path_text)
            self._save_recent_files()
            self._refresh_recent_menu()


    def _get_initial_dialog_dir(self, purpose: str):
            """Get initial dialog dir."""
            preferences = normalize_user_preferences(getattr(self, "user_preferences", {}))
            if purpose.startswith("export") and not bool(preferences.get("remember_export_dir", True)):
                return None
            if not bool(preferences.get("remember_dialog_dirs", True)):
                return None

            dialog_dirs = self.ui_settings.get("dialog_initial_dirs")
            if not isinstance(dialog_dirs, dict):
                return None

            saved = dialog_dirs.get(purpose)
            if not isinstance(saved, str) or not saved.strip():
                return None

            candidate = Path(saved).expanduser()
            if file_query.is_dir(candidate):
                return str(candidate)
            return None


    def _set_last_dialog_dir(self, purpose: str, selected_path):
            """Set last dialog dir."""
            preferences = normalize_user_preferences(getattr(self, "user_preferences", {}))
            if purpose.startswith("export") and not bool(preferences.get("remember_export_dir", True)):
                return
            if not bool(preferences.get("remember_dialog_dirs", True)):
                return

            try:
                candidate = Path(selected_path).expanduser()
            except Exception:
                return

            directory = candidate if file_query.is_dir(candidate) else candidate.parent
            if not file_query.is_dir(directory):
                return

            dialog_dirs = self.ui_settings.get("dialog_initial_dirs")
            if not isinstance(dialog_dirs, dict):
                dialog_dirs = {}

            dialog_dirs[purpose] = str(directory)
            self.ui_settings["dialog_initial_dirs"] = dialog_dirs
            self._save_ui_settings()


    def _restore_window_geometry(self) -> None:
            """„Fenstergröße merken“: bw-guis Erinnerung anlegen und die gemerkte Größe anwenden.

            Die Mechanik gehört bw-gui (``BwBaseWindow.geometry_memory``,
            ``WindowGeometryMemory``): nur eine auf einem Bildschirm sichtbare Größe wird
            angewendet, sonst startet das Fenster maximiert wie ohne die Einstellung.
            Blattwerk liefert nur den Ort (``ui_settings["window_geometry"]``, wie bisher)
            und die Einstellung ``remember_window_geometry`` (bw-gui-Schlüssel).
            Eingebettet ist ``geometry_memory`` ``None``: Das Fenster gehört dem Host.
            Aufgerufen in ``_load_ui_settings``, nachdem ``user_preferences`` geladen sind.
            """
            self._window_geometry_memory = self.geometry_memory(
                load=lambda: self.ui_settings.get(WINDOW_GEOMETRY_KEY),
                save=self._store_window_geometry,
                enabled=lambda: bool(
                    normalize_appearance_settings(self.user_preferences)[REMEMBER_WINDOW_GEOMETRY_KEY]
                ),
            )
            if self._window_geometry_memory is not None:
                self._window_geometry_memory.restore()


    def _start_window_geometry_tracking(self) -> None:
            """Größenänderungen verfolgen (bw-gui speichert entprellt), sobald das Fenster steht."""
            if self._window_geometry_memory is not None:
                self._window_geometry_memory.start_tracking()


    def _flush_window_geometry(self) -> None:
            """Aktuelle Größe jetzt merken bzw. vergessen, wenn die Einstellung aus ist (``_save_ui_settings``)."""
            if self._window_geometry_memory is not None:
                self._window_geometry_memory.flush()


    def _store_window_geometry(self, geometry: str | None) -> None:
            """``save`` der Erinnerung: Größe in ``ui_settings`` setzen oder (``None``) entfernen und speichern.

            Args:
                geometry: Tk-Geometrie wie ``"900x600+10+20"`` oder ``None`` (vergessen).
            """
            if geometry is None:
                self.ui_settings.pop(WINDOW_GEOMETRY_KEY, None)
            else:
                self.ui_settings[WINDOW_GEOMETRY_KEY] = geometry
            save_ui_settings(self.ui_settings)

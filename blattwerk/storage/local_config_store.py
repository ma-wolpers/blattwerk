"""Zentraler lokaler Config-Store fuer Blattwerk."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from bw_gui.files import FileMissingError, FileServiceError, atomic_write_json, delete_file, read_json

from . import acknowledged_warnings_schema, completion_stats_schema
from .local_config_file import read_stored_config
from .state_location import PROGRAM_ROOT, state_dir

DEFAULT_MAX_RECENT_FILES = 5
MIN_MAX_RECENT_FILES = 1
MAX_MAX_RECENT_FILES = 20

# Dateinamen im Datenordner (state_location.state_dir()); der Ordner selbst wird erst beim
# Zugriff aufgeloest, damit die einmalige Uebernahme des alten Ordners vorher laufen kann.
LOCAL_CONFIG_NAME = "blattwerk_local_config.json"
LEGACY_RECENT_FILES_NAME = "blattwerk_recent.json"
LEGACY_UI_SETTINGS_NAME = "blattwerk_ui_settings.json"
ROOT_LEGACY_RECENT_FILES_PATH = PROGRAM_ROOT / ".blattwerk_recent.json"
ROOT_LEGACY_UI_SETTINGS_PATH = PROGRAM_ROOT / ".blattwerk_ui_settings.json"

SYSTEM_KEY = "system"
UI_SETTINGS_KEY = "ui_settings"
RECENT_FILES_KEY = "recent_files"
COMPLETION_STATS_KEY = "completion_stats"
USER_PREFERENCES_KEY = "user_preferences"
ACKNOWLEDGED_WARNINGS_KEY = "acknowledged_warnings"

DEFAULT_LOCAL_CONFIG = {
    "version": 1,
    SYSTEM_KEY: {
        "max_recent_files": DEFAULT_MAX_RECENT_FILES,
    },
    UI_SETTINGS_KEY: {},
    RECENT_FILES_KEY: [],
    COMPLETION_STATS_KEY: {
        "block_type_usage": {},
        "option_value_usage": {},
    },
    USER_PREFERENCES_KEY: {},
    ACKNOWLEDGED_WARNINGS_KEY: {},
}


def _normalize_system_settings(raw: object) -> dict[str, object]:
    normalized = deepcopy(DEFAULT_LOCAL_CONFIG[SYSTEM_KEY])
    if not isinstance(raw, dict):
        return normalized

    max_recent_raw = raw.get("max_recent_files", DEFAULT_MAX_RECENT_FILES)
    try:
        max_recent_value = int(max_recent_raw)
    except Exception:
        max_recent_value = DEFAULT_MAX_RECENT_FILES
    max_recent_value = max(MIN_MAX_RECENT_FILES, min(MAX_MAX_RECENT_FILES, max_recent_value))
    normalized["max_recent_files"] = max_recent_value

    return normalized


def _normalize_recent_files(raw: object, max_recent_files: int) -> list[str]:
    if not isinstance(raw, list):
        return []

    cleaned: list[str] = []
    seen: set[str] = set()
    for item in raw:
        text = str(item).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        cleaned.append(text)

    return cleaned[:max_recent_files]


def _normalize_ui_settings(raw: object) -> dict[str, object]:
    return dict(raw) if isinstance(raw, dict) else {}


def _normalize_user_preferences(raw: object) -> dict[str, object]:
    return dict(raw) if isinstance(raw, dict) else {}


def normalize_local_config(raw: object) -> dict[str, object]:
    base: dict[str, object] = deepcopy(DEFAULT_LOCAL_CONFIG)
    if not isinstance(raw, dict):
        return base

    system_settings = _normalize_system_settings(raw.get(SYSTEM_KEY))
    max_recent_raw = system_settings.get("max_recent_files", DEFAULT_MAX_RECENT_FILES)
    try:
        max_recent_files = int(str(max_recent_raw))
    except Exception:
        max_recent_files = DEFAULT_MAX_RECENT_FILES

    base[SYSTEM_KEY] = system_settings
    base[UI_SETTINGS_KEY] = _normalize_ui_settings(raw.get(UI_SETTINGS_KEY))
    base[RECENT_FILES_KEY] = _normalize_recent_files(raw.get(RECENT_FILES_KEY), max_recent_files)
    base[COMPLETION_STATS_KEY] = completion_stats_schema.normalize_completion_stats(raw.get(COMPLETION_STATS_KEY))
    base[USER_PREFERENCES_KEY] = _normalize_user_preferences(raw.get(USER_PREFERENCES_KEY))
    base[ACKNOWLEDGED_WARNINGS_KEY] = acknowledged_warnings_schema.normalize_acknowledged_warnings(
        raw.get(ACKNOWLEDGED_WARNINGS_KEY), base[RECENT_FILES_KEY]
    )
    return base


def local_config_path() -> Path:
    """Pfad der lokalen Konfiguration im Datenordner (siehe ``state_location``)."""
    return state_dir() / LOCAL_CONFIG_NAME


def load_local_config() -> dict[str, object]:
    """Liest die lokale Konfiguration normalisiert; fehlend oder unlesbar = Standardwerte.

    Kaputter Inhalt wird dabei beiseitegelegt, und fuer die Oberflaeche entsteht ein Hinweis
    (``local_config_file.read_stored_config``).

    Raises:
        LegacyStateConflict: beim ersten Zugriff, siehe ``state_location.state_dir``.
    """
    payload, _replaceable = read_stored_config(local_config_path())
    if payload is None:
        return deepcopy(DEFAULT_LOCAL_CONFIG)
    return normalize_local_config(payload)


def save_local_config(config: dict[str, object]) -> dict[str, object]:
    """Normalisiert *config* und schreibt sie atomar, ausser die Datei ist nicht lesbar.

    Liegt dort eine Datei, die sich nicht lesen laesst (gesperrt, keine Rechte, Sichern
    misslungen), bleibt sie unveraendert: Ein Ersetzen wuerde die Einstellungen darin
    vernichten. Der Hinweis dazu entsteht beim Lesen (``read_stored_config``).

    Args:
        config: Die ganze Konfiguration.

    Returns:
        Die normalisierte Konfiguration, auch wenn nicht geschrieben wurde.

    Raises:
        FileServiceError: Das Schreiben selbst schlug fehl.
    """
    normalized = normalize_local_config(config)
    path = local_config_path()
    _payload, replaceable = read_stored_config(path)
    if replaceable:
        atomic_write_json(path, normalized)
    return normalized


def load_system_settings() -> dict[str, object]:
    config = load_local_config()
    payload = config.get(SYSTEM_KEY)
    return dict(payload) if isinstance(payload, dict) else dict(DEFAULT_LOCAL_CONFIG[SYSTEM_KEY])


def save_system_settings(*, max_recent_files: int) -> dict[str, object]:
    config = load_local_config()
    config[SYSTEM_KEY] = _normalize_system_settings(
        {
            "max_recent_files": max_recent_files,
        }
    )
    return save_local_config(config)


def load_ui_settings() -> dict[str, object]:
    config = load_local_config()
    payload = config.get(UI_SETTINGS_KEY)
    return dict(payload) if isinstance(payload, dict) else {}


def save_ui_settings(settings: dict[str, object]) -> dict[str, object]:
    config = load_local_config()
    config[UI_SETTINGS_KEY] = _normalize_ui_settings(settings)
    return save_local_config(config)


def load_user_preferences() -> dict[str, object]:
    config = load_local_config()
    payload = config.get(USER_PREFERENCES_KEY)
    return dict(payload) if isinstance(payload, dict) else {}


def save_user_preferences(preferences: dict[str, object]) -> dict[str, object]:
    config = load_local_config()
    config[USER_PREFERENCES_KEY] = _normalize_user_preferences(preferences)
    return save_local_config(config)


def load_recent_files() -> list[str]:
    config = load_local_config()
    system = config.get(SYSTEM_KEY)
    if not isinstance(system, dict):
        system = dict(DEFAULT_LOCAL_CONFIG[SYSTEM_KEY])
    max_recent = int(system.get("max_recent_files", DEFAULT_MAX_RECENT_FILES))
    return _normalize_recent_files(config.get(RECENT_FILES_KEY), max_recent)


def save_recent_files(recent_files: list[str]) -> dict[str, object]:
    config = load_local_config()
    system = config.get(SYSTEM_KEY)
    if not isinstance(system, dict):
        system = dict(DEFAULT_LOCAL_CONFIG[SYSTEM_KEY])
    max_recent = int(system.get("max_recent_files", DEFAULT_MAX_RECENT_FILES))
    config[RECENT_FILES_KEY] = _normalize_recent_files(recent_files, max_recent)
    return save_local_config(config)


def add_recent_file(recent_files: list[str], path_text: str, max_recent_files: int) -> list[str]:
    """Insert a recent-file entry at the front, remove duplicates, and cap list size."""
    cleaned = [item for item in recent_files if item != path_text]
    cleaned.insert(0, path_text)
    return cleaned[:max_recent_files]


def remove_recent_file(recent_files: list[str], path_text: str) -> list[str]:
    """Remove a recent-file entry from the in-memory list."""
    return [item for item in recent_files if item != path_text]


def _load_legacy_payload(path: Path, unreadable: set[Path]) -> object:
    """Liest eine Altdatei; fehlend oder unlesbar ergibt ``None``.

    Args:
        path: Die Altdatei.
        unreadable: Hier landet *path*, wenn die Datei da ist, sich aber nicht lesen laesst;
            sie wird dann nicht geloescht, damit ihr Inhalt nicht verloren geht.
    """
    try:
        return read_json(path)
    except FileMissingError:
        return None
    except FileServiceError:
        unreadable.add(path)
        return None


def migrate_legacy_config(delete_legacy_files: bool = True) -> dict[str, object]:
    """Uebernimmt alte Einzeldateien (zuletzt geoeffnet, UI-Einstellungen) in die Konfiguration.

    Args:
        delete_legacy_files: Gelesene Altdateien danach loeschen; eine Altdatei, die da ist,
            sich aber nicht lesen laesst, bleibt immer liegen.

    Returns:
        Die normalisierte Konfiguration.
    """
    config = load_local_config()
    unreadable: set[Path] = set()
    changed = False
    legacy_recent_path = state_dir() / LEGACY_RECENT_FILES_NAME
    legacy_ui_path = state_dir() / LEGACY_UI_SETTINGS_NAME

    ui_payload = _load_legacy_payload(legacy_ui_path, unreadable)
    if ui_payload is None:
        ui_payload = _load_legacy_payload(ROOT_LEGACY_UI_SETTINGS_PATH, unreadable)
    if isinstance(ui_payload, dict):
        merged_ui = dict(ui_payload)
        current_ui = config.get(UI_SETTINGS_KEY)
        if isinstance(current_ui, dict):
            merged_ui.update(current_ui)
        config[UI_SETTINGS_KEY] = merged_ui
        changed = True

    recent_payload = _load_legacy_payload(legacy_recent_path, unreadable)
    if recent_payload is None:
        recent_payload = _load_legacy_payload(ROOT_LEGACY_RECENT_FILES_PATH, unreadable)
    if isinstance(recent_payload, dict):
        legacy_recent = recent_payload.get("recent_files")
    elif isinstance(recent_payload, list):
        legacy_recent = recent_payload
    else:
        legacy_recent = None

    if isinstance(legacy_recent, list):
        raw_recent = config.get(RECENT_FILES_KEY)
        current_recent = list(raw_recent) if isinstance(raw_recent, list) else []
        if not current_recent:
            config[RECENT_FILES_KEY] = legacy_recent
            changed = True

    normalized = save_local_config(config) if changed else config

    if delete_legacy_files:
        for path in (
            legacy_recent_path,
            legacy_ui_path,
            ROOT_LEGACY_RECENT_FILES_PATH,
            ROOT_LEGACY_UI_SETTINGS_PATH,
        ):
            if path in unreadable:
                continue
            try:
                delete_file(path, missing_ok=True)
            except FileServiceError:
                pass  # Altdatei bleibt liegen; ihr Inhalt ist schon uebernommen.

    return normalize_local_config(normalized)

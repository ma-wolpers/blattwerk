"""Einzige Quelle fuer Blattwerks Datenordner (lokale Einstellungen, Sperren, Migrationslaeufe).

Hier stehen auch die festen Unterordner (:func:`default_runs_dir`); der Kern kennt keine
Speicherorte, er bekommt den Ordner als Argument.

Der Ordner kommt aus ``bw_gui.files.AppPaths`` wie bei den anderen Programmen der
Familie: ``%APPDATA%\\Blattwerk`` bzw. ``<portable>/.appdata/Blattwerk``, wenn ueber dem
Programmordner eine ``.portable``-Markierung liegt. Gesucht wird ab dem Programmordner,
nicht ab dem Arbeitsverzeichnis, weil "Oeffnen mit" Blattwerk im Ordner des Dokuments
startet.

Frueher lag der Zustand unversioniert im Paket (``app/storage/.state``) und wurde aus
``__file__`` abgeleitet; ein Umbenennen des Pakets haette ihn scheinbar verloren. Beim
ersten Zugriff eines Prozesses uebernimmt :func:`state_dir` den alten Ordner einmalig
(:func:`adopt_legacy_state`), egal ob App, CLI oder Werkzeug zuerst startet -- sonst
koennte ein Werkzeug den neuen Ordner anlegen und der naechste App-Start saehe beide.

BAUSTELLE: Die Uebernahme (``LEGACY_STATE_DIR``, :func:`adopt_legacy_state`) entfaellt,
sobald beide Rechner einmal mit diesem Stand gestartet wurden.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from bw_gui.files import AppPaths, delete_empty_dir, ensure_dir
from bw_gui.files import query as file_query

from blattwerk.app_info import APP_INFO

PROGRAM_ROOT = Path(__file__).resolve().parents[2]  # bw-files: module_file portable search anchor + legacy folder
"""Programmordner (Repo-Wurzel); Startpunkt der Suche nach der Portable-Markierung."""

LEGACY_STATE_DIR = PROGRAM_ROOT / "app" / "storage" / ".state"
"""Alter Zustandsordner. Bewusst fest unter ``app/`` und nicht aus ``__file__`` des Pakets
abgeleitet: Nach dem Umbenennen des Pakets bleibt der unversionierte Ordner dort liegen."""

_state_dir: Path | None = None
"""Pro Prozess einmal aufgeloester Datenordner; Tests setzen ihn per ``monkeypatch``."""


class LegacyStateConflict(RuntimeError):
    """Alter und neuer Zustandsordner enthalten gleichnamige Eintraege; nichts wurde verschoben."""


def adopt_legacy_state(legacy: Path, target: Path) -> list[str]:
    """Verschiebt die Eintraege des alten Zustandsordners einmalig in den Datenordner.

    Inhalte werden nie gelesen, nur Eintraege verschoben. Der Datenordner darf schon
    existieren (dort liegen z. B. ``migrations/``); nur ein *gleichnamiger* Eintrag in
    beiden Ordnern blockiert, und dann wird nichts verschoben -- es wird nie still eine
    Seite gewaehlt. Bricht das Verschieben mittendrin ab (z. B. weil ein laufendes,
    aelteres Blattwerk eine Sperrdatei offen haelt), bleiben die verschobenen Eintraege
    am neuen Ort und der naechste Aufruf setzt fort: Sie stehen dann nicht mehr im alten
    Ordner und kollidieren nicht.

    Args:
        legacy: Alter Ordner; fehlt er, passiert nichts.
        target: Datenordner; wird bei Bedarf angelegt.

    Returns:
        Die Namen der verschobenen Eintraege (leer, wenn es nichts zu tun gab).

    Raises:
        LegacyStateConflict: Gleichnamige Eintraege in beiden Ordnern, oder ein
            Eintrag liess sich nicht verschieben (Meldung auf Deutsch, fuer den Startdialog).

    Example:
        >>> import tempfile
        >>> base = Path(tempfile.mkdtemp())
        >>> (base / "alt").mkdir(); (base / "alt" / "a.json").write_text("{}")
        2
        >>> adopt_legacy_state(base / "alt", base / "neu")
        ['a.json']
        >>> (base / "neu" / "a.json").exists(), (base / "alt").exists()
        (True, False)
    """
    if not file_query.is_dir(legacy):
        return []
    entries = sorted((item.path for item in file_query.list_entries(legacy)), key=lambda entry: entry.name)
    clashes = [entry.name for entry in entries if file_query.exists(target / entry.name)]
    if clashes:
        raise LegacyStateConflict(
            "Blattwerk hat seinen Datenordner verlegt, aber im alten und im neuen Ordner liegen "
            "gleichnamige Einträge. Es wurde nichts verschoben.\n\n"
            f"Alter Ordner: {legacy}\nNeuer Ordner: {target}\nBetroffen: {', '.join(clashes)}\n\n"
            "Bitte prüfe beide Ordner und lösche oder verschiebe die doppelten Einträge von Hand."
        )
    ensure_dir(target)
    moved: list[str] = []
    for entry in entries:
        try:
            # files.move bleibt auf einem Laufwerk; der alte Ordner liegt beim Programm, der neue
            # unter %APPDATA% (oft ein anderes Laufwerk). Entfaellt mit der BAUSTELLE oben.
            shutil.move(str(entry), str(target / entry.name))  # bw-files: mutation one-time move across drives
        except OSError as error:
            raise LegacyStateConflict(
                f"Blattwerk konnte „{entry.name}“ nicht aus {legacy} nach {target} verschieben ({error}). "
                "Läuft noch ein anderes Blattwerk-Fenster? Bitte schließen und erneut starten; "
                "bereits verschobene Einträge bleiben am neuen Ort."
            ) from error
        moved.append(entry.name)
    delete_empty_dir(legacy)  # neu Hinzugekommenes bleibt liegen und zieht beim naechsten Start nach
    return moved


def state_dir() -> Path:
    """Datenordner dieses Prozesses; beim ersten Aufruf mit einmaliger Uebernahme des alten Ordners.

    Der Ordner wird nur aufgeloest, nicht angelegt (``ensure=False``); wer schreibt,
    legt den Elternordner selbst an (``atomic_write_json``, Sperren).

    Raises:
        LegacyStateConflict: siehe :func:`adopt_legacy_state`.
    """
    global _state_dir
    if _state_dir is None:
        target = AppPaths.discover(APP_INFO.name, start_dir=PROGRAM_ROOT, ensure=False).data_dir
        adopt_legacy_state(LEGACY_STATE_DIR, target)
        _state_dir = target
    return _state_dir


def default_runs_dir() -> Path:
    """Feste Ablage fuer Migrationsplaene, Journale und Backups (lokale Platte, nicht der Sync-Ordner).

    Unter Windows wie bisher ``%APPDATA%\\Blattwerk\\migrations`` -- frueher baute der
    Migrationskern diesen Pfad selbst; jetzt leitet er sich aus :func:`state_dir` ab.

    Raises:
        LegacyStateConflict: siehe :func:`adopt_legacy_state`.
    """
    return state_dir() / "migrations"

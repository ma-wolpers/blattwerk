"""Lesen der lokalen Konfigurationsdatei, ohne dass ein Lesefehler sie still ersetzt.

Bis 2026-12 galt eine kaputte oder gesperrte ``blattwerk_local_config.json`` als nicht
vorhanden: Blattwerk startete mit Standardwerten, und das naechste Speichern ersetzte die
Datei, alle Einstellungen waren weg. Jetzt (Nutzerentscheidung 2026-12-25 „Sichern + Hinweis“):

- **Kaputter Inhalt** (kein JSON, kein Objekt, keine gueltige Textdatei): Die Datei wird beim
  ersten Lesen als ``<name>.defekt-<JJJJMMTT-hhmmss>.json`` daneben gesichert. Danach fehlt
  sie, Blattwerk nutzt die Standardwerte, und Speichern legt eine neue Datei an.
- **Nicht lesbar** (gesperrt, keine Rechte) oder Sichern misslingt: Standardwerte, und
  Speichern **ersetzt die Datei nicht**, solange sie nicht lesbar ist.

In beiden Faellen entsteht ein Hinweis, den die Oberflaeche beim Start einmal anzeigt
(:func:`take_config_notices`). Die Hinweisliste ist prozessweit (Einzelprozess-Annahme wie
der ganze Store).
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from bw_gui.files import FileAlreadyExistsError, FileParseError, FileServiceError, move, read_json_or_default

_MAX_SET_ASIDE_ATTEMPTS = 99
_BROKEN = object()
"""Platzhalter fuer ungueltigen Inhalt; ist kein ``dict`` und fuehrt so zum Beiseitelegen."""

_NOTICES: list[str] = []
"""Noch nicht angezeigte Hinweise, ohne Doppelte (siehe :func:`take_config_notices`)."""


def _note(text: str) -> None:
    """Merkt einen Hinweis fuer die Oberflaeche vor; derselbe Text steht nur einmal da."""
    if text not in _NOTICES:
        _NOTICES.append(text)


def take_config_notices() -> list[str]:
    """Gibt die vorgemerkten Hinweise zurueck und leert die Liste.

    Returns:
        Die Hinweistexte in der Reihenfolge ihres Entstehens; leer, wenn alles lesbar war.
    """
    notices = list(_NOTICES)
    _NOTICES.clear()
    return notices


def broken_copy_path(path: Path, now: datetime, attempt: int = 1) -> Path:
    """Name der Sicherung einer kaputten Datei, z. B. ``x.defekt-20261225-143000.json``.

    Args:
        path: Die kaputte Datei.
        now: Zeitpunkt fuer den Stempel.
        attempt: Ab 2 haengt ``-2``, ``-3`` … an (gleiche Sekunde, Name schon vergeben).
    """
    counter = "" if attempt == 1 else f"-{attempt}"
    return path.with_name(f"{path.stem}.defekt-{now:%Y%m%d-%H%M%S}{counter}{path.suffix}")


def _set_aside(path: Path) -> Path | None:
    """Verschiebt *path* unter einen freien Sicherungsnamen; ueberschreibt nie.

    Returns:
        Den Pfad der Sicherung oder ``None``, wenn das Verschieben misslang.
    """
    now = datetime.now()
    for attempt in range(1, _MAX_SET_ASIDE_ATTEMPTS + 1):
        target = broken_copy_path(path, now, attempt)
        try:
            move(path, target)
        except FileAlreadyExistsError:
            continue
        except FileServiceError:
            return None
        return target
    return None


def read_stored_config(path: Path) -> tuple[dict[str, object] | None, bool]:
    """Liest die Konfigurationsdatei; legt kaputten Inhalt beiseite (siehe Modul-Docstring).

    Args:
        path: Die Konfigurationsdatei.

    Returns:
        ``(inhalt, ersetzbar)``: *inhalt* ist das gelesene Objekt oder ``None`` (Standardwerte
        nutzen); *ersetzbar* sagt, ob Speichern die Datei schreiben darf. ``False`` heisst,
        dort liegt eine Datei, die nicht gelesen werden konnte und erhalten bleiben muss.
    """
    try:
        payload = read_json_or_default(path, None, tolerate=("missing",))
    except FileParseError:
        payload = _BROKEN
    except FileServiceError as error:
        _note(
            f"Die Einstellungsdatei ließ sich nicht lesen ({error}). Blattwerk nutzt die "
            f"Standardeinstellungen und speichert Änderungen erst wieder, wenn die Datei lesbar ist:\n{path}"
        )
        return None, False
    if payload is None:
        return None, True
    if isinstance(payload, dict):
        return payload, True
    backup = _set_aside(path)
    if backup is None:
        _note(
            "Die Einstellungsdatei ist beschädigt und ließ sich nicht sichern. Blattwerk nutzt die "
            f"Standardeinstellungen und lässt die Datei unverändert:\n{path}"
        )
        return None, False
    _note(f"Die Einstellungsdatei war beschädigt. Blattwerk nutzt die Standardeinstellungen; die alte Datei liegt hier:\n{backup}")
    return None, True


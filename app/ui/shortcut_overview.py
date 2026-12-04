"""Kürzelübersicht (Menü „Shortcuts“): eine Zeile je Tastengruppe, aus den ``KeySpec``s abgeleitet.

Die Tasten stehen nur in den Tabellen, die sie auch binden: der Registry
(``blatt_shortcuts.py``) und der Befehlstabelle des Schreibbereichs
(``editor_commands.py``). Beide liefern ``OverviewEntry``s über einen eigenen Adapter
(``registry_overview_entries`` hier, ``editor_overview_entries`` dort). Daraus macht
``iter_overview_lines`` die Zeilen: Einträge einer Gruppe werden zusammengefasst
(``humanize_key_group``: „4/Q/5“, „Strg+1/2/3“, „O/Strg+O“), der Text dahinter ist das
Label der Gruppe. Den Tastentext schreibt niemand mehr von Hand.

Tk-frei.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.contracts.key_spec import KeySpec
from bw_gui.contracts.keybinding import KeyBindingDefinition
from bw_gui.shortcuts import humanize_key_group

OVERVIEW_GROUP_KEY = "overview_group"
"""Metadaten-Schlüssel einer Registry-Zeile, die in der Übersicht zur Gruppe einer anderen Zeile gehört."""

OVERVIEW_GAP = "   "
"""Abstand zwischen Tastentext und Label in einer Übersichtszeile."""


@dataclass(frozen=True)
class OverviewEntry:
    """Eine Taste (oder Tastenalternativen) für die Übersicht.

    Attributes:
        group: Gruppen-ID; Einträge mit derselben ID werden eine Zeile. Ohne Gruppe die
            eigene ID.
        keys: Die Tasten des Eintrags (Alternativen eingeschlossen).
        label: Text der Zeile; genau ein Eintrag je Gruppe trägt ihn.
    """

    group: str
    keys: tuple[KeySpec, ...]
    label: str = ""


def overview_line(keys_text: str, label: str) -> str:
    """Die eine Stelle für das Zeilenformat: ``"Strg+E   Exportieren"``."""
    return f"{keys_text}{OVERVIEW_GAP}{label}"


def iter_overview_lines(entries: Iterable[OverviewEntry]) -> Iterator[str]:
    """Fasst *entries* je Gruppe zu einer Zeile zusammen, in der Reihenfolge des ersten Eintrags.

    Raises:
        ValueError: Eine Gruppe hat kein oder mehr als ein Label -- dann wäre unklar,
            welcher Text zur Tastengruppe gehört (Tabellenfehler, kein stilles Raten).
    """
    groups: dict[str, tuple[list[KeySpec], list[str]]] = {}
    for entry in entries:
        keys, labels = groups.setdefault(entry.group, ([], []))
        keys.extend(entry.keys)
        if entry.label:
            labels.append(entry.label)
    for group, (keys, labels) in groups.items():
        if len(labels) != 1:
            raise ValueError(f"Übersichtsgruppe {group!r} braucht genau ein Label, hat {labels}")
        yield overview_line(humanize_key_group(keys), labels[0])


def registry_overview_entries(definitions: Iterable[KeyBindingDefinition]) -> tuple[OverviewEntry, ...]:
    """Adapter für die Registry: ``description`` ist das Label, ``metadata[OVERVIEW_GROUP_KEY]`` die Gruppe.

    Gezeigt wird die erste Taste einer Zeile (``primary_key``), wie im Menühinweis.
    """
    return tuple(
        OverviewEntry(definition.metadata.get(OVERVIEW_GROUP_KEY, definition.binding_id), (definition.primary_key,), definition.description)
        for definition in definitions
    )

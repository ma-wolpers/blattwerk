"""Die Befehlstabelle der Konstruktionssprache und ihr Aufruf.

`COMMANDS` ist die einzige Liste der Befehle: Auswertung (`construction_eval`), Doku-Tabelle
(Anleitung, Kapitel Geometry) und Tests lesen alle sie. Ein neuer Befehl ist ein Eintrag
in einem der Gruppenmodule (`construction_commands_points`, `…_lines`, `…_shapes`,
`…_maps`), samt Erklärung und Beispiel; Doku und Beispieltest folgen von selbst.
"""

from __future__ import annotations

from . import construction_commands_lines, construction_commands_maps, construction_commands_points, construction_commands_shapes
from .construction_command_types import CommandSpec, Overload, command_key, describe_types
from .construction_objects import ConstructionError, as_number

GROUPS = ("Punkte", "Linien", "Kreise", "Flächen", "Abbildungen", "Maße", "Zahlen")
"""Gruppen der Doku-Tabelle in ihrer Reihenfolge."""

COMMANDS: tuple[CommandSpec, ...] = tuple(sorted(
    construction_commands_points.COMMANDS + construction_commands_lines.COMMANDS
    + construction_commands_shapes.COMMANDS + construction_commands_maps.COMMANDS,
    key=lambda spec: GROUPS.index(spec.group),
))
"""Alle Befehle, nach Gruppe geordnet (innerhalb der Gruppe in der Reihenfolge ihres Moduls)."""

COMMANDS_BY_KEY = {command_key(spec.name): spec for spec in COMMANDS}
"""Befehle nach Suchschlüssel (`command_key`: klein, Umlaute als ae/oe/ue)."""

INDEX_KEYWORD = "n"
"""Benanntes Argument, das bei Befehlen mit mehreren Lösungen die Lösung wählt (ab 1)."""


def find_command(name: str) -> CommandSpec | None:
    """Befehl zu einem Namen wie geschrieben (`Lotfußpunkt`, `lotfusspunkt`, `LOTFUSSPUNKT`).

    Example:
        >>> find_command("lotfusspunkt").name, find_command("Hexe")
        ('Lotfußpunkt', None)
    """
    return COMMANDS_BY_KEY.get(command_key(name))


def _choose(spec: CommandSpec, args: list, keywords: dict) -> tuple[Overload, list, float | None]:
    """Passende Überladung samt Argumenten und (bei Mehrfachlösungen) gewähltem Index.

    Bei Befehlen mit mehreren Lösungen darf eine zusätzliche Zahl am Ende den Index angeben
    (`Schneide(a, b, 2)`); das wird nur versucht, wenn keine Überladung direkt passt.
    """
    index = keywords.pop(INDEX_KEYWORD, None) if spec.multi else None
    for candidate_args, candidate_index in ((args, index), (args[:-1], args[-1] if args else None)):
        if candidate_args is not args and (not spec.multi or index is not None or not args or as_number(args[-1]) is None):
            continue
        for overload in spec.overloads:
            if overload.accepts(candidate_args):
                return overload, candidate_args, candidate_index
    forms = ", ".join(f"`{overload.form}`" for overload in spec.overloads)
    raise ConstructionError("GK003", f"`{spec.name}` erwartet {forms}; hier steht {describe_types(args)}.")


def _select(spec: CommandSpec, results: list, index) -> list:
    """Wendet die Nummer einer Lösung an.

    Gezählt wird ab 1 in der Reihenfolge von `ordered` (von links nach rechts, bei gleichem x
    von unten nach oben), so wie man Schnittpunkte im Bild abliest.

    Args:
        spec: Der Befehl (für die Meldung).
        results: Alle Lösungen.
        index: Die Nummer oder ``None``.

    Returns:
        Alle Lösungen ohne Nummer, sonst genau die gewählte als Liste.

    Raises:
        ConstructionError: `GK006` bei einer Nummer, die keine ganze Zahl ab 1 ist oder die
            es nicht gibt.
    """
    if index is None:
        return results
    number = as_number(index)
    if number is None or number != int(number) or number < 1:
        raise ConstructionError("GK006", "Die Nummer der Lösung ist eine ganze Zahl ab 1.")
    if number > len(results):
        raise ConstructionError("GK006", f"`{spec.name}` hat hier nur {len(results)} Lösung{'en' if len(results) != 1 else ''}, nicht {int(number)}.")
    return [results[int(number) - 1]]


def call_command(spec: CommandSpec, args: list, keywords: dict, names: list) -> object:
    """Führt einen Befehl aus.

    Args:
        spec: Der Befehl.
        args: Ausgewertete Argumente in Reihenfolge.
        keywords: Ausgewertete benannte Argumente mit kanonischen Schlüsseln (`keyword_key`).
        names: Namen der Argumente, soweit sie bloße Namen sind (für `takes_names`).

    Returns:
        Den Wert; bei Befehlen mit mehreren Lösungen eine nicht leere Liste.

    Raises:
        ConstructionError: `GK003` ohne passende Überladung oder mit unbekannter bzw.
            nicht zahliger Angabe, `GK006` bei ungültigem Index, sonst die Fehler des Befehls.
    """
    keywords = dict(keywords)
    overload, chosen, index = _choose(spec, args, keywords)
    unknown = sorted(set(keywords) - set(overload.keywords))
    if unknown:
        raise ConstructionError("GK003", f"`{spec.name}` kennt die Angabe `{unknown[0]}` nicht.")
    values = {}
    for key, value in keywords.items():
        number = as_number(value)
        if number is None:
            raise ConstructionError("GK003", f"Die Angabe `{key}` von `{spec.name}` muss eine Zahl sein.")
        values[key] = number
    extra = {"names": names[:len(chosen)]} if overload.takes_names else {}
    result = overload.run(*overload.prepare(chosen), **values, **extra)
    return _select(spec, result, index) if spec.multi else result

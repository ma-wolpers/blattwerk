"""Einzige Quelle für Ja/Nein-Werte: Blockoptionen, Frontmatter `ja/nein` und Einstellungen.

Vorher hatte fast jeder Leser seine eigene Wertemenge, und sie passten nicht zusammen:
Der Validator ließ für `boolean`-Optionen ``ja``, ``j``, ``on`` und ``none`` gelten,
`selfcheck dual=ja` blieb im Renderer aber aus, und `bonus=on` wurde ignoriert. Jetzt
lesen Renderer, Validator (`OP008`), Frontmatter (`FM006`) und Einstellungsdateien
dieselben Mengen.

Bewusst getrennt bleiben zwei eigene Vokabulare mit je einer Quelle: Frontmatter-Felder
mit ``wahr``/``falsch`` (`TRUTHY_META_BOOLEAN_TOKENS`, `FM005`) und die deutschen
Gestaltungsoptionen des Materials (``an``/``aus``, `material.options`).
"""

from __future__ import annotations

from collections.abc import Mapping

FLAG_TRUE_TOKENS = frozenset({"1", "true", "yes", "on", "ja", "j"})
"""Schreibweisen für „ja“, klein geschrieben (deutsch und englisch, mit Einzelbuchstaben)."""

FLAG_FALSE_TOKENS = frozenset({"0", "false", "no", "off", "nein", "n"})
"""Schreibweisen für „nein“, klein geschrieben."""

BLOCK_FLAG_FALSE_TOKENS = FLAG_FALSE_TOKENS | {"none"}
"""„Nein“ bei Blockoptionen: zusätzlich ``none``, das der Validator für `boolean`-Optionen
und der frühere Blockoptions-Leser (`_option_is_enabled`) schon immer als „aus“ lasen."""

BLOCK_FLAG_TOKENS = FLAG_TRUE_TOKENS | BLOCK_FLAG_FALSE_TOKENS
"""Alles, was eine `boolean`-Blockoption annehmen darf (Validator `OP008`)."""


def parse_flag(value, *, block_option: bool = True) -> bool | None:
    """Liest einen Ja/Nein-Wert; ``None``, wenn er fehlt oder keiner der bekannten ist.

    ``None`` statt eines Standards, damit der Aufrufer „nicht angegeben“ von „nein“
    unterscheiden kann (etwa ein Block mit dem Standard „automatisch“).

    Args:
        value: Rohwert aus Option, Frontmatter oder Einstellungsdatei. YAML-/JSON-``bool``
            gilt unverändert; alles andere wird als Text ohne Groß-/Kleinschreibung und
            ohne Rand-Leerraum gelesen.
        block_option: Bei ``True`` (Blockoptionen, Einstellungen) zählt auch ``none`` als
            „nein“; ``False`` für das Frontmatter, das ``none`` nie kannte.

    Returns:
        ``True``, ``False`` oder ``None``.

    Example:
        >>> parse_flag("Ja"), parse_flag(" off "), parse_flag("none"), parse_flag("vielleicht")
        (True, False, False, None)
        >>> parse_flag("none", block_option=False) is None
        True
    """
    if isinstance(value, bool):
        return value
    if value is None:
        return None
    normalized = str(value).strip().lower()
    if normalized in FLAG_TRUE_TOKENS:
        return True
    if normalized in (BLOCK_FLAG_FALSE_TOKENS if block_option else FLAG_FALSE_TOKENS):
        return False
    return None


def flag_or(value, default: bool = True) -> bool:
    """Ja/Nein-Wert mit Standard für fehlende oder unbekannte Angaben.

    Der Renderer bleibt so auch bei einem (noch) ungültigen Dokument robust; den Fehler
    meldet der Validator aus dem Optionskatalog (`OP008`).

    Args:
        value: Rohwert, wie bei `parse_flag`.
        default: Ergebnis, wenn `value` fehlt oder unbekannt ist.

    Example:
        >>> flag_or("ja", False), flag_or(None, True), flag_or("kaputt", False)
        (True, True, False)
    """
    parsed = parse_flag(value)
    return default if parsed is None else parsed


def option_flag(options: Mapping | None, key: str) -> bool | None:
    """Ja/Nein-Blockoption `key` aus `options`; ``None``, wenn sie fehlt oder unklar ist.

    Args:
        options: Blockoptionen (darf ``None`` sein).
        key: Optionsname.

    Example:
        >>> option_flag({"comma": "nein"}, "comma"), option_flag({}, "comma")
        (False, None)
    """
    return parse_flag((options or {}).get(key))


def option_is_true(options: Mapping | None, key: str) -> bool:
    """Ob die Ja/Nein-Blockoption `key` ausdrücklich eingeschaltet ist (Standard: aus).

    Example:
        >>> option_is_true({"bonus": "on"}, "bonus"), option_is_true(None, "bonus")
        (True, False)
    """
    return option_flag(options, key) is True

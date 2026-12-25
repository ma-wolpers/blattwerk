"""Reine Editor-Logik für die Marker-Tasten (`*`/`_`/`=`/`~`/`^`/`` ` ``/`|`/`$`/`%`).

Kein Tkinter-Import -- testbar ohne GUI. Beantwortet ausschließlich "welche
Operation soll dieser Tastendruck auf diese Selektion anwenden": die
Marker-Templates (welche Zeichenfolge bedeutet welche Stufe) kommen aus
`blattwerk.core.inline_markup.syntax` (Single-Source-of-Truth), die
Randlauf-Messung ist eine kleine, in sich geschlossene Hilfsfunktion, die
absichtlich NICHT den vollständigen Dokument-Parser
(`blattwerk.core.inline_markup.parse_inline_markup`) missbraucht -- der ist für
ganze Dokumente gedacht, nicht für "was steht direkt links/rechts der
Selektion".

`blatt_ui_editor_markers.py` liest `before`/`after` als kurzen Zeichen-Kontext
(z. B. 40 Zeichen) links/rechts der Selektion aus dem Editor-Widget, ruft
eine der `apply_*_marker`-Funktionen auf und wendet das zurückgelieferte
`MarkerEdit` an (Text ersetzen, neue Selektion setzen). `MARKER_KEY_ACTIONS`
ist die eine Tabelle aus Taste, Menübeschriftung und Regel.

Leere Auswahl gibt es nur über das Menü „Bearbeiten“ (die Taste tippt dann
das Zeichen): Jede Formatierung fügt ihr leeres Paar mit dem Cursor in der
Mitte ein (`*|*`, `==|==`, `$|$`, `` `|` ``, `^{|}` …); ein erneuter Aufruf
an derselben Stelle eskaliert bzw. entfernt wie mit Auswahl.
Aus-/Einkommentieren ohne Auswahl schaltet die ganze Zeile um
(`apply_percent_at_caret`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..core.inline_markup.syntax import marker_spec_by_name
from ..core.math_span_protection import find_math_span_ranges

_STAR_SPEC = marker_spec_by_name("emphasis_star")
_UNDERSCORE_SPEC = marker_spec_by_name("emphasis_underscore")
_HIGHLIGHT_DELIMITER = marker_spec_by_name("highlight").levels[0].delimiter
_SPOILER_DELIMITER = marker_spec_by_name("spoiler").levels[0].delimiter
_SUBSCRIPT_CHAR = marker_spec_by_name("subscript").key
_STRIKE_DELIMITER = marker_spec_by_name("strike").levels[0].delimiter
_SUPERSCRIPT_CHAR = marker_spec_by_name("superscript").key
_CODE_DELIMITER = marker_spec_by_name("code").levels[0].delimiter
_FENCED_CODE_DELIMITER = marker_spec_by_name("fenced_code").levels[0].delimiter
_COMMENT_DELIMITER = marker_spec_by_name("comment").levels[0].delimiter
_MATH_DELIMITER = "$"
"""Delimiter-Zeichen/Stufenzahlen kommen ausschließlich aus `syntax.py`s
`MARKER_SPECS` -- dieses Modul definiert keine eigene Kopie der
Marker-Semantik, nur die davon unabhängige UX-Frage ("welche Operation löst
ein Tastendruck aus"). Ausnahme `_MATH_DELIMITER`: `$...$`-Formel-Markup ist
bewusst kein `MARKER_SPECS`-Eintrag (eigene Pipeline-Stufe, siehe
`math_span_protection.py`), daher hier als eigenständiges Literal geführt."""


@dataclass(frozen=True)
class MarkerEdit:
    """Beschreibt, wie eine Marker-Aktion den Text um die Selektion herum verändert.

    `strip_left`/`strip_right` sind Zeichenzahlen, die aus `before`
    (von dessen Ende) bzw. `after` (von dessen Anfang) entfernt und durch
    `replacement` ersetzt werden -- der Aufrufer ersetzt also den Bereich
    `before[-strip_left:] + selected + after[:strip_right]` durch
    `replacement`. `select_start`/`select_end` sind Offsets innerhalb von
    `replacement`, auf die die neue Selektion gesetzt werden soll (übliche
    Editor-Ergonomie: der "innere" Inhalt bleibt nach der Aktion markiert).
    """

    strip_left: int
    strip_right: int
    replacement: str
    select_start: int
    select_end: int


def selection_crosses_math_boundary(full_text: str, selection_start: int, selection_end: int) -> bool:
    """True, wenn `[selection_start, selection_end)` eine `$...$`/`$$...$$`-Formelgrenze überschneidet.

    Vollständig innerhalb oder vollständig außerhalb einer Formel ist ok;
    nur wenn genau ein Ende der Selektion strikt innerhalb einer Formel
    liegt und das andere nicht, würde die Marker-Aktion die Formel
    zerreißen -- das ist die konkrete Umsetzung der vom Nutzer verlangten
    Absicherung gegen Formatierungsfehler durch falsche Reihenfolge: die
    Aktion wird in diesem Fall verweigert statt etwas potenziell Kaputtes
    einzufügen (siehe `_apply_editor_marker` in `blatt_ui_editor_markers.py`).
    """
    for start, end in find_math_span_ranges(full_text):
        start_inside = start < selection_start < end
        end_inside = start < selection_end < end
        if start_inside != end_inside:
            return True
    return False


def _measure_left_run(before: str, char: str) -> int:
    count = 0
    index = len(before) - 1
    while index >= 0 and before[index] == char:
        count += 1
        index -= 1
    return count


def _measure_right_run(after: str, char: str) -> int:
    count = 0
    index = 0
    while index < len(after) and after[index] == char:
        count += 1
        index += 1
    return count


def _escalate_symmetric(before: str, selected: str, after: str, char: str, max_level: int) -> MarkerEdit:
    """Generische Eskalationslogik für `*`/`_`: Stufe = min(linker Lauf, rechter Lauf).

    Stufe `max_level` erreicht -> nächster Druck entfernt alles (Stufe 0).
    Asymmetrische Läufe (z. B. bei `**so*etwas***`, wenn nur ein Teil davon
    ausgewählt ist) werden bewusst NICHT geraten/repariert -- nur das
    Minimum beider Seiten wird als bestehende Stufe gewertet und entfernt,
    der Rest bleibt unangetastet stehen.
    """
    left = _measure_left_run(before, char)
    right = _measure_right_run(after, char)
    level = min(left, right, max_level)

    next_level = 0 if level >= max_level else level + 1
    marker = char * next_level
    replacement = f"{marker}{selected}{marker}"
    return MarkerEdit(
        strip_left=level,
        strip_right=level,
        replacement=replacement,
        select_start=len(marker),
        select_end=len(marker) + len(selected),
    )


def apply_star_marker(before: str, selected: str, after: str) -> MarkerEdit:
    """`*` -> kursiv -> `**` fett -> `***` fett+kursiv -> 4. Druck entfernt alles."""
    return _escalate_symmetric(before, selected, after, _STAR_SPEC.key, max_level=len(_STAR_SPEC.levels))


def apply_underscore_marker(before: str, selected: str, after: str) -> MarkerEdit:
    """`_` -> kursiv -> `__` unterstrichen -> 3. Druck entfernt alles."""
    return _escalate_symmetric(before, selected, after, _UNDERSCORE_SPEC.key, max_level=len(_UNDERSCORE_SPEC.levels))


def _toggle_pair(before: str, selected: str, after: str, delimiter: str) -> MarkerEdit:
    """`=`/`\\|`-Mechanik: erster Druck fügt das volle Paar (`==`/`\\|\\|`) direkt ein, zweiter entfernt es wieder."""
    length = len(delimiter)
    already_wrapped = before.endswith(delimiter) and after.startswith(delimiter)
    if already_wrapped:
        return MarkerEdit(
            strip_left=length,
            strip_right=length,
            replacement=selected,
            select_start=0,
            select_end=len(selected),
        )
    replacement = f"{delimiter}{selected}{delimiter}"
    return MarkerEdit(
        strip_left=0,
        strip_right=0,
        replacement=replacement,
        select_start=length,
        select_end=length + len(selected),
    )


def apply_highlight_marker(before: str, selected: str, after: str) -> MarkerEdit:
    """`=` -> `==Hervorhebung==` direkt beim ersten Druck; zweiter Druck entfernt wieder."""
    return _toggle_pair(before, selected, after, _HIGHLIGHT_DELIMITER)


def apply_pipe_marker(before: str, selected: str, after: str) -> MarkerEdit:
    """`|` -> `||Spoiler||` direkt beim ersten Druck; zweiter Druck entfernt wieder."""
    return _toggle_pair(before, selected, after, _SPOILER_DELIMITER)


def apply_dollar_marker(before: str, selected: str, after: str) -> MarkerEdit:
    """`$` -> `$Formel$` direkt beim ersten Druck; zweiter Druck entfernt wieder."""
    return _toggle_pair(before, selected, after, _MATH_DELIMITER)


def apply_percent_marker(before: str, selected: str, after: str, is_multiline: bool) -> MarkerEdit:
    """`%`-Taste: Auswahl aus- bzw. wieder einkommentieren (`%%…%%`).

    Einzeilig genau wie `=`: erster Druck umschließt die Auswahl mit `%%`,
    zweiter Druck entfernt die umschließenden `%%` wieder.

    Mehrzeilig wird *jede* Zeile einzeln umgeschaltet: eine Zeile, die schon
    ganz ein Kommentar ist (`%%…%%` nach der Einrückung), wird entkommentiert,
    jede andere auskommentiert; Leerzeilen bleiben unverändert, die Einrückung
    bleibt außerhalb des Kommentars. Der Aufrufer übergibt dafür ganze Zeilen
    (`blatt_ui_editor_markers._toggle_editor_comment` erweitert die Auswahl);
    danach sind alle Zeilen markiert.

    Beispiel (mehrzeilig): ``"  a\n%%b%%\n\nc"`` -> ``"  %%a%%\nb\n\n%%c%%"``.
    """
    if not is_multiline:
        return _toggle_pair(before, selected, after, _COMMENT_DELIMITER)
    replacement = "\n".join(_toggle_comment_line(line) for line in selected.split("\n"))
    return MarkerEdit(strip_left=0, strip_right=0, replacement=replacement, select_start=0, select_end=len(replacement))


def apply_percent_at_caret(line_before: str, line_after: str) -> MarkerEdit:
    """Menü „Aus-/Einkommentieren“ ohne Auswahl: schaltet die ganze Zeile des Cursors um.

    Dieselbe Zeilenregel wie mehrzeilig mit Auswahl (`_toggle_comment_line`):
    Einrückung und Leerraum am Zeilenende bleiben außerhalb von `%%…%%`, eine
    Leerzeile bleibt unverändert. Der Cursor bleibt auf demselben Zeichen:
    beim Auskommentieren rückt er im Inhalt um die zwei `%`, dahinter um vier
    nach rechts; beim Einkommentieren landet er aus den entfernten `%%` am
    Rand des Inhalts.

    Args:
        line_before: Zeilentext links vom Cursor (ab Zeilenanfang).
        line_after: Zeilentext rechts vom Cursor (bis Zeilenende, ohne Umbruch).

    Returns:
        Ein `MarkerEdit`, das die ganze Zeile ersetzt (`strip_left`/`strip_right`
        relativ zum Cursor) und den Cursor ohne Auswahl setzt.
    """
    line = line_before + line_after
    cursor = len(line_before)
    new_line = _toggle_comment_line(line)
    indent = len(line) - len(line.lstrip())
    body_end = len(line.rstrip())
    length = len(_COMMENT_DELIMITER)
    if len(new_line) > len(line):
        if cursor <= indent:
            new_cursor = cursor
        elif cursor <= body_end:
            new_cursor = cursor + length
        else:
            new_cursor = cursor + 2 * length
    elif len(new_line) < len(line):
        if cursor <= indent:
            new_cursor = cursor
        elif cursor < indent + length:
            new_cursor = indent
        elif cursor <= body_end - length:
            new_cursor = cursor - length
        elif cursor <= body_end:
            new_cursor = body_end - 2 * length
        else:
            new_cursor = cursor - 2 * length
    else:
        new_cursor = cursor
    return MarkerEdit(
        strip_left=len(line_before),
        strip_right=len(line_after),
        replacement=new_line,
        select_start=new_cursor,
        select_end=new_cursor,
    )


def _toggle_comment_line(line: str) -> str:
    """Schaltet eine ganze Zeile zwischen `%%Inhalt%%` und `Inhalt` um (Einrückung/Leerraum bleiben außen)."""
    body = line.strip()
    if not body:
        return line
    indent = line[: len(line) - len(line.lstrip())]
    trailing = line[len(line.rstrip()):]
    length = len(_COMMENT_DELIMITER)
    inner = body[length:-length]
    is_whole_line_comment = (
        len(body) >= 2 * length
        and body.startswith(_COMMENT_DELIMITER)
        and body.endswith(_COMMENT_DELIMITER)
        and _COMMENT_DELIMITER not in inner
    )
    if is_whole_line_comment:
        return f"{indent}{inner}{trailing}"
    return f"{indent}{_COMMENT_DELIMITER}{body}{_COMMENT_DELIMITER}{trailing}"


def _prefix_wrapped(before: str, selected: str, after: str, char: str) -> tuple[bool, int, int]:
    """Prüft, ob die Selektion bereits von der Präfix-Mechanik (`~x` oder `~{x}`) umschlossen ist.

    Liefert `(ist_umschlossen, strip_left, strip_right)`.
    """
    if before.endswith(char + "{") and after.startswith("}"):
        return True, 2, 1
    if before.endswith(char) and not before.endswith(char * 2) and len(selected) == 1:
        return True, 1, 0
    return False, 0, 0


def apply_tilde_marker(before: str, selected: str, after: str) -> MarkerEdit:
    """`~`-Taste: Präfix-Tiefstellung (Stufe 1) -> `~~durchgestrichen~~` (Stufe 2, symmetrisch, ohne Klammern)."""
    if before.endswith(_STRIKE_DELIMITER) and after.startswith(_STRIKE_DELIMITER):
        return MarkerEdit(strip_left=2, strip_right=2, replacement=selected, select_start=0, select_end=len(selected))

    wrapped, strip_left, strip_right = _prefix_wrapped(before, selected, after, _SUBSCRIPT_CHAR)
    if wrapped:
        replacement = f"{_STRIKE_DELIMITER}{selected}{_STRIKE_DELIMITER}"
        return MarkerEdit(
            strip_left=strip_left,
            strip_right=strip_right,
            replacement=replacement,
            select_start=len(_STRIKE_DELIMITER),
            select_end=len(_STRIKE_DELIMITER) + len(selected),
        )

    return _wrap_prefix(_SUBSCRIPT_CHAR, selected)


def _wrap_prefix(char: str, selected: str) -> MarkerEdit:
    """Erste Stufe der Präfix-Mechanik (`^`/`~`): `^x` für ein Zeichen, sonst `^{…}`.

    Mit Auswahl bleibt die ganze Ersetzung markiert (wie bisher). Leere Auswahl
    (nur über das Menü, die Taste tippt dann das Zeichen): `^{}` mit dem Cursor
    zwischen den Klammern; ein erneuter Aufruf dort erkennt `_prefix_wrapped`
    und eskaliert bzw. entfernt wie mit Auswahl.
    """
    if len(selected) == 1:
        replacement = f"{char}{selected}"
        return MarkerEdit(strip_left=0, strip_right=0, replacement=replacement, select_start=0, select_end=len(replacement))
    replacement = f"{char}{{{selected}}}"
    if not selected:
        return MarkerEdit(strip_left=0, strip_right=0, replacement=replacement, select_start=2, select_end=2)
    return MarkerEdit(strip_left=0, strip_right=0, replacement=replacement, select_start=0, select_end=len(replacement))


def apply_caret_marker(before: str, selected: str, after: str) -> MarkerEdit:
    """`^`-Taste: Präfix-Hochstellung, einzige Stufe -- erneuter Druck entfernt sie wieder."""
    wrapped, strip_left, strip_right = _prefix_wrapped(before, selected, after, _SUPERSCRIPT_CHAR)
    if wrapped:
        return MarkerEdit(
            strip_left=strip_left,
            strip_right=strip_right,
            replacement=selected,
            select_start=0,
            select_end=len(selected),
        )

    return _wrap_prefix(_SUPERSCRIPT_CHAR, selected)


def apply_backtick_marker(before: str, selected: str, after: str, is_multiline: bool) -> MarkerEdit:
    """`` ` ``-Taste: Inline-Code-Toggle bei einzeiliger Auswahl, Fenced-Block-Einfügung bei mehrzeiliger.

    Mehrzeilig wird nur EINGEFÜGT (kein Entfernen eines bestehenden Blocks
    in dieser ersten Version -- siehe Plan).
    """
    if is_multiline:
        replacement = f"{_FENCED_CODE_DELIMITER}\n{selected}\n{_FENCED_CODE_DELIMITER}"
        inner_start = len(_FENCED_CODE_DELIMITER) + 1
        return MarkerEdit(
            strip_left=0,
            strip_right=0,
            replacement=replacement,
            select_start=inner_start,
            select_end=inner_start + len(selected),
        )

    if before.endswith(_CODE_DELIMITER) and after.startswith(_CODE_DELIMITER):
        return MarkerEdit(strip_left=1, strip_right=1, replacement=selected, select_start=0, select_end=len(selected))

    replacement = f"{_CODE_DELIMITER}{selected}{_CODE_DELIMITER}"
    return MarkerEdit(strip_left=0, strip_right=0, replacement=replacement, select_start=1, select_end=1 + len(selected))


@dataclass(frozen=True)
class MarkerKeyAction:
    """Eine Marker-Taste: Taste, Menübeschriftung und Regel aus einer Quelle.

    Taste (`editor_commands.build_editor_commands`), Menü „Bearbeiten → Formatieren“
    und Shortcut-Übersicht lesen nur diese Tabelle.

    Attributes:
        name: Stabiler Name, zugleich Endung der Binding-ID `editor.marker.<name>`.
        marker_char: Das Markierungszeichen, zugleich die Taste (aus `MARKER_SPECS` bzw.
            `_MATH_DELIMITER`). Nicht `char`, damit es nie wie das rohe Tk-Feld
            `event.char` aussieht (Guard `tk_usage_guard`, Regel `event-field`).
        label: Menü- und Übersichtstext; beschreibt die Stufen der Taste.
        apply: `(before, selected, after, is_multiline) -> MarkerEdit`. Leere
            Auswahl (nur Menü) liefert das leere Paar mit dem Cursor in der Mitte;
            ein erneuter Aufruf eskaliert bzw. entfernt wie mit Auswahl.
    """

    name: str
    marker_char: str
    label: str
    apply: Callable[[str, str, str, bool], MarkerEdit]


MARKER_KEY_ACTIONS: tuple[MarkerKeyAction, ...] = (
    MarkerKeyAction("star", _STAR_SPEC.key, "Kursiv / Fett", lambda b, s, a, _m: apply_star_marker(b, s, a)),
    MarkerKeyAction("underscore", _UNDERSCORE_SPEC.key, "Kursiv / Unterstrichen", lambda b, s, a, _m: apply_underscore_marker(b, s, a)),
    MarkerKeyAction("equal", _HIGHLIGHT_DELIMITER[0], "Hervorheben", lambda b, s, a, _m: apply_highlight_marker(b, s, a)),
    MarkerKeyAction("bar", _SPOILER_DELIMITER[0], "Spoiler", lambda b, s, a, _m: apply_pipe_marker(b, s, a)),
    MarkerKeyAction("dollar", _MATH_DELIMITER, "Formel", lambda b, s, a, _m: apply_dollar_marker(b, s, a)),
    MarkerKeyAction("backtick", _CODE_DELIMITER, "Code / Codeblock", apply_backtick_marker),
    MarkerKeyAction("caret", _SUPERSCRIPT_CHAR, "Hochstellen", lambda b, s, a, _m: apply_caret_marker(b, s, a)),
    MarkerKeyAction("tilde", _SUBSCRIPT_CHAR, "Tiefstellen / Durchstreichen", lambda b, s, a, _m: apply_tilde_marker(b, s, a)),
)
"""Alle Formatierungs-Tasten in Menüreihenfolge (`%` steht getrennt: `COMMENT_KEY`)."""

MARKER_KEY_ACTION_BY_NAME = {action.name: action for action in MARKER_KEY_ACTIONS}

COMMENT_KEY = _COMMENT_DELIMITER[0]
"""Taste für Aus-/Einkommentieren (`%`, aus `MARKER_SPECS`)."""

COMMENT_LABEL = "Aus-/Einkommentieren"
"""Menü- und Übersichtstext der Kommentar-Taste."""

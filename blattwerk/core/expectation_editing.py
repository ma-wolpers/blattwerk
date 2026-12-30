"""Erwartungen einer Klausur ändern: alter Text + gewünschte Einträge -> neuer Text (rein, schreibt nichts).

Für Programme, die einen Erwartungshorizont bearbeiten, ohne Blattwerks
Schreibweise zu kennen (Korrektor, über `blattwerk.api` und den Schulpiloten). Sie
bekommen je Ziel die Einträge mit Rohtext und Werten (`read_source_targets`)
und schicken je geändertem Ziel die **vollständige** gewünschte Liste zurück:

* Ein Eintrag mit ``index`` ist ein vorhandener (Position im Ziel, wie im
  Manifest), einer ohne ist neu; ein fehlender ist gelöscht.
* Vorhandene behalten ihre Reihenfolge, neue stehen dahinter. Die Position in
  der Anfrage ist danach der neue ``index`` - darauf verlässt sich der Korrektor
  beim Umhängen seiner Häkchen.

  GRENZE: kein Umsortieren; der Editor des Korrektors bietet es nicht an.

**Was gleich bleibt:** Zeilen unveränderter Einträge, Nummern, Leerzeilen und
Zeilenenden sind zeichengleich. Ein geänderter Eintrag wird neu geschrieben,
seine Klammer nur, wenn sich ihre Werte ändern. Kommentare zwischen
Erwartungen bleiben; einer direkt vor einer gelöschten Erwartung geht mit ihr.

**Einträge ohne Punkte** enden erst am Blockende (`expectation_structure`).
Folgt einer ohne eigene Nummer, beginnt deshalb ein weiterer Block mit
demselben Kopf; Blattwerk führt Blöcke eines Ziels zusammen.

**Gegenprobe:** Der neue Text wird wieder gelesen. Die geänderten Ziele müssen
genau die gewünschten Einträge ergeben, alle übrigen Ziele und Blöcke die
alten. Sonst `ExpectationEditError` - das fängt Eingaben ab, die Blattwerk
anders liest (``:::``, eine Nummer am Anfang, eine Punktklammer am Ende).
Danach entscheiden die normalen Diagnosen (`blocking_diagnostics`), z. B.
PK002, wenn die Summe nicht zur Aufgabe passt.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from .blatt_validator import blocking_diagnostics, inspect_markdown_text
from .exam_manifest import EXAM_TYPE
from .expectation_items import EXPECTATION_BLOCK
from .expectation_kinds import EXPECTATION_KINDS, kind_by_key
from .expectation_source import SourceBlock, SourceEntry, SourceTarget, TargetKey, document_blocks, read_source_targets
from .points_suffix import format_points_suffix

_FENCE = "```"
_PATH_RE = re.compile(r"[a-z]")
_KIND_KEYS = frozenset(kind.key for kind in EXPECTATION_KINDS)


@dataclass(frozen=True)
class ItemEdit:
    """Eine gewünschte Erwartung; ``index`` = bisherige Position im Ziel, ``None`` = neu."""

    index: int | None
    text: str
    points: Decimal | None = None
    path: str | None = None
    cap: Decimal | None = None
    kind: str | None = None

    @property
    def clean_text(self) -> str:
        """Der Text ohne Leerraum am Rand, mit einheitlichen Zeilenumbrüchen."""
        return self.text.replace("\r\n", "\n").replace("\r", "\n").strip()

    @property
    def values(self) -> tuple:
        """Die Angaben der Punktklammer."""
        return self.points, self.path, self.cap, self.kind


@dataclass(frozen=True)
class TargetEdit:
    """Die vollständige gewünschte Liste eines Ziels."""

    key: TargetKey
    items: tuple[ItemEdit, ...]


@dataclass(frozen=True)
class EditedExam:
    """Ergebnis: neuer Text und die Warnungen, die erst durch die Änderung entstanden sind."""

    text: str
    warnings: tuple[str, ...] = ()


class ExpectationEditError(ValueError):
    """Die Änderung geht so nicht; deutsche Meldung, nichts wurde verändert.

    Attributes:
        key: Betroffenes Ziel, falls eindeutig.
        position: Position des betroffenen Eintrags in der Anfrage, falls eindeutig.
    """

    def __init__(self, message: str, key: TargetKey | None = None, position: int | None = None) -> None:
        super().__init__(message)
        self.key, self.position = key, position


def edit_expectations(text: str, edits: Sequence[TargetEdit]) -> EditedExam:
    """Wendet ``edits`` auf den Klausurtext an (Vertrag in der Moduldoku).

    Args:
        text: Dateiinhalt samt Frontmatter; Zeilenenden dürfen CRLF sein.
        edits: Höchstens eine Liste je Ziel; nicht genannte Ziele bleiben.

    Raises:
        ExpectationEditError: Unbekanntes Ziel, unbrauchbare Angaben, Gegenprobe
            nicht bestanden oder blockierende Diagnosen im neuen Text.
    """
    if len({edit.key for edit in edits}) != len(edits):
        raise ExpectationEditError("Eine Aufgabe kommt in der Änderung doppelt vor.")
    windows_lines = "\n" in text and text.count("\r\n") == text.count("\n")
    source = text.replace("\r\n", "\n") if windows_lines else text
    lines = source.split("\n")
    targets = {target.key: target for target in read_source_targets(source)}
    replacements: list[tuple[int, int, list[str]]] = []
    for edit in edits:
        target = targets.get(edit.key)
        if target is None:
            raise ExpectationEditError(f"Die Klausur hat keine Aufgabe {edit.key.code}.", edit.key)
        _check_items(edit, target)
        replacements.extend(_target_replacements(lines, target, edit))
    for start, stop, new_lines in sorted(replacements, key=lambda item: item[:2], reverse=True):
        lines[start:stop] = new_lines
    result = "\n".join(lines)
    _verify(source, result, targets, edits)
    warnings = _checked_warnings(source, result)
    return EditedExam(result.replace("\n", "\r\n") if windows_lines else result, warnings)


def _check_items(edit: TargetEdit, target: SourceTarget) -> None:
    """Angaben prüfen, die kein Text ausdrücken kann: Reihenfolge, leerer Text, unmögliche Wertekombinationen."""
    known = [item.index for item in edit.items if item.index is not None]
    if known != sorted(set(known)) or any(not 0 <= index < len(target.entries) for index in known):
        raise ExpectationEditError("Die vorhandenen Erwartungen passen nicht zur Datei.", edit.key)
    if any(item.index is not None for item in edit.items[len(known):]):
        raise ExpectationEditError("Neue Erwartungen stehen hinter den vorhandenen.", edit.key)
    for position, item in enumerate(edit.items):
        if not item.clean_text and (item.index is None or target.entries[item.index].text):
            raise ExpectationEditError("Der Text fehlt.", edit.key, position)
        if item.points is None and any(value is not None for value in item.values):
            raise ExpectationEditError("Weg, Höchstwert und Art brauchen eine Punktzahl.", edit.key, position)
        if (item.path is not None and not _PATH_RE.fullmatch(item.path)) or (item.kind is not None and item.kind not in _KIND_KEYS):
            raise ExpectationEditError("Diesen Weg oder diese Art gibt es nicht.", edit.key, position)
        if item.cap is not None and (item.path or item.points < 0):
            raise ExpectationEditError("Eine Auswahl kann weder ein Weg noch ein Abzug sein.", edit.key, position)


def _target_replacements(lines: Sequence[str], target: SourceTarget, edit: TargetEdit) -> list[tuple[int, int, list[str]]]:
    """Ersetzungen ``(Start, Ende, neue Zeilen)`` für ein Ziel; ein unveränderter Block ergibt keine."""
    kept = {item.index: item for item in edit.items if item.index is not None}
    new = [_rendered(item) for item in edit.items if item.index is None]
    if not target.blocks:
        if not new:
            return []
        body = _joined_entries(f":::{EXPECTATION_BLOCK}", new)
        start = target.anchor_line + 1
        gap = [""] if start < len(lines) and lines[start].strip() else []
        return [(start, start, ["", f":::{EXPECTATION_BLOCK}", *body, ":::", *gap])]
    result, first_index = [], 0
    for number, block in enumerate(target.blocks):
        wanted = [kept.get(first_index + offset) for offset in range(len(block.entries))]
        first_index += len(block.entries)
        added = new if number == len(target.blocks) - 1 else []
        if added or any(item is None or _is_changed(entry, item) for entry, item in zip(block.entries, wanted)):
            result.append(_block_replacement(lines, block, wanted, added))
    return result


def _is_changed(entry: SourceEntry, item: ItemEdit) -> bool:
    """Ob der gewünschte Eintrag vom vorhandenen abweicht (Text oder Angaben der Klammer)."""
    return item.clean_text != entry.text or item.values != _values(entry)


def _values(entry: SourceEntry) -> tuple:
    """Die Angaben der Punktklammer eines vorhandenen Eintrags (Gegenstück zu `ItemEdit.values`)."""
    return entry.item.points, entry.item.path, entry.item.cap, entry.item.kind


@dataclass(frozen=True)
class _Written:
    """Ein fertig geschriebener Eintrag.

    Attributes:
        lines: Seine Zeilen samt Leer- und Kommentarzeilen davor.
        pointed: Er endet mit einer Punktklammer (und damit von selbst).
        labelled: Er beginnt mit einer Nummer und beendet so einen Vorgänger ohne Punkte.
    """

    lines: list[str]
    pointed: bool
    labelled: bool = False


def _block_replacement(lines: Sequence[str], block: SourceBlock, wanted: Sequence[ItemEdit | None], added: Sequence[_Written]) -> tuple[int, int, list[str]]:
    """Den Block neu zusammensetzen; bleibt keine Erwartung (und kein Kommentar) übrig, entfällt er samt einer Leerzeile."""
    written: list[_Written] = []
    position = block.open_line + 1
    for entry, item in zip(block.entries, wanted):
        gap = list(lines[position:entry.first])
        position = entry.last + 1
        if item is None:
            continue
        if _is_changed(entry, item):
            own = _rendered(item, entry)
        else:
            own = _Written(list(lines[entry.first : entry.last + 1]), bool(entry.suffix), bool(entry.prefix))
        comment_before = any(line.strip() for line in gap)
        written.append(_Written(gap + own.lines, own.pointed, own.labelled and not comment_before))
    tail = list(lines[position : block.close_line])
    header = lines[block.open_line]
    if not written and not added and not any(line.strip() for line in tail):
        stop = block.close_line + 1
        blank_around = block.open_line > 0 and not lines[block.open_line - 1].strip() and stop < len(lines) and not lines[stop].strip()
        return block.open_line, stop + int(blank_around), []
    if block.open_line == block.close_line:  # `:::expectation :::` gets a body
        header = header.rstrip().removesuffix(":::").rstrip()
    entries = [*written, *added]
    body = _joined_entries(header, entries)
    if entries and not entries[-1].pointed and any(line.strip() for line in tail):  # a comment must not join the entry
        body += [":::", "", header]
    return block.open_line, block.close_line + 1, [header, *body, *tail, ":::"]


def _joined_entries(header: str, entries: Sequence[_Written]) -> list[str]:
    """Die Zeilen der Einträge; nach einem ohne Punkte beginnt vor einem ohne Nummer ein neuer Block (siehe Moduldoku)."""
    result: list[str] = []
    for previous, entry in zip([None, *entries], entries):
        if previous is not None and not previous.pointed and not entry.labelled:
            result += [":::", "", header]
        result += entry.lines
    return result


def _rendered(item: ItemEdit, entry: SourceEntry | None = None) -> _Written:
    """Einen neuen oder geänderten Eintrag schreiben.

    Vom alten Eintrag bleiben Nummer, eine unveränderte Klammer und ein
    Typ-Token, das weiter gilt. Die Klammer steht hinter dem Text; in einer
    eigenen Zeile nur, wenn sie das schon tat oder der Text mit einem Codezaun endet.
    """
    lines = item.clean_text.split("\n")
    if entry is not None:
        lines[0] = entry.prefix + lines[0]
    if item.points is None:
        return _Written(lines, False, bool(entry and entry.prefix))
    if entry is not None and item.values == _values(entry):
        suffix = entry.suffix
    else:
        same_kind = entry is not None and item.kind == entry.item.kind
        token = entry.kind_token if same_kind else (kind_by_key(item.kind).abbreviation if item.kind else None)
        suffix = format_points_suffix(item.points, path=item.path, cap=item.cap, kind_token=token)
    if (entry is not None and entry.suffix_on_own_line) or lines[-1].strip().startswith(_FENCE):
        lines.append(suffix)
    else:
        lines[-1] = f"{lines[-1].rstrip()} {suffix}"
    return _Written(lines, True, bool(entry and entry.prefix))


def _verify(old_text: str, new_text: str, old: dict[TargetKey, SourceTarget], edits: Sequence[TargetEdit]) -> None:
    """Die Gegenprobe (siehe Moduldoku)."""
    new = {target.key: target for target in read_source_targets(new_text)}
    wanted = {key: [(entry.text, *_values(entry)) for entry in target.entries] for key, target in old.items()}
    for edit in edits:
        wanted[edit.key] = [(item.clean_text, *item.values) for item in edit.items]
    found_all = {key: [(entry.text, *_values(entry)) for entry in target.entries] for key, target in new.items()}
    for edit in edits:
        found = found_all.get(edit.key, [])
        if found != wanted[edit.key]:
            pairs = zip(found, wanted[edit.key])
            position = next((number for number, (is_, should) in enumerate(pairs) if is_ != should), max(0, min(len(found), len(edit.items)) - 1))
            raise ExpectationEditError(
                "Blattwerk würde diese Erwartung anders lesen als eingegeben. Nicht möglich sind „:::“ in einer eigenen Zeile, "
                "eine Nummer wie „1.“ am Zeilenanfang und eine Punktklammer am Zeilenende.", edit.key, position)
    if found_all != wanted or _other_blocks(new_text) != _other_blocks(old_text):
        raise ExpectationEditError("Die Änderung würde andere Teile der Klausur verändern.")


def _other_blocks(text: str) -> list[tuple[str, dict, str]]:
    """Alles außer Erwartungen, zum Vergleich vorher/nachher.

    Rohtext beiderseits eines entfallenen oder neuen Blocks zählt zusammen,
    und Leerraum darin nicht (die Änderung fügt Leerzeilen ein).
    """
    result: list[tuple[str, dict, str]] = []
    for kind, options, content in document_blocks(text):
        if kind == EXPECTATION_BLOCK:
            continue
        if kind == "raw":
            content = " ".join(content.split())
            if not content:
                continue
            if result and result[-1][0] == "raw":
                result[-1] = ("raw", {}, f"{result[-1][2]} {content}")
                continue
        result.append((kind, options, content))
    return result


def _checked_warnings(old_text: str, new_text: str) -> tuple[str, ...]:
    """Neue Warnungen des neuen Texts; blockierende Diagnosen werden zum `ExpectationEditError`."""
    diagnostics = inspect_markdown_text(new_text, document_type=EXAM_TYPE).diagnostics
    blocking = blocking_diagnostics(diagnostics)
    if blocking:
        raise ExpectationEditError("\n".join(diagnostic.message for diagnostic in blocking[:3]))
    before = {(item.code, item.message) for item in inspect_markdown_text(old_text, document_type=EXAM_TYPE).diagnostics}
    return tuple(item.message for item in diagnostics if (item.code, item.message) not in before)

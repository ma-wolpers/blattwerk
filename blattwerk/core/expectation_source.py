"""Erwartungen im Quelltext: wo steht welche Erwartung, und wie lautet ihr Rohtext (rein, nur lesend).

`expectation_items` sagt, *was* eine Erwartung ist (Text, Punkte, Weg …); hier
kommt dazu, *wo* sie steht: Zeilen der Datei je Block und Eintrag. Beides
beruht auf denselben Zerlegern (`parse_blocks`, `collect_expectation_targets`,
`classify_expectations`), es gibt keine zweite Grammatik. Genutzt von
`expectation_editing`.

Ein Ziel heißt nach außen `TargetKey`: der Code wie im Klausur-Manifest
(``"2A"``, ``"3"``); ``notes=True`` meint die Erwartungen der ganzen Aufgabe
bei einer Aufgabe *mit* Teilaufgaben (``task_expectations`` im Manifest).

Zuordnung Block -> Dateizeilen: Der n-te Block eines Typs in `parse_blocks` ist
der n-te Kopf dieses Typs in `scan_block_lines` (beide folgen denselben
Blockregeln). Ein Block ohne Schlusszeile ist für den Parser Rohtext und wird
auch hier übersprungen.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from .block_line_scan import LineKind, scan_block_lines
from .exam_manifest import unit_code
from .expectation_items import EXPECTATION_BLOCK, ExpectationItem, collect_expectation_targets, parse_expectation_items
from .expectation_structure import ExpectationEntry, classify_expectations
from .frontmatter import content_after_frontmatter
from .inline_markup.spans import COMMENT_PATTERN
from .blatt_kern_shared import parse_blocks
from .points_model import iter_units
from .points_suffix import SUFFIX_VALID, parse_points_suffix

_NOT_LINE_BREAK = re.compile(r"[^\n]")


@dataclass(frozen=True)
class TargetKey:
    """Ein Ziel von Erwartungen: Code wie im Manifest; ``notes`` = Aufgabenebene einer Aufgabe mit Teilaufgaben."""

    code: str
    notes: bool = False


@dataclass(frozen=True)
class SourceEntry:
    """Eine Erwartung mit ihrer Stelle in der Datei.

    Attributes:
        item: Die gelesene Erwartung (Werte aus `expectation_items`).
        text: Rohtext in Blattwerk-Schreibweise, ohne Nummer und ohne gültige
            Punktklammer; Kommentare und Zeilenumbrüche bleiben.
        first, last: 0-basierte Dateizeilen (beide eingeschlossen).
        prefix: Was vor dem Rohtext in der ersten Zeile steht (Nummer ``"1. "``), sonst leer.
        suffix: Punktklammer wie geschrieben, sonst leer.
        kind_token: Typ-Token wie geschrieben (auch ein unbekanntes) oder ``None``.
        suffix_on_own_line: Die Klammer steht allein in der letzten Zeile.
    """

    item: ExpectationItem
    text: str
    first: int
    last: int
    prefix: str = ""
    suffix: str = ""
    kind_token: str | None = None
    suffix_on_own_line: bool = False


@dataclass(frozen=True)
class SourceBlock:
    """Ein `:::expectation`-Block: 0-basierte Dateizeilen von Kopf und Schluss (gleich bei `:::expectation :::`)."""

    open_line: int
    close_line: int
    entries: tuple[SourceEntry, ...]


@dataclass(frozen=True)
class SourceTarget:
    """Ein Ziel mit seinen Blöcken; ``anchor_line`` = letzte Zeile des (Teil-)Aufgabenblocks, dem es gehört."""

    key: TargetKey
    anchor_line: int
    blocks: tuple[SourceBlock, ...]

    @property
    def entries(self) -> tuple[SourceEntry, ...]:
        """Alle Erwartungen in Dokumentreihenfolge; die Position ist der ``index`` im Manifest."""
        return tuple(entry for block in self.blocks for entry in block.entries)


def document_blocks(text: str) -> list[tuple[str, dict, str]]:
    """Die Blockliste, auf der auch das Klausur-Manifest beruht (Inhalt hinter dem Frontmatter)."""
    content, _line = content_after_frontmatter(text)
    return parse_blocks(content.strip())


def read_source_targets(text: str) -> list[SourceTarget]:
    """Alle Ziele der Klausur in Dokumentreihenfolge, auch solche ohne Erwartungen.

    Je Aufgabe ohne Teilaufgaben ein Ziel, sonst je Teilaufgabe eines und
    davor das Ziel der Aufgabenebene (``notes=True``).
    """
    blocks = document_blocks(text)
    lines = text.split("\n")
    places = _block_lines(text, blocks)
    found = {(target.unit_index, target.subtask_position): target for target in collect_expectation_targets(blocks)[0]}
    result = []
    for unit_index, unit in enumerate(iter_units(blocks)):
        levels = [(None, unit.block_index, TargetKey(unit_code(unit.number, None), notes=bool(unit.subtasks)))]
        levels += [(position, sub.block_index, TargetKey(unit_code(unit.number, sub.letter))) for position, sub in enumerate(unit.subtasks)]
        for position, anchor, key in levels:
            target = found.get((unit_index, position))
            source_blocks = [_source_block(lines, places[index], blocks[index][2]) for index in (target.block_indices if target else ())]
            result.append(SourceTarget(key, places[anchor][1], tuple(source_blocks)))
    return result


def _block_lines(text: str, blocks: Sequence[tuple[str, dict, str]]) -> dict[int, tuple[int, int]]:
    """Blockindex -> 0-basierte (Kopfzeile, Schlusszeile) für Aufgaben, Teilaufgaben und Erwartungen (siehe Moduldoku)."""
    scan = scan_block_lines(text)
    headers: dict[str, list[tuple[int, int]]] = {}
    for line in scan.headers:
        close = line.number if line.kind is LineKind.SELF_CLOSING else scan.spans[line.span].close_line
        if close is not None:
            headers.setdefault(line.header_type, []).append((line.number - 1, close - 1))
    wanted = {"task", "subtask", EXPECTATION_BLOCK}
    return {index: headers[block_type].pop(0) for index, (block_type, _options, _content) in enumerate(blocks) if block_type in wanted}


def _source_block(lines: Sequence[str], place: tuple[int, int], content: str) -> SourceBlock:
    """Der Block an ``place`` mit seinen Einträgen; Items und Einträge entsprechen einander der Reihe nach."""
    entries = classify_expectations(content).entries
    items = parse_expectation_items(content)
    first_content_line = place[0] + 1
    return SourceBlock(*place, tuple(_source_entry(lines, first_content_line, entry, item) for entry, item in zip(entries, items, strict=True)))


def _source_entry(lines: Sequence[str], offset: int, entry: ExpectationEntry, item: ExpectationItem) -> SourceEntry:
    """Eintrag mit Dateizeilen, Nummern-Vorspann und abgetrennter Punktklammer."""
    first, last = offset + entry.line_numbers[0], offset + entry.line_numbers[-1]
    prefix = lines[first].rstrip("\r")
    prefix = prefix[: len(prefix) - len(entry.lines[0])]
    text, suffix, token, own_line = _split_suffix("\n".join(entry.lines))
    return SourceEntry(item, text, first, last, prefix, suffix, token, own_line)


def _split_suffix(raw: str) -> tuple[str, str, str | None, bool]:
    """``(Text, Klammer, Typ-Token, Klammer allein in der Zeile)`` eines Eintrags.

    Kommentare werden vor der Suche durch gleich viele Leerzeichen ersetzt, so
    gelten die Fundstellen auch im Rohtext; ein Kommentar *hinter* der Klammer
    bleibt am Text. Eine unlesbare Klammer ist Text (wie in `expectation_items`).
    """
    blanked = COMMENT_PATTERN.sub(lambda match: _NOT_LINE_BREAK.sub(" ", match[0]), raw).rstrip()
    line_start = blanked.rfind("\n") + 1
    suffix = parse_points_suffix(blanked[line_start:])
    if suffix.status != SUFFIX_VALID:
        return raw.strip(), "", None, False
    start, end = line_start + suffix.span[0], line_start + suffix.span[1]
    text = f"{raw[:start].rstrip()}{raw[end:].rstrip()}".strip()
    return text, raw[start:end], suffix.kind_token, line_start > 0 and not raw[line_start:start].strip()

"""Aussagen eines `:::selfcheck`-Blocks und ihre Aufgabenverweise -- einzige Quelle.

Ein Eintrag besteht aus der Aussage (Listenzeile), optional einer Erklärung in
einfacher Sprache (eingerückte Folgezeilen ohne Aufzählungszeichen) und optional
Verweisen auf Aufgaben (``-> id1, id2`` am Ende der Aussage). Die Verweise nennen
die `id=` von `:::task`/`:::subtask`; erst `annotate_selfcheck_task_references`
macht daraus die sichtbaren Nummern ("2", "4b"), und zwar aus derselben
Nummerierung, die auch die Aufgabenköpfe tragen (`assign_task_numbers`,
`annotate_standalone_subtasks`). So bleiben die Verweise beim Umsortieren richtig.

Renderer (`answer_special_selfcheck`), Validator (`AN050`, `TR001`) und die
Annotation lesen die Einträge alle über `parse_selfcheck_items`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .document_language import label

TASK_REF_SEPARATOR = " -> "
"""Trennt die Aussage von den Aufgaben-ids (letztes Vorkommen in der Zeile)."""

TASK_REF_LABELS_OPTION = "_task_ref_labels"
"""Interne Option: sichtbarer Verweistext je Eintrag (Tupel, gleiche Reihenfolge)."""

TASK_REF_HEADER_OPTION = "_task_ref_header"
"""Interne Option: Spaltenüberschrift der Verweisspalte in der Dokumentsprache."""

UNRESOLVED_TASK_REF = "?"
"""Sichtbarer Platzhalter für eine unbekannte id (der Validator meldet `TR001`)."""

_BULLET_PATTERN = re.compile(r"^[-*+]\s+(.*)$")
_REFERENCING_BLOCK_TYPES = frozenset({"task", "subtask"})
TASK_REF_BLOCK_TYPES = frozenset({"selfcheck", "learningladder"})
"""Blöcke, deren Einträge mit ``-> id`` auf Aufgaben verweisen (gleiche Syntax, ein Parser)."""


@dataclass(frozen=True)
class SelfcheckItem:
    """Ein Eintrag einer Selbsteinschätzung.

    Attributes:
        statement: Aussage (Markdown, ohne Verweisteil).
        explanation: Erklärung in einfacher Sprache oder ``""``.
        task_ids: referenzierte Aufgaben-ids in Quellreihenfolge (ggf. leer).
    """

    statement: str
    explanation: str
    task_ids: tuple[str, ...]


def _split_task_refs(text):
    """Trennt ``"Aussage -> a, b"`` in ``("Aussage", ("a", "b"))``.

    Maßgeblich ist das *letzte* ``" -> "``, damit ein Pfeil in der Aussage selbst
    stehen bleiben kann. Ohne Trenner bleiben die ids leer.
    """
    head, separator, tail = text.rpartition(TASK_REF_SEPARATOR)
    if not separator:
        return text.strip(), ()
    task_ids = tuple(part.strip() for part in tail.split(",") if part.strip())
    return head.strip(), task_ids


def parse_selfcheck_items(content):
    """Liest die Einträge eines `:::selfcheck`-Blocks.

    Regeln je nicht-leerer Zeile:
    - ``- …``/``* …``/``+ …`` beginnt einen neuen Eintrag;
    - eine eingerückte Zeile ohne Aufzählungszeichen direkt nach einem Eintrag
      ergänzt dessen Erklärung (mehrere Zeilen werden mit Leerzeichen verbunden);
    - jede andere Zeile ist ein eigener Eintrag (bisherige Schreibweise ohne
      Aufzählungszeichen bleibt gültig).

    Args:
        content: Rohinhalt des Blocks.

    Returns:
        Liste von `SelfcheckItem` in Quellreihenfolge (leer bei leerem Inhalt).

    Example:
        >>> items = parse_selfcheck_items("- Ich kann X. -> a, b\\n  Das heißt: Y.")
        >>> items[0].statement, items[0].explanation, items[0].task_ids
        ('Ich kann X.', 'Das heißt: Y.', ('a', 'b'))
    """
    entries = []  # je Eintrag: [Aussagezeile, Erklärungsteile]
    for raw_line in (content or "").splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        bullet_match = _BULLET_PATTERN.match(stripped)
        is_continuation = not bullet_match and raw_line[:1].isspace() and entries
        if is_continuation:
            entries[-1][1].append(stripped)
            continue
        text = bullet_match.group(1).strip() if bullet_match else stripped
        if text:
            entries.append([text, []])

    items = []
    for text, explanation_parts in entries:
        statement, task_ids = _split_task_refs(text)
        items.append(SelfcheckItem(statement, " ".join(explanation_parts), task_ids))
    return items


def task_reference_labels(blocks):
    """Ordnet jeder `id=` einer Aufgabe/Teilaufgabe ihre sichtbare Nummer zu.

    Erwartet Blöcke *nach* `assign_task_numbers` und `annotate_standalone_subtasks`
    (dort entstehen `_auto_number` und `_subtask_letter`). Eine Aufgabe ohne
    `_auto_number` (einzige Aufgabe des Dokuments) heißt "1"; eine Teilaufgabe
    erbt die Nummer ihrer Aufgabe und hängt ihren Buchstaben an ("4b"). Bei
    doppelten ids gewinnt die erste (der Validator meldet `TR002`).

    Args:
        blocks: `(block_type, options, content)`-Tupel.

    Returns:
        ``{id: Nummerntext}``.
    """
    labels = {}
    task_counter = 0
    current_task_number = ""
    for block_type, options, _content in blocks:
        options = options or {}
        if block_type == "task":
            task_counter += 1
            current_task_number = str(options.get("_auto_number") or task_counter)
            number_text = current_task_number
        elif block_type == "subtask":
            number_text = f"{current_task_number}{options.get('_subtask_letter') or ''}"
        else:
            continue
        task_id = str(options.get("id") or "").strip()
        if task_id and task_id not in labels:
            labels[task_id] = number_text
    return labels


def _format_reference_text(task_ids, labels_by_id):
    """Verweistext eines Eintrags, z. B. ``"2, 4b"`` (unbekannte ids als ``"?"``)."""
    return ", ".join(labels_by_id.get(task_id, UNRESOLVED_TASK_REF) for task_id in task_ids)


def annotate_selfcheck_task_references(blocks, language):
    """Löst die Aufgabenverweise aller Blöcke aus `TASK_REF_BLOCK_TYPES` in Nummern auf.

    Setzt an Blöcken mit mindestens einem Verweis die internen Optionen
    `TASK_REF_LABELS_OPTION` (Verweistext je Eintrag) und `TASK_REF_HEADER_OPTION`
    (Spaltenüberschrift in `language`). Blöcke ohne Verweise bleiben unverändert,
    damit bestehende Selbsteinschätzungen genauso aussehen wie bisher.

    Args:
        blocks: Blöcke nach der Aufgabennummerierung (siehe `task_reference_labels`).
        language: Dokumentsprache der Spaltenüberschrift.

    Returns:
        Neue Blockliste.
    """
    labels_by_id = None
    annotated = []
    for block_type, options, content in blocks:
        if block_type not in TASK_REF_BLOCK_TYPES:
            annotated.append((block_type, options, content))
            continue
        items = parse_selfcheck_items(content)
        if not any(item.task_ids for item in items):
            annotated.append((block_type, options, content))
            continue
        if labels_by_id is None:
            labels_by_id = task_reference_labels(blocks)
        updated_options = dict(options or {})
        updated_options[TASK_REF_LABELS_OPTION] = tuple(
            _format_reference_text(item.task_ids, labels_by_id) for item in items
        )
        updated_options[TASK_REF_HEADER_OPTION] = label("selfcheck_task_refs", language)
        annotated.append((block_type, updated_options, content))
    return annotated


def referenceable_block_types():
    """Blocktypen, deren `id=` ein Selbsteinschätzungs-Eintrag nennen darf."""
    return _REFERENCING_BLOCK_TYPES

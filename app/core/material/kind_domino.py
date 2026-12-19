"""Unterart Domino: Paare werden zu einer geschlossenen Kette aus zweigeteilten Karten.

**Kette (Ring):** Die Paare (`pairs.parse_pairs`) werden mit dem Startwert
`mischen` in eine Reihenfolge c₁ … cₙ gebracht (`chain_order`). Karte k zeigt
links die *Antwort* von cₖ₋₁ und rechts die *Aufgabe* von cₖ; Karte 1 trägt
links die Antwort von cₙ -- so schließt sich der Kreis, man kann bei jeder
Karte anfangen.

**Druckreihenfolge:** Würden die Karten in Kettenreihenfolge gedruckt, stünde
die Lösung auf dem Bogen schon nebeneinander. `print_order` mischt deshalb
erneut, mit eigenem, aus `mischen` abgeleitetem Startwert, und verwirft ab
vier Karten jede Reihenfolge, die die Kette vor- oder rückwärts abbildet.
Beide Schritte sind deterministisch: gleiche Quelle, gleiche PDF -- die
Vorschau zeigt genau, was gedruckt wird.

**Übersicht:** die Lösungskette als Tabelle in Kettenreihenfolge
(`overview_html`), aus derselben `chain_order` berechnet wie die Karten.
"""

from __future__ import annotations

from random import Random

from ..blatt_validator_types import BuildDiagnostic
from ..text_block_html import render_cell_text
from .model import Card, Section
from .options import MaterialOptions
from .overview import OverviewInput, overview_document, sheet_summary
from .pairs import Pair, parse_pairs
from .sheet import face_from_text

MIN_PAIRS = 3
"""Weniger Paare ergeben keine sinnvolle Kette (bei zweien liegt die Lösung auf der Hand)."""

_MAX_PRINT_SHUFFLES = 100
"""Obergrenze der Mischversuche gegen eine verräterische Druckreihenfolge (praktisch nie nötig)."""


def chain_order(pairs: tuple[Pair, ...], seed: int) -> tuple[Pair, ...]:
    """Die Paare in Kettenreihenfolge, gemischt mit dem Startwert `seed`.

    `random.Random` mit ganzzahligem Startwert liefert auf allen Rechnern und
    Python-Läufen dieselbe Folge (unabhängig von `PYTHONHASHSEED`).
    """
    order = list(pairs)
    Random(seed).shuffle(order)
    return tuple(order)


def chain_cards(chain: tuple[Pair, ...]) -> tuple[tuple[str, str], ...]:
    """Die Kartenhälften (links Antwort des Vorgängers, rechts eigene Aufgabe) in Kettenreihenfolge."""
    return tuple((chain[index - 1].answer, pair.task) for index, pair in enumerate(chain))


def _mirrors_chain(order: list[int]) -> bool:
    """Ob eine Druckreihenfolge die Kette (vorwärts oder rückwärts, beliebiger Start) nachbildet."""
    count = len(order)
    steps = {(order[index + 1] - order[index]) % count for index in range(count - 1)}
    return steps in ({1}, {count - 1})


def print_order(count: int, seed: int) -> tuple[int, ...]:
    """Reihenfolge der Kettenkarten auf den Druckbögen (Indizes in die Kette).

    Eigener Startwert (Text aus `seed`), damit die Druckmischung nicht von
    der Kettenmischung abhängt. Ab vier Karten wird jede Reihenfolge
    verworfen, die die Kette abbildet (`_mirrors_chain`); bei drei Karten ist
    jede Reihenfolge eine solche Abbildung, dort gilt die erste.
    """
    rng = Random(f"{seed}:druck")
    order = list(range(count))
    for _attempt in range(_MAX_PRINT_SHUFFLES):
        rng.shuffle(order)
        if count < 4 or not _mirrors_chain(order):
            break
    return tuple(order)


def build_cards(sections: tuple[Section, ...], options: MaterialOptions) -> tuple[Card, ...]:
    """Die Dominokarten in Druckreihenfolge, je mit zwei Feldern (links, rechts).

    Fehlerhafte Zeilen und Blöcke werden übersprungen (der Validator meldet
    sie); aus den übrigen Paaren entsteht die Kette.
    """
    chain = chain_order(parse_pairs(sections).pairs, options.mischen)
    halves = chain_cards(chain)
    cards = tuple(Card(faces=(face_from_text(left), face_from_text(right))) for left, right in halves)
    return tuple(cards[index] for index in print_order(len(cards), options.mischen))


def _normalized(text: str) -> str:
    """Vergleichsform eines Texts: Leerraum zusammengefasst, Groß/Klein egal."""
    return " ".join(text.split()).casefold()


def _duplicate_diagnostics(pairs: tuple[Pair, ...]) -> list[BuildDiagnostic]:
    """`MBW009` für jede Aufgabe oder Antwort, die schon in einem früheren Paar steht."""
    diagnostics: list[BuildDiagnostic] = []
    for side, label in (("task", "Aufgabe"), ("answer", "Antwort")):
        first_line: dict[str, int] = {}
        for pair in pairs:
            key = _normalized(getattr(pair, side))
            if key in first_line:
                diagnostics.append(
                    BuildDiagnostic(
                        code="MBW009",
                        message=f"Diese {label} steht schon in Zeile {first_line[key]} -- die Kette ist dann "
                        "nicht eindeutig (zwei Karten passen an dieselbe Stelle).",
                        severity="warning",
                        line_number=pair.line_number,
                    )
                )
            else:
                first_line[key] = pair.line_number
    return diagnostics


def inspect(sections: tuple[Section, ...], options: MaterialOptions) -> list[BuildDiagnostic]:
    """Domino-Diagnosen: `MBW007` fehlerhafte Paare, `MBW008` zu wenige Paare, `MBW009` Doppelte."""
    del options
    parsed = parse_pairs(sections)
    diagnostics = [
        BuildDiagnostic(code="MBW007", message=problem.message, severity="error", line_number=problem.line_number)
        for problem in parsed.problems
    ]
    if len(parsed.pairs) < MIN_PAIRS:
        diagnostics.append(
            BuildDiagnostic(
                code="MBW008",
                message=f"Ein Domino braucht mindestens {MIN_PAIRS} Paare (gefunden: {len(parsed.pairs)}).",
                severity="error",
            )
        )
    diagnostics.extend(_duplicate_diagnostics(parsed.pairs))
    return diagnostics


_CHAIN_CSS = """
.kette { width: 100%; border-collapse: collapse; font-size: 10pt; }
.kette th, .kette td { border: 0.2mm solid #999; padding: 1.5mm 2mm; vertical-align: middle; text-align: left; }
.kette th { background: #eee; font-weight: bold; }
.kette td.nr { width: 9mm; text-align: center; font-weight: bold; }
.kette tr { break-inside: avoid; page-break-inside: avoid; }
.kette p, .kette ul, .kette ol { margin: 0.2em 0 0 0; }
.kette td > :first-child { margin-top: 0; }
.kette ul, .kette ol { padding-left: 1.2em; }
"""


def overview_html(source: OverviewInput) -> str:
    """Übersicht Domino: die Lösungskette als Tabelle in Kettenreihenfolge.

    Je Zeile eine Karte: Nummer in der Kette, linke Hälfte, rechte Hälfte und
    die Lösung ihrer Aufgabe -- die steht links auf der nächsten Karte (nach
    der letzten wieder Karte 1). Die Kopfzeile nennt `mischen`, damit klar
    ist, zu welcher Mischung das Blatt gehört.
    """
    chain = chain_order(parse_pairs(source.sections).pairs, source.options.mischen)
    rows = []
    for index, (left, right) in enumerate(chain_cards(chain)):
        following = index + 2 if index + 1 < len(chain) else 1
        rows.append(
            f'<tr><td class="nr">{index + 1}</td><td>{render_cell_text(left)}</td><td>{render_cell_text(right)}</td>'
            f"<td>{render_cell_text(chain[index].answer)} <b>→ {following}</b></td></tr>"
        )
    table = (
        '<table class="kette"><thead><tr><th>Nr.</th><th>Linke Hälfte</th><th>Rechte Hälfte</th>'
        "<th>Lösung → nächste Karte</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    )
    details = f"Lösungskette (mischen: {source.options.mischen}) · {sheet_summary(source)}"
    return overview_document(source, details, f"<main>{table}</main>", extra_css=_CHAIN_CSS)

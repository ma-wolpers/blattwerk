"""Unterart-Registry des Material-Typs: einzige Quelle für Unterarten und ihre Fakten.

Jede Unterart (`MaterialKind`) nennt Id, Anzeigename, Erklärsatz, die
Optionen, die sie kennt, ihr Raster samt Standardwerten (`KindLayout`) und die
Funktionen für Kartenbildung und eigene Diagnosen. Validator, Renderer,
Editor-Vervollständigung (`frontmatter_fields`), Vorlage und Anleitung lesen
ausschließlich hier -- eine neue Unterart braucht nur einen Eintrag in `KINDS`.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..blatt_validator_specs import FrontmatterFieldSpec
from ..blatt_validator_types import BuildDiagnostic
from . import kind_domino, kind_text, overview
from .model import Card, Section
from .options import (
    FONT_SIZE_MODES,
    OPTION_BOLD,
    OPTION_COPIES,
    OPTION_FONT_SIZE,
    OPTION_MARGIN,
    OPTION_ORIENTATION,
    OPTION_PER_PAGE,
    OPTION_SHUFFLE,
    ORIENTATIONS,
    KindLayout,
    MaterialOptions,
)

KIND_KEY = "art"
"""Frontmatter-Key der Pflicht-Unterart."""

GRID_PORTRAIT = {1: (1, 1), 2: (1, 2), 4: (2, 2), 6: (2, 3), 8: (2, 4), 9: (3, 3), 12: (3, 4), 16: (4, 4)}
"""Raster (Spalten, Zeilen) je Anzahl für hochkant, gemeinsam für Schilder und Karten."""

GRID_DOMINO = {count: (2, count // 2) for count in (8, 10, 12, 14, 16)}
"""Domino: immer zwei Spalten hochkant -- die Karten sind breit, weil zwei Hälften nebeneinander stehen."""

TEXT_OPTIONS = (OPTION_ORIENTATION, OPTION_BOLD, OPTION_FONT_SIZE, OPTION_PER_PAGE, OPTION_COPIES, OPTION_MARGIN)
"""Optionen der Textkarten (Schilder, Karten)."""

DOMINO_OPTIONS = (OPTION_BOLD, OPTION_FONT_SIZE, OPTION_PER_PAGE, OPTION_MARGIN, OPTION_SHUFFLE)
"""Optionen des Dominos: ohne `ausrichtung` (immer hochkant, `GRID_DOMINO`) und ohne
`kopien` (Kopien je Karte zerrissen die Sätze; mehrere Sätze = PDF mehrfach drucken)."""


@dataclass(frozen=True)
class MaterialKind:
    """Eine Unterart des Material-Typs.

    Attributes:
        id: Wert von `art:` (kleingeschrieben).
        label: Anzeigename in Anleitung und Meldungen.
        description: Ein Satz, wofür die Unterart gedacht ist.
        options: Gestaltungsoptionen, die die Unterart kennt (Teilmenge von
            `options.ALL_OPTIONS`); andere melden `MBW005`.
        layout: Raster und Standardwerte.
        build_cards: ``(abschnitte, optionen) -> Karten`` ohne Kopien.
        inspect: ``(abschnitte, optionen) -> Diagnosen`` der Unterart.
        overview: ``OverviewInput -> HTML`` der Ansicht „Übersicht“
            (`overview.py`; Textkarten: `overview.gallery_html`).
    """

    id: str
    label: str
    description: str
    options: tuple[str, ...]
    layout: KindLayout
    build_cards: Callable[[tuple[Section, ...], MaterialOptions], tuple[Card, ...]]
    inspect: Callable[[tuple[Section, ...], MaterialOptions], list[BuildDiagnostic]]
    overview: Callable[[overview.OverviewInput], str]


SCHILDER = MaterialKind(
    id="schilder",
    label="Schilder",
    description="Ein Schild pro Abschnitt, Text mittig und so groß wie möglich.",
    options=TEXT_OPTIONS,
    layout=KindLayout(
        per_page_choices=tuple(GRID_PORTRAIT),
        portrait_grid=GRID_PORTRAIT,
        default_per_page=1,
        default_bold=True,
        default_margin_mm=15.0,
        default_grid_margin_mm=5.0,
    ),
    build_cards=kind_text.build_cards,
    inspect=kind_text.inspect,
    overview=overview.gallery_html,
)

KARTEN = MaterialKind(
    id="karten",
    label="Karten",
    description="Kartenbogen zum Ausschneiden: ein Abschnitt pro Karte, mehrere Karten pro Seite, normale Schrift.",
    options=TEXT_OPTIONS,
    layout=KindLayout(
        per_page_choices=tuple(GRID_PORTRAIT),
        portrait_grid=GRID_PORTRAIT,
        default_per_page=8,
        default_bold=False,
        default_margin_mm=5.0,
        default_grid_margin_mm=5.0,
    ),
    build_cards=kind_text.build_cards,
    inspect=kind_text.inspect,
    overview=overview.gallery_html,
)
"""Gleiche Kartenbildung wie `SCHILDER` (`kind_text`), andere Standardwerte."""

DOMINO = MaterialKind(
    id="domino",
    label="Domino",
    description="Aufgabe-Antwort-Paare werden zu einer geschlossenen Kette aus zweigeteilten Karten gemischt.",
    options=DOMINO_OPTIONS,
    layout=KindLayout(
        per_page_choices=tuple(GRID_DOMINO),
        portrait_grid=GRID_DOMINO,
        default_per_page=12,
        default_bold=False,
        default_margin_mm=4.0,
        default_grid_margin_mm=4.0,
    ),
    build_cards=kind_domino.build_cards,
    inspect=kind_domino.inspect,
    overview=kind_domino.overview_html,
)

KINDS: tuple[MaterialKind, ...] = (SCHILDER, KARTEN, DOMINO)
KIND_IDS: tuple[str, ...] = tuple(kind.id for kind in KINDS)
_KINDS_BY_ID = {kind.id: kind for kind in KINDS}


def kind_for(value: object) -> MaterialKind | None:
    """Die Unterart zu einem `art:`-Wert (ohne Rücksicht auf Groß/Klein) oder ``None``."""
    if value is None or isinstance(value, bool):
        return None
    return _KINDS_BY_ID.get(str(value).strip().lower())


def frontmatter_fields(kind: MaterialKind | None) -> tuple[FrontmatterFieldSpec, ...]:
    """Feldkatalog des Material-Frontmatters für die Editor-Vervollständigung.

    Dieselbe Datenform wie der Arbeitsblatt-Katalog
    (`blatt_validator_specs.FrontmatterFieldSpec`), damit der Editor beide
    gleich behandelt. Ohne (gültige) Unterart gibt es nur `art`; mit Unterart
    zusätzlich deren Optionen mit Standardwerten.

    Args:
        kind: Die im Dokument gewählte Unterart oder ``None``.
    """
    fields = [FrontmatterFieldSpec(KIND_KEY, "enum", frozenset(KIND_IDS), None, True)]
    if kind is None:
        return tuple(fields)
    layout = kind.layout
    specs = {
        OPTION_ORIENTATION: FrontmatterFieldSpec(OPTION_ORIENTATION, "enum", frozenset(ORIENTATIONS), ORIENTATIONS[0], True),
        OPTION_BOLD: FrontmatterFieldSpec(
            OPTION_BOLD, "enum", frozenset({"ja", "nein"}), "ja" if layout.default_bold else "nein", True
        ),
        OPTION_FONT_SIZE: FrontmatterFieldSpec(OPTION_FONT_SIZE, "enum", frozenset(FONT_SIZE_MODES), FONT_SIZE_MODES[0], True),
        OPTION_PER_PAGE: FrontmatterFieldSpec(
            OPTION_PER_PAGE,
            "enum",
            frozenset(str(count) for count in layout.per_page_choices),
            str(layout.default_per_page),
            True,
        ),
        OPTION_COPIES: FrontmatterFieldSpec(OPTION_COPIES, "scalar_nonempty", None, 1, True),
        OPTION_MARGIN: FrontmatterFieldSpec(OPTION_MARGIN, "scalar_nonempty", None, None, True),
        OPTION_SHUFFLE: FrontmatterFieldSpec(OPTION_SHUFFLE, "scalar_nonempty", None, 1, True),
    }
    fields.extend(specs[name] for name in kind.options)
    return tuple(fields)

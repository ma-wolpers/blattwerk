"""Verbindet die abgeleiteten Blöcke (`derived_block_catalog`) mit ihrem Elternblock.

Ein abgeleiteter Block wird in *einem* Schritt in das Modell seines Elternblocks
übersetzt (`expand`); Rendering, Elternprüfungen und Layoutschätzung laufen danach
auf diesem Modell. Welche Elternblöcke vererben können, steht in `_PARENT_HOOKS`.

Module und Elternanschlüsse werden erst beim Gebrauch geladen: Die Aufrufer sitzen im
Kern, die Module importieren selbst Kernbausteine, so bleibt es ohne Importzyklus.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from importlib import import_module
from types import ModuleType
from typing import Callable

from .blatt_validator_types import BuildDiagnostic
from .derived_block_catalog import DERIVED_BLOCK_NAMES, DERIVED_BLOCKS_BY_NAME, parent_options
from .diagram_validation import DiagnosticCollector, validate_block


@dataclass(frozen=True)
class ParentHooks:
    """Was ein Elternblock abgeleiteten Blöcken anbietet.

    Attributes:
        render: `render(payload, options, include_solutions) -> str`.
        check: `check(collect, options, payload)`: Elternprüfungen auf dem übersetzten Modell.
        estimate_weight: `estimate_weight(payload) -> float` für die Spaltenbreiten.
    """

    render: Callable
    check: Callable
    estimate_weight: Callable


def _table_hooks() -> ParentHooks:
    """Anschluss von `:::table`: Die Payload ist ein `TableLayout`.

    Die Importe stehen in der Funktion, weil Tabellenrenderer und -prüfung selbst über den
    Blockkatalog laufen; oben im Modul gäbe das einen Importkreis.

    Returns:
        Renderer, Prüfung und Gewichtsschätzung des Elternblocks.
    """
    from .blatt_kern_answer_table import render_table_layout
    from .blatt_validator_tables import check_table_layout

    def estimate(layout) -> float:
        """Layoutgewicht wie bei anderen Antwortblöcken: wächst mit Zeilen und Spalten, gedeckelt.

        Args:
            layout: Übersetzte Tabelle.
        """
        return min(4.5, 1.0 + 0.25 * layout.rows + 0.1 * layout.cols)

    return ParentHooks(render_table_layout, check_table_layout, estimate)


_PARENT_HOOKS: dict[str, Callable[[], ParentHooks]] = {"table": _table_hooks}
"""Elternblöcke, von denen geerbt werden kann, mit ihrem (verzögert geladenen) Anschluss."""


@lru_cache(maxsize=None)
def _hooks(parent: str) -> ParentHooks:
    """Anschluss des Elternblocks `parent`, aus `_PARENT_HOOKS`.

    Args:
        parent: Name des Elternblocks, z. B. ``"table"``.
    """
    return _PARENT_HOOKS[parent]()


@lru_cache(maxsize=None)
def _module(name: str) -> ModuleType:
    """Modul des abgeleiteten Blocks `name`, nach seinem Katalogeintrag.

    Python speichert importierte Module; jeder weitere Aufruf ist ein Nachschlagen.

    Args:
        name: Name des abgeleiteten Blocks, z. B. ``"sumtable"``.
    """
    return import_module(f"blattwerk.core.{DERIVED_BLOCKS_BY_NAME[name].module}")


def expand_derived_block(name: str, options, content, include_solutions: bool = False):
    """Übersetzt einen abgeleiteten Block in ``(eltern_optionen, payload)``.

    Args:
        name: Name des abgeleiteten Blocks.
        options: Seine Blockoptionen.
        content: Sein Rohinhalt.
        include_solutions: Lösungsfassung (das Modul trägt dann Lösungen ein).

    Returns:
        Die Optionen für den Elternblock (nur geerbte, mit eigenem Standard) und das
        Modell des Elternblocks; `None` als Modell heißt: nichts zu setzen (leerer Block).
    """
    spec = DERIVED_BLOCKS_BY_NAME[name]
    module = _module(name)
    model, _issues = module.parse(content)
    return parent_options(spec, options), module.expand(options or {}, model, include_solutions)


def render_derived_block(name: str, options, content, include_solutions: bool = False) -> str:
    """Rendert einen abgeleiteten Block mit dem Renderer seines Elternblocks.

    Der Block übersetzt sich in Optionen und Payload des Elternblocks (`expand`); gerendert
    wird dann genau wie der Elternblock. So bleibt das Aussehen gleich, und Verbesserungen
    am Elternblock wirken automatisch mit.

    Args:
        name: Name des abgeleiteten Blocks.
        options: Blockoptionen.
        content: Blockinhalt.
        include_solutions: Lösungsfassung.

    Returns:
        HTML; leer, wenn sich der Block nicht übersetzen lässt (dann meldet die Prüfung).
    """
    spec = DERIVED_BLOCKS_BY_NAME[name]
    inherited, payload = expand_derived_block(name, options, content, include_solutions)
    return "" if payload is None else _hooks(spec.parent).render(payload, inherited, include_solutions)


def estimate_derived_weight(name: str, options, content) -> float:
    """Layoutgewicht für automatische Spaltenbreiten, berechnet am übersetzten Modell.

    Args:
        name: Name des abgeleiteten Blocks.
        options: Blockoptionen.
        content: Blockinhalt.

    Returns:
        Gewicht des Elternblocks; 0 ohne Übersetzung.
    """
    spec = DERIVED_BLOCKS_BY_NAME[name]
    _inherited, payload = expand_derived_block(name, options, content)
    return 0.0 if payload is None else _hooks(spec.parent).estimate_weight(payload)


def validate_derived_blocks(blocks) -> list[BuildDiagnostic]:
    """Prüft alle abgeleiteten Blöcke: eigene Syntax und Fachprüfung, dann Elternprüfungen.

    Stufen mit Abbruch, damit ein Fehler keine Folgemeldungen erzeugt: Strukturfehler
    beim Lesen überspringen die Fachprüfung (`check`), jeder Fehler und ein leerer Block
    überspringen die Elternprüfungen (sie beträfen eine Tabelle, die so nicht gemeint war).
    """
    diagnostics: list[BuildDiagnostic] = []
    for index, (block_type, options, content) in enumerate(blocks):
        if block_type not in DERIVED_BLOCK_NAMES:
            continue
        spec = DERIVED_BLOCKS_BY_NAME[block_type]
        module = _module(block_type)
        _model, issues = module.parse(content)
        structurally_broken = any(issue.severity == "error" for issue in issues)
        own = validate_block(
            index,
            block_type,
            options,
            content,
            title=spec.title,
            parse=module.parse,
            check=None if structurally_broken else getattr(module, "check", None),
            empty_code=spec.empty_code,
            is_empty=getattr(module, "is_empty", None),
        )
        diagnostics.extend(own)
        if any(d.severity == "error" or d.code == spec.empty_code for d in own):
            continue
        collect = DiagnosticCollector(index, block_type, options, spec.title)
        inherited, payload = expand_derived_block(block_type, options, content)
        if payload is not None:
            _hooks(spec.parent).check(collect, inherited, payload)
        diagnostics.extend(collect.diagnostics)
    return diagnostics

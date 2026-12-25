"""Enum-Optionen: Der Katalog (`BLOCK_OPTION_SPECS`) ist die Prüfregel (`OP002`).

Wächter gegen die frühere Lücke: Nur Optionsnamen auf einer festen Liste wurden
geprüft, sodass z. B. `:::crossword position=quatsch` still durchging, obwohl die
Anleitung „Geprüft? ja“ zeigte.
"""

from __future__ import annotations

import pytest

from blattwerk.core.blatt_validator_block_options import _OWN_BRANCH_ENUM_OPTIONS, _validate_block_options
from blattwerk.core.blatt_validator_constants import BLOCK_OPTION_SPECS
from blattwerk.core.diagram_block_catalog import DIAGRAM_BLOCK_NAMES

_CHECKED_ENUMS = sorted(
    (block_type, spec.name)
    for block_type, specs in BLOCK_OPTION_SPECS.items()
    if block_type not in DIAGRAM_BLOCK_NAMES
    for spec in specs
    if spec.kind == "enum" and spec.validated and spec.name not in _OWN_BRANCH_ENUM_OPTIONS
)


def _codes(block_type, options):
    diagnostics = []
    allowed = {spec.name for spec in BLOCK_OPTION_SPECS[block_type]}
    _validate_block_options(diagnostics, 0, block_type, options, allowed)
    return [diagnostic.code for diagnostic in diagnostics]


@pytest.mark.parametrize("block_type, option_key", _CHECKED_ENUMS)
def test_every_checked_enum_option_reports_unknown_value(block_type, option_key):
    assert "OP002" in _codes(block_type, {option_key: "kein-gueltiger-wert"})


@pytest.mark.parametrize("block_type, option_key", _CHECKED_ENUMS)
def test_every_allowed_value_passes(block_type, option_key):
    spec = next(spec for spec in BLOCK_OPTION_SPECS[block_type] if spec.name == option_key)
    for value in spec.allowed_values:
        assert "OP002" not in _codes(block_type, {option_key: value}), value


@pytest.mark.parametrize("block_type", ["crossword", "wordsearch"])
@pytest.mark.parametrize("alias", ["oben", "top", "unten", "links", "rechts", "über"])
def test_position_aliases_the_renderer_accepts_are_valid(block_type, alias):
    assert "OP002" not in _codes(block_type, {"position": alias})

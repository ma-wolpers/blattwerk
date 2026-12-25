"""`BlockOptionSpec.checked`: Die Spalte "Geprüft?" der Anleitung folgt dem Validator.

Früher stand dort bei allen Längen, Ganzzahlen und Wahrheitswerten "nein", obwohl
`OP006`-`OP008` sie prüfen. Jetzt leitet `checked` das aus der Art ab; dieser Test hält
fest, dass jede so markierte Option einen unsinnigen Wert wirklich meldet.
"""

import pytest

from blattwerk.core.blatt_validator import inspect_markdown_text
from blattwerk.core.blatt_validator_constants import BLOCK_OPTION_SPECS
from blattwerk.core.blatt_validator_specs import FORM_CHECKED_KINDS
from validator_doc_support import build_document

_FORM_CODES = {"OP006", "OP007", "OP008"}
_FORM_CHECKED = [
    (block_type, spec.name)
    for block_type, specs in sorted(BLOCK_OPTION_SPECS.items())
    for spec in specs
    if spec.kind in FORM_CHECKED_KINDS
]


def test_form_checked_kinds_are_marked_checked():
    for specs in BLOCK_OPTION_SPECS.values():
        for spec in specs:
            if spec.kind in FORM_CHECKED_KINDS:
                assert spec.checked, spec


@pytest.mark.parametrize(("block_type", "option"), _FORM_CHECKED)
def test_checked_option_reports_nonsense_value(block_type, option):
    text = build_document(f":::{block_type} {option}=quatsch\n:::")
    codes = {diagnostic.code for diagnostic in inspect_markdown_text(text).diagnostics}

    assert codes & _FORM_CODES, (block_type, option, sorted(codes))

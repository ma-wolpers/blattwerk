"""Validierung der `key=value`-Optionen eines einzelnen `:::blocktyp ...`-Headers.

Aus `blatt_validator_document.py` ausgelagert, da diese eine Funktion
(die Options-Werteprüfung mit ihrer langen `elif`-Kette) allein bereits
gut ein Drittel der Zeilen der ursprünglichen ~400-Zeilen-Datei ausmachte.

Jede Option, deren Katalogeintrag ein geprüftes Enum ist (`kind="enum"`,
`validated=True`; z. B. `mode`, `action`, `fill`, `numbering`), wird -- strukturell
identisch: "Wert nicht in der für diesen Blocktyp erlaubten Menge -> `OP002`" --
generisch aus `BLOCK_OPTION_SPECS`
(`blatt_validator_constants.py`) geprüft, statt vier/fünf fast identische
`elif`-Zweige zu pflegen: der Katalogeintrag *ist* die Prüfregel, kann
strukturell nicht mehr von ihr abweichen. `show` (eigener Deprecation-
Zweig `OP003`), `align`/`alignment` (Sonderregel: bei `table`/`matching`
nicht über diesen generischen Weg geprüft, siehe deren eigene
Katalogeinträge) und `qrcode`s `url` bleiben bewusst
eigene Sonderlogik -- echte Blockausnahmen, kein sauberer generischer Fall.
"""

from __future__ import annotations

import re

from .flag_values import BLOCK_FLAG_TOKENS
from ..styles.css_length import normalize_css_length
from .answer_grid_axis import _resolve_axis_state
from .answer_grid_frame import parse_geometry_margin
from .blatt_validator_constants import (
    ANSWER_BLOCK_TYPES,
    BLOCK_OPTION_SPECS,
    GEOMETRY_MARGIN_DEFAULT,
    KNOWN_SHOW_VALUES,
    OBJECT_ALIGN_VALUE_HINT,
)
from .block_mode_policy import deprecated_ignored_options, deprecated_option_reason
from .blatt_validator_region import compute_block_region_id
from .blatt_validator_specs import FORM_CHECKED_KINDS
from .derived_block_catalog import base_block_type
from .diagram_block_catalog import DIAGRAM_BLOCK_NAMES
from .blatt_validator_types import BuildDiagnostic
from .wordbank_position import normalize_wordbank_position
from .blatt_validator_value_helpers import (
    _append_invalid_option_value,
    _is_valid_object_align,
    _is_valid_qrcode_url,
    _normalize_value,
    _option_items,
)

_INTEGER_RE = re.compile(r"^-?\d+$")
_BOOLEAN_VALUES = BLOCK_FLAG_TOKENS
_POSITIVE_INTEGER_OPTIONS = frozenset({"rows", "cols", "lines", "branches", "steps", "maxw", "maxh"})
"""Zahlen, bei denen 0 oder weniger nichts zu zeichnen übrig ließe."""

_OWN_BRANCH_ENUM_OPTIONS = frozenset({"show", "align", "alignment", "scoring"})
"""Enum-Optionen mit eigenem Prüfzweig (Deprecation, Ausrichtungs-Aliase bzw. `scoring` als Fehler
`KL018` in `blatt_validator_scoring`), nicht generisch."""

_ALIAS_NORMALIZERS = {
    ("crossword", "position"): normalize_wordbank_position,
    ("wordsearch", "position"): normalize_wordbank_position,
}
"""Enum-Optionen, deren Renderer auch Aliase annimmt (`oben`, `top`, ...): gültig ist, was er erkennt."""


def _lookup_option_spec(block_type, option_key):
    """Findet den `BlockOptionSpec` für `(block_type, option_key)`, falls vorhanden."""
    for spec in BLOCK_OPTION_SPECS.get(block_type, ()):
        if spec.name == option_key:
            return spec
    return None


def _is_spec_checked_enum(block_type, option_key):
    """Ob die Option laut Katalog ein geprüftes Enum ist, das der generische Zweig prüft.

    Der Katalog ist die Regel: Eine neue Option mit `kind="enum"` und
    `validated=True` wird ohne weitere Pflege geprüft. Ausgenommen sind nur
    Optionen mit eigenem Zweig (`_OWN_BRANCH_ENUM_OPTIONS`).
    """
    if option_key in _OWN_BRANCH_ENUM_OPTIONS:
        return False
    spec = _lookup_option_spec(block_type, option_key)
    return spec is not None and spec.kind == "enum" and spec.validated


def _validate_generic_enum_option(diagnostics, index, block_type, option_key, option_value, normalized_value, options):
    """Prüft eine Option generisch gegen `BLOCK_OPTION_SPECS`, wenn ihr Katalogeintrag ein validiertes Enum ist.

    Gilt jeweils nur dort, wo die Option existiert; andere Blöcke scheitern
    bereits vorher an `OP001`. Nimmt der Renderer Aliase an
    (`_ALIAS_NORMALIZERS`), entscheidet dessen Normalisierung, damit z. B.
    `position=oben` nicht fälschlich gemeldet wird.
    """
    spec = _lookup_option_spec(block_type, option_key)
    if spec is None or spec.kind != "enum" or not spec.validated or not spec.allowed_values:
        return
    normalizer = _ALIAS_NORMALIZERS.get((block_type, option_key))
    valid = normalizer(normalized_value, default=None) is not None if normalizer else normalized_value in spec.allowed_values
    if not valid:
        _append_invalid_option_value(
            diagnostics, index, block_type, option_key, option_value, spec.allowed_values, options
        )


def _is_valid_css_length_option(spec, value):
    """True, wenn `value` nach der gemeinsamen Regel eine Länge ist oder ein für diese Option erlaubtes Wort."""
    allow_auto = "auto" in (spec.allowed_values or ())
    return normalize_css_length(value, allow_auto=allow_auto) is not None


def _css_length_message(spec, option_key, value):
    """`OP006`-Text; nennt `auto` nur dort, wo die Option es kennt."""
    auto_hint = " oder `auto`" if "auto" in (spec.allowed_values or ()) else ""
    return f"`{option_key}={value}` ist keine CSS-Länge mit Einheit wie `70%`, `3cm` oder `2,5cm`{auto_hint}."


def _validate_option_value_form(diagnostics, index, block_type, option_key, option_value, options):
    """Prüft CSS-Längen, Zahlen und Wahrheitswerte aller Blöcke (`OP006`-`OP008`).

    Die Renderer fallen bei unlesbaren Werten still auf den Standard zurück. Wer `height=abc`
    schreibt, sähe also nur eine falsche Größe, ohne Hinweis auf die Ursache.

    CSS-Längen prüft dieselbe Funktion, mit der die Renderer lesen (`normalize_css_length`):
    Einheit Pflicht, Dezimalkomma erlaubt, `auto` nur, wo der Katalog es in `allowed_values` führt.
    """
    spec = _lookup_option_spec(block_type, option_key)
    if spec is None or spec.kind not in FORM_CHECKED_KINDS:
        return
    value = str(option_value).strip()
    problem = None
    if spec.kind == "css_length" and not _is_valid_css_length_option(spec, value):
        problem = ("OP006", _css_length_message(spec, option_key, value))
    elif spec.kind == "integer":
        number = _INTEGER_RE.match(value)
        if not number:
            problem = ("OP007", f"`{option_key}={value}` ist keine ganze Zahl.")
        elif option_key in _POSITIVE_INTEGER_OPTIONS and int(value) <= 0:
            problem = ("OP007", f"`{option_key}={value}` muss größer als 0 sein.")
    elif spec.kind == "boolean" and value.lower() not in _BOOLEAN_VALUES:
        problem = ("OP008", f"`{option_key}={value}` ist kein Wahrheitswert wie `true` oder `false`.")
    if problem:
        diagnostics.append(
            BuildDiagnostic(
                code=problem[0],
                message=problem[1],
                block_index=index,
                block_type=block_type,
                region_id=compute_block_region_id(block_type, options),
                anchor=option_key,
            )
        )


def _validate_geometry_axis_origin_pair(diagnostics, index, block_type, options):
    """Prüft `:::geometry axis=true` ohne gültiges `origin` (`OP005`).

    Nutzt exakt `_resolve_axis_state` (`answer_grid_axis.py`), dieselbe
    Funktion, die auch der Renderer (`render_geometry_answer`,
    `_render_grid_primitives_svg`) für dieselbe Entscheidung aufruft --
    Validator und Renderer können dadurch strukturell nicht auseinander-
    laufen. `severity="error"`, weil der praktische Effekt der totale,
    stille Verlust des gesamten Geometry-Payloads dieses Blocks ist (kein
    Achsenkreuz, keine Shapes, keine Labels, in keinem Koordinatenmodus --
    siehe `_render_grid_primitives_svg`'s `"broken"`-Frühausstieg), nicht
    nur eine kosmetische Abweichung.
    """
    axis_state, _origin = _resolve_axis_state(options)
    if axis_state != "broken":
        return
    diagnostics.append(
        BuildDiagnostic(
            code="OP005",
            message=(
                "`axis=true` ohne gültiges `origin` (Format \"col,row\"). Der gesamte "
                "Geometry-Payload dieses Blocks (alle Sektionen) wird dadurch nicht "
                "gerendert -- kein stiller Rückfall auf Rasterkoordinaten."
            ),
            severity="error",
            block_index=index,
            block_type=block_type,
            region_id=compute_block_region_id(block_type, options),
            anchor="axis",
        )
    )


def _validate_geometry_margin(diagnostics, index, block_type, options):
    """Prüft `:::geometry margin=` auf eine Zahl von 0 bis unter 1 (`OP002`, Warnung).

    Dieselbe Funktion wie im Renderer (`parse_geometry_margin`): Was hier
    gemeldet wird, ersetzt der Renderer still durch den Standardrand.
    """
    if "margin" not in options or parse_geometry_margin(options.get("margin")) is not None:
        return
    diagnostics.append(
        BuildDiagnostic(
            code="OP002",
            message=(
                f"Ungültiger Wert für `margin` in Block `{block_type}`: `{options.get('margin')}`. "
                "Erlaubt ist eine Zahl von 0 bis unter 1 (Zellen Randbereich je Seite); "
                f"stattdessen gilt der Standard {GEOMETRY_MARGIN_DEFAULT:g}."
            ),
            block_index=index,
            block_type=block_type,
            region_id=compute_block_region_id(block_type, options),
            anchor="margin",
        )
    )


def _validate_block_options(diagnostics, index, block_type, options, allowed_options, document_type="worksheet"):
    """Validiert die `key=value`-Optionen eines Blocks und hängt Diagnosen an `diagnostics` an.

    Liefert den `url`-Wert eines `qrcode`-Blocks zurück (leerer String, wenn
    keiner gesetzt ist) — der Aufrufer braucht ihn nach dieser Funktion noch
    für die `QR001`("Pflichtoption fehlt")-Prüfung, die erst nach der
    kompletten Options-Schleife feststellbar ist. `document_type` entscheidet
    über typabhängig veraltete Optionen (`block_mode_policy`, `OP004`).
    """
    qrcode_url_value = ""
    deprecated_keys = deprecated_ignored_options(block_type, document_type)

    for option_key, option_value in _option_items(options):
        if option_key == "type" and block_type in ANSWER_BLOCK_TYPES:
            diagnostics.append(
                BuildDiagnostic(
                    code="AN009",
                    message=(
                        f"Option `type` ist in Block `{block_type}` unzulässig. "
                        "Der Blocktyp selbst definiert bereits den Antworttyp."
                    ),
                    severity="error",
                    block_index=index,
                    block_type=block_type,
                    region_id=compute_block_region_id(block_type, options),
                    anchor=option_key,
                )
            )
            continue

        if option_key in deprecated_keys:
            diagnostics.append(
                BuildDiagnostic(
                    code="OP004",
                    message=(
                        f"Option `{option_key}` bei `:::{block_type}` ist veraltet und wird ignoriert -- "
                        f"{deprecated_option_reason(block_type, document_type)}"
                    ),
                    block_index=index,
                    block_type=block_type,
                    region_id=compute_block_region_id(block_type, options),
                    anchor=option_key,
                )
            )
            continue

        if option_key not in allowed_options:
            diagnostics.append(
                BuildDiagnostic(
                    code="OP001",
                    message=f"Unbekannte Option `{option_key}` in Block `{block_type}`.",
                    block_index=index,
                    block_type=block_type,
                    region_id=compute_block_region_id(block_type, options),
                    anchor=option_key,
                )
            )
            continue

        normalized_value = _normalize_value(option_value)
        _validate_option_value_form(diagnostics, index, block_type, option_key, option_value, options)
        if option_key == "show" and normalized_value not in KNOWN_SHOW_VALUES:
            _append_invalid_option_value(
                diagnostics, index, block_type, option_key, option_value, KNOWN_SHOW_VALUES, options
            )
        elif option_key == "show":
            diagnostics.append(
                BuildDiagnostic(
                    code="OP003",
                    message=(
                        f"Option `show` in Block `{block_type}` ist veraltet. "
                        "Bitte `mode=worksheet|solution` verwenden."
                    ),
                    block_index=index,
                    block_type=block_type,
                    region_id=compute_block_region_id(block_type, options),
                    anchor=option_key,
                )
            )
        elif block_type in DIAGRAM_BLOCK_NAMES or _is_spec_checked_enum(block_type, option_key):
            _validate_generic_enum_option(
                diagnostics, index, block_type, option_key, option_value, normalized_value, options
            )
        elif (
            option_key in {"align", "alignment"}
            and base_block_type(block_type) not in {"matching", "table"}
            and not _is_valid_object_align(option_value)
        ):
            diagnostics.append(
                BuildDiagnostic(
                    code="OP002",
                    message=(
                        "Ungültiger Wert für "
                        f"`{option_key}` in Block `{block_type}`: `{option_value}`. "
                        f"Erlaubt ist `{OBJECT_ALIGN_VALUE_HINT}`."
                    ),
                    block_index=index,
                    block_type=block_type,
                    region_id=compute_block_region_id(block_type, options),
                    anchor=option_key,
                )
            )
        elif block_type == "qrcode" and option_key == "url":
            qrcode_url_value = str(option_value or "").strip()
            if qrcode_url_value and not _is_valid_qrcode_url(qrcode_url_value):
                diagnostics.append(
                    BuildDiagnostic(
                        code="QR002",
                        message=(
                            "Ungültiger QR-Link in Block `qrcode`. "
                            "Erlaubt sind http/https-Links oder relative Pfade ohne Leerzeichen."
                        ),
                        severity="error",
                        block_index=index,
                        block_type=block_type,
                        region_id=compute_block_region_id(block_type, options),
                        anchor=option_key,
                    )
                )

    if block_type == "geometry":
        _validate_geometry_axis_origin_pair(diagnostics, index, block_type, options)
        _validate_geometry_margin(diagnostics, index, block_type, options)

    return qrcode_url_value

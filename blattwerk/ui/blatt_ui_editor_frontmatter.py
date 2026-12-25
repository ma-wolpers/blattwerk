"""Frontmatter-Fragen des Editors: steht der Cursor im Frontmatter, welche Werte stehen darin.

Aus `blatt_ui_editor_completion_context.py` ausgelagert (300-Zeilen-Regel),
samt der Frontmatter-Vorschläge (Schlüssel und Werte, typabhängig über
`get_completion_frontmatter_fields`).
Die Grenzen bestimmt ausschließlich der Core (`frontmatter_editing_lines`,
`parse_frontmatter` in `blattwerk/core/frontmatter.py`); hier wird nur der nötige
Anfang des Editortextes gelesen. Vorher zählte jede dieser Methoden selbst
`---`-Zeilen und hielt dabei auch eine spätere Trennlinie im Rumpf für eine
Frontmatter-Grenze.
"""

from __future__ import annotations

import yaml

from ..core.completion_catalogs import (
    get_completion_frontmatter_field_values,
    get_completion_frontmatter_fields,
    get_completion_frontmatter_value_detail,
)
from ..core.document_semantics import DOCUMENT_TYPE_KEY
from ..core.document_type_registry import DOCUMENT_TYPE_MATERIAL
from ..core.frontmatter import frontmatter_editing_lines, parse_frontmatter

FRONTMATTER_SCAN_LINE_LIMIT = 60
"""Sicherheitsnetz für `_editor_read_frontmatter_meta`: großzügig über jeder
realistischen Frontmatter-Größe. Verhindert bei einem Dokument ohne
schließendes `---`, dass das gesamte (potenziell sehr lange) Dokument
gelesen wird."""

_EDITOR_FRONTMATTER_KEYS = (
    "Titel",
    "Fach",
    "Thema",
    "show_student_header",
    "show_document_header",
    "mode",
    "lochen",
    "copyright",
    "Stufe",
)


class BlattwerkAppEditorFrontmatterMixin:
    """Beantwortet Frontmatter-Fragen der Completion anhand des Editortextes.

    Erwartet `editor_widget` und `_editor_active_document_type()` von der
    erbenden Klasse (`BlattwerkAppEditorCompletionContextMixin`).
    """

    def _editor_head_text(self, last_line: int) -> str:
        """Editortext von Zeile 1 bis einschließlich `last_line` (ein einziger Widget-Zugriff)."""
        return self.editor_widget.get("1.0", f"{max(1, int(last_line)) + 1}.0")

    def _editor_cursor_in_frontmatter(self, line_no: int) -> bool:
        """True, wenn Zeile `line_no` beim Bearbeiten zum Frontmatter gehört.

        Liest nur bis zur Cursorzeile: Steht die Schlusszeile erst danach,
        gilt das Frontmatter im gelesenen Anfang als noch offen, und die
        Cursorzeile liegt richtig darin (siehe `frontmatter_editing_lines`).
        """
        if self.editor_widget is None:
            return False
        return line_no in frontmatter_editing_lines(self._editor_head_text(line_no))

    def _editor_read_frontmatter_meta(self, skip_line: int | None = None) -> dict:
        """Liest die Frontmatter-Werte (`Fach`, `Stufe`, …) aus höchstens `FRONTMATTER_SCAN_LINE_LIMIT` Zeilen.

        Die einzige Stelle der Completion, die Frontmatter-WERTE liest.
        Kosten hängen von der Frontmatter-Größe ab, nicht von der
        Dokumentlänge. Ohne Schluss innerhalb der Grenze, oder bei
        ungültigem YAML, gibt es `{}` statt eines Fehlers. Das wird auf
        jedem Tastendruck im `!!…!!`-Zweig aufgerufen, daher ohne Cache,
        aber begrenzt.

        Args:
            skip_line: Diese Zeile (1-basiert) zählt als leer -- die gerade
                getippte Frontmatter-Zeile (z. B. ein halber Schlüssel `pr`)
                ist oft noch kein gültiges YAML und soll die übrigen Werte
                (etwa die Material-Unterart `art`) nicht unlesbar machen.
        """
        if self.editor_widget is None:
            return {}
        head = self._editor_head_text(FRONTMATTER_SCAN_LINE_LIMIT)
        if skip_line is not None:
            lines = head.split("\n")
            if 1 <= skip_line <= len(lines):
                lines[skip_line - 1] = ""
            head = "\n".join(lines)
        try:
            meta, _rest = parse_frontmatter(head)
        except yaml.YAMLError:
            return {}
        return meta if isinstance(meta, dict) else {}

    def _editor_frontmatter_fields(self):
        """Feldkatalog des aktiven Dokuments (`get_completion_frontmatter_fields`).

        Material-Dokumente bekommen `art` und die Optionen ihrer Unterart,
        alle anderen den allgemeinen Katalog. Die Unterart liest
        `_editor_read_frontmatter_meta` aus dem Editortext, sodass ein frisch
        getipptes `art:` sofort zählt. Die Cursorzeile bleibt dabei außen vor:
        Ein halb getippter Schlüssel macht sonst das ganze YAML ungültig.
        """
        document_type = self._editor_active_document_type()
        if document_type != DOCUMENT_TYPE_MATERIAL:
            return get_completion_frontmatter_fields(document_type, {})
        cursor_line = int(str(self.editor_widget.index("insert")).split(".")[0])
        return get_completion_frontmatter_fields(document_type, self._editor_read_frontmatter_meta(skip_line=cursor_line))

    def _editor_frontmatter_key_names(self) -> tuple[str, ...]:
        """Vorgeschlagene Frontmatter-Schlüssel: bei Material `Titel` plus dessen Felder.

        Den Marker `document_type` schreibt Blattwerk beim Anlegen selbst, er
        wird deshalb nicht als Schlüssel angeboten (wie bisher).
        """
        if self._editor_active_document_type() != DOCUMENT_TYPE_MATERIAL:
            return _EDITOR_FRONTMATTER_KEYS
        names = tuple(spec.name for spec in self._editor_frontmatter_fields() if spec.name != DOCUMENT_TYPE_KEY)
        return ("Titel", *names)

    def _build_frontmatter_value_suggestions(self, *, field_name: str, value_prefix: str):
        """Builds value candidates for an enum-kind frontmatter field (`Stufe:`, `mode:`, `document_type:`, ...).

        Mirrors `_build_option_value_suggestions`'s shape one level up, but
        deliberately simpler -- no learned-ranking/abbreviation-style
        catalog lookup, since those are specific to block options'
        German/English concept catalogs (`work`/`action`/`align`/`hint`),
        which frontmatter fields don't have. Any field the validator
        doesn't know as `kind="enum"` (or an unknown field name) yields no
        suggestions, matching `get_completion_frontmatter_field_values`'s
        contract.
        """

        prefix_norm = str(value_prefix or "").strip().lower()
        values = get_completion_frontmatter_field_values(field_name, self._editor_frontmatter_fields())
        filtered = [value for value in values if value.lower().startswith(prefix_norm)]
        return [
            {
                "label": value,
                "insert_text": value,
                "kind": "frontmatter_value",
                "field_name": field_name,
                "detail": get_completion_frontmatter_value_detail(field_name, value),
            }
            for value in filtered
        ]

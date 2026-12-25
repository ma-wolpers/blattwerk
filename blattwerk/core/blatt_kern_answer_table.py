"""Table-Antwort-Rendering: Optionen-Parsing (Header/Breiten/Ausrichtung) und
`_render_table_answer` selbst. Der blocktyp-übergreifende Dispatcher
(`_render_answer_block`) lebt in `blatt_kern_answer_dispatch.py`, damit diese
Datei auf die Tabellen-spezifische Logik begrenzt bleibt."""

from __future__ import annotations

from html import escape

from ..styles.css_length import normalize_css_length, parse_css_length
from .blatt_kern_shared import _safe_int
from .answer_area_markup import wrap_answer_with_solution
from .answer_table_content import render_solution_marked_cell_text
from .answer_table_layout import resolve_table_column_widths, resolve_table_layout
from .blatt_kern_answer_choice import _render_answer_solution_text

def _normalize_table_alignment_token(value):
    """Normalisiert Alias- und Kurzschreibweisen auf CSS-Ausrichtungswerte."""
    aliases = {
        "l": "left",
        "links": "left",
        "left": "left",
        "c": "center",
        "mitte": "center",
        "center": "center",
        "zentriert": "center",
        "r": "right",
        "rechts": "right",
        "right": "right",
        "j": "justify",
        "justify": "justify",
        "block": "justify",
    }
    return aliases.get(str(value).strip().lower())


def _parse_table_alignment(raw_value, expected_cols):
    """Liest globale oder spaltenindividuelle Tabellenausrichtung."""
    if not raw_value:
        return "left", []

    normalized = str(raw_value).replace(":", " ").replace(",", " ")
    parts = [part for part in normalized.split() if part.strip()]
    if not parts:
        return "left", []

    if len(parts) == 1:
        global_alignment = _normalize_table_alignment_token(parts[0])
        return (global_alignment or "left"), []

    if expected_cols < 1 or len(parts) < expected_cols:
        return "left", []

    per_column_alignments = []
    for part in parts[:expected_cols]:
        normalized_part = _normalize_table_alignment_token(part)
        if not normalized_part:
            return "left", []
        per_column_alignments.append(normalized_part)

    return per_column_alignments[0], per_column_alignments


def _render_table_answer(options, content, include_solutions):
    """Rendert eine ausfüllbare Tabelle mit optionalen Spalten-/Zeilenüberschriften.

    Löst Größe, Kopfzeilen und Zellen aus Optionen und `cells:` auf
    (`answer_table_layout.resolve_table_layout`) und setzt sie mit `render_table_layout`.

    Args:
        options: Blockoptionen (Bedeutung siehe `render_table_layout`).
        content: Blockinhalt mit optionalen `cells:` und freiem Lösungstext.
        include_solutions: Lösungsfassung (Zelllösungen und Zusatztext sichtbar).

    Returns:
        HTML der Tabelle, mit Lösungstext darüber, falls vorhanden.
    """
    return render_table_layout(resolve_table_layout(options, content), options, include_solutions)


def render_table_layout(layout, options, include_solutions):
    """Setzt ein aufgelöstes `TableLayout` als ausfüllbare Tabelle.

    Einstieg auch für abgeleitete Blöcke (`derived_block_dispatch`): Sie liefern das
    Layout aus eigener Syntax und erben so Maße, Breitenregel und Lösungsdarstellung.

    Args:
        layout: Größe, Kopfzeilen, Zellmatrix und freier Lösungstext.
        options: Blockoptionen. Maße: `row_height` (Zeilenhöhe, Standard `1.9cm`), `width`
            (Gesamtbreite als CSS-Länge; ohne Angabe die volle Zeilenbreite, im CSS auf die
            Zeilenbreite begrenzt), `widths` (Spaltenanteile innerhalb dieser Breite, Regel in
            `answer_table_layout`), `alignment` (global oder je Spalte). Ungültige Längen
            fallen still zurück; `OP006` meldet sie.
        include_solutions: Lösungsfassung (Zelllösungen und Zusatztext sichtbar).

    Returns:
        HTML der Tabelle, mit Lösungstext darüber, falls vorhanden.
    """
    rows, cols = layout.rows, layout.cols
    column_headers, row_headers = layout.column_headers, layout.row_headers
    cells_matrix, extra_solution_text = layout.cells, layout.extra_solution_text
    has_row_header_column = layout.has_row_header_column
    row_height = parse_css_length(options.get("row_height"), "1.9cm")

    table_alignment, column_alignments = _parse_table_alignment(
        options.get("alignment"), cols
    )

    # Breitenregel (inkl. Kopfspalte bei `row_headers`) siehe `answer_table_layout`.
    header_width, widths = resolve_table_column_widths(
        options.get("widths"), cols, has_row_header_column
    )

    colgroup = ""
    if widths:
        col_tags = "".join(f"<col style='width:{escape(part)}'>" for part in widths)
        if has_row_header_column:
            header_style = f" style='width:{escape(header_width)}'" if header_width else ""
            col_tags = f"<col{header_style}>" + col_tags
        colgroup = f"<colgroup>{col_tags}</colgroup>"

    thead = ""
    if column_headers:
        if len(column_headers) < cols:
            column_headers = column_headers + [""] * (cols - len(column_headers))
        thead_cells = []
        if has_row_header_column:
            # Schnittzelle Zeile 0/Spalte 0 hat keinen Datenbezug -- automatisch leer.
            thead_cells.append("<th></th>")
        for col_index, text in enumerate(column_headers[:cols]):
            alignment_style = ""
            if column_alignments:
                alignment_style = (
                    f" style='text-align:{escape(column_alignments[col_index])}'"
                )
            thead_cells.append(f"<th{alignment_style}>{escape(text)}</th>")
        thead = f"<thead><tr>{''.join(thead_cells)}</tr></thead>"

    body_rows = []
    blocked_columns = [0] * cols
    for row_index in range(rows):
        source_row = cells_matrix[row_index] if row_index < len(cells_matrix) else []
        source_cursor = 0
        col_index = 0
        cells = []

        if has_row_header_column:
            row_header_text = row_headers[row_index] if row_index < len(row_headers) else ""
            cells.append(
                f"<th scope='row' class='table-row-header'>{escape(row_header_text)}</th>"
            )

        while col_index < cols:
            if blocked_columns[col_index] > 0:
                blocked_columns[col_index] -= 1
                col_index += 1
                continue

            if source_cursor < len(source_row):
                source_entry = source_row[source_cursor]
                source_cursor += 1
            else:
                source_entry = None

            cell_html = None
            cell_class = ""
            if isinstance(source_entry, dict):
                source_text = str(source_entry.get("text") or "")
                cell_html = source_entry.get("html")  # fertiges HTML, nur von abgeleiteten Bloecken
                cell_class = str(source_entry.get("class") or "")
                requested_colspan = max(1, _safe_int(source_entry.get("colspan", 1), 1))
                requested_rowspan = max(1, _safe_int(source_entry.get("rowspan", 1), 1))
            else:
                source_text = "" if source_entry is None else str(source_entry)
                requested_colspan = 1
                requested_rowspan = 1

            max_free_colspan = 1
            probe_col = col_index + 1
            while probe_col < cols and blocked_columns[probe_col] <= 0:
                max_free_colspan += 1
                probe_col += 1

            colspan = min(requested_colspan, max_free_colspan)
            rowspan = min(requested_rowspan, rows - row_index)

            if cell_html is not None:
                cell_content = str(cell_html)
            else:
                cell_content = (
                    render_solution_marked_cell_text(source_text, include_solutions)
                    if source_text
                    else ""
                )

            span_attrs = ""
            style_attr = ""
            if colspan > 1:
                span_attrs += f" colspan='{colspan}'"
            if rowspan > 1:
                span_attrs += f" rowspan='{rowspan}'"

            if column_alignments:
                style_attr = f" style='text-align:{escape(column_alignments[col_index])}'"
            class_attr = f" class='{escape(cell_class)}'" if cell_class else ""

            cells.append(f"<td{class_attr}{span_attrs}{style_attr}>{cell_content}</td>")

            if rowspan > 1:
                for span_col in range(col_index, col_index + colspan):
                    blocked_columns[span_col] = max(blocked_columns[span_col], rowspan - 1)

            col_index += colspan

        body_rows.append(f"<tr>{''.join(cells)}</tr>")

    # `width` = Gesamtbreite der Tabelle (CSS: höchstens die Zeilenbreite); die Spalten bleiben darin relativ.
    style_parts = [f"--table-row-height:{row_height}", f"--table-text-align:{table_alignment}"]
    table_width = normalize_css_length(options.get("width"))
    if table_width:
        style_parts.append(f"--table-width:{table_width}")
    table_html = (
        f"<div class='{escape(' '.join(filter(None, ('answer table-answer', layout.css_class))))}' style='{escape(';'.join(style_parts))}'>"
        f"<table class='answer-table'>{colgroup}{thead}<tbody>{''.join(body_rows)}</tbody></table>"
        "</div>"
    )

    if include_solutions:
        solution_text = _render_answer_solution_text(
            extra_solution_text,
            include_solutions=True,
        )
        if solution_text:
            return wrap_answer_with_solution(table_html, solution_text)

    return table_html

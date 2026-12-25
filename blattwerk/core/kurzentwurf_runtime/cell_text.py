"""Kurzentwurf: Zeilen-/Absatzlogik für Zelleninhalte vor dem HTML-Rendern.

Konvention (analog Arbeitsblatt/`nl2br`):

- einfacher Zeilenumbruch in der Quelle = Zeilenumbruch (`<br>`) in der Zelle,
- Leerzeile = neuer Absatz,
- abschließendes `\\` am Zeilenende = expliziter harter Umbruch. Das ist nur
  in der Spalte Lernaktivitäten (`s<`) nötig, weil dort sonst jede
  Folgezeile als eigener "S:innen"-Eintrag gilt; in allen anderen Spalten
  wird das `\\` einfach entfernt.

Hier liegt nur die Kurzentwurf-eigene Label-Logik. Der harte Umbruch
(`ends_with_hard_break`/`strip_hard_break`) und die Absatz-/Listen-Erzeugung
(`render_cell_text`) liegen im neutralen `blattwerk/core/text_block_html.py`, das
auch Material-Karten nutzen; das Label eines `ant<`-Blocks setzt `activity_cell`.
"""

from __future__ import annotations

from ..text_block_html import ends_with_hard_break


def label_entries(text: str, marker_label: str) -> str:
    """Stellt jedem `s<`-Eintrag das Marker-Label (z. B. **S:innen**) voran.

    Jede Quellzeile ist ein eigener Eintrag -- außer die vorige Zeile endet
    mit `\\`, dann setzt die Zeile denselben Eintrag nach einem Umbruch
    fort (ohne erneutes Label). Leerzeilen bleiben als Absatzgrenze
    erhalten (mehrere hintereinander werden zu einer zusammengefasst).
    Ohne Label wird der Text unverändert (nur getrimmt) zurückgegeben.
    """
    content = str(text or "").strip()
    if not content:
        return ""

    label = str(marker_label or "").strip()
    if not label:
        return content

    output: list[str] = []
    continues_entry = False
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            if output and output[-1] != "":
                output.append("")
            continues_entry = False
            continue
        output.append(line if continues_entry else f"**{label}** {line}")
        continues_entry = ends_with_hard_break(line)
    return "\n".join(output).strip()

"""Kurzentwurf: LaTeX-Formeln über MathJax -- alles wird inline gesetzt.

Arbeitsblatt/Präsentation laden MathJax direkt in ihrem HTML-Kopf
(`blatt_kern_layout_render.py`, `blatt_kern_layout_presentation.py`); der
Kurzentwurf nutzt dieselbe MathJax-Version und Grundkonfiguration, kennt
aber **keine** freistehenden Formeln: in einer schmalen Tabellenzelle ist
eine eigene, zentrierte Formelzeile nicht sinnvoll. `$$...$$` wird deshalb
genauso wie `$...$` als Inline-Formel gesetzt (beide Paare stehen in
`inlineMath`; MathJax sortiert Begrenzer nach Länge, `$$` gewinnt also vor
`$`), `displayMath` bleibt leer.

Die Formel-Quelle selbst überlebt das Inline-Markup unverändert
(`inline_markup` schützt `$...$`/`$$...$$`-Spans vor `*`/`_`-Interpretation);
MathJax setzt sie clientseitig beim Rendern im Headless-Browser.
"""

from __future__ import annotations

from ..math_span_protection import MATH_SPAN_PATTERN
from ..mathjax_support import HTML_EXPORT_MATH_NOTICE, PROFILE_KURZENTWURF, mathjax_head
from .model import Diagnostic
from .region import KURZENTWURF_DOCUMENT_REGION_ID

MATHJAX_INLINE_HEAD_HTML = mathjax_head(PROFILE_KURZENTWURF)
"""HTML-Schnipsel für den `<head>` des Kurzentwurfs (MathJax, `$$...$$` und `$...$` inline)."""

_DISPLAY_MATH_GROUP = 1
"""Gruppe von `MATH_SPAN_PATTERN`, die nur bei `$$...$$` gesetzt ist (Inline-Formel: Gruppe 2)."""


def collect_math_diagnostics(source: str) -> list[Diagnostic]:
    """Liefert die Formel-Hinweise `KZF160`/`KZF161` für einen Kurzentwurf-Quelltext.

    - `KZF160` (warning, höchstens einmal pro Dokument, an der ersten
      Fundstelle): der Kurzentwurf enthält Formeln (`$...$` oder
      `$$...$$`); eine exportierte HTML-Datei lädt MathJax beim Öffnen von
      einem CDN (Vorschau und PDF nutzen das mitgelieferte Paket) -- analog
      `MJ001` bei Arbeitsblättern.
    - `KZF161` (warning, pro `$$...$$`-Formel): rein informativ -- die
      Formel wird korrekt gesetzt, aber im Fließtext statt (wie im
      Arbeitsblatt gewohnt) als eigene, zentrierte Formelzeile. Ankert am
      Formeltext statt an der Zeilennummer, damit eine abgehakte Warnung
      beim Einfügen von Zeilen davor abgehakt bleibt.

    Frontmatter-Zeilen werden mitgeprüft; dort kommen Formeln praktisch
    nicht vor, eine Sonderbehandlung wäre unnötige Komplexität.

    Formeln erkennt dasselbe Muster wie beim Rendern (`MATH_SPAN_PATTERN`),
    je Zeile, weil der Kurzentwurf jede Zellenzeile einzeln setzt
    (`text_block_html.render_inline_line`).
    """
    diagnostics: list[Diagnostic] = []
    first_math_line: int | None = None
    for line_number, line in enumerate(source.splitlines(), start=1):
        matches = list(MATH_SPAN_PATTERN.finditer(line))
        for match in matches:
            if match.group(_DISPLAY_MATH_GROUP) is None:
                continue
            diagnostics.append(
                Diagnostic(
                    code="KZF161",
                    severity="warning",
                    message=(
                        "$$...$$ wird im Kurzentwurf im Fließtext gesetzt (wie $...$), "
                        "nicht als eigene, zentrierte Formelzeile."
                    ),
                    line=line_number,
                    region_id=KURZENTWURF_DOCUMENT_REGION_ID,
                    anchor=match.group(0),
                )
            )
        if first_math_line is None and matches:
            first_math_line = line_number

    if first_math_line is not None:
        diagnostics.append(
            Diagnostic(
                code="KZF160",
                severity="warning",
                message=HTML_EXPORT_MATH_NOTICE,
                line=first_math_line,
                region_id=KURZENTWURF_DOCUMENT_REGION_ID,
                anchor="",
            )
        )
    return diagnostics

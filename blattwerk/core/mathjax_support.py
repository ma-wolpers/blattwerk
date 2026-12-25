"""MathJax an einer Stelle: Version, Konfigurationsprofile, Einbinden und Druckvorbereitung.

Die HTML-Erzeuger binden MathJax immer über den CDN-Link ein (`mathjax_head`). So bleibt
eine exportierte HTML-Datei auf jedem Rechner lauffähig; ein lokaler Pfad würde dort ins
Leere zeigen. Den Unterschied macht allein der Druck: `prepare_html_for_print` entfernt
MathJax aus Seiten ohne Formel und stellt alle anderen auf das mitgelieferte Paket um.

Warum das wichtig ist (Messung im Development-Log, 2026-10-30): Das Laden vom CDN kostete
je Druck rund 5 s, auch ohne Formel, und ohne Internet blieben Formeln still roh.

Das Paket unter `assets/mathjax/` erzeugt `tools/vendor_mathjax.py` für `MATHJAX_VERSION`.
"""

from __future__ import annotations

import json
import re

from .core_files import CoreFileMissingError, core_files

MATHJAX_VERSION = "4.1.3"
"""Exakte Version für CDN-Link und mitgeliefertes Paket; Vendoring und Link bleiben gleich."""

MATHJAX_ASSET = "assets/mathjax"
"""Ordner des mitgelieferten Pakets relativ zum Programmordner (Port `core_files`)."""
_LOCAL_SCRIPT = f"{MATHJAX_ASSET}/mathjax/tex-svg.js"
_LOCAL_FONTS = f"{MATHJAX_ASSET}/@mathjax"

_CDN_SCRIPT_TAG = f'<script defer src="https://cdn.jsdelivr.net/npm/mathjax@{MATHJAX_VERSION}/tex-svg.js"></script>'

PROFILE_DOCUMENT = "document"
"""Arbeitsblatt, Klausur, Präsentation, Lernhilfen: `$$` freistehend, `\\boldsymbol` geladen."""

PROFILE_PLAIN = "plain"
"""Schlichtes Markdown und Erwartungshorizont: ohne Zusatzpakete."""

PROFILE_KURZENTWURF = "kurzentwurf"
"""Kurzentwurf: auch `$$` bleibt inline, weil die Formeln in Tabellenzellen stehen."""

PROFILE_MATERIAL = "material"
"""Material-Karten: inline wie im Kurzentwurf, aber MathJax bricht eine Formel nie um. Auf einer
Karte setzt das Fit-Script die Schrift kleiner, bis die Formel in eine Zeile passt -- wie bei
einem langen Wort (MathJax 4 bricht Inline-Formeln sonst an Operatoren um)."""

HTML_EXPORT_MATH_NOTICE = (
    "Enthält Formel-Syntax ($...$/$$...$$). Vorschau und PDF setzen Formeln auch ohne Internet. "
    "Eine exportierte HTML-Datei lädt MathJax beim Öffnen von einem CDN; ohne Internet zeigt sie "
    "die rohe Formel-Quelle als lesbaren Text."
)
"""Text der HTML-Export-Hinweise `MJ001` (Arbeitsblatt-Pipeline), `KZF160` (Kurzentwurf) und
`MBW006` (Material); welche Codes nur beim HTML-Export gelten, steht in
`document_diagnostics.HTML_EXPORT_ONLY_CODES`."""

_INLINE_TEX = """
    loader: { load: ['[tex]/boldsymbol'] },
    tex: {
        inlineMath: [['$$', '$$'], ['$', '$']],
        displayMath: [],
        processEscapes: true,
        packages: {'[+]': ['boldsymbol']},
    },"""
"""TeX-Teil der Inline-Profile (Kurzentwurf, Material): `$$` wie `$` inline, keine Formelzeilen."""

_PROFILES = {
    PROFILE_DOCUMENT: """{
    loader: { load: ['[tex]/boldsymbol'] },
    tex: {
        inlineMath: [['$', '$']],
        displayMath: [['$$', '$$']],
        processEscapes: true,
        packages: {'[+]': ['boldsymbol']},
    },
    svg: { fontCache: 'none' }
}""",
    PROFILE_PLAIN: """{
    tex: { inlineMath: [['$', '$']], displayMath: [['$$', '$$']], processEscapes: true },
    svg: { fontCache: 'none' }
}""",
    PROFILE_KURZENTWURF: "{" + _INLINE_TEX + "\n    svg: { fontCache: 'none' }\n}",
    PROFILE_MATERIAL: "{" + _INLINE_TEX + "\n    svg: { fontCache: 'none', linebreaks: { inline: false } }\n}",
}

_MATH_TOKEN_RE = re.compile(r"\$|\\begin\{|\\ref\{|\\eqref\{")
"""Alles, was MathJax im Text setzen könnte. Bewusst weit: Ein Fehlalarm (etwa `5 $`) kostet
nur Zeit, ein übersehener Treffer dagegen liefert rohe Formeln. Eine Prüfung der Quelle
würde Titel, Kopfzeile und Blockoptionen verpassen, deshalb zählt der fertige Body."""


def mathjax_head(profile: str) -> str:
    """Liefert den `<head>`-Schnipsel für ein Konfigurationsprofil.

    Args:
        profile: Eines der ``PROFILE_*``.

    Raises:
        KeyError: Unbekanntes Profil.

    Example:
        >>> "tex-svg.js" in mathjax_head(PROFILE_PLAIN)
        True
    """
    return f"<script>\nwindow.MathJax = {_PROFILES[profile]};\n</script>\n{_CDN_SCRIPT_TAG}"


def body_contains_math(html: str) -> bool:
    """Prüft den Body einer fertigen Seite auf mögliche Formeln.

    Example:
        >>> body_contains_math("<head>$</head><body>5 Euro</body>")
        False
        >>> body_contains_math("<head></head><body>$x$</body>")
        True
    """
    _head, separator, body = html.partition("</head>")
    return bool(_MATH_TOKEN_RE.search(body if separator else html))


def prepare_html_for_print(html: str) -> str:
    """Passt eine Seite für den Chromium-Druck an; nur `write_pdf_from_html` ruft das auf.

    - Ohne Formel im Body entfällt das MathJax-Skript ganz.
    - Sonst lädt der Browser das mitgelieferte Paket. Der Schriftpfad muss mit: MathJax
      holt Schriftteile (etwa für `\\mathbb`) sonst fest vom CDN und lässt die ganze Seite
      roh, wenn das scheitert.
    - Fehlt das Paket (unvollständiger Checkout), bleibt der CDN-Link als Rückfall.

    Args:
        html: Vollständige Seite aus einem der HTML-Erzeuger.

    Returns:
        Die druckfertige Seite; Seiten ohne MathJax-Tag bleiben unverändert.
    """
    if _CDN_SCRIPT_TAG not in html:
        return html
    if not body_contains_math(html):
        return html.replace(_CDN_SCRIPT_TAG, "")
    try:
        script = core_files().asset_path(_LOCAL_SCRIPT)
        fonts = core_files().asset_path(_LOCAL_FONTS)
    except CoreFileMissingError:
        return html
    paths = json.dumps({"fonts": fonts.as_uri()})
    local_tags = (
        f"<script>window.MathJax.loader = Object.assign(window.MathJax.loader || {{}}, {{paths: {paths}}});</script>\n"
        f'<script defer src="{script.as_uri()}"></script>'
    )
    return html.replace(_CDN_SCRIPT_TAG, local_tags)

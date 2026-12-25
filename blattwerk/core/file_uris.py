"""``file:``-URIs in lokale Pfade umrechnen (reine Pfadarithmetik, kein Plattenzugriff).

Die eine Stelle dafür: Bildquellen beim Drucken (``blatt_kern_io_pdf``) und beim
bearbeitbaren PPTX-Export (``blatt_kern_pptx_export_editable``). Gelesen wird danach
über ``core_files().read_bytes``, nie über ``urlopen`` (Prinzip F).
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname


def file_uri_to_local_path(uri_text) -> Path | None:
    """Der lokale Pfad einer ``file:``-URI, sonst ``None``.

    Netzwerkfreigaben (``file://server/freigabe/…``) werden zu UNC-Pfaden; ein führender
    Schrägstrich vor einem Laufwerksbuchstaben (``/C:/…``) entfällt.

    Args:
        uri_text: Die URI (``None`` und Leertext ergeben ``None``).

    Example:
        >>> file_uri_to_local_path("https://example.org/bild.png") is None
        True
    """
    parsed = urlparse(str(uri_text or "").strip())
    if parsed.scheme.lower() != "file":
        return None

    raw_path = unquote(parsed.path or "")
    if parsed.netloc and parsed.netloc not in {"", "localhost"}:
        raw_path = f"//{parsed.netloc}{raw_path}"

    local_text = url2pathname(raw_path)
    if len(local_text) >= 3 and local_text[0] in {"/", "\\"} and local_text[2] == ":":
        local_text = local_text[1:]

    return Path(local_text)

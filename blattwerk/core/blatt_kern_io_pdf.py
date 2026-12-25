"""Browser PDF generation (Chromium print-to-PDF) and HEIC image fallbacks.

The running-elements stamping lives in `pdf_running_elements.py` and is re-exported
here, so existing imports keep working.
"""

from __future__ import annotations

import io
import re
import shutil
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname

from .pdf_running_elements import (  # noqa: F401 -- re-exportiert (wiring.py)
    annotate_pdf_running_elements,
)
from .core_files import core_files
from .mathjax_support import prepare_html_for_print
from .print_hyphenation import hyphenate_html
from .print_service import default_print_service
from .render_job import note_file_dependency, stage
from .render_stages import STAGE_PRINT


CHROMIUM_COMMAND_CANDIDATES = ["msedge", "chrome", "chromium", "brave"]
CHROMIUM_PATH_CANDIDATES = [
    Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
    Path("C:/Program Files/Microsoft/Edge/Application/msedge.exe"),
    Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
    Path("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
    Path("C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe"),
]
_HEIC_EXTENSIONS = {".heic", ".heif"}
_IMG_SRC_PATTERN = re.compile(
    r'(<img\b[^>]*\bsrc\s*=\s*)(["\'])(.*?)(\2)',
    flags=re.IGNORECASE,
)


def _file_uri_to_local_path(uri_text):
    parsed = urlparse(str(uri_text or "").strip())
    if parsed.scheme.lower() != "file":
        return None

    raw_path = unquote(parsed.path or "")
    if parsed.netloc and parsed.netloc not in {"", "localhost"}:
        raw_path = f"//{parsed.netloc}{raw_path}"

    local_text = url2pathname(raw_path)
    if (
        len(local_text) >= 3
        and local_text[0] in {"/", "\\"}
        and local_text[2] == ":"
    ):
        local_text = local_text[1:]

    return Path(local_text)


def _open_image_with_heic_support(image_path):
    try:
        from PIL import Image
    except Exception:
        return None

    def _open_copy():
        with Image.open(io.BytesIO(core_files().read_bytes(image_path))) as opened:
            opened.load()
            image = opened.copy()
        if image.mode not in {"1", "L", "LA", "P", "RGB", "RGBA"}:
            image = image.convert("RGB")
        return image

    try:
        return _open_copy()
    except Exception:
        pass

    try:
        from pillow_heif import register_heif_opener

        register_heif_opener()
    except Exception:
        return None

    try:
        return _open_copy()
    except Exception:
        return None


def _rewrite_heic_sources_for_browser_pdf(html, temp_dir):
    source_map = {}
    next_index = 1

    def _replace(match):
        nonlocal next_index
        source_uri = match.group(3).strip()
        local_path = _file_uri_to_local_path(source_uri)
        if local_path is None or local_path.suffix.lower() not in _HEIC_EXTENSIONS:
            return match.group(0)
        if not core_files().exists(local_path):
            return match.group(0)

        converted_uri = source_map.get(source_uri)
        if converted_uri is None:
            image = _open_image_with_heic_support(local_path)
            if image is None:
                return match.group(0)

            converted_path = Path(temp_dir) / f"heic_fallback_{next_index:03d}.png"
            next_index += 1
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            core_files().write_bytes(converted_path, buffer.getvalue())
            converted_uri = core_files().real_path(converted_path).as_uri()
            source_map[source_uri] = converted_uri

        return f"{match.group(1)}{match.group(2)}{converted_uri}{match.group(4)}"

    return _IMG_SRC_PATTERN.sub(_replace, html)


def find_chromium_executable():
    """Sucht einen installierten Chromium-basierten Browser für Headless-PDF."""
    for command in CHROMIUM_COMMAND_CANDIDATES:
        resolved = shutil.which(command)
        if resolved:
            return resolved

    for candidate in CHROMIUM_PATH_CANDIDATES:
        if core_files().exists(candidate):
            return str(candidate)

    return None


def prewarm_pdf_printing():
    """Startet den Druckbrowser im Hintergrund (App-Start); ohne Browser wirkungslos."""
    browser = find_chromium_executable()
    if browser:
        default_print_service(browser).prewarm()


def _note_local_image_dependencies(html):
    """Meldet alle lokal eingebundenen Bilder, auch fehlende, an den Render-Beobachter."""
    for match in _IMG_SRC_PATTERN.finditer(html):
        local_path = _file_uri_to_local_path(match.group(3))
        if local_path is not None:
            note_file_dependency(local_path)


def write_pdf_from_html(html, out_pdf_path):
    """Schreibt HTML über einen Headless-Browser als PDF-Datei.

    Meldet die Render-Stufe ``print`` und die eingebundenen Bilder. Das ist die einzige
    Stelle mit einem Chromium-Druck, deshalb erfasst sie alle Pipelines, den zweiten
    Durchgang der Operatorenliste und den Lernhilfen-Anhang. Welcher Druckweg (Dauerbrowser
    oder Kommandozeile) greift, entscheidet `print_service`.

    Vor dem Druck laufen die beiden Druckvorbereitungen: `hyphenate_html` (weiche
    Trennstriche, weil der Headless-Browser selbst nicht trennt) und
    `prepare_html_for_print` (lokales MathJax).
    """
    browser = find_chromium_executable()
    if not browser:
        raise RuntimeError(
            "Kein Chromium-Browser gefunden. Bitte Microsoft Edge oder Google Chrome installieren."
        )

    out_pdf_path = Path(out_pdf_path)
    core_files().ensure_dir(out_pdf_path.parent)

    _note_local_image_dependencies(html)

    with stage(STAGE_PRINT), core_files().scratch_dir("blattwerk-print-html-") as temp_dir:
        html_with_fallbacks = _rewrite_heic_sources_for_browser_pdf(prepare_html_for_print(hyphenate_html(html)), temp_dir)
        temp_html_path = temp_dir / "blattwerk-render.html"
        core_files().write_bytes(temp_html_path, html_with_fallbacks.encode("utf-8"))

        default_print_service(browser).print_pdf(
            core_files().real_path(temp_html_path).as_uri(), str(core_files().real_path(out_pdf_path))
        )

        # Der Druck ist abgeschlossen; die Datei ist vollstaendig. Ein vorhandenes Ziel kann aber
        # eine *alte* Datei sein, falls Chromium nicht schreiben durfte - deshalb drucken
        # Exporte immer auf eine frische Arbeitsdatei (`export_staging`).
        if not core_files().exists(out_pdf_path):
            raise RuntimeError("PDF-Datei wurde nicht erstellt.")

        return out_pdf_path



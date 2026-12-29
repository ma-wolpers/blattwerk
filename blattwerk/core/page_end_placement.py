"""Seitenende im fertigen PDF: Operatorenlisten nach unten schieben, `fill=page`-Felder wachsen lassen.

Chromium kennt kein CSS „unten auf der Seite“ oder „bis zum Seitenende“. Deshalb
wird nach dem Rendern gemessen (Messmarken aus `page_end_probes`, gleiches Muster
wie `word_note_pdf_check`):

1. Pass 1 drucken.
2. Je Element die beiden Messmarken suchen.
3. Operatorenliste (`legend`): Steht sie allein auf ihrer Seite (kein Inhalt
   darüber im Satzspiegel), bleibt sie oben. Folgt unter ihr auf derselben Seite
   noch Inhalt (z. B. die erste Aufgabe unter einer Liste auf der Titelseite),
   bleibt sie ebenfalls an ihrer Stelle. Sonst wird sie per ``padding-top`` auf
   ihrem Wrapper so weit nach unten geschoben, dass ihre Unterkante am Ende des
   Inhaltsbereichs liegt (über der Seitenzahl, `usable_bottom`). Passt sie gar nicht auf die Restseite, hat Chromium sie
   schon unaufgeteilt auf die nächste Seite gesetzt (``break-inside: avoid-page``).
4. Schreibfeld mit `fill=page` (`fill`): Ist es das Letzte auf seiner Seite, wird
   seine Mindesthöhe um den Rest der Seite erhöht. Das CSS rundet auf ganze
   Linien/Kästchen ab (`--page-fill-step`). Steht darunter noch Inhalt, bleibt es.
5. Pass 2 nur bei mindestens einer Änderung, für alle Elemente gemeinsam.
6. Pass 2 wird nur übernommen, wenn Seitenzahl und Seite jedes Elements
   unverändert sind, kein verändertes Element über den Inhaltsbereich ragt und
   jede Seite dieselben Wörter trägt wie in Pass 1.

Liste und Feld kommen sich nicht in die Quere: Beide ändern sich nur, wenn unter
ihnen nichts mehr auf der Seite steht. Von zweien auf derselben Seite kann das
höchstens das untere sein.

**Sicherheitsregel:** Best-effort, nie ein Fehler für Nutzer:innen. Jede
Unsicherheit -- Marke fehlt oder ist doppelt, Marken auf verschiedenen Seiten,
Ausnahme beim Messen, Pass 2 weicht ab -- lässt Pass 1 unverändert (nur ein
internes Log). Danach werden nur die eigenen Messlinks entfernt.
"""

from __future__ import annotations

import logging
from pathlib import Path

from .blatt_kern_io_pdf import write_pdf_from_html
from .core_files import core_files
from .operator_legend_blocks import LEGEND_ELEMENT_ID_PREFIX
from .page_end_probes import (
    PROBE_KIND_FILL,
    PROBE_KIND_LEGEND,
    TOLERANCE_PT,
    content_area,
    has_content_above,
    has_content_below,
    has_probes,
    measure_probes,
    page_words,
    strip_probe_links,
)
from .page_fill_blocks import PAGE_FILL_ELEMENT_ID_PREFIX
from .pdf_documents import open_pdf
from .pdf_running_elements import page_number_top

_LOG = logging.getLogger(__name__)
SAFETY_PT = 1.0
"""Abstand zur Inhaltsunterkante, damit Rundung nichts auf die nächste Seite schiebt."""
MIN_SHIFT_PT = 1.0
"""Kleinere Verschiebungen oder Zuwächse lohnen keinen zweiten Druck."""


def usable_bottom(page, page_format: str, hole_punch_enabled: bool) -> float:
    """Unterste Kante in pt, bis zu der verschoben oder gewachsen werden darf.

    Das Ende des Satzspiegels, außer die Seitenzahl ragt höher hinein: Sie wird erst
    nach diesem Schritt gestempelt (`pdf_running_elements.page_number_top`) und
    würde sonst eine verschobene Liste oder ein gewachsenes Feld überdecken.
    """
    area = content_area(page.rect, page_format, hole_punch_enabled)
    return min(area.bottom, page_number_top(page.rect.width, page.rect.height))


def _room_below(doc, position, page_format: str, hole_punch_enabled: bool) -> float | None:
    """Freier Platz unter einem Element bis `usable_bottom`, ``None`` bei Inhalt darunter."""
    page = doc[position.page]
    if has_content_below(page, position.bottom, content_area(page.rect, page_format, hole_punch_enabled)):
        return None
    return usable_bottom(page, page_format, hole_punch_enabled) - position.bottom - SAFETY_PT


def compute_shifts(doc, page_format: str, hole_punch_enabled: bool) -> dict[int, float]:
    """Verschiebung je Operatorenliste in pt (nur positive, sinnvolle Werte)."""
    shifts: dict[int, float] = {}
    for index, position in measure_probes(doc, PROBE_KIND_LEGEND).items():
        if position is None:
            _LOG.info("Operatorenliste %s nicht eindeutig messbar (fehlend/mehrseitig) -- keine Verschiebung", index)
            continue
        page = doc[position.page]
        if not has_content_above(page, position.top, content_area(page.rect, page_format, hole_punch_enabled)):
            continue
        room = _room_below(doc, position, page_format, hole_punch_enabled)
        if room is None:
            _LOG.info("Operatorenliste %s: Inhalt darunter auf derselben Seite -- bleibt an ihrer Stelle", index)
        elif room > MIN_SHIFT_PT:
            shifts[index] = round(room, 2)
    return shifts


def compute_fill_heights(doc, page_format: str, hole_punch_enabled: bool) -> dict[int, float]:
    """Neue Mindesthöhe je `fill=page`-Feld in pt (nur Felder, die am Seitenende wachsen).

    Die Höhe ist die gemessene Feldhöhe (`ProbePosition.inner_height`) plus der
    freie Platz bis zum Satzspiegelende. Ein Feld mit Inhalt darunter auf derselben
    Seite fehlt im Ergebnis, ebenso ein nicht eindeutig messbares.
    """
    heights: dict[int, float] = {}
    for index, position in measure_probes(doc, PROBE_KIND_FILL).items():
        if position is None:
            _LOG.info("Schreibfeld %s (fill=page) nicht eindeutig messbar -- wächst nicht", index)
            continue
        room = _room_below(doc, position, page_format, hole_punch_enabled)
        if room is not None and room > MIN_SHIFT_PT:
            heights[index] = round(position.inner_height + room, 2)
    return heights


def page_end_style(shifts: dict[int, float], fill_heights: dict[int, float]) -> str:
    """CSS für Pass 2: Listen per ``padding-top`` verschieben, Felder per ``min-height`` wachsen lassen.

    Die Feldhöhe steht zweimal: erst als feste Länge, dann auf ganze Schritte
    abgerundet (``round(down, …, var(--page-fill-step))``). Ein Chromium ohne
    ``round()`` verwirft die zweite Angabe und nimmt die erste.
    """
    rules = [f"#{LEGEND_ELEMENT_ID_PREFIX}{index}{{padding-top:{shift}pt;}}" for index, shift in sorted(shifts.items())]
    rules += [
        f"#{PAGE_FILL_ELEMENT_ID_PREFIX}{index}>.answer{{min-height:{height}pt !important;"
        f"min-height:round(down,{height}pt,var(--page-fill-step)) !important;}}"
        for index, height in sorted(fill_heights.items())
    ]
    return f"<style>{''.join(rules)}</style>"


def _inject_style(html: str, style: str) -> str:
    return html.replace("</head>", style + "</head>", 1) if "</head>" in html else style + html


def _kind_is_stable(before, after, kind: str, changed: dict[int, float], page_format, hole_punch_enabled) -> bool:
    """Ob jedes Element der Art auf seiner Seite blieb und kein verändertes über den Satzspiegel ragt."""
    old_positions, new_positions = measure_probes(before, kind), measure_probes(after, kind)
    for index, old in old_positions.items():
        new = new_positions.get(index)
        if old is None or new is None or new.page != old.page:
            return False
        if index in changed and new.bottom > usable_bottom(after[new.page], page_format, hole_punch_enabled) + TOLERANCE_PT:
            return False
    return True


def _pass2_is_safe(before, after, shifts, fill_heights, page_format, hole_punch_enabled) -> bool:
    """Ob Pass 2 übernommen werden darf.

    Verlangt: gleiche Seitenzahl, jede Liste und jedes Feld auf der alten Seite
    und kein verändertes über den Satzspiegel hinaus, und auf jeder Seite dieselben
    Wörter wie in Pass 1. Die letzte Bedingung fängt jede Änderung ab, die fremden
    Inhalt auf eine andere Seite drückt, auch wenn die Vorabprüfung
    `has_content_below` ihn nicht gesehen hat (z. B. Inhalt, der knapp über die
    Satzspiegel-Unterkante ragt).
    """
    if after.page_count != before.page_count or page_words(after) != page_words(before):
        return False
    return _kind_is_stable(before, after, PROBE_KIND_LEGEND, shifts, page_format, hole_punch_enabled) and _kind_is_stable(
        before, after, PROBE_KIND_FILL, fill_heights, page_format, hole_punch_enabled
    )


def _measure_final(pdf_path: Path, measure) -> None:
    """Gibt ``measure`` den fertigen Druck, solange die Marken noch drin sind; ein Fehler steht nur im Log."""
    if measure is None:
        return
    try:
        with open_pdf(pdf_path) as final:
            measure(final)
    except Exception:  # Messen ist Zusatz (Druckkarte); das PDF bleibt gültig
        _LOG.warning("Seitenende: Messen des fertigen Drucks fehlgeschlagen", exc_info=True)


def write_pdf_with_page_end_layout(
    html: str, out_pdf_path, *, page_format: str, hole_punch_enabled: bool, render=write_pdf_from_html, measure=None
) -> Path:
    """Druckt ``html`` als PDF, schiebt Operatorenlisten ans Seitenende und lässt `fill=page`-Felder wachsen.

    Best-effort (siehe Modul-Docstring). Ohne Messmarken: identisch zu ``render``
    (kein zweiter Druck). Mit Messmarken, aber ohne nötige Änderung: ein Druck plus
    Entfernen der Messlinks.

    ``measure(doc)`` (optional, Druckkarte einer Klausur: `print_map.PrintMapRecorder`)
    bekommt den endgültigen Druck (Pass 1 oder übernommener Pass 2) als offenes
    Dokument, bevor die Messlinks entfernt werden; einmal, auch ohne Messmarken.
    """
    pdf_path = Path(render(html, out_pdf_path))
    if not has_probes(html):
        _measure_final(pdf_path, measure)
        return pdf_path
    pass2_path = pdf_path.with_name(pdf_path.stem + ".page-end-pass2.pdf")
    try:
        with open_pdf(pdf_path) as first:
            shifts = compute_shifts(first, page_format, hole_punch_enabled)
            fill_heights = compute_fill_heights(first, page_format, hole_punch_enabled)
        if shifts or fill_heights:
            render(_inject_style(html, page_end_style(shifts, fill_heights)), pass2_path)
            with open_pdf(pdf_path) as first, open_pdf(pass2_path) as second:
                safe = _pass2_is_safe(first, second, shifts, fill_heights, page_format, hole_punch_enabled)
            if safe:
                core_files().replace_file(pass2_path, pdf_path)
            else:
                _LOG.info("Seitenende: Pass 2 weicht ab (Seiten/Lage) -- Pass 1 bleibt")
    except Exception:  # Platzierung ist Komfort; Pass 1 bleibt in jedem Fehlerfall gültig
        _LOG.warning("Seitenende: Platzierung fehlgeschlagen -- Pass 1 bleibt", exc_info=True)
    finally:
        core_files().delete_file(pass2_path, missing_ok=True)
    _measure_final(pdf_path, measure)
    try:
        strip_probe_links(pdf_path)
    except Exception:
        _LOG.warning("Seitenende: Messlinks konnten nicht entfernt werden", exc_info=True)
    return pdf_path

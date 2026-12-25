"""Sprechernotizen für Präsentationen: `%%Kommentare%%` einer Folie als Notiztext.

Einzige Stelle, die festlegt, welche Notiz zu welcher Folie gehört:

* `slide_notes_text` sammelt die Kommentare aller Blöcke einer Folie
  (`inline_markup.spans.comment_texts`, dieselbe Regex wie das Entfernen beim
  Rendern). Optionen im Blockkopf zählen nicht.
* `share_notes_within_logical_slides` gibt jeder Schrittfolie (`-+`) die
  Notizen der *ganzen* logischen Folie, nicht nur die bis zum jeweiligen
  Schritt -- im Präsentatormodus sieht man so schon beim ersten Schritt alles,
  was zu dieser Folie zu sagen ist.

Datenfluss: `_build_presentation_slides` legt ``"notes"`` in jedes Folien-Dict,
`_render_presentation_html` hängt pro ausgegebener ``.ab-slide``-Section (in
DOM-Reihenfolge, Black-Screens mit leerer Notiz) einen Eintrag an die
Ausgabeliste ``slide_notes_out`` (Muster wie ``word_notes_out``). Der
PPTX-Export schreibt sie mit `pptx_speaker_notes.apply_speaker_notes`. Das
HTML selbst bleibt unverändert, Vorschau und PDF sind also nicht betroffen.

Eine Folie, die nur aus Kommentaren besteht, erzeugt keine Folie; ihre Blöcke
und damit ihre Notizen wandern in die nächste Folie.

GRENZE: Kommentare hinter dem letzten sichtbaren Folieninhalt (nur Kommentare
nach dem letzten ``--!``) gehören zu keiner Folie und erscheinen nicht als Notiz.
"""

from __future__ import annotations

from .inline_markup.spans import comment_texts

NOTES_SEPARATOR = "\n"
"""Trenner zwischen den Kommentaren einer Folie im Notizfeld."""


def slide_notes_text(blocks) -> str:
    """Notiztext einer Folie aus ihren Blöcken.

    Args:
        blocks: ``(block_type, options, content)``-Tupel einer Folie, Kommentare
            noch im ``content`` (wie in `_build_presentation_slides`).

    Returns:
        Alle Kommentarinhalte in Quelltextreihenfolge, durch `NOTES_SEPARATOR`
        getrennt; leer, wenn die Folie keine Kommentare hat.

    Example:
        >>> slide_notes_text([("raw", {}, "%% Hinweis %%"), ("task", {}, "Text %%Tipp%%")])
        'Hinweis\\nTipp'
    """
    notes = []
    for _block_type, _options, content in blocks:
        notes.extend(comment_texts(str(content or "")))
    return NOTES_SEPARATOR.join(notes)


def share_notes_within_logical_slides(slides) -> None:
    """Gibt allen Schrittfolien einer logischen Folie deren vollständige Notizen.

    Schrittfolien (``-+``) behalten die bisherigen Blöcke; die *letzte*
    Schrittfolie einer logischen Folie enthält deshalb alle Blöcke und damit
    alle Kommentare. Ihre Notiz wird auf alle Folien mit derselben
    ``logical_slide_number`` übertragen (in place).

    Args:
        slides: Folien-Dicts aus `_build_presentation_slides` mit den Keys
            ``"logical_slide_number"`` und ``"notes"``.
    """
    complete_notes = {}
    for slide in slides:
        complete_notes[slide.get("logical_slide_number")] = slide.get("notes", "")
    for slide in slides:
        slide["notes"] = complete_notes[slide.get("logical_slide_number")]

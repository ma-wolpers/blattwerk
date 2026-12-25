"""Laufzeitabhängigkeit bw-gui: Nachbar-Repo `<blattwerk>/../bw-gui/src` (Invariante, siehe ARCHITEKTUR.md).

blattwerk pinnt bw-gui nicht (kein Submodul); `requirements.txt` installiert den
Nachbarordner bearbeitbar (`-e ../bw-gui`). Dieser Test läuft lokal und in der
GitHub-CI auf einem frischen Checkout beider Repos nebeneinander
(`.github/workflows/quality-guardrails.yml`) und beweist damit, dass die
Installation wirklich auf den Nachbar-Checkout zeigt und nicht nur zufällig auf
einem Entwicklerrechner funktioniert.
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_bw_gui_is_loaded_from_sibling_repo():
    """bw_gui kommt aus ``<parent>/bw-gui/src``, nie aus einer verschachtelten Kopie."""
    from bw_gui.testing.import_source import assert_bw_gui_from_sibling

    assert assert_bw_gui_from_sibling(REPO_ROOT) == (REPO_ROOT.parent / "bw-gui" / "src").resolve()


def test_bw_gui_provides_widgets_blattwerk_needs():
    """Ein Baustein, den Blattwerk braucht, ist in diesem bw-gui-Stand vorhanden."""
    from bw_gui.widgets import CollapsibleSection

    assert callable(CollapsibleSection.set_collapsed)

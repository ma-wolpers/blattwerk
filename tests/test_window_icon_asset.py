"""Das Fenster-Icon zeigt auf eine mitgelieferte Datei (Regression: nach der Paket-Umbenennung fehlte es still)."""

from blattwerk.ui import window_identity


def test_window_icon_asset_exists():
    assert window_identity._ASSETS.path_for_library(window_identity.WINDOW_ICON_NAME).is_file()

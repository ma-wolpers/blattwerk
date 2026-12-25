from __future__ import annotations

from dataclasses import dataclass

VERSION = "0.5.0"
"""Programmversion; einzige Quelle, auch fuer ``pyproject.toml`` (``attr = blattwerk.app_info.VERSION``)."""


@dataclass(frozen=True)
class AppInfo:
    """Canonical identity metadata for the application."""

    name: str
    version: str
    appdata_folder: str
    window_title: str


APP_INFO = AppInfo(
    name="Blattwerk",
    version=VERSION,
    appdata_folder="blattwerk",
    window_title="Blattwerk",
)

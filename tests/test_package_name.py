"""The program is the package ``blattwerk``, next to the start script ``blattwerk.py``.

Since Schulpilot (Stufe 0.4) every app has its own top-level package name, so
several apps can share one process; before, Blattwerk, Korrektor and Kartograph
all used ``app``. The start script ``blattwerk.py`` stays (file association,
``start-blattwerk.bat`` and start menu entries call it); a regular package (with
``__init__.py``) wins over a module of the same name on the same ``sys.path``
entry, so ``import blattwerk`` always finds the package. ``pyproject.toml``
publishes only this package for ``pip install -e``.
"""

from __future__ import annotations

import importlib
from pathlib import Path

from blattwerk.app_info import APP_INFO, VERSION

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_import_blattwerk_finds_the_package_not_the_start_script():
    """``blattwerk`` resolves to ``blattwerk/__init__.py`` although ``blattwerk.py`` exists."""
    package = importlib.import_module("blattwerk")

    assert Path(package.__file__).resolve() == REPO_ROOT / "blattwerk" / "__init__.py"
    assert (REPO_ROOT / "blattwerk.py").is_file()


def test_version_has_one_source():
    """``APP_INFO.version`` and the packaging version (``pyproject.toml``) both read ``VERSION``."""
    assert APP_INFO.version == VERSION
    assert 'attr = "blattwerk.app_info.VERSION"' in (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")

from __future__ import annotations

from dataclasses import dataclass

from blattwerk.app_info import APP_INFO, AppInfo
from blattwerk.storage.core_files_adapter import install_core_files
from bw_gui.runtime import AppShellConfig


@dataclass(frozen=True)
class AppDependencies:
    """Composition-root payload for Blattwerk GUI startup."""

    app_info: AppInfo
    shell_config: AppShellConfig


def build_gui_dependencies() -> AppDependencies:
    """Build GUI startup dependencies in one explicit composition step.

    Also sets up the file layer (``install_core_files``): the core's file port and the
    bw-gui app context. Here and not in ``blattwerk.py`` because every way of building
    the GUI passes this point, also a module built by a bw-gui ``ModuleHost`` (it must
    configure the context while it is built, ``MODULE_HOST_CONTRACT.md`` invariant 4).
    """

    install_core_files()
    return AppDependencies(
        app_info=APP_INFO,
        shell_config=AppShellConfig(
            title=APP_INFO.window_title,
            geometry="980x860",
            min_width=760,
            min_height=640,
        )
    )

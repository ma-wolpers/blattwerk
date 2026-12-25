"""One key per open document: the same file always gets the same tab entry.

The open tabs, the remembered "interpret as Markdown" choices and the per-tab
settings are all looked up by this key. Two spellings of one file (``~``,
relative parts, other upper/lower case of existing folders) must not produce
two tabs, so the key asks the file system for the real path once.

Deliberately not the key of the saved recent-file list
(`blattwerk/storage/history_paths_adapter.py::normalize_recent_path`): that one
is stored in the config and therefore POSIX-spelled; this one lives only in
memory and keeps the native spelling shown in the window.
"""

from __future__ import annotations

from pathlib import Path

from bw_gui.files import query as file_query


def document_path_key(input_path: Path | str) -> str:
    """Return the stable dictionary key for a document path.

    Args:
        input_path: The document path as given (may contain ``~`` or relative
            parts; it does not have to exist yet, e.g. right before "save as").

    Returns:
        The absolute real path as native string. Parts that do not exist are
        kept as given (``Path.resolve`` semantics without ``strict``).

    Raises:
        FileServiceError: the path cannot be examined (e.g. access denied on a
            folder along the way); callers treat that like any unreadable file.

    Example:
        >>> document_path_key("a/../b") == str(Path("b").absolute())
        True
    """
    return str(file_query.real_path(Path(input_path).expanduser()))

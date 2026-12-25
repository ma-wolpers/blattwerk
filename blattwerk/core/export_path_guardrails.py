"""Guardrails for export target paths: validation plus the locked-target pre-check.

`validate_export_output_path` is the one function every exporter calls for its target,
*before* anything expensive is rendered. After Blattwerk's own checks (not empty, no
drive root, no folder, allowed suffix, not inside an internal folder of the program)
it applies the locked-target setting through the core's file port
(`core_files().prepare_export_target`, backed by bw-gui's ``ExportService``):

- „Fehler melden“ (default): a target still open in another program raises
  ``CoreFileLockedError`` right away;
- „Als ‚Name (neu)‘ speichern“: the export goes to ``Name (neu).pdf`` (then
  ``Name (neu 2).pdf`` ...).

The setting itself is bw-gui's (``export_locked_target_policy``, applied with
``apply_export_settings``); publishing the finished file (`export_staging`) applies it
once more, because a lock may appear during a long build.
"""

from __future__ import annotations

from pathlib import Path

from .core_files import core_files

_BLOCKED_TOP_LEVEL_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
}


def _is_inside(path: Path, base: Path) -> bool:
    try:
        core_files().real_path(path).relative_to(core_files().real_path(base))
        return True
    except ValueError:
        return False


def _blocked_root_folder_name(path: Path) -> str | None:
    program_root = core_files().program_root()
    if not _is_inside(path, program_root):
        return None

    relative = core_files().real_path(path).relative_to(core_files().real_path(program_root))
    if not relative.parts:
        return None

    top_level = relative.parts[0]
    if top_level.lower() in {name.lower() for name in _BLOCKED_TOP_LEVEL_DIRS}:
        return top_level
    return None


def validate_export_output_path(path_value: str | Path, *, allowed_suffixes: set[str]) -> Path:
    """Validate, normalize and lock-resolve an export target before writing files.

    Call it *before* rendering, so a locked target fails fast instead of after a long
    build. The returned path may differ from the input under „Als ‚Name (neu)‘ speichern“.

    Args:
        path_value: Requested target path.
        allowed_suffixes: Permitted file extensions, e.g. ``{".pdf", ".html"}``.

    Raises:
        ValueError: Invalid target (empty, drive root, folder, suffix, internal dir).
        CoreFileLockedError: Target open elsewhere under „Fehler melden“ (or no
            alternate name free).
        CoreFileError: The target cannot be examined.
    """

    raw_text = str(path_value or "").strip()
    if not raw_text:
        raise ValueError("Export-Zielpfad ist leer.")

    target = core_files().real_path(Path(raw_text).expanduser())

    if target == Path(target.anchor):
        raise ValueError("Export-Ziel darf nicht direkt auf ein Laufwerks-Root zeigen.")

    if core_files().is_dir(target):
        raise ValueError("Export-Ziel muss eine Datei sein, kein Ordner.")

    suffix = target.suffix.lower()
    normalized_allowed = {entry.lower() for entry in allowed_suffixes}
    if suffix not in normalized_allowed:
        allowed_label = ", ".join(sorted(normalized_allowed))
        raise ValueError(
            f"Export-Zieldatei hat ungültige Endung `{suffix or '(leer)'}`. Erlaubt: {allowed_label}."
        )

    blocked = _blocked_root_folder_name(target)
    if blocked:
        raise ValueError(
            "Export-Ziel liegt in einem internen Projektordner und ist nicht erlaubt: "
            f"{blocked}"
        )

    return core_files().prepare_export_target(target)

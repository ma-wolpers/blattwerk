"""Scan eines Ordnerbaums und planstabiler Migrationsplan (`plan.json`).

Ablauf (Plan 2.1): `lstat` vor jedem Lesen (sichert `atime` und Creation
Time) → Ausschlüsse und technische Schutzgrenzen (Skip-Gründe, keine
Klassifikation) → `classify` → nur bei `sicher` Rewrite mit Verifikation →
Planeintrag mit Identitäts-Fingerprint und Rewrite-Hash.

Ausschlüsse: `.git`, versteckte Einträge (Name mit `.` oder Windows
HIDDEN/SYSTEM), Symlinks/Junctions/Reparse Points (nie betreten),
Pfadteile passend zu `*Lerngruppen*` (ohne Groß/Klein) und `--exclude`.
Cloud-Platzhalter werden nicht gelesen (`nicht_lokal`).
"""

from __future__ import annotations

import fnmatch
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..document_type_registry import spec_for_type
from .classify import CLASSIFIER_VERSION, LEGACY_SCHILD_SUFFIX, STATUS_SAFE, classify, is_migration_source
from .files_port import FileStat, migration_files
from .fs_ops import FileIdentity, exists, is_link_or_reparse, read_bytes, real_path, stat
from ..content_hash import sha256_hex
from .rewrite import REWRITE_VERSION, EditUnsafe, decode_utf8, encode_utf8, rewrite_for_target

PLAN_SCHEMA_VERSION = 1
DEFAULT_MAX_SIZE_BYTES = 20 * 1024 * 1024
DEFAULT_EXCLUDES = ("*Lerngruppen*",)

SKIP_TOO_LARGE = "uebersprungen_groesse"
SKIP_NOT_UTF8 = "nicht_utf8"
SKIP_NOT_LOCAL = "nicht_lokal"
SKIP_REPARSE = "reparse_point"
SKIP_REWRITE_UNSAFE = "rewrite_unsicher"


@dataclass(frozen=True)
class PlanEntry:
    """Ein geplanter Migrationsschritt (alle Pfade relativ zum Root, POSIX-Schreibweise)."""

    item_id: int
    source: str
    target: str
    target_type: str
    identity: dict
    attributes: int
    readonly: bool
    atime_ns: int
    mtime_ns: int
    birthtime_ns: int | None
    rewrite_sha256: str
    signals: tuple[str, ...]
    forced: bool = False
    """Zieltyp ausdrücklich vorgegeben (z. B. für einen `conflict`); siehe `plan_forced_files`."""


@dataclass(frozen=True)
class ReportItem:
    """Eine gescannte Datei, die nicht (automatisch) migriert wird."""

    path: str
    status: str
    signals: tuple[str, ...] = ()


@dataclass
class MigrationPlan:
    """Planstabiler Migrationsplan; `--write` führt genau diesen Plan aus."""

    root: str
    entries: list[PlanEntry] = field(default_factory=list)
    report: list[ReportItem] = field(default_factory=list)
    plan_schema_version: int = PLAN_SCHEMA_VERSION
    classifier_version: int = CLASSIFIER_VERSION
    rewrite_version: int = REWRITE_VERSION

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, text: str) -> "MigrationPlan":
        """Lädt und validiert einen Plan (Versionen müssen exakt passen).

        Raises:
            PlanInvalid: bei falschem Format oder anderer Migrationslogik-Version.
        """
        try:
            data = json.loads(text)
            versions = (data["plan_schema_version"], data["classifier_version"], data["rewrite_version"])
            if versions != (PLAN_SCHEMA_VERSION, CLASSIFIER_VERSION, REWRITE_VERSION):
                raise PlanInvalid(f"Migrationslogik-Version passt nicht: {versions}")
            entries = [PlanEntry(**{**raw, "signals": tuple(raw["signals"])}) for raw in data["entries"]]
            report = [ReportItem(raw["path"], raw["status"], tuple(raw.get("signals", ()))) for raw in data["report"]]
            return cls(root=str(data["root"]), entries=entries, report=report)
        except PlanInvalid:
            raise
        except (KeyError, TypeError, ValueError) as error:
            raise PlanInvalid(f"plan.json ungültig: {error}") from error


class PlanInvalid(Exception):
    """Plan ungültig oder mit anderer Migrationslogik erstellt."""


def target_name(source_name: str, target_type: str) -> str:
    """Zielname: Quellname ohne `.kwe.md`, `.sbw` bzw. `.md` (ganzer Name, ohne Groß/Klein) plus Typ-Endung."""
    lowered = source_name.lower()
    for suffix in (".kwe.md", LEGACY_SCHILD_SUFFIX, ".md"):
        if lowered.endswith(suffix):
            return source_name[: -len(suffix)] + spec_for_type(target_type).extension
    raise ValueError(f"Keine Migrationsquelle: {source_name}")


def _excluded(relative: str, patterns: tuple[str, ...]) -> bool:
    parts = relative.split("/")
    lowered_patterns = [pattern.lower() for pattern in patterns]
    for pattern in lowered_patterns:
        if fnmatch.fnmatch(relative.lower(), pattern) or any(fnmatch.fnmatch(part.lower(), pattern) for part in parts):
            return True
    return False


def iter_candidates(root: Path, excludes: tuple[str, ...]):
    """Liefert `(pfad, relativ, lstat)` aller Kandidaten (`.md`, `.sbw`) bzw. Skip-Gründe als `(pfad, relativ, grund)`.

    *lstat* ist der ``FileStat`` des Eintrags selbst (Links nicht verfolgt).
    """
    stack = [root]
    while stack:
        directory = stack.pop()
        for path in migration_files().list_dir(directory):
            relative = path.relative_to(root).as_posix()
            if path.name == ".git" or _excluded(relative, excludes):
                continue
            lstat_result = stat(path, follow_links=False)
            if lstat_result.is_link_or_reparse:
                if is_migration_source(path.name):
                    yield path, relative, SKIP_REPARSE
                continue
            if lstat_result.hidden:
                continue
            if lstat_result.is_dir:
                stack.append(path)
            elif is_migration_source(path.name):
                yield path, relative, lstat_result


def scan(root: Path, *, excludes: tuple[str, ...] = (), max_size: int = DEFAULT_MAX_SIZE_BYTES) -> MigrationPlan:
    """Scannt `root` und erzeugt den Plan (liest nur Kandidaten, schreibt nichts)."""
    resolved_root = real_path(Path(root))
    plan = MigrationPlan(root=str(resolved_root))
    all_excludes = tuple(DEFAULT_EXCLUDES) + tuple(excludes)
    for path, relative, info in iter_candidates(resolved_root, all_excludes):
        if isinstance(info, str):
            plan.report.append(ReportItem(relative, info))
            continue
        report_or_entry = _plan_file(path, relative, info, len(plan.entries) + 1, max_size)
        if isinstance(report_or_entry, ReportItem):
            plan.report.append(report_or_entry)
        else:
            plan.entries.append(report_or_entry)
    return plan


FORCEABLE_STATUSES = frozenset({"sicher", "conflict", "unklar"})


def plan_forced_files(root: Path, files: list[Path], target_type: str, *, max_size: int = DEFAULT_MAX_SIZE_BYTES) -> MigrationPlan:
    """Plan mit ausdrücklich vorgegebenem Zieltyp für einzeln genannte Dateien.

    Nur für Dateien, die als Blattwerk erkannt sind (`sicher`, `conflict`,
    `unklar`); `kein_blattwerk` und ungültige Marker bleiben ausgeschlossen.
    Alle anderen Sicherheitsregeln (Ausschlüsse, Rewrite-Verifikation,
    Laufzeitprüfungen außer dem Klassifikationsabgleich) gelten unverändert.
    """
    resolved_root = real_path(Path(root))
    plan = MigrationPlan(root=str(resolved_root))
    for raw in files:
        path = real_path(Path(raw))
        relative = path.relative_to(resolved_root).as_posix()
        if not exists(path):
            plan.report.append(ReportItem(relative, "fehlt"))
            continue
        if is_link_or_reparse(path) or not path.name.lower().endswith(".md"):
            plan.report.append(ReportItem(relative, SKIP_REPARSE))
            continue
        result = _plan_file(path, relative, stat(path, follow_links=False), len(plan.entries) + 1, max_size, forced_type=target_type)
        (plan.report if isinstance(result, ReportItem) else plan.entries).append(result)
    return plan


def plan_single_file(path: Path, *, max_size: int = DEFAULT_MAX_SIZE_BYTES) -> MigrationPlan:
    """Ein-Datei-Plan für die GUI-Migration (dieselbe Planungslogik wie der Batch-Scan)."""
    resolved = real_path(Path(path))
    plan = MigrationPlan(root=str(resolved.parent))
    if is_link_or_reparse(resolved):
        plan.report.append(ReportItem(resolved.name, SKIP_REPARSE))
        return plan
    result = _plan_file(resolved, resolved.name, stat(resolved, follow_links=False), 1, max_size)
    (plan.report if isinstance(result, ReportItem) else plan.entries).append(result)
    return plan


def _plan_file(path: Path, relative: str, lstat_result: FileStat, item_id: int, max_size: int, *, forced_type: str | None = None):
    attributes = lstat_result.attributes
    if lstat_result.is_cloud_placeholder:
        return ReportItem(relative, SKIP_NOT_LOCAL)
    if lstat_result.size > max_size:
        return ReportItem(relative, SKIP_TOO_LARGE)
    atime_ns, mtime_ns = lstat_result.atime_ns, lstat_result.mtime_ns
    creation_ns = lstat_result.birthtime_ns
    data = read_bytes(path)
    try:
        text = decode_utf8(data)
    except UnicodeDecodeError:
        return ReportItem(relative, SKIP_NOT_UTF8)
    result = classify(path.name, text)
    if forced_type is not None:
        if result.status not in FORCEABLE_STATUSES:
            return ReportItem(relative, result.status, result.signals)
        target_type = forced_type
    elif result.status != STATUS_SAFE:
        return ReportItem(relative, result.status, result.signals)
    else:
        target_type = result.target_type
    try:
        rewritten = rewrite_for_target(text, target_type)
    except EditUnsafe:
        return ReportItem(relative, SKIP_REWRITE_UNSAFE, result.signals)
    identity = FileIdentity(len(data), mtime_ns, sha256_hex(data), lstat_result.dev, lstat_result.ino)
    return PlanEntry(
        item_id=item_id,
        source=relative,
        target=str(Path(relative).with_name(target_name(path.name, target_type)).as_posix()),
        target_type=target_type,
        identity=identity.as_dict(),
        attributes=attributes,
        readonly=lstat_result.readonly,
        atime_ns=atime_ns,
        mtime_ns=mtime_ns,
        birthtime_ns=creation_ns,
        rewrite_sha256=sha256_hex(encode_utf8(rewritten)),
        signals=result.signals,
        forced=forced_type is not None,
    )

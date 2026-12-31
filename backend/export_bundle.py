"""Helpers for building a full Incremento migration/export bundle."""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
import stat
from contextlib import closing
from pathlib import Path


TRANSIENT_USER_FILE_NAMES = {
    "mcp_token",
    ".ds_store",
    "lock",
    "lockfile",
    "singletoncookie",
    "singletonlock",
    "singletonsocket",
}


def _open_reader(source: Path) -> sqlite3.Connection:
    return sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)


def _copy_verified_database(reader: sqlite3.Connection, destination: Path) -> dict[str, str | int]:
    if reader.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise RuntimeError("Incremento database integrity check failed")
    destination.touch(exist_ok=False)
    try:
        with closing(sqlite3.connect(str(destination))) as snapshot:
            reader.backup(snapshot)
            if snapshot.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise RuntimeError("Incremento database snapshot integrity check failed")
            return {
                "integrity_check": "ok",
                "schema_version": int(snapshot.execute("PRAGMA user_version").fetchone()[0]),
            }
    except BaseException:
        destination.unlink(missing_ok=True)
        raise


def snapshot_database(source: Path, destination: Path) -> dict[str, str | int]:
    """Copy and validate through a fresh reader, independent of cached FTS state."""
    with closing(_open_reader(source)) as reader:
        return _copy_verified_database(reader, destination)


def snapshot_profile_database(
    addon_dir: str, profile: str, destination: Path, staged_stats: Path,
    *, copy_stats=shutil.copy2,
) -> dict[str, str | int]:
    """Capture the canonical statistics file at the same point as SQLite's WAL view."""
    try:
        from .paths import get_db_path, get_stats_path
        from .statistics import _stats_lock
    except ImportError:
        from paths import get_db_path, get_stats_path
        from backend.statistics import _stats_lock

    stats = get_stats_path(addon_dir, profile)
    with closing(_open_reader(get_db_path(addon_dir, profile))) as reader:
        with _stats_lock(addon_dir, profile):
            reader.execute("BEGIN")
            # BEGIN alone does not select a WAL snapshot until the first read.
            reader.execute("SELECT rootpage FROM sqlite_schema LIMIT 1").fetchone()
            try:
                mode = stats.lstat().st_mode
            except FileNotFoundError:
                mode = None
            if mode is not None and stat.S_ISREG(mode):
                copy_stats(stats, staged_stats)
            elif mode is not None and not (stat.S_ISLNK(mode) or stat.S_ISDIR(mode)):
                raise OSError("Statistics source is not a regular file.")
        return _copy_verified_database(reader, destination)


def write_snapshot_summaries(archive, database: Path, staged_addon_dir: str, profile: str) -> dict[str, int]:
    """Write the readable copies and their counts from the archived inputs."""
    try:
        from . import db
    except ImportError:
        from backend import db
    with closing(_open_reader(database)) as conn:
        tables = {
            "priorities": "priorities", "pdf_progress": "pdf_progress",
            "highlights": "pdf_highlights", "stats_rows": "stats",
        }
        counts = {key: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                  for key, table in tables.items()}
        for name, export in (
            ("priorities", db.export_priorities_json), ("pdf_progress", db.export_pdf_progress_json),
            ("highlights", db.export_highlights_json), ("stats", db.export_stats_json),
        ):
            archive.writestr(f"data/{name}.json", export(staged_addon_dir, profile, connection=conn))
    return counts


def _normalize_relpath(rel_path: str) -> str:
    rel = str(rel_path or "").replace("\\", "/").lstrip("/")
    return "" if rel == "." else rel


def should_skip_user_file(rel_path: str) -> bool:
    """Return True for transient runtime files that should not be exported."""
    rel = _normalize_relpath(rel_path)
    if not rel:
        return False

    parts = [part for part in Path(rel).parts if part not in ("", ".")]
    if "__pycache__" in parts or (parts and parts[0] in {"bookshelf_cover_cache", "session_checkpoints"}):
        return True

    name = parts[-1] if parts else ""
    if len(parts) == 1 and name.startswith(".custom_learn_stats.json.") and name.endswith(".tmp"):
        return True
    if len(parts) == 2 and parts[0] == "db_checkpoints":
        if re.fullmatch(r"[0-9]+_[0-9a-f]{32}_[a-z0-9_-]+\.tmp(?:-journal|-wal|-shm)?", name):
            return True
    if name.casefold().startswith((".mcp-", ".search-bookmarks-", ".knowledge-tree-folds-")):
        return True
    if name.casefold() == "simpletex_credentials.json" or name.casefold().startswith(".simpletex_credentials-"):
        return True
    return name.casefold() in TRANSIENT_USER_FILE_NAMES


def walk_profile_tree(root: Path):
    """A backup must fail if any profile subtree cannot be enumerated."""
    def raise_walk_error(error: OSError) -> None:
        raise error

    return os.walk(root, onerror=raise_walk_error)


def snapshot_tree(
    source_dir: str,
    dest_dir: str,
    *,
    skip_relpaths: set[str] | None = None,
) -> dict[str, int]:
    """
    Recursively copy source_dir into dest_dir.

    Returns counters describing what was copied/skipped.
    """
    src = Path(source_dir)
    dst = Path(dest_dir)
    skip_relpaths = {_normalize_relpath(p) for p in (skip_relpaths or set())}
    stats = {
        "files_copied": 0,
        "files_skipped": 0,
        "dirs_created": 0,
        "bytes_copied": 0,
    }

    if not src.exists():
        return stats

    for root, dirnames, filenames in walk_profile_tree(src):
        root_path = Path(root)
        rel_dir = _normalize_relpath(os.path.relpath(root_path, src))

        kept_dirs: list[str] = []
        for dirname in dirnames:
            source_dir = root_path / dirname
            rel_path = _normalize_relpath(
                f"{rel_dir}/{dirname}" if rel_dir else dirname
            )
            if source_dir.is_symlink():
                stats["files_skipped"] += 1
                continue
            if should_skip_user_file(rel_path):
                continue
            kept_dirs.append(dirname)
        dirnames[:] = kept_dirs

        dest_root = dst / rel_dir if rel_dir else dst
        if not dest_root.exists():
            dest_root.mkdir(parents=True, exist_ok=True)
            stats["dirs_created"] += 1

        for filename in filenames:
            rel_path = _normalize_relpath(
                f"{rel_dir}/{filename}" if rel_dir else filename
            )
            if rel_path in skip_relpaths or should_skip_user_file(rel_path):
                stats["files_skipped"] += 1
                continue

            src_path = root_path / filename
            dest_path = dest_root / filename
            if src_path.is_symlink():
                stats["files_skipped"] += 1
                continue
            shutil.copy2(src_path, dest_path)
            stats["files_copied"] += 1
            stats["bytes_copied"] += dest_path.stat().st_size

    return stats

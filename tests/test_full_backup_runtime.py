"""Full-backup regressions at the SQLite/file boundary, without a live profile."""

import ast
import datetime
import errno
import json
import sqlite3
import tempfile
import zipfile
from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import pytest

import db
import export_bundle
import paths
from backend.i18n import Translator
from backend.restore_bundle import BackupValidationError, verify_profile_file_counts


class _StaleFTSConnection(sqlite3.Connection):
    """Reproduce the live worker's FTS error on an otherwise healthy database."""

    def execute(self, sql, parameters=()):
        if sql == "PRAGMA integrity_check":
            return super().execute(
                "SELECT 'malformed inverted index for FTS5 table main.pdf_text_fts'"
            )
        return super().execute(sql, parameters)


@pytest.mark.parametrize("automatic", [False, True], ids=["manual", "automatic"])
@pytest.mark.parametrize("activity", ["idle", "uncommitted", "concurrent"])
def test_full_backup_saves_healthy_database_despite_cached_connection_fts_error(
    tmp_path, monkeypatch, automatic, activity,
):
    addon_dir = str(tmp_path / "addon")
    source = paths.get_db_path(addon_dir, "P")
    source.parent.mkdir(parents=True)
    conn = sqlite3.connect(source, factory=_StaleFTSConnection)
    try:
        db._initialize_database(conn)
        conn.execute(
            "INSERT INTO pdf_text_index(card_id, page, text) VALUES(1, 1, 'searchable example')"
        )
        conn.commit()
        if activity != "idle":
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("INSERT INTO priorities VALUES(11,42)")
            conn.commit()
            stats_path = paths.get_stats_path(addon_dir, "P")
            stats_path.write_text('{"lifetime":{"type":{"items":12},"tags":{},"mode":{}}}')
        if activity == "uncommitted":
            conn.execute("INSERT INTO priorities VALUES(22,77)")
        before = source.read_bytes()
        with sqlite3.connect(source) as fresh:
            assert fresh.execute("PRAGMA integrity_check").fetchall() == [("ok",)]

        class _PackageExporter:
            count = 1
            output_path = None

            def __init__(self, _collection):
                pass

            def exportInto(self, path):
                self.__class__.output_path = Path(path)
                Path(path).write_bytes(b"Anki package boundary")
                if activity == "concurrent":
                    with sqlite3.connect(source) as writer:
                        writer.execute("INSERT INTO priorities VALUES(33,8)")
                    stats_path.write_text('{"lifetime":{"type":{"items":99},"tags":{},"mode":{}}}')

        entrypoint = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
        start = next(
            node for node in ast.parse(entrypoint).body
            if isinstance(node, ast.FunctionDef) and node.name == "_start_full_backup"
        )
        task = next(
            node for node in start.body
            if isinstance(node, ast.FunctionDef) and node.name == "_task"
        )
        target = tmp_path / "backup.zip"
        work_file = tmp_path / "work.zip"
        system_temp = tmp_path / "system-temp"
        system_temp.mkdir()
        monkeypatch.setattr(tempfile, "tempdir", str(system_temp))
        progress_stages = []
        namespace = {
            "_active_profile": lambda: "P",
            "profile": "P",
            "profile_display_name": "P",
            "_ADDON_DIR": addon_dir,
            "_paths": paths,
            "get_connection": lambda *_: conn,
            "sqlite3": sqlite3,
            "tempfile": tempfile,
            "Path": Path,
            "DB_NAME": db.DB_NAME,
            "_progress": progress_stages.append,
            "_t": Translator("en").t,
            "FullBackupPackageExporter": _PackageExporter,
            "collection": object(),
            "hooks": SimpleNamespace(media_files_did_export=[]),
            "snapshot_tree": export_bundle.snapshot_tree,
            "walk_profile_tree": export_bundle.walk_profile_tree,
            "verify_profile_file_counts": verify_profile_file_counts,
            "snapshot_profile_database": export_bundle.snapshot_profile_database,
            "write_snapshot_summaries": export_bundle.write_snapshot_summaries,
            "user_files_dir": str(source.parent),
            "zipfile": zipfile,
            "archive_tmp_path": str(work_file),
            "staging_directory": target.parent,
            "os": __import__("os"),
            "json": json,
            "config": {},
            "_restore_instructions": lambda: "Restore instructions",
            "today": datetime.date(2026, 1, 1).isoformat(),
            "mw": SimpleNamespace(pm=SimpleNamespace(meta={})),
            "path": str(target),
            "automatic_policy": {"versions": 3} if automatic else None,
            "_backup_schedule": __import__("backup_schedule"),
        }
        exec(compile(ast.Module(body=[task], type_ignores=[]), "__init__.py", "exec"), namespace)

        read_bytes = Path.read_bytes

        def reject_whole_snapshot_read(path):
            if path.name == db.DB_NAME and path != source:
                pytest.fail("Building the ZIP attempted to load the full SQLite snapshot into memory")
            return read_bytes(path)

        with monkeypatch.context() as during_backup:
            during_backup.setattr(Path, "read_bytes", reject_whole_snapshot_read)
            result = namespace["_task"]()

        assert result["anki_cards_exported"] == 1
        assert not work_file.exists()
        with zipfile.ZipFile(target) as archive:
            assert archive.testzip() is None
            manifest = json.loads(archive.read("manifest.json"))
            assert manifest["database"]["integrity_check"] == "ok"
            profile_members = [entry for entry in archive.infolist() if entry.filename.startswith("user_files/P/")]
            assert manifest["counts"]["user_files_copied"] == len(profile_members)
            assert manifest["counts"]["user_files_bytes"] == sum(entry.file_size for entry in profile_members)
            restored = tmp_path / "restored.db"
            restored.write_bytes(archive.read("user_files/P/incremento.db"))
            if activity != "idle":
                assert json.loads(archive.read("data/priorities.json")) == {"11": 42.0}
                assert json.loads(archive.read("data/stats.json"))["lifetime"]["type"] == {"items": 12}
                archived_stats = json.loads(archive.read("user_files/P/custom_learn_stats.json"))
                assert archived_stats["lifetime"]["type"] == {"items": 12}
                assert manifest["counts"]["priorities"] == 1
        with sqlite3.connect(restored) as restored_conn:
            assert restored_conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            assert restored_conn.execute(
                "SELECT card_id, page FROM pdf_text_fts WHERE pdf_text_fts MATCH 'searchable'"
            ).fetchall() == [(1, 1)]
            if activity != "idle":
                assert restored_conn.execute("SELECT * FROM priorities").fetchall() == [(11, 42.0)]
        if activity == "idle":
            assert source.read_bytes() == before
        if activity == "uncommitted":
            assert conn.in_transaction
            conn.rollback()
            assert conn.execute("SELECT * FROM priorities").fetchall() == [(11, 42.0)]
        assert progress_stages == [namespace["_t"](key) for key in (
            "root_backup_activity_snapshotting", "root_backup_activity_creating_package",
            "root_backup_activity_snapshotting", "root_backup_activity_writing_zip",
            "admin_full_restore_checking_backup",
        )]
        assert _PackageExporter.output_path.parent.parent == target.parent
        assert not _PackageExporter.output_path.parent.exists()
        assert list(system_temp.iterdir()) == []
    finally:
        conn.close()


@pytest.mark.parametrize("automatic", [False, True], ids=["manual", "automatic"])
@pytest.mark.parametrize("failure", ["package", "zip", "unreadable-stage", "missing-stage-file", "changed-stage-size"])
def test_failed_full_backup_cleans_destination_staging_and_preserves_previous_backup(
    tmp_path, monkeypatch, automatic, failure,
):
    source = paths.get_db_path(str(tmp_path / "addon"), "P")
    source.parent.mkdir(parents=True)
    writing = source.parent / "writing"
    writing.mkdir()
    (writing / "note.md").write_text("original", encoding="utf-8")
    system_temp = tmp_path / "system-temp"
    system_temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(system_temp))
    target = tmp_path / "backup.zip"
    target.write_bytes(b"previous verified backup")
    work_file = tmp_path / ".incremento-backup-test.zip"
    work_file.touch()
    package_paths = []

    class _PackageExporter:
        def __init__(self, _collection):
            pass

        def exportInto(self, path):
            package_paths.append(Path(path))
            Path(path).write_bytes(b"partial package")
            if failure == "package":
                raise OSError(errno.ENOSPC, "No space left on device")

    if failure == "zip":
        def fail_zip_write(self, *args, **kwargs):
            raise OSError(errno.ENOSPC, "No space left on device")

        monkeypatch.setattr(zipfile.ZipFile, "write", fail_zip_write)
    if failure == "unreadable-stage":
        import os
        scandir = os.scandir

        def fail_reading_staged_writing(path):
            if isinstance(path, (str, Path)) and Path(path).name == "writing" and "bundle" in Path(path).parts:
                raise PermissionError(errno.EACCES, "Staged folder unavailable")
            return scandir(path)

        monkeypatch.setattr(os, "scandir", fail_reading_staged_writing)

    def staging_progress(message):
        if failure not in {"missing-stage-file", "changed-stage-size"} or message != Translator("en").t("root_backup_activity_writing_zip"):
            return
        (staged_note,) = tmp_path.glob("incremento_export_*/bundle/user_files/P/writing/note.md")
        if failure == "changed-stage-size":
            staged_note.write_text("short", encoding="utf-8")
        else:
            staged_note.unlink()

    entrypoint = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
    start = next(
        node for node in ast.parse(entrypoint).body
        if isinstance(node, ast.FunctionDef) and node.name == "_start_full_backup"
    )
    functions = [
        node for node in start.body
        if isinstance(node, ast.FunctionDef) and node.name in {"_task", "_on_done"}
    ]
    with sqlite3.connect(source) as conn:
        db._initialize_database(conn)
        namespace = {
            "_active_profile": lambda: "P", "profile": "P",
            "_ADDON_DIR": str(tmp_path / "addon"), "_paths": paths,
            "get_connection": lambda *_: conn, "DB_NAME": db.DB_NAME,
            "tempfile": tempfile, "Path": Path, "os": __import__("os"),
            "_progress": staging_progress, "_t": Translator("en").t,
            "FullBackupPackageExporter": _PackageExporter, "collection": object(),
            "hooks": SimpleNamespace(media_files_did_export=[]),
            "snapshot_profile_database": export_bundle.snapshot_profile_database,
            "write_snapshot_summaries": export_bundle.write_snapshot_summaries,
            "snapshot_tree": export_bundle.snapshot_tree,
            "walk_profile_tree": export_bundle.walk_profile_tree,
            "verify_profile_file_counts": verify_profile_file_counts,
            "user_files_dir": str(source.parent), "zipfile": zipfile,
            "staging_directory": target.parent, "archive_tmp_path": str(work_file),
            "path": str(target), "automatic_policy": {"versions": 3} if automatic else None,
            "close_triggered": False, "_full_backup_running": True,
            "fail_activity": lambda *_: None, "activity_id": "backup",
            "tooltip": lambda *_: None,
            "json": json, "config": {}, "_restore_instructions": lambda: "Restore instructions",
            "today": "2026-01-01", "mw": SimpleNamespace(pm=SimpleNamespace(meta={})),
            "profile_display_name": "P", "_backup_schedule": __import__("backup_schedule"),
        }
        exec(compile(ast.Module(body=functions, type_ignores=[]), "__init__.py", "exec"), namespace)
        future = Future()
        expected = BackupValidationError if failure in {"missing-stage-file", "changed-stage-size"} else OSError
        with pytest.raises(expected) as error:
            namespace["_task"]()
        if failure in {"package", "zip"}:
            assert error.value.errno == errno.ENOSPC
        elif failure == "unreadable-stage":
            assert error.value.errno == errno.EACCES
        else:
            assert "does not match the manifest" in str(error.value)
        future.set_exception(error.value)
        namespace["_on_done"](future)

    assert target.read_bytes() == b"previous verified backup"
    assert not work_file.exists()
    assert namespace["_full_backup_running"] is False
    assert namespace["hooks"].media_files_did_export == []
    assert len(package_paths) == 1
    assert package_paths[0].parent.parent == target.parent
    assert not package_paths[0].parent.exists()
    assert list(system_temp.iterdir()) == []

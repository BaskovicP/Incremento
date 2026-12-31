import os
import json
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

import export_bundle


def test_profile_backup_excludes_mcp_authorization_token(tmp_path):
    source = tmp_path / "profile"
    source.mkdir()
    (source / "mcp_token").write_text("do-not-export")
    (source / "book.txt").write_text("keep")
    export_bundle.snapshot_tree(str(source), str(tmp_path / "backup"))
    assert sorted(p.name for p in (tmp_path / "backup").iterdir()) == ["book.txt"]


def test_profile_backup_retains_durable_mcp_history_and_assets_but_not_staged_writes(tmp_path):
    source=tmp_path/'profile'
    source.mkdir()
    (source/'mcp_history.json').write_text('private history')
    (source/'mcp_undo_files').mkdir()
    (source/'mcp_undo_files'/'saved.apkg').write_bytes(b'private recovery package')
    (source/'.mcp-history-staging').write_text('partial history')
    (source/'.mcp-writing-staging').write_text('partial writing')
    target=tmp_path/'backup'
    export_bundle.snapshot_tree(str(source),str(target))
    assert (target/'mcp_history.json').read_text()=='private history'
    assert (target/'mcp_undo_files'/'saved.apkg').read_bytes()==b'private recovery package'
    assert not (target/'.mcp-history-staging').exists()
    assert not (target/'.mcp-writing-staging').exists()


def test_profile_backup_never_copies_saved_simpletex_credentials_or_staged_writes(tmp_path):
    source, destination = tmp_path / "profile", tmp_path / "backup"
    source.mkdir()
    (source / "simpletex_credentials.json").write_text("private-secret")
    (source / ".simpletex_credentials-staged.tmp").write_text("private-secret")
    (source / "document.txt").write_text("content")
    stats = export_bundle.snapshot_tree(str(source), str(destination))
    assert sorted(p.name for p in destination.iterdir()) == ["document.txt"]
    assert stats["files_skipped"] == 2


def test_should_skip_transient_runtime_files():
    assert export_bundle.should_skip_user_file("video_profile/SingletonLock") is True
    assert export_bundle.should_skip_user_file("web_profile/lockfile") is True
    assert export_bundle.should_skip_user_file("session_checkpoints/123.json") is True
    assert export_bundle.should_skip_user_file("__pycache__/module.pyc") is True
    assert export_bundle.should_skip_user_file("writing/note.md") is False
    assert export_bundle.should_skip_user_file(".search-bookmarks-staged.tmp") is True
    assert export_bundle.should_skip_user_file("search_bookmarks.json") is False
    assert export_bundle.should_skip_user_file(".knowledge-tree-folds-staged.tmp") is True
    assert export_bundle.should_skip_user_file("knowledge_tree_folds.json") is False


def test_profile_snapshot_omits_in_progress_statistics_and_checkpoint_files(tmp_path):
    source, target = tmp_path / "profile", tmp_path / "backup"
    checkpoints = source / "db_checkpoints"
    files = source / "files"
    checkpoints.mkdir(parents=True)
    files.mkdir()
    checkpoint = "1796901738_8a63c23c23074925ab9c640520bdd266_sqlite_editor"
    stats_temp = ".custom_learn_stats.json.ab12cd34.tmp"
    keep = [
        source / "custom_learn_stats.json",
        checkpoints / (checkpoint + ".sqlite3"),
        checkpoints / "other.tmp",
        files / stats_temp,
        files / (checkpoint + ".tmp"),
    ]
    skip = [source / stats_temp] + [
        checkpoints / (checkpoint + suffix) for suffix in (".tmp", ".tmp-journal", ".tmp-wal", ".tmp-shm")
    ]
    for path in keep + skip:
        path.write_bytes(path.name.encode())

    export_bundle.snapshot_tree(str(source), str(target))

    assert sorted(path.relative_to(target) for path in target.rglob("*") if path.is_file()) == sorted(
        path.relative_to(source) for path in keep
    )


def test_snapshot_tree_copies_files_and_skips_transient_entries():
    with tempfile.TemporaryDirectory() as src_dir, tempfile.TemporaryDirectory() as dst_dir:
        os.makedirs(os.path.join(src_dir, "writing"), exist_ok=True)
        os.makedirs(os.path.join(src_dir, "video_profile"), exist_ok=True)
        os.makedirs(os.path.join(src_dir, "__pycache__"), exist_ok=True)

        with open(os.path.join(src_dir, "writing", "note.md"), "w", encoding="utf-8") as fh:
            fh.write("hello")
        with open(os.path.join(src_dir, "incremento.db"), "w", encoding="utf-8") as fh:
            fh.write("db")
        with open(
            os.path.join(src_dir, "video_profile", "SingletonLock"), "w", encoding="utf-8"
        ) as fh:
            fh.write("lock")
        with open(os.path.join(src_dir, "__pycache__", "module.pyc"), "w", encoding="utf-8") as fh:
            fh.write("cache")

        stats = export_bundle.snapshot_tree(
            src_dir,
            dst_dir,
            skip_relpaths={"incremento.db"},
        )

        assert os.path.isfile(os.path.join(dst_dir, "writing", "note.md"))
        assert not os.path.exists(os.path.join(dst_dir, "incremento.db"))
        assert not os.path.exists(
            os.path.join(dst_dir, "video_profile", "SingletonLock")
        )
        assert not os.path.exists(os.path.join(dst_dir, "__pycache__", "module.pyc"))
        assert stats["files_copied"] == 1
        assert stats["files_skipped"] == 2


def test_snapshot_tree_does_not_follow_profile_symlinks(tmp_path):
    source = tmp_path / "profile"
    destination = tmp_path / "snapshot"
    outside = tmp_path / "outside.txt"
    source.mkdir()
    outside.write_text("private outside data", encoding="utf-8")
    try:
        (source / "linked.txt").symlink_to(outside)
    except OSError:
        return

    stats = export_bundle.snapshot_tree(str(source), str(destination))

    assert not (destination / "linked.txt").exists()
    assert stats["files_copied"] == 0
    assert stats["files_skipped"] == 1


@pytest.mark.parametrize("source_update", ["edit", "remove"])
def test_snapshot_byte_count_matches_staged_file_after_a_concurrent_source_update(tmp_path, monkeypatch, source_update):
    source = tmp_path / "profile"
    source.mkdir()
    document = source / "draft.md"
    document.write_bytes(b"original")
    destination = tmp_path / "snapshot"
    copy_file = export_bundle.shutil.copy2

    def copy_then_update(src, dst):
        copy_file(src, dst)
        if source_update == "edit":
            document.write_bytes(b"longer updated writing")
        else:
            document.unlink()

    monkeypatch.setattr(export_bundle.shutil, "copy2", copy_then_update)
    stats = export_bundle.snapshot_tree(str(source), str(destination))

    assert (destination / "draft.md").read_bytes() == b"original"
    assert stats["bytes_copied"] == len(b"original")


def test_unreadable_profile_subfolder_stops_backup_instead_of_silently_omitting_files(tmp_path, monkeypatch):
    source, destination = tmp_path / "profile", tmp_path / "snapshot"
    writing = source / "writing"
    writing.mkdir(parents=True)
    (writing / "draft.md").write_text("saved draft")
    scandir = os.scandir

    def reject_writing_dir(path):
        if path == str(writing):
            raise PermissionError("Unreadable test subdirectory")
        return scandir(path)

    monkeypatch.setattr(os, "scandir", reject_writing_dir)
    with pytest.raises(PermissionError, match="Unreadable test subdirectory"):
        export_bundle.snapshot_tree(str(source), str(destination))


def test_database_snapshot_includes_committed_wal_data_without_changing_source(tmp_path):
    source = tmp_path / "profile #1.db"
    destination = tmp_path / "snapshot.db"
    conn = sqlite3.connect(source)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("CREATE VIRTUAL TABLE documents USING fts5(text)")
        conn.execute("INSERT INTO documents VALUES('searchable example')")
        conn.execute("PRAGMA user_version=12")
        conn.commit()
        before = source.read_bytes()

        result = export_bundle.snapshot_database(source, destination)

        assert result == {"integrity_check": "ok", "schema_version": 12}
        assert source.read_bytes() == before
        with sqlite3.connect(destination) as copied:
            assert copied.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            assert copied.execute(
                "SELECT text FROM documents WHERE documents MATCH 'searchable'"
            ).fetchall() == [("searchable example",)]
    finally:
        conn.close()


def test_stats_writer_can_finish_during_slow_database_copy_without_splitting_snapshot(tmp_path, monkeypatch):
    from backend import db, statistics

    addon, profile = str(tmp_path / "addon"), "Reading"
    first = {"lifetime": {"type": {"items": 12}, "tags": {}, "mode": {}}}
    second = {"lifetime": {"type": {"items": 13}, "tags": {}, "mode": {}}}
    statistics.save_stats(addon, profile, first)
    copying, saved = Event(), Event()
    staged_db, staged_stats = tmp_path / "copied.db", tmp_path / "copied.json"
    connect = sqlite3.connect

    class DelayedCopy(sqlite3.Connection):
        def backup(self, target, **kwargs):
            copying.set()
            assert saved.wait(5), "the statistics writer was blocked by the database backup"
            return super().backup(target, **kwargs)

    def open_reader(database, **kwargs):
        if kwargs.get("uri"):
            kwargs["factory"] = DelayedCopy
        return connect(database, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", open_reader)
    try:
        with ThreadPoolExecutor(1) as pool:
            result = pool.submit(export_bundle.snapshot_profile_database, addon, profile, staged_db, staged_stats)
            assert copying.wait(5)
            try:
                statistics.save_stats(addon, profile, second)
            finally:
                saved.set()
            result.result(timeout=5)
        assert json.loads(staged_stats.read_text()) == first
        with connect(staged_db) as copied:
            assert json.loads(copied.execute("SELECT data FROM stats WHERE scope='lifetime'").fetchone()[0]) == first["lifetime"]
        assert statistics.load_stats(addon, profile) == second
    finally:
        db.close_connection(addon, profile)


def test_database_snapshot_rejects_real_integrity_error_without_creating_copy(tmp_path):
    source = tmp_path / "corrupt.db"
    destination = tmp_path / "snapshot.db"
    with sqlite3.connect(source) as conn:
        conn.execute("CREATE TABLE example(value INTEGER CHECK(value > 0))")
        conn.execute("PRAGMA ignore_check_constraints=ON")
        conn.execute("INSERT INTO example VALUES(-1)")
    before = source.read_bytes()

    with pytest.raises(RuntimeError, match="integrity check failed"):
        export_bundle.snapshot_database(source, destination)

    assert source.read_bytes() == before
    assert not destination.exists()


def test_database_snapshot_rejects_missing_source_without_creating_database(tmp_path):
    source = tmp_path / "missing.db"
    destination = tmp_path / "snapshot.db"

    with pytest.raises(sqlite3.OperationalError):
        export_bundle.snapshot_database(source, destination)

    assert not source.exists()
    assert not destination.exists()


def test_database_snapshot_preserves_existing_destination(tmp_path):
    source = tmp_path / "source.db"
    destination = tmp_path / "previous.db"
    with sqlite3.connect(source) as conn:
        conn.execute("CREATE TABLE example(value INTEGER)")
    destination.write_bytes(b"previous backup")

    with pytest.raises(FileExistsError):
        export_bundle.snapshot_database(source, destination)

    assert destination.read_bytes() == b"previous backup"


@pytest.mark.parametrize("failure", ["copy", "validation"])
def test_database_snapshot_removes_partial_copy_on_failure(monkeypatch, tmp_path, failure):
    source = tmp_path / "source.db"
    destination = tmp_path / "snapshot.db"
    with sqlite3.connect(source) as conn:
        conn.execute("CREATE TABLE example(value INTEGER CHECK(value > 0))")
        conn.execute("INSERT INTO example VALUES(1)")
    before = source.read_bytes()
    connect = sqlite3.connect

    class _InterruptedBackup(sqlite3.Connection):
        def backup(self, target, **kwargs):
            super().backup(target, **kwargs)
            if failure == "copy":
                raise sqlite3.OperationalError("interrupted copy")
            target.execute("PRAGMA ignore_check_constraints=ON")
            target.execute("INSERT INTO example VALUES(-1)")
            target.commit()
            target.execute("PRAGMA ignore_check_constraints=OFF")

    def open_connection(database, **kwargs):
        if kwargs.get("uri"):
            kwargs["factory"] = _InterruptedBackup
        return connect(database, **kwargs)

    monkeypatch.setattr(export_bundle.sqlite3, "connect", open_connection)
    error = sqlite3.OperationalError if failure == "copy" else RuntimeError
    with pytest.raises(error, match="interrupted copy|snapshot integrity check failed"):
        export_bundle.snapshot_database(source, destination)

    assert source.read_bytes() == before
    assert not destination.exists()

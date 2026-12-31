"""Tests for backend/db.py"""
import sqlite3
import tempfile
import os
from unittest.mock import patch

import db
import pytest
import web_extract_anchors


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _fresh_dir():
    """Return a new temp directory; caller is responsible for cleanup."""
    return tempfile.mkdtemp()


def _reset_db_module():
    """Reset module-level connection state between tests."""
    db.close_connection()


# ---------------------------------------------------------------------------
# get_connection — basic connectivity and table creation
# ---------------------------------------------------------------------------


class TestGetConnection:
    def setup_method(self):
        _reset_db_module()

    def teardown_method(self):
        _reset_db_module()

    def test_returns_sqlite_connection(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        assert isinstance(conn, sqlite3.Connection)

    def test_creates_pdf_progress_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "pdf_progress" in tables
        columns = [r[1] for r in conn.execute("PRAGMA table_info(pdf_progress)").fetchall()]
        assert "scroll_ratio" in columns
        assert "read_anchor_json" in columns
        assert "appearance_mode" in columns

    def test_creates_pdf_daily_limits_tables(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "pdf_daily_limits" in tables
        assert "pdf_daily_limit_usage" in tables

    def test_creates_pdf_highlights_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "pdf_highlights" in tables

    def test_creates_pdf_card_sources_highlight_id_column_and_unique_index(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        columns = [r[1] for r in conn.execute("PRAGMA table_info(pdf_card_sources)").fetchall()]
        indexes = conn.execute("PRAGMA index_list(pdf_card_sources)").fetchall()
        assert "highlight_id" in columns
        assert any(row[1] == "idx_pcs_card_highlight_unique" for row in indexes)

    def test_migrates_existing_pdf_card_sources_to_add_highlight_id(self):
        addon_dir = _fresh_dir()
        db_path = os.path.join(addon_dir, "user_files", "TestProfile", "incremento.db")
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.execute(
            "CREATE TABLE pdf_card_sources ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "pdf_card_id INTEGER NOT NULL, "
            "page INTEGER NOT NULL, "
            "note_id INTEGER NOT NULL, "
            "excerpt TEXT NOT NULL DEFAULT '', "
            "pdf_filename TEXT NOT NULL DEFAULT '')"
        )
        conn.commit()
        conn.close()

        upgraded = db.get_connection(addon_dir, "TestProfile")
        columns = [r[1] for r in upgraded.execute("PRAGMA table_info(pdf_card_sources)").fetchall()]

        assert "highlight_id" in columns

    def test_backfills_rule_revision_ledger_from_consumed_history(self):
        addon_dir = _fresh_dir()
        db_path = os.path.join(
            addon_dir,
            "user_files",
            "TestProfile",
            "incremento.db",
        )
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.execute(
            "CREATE TABLE custom_schedule_review_history ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "card_id INTEGER NOT NULL, "
            "anki_revlog_id INTEGER NOT NULL, "
            "scheduled_interval INTEGER NOT NULL DEFAULT 1, "
            "custom_schedule_mode TEXT NOT NULL DEFAULT '', "
            "custom_schedule_rule_json TEXT NOT NULL DEFAULT '', "
            "consumed_one_time INTEGER NOT NULL DEFAULT 0, "
            "reviewed_at INTEGER NOT NULL DEFAULT 0)"
        )
        conn.execute(
            "INSERT INTO custom_schedule_review_history "
            "(card_id, anki_revlog_id, custom_schedule_rule_json, "
            "consumed_one_time, reviewed_at) VALUES (?, ?, ?, ?, ?)",
            (42, 100, '{"revision":7}', 1, 100),
        )
        conn.commit()
        conn.close()

        upgraded = db.get_connection(addon_dir, "TestProfile")
        ledger_revision = upgraded.execute(
            "SELECT last_revision FROM custom_schedule_rule_versions "
            "WHERE card_id = ?",
            (42,),
        ).fetchone()[0]
        recreated = db.set_custom_schedule_rule(
            addon_dir,
            "TestProfile",
            42,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )

        assert ledger_revision == 7
        assert recreated["revision"] == 8

    def test_creates_priorities_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "priorities" in tables

    def test_creates_pdf_text_index_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "pdf_text_index" in tables

    def test_creates_web_card_sources_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "web_card_sources" in tables
        columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(web_card_sources)").fetchall()
        }
        assert "anchors_json" in columns

    def test_creates_web_progress_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "web_progress" in tables

    def test_creates_browser_media_refs_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "browser_media_refs" in tables

    def test_creates_reader_bookmarks_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "reader_bookmarks" in tables
        columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(reader_bookmarks)").fetchall()
        }
        assert "comment_text" in columns

    def test_creates_writing_progress_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "writing_progress" in tables

    def test_creates_writing_word_stats_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "writing_word_stats" in tables

    def test_creates_reviewer_recent_tags_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "reviewer_recent_tags" in tables

    def test_creates_topic_postpones_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "topic_postpones" in tables

    def test_creates_item_postpones_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "item_postpones" in tables

    def test_creates_custom_schedule_rules_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "custom_schedule_rules" in tables
        assert "custom_schedule_review_history" in tables

    def test_creates_knowledge_tree_nodes_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "knowledge_tree_nodes" in tables

    def test_creates_knowledge_tree_postpone_presets_table(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "knowledge_tree_postpone_presets" in tables

    def test_db_file_created_inside_user_files(self):
        addon_dir = _fresh_dir()
        db.get_connection(addon_dir, "TestProfile")
        expected = os.path.join(addon_dir, "user_files", "TestProfile", db.DB_NAME)
        assert os.path.isfile(expected)

    def test_idempotent_same_dir_reuses_connection(self):
        addon_dir = _fresh_dir()
        conn1 = db.get_connection(addon_dir, "TestProfile")
        conn2 = db.get_connection(addon_dir, "TestProfile")
        assert conn1 is conn2

    def test_different_dir_creates_new_connection(self):
        dir1 = _fresh_dir()
        dir2 = _fresh_dir()
        conn1 = db.get_connection(dir1, "TestProfile")
        _reset_db_module()
        conn2 = db.get_connection(dir2, "TestProfile")
        # Both are valid connections but to different files
        assert isinstance(conn1, sqlite3.Connection)
        assert isinstance(conn2, sqlite3.Connection)
        assert conn1 is not conn2


class TestDatabaseEditorHelpers:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_create_database_checkpoint_copies_profile_db(self):
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute("INSERT OR REPLACE INTO priorities(card_id, priority) VALUES (?, ?)", (77, 12.5))
        conn.commit()

        checkpoint = db.create_database_checkpoint(self.addon_dir, "TestProfile", label="sqlite_editor")

        assert checkpoint["filename"].endswith("_sqlite_editor.sqlite3")
        assert os.path.isfile(checkpoint["path"])
        snapshot_conn = sqlite3.connect(checkpoint["path"])
        try:
            row = snapshot_conn.execute(
                "SELECT priority FROM priorities WHERE card_id = ?",
                (77,),
            ).fetchone()
        finally:
            snapshot_conn.close()
        assert row == (12.5,)

    def test_two_checkpoints_in_one_second_preserve_both_snapshots(self, monkeypatch):
        from contextlib import closing

        monkeypatch.setattr(db.time, "time", lambda: 1_700_000_000)
        conn = db.get_connection(self.addon_dir, "TestProfile")
        with conn:
            conn.execute("INSERT INTO priorities VALUES (77, 12.5)")
        first = db.create_database_checkpoint(self.addon_dir, "TestProfile")
        with conn:
            conn.execute("UPDATE priorities SET priority=15 WHERE card_id=77")
        second = db.create_database_checkpoint(self.addon_dir, "TestProfile")
        assert first["created_at"] == second["created_at"]
        assert first["path"] != second["path"]
        for snapshot, expected in [(first, 12.5), (second, 15.0)]:
            with closing(sqlite3.connect(snapshot["path"])) as reader:
                assert reader.execute("SELECT priority FROM priorities WHERE card_id=77").fetchone() == (expected,)

    def test_checkpoint_reads_only_committed_state_and_keeps_open_transaction(self):
        from contextlib import closing

        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute("INSERT INTO priorities VALUES (77, 12.5)")
        checkpoint = db.create_database_checkpoint(self.addon_dir, "TestProfile")
        assert conn.in_transaction
        with closing(sqlite3.connect(checkpoint["path"])) as reader:
            assert reader.execute("SELECT count(*) FROM priorities WHERE card_id=77").fetchone() == (0,)
        conn.rollback()
        assert conn.execute("SELECT count(*) FROM priorities WHERE card_id=77").fetchone() == (0,)

    def test_failed_backup_is_never_listed_as_a_checkpoint(self, monkeypatch):
        first = db.create_database_checkpoint(self.addon_dir, "TestProfile")

        class InterruptedReader:
            def backup(reader, snapshot):
                snapshot.execute("CREATE TABLE partial_copy(id)")
                assert db.list_database_checkpoints(self.addon_dir, "TestProfile") == [first]
                raise sqlite3.OperationalError("Backup interrupted")

            def close(reader):
                pass

        monkeypatch.setattr(db, "open_database_editor_connection", lambda *_: InterruptedReader())
        with pytest.raises(sqlite3.OperationalError, match="interrupted"):
            db.create_database_checkpoint(self.addon_dir, "TestProfile")
        assert db.list_database_checkpoints(self.addon_dir, "TestProfile") == [first]
        assert not list(db.get_db_checkpoint_dir(self.addon_dir, "TestProfile").glob("*.tmp"))

    def test_list_database_checkpoints_returns_newest_first(self):
        first = db.create_database_checkpoint(self.addon_dir, "TestProfile", label="first")
        second = db.create_database_checkpoint(self.addon_dir, "TestProfile", label="second")

        checkpoints = db.list_database_checkpoints(self.addon_dir, "TestProfile", limit=5)

        assert checkpoints
        assert checkpoints[0]["path"] == second["path"]
        assert {row["path"] for row in checkpoints} >= {first["path"], second["path"]}

    def test_open_database_editor_connection_read_only_blocks_writes(self):
        db.get_connection(self.addon_dir, "TestProfile").commit()
        conn = db.open_database_editor_connection(self.addon_dir, "TestProfile", read_only=True)
        try:
            with pytest.raises(sqlite3.OperationalError):
                conn.execute(
                    "INSERT OR REPLACE INTO priorities(card_id, priority) VALUES (?, ?)",
                    (91, 55.0),
                )
        finally:
            conn.close()

    def test_read_only_inspection_opens_the_exact_profile_path_with_uri_characters(self):
        profile = "Study #1 (100%20)"
        db.set_topic_schedule(self.addon_dir, profile, 9001, 1.4, 7)
        conn = db.open_database_editor_connection(self.addon_dir, profile, read_only=True)
        try:
            assert conn.execute("SELECT card_id FROM topic_schedule").fetchone()[0] == 9001
            with pytest.raises(sqlite3.OperationalError, match="readonly"):
                conn.execute("UPDATE topic_schedule SET a_factor=2")
        finally:
            conn.close()

    def test_open_database_editor_connection_read_write_allows_writes(self):
        db.get_connection(self.addon_dir, "TestProfile").commit()
        conn = db.open_database_editor_connection(self.addon_dir, "TestProfile", read_only=False)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO priorities(card_id, priority) VALUES (?, ?)",
                (92, 44.0),
            )
            conn.commit()
        finally:
            conn.close()
        row = db.get_connection(self.addon_dir, "TestProfile").execute(
            "SELECT priority FROM priorities WHERE card_id = ?",
            (92,),
        ).fetchone()
        assert row == (44.0,)

    def test_find_card_database_entries_finds_card_id_rows(self):
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "INSERT OR REPLACE INTO priorities(card_id, priority) VALUES (?, ?)",
            (101, 72.5),
        )
        conn.commit()

        payload = db.find_card_database_entries(self.addon_dir, "TestProfile", [101])
        entries = payload["entries"]

        assert payload["card_ids"] == [101]
        assert any(
            entry["table"] == "priorities"
            and entry["column"] == "card_id"
            and entry["values"]["priority"] == 72.5
            for entry in entries
        )

    def test_database_inspection_pages_cards_and_rows_without_mutation(self):
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute("CREATE TABLE inspection_rows(card_id INTEGER, text TEXT)")
        conn.executemany("INSERT INTO inspection_rows VALUES (?,?)", [(cid, "x" * 9000) for cid in range(1, 6)])
        conn.commit()
        before = conn.total_changes
        cursor = None
        seen = []
        for _ in range(10):
            payload = db.find_card_database_entries(
                self.addon_dir, "TestProfile", [1, 2, 3, 4, 5],
                cursor=cursor, max_cards=2, max_rows=1, max_bytes=20000,
            )
            assert len(payload["card_ids"]) <= 2
            assert len(payload["entries"]) <= 1
            seen.extend(entry["card_id"] for entry in payload["entries"])
            cursor = payload["next_cursor"]
            if cursor is None:
                break
        assert seen == [1, 2, 3, 4, 5]
        assert conn.total_changes == before

    def test_find_card_database_entries_includes_topic_schedule_a_factor(self):
        db.set_topic_schedule(
            self.addon_dir,
            "TestProfile",
            111,
            2.125,
            7,
            precise_interval=7.4,
        )

        payload = db.find_card_database_entries(self.addon_dir, "TestProfile", [111])

        assert any(
            entry["table"] == "topic_schedule"
            and entry["column"] == "card_id"
            and entry["values"]["a_factor"] == 2.125
            and entry["values"]["interval"] == 7
            and entry["values"]["precise_interval"] == 7.4
            for entry in payload["entries"]
        )

    def test_find_card_database_entries_finds_prefixed_card_id_rows(self):
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "INSERT INTO pdf_card_sources(pdf_card_id, page, note_id, excerpt, pdf_filename) "
            "VALUES (?, ?, ?, ?, ?)",
            (201, 3, 9001, "pdf excerpt", "sample.pdf"),
        )
        conn.execute(
            "INSERT INTO epub_card_sources(epub_card_id, section_index, note_id, excerpt) "
            "VALUES (?, ?, ?, ?)",
            (201, 4, 9002, "epub excerpt"),
        )
        conn.execute(
            "INSERT INTO web_card_sources(web_card_id, url, note_id, excerpt) "
            "VALUES (?, ?, ?, ?)",
            (201, "https://example.test", 9003, "web excerpt"),
        )
        conn.commit()

        payload = db.find_card_database_entries(self.addon_dir, "TestProfile", [201])
        matches = {
            (entry["table"], entry["column"], entry["values"].get("excerpt"))
            for entry in payload["entries"]
        }

        assert ("pdf_card_sources", "pdf_card_id", "pdf excerpt") in matches
        assert ("epub_card_sources", "epub_card_id", "epub excerpt") in matches
        assert ("web_card_sources", "web_card_id", "web excerpt") in matches

    def test_find_card_database_entries_finds_card_id_inside_column_name(self):
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "CREATE TABLE future_refs(source_card_id_extra INTEGER NOT NULL, label TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT INTO future_refs(source_card_id_extra, label) VALUES (?, ?)",
            (211, "future card ref"),
        )
        conn.commit()

        payload = db.find_card_database_entries(self.addon_dir, "TestProfile", [211])

        assert any(
            entry["table"] == "future_refs"
            and entry["column"] == "source_card_id_extra"
            and entry["values"]["label"] == "future card ref"
            for entry in payload["entries"]
        )

    def test_find_card_database_entries_ignores_unrelated_ids(self):
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "CREATE TABLE unrelated_note_refs(note_id INTEGER NOT NULL, label TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT INTO unrelated_note_refs(note_id, label) VALUES (?, ?)",
            (301, "not a card row"),
        )
        conn.commit()

        payload = db.find_card_database_entries(self.addon_dir, "TestProfile", [301])

        assert not any(
            entry["table"] == "unrelated_note_refs"
            for entry in payload["entries"]
        )

    def test_find_card_database_entries_returns_empty_for_card_without_rows(self):
        db.get_connection(self.addon_dir, "TestProfile").commit()

        payload = db.find_card_database_entries(self.addon_dir, "TestProfile", [404])

        assert payload["card_ids"] == [404]
        assert payload["entries"] == []

    def test_find_card_database_entries_batches_card_id_inputs(self):
        conn = db.get_connection(self.addon_dir, "TestProfile")
        for card_id in range(1, 6):
            conn.execute(
                "INSERT OR REPLACE INTO priorities(card_id, priority) VALUES (?, ?)",
                (card_id, float(card_id)),
            )
        conn.commit()

        with patch.object(db, "_SQL_VARIABLE_CHUNK_SIZE", 2):
            payload = db.find_card_database_entries(
                self.addon_dir,
                "TestProfile",
                [1, 2, 3, 4, 5],
            )

        matched = {
            entry["card_id"]
            for entry in payload["entries"]
            if entry["table"] == "priorities"
        }
        assert matched == {1, 2, 3, 4, 5}


# ---------------------------------------------------------------------------
# replace_pdf_text_index + search_pdf_text_index
# ---------------------------------------------------------------------------


class TestPdfTextIndex:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_insert_and_search_finds_term(self):
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 1, ["Hello world", "Goodbye world"])
        results = db.search_pdf_text_index(self.addon_dir, "TestProfile", "hello")
        assert len(results) == 1
        card_id, page, text = results[0]
        assert card_id == 1
        assert page == 1
        assert "Hello" in text

    def test_search_returns_correct_page_number(self):
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 2, ["first page", "second page with needle"])
        results = db.search_pdf_text_index(self.addon_dir, "TestProfile", "needle")
        assert len(results) == 1
        assert results[0][1] == 2  # page 2

    def test_replace_removes_old_entries(self):
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 3, ["old content about cats"])
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 3, ["new content about dogs"])
        cats = db.search_pdf_text_index(self.addon_dir, "TestProfile", "cats")
        dogs = db.search_pdf_text_index(self.addon_dir, "TestProfile", "dogs")
        assert cats == []
        assert len(dogs) == 1

    def test_empty_pages_not_stored(self):
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 4, ["", "   ", "real content here"])
        conn = db.get_connection(self.addon_dir, "TestProfile")
        rows = conn.execute(
            "SELECT page FROM pdf_text_index WHERE card_id = 4 ORDER BY page"
        ).fetchall()
        # Only the non-empty page (index 2, page 3) should be stored
        assert rows == [(3,)]

    def test_short_query_returns_empty(self):
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 5, ["some text here"])
        results = db.search_pdf_text_index(self.addon_dir, "TestProfile", "a")
        assert results == []

    def test_search_across_multiple_cards(self):
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 10, ["python programming language"])
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 11, ["python snake species"])
        results = db.search_pdf_text_index(self.addon_dir, "TestProfile", "python")
        card_ids = {r[0] for r in results}
        assert card_ids == {10, 11}

    def test_case_insensitive_search(self):
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 6, ["The Quick Brown Fox"])
        results = db.search_pdf_text_index(self.addon_dir, "TestProfile", "quick brown")
        assert len(results) == 1

    def test_replace_with_empty_list_clears_index(self):
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 7, ["some content"])
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 7, [])
        conn = db.get_connection(self.addon_dir, "TestProfile")
        count = conn.execute(
            "SELECT COUNT(*) FROM pdf_text_index WHERE card_id = 7"
        ).fetchone()[0]
        assert count == 0


class TestNoteOcrIndex:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_insert_and_search_finds_term(self):
        db.replace_note_ocr_index(
            self.addon_dir,
            "TestProfile",
            100,
            [10],
            [("diagram.png", "Cell membrane transport")],
        )
        results = db.search_note_ocr_index(self.addon_dir, "TestProfile", "membrane")
        assert results == [(100, 10, "diagram.png", "Cell membrane transport")]

    def test_replace_removes_old_rows(self):
        db.replace_note_ocr_index(
            self.addon_dir,
            "TestProfile",
            101,
            [11],
            [("old.png", "old text")],
        )
        db.replace_note_ocr_index(
            self.addon_dir,
            "TestProfile",
            101,
            [11],
            [("new.png", "new text")],
        )
        assert db.search_note_ocr_index(self.addon_dir, "TestProfile", "old") == []
        assert db.search_note_ocr_index(self.addon_dir, "TestProfile", "new") == [
            (101, 11, "new.png", "new text")
        ]

    def test_fallback_text_used_when_no_image_rows(self):
        db.replace_note_ocr_index(
            self.addon_dir,
            "TestProfile",
            102,
            [12],
            [],
            fallback_text="hidden field text",
        )
        assert db.search_note_ocr_index(self.addon_dir, "TestProfile", "hidden") == [
            (102, 12, "", "hidden field text")
        ]

    def test_prune_note_ocr_index_rows_removes_missing_note_rows(self):
        db.replace_note_ocr_index(
            self.addon_dir,
            "TestProfile",
            103,
            [13],
            [("diagram.png", "alpha text")],
        )

        counts = db.prune_note_ocr_index_rows(
            self.addon_dir,
            "TestProfile",
            live_note_ids={999},
            live_card_ids={13},
        )

        assert counts == {
            "note_ocr_index_missing_note": 1,
            "note_ocr_index_missing_card": 0,
            "note_ocr_index_total": 1,
        }
        assert db.search_note_ocr_index(self.addon_dir, "TestProfile", "alpha") == []

    def test_prune_note_ocr_index_rows_removes_missing_card_rows_but_keeps_live_rows(self):
        db.replace_note_ocr_index(
            self.addon_dir,
            "TestProfile",
            104,
            [14],
            [("diagram.png", "beta text")],
        )
        db.replace_note_ocr_index(
            self.addon_dir,
            "TestProfile",
            105,
            [15],
            [("diagram.png", "gamma text")],
        )

        counts = db.prune_note_ocr_index_rows(
            self.addon_dir,
            "TestProfile",
            live_note_ids={104, 105},
            live_card_ids={15},
        )

        assert counts == {
            "note_ocr_index_missing_note": 0,
            "note_ocr_index_missing_card": 1,
            "note_ocr_index_total": 1,
        }
        assert db.search_note_ocr_index(self.addon_dir, "TestProfile", "beta") == []
        assert db.search_note_ocr_index(self.addon_dir, "TestProfile", "gamma") == [
            (105, 15, "diagram.png", "gamma text")
        ]

    def test_prune_document_text_index_rows_removes_missing_pdf_and_epub_rows(self):
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 201, ["page one", "page two"])
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 202, ["keep pdf"])
        db.replace_epub_text_index(
            self.addon_dir,
            "TestProfile",
            301,
            [("Chapter 1", "alpha"), ("Chapter 2", "beta")],
        )
        db.replace_epub_text_index(
            self.addon_dir,
            "TestProfile",
            302,
            [("Keep", "gamma")],
        )

        counts = db.prune_document_text_index_rows(
            self.addon_dir,
            "TestProfile",
            live_card_ids={202, 302},
        )

        assert counts == {
            "pdf_text_index": 2,
            "epub_text_index": 2,
            "document_text_index_total": 4,
        }

        conn = db.get_connection(self.addon_dir, "TestProfile")
        assert conn.execute(
            "SELECT card_id, page FROM pdf_text_index ORDER BY card_id, page"
        ).fetchall() == [(202, 1)]
        assert conn.execute(
            "SELECT card_id, section_index FROM epub_text_index ORDER BY card_id, section_index"
        ).fetchall() == [(302, 0)]


class TestBrowserMediaRefs:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_set_and_get_card_browser_media_ref(self):
        db.set_card_browser_media_ref(
            self.addon_dir,
            "TestProfile",
            42,
            page_url="https://example.com/article",
            media_url="https://player.example.com/video",
            media_title="Example clip",
            media_seconds=83.2,
            updated_at=1234567890,
        )
        ref = db.get_card_browser_media_ref(self.addon_dir, "TestProfile", 42)
        assert ref["page_url"] == "https://example.com/article"
        assert ref["media_url"] == "https://player.example.com/video"
        assert ref["media_title"] == "Example clip"
        assert ref["media_seconds"] == 83.2
        assert ref["updated_at"] == 1234567890

    def test_get_card_browser_media_ref_defaults_when_missing(self):
        ref = db.get_card_browser_media_ref(self.addon_dir, "TestProfile", 999)
        assert ref == {
            "page_url": "",
            "media_url": "",
            "media_title": "",
            "media_seconds": 0.0,
            "updated_at": 0,
        }

    def test_set_card_browser_media_ref_clamps_negative_seconds(self):
        db.set_card_browser_media_ref(
            self.addon_dir,
            "TestProfile",
            7,
            page_url="https://example.com/article",
            media_seconds=-5,
            updated_at=99,
        )
        ref = db.get_card_browser_media_ref(self.addon_dir, "TestProfile", 7)
        assert ref["media_seconds"] == 0.0
        assert ref["updated_at"] == 99


class TestCustomScheduleRules:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_set_and_get_custom_schedule_rule_round_trip(self):
        saved = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
            mode="fixed_repeat",
            interval_value=2,
            interval_unit="weeks",
            preset_label="Every 2 weeks",
        )
        loaded = db.get_custom_schedule_rule(self.addon_dir, "TestProfile", 42)
        assert saved["mode"] == "fixed_repeat"
        assert loaded is not None
        assert loaded["card_id"] == 42
        assert loaded["interval_value"] == 2
        assert loaded["interval_unit"] == "weeks"
        assert loaded["preset_label"] == "Every 2 weeks"
        assert saved["revision"] == 1
        assert loaded["revision"] == 1

    def test_resaving_identical_rule_still_creates_a_new_version(self):
        first = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        second = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )

        assert second["revision"] == first["revision"] + 1
        assert second["updated_at"] > first["updated_at"]

    def test_recreating_rule_after_clear_keeps_revision_monotonic(self):
        first = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        assert db.clear_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
        ) is True

        recreated = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )

        assert recreated["revision"] == first["revision"] + 1

    def test_answer_consumes_only_the_rule_version_it_captured(self):
        captured = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        newer = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )

        db.commit_custom_schedule_review(
            self.addon_dir,
            "TestProfile",
            42,
            anki_revlog_id=700,
            scheduled_interval=2,
            custom_schedule_mode="one_time",
            custom_schedule_rule=captured,
            consumed_one_time=True,
            reviewed_at=100,
        )

        preserved = db.get_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
        )
        assert preserved is not None
        assert preserved["revision"] == newer["revision"]
        consumed = db.get_connection(self.addon_dir, "TestProfile").execute(
            "SELECT consumed_one_time FROM custom_schedule_review_history "
            "WHERE anki_revlog_id = 700"
        ).fetchone()[0]
        assert consumed == 0

    def test_get_custom_schedule_rules_filters_to_requested_ids(self):
        db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            1,
            mode="minimum_cadence",
            interval_value=2,
            interval_unit="days",
        )
        db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            2,
            mode="one_time",
            interval_value=1,
            interval_unit="months",
        )
        rules = db.get_custom_schedule_rules(self.addon_dir, "TestProfile", [2, 3])
        assert set(rules) == {2}
        assert rules[2]["mode"] == "one_time"

    def test_get_custom_schedule_rules_batches_card_id_inputs(self):
        for card_id in range(1, 6):
            db.set_custom_schedule_rule(
                self.addon_dir,
                "TestProfile",
                card_id,
                mode="minimum_cadence",
                interval_value=card_id,
                interval_unit="days",
            )

        with patch.object(db, "_SQL_VARIABLE_CHUNK_SIZE", 2):
            rules = db.get_custom_schedule_rules(
                self.addon_dir,
                "TestProfile",
                [1, 2, 3, 4, 5],
            )

        assert set(rules) == {1, 2, 3, 4, 5}
        assert rules[5]["interval_value"] == 5

    def test_clear_custom_schedule_rule_removes_row(self):
        db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            9,
            mode="minimum_cadence",
            interval_value=2,
            interval_unit="days",
        )
        assert db.clear_custom_schedule_rule(self.addon_dir, "TestProfile", 9) is True
        assert db.get_custom_schedule_rule(self.addon_dir, "TestProfile", 9) is None


class TestPdfDailyLimits:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_pdf_daily_limit_config_defaults_when_missing(self):
        config = db.get_pdf_daily_limit_config(self.addon_dir, "TestProfile", 77)
        assert config == {
            "daily_page_limit": 0,
            "enforcement_mode": "warning",
            "updated_at": 0,
        }

    def test_set_and_get_pdf_daily_limit_config(self):
        db.set_pdf_daily_limit_config(
            self.addon_dir,
            "TestProfile",
            77,
            daily_page_limit=12,
            enforcement_mode="soft_lock",
            updated_at=123,
        )
        config = db.get_pdf_daily_limit_config(self.addon_dir, "TestProfile", 77)
        assert config == {
            "daily_page_limit": 12,
            "enforcement_mode": "soft_lock",
            "updated_at": 123,
        }

    def test_zero_limit_deletes_pdf_daily_limit_config(self):
        db.set_pdf_daily_limit_config(
            self.addon_dir,
            "TestProfile",
            77,
            daily_page_limit=9,
            enforcement_mode="hard_stop",
        )
        db.set_pdf_daily_limit_config(
            self.addon_dir,
            "TestProfile",
            77,
            daily_page_limit=0,
            enforcement_mode="warning",
        )
        assert db.get_pdf_daily_limit_config(self.addon_dir, "TestProfile", 77) == {
            "daily_page_limit": 0,
            "enforcement_mode": "warning",
            "updated_at": 0,
        }

    def test_pdf_daily_limit_usage_defaults_when_missing(self):
        usage = db.get_pdf_daily_limit_usage(self.addon_dir, "TestProfile", 9, "2026-04-18")
        assert usage == {
            "logical_date": "2026-04-18",
            "baseline_page": 0,
            "highest_page": 0,
            "override_enabled": False,
            "updated_at": 0,
        }


class TestWritingProgress:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_defaults_when_missing(self):
        progress = db.get_writing_progress(self.addon_dir, "TestProfile", 55)
        assert progress == {
            "cursor_position": 0,
            "scroll_ratio": 0.0,
            "font_scale": 1.0,
            "wrap_enabled": True,
            "focus_mode": False,
            "preview_visible": True,
            "highlight_current_line": True,
            "bookmark_block_number": -1,
            "updated_at": 0,
        }

    def test_round_trip(self):
        saved = db.set_writing_progress(
            self.addon_dir,
            "TestProfile",
            55,
            cursor_position=120,
            scroll_ratio=0.35,
            font_scale=1.45,
            wrap_enabled=False,
            focus_mode=True,
            preview_visible=False,
            highlight_current_line=False,
            bookmark_block_number=17,
        )
        loaded = db.get_writing_progress(self.addon_dir, "TestProfile", 55)

        assert loaded["cursor_position"] == 120
        assert loaded["scroll_ratio"] == 0.35
        assert loaded["font_scale"] == 1.45
        assert loaded["wrap_enabled"] is False
        assert loaded["focus_mode"] is True
        assert loaded["preview_visible"] is False
        assert loaded["highlight_current_line"] is False
        assert loaded["bookmark_block_number"] == 17
        assert loaded["updated_at"] >= saved["updated_at"] >= 1

    def test_normalizes_values(self):
        db.set_writing_progress(
            self.addon_dir,
            "TestProfile",
            77,
            cursor_position=-4,
            scroll_ratio=8,
            font_scale=9,
            wrap_enabled=1,
            focus_mode=0,
            preview_visible=2,
            highlight_current_line=2,
            bookmark_block_number=-99,
        )
        loaded = db.get_writing_progress(self.addon_dir, "TestProfile", 77)

        assert loaded["cursor_position"] == 0
        assert loaded["scroll_ratio"] == 1.0
        assert loaded["font_scale"] == 2.4
        assert loaded["wrap_enabled"] is True
        assert loaded["focus_mode"] is False
        assert loaded["preview_visible"] is True
        assert loaded["highlight_current_line"] is True
        assert loaded["bookmark_block_number"] == -1


class TestWritingWordStats:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_defaults_when_missing(self):
        stats = db.get_writing_word_stats(self.addon_dir, "TestProfile", 55)
        assert stats == {
            "current_word_count": 0,
            "daily_logical_date": "",
            "daily_baseline_words": 0,
            "updated_at": 0,
        }

    def test_round_trip(self):
        saved = db.set_writing_word_stats(
            self.addon_dir,
            "TestProfile",
            55,
            current_word_count=320,
            daily_logical_date="2026-04-23",
            daily_baseline_words=180,
        )
        loaded = db.get_writing_word_stats(self.addon_dir, "TestProfile", 55)

        assert loaded["current_word_count"] == 320
        assert loaded["daily_logical_date"] == "2026-04-23"
        assert loaded["daily_baseline_words"] == 180
        assert loaded["updated_at"] >= saved["updated_at"] >= 1

    def test_normalizes_values(self):
        db.set_writing_word_stats(
            self.addon_dir,
            "TestProfile",
            77,
            current_word_count=-20,
            daily_logical_date=" 2026-04-23 ",
            daily_baseline_words=-4,
        )
        loaded = db.get_writing_word_stats(self.addon_dir, "TestProfile", 77)
        assert loaded["current_word_count"] == 0
        assert loaded["daily_logical_date"] == "2026-04-23"
        assert loaded["daily_baseline_words"] == 0


class TestPdfDailyLimitUsage:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_set_and_get_pdf_daily_limit_usage(self):
        db.set_pdf_daily_limit_usage(
            self.addon_dir,
            "TestProfile",
            9,
            "2026-04-18",
            baseline_page=14,
            highest_page=20,
            override_enabled=True,
            updated_at=999,
        )
        usage = db.get_pdf_daily_limit_usage(self.addon_dir, "TestProfile", 9, "2026-04-18")
        assert usage == {
            "logical_date": "2026-04-18",
            "baseline_page": 14,
            "highest_page": 20,
            "override_enabled": True,
            "updated_at": 999,
        }

    def test_clear_pdf_daily_limit_usage(self):
        db.set_pdf_daily_limit_usage(
            self.addon_dir,
            "TestProfile",
            9,
            "2026-04-18",
            baseline_page=2,
            highest_page=6,
        )
        db.clear_pdf_daily_limit_usage(
            self.addon_dir,
            "TestProfile",
            9,
            logical_date="2026-04-18",
        )
        usage = db.get_pdf_daily_limit_usage(self.addon_dir, "TestProfile", 9, "2026-04-18")
        assert usage["highest_page"] == 0


# ---------------------------------------------------------------------------
# add_pdf_card_source + get_pdf_card_sources
# ---------------------------------------------------------------------------


class TestPdfCardSources:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_add_and_retrieve_card_source(self):
        db.add_pdf_card_source(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=1,
            page=3,
            note_id=999,
            excerpt="test excerpt",
            pdf_filename="paper.pdf",
        )
        sources = db.get_pdf_card_sources(self.addon_dir, "TestProfile", pdf_card_id=1, page=3)
        assert len(sources) == 1
        assert sources[0]["note_id"] == 999
        assert sources[0]["excerpt"] == "test excerpt"
        assert sources[0]["highlight_id"] == ""
        assert db.get_pdf_card_source_filename(self.addon_dir, "TestProfile", 1, 3) == "paper.pdf"
        assert db.get_pdf_referenced_filenames(self.addon_dir, "TestProfile") == ["paper.pdf"]

    def test_add_and_retrieve_exact_highlight_card_source(self):
        db.add_pdf_card_source(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=1,
            page=3,
            note_id=999,
            excerpt="test excerpt",
            pdf_filename="paper.pdf",
            highlight_id="hl-1",
        )

        source = db.get_pdf_card_source_for_highlight(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=1,
            highlight_id="hl-1",
        )

        assert source == {
            "page": 3,
            "note_id": 999,
            "excerpt": "test excerpt",
            "pdf_filename": "paper.pdf",
            "highlight_id": "hl-1",
        }
        assert db.count_pdf_card_sources_for_highlight(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=1,
            highlight_id="hl-1",
        ) == 1

    def test_duplicate_exact_highlight_updates_existing_row(self):
        db.add_pdf_card_source(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=7,
            page=2,
            note_id=101,
            excerpt="old excerpt",
            pdf_filename="paper.pdf",
            highlight_id="hl-dup",
        )
        db.add_pdf_card_source(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=7,
            page=4,
            note_id=202,
            excerpt="new excerpt",
            pdf_filename="paper.pdf",
            highlight_id="hl-dup",
        )

        conn = db.get_connection(self.addon_dir, "TestProfile")
        rows = conn.execute(
            "SELECT page, note_id, excerpt, highlight_id FROM pdf_card_sources "
            "WHERE pdf_card_id = ? AND highlight_id = ?",
            (7, "hl-dup"),
        ).fetchall()

        assert rows == [(4, 202, "new excerpt", "hl-dup")]

    def test_get_pdf_page_card_counts(self):
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=2, page=1, note_id=101)
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=2, page=1, note_id=102)
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=2, page=2, note_id=103)
        counts = db.get_pdf_page_card_counts(self.addon_dir, "TestProfile", pdf_card_id=2)
        assert counts[1] == 2
        assert counts[2] == 1

    def test_delete_pdf_card_sources_for_note_ids(self):
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=2, page=1, note_id=101)
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=2, page=1, note_id=102)
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=3, page=1, note_id=101)

        deleted = db.delete_pdf_card_sources_for_note_ids(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=2,
            note_ids=[101, 999],
        )

        assert deleted == 1
        assert db.get_pdf_card_sources(self.addon_dir, "TestProfile", pdf_card_id=2, page=1) == [
            {"note_id": 102, "excerpt": "", "highlight_id": ""}
        ]
        assert db.get_pdf_card_sources(self.addon_dir, "TestProfile", pdf_card_id=3, page=1) == [
            {"note_id": 101, "excerpt": "", "highlight_id": ""}
        ]

    def test_pdf_card_source_helpers_batch_large_inputs(self):
        for index in range(1, 6):
            db.add_pdf_card_source(
                self.addon_dir,
                "TestProfile",
                pdf_card_id=2,
                page=index,
                note_id=100 + index,
                highlight_id=f"h{index}",
            )

        with patch.object(db, "_SQL_VARIABLE_CHUNK_SIZE", 2):
            sources = db.get_pdf_card_sources_for_highlights(
                self.addon_dir,
                "TestProfile",
                pdf_card_id=2,
                highlight_ids=["h1", "h2", "h3", "h4", "h5"],
            )
            deleted = db.delete_pdf_card_sources_for_note_ids(
                self.addon_dir,
                "TestProfile",
                pdf_card_id=2,
                note_ids=[101, 102, 103, 104, 105],
            )

        assert set(sources) == {"h1", "h2", "h3", "h4", "h5"}
        assert deleted == 5
        assert db.get_pdf_card_sources_up_to_page(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=2,
            max_page=10,
        ) == []

    def test_delete_pdf_card_source_for_highlight(self):
        db.add_pdf_card_source(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=4,
            page=1,
            note_id=303,
            highlight_id="hl-delete",
        )

        deleted = db.delete_pdf_card_source_for_highlight(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=4,
            highlight_id="hl-delete",
        )

        assert deleted == 1
        assert db.get_pdf_card_source_for_highlight(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=4,
            highlight_id="hl-delete",
        ) is None

    def test_get_pdf_card_sources_up_to_page(self):
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=4, page=2, note_id=201, excerpt="two")
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=4, page=4, note_id=202, excerpt="four")
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=4, page=7, note_id=203, excerpt="seven")

        rows = db.get_pdf_card_sources_up_to_page(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=4,
            max_page=4,
        )

        assert rows == [
            {"page": 2, "note_id": 201, "excerpt": "two"},
            {"page": 4, "note_id": 202, "excerpt": "four"},
        ]

    def test_get_pdf_document_source_note_ids_deduplicates_in_insert_order(self):
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=9, page=1, note_id=301)
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=9, page=3, note_id=302)
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=9, page=4, note_id=301)
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=10, page=1, note_id=999)

        note_ids = db.get_pdf_document_source_note_ids(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=9,
        )

        assert note_ids == [301, 302]

    def test_get_pdf_document_source_rows_preserves_page_and_insert_order(self):
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=9, page=4, note_id=301)
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=9, page=2, note_id=302)
        db.add_pdf_card_source(self.addon_dir, "TestProfile", pdf_card_id=9, page=7, note_id=301)

        assert db.get_pdf_document_source_rows(
            self.addon_dir,
            "TestProfile",
            pdf_card_id=9,
        ) == [
            {"position": 4, "note_id": 301, "source_rank": 0},
            {"position": 2, "note_id": 302, "source_rank": 1},
            {"position": 7, "note_id": 301, "source_rank": 2},
        ]


class TestPdfDueReviewPromptConfig:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_defaults_to_enabled(self):
        cfg = db.get_pdf_due_review_prompt_config(self.addon_dir, "TestProfile", 99)
        assert cfg == {"enabled": True, "updated_at": 0}

    def test_set_and_get_prompt_config(self):
        db.set_pdf_due_review_prompt_config(
            self.addon_dir,
            "TestProfile",
            99,
            enabled=False,
            updated_at=321,
        )
        cfg = db.get_pdf_due_review_prompt_config(self.addon_dir, "TestProfile", 99)
        assert cfg == {"enabled": False, "updated_at": 321}


class TestEpubDailyLimits:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_epub_daily_limit_config_defaults_when_missing(self):
        config = db.get_epub_daily_limit_config(self.addon_dir, "TestProfile", 77)
        assert config == {
            "daily_section_limit": 0,
            "enforcement_mode": "warning",
            "updated_at": 0,
        }

    def test_set_and_get_epub_daily_limit_config(self):
        db.set_epub_daily_limit_config(
            self.addon_dir,
            "TestProfile",
            77,
            daily_section_limit=4,
            enforcement_mode="soft_lock",
            updated_at=123,
        )
        config = db.get_epub_daily_limit_config(self.addon_dir, "TestProfile", 77)
        assert config == {
            "daily_section_limit": 4,
            "enforcement_mode": "soft_lock",
            "updated_at": 123,
        }

    def test_epub_daily_limit_usage_round_trip(self):
        db.set_epub_daily_limit_usage(
            self.addon_dir,
            "TestProfile",
            9,
            "2026-04-23",
            baseline_section=1,
            highest_section=3,
            override_enabled=True,
            updated_at=999,
        )
        usage = db.get_epub_daily_limit_usage(self.addon_dir, "TestProfile", 9, "2026-04-23")
        assert usage == {
            "logical_date": "2026-04-23",
            "baseline_section": 1,
            "highest_section": 3,
            "override_enabled": True,
            "updated_at": 999,
        }


class TestEpubDueReviewPromptConfig:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_defaults_to_enabled(self):
        cfg = db.get_epub_due_review_prompt_config(self.addon_dir, "TestProfile", 99)
        assert cfg == {"enabled": True, "updated_at": 0}

    def test_set_and_get_prompt_config(self):
        db.set_epub_due_review_prompt_config(
            self.addon_dir,
            "TestProfile",
            99,
            enabled=False,
            updated_at=321,
        )
        cfg = db.get_epub_due_review_prompt_config(self.addon_dir, "TestProfile", 99)
        assert cfg == {"enabled": False, "updated_at": 321}


class TestEpubCardSources:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_section_counts_can_read_only_the_active_section(self):
        for section in (0, 2, 4):
            db.add_epub_card_source(self.addon_dir, "TestProfile", epub_card_id=7,
                                    section_index=section, note_id=section + 100)
        assert db.get_epub_section_card_counts(self.addon_dir, "TestProfile", 7, section_index=2) == {2: 1}
        assert db.get_epub_section_card_counts(self.addon_dir, "TestProfile", 7, section_index=3) == {}

    def test_get_epub_card_sources_up_to_section(self):
        db.add_epub_card_source(self.addon_dir, "TestProfile", epub_card_id=4, section_index=0, note_id=201, excerpt="zero")
        db.add_epub_card_source(self.addon_dir, "TestProfile", epub_card_id=4, section_index=2, note_id=202, excerpt="two")
        db.add_epub_card_source(self.addon_dir, "TestProfile", epub_card_id=4, section_index=4, note_id=203, excerpt="four")

        rows = db.get_epub_card_sources_up_to_section(
            self.addon_dir,
            "TestProfile",
            epub_card_id=4,
            max_section_index=2,
        )

        assert rows == [
            {"section_index": 0, "note_id": 201, "excerpt": "zero"},
            {"section_index": 2, "note_id": 202, "excerpt": "two"},
        ]

    def test_get_epub_document_source_note_ids_deduplicates_in_insert_order(self):
        db.add_epub_card_source(self.addon_dir, "TestProfile", epub_card_id=7, section_index=0, note_id=401, excerpt="zero")
        db.add_epub_card_source(self.addon_dir, "TestProfile", epub_card_id=7, section_index=2, note_id=402, excerpt="two")
        db.add_epub_card_source(self.addon_dir, "TestProfile", epub_card_id=7, section_index=4, note_id=401, excerpt="four")
        db.add_epub_card_source(self.addon_dir, "TestProfile", epub_card_id=8, section_index=0, note_id=999, excerpt="other")

        note_ids = db.get_epub_document_source_note_ids(
            self.addon_dir,
            "TestProfile",
            epub_card_id=7,
        )

        assert note_ids == [401, 402]

    def test_get_epub_document_source_rows_preserves_section_and_insert_order(self):
        db.add_epub_card_source(self.addon_dir, "TestProfile", epub_card_id=7, section_index=3, note_id=401)
        db.add_epub_card_source(self.addon_dir, "TestProfile", epub_card_id=7, section_index=1, note_id=402)

        assert db.get_epub_document_source_rows(
            self.addon_dir,
            "TestProfile",
            epub_card_id=7,
        ) == [
            {"position": 3, "note_id": 401, "source_rank": 0},
            {"position": 1, "note_id": 402, "source_rank": 1},
        ]


class TestWebCardSources:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_add_and_retrieve_card_source(self):
        db.add_web_card_source(
            self.addon_dir, "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
            note_id=777,
            excerpt="api summary",
        )
        sources = db.get_web_card_sources(
            self.addon_dir, "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
        )
        assert len(sources) == 1
        assert sources[0]["note_id"] == 777
        assert sources[0]["excerpt"] == "api summary"

    def test_sources_are_scoped_to_exact_url(self):
        db.add_web_card_source(
            self.addon_dir, "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
            note_id=1,
            excerpt="intro",
        )
        db.add_web_card_source(
            self.addon_dir, "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/advanced",
            note_id=2,
            excerpt="advanced",
        )
        intro = db.get_web_card_sources(
            self.addon_dir, "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
        )
        advanced = db.get_web_card_sources(
            self.addon_dir, "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/advanced",
        )
        assert [row["note_id"] for row in intro] == [1]
        assert [row["note_id"] for row in advanced] == [2]

    def test_extract_anchors_round_trip_and_repeat_save_is_idempotent(self):
        first_anchor = {
            "version": 1,
            "exact": "first passage",
            "prefix": "before ",
            "suffix": " after",
            "startPath": [0],
            "startOffset": 1,
            "endPath": [0],
            "endOffset": 14,
        }
        second_anchor = {
            "version": 1,
            "exact": "second passage",
            "prefix": "earlier ",
            "suffix": " later",
            "startPath": [1],
            "startOffset": 0,
            "endPath": [1],
            "endOffset": 14,
        }
        db.add_web_card_source(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
            note_id=777,
            excerpt="first",
            anchors=[first_anchor, first_anchor],
        )
        db.add_web_card_source(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
            note_id=777,
            excerpt="updated",
            anchors=[second_anchor],
        )

        sources = db.get_web_card_sources(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
        )
        anchors = db.get_web_extract_anchors(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
        )

        assert len(sources) == 1
        assert sources[0]["excerpt"] == "updated"
        assert [anchor["exact"] for anchor in sources[0]["anchors"]] == [
            "first passage",
            "second passage",
        ]
        assert anchors == sources[0]["anchors"]

    def test_snapshot_region_anchor_round_trips_with_text_markers(self):
        snapshot_anchor = {
            "version": 1,
            "kind": "snapshot",
            "pageX": 140,
            "pageY": 580,
            "width": 200,
            "height": 100,
            "documentWidth": 1200,
            "documentHeight": 4000,
            "anchorPath": [0, 2],
            "anchorTag": "article",
            "anchorXRatio": 350_000,
            "anchorYRatio": 400_000,
        }
        text_anchor = {
            "version": 1,
            "exact": "selected passage",
            "prefix": "before ",
            "suffix": " after",
            "startPath": [0],
            "startOffset": 1,
            "endPath": [0],
            "endOffset": 17,
        }
        db.add_web_card_source(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
            note_id=777,
            anchors=[text_anchor, snapshot_anchor],
        )

        anchors = db.get_web_extract_anchors(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
        )

        assert len(anchors) == 2
        assert anchors[0]["exact"] == "selected passage"
        assert anchors[1]["kind"] == "snapshot"
        assert anchors[1]["pageY"] == 580

    def test_saved_anchor_limit_keeps_the_newest_page_extractions(self):
        total = web_extract_anchors.MAX_STORED_WEB_EXTRACT_ANCHORS + 2
        for index in range(total):
            exact = f"passage {index}"
            db.add_web_card_source(
                self.addon_dir,
                "TestProfile",
                web_card_id=5,
                url="https://example.com/docs/intro",
                note_id=700 + index,
                anchors=[
                    {
                        "version": 1,
                        "exact": exact,
                        "prefix": "before ",
                        "suffix": " after",
                        "startPath": [index],
                        "startOffset": 0,
                        "endPath": [index],
                        "endOffset": len(exact),
                    }
                ],
            )

        anchors = db.get_web_extract_anchors(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
        )

        assert len(anchors) == web_extract_anchors.MAX_STORED_WEB_EXTRACT_ANCHORS
        assert anchors[0]["exact"] == "passage 2"
        assert anchors[-1]["exact"] == f"passage {total - 1}"

    def test_anchor_json_budget_drops_oldest_instead_of_failing_note_link(self):
        anchors = []
        exact = "x" + ("\n" * 3_999)
        for index in range(web_extract_anchors.MAX_STORED_WEB_EXTRACT_ANCHORS):
            anchors.append(
                {
                    "version": 1,
                    "exact": exact,
                    "prefix": f"before {index}",
                    "suffix": " after",
                    "startPath": [index + 1],
                    "startOffset": 0,
                    "endPath": [index + 1],
                    "endOffset": len(exact),
                }
            )

        db.add_web_card_source(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
            note_id=777,
            anchors=anchors,
        )

        conn = db.get_connection(self.addon_dir, "TestProfile")
        stored_chars = conn.execute(
            "SELECT length(anchors_json) FROM web_card_sources WHERE note_id = ?",
            (777,),
        ).fetchone()[0]
        saved = db.get_web_extract_anchors(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs/intro",
        )
        assert stored_chars <= web_extract_anchors.MAX_WEB_EXTRACT_ANCHORS_JSON_CHARS
        assert len(saved) < len(anchors)
        assert saved[-1]["prefix"] == "before 47"

    def test_tampered_anchor_json_is_ignored_without_hiding_source_row(self):
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "INSERT INTO web_card_sources "
            "(web_card_id, url, note_id, excerpt, anchors_json) "
            "VALUES (?, ?, ?, ?, ?)",
            (5, "https://example.com/docs", 777, "kept", "not-json"),
        )
        conn.commit()

        sources = db.get_web_card_sources(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs",
        )

        assert sources == [{"note_id": 777, "excerpt": "kept", "anchors": []}]

    def test_failed_web_source_write_rolls_back_connection_for_retry(self):
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "CREATE TRIGGER reject_web_source BEFORE INSERT ON web_card_sources "
            "BEGIN SELECT RAISE(ABORT, 'rejected'); END"
        )
        conn.commit()

        with pytest.raises(sqlite3.IntegrityError, match="rejected"):
            db.add_web_card_source(
                self.addon_dir,
                "TestProfile",
                web_card_id=5,
                url="https://example.com/docs",
                note_id=777,
                anchors=[],
            )

        assert conn.in_transaction is False
        conn.execute("DROP TRIGGER reject_web_source")
        conn.commit()
        db.add_web_card_source(
            self.addon_dir,
            "TestProfile",
            web_card_id=5,
            url="https://example.com/docs",
            note_id=777,
        )
        assert len(
            db.get_web_card_sources(
                self.addon_dir,
                "TestProfile",
                web_card_id=5,
                url="https://example.com/docs",
            )
        ) == 1


class TestWebProgressMigration:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_existing_url_only_web_progress_table_gets_new_columns(self):
        db_path = os.path.join(self.addon_dir, "user_files", "TestProfile", db.DB_NAME)
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.execute(
            "CREATE TABLE web_progress (card_id INTEGER PRIMARY KEY, url TEXT NOT NULL DEFAULT '')"
        )
        conn.execute(
            "INSERT INTO web_progress (card_id, url) VALUES (?, ?)",
            (7, "https://example.com/legacy"),
        )
        conn.commit()
        conn.close()

        reopened = db.get_connection(self.addon_dir, "TestProfile")
        columns = {
            row[1]
            for row in reopened.execute("PRAGMA table_info(web_progress)").fetchall()
        }
        assert "url" in columns
        assert "scroll_ratio" in columns
        assert "bookmark_url" in columns
        assert "bookmark_payload" in columns
        assert "media_url" in columns
        assert "media_title" in columns
        assert "media_seconds" in columns
        assert "media_updated_at" in columns

        row = reopened.execute(
            "SELECT url, scroll_ratio, bookmark_url, bookmark_payload, media_url, media_title, media_seconds, media_updated_at "
            "FROM web_progress WHERE card_id = ?",
            (7,),
        ).fetchone()
        assert row == ("https://example.com/legacy", 0.0, "", "", "", "", 0.0, 0)

    def test_existing_reader_bookmarks_table_gets_comment_column(self):
        db_path = os.path.join(self.addon_dir, "user_files", "TestProfile", db.DB_NAME)
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.execute(
            """
            CREATE TABLE reader_bookmarks (
                id TEXT PRIMARY KEY,
                card_id INTEGER NOT NULL,
                reader_type TEXT NOT NULL DEFAULT '',
                label TEXT NOT NULL DEFAULT '',
                location_json TEXT NOT NULL DEFAULT '{}',
                created_at INTEGER NOT NULL DEFAULT 0,
                updated_at INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute(
            "INSERT INTO reader_bookmarks (id, card_id, reader_type, label, location_json, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("bm-1", 7, "video", "1:23", '{"seconds": 83.0}', 11, 11),
        )
        conn.commit()
        conn.close()

        reopened = db.get_connection(self.addon_dir, "TestProfile")
        columns = {
            row[1]
            for row in reopened.execute("PRAGMA table_info(reader_bookmarks)").fetchall()
        }
        assert "comment_text" in columns

        row = reopened.execute(
            "SELECT label, comment_text, location_json FROM reader_bookmarks WHERE id = ?",
            ("bm-1",),
        ).fetchone()
        assert row == ("1:23", "", '{"seconds": 83.0}')


# ---------------------------------------------------------------------------
# Connection reuse / switching (covers lines 35-36)
# ---------------------------------------------------------------------------


class TestConnectionSwitching:
    def setup_method(self):
        _reset_db_module()

    def teardown_method(self):
        _reset_db_module()

    def test_switching_dir_closes_old_connection(self):
        """Getting a connection with a new dir should close the previous one."""
        dir1 = _fresh_dir()
        dir2 = _fresh_dir()
        conn1 = db.get_connection(dir1, "TestProfile")
        # Now request a connection for a different dir — lines 32-36 execute
        conn2 = db.get_connection(dir2, "TestProfile")
        assert conn1 is not conn2
        assert isinstance(conn2, sqlite3.Connection)

    def test_switching_profile_closes_old_connection(self):
        """Getting a connection with a different profile should open a new DB."""
        addon_dir = _fresh_dir()
        conn1 = db.get_connection(addon_dir, "Profile1")
        conn2 = db.get_connection(addon_dir, "Profile2")
        assert conn1 is not conn2
        # Each profile gets its own DB file
        import os
        assert os.path.exists(os.path.join(addon_dir, "user_files", "Profile1", db.DB_NAME))
        assert os.path.exists(os.path.join(addon_dir, "user_files", "Profile2", db.DB_NAME))

    def test_close_exception_is_swallowed(self):
        """If the old connection's close() raises, get_connection still succeeds."""
        import threading
        import weakref
        from types import SimpleNamespace
        from unittest.mock import MagicMock

        dir1 = _fresh_dir()
        fake_conn = MagicMock()
        fake_conn.close.side_effect = Exception("close failed")
        manager = db._connection_manager
        manager._records[manager._thread_key()] = SimpleNamespace(
            cache_key="/some/stale/path",
            connection=fake_conn,
            thread_ref=weakref.ref(threading.current_thread()),
        )

        conn = db.get_connection(dir1, "TestProfile")
        fake_conn.close.assert_called_once()
        assert isinstance(conn, sqlite3.Connection)

    def test_connection_has_busy_timeout_and_schema_version(self):
        addon_dir = _fresh_dir()
        conn = db.get_connection(addon_dir, "TestProfile")

        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 29
        migrations = conn.execute(
            "SELECT version, name FROM schema_migrations ORDER BY version"
        ).fetchall()
        assert migrations == [
            (1, "legacy_schema_baseline"),
            (2, "operation_lifecycle"),
            (3, "search_fts"),
            (4, "content_identity"),
            (5, "document_index_state"),
            (6, "statistics_history"),
            (7, "statistics_goals"),
            (8, "web_extract_anchors"),
            (9, "pdf_annotation_sync"),
            (10, "reader_custom_colors"),
            (11, "pdf_appearance"),
            (12, "video_watch_history"),
            (13, "website_tags"),
            (14, "document_links"),
            (15, "document_link_targets"),
            (16, "document_link_positions"),
            (17, "highlight_document_indexes"),
            (18, "epub_connections"),
            (19, "search_fts_keys"),
            (20, "recording_links"),
            (21, "annotation_note_formatting"),
            (22, "annotation_styles"),
            (23, "document_library"),
            (24, "document_link_notes"),
            (25, "writing_links"),
            (26, "passages_and_coverage"),
            (27, "content_card_index"),
            (28, "pdf_side_progress"),
            (29, "priority_protection_goals"),
        ]

    def test_worker_thread_gets_a_distinct_connection(self):
        import threading

        addon_dir = _fresh_dir()
        main_conn = db.get_connection(addon_dir, "TestProfile")
        worker_connections = []

        def worker():
            worker_conn = db.get_connection(addon_dir, "TestProfile")
            worker_conn.execute(
                "INSERT OR REPLACE INTO priorities(card_id, priority) VALUES (?, ?)",
                (123, 42),
            )
            worker_conn.commit()
            worker_connections.append(worker_conn)

        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()

        assert worker_connections[0] is not main_conn
        assert main_conn.execute(
            "SELECT priority FROM priorities WHERE card_id=123"
        ).fetchone() == (42.0,)

    def test_profile_hook_close_does_not_invalidate_live_worker(self):
        import threading

        addon_dir = _fresh_dir()
        main_conn = db.get_connection(addon_dir, "TestProfile")
        worker_ready = threading.Event()
        worker_continue = threading.Event()
        worker_errors = []

        def worker():
            try:
                worker_conn = db.get_connection(addon_dir, "TestProfile")
                worker_ready.set()
                worker_continue.wait(2.0)
                worker_conn.execute(
                    "INSERT OR REPLACE INTO priorities(card_id, priority) VALUES (?, ?)",
                    (456, 33),
                )
                worker_conn.commit()
            except Exception as exc:
                worker_errors.append(exc)

        thread = threading.Thread(target=worker)
        thread.start()
        assert worker_ready.wait(2.0)

        db.close_current_connection(addon_dir, "TestProfile")
        with pytest.raises(sqlite3.ProgrammingError):
            main_conn.execute("SELECT 1")

        worker_continue.set()
        thread.join(2.0)
        assert not thread.is_alive()
        assert worker_errors == []

        reopened = db.get_connection(addon_dir, "TestProfile")
        assert reopened.execute(
            "SELECT priority FROM priorities WHERE card_id=456"
        ).fetchone() == (33.0,)

    def test_migration_adds_read_page_column(self):
        """If an existing DB lacks read_page, get_connection adds it (line 121)."""
        addon_dir = _fresh_dir()
        db_path = os.path.join(addon_dir, "user_files", "TestProfile", db.DB_NAME)
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

        # Create DB with old schema (no read_page column)
        old_conn = sqlite3.connect(db_path)
        old_conn.execute(
            "CREATE TABLE pdf_progress ("
            "card_id INTEGER PRIMARY KEY, "
            "page INTEGER NOT NULL DEFAULT 1, "
            "zoom REAL NOT NULL DEFAULT 1.0)"
        )
        old_conn.commit()
        old_conn.close()

        # get_connection should ADD the read_page column and commit (line 121)
        conn = db.get_connection(addon_dir, "TestProfile")
        columns = [r[1] for r in conn.execute("PRAGMA table_info(pdf_progress)").fetchall()]
        assert "scroll_ratio" in columns
        assert "read_page" in columns
        assert "read_anchor_json" in columns
        assert "appearance_mode" in columns

    def test_migrates_old_epub_progress_schema(self):
        addon_dir = _fresh_dir()
        db_path = os.path.join(addon_dir, "user_files", "TestProfile", "incremento.db")
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        old_conn = sqlite3.connect(db_path)
        old_conn.execute(
            "CREATE TABLE epub_progress ("
            "card_id INTEGER PRIMARY KEY, "
            "section_index INTEGER NOT NULL DEFAULT 0, "
            "scroll_ratio REAL NOT NULL DEFAULT 0.0, "
            "is_finished INTEGER NOT NULL DEFAULT 0, "
            "read_section_index INTEGER NOT NULL DEFAULT 0, "
            "font_scale REAL NOT NULL DEFAULT 1.0)"
        )
        old_conn.commit()
        old_conn.close()

        conn = db.get_connection(addon_dir, "TestProfile")
        columns = [r[1] for r in conn.execute("PRAGMA table_info(epub_progress)").fetchall()]
        assert "read_anchor_json" in columns


# ---------------------------------------------------------------------------
# Export helpers
# ---------------------------------------------------------------------------


class TestExportHelpers:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_export_priorities_json_empty(self):
        import json
        result = json.loads(db.export_priorities_json(self.addon_dir, "TestProfile"))
        assert result == {}

    def test_export_priorities_json_with_data(self):
        import json
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute("INSERT INTO priorities VALUES (1, 25.0)")
        conn.execute("INSERT INTO priorities VALUES (2, 75.0)")
        conn.commit()
        result = json.loads(db.export_priorities_json(self.addon_dir, "TestProfile"))
        assert result == {"1": 25.0, "2": 75.0}

    def test_export_pdf_progress_json_empty(self):
        import json
        result = json.loads(db.export_pdf_progress_json(self.addon_dir, "TestProfile"))
        assert result == {}

    def test_export_pdf_progress_json_with_data(self):
        import json
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "INSERT INTO pdf_progress "
            "(card_id, page, zoom, scroll_ratio, read_page, read_anchor_json, appearance_mode) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (10, 3, 1.5, 0.42, 3, '{"page":3,"x":10.5,"y":22.0,"w":40.0,"h":12.0}', "night"),
        )
        conn.commit()
        result = json.loads(db.export_pdf_progress_json(self.addon_dir, "TestProfile"))
        assert "10" in result
        assert result["10"]["page"] == 3
        assert result["10"]["zoom"] == 1.5
        assert result["10"]["scroll_ratio"] == 0.42
        assert result["10"]["read_page"] == 3
        assert result["10"]["read_anchor"]["page"] == 3
        assert result["10"]["appearance_mode"] == "night"

    def test_export_highlights_json_empty(self):
        import json
        result = json.loads(db.export_highlights_json(self.addon_dir, "TestProfile"))
        assert result == {}

    def test_export_highlights_json_with_data(self):
        import json
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "INSERT INTO pdf_highlights (id, card_id, page, color, text, note, rects) "
            "VALUES ('h1', 5, 2, 'blue', 'some text', 'saved note', '[]')"
        )
        conn.commit()
        result = json.loads(db.export_highlights_json(self.addon_dir, "TestProfile"))
        assert "5" in result
        assert result["5"][0]["id"] == "h1"
        assert result["5"][0]["note"] == "saved note"

    def test_export_stats_json_empty(self):
        import json
        result = json.loads(db.export_stats_json(self.addon_dir, "TestProfile"))
        assert result == {}

    def test_export_stats_json_with_daily_and_lifetime(self):
        import json
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "INSERT INTO stats VALUES ('daily', '2026-01-01', '{\"type\": {}}')"
        )
        conn.execute(
            "INSERT INTO stats VALUES ('lifetime', NULL, '{\"type\": {\"topics\": 3}}')"
        )
        conn.commit()
        result = json.loads(db.export_stats_json(self.addon_dir, "TestProfile"))
        assert "daily" in result
        assert result["daily"]["date"] == "2026-01-01"
        assert result["lifetime"]["type"]["topics"] == 3

    def test_export_stats_json_preserves_time_scope(self):
        import json
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "INSERT INTO stats VALUES ('time', NULL, "
            "'{\"daily\": {\"date\": \"2026-01-01\", \"seconds\": {\"type\": {\"pdf\": 5}, \"tags\": {}}}, "
            "\"lifetime\": {\"type\": {\"epub\": 9}, \"tags\": {}}}')"
        )
        conn.commit()

        result = json.loads(db.export_stats_json(self.addon_dir, "TestProfile"))

        assert result["time"]["daily"]["seconds"]["type"]["pdf"] == 5
        assert result["time"]["lifetime"]["type"]["epub"] == 9

    def test_export_stats_json_includes_daily_reading_history(self):
        import json
        conn = db.get_connection(self.addon_dir, "TestProfile")
        conn.execute(
            "INSERT INTO reading_page_history "
            "(logical_date, document_type, card_id, page_number, recorded_at) "
            "VALUES ('2026-04-23', 'pdf', 10, 4, 1)"
        )
        conn.execute(
            "INSERT INTO reading_page_history "
            "(logical_date, document_type, card_id, page_number, recorded_at) "
            "VALUES ('2026-04-23', 'epub', 20, 2, 1)"
        )
        conn.commit()

        result = json.loads(db.export_stats_json(self.addon_dir, "TestProfile"))

        assert result["history"]["daily"] == [
            {
                "date": "2026-04-23",
                "counts": {"type": {}, "tags": {}, "mode": {}},
                "seconds": {"type": {}, "tags": {}},
                "reading": {"pdf_pages": 1, "epub_pages": 1, "pages": 2},
            }
        ]


# ---------------------------------------------------------------------------
# search_pdf_text_index — edge cases
# ---------------------------------------------------------------------------


class TestSearchEdgeCases:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()
        # Pre-populate with some data
        db.replace_pdf_text_index(self.addon_dir, "TestProfile", 1, ["The quick brown fox jumps over the lazy dog"])

    def teardown_method(self):
        _reset_db_module()

    def test_query_with_only_single_char_tokens_returns_empty(self):
        """All tokens are 1 char — filtered out → return []."""
        result = db.search_pdf_text_index(self.addon_dir, "TestProfile", "a b c")
        assert result == []

    def test_all_query_terms_are_required(self):
        """Broader partial matches should be rejected."""
        result = db.search_pdf_text_index(self.addon_dir, "TestProfile", "quick zebra")
        assert result == []

    def test_multi_token_match(self):
        """Multiple tokens still match when they all appear."""
        result = db.search_pdf_text_index(self.addon_dir, "TestProfile", "quick lazy")
        assert len(result) == 1

    def test_longer_prefix_query_narrows_results(self):
        db.replace_pdf_text_index(
            self.addon_dir, "TestProfile",
            2,
            [
                "Cell membrane transport controls diffusion",
                "Each team member owns a different task",
            ],
        )
        broad = db.search_pdf_text_index(self.addon_dir, "TestProfile", "memb", limit=10)
        narrow = db.search_pdf_text_index(self.addon_dir, "TestProfile", "membra", limit=10)
        assert {cid for cid, _, _ in broad} == {2}
        assert len(broad) == 2
        assert len(narrow) == 1
        assert narrow[0][2].startswith("Cell membrane")

    def test_ordered_matches_rank_ahead_of_looser_matches(self):
        db.replace_pdf_text_index(
            self.addon_dir, "TestProfile",
            2,
            [
                "Cell membrane transport is tightly regulated",
                "Membrane transport happens after the cell adapts",
            ],
        )
        results = db.search_pdf_text_index(self.addon_dir, "TestProfile", "cell transp", limit=5)
        assert len(results) >= 2
        assert results[0][2].startswith("Cell membrane transport")

    def test_limit_stops_early(self):
        """Results are truncated at the limit."""
        for cid in range(1, 10):
            db.replace_pdf_text_index(self.addon_dir, "TestProfile", cid, [f"needle appears here page {cid}"])
        results = db.search_pdf_text_index(self.addon_dir, "TestProfile", "needle", limit=3)
        assert len(results) <= 3


# ---------------------------------------------------------------------------
# Topic schedule
# ---------------------------------------------------------------------------


class TestTopicSchedule:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_batch_topic_schedules_match_individual_normalization(self):
        rows = [(1, 2.5, 7, None), (2, float("nan"), 4.25, None), (3, 3.5, 10, 2.75)]
        for card_id, a_factor, interval, precise in rows:
            db.set_topic_schedule(self.addon_dir, "Legacy", card_id, a_factor, interval,
                                  precise_interval=precise)
        db.set_topic_schedules(self.addon_dir, "Batched", rows)
        for card_id, *_ in rows:
            assert db.get_topic_schedule_state(self.addon_dir, "Batched", card_id) == (
                db.get_topic_schedule_state(self.addon_dir, "Legacy", card_id)
            )

    def test_batch_topic_schedules_roll_back_every_row_on_failure(self):
        db.set_topic_schedule(self.addon_dir, "TestProfile", 1, 2.5, 7)
        connection = db.get_connection(self.addon_dir, "TestProfile")
        connection.execute("CREATE TRIGGER reject_topic_insert BEFORE INSERT ON topic_schedule "
                           "WHEN new.card_id=2 BEGIN SELECT RAISE(ABORT, 'synthetic batch failure'); END")
        connection.commit()
        with pytest.raises(sqlite3.IntegrityError, match="synthetic batch failure"):
            db.set_topic_schedules(self.addon_dir, "TestProfile", [(1, 4.0, 14, None), (2, 3.0, 7, None)])
        assert db.get_topic_schedule(self.addon_dir, "TestProfile", 1) == (2.5, 7)
        assert connection.execute("SELECT card_id FROM topic_schedule ORDER BY card_id").fetchall() == [(1,)]
        assert connection.in_transaction is False

    def test_get_default_when_not_set(self):
        a_factor, interval = db.get_topic_schedule(self.addon_dir, "TestProfile", 42)
        assert a_factor == 3.5
        assert interval == 1

    def test_get_default_when_not_set_uses_override(self):
        a_factor, interval = db.get_topic_schedule(
            self.addon_dir,
            "TestProfile",
            42,
            default_a_factor=4.25,
        )
        assert a_factor == 4.25
        assert interval == 1

    def test_get_default_when_not_set_uses_existing_anki_interval_seed(self):
        a_factor, precise_interval, interval = db.get_topic_schedule_state(
            self.addon_dir,
            "TestProfile",
            42,
            default_interval=18.25,
        )
        assert a_factor == 3.5
        assert precise_interval == pytest.approx(18.25)
        assert interval == 18

    def test_get_default_when_not_set_clamps_override(self):
        a_factor, interval = db.get_topic_schedule(
            self.addon_dir,
            "TestProfile",
            42,
            default_a_factor=1000.0,
        )
        assert a_factor == 100.0
        assert interval == 1

    def test_set_and_get_topic_schedule(self):
        db.set_topic_schedule(self.addon_dir, "TestProfile", 42, 2.0, 7)
        a_factor, interval = db.get_topic_schedule(self.addon_dir, "TestProfile", 42)
        assert a_factor == 2.0
        assert interval == 7

    def test_set_and_get_topic_schedule_state_with_precise_interval(self):
        db.set_topic_schedule(
            self.addon_dir,
            "TestProfile",
            42,
            1.25,
            2,
            precise_interval=1.5625,
        )
        a_factor, precise_interval, interval = db.get_topic_schedule_state(
            self.addon_dir,
            "TestProfile",
            42,
        )
        assert a_factor == 1.25
        assert precise_interval == pytest.approx(1.5625)
        assert interval == 2

    def test_overwrite_existing_schedule(self):
        db.set_topic_schedule(self.addon_dir, "TestProfile", 10, 3.0, 5)
        db.set_topic_schedule(self.addon_dir, "TestProfile", 10, 4.5, 14)
        a_factor, interval = db.get_topic_schedule(self.addon_dir, "TestProfile", 10)
        assert a_factor == 4.5
        assert interval == 14

    def test_rounds_a_factor_to_three_decimals(self):
        db.set_topic_schedule(self.addon_dir, "TestProfile", 7, 2.12345, 3)
        a_factor, _ = db.get_topic_schedule(self.addon_dir, "TestProfile", 7)
        assert a_factor == round(2.12345, 3)

    def test_existing_stored_schedule_ignores_override_default(self):
        db.set_topic_schedule(self.addon_dir, "TestProfile", 7, 2.4, 3)
        a_factor, interval = db.get_topic_schedule(
            self.addon_dir,
            "TestProfile",
            7,
            default_a_factor=9.9,
        )
        assert a_factor == 2.4
        assert interval == 3

    def test_topic_schedule_precise_interval_column_is_created(self):
        conn = db.get_connection(self.addon_dir, "TestProfile")
        columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(topic_schedule)").fetchall()
        }
        assert "precise_interval" in columns

    def test_records_topic_choice_separately_from_anki_good(self):
        row_id = db.record_topic_review_choice(
            self.addon_dir,
            "TestProfile",
            42,
            "more",
            anki_ease=3,
            previous_a_factor=3.5,
            new_a_factor=3.15,
            previous_precise_interval=7.0,
            new_precise_interval=22.05,
            scheduled_interval=22,
            reviewed_at=100,
        )

        history = db.get_topic_review_history(
            self.addon_dir,
            "TestProfile",
            42,
        )

        assert history == [
            {
                "id": row_id,
                "card_id": 42,
                "choice": "more",
                "anki_revlog_id": 0,
                "anki_ease": 3,
                "previous_schedule_exists": False,
                "previous_a_factor": 3.5,
                "new_a_factor": 3.15,
                "previous_precise_interval": 7.0,
                "previous_interval": 7,
                "requested_precise_interval": 22.05,
                "new_precise_interval": 22.05,
                "requested_interval": 22,
                "scheduled_interval": 22,
                "custom_schedule_mode": "",
                "custom_schedule_rule_json": "",
                "consumed_one_time": False,
                "reviewed_at": 100,
            }
        ]

    def test_topic_review_commit_and_undo_redo_reconciliation_are_atomic(self):
        rule = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
            preset_label="In two days",
        )
        row_id = db.commit_topic_review(
            self.addon_dir,
            "TestProfile",
            42,
            "more",
            anki_revlog_id=9001,
            anki_ease=3,
            previous_schedule_exists=False,
            previous_a_factor=3.5,
            new_a_factor=3.15,
            previous_precise_interval=18.0,
            requested_precise_interval=56.7,
            new_precise_interval=2.0,
            requested_interval=57,
            scheduled_interval=2,
            custom_schedule_mode="one_time",
            custom_schedule_rule=rule,
            consumed_one_time=True,
            reviewed_at=100,
        )

        assert row_id > 0
        assert db.get_topic_schedule(self.addon_dir, "TestProfile", 42) == (3.15, 2)
        assert db.get_custom_schedule_rule(self.addon_dir, "TestProfile", 42) is None

        history = db.get_topic_review_history(self.addon_dir, "TestProfile", 42)
        assert history[0]["anki_revlog_id"] == 9001
        assert history[0]["requested_interval"] == 57
        assert history[0]["scheduled_interval"] == 2
        assert history[0]["consumed_one_time"] is True

        assert db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            42,
            set(),
        ) is True
        assert db.topic_schedule_exists(self.addon_dir, "TestProfile", 42) is False
        restored_rule = db.get_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
        )
        assert restored_rule is not None
        assert restored_rule["mode"] == "one_time"
        assert restored_rule["interval_value"] == 2

        assert db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            42,
            {9001},
        ) is True
        assert db.get_topic_schedule(self.addon_dir, "TestProfile", 42) == (3.15, 2)
        assert db.get_custom_schedule_rule(self.addon_dir, "TestProfile", 42) is None

    def test_topic_redo_preserves_identically_resaved_one_time_rule(self):
        original = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            43,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        db.commit_topic_review(
            self.addon_dir,
            "TestProfile",
            43,
            "same",
            anki_revlog_id=9002,
            anki_ease=3,
            previous_schedule_exists=False,
            previous_a_factor=3.5,
            new_a_factor=3.5,
            previous_precise_interval=10.0,
            previous_interval=10,
            requested_precise_interval=35.0,
            new_precise_interval=2.0,
            requested_interval=35,
            scheduled_interval=2,
            custom_schedule_mode="one_time",
            custom_schedule_rule=original,
            consumed_one_time=True,
            reviewed_at=100,
        )
        db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            43,
            set(),
            {9002},
        )
        resaved = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            43,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )

        db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            43,
            {9002},
            set(),
        )
        preserved = db.get_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            43,
        )
        assert preserved is not None
        assert preserved["revision"] == resaved["revision"]

    def test_topic_redo_preserves_identical_rule_recreated_before_undo(self):
        original = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            44,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        db.commit_topic_review(
            self.addon_dir,
            "TestProfile",
            44,
            "same",
            anki_revlog_id=9003,
            anki_ease=3,
            previous_schedule_exists=False,
            previous_a_factor=3.5,
            new_a_factor=3.5,
            previous_precise_interval=10.0,
            previous_interval=10,
            requested_precise_interval=35.0,
            new_precise_interval=2.0,
            requested_interval=35,
            scheduled_interval=2,
            custom_schedule_mode="one_time",
            custom_schedule_rule=original,
            consumed_one_time=True,
            reviewed_at=100,
        )
        recreated = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            44,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        assert recreated["revision"] == original["revision"] + 1

        db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            44,
            set(),
            {9003},
        )
        db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            44,
            {9003},
            set(),
        )

        preserved = db.get_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            44,
        )
        assert preserved is not None
        assert preserved["revision"] == recreated["revision"]

    def test_branch_undo_restores_rule_consumed_by_current_answer(self):
        first_rule = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        common = {
            "anki_ease": 3,
            "previous_schedule_exists": False,
            "previous_a_factor": 3.5,
            "new_a_factor": 3.15,
            "previous_precise_interval": 10.0,
            "requested_precise_interval": 31.5,
            "new_precise_interval": 2.0,
            "requested_interval": 32,
            "scheduled_interval": 2,
            "custom_schedule_mode": "one_time",
            "consumed_one_time": True,
        }
        db.commit_topic_review(
            self.addon_dir,
            "TestProfile",
            42,
            "more",
            anki_revlog_id=100,
            custom_schedule_rule=first_rule,
            reviewed_at=100,
            **common,
        )
        current_rule = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
            mode="one_time",
            interval_value=5,
            interval_unit="days",
        )
        db.commit_topic_review(
            self.addon_dir,
            "TestProfile",
            42,
            "more",
            anki_revlog_id=200,
            custom_schedule_rule=current_rule,
            reviewed_at=200,
            **common,
        )

        db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            42,
            set(),
            {200},
        )
        restored = db.get_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            42,
        )
        assert restored is not None
        assert restored["interval_value"] == 5

    def test_undo_restores_manual_topic_state_between_answers_exactly(self):
        db.commit_topic_review(
            self.addon_dir,
            "TestProfile",
            42,
            "same",
            anki_revlog_id=100,
            previous_schedule_exists=False,
            previous_a_factor=3.5,
            new_a_factor=3.5,
            previous_precise_interval=10.0,
            previous_interval=10,
            requested_precise_interval=35.0,
            new_precise_interval=35.0,
            requested_interval=35,
            scheduled_interval=35,
            reviewed_at=100,
        )
        db.set_topic_schedule(
            self.addon_dir,
            "TestProfile",
            42,
            8.0,
            77,
            precise_interval=77.0,
        )
        db.commit_topic_review(
            self.addon_dir,
            "TestProfile",
            42,
            "same",
            anki_revlog_id=200,
            previous_schedule_exists=True,
            previous_a_factor=8.0,
            new_a_factor=8.0,
            previous_precise_interval=77.0,
            previous_interval=77,
            requested_precise_interval=616.0,
            new_precise_interval=616.0,
            requested_interval=616,
            scheduled_interval=616,
            reviewed_at=200,
        )

        assert db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            42,
            {100},
            {100, 200},
        ) is True
        assert db.get_topic_schedule_state(
            self.addon_dir,
            "TestProfile",
            42,
        ) == (8.0, 77.0, 77)

        assert db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            42,
            {100, 200},
            {100},
        ) is True
        assert db.get_topic_schedule_state(
            self.addon_dir,
            "TestProfile",
            42,
        ) == (8.0, 616.0, 616)

    def test_undo_and_redo_preserve_manual_topic_edit_made_after_answer(self):
        db.commit_topic_review(
            self.addon_dir,
            "TestProfile",
            42,
            "more",
            anki_revlog_id=300,
            previous_schedule_exists=False,
            previous_a_factor=3.5,
            new_a_factor=3.15,
            previous_precise_interval=10.0,
            previous_interval=10,
            requested_precise_interval=31.5,
            new_precise_interval=31.5,
            requested_interval=32,
            scheduled_interval=32,
            reviewed_at=300,
        )
        db.set_topic_schedule(
            self.addon_dir,
            "TestProfile",
            42,
            8.0,
            77,
            precise_interval=77.0,
        )

        assert db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            42,
            set(),
            {300},
        ) is True
        assert db.get_topic_schedule_state(
            self.addon_dir,
            "TestProfile",
            42,
        ) == (8.0, 77.0, 77)

        assert db.reconcile_topic_review_state(
            self.addon_dir,
            "TestProfile",
            42,
            {300},
            set(),
        ) is True
        assert db.get_topic_schedule_state(
            self.addon_dir,
            "TestProfile",
            42,
        ) == (8.0, 77.0, 77)

    def test_non_topic_one_time_rule_follows_answer_undo_and_redo(self):
        rule = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            88,
            mode="one_time",
            interval_value=5,
            interval_unit="days",
        )
        db.commit_custom_schedule_review(
            self.addon_dir,
            "TestProfile",
            88,
            anki_revlog_id=900,
            scheduled_interval=5,
            custom_schedule_mode="one_time",
            custom_schedule_rule=rule,
            consumed_one_time=True,
            reviewed_at=100,
        )
        assert db.get_custom_schedule_rule(
            self.addon_dir, "TestProfile", 88
        ) is None

        assert db.reconcile_custom_schedule_review_state(
            self.addon_dir,
            "TestProfile",
            88,
            set(),
            {900},
        ) is True
        restored = db.get_custom_schedule_rule(
            self.addon_dir, "TestProfile", 88
        )
        assert restored is not None
        assert restored["mode"] == "one_time"
        assert restored["interval_value"] == 5

        assert db.reconcile_custom_schedule_review_state(
            self.addon_dir,
            "TestProfile",
            88,
            {900},
            set(),
        ) is True
        assert db.get_custom_schedule_rule(
            self.addon_dir, "TestProfile", 88
        ) is None

    def test_redo_does_not_delete_a_newer_custom_rule(self):
        original = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            89,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        db.commit_custom_schedule_review(
            self.addon_dir,
            "TestProfile",
            89,
            anki_revlog_id=901,
            scheduled_interval=2,
            custom_schedule_mode="one_time",
            custom_schedule_rule=original,
            consumed_one_time=True,
            reviewed_at=100,
        )
        db.reconcile_custom_schedule_review_state(
            self.addon_dir,
            "TestProfile",
            89,
            set(),
            {901},
        )
        db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            89,
            mode="fixed_repeat",
            interval_value=9,
            interval_unit="days",
        )

        db.reconcile_custom_schedule_review_state(
            self.addon_dir,
            "TestProfile",
            89,
            {901},
            set(),
        )
        preserved = db.get_custom_schedule_rule(
            self.addon_dir, "TestProfile", 89
        )
        assert preserved is not None
        assert preserved["mode"] == "fixed_repeat"
        assert preserved["interval_value"] == 9

    def test_redo_does_not_delete_identically_resaved_custom_rule(self):
        original = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            90,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        db.commit_custom_schedule_review(
            self.addon_dir,
            "TestProfile",
            90,
            anki_revlog_id=902,
            scheduled_interval=2,
            custom_schedule_mode="one_time",
            custom_schedule_rule=original,
            consumed_one_time=True,
            reviewed_at=100,
        )
        db.reconcile_custom_schedule_review_state(
            self.addon_dir,
            "TestProfile",
            90,
            set(),
            {902},
        )
        resaved = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            90,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        assert resaved["revision"] == original["revision"] + 1

        db.reconcile_custom_schedule_review_state(
            self.addon_dir,
            "TestProfile",
            90,
            {902},
            set(),
        )
        preserved = db.get_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            90,
        )
        assert preserved is not None
        assert preserved["revision"] == resaved["revision"]

    def test_redo_preserves_identical_custom_rule_recreated_before_undo(self):
        original = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            91,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        db.commit_custom_schedule_review(
            self.addon_dir,
            "TestProfile",
            91,
            anki_revlog_id=903,
            scheduled_interval=2,
            custom_schedule_mode="one_time",
            custom_schedule_rule=original,
            consumed_one_time=True,
            reviewed_at=100,
        )
        recreated = db.set_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            91,
            mode="one_time",
            interval_value=2,
            interval_unit="days",
        )
        assert recreated["revision"] == original["revision"] + 1

        db.reconcile_custom_schedule_review_state(
            self.addon_dir,
            "TestProfile",
            91,
            set(),
            {903},
        )
        db.reconcile_custom_schedule_review_state(
            self.addon_dir,
            "TestProfile",
            91,
            {903},
            set(),
        )

        preserved = db.get_custom_schedule_rule(
            self.addon_dir,
            "TestProfile",
            91,
        )
        assert preserved is not None
        assert preserved["revision"] == recreated["revision"]

    def test_topic_choice_history_is_newest_first_and_card_scoped(self):
        base_kwargs = {
            "anki_ease": 3,
            "previous_a_factor": 3.5,
            "new_a_factor": 3.5,
            "previous_precise_interval": 1.0,
            "new_precise_interval": 3.5,
            "scheduled_interval": 4,
        }
        db.record_topic_review_choice(
            self.addon_dir,
            "TestProfile",
            42,
            "more",
            reviewed_at=100,
            **base_kwargs,
        )
        db.record_topic_review_choice(
            self.addon_dir,
            "TestProfile",
            42,
            "less",
            reviewed_at=200,
            **base_kwargs,
        )
        db.record_topic_review_choice(
            self.addon_dir,
            "TestProfile",
            99,
            "same",
            reviewed_at=300,
            **base_kwargs,
        )

        history = db.get_topic_review_history(
            self.addon_dir,
            "TestProfile",
            42,
            limit=1,
        )

        assert [entry["choice"] for entry in history] == ["less"]


# ---------------------------------------------------------------------------
# Knowledge tree
# ---------------------------------------------------------------------------


class TestKnowledgeTree:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_structure_save_preserves_unchanged_rows_and_their_timestamps(self, monkeypatch):
        rows = [{"card_id": 1, "parent_card_id": None},
                {"card_id": 2, "parent_card_id": 1},
                {"card_id": 3, "parent_card_id": 1}]
        monkeypatch.setattr(db.time, "time", lambda: 100)
        db.set_knowledge_tree_structure(self.addon_dir, "TestProfile", rows)
        connection = db.get_connection(self.addon_dir, "TestProfile")
        changes = connection.total_changes
        monkeypatch.setattr(db.time, "time", lambda: 200)
        db.set_knowledge_tree_structure(self.addon_dir, "TestProfile", rows)
        assert connection.total_changes == changes
        assert {row["updated_at"] for row in db.get_knowledge_tree_nodes(self.addon_dir, "TestProfile")} == {100}

        rows[1]["parent_card_id"] = 3
        db.set_knowledge_tree_structure(self.addon_dir, "TestProfile", rows)
        assert connection.total_changes - changes == 2
        saved = {row["card_id"]: row for row in db.get_knowledge_tree_nodes(self.addon_dir, "TestProfile")}
        assert saved[1]["updated_at"] == 100
        assert saved[2]["updated_at"] == saved[3]["updated_at"] == 200
        assert {row["created_at"] for row in saved.values()} == {100}

    def test_partial_tree_change_rolls_back_structure_and_timestamps(self, monkeypatch):
        rows = [{"card_id": 1, "parent_card_id": None},
                {"card_id": 2, "parent_card_id": 1},
                {"card_id": 3, "parent_card_id": 1}]
        monkeypatch.setattr(db.time, "time", lambda: 100)
        db.set_knowledge_tree_structure(self.addon_dir, "TestProfile", rows)
        before = db.get_knowledge_tree_nodes(self.addon_dir, "TestProfile")
        connection = db.get_connection(self.addon_dir, "TestProfile")
        connection.execute("CREATE TRIGGER reject_tree_update BEFORE UPDATE ON knowledge_tree_nodes "
                           "WHEN new.card_id=3 BEGIN SELECT RAISE(ABORT, 'synthetic tree failure'); END")
        connection.commit()
        rows[1]["parent_card_id"] = 3
        monkeypatch.setattr(db.time, "time", lambda: 200)
        with pytest.raises(sqlite3.IntegrityError, match="synthetic tree failure"):
            db.set_knowledge_tree_structure(self.addon_dir, "TestProfile", rows)
        assert db.get_knowledge_tree_nodes(self.addon_dir, "TestProfile") == before
        assert connection.in_transaction is False

    @pytest.mark.parametrize("shape", ["chain", "balanced", "star"])
    @pytest.mark.parametrize("reverse_order", [False, True])
    def test_parent_validation_reads_shared_ancestors_only_once(self, shape, reverse_order):
        class Parents(dict):
            lookups = 0

            def get(self, key, default=None):
                self.lookups += 1
                return super().get(key, default)

        rows = {1: None, **{
            cid: cid - 1 if shape == "chain" else cid // 2 if shape == "balanced" else 1
            for cid in range(2, 4001)
        }}
        parents = Parents(dict(reversed(list(rows.items()))) if reverse_order else rows)

        db._validate_knowledge_tree_parents(parents)

        assert parents.lookups <= len(parents) * 2

    def test_parent_validation_rejects_a_cycle_after_a_shared_completed_branch(self):
        parents = {1: None, 2: 1, 3: 2, 4: 3, 5: 6, 6: 7, 7: 5}

        with pytest.raises(ValueError, match="cycle"):
            db._validate_knowledge_tree_parents(parents)

    def test_set_and_get_knowledge_tree_nodes(self):
        db.set_knowledge_tree_structure(
            self.addon_dir,
            "TestProfile",
            [
                {"card_id": 10, "parent_card_id": None, "node_kind": "topic", "sort_order": 0},
                {"card_id": 11, "parent_card_id": 10, "node_kind": "item", "sort_order": 0},
                {"card_id": 12, "parent_card_id": 10, "node_kind": "topic", "sort_order": 1},
            ],
        )

        rows = db.get_knowledge_tree_nodes(self.addon_dir, "TestProfile")

        assert rows == [
            {
                "card_id": 10,
                "parent_card_id": None,
                "node_kind": "topic",
                "sort_order": 0,
                "created_at": rows[0]["created_at"],
                "updated_at": rows[0]["updated_at"],
            },
            {
                "card_id": 11,
                "parent_card_id": 10,
                "node_kind": "item",
                "sort_order": 0,
                "created_at": rows[1]["created_at"],
                "updated_at": rows[1]["updated_at"],
            },
            {
                "card_id": 12,
                "parent_card_id": 10,
                "node_kind": "topic",
                "sort_order": 1,
                "created_at": rows[2]["created_at"],
                "updated_at": rows[2]["updated_at"],
            },
        ]

    def test_set_knowledge_tree_structure_deletes_stale_nodes_in_batches(self):
        db.set_knowledge_tree_structure(
            self.addon_dir,
            "TestProfile",
            [
                {"card_id": card_id, "parent_card_id": None, "node_kind": "topic", "sort_order": card_id}
                for card_id in range(1, 6)
            ],
        )

        with patch.object(db, "_SQL_VARIABLE_CHUNK_SIZE", 2):
            db.set_knowledge_tree_structure(
                self.addon_dir,
                "TestProfile",
                [
                    {"card_id": 2, "parent_card_id": None, "node_kind": "topic", "sort_order": 0},
                    {"card_id": 5, "parent_card_id": None, "node_kind": "item", "sort_order": 1},
                ],
            )

        rows = db.get_knowledge_tree_nodes(self.addon_dir, "TestProfile")
        assert [row["card_id"] for row in rows] == [2, 5]

    def test_set_structure_rejects_duplicate_card_ids(self):
        try:
            db.set_knowledge_tree_structure(
                self.addon_dir,
                "TestProfile",
                [
                    {"card_id": 10, "parent_card_id": None, "node_kind": "topic", "sort_order": 0},
                    {"card_id": 10, "parent_card_id": None, "node_kind": "item", "sort_order": 1},
                ],
            )
            assert False, "Expected duplicate-card-id validation error"
        except ValueError as exc:
            assert "Duplicate knowledge-tree card id" in str(exc)

    def test_set_structure_rejects_missing_parent(self):
        try:
            db.set_knowledge_tree_structure(
                self.addon_dir,
                "TestProfile",
                [
                    {"card_id": 11, "parent_card_id": 99, "node_kind": "item", "sort_order": 0},
                ],
            )
            assert False, "Expected missing-parent validation error"
        except ValueError as exc:
            assert "is missing" in str(exc)

    def test_set_structure_rejects_cycles(self):
        try:
            db.set_knowledge_tree_structure(
                self.addon_dir,
                "TestProfile",
                [
                    {"card_id": 10, "parent_card_id": 11, "node_kind": "topic", "sort_order": 0},
                    {"card_id": 11, "parent_card_id": 10, "node_kind": "item", "sort_order": 0},
                ],
            )
            assert False, "Expected cycle validation error"
        except ValueError as exc:
            assert "cycle" in str(exc).lower()


class TestKnowledgeTreePostponePresets:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_save_and_get_postpone_preset(self):
        db.save_knowledge_tree_postpone_preset(
            self.addon_dir,
            "TestProfile",
            "Medicine",
            {"scope": "selected_branch", "item": {"delay_factor": 1.4}},
            branch_root_card_id=10,
            is_default=True,
        )

        preset = db.get_knowledge_tree_postpone_preset(
            self.addon_dir,
            "TestProfile",
            "Medicine",
        )

        assert preset is not None
        assert preset["name"] == "Medicine"
        assert preset["branch_root_card_id"] == 10
        assert preset["config"]["scope"] == "selected_branch"
        assert preset["config"]["item"]["delay_factor"] == 1.4
        assert preset["is_default"] is True

    def test_set_default_postpone_preset_clears_previous_default(self):
        db.save_knowledge_tree_postpone_preset(
            self.addon_dir,
            "TestProfile",
            "Default",
            {"scope": "all_outstanding"},
            is_default=True,
        )
        db.save_knowledge_tree_postpone_preset(
            self.addon_dir,
            "TestProfile",
            "Branch",
            {"scope": "selected_branch"},
            branch_root_card_id=20,
            is_default=False,
        )

        changed = db.set_default_knowledge_tree_postpone_preset(
            self.addon_dir,
            "TestProfile",
            "Branch",
        )

        presets = db.get_knowledge_tree_postpone_presets(self.addon_dir, "TestProfile")
        default_flags = {preset["name"]: preset["is_default"] for preset in presets}

        assert changed is True
        assert default_flags == {"Branch": True, "Default": False}

    def test_delete_postpone_preset_removes_row(self):
        db.save_knowledge_tree_postpone_preset(
            self.addon_dir,
            "TestProfile",
            "Temporary",
            {"scope": "current_browser"},
        )

        deleted = db.delete_knowledge_tree_postpone_preset(
            self.addon_dir,
            "TestProfile",
            "Temporary",
        )

        assert deleted is True
        assert db.get_knowledge_tree_postpone_preset(
            self.addon_dir,
            "TestProfile",
            "Temporary",
        ) is None


class TestReviewerRecentTags:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_returns_empty_list_by_default(self):
        assert db.get_recent_reviewer_tags(self.addon_dir, "TestProfile") == []

    def test_touch_and_get_recent_tags_uses_newest_first(self):
        db.touch_recent_reviewer_tags(
            self.addon_dir,
            "TestProfile",
            ["biology", "chemistry"],
            used_at=100,
        )
        db.touch_recent_reviewer_tags(
            self.addon_dir,
            "TestProfile",
            ["physics"],
            used_at=200,
        )

        assert db.get_recent_reviewer_tags(self.addon_dir, "TestProfile") == [
            "physics",
            "chemistry",
            "biology",
        ]

    def test_touch_updates_existing_tag_and_trims_limit(self):
        db.touch_recent_reviewer_tags(
            self.addon_dir,
            "TestProfile",
            ["one", "two", "three"],
            used_at=100,
            limit=2,
        )
        db.touch_recent_reviewer_tags(
            self.addon_dir,
            "TestProfile",
            ["One"],
            used_at=300,
            limit=2,
        )

        assert db.get_recent_reviewer_tags(self.addon_dir, "TestProfile", limit=5) == [
            "One",
            "three",
        ]


class TestBrowserRecentTagGroups:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_returns_empty_list_by_default(self):
        assert db.get_recent_browser_tag_groups(self.addon_dir, "TestProfile") == []

    def test_touch_keeps_existing_tag_set_in_its_original_position(self):
        db.touch_recent_browser_tag_group(
            self.addon_dir,
            "TestProfile",
            ["spiritual", "topic"],
            used_at=100,
        )
        db.touch_recent_browser_tag_group(
            self.addon_dir,
            "TestProfile",
            ["topic", "psychology"],
            used_at=200,
        )
        db.touch_recent_browser_tag_group(
            self.addon_dir,
            "TestProfile",
            ["TOPIC", "Spiritual"],
            used_at=300,
        )

        assert db.get_recent_browser_tag_groups(self.addon_dir, "TestProfile") == [
            ["topic", "psychology"],
            ["TOPIC", "Spiritual"],
        ]

    def test_touch_trims_old_tag_sets(self):
        for used_at, tags in enumerate((["one"], ["two"], ["three"]), start=1):
            db.touch_recent_browser_tag_group(
                self.addon_dir,
                "TestProfile",
                tags,
                limit=2,
                used_at=used_at,
            )

        assert db.get_recent_browser_tag_groups(
            self.addon_dir,
            "TestProfile",
            limit=5,
        ) == [["three"], ["two"]]

    def test_new_tag_set_enters_at_front_when_timestamps_tie(self):
        db.touch_recent_browser_tag_group(
            self.addon_dir,
            "TestProfile",
            ["topic"],
            used_at=100,
        )
        db.touch_recent_browser_tag_group(
            self.addon_dir,
            "TestProfile",
            ["new-tag"],
            used_at=100,
        )

        assert db.get_recent_browser_tag_groups(self.addon_dir, "TestProfile") == [
            ["new-tag"],
            ["topic"],
        ]

    def test_seed_fills_empty_slots_without_reordering_existing_groups(self):
        db.touch_recent_browser_tag_group(
            self.addon_dir,
            "TestProfile",
            ["topic", "psychology"],
            used_at=300,
        )
        db.seed_recent_browser_tag_groups(
            self.addon_dir,
            "TestProfile",
            [["spiritual", "topic"], ["science"], ["topic", "psychology"]],
            used_at=200,
        )

        assert db.get_recent_browser_tag_groups(self.addon_dir, "TestProfile") == [
            ["topic", "psychology"],
            ["spiritual", "topic"],
            ["science"],
        ]


class TestBrowserTagColors:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_assigns_unique_indexes_and_keeps_them_stable(self):
        first = db.assign_browser_tag_color_indexes(
            self.addon_dir,
            "TestProfile",
            ["habits", "psychology", "topic"],
            palette_size=24,
        )
        second = db.assign_browser_tag_color_indexes(
            self.addon_dir,
            "TestProfile",
            ["TOPIC", "psychology", "habits", "spiritual"],
            palette_size=24,
        )

        assert len(set(first.values())) == 3
        assert first["habits"] != first["psychology"]
        assert second["habits"] == first["habits"]
        assert second["psychology"] == first["psychology"]
        assert second["topic"] == first["topic"]
        assert second["spiritual"] not in set(first.values())

    def test_reserved_topic_index_moves_previous_occupant_without_collision(self):
        initial = db.assign_browser_tag_color_indexes(
            self.addon_dir,
            "TestProfile",
            ["spiritual", "psychology", "data"],
            palette_size=24,
        )
        assert initial["data"] == 2

        updated = db.assign_browser_tag_color_indexes(
            self.addon_dir,
            "TestProfile",
            ["topic", "data", "spiritual", "psychology"],
            palette_size=24,
            reserved_indexes={"topic": 2},
        )

        assert updated["topic"] == 2
        assert updated["data"] != 2
        assert len(set(updated.values())) == len(updated)

    def test_custom_color_can_be_saved_loaded_and_cleared(self):
        db.assign_browser_tag_color_indexes(
            self.addon_dir,
            "TestProfile",
            ["topic"],
            palette_size=24,
            reserved_indexes={"topic": 2},
        )
        db.set_browser_tag_custom_color(
            self.addon_dir,
            "TestProfile",
            "TOPIC",
            "#123abc",
        )
        assert db.get_browser_tag_custom_colors(
            self.addon_dir,
            "TestProfile",
            ["topic"],
        ) == {"topic": "#123ABC"}

        db.set_browser_tag_custom_color(
            self.addon_dir,
            "TestProfile",
            "topic",
            "",
        )
        assert db.get_browser_tag_custom_colors(
            self.addon_dir,
            "TestProfile",
            ["topic"],
        ) == {}


class TestBrowserQuickTagSettings:
    def setup_method(self):
        _reset_db_module()
        self.addon_dir = _fresh_dir()

    def teardown_method(self):
        _reset_db_module()

    def test_defaults_to_recent_mode_with_nine_empty_fixed_slots(self):
        settings = db.get_browser_quick_tag_settings(
            self.addon_dir,
            "TestProfile",
        )

        assert settings["use_fixed_sets"] is False
        assert settings["fixed_tag_groups"] == [[] for _ in range(9)]

    def test_fixed_tag_sets_are_normalized_and_persisted_by_slot(self):
        db.set_browser_quick_tag_settings(
            self.addon_dir,
            "TestProfile",
            use_fixed_sets=True,
            fixed_tag_groups=[
                ["topic", "psychology"],
                " habits, topic ",
                ["#spiritual", "Topic"],
            ],
        )

        settings = db.get_browser_quick_tag_settings(
            self.addon_dir,
            "TestProfile",
        )
        assert settings["use_fixed_sets"] is True
        assert settings["fixed_tag_groups"][:3] == [
            ["topic", "psychology"],
            ["habits", "topic"],
            ["spiritual", "Topic"],
        ]
        assert settings["fixed_tag_groups"][3:] == [[] for _ in range(6)]

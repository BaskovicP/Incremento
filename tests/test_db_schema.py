import sqlite3
from contextlib import closing

import pytest

import db_schema
from db_schema import DatabaseSchemaTooNewError, initialize_schema


_SEARCH_INDEX_CASES = [
    ("pdf_text", ("card_id", "page"), [(7, 1, "alpha"), (7, 2, "beta")]),
    ("epub_text", ("card_id", "section_index"),
     [(7, 1, "First", "alpha"), (7, 2, "Second", "beta")]),
    ("note_ocr", ("note_id", "card_id", "image_name"),
     [(70, 7, "first.png", "alpha"), (70, 7, "second.png", "beta")]),
]


@pytest.mark.parametrize("target,table,legacy_shape", [
    (4, "import_journal", "ALTER TABLE import_journal DROP COLUMN content_id"),
    (5, "document_index_state", "DROP TABLE document_index_state"),
], ids=["legacy-journal", "missing-index-state"])
def test_legacy_schema_upgrade_rolls_back_ddl_with_ledger_and_retries(tmp_path, target, table, legacy_shape):
    import db

    path = tmp_path / "incremento.db"
    previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] < target)
    upgrade = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= target)
    schema = "SELECT type,name,sql FROM sqlite_master WHERE tbl_name=? ORDER BY name"
    with closing(sqlite3.connect(path)) as conn:
        initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)
        conn.execute(legacy_shape)
        conn.execute("INSERT INTO import_journal(operation_id,operation_kind,state,created_at,updated_at) "
                     "VALUES ('saved','pdf','pending',1,1)")
        conn.execute(f"CREATE TRIGGER interrupt_upgrade BEFORE INSERT ON schema_migrations WHEN NEW.version={target} "
                     "BEGIN SELECT RAISE(ABORT, 'interrupted'); END")
        conn.commit()
        before = conn.execute(schema, (table,)).fetchall()
        with pytest.raises(sqlite3.IntegrityError, match="interrupted"):
            initialize_schema(conn, bootstrap=db._create_tables, migrations=upgrade)

    with closing(sqlite3.connect(path)) as conn:
        assert conn.execute(schema, (table,)).fetchall() == before
        assert conn.execute("PRAGMA user_version").fetchone() == (target - 1,)
        assert conn.execute("SELECT max(version) FROM schema_migrations").fetchone() == (target - 1,)
        conn.execute("DROP TRIGGER interrupt_upgrade")
        for _ in range(2):
            assert initialize_schema(conn, bootstrap=db._create_tables, migrations=upgrade) == target
        assert conn.execute("SELECT operation_id,state,content_id FROM import_journal").fetchall() == [
            ("saved", "pending", "")]
        assert conn.execute(schema, (table,)).fetchall() != before


@pytest.mark.parametrize("prefix,keys,rows", _SEARCH_INDEX_CASES)
def test_search_fts_upgrade_preserves_text_and_uses_stable_lookup_ids(prefix, keys, rows):
    import db

    with sqlite3.connect(":memory:") as conn:
        previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= 18)
        initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)
        placeholders = ",".join("?" for _ in rows[0])
        conn.executemany(f"INSERT INTO {prefix}_index VALUES ({placeholders})", rows)
        # Older mirrors assigned unrelated rowids; an upgrade must rebuild them.
        conn.execute(f"UPDATE {prefix}_fts SET rowid=rowid+1000")
        conn.commit()

        for _ in range(2):
            assert initialize_schema(conn, bootstrap=db._create_tables,
                                     migrations=db._SCHEMA_MIGRATIONS) == 29

        order = ",".join(keys)
        assert conn.execute(f"SELECT * FROM {prefix}_index ORDER BY {order}").fetchall() == rows
        assert conn.execute(f"SELECT * FROM {prefix}_fts ORDER BY {order}").fetchall() == rows
        assert conn.execute(
            f"SELECT f.rowid FROM {prefix}_fts f JOIN {prefix}_fts_keys k "
            f"USING ({order}) WHERE f.rowid != k.id"
        ).fetchall() == []
        assert conn.execute("SELECT name FROM schema_migrations WHERE version=19").fetchone() == (
            "search_fts_keys",
        )


@pytest.mark.parametrize("prefix,keys,rows", _SEARCH_INDEX_CASES)
def test_search_fts_mirrors_key_edits_replacements_vacuum_and_rollback(prefix, keys, rows):
    import db

    with sqlite3.connect(":memory:") as conn:
        initialize_schema(conn, bootstrap=db._create_tables, migrations=db._SCHEMA_MIGRATIONS)
        placeholders = ",".join("?" for _ in rows[0])
        columns = ",".join(row[1] for row in conn.execute(f"PRAGMA table_info({prefix}_index)"))
        cursor = conn.execute(
            f"INSERT INTO {prefix}_index(rowid,{columns}) VALUES (9000,{placeholders})", rows[0],
        )
        assert cursor.lastrowid == 9000
        conn.executemany(f"INSERT INTO {prefix}_index VALUES ({placeholders})", rows[1:])
        conn.commit()
        last_key = keys[-1]
        new_key = "renamed.png" if prefix == "note_ocr" else 3
        predicate = " AND ".join(f"{key}=?" for key in keys)
        original_key = rows[0][:len(keys)]
        conn.execute(f"UPDATE {prefix}_index SET {last_key}=?, text='gamma' WHERE {predicate}",
                     (new_key, *original_key))
        updated = list(rows[0])
        updated[len(keys) - 1] = new_key
        updated[-1] = "delta"
        conn.execute(f"INSERT OR REPLACE INTO {prefix}_index VALUES ({placeholders})", updated)
        # An ignored duplicate must keep the existing mirror intact.
        conn.execute(f"INSERT OR IGNORE INTO {prefix}_index VALUES ({placeholders})", updated)
        conn.commit()
        conn.execute("VACUUM")

        order = ",".join(keys)
        expected = conn.execute(f"SELECT * FROM {prefix}_index ORDER BY {order}").fetchall()
        assert conn.execute(f"SELECT * FROM {prefix}_fts ORDER BY {order}").fetchall() == expected
        assert conn.execute(f"SELECT text FROM {prefix}_fts WHERE {prefix}_fts MATCH 'gamma'").fetchall() == []
        assert conn.execute(f"SELECT text FROM {prefix}_fts WHERE {prefix}_fts MATCH 'delta'").fetchall() == [("delta",)]

        conn.execute(f"DELETE FROM {prefix}_index WHERE {predicate}", rows[1][:len(keys)])
        assert conn.execute(f"SELECT text FROM {prefix}_fts WHERE text='beta'").fetchall() == []
        conn.rollback()
        assert conn.execute(f"SELECT * FROM {prefix}_fts ORDER BY {order}").fetchall() == expected
        conn.execute(f"DELETE FROM {prefix}_index")
        assert conn.execute(f"SELECT count(*) FROM {prefix}_fts").fetchone() == (0,)
        assert conn.execute(f"SELECT count(*) FROM {prefix}_fts_keys").fetchone() == (0,)


@pytest.mark.parametrize("prefix,keys,rows", _SEARCH_INDEX_CASES)
def test_search_fts_single_row_delete_has_a_fixed_work_budget(prefix, keys, rows):
    import db

    with sqlite3.connect(":memory:") as conn:
        initialize_schema(conn, bootstrap=db._create_tables, migrations=db._SCHEMA_MIGRATIONS)
        seeded = []
        for index in range(2000):
            row = list(rows[0])
            row[0] += index
            seeded.append(row)
        conn.executemany(f"INSERT INTO {prefix}_index VALUES ({','.join('?' for _ in rows[0])})", seeded)
        conn.commit()
        remaining_steps = 2000

        def budget():
            nonlocal remaining_steps
            remaining_steps -= 1
            return remaining_steps <= 0

        conn.set_progress_handler(budget, 1)
        try:
            # Other documents must not be scanned to remove one indexed row.
            conn.execute(f"DELETE FROM {prefix}_index WHERE {keys[0]}=?", (rows[0][0],))
        finally:
            conn.set_progress_handler(None, 0)
        assert conn.execute(f"SELECT count(*) FROM {prefix}_fts").fetchone() == (1999,)


def test_search_fts_key_migration_rolls_back_mirrors_triggers_and_ledger():
    import db

    with sqlite3.connect(":memory:") as conn:
        previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= 18)
        initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)
        conn.execute("INSERT INTO pdf_text_index VALUES (7,1,'alpha')")
        conn.commit()
        before = conn.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' ORDER BY name").fetchall()
        before_rows = conn.execute("SELECT rowid,* FROM pdf_text_fts").fetchall()

        def fail(connection):
            db._migration_19_search_fts_keys(connection)
            raise RuntimeError("search migration interrupted")

        with pytest.raises(RuntimeError, match="interrupted"):
            initialize_schema(conn, bootstrap=db._create_tables,
                              migrations=previous + ((19, "search_fts_keys", fail),))
        assert conn.execute("PRAGMA user_version").fetchone() == (18,)
        assert conn.execute("SELECT max(version) FROM schema_migrations").fetchone() == (18,)
        assert conn.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' ORDER BY name").fetchall() == before
        assert conn.execute("SELECT rowid,* FROM pdf_text_fts").fetchall() == before_rows
        assert conn.execute("SELECT name FROM sqlite_master WHERE name LIKE '%_fts_keys'").fetchall() == []


def test_search_fts_key_migration_keeps_the_plain_table_fallback_without_fts():
    import db

    with sqlite3.connect(":memory:") as conn:
        previous = tuple((v, name, (lambda _conn: None) if v == 3 else migration)
                         for v, name, migration in db._SCHEMA_MIGRATIONS if v <= 18)
        initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)
        conn.execute("INSERT INTO pdf_text_index VALUES (7,1,'alpha')")
        conn.commit()
        assert initialize_schema(conn, bootstrap=db._create_tables,
                                 migrations=db._SCHEMA_MIGRATIONS) == 29
        assert conn.execute("SELECT text FROM pdf_text_index WHERE text LIKE '%alpha%'").fetchall() == [("alpha",)]
        assert conn.execute("SELECT name FROM sqlite_master WHERE name LIKE '%_fts%'").fetchall() == []


def test_highlight_document_indexes_upgrade_existing_rows_and_are_reused():
    import db

    with sqlite3.connect(":memory:") as conn:
        previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= 16)
        initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)
        for table in ("pdf_highlights", "epub_highlights"):
            conn.execute(f"INSERT INTO {table}(id, card_id, text) VALUES('same', 7, 'kept')")
            conn.execute(f"INSERT INTO {table}(id, card_id, text) VALUES('same', 8, 'other')")
        conn.commit()
        for _ in range(2):
            assert initialize_schema(conn, bootstrap=db._create_tables, migrations=db._SCHEMA_MIGRATIONS) == 29
        for table in ("pdf_highlights", "epub_highlights"):
            assert conn.execute(f"SELECT text FROM {table} WHERE card_id=7").fetchall() == [("kept",)]
            plan = conn.execute(f"EXPLAIN QUERY PLAN SELECT * FROM {table} WHERE card_id=7").fetchall()
            assert any("SEARCH" in row[3] and "card_id=?" in row[3] for row in plan)
        assert conn.execute("SELECT count(*) FROM schema_migrations WHERE version=17").fetchone() == (1,)


def test_highlight_document_index_migration_rolls_back_both_indexes_and_ledger():
    import db

    with sqlite3.connect(":memory:") as conn:
        previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= 16)
        initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)
        before = conn.execute("SELECT name FROM sqlite_master WHERE type='index' ORDER BY name").fetchall()

        def fail(connection):
            db._migration_17_highlight_document_indexes(connection)
            raise RuntimeError("index migration interrupted")

        with pytest.raises(RuntimeError, match="interrupted"):
            initialize_schema(conn, bootstrap=db._create_tables,
                              migrations=previous + ((17, "highlight_document_indexes", fail),))
        assert conn.execute("SELECT name FROM sqlite_master WHERE type='index' ORDER BY name").fetchall() == before
        assert conn.execute("PRAGMA user_version").fetchone() == (16,)
        assert conn.execute("SELECT max(version) FROM schema_migrations").fetchone() == (16,)


def test_card_identity_index_upgrade_rolls_back_with_ledger_and_retries_cleanly():
    import db

    with sqlite3.connect(":memory:") as conn:
        previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= 26)
        initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)
        conn.execute("INSERT INTO content_items VALUES ('kept','pdf',7,NULL,'',0,0)")
        conn.execute("CREATE TRIGGER interrupt_ledger BEFORE INSERT ON schema_migrations WHEN NEW.version=27 "
                     "BEGIN SELECT RAISE(ABORT, 'interrupted'); END")
        conn.commit()
        with pytest.raises(sqlite3.IntegrityError, match="interrupted"):
            initialize_schema(conn, bootstrap=db._create_tables, migrations=db._SCHEMA_MIGRATIONS)
        assert conn.execute("PRAGMA user_version").fetchone() == (26,)
        assert conn.execute("SELECT max(version) FROM schema_migrations").fetchone() == (26,)
        assert conn.execute("SELECT name FROM sqlite_master WHERE name='idx_content_items_card'").fetchone() is None
        conn.execute("DROP TRIGGER interrupt_ledger")
        for _ in range(2):
            initialize_schema(conn, bootstrap=db._create_tables, migrations=db._SCHEMA_MIGRATIONS)
        assert conn.execute("SELECT name FROM schema_migrations WHERE version=27").fetchall() == [
            ("content_card_index",)]
        assert conn.execute("SELECT content_id,card_id FROM content_items").fetchall() == [("kept", 7)]


def test_pdf_side_progress_upgrade_rolls_back_with_ledger_and_preserves_main_progress():
    import db

    with closing(sqlite3.connect(":memory:")) as conn:
        previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= 27)
        initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)
        conn.execute("INSERT INTO pdf_progress(card_id, page, scroll_ratio) VALUES (7, 17, .5)")
        conn.execute("CREATE TRIGGER interrupt_ledger BEFORE INSERT ON schema_migrations WHEN NEW.version=28 "
                     "BEGIN SELECT RAISE(ABORT, 'interrupted'); END")
        conn.commit()
        with pytest.raises(sqlite3.IntegrityError, match="interrupted"):
            initialize_schema(conn, bootstrap=db._create_tables, migrations=db._SCHEMA_MIGRATIONS)
        assert conn.execute("PRAGMA user_version").fetchone() == (27,)
        assert conn.execute("SELECT name FROM sqlite_master WHERE name='pdf_side_progress'").fetchone() is None

        conn.execute("DROP TRIGGER interrupt_ledger")
        assert initialize_schema(conn, bootstrap=db._create_tables, migrations=db._SCHEMA_MIGRATIONS) == 29
        assert conn.execute("SELECT page, scroll_ratio FROM pdf_progress WHERE card_id=7").fetchone() == (17, .5)
        assert conn.execute("SELECT * FROM pdf_side_progress").fetchall() == []


def test_priority_goals_upgrade_is_atomic_and_preserves_existing_daily_goals():
    import db

    with closing(sqlite3.connect(":memory:")) as conn:
        previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= 28)
        initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)
        conn.execute("INSERT INTO statistics_goals(metric, daily_target) VALUES ('cards', 17)")
        conn.execute("CREATE TRIGGER interrupt_ledger BEFORE INSERT ON schema_migrations WHEN NEW.version=29 "
                     "BEGIN SELECT RAISE(ABORT, 'interrupted'); END")
        conn.commit()
        with pytest.raises(sqlite3.IntegrityError, match="interrupted"):
            initialize_schema(conn, bootstrap=db._create_tables, migrations=db._SCHEMA_MIGRATIONS)
        assert conn.execute("PRAGMA user_version").fetchone() == (28,)
        assert conn.execute("SELECT name FROM sqlite_master WHERE name='priority_protection_goals'").fetchone() is None

        conn.execute("DROP TRIGGER interrupt_ledger")
        assert initialize_schema(conn, bootstrap=db._create_tables, migrations=db._SCHEMA_MIGRATIONS) == 29
        assert conn.execute("SELECT daily_target FROM statistics_goals WHERE metric='cards'").fetchone() == (17,)
        assert conn.execute("SELECT * FROM priority_protection_goals").fetchall() == []
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO priority_protection_goals VALUES ('items', 101)")


def _bootstrap(conn: sqlite3.Connection) -> None:
    conn.execute("CREATE TABLE baseline(id INTEGER PRIMARY KEY)")


def test_failed_migration_rolls_back_schema_ledger_and_user_version():
    conn = sqlite3.connect(":memory:")
    try:
        assert db_schema.initialize_schema(
            conn,
            bootstrap=_bootstrap,
            migrations=(),
        ) == 1

        def failing_migration(connection: sqlite3.Connection) -> None:
            # Match Incremento's executescript-based DDL migration convention.
            connection.executescript(
                "BEGIN IMMEDIATE; CREATE TABLE should_rollback(value TEXT);"
            )
            raise RuntimeError("simulated migration interruption")

        with pytest.raises(RuntimeError, match="interruption"):
            db_schema.initialize_schema(
                conn,
                bootstrap=_bootstrap,
                migrations=((2, "failing", failing_migration),),
            )

        assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
        assert conn.execute(
            "SELECT version FROM schema_migrations ORDER BY version"
        ).fetchall() == [(1,)]
        assert conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='should_rollback'"
        ).fetchone() is None
    finally:
        conn.close()


def test_successful_migration_is_recorded_once():
    conn = sqlite3.connect(":memory:")
    try:
        def add_table(connection: sqlite3.Connection) -> None:
            connection.execute("CREATE TABLE added(value TEXT)")

        migrations = ((2, "add_table", add_table),)
        assert db_schema.initialize_schema(
            conn,
            bootstrap=_bootstrap,
            migrations=migrations,
        ) == 2
        assert db_schema.initialize_schema(
            conn,
            bootstrap=_bootstrap,
            migrations=migrations,
        ) == 2
        assert conn.execute(
            "SELECT version, name FROM schema_migrations ORDER BY version"
        ).fetchall() == [(1, "legacy_schema_baseline"), (2, "add_table")]
    finally:
        conn.close()


def test_future_database_version_fails_before_any_schema_write():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA user_version=99")

    with pytest.raises(DatabaseSchemaTooNewError, match="newer Incremento version"):
        initialize_schema(
            conn,
            bootstrap=lambda _conn: (_ for _ in ()).throw(AssertionError("bootstrap")),
            migrations=[(2, "second", lambda _conn: None)],
        )

    tables = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert "schema_migrations" not in tables


@pytest.mark.parametrize(
    "migrations",
    [
        [(2, "one", lambda _conn: None), (2, "duplicate", lambda _conn: None)],
        [(3, "gap", lambda _conn: None)],
        [(1, "reserved-baseline", lambda _conn: None)],
    ],
)
def test_invalid_migration_ledger_definitions_fail_closed(migrations):
    conn = sqlite3.connect(":memory:")
    with pytest.raises(ValueError):
        initialize_schema(conn, bootstrap=lambda _conn: None, migrations=migrations)


def test_pdf_annotation_sync_migration_rolls_back_metadata_table_and_version(tmp_path):
    import db

    conn = sqlite3.connect(':memory:')
    previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= 8)
    initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)
    def fail(connection):
        db._migration_9_pdf_annotation_sync(connection)
        raise RuntimeError('annotation migration interruption')

    with pytest.raises(RuntimeError, match='interruption'):
        initialize_schema(conn, bootstrap=db._create_tables,
                          migrations=previous + ((9, 'pdf_annotation_sync', fail),))

    assert conn.execute('PRAGMA user_version').fetchone()[0] == 8
    assert 'pdf_annotation_sync' not in {r[0] for r in conn.execute('SELECT name FROM sqlite_master')}
    assert 'annotation_json' not in {r[1] for r in conn.execute('PRAGMA table_info(pdf_highlights)')}
    assert conn.execute('SELECT max(version) FROM schema_migrations').fetchone()[0] == 8
    conn.close()


def test_statistics_history_migration_rolls_back_all_new_tables_on_failure():
    import db

    conn = sqlite3.connect(":memory:")

    def bootstrap(connection: sqlite3.Connection) -> None:
        connection.execute(
            "CREATE TABLE stats(scope TEXT PRIMARY KEY, date TEXT, data TEXT NOT NULL)"
        )

    def failing_statistics_migration(connection: sqlite3.Connection) -> None:
        db._migration_6_statistics_history(connection)
        raise RuntimeError("simulated statistics migration interruption")

    migrations = [
        (2, "noop_2", lambda _conn: None),
        (3, "noop_3", lambda _conn: None),
        (4, "noop_4", lambda _conn: None),
        (5, "noop_5", lambda _conn: None),
        (6, "statistics_history", failing_statistics_migration),
    ]

    with pytest.raises(RuntimeError, match="interruption"):
        initialize_schema(conn, bootstrap=bootstrap, migrations=migrations)

    tables = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert "stats_daily_history" not in tables
    assert "reading_page_history" not in tables
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 5


def test_statistics_history_schema_rejects_invalid_rows(tmp_path):
    import db

    db.close_connection()
    conn = db.get_connection(str(tmp_path), "TestProfile")
    try:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 29
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO reading_page_history "
                "(logical_date, document_type, card_id, page_number, recorded_at) "
                "VALUES ('2026-04-23', 'web', 1, 1, 0)"
            )
        conn.rollback()
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO reading_page_history "
                "(logical_date, document_type, card_id, page_number, recorded_at) "
                "VALUES ('2026-04-23', 'pdf', 1, 0, 0)"
            )
    finally:
        conn.rollback()
        db.close_connection()


def test_pdf_appearance_migration_rolls_back_column_and_version():
    import db

    conn = sqlite3.connect(":memory:")
    previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= 10)
    initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)

    def fail(connection):
        db._migration_11_pdf_appearance(connection)
        raise RuntimeError("appearance migration interruption")

    with pytest.raises(RuntimeError, match="interruption"):
        initialize_schema(
            conn,
            bootstrap=db._create_tables,
            migrations=previous + ((11, "pdf_appearance", fail),),
        )

    assert conn.execute("PRAGMA user_version").fetchone()[0] == 10
    assert "appearance_mode" not in {
        row[1] for row in conn.execute("PRAGMA table_info(pdf_progress)")
    }
    assert conn.execute("SELECT max(version) FROM schema_migrations").fetchone()[0] == 10
    conn.close()


def test_video_watch_history_migration_rolls_back_table_and_ledger():
    import db

    conn = sqlite3.connect(":memory:")
    previous = tuple(m for m in db._SCHEMA_MIGRATIONS if m[0] <= 11)
    initialize_schema(conn, bootstrap=db._create_tables, migrations=previous)

    def fail(connection):
        db._migration_12_video_watch_history(connection)
        raise RuntimeError("watch migration interrupted")

    with pytest.raises(RuntimeError, match="interrupted"):
        initialize_schema(
            conn, bootstrap=db._create_tables,
            migrations=previous + ((12, "video_watch_history", fail),),
        )

    assert conn.execute("PRAGMA user_version").fetchone()[0] == 11
    assert conn.execute(
        "SELECT name FROM sqlite_master WHERE name = 'video_watch_history'"
    ).fetchone() is None
    assert conn.execute("SELECT max(version) FROM schema_migrations").fetchone()[0] == 11
    conn.close()


def test_statistics_goals_migration_rolls_back_table_and_ledger_on_failure():
    import db

    conn = sqlite3.connect(":memory:")

    def bootstrap(connection: sqlite3.Connection) -> None:
        connection.execute("CREATE TABLE baseline(id INTEGER PRIMARY KEY)")

    def failing_goal_migration(connection: sqlite3.Connection) -> None:
        db._migration_7_statistics_goals(connection)
        raise RuntimeError("simulated goal migration interruption")

    migrations = [
        (version, f"noop_{version}", lambda _conn: None)
        for version in range(2, 7)
    ] + [(7, "statistics_goals", failing_goal_migration)]

    with pytest.raises(RuntimeError, match="interruption"):
        initialize_schema(conn, bootstrap=bootstrap, migrations=migrations)

    assert conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='statistics_goals'"
    ).fetchone() is None
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 6


def test_web_extract_anchor_migration_rolls_back_column_and_ledger_on_failure():
    import db

    conn = sqlite3.connect(":memory:")

    def bootstrap(connection: sqlite3.Connection) -> None:
        connection.execute(
            "CREATE TABLE web_card_sources ("
            "id INTEGER PRIMARY KEY, web_card_id INTEGER NOT NULL, "
            "url TEXT NOT NULL, note_id INTEGER NOT NULL, excerpt TEXT NOT NULL)"
        )

    def failing_anchor_migration(connection: sqlite3.Connection) -> None:
        db._migration_8_web_extract_anchors(connection)
        raise RuntimeError("simulated web-anchor migration interruption")

    migrations = [
        (version, f"noop_{version}", lambda _conn: None)
        for version in range(2, 8)
    ] + [(8, "web_extract_anchors", failing_anchor_migration)]

    with pytest.raises(RuntimeError, match="interruption"):
        initialize_schema(conn, bootstrap=bootstrap, migrations=migrations)

    columns = {
        row[1]
        for row in conn.execute("PRAGMA table_info(web_card_sources)").fetchall()
    }
    assert "anchors_json" not in columns
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 7

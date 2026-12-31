"""
Central SQLite database for all Incremento user data.

One connection is kept per live worker thread and active profile. WAL mode,
NORMAL synchronous and a bounded busy timeout keep short UI/background writes
responsive without sharing one Python connection across threads.

Tables
------
pdf_progress    — reading position and zoom per card
pdf_daily_limits — per-card daily reading limit config for PDFs
pdf_due_review_prompts — per-card on-open due-review prompt config for PDFs
pdf_daily_limit_usage — per-card per-day PDF reading usage and overrides
pdf_highlights  — highlighted passages per card
epub_progress   — reading section/scroll state per card
epub_daily_limits — per-card daily reading limit config for EPUBs
epub_due_review_prompts — per-card on-open due-review prompt config for EPUBs
epub_daily_limit_usage — per-card per-day EPUB reading usage and overrides
epub_highlights — highlighted passages per EPUB section
reader_custom_colors — sixteen ordered PDF/EPUB color-picker swatches per profile
writing_progress — per-card editor state for markdown writing notes
writing_word_stats — per-card writing word-count baselines and totals
stats           — daily and lifetime review statistics (JSON blobs per scope)
stats_daily_history — normalized per-logical-day count/time snapshots for trends
reading_page_history — unique PDF/EPUB pages viewed per logical day
video_watch_history — observed video playback time per card and logical day
priorities      — card priority values
pdf_card_sources — notes created while reading a PDF page (for per-page card preview)
epub_card_sources — notes created while reading an EPUB section
web_card_sources — notes and bounded extraction anchors created at a web-card URL
note_ocr_index  — searchable OCR text extracted from image-based non-document notes
web_progress    — last URL, scroll position, bookmark state, and media resume state per web card
reader_bookmarks — permanent interesting-place bookmarks per reader card
browser_media_refs — latest manually saved browser media reference per card
reviewer_recent_tags — latest reviewer-added tags for quick reuse
browser_recent_tag_groups — latest Browser tag sets used for quick reuse
browser_tag_colors — persistent unique color indexes for Browser quick tags
browser_quick_tag_settings — automatic/fixed picker mode and nine fixed slots
browser_website_tags — opt-in companion popup tag sets per exact website hostname
topic_schedule  — current per-card topic A-factor and interval state
topic_review_history — original More/Same/Less topic choices and resulting schedule
topic_postpones — timed postpone expiry timestamps per topic card
item_postpones  — timed skip expiry timestamps per non-topic card
custom_schedule_rules — per-card recurring custom scheduling rules
custom_schedule_rule_versions — persistent per-card custom-rule revision ledger
custom_schedule_review_history — non-topic answer overrides and one-time-rule undo links
knowledge_tree_nodes — per-profile hierarchy of linked card ids
knowledge_tree_postpone_presets — saved postpone presets for tree/global/browser scopes
"""

import atexit
from concurrent.futures import CancelledError
from contextlib import closing
from functools import cached_property
import heapq
import json
import math
import re
import sqlite3
import time
from uuid import uuid4
from unicodedata import normalize
from urllib.parse import urlparse

try:
    from .paths import get_db_checkpoint_dir, get_db_path, get_stats_path
    from .db_connection import ProfileConnectionManager
    from .db_schema import initialize_schema
    from .web_extract_anchors import (
        MAX_WEB_EXTRACT_ANCHORS_JSON_CHARS,
        MAX_STORED_WEB_EXTRACT_ANCHORS,
        merge_latest_web_extract_anchors,
        normalize_web_extract_anchors,
    )
except ImportError:
    from paths import get_db_checkpoint_dir, get_db_path, get_stats_path  # test environment
    from db_connection import ProfileConnectionManager  # type: ignore
    from db_schema import initialize_schema  # type: ignore
    from web_extract_anchors import (  # type: ignore
        MAX_WEB_EXTRACT_ANCHORS_JSON_CHARS,
        MAX_STORED_WEB_EXTRACT_ANCHORS,
        merge_latest_web_extract_anchors,
        normalize_web_extract_anchors,
    )

_connection_manager = ProfileConnectionManager(busy_timeout_ms=5000)

DB_NAME = "incremento.db"
_SEARCH_WORD_RE = re.compile(r"\w+", re.UNICODE)
_TOPIC_A_FACTOR_MIN = 1.1
_TOPIC_A_FACTOR_MAX = 100.0
_DEFAULT_TOPIC_A_FACTOR = 3.5
_SQL_VARIABLE_CHUNK_SIZE = 900
READER_CUSTOM_COLOR_COUNT = 16


def _iter_sql_chunks(values, chunk_size: int | None = None):
    chunk_size = int(chunk_size or _SQL_VARIABLE_CHUNK_SIZE)
    values = list(values or [])
    for start in range(0, len(values), chunk_size):
        chunk = values[start : start + chunk_size]
        if chunk:
            yield chunk


def _connection_cache_key(addon_dir: str, profile: str) -> str:
    return str(get_db_path(addon_dir, profile).resolve())


def close_connection(addon_dir: str | None = None, profile: str | None = None) -> None:
    """Close managed SQLite connections.

    With no arguments this preserves the historical API and closes every
    connection.  Passing both values closes only the selected profile DB.
    """
    if addon_dir is not None and profile is not None:
        _connection_manager.close_all(
            cache_key=_connection_cache_key(addon_dir, profile)
        )
        return
    _connection_manager.close_all()


def close_current_connection(addon_dir: str, profile: str) -> None:
    """Close only the caller thread's handle for one profile database.

    Use this on profile-transition hooks so live background workers can finish
    with their own thread-scoped handles. ``close_connection()`` remains the
    force-close API for process shutdown, tests, and pre-migration moves.
    """
    _connection_manager.close_current(
        cache_key=_connection_cache_key(addon_dir, profile)
    )


# ── Connection ────────────────────────────────────────────────────────────────


def get_connection(addon_dir: str, profile: str) -> sqlite3.Connection:
    db_path = get_db_path(addon_dir, profile)
    return _connection_manager.get(
        cache_key=_connection_cache_key(addon_dir, profile),
        db_path=db_path,
        initialize=_initialize_database,
    )


def open_database_editor_connection(
    addon_dir: str,
    profile: str,
    *,
    read_only: bool = True,
    initialize_missing: bool = True,
) -> sqlite3.Connection:
    db_path = get_db_path(addon_dir, profile)
    if not db_path.exists():
        if not initialize_missing:
            raise FileNotFoundError(db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = get_connection(addon_dir, profile)
        conn.commit()
    if read_only:
        conn = sqlite3.connect(
            db_path.resolve().as_uri() + "?mode=ro",
            uri=True,
            check_same_thread=False,
        )
    else:
        conn = sqlite3.connect(str(db_path), check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def create_database_checkpoint(
    addon_dir: str,
    profile: str,
    *,
    label: str = "sqlite_editor",
) -> dict[str, object]:
    checkpoints_dir = get_db_checkpoint_dir(addon_dir, profile)
    checkpoints_dir.mkdir(parents=True, exist_ok=True)
    created_at = int(time.time())
    safe_label = re.sub(r"[^a-z0-9_-]+", "_", str(label or "checkpoint").strip().lower()).strip("_")
    if not safe_label:
        safe_label = "checkpoint"
    checkpoint_name = f"{created_at}_{uuid4().hex}_{safe_label}.sqlite3"
    checkpoint_path = checkpoints_dir / checkpoint_name
    staged_path = checkpoint_path.with_suffix(".tmp")
    try:
        # A separate reader sees a consistent committed snapshot even if the
        # caller has an unfinished write on its managed connection.
        with closing(open_database_editor_connection(addon_dir, profile)) as reader:
            with closing(sqlite3.connect(str(staged_path))) as snapshot:
                reader.backup(snapshot)
        size_bytes = staged_path.stat().st_size
        staged_path.replace(checkpoint_path)
    finally:
        staged_path.unlink(missing_ok=True)
    return {
        "path": str(checkpoint_path),
        "filename": checkpoint_name,
        "created_at": created_at,
        "size_bytes": size_bytes,
    }


def list_database_checkpoints(
    addon_dir: str,
    profile: str,
    *,
    limit: int = 10,
) -> list[dict[str, object]]:
    checkpoints_dir = get_db_checkpoint_dir(addon_dir, profile)
    if not checkpoints_dir.exists():
        return []
    rows: list[dict[str, object]] = []
    for path in sorted(
        checkpoints_dir.glob("*.sqlite3"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    ):
        try:
            size_bytes = int(path.stat().st_size)
            created_at = int(path.stem.split("_", 1)[0])
        except Exception:
            created_at = int(path.stat().st_mtime)
            size_bytes = int(path.stat().st_size)
        rows.append(
            {
                "path": str(path),
                "filename": path.name,
                "created_at": created_at,
                "size_bytes": size_bytes,
            }
        )
        if len(rows) >= max(1, int(limit)):
            break
    return rows


def _quote_sqlite_identifier(identifier: str) -> str:
    return '"' + str(identifier).replace('"', '""') + '"'


def _is_card_reference_column(column_name: str) -> bool:
    name = str(column_name or "").strip()
    return name == "card_id" or "_card_id" in name or name.startswith("card_id_")


def find_card_database_entries(
    addon_dir: str, profile: str, card_ids: list[int] | tuple[int, ...] | set[int], *,
    cursor=None, max_cards: int = 500, max_rows: int = 2000,
    max_bytes: int = 2 * 1024 * 1024, cancelled=None,
) -> dict[str, object]:
    """Read one bounded page of explicitly selected cards without writing data."""
    from concurrent.futures import CancelledError
    normalized = []
    seen = set()
    for raw in card_ids or ():
        try:
            cid = int(raw)
        except (TypeError, ValueError):
            continue
        if cid not in seen:
            normalized.append(cid)
            seen.add(cid)
    card_offset, row_offset = (cursor or (0, 0))
    card_offset, row_offset = max(0, int(card_offset)), max(0, int(row_offset))
    max_cards = max(1, min(500, int(max_cards)))
    max_rows = max(1, min(2000, int(max_rows)))
    max_bytes = max(1024, min(2 * 1024 * 1024, int(max_bytes)))
    ids = normalized[card_offset:card_offset + max_cards]
    next_group = (card_offset + max_cards, 0) if card_offset + max_cards < len(normalized) else None
    result = {"profile": profile, "db_path": str(get_db_path(addon_dir, profile)),
              "card_ids": ids, "selected_count": len(normalized), "entries": [],
              "next_cursor": next_group, "values_bounded": False,
              "partial_card_group": row_offset > 0,
              "topic_default_candidates": ids if row_offset == 0 else []}
    if not ids:
        return result
    started = time.monotonic()
    def check():
        if cancelled is not None and cancelled():
            raise CancelledError()
        if time.monotonic() - started > 5:
            raise TimeoutError("Database inspection page exceeded its time budget.")
    check()
    try:
        conn = open_database_editor_connection(addon_dir, profile, read_only=True, initialize_missing=False)
    except FileNotFoundError:
        return result
    def progress():
        return int((cancelled is not None and cancelled()) or time.monotonic() - started > 5)
    conn.set_progress_handler(progress, 1000)
    entries, size, skip, more = [], 0, row_offset, False
    try:
        conn.execute("BEGIN")
        tables = [str(row["name"]) for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name COLLATE NOCASE")]
        if row_offset == 0 and "topic_schedule" in tables:
            marks = ",".join("?" for _ in ids)
            persisted = {row[0] for row in conn.execute(
                f"SELECT card_id FROM topic_schedule WHERE card_id IN ({marks})", ids)}
            result["topic_default_candidates"] = [cid for cid in ids if cid not in persisted]
        for table in tables:
            check()
            quoted = _quote_sqlite_identifier(table)
            names = [str(row["name"]) for row in conn.execute(f"PRAGMA table_info({quoted})")]
            columns = [name for name in names if _is_card_reference_column(name)]
            select = ", ".join(
                f"CASE WHEN typeof({_quote_sqlite_identifier(name)}) IN ('text','blob') "
                f"THEN substr({_quote_sqlite_identifier(name)},1,4097) ELSE {_quote_sqlite_identifier(name)} END AS {_quote_sqlite_identifier(name)}"
                for name in names)
            for column in columns:
                qcolumn = _quote_sqlite_identifier(column)
                for chunk in _iter_sql_chunks(ids):
                    check()
                    marks = ",".join("?" for _ in chunk)
                    where = f"{qcolumn} IN ({marks})"
                    if skip:
                        count = conn.execute(f"SELECT count(*) FROM {quoted} WHERE {where}", tuple(chunk)).fetchone()[0]
                        if skip >= count:
                            skip -= count
                            continue
                    rows = conn.execute(
                        f"SELECT rowid AS _incremento_rowid, {select} FROM {quoted} "
                        f"WHERE {where} ORDER BY {qcolumn}, rowid LIMIT ? OFFSET ?",
                        (*chunk, max_rows + 1, skip))
                    skip = 0
                    for row in rows:
                        check()
                        if len(entries) >= max_rows:
                            more = True
                            break
                        values = {name: row[name] for name in names}
                        truncated = [name for name, value in values.items()
                                     if isinstance(value, (str, bytes)) and len(value) > 4096]
                        for name in truncated:
                            values[name] = values[name][:4096]
                        cost = sum(len(value.encode('utf-8')) if isinstance(value, str) else len(value) if isinstance(value, bytes) else 16 for value in values.values()) + 256
                        if size + cost > max_bytes:
                            if not entries:
                                raise ValueError("Database row exceeds the inspection page budget.")
                            more = True
                            break
                        if truncated:
                            result["values_bounded"] = True
                        size += cost
                        entries.append({"card_id": int(row[column]), "table": table, "column": column,
                                        "rowid": row["_incremento_rowid"], "columns": names, "values": values,
                                        "truncated_columns": truncated})
                    if more:
                        break
                if more:
                    break
            if more:
                break
        result["entries"] = entries
        result["page_bytes"] = size
        if more:
            result["next_cursor"] = (card_offset, row_offset + len(entries))
            result["partial_card_group"] = True
        return result
    except sqlite3.OperationalError:
        check()
        raise
    finally:
        conn.set_progress_handler(None, 0)
        conn.close()


atexit.register(close_connection)


# ── Schema ────────────────────────────────────────────────────────────────────


def _begin_migration_script(conn: sqlite3.Connection, script: str) -> None:
    """Run DDL inside a transaction that the migration ledger will commit."""
    if conn.in_transaction:
        raise RuntimeError("schema migration started with an active transaction")
    # sqlite3.executescript() otherwise commits before running its script.
    # An explicit BEGIN leaves the transaction open so the schema and ledger
    # version are committed (or rolled back) together by initialize_schema().
    conn.executescript("BEGIN IMMEDIATE;\n" + script)


def _migration_2_operation_lifecycle(conn: sqlite3.Connection) -> None:
    """Add durable bookkeeping for cross-store operations and reconciliation."""
    _begin_migration_script(
        conn,
        """
        CREATE TABLE IF NOT EXISTS import_journal (
            operation_id       TEXT PRIMARY KEY,
            content_id         TEXT NOT NULL DEFAULT '',
            operation_kind     TEXT NOT NULL,
            state              TEXT NOT NULL,
            card_id            INTEGER,
            note_id            INTEGER,
            created_relpaths   TEXT NOT NULL DEFAULT '[]',
            error_code         TEXT NOT NULL DEFAULT '',
            created_at         INTEGER NOT NULL,
            updated_at         INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_import_journal_state_updated
            ON import_journal (state, updated_at);

        CREATE TABLE IF NOT EXISTS content_items (
            content_id    TEXT PRIMARY KEY,
            kind          TEXT NOT NULL,
            card_id       INTEGER,
            note_id       INTEGER,
            storage_key   TEXT NOT NULL DEFAULT '',
            created_at    INTEGER NOT NULL,
            updated_at    INTEGER NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_content_items_kind_card
            ON content_items (kind, card_id) WHERE card_id IS NOT NULL;
        CREATE INDEX IF NOT EXISTS idx_content_items_note
            ON content_items (note_id) WHERE note_id IS NOT NULL;

        CREATE TABLE IF NOT EXISTS reconciliation_runs (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at      INTEGER NOT NULL,
            finished_at     INTEGER NOT NULL DEFAULT 0,
            stale_rows      INTEGER NOT NULL DEFAULT 0,
            orphan_files    INTEGER NOT NULL DEFAULT 0,
            repaired_rows   INTEGER NOT NULL DEFAULT 0,
            details_json    TEXT NOT NULL DEFAULT '{}'
        );

        CREATE INDEX IF NOT EXISTS idx_topic_history_revlog
            ON topic_review_history (anki_revlog_id) WHERE anki_revlog_id > 0;
        CREATE INDEX IF NOT EXISTS idx_custom_history_revlog
            ON custom_schedule_review_history (anki_revlog_id)
            WHERE anki_revlog_id > 0;
        """
    )


def _migration_3_search_fts(conn: sqlite3.Connection) -> None:
    """Create optional FTS5 mirrors with triggers for document/OCR search."""
    try:
        _begin_migration_script(
            conn,
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS pdf_text_fts USING fts5(
                card_id UNINDEXED,
                page UNINDEXED,
                text,
                tokenize='unicode61 remove_diacritics 2'
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS epub_text_fts USING fts5(
                card_id UNINDEXED,
                section_index UNINDEXED,
                title,
                text,
                tokenize='unicode61 remove_diacritics 2'
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS note_ocr_fts USING fts5(
                note_id UNINDEXED,
                card_id UNINDEXED,
                image_name UNINDEXED,
                text,
                tokenize='unicode61 remove_diacritics 2'
            );

            DELETE FROM pdf_text_fts;
            INSERT INTO pdf_text_fts(card_id, page, text)
                SELECT card_id, page, text FROM pdf_text_index;
            DELETE FROM epub_text_fts;
            INSERT INTO epub_text_fts(card_id, section_index, title, text)
                SELECT card_id, section_index, title, text FROM epub_text_index;
            DELETE FROM note_ocr_fts;
            INSERT INTO note_ocr_fts(note_id, card_id, image_name, text)
                SELECT note_id, card_id, image_name, text FROM note_ocr_index;

            CREATE TRIGGER IF NOT EXISTS pdf_text_fts_ai AFTER INSERT ON pdf_text_index BEGIN
                INSERT INTO pdf_text_fts(card_id, page, text)
                    VALUES (new.card_id, new.page, new.text);
            END;
            CREATE TRIGGER IF NOT EXISTS pdf_text_fts_ad AFTER DELETE ON pdf_text_index BEGIN
                DELETE FROM pdf_text_fts
                    WHERE card_id = old.card_id AND page = old.page;
            END;
            CREATE TRIGGER IF NOT EXISTS pdf_text_fts_au AFTER UPDATE ON pdf_text_index BEGIN
                DELETE FROM pdf_text_fts
                    WHERE card_id = old.card_id AND page = old.page;
                INSERT INTO pdf_text_fts(card_id, page, text)
                    VALUES (new.card_id, new.page, new.text);
            END;

            CREATE TRIGGER IF NOT EXISTS epub_text_fts_ai AFTER INSERT ON epub_text_index BEGIN
                INSERT INTO epub_text_fts(card_id, section_index, title, text)
                    VALUES (new.card_id, new.section_index, new.title, new.text);
            END;
            CREATE TRIGGER IF NOT EXISTS epub_text_fts_ad AFTER DELETE ON epub_text_index BEGIN
                DELETE FROM epub_text_fts
                    WHERE card_id = old.card_id AND section_index = old.section_index;
            END;
            CREATE TRIGGER IF NOT EXISTS epub_text_fts_au AFTER UPDATE ON epub_text_index BEGIN
                DELETE FROM epub_text_fts
                    WHERE card_id = old.card_id AND section_index = old.section_index;
                INSERT INTO epub_text_fts(card_id, section_index, title, text)
                    VALUES (new.card_id, new.section_index, new.title, new.text);
            END;

            CREATE TRIGGER IF NOT EXISTS note_ocr_fts_ai AFTER INSERT ON note_ocr_index BEGIN
                INSERT INTO note_ocr_fts(note_id, card_id, image_name, text)
                    VALUES (new.note_id, new.card_id, new.image_name, new.text);
            END;
            CREATE TRIGGER IF NOT EXISTS note_ocr_fts_ad AFTER DELETE ON note_ocr_index BEGIN
                DELETE FROM note_ocr_fts
                    WHERE note_id = old.note_id AND card_id = old.card_id;
            END;
            CREATE TRIGGER IF NOT EXISTS note_ocr_fts_au AFTER UPDATE ON note_ocr_index BEGIN
                DELETE FROM note_ocr_fts
                    WHERE note_id = old.note_id AND card_id = old.card_id;
                INSERT INTO note_ocr_fts(note_id, card_id, image_name, text)
                    VALUES (new.note_id, new.card_id, new.image_name, new.text);
            END;
            """
        )
    except sqlite3.OperationalError as exc:
        # Some custom Python/Anki SQLite builds may omit FTS5. Plain-table
        # search remains fully functional and the capability is recorded.
        if "fts5" not in str(exc).casefold():
            raise
        if conn.in_transaction:
            conn.rollback()


def _migration_4_content_identity(conn: sqlite3.Connection) -> None:
    columns = {
        str(row[1])
        for row in conn.execute("PRAGMA table_info(import_journal)").fetchall()
    }
    if "content_id" not in columns:
        _begin_migration_script(
            conn,
            "ALTER TABLE import_journal "
            "ADD COLUMN content_id TEXT NOT NULL DEFAULT '';",
        )


def _migration_5_document_index_state(conn: sqlite3.Connection) -> None:
    _begin_migration_script(
        conn,
        "CREATE TABLE IF NOT EXISTS document_index_state ("
        "kind TEXT NOT NULL, card_id INTEGER NOT NULL, "
        "source_mtime_ns INTEGER NOT NULL DEFAULT 0, "
        "source_size INTEGER NOT NULL DEFAULT 0, "
        "status TEXT NOT NULL DEFAULT '', indexed_at INTEGER NOT NULL DEFAULT 0, "
        "PRIMARY KEY (kind, card_id));",
    )


def _migration_6_statistics_history(conn: sqlite3.Connection) -> None:
    """Add bounded, constraint-backed daily statistics and page history."""
    _begin_migration_script(
        conn,
        """
        CREATE TABLE IF NOT EXISTS stats_daily_history (
            logical_date TEXT PRIMARY KEY
                CHECK (
                    length(logical_date) = 10
                    AND logical_date GLOB
                        '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                ),
            counts_json TEXT NOT NULL DEFAULT '{"type":{},"tags":{},"mode":{}}'
                CHECK (length(counts_json) <= 262144),
            seconds_json TEXT NOT NULL DEFAULT '{"type":{},"tags":{}}'
                CHECK (length(seconds_json) <= 262144),
            updated_at INTEGER NOT NULL DEFAULT 0 CHECK (updated_at >= 0)
        );

        CREATE TABLE IF NOT EXISTS reading_page_history (
            logical_date TEXT NOT NULL
                CHECK (
                    length(logical_date) = 10
                    AND logical_date GLOB
                        '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                ),
            document_type TEXT NOT NULL
                CHECK (document_type IN ('pdf', 'epub')),
            card_id INTEGER NOT NULL CHECK (card_id > 0),
            page_number INTEGER NOT NULL CHECK (page_number > 0),
            recorded_at INTEGER NOT NULL DEFAULT 0 CHECK (recorded_at >= 0),
            PRIMARY KEY (logical_date, document_type, card_id, page_number)
        );

        CREATE INDEX IF NOT EXISTS idx_reading_page_history_date_type
            ON reading_page_history (logical_date, document_type);
        """,
    )


def _migration_7_statistics_goals(conn: sqlite3.Connection) -> None:
    """Add profile-scoped, constraint-backed daily goal preferences."""
    _begin_migration_script(
        conn,
        """
        CREATE TABLE IF NOT EXISTS statistics_goals (
            metric TEXT PRIMARY KEY
                CHECK (metric IN ('cards', 'pages', 'minutes')),
            daily_target REAL NOT NULL DEFAULT 0
                CHECK (daily_target >= 0 AND daily_target <= 1000000),
            updated_at INTEGER NOT NULL DEFAULT 0 CHECK (updated_at >= 0)
        );
        """,
    )


def _migration_8_web_extract_anchors(conn: sqlite3.Connection) -> None:
    """Persist bounded extraction anchors beside their owning source-note row."""
    columns = {
        str(row[1])
        for row in conn.execute("PRAGMA table_info(web_card_sources)").fetchall()
    }
    if "anchors_json" not in columns:
        _begin_migration_script(
            conn,
            "ALTER TABLE web_card_sources "
            "ADD COLUMN anchors_json TEXT NOT NULL DEFAULT '[]' "
            "CHECK (length(anchors_json) <= 262144);",
        )


def _migration_9_pdf_annotation_sync(conn: sqlite3.Connection) -> None:
    """Track PDF annotation identity and three-way interchange baselines."""
    _begin_migration_script(conn, """
        ALTER TABLE pdf_highlights ADD COLUMN annotation_json TEXT NOT NULL DEFAULT '{}'
            CHECK (length(annotation_json) <= 262144);
        CREATE TABLE pdf_annotation_sync (
            card_id INTEGER PRIMARY KEY CHECK (card_id > 0),
            filename TEXT NOT NULL,
            document_id TEXT NOT NULL,
            source_path TEXT NOT NULL DEFAULT '',
            content_digest TEXT NOT NULL DEFAULT '',
            baseline_json TEXT NOT NULL DEFAULT '{}' CHECK (length(baseline_json) <= 8388608)
        );
    """)


def _migration_10_reader_custom_colors(conn: sqlite3.Connection) -> None:
    """Persist the shared PDF/EPUB custom palette under its owning profile."""
    _begin_migration_script(conn, """
        CREATE TABLE reader_custom_colors (
            slot INTEGER PRIMARY KEY CHECK (slot >= 0 AND slot < 16),
            color TEXT NOT NULL CHECK (
                length(color) = 7 AND substr(color, 1, 1) = '#'
                AND substr(color, 2) NOT GLOB '*[^0-9a-f]*'
            )
        );
    """)


def _migration_11_pdf_appearance(conn: sqlite3.Connection) -> None:
    """Remember the selected page appearance independently for each PDF card."""
    columns = {
        str(row[1])
        for row in conn.execute("PRAGMA table_info(pdf_progress)").fetchall()
    }
    if "appearance_mode" not in columns:
        _begin_migration_script(
            conn,
            "ALTER TABLE pdf_progress "
            "ADD COLUMN appearance_mode TEXT NOT NULL DEFAULT '' "
            "CHECK (appearance_mode IN ('', 'original', 'dark', 'night'));",
        )


def _migration_12_video_watch_history(conn: sqlite3.Connection) -> None:
    _begin_migration_script(
        conn,
        """
        CREATE TABLE video_watch_history (
            logical_date TEXT NOT NULL
                CHECK (
                    length(logical_date) = 10
                    AND logical_date GLOB
                        '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                ),
            card_id INTEGER NOT NULL CHECK (card_id > 0),
            watched_seconds REAL NOT NULL DEFAULT 0
                CHECK (watched_seconds >= 0 AND watched_seconds <= 86400),
            PRIMARY KEY (logical_date, card_id)
        );
        """,
    )


def _migration_13_website_tags(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE TABLE browser_website_tags (
            site TEXT PRIMARY KEY NOT NULL CHECK (length(site) BETWEEN 1 AND 253),
            tags_json TEXT NOT NULL CHECK (length(tags_json) <= 125000)
        );
    """)


def _migration_14_document_links(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE TABLE document_links (
            id INTEGER PRIMARY KEY,
            source_card_id INTEGER NOT NULL CHECK(source_card_id > 0),
            source_content_id TEXT,
            source_kind TEXT NOT NULL CHECK(source_kind IN ('pdf', 'web', 'card')),
            source_page INTEGER NOT NULL DEFAULT 0 CHECK(source_page >= 0),
            quote TEXT NOT NULL DEFAULT '' CHECK(length(quote) <= 2000),
            target_card_id INTEGER NOT NULL CHECK(target_card_id > 0),
            target_content_id TEXT,
            target_page INTEGER NOT NULL CHECK(target_page > 0),
            target_scroll REAL NOT NULL DEFAULT 0 CHECK(target_scroll >= 0 AND target_scroll <= 1)
        );
        CREATE INDEX document_links_source ON document_links(source_card_id, source_page);
        CREATE INDEX document_links_content ON document_links(source_content_id, source_page);
    """)


def _migration_15_document_link_targets(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE INDEX document_links_target ON document_links(target_card_id, target_page)
            WHERE source_kind='pdf' AND source_page>0;
        CREATE INDEX document_links_target_content ON document_links(target_content_id, target_page)
            WHERE source_kind='pdf' AND source_page>0;
    """)


def _migration_16_document_link_positions(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        ALTER TABLE document_links ADD COLUMN source_y REAL
            CHECK(source_y IS NULL OR (source_y >= 0 AND source_y <= 1));
        ALTER TABLE document_links ADD COLUMN target_y REAL
            CHECK(target_y IS NULL OR (target_y >= 0 AND target_y <= 1));
    """)


def _migration_17_highlight_document_indexes(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE INDEX idx_pdf_highlights_card_page ON pdf_highlights(card_id, page);
        CREATE INDEX idx_epub_highlights_card_section ON epub_highlights(card_id, section_index);
    """)


def _migration_18_epub_connections(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        ALTER TABLE epub_progress ADD COLUMN appearance_mode TEXT NOT NULL DEFAULT 'original'
            CHECK(appearance_mode IN ('original', 'dark', 'night'));
        CREATE TABLE epub_connections (
            id INTEGER PRIMARY KEY,
            source_card_id INTEGER NOT NULL CHECK(source_card_id > 0),
            source_content_id TEXT,
            source_section INTEGER NOT NULL CHECK(source_section BETWEEN 0 AND 1000000),
            source_offset INTEGER NOT NULL CHECK(source_offset BETWEEN -1 AND 50000000),
            source_scroll REAL NOT NULL CHECK(source_scroll BETWEEN 0 AND 1),
            target_card_id INTEGER NOT NULL CHECK(target_card_id > 0),
            target_content_id TEXT,
            target_section INTEGER NOT NULL CHECK(target_section BETWEEN 0 AND 1000000),
            target_offset INTEGER NOT NULL CHECK(target_offset BETWEEN -1 AND 50000000),
            target_scroll REAL NOT NULL CHECK(target_scroll BETWEEN 0 AND 1),
            quote TEXT NOT NULL DEFAULT '' CHECK(length(quote) <= 2000)
        );
        CREATE INDEX epub_connections_source ON epub_connections(source_card_id, source_section);
        CREATE INDEX epub_connections_source_content ON epub_connections(source_content_id, source_section);
        CREATE INDEX epub_connections_target ON epub_connections(target_card_id, target_section);
        CREATE INDEX epub_connections_target_content ON epub_connections(target_content_id, target_section);
    """)


def _migration_19_search_fts_keys(conn: sqlite3.Connection) -> None:
    """Give optional FTS mirrors indexed, VACUUM-stable row identities.

    FTS identifier columns are UNINDEXED. Deleting by those columns scans the
    entire mirror for each source row. Small ordinary lookup tables resolve the
    composite source key to an explicit integer primary key instead. Keeping
    these identities separate also avoids depending on implicit source rowids.
    """
    conn.execute("BEGIN IMMEDIATE")
    for prefix, key_columns, text_columns in (
        ("pdf_text", ("card_id", "page"), ("text",)),
        ("epub_text", ("card_id", "section_index"), ("title", "text")),
        ("note_ocr", ("note_id", "card_id", "image_name"), ("text",)),
    ):
        source, mirror, lookup = f"{prefix}_index", f"{prefix}_fts", f"{prefix}_fts_keys"
        if conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (mirror,),
        ).fetchone() is None:
            # Migration 3 deliberately leaves these absent without FTS5.
            continue
        keys = ", ".join(key_columns)
        columns = ", ".join((*key_columns, *text_columns))
        definitions = ", ".join(
            f"{key} {'TEXT' if key == 'image_name' else 'INTEGER'} NOT NULL"
            for key in key_columns
        )
        conn.execute(
            f"CREATE TABLE {lookup} (id INTEGER PRIMARY KEY, {definitions}, UNIQUE ({keys}))"
        )
        conn.execute(f"INSERT INTO {lookup} ({keys}) SELECT {keys} FROM {source} ORDER BY rowid")
        conn.execute(f"DELETE FROM {mirror}")
        source_columns = ", ".join(f"s.{column}" for column in (*key_columns, *text_columns))
        conn.execute(
            f"INSERT INTO {mirror} (rowid, {columns}) "
            f"SELECT k.id, {source_columns} FROM {source} s JOIN {lookup} k USING ({keys})"
        )

        old_key = " AND ".join(f"{key} = old.{key}" for key in key_columns)
        new_key = " AND ".join(f"{key} = new.{key}" for key in key_columns)
        new_keys = ", ".join(f"new.{key}" for key in key_columns)
        new_values = ", ".join(f"new.{column}" for column in (*key_columns, *text_columns))
        # Let FTS allocate new rowids; replacements reuse the lookup identity.
        # Capture the FTS rowid before the lookup changes last_insert_rowid().
        # WHERE NOT EXISTS also avoids inheriting a source OR REPLACE policy
        # for an already-present lookup key.
        insert_body = f"""
            INSERT INTO {mirror} (rowid, {columns})
                VALUES ((SELECT id FROM {lookup} WHERE {new_key}), {new_values});
            INSERT INTO {lookup} (id, {keys}) SELECT last_insert_rowid(), {new_keys}
                WHERE NOT EXISTS (SELECT 1 FROM {lookup} WHERE {new_key});
        """
        delete_body = f"""
            DELETE FROM {mirror} WHERE rowid = (SELECT id FROM {lookup} WHERE {old_key});
            DELETE FROM {lookup} WHERE {old_key};
        """
        for suffix, event, body in (
            ("ai", "INSERT", insert_body),
            ("ad", "DELETE", delete_body),
            ("au", "UPDATE", delete_body + insert_body),
        ):
            conn.execute(f"DROP TRIGGER IF EXISTS {mirror}_{suffix}")
            conn.execute(f"CREATE TRIGGER {mirror}_{suffix} AFTER {event} ON {source} BEGIN {body} END")


def _migration_20_recording_links(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE TABLE recording_links (
            id INTEGER PRIMARY KEY,
            source_card_id INTEGER NOT NULL CHECK(source_card_id > 0),
            source_content_id TEXT,
            source_kind TEXT NOT NULL CHECK(source_kind IN ('card','pdf','epub')),
            source_position INTEGER NOT NULL CHECK(source_position BETWEEN 0 AND 1000000),
            source_json TEXT NOT NULL CHECK(length(source_json) <= 16000),
            recording_card_id INTEGER NOT NULL CHECK(recording_card_id > 0),
            recording_content_id TEXT,
            start REAL NOT NULL CHECK(start >= 0 AND start <= 604800),
            end REAL CHECK(end IS NULL OR (end > start AND end <= 604800)),
            label TEXT NOT NULL CHECK(length(label) BETWEEN 1 AND 240)
        );
        CREATE INDEX recording_links_source ON recording_links(source_card_id,source_kind,source_position);
        CREATE INDEX recording_links_source_content ON recording_links(source_content_id,source_kind,source_position);
        CREATE INDEX recording_links_recording ON recording_links(recording_card_id);
        CREATE INDEX recording_links_recording_content ON recording_links(recording_content_id);
        CREATE INDEX pdf_card_sources_note ON pdf_card_sources(note_id,id);
        CREATE INDEX epub_card_sources_note ON epub_card_sources(note_id,id);
    """)


def _migration_21_annotation_note_formatting(conn: sqlite3.Connection) -> None:
    # Explicit BEGIN also makes SQLite DDL atomic when no DML preceded it.
    if not conn.in_transaction:
        conn.execute('BEGIN')
    for table in ('pdf_highlights', 'epub_highlights'):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN note_html TEXT NOT NULL DEFAULT ''")


def _migration_22_annotation_styles(conn: sqlite3.Connection) -> None:
    if not conn.in_transaction:
        conn.execute('BEGIN')
    conn.execute("ALTER TABLE epub_highlights ADD COLUMN style TEXT NOT NULL DEFAULT 'highlight' "
                 "CHECK(style IN ('highlight','underline','squiggly','dashed','dotted','strikeout'))")


def _migration_23_document_library(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE TABLE document_library_lists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 80),
            name_key TEXT NOT NULL UNIQUE
        );
        CREATE TABLE document_library_books (
            kind TEXT NOT NULL CHECK(kind IN ('pdf','epub')),
            filename TEXT NOT NULL CHECK(length(filename) BETWEEN 1 AND 500),
            reason TEXT NOT NULL DEFAULT '' CHECK(length(reason)<=2000),
            source TEXT NOT NULL DEFAULT '' CHECK(length(source)<=500),
            PRIMARY KEY(kind,filename)
        );
        CREATE TABLE document_library_memberships (
            kind TEXT NOT NULL,
            filename TEXT NOT NULL,
            list_id INTEGER NOT NULL REFERENCES document_library_lists(id) ON DELETE CASCADE,
            PRIMARY KEY(kind,filename,list_id),
            FOREIGN KEY(kind,filename) REFERENCES document_library_books(kind,filename) ON DELETE CASCADE
        );
        CREATE INDEX document_library_by_list ON document_library_memberships(list_id);
        ALTER TABLE import_journal ADD COLUMN document_details TEXT NOT NULL DEFAULT '';
    """)


def _migration_24_document_link_notes(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        ALTER TABLE document_links ADD COLUMN connection_note TEXT NOT NULL DEFAULT ''
            CHECK(length(connection_note) <= 2000);
    """)


def _migration_25_writing_links(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE TABLE writing_links (
            anchor TEXT PRIMARY KEY CHECK(length(anchor)=32),
            source_card_id INTEGER NOT NULL CHECK(source_card_id>0),
            source_content_id TEXT,
            source_kind TEXT NOT NULL CHECK(source_kind IN ('card','pdf','epub')),
            source_position INTEGER NOT NULL CHECK(source_position BETWEEN 0 AND 1000000),
            source_json TEXT NOT NULL CHECK(length(source_json)<=16000),
            source_title TEXT NOT NULL CHECK(length(source_title)<=240),
            writing_card_id INTEGER NOT NULL CHECK(writing_card_id>0),
            writing_content_id TEXT,
            active INTEGER NOT NULL DEFAULT 0 CHECK(active IN (0,1))
        );
        CREATE INDEX writing_links_source ON writing_links(source_card_id,source_content_id,source_kind,source_position,active);
        CREATE INDEX writing_links_source_content ON writing_links(source_content_id,source_kind,source_position,active);
        CREATE INDEX writing_links_writing ON writing_links(writing_card_id,writing_content_id,active);
        CREATE INDEX writing_links_writing_content ON writing_links(writing_content_id,active);
    """)


def _migration_26_passages_and_coverage(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        ALTER TABLE document_links ADD COLUMN source_passage TEXT NOT NULL DEFAULT '{}' CHECK(length(source_passage)<=16000);
        ALTER TABLE document_links ADD COLUMN target_passage TEXT NOT NULL DEFAULT '{}' CHECK(length(target_passage)<=16000);
        ALTER TABLE epub_connections ADD COLUMN source_passage TEXT NOT NULL DEFAULT '{}' CHECK(length(source_passage)<=16000);
        ALTER TABLE epub_connections ADD COLUMN target_passage TEXT NOT NULL DEFAULT '{}' CHECK(length(target_passage)<=16000);
        CREATE TABLE document_coverage (
            document_key TEXT NOT NULL CHECK(length(document_key) BETWEEN 1 AND 240),
            kind TEXT NOT NULL CHECK(kind IN ('pdf','epub')),
            filename TEXT NOT NULL CHECK(length(filename) BETWEEN 1 AND 500),
            position INTEGER NOT NULL CHECK(position BETWEEN 0 AND 1000000),
            viewed_json TEXT NOT NULL DEFAULT '[]' CHECK(length(viewed_json)<=65536),
            read_json TEXT NOT NULL DEFAULT '[]' CHECK(length(read_json)<=65536),
            unread_json TEXT NOT NULL DEFAULT '[]' CHECK(length(unread_json)<=65536),
            PRIMARY KEY(document_key,kind,filename,position)
        );
    """)


def _migration_27_content_card_index(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE INDEX idx_content_items_card ON content_items(card_id) WHERE card_id > 0;
    """)
    # Preserve the existing planner estimates for legacy lookups on analyzed profiles.
    if (conn.execute("SELECT 1 FROM sqlite_master WHERE name='sqlite_stat1'").fetchone()
            and conn.execute("SELECT 1 FROM sqlite_stat1 WHERE tbl='content_items' LIMIT 1").fetchone()):
        conn.execute("ANALYZE idx_content_items_card")


def _migration_28_pdf_side_progress(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE TABLE pdf_side_progress (
            card_id INTEGER PRIMARY KEY CHECK(card_id > 0),
            filename TEXT NOT NULL,
            page INTEGER NOT NULL CHECK(page BETWEEN 1 AND 1000000),
            scroll_ratio REAL NOT NULL CHECK(scroll_ratio BETWEEN 0.0 AND 1.0)
        );
    """)


def _migration_29_priority_protection_goals(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE TABLE priority_protection_goals (
            card_kind TEXT NOT NULL PRIMARY KEY CHECK(card_kind IN ('items', 'topics')),
            target REAL NOT NULL CHECK(target BETWEEN 0 AND 100)
        );
    """)


_SCHEMA_MIGRATIONS = (
    (2, "operation_lifecycle", _migration_2_operation_lifecycle),
    (3, "search_fts", _migration_3_search_fts),
    (4, "content_identity", _migration_4_content_identity),
    (5, "document_index_state", _migration_5_document_index_state),
    (6, "statistics_history", _migration_6_statistics_history),
    (7, "statistics_goals", _migration_7_statistics_goals),
    (8, "web_extract_anchors", _migration_8_web_extract_anchors),
    (9, "pdf_annotation_sync", _migration_9_pdf_annotation_sync),
    (10, "reader_custom_colors", _migration_10_reader_custom_colors),
    (11, "pdf_appearance", _migration_11_pdf_appearance),
    (12, "video_watch_history", _migration_12_video_watch_history),
    (13, "website_tags", _migration_13_website_tags),
    (14, "document_links", _migration_14_document_links),
    (15, "document_link_targets", _migration_15_document_link_targets),
    (16, "document_link_positions", _migration_16_document_link_positions),
    (17, "highlight_document_indexes", _migration_17_highlight_document_indexes),
    (18, "epub_connections", _migration_18_epub_connections),
    (19, "search_fts_keys", _migration_19_search_fts_keys),
    (20, "recording_links", _migration_20_recording_links),
    (21, "annotation_note_formatting", _migration_21_annotation_note_formatting),
    (22, "annotation_styles", _migration_22_annotation_styles),
    (23, "document_library", _migration_23_document_library),
    (24, "document_link_notes", _migration_24_document_link_notes),
    (25, "writing_links", _migration_25_writing_links),
    (26, "passages_and_coverage", _migration_26_passages_and_coverage),
    (27, "content_card_index", _migration_27_content_card_index),
    (28, "pdf_side_progress", _migration_28_pdf_side_progress),
    (29, "priority_protection_goals", _migration_29_priority_protection_goals),
)


def _initialize_database(conn: sqlite3.Connection) -> None:
    conn.create_function("incremento_contains_terms", 2, _contains_search_terms, deterministic=True)
    initialize_schema(
        conn,
        bootstrap=_create_tables,
        migrations=_SCHEMA_MIGRATIONS,
    )


MAX_REMEMBERED_WEBSITES = 1000


def get_website_tags(addon_dir: str, profile: str, url: str) -> dict:
    """Load only the current hostname's opt-in preference in this profile."""
    try:
        from .website_tags import normalize_website_tags, website_key
    except ImportError:
        from website_tags import normalize_website_tags, website_key
    site = website_key(url)
    row = get_connection(addon_dir, profile).execute(
        "SELECT tags_json FROM browser_website_tags WHERE site = ?", (site,),
    ).fetchone()
    tags = normalize_website_tags(json.loads(row[0])) if row else []
    return {"site": site, "enabled": row is not None, "tags": tags}


def set_website_tags(addon_dir: str, profile: str, url: str, enabled: bool, tags: list) -> dict:
    """Replace one saved set atomically; disabling forgets that website."""
    try:
        from .website_tags import normalize_website_tags, website_key
    except ImportError:
        from website_tags import normalize_website_tags, website_key
    site = website_key(url)
    if not isinstance(enabled, bool):
        raise ValueError("Remember website tags must be a boolean.")
    normalized = normalize_website_tags(tags)
    conn = get_connection(addon_dir, profile)
    with conn:
        # Serialize the quota check with the insert, including other bridge workers.
        conn.execute("BEGIN IMMEDIATE")
        if enabled:
            exists = conn.execute("SELECT 1 FROM browser_website_tags WHERE site = ?", (site,)).fetchone()
            count = conn.execute("SELECT count(*) FROM browser_website_tags").fetchone()[0]
            if not exists and count >= MAX_REMEMBERED_WEBSITES:
                raise ValueError("Remembered website limit reached. Disable an existing website first.")
            conn.execute("INSERT INTO browser_website_tags(site, tags_json) VALUES (?, ?) "
                         "ON CONFLICT(site) DO UPDATE SET tags_json=excluded.tags_json",
                         (site, json.dumps(normalized, ensure_ascii=False)))
        else:
            conn.execute("DELETE FROM browser_website_tags WHERE site = ?", (site,))
    return {"site": site, "enabled": enabled, "tags": normalized if enabled else []}


def get_reader_custom_colors(addon_dir: str, profile: str) -> list[str] | None:
    """Return all swatch slots, or None before this profile first uses the picker."""
    rows = get_connection(addon_dir, profile).execute(
        "SELECT slot, color FROM reader_custom_colors ORDER BY slot LIMIT ?",
        (READER_CUSTOM_COLOR_COUNT,),
    ).fetchall()
    if not rows:
        return None
    colors = ['#ffffff'] * READER_CUSTOM_COLOR_COUNT
    for slot, color in rows:
        colors[slot] = color
    return colors


def set_reader_custom_colors(addon_dir: str, profile: str, colors: list[str]) -> None:
    """Atomically save all sixteen slots without deduplicating or reordering them."""
    if not isinstance(colors, (list, tuple)) or len(colors) != READER_CUSTOM_COLOR_COUNT:
        raise ValueError('The custom palette must contain exactly sixteen colors.')
    if any(
        not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', color)
        for color in colors
    ):
        raise ValueError('Custom palette colors must be six-digit HTML hex colors.')
    normalized = [color.lower() for color in colors]
    conn = get_connection(addon_dir, profile)
    with conn:
        conn.execute('DELETE FROM reader_custom_colors')
        conn.executemany(
            'INSERT INTO reader_custom_colors(slot, color) VALUES (?, ?)',
            enumerate(normalized),
        )


def _create_tables(conn: sqlite3.Connection) -> None:
    _begin_migration_script(conn, """
        CREATE TABLE IF NOT EXISTS pdf_progress (
            card_id   INTEGER PRIMARY KEY,
            page      INTEGER NOT NULL DEFAULT 1,
            zoom      REAL    NOT NULL DEFAULT 1.0,
            scroll_ratio REAL NOT NULL DEFAULT 0.0,
            read_page INTEGER NOT NULL DEFAULT 0,
            read_anchor_json TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS pdf_daily_limits (
            card_id          INTEGER PRIMARY KEY,
            daily_page_limit INTEGER NOT NULL DEFAULT 0,
            enforcement_mode TEXT    NOT NULL DEFAULT 'warning',
            updated_at       INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS pdf_due_review_prompts (
            card_id    INTEGER PRIMARY KEY,
            enabled    INTEGER NOT NULL DEFAULT 1,
            updated_at INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS pdf_daily_limit_usage (
            card_id          INTEGER NOT NULL,
            logical_date     TEXT    NOT NULL DEFAULT '',
            baseline_page    INTEGER NOT NULL DEFAULT 0,
            highest_page     INTEGER NOT NULL DEFAULT 0,
            override_enabled INTEGER NOT NULL DEFAULT 0,
            updated_at       INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (card_id, logical_date)
        );
        CREATE INDEX IF NOT EXISTS idx_pdlu_date
            ON pdf_daily_limit_usage (logical_date, card_id);

        CREATE TABLE IF NOT EXISTS pdf_highlights (
            id      TEXT    NOT NULL,
            card_id INTEGER NOT NULL,
            page    INTEGER NOT NULL DEFAULT 1,
            color   TEXT    NOT NULL DEFAULT 'yellow',
            text    TEXT    NOT NULL DEFAULT '',
            note    TEXT    NOT NULL DEFAULT '',
            rects   TEXT    NOT NULL DEFAULT '[]',
            PRIMARY KEY (id, card_id)
        );

        CREATE TABLE IF NOT EXISTS epub_progress (
            card_id            INTEGER PRIMARY KEY,
            section_index      INTEGER NOT NULL DEFAULT 0,
            scroll_ratio       REAL    NOT NULL DEFAULT 0.0,
            is_finished        INTEGER NOT NULL DEFAULT 0,
            read_section_index INTEGER NOT NULL DEFAULT 0,
            font_scale         REAL    NOT NULL DEFAULT 1.0,
            read_anchor_json   TEXT    NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS epub_daily_limits (
            card_id             INTEGER PRIMARY KEY,
            daily_section_limit INTEGER NOT NULL DEFAULT 0,
            enforcement_mode    TEXT    NOT NULL DEFAULT 'warning',
            updated_at          INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS epub_due_review_prompts (
            card_id    INTEGER PRIMARY KEY,
            enabled    INTEGER NOT NULL DEFAULT 1,
            updated_at INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS epub_daily_limit_usage (
            card_id              INTEGER NOT NULL,
            logical_date         TEXT    NOT NULL DEFAULT '',
            baseline_section     INTEGER NOT NULL DEFAULT 0,
            highest_section      INTEGER NOT NULL DEFAULT 0,
            override_enabled     INTEGER NOT NULL DEFAULT 0,
            updated_at           INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (card_id, logical_date)
        );
        CREATE INDEX IF NOT EXISTS idx_edlu_date
            ON epub_daily_limit_usage (logical_date, card_id);

        CREATE TABLE IF NOT EXISTS epub_highlights (
            id            TEXT    NOT NULL,
            card_id       INTEGER NOT NULL,
            section_index INTEGER NOT NULL DEFAULT 0,
            color         TEXT    NOT NULL DEFAULT 'yellow',
            text          TEXT    NOT NULL DEFAULT '',
            note          TEXT    NOT NULL DEFAULT '',
            start_offset  INTEGER NOT NULL DEFAULT 0,
            end_offset    INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (id, card_id)
        );

        CREATE TABLE IF NOT EXISTS writing_progress (
            card_id                INTEGER PRIMARY KEY,
            cursor_position        INTEGER NOT NULL DEFAULT 0,
            scroll_ratio           REAL    NOT NULL DEFAULT 0.0,
            font_scale             REAL    NOT NULL DEFAULT 1.0,
            wrap_enabled           INTEGER NOT NULL DEFAULT 1,
            focus_mode             INTEGER NOT NULL DEFAULT 0,
            preview_visible        INTEGER NOT NULL DEFAULT 1,
            highlight_current_line INTEGER NOT NULL DEFAULT 1,
            bookmark_block_number  INTEGER NOT NULL DEFAULT -1,
            updated_at             INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS writing_word_stats (
            card_id                 INTEGER PRIMARY KEY,
            current_word_count      INTEGER NOT NULL DEFAULT 0,
            daily_logical_date      TEXT    NOT NULL DEFAULT '',
            daily_baseline_words    INTEGER NOT NULL DEFAULT 0,
            updated_at              INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS stats (
            scope TEXT PRIMARY KEY,
            date  TEXT,
            data  TEXT NOT NULL DEFAULT '{}'
        );

        CREATE TABLE IF NOT EXISTS priorities (
            card_id  INTEGER PRIMARY KEY,
            priority REAL    NOT NULL DEFAULT 50.0
        );

        CREATE TABLE IF NOT EXISTS video_progress (
            card_id  INTEGER PRIMARY KEY,
            position REAL    NOT NULL DEFAULT 0.0
        );

        CREATE TABLE IF NOT EXISTS web_progress (
            card_id          INTEGER PRIMARY KEY,
            url              TEXT    NOT NULL DEFAULT '',
            scroll_ratio     REAL    NOT NULL DEFAULT 0.0,
            bookmark_url     TEXT    NOT NULL DEFAULT '',
            bookmark_payload TEXT    NOT NULL DEFAULT '',
            media_url        TEXT    NOT NULL DEFAULT '',
            media_title      TEXT    NOT NULL DEFAULT '',
            media_seconds    REAL    NOT NULL DEFAULT 0.0,
            media_updated_at INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS reader_bookmarks (
            id            TEXT    PRIMARY KEY,
            card_id       INTEGER NOT NULL,
            reader_type   TEXT    NOT NULL DEFAULT '',
            label         TEXT    NOT NULL DEFAULT '',
            comment_text  TEXT    NOT NULL DEFAULT '',
            location_json TEXT    NOT NULL DEFAULT '{}',
            created_at    INTEGER NOT NULL DEFAULT 0,
            updated_at    INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_reader_bookmarks_card_reader
            ON reader_bookmarks (card_id, reader_type, created_at);

        CREATE TABLE IF NOT EXISTS browser_media_refs (
            card_id       INTEGER PRIMARY KEY,
            page_url      TEXT    NOT NULL DEFAULT '',
            media_url     TEXT    NOT NULL DEFAULT '',
            media_title   TEXT    NOT NULL DEFAULT '',
            media_seconds REAL    NOT NULL DEFAULT 0.0,
            updated_at    INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS reviewer_recent_tags (
            normalized_tag TEXT PRIMARY KEY,
            display_tag    TEXT    NOT NULL DEFAULT '',
            used_at        INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_rrt_used_at
            ON reviewer_recent_tags (used_at DESC, normalized_tag);

        CREATE TABLE IF NOT EXISTS browser_recent_tag_groups (
            normalized_tags TEXT PRIMARY KEY,
            display_tags    TEXT    NOT NULL DEFAULT '[]',
            used_at         INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_brtg_used_at
            ON browser_recent_tag_groups (used_at DESC, normalized_tags);

        CREATE TABLE IF NOT EXISTS browser_tag_colors (
            normalized_tag TEXT PRIMARY KEY,
            display_tag    TEXT    NOT NULL DEFAULT '',
            color_index    INTEGER NOT NULL UNIQUE,
            custom_color   TEXT    NOT NULL DEFAULT '',
            assigned_at    INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS browser_quick_tag_settings (
            id                  INTEGER PRIMARY KEY CHECK (id = 1),
            use_fixed_sets      INTEGER NOT NULL DEFAULT 0,
            fixed_tag_sets_json TEXT    NOT NULL DEFAULT '[]',
            updated_at          INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS pdf_card_sources (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            pdf_card_id INTEGER NOT NULL,
            page        INTEGER NOT NULL,
            note_id     INTEGER NOT NULL,
            excerpt     TEXT    NOT NULL DEFAULT '',
            pdf_filename TEXT   NOT NULL DEFAULT '',
            highlight_id TEXT   NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_pcs_card_page
            ON pdf_card_sources (pdf_card_id, page);

        CREATE TABLE IF NOT EXISTS epub_card_sources (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            epub_card_id  INTEGER NOT NULL,
            section_index INTEGER NOT NULL,
            note_id       INTEGER NOT NULL,
            excerpt       TEXT    NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_ecs_card_section
            ON epub_card_sources (epub_card_id, section_index);

        CREATE TABLE IF NOT EXISTS web_card_sources (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            web_card_id INTEGER NOT NULL,
            url         TEXT    NOT NULL DEFAULT '',
            note_id     INTEGER NOT NULL,
            excerpt     TEXT    NOT NULL DEFAULT '',
            anchors_json TEXT   NOT NULL DEFAULT '[]'
                CHECK (length(anchors_json) <= 262144)
        );
        CREATE INDEX IF NOT EXISTS idx_wcs_card_url
            ON web_card_sources (web_card_id, url);

        CREATE TABLE IF NOT EXISTS note_ocr_index (
            note_id    INTEGER NOT NULL,
            card_id    INTEGER NOT NULL,
            image_name TEXT    NOT NULL DEFAULT '',
            text       TEXT    NOT NULL DEFAULT '',
            PRIMARY KEY (note_id, card_id, image_name)
        );
        CREATE INDEX IF NOT EXISTS idx_noi_note_card
            ON note_ocr_index (note_id, card_id);

        CREATE TABLE IF NOT EXISTS pdf_text_index (
            card_id INTEGER NOT NULL,
            page    INTEGER NOT NULL,
            text    TEXT    NOT NULL DEFAULT '',
            PRIMARY KEY (card_id, page)
        );
        CREATE INDEX IF NOT EXISTS idx_pti_card_page
            ON pdf_text_index (card_id, page);

        CREATE TABLE IF NOT EXISTS epub_text_index (
            card_id       INTEGER NOT NULL,
            section_index INTEGER NOT NULL,
            title         TEXT    NOT NULL DEFAULT '',
            text          TEXT    NOT NULL DEFAULT '',
            PRIMARY KEY (card_id, section_index)
        );
        CREATE INDEX IF NOT EXISTS idx_eti_card_section
            ON epub_text_index (card_id, section_index);

        CREATE TABLE IF NOT EXISTS document_index_state (
            kind             TEXT    NOT NULL,
            card_id          INTEGER NOT NULL,
            source_mtime_ns  INTEGER NOT NULL DEFAULT 0,
            source_size      INTEGER NOT NULL DEFAULT 0,
            status           TEXT    NOT NULL DEFAULT '',
            indexed_at       INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (kind, card_id)
        );

        CREATE TABLE IF NOT EXISTS topic_schedule (
            card_id          INTEGER PRIMARY KEY,
            a_factor         REAL    NOT NULL DEFAULT 3.5,
            interval         INTEGER NOT NULL DEFAULT 1,
            precise_interval REAL    NOT NULL DEFAULT 1.0
        );

        CREATE TABLE IF NOT EXISTS topic_review_history (
            id                        INTEGER PRIMARY KEY AUTOINCREMENT,
            card_id                   INTEGER NOT NULL,
            choice                    TEXT    NOT NULL DEFAULT 'same',
            anki_revlog_id             INTEGER NOT NULL DEFAULT 0,
            anki_ease                 INTEGER NOT NULL DEFAULT 3,
            previous_schedule_exists  INTEGER NOT NULL DEFAULT 0,
            previous_a_factor         REAL    NOT NULL DEFAULT 3.5,
            new_a_factor              REAL    NOT NULL DEFAULT 3.5,
            previous_precise_interval REAL    NOT NULL DEFAULT 1.0,
            previous_interval         INTEGER NOT NULL DEFAULT 1,
            requested_precise_interval REAL   NOT NULL DEFAULT 1.0,
            new_precise_interval      REAL    NOT NULL DEFAULT 1.0,
            requested_interval        INTEGER NOT NULL DEFAULT 1,
            scheduled_interval        INTEGER NOT NULL DEFAULT 1,
            custom_schedule_mode      TEXT    NOT NULL DEFAULT '',
            custom_schedule_rule_json TEXT    NOT NULL DEFAULT '',
            consumed_one_time         INTEGER NOT NULL DEFAULT 0,
            reviewed_at               INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_topic_review_history_card_time
            ON topic_review_history (card_id, reviewed_at DESC, id DESC);

        CREATE TABLE IF NOT EXISTS topic_postpones (
            card_id  INTEGER PRIMARY KEY,
            until_ts INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_topic_postpones_until
            ON topic_postpones (until_ts);

        CREATE TABLE IF NOT EXISTS item_postpones (
            card_id  INTEGER PRIMARY KEY,
            until_ts INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_item_postpones_until
            ON item_postpones (until_ts);

        CREATE TABLE IF NOT EXISTS custom_schedule_rules (
            card_id        INTEGER PRIMARY KEY,
            enabled        INTEGER NOT NULL DEFAULT 1,
            mode           TEXT    NOT NULL DEFAULT 'minimum_cadence',
            interval_value INTEGER NOT NULL DEFAULT 2,
            interval_unit  TEXT    NOT NULL DEFAULT 'days',
            preset_label   TEXT    NOT NULL DEFAULT '',
            created_at     INTEGER NOT NULL DEFAULT 0,
            updated_at     INTEGER NOT NULL DEFAULT 0,
            revision       INTEGER NOT NULL DEFAULT 1
        );
        CREATE INDEX IF NOT EXISTS idx_csr_enabled_mode
            ON custom_schedule_rules (enabled, mode, interval_unit, interval_value);

        CREATE TABLE IF NOT EXISTS custom_schedule_rule_versions (
            card_id       INTEGER PRIMARY KEY,
            last_revision INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS custom_schedule_review_history (
            id                        INTEGER PRIMARY KEY AUTOINCREMENT,
            card_id                   INTEGER NOT NULL,
            anki_revlog_id             INTEGER NOT NULL,
            scheduled_interval        INTEGER NOT NULL DEFAULT 1,
            custom_schedule_mode      TEXT    NOT NULL DEFAULT '',
            custom_schedule_rule_json TEXT    NOT NULL DEFAULT '',
            consumed_one_time         INTEGER NOT NULL DEFAULT 0,
            reviewed_at               INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_custom_schedule_review_card_time
            ON custom_schedule_review_history (card_id, reviewed_at, id);

        CREATE TABLE IF NOT EXISTS knowledge_tree_nodes (
            card_id        INTEGER PRIMARY KEY,
            parent_card_id INTEGER,
            node_kind      TEXT    NOT NULL DEFAULT 'topic',
            sort_order     INTEGER NOT NULL DEFAULT 0,
            created_at     INTEGER NOT NULL DEFAULT 0,
            updated_at     INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_ktn_parent_order
            ON knowledge_tree_nodes (parent_card_id, sort_order, card_id);

        CREATE TABLE IF NOT EXISTS knowledge_tree_postpone_presets (
            name               TEXT    PRIMARY KEY,
            branch_root_card_id INTEGER,
            config_json        TEXT    NOT NULL DEFAULT '{}',
            is_default         INTEGER NOT NULL DEFAULT 0,
            created_at         INTEGER NOT NULL DEFAULT 0,
            updated_at         INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_ktpp_branch
            ON knowledge_tree_postpone_presets (branch_root_card_id, name);
    """)
    _ensure_column(
        conn,
        "pdf_progress",
        "scroll_ratio",
        "REAL NOT NULL DEFAULT 0.0",
    )
    _ensure_column(
        conn,
        "pdf_progress",
        "read_page",
        "INTEGER NOT NULL DEFAULT 0",
    )
    _ensure_column(
        conn,
        "pdf_progress",
        "read_anchor_json",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "epub_progress",
        "read_section_index",
        "INTEGER NOT NULL DEFAULT 0",
    )
    _ensure_column(
        conn,
        "epub_progress",
        "font_scale",
        "REAL NOT NULL DEFAULT 1.0",
    )
    _ensure_column(
        conn,
        "epub_progress",
        "read_anchor_json",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "web_progress",
        "scroll_ratio",
        "REAL NOT NULL DEFAULT 0.0",
    )
    _ensure_column(
        conn,
        "web_progress",
        "bookmark_url",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "web_progress",
        "bookmark_payload",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "web_progress",
        "media_url",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "web_progress",
        "media_title",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "web_progress",
        "media_seconds",
        "REAL NOT NULL DEFAULT 0.0",
    )
    _ensure_column(
        conn,
        "web_progress",
        "media_updated_at",
        "INTEGER NOT NULL DEFAULT 0",
    )
    _ensure_column(
        conn,
        "reader_bookmarks",
        "comment_text",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "topic_schedule",
        "precise_interval",
        "REAL NOT NULL DEFAULT 1.0",
    )
    _ensure_column(
        conn,
        "topic_review_history",
        "anki_revlog_id",
        "INTEGER NOT NULL DEFAULT 0",
    )
    _ensure_column(
        conn,
        "topic_review_history",
        "previous_schedule_exists",
        "INTEGER NOT NULL DEFAULT 0",
    )
    _ensure_column(
        conn,
        "topic_review_history",
        "previous_interval",
        "INTEGER NOT NULL DEFAULT 0",
    )
    _ensure_column(
        conn,
        "topic_review_history",
        "requested_precise_interval",
        "REAL NOT NULL DEFAULT 1.0",
    )
    _ensure_column(
        conn,
        "topic_review_history",
        "requested_interval",
        "INTEGER NOT NULL DEFAULT 1",
    )
    _ensure_column(
        conn,
        "topic_review_history",
        "custom_schedule_mode",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "topic_review_history",
        "custom_schedule_rule_json",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "topic_review_history",
        "consumed_one_time",
        "INTEGER NOT NULL DEFAULT 0",
    )
    _ensure_column(
        conn,
        "custom_schedule_rules",
        "revision",
        "INTEGER NOT NULL DEFAULT 0",
    )
    _backfill_custom_schedule_rule_versions(conn)
    _ensure_column(
        conn,
        "writing_progress",
        "preview_visible",
        "INTEGER NOT NULL DEFAULT 1",
    )
    _ensure_column(
        conn,
        "pdf_highlights",
        "note",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "epub_highlights",
        "note",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "pdf_card_sources",
        "pdf_filename",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "pdf_card_sources",
        "highlight_id",
        "TEXT NOT NULL DEFAULT ''",
    )
    _ensure_column(
        conn,
        "browser_tag_colors",
        "custom_color",
        "TEXT NOT NULL DEFAULT ''",
    )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_pcs_card_highlight_unique "
        "ON pdf_card_sources (pdf_card_id, highlight_id) "
        "WHERE highlight_id != ''"
    )


def _ensure_column(
    conn: sqlite3.Connection,
    table_name: str,
    column_name: str,
    column_sql: str,
) -> None:
    try:
        columns = {
            str(row[1])
            for row in conn.execute(f"PRAGMA table_info({table_name})").fetchall()
        }
    except Exception:
        columns = set()
    if column_name in columns:
        return
    conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_sql}")


# ── Browser media refs ────────────────────────────────────────────────────────


# Custom schedule rule revision ledger.
def _record_custom_schedule_rule_revision_on_connection(
    conn: sqlite3.Connection,
    card_id: int,
    revision: int,
) -> None:
    normalized_revision = max(0, int(revision or 0))
    conn.execute(
        "INSERT INTO custom_schedule_rule_versions (card_id, last_revision) "
        "VALUES (?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "last_revision = MAX(custom_schedule_rule_versions.last_revision, excluded.last_revision)",
        (int(card_id), normalized_revision),
    )


def _backfill_custom_schedule_rule_versions(conn: sqlite3.Connection) -> None:
    """Seed the durable revision ledger from active rules and answer history."""
    revisions: dict[int, int] = {}

    for card_id, revision in conn.execute(
        "SELECT card_id, revision FROM custom_schedule_rules"
    ).fetchall():
        normalized_card_id = int(card_id)
        revisions[normalized_card_id] = max(
            revisions.get(normalized_card_id, 0),
            max(0, int(revision or 0)),
        )

    for table_name in ("topic_review_history", "custom_schedule_review_history"):
        rows = conn.execute(
            f"SELECT card_id, custom_schedule_rule_json FROM {table_name} "
            "WHERE consumed_one_time != 0 AND custom_schedule_rule_json != ''"
        ).fetchall()
        for card_id, rule_json in rows:
            try:
                rule = json.loads(str(rule_json or "{}"))
                revision = max(0, int(rule.get("revision") or 0))
            except Exception:
                continue
            normalized_card_id = int(card_id)
            revisions[normalized_card_id] = max(
                revisions.get(normalized_card_id, 0),
                revision,
            )

    for card_id, revision in revisions.items():
        _record_custom_schedule_rule_revision_on_connection(
            conn,
            card_id,
            revision,
        )


# Browser media refs.
_PDF_LIMIT_MODES = {"warning", "soft_lock", "hard_stop"}


def _default_pdf_daily_limit_config() -> dict:
    return {
        "daily_page_limit": 0,
        "enforcement_mode": "warning",
        "updated_at": 0,
    }


def _normalize_pdf_daily_limit(value) -> int:
    try:
        limit = int(value or 0)
    except Exception:
        limit = 0
    return max(0, limit)


def _normalize_pdf_limit_mode(value) -> str:
    mode = str(value or "warning").strip().lower()
    if mode not in _PDF_LIMIT_MODES:
        return "warning"
    return mode


def _default_pdf_daily_limit_usage(logical_date: str = "") -> dict:
    return {
        "logical_date": str(logical_date or "").strip(),
        "baseline_page": 0,
        "highest_page": 0,
        "override_enabled": False,
        "updated_at": 0,
    }


def _default_pdf_due_review_prompt_config() -> dict:
    return {
        "enabled": True,
        "updated_at": 0,
    }


def _default_epub_daily_limit_config() -> dict:
    return {
        "daily_section_limit": 0,
        "enforcement_mode": "warning",
        "updated_at": 0,
    }


def _default_epub_daily_limit_usage(logical_date: str) -> dict:
    return {
        "logical_date": str(logical_date or "").strip(),
        "baseline_section": 0,
        "highest_section": 0,
        "override_enabled": False,
        "updated_at": 0,
    }


def _default_epub_due_review_prompt_config() -> dict:
    return {
        "enabled": True,
        "updated_at": 0,
    }


def _default_writing_progress() -> dict:
    return {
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


def _default_writing_word_stats() -> dict:
    return {
        "current_word_count": 0,
        "daily_logical_date": "",
        "daily_baseline_words": 0,
        "updated_at": 0,
    }


def _normalize_pdf_daily_limit_page(value) -> int:
    try:
        page = int(value or 0)
    except Exception:
        page = 0
    return max(0, page)


def _normalize_epub_daily_limit_section(value) -> int:
    try:
        section = int(value or 0)
    except Exception:
        section = 0
    return max(0, section)


def _normalize_pdf_daily_limit_logical_date(value) -> str:
    return str(value or "").strip()[:32]


def _normalize_writing_progress_cursor_position(value) -> int:
    try:
        position = int(value or 0)
    except Exception:
        position = 0
    return max(0, position)


def _normalize_writing_progress_scroll_ratio(value) -> float:
    try:
        ratio = float(value or 0.0)
    except Exception:
        ratio = 0.0
    return max(0.0, min(ratio, 1.0))


def _normalize_writing_progress_font_scale(value) -> float:
    try:
        scale = float(value or 1.0)
    except Exception:
        scale = 1.0
    return max(0.7, min(scale, 2.4))


def _normalize_writing_progress_bookmark_block(value) -> int:
    try:
        block = int(value)
    except Exception:
        block = -1
    return max(-1, block)


def _normalize_writing_word_count(value) -> int:
    try:
        count = int(value or 0)
    except Exception:
        count = 0
    return max(0, count)


def _normalize_writing_logical_date(value) -> str:
    return str(value or "").strip()[:32]


def get_writing_progress(addon_dir: str, profile: str, card_id: int) -> dict:
    row = get_connection(addon_dir, profile).execute(
        "SELECT cursor_position, scroll_ratio, font_scale, wrap_enabled, focus_mode, "
        "preview_visible, highlight_current_line, bookmark_block_number, updated_at "
        "FROM writing_progress WHERE card_id = ?",
        (int(card_id),),
    ).fetchone()
    if not row:
        return _default_writing_progress()
    return {
        "cursor_position": _normalize_writing_progress_cursor_position(row[0]),
        "scroll_ratio": _normalize_writing_progress_scroll_ratio(row[1]),
        "font_scale": _normalize_writing_progress_font_scale(row[2]),
        "wrap_enabled": bool(row[3]),
        "focus_mode": bool(row[4]),
        "preview_visible": bool(row[5]),
        "highlight_current_line": bool(row[6]),
        "bookmark_block_number": _normalize_writing_progress_bookmark_block(row[7]),
        "updated_at": _normalize_browser_media_ref_updated_at(row[8]),
    }


def set_writing_progress(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    cursor_position: int,
    scroll_ratio: float,
    font_scale: float,
    wrap_enabled: bool,
    focus_mode: bool,
    preview_visible: bool,
    highlight_current_line: bool,
    bookmark_block_number: int,
) -> dict:
    payload = {
        "cursor_position": _normalize_writing_progress_cursor_position(cursor_position),
        "scroll_ratio": _normalize_writing_progress_scroll_ratio(scroll_ratio),
        "font_scale": _normalize_writing_progress_font_scale(font_scale),
        "wrap_enabled": bool(wrap_enabled),
        "focus_mode": bool(focus_mode),
        "preview_visible": bool(preview_visible),
        "highlight_current_line": bool(highlight_current_line),
        "bookmark_block_number": _normalize_writing_progress_bookmark_block(bookmark_block_number),
        "updated_at": int(time.time()),
    }
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO writing_progress "
        "(card_id, cursor_position, scroll_ratio, font_scale, wrap_enabled, focus_mode, "
        "preview_visible, highlight_current_line, bookmark_block_number, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "cursor_position = excluded.cursor_position, "
        "scroll_ratio = excluded.scroll_ratio, "
        "font_scale = excluded.font_scale, "
        "wrap_enabled = excluded.wrap_enabled, "
        "focus_mode = excluded.focus_mode, "
        "preview_visible = excluded.preview_visible, "
        "highlight_current_line = excluded.highlight_current_line, "
        "bookmark_block_number = excluded.bookmark_block_number, "
        "updated_at = excluded.updated_at",
        (
            int(card_id),
            payload["cursor_position"],
            payload["scroll_ratio"],
            payload["font_scale"],
            1 if payload["wrap_enabled"] else 0,
            1 if payload["focus_mode"] else 0,
            1 if payload["preview_visible"] else 0,
            1 if payload["highlight_current_line"] else 0,
            payload["bookmark_block_number"],
            payload["updated_at"],
        ),
    )
    conn.commit()
    return payload


def get_writing_word_stats(addon_dir: str, profile: str, card_id: int) -> dict:
    row = get_connection(addon_dir, profile).execute(
        "SELECT current_word_count, daily_logical_date, daily_baseline_words, updated_at "
        "FROM writing_word_stats WHERE card_id = ?",
        (int(card_id),),
    ).fetchone()
    if not row:
        return _default_writing_word_stats()
    return {
        "current_word_count": _normalize_writing_word_count(row[0]),
        "daily_logical_date": _normalize_writing_logical_date(row[1]),
        "daily_baseline_words": _normalize_writing_word_count(row[2]),
        "updated_at": _normalize_browser_media_ref_updated_at(row[3]),
    }


def set_writing_word_stats(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    current_word_count: int,
    daily_logical_date: str,
    daily_baseline_words: int,
) -> dict:
    payload = {
        "current_word_count": _normalize_writing_word_count(current_word_count),
        "daily_logical_date": _normalize_writing_logical_date(daily_logical_date),
        "daily_baseline_words": _normalize_writing_word_count(daily_baseline_words),
        "updated_at": int(time.time()),
    }
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO writing_word_stats "
        "(card_id, current_word_count, daily_logical_date, daily_baseline_words, updated_at) "
        "VALUES (?, ?, ?, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "current_word_count = excluded.current_word_count, "
        "daily_logical_date = excluded.daily_logical_date, "
        "daily_baseline_words = excluded.daily_baseline_words, "
        "updated_at = excluded.updated_at",
        (
            int(card_id),
            payload["current_word_count"],
            payload["daily_logical_date"],
            payload["daily_baseline_words"],
            payload["updated_at"],
        ),
    )
    conn.commit()
    return payload


def get_pdf_daily_limit_config(addon_dir: str, profile: str, card_id: int) -> dict:
    row = get_connection(addon_dir, profile).execute(
        "SELECT daily_page_limit, enforcement_mode, updated_at "
        "FROM pdf_daily_limits WHERE card_id = ?",
        (int(card_id),),
    ).fetchone()
    if not row:
        return _default_pdf_daily_limit_config()
    return {
        "daily_page_limit": _normalize_pdf_daily_limit(row[0]),
        "enforcement_mode": _normalize_pdf_limit_mode(row[1]),
        "updated_at": _normalize_browser_media_ref_updated_at(row[2]),
    }


def set_pdf_daily_limit_config(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    daily_page_limit: int,
    enforcement_mode: str = "warning",
    updated_at: int | None = None,
) -> None:
    cid = int(card_id)
    limit = _normalize_pdf_daily_limit(daily_page_limit)
    mode = _normalize_pdf_limit_mode(enforcement_mode)
    ts = _normalize_browser_media_ref_updated_at(
        int(time.time()) if updated_at is None else updated_at
    )
    conn = get_connection(addon_dir, profile)
    if limit <= 0:
        conn.execute("DELETE FROM pdf_daily_limits WHERE card_id = ?", (cid,))
        conn.commit()
        return
    conn.execute(
        "INSERT INTO pdf_daily_limits (card_id, daily_page_limit, enforcement_mode, updated_at) "
        "VALUES (?, ?, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "daily_page_limit = excluded.daily_page_limit, "
        "enforcement_mode = excluded.enforcement_mode, "
        "updated_at = excluded.updated_at",
        (cid, limit, mode, ts),
    )
    conn.commit()


def get_pdf_daily_limit_usage(
    addon_dir: str,
    profile: str,
    card_id: int,
    logical_date: str,
) -> dict:
    date_key = _normalize_pdf_daily_limit_logical_date(logical_date)
    row = get_connection(addon_dir, profile).execute(
        "SELECT baseline_page, highest_page, override_enabled, updated_at "
        "FROM pdf_daily_limit_usage WHERE card_id = ? AND logical_date = ?",
        (int(card_id), date_key),
    ).fetchone()
    if not row:
        return _default_pdf_daily_limit_usage(date_key)
    baseline_page = _normalize_pdf_daily_limit_page(row[0])
    highest_page = max(baseline_page, _normalize_pdf_daily_limit_page(row[1]))
    return {
        "logical_date": date_key,
        "baseline_page": baseline_page,
        "highest_page": highest_page,
        "override_enabled": bool(int(row[2] or 0)),
        "updated_at": _normalize_browser_media_ref_updated_at(row[3]),
    }


def set_pdf_daily_limit_usage(
    addon_dir: str,
    profile: str,
    card_id: int,
    logical_date: str,
    *,
    baseline_page: int,
    highest_page: int,
    override_enabled: bool = False,
    updated_at: int | None = None,
) -> None:
    cid = int(card_id)
    date_key = _normalize_pdf_daily_limit_logical_date(logical_date)
    baseline = _normalize_pdf_daily_limit_page(baseline_page)
    highest = max(baseline, _normalize_pdf_daily_limit_page(highest_page))
    ts = _normalize_browser_media_ref_updated_at(
        int(time.time()) if updated_at is None else updated_at
    )
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO pdf_daily_limit_usage "
        "(card_id, logical_date, baseline_page, highest_page, override_enabled, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(card_id, logical_date) DO UPDATE SET "
        "baseline_page = excluded.baseline_page, "
        "highest_page = excluded.highest_page, "
        "override_enabled = excluded.override_enabled, "
        "updated_at = excluded.updated_at",
        (cid, date_key, baseline, highest, 1 if override_enabled else 0, ts),
    )
    conn.commit()


def clear_pdf_daily_limit_usage(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    logical_date: str | None = None,
) -> None:
    cid = int(card_id)
    conn = get_connection(addon_dir, profile)
    if logical_date is None:
        conn.execute("DELETE FROM pdf_daily_limit_usage WHERE card_id = ?", (cid,))
    else:
        conn.execute(
            "DELETE FROM pdf_daily_limit_usage WHERE card_id = ? AND logical_date = ?",
            (cid, _normalize_pdf_daily_limit_logical_date(logical_date)),
        )
    conn.commit()


def get_pdf_due_review_prompt_config(addon_dir: str, profile: str, card_id: int) -> dict:
    row = get_connection(addon_dir, profile).execute(
        "SELECT enabled, updated_at FROM pdf_due_review_prompts WHERE card_id = ?",
        (int(card_id),),
    ).fetchone()
    if not row:
        return _default_pdf_due_review_prompt_config()
    return {
        "enabled": bool(int(row[0] or 0)),
        "updated_at": _normalize_browser_media_ref_updated_at(row[1]),
    }


def set_pdf_due_review_prompt_config(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    enabled: bool,
    updated_at: int | None = None,
) -> None:
    cid = int(card_id)
    ts = _normalize_browser_media_ref_updated_at(
        int(time.time()) if updated_at is None else updated_at
    )
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO pdf_due_review_prompts (card_id, enabled, updated_at) VALUES (?, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "enabled = excluded.enabled, "
        "updated_at = excluded.updated_at",
        (cid, 1 if enabled else 0, ts),
    )
    conn.commit()


def get_epub_daily_limit_config(addon_dir: str, profile: str, card_id: int) -> dict:
    row = get_connection(addon_dir, profile).execute(
        "SELECT daily_section_limit, enforcement_mode, updated_at "
        "FROM epub_daily_limits WHERE card_id = ?",
        (int(card_id),),
    ).fetchone()
    if not row:
        return _default_epub_daily_limit_config()
    return {
        "daily_section_limit": _normalize_epub_daily_limit_section(row[0]),
        "enforcement_mode": _normalize_pdf_limit_mode(row[1]),
        "updated_at": _normalize_browser_media_ref_updated_at(row[2]),
    }


def set_epub_daily_limit_config(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    daily_section_limit: int,
    enforcement_mode: str = "warning",
    updated_at: int | None = None,
) -> None:
    cid = int(card_id)
    limit = _normalize_epub_daily_limit_section(daily_section_limit)
    mode = _normalize_pdf_limit_mode(enforcement_mode)
    ts = _normalize_browser_media_ref_updated_at(
        int(time.time()) if updated_at is None else updated_at
    )
    conn = get_connection(addon_dir, profile)
    if limit <= 0:
        conn.execute("DELETE FROM epub_daily_limits WHERE card_id = ?", (cid,))
        conn.commit()
        return
    conn.execute(
        "INSERT INTO epub_daily_limits (card_id, daily_section_limit, enforcement_mode, updated_at) "
        "VALUES (?, ?, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "daily_section_limit = excluded.daily_section_limit, "
        "enforcement_mode = excluded.enforcement_mode, "
        "updated_at = excluded.updated_at",
        (cid, limit, mode, ts),
    )
    conn.commit()


def get_epub_daily_limit_usage(
    addon_dir: str,
    profile: str,
    card_id: int,
    logical_date: str,
) -> dict:
    date_key = _normalize_pdf_daily_limit_logical_date(logical_date)
    row = get_connection(addon_dir, profile).execute(
        "SELECT baseline_section, highest_section, override_enabled, updated_at "
        "FROM epub_daily_limit_usage WHERE card_id = ? AND logical_date = ?",
        (int(card_id), date_key),
    ).fetchone()
    if not row:
        return _default_epub_daily_limit_usage(date_key)
    baseline_section = _normalize_epub_daily_limit_section(row[0])
    highest_section = max(
        baseline_section,
        _normalize_epub_daily_limit_section(row[1]),
    )
    return {
        "logical_date": date_key,
        "baseline_section": baseline_section,
        "highest_section": highest_section,
        "override_enabled": bool(int(row[2] or 0)),
        "updated_at": _normalize_browser_media_ref_updated_at(row[3]),
    }


def set_epub_daily_limit_usage(
    addon_dir: str,
    profile: str,
    card_id: int,
    logical_date: str,
    *,
    baseline_section: int,
    highest_section: int,
    override_enabled: bool = False,
    updated_at: int | None = None,
) -> None:
    cid = int(card_id)
    date_key = _normalize_pdf_daily_limit_logical_date(logical_date)
    baseline = _normalize_epub_daily_limit_section(baseline_section)
    highest = max(baseline, _normalize_epub_daily_limit_section(highest_section))
    ts = _normalize_browser_media_ref_updated_at(
        int(time.time()) if updated_at is None else updated_at
    )
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO epub_daily_limit_usage "
        "(card_id, logical_date, baseline_section, highest_section, override_enabled, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(card_id, logical_date) DO UPDATE SET "
        "baseline_section = excluded.baseline_section, "
        "highest_section = excluded.highest_section, "
        "override_enabled = excluded.override_enabled, "
        "updated_at = excluded.updated_at",
        (cid, date_key, baseline, highest, 1 if override_enabled else 0, ts),
    )
    conn.commit()


def clear_epub_daily_limit_usage(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    logical_date: str | None = None,
) -> None:
    cid = int(card_id)
    conn = get_connection(addon_dir, profile)
    if logical_date is None:
        conn.execute("DELETE FROM epub_daily_limit_usage WHERE card_id = ?", (cid,))
    else:
        conn.execute(
            "DELETE FROM epub_daily_limit_usage WHERE card_id = ? AND logical_date = ?",
            (cid, _normalize_pdf_daily_limit_logical_date(logical_date)),
        )
    conn.commit()


def get_epub_due_review_prompt_config(addon_dir: str, profile: str, card_id: int) -> dict:
    row = get_connection(addon_dir, profile).execute(
        "SELECT enabled, updated_at FROM epub_due_review_prompts WHERE card_id = ?",
        (int(card_id),),
    ).fetchone()
    if not row:
        return _default_epub_due_review_prompt_config()
    return {
        "enabled": bool(int(row[0] or 0)),
        "updated_at": _normalize_browser_media_ref_updated_at(row[1]),
    }


def set_epub_due_review_prompt_config(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    enabled: bool,
    updated_at: int | None = None,
) -> None:
    cid = int(card_id)
    ts = _normalize_browser_media_ref_updated_at(
        int(time.time()) if updated_at is None else updated_at
    )
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO epub_due_review_prompts (card_id, enabled, updated_at) VALUES (?, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "enabled = excluded.enabled, "
        "updated_at = excluded.updated_at",
        (cid, 1 if enabled else 0, ts),
    )
    conn.commit()


def _default_browser_media_ref() -> dict:
    return {
        "page_url": "",
        "media_url": "",
        "media_title": "",
        "media_seconds": 0.0,
        "updated_at": 0,
    }


def _normalize_browser_media_ref_url(value) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    try:
        parsed = urlparse(raw)
    except Exception:
        return ""
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return raw


def _normalize_browser_media_ref_title(value) -> str:
    return " ".join(str(value or "").split()).strip()[:240]


def _normalize_browser_media_ref_seconds(value) -> float:
    try:
        seconds = float(value or 0.0)
    except Exception:
        seconds = 0.0
    if seconds < 0:
        seconds = 0.0
    return round(seconds, 1)


def _normalize_browser_media_ref_updated_at(value) -> int:
    try:
        ts = int(value or 0)
    except Exception:
        ts = 0
    return max(0, ts)


def _normalize_reviewer_recent_tag(value) -> str:
    return str(value or "").strip()


def _normalize_reviewer_recent_tag_key(value) -> str:
    return _normalize_reviewer_recent_tag(value).lower()


def get_card_browser_media_ref(addon_dir: str, profile: str, card_id: int) -> dict:
    row = get_connection(addon_dir, profile).execute(
        "SELECT page_url, media_url, media_title, media_seconds, updated_at "
        "FROM browser_media_refs WHERE card_id = ?",
        (int(card_id),),
    ).fetchone()
    if not row:
        return _default_browser_media_ref()
    return {
        "page_url": _normalize_browser_media_ref_url(row[0]),
        "media_url": _normalize_browser_media_ref_url(row[1]),
        "media_title": _normalize_browser_media_ref_title(row[2]),
        "media_seconds": _normalize_browser_media_ref_seconds(row[3]),
        "updated_at": _normalize_browser_media_ref_updated_at(row[4]),
    }


def set_card_browser_media_ref(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    page_url: str,
    media_seconds: float,
    media_url: str = "",
    media_title: str = "",
    updated_at: int | None = None,
) -> None:
    cid = int(card_id)
    if updated_at is None:
        updated_at = int(time.time())
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO browser_media_refs "
        "(card_id, page_url, media_url, media_title, media_seconds, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "page_url = excluded.page_url, "
        "media_url = excluded.media_url, "
        "media_title = excluded.media_title, "
        "media_seconds = excluded.media_seconds, "
        "updated_at = excluded.updated_at",
        (
            cid,
            _normalize_browser_media_ref_url(page_url),
            _normalize_browser_media_ref_url(media_url),
            _normalize_browser_media_ref_title(media_title),
            _normalize_browser_media_ref_seconds(media_seconds),
            _normalize_browser_media_ref_updated_at(updated_at),
        ),
    )
    conn.commit()


def get_recent_reviewer_tags(
    addon_dir: str,
    profile: str,
    *,
    limit: int = 10,
) -> list[str]:
    try:
        max_rows = max(1, int(limit or 10))
    except Exception:
        max_rows = 10
    rows = get_connection(addon_dir, profile).execute(
        "SELECT display_tag FROM reviewer_recent_tags "
        "ORDER BY used_at DESC, normalized_tag ASC "
        "LIMIT ?",
        (max_rows,),
    ).fetchall()
    tags: list[str] = []
    seen: set[str] = set()
    for row in rows:
        tag = _normalize_reviewer_recent_tag(row[0] if row else "")
        key = tag.lower()
        if not tag or key in seen:
            continue
        seen.add(key)
        tags.append(tag)
    return tags


def touch_recent_reviewer_tags(
    addon_dir: str,
    profile: str,
    tags: list[str] | tuple[str, ...] | set[str] | str,
    *,
    limit: int = 10,
    used_at: int | None = None,
) -> None:
    if isinstance(tags, str):
        raw_tags = tags.replace("\n", " ").split()
    elif isinstance(tags, (list, tuple, set)):
        raw_tags = list(tags)
    else:
        raw_tags = []
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in raw_tags:
        tag = _normalize_reviewer_recent_tag(item)
        key = tag.lower()
        if not tag or key in seen:
            continue
        seen.add(key)
        cleaned.append(tag)
    if not cleaned:
        return

    try:
        max_rows = max(1, int(limit or 10))
    except Exception:
        max_rows = 10
    base_ts = _normalize_browser_media_ref_updated_at(
        int(time.time()) if used_at is None else used_at
    )
    conn = get_connection(addon_dir, profile)
    # Keep successive batches ordered even when they share the same wall-clock second.
    with conn:
        conn.executemany(
            "INSERT INTO reviewer_recent_tags (normalized_tag, display_tag, used_at) "
            "VALUES (?, ?, MAX(?, COALESCE((SELECT MAX(used_at) + 1 FROM reviewer_recent_tags), 1))) "
            "ON CONFLICT(normalized_tag) DO UPDATE SET "
            "display_tag = excluded.display_tag, "
            "used_at = excluded.used_at",
            [(_normalize_reviewer_recent_tag_key(tag), tag, base_ts) for tag in cleaned[-max_rows:]],
        )
        conn.execute(
            "DELETE FROM reviewer_recent_tags "
            "WHERE normalized_tag NOT IN ("
            "  SELECT normalized_tag FROM reviewer_recent_tags "
            "  ORDER BY used_at DESC, normalized_tag ASC LIMIT ?"
            ")",
            (max_rows,),
        )


def _normalize_browser_recent_tag_group(tags) -> list[str]:
    if isinstance(tags, str):
        raw_tags = (
            tags.replace("\n", " ")
            .replace(",", " ")
            .replace(";", " ")
            .split()
        )
    elif isinstance(tags, (list, tuple, set)):
        raw_tags = list(tags)
    else:
        raw_tags = []
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in raw_tags:
        tag = str(item or "").strip().lstrip("#")
        key = tag.casefold()
        if not tag or key in seen:
            continue
        seen.add(key)
        cleaned.append(tag)
    return cleaned


def _browser_recent_tag_group_key(tags: list[str]) -> str:
    return "\x1f".join(sorted(tag.casefold() for tag in tags))


def get_recent_browser_tag_groups(
    addon_dir: str,
    profile: str,
    *,
    limit: int = 9,
) -> list[list[str]]:
    try:
        max_rows = max(1, int(limit or 9))
    except Exception:
        max_rows = 9
    rows = get_connection(addon_dir, profile).execute(
        "SELECT display_tags FROM browser_recent_tag_groups "
        "ORDER BY used_at DESC, normalized_tags ASC LIMIT ?",
        (max_rows,),
    ).fetchall()
    groups: list[list[str]] = []
    seen: set[str] = set()
    for row in rows:
        try:
            raw_tags = json.loads(str(row[0] if row else "[]"))
        except Exception:
            raw_tags = []
        tags = _normalize_browser_recent_tag_group(raw_tags)
        key = _browser_recent_tag_group_key(tags)
        if not tags or key in seen:
            continue
        seen.add(key)
        groups.append(tags)
    return groups


def touch_recent_browser_tag_group(
    addon_dir: str,
    profile: str,
    tags,
    *,
    limit: int = 9,
    used_at: int | None = None,
) -> None:
    cleaned = _normalize_browser_recent_tag_group(tags)
    if not cleaned:
        return
    try:
        max_rows = max(1, int(limit or 9))
    except Exception:
        max_rows = 9
    timestamp = _normalize_browser_media_ref_updated_at(
        int(time.time() * 1000) if used_at is None else used_at
    )
    conn = get_connection(addon_dir, profile)
    newest_row = conn.execute(
        "SELECT MAX(used_at) FROM browser_recent_tag_groups"
    ).fetchone()
    if newest_row and newest_row[0] is not None:
        timestamp = max(timestamp, int(newest_row[0]) + 1)
    conn.execute(
        "INSERT INTO browser_recent_tag_groups "
        "(normalized_tags, display_tags, used_at) VALUES (?, ?, ?) "
        "ON CONFLICT(normalized_tags) DO UPDATE SET "
        "display_tags = excluded.display_tags",
        (
            _browser_recent_tag_group_key(cleaned),
            json.dumps(cleaned, ensure_ascii=False),
            timestamp,
        ),
    )
    conn.execute(
        "DELETE FROM browser_recent_tag_groups "
        "WHERE normalized_tags NOT IN ("
        "  SELECT normalized_tags FROM browser_recent_tag_groups "
        "  ORDER BY used_at DESC, normalized_tags ASC LIMIT ?"
        ")",
        (max_rows,),
    )
    conn.commit()


def seed_recent_browser_tag_groups(
    addon_dir: str,
    profile: str,
    tag_groups,
    *,
    limit: int = 9,
    used_at: int | None = None,
) -> None:
    try:
        max_rows = max(1, int(limit or 9))
    except Exception:
        max_rows = 9

    cleaned_groups: list[list[str]] = []
    seen: set[str] = set()
    for raw_group in tag_groups or []:
        tags = _normalize_browser_recent_tag_group(raw_group)
        key = _browser_recent_tag_group_key(tags)
        if not tags or key in seen:
            continue
        seen.add(key)
        cleaned_groups.append(tags)
        if len(cleaned_groups) >= max_rows:
            break
    if not cleaned_groups:
        return

    conn = get_connection(addon_dir, profile)
    oldest_row = conn.execute(
        "SELECT MIN(used_at) FROM browser_recent_tag_groups"
    ).fetchone()
    if oldest_row and oldest_row[0] is not None:
        base_timestamp = max(1, int(oldest_row[0]) - 1)
    else:
        base_timestamp = _normalize_browser_media_ref_updated_at(
            int(time.time() * 1000) if used_at is None else used_at
        )

    for offset, tags in enumerate(cleaned_groups):
        conn.execute(
            "INSERT OR IGNORE INTO browser_recent_tag_groups "
            "(normalized_tags, display_tags, used_at) VALUES (?, ?, ?)",
            (
                _browser_recent_tag_group_key(tags),
                json.dumps(tags, ensure_ascii=False),
                max(1, base_timestamp - offset),
            ),
        )
    conn.execute(
        "DELETE FROM browser_recent_tag_groups "
        "WHERE normalized_tags NOT IN ("
        "  SELECT normalized_tags FROM browser_recent_tag_groups "
        "  ORDER BY used_at DESC, normalized_tags ASC LIMIT ?"
        ")",
        (max_rows,),
    )
    conn.commit()


def _normalize_browser_fixed_tag_groups(raw_groups) -> list[list[str]]:
    if isinstance(raw_groups, str):
        try:
            raw_groups = json.loads(raw_groups)
        except Exception:
            raw_groups = []
    if not isinstance(raw_groups, (list, tuple)):
        raw_groups = []
    groups = [
        _normalize_browser_recent_tag_group(raw_group)
        for raw_group in list(raw_groups)[:9]
    ]
    while len(groups) < 9:
        groups.append([])
    return groups


def get_browser_quick_tag_settings(addon_dir: str, profile: str) -> dict:
    row = get_connection(addon_dir, profile).execute(
        "SELECT use_fixed_sets, fixed_tag_sets_json "
        "FROM browser_quick_tag_settings WHERE id = 1"
    ).fetchone()
    if not row:
        return {"use_fixed_sets": False, "fixed_tag_groups": [[] for _ in range(9)]}
    return {
        "use_fixed_sets": bool(int(row[0] or 0)),
        "fixed_tag_groups": _normalize_browser_fixed_tag_groups(row[1]),
    }


def set_browser_quick_tag_settings(
    addon_dir: str,
    profile: str,
    *,
    use_fixed_sets: bool,
    fixed_tag_groups,
) -> None:
    groups = _normalize_browser_fixed_tag_groups(fixed_tag_groups)
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO browser_quick_tag_settings "
        "(id, use_fixed_sets, fixed_tag_sets_json, updated_at) "
        "VALUES (1, ?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET "
        "use_fixed_sets = excluded.use_fixed_sets, "
        "fixed_tag_sets_json = excluded.fixed_tag_sets_json, "
        "updated_at = excluded.updated_at",
        (
            1 if use_fixed_sets else 0,
            json.dumps(groups, ensure_ascii=False),
            int(time.time() * 1000),
        ),
    )
    conn.commit()


def assign_browser_tag_color_indexes(
    addon_dir: str,
    profile: str,
    tags,
    *,
    palette_size: int,
    reserved_indexes: dict[str, int] | None = None,
) -> dict[str, int]:
    """Assign each tag a persistent color slot unique within the profile."""
    try:
        base_palette_size = max(1, int(palette_size))
    except Exception:
        base_palette_size = 1

    cleaned = _normalize_browser_recent_tag_group(tags)
    if not cleaned:
        return {}

    conn = get_connection(addon_dir, profile)
    rows = conn.execute(
        "SELECT normalized_tag, color_index FROM browser_tag_colors"
    ).fetchall()
    assignments = {
        str(row[0] or "").casefold(): max(0, int(row[1] or 0))
        for row in rows
        if row and str(row[0] or "").strip()
    }
    used_indexes = set(assignments.values())
    assigned_at = int(time.time() * 1000)

    normalized_reserved: dict[str, int] = {}
    for raw_tag, raw_index in (reserved_indexes or {}).items():
        key = str(raw_tag or "").strip().lstrip("#").casefold()
        try:
            color_index = max(0, int(raw_index))
        except Exception:
            continue
        if key and color_index < base_palette_size:
            normalized_reserved[key] = color_index

    cleaned_keys = {tag.casefold() for tag in cleaned}
    for key, target_index in normalized_reserved.items():
        if key not in cleaned_keys:
            continue
        current_index = assignments.get(key)
        if current_index == target_index:
            continue

        occupant = next(
            (
                other_key
                for other_key, other_index in assignments.items()
                if other_index == target_index and other_key != key
            ),
            None,
        )
        if occupant is not None:
            temporary_index = -1
            while temporary_index in used_indexes:
                temporary_index -= 1
            conn.execute(
                "UPDATE browser_tag_colors SET color_index = ? WHERE normalized_tag = ?",
                (temporary_index, occupant),
            )
            assignments[occupant] = temporary_index
            used_indexes.discard(target_index)
            used_indexes.add(temporary_index)

        if current_index is not None:
            conn.execute(
                "UPDATE browser_tag_colors SET color_index = ? WHERE normalized_tag = ?",
                (target_index, key),
            )
            assignments[key] = target_index
            used_indexes.discard(current_index)
            used_indexes.add(target_index)
        else:
            display_tag = next(
                tag for tag in cleaned if tag.casefold() == key
            )
            conn.execute(
                "INSERT INTO browser_tag_colors "
                "(normalized_tag, display_tag, color_index, assigned_at) "
                "VALUES (?, ?, ?, ?)",
                (key, display_tag, target_index, assigned_at),
            )
            assignments[key] = target_index
            used_indexes.add(target_index)

        if occupant is not None:
            replacement_index = 0
            reserved_values = set(normalized_reserved.values())
            while replacement_index in used_indexes or replacement_index in reserved_values:
                replacement_index += 1
            conn.execute(
                "UPDATE browser_tag_colors SET color_index = ? WHERE normalized_tag = ?",
                (replacement_index, occupant),
            )
            used_indexes.discard(assignments[occupant])
            assignments[occupant] = replacement_index
            used_indexes.add(replacement_index)

    for tag in cleaned:
        key = tag.casefold()
        if key in assignments:
            conn.execute(
                "UPDATE browser_tag_colors SET display_tag = ? WHERE normalized_tag = ?",
                (tag, key),
            )
            continue

        color_index = 0
        while color_index in used_indexes:
            color_index += 1
        # The first palette-sized block contains the most distinct major colors.
        # Higher indexes remain unique and are rendered by the frontend fallback.
        if color_index >= base_palette_size:
            color_index = max(base_palette_size, color_index)
            while color_index in used_indexes:
                color_index += 1
        conn.execute(
            "INSERT INTO browser_tag_colors "
            "(normalized_tag, display_tag, color_index, assigned_at) "
            "VALUES (?, ?, ?, ?)",
            (key, tag, color_index, assigned_at),
        )
        assignments[key] = color_index
        used_indexes.add(color_index)

    conn.commit()
    return {tag.casefold(): assignments[tag.casefold()] for tag in cleaned}


def get_browser_tag_custom_colors(
    addon_dir: str,
    profile: str,
    tags=None,
) -> dict[str, str]:
    cleaned = _normalize_browser_recent_tag_group(tags) if tags is not None else []
    conn = get_connection(addon_dir, profile)
    if cleaned:
        keys = [tag.casefold() for tag in cleaned]
        placeholders = ",".join("?" for _ in keys)
        rows = conn.execute(
            "SELECT normalized_tag, custom_color FROM browser_tag_colors "
            f"WHERE normalized_tag IN ({placeholders})",
            keys,
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT normalized_tag, custom_color FROM browser_tag_colors"
        ).fetchall()
    return {
        str(row[0] or "").casefold(): str(row[1] or "").upper()
        for row in rows
        if row and re.fullmatch(r"#[0-9A-Fa-f]{6}", str(row[1] or ""))
    }


def get_browser_tag_color_indexes(
    addon_dir: str,
    profile: str,
) -> dict[str, int]:
    rows = get_connection(addon_dir, profile).execute(
        "SELECT normalized_tag, color_index FROM browser_tag_colors"
    ).fetchall()
    return {
        str(row[0] or "").casefold(): max(0, int(row[1] or 0))
        for row in rows
        if row and str(row[0] or "").strip()
    }


def set_browser_tag_custom_color(
    addon_dir: str,
    profile: str,
    tag: str,
    color: str,
) -> None:
    key = str(tag or "").strip().lstrip("#").casefold()
    normalized_color = str(color or "").strip().upper()
    if not key:
        return
    if normalized_color and not re.fullmatch(r"#[0-9A-F]{6}", normalized_color):
        raise ValueError("Tag color must use #RRGGBB format.")
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "UPDATE browser_tag_colors SET custom_color = ? WHERE normalized_tag = ?",
        (normalized_color, key),
    )
    conn.commit()


# ── Export helpers (called by the export function in __init__.py) ─────────────


def export_priorities_json(addon_dir: str, profile: str, *, connection=None) -> str:
    conn = connection or get_connection(addon_dir, profile)
    rows = (
        conn.execute("SELECT card_id, priority FROM priorities ORDER BY card_id")
        .fetchall()
    )
    return json.dumps({str(r[0]): r[1] for r in rows}, indent=2)


def export_pdf_progress_json(addon_dir: str, profile: str, *, connection=None) -> str:
    conn = connection or get_connection(addon_dir, profile)
    rows = (
        conn.execute(
            "SELECT card_id, page, zoom, scroll_ratio, read_page, read_anchor_json, appearance_mode "
            "FROM pdf_progress ORDER BY card_id"
        )
        .fetchall()
    )
    result = {}
    for card_id, page, zoom, scroll_ratio, read_page, read_anchor_json, appearance_mode in rows:
        item = {
            "page": page,
            "zoom": zoom,
            "scroll_ratio": max(0.0, min(float(scroll_ratio or 0.0), 1.0)),
            "read_page": read_page,
        }
        if str(read_anchor_json or "").strip():
            try:
                item["read_anchor"] = json.loads(read_anchor_json)
            except Exception:
                item["read_anchor"] = {}
        if str(appearance_mode or "") in {"original", "dark", "night"}:
            item["appearance_mode"] = str(appearance_mode)
        result[str(card_id)] = item
    return json.dumps(result, indent=2)


def export_highlights_json(addon_dir: str, profile: str, *, connection=None) -> str:
    conn = connection or get_connection(addon_dir, profile)
    rows = (
        conn.execute(
            "SELECT card_id, id, page, color, text, note, rects FROM pdf_highlights ORDER BY card_id"
        )
        .fetchall()
    )
    result: dict = {}
    for cid, hl_id, page, color, text, note, rects in rows:
        key = str(cid)
        result.setdefault(key, []).append(
            {
                "id": hl_id,
                "page": page,
                "color": color,
                "text": text,
                "note": note,
                "rects": json.loads(rects),
            }
        )
    return json.dumps(result, indent=2, ensure_ascii=False)


def add_pdf_card_source(
    addon_dir: str,
    profile: str,
    pdf_card_id: int,
    page: int,
    note_id: int,
    excerpt: str = "",
    pdf_filename: str = "",
    highlight_id: str = "",
) -> None:
    """Record that note_id was created while reading pdf_card_id at page."""
    conn = get_connection(addon_dir, profile)
    normalized_highlight_id = str(highlight_id or "").strip()
    if normalized_highlight_id:
        conn.execute(
            "INSERT INTO pdf_card_sources "
            "(pdf_card_id, page, note_id, excerpt, pdf_filename, highlight_id) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (pdf_card_id, highlight_id) WHERE highlight_id != '' "
            "DO UPDATE SET "
            "page = excluded.page, "
            "note_id = excluded.note_id, "
            "excerpt = excluded.excerpt, "
            "pdf_filename = CASE "
            "WHEN excluded.pdf_filename != '' THEN excluded.pdf_filename "
            "ELSE pdf_card_sources.pdf_filename END",
            (
                int(pdf_card_id),
                int(page),
                int(note_id),
                excerpt,
                str(pdf_filename or "").strip(),
                normalized_highlight_id,
            ),
        )
    else:
        conn.execute(
            "INSERT INTO pdf_card_sources "
            "(pdf_card_id, page, note_id, excerpt, pdf_filename, highlight_id) "
            "VALUES (?, ?, ?, ?, ?, '')",
            (
                int(pdf_card_id),
                int(page),
                int(note_id),
                excerpt,
                str(pdf_filename or "").strip(),
            ),
        )
    conn.commit()


def get_pdf_card_sources(addon_dir: str, profile: str, pdf_card_id: int, page: int) -> list:
    """Return list of {note_id, excerpt} for cards created on this PDF page."""
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT note_id, excerpt, highlight_id FROM pdf_card_sources "
            "WHERE pdf_card_id = ? AND page = ? ORDER BY id",
            (pdf_card_id, page),
        )
        .fetchall()
    )
    return [
        {"note_id": r[0], "excerpt": r[1], "highlight_id": str(r[2] or "")}
        for r in rows
    ]


def get_pdf_card_source_for_highlight(
    addon_dir: str,
    profile: str,
    pdf_card_id: int,
    highlight_id: str,
) -> dict | None:
    normalized_highlight_id = str(highlight_id or "").strip()
    if not normalized_highlight_id:
        return None
    row = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT page, note_id, excerpt, pdf_filename, highlight_id "
            "FROM pdf_card_sources "
            "WHERE pdf_card_id = ? AND highlight_id = ? "
            "ORDER BY id DESC LIMIT 1",
            (int(pdf_card_id), normalized_highlight_id),
        )
        .fetchone()
    )
    if not row:
        return None
    return {
        "page": int(row[0]),
        "note_id": int(row[1]),
        "excerpt": str(row[2] or ""),
        "pdf_filename": str(row[3] or ""),
        "highlight_id": str(row[4] or ""),
    }


def get_pdf_card_sources_for_highlights(
    addon_dir: str,
    profile: str,
    pdf_card_id: int,
    highlight_ids: list[str] | tuple[str, ...] | set[str],
) -> dict[str, dict]:
    normalized = [
        str(highlight_id or "").strip()
        for highlight_id in list(highlight_ids or [])
        if str(highlight_id or "").strip()
    ]
    if not normalized:
        return {}
    conn = get_connection(addon_dir, profile)
    rows = []
    for chunk in _iter_sql_chunks(normalized):
        placeholders = ",".join("?" for _ in chunk)
        rows.extend(
            conn.execute(
                "SELECT page, note_id, excerpt, pdf_filename, highlight_id "
                "FROM pdf_card_sources "
                f"WHERE pdf_card_id = ? AND highlight_id IN ({placeholders}) "
                "ORDER BY id",
                (int(pdf_card_id), *chunk),
            ).fetchall()
        )
    result: dict[str, dict] = {}
    for row in rows:
        result[str(row[4] or "")] = {
            "page": int(row[0]),
            "note_id": int(row[1]),
            "excerpt": str(row[2] or ""),
            "pdf_filename": str(row[3] or ""),
            "highlight_id": str(row[4] or ""),
        }
    return result


def count_pdf_card_sources_for_highlight(
    addon_dir: str,
    profile: str,
    pdf_card_id: int,
    highlight_id: str,
) -> int:
    normalized_highlight_id = str(highlight_id or "").strip()
    if not normalized_highlight_id:
        return 0
    row = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT COUNT(*) FROM pdf_card_sources "
            "WHERE pdf_card_id = ? AND highlight_id = ?",
            (int(pdf_card_id), normalized_highlight_id),
        )
        .fetchone()
    )
    return int(row[0] or 0) if row else 0


def delete_pdf_card_sources_for_note_ids(
    addon_dir: str,
    profile: str,
    pdf_card_id: int,
    note_ids: list[int] | set[int] | tuple[int, ...],
) -> int:
    normalized = sorted(
        {
            int(note_id or 0)
            for note_id in (note_ids or [])
            if int(note_id or 0) > 0
        }
    )
    if not normalized:
        return 0

    conn = get_connection(addon_dir, profile)
    deleted = 0
    for chunk in _iter_sql_chunks(normalized):
        placeholders = ",".join("?" for _ in chunk)
        cursor = conn.execute(
            f"DELETE FROM pdf_card_sources WHERE pdf_card_id = ? AND note_id IN ({placeholders})",
            (int(pdf_card_id), *chunk),
        )
        deleted += int(cursor.rowcount or 0)
    conn.commit()
    return deleted


def delete_pdf_card_source_for_highlight(
    addon_dir: str,
    profile: str,
    pdf_card_id: int,
    highlight_id: str,
) -> int:
    normalized_highlight_id = str(highlight_id or "").strip()
    if not normalized_highlight_id:
        return 0
    conn = get_connection(addon_dir, profile)
    cursor = conn.execute(
        "DELETE FROM pdf_card_sources WHERE pdf_card_id = ? AND highlight_id = ?",
        (int(pdf_card_id), normalized_highlight_id),
    )
    conn.commit()
    return int(cursor.rowcount or 0)


def get_pdf_card_sources_up_to_page(
    addon_dir: str,
    profile: str,
    pdf_card_id: int,
    max_page: int,
) -> list[dict]:
    """Return source-note rows for this PDF from page 1 through max_page."""
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT page, note_id, excerpt FROM pdf_card_sources "
            "WHERE pdf_card_id = ? AND page <= ? ORDER BY page, id",
            (int(pdf_card_id), int(max_page)),
        )
        .fetchall()
    )
    return [
        {
            "page": int(row[0]),
            "note_id": int(row[1]),
            "excerpt": row[2],
        }
        for row in rows
    ]


def get_pdf_card_source_filename(
    addon_dir: str,
    profile: str,
    pdf_card_id: int,
    page: int,
) -> str:
    row = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT pdf_filename FROM pdf_card_sources "
            "WHERE pdf_card_id = ? AND page = ? AND pdf_filename != '' "
            "ORDER BY id LIMIT 1",
            (int(pdf_card_id), int(page)),
        )
        .fetchone()
    )
    return str(row[0]).strip() if row and row[0] else ""


def get_pdf_referenced_filenames(addon_dir: str, profile: str) -> list[str]:
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT DISTINCT pdf_filename FROM pdf_card_sources "
            "WHERE pdf_filename != '' ORDER BY pdf_filename"
        )
        .fetchall()
    )
    return [str(row[0]).strip() for row in rows if str(row[0]).strip()]


def get_pdf_page_card_counts(addon_dir: str, profile: str, pdf_card_id: int) -> dict:
    """Return {page: count} for all pages that have at least one card."""
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT page, COUNT(*) FROM pdf_card_sources WHERE pdf_card_id = ? GROUP BY page",
            (pdf_card_id,),
        )
        .fetchall()
    )
    return {r[0]: r[1] for r in rows}


def get_pdf_document_source_note_ids(addon_dir: str, profile: str, pdf_card_id: int) -> list[int]:
    """Return distinct note ids created from this PDF, in creation order."""
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT note_id FROM pdf_card_sources WHERE pdf_card_id = ? ORDER BY id",
            (int(pdf_card_id),),
        )
        .fetchall()
    )
    seen: set[int] = set()
    ordered: list[int] = []
    for row in rows:
        try:
            note_id = int(row[0] or 0)
        except Exception:
            note_id = 0
        if note_id <= 0 or note_id in seen:
            continue
        seen.add(note_id)
        ordered.append(note_id)
    return ordered


def get_pdf_document_source_rows(
    addon_dir: str,
    profile: str,
    pdf_card_id: int,
) -> list[dict]:
    """Return every PDF source-note link with its page and insertion order."""
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT page, note_id FROM pdf_card_sources "
            "WHERE pdf_card_id = ? ORDER BY id",
            (int(pdf_card_id),),
        )
        .fetchall()
    )
    resolved: list[dict] = []
    for row in rows:
        try:
            position = int(row[0])
            note_id = int(row[1])
        except Exception:
            continue
        if position < 0 or note_id <= 0:
            continue
        resolved.append(
            {
                "position": position,
                "note_id": note_id,
                "source_rank": len(resolved),
            }
        )
    return resolved


def add_epub_card_source(
    addon_dir: str, profile: str, epub_card_id: int, section_index: int, note_id: int, excerpt: str = ""
) -> None:
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO epub_card_sources (epub_card_id, section_index, note_id, excerpt) VALUES (?, ?, ?, ?)",
        (epub_card_id, int(section_index), note_id, excerpt),
    )
    conn.commit()


def get_epub_card_sources(addon_dir: str, profile: str, epub_card_id: int, section_index: int) -> list:
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT note_id, excerpt FROM epub_card_sources "
            "WHERE epub_card_id = ? AND section_index = ? ORDER BY id",
            (epub_card_id, int(section_index)),
        )
        .fetchall()
    )
    return [{"note_id": r[0], "excerpt": r[1]} for r in rows]


def get_epub_card_sources_up_to_section(
    addon_dir: str,
    profile: str,
    epub_card_id: int,
    max_section_index: int,
) -> list[dict]:
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT section_index, note_id, excerpt FROM epub_card_sources "
            "WHERE epub_card_id = ? AND section_index <= ? ORDER BY section_index, id",
            (int(epub_card_id), int(max_section_index)),
        )
        .fetchall()
    )
    return [
        {
            "section_index": int(row[0]),
            "note_id": int(row[1]),
            "excerpt": row[2],
        }
        for row in rows
    ]


def get_epub_section_card_counts(
    addon_dir: str, profile: str, epub_card_id: int, *, section_index: int | None = None,
) -> dict:
    section_filter = " AND section_index = ?" if section_index is not None else ""
    params = (epub_card_id, int(section_index)) if section_index is not None else (epub_card_id,)
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT section_index, COUNT(*) FROM epub_card_sources "
            "WHERE epub_card_id = ?" + section_filter + " GROUP BY section_index",
            params,
        )
        .fetchall()
    )
    return {int(r[0]): int(r[1]) for r in rows}


def get_epub_document_source_note_ids(addon_dir: str, profile: str, epub_card_id: int) -> list[int]:
    """Return distinct note ids created from this EPUB, in creation order."""
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT note_id FROM epub_card_sources WHERE epub_card_id = ? ORDER BY id",
            (int(epub_card_id),),
        )
        .fetchall()
    )
    seen: set[int] = set()
    ordered: list[int] = []
    for row in rows:
        try:
            note_id = int(row[0] or 0)
        except Exception:
            note_id = 0
        if note_id <= 0 or note_id in seen:
            continue
        seen.add(note_id)
        ordered.append(note_id)
    return ordered


def get_epub_document_source_rows(
    addon_dir: str,
    profile: str,
    epub_card_id: int,
) -> list[dict]:
    """Return every EPUB source-note link with its section and insertion order."""
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT section_index, note_id FROM epub_card_sources "
            "WHERE epub_card_id = ? ORDER BY id",
            (int(epub_card_id),),
        )
        .fetchall()
    )
    resolved: list[dict] = []
    for row in rows:
        try:
            position = int(row[0])
            note_id = int(row[1])
        except Exception:
            continue
        if position < 0 or note_id <= 0:
            continue
        resolved.append(
            {
                "position": position,
                "note_id": note_id,
                "source_rank": len(resolved),
            }
        )
    return resolved


def add_web_card_source(
    addon_dir: str,
    profile: str,
    web_card_id: int,
    url: str,
    note_id: int,
    excerpt: str = "",
    *,
    anchors: list[dict] | tuple[dict, ...] | None = None,
) -> None:
    """Record that note_id was created while viewing web_card_id at url."""
    conn = get_connection(addon_dir, profile)
    target_card_id = int(web_card_id)
    target_url = str(url or "").strip()
    target_note_id = int(note_id)
    target_excerpt = str(excerpt or "")[:2_000]
    incoming_anchors = normalize_web_extract_anchors(anchors or [])
    with conn:
        existing = conn.execute(
            "SELECT id, anchors_json FROM web_card_sources "
            "WHERE web_card_id = ? AND url = ? AND note_id = ? ORDER BY id LIMIT 1",
            (target_card_id, target_url, target_note_id),
        ).fetchone()
        if existing is None:
            conn.execute(
                "INSERT INTO web_card_sources "
                "(web_card_id, url, note_id, excerpt, anchors_json) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    target_card_id,
                    target_url,
                    target_note_id,
                    target_excerpt,
                    _encode_web_extract_anchors(incoming_anchors),
                ),
            )
        else:
            existing_anchors = _decode_web_extract_anchors(existing[1])
            merged_anchors = merge_latest_web_extract_anchors(
                existing_anchors,
                incoming_anchors,
                limit=MAX_STORED_WEB_EXTRACT_ANCHORS,
            )
            conn.execute(
                "UPDATE web_card_sources SET excerpt = ?, anchors_json = ? WHERE id = ?",
                (
                    target_excerpt,
                    _encode_web_extract_anchors(merged_anchors),
                    int(existing[0]),
                ),
            )


def _encode_web_extract_anchors(anchors: object) -> str:
    """Encode newest anchors within the table's hard JSON character budget."""
    bounded = normalize_web_extract_anchors(anchors)
    while True:
        payload = json.dumps(
            bounded,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        if len(payload) <= MAX_WEB_EXTRACT_ANCHORS_JSON_CHARS or not bounded:
            return payload
        bounded.pop(0)


def _decode_web_extract_anchors(value: object) -> list[dict]:
    try:
        payload = json.loads(str(value or "[]"))
    except (TypeError, ValueError):
        return []
    return normalize_web_extract_anchors(payload)


def get_web_card_sources(addon_dir: str, profile: str, web_card_id: int, url: str) -> list:
    """Return list of {note_id, excerpt} for cards created at this web-card URL."""
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT note_id, excerpt, anchors_json FROM web_card_sources "
            "WHERE web_card_id = ? AND url = ? ORDER BY id",
            (web_card_id, str(url or "").strip()),
        )
        .fetchall()
    )
    return [
        {
            "note_id": r[0],
            "excerpt": r[1],
            "anchors": _decode_web_extract_anchors(r[2]),
        }
        for r in rows
    ]


def get_web_extract_anchors(
    addon_dir: str,
    profile: str,
    web_card_id: int,
    url: str,
    *,
    limit: int = MAX_STORED_WEB_EXTRACT_ANCHORS,
) -> list[dict]:
    """Return unique, validated saved extraction anchors for one exact page."""
    bounded_limit = max(0, min(int(limit), MAX_STORED_WEB_EXTRACT_ANCHORS))
    if bounded_limit == 0:
        return []
    rows = get_connection(addon_dir, profile).execute(
        "SELECT anchors_json FROM web_card_sources "
        "WHERE web_card_id = ? AND url = ? ORDER BY id DESC",
        (int(web_card_id), str(url or "").strip()),
    )
    newest_first: list[dict] = []
    seen: set[str] = set()
    for row in rows:
        for anchor in reversed(_decode_web_extract_anchors(row[0])):
            anchor_id = str(anchor["id"])
            if anchor_id in seen:
                continue
            seen.add(anchor_id)
            newest_first.append(anchor)
            if len(newest_first) >= bounded_limit:
                return list(reversed(newest_first))
    return list(reversed(newest_first))


def export_stats_json(addon_dir: str, profile: str, *, connection=None) -> str:
    try:
        from .statistics import export_stats_data
    except Exception:
        try:
            from statistics import export_stats_data  # type: ignore
        except Exception:
            export_stats_data = None
    if callable(export_stats_data):
        try:
            return json.dumps(
                export_stats_data(addon_dir, profile, connection=connection),
                indent=2,
                ensure_ascii=False,
            )
        except Exception:
            # Preserve the legacy aggregate-only fallback for damaged or
            # partially migrated profiles.
            pass

    try:
        from .statistics import _normalize_stats
    except Exception:
        try:
            from statistics import _normalize_stats  # type: ignore
        except Exception:
            def _normalize_stats(data):
                return data if isinstance(data, dict) else {}

    stats_path = get_stats_path(addon_dir, profile)
    if stats_path.exists():
        try:
            with open(stats_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return json.dumps(_normalize_stats(data), indent=2, ensure_ascii=False)
        except Exception:
            pass

    conn = connection or get_connection(addon_dir, profile)
    rows = (
        conn.execute("SELECT scope, date, data FROM stats")
        .fetchall()
    )
    result: dict = {}
    for scope, date, data in rows:
        try:
            parsed = json.loads(data)
        except Exception:
            parsed = {}
        if scope == "daily":
            result["daily"] = {"date": date, "counts": parsed}
        elif scope == "time":
            result["time"] = parsed if isinstance(parsed, dict) else {}
        else:
            result[scope] = parsed
    return json.dumps(_normalize_stats(result), indent=2, ensure_ascii=False)


def _fold_search_text(text: str) -> str:
    return normalize("NFC", (text or "").casefold())


def normalize_search_text(text: str) -> str:
    return " ".join(_fold_search_text(text).split())


def split_search_terms(text: str, *, min_len: int = 2) -> list[str]:
    return [
        tok
        for tok in _SEARCH_WORD_RE.findall(normalize_search_text(text))
        if len(tok) >= min_len
    ]


def _contains_search_terms(text: str, terms: str) -> bool:
    """Unicode-aware candidate filter for ordinary (non-FTS) search tables."""
    folded = _fold_search_text(text)
    if " " not in terms:
        return terms in folded
    return all(term in folded for term in terms.split())


def _fts_table_available(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (str(table_name),),
    ).fetchone()
    return bool(row)


def _find_consecutive_prefix_match(
    query_terms: tuple[str, ...], text_terms: list[str], *, start_at: int = 0
) -> tuple[int, int] | None:
    if not query_terms or len(query_terms) > len(text_terms):
        return None
    window = len(query_terms)
    first = query_terms[0]
    for start in range(start_at, len(text_terms) - window + 1):
        if not text_terms[start].startswith(first):
            continue
        for idx in range(1, window):
            if not text_terms[start + idx].startswith(query_terms[idx]):
                break
        else:
            return (start, start + window - 1)
    return None


def _find_ordered_prefix_match(
    query_terms: tuple[str, ...], text_terms: list[str]
) -> list[int] | None:
    positions: list[int] = []
    start = 0
    for offset, tok in enumerate(query_terms):
        # Leave one distinct word for each remaining prefix.
        stop = len(text_terms) - len(query_terms) + offset + 1
        for idx in range(start, stop):
            if text_terms[idx].startswith(tok):
                positions.append(idx)
                start = idx + 1
                break
        else:
            return None
    return positions


def _find_unordered_prefix_match(
    query_terms: list[str], text_terms: list[str]
) -> list[int] | None:
    positions: list[int] = []
    used: set[int] = set()
    for tok in query_terms:
        for idx, term in enumerate(text_terms):
            if idx in used:
                continue
            if term.startswith(tok):
                used.add(idx)
                positions.append(idx)
                break
        else:
            return None
    return sorted(positions)


class CompiledSearch(str):
    def __new__(cls, query, *, cancel=None):
        value = super().__new__(cls, str(query or ""))
        value.terms = tuple(tok for tok in _SEARCH_WORD_RE.findall(normalize_search_text(value)) if len(tok) >= 2)
        value.candidate_terms = " ".join(dict.fromkeys(value.terms))
        # For unordered matches, reserve specific words before a broader prefix
        # can consume them (e.g. "car cardinal" in "cardinal careful").
        value.unordered_terms = sorted(value.terms, key=len, reverse=True)
        value.cancel = cancel
        value.started = time.monotonic()
        return value

    @cached_property
    def fts_query(self):
        # FTS5 unicode61 does not expand ß to ss. Search both indexed spellings;
        # only regex word tokens are interpolated into the quoted MATCH syntax.
        folded_query = " AND ".join(f'"{term}"*' for term in self.terms)
        if self.isascii():
            return folded_query
        groups = []
        mapped_terms = []
        for literal in _SEARCH_WORD_RE.findall(normalize("NFC", self)):
            terms = [term for term in _SEARCH_WORD_RE.findall(_fold_search_text(literal)) if len(term) >= 2]
            if not terms:
                continue
            mapped_terms.extend(terms)
            prefix = " AND ".join(f'"{term}"*' for term in terms)
            if len(terms) > 1 or literal.lower() != terms[0]:
                prefix = f'("{literal}"* OR ({prefix}))'
            groups.append(prefix)
        # Some combining marks fold into letters and change word boundaries.
        # In that case use the same complete word sequence as the scorer.
        return " AND ".join(groups) if tuple(mapped_terms) == self.terms else folded_query

    def check(self):
        if self.cancel is not None and self.cancel.is_set():
            raise CancelledError()
        if time.monotonic() - self.started > 15:
            raise TimeoutError("Search request exceeded its time budget.")

    def score(self, text):
        self.check()
        if not self.terms:
            return None
        # The word regex already separates whitespace. Avoid a second
        # page-sized split/join and the redundant minimum-length filter.
        text_terms = _SEARCH_WORD_RE.findall(_fold_search_text(text))
        if len(text_terms) < len(self.terms):
            return None

        ordered = _find_ordered_prefix_match(self.terms, text_terms)
        if ordered is not None:
            # Greedy matching gives the earliest possible end of any phrase.
            # Only windows ending there or later can beat a separated match.
            span = len(self.terms) - 1
            if ordered[-1] - ordered[0] == span:
                return (0, span, ordered[0], len(text_terms))
            consecutive = _find_consecutive_prefix_match(
                self.terms, text_terms, start_at=ordered[-1] - span,
            )
            if consecutive is not None:
                return (0, span, consecutive[0], len(text_terms))
            return (1, ordered[-1] - ordered[0], ordered[0], len(text_terms))

        if len(self.terms) == 1:
            return None
        unordered = _find_unordered_prefix_match(self.unordered_terms, text_terms)
        if unordered is not None:
            return (2, unordered[-1] - unordered[0], unordered[0], len(text_terms))

        return None


def search_text_match_score(text: str, query: str) -> tuple[int, int, int, int] | None:
    compiled = query if isinstance(query, CompiledSearch) else CompiledSearch(query)
    return compiled.score(text)


class _SearchRank:
    def __init__(self, key, sequence, value):
        self.key, self.sequence, self.value = key, sequence, value

    def __lt__(self, other):
        return self.key > other.key or (self.key == other.key and self.sequence > other.sequence)


class _BoundedSearchRanking:
    def __init__(self, limit, key):
        self.limit, self.key, self.heap, self.sequence = max(1, int(limit)), key, [], 0

    def append(self, value):
        key, sequence = self.key(value), self.sequence
        self.sequence += 1
        if len(self.heap) >= self.limit:
            worst = self.heap[0]
            if key > worst.key or (key == worst.key and sequence > worst.sequence):
                return
        rank = _SearchRank(key, sequence, value)
        if len(self.heap) < self.limit:
            heapq.heappush(self.heap, rank)
        else:
            heapq.heapreplace(self.heap, rank)

    def __getitem__(self, index):
        return [rank.value for rank in sorted(self.heap, key=lambda rank: (rank.key, rank.sequence))][index]


def _bounded_search_rows(cursor, query):
    size = 0
    while True:
        query.check()
        batch = cursor.fetchmany(128)
        if not batch:
            return
        for row in batch:
            query.check()
            size += sum(len(value) for value in row if isinstance(value, (str, bytes)))
            if size > 32 * 1024 * 1024:
                raise ValueError("Search request exceeded its text budget.")
            yield row


def _search_request(function):
    from functools import wraps
    import inspect
    query_index = list(inspect.signature(function).parameters).index("query")
    @wraps(function)
    def bounded(*args, **kwargs):
        args = list(args)
        raw = args[query_index] if len(args) > query_index else kwargs.get("query", "")
        query = raw if isinstance(raw, CompiledSearch) else CompiledSearch(raw)
        query.check()
        if len(args) > query_index:
            args[query_index] = query
        else:
            kwargs["query"] = query
        addon = args[0] if args else kwargs["addon_dir"]
        profile = args[1] if len(args) > 1 else kwargs["profile"]
        conn = get_connection(addon, profile)
        def progress():
            try:
                query.check()
                return 0
            except Exception:
                return 1
        conn.set_progress_handler(progress, 1000)
        try:
            return function(*args, **kwargs)
        except sqlite3.OperationalError:
            query.check()
            raise
        finally:
            conn.set_progress_handler(None, 0)
    return bounded


def _replace_search_index_rows(conn, delete_sql, owner_id, insert_sql, rows, *, commit=True):
    """Replace the owner's rows and FTS entries without committing a caller's work."""
    nested = conn.in_transaction
    conn.execute("SAVEPOINT replace_search_index" if nested else "BEGIN")
    try:
        conn.execute(delete_sql, (owner_id,))
        conn.executemany(insert_sql, rows)
        if nested:
            conn.execute("RELEASE replace_search_index")
        elif commit:
            conn.commit()
    except BaseException:
        if nested and conn.in_transaction:
            conn.execute("ROLLBACK TO replace_search_index")
            conn.execute("RELEASE replace_search_index")
        elif not nested:
            conn.rollback()
        raise


def replace_note_ocr_index(
    addon_dir: str,
    profile: str,
    note_id: int,
    card_ids: list[int],
    image_rows: list[tuple[str, str]],
    *,
    fallback_text: str = "",
) -> None:
    conn = get_connection(addon_dir, profile)
    normalized_card_ids = sorted(
        {int(card_id) for card_id in (card_ids or []) if int(card_id) > 0}
    )
    normalized_rows = [
        (str(image_name or "").strip(), (text or "").strip())
        for image_name, text in (image_rows or [])
        if (text or "").strip()
    ]
    if not normalized_rows and str(fallback_text or "").strip():
        normalized_rows = [("", str(fallback_text or "").strip())]
    rows = (
        (int(note_id), int(card_id), image_name, text)
        for card_id in normalized_card_ids
        for image_name, text in normalized_rows
    )
    _replace_search_index_rows(
        conn, "DELETE FROM note_ocr_index WHERE note_id = ?", note_id,
        "INSERT INTO note_ocr_index (note_id, card_id, image_name, text) VALUES (?, ?, ?, ?)", rows,
    )


@_search_request
def search_note_ocr_index(
    addon_dir: str, profile: str, query: str, limit: int = 120
) -> list[tuple[int, int, str, str]]:
    query_terms = query.terms
    if not query_terms:
        return []

    conn = get_connection(addon_dir, profile)
    candidate_limit = max(500, limit * 25)
    if _fts_table_available(conn, "note_ocr_fts"):
        rows = conn.execute(
            "SELECT note_id, card_id, image_name, text FROM note_ocr_fts "
            "WHERE note_ocr_fts MATCH ? "
            "ORDER BY rank, note_id, card_id LIMIT ?",
            (query.fts_query, candidate_limit),
        )
    else:
        rows = conn.execute(
            "SELECT note_id, card_id, image_name, text FROM note_ocr_index "
            "WHERE incremento_contains_terms(text, ?) "
            "ORDER BY note_id, card_id, image_name LIMIT ?",
            (query.candidate_terms, candidate_limit),
        )

    rows = _bounded_search_rows(rows, query)
    ranked = _BoundedSearchRanking(limit, key=lambda item: (item[0], item[1], item[2], item[3]))
    for note_id, card_id, image_name, text in rows:
        score = search_text_match_score(text or "", query)
        if score is None:
            continue
        ranked.append(
            (
                score,
                int(note_id),
                int(card_id),
                str(image_name or ""),
                str(text or ""),
            )
        )

    return [
        (note_id, card_id, image_name, text)
        for _, note_id, card_id, image_name, text in ranked[:limit]
    ]


def prune_note_ocr_index_rows(
    addon_dir: str,
    profile: str,
    *,
    live_note_ids: set[int],
    live_card_ids: set[int],
) -> dict[str, int]:
    conn = get_connection(addon_dir, profile)
    rows = conn.execute("SELECT note_id, card_id, image_name FROM note_ocr_index").fetchall()
    stale_rows: list[tuple[int, int, str]] = []
    stale_note_count = 0
    stale_card_count = 0

    for note_id, card_id, image_name in rows:
        normalized_note_id = int(note_id or 0)
        normalized_card_id = int(card_id or 0)
        normalized_image_name = str(image_name or "")
        if normalized_note_id not in live_note_ids:
            stale_rows.append((normalized_note_id, normalized_card_id, normalized_image_name))
            stale_note_count += 1
            continue
        if normalized_card_id not in live_card_ids:
            stale_rows.append((normalized_note_id, normalized_card_id, normalized_image_name))
            stale_card_count += 1

    if stale_rows:
        conn.executemany(
            "DELETE FROM note_ocr_index WHERE note_id = ? AND card_id = ? AND image_name = ?",
            stale_rows,
        )
        conn.commit()

    return {
        "note_ocr_index_missing_note": stale_note_count,
        "note_ocr_index_missing_card": stale_card_count,
        "note_ocr_index_total": stale_note_count + stale_card_count,
    }


def prune_document_text_index_rows(
    addon_dir: str,
    profile: str,
    *,
    live_card_ids: set[int],
) -> dict[str, int]:
    conn = get_connection(addon_dir, profile)
    counts = {
        "pdf_text_index": 0,
        "epub_text_index": 0,
        "document_text_index_total": 0,
    }

    for table in ("pdf_text_index", "epub_text_index"):
        try:
            rows = conn.execute(f"SELECT card_id FROM {table}").fetchall()
        except Exception:
            continue

        stale_card_ids: set[int] = set()
        stale_row_count = 0
        for (card_id,) in rows:
            try:
                normalized_card_id = int(card_id or 0)
            except Exception:
                continue
            if normalized_card_id in live_card_ids:
                continue
            stale_card_ids.add(normalized_card_id)
            stale_row_count += 1

        if not stale_card_ids:
            continue

        conn.executemany(
            f"DELETE FROM {table} WHERE card_id = ?",
            [(card_id,) for card_id in sorted(stale_card_ids)],
        )
        counts[table] = stale_row_count
        counts["document_text_index_total"] += stale_row_count

    if counts["document_text_index_total"] > 0:
        conn.commit()
    return counts


def replace_pdf_text_index(addon_dir: str, profile: str, card_id: int, page_texts: list[str]) -> None:
    """Replace stored per-page extracted text for a PDF card."""
    conn = get_connection(addon_dir, profile)
    rows = (
        (card_id, i + 1, (txt or "").strip())
        for i, txt in enumerate(page_texts)
        if (txt or "").strip()
    )
    _replace_search_index_rows(
        conn, "DELETE FROM pdf_text_index WHERE card_id = ?", card_id,
        "INSERT INTO pdf_text_index (card_id, page, text) VALUES (?, ?, ?)", rows,
    )


@_search_request
def search_pdf_text_index(
    addon_dir: str, profile: str, query: str, limit: int = 120
) -> list[tuple[int, int, str]]:
    """Search indexed per-page PDF text. Returns [(card_id, page, text), ...]."""
    query_terms = query.terms
    if not query_terms:
        return []

    conn = get_connection(addon_dir, profile)
    candidate_limit = max(500, limit * 25)
    if _fts_table_available(conn, "pdf_text_fts"):
        rows = conn.execute(
            "SELECT card_id, page, text FROM pdf_text_fts "
            "WHERE pdf_text_fts MATCH ? ORDER BY rank, card_id, page LIMIT ?",
            (query.fts_query, candidate_limit),
        )
    else:
        rows = conn.execute(
            "SELECT card_id, page, text FROM pdf_text_index "
            "WHERE incremento_contains_terms(text, ?) ORDER BY card_id, page LIMIT ?",
            (query.candidate_terms, candidate_limit),
        )

    rows = _bounded_search_rows(rows, query)
    ranked = _BoundedSearchRanking(limit, key=lambda item: (item[0], item[1], item[2]))
    for cid, page, text in rows:
        score = search_text_match_score(text or "", query)
        if score is None:
            continue
        ranked.append((score, int(cid), int(page), text))

    return [(cid, page, text) for _, cid, page, text in ranked[:limit]]


@_search_request
def search_pdf_text_index_for_card(
    addon_dir: str,
    profile: str,
    card_id: int,
    query: str,
    limit: int = 120,
    *,
    max_page: int = 1_000_000,
) -> list[tuple[int, str]]:
    """Return pages containing the literal Find query in document order."""
    needle = " ".join(normalize("NFKC", query).lower().split())
    if not needle or limit <= 0:
        return []

    conn = get_connection(addon_dir, profile)
    rows = conn.execute(
        "SELECT page, text FROM pdf_text_index WHERE card_id = ? AND page <= ? ORDER BY page",
        (int(card_id), int(max_page)),
    )
    matches = []
    single_word = " " not in needle
    for page, text in _bounded_search_rows(rows, query):
        normalized = normalize("NFKC", text)
        # A single word cannot gain or lose a match by collapsing whitespace.
        if single_word and needle not in normalized.lower():
            continue
        plain = " ".join(normalized.split())
        if not single_word and needle not in plain.lower():
            continue
        matches.append((int(page), plain))
        if len(matches) >= limit:
            break
    return matches


def replace_epub_text_index(
    addon_dir: str, profile: str, card_id: int, sections: list[tuple[str, str]], *, commit: bool = True
) -> None:
    conn = get_connection(addon_dir, profile)
    rows = (
        (card_id, idx, str(title or "").strip(), (text or "").strip())
        for idx, (title, text) in enumerate(sections)
        if (title or "").strip() or (text or "").strip()
    )
    _replace_search_index_rows(
        conn, "DELETE FROM epub_text_index WHERE card_id = ?", card_id,
        "INSERT INTO epub_text_index (card_id, section_index, title, text) VALUES (?, ?, ?, ?)", rows,
        commit=commit,
    )


@_search_request
def search_epub_text_index(
    addon_dir: str, profile: str, query: str, limit: int = 120
) -> list[tuple[int, int, str, str]]:
    query_terms = query.terms
    if not query_terms:
        return []

    conn = get_connection(addon_dir, profile)
    candidate_limit = max(500, limit * 25)
    if _fts_table_available(conn, "epub_text_fts"):
        rows = conn.execute(
            "SELECT card_id, section_index, title, text FROM epub_text_fts "
            "WHERE epub_text_fts MATCH ? "
            "ORDER BY rank, card_id, section_index LIMIT ?",
            (query.fts_query, candidate_limit),
        )
    else:
        rows = conn.execute(
            "SELECT card_id, section_index, title, text FROM epub_text_index "
            "WHERE incremento_contains_terms(title || ' ' || text, ?) "
            "ORDER BY card_id, section_index LIMIT ?",
            (query.candidate_terms, candidate_limit),
        )

    rows = _bounded_search_rows(rows, query)
    ranked = _BoundedSearchRanking(limit, key=lambda item: (item[0], item[1], item[2]))
    for cid, section_index, title, text in rows:
        combined = " ".join(part for part in (title or "", text or "") if part)
        score = search_text_match_score(combined, query)
        if score is None:
            continue
        ranked.append((score, int(cid), int(section_index), str(title or ""), str(text or "")))

    return [(cid, section_index, title, text) for _, cid, section_index, title, text in ranked[:limit]]


@_search_request
def search_epub_text_index_for_card(
    addon_dir: str,
    profile: str,
    card_id: int,
    query: str,
    limit: int = 120,
) -> list[tuple[int, str, str]]:
    query_terms = query.terms
    if not query_terms:
        return []

    conn = get_connection(addon_dir, profile)
    candidate_limit = max(500, limit * 25)
    if _fts_table_available(conn, "epub_text_fts"):
        rows = conn.execute(
            "SELECT section_index, title, text FROM epub_text_fts "
            "WHERE epub_text_fts MATCH ? AND card_id = ? "
            "ORDER BY rank, section_index LIMIT ?",
            (query.fts_query, int(card_id), candidate_limit),
        )
    else:
        rows = conn.execute(
            "SELECT section_index, title, text FROM epub_text_index "
            "WHERE card_id = ? AND incremento_contains_terms(title || ' ' || text, ?) "
            "ORDER BY section_index LIMIT ?",
            (int(card_id), query.candidate_terms, candidate_limit),
        )

    rows = _bounded_search_rows(rows, query)
    ranked = _BoundedSearchRanking(limit, key=lambda item: (item[0], item[1]))
    for section_index, title, text in rows:
        combined = " ".join(part for part in (title or "", text or "") if part)
        score = search_text_match_score(combined, query)
        if score is None:
            continue
        ranked.append((score, int(section_index), str(title or ""), str(text or "")))

    return [
        (section_index, title, text)
        for _, section_index, title, text in ranked[:limit]
    ]


# ── Topic A-factor schedule ───────────────────────────────────────────────────


def _normalize_topic_a_factor(value, default: float = _DEFAULT_TOPIC_A_FACTOR) -> float:
    try:
        a_factor = float(value)
    except Exception:
        a_factor = float(default)
    return round(max(_TOPIC_A_FACTOR_MIN, min(_TOPIC_A_FACTOR_MAX, a_factor)), 3)


def _normalize_topic_interval(value, default: float = 1.0) -> float:
    try:
        interval = float(value)
    except Exception:
        interval = float(default)
    return max(1.0, interval)


def _rounded_topic_interval(value, default: float = 1.0) -> int:
    return max(1, int(round(_normalize_topic_interval(value, default))))


def get_topic_schedule_state(
    addon_dir: str,
    profile: str,
    card_id: int,
    default_a_factor: float = _DEFAULT_TOPIC_A_FACTOR,
    default_interval: float = 1.0,
) -> tuple[float, float, int]:
    """Return (a_factor, precise_interval, rounded_interval) for a topic card."""
    row = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT a_factor, interval, precise_interval FROM topic_schedule WHERE card_id = ?",
            (card_id,),
        )
        .fetchone()
    )
    if not row:
        a_factor = _normalize_topic_a_factor(default_a_factor)
        precise_interval = _normalize_topic_interval(default_interval)
        return a_factor, precise_interval, _rounded_topic_interval(precise_interval)

    a_factor = _normalize_topic_a_factor(row[0])
    rounded_interval = _rounded_topic_interval(row[1], 1.0)
    precise_raw = row[2] if len(row) > 2 and row[2] is not None else row[1]
    precise_interval = _normalize_topic_interval(precise_raw, float(rounded_interval))
    return a_factor, precise_interval, _rounded_topic_interval(precise_interval, float(rounded_interval))


def get_topic_schedule(
    addon_dir: str,
    profile: str,
    card_id: int,
    default_a_factor: float = _DEFAULT_TOPIC_A_FACTOR,
    default_interval: float = 1.0,
) -> tuple[float, int]:
    """Return (a_factor, last_interval) for a topic card, or defaults if unseen."""
    a_factor, _precise_interval, rounded_interval = get_topic_schedule_state(
        addon_dir,
        profile,
        card_id,
        default_a_factor=default_a_factor,
        default_interval=default_interval,
    )
    return a_factor, rounded_interval


def get_topic_schedules(addon_dir: str, profile: str, card_ids) -> dict[int, tuple[float, int]]:
    ids = list(dict.fromkeys(int(cid) for cid in card_ids))
    result = {}
    conn = get_connection(addon_dir, profile)
    for start in range(0, len(ids), 900):
        batch = ids[start:start + 900]
        marks = ",".join("?" for _ in batch)
        for cid, a_factor, interval, precise in conn.execute(
            f"SELECT card_id,a_factor,interval,precise_interval FROM topic_schedule WHERE card_id IN ({marks})", batch,
        ):
            rounded = _rounded_topic_interval(interval, 1.0)
            precise = _normalize_topic_interval(interval if precise is None else precise, float(rounded))
            result[int(cid)] = (_normalize_topic_a_factor(a_factor), _rounded_topic_interval(precise, float(rounded)))
    return result


def topic_schedule_exists(addon_dir: str, profile: str, card_id: int) -> bool:
    row = get_connection(addon_dir, profile).execute(
        "SELECT 1 FROM topic_schedule WHERE card_id = ?",
        (int(card_id),),
    ).fetchone()
    return row is not None


def set_topic_schedule(
    addon_dir: str,
    profile: str,
    card_id: int,
    a_factor: float,
    interval: int | float,
    *,
    precise_interval: float | None = None,
) -> None:
    normalized_precise = _normalize_topic_interval(
        interval if precise_interval is None else precise_interval
    )
    rounded_interval = _rounded_topic_interval(
        interval if precise_interval is None else normalized_precise
    )
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO topic_schedule (card_id, a_factor, interval, precise_interval) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "a_factor = excluded.a_factor, interval = excluded.interval, precise_interval = excluded.precise_interval",
        (
            card_id,
            _normalize_topic_a_factor(a_factor),
            rounded_interval,
            normalized_precise,
        ),
    )
    conn.commit()


def write_topic_a_factors(conn: sqlite3.Connection, cards, a_factor: float) -> None:
    """Write factors in the caller's transaction, seeding intervals only for new rows."""
    factor = _normalize_topic_a_factor(a_factor)
    rows = []
    for card_id, seed in cards:
        precise = _normalize_topic_interval(seed)
        rows.append((int(card_id), factor, _rounded_topic_interval(precise), precise))
    conn.executemany(
        "INSERT INTO topic_schedule (card_id, a_factor, interval, precise_interval) "
        "VALUES (?, ?, ?, ?) ON CONFLICT(card_id) DO UPDATE SET a_factor = excluded.a_factor",
        rows,
    )


def set_topic_a_factors(addon_dir: str, profile: str, cards, a_factor: float) -> None:
    if cards:
        with get_connection(addon_dir, profile) as conn:
            write_topic_a_factors(conn, cards, a_factor)


def set_topic_schedules(
    addon_dir: str, profile: str, rows: list[tuple[int, float, float, float | None]],
) -> None:
    """Normalize a supplemental schedule batch and persist it atomically."""
    normalized = []
    for card_id, a_factor, interval, precise_interval in rows:
        precise = _normalize_topic_interval(interval if precise_interval is None else precise_interval)
        rounded = _rounded_topic_interval(interval if precise_interval is None else precise)
        normalized.append((card_id, _normalize_topic_a_factor(a_factor), rounded, precise))
    if not normalized:
        return
    conn = get_connection(addon_dir, profile)
    with conn:
        conn.executemany(
            "INSERT INTO topic_schedule (card_id, a_factor, interval, precise_interval) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(card_id) DO UPDATE SET "
            "a_factor = excluded.a_factor, interval = excluded.interval, precise_interval = excluded.precise_interval",
            normalized,
        )


def _normalize_topic_review_choice(value) -> str:
    choice = str(value or "").strip().lower()
    return choice if choice in {"more", "same", "less"} else "same"


def record_topic_review_choice(
    addon_dir: str,
    profile: str,
    card_id: int,
    choice: str,
    *,
    anki_ease: int = 3,
    previous_a_factor: float,
    new_a_factor: float,
    previous_precise_interval: float,
    new_precise_interval: float,
    scheduled_interval: int,
    previous_interval: int | None = None,
    anki_revlog_id: int = 0,
    previous_schedule_exists: bool = False,
    requested_precise_interval: float | None = None,
    requested_interval: int | None = None,
    custom_schedule_mode: str = "",
    custom_schedule_rule: dict | None = None,
    consumed_one_time: bool = False,
    reviewed_at: int | None = None,
) -> int:
    """Persist the semantic topic choice separately from Anki's Good rating."""
    timestamp = int(time.time()) if reviewed_at is None else max(0, int(reviewed_at))
    conn = get_connection(addon_dir, profile)
    cursor = conn.execute(
        """
        INSERT INTO topic_review_history (
            card_id,
            choice,
            anki_revlog_id,
            anki_ease,
            previous_schedule_exists,
            previous_a_factor,
            new_a_factor,
            previous_precise_interval,
            previous_interval,
            requested_precise_interval,
            new_precise_interval,
            requested_interval,
            scheduled_interval,
            custom_schedule_mode,
            custom_schedule_rule_json,
            consumed_one_time,
            reviewed_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            int(card_id),
            _normalize_topic_review_choice(choice),
            max(0, int(anki_revlog_id or 0)),
            int(anki_ease),
            1 if previous_schedule_exists else 0,
            _normalize_topic_a_factor(previous_a_factor),
            _normalize_topic_a_factor(new_a_factor),
            _normalize_topic_interval(previous_precise_interval),
            _rounded_topic_interval(
                previous_precise_interval
                if previous_interval is None
                else previous_interval
            ),
            _normalize_topic_interval(
                new_precise_interval
                if requested_precise_interval is None
                else requested_precise_interval
            ),
            _normalize_topic_interval(new_precise_interval),
            _rounded_topic_interval(
                scheduled_interval if requested_interval is None else requested_interval
            ),
            _rounded_topic_interval(scheduled_interval),
            str(custom_schedule_mode or "").strip().lower(),
            json.dumps(custom_schedule_rule or {}, sort_keys=True, separators=(",", ":"))
            if custom_schedule_rule
            else "",
            1 if consumed_one_time else 0,
            timestamp,
        ),
    )
    conn.commit()
    return int(cursor.lastrowid)


def get_topic_review_history(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    limit: int = 100,
) -> list[dict[str, int | float | str]]:
    rows = get_connection(addon_dir, profile).execute(
        """
        SELECT
            id,
            card_id,
            choice,
            anki_revlog_id,
            anki_ease,
            previous_schedule_exists,
            previous_a_factor,
            new_a_factor,
            previous_precise_interval,
            previous_interval,
            requested_precise_interval,
            new_precise_interval,
            requested_interval,
            scheduled_interval,
            custom_schedule_mode,
            custom_schedule_rule_json,
            consumed_one_time,
            reviewed_at
        FROM topic_review_history
        WHERE card_id = ?
        ORDER BY reviewed_at DESC, id DESC
        LIMIT ?
        """,
        (int(card_id), max(1, min(100000, int(limit)))),
    ).fetchall()
    return [
        {
            "id": int(row[0]),
            "card_id": int(row[1]),
            "choice": _normalize_topic_review_choice(row[2]),
            "anki_revlog_id": int(row[3]),
            "anki_ease": int(row[4]),
            "previous_schedule_exists": bool(row[5]),
            "previous_a_factor": float(row[6]),
            "new_a_factor": float(row[7]),
            "previous_precise_interval": float(row[8]),
            "previous_interval": (
                int(row[9])
                if int(row[9] or 0) > 0
                else _rounded_topic_interval(float(row[8]))
            ),
            "requested_precise_interval": float(row[10]),
            "new_precise_interval": float(row[11]),
            "requested_interval": int(row[12]),
            "scheduled_interval": int(row[13]),
            "custom_schedule_mode": str(row[14] or ""),
            "custom_schedule_rule_json": str(row[15] or ""),
            "consumed_one_time": bool(row[16]),
            "reviewed_at": int(row[17]),
        }
        for row in rows
    ]


def _upsert_topic_schedule_on_connection(
    conn: sqlite3.Connection,
    card_id: int,
    a_factor: float,
    precise_interval: float,
    scheduled_interval: int | float,
) -> None:
    normalized_precise = _normalize_topic_interval(precise_interval)
    conn.execute(
        "INSERT INTO topic_schedule (card_id, a_factor, interval, precise_interval) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "a_factor = excluded.a_factor, interval = excluded.interval, precise_interval = excluded.precise_interval",
        (
            int(card_id),
            _normalize_topic_a_factor(a_factor),
            _rounded_topic_interval(scheduled_interval),
            normalized_precise,
        ),
    )


def _topic_schedule_state_on_connection(
    conn: sqlite3.Connection,
    card_id: int,
) -> tuple[float, float, int] | None:
    row = conn.execute(
        "SELECT a_factor, precise_interval, interval FROM topic_schedule "
        "WHERE card_id = ?",
        (int(card_id),),
    ).fetchone()
    if not row:
        return None
    return (
        _normalize_topic_a_factor(row[0]),
        _normalize_topic_interval(row[1]),
        _rounded_topic_interval(row[2]),
    )


def _topic_schedule_matches_on_connection(
    conn: sqlite3.Connection,
    card_id: int,
    *,
    expected_exists: bool,
    a_factor: float,
    precise_interval: float,
    interval: int | float,
) -> bool:
    current = _topic_schedule_state_on_connection(conn, card_id)
    if not expected_exists:
        return current is None
    if current is None:
        return False
    return (
        math.isclose(
            current[0],
            _normalize_topic_a_factor(a_factor),
            rel_tol=0.0,
            abs_tol=1e-9,
        )
        and math.isclose(
            current[1],
            _normalize_topic_interval(precise_interval),
            rel_tol=0.0,
            abs_tol=1e-9,
        )
        and current[2] == _rounded_topic_interval(interval)
    )


def set_manual_topic_interval(addon_dir, profile, card_id, interval, *, default_a_factor):
    """Save a manual interval and capture both sides of that exact edit for Undo."""
    conn = get_connection(addon_dir, profile)
    conn.execute("BEGIN IMMEDIATE")
    with conn:
        before = _topic_schedule_state_on_connection(conn, card_id)
        factor = before[0] if before else _normalize_topic_a_factor(default_a_factor)
        after = (factor, _normalize_topic_interval(interval), _rounded_topic_interval(interval))
        _upsert_topic_schedule_on_connection(conn, card_id, *after)
    return before, after


def restore_manual_topic_state(addon_dir, profile, card_id, *, expected, replacement):
    """Restore the corresponding side of a manual edit unless another edit superseded it."""
    conn = get_connection(addon_dir, profile)
    conn.execute("BEGIN IMMEDIATE")
    with conn:
        if _topic_schedule_state_on_connection(conn, card_id) != expected:
            return
        if replacement is None:
            conn.execute("DELETE FROM topic_schedule WHERE card_id = ?", (int(card_id),))
        else:
            _upsert_topic_schedule_on_connection(conn, card_id, *replacement)


def _upsert_custom_schedule_rule_on_connection(
    conn: sqlite3.Connection,
    card_id: int,
    rule: dict,
) -> None:
    normalized = {
        "card_id": int(card_id),
        "enabled": bool(rule.get("enabled", True)),
        "mode": _normalize_custom_schedule_mode(rule.get("mode")),
        "interval_value": _normalize_custom_schedule_interval_value(
            rule.get("interval_value")
        ),
        "interval_unit": _normalize_custom_schedule_unit(rule.get("interval_unit")),
        "preset_label": _normalize_custom_schedule_preset_label(rule.get("preset_label")),
        "created_at": max(0, int(rule.get("created_at") or 0)),
        "updated_at": max(0, int(rule.get("updated_at") or 0)),
        "revision": _normalize_custom_schedule_revision(rule.get("revision")),
    }
    _record_custom_schedule_rule_revision_on_connection(
        conn,
        normalized["card_id"],
        normalized["revision"],
    )
    conn.execute(
        "INSERT INTO custom_schedule_rules "
        "(card_id, enabled, mode, interval_value, interval_unit, preset_label, "
        "created_at, updated_at, revision) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "enabled = excluded.enabled, mode = excluded.mode, "
        "interval_value = excluded.interval_value, interval_unit = excluded.interval_unit, "
        "preset_label = excluded.preset_label, created_at = excluded.created_at, "
        "updated_at = excluded.updated_at, revision = excluded.revision",
        (
            normalized["card_id"],
            1 if normalized["enabled"] else 0,
            normalized["mode"],
            normalized["interval_value"],
            normalized["interval_unit"],
            normalized["preset_label"],
            normalized["created_at"],
            normalized["updated_at"],
            normalized["revision"],
        ),
    )


def _same_custom_schedule_rule(left: dict | None, right: dict | None) -> bool:
    """Compare the exact persisted rule version consumed by an answer."""
    if not isinstance(left, dict) or not isinstance(right, dict):
        return False
    return (
        bool(left.get("enabled", True)),
        _normalize_custom_schedule_mode(left.get("mode")),
        _normalize_custom_schedule_interval_value(left.get("interval_value")),
        _normalize_custom_schedule_unit(left.get("interval_unit")),
        _normalize_custom_schedule_preset_label(left.get("preset_label")),
        _normalize_custom_schedule_revision(left.get("revision")),
    ) == (
        bool(right.get("enabled", True)),
        _normalize_custom_schedule_mode(right.get("mode")),
        _normalize_custom_schedule_interval_value(right.get("interval_value")),
        _normalize_custom_schedule_unit(right.get("interval_unit")),
        _normalize_custom_schedule_preset_label(right.get("preset_label")),
        _normalize_custom_schedule_revision(right.get("revision")),
    )


def _consume_custom_schedule_rule_version_on_connection(
    conn: sqlite3.Connection,
    card_id: int,
    rule: dict | None,
) -> bool:
    if not isinstance(rule, dict):
        return False
    cursor = conn.execute(
        "DELETE FROM custom_schedule_rules WHERE card_id = ? AND revision = ?",
        (
            int(card_id),
            _normalize_custom_schedule_revision(rule.get("revision")),
        ),
    )
    return int(getattr(cursor, "rowcount", 0) or 0) > 0


def commit_topic_review(
    addon_dir: str,
    profile: str,
    card_id: int,
    choice: str,
    *,
    anki_revlog_id: int,
    anki_ease: int = 3,
    previous_schedule_exists: bool,
    previous_a_factor: float,
    new_a_factor: float,
    previous_precise_interval: float,
    requested_precise_interval: float,
    new_precise_interval: float,
    requested_interval: int,
    scheduled_interval: int,
    previous_interval: int | None = None,
    custom_schedule_mode: str = "",
    custom_schedule_rule: dict | None = None,
    consumed_one_time: bool = False,
    reviewed_at: int | None = None,
) -> int:
    """Atomically store the topic result, semantic choice, and rule consumption."""
    timestamp = int(time.time()) if reviewed_at is None else max(0, int(reviewed_at))
    conn = get_connection(addon_dir, profile)
    with conn:
        _upsert_topic_schedule_on_connection(
            conn,
            int(card_id),
            new_a_factor,
            new_precise_interval,
            scheduled_interval,
        )
        actually_consumed_one_time = bool(consumed_one_time) and (
            _consume_custom_schedule_rule_version_on_connection(
                conn,
                int(card_id),
                custom_schedule_rule,
            )
        )
        cursor = conn.execute(
            """
            INSERT INTO topic_review_history (
                card_id, choice, anki_revlog_id, anki_ease,
                previous_schedule_exists, previous_a_factor, new_a_factor,
                previous_precise_interval, previous_interval, requested_precise_interval,
                new_precise_interval, requested_interval, scheduled_interval,
                custom_schedule_mode, custom_schedule_rule_json,
                consumed_one_time, reviewed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(card_id),
                _normalize_topic_review_choice(choice),
                max(0, int(anki_revlog_id or 0)),
                int(anki_ease),
                1 if previous_schedule_exists else 0,
                _normalize_topic_a_factor(previous_a_factor),
                _normalize_topic_a_factor(new_a_factor),
                _normalize_topic_interval(previous_precise_interval),
                _rounded_topic_interval(
                    previous_precise_interval
                    if previous_interval is None
                    else previous_interval
                ),
                _normalize_topic_interval(requested_precise_interval),
                _normalize_topic_interval(new_precise_interval),
                _rounded_topic_interval(requested_interval),
                _rounded_topic_interval(scheduled_interval),
                str(custom_schedule_mode or "").strip().lower(),
                json.dumps(custom_schedule_rule or {}, sort_keys=True, separators=(",", ":"))
                if custom_schedule_rule
                else "",
                1 if actually_consumed_one_time else 0,
                timestamp,
            ),
        )
    return int(cursor.lastrowid)


def get_topic_review_revlog_ids(
    addon_dir: str,
    profile: str,
    card_id: int,
) -> list[int]:
    rows = get_connection(addon_dir, profile).execute(
        "SELECT anki_revlog_id FROM topic_review_history "
        "WHERE card_id = ? AND anki_revlog_id > 0 ORDER BY reviewed_at, id",
        (int(card_id),),
    ).fetchall()
    return [int(row[0]) for row in rows]


def reconcile_topic_review_state(
    addon_dir: str,
    profile: str,
    card_id: int,
    existing_anki_revlog_ids: set[int] | frozenset[int],
    previous_existing_anki_revlog_ids: set[int] | frozenset[int] | None = None,
) -> bool:
    """Apply the exact topic state transition represented by Undo or Redo.

    Each history row stores both sides of one answer.  Undo restores the
    earliest removed row's previous state; Redo applies the latest restored
    row's resulting state.  This deliberately does not reconstruct state from
    an older surviving review, because a manual/bulk A-factor edit may have
    occurred between the two answers.
    """
    rows = get_connection(addon_dir, profile).execute(
        """
        SELECT id, anki_revlog_id, previous_schedule_exists,
               previous_a_factor, new_a_factor, previous_precise_interval,
               previous_interval, new_precise_interval, scheduled_interval,
               custom_schedule_rule_json, consumed_one_time
        FROM topic_review_history
        WHERE card_id = ? AND anki_revlog_id > 0
        ORDER BY reviewed_at, id
        """,
        (int(card_id),),
    ).fetchall()
    if not rows:
        return False

    existing = {int(value) for value in existing_anki_revlog_ids}
    previous_existing = (
        None
        if previous_existing_anki_revlog_ids is None
        else {int(value) for value in previous_existing_anki_revlog_ids}
    )

    if previous_existing is None:
        # Backward-compatible fallback for callers that provide only the final
        # snapshot. Runtime Undo/Redo always supplies both snapshots.
        applied_rows = [row for row in rows if int(row[1]) in existing]
        if applied_rows:
            added_rows = [applied_rows[-1]]
            removed_rows = []
        else:
            added_rows = []
            removed_rows = [rows[0]]
    else:
        removed_rows = [
            row
            for row in rows
            if int(row[1]) in previous_existing and int(row[1]) not in existing
        ]
        added_rows = [
            row
            for row in rows
            if int(row[1]) not in previous_existing and int(row[1]) in existing
        ]

    if removed_rows and added_rows:
        # A normal Anki operation cannot simultaneously undo and redo answers
        # for one card. Refuse to guess if an external history rewrite does so.
        return False
    if not removed_rows and not added_rows:
        return False

    transition_row = removed_rows[0] if removed_rows else added_rows[-1]
    undoing = bool(removed_rows)
    conn = get_connection(addon_dir, profile)
    with conn:
        previous_interval = int(transition_row[6] or 0)
        if previous_interval <= 0:
            previous_interval = _rounded_topic_interval(float(transition_row[5]))

        if undoing:
            topic_state_matches = _topic_schedule_matches_on_connection(
                conn,
                int(card_id),
                expected_exists=True,
                a_factor=float(transition_row[4]),
                precise_interval=float(transition_row[7]),
                interval=int(transition_row[8]),
            )
        else:
            topic_state_matches = _topic_schedule_matches_on_connection(
                conn,
                int(card_id),
                expected_exists=bool(transition_row[2]),
                a_factor=float(transition_row[3]),
                precise_interval=float(transition_row[5]),
                interval=previous_interval,
            )

        if undoing:
            if topic_state_matches and bool(transition_row[2]):
                _upsert_topic_schedule_on_connection(
                    conn,
                    int(card_id),
                    float(transition_row[3]),
                    float(transition_row[5]),
                    previous_interval,
                )
            elif topic_state_matches:
                conn.execute(
                    "DELETE FROM topic_schedule WHERE card_id = ?",
                    (int(card_id),),
                )
        elif topic_state_matches:
            _upsert_topic_schedule_on_connection(
                conn,
                int(card_id),
                float(transition_row[4]),
                float(transition_row[7]),
                int(transition_row[8]),
            )

        if bool(transition_row[10]):
            try:
                recorded_rule = json.loads(str(transition_row[9] or "{}"))
            except Exception:
                recorded_rule = {}
            current_rule = get_custom_schedule_rule(addon_dir, profile, card_id)
            if undoing:
                # Never overwrite a newer rule created after the answer.
                if current_rule is None and isinstance(recorded_rule, dict) and recorded_rule:
                    _upsert_custom_schedule_rule_on_connection(
                        conn,
                        int(card_id),
                        recorded_rule,
                    )
            elif _same_custom_schedule_rule(current_rule, recorded_rule):
                # Redo consumes only the exact rule restored by Undo; a newer
                # user-authored rule must survive.
                conn.execute(
                    "DELETE FROM custom_schedule_rules WHERE card_id = ?",
                    (int(card_id),),
                )
    return True


def commit_custom_schedule_review(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    anki_revlog_id: int,
    scheduled_interval: int,
    custom_schedule_mode: str,
    custom_schedule_rule: dict,
    consumed_one_time: bool,
    reviewed_at: int | None = None,
) -> int:
    """Atomically record a non-topic override and consume its one-time rule."""
    timestamp = int(time.time()) if reviewed_at is None else max(0, int(reviewed_at))
    conn = get_connection(addon_dir, profile)
    with conn:
        actually_consumed_one_time = bool(consumed_one_time) and (
            _consume_custom_schedule_rule_version_on_connection(
                conn,
                int(card_id),
                custom_schedule_rule,
            )
        )
        cursor = conn.execute(
            """
            INSERT INTO custom_schedule_review_history (
                card_id, anki_revlog_id, scheduled_interval,
                custom_schedule_mode, custom_schedule_rule_json,
                consumed_one_time, reviewed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(card_id),
                max(0, int(anki_revlog_id or 0)),
                _rounded_topic_interval(scheduled_interval),
                _normalize_custom_schedule_mode(custom_schedule_mode),
                json.dumps(
                    custom_schedule_rule or {},
                    sort_keys=True,
                    separators=(",", ":"),
                ),
                1 if actually_consumed_one_time else 0,
                timestamp,
            ),
        )
    return int(cursor.lastrowid)


def reconcile_custom_schedule_review_state(
    addon_dir: str,
    profile: str,
    card_id: int,
    existing_anki_revlog_ids: set[int] | frozenset[int],
    previous_existing_anki_revlog_ids: set[int] | frozenset[int] | None = None,
) -> bool:
    """Restore/consume a non-topic one-time rule with Anki Undo/Redo."""
    rows = get_connection(addon_dir, profile).execute(
        """
        SELECT id, anki_revlog_id, custom_schedule_rule_json, consumed_one_time
        FROM custom_schedule_review_history
        WHERE card_id = ? AND anki_revlog_id > 0
        ORDER BY reviewed_at, id
        """,
        (int(card_id),),
    ).fetchall()
    if not rows:
        return False

    existing = {int(value) for value in existing_anki_revlog_ids}
    if previous_existing_anki_revlog_ids is None:
        applied_rows = [row for row in rows if int(row[1]) in existing]
        added_rows = [applied_rows[-1]] if applied_rows else []
        removed_rows = [] if applied_rows else [rows[0]]
    else:
        previous_existing = {
            int(value) for value in previous_existing_anki_revlog_ids
        }
        removed_rows = [
            row
            for row in rows
            if int(row[1]) in previous_existing and int(row[1]) not in existing
        ]
        added_rows = [
            row
            for row in rows
            if int(row[1]) not in previous_existing and int(row[1]) in existing
        ]

    if removed_rows and added_rows:
        return False
    if not removed_rows and not added_rows:
        return False

    transition_row = removed_rows[0] if removed_rows else added_rows[-1]
    if not bool(transition_row[3]):
        return True
    try:
        recorded_rule = json.loads(str(transition_row[2] or "{}"))
    except Exception:
        recorded_rule = {}

    conn = get_connection(addon_dir, profile)
    with conn:
        current_rule = get_custom_schedule_rule(addon_dir, profile, card_id)
        if removed_rows:
            if current_rule is None and isinstance(recorded_rule, dict) and recorded_rule:
                _upsert_custom_schedule_rule_on_connection(
                    conn,
                    int(card_id),
                    recorded_rule,
                )
        elif _same_custom_schedule_rule(current_rule, recorded_rule):
            conn.execute(
                "DELETE FROM custom_schedule_rules WHERE card_id = ?",
                (int(card_id),),
            )
    return True


# ── Custom schedule rules ────────────────────────────────────────────────────


def _normalize_custom_schedule_mode(value) -> str:
    raw = str(value or "").strip().lower()
    if raw in {"fixed_repeat", "minimum_cadence", "one_time"}:
        return raw
    return "minimum_cadence"


def _normalize_custom_schedule_unit(value) -> str:
    raw = str(value or "").strip().lower()
    if raw in {"days", "weeks", "months"}:
        return raw
    return "days"


def _normalize_custom_schedule_interval_value(value) -> int:
    try:
        parsed = int(value)
    except Exception:
        parsed = 2
    return max(1, min(999, parsed))


def _normalize_custom_schedule_preset_label(value) -> str:
    return str(value or "").strip()[:120]


def _normalize_custom_schedule_revision(value) -> int:
    try:
        parsed = int(value)
    except Exception:
        parsed = 0
    return max(0, parsed)


def _custom_schedule_settings(enabled, mode, interval_value, interval_unit, preset_label) -> dict:
    return {
        "enabled": bool(enabled),
        "mode": _normalize_custom_schedule_mode(mode),
        "interval_value": _normalize_custom_schedule_interval_value(interval_value),
        "interval_unit": _normalize_custom_schedule_unit(interval_unit),
        "preset_label": _normalize_custom_schedule_preset_label(preset_label),
    }


def get_custom_schedule_selection(addon_dir: str, profile: str, card_ids) -> tuple[bool, dict | None]:
    """Report whether any rules exist and whether every selected card shares one."""
    if not card_ids:
        return False, None
    conn = get_connection(addon_dir, profile)
    seen = False
    shared = None
    conn.execute("SAVEPOINT custom_schedule_selection")
    try:
        for chunk in _iter_sql_chunks(card_ids):
            values = ",".join("(?)" for _ in chunk)
            rows = conn.execute(
                f"WITH selected(id) AS (VALUES {values}) "
                "SELECT DISTINCT r.enabled, r.mode, r.interval_value, r.interval_unit, r.preset_label "
                "FROM selected LEFT JOIN custom_schedule_rules r ON r.card_id = selected.id", chunk)
            for row in rows:
                rule = None if row[0] is None else _custom_schedule_settings(*row)
                if seen and rule != shared:
                    return True, None
                seen, shared = True, rule
    finally:
        conn.execute("RELEASE custom_schedule_selection")
    return shared is not None, shared


def get_custom_schedule_rule(addon_dir: str, profile: str, card_id: int) -> dict | None:
    row = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT card_id, enabled, mode, interval_value, interval_unit, preset_label, "
            "created_at, updated_at, revision FROM custom_schedule_rules WHERE card_id = ?",
            (int(card_id),),
        )
        .fetchone()
    )
    if not row:
        return None
    return {
        "card_id": int(row[0] or 0),
        **_custom_schedule_settings(*row[1:6]),
        "created_at": int(row[6] or 0),
        "updated_at": int(row[7] or 0),
        "revision": _normalize_custom_schedule_revision(row[8]),
    }


def get_custom_schedule_rules(
    addon_dir: str,
    profile: str,
    card_ids: list[int] | tuple[int, ...] | set[int],
) -> dict[int, dict]:
    normalized_ids = sorted(
        {
            int(card_id)
            for card_id in (card_ids or [])
            if str(card_id).strip()
        }
    )
    if not normalized_ids:
        return {}
    conn = get_connection(addon_dir, profile)
    rows = []
    for chunk in _iter_sql_chunks(normalized_ids):
        rows.extend(
            conn.execute(
                "SELECT card_id, enabled, mode, interval_value, interval_unit, preset_label, "
                "created_at, updated_at, revision FROM custom_schedule_rules "
                f"WHERE card_id IN ({','.join('?' for _ in chunk)})",
                tuple(chunk),
            ).fetchall()
        )
    return {
        int(row[0]): {
            "card_id": int(row[0] or 0),
            **_custom_schedule_settings(*row[1:6]),
            "created_at": int(row[6] or 0),
            "updated_at": int(row[7] or 0),
            "revision": _normalize_custom_schedule_revision(row[8]),
        }
        for row in rows
    }


def _write_custom_schedule_rules(
    conn: sqlite3.Connection, card_ids: list[int], *, enabled: bool, mode: str,
    interval_value: int, interval_unit: str, preset_label: str, created_at: int | None = None,
) -> None:
    now = int(time.time())
    fields = (
        int(bool(enabled)), _normalize_custom_schedule_mode(mode),
        _normalize_custom_schedule_interval_value(interval_value),
        _normalize_custom_schedule_unit(interval_unit),
        _normalize_custom_schedule_preset_label(preset_label),
        now if created_at is None else max(0, int(created_at)), now,
    )
    for chunk in _iter_sql_chunks(card_ids):
        # Allocate versions in the write statement itself. An active rule restored
        # by Undo can be older than the ledger, and a cleared rule has no active row.
        values = ",".join("(?)" for _ in chunk)
        conn.execute(
            "INSERT INTO custom_schedule_rule_versions (card_id, last_revision) "
            f"WITH selected(card_id) AS (VALUES {values}) "
            "SELECT selected.card_id, MAX(0, COALESCE(r.revision, 0)) + 1 FROM selected "
            "LEFT JOIN custom_schedule_rules AS r ON r.card_id=selected.card_id WHERE 1 "
            "ON CONFLICT(card_id) DO UPDATE SET last_revision="
            "MAX(custom_schedule_rule_versions.last_revision + 1, excluded.last_revision)",
            chunk,
        )
        marks = ",".join("?" for _ in chunk)
        conn.execute(
            "INSERT INTO custom_schedule_rules "
            "(card_id, enabled, mode, interval_value, interval_unit, preset_label, created_at, updated_at, revision) "
            "SELECT card_id, ?, ?, ?, ?, ?, ?, ?, last_revision FROM custom_schedule_rule_versions "
            f"WHERE card_id IN ({marks}) "
            "ON CONFLICT(card_id) DO UPDATE SET enabled=excluded.enabled, mode=excluded.mode, "
            "interval_value=excluded.interval_value, interval_unit=excluded.interval_unit, "
            "preset_label=excluded.preset_label, revision=excluded.revision, "
            "updated_at=MAX(excluded.updated_at, custom_schedule_rules.updated_at + 1)",
            (*fields, *chunk),
        )


def set_custom_schedule_rules(
    addon_dir: str, profile: str, card_ids, *, mode: str, interval_value: int,
    interval_unit: str, preset_label: str = "",
) -> int:
    """Save one Browser rule for every distinct card in one transaction."""
    ids = sorted({int(cid) for cid in card_ids})
    if not ids:
        return 0
    conn = get_connection(addon_dir, profile)
    with conn:
        _write_custom_schedule_rules(
            conn, ids, enabled=True, mode=mode, interval_value=interval_value,
            interval_unit=interval_unit, preset_label=preset_label,
        )
    return len(ids)


def set_custom_schedule_rule(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    enabled: bool = True,
    mode: str = "minimum_cadence",
    interval_value: int = 2,
    interval_unit: str = "days",
    preset_label: str = "",
    created_at: int | None = None,
) -> dict:
    conn = get_connection(addon_dir, profile)
    with conn:
        _write_custom_schedule_rules(
            conn, [int(card_id)], enabled=enabled, mode=mode, interval_value=interval_value,
            interval_unit=interval_unit, preset_label=preset_label, created_at=created_at,
        )
        return get_custom_schedule_rules(addon_dir, profile, [card_id])[int(card_id)]


def clear_custom_schedule_rules(addon_dir: str, profile: str, card_ids) -> int:
    ids = sorted({int(cid) for cid in card_ids})
    if not ids:
        return 0
    conn = get_connection(addon_dir, profile)
    deleted = 0
    with conn:
        for chunk in _iter_sql_chunks(ids):
            marks = ",".join("?" for _ in chunk)
            deleted += conn.execute(
                f"DELETE FROM custom_schedule_rules WHERE card_id IN ({marks})", chunk,
            ).rowcount
    return deleted


def clear_custom_schedule_rule(addon_dir: str, profile: str, card_id: int) -> bool:
    return bool(clear_custom_schedule_rules(addon_dir, profile, [card_id]))


# ── Knowledge tree ────────────────────────────────────────────────────────────


def _knowledge_tree_row(row) -> dict:
    card_id, parent_card_id, node_kind, sort_order, created_at, updated_at = row
    return {
        "card_id": int(card_id),
        "parent_card_id": None if parent_card_id is None else int(parent_card_id),
        "node_kind": str(node_kind or "topic"),
        "sort_order": int(sort_order or 0),
        "created_at": int(created_at or 0),
        "updated_at": int(updated_at or 0),
    }


def get_knowledge_tree_nodes(addon_dir: str, profile: str) -> list[dict]:
    rows = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT card_id, parent_card_id, node_kind, sort_order, created_at, updated_at "
            "FROM knowledge_tree_nodes "
            "ORDER BY CASE WHEN parent_card_id IS NULL THEN 0 ELSE 1 END, "
            "parent_card_id, sort_order, card_id"
        )
        .fetchall()
    )
    return [_knowledge_tree_row(row) for row in rows]


def get_knowledge_tree_branch_rows(addon_dir: str, profile: str, root_card_id: int, *, cancel=None) -> list[dict]:
    """Read only nodes reachable from this root, through the parent index."""
    if cancel is not None and cancel.is_set():
        raise CancelledError()
    conn = get_connection(addon_dir, profile)
    if cancel is not None:
        conn.set_progress_handler(lambda: int(cancel.is_set()), 1000)
    try:
        # Keep branch IDs on the outside of both lookups. SQLite 3.49 can
        # otherwise scan every tree row and probe a bloom filter for a leaf.
        rows = conn.execute(
            """WITH RECURSIVE branch(card_id) AS (
                SELECT card_id FROM knowledge_tree_nodes WHERE card_id = ?
                UNION
                SELECT n.card_id FROM branch b CROSS JOIN knowledge_tree_nodes n ON n.parent_card_id = b.card_id
            )
            SELECT n.card_id,n.parent_card_id,n.node_kind,n.sort_order,n.created_at,n.updated_at
            FROM branch b CROSS JOIN knowledge_tree_nodes n ON n.card_id = b.card_id""",
            (int(root_card_id),),
        )
        result = [_knowledge_tree_row(row) for row in rows]
        if cancel is not None and cancel.is_set():
            raise CancelledError()
        return result
    except sqlite3.OperationalError:
        if cancel is not None and cancel.is_set():
            raise CancelledError() from None
        raise
    finally:
        if cancel is not None:
            conn.set_progress_handler(None, 0)


def get_knowledge_tree_node(addon_dir: str, profile: str, card_id: int) -> dict | None:
    row = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT card_id, parent_card_id, node_kind, sort_order, created_at, updated_at "
            "FROM knowledge_tree_nodes WHERE card_id = ?",
            (int(card_id),),
        )
        .fetchone()
    )
    return _knowledge_tree_row(row) if row else None


def _validate_knowledge_tree_parents(parent_map: dict[int, int | None]) -> None:
    completed: set[int] = set()
    for card_id in parent_map:
        seen_chain: set[int] = set()
        current = card_id
        while current is not None and current not in completed:
            if current in seen_chain:
                raise ValueError("Knowledge-tree structure contains a cycle.")
            seen_chain.add(current)
            current = parent_map.get(current)
        completed.update(seen_chain)


def set_knowledge_tree_structure(
    addon_dir: str,
    profile: str,
    rows: list[dict],
) -> None:
    conn = get_connection(addon_dir, profile)
    normalized_rows: list[tuple[int, int | None, str, int]] = []
    seen: set[int] = set()

    for index, row in enumerate(rows):
        card_id = int(row["card_id"])
        if card_id in seen:
            raise ValueError(f"Duplicate knowledge-tree card id: {card_id}")
        seen.add(card_id)

        parent_card_id = row.get("parent_card_id")
        if parent_card_id is not None:
            parent_card_id = int(parent_card_id)
        if parent_card_id == card_id:
            raise ValueError("Knowledge-tree node cannot be its own parent.")

        node_kind = str(row.get("node_kind") or "topic").strip().lower()
        if node_kind not in {"topic", "item"}:
            raise ValueError(f"Unsupported knowledge-tree node kind: {node_kind}")

        sort_order = int(row.get("sort_order", index))
        normalized_rows.append((card_id, parent_card_id, node_kind, sort_order))

    valid_ids = {card_id for card_id, _, _, _ in normalized_rows}
    for card_id, parent_card_id, _, _ in normalized_rows:
        if parent_card_id is not None and parent_card_id not in valid_ids:
            raise ValueError(
                f"Knowledge-tree parent {parent_card_id} for card {card_id} is missing."
            )

    parent_map = {card_id: parent_card_id for card_id, parent_card_id, _, _ in normalized_rows}
    _validate_knowledge_tree_parents(parent_map)

    existing = {
        row["card_id"]: row
        for row in get_knowledge_tree_nodes(addon_dir, profile)
    }
    now = int(time.time())

    conn.execute("BEGIN")
    try:
        if valid_ids:
            stale_ids = sorted(set(existing) - valid_ids)
            for chunk in _iter_sql_chunks(stale_ids):
                conn.execute(
                    "DELETE FROM knowledge_tree_nodes WHERE card_id IN (%s)"
                    % ",".join("?" for _ in chunk),
                    tuple(chunk),
                )
        else:
            conn.execute("DELETE FROM knowledge_tree_nodes")

        grouped: dict[int | None, list[tuple[int, str, int]]] = {}
        for card_id, parent_card_id, node_kind, sort_order in normalized_rows:
            grouped.setdefault(parent_card_id, []).append((card_id, node_kind, sort_order))

        for parent_card_id, items in grouped.items():
            items.sort(key=lambda item: (item[2], item[0]))
            for sort_order, (card_id, node_kind, _raw_sort) in enumerate(items):
                previous = existing.get(card_id)
                if previous is not None and (
                    previous["parent_card_id"], previous["node_kind"], previous["sort_order"]
                ) == (parent_card_id, node_kind, sort_order):
                    continue
                created_at = int(existing.get(card_id, {}).get("created_at") or now)
                conn.execute(
                    "INSERT INTO knowledge_tree_nodes "
                    "(card_id, parent_card_id, node_kind, sort_order, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(card_id) DO UPDATE SET "
                    "parent_card_id = excluded.parent_card_id, "
                    "node_kind = excluded.node_kind, "
                    "sort_order = excluded.sort_order, "
                    "updated_at = excluded.updated_at",
                    (card_id, parent_card_id, node_kind, sort_order, created_at, now),
                )
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def get_knowledge_tree_postpone_presets(addon_dir: str, profile: str, *, branch_card_ids=None) -> list[dict]:
    conn = get_connection(addon_dir, profile)
    select = (
        "SELECT name, branch_root_card_id, config_json, is_default, created_at, updated_at, lower(name) "
        "FROM knowledge_tree_postpone_presets "
    )
    if branch_card_ids is None:
        rows = conn.execute(select + "ORDER BY is_default DESC, lower(name), name").fetchall()
    else:
        rows = []
        for ids in _iter_sql_chunks(dict.fromkeys(branch_card_ids)):
            marks = ",".join("?" for _ in ids)
            rows.extend(conn.execute(select + f"WHERE branch_root_card_id IN ({marks})", ids))
        rows.sort(key=lambda row: (-row[3], row[6], row[0]))
    presets: list[dict] = []
    for name, branch_root_card_id, config_json, is_default, created_at, updated_at, _lower_name in rows:
        try:
            config = json.loads(str(config_json or "{}"))
            if not isinstance(config, dict):
                config = {}
        except Exception:
            config = {}
        presets.append(
            {
                "name": str(name or "").strip(),
                "branch_root_card_id": (
                    None if branch_root_card_id is None else int(branch_root_card_id)
                ),
                "config": config,
                "is_default": bool(is_default),
                "created_at": int(created_at or 0),
                "updated_at": int(updated_at or 0),
            }
        )
    return presets


def get_knowledge_tree_postpone_preset(
    addon_dir: str,
    profile: str,
    name: str,
) -> dict | None:
    target = str(name or "").strip()
    if not target:
        return None
    row = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT name, branch_root_card_id, config_json, is_default, created_at, updated_at "
            "FROM knowledge_tree_postpone_presets WHERE name = ?",
            (target,),
        )
        .fetchone()
    )
    if not row:
        return None
    try:
        config = json.loads(str(row[2] or "{}"))
        if not isinstance(config, dict):
            config = {}
    except Exception:
        config = {}
    return {
        "name": str(row[0] or "").strip(),
        "branch_root_card_id": None if row[1] is None else int(row[1]),
        "config": config,
        "is_default": bool(row[3]),
        "created_at": int(row[4] or 0),
        "updated_at": int(row[5] or 0),
    }


def save_knowledge_tree_postpone_preset(
    addon_dir: str,
    profile: str,
    name: str,
    config: dict,
    *,
    branch_root_card_id: int | None = None,
    is_default: bool = False,
) -> None:
    preset_name = str(name or "").strip()
    if not preset_name:
        raise ValueError("Knowledge-tree postpone preset name cannot be empty.")
    if branch_root_card_id is not None:
        branch_root_card_id = int(branch_root_card_id)
    if not isinstance(config, dict):
        raise ValueError("Knowledge-tree postpone preset config must be a dictionary.")

    conn = get_connection(addon_dir, profile)
    existing = get_knowledge_tree_postpone_preset(addon_dir, profile, preset_name) or {}
    created_at = int(existing.get("created_at") or time.time())
    updated_at = int(time.time())

    conn.execute("BEGIN")
    try:
        if is_default:
            conn.execute("UPDATE knowledge_tree_postpone_presets SET is_default = 0")
        conn.execute(
            "INSERT INTO knowledge_tree_postpone_presets "
            "(name, branch_root_card_id, config_json, is_default, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(name) DO UPDATE SET "
            "branch_root_card_id = excluded.branch_root_card_id, "
            "config_json = excluded.config_json, "
            "is_default = excluded.is_default, "
            "updated_at = excluded.updated_at",
            (
                preset_name,
                branch_root_card_id,
                json.dumps(config, sort_keys=True),
                1 if is_default else 0,
                created_at,
                updated_at,
            ),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def delete_knowledge_tree_postpone_preset(
    addon_dir: str,
    profile: str,
    name: str,
) -> bool:
    preset_name = str(name or "").strip()
    if not preset_name:
        return False
    conn = get_connection(addon_dir, profile)
    cursor = conn.execute(
        "DELETE FROM knowledge_tree_postpone_presets WHERE name = ?",
        (preset_name,),
    )
    conn.commit()
    return int(getattr(cursor, "rowcount", 0) or 0) > 0


def set_default_knowledge_tree_postpone_preset(
    addon_dir: str,
    profile: str,
    name: str,
) -> bool:
    preset_name = str(name or "").strip()
    if not preset_name:
        return False
    conn = get_connection(addon_dir, profile)
    row = conn.execute(
        "SELECT 1 FROM knowledge_tree_postpone_presets WHERE name = ?",
        (preset_name,),
    ).fetchone()
    if not row:
        return False

    conn.execute("BEGIN")
    try:
        conn.execute("UPDATE knowledge_tree_postpone_presets SET is_default = 0")
        conn.execute(
            "UPDATE knowledge_tree_postpone_presets SET is_default = 1, updated_at = ? WHERE name = ?",
            (int(time.time()), preset_name),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return True

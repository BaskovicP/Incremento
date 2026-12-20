"""Browser inspection reports only verified, page-local rows for selected cards."""

import ast
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import topic_a_factor_bulk
import db
import pytest
import topic_scheduler
from backend.i18n import t
from latest_query import LatestQuery


@pytest.fixture
def inspect_selection(tmp_path, monkeypatch):
    # Run the shipped Browser action and SQLite reader, replacing the Qt loop
    # with a synchronous QueryOp and recording the displayed pages.
    filename = Path(__file__).resolve().parents[1] / "__init__.py"
    functions = {"_format_database_entry_value", "_format_browser_database_entries",
                 "_add_effective_topic_schedule_entries", "_show_browser_database_entries"}
    body = [node for node in ast.parse(filename.read_text()).body
            if isinstance(node, ast.FunctionDef) and node.name in functions]
    collection_db = sqlite3.connect(":memory:")
    collection_db.executescript("""
        CREATE TABLE cards (id INTEGER PRIMARY KEY, nid, did, odid, ivl);
        CREATE TABLE notes (id INTEGER PRIMARY KEY, mid, tags);
        INSERT INTO notes VALUES (1, 1, ' topic '), (2, 1, ' item ');
        INSERT INTO cards VALUES (10, 1, 1, 0, 32), (20, 1, 1, 0, 17),
                                 (30, 2, 1, 0, 0), (40, 1, 1, 0, 0);
    """)
    profile = "Inspector"
    def get_card(cid):
        interval, tags = collection_db.execute(
            "SELECT ivl, tags FROM cards JOIN notes ON notes.id=cards.nid WHERE cards.id=?", (cid,)
        ).fetchone()
        note = SimpleNamespace(tags=tags.split(), note_type=lambda: {"name": "Basic"})
        return SimpleNamespace(id=cid, ivl=interval, did=1, odid=0, note=lambda: note)
    col = SimpleNamespace(
        db=SimpleNamespace(all=lambda sql, *args: collection_db.execute(sql, args).fetchall()),
        models=SimpleNamespace(get=lambda mid: {"name": "Basic"}),
        decks=SimpleNamespace(get=lambda did: {"name": "Default"}), get_card=get_card,
    )
    retire_at = [None]
    class QueryOp:
        def __init__(self, *, parent, op, success):
            self.op, self.success = op, success
        def failure(self, _callback):
            return self
        def run_in_background(self):
            if retire_at[0] == "before_read":
                namespace["_profile_generation"] += 1
            result = self.op(col)
            if retire_at[0] == "before_display":
                namespace["_profile_generation"] += 1
            self.success(result)

    monkeypatch.setitem(sys.modules, "aqt.operations", SimpleNamespace(QueryOp=QueryOp))
    monkeypatch.setitem(sys.modules, "inspection_test.frontend.latest_query", SimpleNamespace(LatestQuery=LatestQuery))
    monkeypatch.setitem(sys.modules, "inspection_test.backend.topic_scheduler", topic_scheduler)
    monkeypatch.setitem(sys.modules, "inspection_test.backend.topic_a_factor_bulk", topic_a_factor_bulk)
    pages = []
    def show_dialog(_parent, *, text, load_page, on_close):
        button = SimpleNamespace(setEnabled=lambda _: None)
        dialog = SimpleNamespace(_previous_page=button, _next_page=button,
                                 set_page=lambda result, cursor: pages.append((result, cursor)))
        cursor = None
        for _ in range(20):
            load_page(dialog, cursor)
            if not pages:
                break
            cursor = pages[-1][1]
            if cursor is None:
                break
        assert cursor is None
        on_close()

    limits = {"max_cards": 4, "max_rows": 1}
    namespace = dict(
        __package__="inspection_test", __name__="inspection_test",
        _ADDON_DIR=str(tmp_path), _active_profile=lambda: profile, _profile_generation=0, _t=t,
        _load_addon_config=lambda *_: {"default_topic_a_factor": 1.9},
        _resolve_topic_card_classifier=topic_scheduler.resolve_topic_card_classifier,
        _configured_default_topic_a_factor=topic_scheduler.configured_default_topic_a_factor,
        _is_topic_card=topic_scheduler.is_topic_card,
        find_card_database_entries=lambda *a, **kw: db.find_card_database_entries(*a, **kw, **limits),
        get_topic_schedule=db.get_topic_schedule,
        mw=SimpleNamespace(col=col, addonManager=object()),
        show_database_entries_dialog=show_dialog,
    )
    exec(compile(ast.Module(body=body, type_ignores=[]), str(filename), "exec"), namespace)
    def show(ids, *, retire=None):
        pages.clear()
        retire_at[0] = retire
        namespace["_show_browser_database_entries"](ids)
        return [text for text, _cursor in pages]
    yield str(tmp_path), profile, limits, show
    collection_db.close()
    db.close_connection()


@pytest.mark.parametrize("stage", ["before_read", "before_display"])
def test_inspection_never_displays_a_page_after_profile_close_starts(inspect_selection, stage):
    addon, profile, _, show = inspect_selection
    db.set_topic_schedule(addon, profile, 10, 1.7, 8)
    assert show([10], retire=stage) == []


def test_inspector_defaults_appear_once_and_never_shadow_off_page_persisted_state(inspect_selection):
    addon, profile, _, show = inspect_selection
    conn = db.get_connection(addon, profile)
    conn.execute("CREATE TABLE a_inspection_test(card_id INTEGER, detail TEXT)")
    conn.executemany("INSERT INTO a_inspection_test VALUES (?, 'foo')", [(10,), (30,)])
    conn.commit()
    db.set_topic_schedule(addon, profile, 10, 2.1, 7)
    pages = show([10, 20, 30, 40])

    assert len(pages) == 3
    text = "\n".join(pages)
    assert text.count("effective values (not yet persisted)") == 2
    assert "card_id: 20\n    a_factor: 1.9\n    interval: 17" in pages[0]
    assert "card_id: 40\n    a_factor: 1.9\n    interval: 1" in pages[0]
    assert "a_factor: 2.1" in pages[-1]
    assert "No Incremento database rows found" not in text
    assert conn.execute("SELECT card_id FROM topic_schedule").fetchall() == [(10,)]


def test_inspector_still_reports_empty_cards_when_their_group_fits_on_one_page(inspect_selection):
    addon, profile, limits, show = inspect_selection
    limits["max_cards"] = 1
    db.get_connection(addon, profile)
    first, second = show([30, 20])
    assert "No Incremento database rows found for card 30" in first
    assert "interval: 17" in second


def test_inspector_marks_only_values_with_omitted_characters_or_bytes(inspect_selection):
    addon, profile, _, show = inspect_selection
    conn = db.get_connection(addon, profile)
    conn.execute("CREATE TABLE a_lengths(card_id INTEGER, exact TEXT, longer TEXT, exact_blob BLOB, longer_blob BLOB)")
    conn.execute("INSERT INTO a_lengths VALUES (?, ?, ?, ?, ?)",
                 (30, "é" * 4096, "z" * 4097, b"a" * 4096, b"b" * 4097))
    conn.commit()

    text, = show([30])
    assert f"exact: {'é' * 4096}\n" in text
    assert f"longer: {'z' * 4096}…\n" in text
    assert f"exact_blob: {b'a' * 4096!r}\n" in text
    assert f"longer_blob: {b'b' * 4096!r}…" in text


def test_inspection_defaults_and_physical_rows_share_a_read_snapshot(inspect_selection, monkeypatch):
    addon, profile, _, show = inspect_selection
    writer = db.get_connection(addon, profile)
    open_reader = db.open_database_editor_connection
    class InterleavedReader:
        def __init__(self, *args, **kwargs):
            self.reader = open_reader(*args, **kwargs)
            self.changed = False
        def __getattr__(self, name):
            return getattr(self.reader, name)
        def execute(self, sql, *args):
            if not self.changed and sql.startswith("PRAGMA table_info"):
                self.changed = True
                writer.execute("INSERT INTO topic_schedule(card_id, a_factor, interval) VALUES (20, 2.4, 22)")
                writer.commit()
            return self.reader.execute(sql, *args)
    monkeypatch.setattr(db, "open_database_editor_connection", InterleavedReader)

    first_read, = show([20])

    assert "interval: 17" in first_read and "effective values (not yet persisted)" in first_read
    assert "a_factor: 2.4" not in first_read
    assert writer.execute("SELECT interval FROM topic_schedule WHERE card_id=20").fetchone() == (22,)


def test_inspecting_profile_without_incremento_rows_does_not_initialize_storage(inspect_selection):
    addon, profile, _, show = inspect_selection
    text, = show([20, 30])
    assert "effective values (not yet persisted)" in text
    assert "No Incremento database rows found for card 30" in text
    assert not db.get_db_path(addon, profile).exists()

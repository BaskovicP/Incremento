import importlib.util
import os
from types import SimpleNamespace

import db


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(
        name,
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", relpath)),
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


topic_bulk = _load("_incremento_topic_a_factor_bulk", "backend/topic_a_factor_bulk.py")


def teardown_function():
    db.close_connection()


def test_bulk_a_factor_preserves_existing_intervals_and_skips_non_topics(tmp_path):
    addon_dir = str(tmp_path)
    db.set_topic_schedule(addon_dir, "TestProfile", 10, 2.0, 7)
    db.set_topic_schedule(addon_dir, "TestProfile", 12, 4.0, 14)
    cards = {
        10: SimpleNamespace(id=10, topic=True),
        11: SimpleNamespace(id=11, topic=False),
        12: SimpleNamespace(id=12, topic=True),
    }

    result = topic_bulk.apply_bulk_topic_a_factor(
        addon_dir,
        "TestProfile",
        [10, 11, 12],
        1.75,
        get_card=cards.__getitem__,
        is_topic_card=lambda card: card.topic,
    )

    assert result == {"selected": 3, "updated": 2, "skipped": 1, "errors": 0}
    assert db.get_topic_schedule(addon_dir, "TestProfile", 10) == (1.75, 7)
    assert db.get_topic_schedule(addon_dir, "TestProfile", 12) == (1.75, 14)
    assert db.get_topic_schedule(addon_dir, "TestProfile", 11) == (3.5, 1)
    rows = db.get_connection(addon_dir, "TestProfile").execute(
        "SELECT card_id FROM topic_schedule ORDER BY card_id"
    ).fetchall()
    assert rows == [(10,), (12,)]


def test_bulk_a_factor_deduplicates_and_uses_default_interval_for_new_topic(tmp_path):
    addon_dir = str(tmp_path)
    calls = []
    cards = {20: SimpleNamespace(id=20, topic=True)}

    def get_card(card_id):
        calls.append(card_id)
        return cards[card_id]

    result = topic_bulk.apply_bulk_topic_a_factor(
        addon_dir,
        "TestProfile",
        ["20", 20, "bad"],
        2.12345,
        get_card=get_card,
        is_topic_card=lambda card: card.topic,
    )

    assert result == {"selected": 1, "updated": 1, "skipped": 0, "errors": 0}
    assert calls == [20]
    assert db.get_topic_schedule(addon_dir, "TestProfile", 20) == (2.123, 1)


def test_bulk_a_factor_rejects_out_of_range_value(tmp_path):
    try:
        topic_bulk.apply_bulk_topic_a_factor(
            str(tmp_path),
            "TestProfile",
            [1],
            1.0,
            get_card=lambda card_id: SimpleNamespace(id=card_id, topic=True),
            is_topic_card=lambda card: card.topic,
        )
    except ValueError as exc:
        assert "between 1.1 and 100.0" in str(exc)
    else:
        raise AssertionError("expected out-of-range A-Factor to be rejected")


def test_bulk_a_factor_retains_fractional_intervals_and_seeds_from_anki(tmp_path):
    addon_dir = str(tmp_path)
    profile = "TestProfile"
    db.set_topic_schedule(addon_dir, profile, 10, 2.5, 9, precise_interval=8.75)
    cards = {10: SimpleNamespace(ivl=42), 20: SimpleNamespace(ivl=37)}

    result = topic_bulk.apply_bulk_topic_a_factor(
        addon_dir, profile, cards, 1.6, get_card=cards.__getitem__,
        is_topic_card=lambda _card: True,
    )

    assert result == {"selected": 2, "updated": 2, "skipped": 0, "errors": 0}
    assert db.get_topic_schedule_state(addon_dir, profile, 10) == (1.6, 8.75, 9)
    assert db.get_topic_schedule_state(addon_dir, profile, 20) == (1.6, 37.0, 37)


def test_bulk_a_factor_write_failure_leaves_selection_unchanged(tmp_path):
    addon_dir = str(tmp_path)
    profile = "TestProfile"
    connection = db.get_connection(addon_dir, profile)
    connection.execute("""CREATE TRIGGER rejected_schedule BEFORE INSERT ON topic_schedule
        WHEN NEW.card_id = 20 BEGIN SELECT RAISE(ABORT, 'write failed'); END""")
    result = topic_bulk.apply_bulk_topic_a_factor(
        addon_dir, profile, [10, 20], 2.1,
        get_card=lambda cid: SimpleNamespace(id=cid, ivl=7),
        is_topic_card=lambda _card: True,
    )

    assert result == {"selected": 2, "updated": 0, "skipped": 0, "errors": 2}
    assert connection.execute("SELECT card_id FROM topic_schedule").fetchall() == []


def test_bulk_factor_classifies_large_selection_without_loading_each_anki_card(tmp_path):
    import sqlite3
    from topic_scheduler import TopicCardClassifier

    with sqlite3.connect(":memory:") as conn:
        conn.executescript("""
            CREATE TABLE cards (id INTEGER PRIMARY KEY, nid, did, odid, ivl);
            CREATE TABLE notes (id INTEGER PRIMARY KEY, mid, tags);
            INSERT INTO notes VALUES(1, 1, ' topic '), (2, 1, ' item ');
        """)
        conn.executemany("INSERT INTO cards VALUES (?, ?, 1, 0, ?)",
                         [(cid, 1 if cid % 2 else 2, cid) for cid in range(1, 1003)])
        queries = []
        def rows(sql, *args):
            queries.append(len(args))
            return conn.execute(sql, args).fetchall()

        class Collection:
            db = SimpleNamespace(all=rows)
            models = SimpleNamespace(get=lambda _mid: {"name": "Basic"})
            decks = SimpleNamespace(get=lambda _did: {"name": "Default"})

            def get_card(self, cid):
                raise AssertionError(f"unexpected single-card read: {cid}")

        Collection.__module__ = "anki.collection"
        col = Collection()
        classifier = TopicCardClassifier(frozenset(), frozenset({"topic"}), frozenset({"item"}), "Topics")
        result = topic_bulk.apply_bulk_topic_a_factor(
            str(tmp_path), "TestProfile", range(1, 1004), 2.1,
            collection=col, classifier=classifier,
        )

    assert result == {"selected": 1003, "updated": 501, "skipped": 501, "errors": 1}
    assert queries and max(queries) <= 900 and len(queries) <= 4
    assert db.get_topic_schedule_state(str(tmp_path), "TestProfile", 1001) == (2.1, 1001.0, 1001)

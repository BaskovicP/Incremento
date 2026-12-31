"""Tests for StatsManager in backend/statistics.py.

Imports the module via importlib to avoid shadowing the stdlib `statistics` module.
No Anki mocking needed — statistics.py has no Anki imports.
"""
import importlib.util
import json
import os
import sqlite3
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from unittest.mock import MagicMock

import pytest

# Load the module by file path to sidestep stdlib `statistics` name collision
_spec = importlib.util.spec_from_file_location(
    "_incremento_statistics",
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend", "statistics.py")),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

StatsManager = _mod.StatsManager
_empty = _mod._empty
_today = _mod._today
_effective_date = _mod._effective_date
_is_valid_counts_block = _mod._is_valid_counts_block
record_tag_breakdown = _mod.record_tag_breakdown


def make_result(card="fake_card_id", card_type="topics", tag="health", mode="random"):
    r = MagicMock()
    r.card = card
    r.card_type = card_type
    r.tag = tag
    r.mode = mode
    return r


class TestStatsManagerInit:
    def test_empty_start(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        assert sm.session == _empty()
        assert sm.daily == _empty()
        assert sm.lifetime == _empty()

    def test_loads_valid_lifetime(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        lifetime = {"type": {"topics": 3}, "tags": {"health": 1}, "mode": {"random": 2}}
        data = {
            "daily": {"date": _effective_date(), "counts": _empty()},
            "lifetime": lifetime,
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")

        sm = StatsManager(str(tmp_path), "TestProfile")
        assert sm.lifetime == lifetime

    def test_resets_on_old_schema(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        old_data = {
            "lifetime": {"topic": 0, "item": 0, "priority": 0, "random": 0},
            "daily": {},
            "last_reset": None,
        }
        stats_file.write_text(json.dumps(old_data), encoding="utf-8")

        sm = StatsManager(str(tmp_path), "TestProfile")
        assert sm.lifetime == _empty()
        assert sm.daily == _empty()

    def test_loads_todays_daily(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        today_counts = {"type": {"items": 2}, "tags": {}, "mode": {"priority": 1}}
        data = {
            "daily": {"date": _effective_date(), "counts": today_counts},
            "lifetime": _empty(),
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")

        sm = StatsManager(str(tmp_path), "TestProfile")
        assert sm.daily == today_counts

    def test_resets_daily_on_date_mismatch(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        yesterday_counts = {"type": {"topics": 5}, "tags": {"psych": 2}, "mode": {"random": 3}}
        data = {
            "daily": {"date": "2000-01-01", "counts": yesterday_counts},
            "lifetime": _empty(),
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")

        sm = StatsManager(str(tmp_path), "TestProfile")
        assert sm.daily == _empty()


class TestCountsFor:
    def test_returns_session(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        assert sm.counts_for("session") is sm.session

    def test_returns_daily(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        assert sm.counts_for("daily") is sm.daily

    def test_returns_lifetime(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        assert sm.counts_for("lifetime") is sm.lifetime

    def test_raises_on_unknown_scope(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        with pytest.raises(ValueError, match="scope"):
            sm.counts_for("unknown")

    def test_mutation_via_reference(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        counts = sm.counts_for("session")
        counts["type"]["topics"] = 7
        assert sm.session["type"]["topics"] == 7


class TestRecord:
    def test_does_nothing_when_card_is_none(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card=None)
        sm.record(result, "session")

        assert sm.session == _empty()
        assert sm.daily == _empty()
        assert sm.lifetime == _empty()
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        assert not stats_file.exists()

    def test_updates_non_scheduled_scopes(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="topics", tag="health", mode="random")
        sm.record(result, "session")

        # session (scheduled) must NOT be updated
        assert sm.session == _empty()
        # daily and lifetime must be updated
        assert sm.daily["type"] == {"topics": 1}
        assert sm.daily["tags"] == {"health": 1}
        assert sm.daily["mode"] == {"random": 1}
        assert sm.lifetime["type"] == {"topics": 1}
        assert sm.lifetime["tags"] == {"health": 1}
        assert sm.lifetime["mode"] == {"random": 1}

    def test_two_managers_do_not_overwrite_each_others_updates(self, tmp_path):
        first = StatsManager(str(tmp_path), "TestProfile")
        second = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="topics", tag="health", mode="random")

        first.record(result, "session")
        second.record(result, "session")

        persisted = load_stats(str(tmp_path), "TestProfile")
        assert persisted["lifetime"]["type"]["topics"] == 2
        assert persisted["lifetime"]["tags"]["health"] == 2

    def test_does_not_touch_tags_when_tag_is_none(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="items", tag=None, mode="priority")
        sm.record(result, "session")

        assert sm.daily["tags"] == {}
        assert sm.lifetime["tags"] == {}

    def test_saves_to_disk(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="topics", tag="health", mode="random")
        sm.record(result, "session")

        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        assert stats_file.exists()
        data = json.loads(stats_file.read_text(encoding="utf-8"))
        assert data["lifetime"]["type"] == {"topics": 1}
        assert data["daily"]["counts"]["type"] == {"topics": 1}

    def test_accumulates_multiple_records(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        sm.record(make_result(card_type="topics", tag="health", mode="random"), "session")
        sm.record(make_result(card_type="topics", tag="psych", mode="priority"), "session")

        assert sm.daily["type"] == {"topics": 2}
        assert sm.daily["tags"] == {"health": 1, "psych": 1}
        assert sm.daily["mode"] == {"random": 1, "priority": 1}

    def test_lifetime_scope_still_updates_lifetime_counts_on_review(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="items", tag="health", mode="priority")
        sm.record(result, "lifetime")

        assert sm.daily["type"] == {"items": 1}
        assert sm.lifetime["type"] == {"items": 1}
        assert sm.lifetime["tags"] == {"health": 1}
        assert sm.lifetime["mode"] == {"priority": 1}

    def test_daily_scope_still_updates_daily_and_lifetime_counts_on_review(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="topics", tag="math", mode="random")
        sm.record(result, "daily")

        assert sm.daily["type"] == {"topics": 1}
        assert sm.daily["tags"] == {"math": 1}
        assert sm.lifetime["type"] == {"topics": 1}


class TestSave:
    def test_written_json_matches_schema(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        sm.lifetime["type"]["topics"] = 5
        sm._save()

        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        data = json.loads(stats_file.read_text(encoding="utf-8"))
        assert "daily" in data
        assert "lifetime" in data
        assert "date" in data["daily"]
        assert "counts" in data["daily"]
        assert data["daily"]["counts"] == _empty()
        assert data["lifetime"]["type"] == {"topics": 5}

    def test_session_not_in_file(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        sm.session["type"]["items"] = 99
        sm._save()

        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        data = json.loads(stats_file.read_text(encoding="utf-8"))
        assert "session" not in data

    def test_atomic_write(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        sm._save()

        user_files = tmp_path / "user_files" / "TestProfile"
        tmp_files = list(user_files.glob("*.tmp"))
        assert tmp_files == []


class TestEffectiveDate:
    def test_midnight_boundary_returns_today(self):
        """With 00:00 boundary, effective date always equals calendar date."""
        result = _effective_date("00:00")
        assert result == _today()

    def test_boundary_after_current_time_gives_yesterday(self, monkeypatch):
        """If current time is before the boundary, logical date is yesterday."""
        # Freeze 'now' to 03:00
        fixed = datetime(2026, 3, 21, 3, 0)
        monkeypatch.setattr(_mod, "datetime", type("_DT", (), {
            "now": staticmethod(lambda: fixed),
            "date": datetime.date,
        })())
        result = _effective_date("04:00")
        assert result == "2026-03-20"  # yesterday

    def test_boundary_before_current_time_gives_today(self, monkeypatch):
        """If current time is at or after the boundary, logical date is today."""
        fixed = datetime(2026, 3, 21, 5, 0)
        monkeypatch.setattr(_mod, "datetime", type("_DT", (), {
            "now": staticmethod(lambda: fixed),
            "date": datetime.date,
        })())
        result = _effective_date("04:00")
        assert result == "2026-03-21"

    def test_stats_manager_uses_day_end_time(self, tmp_path, monkeypatch):
        """StatsManager with day_end='04:00' at 03:00 loads 'yesterday' as today."""
        fixed = datetime(2026, 3, 21, 3, 0)
        monkeypatch.setattr(_mod, "datetime", type("_DT", (), {
            "now": staticmethod(lambda: fixed),
            "date": datetime.date,
        })())
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        yesterday_counts = {"type": {"topics": 3}, "tags": {}, "mode": {"random": 2}}
        data = {
            "daily": {"date": "2026-03-20", "counts": yesterday_counts},
            "lifetime": _empty(),
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")

        sm = StatsManager(str(tmp_path), "TestProfile", day_end_time="04:00")
        # At 03:00 with 04:00 boundary, logical date is 2026-03-20 → loads yesterday's counts
        assert sm.daily == yesterday_counts


# ── load_stats / save_stats ───────────────────────────────────────────────────

load_stats = _mod.load_stats
save_stats = _mod.save_stats
delete_daily_stats = _mod.delete_daily_stats
delete_lifetime_stats = _mod.delete_lifetime_stats
delete_all_stats = _mod.delete_all_stats


class TestLoadStats:
    def test_returns_empty_dict_when_no_file_or_db(self, tmp_path, monkeypatch):
        """When no JSON file and DB query fails, return {}."""
        def failing_conn(addon_dir):
            raise Exception("no db")
        monkeypatch.setattr(_mod, "get_connection", failing_conn)
        result = load_stats(str(tmp_path), "TestProfile")
        assert result == {}

    def test_loads_from_db_when_no_json_file(self, tmp_path):
        """When no JSON file exists, fall back to reading the SQLite DB."""
        import json as _json
        # Seed the DB directly via the real get_connection
        conn = _mod.get_connection(str(tmp_path), "TestProfile")
        conn.execute(
            "INSERT OR REPLACE INTO stats (scope, date, data) VALUES (?, ?, ?)",
            ("daily", "2026-01-01", _json.dumps({"type": {}, "tags": {}, "mode": {}})),
        )
        conn.execute(
            "INSERT OR REPLACE INTO stats (scope, date, data) VALUES (?, ?, ?)",
            ("lifetime", None, _json.dumps({"type": {}, "tags": {}, "mode": {}})),
        )
        conn.commit()
        # No JSON file exists — load_stats should fall back to DB
        result = load_stats(str(tmp_path), "TestProfile")
        assert "daily" in result or "lifetime" in result  # something was read

    def test_returns_data_from_file(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        data = {"lifetime": _empty(), "daily": {"date": _effective_date(), "counts": _empty()}}
        stats_file.write_text(json.dumps(data), encoding="utf-8")
        result = load_stats(str(tmp_path), "TestProfile")
        assert "lifetime" in result

    def test_delete_daily_preserves_lifetime_and_lifetime_time(self, tmp_path):
        save_stats(
            str(tmp_path),
            "TestProfile",
            {
                "daily": {"date": _effective_date(), "counts": _empty()},
                "lifetime": {"type": {"topics": 4}, "tags": {}, "mode": {}},
                "time": {
                    "daily": {"date": _effective_date(), "seconds": {"type": {"topics": 2.0}, "tags": {}}},
                    "lifetime": {"type": {"topics": 9.0}, "tags": {}},
                },
            },
        )

        delete_daily_stats(str(tmp_path), "TestProfile")

        result = load_stats(str(tmp_path), "TestProfile")
        assert "daily" not in result
        assert result["lifetime"]["type"] == {"topics": 4}
        assert "daily" not in result["time"]
        assert result["time"]["lifetime"]["type"] == {"topics": 9.0}

    def test_returns_empty_on_corrupt_json(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        stats_file.write_text("not valid json{{{{", encoding="utf-8")
        result = load_stats(str(tmp_path), "TestProfile")
        assert result == {}

    def test_returns_empty_when_file_is_not_dict(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        stats_file.write_text("[1, 2, 3]", encoding="utf-8")
        result = load_stats(str(tmp_path), "TestProfile")
        assert result == {}

    def test_normalizes_malformed_values_from_file(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        data = {
            "daily": {
                "date": _effective_date(),
                "counts": {
                    "type": {"topics": "3", "items": -1, "bad": "nan"},
                    "tags": {"health": "2", "__no_tags__": 9, "broken": "x"},
                    "mode": {"random": "1.0", "priority": True},
                },
            },
            "lifetime": {
                "type": {"pdf": "4"},
                "tags": {"__internal__": 99, "science": 1.8},
            },
            "time": {
                "daily": {
                    "date": _effective_date(),
                    "seconds": {
                        "type": {"pdf": "12.5", "epub": -3},
                        "tags": {"reading": "7.25", "__no_tags__": 50},
                    },
                },
                "lifetime": {
                    "type": {"topics": "30", "bad": "inf"},
                    "tags": {},
                },
            },
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")

        result = load_stats(str(tmp_path), "TestProfile")

        assert result["daily"]["counts"] == {
            "type": {"topics": 3},
            "tags": {"health": 2},
            "mode": {"random": 1},
        }
        assert result["lifetime"] == {
            "type": {"pdf": 4},
            "tags": {"science": 1},
            "mode": {},
        }
        assert result["time"]["daily"]["seconds"] == {
            "type": {"pdf": 12.5},
            "tags": {"reading": 7.25},
        }
        assert result["time"]["lifetime"] == {
            "type": {"topics": 30.0},
            "tags": {},
        }


class TestDeleteStats:
    def test_delete_daily_removes_daily_key(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="topics", tag="health", mode="random")
        sm.record(result, "session")

        delete_daily_stats(str(tmp_path), "TestProfile")
        data = json.loads((tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json").read_text())
        assert "daily" not in data

    def test_delete_lifetime_removes_lifetime_key(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="topics", tag="health", mode="random")
        sm.record(result, "session")

        delete_lifetime_stats(str(tmp_path), "TestProfile")
        data = json.loads((tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json").read_text())
        assert "lifetime" not in data

    def test_delete_all_removes_file(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="topics", tag="health", mode="random")
        sm.record(result, "session")

        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        assert stats_file.exists()
        delete_all_stats(str(tmp_path), "TestProfile")
        assert not stats_file.exists()

    def test_delete_daily_noop_when_no_file(self, tmp_path):
        """delete_daily_stats should not raise when no stats file exists."""
        delete_daily_stats(str(tmp_path), "TestProfile")  # should not raise

    def test_delete_lifetime_noop_when_no_file(self, tmp_path):
        delete_lifetime_stats(str(tmp_path), "TestProfile")  # should not raise

    def test_delete_all_noop_when_no_file(self, tmp_path):
        delete_all_stats(str(tmp_path), "TestProfile")  # should not raise

    def test_delete_daily_removes_daily_time_entry(self, tmp_path):
        """Deleting daily stats also removes the daily time entry from the time block."""
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        lt_time = {"type": {"topics": 5.0}, "tags": {}}
        data = {
            "daily": {"date": _effective_date(), "counts": _empty()},
            "lifetime": _empty(),
            "time": {
                "daily": {"date": _effective_date(), "seconds": {"type": {"topics": 2.0}, "tags": {}}},
                "lifetime": lt_time,
            },
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")
        delete_daily_stats(str(tmp_path), "TestProfile")
        result = json.loads(stats_file.read_text())
        # daily time should be gone; lifetime time should remain
        assert "daily" not in result.get("time", {})
        assert result.get("time", {}).get("lifetime") == lt_time

    def test_delete_daily_saves_when_only_daily_counts_exist(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        stats_file.write_text(
            json.dumps({"daily": {"date": _effective_date(), "counts": _empty()}}),
            encoding="utf-8",
        )

        delete_daily_stats(str(tmp_path), "TestProfile")

        assert json.loads(stats_file.read_text(encoding="utf-8")) == {}

    def test_delete_lifetime_removes_lifetime_time_entry(self, tmp_path):
        """Deleting lifetime stats also removes the lifetime time entry."""
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        daily_time = {"date": _effective_date(), "seconds": {"type": {"topics": 1.0}, "tags": {}}}
        data = {
            "daily": {"date": _effective_date(), "counts": _empty()},
            "lifetime": _empty(),
            "time": {
                "daily": daily_time,
                "lifetime": {"type": {"topics": 10.0}, "tags": {}},
            },
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")
        delete_lifetime_stats(str(tmp_path), "TestProfile")
        result = json.loads(stats_file.read_text())
        assert "lifetime" not in result.get("time", {})
        assert result.get("time", {}).get("daily") == daily_time

    def test_delete_lifetime_saves_when_only_lifetime_counts_exist(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        stats_file.write_text(json.dumps({"lifetime": _empty()}), encoding="utf-8")

        delete_lifetime_stats(str(tmp_path), "TestProfile")

        assert json.loads(stats_file.read_text(encoding="utf-8")) == {}

    def test_delete_daily_exercises_empty_time_cleanup(self, tmp_path):
        """Exercise the branch where deleting daily leaves time dict empty (line 129)."""
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        data = {
            "daily": {"date": _effective_date(), "counts": _empty()},
            "lifetime": _empty(),
            "time": {"daily": {"date": _effective_date(), "seconds": {"type": {}, "tags": {}}}},
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")
        delete_daily_stats(str(tmp_path), "TestProfile")  # exercises `if not stats["time"]: del stats["time"]`

    def test_delete_lifetime_exercises_empty_time_cleanup(self, tmp_path):
        """Exercise the branch where deleting lifetime leaves time dict empty (line 149)."""
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        data = {
            "daily": {"date": _effective_date(), "counts": _empty()},
            "lifetime": _empty(),
            "time": {"lifetime": {"type": {}, "tags": {}}},
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")
        delete_lifetime_stats(str(tmp_path), "TestProfile")  # exercises `if not stats["time"]: del stats["time"]`

    def test_save_stats_handles_db_failure_gracefully(self, tmp_path, monkeypatch):
        """save_stats DB write is best-effort; exceptions must be swallowed (lines 117-118)."""
        monkeypatch.setattr(_mod, "get_connection", lambda _: (_ for _ in ()).throw(Exception("DB gone")))
        # Should not raise; JSON file should still be written
        save_stats(str(tmp_path), "TestProfile", {"lifetime": _empty()})
        assert (tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json").exists()

    def test_explicit_deletions_report_an_unavailable_database_and_keep_the_file(self, tmp_path, monkeypatch):
        # Ordinary saves may use the canonical file alone. Destructive commands
        # must also clear their SQLite fallback before reporting success.
        def failing_conn(addon_dir, profile):
            raise sqlite3.OperationalError("database unavailable")

        monkeypatch.setattr(_mod, "get_connection", failing_conn)
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        data = {"daily": {"date": _effective_date(), "counts": _empty()}, "lifetime": _empty()}
        stats_file.write_text(json.dumps(data), encoding="utf-8")
        for delete in (delete_daily_stats, delete_lifetime_stats, delete_all_stats):
            with pytest.raises(sqlite3.OperationalError, match="database unavailable"):
                delete(str(tmp_path), "TestProfile")
            assert json.loads(stats_file.read_text()) == data


@pytest.mark.parametrize("scope", ["daily", "lifetime", "all"])
@pytest.mark.parametrize("failure", ["statement", "commit", "commit_without_file", "file"])
def test_stats_deletion_failure_preserves_both_stores_and_can_be_retried(tmp_path, monkeypatch, scope, failure):
    addon, profile = str(tmp_path), "Maintenance"
    monkeypatch.setattr(_mod, "_effective_date", lambda _: "2026-10-14")
    result = make_result(card=7)
    result.review_seconds = 10
    StatsManager(addon, profile).record(result, "daily", study_kind="topics")
    _mod.record_reading_page(addon, profile, "pdf", 1, 2)
    _mod.record_video_watch(addon, profile, 3, 12)
    path = _mod._get_stats_path(addon, profile)
    # Rollback also preserves the existing file formatting and unknown legacy data.
    raw = json.loads(path.read_text())
    raw["legacy"] = "preserve on failure"
    path.write_text(json.dumps(raw, indent=2))
    before = path.read_bytes()
    if failure == "commit_without_file":
        path.unlink()
    conn = _mod.get_connection(addon, profile)
    tables = ("stats", "stats_daily_history", "reading_page_history", "video_watch_history")

    def snapshot():
        return [conn.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall() for table in tables]

    db_before = snapshot()
    delete = {"daily": delete_daily_stats, "lifetime": delete_lifetime_stats, "all": delete_all_stats}[scope]
    with monkeypatch.context() as fault:
        if failure == "file":
            # Fail only at publication of the canonical result.
            publish = "unlink" if scope == "all" else "replace"
            original = getattr(os, publish)

            def fail_publish(*args, **kwargs):
                target = args[0] if publish == "unlink" else args[1]
                if os.fspath(target) == os.fspath(path):
                    raise PermissionError("canonical file unavailable")
                return original(*args, **kwargs)

            fault.setattr(os, publish, fail_publish)
        else:
            table = "stats" if scope == "lifetime" else "video_watch_history"
            body = "SELECT RAISE(ABORT, 'injected write failure')"
            if failure.startswith("commit"):
                conn.execute("PRAGMA foreign_keys=ON")
                conn.execute("CREATE TABLE required_row(id INTEGER PRIMARY KEY)")
                conn.execute("CREATE TABLE deferred_row(id REFERENCES required_row(id) DEFERRABLE INITIALLY DEFERRED)")
                body = "INSERT INTO deferred_row VALUES(1)"
            conn.execute(f"CREATE TRIGGER fail_delete AFTER DELETE ON {table} BEGIN {body}; END")
            conn.commit()
        with pytest.raises((sqlite3.Error, PermissionError)):
            delete(addon, profile)
    assert not conn.in_transaction
    if failure == "commit_without_file":
        assert not path.exists()
    else:
        assert path.read_bytes() == before
    assert not list(path.parent.glob(f".{path.name}.*.tmp"))
    assert snapshot() == db_before
    if failure != "file":
        conn.execute("DROP TRIGGER fail_delete")
        conn.commit()

    delete(addon, profile)
    saved = load_stats(addon, profile)
    assert _mod._load_stats_from_db(addon, profile) == saved
    if scope == "all":
        assert not path.exists() and snapshot() == [[], [], [], []]
    elif scope == "daily":
        assert "daily" not in saved and "lifetime" in saved
        assert snapshot()[1:] == [[], [], []]
    else:
        assert "lifetime" not in saved and "daily" in saved
        assert snapshot()[2:] == db_before[2:]


@pytest.mark.parametrize("scope", ["daily", "lifetime"])
def test_partial_delete_requires_readable_fallback_when_file_is_missing(tmp_path, scope):
    addon, profile = str(tmp_path), "Fallback"
    StatsManager(addon, profile).record(make_result(card=7), "daily")
    path = _mod._get_stats_path(addon, profile)
    path.unlink()
    conn = _mod.get_connection(addon, profile)
    before = conn.execute("SELECT * FROM stats").fetchall()

    def deny_fallback(action, table, *args):
        if action == sqlite3.SQLITE_READ and table == "stats":
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    conn.set_authorizer(deny_fallback)
    try:
        with pytest.raises(sqlite3.DatabaseError):
            (delete_daily_stats if scope == "daily" else delete_lifetime_stats)(addon, profile)
    finally:
        conn.set_authorizer(None)
    assert not path.exists()
    assert conn.execute("SELECT * FROM stats").fetchall() == before


class TestRecordTimeOnly:
    @pytest.mark.parametrize("canonical", ["missing", "corrupt"])
    def test_review_waits_for_readable_prior_state_then_records_once_on_retry(self, tmp_path, canonical):
        addon, profile = str(tmp_path), "Fallback"
        manager = StatsManager(addon, profile)
        result = SimpleNamespace(card=7, card_type="items", tag=None, mode="random", review_seconds=12)
        manager.record(result, "daily")
        path = _mod._get_stats_path(addon, profile)
        if canonical == "missing":
            path.unlink()
        else:
            path.write_bytes(b"{partial")
        conn = _mod.get_connection(addon, profile)
        original = conn.execute("SELECT * FROM stats ORDER BY scope").fetchall()
        conn.set_authorizer(lambda action, table, *_:
                            sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_READ and table == "stats" else sqlite3.SQLITE_OK)
        try:
            with pytest.raises(sqlite3.DatabaseError):
                manager.record(result, "daily")
        finally:
            conn.set_authorizer(None)
        assert (path.read_bytes() if path.exists() else None) == (None if canonical == "missing" else b"{partial")
        assert conn.execute("SELECT * FROM stats ORDER BY scope").fetchall() == original
        manager.record(result, "daily")
        assert _mod.load_stats(addon, profile)["lifetime"]["type"] == {"items": 2}
        assert manager.session_time["type"] == {"items": 24}

    def test_records_time_for_valid_card(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="topics", tag="health", mode="random")
        result.card = 42
        result.review_seconds = 0  # not used by record_time_only
        sm.record_time_only(result, 30.0)
        assert sm.daily_time["type"].get("topics", 0) == 30.0
        assert sm.lifetime_time["type"].get("topics", 0) == 30.0
        assert sm.session_time["type"].get("topics", 0) == 30.0

    def test_does_nothing_when_card_is_none(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card=None)
        sm.record_time_only(result, 30.0)
        assert sm.session_time == {"type": {}, "tags": {}}

    def test_does_nothing_for_zero_seconds(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result()
        sm.record_time_only(result, 0.0)
        assert sm.session_time == {"type": {}, "tags": {}}

    def test_saves_to_disk(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result()
        sm.record_time_only(result, 15.0)
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        assert stats_file.exists()

    def test_accumulates_time(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="topics", tag="health", mode="random")
        sm.record_time_only(result, 10.0)
        sm.record_time_only(result, 5.0)
        assert sm.lifetime_time["type"]["topics"] == 15.0

    def test_records_pdf_and_epub_time_under_concrete_types(self, tmp_path):
        sm = StatsManager(str(tmp_path), "TestProfile")
        sm.record_time_only(make_result(card_type="pdf", tag=None), 10.0)
        sm.record_time_only(make_result(card_type="epub", tag=None), 20.0)

        assert sm.daily_time["type"] == {"pdf": 10.0, "epub": 20.0}
        assert sm.lifetime_time["type"] == {"pdf": 10.0, "epub": 20.0}


class TestTopicItemTagBreakdown:
    @pytest.mark.parametrize("card_type,study_kind,tag,seconds", [
        ("topics", "topics", "history", 12.5),
        ("epub", "items", "reading", 8.0),
        ("pdf", "topics", None, 4.0),
        ("items", "items", "__no_tags__", 0.0),
    ])
    def test_combined_review_events_preserve_separate_aggregate_and_breakdown_results(
        self, tmp_path, monkeypatch, card_type, study_kind, tag, seconds,
    ):
        monkeypatch.setattr(_mod, "_effective_date", lambda _day_end="04:00": "2026-10-25")
        result = SimpleNamespace(card=7, card_type=card_type, tag=tag, mode="random", review_seconds=0.0)
        legacy = StatsManager(str(tmp_path), "legacy")
        combined = StatsManager(str(tmp_path), "combined")

        legacy.record_time_only(result, seconds)
        record_tag_breakdown(str(tmp_path), "legacy", study_kind=study_kind, tag=tag,
                             include_count=False, seconds=seconds)
        legacy.record(result, "daily")
        record_tag_breakdown(str(tmp_path), "legacy", study_kind=study_kind, tag=tag,
                             include_count=True, seconds=0.0)

        combined.record_time_only(result, seconds, study_kind=study_kind)
        combined.record(result, "daily", study_kind=study_kind)

        assert load_stats(str(tmp_path), "combined") == load_stats(str(tmp_path), "legacy")
        assert combined.session_time == legacy.session_time
        assert combined.daily == legacy.daily
        assert combined.lifetime == legacy.lifetime
        for query in (
            "SELECT scope,date,data FROM stats ORDER BY scope",
            "SELECT logical_date,counts_json,seconds_json FROM stats_daily_history ORDER BY logical_date",
        ):
            assert _mod.get_connection(str(tmp_path), "combined").execute(query).fetchall() == (
                _mod.get_connection(str(tmp_path), "legacy").execute(query).fetchall()
            )

    def test_failed_combined_event_keeps_totals_and_breakdown_at_the_same_revision(
        self, tmp_path, monkeypatch,
    ):
        manager = StatsManager(str(tmp_path), "Synthetic")
        result = SimpleNamespace(
            card=7, card_type="topics", tag="history", mode="random", review_seconds=12.0,
        )
        manager.record(result, "daily", study_kind="topics")
        before = load_stats(str(tmp_path), "Synthetic")
        connection = _mod.get_connection(str(tmp_path), "Synthetic")
        mirror = connection.execute("SELECT scope,date,data FROM stats ORDER BY scope").fetchall()
        replace = _mod.os.replace

        def fail_replace(*_args):
            raise OSError("synthetic atomic replace failure")

        monkeypatch.setattr(_mod.os, "replace", fail_replace)
        with pytest.raises(OSError, match="atomic replace failure"):
            manager.record(result, "daily", study_kind="topics")
        assert load_stats(str(tmp_path), "Synthetic") == before
        assert connection.execute("SELECT scope,date,data FROM stats ORDER BY scope").fetchall() == mirror
        assert list((tmp_path / "user_files" / "Synthetic").glob("*.tmp")) == []

        monkeypatch.setattr(_mod.os, "replace", replace)
        manager.record(result, "daily", study_kind="topics")
        after = load_stats(str(tmp_path), "Synthetic")
        assert after["lifetime"]["type"] == {"topics": 2}
        assert after["tag_breakdown"]["lifetime"]["counts"]["topics"] == {"history": 2}
        assert after["time"]["lifetime"]["type"] == {"topics": 24.0}
        assert after["tag_breakdown"]["lifetime"]["seconds"]["topics"] == {"history": 24.0}

    def test_records_daily_and_lifetime_time_and_card_counts_by_kind_and_tag(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.setattr(_mod, "_effective_date", lambda _day_end: "2026-10-06")

        record_tag_breakdown(
            str(tmp_path),
            "TestProfile",
            study_kind="topics",
            tag="history",
            include_count=True,
            seconds=42.5,
            day_end_time="04:00",
        )
        record_tag_breakdown(
            str(tmp_path),
            "TestProfile",
            study_kind="items",
            tag=None,
            include_count=True,
            seconds=18.0,
            day_end_time="04:00",
        )

        saved = load_stats(str(tmp_path), "TestProfile")["tag_breakdown"]
        assert saved["daily"] == {
            "date": "2026-10-06",
            "counts": {"topics": {"history": 1}, "items": {"(untagged)": 1}},
            "seconds": {
                "topics": {"history": 42.5},
                "items": {"(untagged)": 18.0},
            },
        }
        assert saved["lifetime"]["counts"] == saved["daily"]["counts"]
        assert saved["lifetime"]["seconds"] == saved["daily"]["seconds"]

    def test_normal_stats_updates_preserve_the_joint_tag_breakdown(self, tmp_path):
        record_tag_breakdown(
            str(tmp_path),
            "TestProfile",
            study_kind="items",
            tag="history",
            include_count=True,
            seconds=0,
        )

        manager = StatsManager(str(tmp_path), "TestProfile")
        manager.record(make_result(card_type="items", tag=None), "daily")

        saved = load_stats(str(tmp_path), "TestProfile")
        assert saved["tag_breakdown"]["daily"]["counts"]["items"] == {
            "history": 1
        }
        assert saved["tag_breakdown"]["lifetime"]["counts"]["items"] == {
            "history": 1
        }

    def test_rebuilds_today_from_anki_revlog_rows_and_current_card_tags(
        self, monkeypatch
    ):
        monkeypatch.setattr(
            _mod,
            "_logical_day_bounds_ms",
            lambda _day_end: (1000, 2000),
        )

        topic_note = SimpleNamespace(tags=["topic", "history"])
        item_note = SimpleNamespace(tags=["item", "vocabulary"])
        cards = {
            10: SimpleNamespace(id=10, note=lambda: topic_note),
            20: SimpleNamespace(id=20, note=lambda: item_note),
        }

        class FakeDb:
            def all(self, query, *args):
                assert "FROM revlog" in query
                assert "GROUP BY cid" in query
                assert args == (1000, 2000, 10_000)
                return [(10, 2), (20, 1)]

        collection = SimpleNamespace(
            db=FakeDb(),
            get_card=lambda cid: cards[cid],
        )
        classifier = SimpleNamespace(
            topic_tags=frozenset({"topic"}),
            item_tags=frozenset({"item"}),
        )

        rebuilt = _mod.daily_tag_breakdown_from_collection(
            collection,
            "04:00",
            classifier=classifier,
            topic_predicate=lambda card, **_kwargs: card.id == 10,
        )

        assert rebuilt == {
            "counts": {
                "topics": {"history": 2},
                "items": {"vocabulary": 1},
            },
            "seconds": {"topics": {}, "items": {}},
        }

    @pytest.mark.parametrize("days", [7, 30, 365])
    def test_period_pies_count_reviews_within_the_selected_logical_days(self, monkeypatch, days):
        today = date(2026, 10, 13)
        monkeypatch.setattr(_mod, "_effective_date", lambda _: today.isoformat())
        monkeypatch.setattr(_mod, "_PERIOD_REVIEW_BATCH_SIZE", 2)
        start, _ = _mod._logical_date_bounds_ms(today - timedelta(days=days - 1), "04:00")
        _, end = _mod._logical_date_bounds_ms(today, "04:00")
        cards = {
            10: SimpleNamespace(id=10, note=lambda: SimpleNamespace(tags=["topic", "history"])),
            20: SimpleNamespace(id=20, note=lambda: SimpleNamespace(tags=["item"])),
        }
        with sqlite3.connect(":memory:") as conn:
            conn.execute("CREATE TABLE revlog (id INTEGER PRIMARY KEY, cid INTEGER)")
            conn.executemany("INSERT INTO revlog VALUES (?, ?)", [
                (start - 1, 10), (start, 10), (start + 1, 20),
                (start + 2, 99), (end - 1, 10), (end, 20),
            ])
            collection = SimpleNamespace(
                db=SimpleNamespace(all=lambda sql, *params: conn.execute(sql, params).fetchall()),
                get_card=cards.__getitem__,
            )
            result = _mod.period_tag_breakdown_from_collection(
                collection, "04:00", days=days,
                classifier=SimpleNamespace(topic_tags={"topic"}, item_tags={"item"}),
                topic_predicate=lambda card, **_: card.id == 10,
            )

        assert result["counts"] == {"topics": {"history": 2}, "items": {_mod.UNTAGGED_STATS_TAG: 1}}

    def test_rejects_unknown_kind_and_normalizes_hostile_breakdown_values(
        self, tmp_path
    ):
        with pytest.raises(ValueError, match="study_kind"):
            record_tag_breakdown(
                str(tmp_path),
                "TestProfile",
                study_kind="pdf",
                tag="reading",
                include_count=True,
                seconds=5,
            )

        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        stats_file.write_text(
            json.dumps(
                {
                    "tag_breakdown": {
                        "daily": {
                            "date": _effective_date(),
                            "counts": {
                                "topics": {"ok": "2", "bad": -1},
                                "items": {"x" * 129: 9},
                                "other": {"leak": 2},
                            },
                            "seconds": {
                                "topics": {"ok": "12.5", "bad": "nan"},
                                "items": {},
                            },
                        },
                        "lifetime": {"counts": {}, "seconds": {}},
                    }
                }
            ),
            encoding="utf-8",
        )

        normalized = load_stats(str(tmp_path), "TestProfile")["tag_breakdown"]
        assert normalized["daily"]["counts"] == {
            "topics": {"ok": 2},
            "items": {},
        }
        assert normalized["daily"]["seconds"] == {
            "topics": {"ok": 12.5},
            "items": {},
        }


class TestDailyTimeLoading:
    def test_loads_todays_daily_time(self, tmp_path):
        """If the file contains today's daily_time, it should be loaded."""
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        time_block = {"type": {"topics": 120.0}, "tags": {"health": 60.0}}
        data = {
            "daily": {"date": _effective_date(), "counts": _empty()},
            "lifetime": _empty(),
            "time": {
                "daily": {"date": _effective_date(), "seconds": time_block},
                "lifetime": {"type": {}, "tags": {}},
            },
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")
        sm = StatsManager(str(tmp_path), "TestProfile")
        assert sm.daily_time == time_block

    def test_resets_daily_time_on_date_mismatch(self, tmp_path):
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.parent.mkdir(parents=True)
        data = {
            "daily": {"date": _effective_date(), "counts": _empty()},
            "lifetime": _empty(),
            "time": {
                "daily": {"date": "2000-01-01", "seconds": {"type": {"topics": 5}, "tags": {}}},
                "lifetime": {"type": {}, "tags": {}},
            },
        }
        stats_file.write_text(json.dumps(data), encoding="utf-8")
        sm = StatsManager(str(tmp_path), "TestProfile")
        assert sm.daily_time == {"type": {}, "tags": {}}


class TestStatsExport:
    def test_db_export_preserves_full_stats_shape_with_time(self, tmp_path):
        import db as _db

        stats = {
            "daily": {"date": _effective_date(), "counts": _empty()},
            "lifetime": _empty(),
            "time": {
                "daily": {
                    "date": _effective_date(),
                    "seconds": {"type": {"pdf": 12.0}, "tags": {}},
                },
                "lifetime": {"type": {"epub": 30.0}, "tags": {"reading": 30.0}},
            },
        }

        save_stats(str(tmp_path), "TestProfile", stats)

        exported = json.loads(_db.export_stats_json(str(tmp_path), "TestProfile"))
        assert exported["time"]["daily"]["seconds"]["type"] == {"pdf": 12.0}
        assert exported["time"]["lifetime"]["type"] == {"epub": 30.0}


class TestDailyHistory:
    def test_records_unique_pdf_and_epub_pages_per_logical_day(self, tmp_path, monkeypatch):
        monkeypatch.setattr(_mod, "_effective_date", lambda _day_end: "2026-04-23")

        assert _mod.record_reading_page(
            str(tmp_path), "TestProfile", "pdf", 10, 4
        ) is True
        assert _mod.record_reading_page(
            str(tmp_path), "TestProfile", "pdf", 10, 4
        ) is False
        assert _mod.record_reading_page(
            str(tmp_path), "TestProfile", "pdf", 10, 5
        ) is True
        assert _mod.record_reading_page(
            str(tmp_path), "TestProfile", "epub", 20, 1
        ) is True

        history = _mod.load_daily_history(
            str(tmp_path), "TestProfile", days=1, end_date="2026-04-23"
        )

        assert history == [
            {
                "date": "2026-04-23",
                "counts": _empty(),
                "seconds": {"type": {}, "tags": {}},
                "reading": {"pdf_pages": 2, "epub_pages": 1, "pages": 3},
            }
        ]

    def test_history_preserves_daily_topic_item_counts_and_time_across_rollover(
        self, tmp_path, monkeypatch
    ):
        current_day = {"value": "2026-04-21"}
        monkeypatch.setattr(
            _mod, "_effective_date", lambda _day_end: current_day["value"]
        )
        manager = StatsManager(str(tmp_path), "TestProfile")

        topic = make_result(card_type="topics", tag="reading", mode="priority")
        topic.review_seconds = 30.0
        manager.record(topic, "daily")

        current_day["value"] = "2026-04-23"
        item = make_result(card_type="items", tag="reading", mode="random")
        item.review_seconds = 60.0
        manager.record(item, "daily")

        history = _mod.load_daily_history(
            str(tmp_path), "TestProfile", days=3, end_date="2026-04-23"
        )

        assert [row["date"] for row in history] == [
            "2026-04-21",
            "2026-04-22",
            "2026-04-23",
        ]
        assert history[0]["counts"]["type"] == {"topics": 1}
        assert history[0]["seconds"]["type"] == {"topics": 30.0}
        assert history[1]["counts"] == _empty()
        assert history[2]["counts"]["type"] == {"items": 1}
        assert history[2]["seconds"]["type"] == {"items": 60.0}

    @pytest.mark.parametrize(
        "document_type,card_id,page_number",
        [
            ("web", 1, 1),
            ("pdf", 0, 1),
            ("epub", 1, 0),
            ("pdf", True, 1),
        ],
    )
    def test_page_history_rejects_invalid_or_unsupported_input(
        self, tmp_path, document_type, card_id, page_number
    ):
        with pytest.raises(ValueError):
            _mod.record_reading_page(
                str(tmp_path),
                "TestProfile",
                document_type,
                card_id,
                page_number,
            )

    @pytest.mark.parametrize("days", [0, -1, 3661, True])
    def test_history_query_is_strictly_bounded(self, tmp_path, days):
        with pytest.raises(ValueError):
            _mod.load_daily_history(
                str(tmp_path), "TestProfile", days=days, end_date="2026-04-23"
            )

    def test_delete_today_removes_daily_history_and_page_rows(self, tmp_path, monkeypatch):
        monkeypatch.setattr(_mod, "_effective_date", lambda _day_end: "2026-04-23")
        manager = StatsManager(str(tmp_path), "TestProfile")
        result = make_result(card_type="topics")
        result.review_seconds = 10.0
        manager.record(result, "daily")
        _mod.record_reading_page(str(tmp_path), "TestProfile", "pdf", 10, 2)

        delete_daily_stats(str(tmp_path), "TestProfile")

        row = _mod.load_daily_history(
            str(tmp_path), "TestProfile", days=1, end_date="2026-04-23"
        )[0]
        assert row["counts"] == _empty()
        assert row["seconds"] == {"type": {}, "tags": {}}
        assert row["reading"] == {"pdf_pages": 0, "epub_pages": 0, "pages": 0}

    def test_delete_today_before_first_review_preserves_yesterdays_activity(self, tmp_path, monkeypatch):
        addon, profile = str(tmp_path), "TestProfile"
        monkeypatch.setattr(_mod, "_effective_date", lambda _: "2026-04-22")
        manager = StatsManager(addon, profile)
        result = make_result()
        result.review_seconds = 12.0
        manager.record(result, "daily", study_kind="topics")
        _mod.record_reading_page(addon, profile, "pdf", 10, 1)
        _mod.record_video_watch(addon, profile, 20, 19.0)
        previous = _mod.load_daily_history(addon, profile, days=1)[0]
        aggregates = load_stats(addon, profile)

        monkeypatch.setattr(_mod, "_effective_date", lambda _: "2026-04-23")
        _mod.record_reading_page(addon, profile, "epub", 11, 1)
        _mod.record_video_watch(addon, profile, 21, 11.0)
        delete_daily_stats(addon, profile)

        yesterday, today = _mod.load_daily_history(addon, profile, days=2)
        assert yesterday == previous
        assert today["reading"]["pages"] == 0
        assert _mod.load_media_activity(addon, profile)["video_watch_seconds"] == 19.0
        assert load_stats(addon, profile) == aggregates


class TestStatisticsGoalsAndCsv:
    def test_daily_goals_are_normalized_and_profile_scoped(self, tmp_path):
        saved = _mod.set_statistics_goals(
            str(tmp_path),
            "ProfileA",
            {"cards": "25", "pages": -3, "minutes": 45.5, "unknown": 99},
            now=123,
        )

        assert saved == {"cards": 25.0, "pages": 0.0, "minutes": 45.5}
        assert _mod.get_statistics_goals(str(tmp_path), "ProfileA") == saved
        assert _mod.get_statistics_goals(str(tmp_path), "ProfileB") == {
            "cards": 0.0,
            "pages": 0.0,
            "minutes": 0.0,
        }

    def test_daily_history_csv_is_stable_numeric_and_zero_filled(self):
        text = _mod.daily_history_csv(
            [
                {
                    "date": "2026-04-23",
                    "counts": {
                        "type": {"topics": 2, "items": 3, "pdf": 1},
                        "tags": {},
                        "mode": {"priority": 4, "random": 2},
                    },
                    "seconds": {"type": {"topics": 75}, "tags": {}},
                    "reading": {"pdf_pages": 4, "epub_pages": 2},
                }
            ]
        )

        assert text.splitlines() == [
            "date,total_cards,topics,items,other_cards,pdf_pages,epub_pages,total_pages,study_seconds,priority_cards,random_cards",
            "2026-04-23,6,2,3,1,4,2,6,75,4,2",
        ]

    def test_export_includes_only_recorded_history_days(self, tmp_path, monkeypatch):
        monkeypatch.setattr(_mod, "_effective_date", lambda _day_end: "2026-04-23")
        _mod.record_reading_page(str(tmp_path), "TestProfile", "epub", 10, 7)

        exported = _mod.export_stats_data(
            str(tmp_path), "TestProfile", history_days=30, day_end_time="04:00"
        )

        assert exported["history"]["daily"] == [
            {
                "date": "2026-04-23",
                "counts": _empty(),
                "seconds": {"type": {}, "tags": {}},
                "reading": {"pdf_pages": 0, "epub_pages": 1, "pages": 1},
            }
        ]

    def test_page_history_is_strictly_profile_scoped(self, tmp_path, monkeypatch):
        monkeypatch.setattr(_mod, "_effective_date", lambda _day_end: "2026-04-23")
        _mod.record_reading_page(str(tmp_path), "ProfileA", "pdf", 10, 1)

        first = _mod.load_daily_history(
            str(tmp_path), "ProfileA", days=1, end_date="2026-04-23"
        )[0]
        second = _mod.load_daily_history(
            str(tmp_path), "ProfileB", days=1, end_date="2026-04-23"
        )[0]

        assert first["reading"]["pdf_pages"] == 1
        assert second["reading"]["pdf_pages"] == 0

    def test_concurrent_duplicate_page_events_insert_once(self, tmp_path, monkeypatch):
        monkeypatch.setattr(_mod, "_effective_date", lambda _day_end: "2026-04-23")

        def record(_index):
            return _mod.record_reading_page(
                str(tmp_path), "TestProfile", "epub", 20, 3
            )

        with ThreadPoolExecutor(max_workers=4) as executor:
            inserted = list(executor.map(record, range(12)))

        assert inserted.count(True) == 1
        assert inserted.count(False) == 11
        assert _mod.load_daily_history(
            str(tmp_path), "TestProfile", days=1, end_date="2026-04-23"
        )[0]["reading"]["epub_pages"] == 1

    def test_malformed_history_payload_fails_closed_but_keeps_page_counts(self, tmp_path):
        conn = _mod.get_connection(str(tmp_path), "TestProfile")
        conn.execute(
            "INSERT INTO stats_daily_history "
            "(logical_date, counts_json, seconds_json, updated_at) "
            "VALUES ('2026-04-23', '{broken', '[1, 2]', 1)"
        )
        conn.execute(
            "INSERT INTO reading_page_history "
            "(logical_date, document_type, card_id, page_number, recorded_at) "
            "VALUES ('2026-04-23', 'pdf', 10, 2, 1)"
        )
        conn.commit()

        row = _mod.load_daily_history(
            str(tmp_path), "TestProfile", days=1, end_date="2026-04-23"
        )[0]

        assert row["counts"] == _empty()
        assert row["seconds"] == {"type": {}, "tags": {}}
        assert row["reading"] == {"pdf_pages": 1, "epub_pages": 0, "pages": 1}


def test_media_activity_counts_unique_pages_and_distinct_watched_videos_by_scope(tmp_path, monkeypatch):
    monkeypatch.setattr(_mod, "_effective_date", lambda _cutoff: "2026-10-14")
    addon = str(tmp_path)
    profile = "TestProfile"
    _mod.record_reading_page(addon, profile, "pdf", 11, 1)
    _mod.record_reading_page(addon, profile, "pdf", 11, 1)
    _mod.record_reading_page(addon, profile, "epub", 12, 3)
    _mod.record_video_watch(addon, profile, 21, 31.5)
    _mod.record_video_watch(addon, profile, 21, 28.5)
    _mod.record_video_watch(addon, profile, 22, 30)

    monkeypatch.setattr(_mod, "_effective_date", lambda _cutoff: "2026-10-15")
    _mod.record_reading_page(addon, profile, "pdf", 11, 2)
    _mod.record_video_watch(addon, profile, 21, 15)

    assert _mod.load_media_activity(addon, profile, days=1) == {
        "pdf_pages": 1, "epub_pages": 0, "pages": 1,
        "videos_watched": 1, "video_watch_seconds": 15.0,
    }
    assert _mod.load_media_activity(addon, profile, days=2) == {
        "pdf_pages": 2, "epub_pages": 1, "pages": 3,
        "videos_watched": 2, "video_watch_seconds": 105.0,
    }
    assert _mod.load_media_activity(addon, profile) == _mod.load_media_activity(
        addon, profile, days=2
    )
    assert _mod.load_media_activity(addon, "OtherProfile", days=2)["pages"] == 0
    assert _mod.load_media_activity(addon, "OtherProfile", days=2)["videos_watched"] == 0

    _mod.delete_daily_stats(addon, profile)
    assert _mod.load_media_activity(addon, profile, days=1) == {
        "pdf_pages": 0, "epub_pages": 0, "pages": 0,
        "videos_watched": 0, "video_watch_seconds": 0.0,
    }
    assert _mod.load_media_activity(addon, profile)["video_watch_seconds"] == 90.0
    _mod.delete_all_stats(addon, profile)
    assert _mod.load_media_activity(addon, profile)["video_watch_seconds"] == 0.0


@pytest.mark.parametrize("card_id, seconds", [(0, 1), (-1, 1), (True, 1), (1, 0), (1, -1), (1, float("nan")), (1, 999)])
def test_video_watch_rejects_invalid_samples_without_writing(tmp_path, card_id, seconds):
    with pytest.raises(ValueError):
        _mod.record_video_watch(str(tmp_path), "TestProfile", card_id, seconds)
    assert _mod.load_media_activity(str(tmp_path), "TestProfile")["videos_watched"] == 0


class TestStatisticsPersistenceHardening:
    def test_normalization_rejects_oversized_control_keys_and_bounds_maps(self):
        tags = {f"tag-{index:03d}": 1 for index in range(600)}
        tags["x" * 129] = 1
        tags["line\nbreak"] = 1

        normalized = _mod._normalize_counts_block(
            {"type": {}, "tags": tags, "mode": {}}
        )

        assert len(normalized["tags"]) == 512
        assert "x" * 129 not in normalized["tags"]
        assert "line\nbreak" not in normalized["tags"]

    def test_corrupt_canonical_file_recovers_from_database_mirror(self, tmp_path):
        expected = {
            "daily": {
                "date": "2026-04-23",
                "counts": {"type": {"topics": 2}, "tags": {}, "mode": {}},
            },
            "lifetime": {"type": {"topics": 2}, "tags": {}, "mode": {}},
        }
        save_stats(str(tmp_path), "TestProfile", expected)
        stats_file = tmp_path / "user_files" / "TestProfile" / "custom_learn_stats.json"
        stats_file.write_text("{broken", encoding="utf-8")

        assert load_stats(str(tmp_path), "TestProfile") == expected

    def test_failed_database_mirror_rolls_back_and_leaves_connection_usable(self, tmp_path):
        original = {
            "daily": {
                "date": "2026-04-23",
                "counts": {"type": {"topics": 1}, "tags": {}, "mode": {}},
            },
            "lifetime": {"type": {"topics": 1}, "tags": {}, "mode": {}},
        }
        save_stats(str(tmp_path), "TestProfile", original)
        conn = _mod.get_connection(str(tmp_path), "TestProfile")
        conn.execute(
            "CREATE TRIGGER reject_stats_update BEFORE UPDATE ON stats "
            "BEGIN SELECT RAISE(ABORT, 'simulated mirror failure'); END"
        )
        conn.commit()

        updated = {
            "daily": {
                "date": "2026-04-23",
                "counts": {"type": {"topics": 9}, "tags": {}, "mode": {}},
            },
            "lifetime": {"type": {"topics": 9}, "tags": {}, "mode": {}},
        }
        save_stats(str(tmp_path), "TestProfile", updated)

        assert conn.in_transaction is False
        mirrored = json.loads(
            conn.execute("SELECT data FROM stats WHERE scope = 'daily'").fetchone()[0]
        )
        assert mirrored["type"]["topics"] == 1

        conn.execute("DROP TRIGGER reject_stats_update")
        conn.commit()
        save_stats(str(tmp_path), "TestProfile", updated)
        mirrored = json.loads(
            conn.execute("SELECT data FROM stats WHERE scope = 'daily'").fetchone()[0]
        )
        assert mirrored["type"]["topics"] == 9

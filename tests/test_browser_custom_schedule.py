"""Browser custom rules partition by profile, and each multi-card edit is atomic."""

import ast
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import subprocess
import sys
from textwrap import dedent
from threading import Barrier
from types import SimpleNamespace

import custom_schedule
import db
import pytest


RULE = dict(mode="one_time", interval_unit="days", interval_value=2)


def run_native_schedule_dialog(tmp_path, assertions):
    setup = dedent("""
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path.cwd()))
        from aqt.qt import QApplication
        from backend import db
        from backend.i18n import t
        from frontend.custom_schedule_dialog import CustomScheduleDialog

        addon, profile = sys.argv[1], "Dialog"
        app = QApplication([])
    """)
    result = subprocess.run(
        [sys.executable, "-c", setup + dedent(assertions), str(tmp_path)], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"}, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_dialog_distinguishes_a_shared_rule_from_partially_scheduled_cards(tmp_path):
    run_native_schedule_dialog(tmp_path, """
        ids = list(range(1, 1002))
        db.set_custom_schedule_rules(addon, profile, ids, mode="fixed_repeat",
                                     interval_value=17, interval_unit="days")
        def inspect(cards):
            dialog = CustomScheduleDialog(addon, cards, profile=profile)
            return dialog._current_rule_label.text(), dialog._clear_btn.isEnabled(), dialog.selected_rule

        assert inspect([1002])[:2] == (t("admin_schedule_none"), False)
        text, clear, rule = inspect(ids)
        assert "17" in text and clear and rule["interval_value"] == 17
        assert inspect(ids + [1002])[:2] == (t("admin_schedule_mixed"), True)
        assert inspect([1002] * 900 + [1])[:2] == (t("admin_schedule_mixed"), True)
        db.set_custom_schedule_rule(addon, profile, ids[-1], mode="fixed_repeat", interval_value=8)
        assert inspect(ids)[:2] == (t("admin_schedule_mixed"), True)
        db.set_custom_schedule_rule(addon, profile, ids[-1], enabled=False)
        assert inspect([ids[-1]])[:2] == (t("admin_schedule_current", rule=t("common_off")), True)
        db.close_connection()
    """)


def test_dialog_restores_the_saved_preset_label_even_after_it_is_removed_from_settings(tmp_path):
    run_native_schedule_dialog(tmp_path, """
        for config in ({}, {"custom_schedule_presets": [
                {"label": "Moje čitanje", "interval_value": 8, "interval_unit": "weeks"}]}):
            db.set_custom_schedule_rule(addon, profile, 1, interval_value=8,
                                        interval_unit="weeks", preset_label="Moje čitanje")
            dialog = CustomScheduleDialog(addon, [1], profile=profile, config=config)
            assert dialog.selected_rule["preset_label"] == "Moje čitanje"
            assert dialog._preset_combo.currentText() == "Moje čitanje"
            dialog._interval_spin.setValue(9)
            assert dialog.selected_rule["preset_label"] == ""
            dialog._preset_combo.setCurrentIndex(0)
            dialog._interval_spin.setValue(8)
            assert dialog.selected_rule["preset_label"] == ""
        db.close_connection()
    """)


def load_browser_action(namespace):
    path = Path(__file__).resolve().parents[1] / "__init__.py"
    node = next(node for node in ast.parse(path.read_text()).body
                if isinstance(node, ast.FunctionDef) and node.name == "_open_custom_schedule_dialog")
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), namespace)
    return namespace[node.name]


@pytest.fixture
def storage(tmp_path, monkeypatch):
    addon, profile = str(tmp_path), "Original"
    monkeypatch.setattr(custom_schedule, "_ADDON_DIR", addon)
    monkeypatch.setattr(custom_schedule, "_active_profile", lambda: profile)
    yield addon, profile, db.get_connection(addon, profile)
    db.close_connection(addon, profile)
    db.close_connection(addon, "Replacement")


def test_bulk_edit_commits_once_and_recreates_monotonic_versions(storage):
    addon, profile, conn = storage
    db.set_custom_schedule_rule(addon, profile, 2, mode="fixed_repeat", created_at=123)
    db.set_custom_schedule_rule(addon, profile, 4)
    db.clear_custom_schedule_rule(addon, profile, 4)
    ids = [*range(1, 1003), 2]
    statements = []
    conn.set_trace_callback(statements.append)
    try:
        assert custom_schedule.save_custom_schedule_rule(ids, **RULE) == 1002
        assert statements.count("COMMIT") == 1
        assert len(statements) < 20
        saved = db.get_custom_schedule_rules(addon, profile, ids)
        assert {key: saved[key]["revision"] for key in (1, 2, 4)} == {1: 1, 2: 2, 4: 2}
        assert saved[2]["created_at"] == 123
        statements.clear()
        assert custom_schedule.clear_custom_schedule_rules(ids) == 1002
        assert statements.count("COMMIT") == 1
        assert len(statements) < 10
    finally:
        conn.set_trace_callback(None)
    assert db.get_custom_schedule_rules(addon, profile, ids) == {}
    assert db.set_custom_schedule_rule(addon, profile, 2)["revision"] == 3


def test_dialog_reads_one_snapshot_and_preserves_the_callers_transaction(storage, monkeypatch):
    addon, profile, conn = storage
    db.set_custom_schedule_rules(addon, profile, [1, 2], **RULE)
    monkeypatch.setattr(db, "_SQL_VARIABLE_CHUNK_SIZE", 1)
    pathname = conn.execute("PRAGMA database_list").fetchone()[2]
    other = sqlite3.connect(pathname)
    reads = []

    def change_between_pages(statement):
        if statement.startswith("WITH selected"):
            reads.append(statement)
            if len(reads) == 2:
                with other:
                    other.execute("UPDATE custom_schedule_rules SET interval_value=9 WHERE card_id=2")
    try:
        conn.set_trace_callback(change_between_pages)
        has_rules, shared = db.get_custom_schedule_selection(addon, profile, [1, 2])
        assert has_rules and shared["interval_value"] == 2 and len(reads) == 2
        conn.set_trace_callback(None)
        assert db.get_custom_schedule_selection(addon, profile, [1, 2]) == (True, None)

        conn.execute("UPDATE custom_schedule_rules SET interval_value=10")
        assert db.get_custom_schedule_selection(addon, profile, [1, 2])[1]["interval_value"] == 10
        conn.rollback()
        assert other.execute("SELECT interval_value FROM custom_schedule_rules ORDER BY card_id").fetchall() == [(2,), (9,)]
    finally:
        conn.set_trace_callback(None)
        other.close()


@pytest.mark.parametrize("operation", ["save", "clear"])
def test_bulk_failure_rolls_back_every_rule_and_revision(storage, monkeypatch, operation):
    addon, profile, conn = storage
    monkeypatch.setattr(db, "_SQL_VARIABLE_CHUNK_SIZE", 2)
    ids = [1, 2, 3, 4]
    if operation == "clear":
        custom_schedule.save_custom_schedule_rule(ids, **RULE)
    before = db.get_custom_schedule_rules(addon, profile, ids)
    versions = "SELECT * FROM custom_schedule_rule_versions ORDER BY card_id"
    before_versions = conn.execute(versions).fetchall()
    event, row = ("INSERT", "NEW") if operation == "save" else ("DELETE", "OLD")
    conn.execute(f"CREATE TEMP TRIGGER block_third BEFORE {event} ON custom_schedule_rules "
                 f"WHEN {row}.card_id=3 BEGIN SELECT RAISE(ABORT, 'simulated failure'); END")
    with pytest.raises(sqlite3.IntegrityError, match="simulated failure"):
        if operation == "save":
            custom_schedule.save_custom_schedule_rule(ids, **RULE)
        else:
            custom_schedule.clear_custom_schedule_rules(ids)
    assert db.get_custom_schedule_rules(addon, profile, ids) == before
    assert conn.execute(versions).fetchall() == before_versions
    assert not conn.in_transaction


def test_concurrent_edits_allocate_distinct_versions_for_the_same_card(storage):
    addon, profile, _ = storage
    barrier = Barrier(2)

    def edit(_worker):
        db.get_connection(addon, profile)
        try:
            barrier.wait(timeout=5)
            return [db.set_custom_schedule_rule(addon, profile, 17)["revision"] for _ in range(20)]
        finally:
            db.close_current_connection(addon, profile)

    with ThreadPoolExecutor(2) as pool:
        revisions = sorted(version for series in pool.map(edit, range(2)) for version in series)
    assert revisions == list(range(1, 41))
    assert db.get_custom_schedule_rule(addon, profile, 17)["revision"] == 40


@pytest.mark.parametrize("clear", [False, True])
@pytest.mark.parametrize("switch", ["profile", "reopen", "generation"])
def test_browser_custom_schedule_rejects_replaced_collection(storage, monkeypatch, clear, switch):
    addon, profile, _ = storage
    main = SimpleNamespace(col=object(), addonManager=None)
    current = [profile]
    announcements = []
    for name in (profile, "Replacement"):
        db.set_custom_schedule_rule(addon, name, 17, mode="fixed_repeat")
    monkeypatch.setattr(custom_schedule, "_active_profile", lambda: current[0])

    def confirm():
        if switch == "profile":
            current[0] = "Replacement"
        if switch == "generation":
            namespace["_profile_generation"] += 1
        else:
            main.col = object()
        return True

    namespace = dict(
        mw=main, _active_profile=lambda: current[0], _ADDON_DIR=addon, _profile_generation=1,
        _load_addon_config=lambda *_: {}, _t=lambda key, **_: key, _tn=lambda key, *_: key,
        tooltip=announcements.append, showInfo=announcements.append,
        CustomScheduleDialog=lambda *_, **kw: SimpleNamespace(
            exec=confirm, clear_requested=clear, apply_now=True, selected_rule=RULE),
        _save_custom_schedule_rule=custom_schedule.save_custom_schedule_rule,
        _clear_custom_schedule_rules=custom_schedule.clear_custom_schedule_rules,
        _apply_custom_schedule_now_to_card=lambda *_args, **_kw: announcements.append("applied"),
        _format_custom_schedule_rule=lambda _: "Rule",
    )
    load_browser_action(namespace)([17, 17])
    assert announcements == []
    for name in (profile, "Replacement"):
        assert db.get_custom_schedule_rule(addon, name, 17)["revision"] == 1


def test_apply_now_stops_after_a_collection_switch_during_manual_scheduling(storage, monkeypatch):
    addon, profile, _ = storage
    main = SimpleNamespace(col=SimpleNamespace(db=SimpleNamespace(scalar=lambda _sql, *ids: len(ids))),
                           addonManager=None)
    original = main.col
    events = []

    work, notifications = [], []
    class Operation:
        def __init__(self, parent, op, success):
            self.op, self.done = op, success

        def with_progress(self):
            return self

        def failure(self, callback):
            return self

        def run_in_background(self):
            work.append(self)
    monkeypatch.setitem(sys.modules, "aqt.operations", SimpleNamespace(
        QueryOp=Operation, on_op_finished=lambda *_: notifications.append(True)))

    def apply(cid, _rule, *, collection, profile, **kwargs):
        assert collection is original
        events.append((cid, profile))
        main.col = object()
        return True

    action = load_browser_action(dict(
        mw=main, _active_profile=lambda: profile, _profile_generation=1, _ADDON_DIR=addon,
        _load_addon_config=lambda *_: {}, _t=lambda key, **_: key, _tn=lambda key, _: key,
        tooltip=events.append, _format_custom_schedule_rule=lambda _: "Rule",
        CustomScheduleDialog=lambda *_, **kw: SimpleNamespace(
            exec=lambda: True, clear_requested=False, apply_now=True, selected_rule=RULE),
        _save_custom_schedule_rule=custom_schedule.save_custom_schedule_rule,
        _apply_custom_schedule_now_to_card=apply, _resolve_topic_card_classifier=lambda cfg: object(),
        _ManualScheduleBatch=lambda *_: SimpleNamespace(saved=0, applied=0),
    ))
    action([1, 2])
    assert events == [] and len(work) == 1
    result = work[0].op(original)
    work[0].done(result)
    assert events == [(1, profile)] and notifications == []


@pytest.mark.parametrize("clear", [False, True])
@pytest.mark.parametrize("outcome", ["success", "missing", "stale"])
def test_background_rule_edits_revalidate_the_collection_and_full_selection(
    storage, monkeypatch, clear, outcome,
):
    addon, profile, _ = storage
    if clear:
        custom_schedule.save_custom_schedule_rule([1, 2], **RULE)
    main = SimpleNamespace(col=SimpleNamespace(db=SimpleNamespace(
        scalar=lambda _sql, *ids: 1 if outcome == "missing" else len(ids))), addonManager=None)
    queued, notices = [], []

    class Query:
        def __init__(self, *, parent, op, success):
            self.op, self.success = op, success

        def failure(self, callback):
            self.failed = callback
            return self

        def run_in_background(self):
            queued.append(self)

    monkeypatch.setitem(sys.modules, "aqt.operations", SimpleNamespace(QueryOp=Query))
    namespace = dict(
        mw=main, _active_profile=lambda: profile, _profile_generation=0, _ADDON_DIR=addon,
        _load_addon_config=lambda *_: {}, _t=lambda key, **_: key, _tn=lambda key, _: key,
        tooltip=notices.append, showInfo=notices.append, _format_custom_schedule_rule=lambda _: "Rule",
        CustomScheduleDialog=lambda *_, **kw: SimpleNamespace(
            exec=lambda: kw["profile"] == profile, clear_requested=clear, apply_now=False, selected_rule=RULE),
        _save_custom_schedule_rule=custom_schedule.save_custom_schedule_rule,
        _clear_custom_schedule_rules=custom_schedule.clear_custom_schedule_rules,
    )
    load_browser_action(namespace)([2, 1, 2])
    assert notices == []
    (worker,) = queued
    if outcome == "stale":
        main.col = object()
    try:
        count = worker.op(main.col)
    except Exception as exc:
        worker.failed(exc)
    else:
        worker.success(count)

    stored = db.get_custom_schedule_rules(addon, profile, [1, 2])
    if outcome == "success":
        assert list(stored) == ([] if clear else [1, 2])
        assert notices == ["root_browser_schedule_cleared" if clear else "root_browser_schedule_saved"]
    else:
        assert list(stored) == ([1, 2] if clear else [])
        if outcome == "stale":
            assert notices == []
        else:
            assert len(notices) == 1 and "backend_activity_failed" in notices[0]


@pytest.mark.parametrize("mode", ["one_time", "fixed_repeat", "partial", "closing"])
def test_browser_apply_now_keeps_separate_native_scheduling_operations(tmp_path, mode):
    script = dedent("""
        from pathlib import Path
        from threading import Event, get_ident
        from types import SimpleNamespace
        import sys
        sys.path[:0] = ["backend", "tests"]
        import aqt
        from aqt.qt import QApplication, QEventLoop, QTimer
        from aqt.taskman import TaskManager
        from anki.collection import Collection
        from backend.topic_scheduler import resolve_topic_card_classifier
        from test_browser_custom_schedule import RULE, custom_schedule, db, load_browser_action

        addon, profile, mode = sys.argv[1], "Original", sys.argv[2]
        rule = {**RULE, "mode": "one_time" if mode in ("partial", "closing") else mode}
        app = QApplication([])
        loop = QEventLoop()
        col = Collection(str(Path(addon) / "synthetic.anki2"))
        gate, entered = Event(), Event()
        try:
            ids = []
            for front in ("first", "second", "untouched"):
                note = col.new_note(col.models.by_name("Basic"))
                note["Front"] = front
                if mode == "fixed_repeat":
                    note.add_tag("topic")
                col.add_note(note, 1)
                ids.append(note.cards()[0].id)
            ids.sort()
            initial = {cid: (col.get_card(cid).queue, col.get_card(cid).due) for cid in ids}
            refreshed_undo, notices, operations, native_threads, notifications = [], [], [], [], []
            ui_thread = get_ident()
            def refresh():
                assert get_ident() == ui_thread
                refreshed_undo.append(col.undo_status().undo)
                loop.quit()
            def finished_progress():
                if mode == "closing":
                    main.col = None
                    loop.quit()
            main = SimpleNamespace(col=col, addonManager=None, weakref=lambda: main, update_undo_actions=refresh,
                                   _increase_background_ops=lambda: None, _decrease_background_ops=lambda: None,
                                   progress=SimpleNamespace(start=lambda **kwargs: None, finish=finished_progress))
            main.taskman = TaskManager(main)
            aqt.mw = main
            aqt.gui_hooks.operation_did_execute.append(lambda changes, _who: notifications.append(changes))
            def blocking_operation():
                entered.set()
                assert gate.wait(10)
                operations.append("prior")
            main.taskman.run_in_background(blocking_operation)
            assert entered.wait(5)

            custom_schedule._ADDON_DIR = addon
            def apply(cid, *args, **kwargs):
                native_threads.append(get_ident())
                operations.append(cid)
                if mode == "partial" and cid == ids[1]:
                    raise RuntimeError("simulated per-card failure")
                return custom_schedule.apply_rule_now_to_card(cid, *args, **kwargs)
            action = load_browser_action(dict(
                mw=main, _active_profile=lambda: profile, _profile_generation=0, _ADDON_DIR=addon,
                _load_addon_config=lambda *_: {}, _t=lambda key, **kwargs: (key, kwargs),
                _tn=lambda _key, count: count, tooltip=notices.append, showInfo=notices.append,
                CustomScheduleDialog=lambda *_, **kwargs: SimpleNamespace(
                    exec=lambda: kwargs["profile"] == profile, clear_requested=False, apply_now=True,
                    selected_rule=rule),
                _save_custom_schedule_rule=custom_schedule.save_custom_schedule_rule,
                _clear_custom_schedule_rules=custom_schedule.clear_custom_schedule_rules,
                _apply_custom_schedule_now_to_card=apply, _ManualScheduleBatch=custom_schedule.ManualScheduleBatch,
                _resolve_topic_card_classifier=resolve_topic_card_classifier, _format_custom_schedule_rule=lambda _: mode,
            ))
            action([ids[1], ids[0], ids[0]])
            assert notices == [] and refreshed_undo == [] and operations == []
            assert {cid: (col.get_card(cid).queue, col.get_card(cid).due) for cid in ids} == initial
            following = main.taskman.run_in_background(lambda: operations.append("following"))
            QTimer.singleShot(0, gate.set)
            QTimer.singleShot(10000, loop.quit)
            loop.exec()
            following.result(timeout=5)
            if mode == "closing":
                assert notices == [] and refreshed_undo == [] and notifications == []
                sys.exit(0)
            applied = 1 if mode == "partial" else 2
            assert operations == ["prior", *ids[:2], "following"]
            assert len(set(native_threads)) == 1 and ui_thread not in native_threads
            assert notices == [("root_browser_schedule_saved_applied", dict(summary=mode, saved=2, applied=applied))]
            assert refreshed_undo == ["Set Due Date"]
            assert len(notifications) == 1 and notifications[0].card and notifications[0].browser_table
            assert notifications[0].study_queues
            expected_due = col.sched.today + 2
            assert [col.get_card(cid).due for cid in ids[:applied]] == [expected_due] * applied
            assert all((col.get_card(cid).queue, col.get_card(cid).due) == initial[cid] for cid in ids[applied:])
            stored = set(db.get_custom_schedule_rules(addon, profile, ids))
            assert stored == (set(ids[:2]) if mode == "fixed_repeat" else set(ids[applied:2]))
            col.undo()
            custom_schedule.mw = main
            custom_schedule.reconcile_custom_schedule_state_after_anki_operation(SimpleNamespace(can_redo=True))
            reverted = ids[applied - 1]
            assert (col.get_card(reverted).queue, col.get_card(reverted).due) == initial[reverted]
            assert not db.topic_schedule_exists(addon, profile, reverted)
            if applied == 2:
                assert col.get_card(ids[0]).due == expected_due
                if mode == "fixed_repeat":
                    assert db.get_topic_schedule_state(addon, profile, ids[0])[1:] == (2.0, 2)
        finally:
            gate.set()
            db.close_connection(addon, profile)
            col.close()
    """)
    import os
    completed = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path), mode], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"}, capture_output=True, text=True, timeout=25,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


def test_manual_topic_schedule_is_one_native_undo_and_restores_exact_supplemental_state(tmp_path):
    script = dedent("""
        import sys
        from pathlib import Path
        from types import SimpleNamespace
        from anki.collection import Collection
        from anki.cards_pb2 import FsrsMemoryState
        from backend import custom_schedule as schedules, db, session

        addon, profile = sys.argv[1], "Synthetic"
        col = Collection(str(Path(addon) / "manual.anki2"))
        schedules.mw = SimpleNamespace(col=col)
        schedules._ADDON_DIR = addon
        schedules._active_profile = lambda: profile
        rule = dict(enabled=True, mode="fixed_repeat", interval_value=5, interval_unit="days")
        fields = ("did", "odid", "due", "odue", "type", "queue", "ivl", "factor", "reps", "lapses", "left")
        def snapshot(cid):
            card = col.get_card(cid)
            return tuple(getattr(card, field) for field in fields)

        def undo_redo(action):
            action()
            schedules.reconcile_custom_schedule_state_after_anki_operation(
                SimpleNamespace(can_redo=bool(col.undo_status().redo))
            )

        try:
            for state in ("review", "new", "learning", "relearning", "suspended", "filtered", "edited"):
                note = col.new_note(col.models.by_name("Basic"))
                note["Front"] = state
                note.add_tag("topic")
                col.add_note(note, 1)
                card = note.cards()[0]
                cid = card.id
                if state != "new":
                    card.type, card.queue, card.ivl, card.due = 2, 2, 37, col.sched.today + 27
                    card.reps, card.lapses, card.factor = 3, 1, 2650
                    card.memory_state = FsrsMemoryState(stability=35, difficulty=4.8)
                    if state in ("learning", "relearning"):
                        card.type, card.queue, card.due, card.left = (1 if state == "learning" else 3), 1, 1800000000, 1001
                    if state == "suspended":
                        card.queue = -1
                    col.update_card(card)
                    db.set_topic_schedule(addon, profile, cid, 2.125, 38, precise_interval=37.625)
                if state == "filtered":
                    session._prepare_filtered_review_deck([cid], deck_name="Temporary", reschedule=True, preserve_order=True, col=col)
                before = snapshot(cid)
                assert schedules.apply_rule_now_to_card(cid, rule, collection=col, profile=profile)
                after = snapshot(cid)
                assert col.get_card(cid).ivl == 5 and col.get_card(cid).due == col.sched.today + 5
                assert db.get_topic_schedule_state(addon, profile, cid)[1:] == (5.0, 5)
                assert col.db.all("SELECT ease,type FROM revlog WHERE cid=?", cid) == [[0,4]]
                if state == "edited":
                    db.set_topic_schedule(addon, profile, cid, 3.1, 11, precise_interval=11.375)
                undo_redo(col.undo)
                assert snapshot(cid) == before, (state, before, snapshot(cid))
                assert not col.db.all("SELECT id FROM revlog WHERE cid=?", cid)
                if state == "edited":
                    assert db.get_topic_schedule_state(addon, profile, cid) == (3.1, 11.375, 11)
                elif state == "new":
                    assert not db.topic_schedule_exists(addon, profile, cid)
                else:
                    assert db.get_topic_schedule_state(addon, profile, cid) == (2.125, 37.625, 38)
                undo_redo(col.redo)
                assert snapshot(cid) == after
                if state == "edited":
                    assert db.get_topic_schedule_state(addon, profile, cid) == (3.1, 11.375, 11)
                else:
                    assert db.get_topic_schedule_state(addon, profile, cid)[1:] == (5.0, 5)
                assert db.get_topic_review_history(addon, profile, cid) == []
        finally:
            db.close_connection(addon, profile)
            col.close()
    """)
    completed = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)], cwd=Path(__file__).resolve().parents[1],
        capture_output=True, text=True, timeout=30,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


@pytest.mark.parametrize("failure", ["native", "sqlite"])
def test_failed_manual_fixed_topic_update_preserves_both_stores(tmp_path, monkeypatch, failure):
    from unittest.mock import Mock

    addon, profile, cid = str(tmp_path), "Synthetic", 42
    db.set_topic_schedule(addon, profile, cid, 2.5, 38, precise_interval=37.625)
    database = db.get_connection(addon, profile)
    native = SimpleNamespace(due=27, ivl=37)
    def set_due_date(_ids, _days):
        if failure == "native":
            raise RuntimeError("native write failed")
        native.due = native.ivl = 5
    if failure == "sqlite":
        database.execute("CREATE TEMP TRIGGER reject_topic BEFORE UPDATE ON topic_schedule "
                         "BEGIN SELECT RAISE(ABORT, 'supplemental write failed'); END")
    col = SimpleNamespace(get_card=lambda _: native, db=SimpleNamespace(scalar=lambda *_: 0),
                          sched=SimpleNamespace(set_due_date=Mock(side_effect=set_due_date)))
    monkeypatch.setattr(custom_schedule, "_ADDON_DIR", addon)
    monkeypatch.setattr(custom_schedule, "is_topic_card", lambda *_, **_kwargs: True)
    try:
        with pytest.raises((RuntimeError, sqlite3.IntegrityError), match="write failed"):
            custom_schedule.apply_rule_now_to_card(
                cid, dict(enabled=True, mode="fixed_repeat", interval_unit="days", interval_value=5),
                profile=profile, collection=col,
            )
        assert (native.due, native.ivl) == (27, 37)
        assert db.get_topic_schedule_state(addon, profile, cid) == (2.5, 37.625, 38)
        assert col.sched.set_due_date.call_count == int(failure == "native")
        assert not database.in_transaction
    finally:
        db.close_connection(addon, profile)


def test_manual_topic_change_cannot_commit_or_discard_an_existing_writer(storage):
    addon, profile, database = storage
    database.execute("INSERT INTO priorities(card_id,priority) VALUES (91,7.5)")
    with pytest.raises(sqlite3.OperationalError):
        db.set_manual_topic_interval(addon, profile, 91, 7, default_a_factor=1.8)
    assert database.in_transaction
    assert database.execute("SELECT priority FROM priorities WHERE card_id=91").fetchone() == (7.5,)
    database.rollback()
    assert not db.topic_schedule_exists(addon, profile, 91)


def test_profile_closed_during_topic_classification_cannot_change_either_schedule(storage, monkeypatch):
    addon, profile, _ = storage
    current = [True]
    native_calls = []
    col = SimpleNamespace(get_card=lambda _: SimpleNamespace(ivl=27),
                          sched=SimpleNamespace(set_due_date=lambda *args: native_calls.append(args)))
    def topic(*args, **kwargs):
        current[0] = False
        return True
    monkeypatch.setattr(custom_schedule, "is_topic_card", topic)
    changed = custom_schedule.apply_rule_now_to_card(
        17, {**RULE, "mode": "fixed_repeat"}, collection=col, profile=profile,
        batch=SimpleNamespace(config={}, classifier=None, still_current=lambda: current[0]),
    )
    assert changed is False and native_calls == []
    assert not db.topic_schedule_exists(addon, profile, 17)

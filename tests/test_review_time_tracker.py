import ast
import os
from types import SimpleNamespace
from pathlib import Path

import pytest

from backend import review_time_tracker as tracker
from backend import session, statistics
from backend.study_focus import StudyClock


@pytest.fixture
def study_environment(tmp_path, monkeypatch):
    card = SimpleNamespace(id=11, time_taken=lambda: 60_000)
    state = SimpleNamespace(clock=0.0, profile="First", deck="Default")
    window = SimpleNamespace(
        state="overview", reviewer=SimpleNamespace(card=card),
        col=SimpleNamespace(decks=SimpleNamespace(current=lambda: {"name": state.deck})),
    )
    monkeypatch.setattr(tracker, "_ADDON_DIR", str(tmp_path))
    monkeypatch.setattr(tracker, "_active_profile", lambda: state.profile)
    monkeypatch.setattr(tracker, "mw", window)
    monkeypatch.setattr(tracker, "study_clock", StudyClock(lambda: state.clock))
    monkeypatch.setattr(tracker, "load_scheduler_config", lambda: SimpleNamespace(day_end_time="04:00"))
    for key in ("_active_review_card", "_active_review_started", "_active_dock_cid", "_active_dock_started"):
        monkeypatch.setattr(tracker, key, None)
    monkeypatch.setattr(tracker, "_runtime_session_time", {"type": {}, "tags": {}})
    monkeypatch.setattr(tracker, "_active_review_recorded", 0.0)
    monkeypatch.setattr(session, "_session_counts", {"type": {}, "tags": {}, "mode": {}})
    monkeypatch.setattr(session, "_session_times", {"type": {}, "tags": {}})
    return state, window, card


@pytest.fixture
def study(study_environment, monkeypatch):
    _, _, card = study_environment
    result = SimpleNamespace(card=card.id, card_type="items", study_kind="items",
                             tag="language", mode=None, review_seconds=0.0)
    monkeypatch.setattr(tracker, "_card_stats_context", lambda *_args, **_kwargs: result)
    return study_environment


@pytest.mark.parametrize(
    "deck",
    ["Default", "Incremento Session (Main)"],
    ids=["regular", "missing-picker-metadata"],
)
def test_answer_without_picker_mode_preserves_today_and_all_time_mode_totals(
    study_environment, tmp_path, monkeypatch, deck,
):
    state, window, card = study_environment
    window.state, state.deck = "review", deck
    monkeypatch.setattr(session, "_active_incremento_session_state", None)
    monkeypatch.setattr(statistics, "_effective_date", lambda _day_end: "2026-01-01")
    monkeypatch.setattr(tracker, "resolve_topic_card_classifier", lambda: None)
    monkeypatch.setattr(tracker, "is_topic_card", lambda *_args, **_kwargs: False)
    card.note = lambda: SimpleNamespace(tags=["language"], note_type=lambda: {"name": "Basic"})
    stats = statistics.StatsManager(str(tmp_path), state.profile)
    for mode in ("priority", "random"):
        stats.record(SimpleNamespace(card=12, card_type="items", tag="language", mode=mode), "session")

    tracker.on_reviewer_card_answered(window.reviewer, card, 3)

    saved = statistics.load_stats(str(tmp_path), state.profile)
    for counts in (saved["daily"]["counts"], saved["lifetime"]):
        assert counts == {
            "type": {"items": 3},
            "tags": {"language": 3},
            "mode": {"priority": 1, "random": 1},
        }


def test_clear_session_discards_free_study_time_but_preserves_saved_aggregates(study, tmp_path):
    _, _, card = study
    tracker._record_review_time(card.id, 11.0)
    assert tracker.get_runtime_session_time()["type"] == {"items": 11}

    session.reset_session_counts()

    assert tracker.get_runtime_session_time() == {"type": {}, "tags": {}}
    assert statistics.load_stats(str(tmp_path), "First")["time"]["lifetime"]["type"] == {"items": 11}


def test_leaving_incremento_review_retains_session_ownership_of_elapsed_time(study, tmp_path, monkeypatch):
    state, window, card = study
    window.state, state.deck = "review", "Incremento Session"
    monkeypatch.setattr(session, "_active_incremento_session_state", SimpleNamespace(
        session_closed=False, session_deck_name=state.deck, picked_meta={card.id: {}},
    ))
    tracker.on_reviewer_question_shown(card)

    state.clock = 8
    window.state = "deckBrowser"
    tracker.on_state_did_change("deckBrowser", "review")

    saved = statistics.load_stats(str(tmp_path), state.profile)
    assert saved["tag_breakdown"]["lifetime"]["seconds"]["items"] == {"language": 8}
    assert "time" not in saved  # The active Incremento session owns the total.
    assert tracker.get_runtime_session_time()["type"] == {}


def test_resumed_session_deck_saves_focused_pdf_time_before_the_card_is_answered(study, tmp_path, monkeypatch):
    state, window, card = study
    monkeypatch.setattr(session, "_active_incremento_session_state", None)
    window.state, state.deck = "review", "Incremento Session (Main)"
    tracker._card_stats_context(card.id).card_type = "pdf"
    card.time_limit = lambda: 25_000
    tracker.on_reviewer_question_shown(card)

    state.clock = 10
    tracker.flush_resumed_session_document_time()
    assert statistics.load_daily_history(str(tmp_path), state.profile, days=1)[0]["seconds"]["type"] == {"pdf": 10}

    tracker.study_clock.set_focused(False)
    state.clock = 30
    tracker.flush_resumed_session_document_time()
    assert tracker.get_runtime_session_time()["type"] == {"pdf": 10}

    tracker.study_clock.set_focused(True)
    state.clock = 35
    tracker.flush_resumed_session_document_time()
    assert tracker.get_runtime_session_time()["type"] == {"pdf": 15}

    state.clock = 50
    tracker.on_reviewer_answer_shown(card)
    tracker.on_reviewer_card_answered(window.reviewer, card, 3)
    saved = statistics.load_stats(str(tmp_path), state.profile)
    assert saved["time"]["lifetime"]["type"] == {"pdf": 25}
    assert saved["lifetime"]["type"] == {"pdf": 1}
    assert saved["tag_breakdown"]["lifetime"]["seconds"]["items"] == {"language": 25}


def test_entering_review_stops_free_reader_time_at_the_transition(study, tmp_path):
    state, window, card = study
    tracker.on_pdf_view_started(card.id)
    state.clock, window.state, state.deck = 10, "review", "Incremento Session"
    tracker.on_state_did_change("review", "overview")
    state.clock, window.state = 45, "overview"
    tracker.on_state_did_change("overview", "review")
    tracker.on_pdf_view_stopped(card.id)

    saved = statistics.load_stats(str(tmp_path), state.profile)
    assert saved["time"]["lifetime"]["type"] == {"items": 10}


@pytest.mark.parametrize("activity", ["review", "reader"])
def test_study_time_resumes_after_focus_returns(study, tmp_path, activity):
    state, window, card = study
    if activity == "review":
        window.state = "review"
        tracker.on_reviewer_question_shown(card)
    else:
        tracker.on_pdf_view_started(card.id)

    state.clock = 3
    tracker.study_clock.set_focused(False)
    state.clock = 33
    tracker.study_clock.set_focused(True)
    state.clock = 39
    if activity == "review":
        tracker.on_reviewer_answer_shown(card)
    else:
        tracker.on_pdf_view_stopped(card.id)

    saved = statistics.load_stats(str(tmp_path), state.profile)
    assert saved["time"]["lifetime"]["type"] == {"items": 9}
    assert saved["tag_breakdown"]["lifetime"]["seconds"]["items"] == {"language": 9}


def test_background_reader_stopped_during_profile_close_does_not_leak_time(study, tmp_path):
    state, _, card = study
    tracker.on_pdf_view_started(card.id)
    state.clock = 3
    tracker.study_clock.set_focused(False)
    state.clock = 45
    tracker.on_profile_will_close()
    state.profile = "Second"
    tracker.study_clock.set_focused(True)
    state.clock = 65
    tracker.on_pdf_view_stopped(card.id)

    assert statistics.load_stats(str(tmp_path), "First")["time"]["lifetime"]["type"] == {"items": 3}
    assert statistics.load_stats(str(tmp_path), "Second") == {}


def test_focused_reader_excludes_unattended_time_and_resumes_after_input(study, tmp_path):
    state, _, card = study
    tracker.on_pdf_view_started(card.id)
    state.clock = 120
    assert tracker.study_clock.elapsed() == 60
    tracker.study_clock.note_activity()
    state.clock = 128
    tracker.on_pdf_view_stopped(card.id)

    saved = statistics.load_stats(str(tmp_path), state.profile)
    assert saved["time"]["lifetime"]["type"] == {"items": 68}


def test_reader_time_is_saved_in_batches_while_the_document_remains_open(study, tmp_path):
    state, _, card = study
    result = tracker._card_stats_context(card.id)
    result.card_type = "pdf"
    tracker.on_pdf_view_started(card.id)

    state.clock = 15
    tracker.flush_reader_time()
    history = statistics.load_daily_history(str(tmp_path), state.profile, days=1)
    assert history[0]["seconds"]["type"] == {"pdf": 15}
    assert history[0]["counts"]["type"] == {}

    state.clock = 18
    tracker.study_clock.set_focused(False)
    state.clock = 30
    tracker.flush_reader_time()
    tracker.flush_reader_time()
    assert tracker.get_runtime_session_time()["type"] == {"pdf": 18}

    tracker.study_clock.set_focused(True)
    state.clock = 38
    tracker.on_pdf_view_stopped(card.id)
    saved = statistics.load_stats(str(tmp_path), state.profile)
    assert saved["time"]["lifetime"]["type"] == {"pdf": 26}


@pytest.mark.parametrize("finish", ["answer", "background_answer", "close", "idle_answer", "idle_close"])
def test_incremento_session_uses_focused_time_for_each_finish_path(study, tmp_path, monkeypatch, finish):
    state, window, card = study
    clock = StudyClock(lambda: state.clock)
    hooks = SimpleNamespace(
        reviewer_did_show_question=[], reviewer_did_show_answer=[],
        reviewer_did_answer_card=[], reviewer_will_end=[], state_did_change=[],
    )
    window.moveToState = lambda value: setattr(window, "state", value)
    monkeypatch.setattr(session, "mw", window)
    monkeypatch.setattr(session, "gui_hooks", hooks)
    monkeypatch.setattr(session, "QTimer", SimpleNamespace(singleShot=lambda _ms, callback: callback()))
    monkeypatch.setattr(session, "_active_incremento_session_state", None)
    monkeypatch.setattr(session, "study_clock", clock)
    stats = statistics.StatsManager(str(tmp_path), state.profile)
    result = session._SessionBuildOperationResult(
        changes=object(), picker=None, stats=stats, selected_ids=[card.id],
        picked_meta={card.id: {"card_type": "items", "tag": "language", "mode": "random"}},
        session_time_snapshot={"type": {}, "tags": {}}, deck_id=77,
    )
    cfg = SimpleNamespace(session_card_count=1, preserve_order=True, scheduler_scope="daily")

    session._activate_incremento_session(result, cfg=cfg, branch_scope=None, session_deck_name="Incremento Session")
    if finish.startswith("idle"):
        card.time_limit = lambda: 45_000
    hooks.reviewer_did_show_question[0](card)
    state.clock = 3
    clock.set_focused(False)
    state.clock = 33
    if finish in ("answer", "idle_answer", "idle_close"):
        clock.set_focused(True)
        state.clock = 39 if finish == "answer" else 140
        if finish == "idle_answer":
            clock.note_activity()
        if finish != "idle_close":
            hooks.reviewer_did_show_answer[0](card)
    if finish not in ("close", "idle_close"):
        hooks.reviewer_did_answer_card[0](window.reviewer, card, 3)
    hooks.reviewer_will_end[0]()

    expected = {"answer": 9, "background_answer": 3, "close": 3, "idle_answer": 45, "idle_close": 45}[finish]
    saved = statistics.load_stats(str(tmp_path), state.profile)
    assert saved["time"]["lifetime"]["type"] == {"items": expected}
    assert session.get_session_times()["type"] == {"items": expected}
    assert session.get_session_counts()["type"] == (
        {"items": 1} if finish in ("answer", "idle_answer") else {}
    )


@pytest.mark.parametrize("finish", ["answer", "close"])
def test_opening_statistics_mid_session_saves_only_new_focused_pdf_time(study, tmp_path, monkeypatch, finish):
    state, window, card = study
    window.state = "review"
    monkeypatch.setattr(session, "mw", window)
    monkeypatch.setattr(session, "study_clock", tracker.study_clock)
    active = session._ActiveIncrementoSessionState(
        cfg=SimpleNamespace(scheduler_scope="daily"),
        stats=statistics.StatsManager(str(tmp_path), state.profile),
        picker=None,
        session_deck_name="Incremento Session",
        window_size=1,
        preserve_order=True,
        picked_meta={card.id: {"card_type": "pdf", "tag": "reading", "mode": "random"}},
        selected_ids=[card.id],
        last_shown_cid=card.id,
        question_started_at={card.id: (0.0, 25.0)},
    )
    monkeypatch.setattr(session, "_active_incremento_session_state", active)

    entrypoint = Path(__file__).resolve().parents[1] / "__init__.py"
    show_stats = next(
        node for node in ast.parse(entrypoint.read_text()).body
        if isinstance(node, ast.FunctionDef) and node.name == "showStatsFunction"
    )
    displayed = {}
    namespace = {
        "__file__": str(entrypoint),
        "os": os,
        "mw": window,
        "_review_time_mod": tracker,
        "flush_active_document_review_time": session.flush_active_document_review_time,
        "get_session_times": session.get_session_times,
        "get_session_counts": session.get_session_counts,
        "load_scheduler_config": tracker.load_scheduler_config,
        "StatsDialog": lambda **data: SimpleNamespace(exec=lambda: displayed.update(data)),
    }
    exec(compile(ast.Module(body=[show_stats], type_ignores=[]), str(entrypoint), "exec"), namespace)
    reopen_statistics = namespace["showStatsFunction"]

    state.clock = 10
    reopen_statistics()
    assert statistics.load_daily_history(str(tmp_path), state.profile, days=1)[0]["seconds"]["type"] == {"pdf": 10}
    assert displayed["session_time"]["type"] == {"pdf": 10}
    assert displayed["session_counts"]["type"] == {}

    tracker.study_clock.set_focused(False)
    state.clock = 30
    reopen_statistics()
    assert displayed["session_time"]["type"] == {"pdf": 10}

    tracker.study_clock.set_focused(True)
    state.clock = 35
    reopen_statistics()
    assert statistics.load_daily_history(str(tmp_path), state.profile, days=1)[0]["seconds"]["type"] == {"pdf": 15}
    assert displayed["session_time"]["type"] == {"pdf": 15}
    assert displayed["session_counts"]["type"] == {}

    state.clock = 50
    if finish == "answer":
        session._record_incremento_answer(active, card)
    session._flush_unanswered_time_for_state(active)

    saved = statistics.load_stats(str(tmp_path), state.profile)
    assert saved["time"]["lifetime"]["type"] == {"pdf": 25}
    assert saved["lifetime"]["type"] == ({"pdf": 1} if finish == "answer" else {})
    assert session.get_session_times()["type"] == {"pdf": 25}


def test_profile_switch_finishes_reader_time_and_clears_old_session_after_reviewer_teardown(study, tmp_path):
    state, _, card = study
    session._record_session_count("pdf", "first-profile-tag", "priority")
    tracker.on_pdf_view_started(card.id)
    state.clock = 12
    tracker.on_profile_will_close()
    # Anki enters profileManager and calls reviewer_will_end after unloading
    # the collection. The outgoing session publishes its final time snapshot.
    previous_session = SimpleNamespace(
        session_closed=False, last_shown_cid=None, question_started_at={},
        measured_review_seconds={}, stats=SimpleNamespace(
            session_time={"type": {"topics": 23.0}, "tags": {"old-topic": 23.0}},
        ),
    )
    session._flush_unanswered_time_for_state(previous_session)
    state.profile, state.clock = "Second", 95
    entrypoint = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
    assert "gui_hooks.profile_will_close.append(_review_time_mod.on_profile_will_close)" in entrypoint
    assert "gui_hooks.profile_did_open.append(reset_session_counts)" in entrypoint
    session.reset_session_counts()
    tracker.on_pdf_view_stopped(card.id)

    assert session.get_session_counts()["tags"] == {}
    assert session.get_session_times()["tags"] == {}
    assert tracker.get_runtime_session_time()["tags"] == {}
    assert statistics.load_stats(str(tmp_path), "First")["time"]["lifetime"]["type"] == {"items": 12}
    assert statistics.load_stats(str(tmp_path), "Second") == {}


def test_free_review_reads_current_aggregates_once_per_durable_event(study, tmp_path, monkeypatch):
    state, window, card = study
    window.state = "review"
    reads = []
    load = statistics._load_stats_unlocked

    def observed(*args, **kwargs):
        reads.append(args[1])
        return load(*args, **kwargs)

    monkeypatch.setattr(statistics, "_load_stats_unlocked", observed)
    tracker.on_reviewer_question_shown(card)
    state.clock = 7
    tracker.on_reviewer_answer_shown(card)
    assert reads == ["First"]
    assert load(str(tmp_path), "First")["time"]["lifetime"]["type"] == {"items": 7}
    # A separate writer between the events must not be overwritten.
    statistics.record_tag_breakdown(str(tmp_path), "First", study_kind="topics",
                                    tag="other", include_count=True, seconds=0)
    reads.clear()
    tracker.on_reviewer_card_answered(None, card, 3)
    assert reads == ["First"]
    assert load(str(tmp_path), "First")["tag_breakdown"]["lifetime"]["counts"] == {
        "items": {"language": 1}, "topics": {"other": 1},
    }

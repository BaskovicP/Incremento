from types import SimpleNamespace
from pathlib import Path

import pytest

from backend import review_time_tracker as tracker
from backend import session, statistics
from backend.study_focus import StudyClock


@pytest.fixture
def study(tmp_path, monkeypatch):
    card = SimpleNamespace(id=11, time_taken=lambda: 60_000)
    result = SimpleNamespace(card=11, card_type="items", study_kind="items",
                             tag="language", mode="random", review_seconds=0.0)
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
    monkeypatch.setattr(tracker, "_card_stats_context", lambda *_args, **_kwargs: result)
    for key in ("_active_review_card", "_active_review_started", "_active_dock_cid", "_active_dock_started"):
        monkeypatch.setattr(tracker, key, None)
    monkeypatch.setattr(tracker, "_runtime_session_time", {"type": {}, "tags": {}})
    monkeypatch.setattr(session, "_session_counts", {"type": {}, "tags": {}, "mode": {}})
    monkeypatch.setattr(session, "_session_times", {"type": {}, "tags": {}})
    return state, window, card


def test_clear_session_discards_free_study_time_but_preserves_saved_aggregates(study, tmp_path):
    _, _, card = study
    tracker._record_review_time(card.id, 11.0)
    assert tracker.get_runtime_session_time()["type"] == {"items": 11}

    session.reset_session_counts()

    assert tracker.get_runtime_session_time() == {"type": {}, "tags": {}}
    assert statistics.load_stats(str(tmp_path), "First")["time"]["lifetime"]["type"] == {"items": 11}


def test_leaving_incremento_review_retains_session_ownership_of_elapsed_time(study, tmp_path):
    state, window, card = study
    window.state, state.deck = "review", "Incremento Session"
    tracker.on_reviewer_question_shown(card)

    state.clock = 8
    window.state = "deckBrowser"
    tracker.on_state_did_change("deckBrowser", "review")

    saved = statistics.load_stats(str(tmp_path), state.profile)
    assert saved["tag_breakdown"]["lifetime"]["seconds"]["items"] == {"language": 8}
    assert "time" not in saved  # The active Incremento session owns the total.
    assert tracker.get_runtime_session_time()["type"] == {}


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


@pytest.mark.parametrize("finish", ["answer", "background_answer", "close"])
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
    hooks.reviewer_did_show_question[0](card)
    state.clock = 3
    clock.set_focused(False)
    state.clock = 33
    if finish == "answer":
        clock.set_focused(True)
        state.clock = 39
        hooks.reviewer_did_show_answer[0](card)
        state.clock = 50
    if finish != "close":
        hooks.reviewer_did_answer_card[0](window.reviewer, card, 3)
    hooks.reviewer_will_end[0]()

    expected = 9 if finish == "answer" else 3
    saved = statistics.load_stats(str(tmp_path), state.profile)
    assert saved["time"]["lifetime"]["type"] == {"items": expected}
    assert session.get_session_times()["type"] == {"items": expected}
    assert session.get_session_counts()["type"] == ({"items": 1} if finish == "answer" else {})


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

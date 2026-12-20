from types import SimpleNamespace
from pathlib import Path

import pytest

from backend import review_time_tracker as tracker
from backend import session, statistics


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
    monkeypatch.setattr(tracker, "time", SimpleNamespace(monotonic=lambda: state.clock))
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

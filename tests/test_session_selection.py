"""Tests for backend/session_selection.py shared pick-loop logic."""

import copy
import types
from unittest.mock import patch

import pytest

import session_selection
from scheduler_config import SchedulerConfig


class _FakeStats:
    def __init__(self, *_args, **_kwargs):
        self.session = {"type": {}, "tags": {}, "mode": {}}
        self.daily = {"type": {}, "tags": {}, "mode": {}}
        self.lifetime = {"type": {}, "tags": {}, "mode": {}}
        self.session_time = {"type": {}, "tags": {}}

    def counts_for(self, scope: str) -> dict:
        if scope == "session":
            return self.session
        if scope == "daily":
            return self.daily
        if scope == "lifetime":
            return self.lifetime
        raise ValueError(scope)


def test_strict_topic_quota_counts_pdf_and_epub_topics_before_filling_items():
    cfg = SchedulerConfig(
        session_card_count=10, topics_rate=0.6, pdf_rate=0.5,
        enforce_priority=True, phase_order=["type"], use_tags=False,
    )
    topic_picks = 0
    sequence = []

    def pick(**kwargs):
        nonlocal topic_picks
        kind = kwargs["force_card_type"]
        if kind == "topics":
            topic_picks += 1
            kind = ["pdf", "epub", "pdf"][topic_picks - 1] if topic_picks <= 3 else "topics"
        sequence.append(kind)
        return types.SimpleNamespace(card=len(sequence), card_type=kind, tag=None, mode="priority")

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler", side_effect=pick
    ):
        picker = session_selection.SessionPicker(cfg, "/tmp/unused")
        picker.pick_until(10)

    assert sequence == ["pdf", "epub", "pdf", "topics", "topics", "topics"] + ["items"] * 4


def test_item_document_keeps_concrete_type_and_item_quota_across_snapshot_refill_and_rollback():
    cfg = SchedulerConfig(session_card_count=2, topics_rate=0, enforce_priority=True, phase_order=["type"])
    seen = []

    def pick(**kwargs):
        seen.append(copy.deepcopy(kwargs["counts"]["type"]))
        return types.SimpleNamespace(card=len(seen), card_type="epub", study_kind="items", tag=None, mode="priority")

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler", side_effect=pick
    ):
        picker = session_selection.SessionPicker(cfg, "/tmp/unused")
        assert picker.pick_until(1) == [1]
        snapshot = picker.snapshot()
        picker = session_selection.SessionPicker(cfg, "/tmp/unused", snapshot=snapshot)
        assert picker._picked_content_type_count("topics") == 0
        assert picker._picked_content_type_count("items") == 1
        assert picker.pick_until(2) == [2]
        assert picker.session_counts["type"] == {"epub": 2}
        assert seen[1] == {"epub": 0, "items": 1}
        picker._restore_snapshot(snapshot)
        assert picker._picked_content_type_count("topics") == 0
        assert picker._picked_content_type_count("items") == 1


def test_soft_mode_selection_tracks_counts_and_meta():
    cfg = SchedulerConfig(
        session_card_count=3,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
    )
    queue = iter(
        [
            types.SimpleNamespace(card=10, card_type="items", tag=None, mode="random"),
            types.SimpleNamespace(card=11, card_type="topics", tag="math", mode="priority"),
            types.SimpleNamespace(card=12, card_type="pdf", tag=None, mode="random"),
        ]
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler", side_effect=lambda **_: next(queue)
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [10, 11, 12]
    assert result.picked_meta[11]["tag"] == "math"
    assert result.stats.session["type"] == {"items": 1, "topics": 1, "pdf": 1}
    assert result.stats.session["mode"] == {"random": 2, "priority": 1}
    assert result.stats.session["tags"] == {"math": 1}


def test_rejected_admission_releases_its_quota_without_retrying_the_cached_candidate():
    cfg = SchedulerConfig(topics_rate=0, random_rate=0, use_tags=True, tag_weights={"work": 1.0})
    with patch("session_selection.StatsManager", _FakeStats), patch.multiple(
        session_selection.card_utils,
        get_item_cards_by_tag=lambda *_args, **_kwargs: [11, 12, 13],
        sort_cards_for_priority_mode=lambda ids, **_: list(ids),
        get_document_card_type=lambda *_args, **_kwargs: None,
    ):
        picker = session_selection.SessionPicker(cfg, "/tmp/unused")
        assert picker.pick_until(2) == [11, 12]
        picker.discard_unavailable([12])
        assert picker.selected_ids == [11] and set(picker.picked_meta) == {11}
        assert picker.session_counts == {"type": {"items": 1}, "tags": {"work": 1}, "mode": {"priority": 1}}
        snapshot = picker.snapshot()
        assert picker.pick_until(2) == [13]
        picker._restore_snapshot(snapshot)
        assert picker.pick_until(2) == [13]


def test_strict_content_type_phase_forces_requested_card_type():
    cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=True,
        phase_order=["content_types"],
        phases_enabled={"content_types": True},
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        content_type_weights={"pdf": 1.0},
    )
    calls: list[str | None] = []
    queue = iter(
        [
            types.SimpleNamespace(card=201, card_type="pdf", tag=None, mode="random"),
            types.SimpleNamespace(card=202, card_type="pdf", tag=None, mode="priority"),
        ]
    )

    def _fake_get(**kwargs):
        calls.append(kwargs.get("force_card_type"))
        return next(queue)

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler", side_effect=_fake_get
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [201, 202]
    assert calls == ["pdf", "pdf"]


def test_priority_direction_is_forwarded_to_scheduler():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        priority_lower_is_more_important=False,
    )
    captured = {}

    def _fake_get(**kwargs):
        captured.update(kwargs)
        return types.SimpleNamespace(card=10, card_type="items", tag=None, mode="priority")

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler", side_effect=_fake_get
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [10]
    assert captured["priority_lower_is_more_important"] is False
    assert captured["addon_dir"] == "/tmp/unused"


def test_content_tag_fallback_flag_is_forwarded_to_scheduler():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"statistics": 1.0},
        include_rest=False,
        allow_content_tag_fallback=True,
    )
    captured = {}

    def _fake_get(**kwargs):
        captured.update(kwargs)
        return types.SimpleNamespace(card=10, card_type="pdf", tag="statistics", mode="priority")

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler", side_effect=_fake_get
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [10]
    assert captured["allow_content_tag_fallback"] is True
    assert captured["include_rest"] is False


def test_live_preview_style_tag_phase_respects_items_only_endpoint():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=True,
        phase_order=["tags"],
        phases_enabled={"tags": True},
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"work": 1.0},
        include_rest=False,
        topics_rate=0.0,
        pdf_rate=0.0,
    )

    with patch("session_selection.StatsManager", _FakeStats), patch.multiple(
        "session_selection.card_utils",
        get_item_cards_by_tag=lambda _tag, **_kwargs: [],
        get_topic_cards_by_tag=lambda _tag, **_kwargs: [101],
        get_all_item_cards=lambda **_kwargs: [],
        get_all_topic_cards=lambda **_kwargs: [101],
    ):
        result = session_selection.select_session_cards(
            cfg,
            addon_dir="/tmp/unused",
        )

    assert result.selected_ids == []
    assert result.stats.session["type"] == {}


def test_lifetime_scope_uses_working_copy_but_keeps_session_snapshot():
    cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=False,
        scheduler_scope="lifetime",
        use_tags=False,
        tag_weights={},
        include_rest=True,
    )
    queue = iter(
        [
            types.SimpleNamespace(card=21, card_type="topics", tag="math", mode="priority"),
            types.SimpleNamespace(card=22, card_type="items", tag=None, mode="random"),
        ]
    )
    captured_counts = []

    def _fake_get(**kwargs):
        captured_counts.append(kwargs["counts"])
        return next(queue)

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler", side_effect=_fake_get
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [21, 22]
    assert result.stats.session["type"] == {"topics": 1, "items": 1}
    assert result.stats.session["tags"] == {"math": 1}
    assert result.stats.lifetime == {"type": {}, "tags": {}, "mode": {}}
    assert captured_counts[0] is not result.stats.lifetime


def test_branch_scope_restricts_all_scheduler_pools_to_subtree_card_ids():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        topics_filter="deck:Topics",
        items_filter="-deck:Topics",
    )
    captured = {}

    def _fake_get(**kwargs):
        captured.update(kwargs)
        return types.SimpleNamespace(card=10, card_type="items", tag=None, mode="priority")

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler", side_effect=_fake_get
    ):
        result = session_selection.select_session_cards(
            cfg,
            addon_dir="/tmp/unused",
            branch_scope={
                "root_card_id": 10,
                "root_title": "Medicine",
                "card_ids": [10, 11, 12],
            },
        )

    assert result.selected_ids == [10]
    for pool in ("topics_filter", "items_filter", "pdf_filter", "youtube_filter", "webpage_filter"):
        assert "cid:10,11,12" in captured[pool]


def test_empty_branch_scope_returns_no_selected_cards():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler"
    ) as mock_get:
        result = session_selection.select_session_cards(
            cfg,
            addon_dir="/tmp/unused",
            branch_scope={"root_card_id": 10, "root_title": "Medicine", "card_ids": []},
        )

    assert result.selected_ids == []
    mock_get.assert_not_called()


def test_ordered_priority_tags_are_selected_before_scheduler_fill():
    cfg = SchedulerConfig(
        session_card_count=3,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"active_writing": 2 / 3},
        include_rest=True,
        priority_order_enabled=True,
        priority_order_entries=[{"kind": "tag", "value": "active_writing", "order": 1}],
    )
    queue = iter(
        [
            types.SimpleNamespace(card=999, card_type="items", tag=None, mode="random"),
        ]
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_pdf_cards_by_tag",
        return_value=[302],
    ), patch(
        "session_selection.card_utils.get_topic_cards_by_tag",
        return_value=[301],
    ), patch(
        "session_selection.card_utils.get_item_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_youtube_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_webpage_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: list(ids),
    ), patch(
        "session_selection.get_card_from_scheduler", side_effect=lambda **_: next(queue)
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [302, 301, 999]
    assert result.picked_meta[302]["selection_stage"] == "ordered_priority"
    assert result.picked_meta[302]["priority_order"] == 1
    assert result.picked_meta[301]["selection_stage"] == "ordered_priority"
    assert result.picked_meta[999]["selection_stage"] == "scheduler"
    assert result.stats.session["tags"] == {"active_writing": 2}


def test_ordered_priority_tiers_run_in_ascending_order():
    cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"first": 0.5, "second": 0.5},
        include_rest=True,
        priority_order_enabled=True,
        priority_order_entries=[
            {"kind": "tag", "value": "second", "order": 2},
            {"kind": "tag", "value": "first", "order": 1},
        ],
    )

    def _fake_topics(tag, **_kwargs):
        if tag == "first":
            return [201]
        if tag == "second":
            return [101]
        return []

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_pdf_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_topic_cards_by_tag",
        side_effect=_fake_topics,
    ), patch(
        "session_selection.card_utils.get_item_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_youtube_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_webpage_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: list(ids),
    ), patch(
        "session_selection._expected_content_counts",
        wraps=session_selection._expected_content_counts,
    ) as compute_counts:
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [201, 101]
    assert result.picked_meta[201]["priority_order"] == 1
    assert result.picked_meta[101]["priority_order"] == 2
    compute_counts.assert_called_once_with(cfg, 2)


def test_ordered_priority_content_types_work_before_normal_scheduling():
    cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        content_type_weights={"pdf": 0.5},
        priority_order_enabled=True,
        priority_order_entries=[{"kind": "content_type", "value": "pdf", "order": 1}],
    )
    queue = iter(
        [
            types.SimpleNamespace(card=999, card_type="items", tag=None, mode="random"),
        ]
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_all_pdf_cards",
        return_value=[501],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: list(ids),
    ), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=lambda **_: next(queue),
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [501, 999]
    assert result.picked_meta[501]["card_type"] == "pdf"
    assert result.picked_meta[501]["selection_stage"] == "ordered_priority"


@pytest.mark.parametrize("kind", ["tag", "content_type"])
def test_ordered_document_pool_resolves_formats_only_for_selected_cards(kind):
    tag_first = kind == "tag"
    cfg = SchedulerConfig(
        session_card_count=2,
        use_tags=tag_first,
        tag_weights={"reading": 1.0} if tag_first else {},
        content_type_weights={"pdf": 1.0},
        priority_order_enabled=True,
        priority_order_entries=[{"kind": kind, "value": "reading" if tag_first else "pdf", "order": 1}],
    )
    candidate_ids = list(range(1, 121))
    collection = object()

    with patch("session_selection.StatsManager", _FakeStats), patch.multiple(
        session_selection.card_utils,
        get_all_pdf_cards=lambda **_: candidate_ids,
        get_pdf_cards_by_tag=lambda *_args, **_kwargs: candidate_ids,
        get_topic_cards_by_tag=lambda *_args, **_kwargs: [],
        get_item_cards_by_tag=lambda *_args, **_kwargs: [],
        get_youtube_cards_by_tag=lambda *_args, **_kwargs: [],
        get_webpage_cards_by_tag=lambda *_args, **_kwargs: [],
        sort_cards_for_priority_mode=lambda ids, **_: sorted(ids, reverse=True),
    ), patch(
        "session_selection.card_utils.get_document_card_type",
        side_effect=lambda cid, **_: "epub" if cid % 2 == 0 else "pdf",
    ) as resolve_format:
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused", col=collection)

    assert result.selected_ids == [120, 119]
    assert [result.picked_meta[cid]["card_type"] for cid in result.selected_ids] == ["epub", "pdf"]
    assert result.stats.session["type"] == {"epub": 1, "pdf": 1}
    assert [(call.args, call.kwargs) for call in resolve_format.call_args_list] == [
        ((120,), {"col": collection}),
        ((119,), {"col": collection}),
    ]


def test_ordered_priority_content_type_respects_full_tag_budget_by_default():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"statistics": 1.0},
        include_rest=False,
        content_type_weights={"pdf": 1.0},
        priority_order_enabled=True,
        priority_order_entries=[{"kind": "content_type", "value": "pdf", "order": 1}],
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_all_pdf_cards",
        return_value=[501],
    ) as mock_all_pdf, patch(
        "session_selection.card_utils.get_pdf_cards_by_tag",
        return_value=[502],
    ) as mock_pdf_by_tag, patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: list(ids),
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [502]
    assert result.picked_meta[502]["card_type"] == "pdf"
    assert result.picked_meta[502]["tag"] == "statistics"
    mock_pdf_by_tag.assert_called_once()
    mock_all_pdf.assert_not_called()


def test_ordered_priority_entries_are_ignored_when_disabled():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        priority_order_enabled=False,
        priority_order_entries=[{"kind": "tag", "value": "alpha", "order": 1}],
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_topic_cards_by_tag"
    ) as mock_tag_pool, patch(
        "session_selection.get_card_from_scheduler",
        return_value=types.SimpleNamespace(card=999, card_type="items", tag=None, mode="random"),
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [999]
    mock_tag_pool.assert_not_called()


@pytest.mark.parametrize("strict", [True, False], ids=["strict", "soft"])
def test_disabling_saved_priority_order_restores_the_normal_tag_pool(strict):
    cfg = SchedulerConfig(
        session_card_count=1, topics_rate=0, random_rate=0, use_tags=True,
        tag_weights={"biology": 1.0}, include_rest=False, enforce_priority=strict,
        phase_order=["type"], priority_order_enabled=False,
        priority_order_entries=[{"kind": "tag", "value": "biology", "order": 1}],
    )
    with patch("session_selection.StatsManager", _FakeStats), patch.multiple(
        session_selection.card_utils,
        get_item_cards_by_tag=lambda tag, **_: [7] if tag == "biology" else [],
        get_all_item_cards=lambda **_: [],
        get_document_card_type=lambda *_, **__: None,
        sort_cards_for_priority_mode=lambda ids, **_: list(ids),
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [7]
    assert result.picked_meta[7]["selection_stage"] == "scheduler"
    assert result.stats.session["tags"] == {"biology": 1}


def test_ordered_priority_tags_dedupe_cards_across_multiple_tags():
    cfg = SchedulerConfig(
        session_card_count=3,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"alpha": 1 / 3, "beta": 1 / 3},
        include_rest=True,
        priority_order_enabled=True,
        priority_order_entries=[
            {"kind": "tag", "value": "alpha", "order": 1},
            {"kind": "tag", "value": "beta", "order": 1},
        ],
    )

    def _fake_topics(tag, **_kwargs):
        if tag == "alpha":
            return [101]
        if tag == "beta":
            return [101, 102]
        return []

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_pdf_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_topic_cards_by_tag",
        side_effect=_fake_topics,
    ), patch(
        "session_selection.card_utils.get_item_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_youtube_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_webpage_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: list(ids),
    ), patch(
        "session_selection.get_card_from_scheduler",
        return_value=types.SimpleNamespace(card=None, card_type=None, tag=None, mode=None),
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [101, 102]
    assert result.picked_meta[101]["tag"] == "alpha"
    assert result.picked_meta[102]["tag"] == "beta"


def test_shared_cards_get_credit_for_the_ordered_tag_that_still_needs_a_card():
    cfg = SchedulerConfig(
        session_card_count=2, topics_rate=1, random_rate=0, use_tags=True,
        tag_weights={"alpha": 0.5, "beta": 0.5}, include_rest=False, priority_order_enabled=True,
        priority_order_entries=[{"kind": "tag", "value": tag, "order": 1} for tag in ("alpha", "beta")],
    )
    def candidates(_cfg, *, tag, **_kwargs):
        return {cid: ("topics", tag) for cid in (101, 102)}

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection._collect_tag_priority_candidates", side_effect=candidates,
    ), patch("session_selection.card_utils.sort_cards_for_priority_mode", side_effect=lambda ids, **_: sorted(ids)):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")
    assert result.selected_ids == [101, 102]
    assert result.picked_meta[102]["priority_order_value"] == "beta"
    assert result.stats.session["tags"] == {"alpha": 1, "beta": 1}


def test_ordered_priority_same_tier_tag_and_content_dedupe_and_priority_sort():
    cfg = SchedulerConfig(
        session_card_count=3,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"alpha": 1 / 3},
        include_rest=True,
        content_type_weights={"pdf": 2 / 3},
        priority_order_enabled=True,
        priority_order_entries=[
            {"kind": "content_type", "value": "pdf", "order": 1},
            {"kind": "tag", "value": "alpha", "order": 1},
        ],
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_all_pdf_cards",
        return_value=[301, 302],
    ), patch(
        "session_selection.card_utils.get_pdf_cards_by_tag",
        return_value=[302],
    ), patch(
        "session_selection.card_utils.get_topic_cards_by_tag",
        return_value=[303],
    ), patch(
        "session_selection.card_utils.get_item_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_youtube_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_webpage_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: sorted(ids, reverse=True),
    ), patch(
        "session_selection.get_card_from_scheduler",
        return_value=types.SimpleNamespace(card=None, card_type=None, tag=None, mode=None),
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [303, 302, 301]
    assert result.selected_ids.count(302) == 1
    assert result.picked_meta[303]["tag"] == "alpha"
    assert result.picked_meta[302]["card_type"] == "pdf"


def test_ordered_priority_respects_session_card_count_cap():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"alpha": 1.0},
        include_rest=True,
        priority_order_enabled=True,
        priority_order_entries=[{"kind": "tag", "value": "alpha", "order": 1}],
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_pdf_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_topic_cards_by_tag",
        return_value=[401, 402],
    ), patch(
        "session_selection.card_utils.get_item_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_youtube_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_webpage_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: list(ids),
    ), patch(
        "session_selection.get_card_from_scheduler"
    ) as mock_get:
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [401]
    mock_get.assert_not_called()


def test_ordered_priority_tags_use_branch_scope_in_queries():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"medicine": 1.0},
        include_rest=True,
        priority_order_enabled=True,
        priority_order_entries=[{"kind": "tag", "value": "medicine", "order": 1}],
        topics_filter="deck:Topics",
        items_filter="-deck:Topics",
    )
    seen_kwargs: list[dict] = []

    def _fake_topics(tag, **kwargs):
        seen_kwargs.append({"tag": tag, **kwargs})
        return [10] if tag == "medicine" else []

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_pdf_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_topic_cards_by_tag",
        side_effect=_fake_topics,
    ), patch(
        "session_selection.card_utils.get_item_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_youtube_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_webpage_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: list(ids),
    ):
        result = session_selection.select_session_cards(
            cfg,
            addon_dir="/tmp/unused",
            branch_scope={"root_card_id": 10, "root_title": "Medicine", "card_ids": [10, 11]},
        )

    assert result.selected_ids == [10]
    assert any(
        entry["tag"] == "medicine"
        and "cid:10,11" in entry["topics_filter"]
        for entry in seen_kwargs
    )


def test_ordered_priority_tag_frontloads_only_its_configured_share():
    cfg = SchedulerConfig(
        session_card_count=5,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"writing": 0.4},
        include_rest=True,
        priority_order_enabled=True,
        priority_order_entries=[{"kind": "tag", "value": "writing", "order": 1}],
    )
    queue = iter(
        [
            types.SimpleNamespace(card=901, card_type="items", tag=None, mode="random"),
            types.SimpleNamespace(card=902, card_type="items", tag=None, mode="random"),
            types.SimpleNamespace(card=903, card_type="items", tag=None, mode="random"),
        ]
    )

    scheduler_calls = []

    def _fake_scheduler(**kwargs):
        scheduler_calls.append(kwargs)
        return next(queue)

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_pdf_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_topic_cards_by_tag",
        return_value=[801, 802, 803, 804],
    ), patch(
        "session_selection.card_utils.get_item_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_youtube_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_webpage_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: list(ids),
    ), patch(
        "session_selection.get_card_from_scheduler", side_effect=_fake_scheduler
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [801, 802, 901, 902, 903]
    assert result.picked_meta[801]["selection_stage"] == "ordered_priority"
    assert result.picked_meta[802]["selection_stage"] == "ordered_priority"
    assert result.picked_meta[901]["selection_stage"] == "scheduler"
    assert 803 not in result.selected_ids
    assert 804 not in result.selected_ids
    assert scheduler_calls
    assert scheduler_calls[0]["tag_weights"] == {}
    assert "-tag:writing" in scheduler_calls[0]["topics_filter"]
    assert "-tag:writing" in scheduler_calls[0]["items_filter"]


def test_ordered_priority_tag_quota_matches_content_estimate_total():
    cfg = SchedulerConfig(
        session_card_count=50,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"writing": 0.41, "ai": 0.59},
        include_rest=True,
        pdf_rate=0.54,
        topics_rate=9 / 23,
        priority_order_enabled=True,
        priority_order_entries=[{"kind": "tag", "value": "writing", "order": 1}],
    )
    writing_ids = list(range(1000, 1030))
    fill_ids = iter(
        types.SimpleNamespace(card=card_id, card_type="items", tag="ai", mode="random")
        for card_id in range(2000, 2029)
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_pdf_cards_by_tag",
        return_value=writing_ids,
    ), patch(
        "session_selection.card_utils.get_topic_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_item_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_youtube_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_webpage_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: list(ids),
    ), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=lambda **_: next(fill_ids),
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids[:21] == writing_ids[:21]
    assert result.picked_meta[writing_ids[20]]["selection_stage"] == "ordered_priority"
    assert result.picked_meta[2000]["selection_stage"] == "scheduler"
    assert writing_ids[21] not in result.selected_ids
    assert result.stats.session["tags"]["writing"] == 21


def test_topic_tagged_cards_can_enter_topic_pool_without_topics_deck_filter():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        topics_filter="",
        items_filter="",
    )
    captured = {}

    def _fake_get(**kwargs):
        captured.update(kwargs)
        return types.SimpleNamespace(card=777, card_type="topics", tag=None, mode="priority")

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=_fake_get,
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [777]
    assert captured["topics_filter"] == ""
    assert captured["items_filter"] == ""


def test_soft_mode_keeps_trying_after_a_scheduler_miss():
    cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
    )
    queue = iter(
        [
            types.SimpleNamespace(card=None, card_type="items", tag=None, mode="priority"),
            types.SimpleNamespace(card=501, card_type="items", tag=None, mode="priority"),
            types.SimpleNamespace(card=502, card_type="topics", tag="writing", mode="random"),
        ]
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler", side_effect=lambda **_: next(queue)
    ):
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == [501, 502]
    assert result.picked_meta[501]["selection_stage"] == "scheduler"
    assert result.picked_meta[502]["selection_stage"] == "scheduler"


def test_large_empty_session_stops_after_a_bounded_number_of_misses():
    cfg = SchedulerConfig(
        session_card_count=9999,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
    )

    empty = types.SimpleNamespace(card=None, card_type="items", tag=None, mode="priority")
    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler",
        return_value=empty,
    ) as mock_scheduler:
        result = session_selection.select_session_cards(cfg, addon_dir="/tmp/unused")

    assert result.selected_ids == []
    assert mock_scheduler.call_count == session_selection._MAX_CONSECUTIVE_PICK_MISSES


def test_large_priority_overdue_catchup_reuses_pools_and_stops_at_exhaustion():
    cfg = SchedulerConfig(
        session_card_count=9999,
        enforce_priority=True,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        topics_rate=1.0,
        random_rate=0.0,
        pdf_rate=0.0,
        content_type_weights={"pdf": 0.20},
        phase_order=["content_types", "type", "mode"],
        phases_enabled={"content_types": True, "type": True, "mode": True},
    )
    pdf_ids = list(range(1, 21))
    topic_ids = list(range(1000, 3000))
    get_pdfs = patch(
        "session_selection.card_utils.get_all_pdf_cards",
        return_value=pdf_ids,
    )
    get_topics = patch(
        "session_selection.card_utils.get_all_topic_cards",
        return_value=topic_ids,
    )
    get_items = patch(
        "session_selection.card_utils.get_all_item_cards",
        return_value=[],
    )

    with patch("session_selection.StatsManager", _FakeStats), get_pdfs as pdf_pool, get_topics as topic_pool, get_items as item_pool, patch(
        "session_selection.card_utils.get_document_card_type",
        return_value="pdf",
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_kwargs: list(ids),
    ) as sort_pool, patch(
        "session_selection.get_card_from_scheduler",
        wraps=session_selection.get_card_from_scheduler,
    ) as scheduler_calls:
        picker = session_selection.SessionPicker(cfg, addon_dir="/tmp/unused")
        first_batch = picker.pick_until(1000)
        second_batch = picker.pick_until(cfg.session_card_count)
        result = picker.result()

    assert len(first_batch) == 1000
    assert len(second_batch) == len(pdf_ids) + len(topic_ids) - len(first_batch)
    assert len(result.selected_ids) == len(pdf_ids) + len(topic_ids)
    assert set(result.selected_ids[: len(pdf_ids)]) == set(pdf_ids)
    assert set(result.selected_ids[len(pdf_ids) :]) == set(topic_ids)
    pdf_pool.assert_called_once()
    topic_pool.assert_called_once()
    item_pool.assert_not_called()
    # The second transaction models auto-refill. It must reuse the first
    # transaction's sorted pools instead of sorting thousands of cards again.
    assert sort_pool.call_count <= 3
    assert scheduler_calls.call_count <= len(result.selected_ids) + 5 * session_selection._MAX_CONSECUTIVE_PICK_MISSES


def test_ordered_priority_quota_continues_across_repeated_pick_until_calls():
    cfg = SchedulerConfig(
        session_card_count=3,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"writing": 2 / 3},
        include_rest=True,
        priority_order_enabled=True,
        priority_order_entries=[{"kind": "tag", "value": "writing", "order": 1}],
    )
    queue = iter(
        [
            types.SimpleNamespace(card=900, card_type="items", tag=None, mode="random"),
        ]
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_pdf_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_topic_cards_by_tag",
        return_value=[101, 102, 103],
    ), patch(
        "session_selection.card_utils.get_item_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_youtube_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.get_webpage_cards_by_tag",
        return_value=[],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_: list(ids),
    ), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=lambda **_: next(queue),
    ):
        picker = session_selection.SessionPicker(cfg, addon_dir="/tmp/unused")
        assert picker.pick_until(2) == [101, 900]
        assert picker.pick_until(3) == [102]

    assert picker.selected_ids == [101, 900, 102]
    assert picker.picked_meta[101]["selection_stage"] == "ordered_priority"
    assert picker.picked_meta[102]["selection_stage"] == "ordered_priority"


def test_strict_content_type_quota_continues_across_refill_calls():
    cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=True,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        phase_order=["content_types"],
        phases_enabled={"content_types": True},
        content_type_weights={"pdf": 1.0},
    )
    calls = []
    queue = iter(
        [
            types.SimpleNamespace(card=501, card_type="pdf", tag=None, mode="random"),
            types.SimpleNamespace(card=502, card_type="pdf", tag=None, mode="priority"),
        ]
    )

    def _fake_get(**kwargs):
        calls.append(kwargs.get("force_card_type"))
        return next(queue)

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=_fake_get,
    ):
        picker = session_selection.SessionPicker(cfg, addon_dir="/tmp/unused")
        assert picker.pick_until(1) == [501]
        assert picker.pick_until(2) == [502]

    assert calls == ["pdf", "pdf"]


def test_strict_tag_quota_continues_cumulatively():
    cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=True,
        scheduler_scope="session",
        use_tags=True,
        tag_weights={"alpha": 1.0},
        include_rest=True,
        phase_order=["tags"],
        phases_enabled={"tags": True},
    )
    calls = []
    queue = iter(
        [
            types.SimpleNamespace(card=601, card_type="topics", tag="alpha", mode="priority"),
            types.SimpleNamespace(card=602, card_type="topics", tag="alpha", mode="priority"),
        ]
    )

    def _fake_get(**kwargs):
        calls.append(dict(kwargs.get("tag_weights") or {}))
        return next(queue)

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=_fake_get,
    ):
        picker = session_selection.SessionPicker(cfg, addon_dir="/tmp/unused")
        assert picker.pick_until(1) == [601]
        assert picker.pick_until(2) == [602]

    assert calls == [{"alpha": 1.0}, {"alpha": 1.0}]


def test_strict_type_and_mode_quotas_continue_cumulatively():
    type_cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=True,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        phase_order=["type"],
        phases_enabled={"type": True},
        topics_rate=1.0,
    )
    mode_cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=True,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        phase_order=["mode"],
        phases_enabled={"mode": True},
        random_rate=0.0,
    )
    type_calls = []
    mode_calls = []
    type_queue = iter(
        [
            types.SimpleNamespace(card=701, card_type="topics", tag=None, mode="random"),
            types.SimpleNamespace(card=702, card_type="topics", tag=None, mode="random"),
        ]
    )
    mode_queue = iter(
        [
            types.SimpleNamespace(card=801, card_type="items", tag=None, mode="priority"),
            types.SimpleNamespace(card=802, card_type="items", tag=None, mode="priority"),
        ]
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=lambda **kwargs: type_calls.append(kwargs.get("force_card_type")) or next(type_queue),
    ):
        picker = session_selection.SessionPicker(type_cfg, addon_dir="/tmp/unused")
        assert picker.pick_until(1) == [701]
        assert picker.pick_until(2) == [702]

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=lambda **kwargs: mode_calls.append(kwargs.get("force_mode")) or next(mode_queue),
    ):
        picker = session_selection.SessionPicker(mode_cfg, addon_dir="/tmp/unused")
        assert picker.pick_until(1) == [801]
        assert picker.pick_until(2) == [802]

    assert type_calls == ["topics", "topics"]
    assert mode_calls == ["priority", "priority"]


def test_soft_mode_continues_from_prior_scheduler_counts():
    cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
    )
    seen_counts = []
    queue = iter(
        [
            types.SimpleNamespace(card=901, card_type="topics", tag=None, mode="random"),
            types.SimpleNamespace(card=902, card_type="items", tag=None, mode="priority"),
        ]
    )

    def _fake_get(**kwargs):
        seen_counts.append(copy.deepcopy(kwargs["counts"]))
        return next(queue)

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=_fake_get,
    ):
        picker = session_selection.SessionPicker(cfg, addon_dir="/tmp/unused")
        assert picker.pick_until(1) == [901]
        assert picker.pick_until(2) == [902]

    assert seen_counts[0]["type"] == {}
    assert seen_counts[1]["type"] == {"topics": 1}


def test_pick_next_prevents_duplicates_across_many_calls():
    cfg = SchedulerConfig(
        session_card_count=3,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
    )

    def _fake_get(**kwargs):
        exclude_ids = set(kwargs.get("exclude_ids") or set())
        if 701 not in exclude_ids:
            return types.SimpleNamespace(card=701, card_type="items", tag=None, mode="random")
        if 702 not in exclude_ids:
            return types.SimpleNamespace(card=702, card_type="items", tag=None, mode="random")
        return types.SimpleNamespace(card=None, card_type=None, tag=None, mode=None)

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=_fake_get,
    ):
        picker = session_selection.SessionPicker(cfg, addon_dir="/tmp/unused")
        assert picker.pick_next() == 701
        assert picker.pick_next() == 702
        assert picker.pick_next() is None

    assert picker.selected_ids == [701, 702]


def test_snapshot_restore_reproduces_continued_picking():
    cfg = SchedulerConfig(
        session_card_count=3,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
    )

    def _fake_get(**kwargs):
        exclude_ids = set(kwargs.get("exclude_ids") or set())
        for cid, card_type in ((801, "topics"), (802, "items"), (803, "pdf")):
            if cid not in exclude_ids:
                return types.SimpleNamespace(card=cid, card_type=card_type, tag=None, mode="random")
        return types.SimpleNamespace(card=None, card_type=None, tag=None, mode=None)

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler",
        side_effect=_fake_get,
    ):
        picker = session_selection.SessionPicker(cfg, addon_dir="/tmp/unused")
        assert picker.pick_until(2) == [801, 802]
        snapshot = picker.snapshot()

        restored = session_selection.SessionPicker(
            cfg,
            addon_dir="/tmp/unused",
            snapshot=snapshot,
        )
        assert restored.pick_until(3) == [803]

    assert restored.selected_ids == [801, 802, 803]


def test_picker_forwards_background_collection_and_resolved_classifier():
    cfg = SchedulerConfig(
        session_card_count=1,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
    )
    collection = object()
    classifier = object()
    captured = {}

    def _fake_get(**kwargs):
        captured.update(kwargs)
        return types.SimpleNamespace(
            card=901,
            card_type="items",
            tag=None,
            mode="random",
        )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.get_card_from_scheduler", side_effect=_fake_get
    ):
        picker = session_selection.SessionPicker(
            cfg,
            addon_dir="/tmp/unused",
            col=collection,
            topic_classifier=classifier,
            profile="Profile",
        )
        assert picker.pick_until(1) == [901]

    assert captured["col"] is collection
    assert captured["topic_classifier"] is classifier
    assert captured["profile"] == "Profile"


def test_same_picker_rollback_rewinds_priority_cursor_without_resorting():
    cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        topics_rate=0.0,
        random_rate=0.0,
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_all_item_cards",
        return_value=[901, 902],
    ), patch(
        "session_selection.card_utils.get_all_topic_cards",
        return_value=[],
    ), patch(
        "session_selection.card_utils.sort_cards_for_priority_mode",
        side_effect=lambda ids, **_kwargs: list(ids),
    ) as sort_pool:
        picker = session_selection.SessionPicker(cfg, addon_dir="/tmp/unused")
        assert picker.pick_until(1) == [901]
        snapshot = picker.snapshot()
        assert picker.pick_until(2) == [902]

        picker._restore_snapshot(snapshot)
        assert picker.pick_until(2) == [902]

    assert picker.selected_ids == [901, 902]
    sort_pool.assert_called_once()


def test_same_picker_rollback_rewinds_random_cursor_without_reshuffling():
    cfg = SchedulerConfig(
        session_card_count=2,
        enforce_priority=False,
        scheduler_scope="session",
        use_tags=False,
        tag_weights={},
        include_rest=True,
        topics_rate=0.0,
        random_rate=1.0,
    )

    with patch("session_selection.StatsManager", _FakeStats), patch(
        "session_selection.card_utils.get_all_item_cards",
        return_value=[911, 912],
    ) as item_pool, patch(
        "session_selection.card_utils.get_all_topic_cards",
        return_value=[],
    ), patch(
        "scheduler.random.shuffle",
        side_effect=lambda _ids: None,
    ) as shuffle, patch(
        "scheduler.random.choice",
        side_effect=lambda ids: ids[0],
    ):
        picker = session_selection.SessionPicker(cfg, addon_dir="/tmp/unused")
        assert picker.pick_until(1) == [911]
        snapshot = picker.snapshot()
        assert picker.pick_until(2) == [912]

        picker._restore_snapshot(snapshot)
        assert picker.pick_until(2) == [912]

    assert picker.selected_ids == [911, 912]
    item_pool.assert_called_once()
    shuffle.assert_called_once()

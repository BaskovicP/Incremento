"""Tests for backend/cards.py"""
import sys
import sqlite3
import types
from unittest.mock import MagicMock, patch

import cards
import priority_manager
import pytest


def test_priority_sort_falls_back_safely_without_an_active_collection():
    with patch("cards.mw", types.SimpleNamespace()):
        assert cards.sort_cards_for_priority_mode([30, 10, 20]) == [10, 20, 30]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_mock_mw(find_cards_return=None, db_rows=None):
    """Build a minimal mw mock.

    db.all() is the SQL path used by card due lookups.
    """
    mock_mw = MagicMock()
    mock_mw.col.find_cards.return_value = find_cards_return or []
    mock_mw.col.db.all.return_value = db_rows or []
    return mock_mw


# ---------------------------------------------------------------------------
# _sort_by_due
# ---------------------------------------------------------------------------


class TestSortByDue:
    def test_empty_input_returns_empty_list(self):
        with patch("cards.mw") as mock_mw:
            result = cards._sort_by_due([])
        assert result == []
        mock_mw.col.db.all.assert_not_called()

    def test_sorts_ascending_by_due(self):
        """Cards with lower due values (most overdue) should come first."""
        card_ids = [101, 102, 103]
        db_rows = [(101, 30), (102, 10), (103, 20)]
        with patch("cards.mw") as mock_mw:
            mock_mw.col.db.all.return_value = db_rows
            result = cards._sort_by_due(card_ids)
        assert result == [102, 103, 101]

    def test_single_card_returns_single_element_list(self):
        with patch("cards.mw") as mock_mw:
            mock_mw.col.db.all.return_value = [(42, 99)]
            result = cards._sort_by_due([42])
        assert result == [42]

    def test_cards_with_equal_due_preserved(self):
        """Cards with identical due values should all appear in the result."""
        card_ids = [1, 2, 3]
        db_rows = [(1, 5), (2, 5), (3, 5)]
        with patch("cards.mw") as mock_mw:
            mock_mw.col.db.all.return_value = db_rows
            result = cards._sort_by_due(card_ids)
        assert sorted(result) == [1, 2, 3]

    def test_missing_card_in_db_defaults_to_zero(self):
        """If a card_id isn't in the DB result, due defaults to 0 (sorts first)."""
        card_ids = [10, 20]
        # Only card 20 in DB rows; card 10 gets default due=0
        db_rows = [(20, 50)]
        with patch("cards.mw") as mock_mw:
            mock_mw.col.db.all.return_value = db_rows
            result = cards._sort_by_due(card_ids)
        assert result[0] == 10
        assert result[1] == 20

    def test_query_uses_correct_placeholders(self):
        """db.all() should be called with one placeholder per card id."""
        card_ids = [7, 8, 9]
        with patch("cards.mw") as mock_mw:
            mock_mw.col.db.all.return_value = [(7, 1), (8, 2), (9, 3)]
            cards._sort_by_due(card_ids)
            sql_arg = mock_mw.col.db.all.call_args[0][0]
        assert sql_arg.count("?") == 3

    def test_due_lookup_batches_large_inputs(self):
        """Large collections must not generate one oversized SQL variable list."""
        card_ids = [5, 4, 3, 2, 1]

        def db_all(_sql, *params):
            assert len(params) <= 2
            return [(cid, cid) for cid in params]

        with patch("cards.mw") as mock_mw, patch.object(
            cards, "_SQL_VARIABLE_CHUNK_SIZE", 2
        ):
            mock_mw.col.db.all.side_effect = db_all
            result = cards._sort_by_due(card_ids)

        assert result == [1, 2, 3, 4, 5]
        assert mock_mw.col.db.all.call_count == 3


class TestSortCardsForPriorityMode:
    @pytest.mark.parametrize("lower", [True, False])
    def test_live_first_pick_matches_full_priority_order_for_dense_and_sparse_pools(self, tmp_path, lower):
        root, profile = str(tmp_path), "Priority"
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE cards (id INTEGER PRIMARY KEY, due INTEGER)")
        due = {cid: (cid // 3) % 43 for cid in range(1, 22_001)}
        db.executemany("INSERT INTO cards VALUES (?,?)", due.items())
        returned = []

        def all_rows(sql, *args):
            rows = db.execute(sql, args).fetchall()
            returned.append(len(rows))
            return rows

        col = types.SimpleNamespace(db=types.SimpleNamespace(all=all_rows))
        try:
            for ids in (list(range(2, 22_001)), list(range(12_001, 13_002))):
                for priorities in ({}, {cid: 1 if lower else 99 for cid in (12_007, 12_091)}):
                    priority_manager.set_priorities(root, profile, priorities.items())
                    expected = min(ids, key=lambda cid: (
                        priorities.get(cid, 50) * (1 if lower else -1), due[cid], cid))
                    assert cards.sort_cards_for_priority_mode(ids, root, lower, col=col, profile=profile,
                                                              first_live_only=True) == [expected]
                    assert sum(returned) <= 64 + (len(ids) // 900 + 1)
                    returned.clear()
                    with priority_manager.get_connection(root, profile) as conn:
                        conn.execute("DELETE FROM priorities")
        finally:
            db.close()

    @pytest.mark.parametrize("candidate_count", [50, 1_100])
    def test_narrow_pool_never_scans_the_profile_priority_table(self, tmp_path, candidate_count):
        root, profile = str(tmp_path), "Sorting"
        conn = priority_manager.get_connection(root, profile)
        with conn:
            conn.executemany(
                "INSERT INTO priorities(card_id, priority) VALUES (?, ?)",
                ((cid, cid % 9) for cid in range(1, 30_001)),
            )
        candidates = [*range(candidate_count, 0, -1), 35_000]
        # Count SQLite VM instructions rather than asserting elapsed time or a
        # particular SQL string. Indexed lookup scales with the candidate list.
        batches = []
        conn.set_progress_handler(lambda: batches.append(1) or 0, 1000)
        try:
            ordered = cards.sort_cards_for_priority_mode(
                candidates, root, profile=profile, col=types.SimpleNamespace(),
            )
        finally:
            conn.set_progress_handler(None, 0)

        assert ordered == sorted(candidates, key=lambda cid: (cid % 9 if cid <= 30_000 else 50, cid))
        assert len(batches) <= 5 + candidate_count // 40

    def test_dense_pool_bounds_queries_and_sorts_only_requested_cards(self, tmp_path):
        root, profile = str(tmp_path), "Dense"
        conn = priority_manager.get_connection(root, profile)
        with conn:
            conn.executemany(
                "INSERT INTO priorities(card_id, priority) VALUES (?, ?)",
                ((cid, cid % 100) for cid in range(1, 12_001)),
            )
        candidates = [cid for cid in range(1, 12_001) if cid % 5] + [1, 20_000]
        statements = []
        conn.set_trace_callback(statements.append)
        try:
            ordered = cards.sort_cards_for_priority_mode(
                candidates, root, profile=profile, col=types.SimpleNamespace(),
            )
        finally:
            conn.set_trace_callback(None)

        assert ordered == sorted(candidates, key=lambda cid: (cid % 100 if cid <= 12_000 else 50, cid))
        assert len([sql for sql in statements if "from priorities" in sql.lower()]) <= 3

    def test_lower_priority_more_important_sorts_by_priority_then_due(self):
        card_ids = [101, 102, 103]
        db_rows = [(101, 30), (102, 10), (103, 20)]
        with patch("cards.mw") as mock_mw, patch(
            "cards.get_sort_priorities",
            return_value={101: 70.0, 102: 20.0, 103: 20.0},
        ):
            mock_mw.col.db.all.return_value = db_rows
            result = cards.sort_cards_for_priority_mode(
                card_ids,
                addon_dir="/tmp/unused",
                lower_is_more_important=True,
            )
        assert result == [102, 103, 101]

    def test_higher_priority_more_important_sorts_by_priority_then_due(self):
        card_ids = [101, 102, 103]
        db_rows = [(101, 30), (102, 10), (103, 20)]
        with patch("cards.mw") as mock_mw, patch(
            "cards.get_sort_priorities",
            return_value={101: 70.0, 102: 20.0, 103: 70.0},
        ):
            mock_mw.col.db.all.return_value = db_rows
            result = cards.sort_cards_for_priority_mode(
                card_ids,
                addon_dir="/tmp/unused",
                lower_is_more_important=False,
            )
        assert result == [103, 101, 102]

    def test_without_addon_dir_falls_back_to_due_order(self):
        card_ids = [101, 102, 103]
        db_rows = [(101, 30), (102, 10), (103, 20)]
        with patch("cards.mw") as mock_mw, patch(
            "cards.get_sort_priorities"
        ) as mock_get_priorities:
            mock_mw.col.db.all.return_value = db_rows
            result = cards.sort_cards_for_priority_mode(card_ids, addon_dir=None)
        mock_get_priorities.assert_not_called()
        assert result == [102, 103, 101]


# ---------------------------------------------------------------------------
# get_all_topic_cards
# ---------------------------------------------------------------------------


class TestGetAllTopicCards:
    def test_returns_sorted_list(self):
        card_map = {3: object(), 1: object(), 2: object()}
        with patch("cards.mw") as mock_mw, patch(
            "cards.is_topic_card",
            side_effect=lambda card: card is not card_map[2],
        ):
            mock_mw.col.find_cards.return_value = [3, 1, 2]
            mock_mw.col.db.all.return_value = [(3, 30), (1, 10), (2, 20)]
            mock_mw.col.get_card.side_effect = lambda cid: card_map[cid]
            cards.clear_topic_item_cache()
            result = cards.get_all_topic_cards()
        assert result == [1, 3]

    def test_passes_topics_filter_in_query(self):
        with patch("cards.mw") as mock_mw, patch(
            "cards.is_topic_card", return_value=False
        ):
            mock_mw.col.find_cards.return_value = []
            mock_mw.col.db.all.return_value = []
            cards.clear_topic_item_cache()
            cards.get_all_topic_cards(topics_filter="deck:MyTopics")
            call_arg = mock_mw.col.find_cards.call_args[0][0]
        assert "deck:MyTopics" in call_arg

    def test_empty_result_returns_empty_list(self):
        with patch("cards.mw") as mock_mw, patch(
            "cards.is_topic_card", return_value=False
        ):
            mock_mw.col.find_cards.return_value = []
            mock_mw.col.db.all.return_value = []
            cards.clear_topic_item_cache()
            result = cards.get_all_topic_cards()
        assert result == []

    def test_passes_ready_filter_in_query(self):
        with patch("cards.mw") as mock_mw, patch(
            "cards.is_topic_card", return_value=False
        ):
            mock_mw.col.find_cards.return_value = []
            mock_mw.col.db.all.return_value = []
            cards.clear_topic_item_cache()
            cards.get_all_topic_cards(ready_filter="is:due")
            call_arg = mock_mw.col.find_cards.call_args[0][0]
        assert "is:due" in call_arg


# ---------------------------------------------------------------------------
# get_all_item_cards
# ---------------------------------------------------------------------------


class TestGetAllItemCards:
    def test_returns_sorted_list(self):
        card_map = {200: object(), 100: object()}
        with patch("cards.mw") as mock_mw, patch(
            "cards.is_topic_card",
            side_effect=lambda card: card is card_map[200],
        ):
            mock_mw.col.find_cards.return_value = [200, 100]
            mock_mw.col.db.all.return_value = [(200, 100), (100, 50)]
            mock_mw.col.get_card.side_effect = lambda cid: card_map[cid]
            cards.clear_topic_item_cache()
            result = cards.get_all_item_cards()
        assert result == [100]

    def test_passes_items_filter_in_query(self):
        with patch("cards.mw") as mock_mw, patch(
            "cards.is_topic_card", return_value=False
        ):
            mock_mw.col.find_cards.return_value = []
            mock_mw.col.db.all.return_value = []
            cards.clear_topic_item_cache()
            cards.get_all_item_cards(items_filter="-deck:Topics")
            call_arg = mock_mw.col.find_cards.call_args[0][0]
        assert "-deck:Topics" in call_arg

    def test_empty_collection_returns_empty_list(self):
        with patch("cards.mw") as mock_mw, patch(
            "cards.is_topic_card", return_value=False
        ):
            mock_mw.col.find_cards.return_value = []
            mock_mw.col.db.all.return_value = []
            cards.clear_topic_item_cache()
            result = cards.get_all_item_cards()
        assert result == []

    def test_topic_and_item_results_share_one_classification_scan(self):
        card_map = {1: object(), 2: object(), 3: object()}
        classifier = MagicMock()
        classifier.cache_key = ("stable-rules",)
        with patch("cards.mw") as mock_mw, patch(
            "cards.resolve_topic_card_classifier", return_value=classifier
        ) as resolve_classifier, patch(
            "cards.is_topic_card",
            side_effect=lambda card, **_kwargs: card in {card_map[1], card_map[3]},
        ) as classify:
            mock_mw.col.find_cards.return_value = [3, 2, 1]
            mock_mw.col.db.all.return_value = [(1, 1), (2, 2), (3, 3)]
            mock_mw.col.get_card.side_effect = lambda cid: card_map[cid]
            cards.clear_topic_item_cache()

            topics = cards.get_all_topic_cards(ready_filter="is:due")
            items = cards.get_all_item_cards(ready_filter="is:due")

        assert topics == [1, 3]
        assert items == [2]
        assert mock_mw.col.find_cards.call_count == 1
        assert classify.call_count == 3
        assert resolve_classifier.call_count == 2

    def test_cache_rejects_recycled_collection_identity(self):
        classifier = MagicMock()
        classifier.cache_key = ("stable-rules",)

        def _collection(card_id):
            collection = MagicMock()
            collection.find_cards.return_value = [card_id]
            collection.db.all.return_value = [(card_id, card_id)]
            collection.get_card.return_value = object()
            return collection

        first = _collection(101)
        second = _collection(202)
        cards.clear_topic_item_cache()
        with patch("cards.id", return_value=777, create=True), patch(
            "cards.resolve_topic_card_classifier", return_value=classifier
        ), patch("cards.is_topic_card", return_value=False):
            assert cards.get_all_item_cards(col=first) == [101]
            assert cards.get_all_item_cards(col=second) == [202]


class TestBulkTopicItemClassification:
    @staticmethod
    def _classifier():
        return types.SimpleNamespace(
            enabled_note_type_names=frozenset({"Incremento PDF"}),
            topic_tags=frozenset({"topic"}),
            item_tags=frozenset({"item"}),
            topics_deck_name="Topics",
            cache_key=("bulk-rules",),
        )

    def test_batch_partition_matches_item_override_and_topic_rules(self):
        rows = {
            # cid: (did, odid, mid, tags)
            1: (10, 0, 100, ""),                 # enabled note type
            2: (20, 0, 200, " topic "),          # configured topic tag
            3: (30, 0, 200, ""),                 # Topics child deck
            4: (10, 0, 100, " item topic "),     # item tag overrides all
            5: (20, 30, 200, ""),                # original Topics deck
            6: (20, 0, 200, ""),                 # ordinary item
        }

        class _Db:
            def all(self, sql, *params):
                assert "JOIN notes" in sql
                return [
                    (cid, *rows[cid])
                    for cid in params
                    if cid in rows
                ]

        collection = types.SimpleNamespace(
            db=_Db(),
            models=types.SimpleNamespace(
                get=lambda mid: {
                    "name": "Incremento PDF" if mid == 100 else "Basic"
                }
            ),
            decks=types.SimpleNamespace(
                get=lambda did: {
                    "name": {
                        10: "Other",
                        20: "General",
                        30: "Topics::Child",
                    }.get(did, "")
                }
            ),
        )

        result = cards._bulk_classify_candidate_ids(
            [6, 5, 4, 3, 2, 1, 999],
            collection=collection,
            classifier=self._classifier(),
        )

        assert result == ([5, 3, 2, 1], [6, 4])

    def test_runtime_path_avoids_per_card_loading(self):
        collection = MagicMock()
        collection.find_cards.return_value = [3, 1, 2]
        collection.db.all.return_value = [(1, 10), (2, 20), (3, 30)]
        classifier = self._classifier()

        with patch.object(
            cards, "_supports_bulk_topic_classification", return_value=True
        ), patch.object(
            cards,
            "_bulk_classify_candidate_ids",
            return_value=([1, 3], [2]),
        ) as classify:
            cards.clear_topic_item_cache()
            topics = cards.get_all_topic_cards(
                col=collection,
                topic_classifier=classifier,
            )
            items = cards.get_all_item_cards(
                col=collection,
                topic_classifier=classifier,
            )

        assert topics == [1, 3]
        assert items == [2]
        classify.assert_called_once()
        collection.get_card.assert_not_called()

    def test_batch_failure_falls_back_to_card_api(self):
        card_map = {1: object(), 2: object()}
        collection = MagicMock()
        collection.find_cards.return_value = [1, 2]
        collection.db.all.return_value = [(1, 1), (2, 2)]
        collection.get_card.side_effect = lambda cid: card_map[cid]
        classifier = self._classifier()

        with patch.object(
            cards, "_supports_bulk_topic_classification", return_value=True
        ), patch.object(
            cards, "_bulk_classify_candidate_ids", return_value=None
        ), patch.object(
            cards,
            "is_topic_card",
            side_effect=lambda card, **_kwargs: card is card_map[1],
        ):
            cards.clear_topic_item_cache()
            topics = cards.get_all_topic_cards(
                col=collection,
                topic_classifier=classifier,
            )

        assert topics == [1]
        assert collection.get_card.call_count == 2


# ---------------------------------------------------------------------------
# get_topic_cards_by_tag / get_item_cards_by_tag
# ---------------------------------------------------------------------------


class TestGetCardsByTag:
    def test_topic_tag_filter_includes_tag_in_query(self):
        with patch("cards.mw") as mock_mw, patch(
            "cards.is_topic_card", return_value=False
        ):
            mock_mw.col.find_cards.return_value = []
            mock_mw.col.db.all.return_value = []
            cards.clear_topic_item_cache()
            cards.get_topic_cards_by_tag("physics")
            call_arg = mock_mw.col.find_cards.call_args[0][0]
        assert "tag:physics" in call_arg

    def test_item_tag_filter_includes_tag_in_query(self):
        with patch("cards.mw") as mock_mw, patch(
            "cards.is_topic_card", return_value=False
        ):
            mock_mw.col.find_cards.return_value = []
            mock_mw.col.db.all.return_value = []
            cards.clear_topic_item_cache()
            cards.get_item_cards_by_tag("history")
            call_arg = mock_mw.col.find_cards.call_args[0][0]
        assert "tag:history" in call_arg

    def test_topic_tag_returns_sorted_result(self):
        card_map = {5: object(), 3: object(), 4: object()}
        with patch("cards.mw") as mock_mw, patch(
            "cards.is_topic_card",
            side_effect=lambda card: card is not card_map[4],
        ):
            mock_mw.col.find_cards.return_value = [5, 3, 4]
            mock_mw.col.db.all.return_value = [(5, 50), (3, 10), (4, 30)]
            mock_mw.col.get_card.side_effect = lambda cid: card_map[cid]
            cards.clear_topic_item_cache()
            result = cards.get_topic_cards_by_tag("science")
        assert result == [3, 5]


# ---------------------------------------------------------------------------
# get_all_ready_card_ids (line 29)
# ---------------------------------------------------------------------------


class TestGetAllReadyCardIds:
    def test_default_ready_filter_excludes_learning_steps_not_due_yet(self):
        assert "(is:learn is:due)" in cards.all_ready_cards_filter
        assert "is:due OR is:learn" not in cards.all_ready_cards_filter

    def test_calls_find_cards_with_filter(self):
        with patch("cards.mw") as mock_mw:
            mock_mw.col.find_cards.return_value = [1, 2, 3]
            result = cards.get_all_ready_card_ids()
        assert result == [1, 2, 3]
        call_arg = mock_mw.col.find_cards.call_args[0][0]
        assert "is:due" in call_arg or "is:new" in call_arg or "is:learn" in call_arg
        assert "-is:suspended" in call_arg


# ---------------------------------------------------------------------------
# get_all_pdf_cards (line 105)
# ---------------------------------------------------------------------------


class TestGetAllPdfCards:
    def test_returns_pdf_cards_sorted(self):
        with patch("cards.mw") as mock_mw:
            mock_mw.col.find_cards.return_value = [200, 100]
            mock_mw.col.db.all.return_value = [(200, 50), (100, 10)]
            result = cards.get_all_pdf_cards()
        assert result == [100, 200]

    def test_excludes_suspended_from_query(self):
        with patch("cards.mw") as mock_mw:
            mock_mw.col.find_cards.return_value = []
            mock_mw.col.db.all.return_value = []
            cards.get_all_pdf_cards()
            call_arg = mock_mw.col.find_cards.call_args[0][0]
        assert "-is:suspended" in call_arg

    def test_custom_pdf_filter(self):
        with patch("cards.mw") as mock_mw:
            mock_mw.col.find_cards.return_value = []
            mock_mw.col.db.all.return_value = []
            cards.get_all_pdf_cards(pdf_filter='note:"My PDF"')
            call_arg = mock_mw.col.find_cards.call_args[0][0]
        assert 'note:"My PDF"' in call_arg

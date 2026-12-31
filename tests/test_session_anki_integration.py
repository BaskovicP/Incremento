"""Real-Anki checks for the filtered-deck state Incremento preserves on exit."""

from __future__ import annotations

import os
import subprocess
import sys
from textwrap import dedent

import pytest


def test_reading_plan_gates_document_cards_and_refreshes_cached_refill(tmp_path):
    script = dedent("""
        import random
        import sys
        from anki.collection import Collection
        from backend import session
        from backend.reading_plan import ReadingPlan
        from backend.scheduler_config import SchedulerConfig
        from backend.session_selection import SessionPicker

        root = sys.argv[1]
        random.seed(17)
        col = Collection(root + "/reading.anki2")
        try:
            basic = col.models.by_name("Basic")
            pdf = col.models.copy(basic)
            pdf["name"] = "Incremento PDF"
            col.models.update_dict(pdf)
            epub = col.models.copy(basic)
            epub["name"] = "Incremento EPUB"
            col.models.update_dict(epub)

            def add(model, title):
                note = col.new_note(model)
                note["Front"] = title
                if model is not basic:
                    note.tags = ["topic"]
                col.add_note(note, 1)
                return note.cards()[0].id

            first = add(pdf, "First book")
            second = add(epub, "Second book")
            extract = add(basic, "Extracted from Second book")
            plan = ReadingPlan((first, second))
            cfg = SchedulerConfig(session_card_count=3, topics_rate=0.65, pdf_rate=1,
                                  random_rate=1, use_tags=False, items_filter="deck:Default")
            picker = SessionPicker(cfg, root, col=col, profile="Fixture", reading_plan=plan,
                                   session_deck_name="Reading")
            assert set(picker.pick_until(3)) == {first, extract}, picker.selected_ids
            assert picker.reading_plan_pending == (first, second)
            initial = picker.selected_ids[:]
            deck = session._prepare_filtered_review_deck(initial, deck_name="Reading",
                                                         preserve_order=True, col=col, return_result=True)
            assert set(col.find_cards(f"did:{deck.deck_id}")) == {first, extract}
            state = session._ActiveIncrementoSessionState(
                cfg, picker.stats, picker, "Reading", 3, True, dict(picker.picked_meta),
                initial, auto_refill_enabled=True,
            )

            finished = ReadingPlan(plan.order, frozenset({first}))
            refill = session._maybe_auto_refill_active_session(state, col=col, return_result=True,
                                                               reading_plan=finished)
            assert refill.new_ids == [second]
            assert set(col.find_cards(f"did:{deck.deck_id}")) == {second, extract}

            # A saved preview can contain a book that was eligible before reordering.
            col.sched.empty_filtered_deck(deck.deck_id)
            reopened = SessionPicker(cfg, root, col=col, profile="Fixture",
                                     reading_plan=plan, snapshot=picker.snapshot())
            assert reopened.selected_ids == [extract]
            assert reopened.pick_until(3) == [first]
        finally:
            col.close()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=os.path.dirname(os.path.dirname(__file__)),
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("name", ["Incremento Session", "Incremento Session (Fixture)"])
def test_existing_session_refills_on_restart_and_keeps_its_original_target(tmp_path, name):
    script = dedent("""
        import sys
        from collections import deque
        from types import SimpleNamespace

        from anki.collection import Collection
        from backend import session

        root = sys.argv[1]
        filename = root + "/resume.anki2"
        col = Collection(filename)
        name = sys.argv[2]
        ids = []
        for i in range(65):
            note = col.new_note(col.models.by_name("Basic"))
            note["Front"] = f"Fixture {i}"
            col.add_note(note, 1)
            ids.extend(note.card_ids())
        did = session._prepare_filtered_review_deck(ids[:10], deck_name=name, preserve_order=True, col=col)
        col.close()

        col = Collection(filename)
        try:
            hooks = SimpleNamespace(
                reviewer_will_end=[], state_did_change=[], reviewer_did_show_question=[],
                reviewer_did_show_answer=[], reviewer_did_answer_card=[],
            )
            config = {
                "dialog": {"session_card_count": 20, "auto_refill_session": False},
                "scheduler_presets": {"Fixture": {
                    "session_card_count": 50, "auto_refill_session": True, "topics_slider": 100,
                }},
            }
            if name == "Incremento Session":
                config["dialog"] = {**config["scheduler_presets"]["Fixture"], "selected_profile": "Fixture"}
            tasks = deque()
            shown = []
            def deck_size():
                return len(col.find_cards(f"did:{did}"))
            def drain():
                for _ in range(30):
                    if not tasks:
                        return
                    tasks.popleft()()
                raise AssertionError("Review did not settle")

            session._ADDON_DIR = root
            session._active_profile = lambda: "Fixture"
            session.gui_hooks = hooks
            reviewer = SimpleNamespace(nextCard=lambda: shown.append(deck_size()))
            session.mw = SimpleNamespace(state="review", col=col, reviewer=reviewer, addonManager=object())
            session.QTimer = SimpleNamespace(singleShot=lambda ms, callback: tasks.append(callback))
            session.load_addon_config = lambda *_: config
            def run(**kwargs):
                kwargs["success"](kwargs["op"](col))
            session._run_collection_query = run
            session._run_collection_operation = run

            assert deck_size() == 10
            session.resume_incremento_session_on_review("review", "overview")
            reviewer.nextCard()
            drain()
            assert shown == [50], shown
            card = col.get_card(col.sched.get_queued_cards().cards[0].card.id)
            card.start_timer()
            col.sched.answerCard(card, 4)
            for hook in hooks.reviewer_did_answer_card:
                hook(reviewer, card, 4)
            reviewer.nextCard()
            drain()
            assert shown == [50, 50], shown
            assert card.id not in col.find_cards(f"did:{did}")

            # The restored deck should use its checkpoint even if the preset
            # and dialog defaults change before the next Anki launch.
            for hook in list(hooks.reviewer_will_end):
                hook()
            col.close()
            col = Collection(filename)
            session.mw.col = col
            session._paused_incremento_session = None
            config["dialog"] = {"session_card_count": 20, "auto_refill_session": False}
            config["scheduler_presets"]["Fixture"] = config["dialog"]
            card = col.get_card(col.sched.get_queued_cards().cards[0].card.id)
            card.start_timer()
            col.sched.answerCard(card, 4)
            assert deck_size() == 49
            session.resume_incremento_session_on_review("review", "overview")
            reviewer.nextCard()
            drain()
            assert shown == [50, 50, 50], shown
            assert len(hooks.reviewer_did_answer_card) == 1
        finally:
            col.close()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path), name], cwd=os.path.dirname(os.path.dirname(__file__)),
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_tag_heavy_selection_reuses_compatible_searches_with_identical_picks(tmp_path):
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    script = dedent(r"""
        import random
        import sys
        from unittest.mock import patch
        from anki.collection import Collection
        from backend import cards
        from backend.scheduler_config import SchedulerConfig
        from backend.session_selection import SessionPicker
        from backend.topic_scheduler import resolve_topic_card_classifier

        root = sys.argv[1]
        col = Collection(root + "/tags.anki2")
        try:
            model = col.models.by_name("Basic")
            home = col.decks.id("Home")
            other = col.decks.id("Other")
            tags = [f"tag{i}" for i in range(16)] + ["skill", "read::later", "re::leaf", "nc::leaf"]
            for i in range(240):
                note = col.new_note(model)
                note["Front"] = f"synthetic-{i}"
                primary = tags[i % 20].upper() + "::child"
                if i % 20 == 16:
                    primary = "ſKill::child"
                note.tags = [primary, tags[(i + 1) % 20], "prefix::leaf", "čitanje"]
                if i % 4 == 0:
                    note.tags.append("topic")
                if i % 12 == 0:
                    note.tags.append("item")
                col.add_note(note, home if i % 7 else other)
            # Interleaved repeated due values expose changes in tie order.
            col.db.execute("UPDATE cards SET due = nid % 11")
            col.db.execute("UPDATE cards SET queue = -1 WHERE nid % 19 = 0")
            col.db.execute("ANALYZE")
            cfg = SchedulerConfig(
                session_card_count=60, topics_rate=0.4,
                use_tags=True, tag_weights=dict.fromkeys(tags, 1 / len(tags)),
                items_filter='deck:Home OR tag:missing', include_rest=False,
            )
            classifier = resolve_topic_card_classifier({})
            search = col.find_cards

            def choose(seed, rate, refill=False, remove=None):
                cfg.random_rate = rate
                queries = []
                def find(query, *args, **kwargs):
                    queries.append(query)
                    return search(query, *args, **kwargs)
                random.seed(seed)
                with patch.object(col, "find_cards", side_effect=find):
                    picker = SessionPicker(cfg, root, col=col, profile="Fixture",
                        topic_classifier=classifier, session_deck_name="Incremento Session")
                    picker.pick_until(cfg.session_card_count)
                    initial_queries = queries[:]
                    next_cards = []
                    if refill:
                        if remove is not None:
                            col.db.execute("UPDATE cards SET queue = -1 WHERE id = ?", remove)
                        try:
                            next_cards = picker.pick_for_refill(68, deck_id=999, col=col)
                        finally:
                            if remove is not None:
                                col.db.execute("UPDATE cards SET queue = 0 WHERE id = ?", remove)
                return picker.snapshot(), random.getstate(), initial_queries, next_cards

            for seed, rate in ((13, 1), (2, 0), (7, 0.5)):
                # Disable the shared path while retaining real Anki, caches,
                # classification, and all normal scheduler choices.
                with patch.object(cards, "_SESSION_TAG_BATCH_THRESHOLD", 100000):
                    expected, rng, original, _ = choose(seed, rate)
                actual, new_rng, batched, _ = choose(seed, rate)
                assert len(actual.selected_ids) == cfg.session_card_count
                assert actual == expected
                assert new_rng == rng
                assert any("tag:re::leaf " in query for query in batched)
                assert any("tag:nc::leaf " in query for query in batched)
                assert len(batched) < len(original) * 0.6, (len(batched), len(original))

            with patch.object(cards, "_SESSION_TAG_BATCH_THRESHOLD", 100000):
                _, _, _, refill = choose(13, 1, refill=True)
                assert refill
                removed = refill[0]
                expected, rng, _, replacement = choose(13, 1, refill=True, remove=removed)
            actual, new_rng, _, next_cards = choose(13, 1, refill=True, remove=removed)
            assert next_cards and removed not in next_cards
            assert next_cards == replacement
            assert actual == expected
            assert new_rng == rng
        finally:
            col.close()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=repo_root, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_document_topic_hierarchy_respects_classification_endpoints_strict_quotas_and_refill():
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    script = dedent(
        r"""
        import os
        import tempfile
        from unittest.mock import patch

        from anki.collection import Collection
        from backend.cards import get_all_pdf_cards
        from backend.scheduler import get_card_from_scheduler
        from backend.scheduler_config import SchedulerConfig
        from backend.session_selection import SessionPicker
        from backend.topic_scheduler import TopicCardClassifier
        from backend import session as incremento_session

        with tempfile.TemporaryDirectory(prefix="incremento-document-topic-mix-") as root:
            col = Collection(os.path.join(root, "collection.anki2"))
            try:
                basic = col.models.by_name("Basic")
                for name in ("Incremento PDF", "Incremento EPUB"):
                    model = col.models.copy(basic)
                    model["id"] = 0
                    model["name"] = name
                    col.models.add(model)

                counter = 0
                def add(model_name="Basic", tags=(), future=False):
                    global counter
                    counter += 1
                    note = col.new_note(col.models.by_name(model_name))
                    note["Front"] = f"fixture-{counter}"
                    note["Back"] = "answer"
                    note.tags = list(tags)
                    col.add_note(note, col.decks.id("Home"))
                    cid = int(note.card_ids()[0])
                    if future:
                        card = col.get_card(cid)
                        card.type = card.queue = 2
                        card.ivl = 30
                        card.due = col.sched.today + 30
                        col.update_card(card)
                    return cid

                item_document = add("Incremento EPUB", tags=("item", "work"))
                documents = {add(name, tags=("work",), future=True)
                             for name in ("Incremento PDF", "Incremento EPUB") for _ in range(6)}
                topics = {add(tags=("topic", "work")) for _ in range(100)}
                items = {item_document} | {add(tags=("work",)) for _ in range(100)}
                classifier = TopicCardClassifier(
                    enabled_note_type_names=frozenset({"Incremento PDF", "Incremento EPUB"}),
                    topic_tags=frozenset({"topic"}), item_tags=frozenset({"item"}), topics_deck_name="Topics",
                )
                assert set(get_all_pdf_cards(col=col, topic_only=True, topic_classifier=classifier)) == documents
                common = dict(col=col, topic_classifier=classifier, use_tags=False, force_mode="priority")

                assert get_card_from_scheduler(topics_rate=1, pdf_rate=1, ready_filter="cid:0", **common).card in documents
                assert get_card_from_scheduler(topics_rate=1, pdf_rate=1, topics_filter="tag:missing", **common).card is None
                assert get_card_from_scheduler(force_card_type="pdf", topics_filter="cid:0", **common).card in documents | {item_document}
                assert get_card_from_scheduler(topics_rate=1, pdf_rate=0, **common).card in topics
                item_pick = get_card_from_scheduler(topics_rate=0, pdf_rate=1, **common)
                assert item_pick.card == item_document
                assert item_pick.card_type == "epub" and item_pick.study_kind == "items"

                cfg = SchedulerConfig(
                    session_card_count=100, topics_rate=0.6, pdf_rate=0.1, random_rate=0,
                    enforce_priority=True, phase_order=["type"], use_tags=True,
                    tag_weights={"work": 1.0}, include_rest=False,
                )
                with patch("backend.scheduler.random.random", return_value=0.5):
                    picker = SessionPicker(cfg, root, col=col, topic_classifier=classifier, profile="Fixture")
                    picker.pick_until(100)
                    assert len(set(picker.selected_ids)) == 100
                    assert len(set(picker.selected_ids) & documents) == 6
                    assert len(set(picker.selected_ids) & topics) == 54
                    assert len(set(picker.selected_ids) & items) == 40
                    assert picker.picked_meta[item_document]["study_kind"] == "items"
                    assert picker.picked_meta[item_document]["card_type"] == "epub"
                    restored = SessionPicker(cfg, root, col=col, topic_classifier=classifier,
                                             profile="Fixture", snapshot=picker.snapshot())
                    restored.pick_until(110)
                    assert len(set(restored.selected_ids)) == 110
                    assert restored._picked_content_type_count("topics") == 66
                    assert restored._picked_content_type_count("items") == 44

                built = incremento_session._prepare_filtered_review_deck(
                    restored.selected_ids, deck_name="Incremento Session", preserve_order=True,
                    select_deck=False, col=col, return_result=True,
                )
                assert built.deck_id is not None
                assert set(col.find_cards('deck:"Incremento Session"')) == set(restored.selected_ids)

                # Large knowledge tree branches must fit inside Anki's search
                # expression limit and must still exclude unrelated items.
                branch_item = next(iter(items - set(restored.selected_ids)))
                branch = SessionPicker(
                    SchedulerConfig(session_card_count=2, topics_rate=0, random_rate=0),
                    root, col=col, profile="Fixture", topic_classifier=classifier,
                    branch_scope={"card_ids": [*range(1, 2000), branch_item]},
                )
                assert branch.pick_until(2) == [branch_item]
            finally:
                col.close()
        print("real Anki hierarchical document mix: ok")
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script], cwd=repo_root, capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "hierarchical document mix: ok" in result.stdout


def test_anki_manages_completed_and_learning_cards_without_exit_rebuild():
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    script = dedent(
        r"""
        import os
        import tempfile

        from anki.collection import Collection
        from backend import session as incremento_session


        def make_card(col, deck_id, label):
            note = col.new_note(col.models.by_name("Basic"))
            note["Front"] = label
            note["Back"] = "answer"
            col.add_note(note, deck_id)
            return int(note.card_ids()[0])


        def build_one_card_filtered_deck(col, card_id):
            result = incremento_session._prepare_filtered_review_deck(
                [card_id],
                deck_name="Incremento Session",
                preserve_order=True,
                select_deck=True,
                col=col,
                return_result=True,
            )
            assert result.deck_id is not None
            assert len(col.find_cards('deck:"Incremento Session"')) == 1
            return int(result.deck_id)


        def answer_only_queued_card(col, ease):
            queued = col.sched.get_queued_cards(fetch_limit=10)
            assert len(queued.cards) == 1
            card_id = int(queued.cards[0].card.id)
            card = col.get_card(card_id)
            card.start_timer()
            col.sched.answerCard(card, ease)
            return card_id


        root = tempfile.mkdtemp(prefix="incremento-session-exit-")
        review_col = Collection(os.path.join(root, "review.anki2"))
        try:
            home_deck_id = int(review_col.decks.id("Home"))
            review_card_id = make_card(review_col, home_deck_id, "review")
            review_card = review_col.get_card(review_card_id)
            review_card.type = 2
            review_card.queue = 2
            review_card.ivl = 5
            review_card.due = review_col.sched.today
            review_col.update_card(review_card)

            build_one_card_filtered_deck(review_col, review_card_id)
            assert answer_only_queued_card(review_col, 3) == review_card_id

            completed = review_col.get_card(review_card_id)
            assert int(completed.did) == home_deck_id
            assert int(completed.odid) == 0
        finally:
            review_col.close()

        learning_col = Collection(os.path.join(root, "learning.anki2"))
        try:
            home_deck_id = int(learning_col.decks.id("Home"))
            learning_card_id = make_card(learning_col, home_deck_id, "learning")
            filtered_deck_id = build_one_card_filtered_deck(
                learning_col,
                learning_card_id,
            )
            assert answer_only_queued_card(learning_col, 1) == learning_card_id

            unfinished = learning_col.get_card(learning_card_id)
            assert int(unfinished.did) == filtered_deck_id
            assert int(unfinished.odid) == home_deck_id
            assert int(unfinished.queue) == 1
        finally:
            learning_col.close()

        print("real Anki session exit integration: ok")
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "session exit integration: ok" in result.stdout


def test_ordered_filtered_deck_keeps_its_entire_queue_available_and_restores_home_dates():
    script = dedent(
        """
        import os
        import tempfile

        from anki.collection import Collection
        from backend import session

        with tempfile.TemporaryDirectory() as root:
            col = Collection(os.path.join(root, "test.anki2"))
            try:
                # The session is longer than this collection's age, and one
                # card is due on day zero (Anki's missing-original-due sentinel).
                col.crt -= 2 * 86400
                home = col.decks.id("Home")
                ids, originals = [], {}
                for index in range(12):
                    note = col.new_note(col.models.by_name("Basic"))
                    note["Front"] = f"fixture-{index}"
                    col.add_note(note, home)
                    card = col.get_card(note.card_ids()[0])
                    card.type = card.queue = 2
                    card.ivl = 5
                    card.due = 0 if index == 0 else col.sched.today
                    col.update_card(card)
                    ids.append(card.id)
                    originals[card.id] = card.due

                for reschedule in (True, False):
                    for order in (list(reversed(ids)), ids):
                        did = session._prepare_filtered_review_deck(
                            order, deck_name="Ordered Review", preserve_order=True,
                            reschedule=reschedule, col=col,
                        )
                        queued = col.sched.get_queued_cards(fetch_limit=len(ids)).cards
                        # Native day zero follows negative ordering positions,
                        # including when it came first in the requested order.
                        queue_order = [cid for cid in order if cid != ids[0]]
                        if reschedule:
                            queue_order.append(ids[0])
                        assert [entry.card.id for entry in queued] == queue_order
                        col.sched.empty_filtered_deck(did)
                        assert {cid: col.get_card(cid).due for cid in ids} == originals
                        assert all(col.get_card(cid).did == home for cid in ids)
            finally:
                col.close()
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script], cwd=os.path.dirname(os.path.dirname(__file__)),
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_refill_keeps_learning_repeats_in_their_deck_with_their_anki_due_times():
    script = dedent(
        """
        import os
        import tempfile
        import time
        from types import SimpleNamespace

        from anki.collection import Collection
        from backend import session

        for preserve_order in (True, False):
            with tempfile.TemporaryDirectory() as root:
                col = Collection(os.path.join(root, "test.anki2"))
                try:
                    home = col.decks.id("Home")
                    ids = []
                    for index in range(6):
                        note = col.new_note(col.models.by_name("Basic"))
                        note["Front"] = f"fixture-{index}"
                        col.add_note(note, home)
                        ids.append(note.card_ids()[0])
                    did = session._prepare_filtered_review_deck(
                        ids[:4], deck_name="Incremento Session",
                        preserve_order=preserve_order, col=col,
                    )
                    # One repeat falls within Anki's learn-ahead window and one
                    # falls beyond it. A third has an interday relearning step.
                    now = int(time.time())
                    learning = {
                        ids[0]: (1, 1, now + 60), ids[1]: (1, 1, now + 7200),
                        ids[2]: (3, 3, col.sched.today + 1),
                    }
                    for cid, (kind, queue, due) in learning.items():
                        card = col.get_card(cid)
                        card.type, card.queue = kind, queue
                        card.due = card.odue = due
                        col.update_card(card)
                    picker = SimpleNamespace(selected_ids=ids[:4], picked_meta={})
                    def pick(target, **kwargs):
                        assert target == 6
                        picker.selected_ids.extend(ids[4:])
                        return ids[4:]
                    picker.pick_for_refill = pick
                    state = session._ActiveIncrementoSessionState(
                        cfg=None, stats=None, picker=picker, session_deck_name="Incremento Session",
                        window_size=3, preserve_order=preserve_order, picked_meta={},
                        selected_ids=ids[:4], reviewed_ids=set(learning), auto_refill_enabled=True,
                    )
                    refill = session._maybe_auto_refill_active_session(state, col=col)
                    assert refill["new_ids"] == ids[4:]
                    for cid, (kind, queue, due) in learning.items():
                        card = col.get_card(cid)
                        assert (card.did, card.type, card.queue, card.due) == (did, kind, queue, due)
                    assert col.sched.get_queued_cards().cards[0].card.id in ids[3:]
                    col.sched.empty_filtered_deck(did)
                    for cid, (kind, queue, due) in learning.items():
                        card = col.get_card(cid)
                        assert (card.did, card.type, card.queue, card.due) == (home, kind, queue, due)
                finally:
                    col.close()
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script], cwd=os.path.dirname(os.path.dirname(__file__)),
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_anki_reclaims_selected_cards_by_emptying_their_foreign_filtered_deck():
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    script = dedent(
        r"""
        import os
        import tempfile

        from anki.collection import Collection
        from backend import session as incremento_session


        def make_card(col, deck_id, label):
            note = col.new_note(col.models.by_name("Basic"))
            note["Front"] = label
            note["Back"] = "answer"
            col.add_note(note, deck_id)
            return int(note.card_ids()[0])


        with tempfile.TemporaryDirectory(prefix="incremento-filtered-reclaim-") as root:
            col = Collection(os.path.join(root, "review.anki2"))
            try:
                home_deck_id = int(col.decks.id("Home"))
                selected_foreign_id = make_card(col, home_deck_id, "selected foreign")
                unselected_foreign_id = make_card(col, home_deck_id, "unselected foreign")
                normal_id = make_card(col, home_deck_id, "normal")

                foreign = incremento_session._prepare_filtered_review_deck(
                    [selected_foreign_id, unselected_foreign_id],
                    deck_name="Foreign Filtered Review",
                    preserve_order=True,
                    select_deck=False,
                    col=col,
                    return_result=True,
                )
                foreign_deck_id = int(foreign.deck_id)
                assert int(col.get_card(selected_foreign_id).did) == foreign_deck_id
                assert int(col.get_card(unselected_foreign_id).did) == foreign_deck_id

                # A second filtered deck takes the formerly ordinary card
                # after the user confirms only Foreign Filtered Review.
                bystander = make_card(col, home_deck_id, "second deck bystander")
                moved = incremento_session._prepare_filtered_review_deck(
                    [normal_id, bystander], deck_name="New conflict",
                    preserve_order=False, select_deck=False, col=col,
                )
                try:
                    incremento_session._prepare_filtered_review_deck(
                        [selected_foreign_id, normal_id], deck_name="Incremento PDF Review",
                        preserve_order=True, select_deck=False, col=col,
                        release_from_other_filtered_decks=True,
                        confirmed_filtered_deck_ids={foreign_deck_id},
                    )
                except ValueError as exc:
                    assert "Open Review All again" in str(exc), exc
                else:
                    raise AssertionError("a newly discovered deck must not be emptied")
                assert col.decks.by_name("Incremento PDF Review") is None
                for cid in (normal_id, bystander):
                    assert col.get_card(cid).did == moved
                for cid in (selected_foreign_id, unselected_foreign_id):
                    assert col.get_card(cid).did == foreign_deck_id
                col.sched.empty_filtered_deck(moved)

                target = incremento_session._prepare_filtered_review_deck(
                    [selected_foreign_id, normal_id],
                    deck_name="Incremento PDF Review",
                    preserve_order=True,
                    select_deck=False,
                    col=col,
                    return_result=True,
                    release_from_other_filtered_decks=True,
                    confirmed_filtered_deck_ids={foreign_deck_id},
                )
                target_deck_id = int(target.deck_id)

                selected = col.get_card(selected_foreign_id)
                normal = col.get_card(normal_id)
                unselected = col.get_card(unselected_foreign_id)
                assert int(selected.did) == target_deck_id
                assert int(selected.odid) == home_deck_id
                assert int(normal.did) == target_deck_id
                assert int(normal.odid) == home_deck_id
                assert int(unselected.did) == home_deck_id
                assert int(unselected.odid) == 0
                assert col.decks.by_name("Foreign Filtered Review")["dyn"] == 1
            finally:
                col.close()

        print("real Anki filtered reclaim integration: ok")
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "filtered reclaim integration: ok" in result.stdout


def test_explicit_review_cannot_mutate_or_activate_a_replacement_collection(tmp_path):
    script = dedent("""
        from concurrent.futures import CancelledError
        from pathlib import Path
        from shutil import copyfile
        import sys
        from types import SimpleNamespace
        from anki.collection import Collection
        from backend import session

        base = Path(sys.argv[1])
        a, b = base/'first.anki2', base/'second.anki2'
        original = Collection(str(a))
        note = original.new_note(original.models.by_name('Basic'))
        note['Front'] = 'First'; original.add_note(note, 1)
        cid = note.card_ids()[0]
        original.close()
        copyfile(a, b)  # A restored backup legitimately shares card IDs.
        original, replacement = Collection(str(a)), Collection(str(b))
        try:
            operations, deferred, ui = [], [], []
            session._run_collection_operation = lambda **kwargs: operations.append(kwargs)
            session._defer_collection_ui_action = deferred.append
            session._active_profile = lambda: 'Same profile'
            session.mw = SimpleNamespace(col=original, moveToState=ui.append)
            session.gui_hooks = SimpleNamespace(reviewer_will_end=[], state_did_change=[])
            session.showInfo = ui.append
            def start(selector=lambda _col: [cid]):
                session.mw.col = original
                assert session.start_explicit_review_from_selector(
                    selector, deck_name='Explicit review', on_finished=lambda: ui.append('restored'))
                return operations[-1]
            for phase in ('before selection', 'after selection'):
                def select(col):
                    if phase == 'after selection':
                        session.mw.col = replacement
                    return [cid]
                op = start(select)
                if phase == 'before selection':
                    session.mw.col = replacement
                try:
                    op['op'](session.mw.col)
                except CancelledError as exc:
                    op['failure'](exc)
                assert all(c.decks.by_name('Explicit review') is None for c in (original, replacement))
            op = start()
            result = op['op'](original); op['success'](result)
            session.mw.col = replacement
            for callback in deferred: callback()
            assert ui == [] and not session.gui_hooks.reviewer_will_end
            session.mw.col = original
            op['success'](result); deferred[-1]()
            assert ui == ['review']
            session.mw.col = replacement
            session.gui_hooks.reviewer_will_end[0]()
            assert ui == ['review'] and not session.gui_hooks.reviewer_will_end
        finally:
            original.close(); replacement.close()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)], cwd=os.path.dirname(os.path.dirname(__file__)),
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_refill_respects_live_deck_tag_and_ready_state_and_replaces_stale_quota_picks(tmp_path):
    script = dedent("""
        from pathlib import Path
        import sys
        from anki.collection import Collection
        from backend import db, session
        from backend.scheduler_config import SchedulerConfig
        from backend.session_selection import SessionPicker
        from backend.topic_scheduler import TopicCardClassifier
        root = Path(sys.argv[1])
        for change in ('unchanged', 'deck', 'tag', 'state', 'kind', 'ordered_tag'):
            col = Collection(str(root / (change + '.anki2')))
            try:
                home, archive = col.decks.id('Home'), col.decks.id('Archive')
                ids = []
                for i in range(6):
                    note = col.new_note(col.models.by_name('Basic'))
                    note['Front'] = str(i); note.tags = ['scope']
                    col.add_note(note, home if i < 5 else archive)
                    ids.extend(note.card_ids())
                cfg = SchedulerConfig(session_card_count=1, topics_rate=0, random_rate=0,
                    items_filter='deck:Home', use_tags=True, tag_weights={'scope': 1.0},
                    include_rest=False, include_due=False, include_learning=False)
                if change == 'ordered_tag':
                    cfg.priority_order_enabled = True
                    cfg.priority_order_entries = [{'kind': 'tag', 'value': 'scope', 'order': 1}]
                picker = SessionPicker(cfg, str(root), col=col, profile=change, session_deck_name='Review',
                    topic_classifier=TopicCardClassifier(frozenset(), frozenset({'topic'}), frozenset(), 'Topics'))
                initial = picker.pick_until(1)
                deck_id = session._prepare_filtered_review_deck(initial, deck_name='Review', preserve_order=True, col=col)
                stale = [cid for cid in ids[:-1] if cid not in initial]
                if change == 'unchanged':
                    queries = []
                    real_find = col.find_cards
                    def record_find(query, *args, **kwargs):
                        queries.append(query)
                        return real_find(query, *args, **kwargs)
                    col.find_cards = record_find
                    acquired = picker.pick_for_refill(2, deck_id=deck_id, col=col)
                    assert len(acquired) == 1 and acquired[0] in stale
                    assert queries and all(f'cid:{acquired[0]}' in query for query in queries), queries
                    continue
                if change == 'deck':
                    col.set_deck(stale, archive)
                else:
                    for cid in stale:
                        card = col.get_card(cid)
                        if change == 'state':
                            card.queue = card.type = 2; card.ivl = card.due = 30
                            col.update_card(card)
                        else:
                            note = card.note()
                            note.tags = [] if change in {'tag', 'ordered_tag'} else ['scope', 'topic']
                            col.update_note(note)
                col.set_deck([ids[-1]], home)
                acquired = picker.pick_for_refill(2, deck_id=deck_id, col=col)
                assert acquired == [ids[-1]], (change, acquired, ids[-1])
                assert picker.selected_ids == initial + acquired
                assert picker.session_counts['type'] == {'items': 2}
                assert picker.session_counts['tags'] == {'scope': 2}
                assert set(picker.picked_meta) == set(picker.selected_ids)
                if change == 'ordered_tag':
                    assert picker.picked_meta[acquired[0]]['selection_stage'] == 'ordered_priority'
                    assert picker.ordered_priority_picked == {'tag:scope': 2}
                assert picker.pick_for_refill(3, deck_id=deck_id, col=col) == []
            finally:
                col.close(); db.close_connection()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)], cwd=os.path.dirname(os.path.dirname(__file__)),
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_exhausted_ordered_tags_preserve_other_and_media_fallback_choices(tmp_path):
    script = dedent("""
        import sys
        from pathlib import Path
        from anki.collection import Collection
        from backend import db
        from backend.scheduler_config import SchedulerConfig
        from backend.session_selection import SessionPicker, select_session_cards
        from backend.topic_scheduler import TopicCardClassifier
        root = Path(sys.argv[1])
        col = Collection(str(root/'ordered.anki2'))
        try:
            model = col.models.copy(col.models.by_name('Basic'))
            model['id'] = 0; model['name'] = 'Incremento PDF'; col.models.add(model)
            def add(tag, model='Basic'):
                note = col.new_note(col.models.by_name(model)); note['Front'] = str(col.card_count())
                note.tags = [tag] if tag else []; col.add_note(note, 1)
                return note.card_ids()[0]
            ordered, another, untagged, inactive, reader = (
                add('ordered'), add('another'), add(None), add('inactive'), add(None, 'Incremento PDF'))
            classifier = TopicCardClassifier(frozenset({'Incremento PDF'}), frozenset(), frozenset(), 'Topics')
            for strict in (True, False):
                def config(**changes):
                    options = dict(session_card_count=5, enforce_priority=strict, random_rate=0,
                        topics_rate=0, use_tags=True, tag_weights={'ordered': 1, 'inactive': 0}, include_rest=False,
                        priority_order_enabled=True, priority_order_entries=[{'kind':'tag','value':'ordered','order':1}])
                    options.update(changes)
                    return SchedulerConfig(**options)
                def preview(cfg):
                    return select_session_cards(cfg, str(root), col=col, profile='Temporary',
                                                topic_classifier=classifier, session_deck_name='Study').selected_ids
                assert preview(config(tag_weights={'ordered': 1})) == [ordered]
                assert preview(config()) == [ordered], ('zero-weight fallback escaped the ordered tag', strict)
                picker = SessionPicker(config(), str(root), col=col, profile='Temporary',
                                       topic_classifier=classifier, session_deck_name='Study')
                assert picker.pick_until(1) == [ordered]
                assert picker.pick_for_refill(2, deck_id=99, col=col) == []
                partial = config(tag_weights={'ordered': 0.5, 'another': 0.5})
                assert set(preview(partial)) == {ordered, another}
                assert untagged in preview(config(include_rest=True))
                unused = col.get_card(another).note()
                unused.tags = ['another', 'inactive_entry']; col.update_note(unused)
                assert preview(config(tag_weights={'another': 1}, priority_order_entries=[
                    {'kind':'tag','value':'inactive_entry','order':1}])) == [another]
                media = config(topics_rate=1, pdf_rate=1, allow_content_tag_fallback=True)
                assert set(preview(media)) == {ordered, reader}
        finally:
            col.close(); db.close_connection()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)], cwd=os.path.dirname(os.path.dirname(__file__)),
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_ordered_refill_ranks_new_matches_and_priority_edits_as_a_fresh_picker(tmp_path):
    script = dedent("""
        import sys
        from pathlib import Path
        from anki.collection import Collection
        from backend import db, priority_manager
        from backend.scheduler_config import SchedulerConfig
        from backend.session_selection import SessionPicker
        from backend.topic_scheduler import TopicCardClassifier
        root = Path(sys.argv[1])
        col = Collection(str(root / 'ordered-live.anki2'))
        try:
            cfg = SchedulerConfig(session_card_count=1, use_tags=True, tag_weights={'ordered': 1},
                                  topics_rate=0, random_rate=0, include_rest=False, priority_order_enabled=True,
                                  priority_order_entries=[{'kind':'tag', 'value':'ordered', 'order':1}])
            kwargs = dict(col=col, profile='Temporary', session_deck_name='Study',
                          topic_classifier=TopicCardClassifier(frozenset(), frozenset(), frozenset(), 'Topics'))
            ids = []
            for i in range(5):
                note = col.new_note(col.models.by_name('Basic'))
                note['Front'] = f'Card {i}'
                note.tags = ['ordered'] if i < 4 else []
                col.add_note(note, 1)
                ids.append(note.card_ids()[0])
            picker = SessionPicker(cfg, str(root), **kwargs)
            assert picker.pick_until(1) == [ids[0]]
            for target, best in [(2, ids[3]), (3, ids[4])]:
                priority_manager.set_priority(str(root), 'Temporary', best, 1)
                if target == 3:
                    note = col.get_card(best).note()
                    note.tags = ['ordered']
                    col.update_note(note)
                snapshot = picker.snapshot()
                actual = picker.pick_for_refill(target, deck_id=99, col=col)
                fresh = SessionPicker(cfg, str(root), snapshot=snapshot, **kwargs)
                assert fresh.pick_until(target) == [best]
                assert actual == [best], (target, actual, best)
        finally:
            col.close()
            db.close_connection()
    """)
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
                            cwd=os.path.dirname(os.path.dirname(__file__)), capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_filtered_deck_build_reports_the_admitted_survivors_after_preview_deletion():
    script = dedent(
        """
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from anki.collection import Collection
        from backend import session

        with TemporaryDirectory() as root:
            col = Collection(str(Path(root) / "test.anki2"))
            try:
                ids = []
                for i in range(3):
                    note = col.new_note(col.models.by_name("Basic"))
                    note["Front"] = str(i)
                    col.add_note(note, col.decks.id("Home"))
                    ids.extend(note.card_ids())
                col.remove_notes([col.get_card(ids[1]).nid])
                for ordered in (True, False):
                    result = session._prepare_filtered_review_deck(
                        ids, deck_name="Review", preserve_order=ordered, col=col, return_result=True,
                    )
                    assert result.admitted_ids == [ids[0], ids[2]]
                    assert set(col.find_cards('deck:"Review"')) == set(result.admitted_ids)
                    col.sched.empty_filtered_deck(result.deck_id)
                missing = session._prepare_filtered_review_deck(
                    [ids[1]], deck_name="Missing", preserve_order=True, col=col, return_result=True,
                )
                assert not missing.admitted_ids and missing.deck_id is None
                assert col.decks.by_name("Missing") is None

                # A card can also vanish from a cached candidate pool after
                # the session starts. Refill should still find the next card.
                from backend.scheduler_config import SchedulerConfig
                from backend.session_selection import SessionPicker
                from backend.topic_scheduler import TopicCardClassifier
                for i in range(3, 7):
                    note = col.new_note(col.models.by_name("Basic"))
                    note["Front"] = str(i)
                    col.add_note(note, col.decks.id("Home"))
                cfg = SchedulerConfig(session_card_count=1, topics_rate=0, random_rate=0)
                picker = SessionPicker(
                    cfg, root, col=col, profile="Fixture", session_deck_name="Review",
                    topic_classifier=TopicCardClassifier(frozenset(), frozenset(), frozenset(), "Topics"),
                )
                initial = picker.pick_until(1)
                session._prepare_filtered_review_deck(initial, deck_name="Review", preserve_order=True, col=col)
                state = session._ActiveIncrementoSessionState(
                    cfg, picker.stats, picker, "Review", 1, True, dict(picker.picked_meta),
                    list(initial), auto_refill_enabled=True,
                )
                card = col.get_card(initial[0])
                card.start_timer()
                col.sched.answerCard(card, 4)
                state.reviewed_ids.add(card.id)
                remaining = sorted(cid for cid in col.find_cards("is:new") if cid not in initial)
                for cid in remaining[:-1]:
                    col.remove_notes([col.get_card(cid).nid])
                refill = session._maybe_auto_refill_active_session(state, col=col, return_result=True)
                assert refill.new_ids == remaining[-1:]
                assert state.selected_ids == initial + remaining[-1:]
                assert set(state.picked_meta) == set(state.selected_ids)
            finally:
                col.close()
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script], cwd=os.path.dirname(os.path.dirname(__file__)),
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_reminder_skips_zero_home_dates_before_reclaim_and_leaves_all_blocked_decks_untouched():
    script = dedent(
        """
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from anki.collection import Collection
        from backend import session

        with TemporaryDirectory() as root:
            col = Collection(str(Path(root) / "test.anki2"))
            try:
                col.crt -= 30 * 86400
                home = col.decks.id("Home")
                ids = []
                for i, due in enumerate((0, 0, 8, 9)):
                    note = col.new_note(col.models.by_name("Basic"))
                    note["Front"] = str(i)
                    col.add_note(note, home)
                    card = col.get_card(note.card_ids()[0])
                    card.type = card.queue = 2
                    card.ivl, card.due = 12, due
                    col.update_card(card)
                    ids.append(card.id)
                foreign = session._prepare_filtered_review_deck(
                    [ids[1], ids[3]], deck_name="Foreign", preserve_order=True, col=col,
                )
                previous = session._prepare_filtered_review_deck(
                    [ids[2]], deck_name="Review", preserve_order=True, col=col,
                )
                col.decks.select(home)
                kwargs = dict(deck_name="Review", preserve_order=True, col=col, return_result=True,
                              release_from_other_filtered_decks=True)
                before = col.db.all("select id,did,odid,due,odue,queue from cards order by id")
                result = session._prepare_filtered_review_deck(ids[:2], reschedule=False, **kwargs)
                assert result.deck_id is None and result.admitted_ids == []
                assert result.reminder_skipped_ids == ids[:2]
                assert col.db.all("select id,did,odid,due,odue,queue from cards order by id") == before
                assert col.decks.selected() == home
                assert col.sched.get_or_create_filtered_deck(previous).config.reschedule is True

                result = session._prepare_filtered_review_deck(ids[:3], reschedule=False, **kwargs)
                assert result.admitted_ids == [ids[2]]
                assert result.reminder_skipped_ids == ids[:2]
                assert col.get_card(ids[1]).did == foreign and col.get_card(ids[3]).did == foreign
                assert col.get_card(ids[0]).did == home
                assert col.sched.get_or_create_filtered_deck(previous).config.reschedule is False
                result = session._prepare_filtered_review_deck(ids[:3], reschedule=True, **kwargs)
                assert result.admitted_ids == ids[:3] and not result.reminder_skipped_ids
                assert col.sched.get_or_create_filtered_deck(previous).config.reschedule is True
                assert col.get_card(ids[3]).did == home

                # A foreign deck may predate Incremento's safeguard. Emptying
                # it for a different, safe card must not corrupt its bystander.
                col.sched.empty_filtered_deck(previous)
                fdu = col.sched.get_or_create_filtered_deck(foreign)
                fdu.config.reschedule = False
                del fdu.config.search_terms[:]
                fdu.config.search_terms.add(search=f"cid:{ids[1]},{ids[3]}", limit=2, order=0)
                col.sched.add_or_update_filtered_deck(fdu)
                col.decks.select(foreign)
                # Answer the native day-zero card Again from its own queue.
                if col.sched.get_queued_cards().cards[0].card.id != ids[1]:
                    safe_card = col.get_card(ids[3])
                    safe_card.start_timer()
                    col.sched.answerCard(safe_card, 1)
                zero = col.get_card(ids[1])
                zero.start_timer()
                col.sched.answerCard(zero, 1)
                assert zero.queue == 4 and zero.odue == 0
                before = col.db.all("select id,did,odid,due,odue,queue from cards order by id")
                for reschedule in (True, False):
                    for target, requested in (("Review", [ids[3]]), ("Foreign", [ids[2]])):
                        try:
                            session._prepare_filtered_review_deck(
                                requested, **{**kwargs, "deck_name": target}, reschedule=reschedule,
                            )
                        except ValueError:
                            pass
                        else:
                            damaged = col.get_card(ids[1])
                            raise AssertionError((target, reschedule, damaged.did, damaged.due))
                        assert col.db.all("select id,did,odid,due,odue,queue from cards order by id") == before
                try:
                    session._empty_filtered_deck_by_name("Foreign", col=col)
                except ValueError:
                    pass
                else:
                    raise AssertionError("explicitly clearing would lose the pending retry's home due date")
                assert col.db.all("select id,did,odid,due,odue,queue from cards order by id") == before
            finally:
                col.close()
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script], cwd=os.path.dirname(os.path.dirname(__file__)),
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr

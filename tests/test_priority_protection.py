"""Profile-wide cutoffs use actual Anki card states and review history."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent

import pytest


@pytest.mark.parametrize(("priority", "target", "lower_is_more_important", "reached"), [
    (11.613, 10, True, True),
    (10, 10, True, False),
    (0, 0, True, False),
    (90, 90, False, False),
    (89, 90, False, True),
    (None, 0, True, True),
])
def test_goal_includes_cards_at_the_target_priority(priority, target, lower_is_more_important, reached):
    from backend.priority_protection import ProtectionCutoff

    assert ProtectionCutoff(priority, lower_is_more_important=lower_is_more_important).reaches_goal(target) is reached


def test_priority_goals_persist_independently_per_profile(tmp_path):
    from backend.priority_protection import get_priority_goals, set_priority_goals

    root = str(tmp_path)
    assert get_priority_goals(root, "A") == {"items": None, "topics": None}
    assert set_priority_goals(root, "A", {"items": 0, "topics": 12.3456}) == {"items": 0, "topics": 12.3456}
    assert get_priority_goals(root, "B") == {"items": None, "topics": None}
    with pytest.raises(ValueError):
        set_priority_goals(root, "A", {"items": 25, "topics": 101})
    assert get_priority_goals(root, "A") == {"items": 0, "topics": 12.3456}
    set_priority_goals(root, "A", {"items": None, "topics": 12.3456})
    assert get_priority_goals(root, "A") == {"items": None, "topics": 12.3456}


def test_cutoffs_cover_all_due_decks_and_report_every_tied_card(tmp_path):
    script = dedent(r"""
        import sys
        import time
        from datetime import datetime, timedelta

        from anki.collection import Collection
        from backend.priority_manager import set_priorities
        from backend.priority_protection import priority_protection_from_collection
        from backend.reading_plan import ReadingPlan
        from backend.topic_scheduler import TopicCardClassifier

        root = sys.argv[1]
        col = Collection(root + "/collection.anki2")
        today = col.sched.today
        now = int(time.time())
        day_end = (datetime.fromtimestamp(now) - timedelta(hours=1)).strftime("%H:%M")
        basic = col.models.by_name("Basic")
        pdf = col.models.copy(basic)
        pdf["id"] = 0
        pdf["name"] = "Incremento PDF"
        col.models.add(pdf)
        classifier = TopicCardClassifier(
            enabled_note_type_names=frozenset({"Incremento PDF"}),
            topic_tags=frozenset({"topic"}),
            item_tags=frozenset({"item"}),
            topics_deck_name="Topics",
        )
        priorities = []

        def add(title, priority, *, deck="Default", tags=(), model=basic,
                kind=2, queue=2, due=today):
            note = col.new_note(model)
            note["Front"], note["Back"] = title, "Answer"
            note.tags = list(tags)
            col.add_note(note, col.decks.id(deck))
            cid = int(note.card_ids()[0])
            col.db.execute(
                "UPDATE cards SET type=?, queue=?, due=?, ivl=10 WHERE id=?",
                kind, queue, due, cid,
            )
            if priority is not None:
                priorities.append((cid, priority))
            return cid

        first = add("Default item", 4, due=today - 1)
        parked = add("Other deck item", 4, deck="Other", queue=-2)
        filtered = add("Filtered item", 4, deck="Third")
        future_filtered = add("Future filtered item", 0, due=today + 7)
        preview = add("Preview-only item", 4)
        add("Other item", 21)
        add("Unprioritized item", None, kind=1, queue=1, due=now - 15)
        add("New item", 0, kind=0, queue=0, due=0)
        add("Future item", 0, due=today + 1)
        add("Future learning step", 0, kind=1, queue=1, due=now + 600)
        add("Future day learning step", 0, kind=3, queue=3, due=today + 1)
        add("Suspended item", 0, queue=-1)
        answered = add("Answered item", 0, kind=3, queue=1, due=now - 15)
        col.db.execute("INSERT INTO revlog VALUES (?,?,0,1,-60,10,2500,1000,2)",
                       now * 1000 - 20, answered)

        topic = add("Due book", 8, model=pdf)
        waiting = add("Waiting book", 0, model=pdf)
        add("Another topic", 15, tags=["topic"], kind=3, queue=3)
        set_priorities(root, "Synthetic", priorities)
        for label, ids, resched in (
            ("Regular filtered", (filtered, future_filtered), True),
            ("Preview", (preview,), False),
        ):
            did = col.decks.new_filtered(label)
            deck = col.decks.get(did)
            deck["resched"] = resched
            deck["terms"] = [["cid:" + ",".join(map(str, ids)), 10, 0]]
            col.decks.update(deck)
            assert col.sched.rebuild_filtered_deck(did).count == len(ids)
        preview_card = col.get_card(preview)
        preview_card.start_timer()
        col.sched.answerCard(preview_card, 3)

        def load(lower_is_more_important=True, plan=ReadingPlan(order=(topic, waiting))):
            return priority_protection_from_collection(
                col, root, "Synthetic", day_end, classifier=classifier, plan=plan,
                lower_is_more_important=lower_is_more_important,
            )

        result = load()
        items, topics = result["items"], result["topics"]
        assert items.priority == 4
        assert {card.card_id for card in items.cards} == {first, parked, filtered, preview}
        assert {card.card_id for card in items.cards if card.deferred} == {parked}
        assert {card.title for card in items.cards} >= {"Other deck item", "Filtered item"}
        assert topics.priority == 8
        assert tuple(card.card_id for card in topics.cards) == (topic,)
        assert load(False)["items"].priority == 50
        assert load(plan=ReadingPlan(order=(topic, waiting), completed=frozenset({topic})))["topics"].priority == 0

        reviewed = col.get_card(filtered)
        reviewed.start_timer()
        col.sched.answerCard(reviewed, 3)
        assert {card.card_id for card in load()["items"].cards} == {first, parked, preview}
        col.undo()
        assert {card.card_id for card in load()["items"].cards} == {first, parked, filtered, preview}
        col.redo()
        assert {card.card_id for card in load()["items"].cards} == {first, parked, preview}
        col.close()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_today_statistics_cutoffs_open_the_exact_cards_and_discard_stale_results(tmp_path):
    script = dedent(r"""
        import os
        import sys
        import types

        from aqt.qt import QApplication, QCoreApplication, QDialog, QEvent, QListView, QPushButton, QTimer

        package = types.ModuleType("incremento")
        package.__path__ = [os.getcwd()]
        sys.modules["incremento"] = package
        from incremento.backend.priority_protection import ProtectionCard, ProtectionCutoff
        from incremento.frontend import stats_dialog

        app = QApplication([])
        profile = ["Synthetic"]
        collection = object()
        stats_dialog.mw = types.SimpleNamespace(col=collection)
        stats_dialog._active_profile = lambda: profile[0]
        stats_dialog.load_stats = lambda *_: {}
        stats_dialog.load_daily_history = lambda *_, **__: []
        stats_dialog.get_statistics_goals = lambda *_: {}
        stats_dialog.load_media_activity = lambda *_, **__: {}
        stats_dialog.request_daily_learning_outcomes = lambda *_, **__: None
        pending = []
        stats_dialog.request_priority_protection = lambda *args, **kwargs: pending.append(
            (args[4], kwargs["is_current"]),
        )

        window = stats_dialog.StatsDialog(sys.argv[1])
        window.show()
        result = {
            "items": ProtectionCutoff(4, (
                ProtectionCard(101, "First missed item", False),
                ProtectionCard(102, "Second missed item", True),
            )),
            "topics": ProtectionCutoff(8, (ProtectionCard(201, "Missed book", False),)),
        }
        pending[0][0](result)
        app.processEvents()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        panel = window.findChild(stats_dialog.QWidget, "priorityProtection")
        buttons = {button.property("protection_kind"): button for button in panel.findChildren(QPushButton)}
        assert "4" in buttons["items"].text()
        assert "8" in buttons["topics"].text()

        def set_goals():
            dialog = app.activeModalWidget()
            dialog.findChild(stats_dialog.QCheckBox, "priorityGoalEnabled_items").setChecked(True)
            dialog.findChild(stats_dialog.QDoubleSpinBox, "priorityGoalValue_items").setValue(3)
            dialog.findChild(stats_dialog.QCheckBox, "priorityGoalEnabled_topics").setChecked(True)
            dialog.findChild(stats_dialog.QDoubleSpinBox, "priorityGoalValue_topics").setValue(8)
            dialog.accept()

        QTimer.singleShot(0, set_goals)
        panel.findChild(QPushButton, "editPriorityGoals").click()
        assert "Reached today" in panel.findChild(stats_dialog.QLabel, "priorityGoalStatus_items").text()
        assert "Still due" in panel.findChild(stats_dialog.QLabel, "priorityGoalStatus_topics").text()
        buttons = {button.property("protection_kind"): button for button in panel.findChildren(QPushButton)}

        def read_dialog(button):
            rows = []
            def capture():
                dialog = app.activeModalWidget()
                assert isinstance(dialog, QDialog) and dialog is not window
                rows.extend(dialog.findChild(QListView).model().stringList())
                dialog.accept()
            QTimer.singleShot(0, capture)
            button.click()
            return rows

        item_rows = read_dialog(buttons["items"])
        assert len(item_rows) == 2 and "First missed item" in item_rows[0]
        assert "Second missed item" in item_rows[1] and "102" in item_rows[1]
        topic_rows = read_dialog(buttons["topics"])
        assert len(topic_rows) == 1 and "Missed book" in topic_rows[0]
        pending[0][0]({"items": ProtectionCutoff(), "topics": ProtectionCutoff()})
        assert not any(b.property("protection_kind") for b in panel.findChildren(QPushButton))
        assert "Reached today" in panel.findChild(stats_dialog.QLabel, "priorityGoalStatus_topics").text()
        window._reload_statistics()
        assert not pending[0][1]() and pending[1][1]()
        profile[0] = "Other"
        assert not pending[1][1]()
        window.close()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=30,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
    )
    assert result.returncode == 0, result.stdout + result.stderr

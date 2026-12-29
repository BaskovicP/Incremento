"""Exercise the reviewer tag shortcut while the dialog and Anki worker are pending."""

import ast
import os
import subprocess
import sys
from pathlib import Path
from textwrap import dedent
from types import SimpleNamespace

import pytest

from reviewer_tags import append_missing_tags, normalize_tag_list


@pytest.fixture
def action(monkeypatch):
    path = Path(__file__).resolve().parents[1] / "__init__.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    funcs = [f for f in tree.body if isinstance(f, ast.FunctionDef)
             and f.name in {"_open_reviewer_tag_dialog", "_save_note_tags"}]
    pending, messages, history = [], [], []
    original = SimpleNamespace(id=55, tags=["initial"], fields=["initial question"])
    stored = SimpleNamespace(id=55, tags=["initial"], fields=["initial question"])
    state = SimpleNamespace(profile="A", options=["picked"], on_open=lambda: None,
                            before_done=lambda: None, fail=False)

    def write_note(note):
        if state.fail:
            raise RuntimeError("write failed")
        stored.tags, stored.fields = list(note.tags), list(note.fields)

    def add_tags(note_ids, tag_text):
        assert note_ids == [55]
        if state.fail:
            raise RuntimeError("write failed")
        stored.tags, added = append_missing_tags(stored.tags, tag_text)
        return SimpleNamespace(count=int(bool(added)))

    col = SimpleNamespace(tags=SimpleNamespace(all=lambda: list(state.options), bulk_add=add_tags),
                          update_note=write_note, get_note=lambda nid: stored if nid == 55 else None)
    card = SimpleNamespace(id=41, nid=55, note=lambda: original)
    main = SimpleNamespace(col=col, reviewer=SimpleNamespace(card=card),
                           deferred_delete_and_garbage_collect=lambda _dialog: None)

    class Op:
        def __init__(self, parent, op):
            self.op = op

        def success(self, callback):
            self.success_cb = callback
            return self

        def failure(self, callback):
            self.failure_cb = callback
            return self

        def run_in_background(self, **_):
            pending.append(self)

    def finish():
        while pending:
            op = pending.pop(0)
            try:
                result = op.op(main.col)
            except Exception as error:
                state.before_done()
                op.failure_cb(error)
            else:
                state.before_done()
                op.success_cb(result)

    def dialog(**_):
        state.on_open()
        return SimpleNamespace(exec=lambda: True, selected_tags=lambda: ["picked"])

    monkeypatch.setitem(sys.modules, "aqt.operations", SimpleNamespace(CollectionOp=Op))
    space = dict(mw=main, _ADDON_DIR="addon", _active_profile=lambda: state.profile, _profile_generation=4,
                 _t=lambda key, **_: key, normalize_tag_list=normalize_tag_list,
                 append_missing_tags=append_missing_tags, showInfo=messages.append, tooltip=messages.append,
                 get_recent_reviewer_tags=lambda *_args, **_kwargs: [],
                 touch_recent_reviewer_tags=lambda _root, profile, added, **_: history.append((profile, added)),
                 ReviewerTagDialog=dialog)
    exec(compile(ast.Module(body=funcs, type_ignores=[]), str(path), "exec"), space)
    def start_closing():
        space["_profile_generation"] += 1
    return SimpleNamespace(run=space["_open_reviewer_tag_dialog"], finish=finish, note=stored,
                           start_closing=start_closing, state=state, main=main,
                           pending=pending, messages=messages, history=history)


def test_tag_append_preserves_edits_committed_while_chooser_is_open(action):
    def edit_note():
        action.note.fields = ["revised question"]
        action.note.tags = ["concurrent"]

    action.state.on_open = edit_note
    action.run()
    action.finish()
    assert action.note.fields == ["revised question"]
    assert action.note.tags == ["concurrent", "picked"]
    assert action.history == [("A", ["picked"])]


def test_reviewer_can_type_the_first_tag_in_an_empty_collection(action):
    action.state.options = []
    action.note.tags = []
    action.run()
    action.finish()
    assert action.note.tags == ["picked"]


@pytest.mark.parametrize("when", ["before-accept", "before-worker"])
def test_reviewer_tag_action_expires_after_same_profile_reopens(action, when):
    def switch_collection():
        action.main.col = SimpleNamespace()

    if when == "before-accept":
        action.state.on_open = switch_collection
    action.run()
    if when == "before-worker":
        switch_collection()
    action.finish()
    assert action.note.tags == ["initial"]
    assert not action.history and not action.messages


def test_failed_tag_write_leaves_success_history_empty(action):
    action.state.fail = True
    action.run()
    action.finish()
    assert action.note.tags == ["initial"]
    assert not action.history
    assert action.messages and "root_reviewer_tags_added" not in action.messages


@pytest.mark.parametrize("stage", ["chooser", "worker", "success", "failure"])
def test_reviewer_tag_action_expires_as_soon_as_profile_starts_closing(action, stage):
    if stage == "chooser":
        action.state.on_open = action.start_closing
    if stage in ("success", "failure"):
        action.state.before_done = action.start_closing
    action.state.fail = stage == "failure"
    action.run()
    if stage == "worker":
        action.start_closing()
    action.finish()
    assert action.note.tags == (["initial", "picked"] if stage == "success" else ["initial"])
    assert action.messages == []


def _run_tag_dialog(script, *args):
    result = subprocess.run(
        [sys.executable, "-c", dedent(script), *args],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_selected_tags_survive_filtering_and_typed_additions_until_deselected():
    _run_tag_dialog("""
        from aqt.qt import QApplication
        from frontend.reviewer_tag_dialog import ReviewerTagDialog
        app = QApplication([])
        dialog = ReviewerTagDialog(current_tags=["used"], recent_tags=["Gamma"],
                                   all_tags=["Alpha", "Beta", "Gamma", "used"])
        dialog._list.item(0).setSelected(True)
        dialog._list.item(1).setSelected(True)
        dialog._search.setText("Gamma")
        assert dialog.selected_tags() == ["Alpha", "Beta"], dialog.selected_tags()
        dialog._recent_buttons["gamma"].click()
        dialog._search.setText("delta")
        dialog._add_typed_btn.click()
        assert dialog.selected_tags() == ["Alpha", "Beta", "delta", "Gamma"]
        assert [item.text() for item in dialog._list.selectedItems()] == ["#delta"]
        dialog._search.setText("beta")
        item = dialog._list.item(0)
        assert item.isSelected()
        item.setSelected(False)
        dialog._search.clear()
        assert dialog.selected_tags() == ["Alpha", "delta", "Gamma"]
        assert [item.text() for item in dialog._list.selectedItems()] == ["#Alpha", "#delta", "#Gamma"]
    """)


def test_reviewer_tag_shortcut_disposes_choosers_before_native_note_update(tmp_path):
    _run_tag_dialog("""
        import ast, gc, sys
        from concurrent.futures import Future
        from pathlib import Path
        from types import SimpleNamespace
        import aqt
        from aqt.main import AnkiQt
        from aqt.qt import QApplication, QCoreApplication, QEvent, QMainWindow, QObject, QTimer
        from anki.collection import Collection
        from backend import db
        from backend.reviewer_tags import append_missing_tags, normalize_tag_list
        from frontend.reviewer_tag_dialog import ReviewerTagDialog

        app = QApplication([])
        gc.disable()
        class Main(QMainWindow):
            deferred_delete_and_garbage_collect = AnkiQt.deferred_delete_and_garbage_collect
        mw = aqt.mw = Main()
        pending, messages = [], []
        mw.garbage_collect_now = gc.collect
        mw.progress = SimpleNamespace(single_shot=lambda *_: None)
        mw.taskman = SimpleNamespace(with_progress=lambda op, done, **_: pending.append((op, done)))
        mw._increase_background_ops = mw._decrease_background_ops = mw.update_undo_actions = lambda: None
        root = Path(sys.argv[1])
        col = mw.col = Collection(str(root / "test.anki2"))
        note = col.new_note(col.models.by_name("Basic"))
        note["Front"] = "Question"
        col.add_note(note, 1)
        mw.reviewer = SimpleNamespace(card=col.get_card(note.card_ids()[0]))
        profile = "Reviewer"

        def picker(**kwargs):
            dialog = ReviewerTagDialog(**kwargs)
            def choose():
                dialog._search.setText(action)
                dialog._add_typed_btn.click()
                if action == "cancel":
                    dialog.reject()
                else:
                    dialog._apply_btn.click()
            QTimer.singleShot(0, choose)
            return dialog

        namespace = dict(mw=mw, _ADDON_DIR=str(root), _active_profile=lambda: profile, _profile_generation=0,
                         normalize_tag_list=normalize_tag_list, append_missing_tags=append_missing_tags,
                         get_recent_reviewer_tags=db.get_recent_reviewer_tags,
                         touch_recent_reviewer_tags=db.touch_recent_reviewer_tags,
                         _t=lambda key, **_: key, tooltip=messages.append, showInfo=messages.append,
                         ReviewerTagDialog=picker)
        path = Path("__init__.py")
        open_tags = next(f for f in ast.parse(path.read_text()).body
                         if isinstance(f, ast.FunctionDef) and f.name == "_open_reviewer_tag_dialog")
        exec(compile(ast.Module(body=[open_tags], type_ignores=[]), str(path), "exec"), namespace)
        baseline = len(mw.findChildren(QObject))
        for action in ("cancel", "first-tag", "second-tag"):
            namespace["_open_reviewer_tag_dialog"]()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            assert len(mw.findChildren(QObject)) == baseline, (action, len(mw.findChildren(QObject)), baseline)
            assert len(pending) == int(action != "cancel")
            while pending:
                op, done = pending.pop()
                future = Future()
                future.set_result(op())
                done(future)
        assert col.get_note(note.id).tags == ["first-tag", "second-tag"]
        assert set(db.get_recent_reviewer_tags(str(root), profile)) == {"first-tag", "second-tag"}
        col.undo()
        assert col.get_note(note.id).tags == ["first-tag"]
        col.close()
        db.close_connection()
    """, str(tmp_path))

"""Bookshelf tag picking with real Qt and a disposable Anki collection."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent

import pytest


@pytest.mark.parametrize("selection", ["single", "multiple"])
def test_bookshelf_context_menu_edits_selected_tags_in_one_undo_step(tmp_path, selection):
    script = dedent("""
        import sys
        import types
        from pathlib import Path

        import aqt
        from anki.collection import Collection
        from aqt.qt import QApplication, QMenu, Qt
        from PyQt6.QtTest import QTest

        package = types.ModuleType("incremento")
        package.__path__ = [str(Path.cwd())]
        sys.modules["incremento"] = package
        from incremento.backend import paths
        from incremento.backend.db import touch_recent_reviewer_tags
        from incremento.frontend import pdf_bookshelf as shelf
        from incremento.frontend.bookshelf_tags import BookshelfTagDialog

        app = QApplication([])
        root = Path(sys.argv[1])
        multiple = sys.argv[2] == "multiple"
        profile = "Reading"
        paths.set_active_profile(profile)
        col = Collection(str(root / "collection.anki2"))
        entries = []
        for name, kind, tags in (("Alpha", "PDF", ["remove_me", "private", "share_me", "drop_me"]),
                                 ("Beta", "EPUB", ["remove_me"]),
                                 ("Gamma", "PDF", ["from_collection"])):
            note = col.new_note(col.models.by_name("Basic"))
            note["Front"] = name
            note.tags = tags
            col.add_note(note, 1)
            entries.append(shelf._BookshelfEntry(name, note.card_ids()[0], kind,
                                                 note_id=note.id, tags=tuple(tags)))
        touch_recent_reviewer_tags(str(root), profile, ["recent", "newer"], used_at=2_000_000_000)

        # The task manager boundary runs deterministically while keeping Anki's operation hooks.
        from concurrent.futures import Future
        def run(op, done, **kwargs):
            result = Future()
            try:
                result.set_result(op())
            except Exception as error:
                result.set_exception(error)
            done(result)

        shelf.mw = aqt.mw = types.SimpleNamespace(
            addonManager=types.SimpleNamespace(getConfig=lambda *_: {}),
            col=col, _increase_background_ops=lambda: None,
            _decrease_background_ops=lambda: None, update_undo_actions=lambda: None,
            taskman=types.SimpleNamespace(run_in_background=run, with_progress=run))
        shelf.tooltip = lambda *_args, **_kwargs: None
        dialog = shelf._DocumentBookshelfDialog(addon_dir=root, entries=entries)
        dialog.show()
        app.processEvents()
        if multiple:
            dialog._list.item(1).setSelected(True)

        opened = []
        def pick(picker):
            tags = {picker._list.item(i).text(): picker._list.item(i)
                    for i in range(picker._list.count())}
            opened.append(list(tags)[:2])
            if len(opened) > 1:
                return 0
            assert tags["remove_me"].checkState() == Qt.CheckState.Checked
            expected = Qt.CheckState.PartiallyChecked if multiple else Qt.CheckState.Checked
            assert tags["private"].checkState() == expected
            if multiple:
                picker._list.setCurrentItem(tags["share_me"])
                QTest.keyClick(picker._list, Qt.Key.Key_Space)
                assert tags["share_me"].checkState() == Qt.CheckState.Checked
                picker._list.setCurrentItem(tags["drop_me"])
                QTest.keyClick(picker._list, Qt.Key.Key_Space)
                QTest.keyClick(picker._list, Qt.Key.Key_Space)
                assert tags["drop_me"].checkState() == Qt.CheckState.Unchecked
            tags["remove_me"].setCheckState(Qt.CheckState.Unchecked)
            tags["recent"].setCheckState(Qt.CheckState.Checked)
            picker._search.setText("fresh")
            QTest.keyClick(picker._search, Qt.Key.Key_Return)
            assert picker._apply_button.isEnabled()
            return 1

        def open_edit_action(menu, *_args):
            action = next(action for action in menu.actions() if action.text() == "Quick Edit Tags…")
            assert action.isEnabled()
            action.trigger()

        BookshelfTagDialog.exec = pick
        QMenu.exec = open_edit_action
        assert dialog._edit_tags_button.text() == "Quick Edit Tags…"
        dialog._show_context_menu(dialog._list.visualItemRect(dialog._list.item(0)).center())
        first_tags = {"private", "fresh", "recent", "share_me"}
        assert set(col.get_note(entries[0].note_id).tags) == (
            first_tags if multiple else first_tags | {"drop_me"})
        assert set(col.get_note(entries[1].note_id).tags) == (
            {"fresh", "recent", "share_me"} if multiple else {"remove_me"})
        assert col.get_note(entries[2].note_id).tags == ["from_collection"]
        assert {entry.note_id for entry in dialog._selected_library_entries()} == {
            entry.note_id for entry in entries[:2 if multiple else 1]}
        assert "fresh" in dialog._tag_completer.model().stringList()
        dialog._tag_search.setText("fresh")
        dialog._refresh()
        assert dialog._list.count() == (2 if multiple else 1)

        dialog._edit_tags_button.click()
        assert opened[0] == ["newer", "recent"]
        assert "remove_me" in opened[1]
        col.undo()
        assert set(col.get_note(entries[0].note_id).tags) == {"remove_me", "private", "share_me", "drop_me"}
        assert col.get_note(entries[1].note_id).tags == ["remove_me"]
        dialog.reject()
        col.close()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path), selection],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr

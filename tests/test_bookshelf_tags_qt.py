"""Bookshelf tag picking with real Qt and a disposable Anki collection."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def test_bookshelf_appends_tags_to_selected_pdf_and_epub_and_promotes_recent_tags(tmp_path):
    script = dedent("""
        import sys
        import types
        from pathlib import Path

        import aqt
        from anki.collection import Collection
        from aqt.qt import QApplication

        package = types.ModuleType("incremento")
        package.__path__ = [str(Path.cwd())]
        sys.modules["incremento"] = package
        from incremento.backend import paths
        from incremento.backend.db import touch_recent_reviewer_tags
        from incremento.frontend import pdf_bookshelf as shelf
        from incremento.frontend.reviewer_tag_dialog import ReviewerTagDialog

        app = QApplication([])
        root = Path(sys.argv[1])
        profile = "Reading"
        paths.set_active_profile(profile)
        col = Collection(str(root / "collection.anki2"))
        entries = []
        for name, kind, tags in (("Alpha", "PDF", ["original"]), ("Beta", "EPUB", []),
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
        for row in (0, 1):
            dialog._list.item(row).setSelected(True)

        opened = []
        def pick(picker):
            opened.append(list(picker._recent_buttons))
            if len(opened) > 1:
                return 0
            assert picker._pending_value is not None
            picker._recent_buttons["recent"].click()
            picker._search.setText("fresh")
            picker._add_typed_btn.click()
            assert picker.selected_tags() == ["fresh", "recent"]
            return 1

        ReviewerTagDialog.exec = pick
        assert dialog._add_tags_button.isEnabled()
        dialog._add_tags_button.click()
        assert {tag.casefold() for tag in col.get_note(entries[0].note_id).tags} == {
            "original", "fresh", "recent"}
        assert set(col.get_note(entries[1].note_id).tags) == {"fresh", "recent"}
        assert col.get_note(entries[2].note_id).tags == ["from_collection"]
        assert {entry.note_id for entry in dialog._selected_library_entries()} == {
            entries[0].note_id, entries[1].note_id}
        assert "fresh" in dialog._tag_completer.model().stringList()
        dialog._tag_search.setText("fresh")
        dialog._refresh()
        assert dialog._list.count() == 2

        dialog._add_tags_button.click()
        assert opened == [["newer", "recent"], ["recent", "fresh", "newer"]]
        col.undo()
        assert col.get_note(entries[0].note_id).tags == ["original"]
        assert col.get_note(entries[1].note_id).tags == []
        dialog.reject()
        col.close()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr

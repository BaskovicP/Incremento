"""Exercise browser tag dispatch with overlapping IDs in two real collections."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent

import pytest


@pytest.mark.parametrize("replacement", ["other_profile", "same_name"])
@pytest.mark.parametrize("stage", ["chooser", "worker", "success", "settings", "reload"])
def test_browser_quick_tags_switches(stage, replacement, tmp_path):
    _run_operation(tmp_path, stage, replacement)


@pytest.mark.parametrize("mode", ["fixed", "recent"])
def test_browser_quick_tags_commits_all_selected_notes_in_one_native_undo_step(tmp_path, mode):
    _run_operation(tmp_path, "current", "other_profile", mode=mode)


def _run_operation(tmp_path, stage, replacement, *, mode="fixed"):
    script = dedent('''
        import shutil, sys, types
        from concurrent.futures import Future
        from pathlib import Path
        from types import SimpleNamespace
        import aqt
        from anki.collection import Collection
        from aqt.qt import QApplication, QWidget

        package = types.ModuleType('quick_tag_test')
        package.__path__ = [str(Path.cwd())]
        sys.modules[package.__name__] = package
        from quick_tag_test.backend import db
        from quick_tag_test.frontend import browser_quick_tags as ui

        root, stage, replacement, mode = Path(sys.argv[1]), *sys.argv[2:]
        app = QApplication([])
        first = Collection(str(root / 'first.anki2'))
        ids = []
        for label in ('One', 'Two'):
            note = first.new_note(first.models.by_name('Basic'))
            note['Front'] = label
            first.add_note(note, 1)
            ids.append(note.id)
        first.close()
        shutil.copyfile(root / 'first.anki2', root / 'second.anki2')
        first = Collection(str(root / 'first.anki2'))
        second = Collection(str(root / 'second.anki2'))
        profile = ['Initial']
        queued, opened, tips = [], [], []
        window = SimpleNamespace(
            col=first, taskman=SimpleNamespace(with_progress=lambda op, done, **kw: queued.append((op, done))),
            _increase_background_ops=lambda: None, _decrease_background_ops=lambda: None,
            update_undo_actions=lambda: None, deferred_delete_and_garbage_collect=lambda dialog: None,
        )
        ui.mw = aqt.mw = window
        ui.get_active_profile = lambda: profile[0]
        ui.tooltip = lambda *args, **kwargs: tips.append(args)
        ui.showInfo = lambda *args, **kwargs: tips.append(args)
        browser = QWidget()
        browser.col = first
        browser.selected_notes = lambda: [ids[0], ids[0], ids[1]]
        addon = str(root / 'addon')
        if mode == 'fixed':
            db.set_browser_quick_tag_settings(addon, 'Initial', use_fixed_sets=True, fixed_tag_groups=[['Alpha', 'Beta']])
        else:
            inferred = first.new_note(first.models.by_name('Basic'))
            inferred['Front'] = 'Recent tags'
            inferred.tags = ['Alpha', 'Beta']
            first.add_note(inferred, 1)

        def switch():
            window.col = second
            profile[0] = 'Initial' if replacement == 'same_name' else 'Other'

        class Settings:
            def __init__(self, *args, **kwargs): pass
            def exec(self):
                switch()
                return True
            use_fixed_sets = True
            fixed_tag_groups = [['Changed']]
            custom_colors = {}
        ui.BrowserTagColorSettingsDialog = Settings

        class Chooser:
            def __init__(self, groups, *, selected_note_count, color_settings_callback, **kwargs):
                assert selected_note_count == 2
                assert groups == [['Alpha', 'Beta']]
                self.edit = color_settings_callback
                self.settings_changed = False
                self.selected_tags = ['Alpha', 'Beta']
                opened.append(1)
            def exec(self):
                if stage == 'chooser':
                    switch()
                elif stage == 'settings':
                    self.edit(browser)
                    return False
                elif stage == 'reload':
                    self.settings_changed = len(opened) == 1
                    return False
                return True
        ui.BrowserQuickTagDialog = Chooser

        try:
            ui.open_browser_quick_tag_dialog(browser, addon)
            if stage == 'reload':
                switch()
                app.processEvents()
                assert len(opened) == 1, 'A retired chooser reopened in the replacement collection'
            if stage == 'worker': switch()
            while queued:
                op, done = queued.pop()
                future = Future()
                try: future.set_result(op())
                except Exception as exc: future.set_exception(exc)
                if stage == 'success': switch()
                done(future)
            assert all(second.get_note(nid).tags == [] for nid in ids), 'Foreign collection received old note IDs'
            committed = stage in ('current', 'success')
            assert all(set(first.get_note(nid).tags) == ({'Alpha', 'Beta'} if committed else set()) for nid in ids)
            if mode == 'fixed':
                assert db.get_browser_quick_tag_settings(addon, 'Initial')['fixed_tag_groups'][0] == ['Alpha', 'Beta']
            assert db.get_recent_browser_tag_groups(addon, 'Other') == []
            assert db.get_recent_browser_tag_groups(addon, 'Initial') == ([['Alpha', 'Beta']] if committed else [])
            assert len(tips) == (1 if stage == 'current' else 0), 'Only the live browser may receive feedback'
            if stage == 'current':
                first.undo()
                assert all(first.get_note(nid).tags == [] for nid in ids)
        finally:
            first.close()
            second.close()
            db.close_connection()
    ''')
    result = subprocess.run(
        [sys.executable, '-c', script, str(tmp_path), stage, replacement, mode],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr

"""Exercise the native lifetimes of the Browser's quick-tag picker and settings."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def test_quick_tag_dialogs_release_widgets_and_preserve_deferred_choices(tmp_path):
    script = dedent("""
        import gc, sys, types
        from concurrent.futures import Future
        from pathlib import Path
        from types import SimpleNamespace
        import aqt
        from anki.collection import Collection
        from aqt.main import AnkiQt
        from aqt.qt import QApplication, QCoreApplication, QEvent, QMainWindow, QObject, QTimer

        package = types.ModuleType('incremento_test')
        package.__path__ = [str(Path.cwd())]
        sys.modules[package.__name__] = package
        from incremento_test.backend import db
        from incremento_test.frontend import browser_quick_tags as ui

        app = QApplication([])
        gc.disable()
        root = Path(sys.argv[1])
        col = Collection(str(root / 'study.anki2'))
        note = col.new_note(col.models.by_name('Basic'))
        note['Front'] = 'Synthetic card'
        col.add_note(note, 1)
        profile = 'Study'
        addon = str(root / 'addon')
        db.set_browser_quick_tag_settings(addon, profile, use_fixed_sets=True,
                                          fixed_tag_groups=[['First'], ['Second']])
        ops, notices = [], []

        class Window(QMainWindow):
            deferred_delete_and_garbage_collect = AnkiQt.deferred_delete_and_garbage_collect
            garbage_collect_now = AnkiQt.garbage_collect_now
            def _increase_background_ops(self): pass
            def _decrease_background_ops(self): pass
            def update_undo_actions(self): pass

        window = Window()
        window.col = col
        # Keep Anki's scheduled collection pending while checking native deletion.
        window.progress = SimpleNamespace(single_shot=lambda *args: None)
        window.taskman = SimpleNamespace(with_progress=lambda op, done, **kw: ops.append((op, done)))
        ui.mw = aqt.mw = window
        ui.get_active_profile = lambda: profile
        ui.tooltip = lambda *args, **kw: notices.append(args)
        browser = QMainWindow()
        browser.col = col
        browser.selected_notes = lambda: [note.id]
        base = len(browser.findChildren(QObject))
        actions = []
        settings_while_picker_open = []

        def flush_deletes():
            app.processEvents()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            app.processEvents()

        class Picker(ui.BrowserQuickTagDialog):
            def __init__(self, groups, **kwargs):
                super().__init__(groups, **kwargs)
                action = actions.pop(0)
                def interact():
                    if action == 'accept':
                        self._choose(groups[0])
                    elif action == 'cancel':
                        self.reject()
                    else:
                        def edit_settings():
                            settings = app.activeModalWidget()
                            if action == 'cancel-settings':
                                settings.reject()
                            else:
                                settings._fixed_edits[0].setText('Updated')
                                settings.accept()
                        QTimer.singleShot(0, edit_settings)
                        self._open_color_settings()
                        if action == 'cancel-settings':
                            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                            settings_while_picker_open.append(len(self.findChildren(ui.BrowserTagColorSettingsDialog)))
                            self.reject()
                QTimer.singleShot(0, interact)

        ui.BrowserQuickTagDialog = Picker
        try:
            for sequence in (['cancel'], ['accept'], ['cancel-settings'], ['change-settings', 'accept']):
                actions.extend(sequence)
                ui.open_browser_quick_tag_dialog(browser, addon)
                flush_deletes()
                assert not actions, 'Accepted settings must reopen the picker with the updated groups'
                assert len(browser.findChildren(QObject)) == base, 'Closed quick-tag dialogs remain in the Browser'
                while ops:
                    op, done = ops.pop(0)
                    future = Future()
                    future.set_result(op())
                    done(future)
            assert settings_while_picker_open == [0], 'Closing settings must release it while the picker stays open'
            assert len(notices) == 2
            assert set(col.get_note(note.id).tags) == {'First', 'Updated'}
            assert db.get_browser_quick_tag_settings(addon, profile)['fixed_tag_groups'][0] == ['Updated']
        finally:
            col.close()
            db.close_connection()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"}, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr

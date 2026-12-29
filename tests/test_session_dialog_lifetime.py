"""Start Learning releases its Qt widgets after capturing the modal result."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def test_start_learning_releases_closed_dialogs_and_ignores_late_preview_callbacks(tmp_path):
    script = dedent("""
        import gc
        import sys
        from pathlib import Path
        from types import ModuleType, SimpleNamespace
        from weakref import ref
        from aqt.main import AnkiQt
        from aqt.qt import QApplication, QCoreApplication, QEvent, QMainWindow, QObject, QTimer
        from PyQt6 import sip

        package = ModuleType("lifetime_probe")
        package.__path__ = [str(Path.cwd())]
        sys.modules[package.__name__] = package
        from lifetime_probe.backend import session
        from lifetime_probe.frontend import learn_dialog, session_launcher

        app = QApplication([])
        gc.disable()  # Anki schedules its own main-thread collections.
        class Window(QMainWindow):
            def deferred_delete_and_garbage_collect(self, dialog):
                events.append("dispose")
                AnkiQt.deferred_delete_and_garbage_collect(self, dialog)

        mw = Window()
        mw.col = SimpleNamespace(tags=SimpleNamespace(all=lambda: []))
        mw.addonManager = object()
        mw.progress = SimpleNamespace(single_shot=lambda *_: None)
        mw.garbage_collect_now = gc.collect
        session.mw = learn_dialog.mw = session_launcher.mw = mw
        learn_dialog._ADDON_DIR = session._ADDON_DIR = sys.argv[1]
        session.load_addon_config = learn_dialog.load_addon_config = lambda *_: {}
        learn_dialog.save_addon_config = lambda *_args, **_kw: None
        session.release_expired_timed_postpones = lambda: None
        session._run_collection_query = lambda **_: launches.append(True)
        pending, launches, events = [], [], []
        learn_dialog._run_session_preview_query = lambda **kwargs: pending.append(kwargs)
        action = None

        class Dialog(learn_dialog.SchedulerConfigDialog):
            def get_preview_override(self):
                events.append("preview")
                if action == "error":
                    raise RuntimeError("fixture capture failure")
                return super().get_preview_override()

        def factory(*args, **kwargs):
            global dialog, change_callback
            dialog = Dialog(*args, **kwargs)
            change_callback = ref(dialog._funnel._on_changed)
            # The result may arrive after modal exit and native widget deletion.
            dialog._mix_preview_timer.timeout.emit()
            QTimer.singleShot(0, dialog.reject if action == "cancel" else dialog.accept)
            return dialog

        session_launcher.SchedulerConfigDialog = factory
        baseline = len(mw.findChildren(QObject))
        for action in ("cancel", "accept", "error"):
            events.clear()
            try:
                session_launcher.learnFunction()
            except RuntimeError as error:
                assert action == "error" and str(error) == "fixture capture failure", error
            else:
                assert action != "error"
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            assert len(mw.findChildren(QObject)) == baseline, (action, len(mw.findChildren(QObject)), baseline)
            assert sip.isdeleted(dialog)
            assert events == (["dispose"] if action == "cancel" else ["preview", "dispose"])
            assert pending
            for query in pending:
                query["success"](None)
                query["failure"](RuntimeError("late"))
            del query
            pending.clear()
            assert change_callback() is None, "closed funnel still holds its dialog callback"
        assert launches == [True]
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr

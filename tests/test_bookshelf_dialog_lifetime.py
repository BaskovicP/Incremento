"""The public Bookshelf command consumes its result and releases the Qt dialog."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def test_public_bookshelf_releases_closed_dialogs_and_late_thumbnail_callbacks(tmp_path):
    script = dedent("""
        import ast, gc, sys, types
        from pathlib import Path
        from aqt.main import AnkiQt
        from aqt.qt import QApplication, QCoreApplication, QEvent, QMainWindow, QObject, QTimer
        from PyQt6 import sip
        import aqt.operations
        package = types.ModuleType("incremento")
        package.__path__ = [str(Path.cwd())]
        sys.modules["incremento"] = package
        from incremento.frontend import pdf_bookshelf as shelf

        app = QApplication([])
        gc.disable()
        root = sys.argv[1]
        mode = ""
        collections = []
        class Window(QMainWindow):
            deferred_delete_and_garbage_collect = AnkiQt.deferred_delete_and_garbage_collect
            garbage_collect_now = AnkiQt.garbage_collect_now

        mw = Window()
        mw.progress = types.SimpleNamespace(single_shot=lambda delay, callback, modal:
                                             collections.append(callback))
        mw.col = types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root))
        mw.addonManager = types.SimpleNamespace(getConfig=lambda _key: {"bookshelf_caption_fields": []})
        shelf.mw = mw
        shelf._active_profile = lambda: "Fixture"
        shelf.configured_priority_lower_is_more_important = lambda: True
        entries = [shelf._BookshelfEntry("Synthetic EPUB", 7, "EPUB")]
        dialogs, late_callbacks, opened = [], [], []
        class Shelf(shelf._DocumentBookshelfDialog):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                dialogs.append(self)
                generation = self._thumbnail_generation
                late_callbacks.extend((self._prioritize_thumbnails, lambda: self._load_next_thumbnail(generation)))
                if mode != "exec-failed":
                    QTimer.singleShot(0, self.reject if mode == "reject" else self.accept)
            def exec(self):
                if mode == "exec-failed":
                    raise RuntimeError("Synthetic display failure before the dialog finishes")
                return super().exec()

        class Query:
            def __init__(self, **kwargs):
                self.options = kwargs
            def failure(self, callback):
                self.failed = callback
                return self
            def run_in_background(self):
                self.options["success"](self.options["op"](mw.col))
        aqt.operations.QueryOp = Query
        def open_epub(cid):
            assert not sip.isdeleted(dialogs[-1])
            assert dialogs[-1].selected_card_id == cid
            if mode == "open-failed":
                raise ValueError("Synthetic open failure")
            opened.append(cid)

        target = next(n for n in ast.parse(Path("__init__.py").read_text()).body
                      if isinstance(n, ast.FunctionDef) and n.name == "_open_document_bookshelf")
        ns = dict(mw=mw, _active_profile=shelf._active_profile, _ADDON_DIR=root,
                  _profile_generation=0, _load_bookshelf_snapshot=lambda *a, **kw: (entries, {}, {}),
                  _last_opened_document_cid=None, _DocumentBookshelfDialog=Shelf,
                  _refresh_reading_queue_controls=lambda: None, _open_epub_card=open_epub,
                  _t=lambda key, **kw: key, showInfo=lambda message: opened.append(message),
                  addPdfFunction=lambda: None, addEpubFunction=lambda: None)
        exec(compile(ast.Module(body=[target], type_ignores=[]), "<open-bookshelf>", "exec"), ns)
        base = len(mw.findChildren(QObject))
        for mode in ("reject", "accept", "open-failed", "exec-failed"):
            ns[target.name]()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            assert sip.isdeleted(dialogs[-1]), "Closed bookshelf remains attached to Anki"
            assert len(mw.findChildren(QObject)) == base
            for callback in late_callbacks:
                callback()
            late_callbacks.clear()
            app.processEvents()
        assert opened == [7, "root_document_open_failed", "root_bookshelf_load_failed"]
        assert len(collections) == 4
    """)
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
                            cwd=Path(__file__).resolve().parents[1],
                            env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr

"""The explicit reindex command discovers Anki owners and indexes files on separate workers."""
import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def test_manual_pdf_reindex_discovers_off_ui_and_keeps_results_in_the_originating_profile(tmp_path):
    script = dedent("""
        import ast, sys
        from concurrent.futures import ThreadPoolExecutor
        from pathlib import Path
        from types import ModuleType, SimpleNamespace as NS
        import pymupdf
        from anki.collection import Collection
        from aqt.qt import QApplication, QCoreApplication, QEvent, QMainWindow, QTimer
        from aqt import operations
        pkg = ModuleType('manual_reindex_test')
        pkg.__path__ = [str(Path.cwd())]
        sys.modules[pkg.__name__] = pkg
        from manual_reindex_test.backend import db, paths
        from manual_reindex_test.backend.pdf_manager import PDF_NOTE_TYPE
        app = QApplication([])
        mw = QMainWindow()
        root = Path(sys.argv[1])
        addon = str(root / 'addon')
        profile = 'Fixture'
        col = Collection(str(root / 'fixture.anki2'))
        mw.col = col
        messages, queries, file_jobs = [], [], []
        class Query:
            def __init__(self, *, parent, op, success):
                self.op, self.success = op, success
            def failure(self, callback):
                self.failed = callback
                return self
            def run_in_background(self):
                queries.append(self)
        operations.QueryOp = Query
        class Progress:
            def __init__(self):
                self.level = 0
                self.cancel = False
            def start(self, **kwargs):
                self.level += 1
            def finish(self):
                self.level -= 1
            def update(self, **kwargs): pass
            def want_cancel(self): return self.cancel
        mw.progress = Progress()
        def queue_file(work, done, *, uses_collection=True):
            assert not uses_collection
            file_jobs.append((work, done))
        mw.taskman = NS(run_in_background=queue_file, run_on_main=lambda callback: callback())
        node = next(n for n in ast.parse(Path('__init__.py').read_text()).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'reindexPdfTextFunction')
        ns = dict(__package__=pkg.__name__, _active_profile=lambda: profile, mw=mw, _ADDON_DIR=addon,
                  _profile_generation=0, showInfo=messages.append, PDF_NOTE_TYPE=PDF_NOTE_TYPE,
                  _t=lambda key, **kw: key + (f"={kw['count']}" if 'count' in kw else ''),
                  QTimer=QTimer)
        exec(compile(ast.Module([node], type_ignores=[]), 'reindex-command', 'exec'), ns)
        model = col.models.copy(col.models.by_name('Basic'))
        model['name'] = PDF_NOTE_TYPE
        col.models.add_field(model, col.models.new_field('PDF_Filename'))
        col.models.save(model)
        folder = paths.get_pdf_dir(addon, profile)
        folder.mkdir(parents=True)
        ids = {}
        for filename in ('real.pdf', 'corrupt.pdf', 'missing.pdf', 'removed.pdf'):
            note = col.new_note(model)
            note['Front'], note['PDF_Filename'] = filename, filename
            col.add_note(note, 1)
            ids[filename] = note.cards()[0].id
        def write_pdf(text):
            with pymupdf.open() as doc:
                doc.new_page().insert_text((50, 50), text)
                doc.save(folder / 'real.pdf')
        write_pdf('Golden reindex passage')
        (folder / 'corrupt.pdf').write_bytes(b'Incomplete document')
        (folder / 'removed.pdf').write_bytes((folder / 'real.pdf').read_bytes())
        db.replace_pdf_text_index(addon, profile, ids['corrupt.pdf'], ['Existing words'])
        def run_query(query, supplied):
            try:
                value = collection_pool.submit(query.op, supplied).result(timeout=5)
            except Exception as exc:
                query.failed(exc)
            else:
                query.success(value)
        with ThreadPoolExecutor(1) as collection_pool, ThreadPoolExecutor(1) as file_pool:
            for change in ('normal', 'stale-discovery', 'stale-file', 'stale-finish', 'cancel-file'):
                mw.col = col
                mw.progress.cancel = False
                before = len(messages)
                ns[node.name]()
                assert len(queries) == 1 and not file_jobs, 'Anki and filesystem discovery ran on the UI thread'
                query = queries.pop()
                if change == 'stale-discovery':
                    mw.col = object()
                    run_query(query, mw.col)
                else:
                    run_query(query, col)
                    assert len(file_jobs) == 1
                    if change == 'normal':
                        (folder / 'removed.pdf').unlink()
                    elif change == 'stale-file':
                        write_pdf('Replacement reindex passage')
                        ns['_profile_generation'] += 1
                        mw.col = object()
                    elif change == 'cancel-file':
                        write_pdf('Abandoned reindex passage')
                        mw.progress.cancel = True
                        for timer in mw.findChildren(QTimer):
                            if timer.isActive(): timer.timeout.emit()
                    work, done = file_jobs.pop()
                    future = file_pool.submit(work)
                    future.exception(timeout=10)  # The completion owns success and failure delivery.
                    if change == 'stale-finish':
                        mw.col = object()
                    done(future)
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                app.processEvents()
                assert mw.progress.level == 0 and not file_jobs and not queries
                if change == 'normal':
                    assert len(messages) == before + 1
                    for summary in ('complete', 'processed=1', 'missing=2', 'errors=1'):
                        assert summary in messages[-1], messages[-1]
                elif change == 'cancel-file':
                    assert len(messages) == before + 1 and 'cancelled' in messages[-1]
                else:
                    assert len(messages) == before, (change, messages[before:])
                expected = 'Replacement' if change in ('stale-finish', 'cancel-file') else 'Golden'
                assert db.search_pdf_text_index(addon, profile, expected)[0][:2] == (ids['real.pdf'], 1)
        assert db.search_pdf_text_index(addon, profile, 'Abandoned') == []
        assert db.search_pdf_text_index(addon, profile, 'Existing')[0][:2] == (ids['corrupt.pdf'], 1)
        col.close()
        db.close_connection()
    """)
    run = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
                         cwd=Path(__file__).resolve().parents[1],
                         env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
                         text=True, capture_output=True, timeout=40)
    assert run.returncode == 0, run.stdout + run.stderr

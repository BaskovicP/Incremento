"""The advanced editor opens only after its profile's checkpoint is ready."""

import ast
from concurrent.futures import Future
import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("transition", ["current", "failed", "closing", "reopened", "switched"])
def test_checkpoint_is_off_main_and_only_opens_its_originating_editor(monkeypatch, transition):
    path = ROOT / "__init__.py"
    fn = next(f for f in ast.parse(path.read_text()).body
              if isinstance(f, ast.FunctionDef) and f.name == "_open_database_editor")
    pending, reads, opened, errors = [], [], [], []
    state = SimpleNamespace(profile="A")
    def schedule(task, on_done, **kwargs):
        assert kwargs["uses_collection"] is False
        pending.append((task, on_done))
    main = SimpleNamespace(col=object(), taskman=SimpleNamespace(with_progress=schedule),
                           progress=SimpleNamespace(start=lambda **_: None, finish=lambda: None))
    class Editor:
        def __init__(self, root, profile, *, checkpoint_info, parent):
            opened.append((profile, checkpoint_info))
        def exec(self): pass
        def deleteLater(self): pass
    def checkpoint(root, profile, *, label):
        reads.append(profile)
        if transition == "failed":
            raise OSError("Cannot create checkpoint")
        return {"filename": "completed.sqlite3"}
    monkeypatch.setitem(sys.modules, "editor_test.frontend.sqlite_editor_dialog",
                        SimpleNamespace(SQLiteEditorDialog=Editor))
    namespace = dict(__package__="editor_test", _ADDON_DIR="addon", mw=main, _profile_generation=4,
                     _active_profile=lambda: state.profile, create_database_checkpoint=checkpoint,
                     _t=lambda key, **_: key, showInfo=errors.append)
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(path), "exec"), namespace)
    namespace["_open_database_editor"]()
    assert not reads and not opened and not errors
    work, complete = pending.pop()
    future = Future()
    try:
        future.set_result(work())
    except OSError as exc:
        future.set_exception(exc)
    if transition == "reopened":
        main.col = object()
    if transition == "switched":
        state.profile = "B"
    if transition == "closing":
        # Anki emits profile_will_close before syncing and releasing mw.col.
        namespace["_profile_generation"] += 1
    complete(future)
    assert reads == ["A"]
    assert opened == ([("A", {"filename": "completed.sqlite3"})] if transition == "current" else [])
    assert errors == (["root_database_editor_failed"] if transition == "failed" else [])


def test_accept_escape_and_window_close_release_the_sqlite_handle(tmp_path):
    script = dedent("""
        import sqlite3, sys
        from aqt.qt import QApplication, QTimer
        from frontend.sqlite_editor_dialog import SQLiteEditorDialog
        app = QApplication([])
        for finish in ('accept', 'reject', 'close'):
            dialog = SQLiteEditorDialog(sys.argv[1], 'A')
            reader = dialog._conn
            QTimer.singleShot(0, getattr(dialog, finish))
            dialog.exec()
            try:
                reader.execute('SELECT 1')
            except sqlite3.ProgrammingError:
                continue
            raise AssertionError(f'{finish} retained the SQLite connection')
    """)
    subprocess.run([sys.executable, "-c", script, str(tmp_path)], cwd=ROOT,
                   env={**os.environ, "QT_QPA_PLATFORM": "offscreen"}, check=True, timeout=30)

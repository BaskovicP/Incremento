"""The real Qt tree publishes only the current background snapshot."""

import os
import subprocess
import sys
from pathlib import Path
from textwrap import dedent


def test_link_existing_search_keeps_keyboard_responsive_and_publishes_only_current_results(tmp_path):
    script = dedent(r'''
        from concurrent.futures import CancelledError, ThreadPoolExecutor
        import importlib
        from pathlib import Path
        import sys
        from types import ModuleType, SimpleNamespace
        from anki.collection import Collection
        import aqt.operations
        from aqt.qt import QApplication, QDialog, QTimer, Qt
        from PyQt6.QtTest import QTest

        app = QApplication(['link-search'])
        package = ModuleType('link_addon'); package.__path__ = [str(Path.cwd())]
        sys.modules['link_addon'] = package
        ui = importlib.import_module('link_addon.frontend.knowledge_tree_dialog')
        backend = importlib.import_module('link_addon.backend.knowledge_tree')
        col = Collection(str(Path(sys.argv[1]) / 'collection.anki2'))
        jobs = []
        class QueryOp:
            def __init__(self, *, parent, op, success): self.op, self.success = op, success
            def failure(self, callback): self.failed = callback; return self
            def run_in_background(self): jobs.append(self)
        aqt.operations.QueryOp = QueryOp
        try:
            ids = []
            for title in ['Older match', 'Newest match', 'Other card']:
                note = col.new_note(col.models.by_name('Basic'))
                note.fields = [title, '']; col.add_note(note, 1)
                ids.extend(col.find_cards(f'nid:{note.id}'))
            profile = ['Test']
            ui.active_profile = lambda: profile[0]
            ui.mw = backend.mw = SimpleNamespace(col=col)
            dlg = ui._LinkExistingDialog({ids[2]}, has_selected_node=True)
            dlg.show(); app.processEvents()
            assert len(jobs) == 1, 'Opening the dialog must queue the native read'
            backend.mw = None  # Workers must use the collection passed by QueryOp.
            with ThreadPoolExecutor(max_workers=1) as pool:
                def read(job): return pool.submit(job.op, col).result(timeout=5)
                initial = read(jobs[0])
                dlg._search_timer.setInterval(0)
                dlg._search_edit.setText('old')
                dlg._search_edit.setText('match')
                heartbeat = []
                QTimer.singleShot(0, lambda: heartbeat.append(True)); app.processEvents()
                assert heartbeat and len(jobs) == 1 and dlg.selected_card_ids == []
                jobs[0].success(initial)
                assert len(jobs) == 2 and dlg.selected_card_ids == []
                jobs[1].success(read(jobs[1]))
                assert dlg._list.count() == 2 and dlg.selected_card_ids == [ids[1]]
                dlg._search_edit.setText('Older'); app.processEvents()
                assert dlg.selected_card_ids == []
                QTest.keyClick(dlg._search_edit, Qt.Key.Key_Return)
                assert dlg.isVisible()
                jobs[-1].success(read(jobs[-1]))
                QTest.keyClick(dlg._search_edit, Qt.Key.Key_Return)
                assert dlg.result() == QDialog.DialogCode.Accepted and dlg.selected_card_ids == [ids[0]]
                for change in ('profile', 'collection', 'close'):
                    dlg = ui._LinkExistingDialog(set(), has_selected_node=True)
                    dlg.show(); app.processEvents()
                    job = jobs[-1]; data = read(job)
                    if change == 'profile': profile[0] = 'Other'
                    if change == 'collection': ui.mw.col = None
                    if change == 'close': dlg.reject()
                    job.success(data)
                    assert dlg.selected_card_ids == []
                    dlg.reject(); profile[0] = 'Test'; ui.mw.col = col
                workspace = ui.KnowledgeTreeDialog(sys.argv[1], profile='Test')
                workspace.show()
                link = ui._LinkExistingDialog(set(), has_selected_node=False, parent=workspace)
                old_job = jobs[-1]
                QTimer.singleShot(0, ui.gui_hooks.profile_will_close)
                assert link.exec() == QDialog.DialogCode.Rejected
                try:
                    read(old_job)
                except CancelledError:
                    pass
                else:
                    raise AssertionError('Closing the profile must cancel its pending native search.')
                profile[0] = 'New'
                new_col = Collection(str(Path(sys.argv[1]) / 'other.anki2'))
                try:
                    ui.mw.col = new_col
                    note = new_col.new_note(new_col.models.by_name('Basic'))
                    note.fields = ['New collection only', '']; new_col.add_note(note, 1)
                    expected = new_col.find_cards(f'nid:{note.id}')
                    reopened = ui._LinkExistingDialog(set(), has_selected_node=False, profile='New')
                    reopened.show(); app.processEvents()
                    new_job = jobs[-1]
                    new_job.success(pool.submit(new_job.op, new_col).result(timeout=5))
                    old_job.success(initial)
                    assert reopened.selected_card_ids == expected and reopened._list.count() == 1
                    assert link.selected_card_ids == []
                    reopened.reject()
                finally:
                    new_col.close()
        finally:
            col.close()
    ''')
    result = subprocess.run(
        [sys.executable, '-c', script, str(tmp_path)], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}, capture_output=True, text=True, timeout=45,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_tree_load_search_refresh_and_close_use_one_current_snapshot(tmp_path):
    script = dedent(r'''
        import sys
        from types import SimpleNamespace, ModuleType
        import importlib
        from pathlib import Path
        from concurrent.futures import ThreadPoolExecutor
        from anki.collection import Collection
        from aqt.qt import QApplication
        import aqt.operations
        app = QApplication(['snapshot-test'])
        package = ModuleType('snapshot_addon'); package.__path__ = [str(Path.cwd())]
        sys.modules['snapshot_addon'] = package
        ui = importlib.import_module('snapshot_addon.frontend.knowledge_tree_dialog')
        db = importlib.import_module('snapshot_addon.backend.db')
        backend = importlib.import_module('snapshot_addon.backend.knowledge_tree')
        jobs = []
        class QueryOp:
            def __init__(self, *, parent, op, success):
                self.op, self.success = op, success
            def failure(self, callback):
                self.failed = callback; return self
            def run_in_background(self):
                jobs.append(self)
        aqt.operations.QueryOp = QueryOp
        root = Path(sys.argv[1]); addon = str(root/'addon')
        col = Collection(str(root/'collection.anki2'))
        try:
            note = col.new_note(col.models.by_name('Basic'))
            note.fields = ['Initial title', 'Original body']
            col.add_note(note, 1); cid = col.find_cards(f'nid:{note.id}')[0]
            db.set_knowledge_tree_structure(addon, 'SnapshotTest', [
                dict(card_id=cid, parent_card_id=None, node_kind='topic', sort_order=0)])
            current_profile = ['SnapshotTest']
            ui.active_profile = lambda: current_profile[0]
            ui.mw = SimpleNamespace(col=col)
            backend.mw = ui.mw
            dialog = ui.KnowledgeTreeDialog(addon, profile='SnapshotTest', select_card_id=cid)
            dialog._selected_pdf_target = lambda **kwargs: None
            assert len(jobs) == 1 and dialog._rows_cache == []
            with ThreadPoolExecutor(max_workers=1) as pool:
                def complete(job):
                    value = pool.submit(job.op, col).result(timeout=10)
                    job.success(value)
                complete(jobs[0])
                assert dialog._selected_card_id() == cid
                dialog._search_edit.setText('Initial')
                assert [r['card_id'] for r in dialog._search_results_cache] == [cid]
                # Search must use the exact already-loaded snapshot, with no collection fetch.
                original_get_card, original_get_note = col.get_card, col.get_note
                def forbidden(*args): raise AssertionError('Search fetched Anki metadata')
                col.get_card = col.get_note = forbidden
                dialog._search_edit.setText('missing')
                assert dialog._search_results_cache == []
                col.get_card, col.get_note = original_get_card, original_get_note
                note['Front'] = 'Renamed title'; col.update_note(note)
                dialog._on_collection_changed(SimpleNamespace(note=True), None)
                app.processEvents()
                assert len(jobs) == 2
                assert dialog._snapshot is None
                complete(jobs[-1])
                dialog._search_edit.setText('Renamed')
                assert [r['title'] for r in dialog._search_results_cache] == ['Renamed title']
                # A deleted first root promotes its child before the next root.
                missing = col.new_note(col.models.by_name('Basic'))
                missing.fields = ['Deleted root', '']; col.add_note(missing, 1)
                missing_cid = col.find_cards(f'nid:{missing.id}')[0]
                right = col.new_note(col.models.by_name('Basic'))
                right.fields = ['Right root', '']; col.add_note(right, 1)
                right_cid = col.find_cards(f'nid:{right.id}')[0]
                db.set_knowledge_tree_structure(addon, 'SnapshotTest', [
                    dict(card_id=missing_cid, parent_card_id=None, node_kind='topic', sort_order=0),
                    dict(card_id=right_cid, parent_card_id=None, node_kind='topic', sort_order=1),
                    dict(card_id=cid, parent_card_id=missing_cid, node_kind='item', sort_order=0)])
                col.remove_notes([missing.id])
                dialog.reload(); complete(jobs[-1])
                assert [dialog._tree.topLevelItem(i).data(0, ui._ROLE_CARD_ID)
                        for i in range(dialog._tree.topLevelItemCount())] == [cid, right_cid]
                assert len(db.get_knowledge_tree_nodes(addon, 'SnapshotTest')) == 3
                # Reloading during a pending read coalesces and discards the obsolete load.
                dialog.reload(); old = jobs[-1]
                old_data = pool.submit(old.op, col).result(timeout=10)
                dialog.reload(); count = len(jobs)
                old.success(old_data)
                assert len(jobs) == count + 1
                assert dialog._snapshot is None
                complete(jobs[-1])
                dialog.reload(); pending = jobs[-1]
                data = pool.submit(pending.op, col).result(timeout=10)
                current_profile[0] = 'OtherProfile'
                pending.success(data)
                assert dialog._snapshot is None
                current_profile[0] = 'SnapshotTest'
                dialog.reload(); pending = jobs[-1]
                data = pool.submit(pending.op, col).result(timeout=10)
                dialog.accept()
                pending.success(data)
                assert dialog._snapshot is None
                assert dialog._closed
                # Closing must not remove the current callback during hook iteration
                # and accidentally skip another dialog's profile-close handler.
                another = ui.KnowledgeTreeDialog(addon, profile='SnapshotTest')
                observed = []
                follower = lambda: observed.append('closed')
                ui.gui_hooks.profile_will_close.append(follower)
                ui.gui_hooks.profile_will_close()
                assert another._closed and observed == ['closed']
                ui.gui_hooks.profile_will_close.remove(follower)
                app.processEvents()
            print('snapshot UI: ok')
        finally:
            col.close(); db.close_connection()
    ''')
    result = subprocess.run(
        [sys.executable, '-c', script, str(tmp_path)], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'},
        capture_output=True, text=True, timeout=45,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'snapshot UI: ok' in result.stdout


def test_deep_tree_workspace_opens_the_requested_leaf_and_restores_it_after_refresh(tmp_path):
    script = dedent(r'''
        import importlib
        import sys
        from pathlib import Path
        from types import ModuleType, SimpleNamespace
        import aqt.operations
        from anki.collection import AddNoteRequest, Collection
        from aqt.qt import QApplication

        app = QApplication([])
        package = ModuleType("deep_addon")
        package.__path__ = [str(Path.cwd())]
        sys.modules["deep_addon"] = package
        ui = importlib.import_module("deep_addon.frontend.knowledge_tree_dialog")
        db = importlib.import_module("deep_addon.backend.db")
        tree = importlib.import_module("deep_addon.backend.knowledge_tree")
        jobs = []
        class QueryOp:
            def __init__(self, *, parent, op, success):
                self.op, self.success = op, success
            def failure(self, callback): return self
            def run_in_background(self): jobs.append(self)
        aqt.operations.QueryOp = QueryOp
        addon = sys.argv[1]
        col = Collection(str(Path(addon) / "deep.anki2"))
        try:
            ui.mw = tree.mw = SimpleNamespace(col=col)
            ui.active_profile = lambda: "Deep"
            model = col.models.by_name("Basic")
            notes = []
            for index in range(1200):
                note = col.new_note(model)
                note["Front"] = str(index)
                notes.append(AddNoteRequest(note, 1))
            col.add_notes(notes)
            ids = sorted(col.find_cards(""))
            chain, siblings = ids[:1100], ids[1100:]
            rows = [dict(card_id=cid, parent_card_id=chain[i - 1] if i else None,
                         sort_order=10 if i == 1 else 0) for i, cid in enumerate(chain)]
            rows.extend(dict(card_id=cid, parent_card_id=chain[0], sort_order=i*2 + 1)
                        for i, cid in enumerate(siblings))
            db.set_knowledge_tree_structure(addon, "Deep", rows)
            leaf = chain[-1]
            dialog = ui.KnowledgeTreeDialog(addon, profile="Deep", select_card_id=leaf)
            dialog._selected_pdf_target = lambda **kwargs: None
            def finish():
                job = jobs.pop()
                job.success(job.op(col))
            finish()
            assert [row["card_id"] for row in dialog._rows_cache] == [
                chain[0], *siblings[:5], *chain[1:], *siblings[5:],
            ]
            assert dialog._selected_card_id() == leaf
            expanded = dialog._expanded_card_ids()
            assert set(chain[:-1]) <= expanded
            dialog.reload(); finish()
            assert dialog._selected_card_id() == leaf
            assert dialog._expanded_card_ids() == expanded
            dialog.accept()
            app.processEvents()
        finally:
            col.close()
            db.close_connection()
    ''')
    result = subprocess.run(
        [sys.executable, '-c', script, str(tmp_path)], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}, capture_output=True, text=True, timeout=45,
    )
    assert result.returncode == 0, result.stdout + result.stderr

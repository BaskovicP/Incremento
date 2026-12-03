"""Sorting survives disposable Qt dialogs and on-disk config reloads."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent

import pytest


SETUP = '''
import copy, json, sys, types
from pathlib import Path
from aqt.qt import QApplication
import aqt.operations
package = types.ModuleType('incremento')
package.__path__ = [str(Path.cwd())]
sys.modules['incremento'] = package
from incremento.backend import paths
from incremento.frontend import pdf_bookshelf as shelf
app = QApplication([])
root = Path(sys.argv[1])
config_path = root / 'config.json'
config_path.write_text(json.dumps({'future': {'keep': True}, 'bookshelf_caption_fields': []}))
writes, pending = [], []
def read(): return json.loads(config_path.read_text())
def write(key, config):
    writes.append(copy.deepcopy(config))
    config_path.write_text(json.dumps(config))
manager = types.SimpleNamespace(getConfig=lambda key: read(), writeConfig=write)
shelf.mw = types.SimpleNamespace(addonManager=manager,
    col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: '')))
paths.set_active_profile('A')
shelf.configured_priority_lower_is_more_important = lambda: True
shelf.tooltip = lambda *a, **kw: None
class Query:
    def __init__(self, **options): self.options = options; pending.append(self)
    def failure(self, callback): self.failed = callback; return self
    def run_in_background(self): pass
aqt.operations.QueryOp = Query
entries = [shelf._BookshelfEntry(title, cid, kind, priority=priority, note_id=nid)
    for title, cid, kind, priority, nid in [
        ('Alpha', 1, 'PDF', 90, 300), ('Beta', 2, 'EPUB', 10, 100), ('Gamma', 3, 'PDF', None, 200)]]
def open_shelf():
    return shelf._DocumentBookshelfDialog(addon_dir=str(root), entries=entries)
def choose(dialog, mode):
    dialog._sort_combo.setCurrentIndex(dialog._sort_combo.findData(mode))
def ids(dialog):
    return [dialog._list.item(i).data(shelf.Qt.ItemDataRole.UserRole).card_id
            for i in range(dialog._list.count())]
'''


def run_scenario(tmp_path, body):
    result = subprocess.run([sys.executable, '-c', dedent(SETUP) + '\n' + dedent(body), str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'},
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize('mode', ['title', 'last_added', 'priority', 'due', 'reviews', 'annotations', 'random'])
def test_sort_choice_and_direction_survive_reopening_without_restoration_writes(tmp_path, mode):
    run_scenario(tmp_path, f'mode = {mode!r}\n' + dedent('''
        dialog = open_shelf()
        assert ids(dialog) == [1, 2, 3] and writes == []
        choose(dialog, mode)
        dialog._reverse_sort_cb.setChecked(True)
        if mode in {'due', 'reviews', 'annotations'}:
            pending[-1].options['success']({1: 0, 2: 10, 3: 2})
        expected = ids(dialog)
        saved = read()
        assert saved['bookshelf_sort_by_profile']['A']['mode'] == mode
        assert saved['bookshelf_sort_by_profile']['A']['reverse'] is True
        assert saved['future'] == {'keep': True}
        dialog.reject()
        count = len(writes)
        pending.clear()
        reopened = open_shelf()
        assert reopened._sort_combo.currentData() == mode
        assert reopened._reverse_sort_cb.isChecked()
        if mode in {'due', 'reviews', 'annotations'}:
            assert len(pending) == 1, 'Restored metric sort must start its background scan'
            pending[-1].options['success']({1: 0, 2: 10, 3: 2})
        assert ids(reopened) == expected
        assert len(writes) == count, 'Opening and loading results must not save preferences'
        assert reopened._shuffle_button.isEnabled() == (mode == 'random')
        assert reopened._reverse_sort_cb.isEnabled() == (mode != 'random')
        reopened._kind_combo.setCurrentIndex(reopened._kind_combo.findData('PDF'))
        assert ids(reopened) == [cid for cid in expected if cid in {1, 3}]
        assert read() == saved
        reopened.reject()
    '''))


def test_priority_sort_is_profile_scoped_and_closed_or_stale_controls_cannot_save(tmp_path):
    run_scenario(tmp_path, '''
        first = open_shelf()
        choose(first, 'priority')
        assert ids(first) == [2, 3, 1]
        paths.set_active_profile('B')
        choose(first, 'last_added')
        second = open_shelf()
        assert second._sort_combo.currentData() == 'title'
        choose(second, 'last_added')
        second.reject()
        choose(second, 'priority')
        paths.set_active_profile('A')
        restored = open_shelf()
        assert restored._sort_combo.currentData() == 'priority'
        assert ids(restored) == [2, 3, 1]
        assert read()['bookshelf_sort_by_profile']['B']['mode'] == 'last_added'
        first.reject()
        restored.reject()
    ''')


def test_failed_statistics_load_keeps_chosen_sort_for_the_next_opening(tmp_path):
    run_scenario(tmp_path, '''
        dialog = open_shelf()
        choose(dialog, 'due')
        saved = read()
        pending[-1].failed(RuntimeError('Synthetic failure'))
        assert dialog._sort_combo.currentData() == 'due'
        assert read() == saved
        dialog.reject()
        pending.clear()
        reopened = open_shelf()
        assert reopened._sort_combo.currentData() == 'due' and len(pending) == 1
        pending[-1].options['success']({1: 0, 2: 10, 3: 2})
        assert ids(reopened) == [2, 3, 1]
        reopened.reject()
    ''')


def test_shuffle_again_saves_the_new_order_for_future_openings(tmp_path):
    run_scenario(tmp_path, '''
        entries = [shelf._BookshelfEntry(f'Book {cid}', cid, 'PDF') for cid in range(1, 21)]
        seeds = iter([8, 9])
        shelf.random.getrandbits = lambda bits: next(seeds)
        dialog = open_shelf()
        choose(dialog, 'random')
        original = ids(dialog)
        dialog._shuffle_button.click()
        shuffled = ids(dialog)
        assert shuffled != original
        dialog.reject()
        reopened = open_shelf()
        assert ids(reopened) == shuffled
        reopened.reject()
    ''')


def test_sort_save_failure_keeps_the_previous_persisted_choice_and_reports_failure(tmp_path):
    run_scenario(tmp_path, '''
        notices = []
        shelf.tooltip = lambda message, **kw: notices.append(message)
        dialog = open_shelf()
        choose(dialog, 'last_added')
        saved = read()
        def fail(*args): raise OSError('Synthetic failure')
        manager.writeConfig = fail
        choose(dialog, 'priority')
        assert ids(dialog) == [2, 3, 1]
        assert read() == saved and len(notices) == 1
        dialog.reject()
        reopened = open_shelf()
        assert reopened._sort_combo.currentData() == 'last_added'
        reopened.reject()
    ''')

"""Bookshelf priority edits capture the clicked selection and refresh only after an atomic save."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent, indent

import pytest


ROOT = Path(__file__).resolve().parents[1]
SETUP = """
import sys, types, threading
from pathlib import Path
from anki.collection import Collection
from aqt.qt import QApplication, QAction, QDialog, QLabel, QPushButton, QItemSelectionModel, Qt
import aqt.operations

package = types.ModuleType('incremento')
package.__path__ = [str(Path.cwd())]
sys.modules['incremento'] = package
from incremento.backend import paths, priority_manager as priorities
from incremento.frontend import pdf_bookshelf as shelf
from incremento.frontend.priority_dialog import PriorityDialog

app = QApplication([])
root = sys.argv[1]
col = Collection(str(Path(root) / 'collection.anki2'))
paths.set_active_profile('Captured')
cards = []
for title in ['Alpha PDF', 'Beta PDF', 'Gamma EPUB']:
    note = col.new_note(col.models.by_name('Basic'))
    note['Front'] = title
    col.add_note(note, col.decks.id('Default'))
    cards.append(note.cards()[0])
for card, value in zip(cards, [10, 20, 30]):
    priorities.set_priority(root, 'Captured', card.id, value)
pending, notices, prompts, menus = [], [], [], []
shelf.mw = types.SimpleNamespace(col=col, taskman=types.SimpleNamespace(
    run_in_background=lambda *a, **kw: None), addonManager=types.SimpleNamespace(
    getConfig=lambda key: {}, writeConfig=lambda key, config: None))
shelf.tooltip = lambda message, **kw: notices.append(message)
shelf.configured_priority_lower_is_more_important = lambda: True
shelf._DocumentBookshelfDialog._start_pdf_metadata_scan = lambda self: None
shelf._DocumentBookshelfDialog._start_book_summary_scan = lambda self, entries: None
reply = [7.25, True]
def prompt(self):
    prompts.append(self.priority)
    self._spin.setValue(reply[0])
    return int(reply[1])
PriorityDialog.exec = prompt

class Query:
    def __init__(self, parent, op, success):
        self.op, self.done = op, success
    def failure(self, callback):
        self.failed = callback
        return self
    def run_in_background(self):
        pending.append(self)
    def finish(self):
        try: result = self.op(shelf.mw.col)
        except Exception as error: self.failed(error)
        else: self.done(result)
aqt.operations.QueryOp = Query

class Mutation(Query):
    def __init__(self, parent, op):
        super().__init__(parent, op, None)
    def success(self, callback):
        self.done = callback
        return self

entries = [shelf._BookshelfEntry(title, card.id, kind, priority=value, note_id=card.nid,
    source_filename=str(index) + '.' + kind.lower())
    for index, (title, card, kind, value) in enumerate(zip(
        ['Alpha PDF', 'Beta PDF', 'Gamma EPUB'], cards, ['PDF', 'PDF', 'EPUB'], [10, 20, 30]))]
dialog = shelf._DocumentBookshelfDialog(addon_dir=root, entries=entries)
dialog.show()
app.processEvents()

class Menu:
    def __init__(self, parent):
        self.actions = []
        menus.append(self)
    def addAction(self, label):
        action = QAction(label, dialog)
        self.actions.append(action)
        return action
    def addSeparator(self): pass
    def exec(self, position): pass
shelf.QMenu = Menu
def items():
    return {dialog._list.item(i).data(Qt.ItemDataRole.UserRole).card_id: dialog._list.item(i)
            for i in range(dialog._list.count())}
def selected():
    return {e.card_id for e in dialog._selected_library_entries()}
def select(indices):
    dialog._list.clearSelection()
    for index in indices: items()[cards[index].id].setSelected(True)
def priority_action(index):
    item = items()[cards[index].id]
    dialog._show_context_menu(dialog._list.visualItemRect(item).center())
    return next(a for a in menus[-1].actions if a.text() == 'Set Priority…')
def delete_review():
    review = dialog.findChild(QDialog, 'bookshelfDeleteReview')
    assert review is not None and review.isVisible()
    return review, review.findChild(QPushButton, 'bookshelfConfirmDelete')
def review_text(review):
    return ' '.join(label.text() for label in review.findChildren(QLabel))
def stored():
    return priorities.get_all_priorities(root, 'Captured')
original = stored()
"""


def run_scenario(tmp_path, body):
    script = dedent(SETUP) + "\ntry:\n" + indent(dedent(body).strip(), "    ")
    script += "\nfinally:\n    dialog.reject()\n    col.close()\n"
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)], cwd=ROOT,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_bookshelf_delete_review_groups_every_live_attachment_by_book_before_deleting(tmp_path):
    run_scenario(tmp_path, """
        from dataclasses import replace
        from aqt.qt import QTreeWidget
        from incremento.backend.db import add_pdf_card_source
        from incremento.backend.knowledge_tree import save_knowledge_tree_rows

        def add_card(label, *, topic=False):
            note = col.new_note(col.models.by_name('Basic'))
            note['Front'] = label
            if topic: note.add_tag('topic')
            col.add_note(note, col.decks.id('Default'))
            return note.cards()[0]

        topic = add_card('<b>Triangle congruence</b>', topic=True)
        nested = add_card('Which side is equal?')
        shared = add_card('State the angle bisector theorem')
        suspended = add_card('Find the missing angle')
        col.sched.suspend_cards([suspended.id])
        for book, child, page in [(0, topic, 12), (0, shared, 27), (1, shared, 8),
                                  (1, suspended, 10), (0, cards[1], 18)]:
            add_pdf_card_source(root, 'Captured', cards[book].id, page, child.nid)
        save_knowledge_tree_rows(root, 'Captured', [
            dict(card_id=topic.id, parent_card_id=None, node_kind='topic'),
            dict(card_id=nested.id, parent_card_id=topic.id, node_kind='item'),
        ])
        dialog._entries = [replace(entry, kind='PDF') for entry in entries]
        dialog._refresh()
        select([0, 1, 2])
        originals = set(col.find_notes(''))
        target = items()[cards[0].id]
        dialog._show_context_menu(dialog._list.visualItemRect(target).center())
        next(a for a in menus[-1].actions if a.text() == 'Delete Selected').trigger()
        review, delete = delete_review()
        assert not delete.isEnabled() and len(pending) == 1
        review.accept()
        assert review.isVisible() and set(col.find_notes('')) == originals
        pending.pop().finish()
        app.processEvents()

        tree = review.findChild(QTreeWidget)
        assert [tree.topLevelItem(i).text(0) for i in range(3)] == ['Alpha PDF', 'Beta PDF', 'Gamma EPUB']
        alpha, beta, gamma = [tree.topLevelItem(i) for i in range(3)]
        assert [alpha.childCount(), beta.childCount(), gamma.childCount()] == [4, 2, 0]
        assert alpha.isExpanded() and not beta.isExpanded()
        tree.expandItem(beta)
        assert [alpha.child(i).text(0) for i in range(4)] == [
            'Triangle congruence', 'Which side is equal?', 'Beta PDF', 'State the angle bisector theorem',
        ]
        assert alpha.child(0).text(1) == 'Topic'
        assert alpha.child(1).text(2) == 'page 12'
        assert alpha.child(2).text(3) == 'Selected for deletion'
        assert [alpha.child(3).text(2), beta.child(0).text(2)] == ['page 27', 'page 8']
        assert alpha.child(3).text(3) == beta.child(0).text(3) == 'Shared'
        assert beta.child(1).text(0) == 'Find the missing angle'
        assert '5 attached cards' in review_text(review)
        assert 'Other attached cards stay in Anki' in review_text(review) and 'may stop working' in review_text(review)
        assert delete.isEnabled() and not pending and set(col.find_notes('')) == originals
        review.reject()
        assert not pending and not dialog._delete_check_in_progress and set(col.find_notes('')) == originals
    """)


@pytest.mark.parametrize("view", ["covers", "reasons"])
def test_bookshelf_right_click_sets_pdf_epub_and_multiple_priorities_and_keeps_selection_and_drafts(tmp_path, view):
    run_scenario(tmp_path, """
        dialog._view_combo.setCurrentIndex(dialog._view_combo.findData(VIEW))
        dialog._sort_combo.setCurrentIndex(dialog._sort_combo.findData('priority'))
        schedule = col.db.all('SELECT id, ivl, due FROM cards ORDER BY id')
        select([0])
        priority_action(2).trigger()  # Right-clicking another tile replaces the old selection.
        assert selected() == {cards[2].id} and prompts == [30]
        assert stored() == original
        pending.pop().finish()
        assert stored() == {**original, cards[2].id: 7.25}
        assert dialog._entries[2].priority == 7.25
        assert list(items())[0] == cards[2].id
        reply[:] = [100, True]
        priority_action(0).trigger()
        assert prompts[-1] == 10, prompts
        pending.pop().finish()
        assert list(items())[-1] == cards[0].id
        select([0, 1])
        key = ('pdf', entries[0].source_filename)
        dialog._book_drafts[key] = {'reason': 'Unsaved reason', 'source': '', 'list_ids': []}
        reply[:] = [0, True]
        priority_action(0).trigger()
        assert selected() == {cards[0].id, cards[1].id} and prompts[-1] == 50
        select([2])  # A pending save keeps the selection from when the menu opened.
        pending.pop().finish()
        assert stored() == {cards[0].id: 0, cards[1].id: 0, cards[2].id: 7.25}
        assert selected() == {cards[2].id}
        assert [e.priority for e in dialog._entries] == [0, 0, 7.25]
        assert dialog._book_drafts[key]['reason'] == 'Unsaved reason'
        assert col.db.all('SELECT id, ivl, due FROM cards ORDER BY id') == schedule
        dialog._book_drafts.clear()
    """.replace("VIEW", repr(view)))


@pytest.mark.parametrize("view", ["covers", "reasons"])
@pytest.mark.parametrize("index,priority", [(0, 0), (2, 100)], ids=["pdf-moves-up", "epub-moves-down"])
def test_bookshelf_priority_reorders_book_without_scrolling_after_batched_refresh(tmp_path, view, index, priority):
    run_scenario(tmp_path, """
        from dataclasses import replace
        dialog._entries = [replace(entry, priority=50) for entry in entries] + [
            shelf._BookshelfEntry(f'Book {i:03}', i, 'PDF', priority=i / 4)
            for i in range(1, 400)]
        dialog._view_combo.setCurrentIndex(dialog._view_combo.findData(VIEW))
        dialog._sort_combo.setCurrentIndex(dialog._sort_combo.findData('priority'))
        for _ in range(10): app.processEvents()
        target = items()[cards[INDEX].id]
        dialog._list.scrollToItem(target, shelf.QListView.ScrollHint.PositionAtCenter)
        select([INDEX])
        action = priority_action(INDEX)
        for _ in range(10): app.processEvents()
        scrollbar = dialog._list.verticalScrollBar()
        position = scrollbar.value()
        assert 0 < position < scrollbar.maximum()

        reply[:] = [PRIORITY, True]
        action.trigger()
        pending.pop().finish()
        for _ in range(10): app.processEvents()

        assert stored()[cards[INDEX].id] == PRIORITY
        order = list(items())
        assert order[0 if PRIORITY == 0 else -1] == cards[INDEX].id
        assert selected() == {cards[INDEX].id}
        assert scrollbar.value() == position, (position, scrollbar.value())
        moved = items()[cards[INDEX].id]
        assert not dialog._list.viewport().rect().intersects(dialog._list.visualItemRect(moved))
    """.replace("VIEW", repr(view)).replace("INDEX", str(index)).replace("PRIORITY", str(priority)))


def test_bookshelf_cancel_missing_card_and_failed_batch_preserve_stored_and_displayed_priorities(tmp_path):
    run_scenario(tmp_path, """
        select([0, 1])
        reply[:] = [80, False]
        priority_action(0).trigger()
        assert not pending and stored() == original
        reply[1] = True
        conn = priorities.get_connection(root, 'Captured')
        conn.execute('CREATE TRIGGER reject_priority BEFORE INSERT ON priorities WHEN NEW.card_id='
                     + str(cards[1].id) + " BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END")
        conn.commit()
        priority_action(0).trigger()
        pending.pop().finish()
        assert stored() == original
        assert [e.priority for e in dialog._entries] == [10, 20, 30]
        assert len(notices) == 1
        conn.execute('DROP TRIGGER reject_priority')
        conn.commit()
        priority_action(0).trigger()
        col.remove_notes([cards[1].nid])
        pending.pop().finish()
        assert stored() == original
        assert [e.priority for e in dialog._entries] == [10, 20, 30]
        assert len(notices) == 2
    """)


@pytest.mark.parametrize("change", ["profile", "collection", "closed"])
@pytest.mark.parametrize("phase", ["queued", "saved"])
def test_bookshelf_priority_drops_stale_workers_and_callbacks(tmp_path, change, phase):
    run_scenario(tmp_path, """
        select([0])
        priority_action(0).trigger()
        operation = pending.pop()
        if PHASE == 'saved': result = operation.op(col)
        if CHANGE == 'profile': paths.set_active_profile('Other')
        elif CHANGE == 'collection': shelf.mw.col = object()
        else: dialog.reject()
        if PHASE == 'saved': operation.done(result)
        else: operation.finish()
        assert stored() == ({**original, cards[0].id: 7.25} if PHASE == 'saved' else original)
        assert [e.priority for e in dialog._entries] == [10, 20, 30]
        assert notices == []
    """.replace("PHASE", repr(phase)).replace("CHANGE", repr(change)))


@pytest.mark.parametrize("outcome", ["delete", "cancel", "collection-changed", "attachment-changed", "cancel-loading", "inspection-failed"])
def test_bookshelf_filtered_batch_deletion_requires_current_confirmed_selection(tmp_path, outcome):
    run_scenario(tmp_path, """
        aqt.operations.CollectionOp = Mutation
        checked = []
        def attachments(addon_dir, profile, documents, *, col, **_kwargs):
            checked.append((profile, documents))
            if OUTCOME == 'inspection-failed': raise OSError('Synthetic read failure')
            result = {cid: [dict(card_id=101 + i, note_id=201 + i, card_label=f'Attached {i}',
                                 media_position=None, is_topic=False)]
                      for i, (cid, kind) in enumerate(documents)}
            if OUTCOME == 'attachment-changed' and len(checked) == 2:
                result[documents[0][0]].clear()
            return result
        shelf.inspect_document_attachments = attachments
        scans = []
        dialog._start_pdf_metadata_scan = lambda: scans.append(True)

        dialog._search.setText('PDF')
        dialog._filter_timer.stop()
        dialog._refresh()
        assert set(items()) == {cards[0].id, cards[1].id}
        select([0, 1])
        target = items()[cards[0].id]
        dialog._show_context_menu(dialog._list.visualItemRect(target).center())
        action = next((a for a in menus[-1].actions if a.text() == 'Delete Selected'), None)
        assert action is not None and action.isEnabled()
        action.trigger()
        dialog._list.clearSelection()
        review, delete = delete_review()
        assert len(pending) == 1 and not delete.isEnabled()
        if OUTCOME == 'cancel-loading': review.reject()
        pending.pop().finish()
        if OUTCOME == 'cancel-loading':
            assert not pending
        elif OUTCOME == 'inspection-failed':
            assert not delete.isEnabled() and 'could not check for attached cards' in review_text(review)
            review.accept()
            assert not pending and review.isVisible()
            review.reject()
        else:
            assert delete.isEnabled() and 'Delete 2 documents from Anki?' in review_text(review)
            assert '2 attached cards' in review_text(review)
            assert checked == [('Captured', ((cards[0].id, 'pdf'), (cards[1].id, 'pdf')))]
            assert len(col.find_notes('')) == 3 and not pending
            if OUTCOME == 'cancel':
                review.reject()
                assert not pending
            else:
                delete.click()
                assert len(pending) == 1
                if OUTCOME == 'collection-changed': shelf.mw.col = object()
                pending.pop().finish()
        if OUTCOME == 'delete':
            assert not items() and dialog._search.text() == 'PDF'
            assert col.find_notes('') == [cards[2].nid]
            col.undo()
        else:
            assert set(items()) == {cards[0].id, cards[1].id}
        assert set(col.find_notes('')) == {card.nid for card in cards}
        assert not scans and not dialog._delete_check_in_progress
    """.replace("OUTCOME", repr(outcome)))


@pytest.mark.parametrize("outcome", ["delete", "cancel", "replaced", "new-reference", "failed-note-delete", "failed-unlink"])
def test_bookshelf_deletes_only_confirmed_unshared_managed_pdf_sources(tmp_path, outcome):
    run_scenario(tmp_path, """
        from incremento.backend import pdf_manager
        from incremento.backend.db import add_pdf_card_source
        aqt.operations.CollectionOp = Mutation
        pdf_manager.ensure_pdf_note_type(col)
        model = col.models.by_name(pdf_manager.PDF_NOTE_TYPE)
        def add_pdf(title, filename):
            note = col.new_note(model)
            note['Title'], note['PDF_Filename'] = title, filename
            col.add_note(note, col.decks.id('Default'))
            return note

        pdf_root = paths.get_pdf_dir(root, 'Captured')
        pdf_root.mkdir(parents=True)
        source = pdf_root / 'exclusive.pdf'
        shared = pdf_root / 'shared.pdf'
        outside = Path(root) / 'outside.pdf'
        link = pdf_root / 'link.pdf'
        shared_alias = pdf_root / 'retained-alias.pdf'
        other_profile = paths.get_pdf_dir(root, 'Other') / source.name
        other_profile.parent.mkdir(parents=True)
        for file in (source, shared, outside, other_profile):
            file.write_bytes(b'%PDF-1.7\\nfixture')
        link.symlink_to(outside)
        shared_alias.symlink_to(shared)
        selected_notes = [add_pdf('Match one', 'exclusive.pdf'), add_pdf('Match copy', 'pdfs/exclusive.pdf'),
                          add_pdf('Match shared', 'shared.pdf'), add_pdf('Match unsafe', 'link.pdf')]
        add_pdf_card_source(root, 'Captured', selected_notes[0].cards()[0].id, 1, cards[0].nid)
        survivor = add_pdf('Other book', str(shared_alias))
        dialog._entries = shelf._load_bookshelf_entries(root, collection=col, profile='Captured')
        dialog._search.setText('Match')
        dialog._filter_timer.stop()
        dialog._refresh()
        for item in items().values(): item.setSelected(True)
        target = next(iter(items().values()))
        dialog._show_context_menu(dialog._list.visualItemRect(target).center())
        action = next((a for a in menus[-1].actions if a.text() == 'Delete documents and source PDFs…'), None)
        assert action is not None and action.isEnabled()
        action.trigger()
        review, delete = delete_review()
        assert len(pending) == 1 and not delete.isEnabled()
        pending.pop().finish()
        message = review_text(review)
        assert 'permanently delete 1 source PDF file' in message and 'Anki Undo' in message
        assert '1 attached card' in message and not delete.isDefault()
        assert delete.text() == 'Permanently delete 1 PDF file'
        assert all(file.exists() for file in (source, shared, outside, link))
        if OUTCOME == 'cancel':
            review.reject()
            assert not pending
        else:
            delete.click()
            assert len(pending) == 1
            if OUTCOME == 'replaced':
                replacement = pdf_root / 'replacement.pdf'
                replacement.write_bytes(b'%PDF-1.7\\nreplacement')
                replacement.replace(source)
            if OUTCOME == 'new-reference':
                add_pdf('Late reference', 'exclusive.pdf')
            if OUTCOME == 'failed-note-delete':
                def fail(_note_ids): raise RuntimeError('Synthetic deletion failure')
                col.remove_notes = fail
            if OUTCOME == 'failed-unlink':
                original_unlink = pdf_manager.os.unlink
                def fail_source(path, *args, **kwargs):
                    if Path(path).name == source.name: raise PermissionError('Synthetic deletion failure')
                    return original_unlink(path, *args, **kwargs)
                try:
                    pdf_manager.os.unlink = fail_source
                    pending.pop().finish()
                finally:
                    pdf_manager.os.unlink = original_unlink
            else:
                pending.pop().finish()
        remaining = set(col.find_notes(f'note:"{pdf_manager.PDF_NOTE_TYPE}"'))
        assert shared.read_bytes() == outside.read_bytes() == other_profile.read_bytes() == b'%PDF-1.7\\nfixture'
        assert link.is_symlink() and shared_alias.is_symlink()
        assert survivor.id in remaining and not dialog._delete_check_in_progress
        ids = {note.id for note in selected_notes}
        if OUTCOME == 'delete':
            assert remaining == {survivor.id} and not source.exists() and not items()
            col.undo()
            assert set(col.find_notes(f'note:"{pdf_manager.PDF_NOTE_TYPE}"')) == ids | {survivor.id}
            assert not source.exists()
        elif OUTCOME == 'failed-unlink':
            assert remaining == {survivor.id} and source.is_file() and not items()
            assert '1 approved PDF could not be deleted' in notices[-1]
            col.undo()
            assert set(col.find_notes(f'note:"{pdf_manager.PDF_NOTE_TYPE}"')) == ids | {survivor.id}
        else:
            assert ids <= remaining and source.is_file() and len(items()) == 4
    """.replace("OUTCOME", repr(outcome)))

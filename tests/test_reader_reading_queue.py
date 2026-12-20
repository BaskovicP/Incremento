import ast
import sys
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_queue_resolves_the_first_readable_book_after_missing_entries(tmp_path):
    from backend import paths, reading_queue

    path = paths.get_epub_dir(str(tmp_path), 'Reading') / 'book.epub'
    path.parent.mkdir(parents=True)
    path.touch()
    names = {2: 'Basic', 3: 'Incremento PDF', 4: 'Incremento EPUB', 5: 'Incremento EPUB'}

    class Note(dict):
        def note_type(self):
            return {'name': self['name']}

    outside = tmp_path / 'outside.epub'
    outside.touch()
    collection = SimpleNamespace(get_card=lambda cid: SimpleNamespace(nid=cid), get_note=lambda nid: Note(
        name=names[nid], PDF_Filename='missing.pdf', EPUB_Filename=str(outside) if nid == 5 else path.name))

    assert reading_queue.first_readable_book(str(tmp_path), 'Reading', collection, (1, 2, 3, 5, 4)) == (4, 'EPUB')


@pytest.mark.parametrize('outcome', ['opened', 'document-switched', 'profile-switched', 'queue-reordered', 'reader-error'])
def test_read_next_rotates_after_opening_only_if_the_request_is_current(monkeypatch, outcome):
    from backend.reading_queue import reading_queue_candidates, rotate_reading_queue, READING_QUEUES_KEY

    pending, opened, notices = [], [], []
    config = {READING_QUEUES_KEY: {'A': [1, 2, 3], 'B': [9]}, 'unrelated': 'keep'}

    class QueryOp:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
        def failure(self, _callback):
            return self
        def run_in_background(self):
            pending.append(self.kwargs)

    monkeypatch.setitem(sys.modules, 'aqt.operations', SimpleNamespace(QueryOp=QueryOp))
    profile, source = ['A'], [1]

    def open_epub(card_id, **kwargs):
        if outcome == 'reader-error':
            raise OSError('Synthetic reader error')
        opened.append((card_id, kwargs))

    root = Path(__file__).resolve().parents[1] / '__init__.py'
    tree = ast.parse(root.read_text())
    node = next(node for node in tree.body if getattr(node, 'name', '') == '_read_next_queued_book')
    col = object()
    def resolve_books(addon_dir, captured_profile, collection, candidates):
        assert addon_dir == '/unused' and collection is col and captured_profile == 'A' and candidates == (2, 3)
        return (2, 'EPUB')
    namespace = dict(mw=SimpleNamespace(col=col, addonManager=object()), _active_profile=lambda: profile[0], _ADDON_DIR='/unused',
        _load_addon_config=lambda *_: deepcopy(config), _save_addon_config=lambda *args: config.update(args[-1]),
        READING_QUEUES_KEY=READING_QUEUES_KEY, reading_queue_candidates=reading_queue_candidates,
        first_readable_book=resolve_books, rotate_reading_queue=rotate_reading_queue,
        _reading_queue_open_is_current=None, _open_epub_card=open_epub,
        _refresh_reading_queue_controls=lambda: None,
        showInfo=notices.append, tooltip=notices.append, _t=lambda key, **kwargs: key)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(root), 'exec'), namespace)

    read_next = namespace['_read_next_queued_book']
    read_next(1, is_current=lambda: source[0] == 1)
    read_next(1, is_current=lambda: source[0] == 1)
    assert len(pending) == 1 and opened == []
    result = pending[0]['op'](col)
    if outcome == 'document-switched':
        source[0] = 4
    elif outcome == 'profile-switched':
        profile[0] = 'B'
    elif outcome == 'queue-reordered':
        config[READING_QUEUES_KEY]['A'] = [1, 3, 2]
    before = deepcopy(config)
    pending[0]['success'](result)

    if outcome == 'opened':
        assert opened == [(2, {'reading_queue': True})]
        before[READING_QUEUES_KEY]['A'] = [3, 1, 2]
    else:
        assert opened == []
    assert config == before
    assert notices == {'queue-reordered': ['reader_bookshelf_queue_changed'],
                       'reader-error': ['root_document_open_failed']}.get(outcome, [])

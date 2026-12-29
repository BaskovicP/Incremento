"""Shared document edits, independent pane navigation, and stale-reader safety."""
import json
import sys
from types import SimpleNamespace

import pytest

from pdf_reader_state import PdfReaderState


@pytest.fixture
def reader(tmp_path, monkeypatch):
    import pdf_shared_reader as module
    from backend import pdf_highlights, reader_bookmarks
    profile = ['A']
    state = PdfReaderState('A', 7, 'book.pdf', page=4, max_page=12)
    scripts, changed = [], []
    service = SimpleNamespace(
        _ADDON_DIR=str(tmp_path), _active_profile=lambda: profile[0],
        load_highlights=pdf_highlights.load_highlights,
        add_highlight=pdf_highlights.add_highlight,
        update_highlight=pdf_highlights.update_highlight,
        remove_highlight=pdf_highlights.remove_highlight,
        list_reader_bookmarks=reader_bookmarks.list_reader_bookmarks,
        add_reader_bookmark=reader_bookmarks.add_reader_bookmark,
        delete_reader_bookmark=reader_bookmarks.delete_reader_bookmark,
        delete_pdf_card_source_for_highlight=lambda *a: None,
    )
    owner = SimpleNamespace(state=state, page=SimpleNamespace(runJavaScript=scripts.append), command=lambda *a: None)
    bridge = module.SharedPdfReader(owner, service=service,
                                  on_change=lambda kind: changed.append(kind))
    return SimpleNamespace(bridge=bridge, state=state, service=service,
                           scripts=scripts, profile=profile, changed=changed)


def send(reader, command, payload):
    return reader.bridge.handle(command + ':' + json.dumps(payload))


def test_side_controls_save_its_own_preference_and_reject_stale_readers(reader):
    saved = []
    reader.service.save_pdf_controls_collapsed = lambda value, **kw: saved.append((value, kw))
    send(reader, 'incremento_pdf_controls', {'cardId': 7, 'collapsed': False})
    assert saved == [(False, {'profile': 'A', 'reading_only': True})]
    for payload in ({'cardId': 8, 'collapsed': True}, {'collapsed': True},
                    {'cardId': 7, 'collapsed': 'false'}):
        send(reader, 'incremento_pdf_controls', payload)
    reader.profile[0] = 'B'
    send(reader, 'incremento_pdf_controls', {'cardId': 7, 'collapsed': True})
    assert len(saved) == 1


def test_side_footnote_size_uses_its_captured_profile_and_rejects_stale_or_missing_cards(reader):
    saved = []
    reader.service.save_pdf_link_preview_size = lambda value, **kw: saved.append((value, kw)) or True
    size = {'width': 760, 'height': 500}
    assert send(reader, 'incremento_pdf_link_preview_size', {'cardId': 7, 'size': size})
    assert saved == [(size, {'profile': 'A'})]
    for payload in ({'cardId': 8, 'size': size}, {'size': size}, {'cardId': True, 'size': size}):
        assert not send(reader, 'incremento_pdf_link_preview_size', payload)
    reader.profile[0] = 'B'
    assert not send(reader, 'incremento_pdf_link_preview_size', {'cardId': 7, 'size': size})
    assert len(saved) == 1


@pytest.mark.parametrize('main_open', [False, True])
def test_side_sync_refreshes_replaced_byte_sources_in_the_main_or_all_matching_panes(reader, main_open):
    callbacks, main, panes, pushed = [], [], [], []
    s = reader.service
    s._annotation_queue = SimpleNamespace(request=lambda *args, callback, **kw: callbacks.append(callback))
    s.current_pdf_card_id = lambda: 7 if main_open else None
    s._push_pdf_highlights = pushed.append
    s._reload_current_pdf_annotations = main.append
    s._refresh_reference_pdf_state = lambda *args, **kw: panes.append((args, kw))
    reader.bridge.owner._reader_path = '/unused/reader.pdf'
    reader.bridge.owner.reload_reader = lambda *_: pytest.fail('the shared refresh owns all matching panes')
    reader.bridge.sync_annotations(dirty=True)
    result = {'reader_path': '/unused/reader.pdf', 'reader_changed': True, 'appearance_changed': False}
    callbacks.pop()(result, None)
    assert main == ([result] if main_open else [])
    assert panes == ([] if main_open else [((7, 'highlights'), {'annotation_result': result})])
    assert pushed == [] and reader.scripts == []


@pytest.mark.parametrize('work', ['appearance', 'source', 'overlay'])
def test_side_sync_refreshes_source_and_highlights_together_for_each_affected_pane(reader, work):
    callbacks, main, side, pushed = [], [], [], []
    s = reader.service
    s._annotation_queue = SimpleNamespace(request=lambda *args, callback, **kw: callbacks.append(callback))
    s.current_pdf_card_id = lambda: 7
    s._push_pdf_highlights = pushed.append
    s._reload_current_pdf_annotations = main.append
    reader.bridge.owner._reader_path = '/unused/reader.pdf'
    reader.bridge.owner.reload_reader = lambda result, **options: side.append((result, options))
    reader.bridge.sync_annotations(dirty=True)
    result = {'reader_path': '/unused/new.pdf' if work == 'source' else '/unused/reader.pdf',
              'reader_changed': False, 'appearance_changed': work == 'appearance'}
    callbacks.pop()(result, None)

    assert main == ([result] if work == 'appearance' else [])
    assert pushed == ([] if work == 'appearance' else [7])
    assert side == ([] if work == 'overlay' else [(result, {'refresh': True})])
    assert reader.scripts == (['window.incrementoReceivePdfHighlights?.([]);'] if work == 'overlay' else [])


def test_side_highlight_add_edit_delete_uses_the_original_documents_storage(reader):
    highlight = {'id': 'shared', 'page': 4, 'text': 'A passage', 'color': 'yellow',
                 'rects': [{'x': 10, 'y': 20, 'w': 30, 'h': 12}]}
    send(reader, 'incremento_pdf_hl_add', {'cardId': 7, 'highlight': highlight})
    saved = reader.service.load_highlights(reader.service._ADDON_DIR, 'A', 7)
    assert len(saved) == 1 and saved[0]['text'] == 'A passage'
    highlight['color'] = 'green'
    send(reader, 'incremento_pdf_hl_update', {'cardId': 7, 'highlight': highlight})
    assert reader.service.load_highlights(reader.service._ADDON_DIR, 'A', 7)[0]['color'] == 'green'
    send(reader, 'incremento_pdf_hl_del', {'cardId': 7, 'id': 'shared'})
    assert reader.service.load_highlights(reader.service._ADDON_DIR, 'A', 7) == []
    assert reader.changed == ['highlights', 'highlights', 'highlights']


@pytest.mark.parametrize('invalid', ['other-card', 'locked-page', 'closed', 'profile-switch'])
def test_side_reader_rejects_invalid_edits_without_writing(reader, invalid):
    card_id, page = 7, 4
    if invalid == 'other-card':
        card_id = 8
    if invalid == 'locked-page':
        page = 13
    if invalid == 'closed':
        reader.state.close()
    if invalid == 'profile-switch':
        reader.profile[0] = 'B'
    send(reader, 'incremento_pdf_hl_add', {'cardId': card_id, 'highlight': {
        'id': 'bad', 'page': page, 'text': 'Bad', 'rects': [{'x': 0, 'y': 0, 'w': 1, 'h': 1}]}})
    assert reader.service.load_highlights(reader.service._ADDON_DIR, 'A', 7) == []
    assert reader.changed == []


def test_side_navigation_keeps_independent_position_and_respects_the_limit(reader):
    reader.bridge.handle('incremento_pdf_nav:7:9')
    send(reader, 'incremento_pdf_scroll', {'cardId': 7, 'scrollRatio': .6})
    assert (reader.state.page, reader.state.scroll_ratio) == (9, .6)
    reader.bridge.handle('incremento_pdf_nav:7:13')
    reader.bridge.handle('incremento_pdf_nav:8:2')
    assert (reader.state.page, reader.state.scroll_ratio) == (9, .6)
    assert reader.changed == []
    from backend.pdf_manager import get_pdf_side_position
    assert get_pdf_side_position(reader.service._ADDON_DIR, 'A', 7, 'book.pdf') is None


def test_workspace_side_progress_rejects_stale_scroll_and_transient_find_jumps(reader):
    from backend.pdf_manager import get_pdf_side_position

    reader.bridge.owner.remember_reading_position = True
    assert reader.bridge.handle('incremento_pdf_nav:7:9')
    assert send(reader, 'incremento_pdf_scroll', {'cardId': 7, 'page': 9, 'scrollRatio': .6})
    assert not send(reader, 'incremento_pdf_scroll', {'cardId': 7, 'page': 4, 'scrollRatio': .3})
    assert reader.bridge.handle('incremento_pdf_nav:7:11:find')
    assert send(reader, 'incremento_pdf_scroll', {'cardId': 7, 'page': 11, 'scrollRatio': .8})
    reader.profile[0] = 'B'
    assert not reader.bridge.handle('incremento_pdf_nav:7:12')

    addon_dir = reader.service._ADDON_DIR
    assert get_pdf_side_position(addon_dir, 'A', 7, 'book.pdf') == (9, .6)
    assert get_pdf_side_position(addon_dir, 'B', 7, 'book.pdf') is None
    assert get_pdf_side_position(addon_dir, 'A', 7, 'replacement.pdf') is None


def test_side_bookmarks_are_shared_with_the_main_reader_and_other_profiles_are_untouched(reader):
    send(reader, 'incremento_pdf_bookmark_add', {'cardId': 7, 'page': 4})
    saved = reader.service.list_reader_bookmarks(reader.service._ADDON_DIR, 'A', 7, 'pdf')
    assert len(saved) == 1 and saved[0]['location']['page'] == 4
    assert reader.service.list_reader_bookmarks(reader.service._ADDON_DIR, 'B', 7, 'pdf') == []
    send(reader, 'incremento_pdf_bookmark_delete', {'cardId': 7, 'id': saved[0]['id']})
    assert reader.service.list_reader_bookmarks(reader.service._ADDON_DIR, 'A', 7, 'pdf') == []
    assert reader.changed == ['bookmarks', 'bookmarks']


def test_review_and_unknown_commands_are_not_forwarded_to_the_primary_reader(reader):
    assert reader.bridge.handle('incremento_pdf_finished:7') is False
    assert reader.bridge.handle('incremento_pdf_review_all:7:4') is False
    assert reader.bridge.handle('javascript:alert(1)') is False
    assert reader.changed == []


def test_editing_a_side_highlight_note_updates_the_shared_note(reader):
    highlight = {'id': 'note', 'page': 4, 'text': 'Passage', 'rects': [{'x': 1, 'y': 1, 'w': 5, 'h': 2}]}
    send(reader, 'incremento_pdf_hl_add', {'cardId': 7, 'highlight': highlight})
    from backend.pdf_highlights import update_highlight_note
    reader.service.update_highlight_note = update_highlight_note
    reader.service.t = lambda key: key
    pending = []
    reader.service.HighlightNoteDialog = SimpleNamespace(show_for_annotation=lambda *a, **kw: pending.append(kw))
    send(reader, 'incremento_pdf_hl_note', {'id': 'note'})
    assert not reader.service.load_highlights(reader.service._ADDON_DIR, 'A', 7)[0].get('note')
    reader.state.page = 8
    assert pending[0]['is_current']()
    pending[0]['save'](SimpleNamespace(note_text=lambda: 'Shared note', note_html=lambda: '<b>Shared note</b>'))
    assert reader.service.load_highlights(reader.service._ADDON_DIR, 'A', 7)[0]['note'] == 'Shared note'
    assert reader.service.load_highlights(reader.service._ADDON_DIR, 'A', 7)[0]['note_html'] == '<b>Shared note</b>'


def test_profile_switch_during_note_dialog_cannot_save_the_old_note(reader):
    highlight = {'id': 'note', 'page': 4, 'text': 'Passage', 'rects': [{'x': 1, 'y': 1, 'w': 5, 'h': 2}]}
    send(reader, 'incremento_pdf_hl_add', {'cardId': 7, 'highlight': highlight})
    reader.service.t = lambda key: key
    pending = []
    reader.service.HighlightNoteDialog = SimpleNamespace(show_for_annotation=lambda *a, **kw: pending.append(kw))
    send(reader, 'incremento_pdf_hl_note', {'id': 'note'})
    reader.profile[0] = 'B'
    assert not pending[0]['is_current']()
    assert not reader.service.load_highlights(reader.service._ADDON_DIR, 'A', 7)[0].get('note')


def test_explicit_read_marker_is_shared_without_moving_the_pane(reader):
    from backend.pdf_manager import set_read_page, get_read_page
    reader.service.set_read_page = set_read_page
    send(reader, 'incremento_pdf_mark_read', {'cardId': 7, 'readPage': 6, 'anchor': None})
    assert get_read_page(reader.service._ADDON_DIR, 'A', 7) == 6
    assert reader.state.page == 4
    assert reader.changed == ['reading']


def test_manual_navigation_retires_a_pending_side_search(reader, monkeypatch):
    import sys
    pending = []
    class Query:
        def __init__(self, **kwargs): self.options = kwargs
        def failure(self, callback): return self
        def run_in_background(self): pending.append(self)
    monkeypatch.setitem(sys.modules, 'aqt.operations', SimpleNamespace(QueryOp=Query))
    send(reader, 'incremento_pdf_find', {'query': 'passage'})
    assert len(reader.scripts) == 1 and '"pending": true' in reader.scripts[0]
    reader.bridge.handle('incremento_pdf_nav:7:9')
    pending[0].options['success']([{'page': 2, 'snippet': 'passage'}])
    assert len(reader.scripts) == 1
    assert reader.state.page == 9


def test_full_side_search_keeps_all_results_when_a_hit_is_chosen(reader, monkeypatch):
    import sys
    dialogs = []
    class Dialog:
        def __init__(self, owner, **options):
            self.options = options
            self._search_all_btn = SimpleNamespace(hide=lambda: None)
            dialogs.append(self)
        def show(self): pass
    monkeypatch.setitem(sys.modules, 'current_document_search_dialog', SimpleNamespace(_CurrentDocumentSearchDialog=Dialog))
    reader.bridge.owner.windowTitle = lambda: 'Side book'
    def search(card_id, query, *, profile, cancel, max_page):
        assert (card_id, profile, max_page) == (7, 'A', 12)
        return [{'page': 2, 'occurrence': 0}, {'page': 5, 'occurrence': 0}]
    reader.service.current_card_pdf_search_hits = search
    retired = []
    reader.bridge.owner._search_dialog = SimpleNamespace(
        close=lambda: retired.append('close'), deleteLater=lambda: retired.append('delete'))
    previous_generation = reader.bridge.search_generation
    reader.bridge.search_dialog()
    assert retired == ['close', 'delete']
    assert reader.bridge.search_generation > previous_generation
    options = dialogs[0].options
    hits = options['search_hits_fn']('word')
    dialogs[0]._hits = hits
    options['open_hit_fn'](hits[1], 1, 'word')
    assert reader.bridge.search['hits'] == hits
    assert reader.bridge.search['activeIndex'] == 1
    send(reader, 'incremento_pdf_find_nav', {'direction': -1})
    assert reader.bridge.search['activeIndex'] == 0
    payload = json.loads(reader.scripts[-1].split('?.(', 1)[1][:-2])
    assert payload['jump'] is True
    assert payload['hits'][payload['activeIndex']]['page'] == 2


def test_side_reader_retains_its_own_printed_labels_for_citations(reader):
    reader.service.configured_pdf_citation_page_numbering = lambda: 'both'
    reader.service.t = lambda key, **kw: f"{kw['label']} (PDF {kw['page']})"
    assert send(reader, 'incremento_pdf_page_labels', {'cardId': 7, 'filename': 'book.pdf', 'labels': ['iv', 'v']})
    assert reader.bridge.citation_page(2) == 'v (PDF 2)'
    assert reader.bridge.citation_page(3) == '3'
    send(reader, 'incremento_pdf_page_labels', {'cardId': 7, 'filename': 'other.pdf', 'labels': ['wrong']})
    assert reader.bridge.citation_page(1) == 'iv (PDF 1)'
    send(reader, 'incremento_pdf_page_labels', {'cardId': 7, 'filename': 'book.pdf', 'labels': None})
    assert reader.bridge.citation_page(1) == '1'


@pytest.mark.parametrize('command,payload,expected', [
    ('incremento_pdf_zoom', '7:2.5', 2.5), ('incremento_pdf_zoom', '8:2.5', 1),
    ('incremento_pdf_zoom', '7:9', 1), ('incremento_pdf_zoom', '7:nan', 1),
])
def test_side_zoom_is_local_and_rejects_invalid_or_other_document_commands(reader, command, payload, expected):
    reader.bridge.handle(command + ':' + payload)
    assert reader.state.zoom == expected
    assert reader.changed == []


def test_side_appearance_and_exact_read_anchor_are_saved_for_its_document(reader):
    from backend.pdf_manager import set_pdf_appearance_mode, get_pdf_appearance_mode, set_read_page, get_read_anchor
    reader.service.set_pdf_appearance_mode = set_pdf_appearance_mode
    reader.service.set_read_page = set_read_page
    assert send(reader, 'incremento_pdf_appearance', {'cardId': 7, 'mode': 'night'})
    assert get_pdf_appearance_mode(reader.service._ADDON_DIR, 'A', 7) == 'night'
    assert get_pdf_appearance_mode(reader.service._ADDON_DIR, 'A', 8) is None
    anchor = {'page': 4, 'x': 20, 'y': 30, 'w': 40, 'h': 10, 'text': 'exact row'}
    assert send(reader, 'incremento_pdf_mark_read', {'cardId': 7, 'readPage': 4, 'anchor': anchor})
    assert get_read_anchor(reader.service._ADDON_DIR, 'A', 7) == anchor
    assert reader.state.page == 4


def test_side_custom_color_reply_is_scoped_to_the_live_reader(reader, monkeypatch):
    import sys
    def choose(*args, **kwargs):
        assert kwargs['profile'] == 'A'
        return '#123456'
    monkeypatch.setitem(sys.modules, 'highlight_color_dialog', SimpleNamespace(choose_highlight_color=choose,
        refresh_reader_default_highlight_color=lambda *args: pytest.fail('An annotation edit cannot change the default')))
    send(reader, 'incremento_pdf_hl_color', {'cardId': 7, 'currentColor': 'yellow'})
    assert reader.scripts == ['window.incrementoPickPdfHighlightColor?.("#123456");']
    def stale(*args, **kwargs):
        reader.profile[0] = 'B'
        return '#abcdef'
    monkeypatch.setitem(sys.modules, 'highlight_color_dialog', SimpleNamespace(choose_highlight_color=stale,
        refresh_reader_default_highlight_color=lambda *args: pytest.fail('A stale edit cannot change the default')))
    send(reader, 'incremento_pdf_hl_color', {'cardId': 7, 'currentColor': 'yellow'})
    assert len(reader.scripts) == 1


@pytest.mark.parametrize('outcome', ['saved', 'cancelled', 'profile-switched', 'page-changed'])
def test_side_default_color_picker_saves_only_for_the_current_profile_and_document(reader, monkeypatch, outcome):
    import config_service
    stored, refreshed = {}, []
    manager = SimpleNamespace(getConfig=lambda _key: dict(stored),
        writeConfig=lambda _key, config: stored.update(config))
    reader.service.mw = SimpleNamespace(addonManager=manager)
    reader.service._ADDON_PKG = 'incremento'
    reader.service.save_reader_default_highlight_color = config_service.save_reader_default_highlight_color
    def choose(*_args, **kwargs):
        assert kwargs['default_color'] is True
        if outcome == 'profile-switched':
            reader.profile[0] = 'B'
        if outcome == 'page-changed':
            reader.state.page = 5
        return None if outcome == 'cancelled' else 'green'
    monkeypatch.setitem(sys.modules, 'highlight_color_dialog', SimpleNamespace(
        choose_highlight_color=choose, refresh_reader_default_highlight_color=lambda *args: refreshed.append(args)))
    send(reader, 'incremento_pdf_hl_color', {'cardId': 7, 'currentColor': 'yellow', 'defaultColor': True})
    assert config_service.configured_reader_default_highlight_color(stored, 'A') == ('green' if outcome == 'saved' else 'yellow')
    assert refreshed == ([('A', 'green')] if outcome == 'saved' else [])
    assert reader.changed == [], 'The preference must not create or recolor document annotations'


def test_side_contents_can_jump_and_save_an_exact_place_but_rejects_stale_callbacks(reader, monkeypatch):
    import sys
    popups = []
    class Popup:
        def __init__(self, owner, **options):
            self.options = options
            popups.append(self)
        def show_at(self, view): pass
    monkeypatch.setitem(sys.modules, 'reader_contents_popup', SimpleNamespace(ReaderContentsPopup=Popup))
    reader.bridge.owner.view = object()
    send(reader, 'incremento_pdf_contents', {'cardId': 7, 'token': 3, 'totalPages': 20,
        'location': {'page': 4, 'scrollRatio': .6},
        'entries': [{'id': 0, 'title': 'Chapter', 'depth': 0, 'page': 2},
                    {'id': 1, 'title': 'Locked', 'depth': 0, 'page': 18}]})
    options = popups[0].options
    assert [row['page'] for row in options['entries']] == [2]
    options['save_place']('Named spot')
    saved = reader.service.list_reader_bookmarks(reader.service._ADDON_DIR, 'A', 7, 'pdf')
    assert saved[0]['label'] == 'Named spot' and saved[0]['location']['scroll_ratio'] == .6
    options['open_entry'](options['entries'][0])
    assert 'incrementoPdfContentsJump?.(' in reader.scripts[-1]
    reader.state.close()
    options['save_place']('Stale')
    options['open_entry'](options['entries'][0])
    assert len(reader.scripts) == 1
    assert reader.service.list_reader_bookmarks(reader.service._ADDON_DIR, 'A', 7, 'pdf')[0]['label'] == 'Named spot'


@pytest.mark.parametrize('retire', ['close', 'profile'])
def test_late_inline_search_does_not_touch_a_retired_reader(reader, monkeypatch, retire):
    import sys
    pending = []
    class Query:
        def __init__(self, **kwargs): self.options = kwargs
        def failure(self, callback): return self
        def run_in_background(self): pending.append(self)
    monkeypatch.setitem(sys.modules, 'aqt.operations', SimpleNamespace(QueryOp=Query))
    reader.bridge.find('word')
    if retire == 'close':
        reader.state.close()
    else:
        reader.profile[0] = 'B'
    pending[0].options['success']([{'page': 2, 'snippet': 'word'}])
    assert len(reader.scripts) == 1 and '"pending": true' in reader.scripts[0]

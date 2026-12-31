"""Exercise real workspace callbacks with only Qt and Anki boundaries replaced."""
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

import pytest


@pytest.fixture
def workspace(monkeypatch):
    class Dock:
        def __init__(self, *args):
            self.floating = True
        def setFloating(self, value):
            self.floating = value
        def isFloating(self):
            return self.floating
        def show(self):
            pass
        def close(self):
            self.closeEvent(None)
        def closeEvent(self, event):
            pass
    class Page:
        def __init__(self, *args):
            pass
    pending = []
    class Query:
        def __init__(self, **kwargs):
            self.options = kwargs
        def failure(self, callback):
            self.failed = callback
            return self
        def run_in_background(self):
            pending.append(self)
    qt = ModuleType("aqt.qt")
    qt.QApplication = SimpleNamespace(focusWidget=lambda: None)
    qt.QDockWidget = Dock
    qt.QSignalBlocker = object
    qt.Qt = SimpleNamespace(Orientation=SimpleNamespace(Horizontal="horizontal"))
    qt.QUrl = object
    mw = SimpleNamespace(splitDockWidget=lambda *args: None)
    aqt = ModuleType("aqt")
    aqt.mw = mw
    core = ModuleType("PyQt6.QtWebEngineCore")
    core.QWebEnginePage = Page
    core.QWebEngineProfile = object
    core.QWebEngineSettings = object
    widget = ModuleType("PyQt6.QtWebEngineWidgets")
    widget.QWebEngineView = object
    profile = ["A"]
    with monkeypatch.context() as patch:
        for key, module in {
            "aqt": aqt, "aqt.qt": qt, "aqt.operations": SimpleNamespace(QueryOp=Query),
            "aqt.utils": SimpleNamespace(tooltip=lambda text: None),
            "PyQt6.QtWebEngineCore": core, "PyQt6.QtWebEngineWidgets": widget,
        }.items():
            patch.setitem(sys.modules, key, module)
        path = Path(__file__).resolve().parents[1] / "frontend/pdf_reference_workspace.py"
        spec = importlib.util.spec_from_file_location("_reference_workspace_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    monkeypatch.setattr(module, "get_active_profile", lambda: profile[0])
    return SimpleNamespace(module=module, profile=profile, pending=pending)


def test_nonce_and_profile_bind_the_reference_bridge_and_forbid_stale_close_messages(workspace):
    from pdf_reader_state import PdfReaderState
    module = workspace.module
    state = PdfReaderState("A", 7, "book.pdf", page=2, max_page=10)
    calls = []
    page = module._ReferencePage(None, None, None, state, lambda *args: calls.append(args))
    message = json.dumps({"action": "pin", "page": 3})
    page.javaScriptConsoleMessage(None, "__incremento_reference__:wrong:" + message, 0, "")
    assert not calls
    page.javaScriptConsoleMessage(None, "__incremento_reference__:" + state.nonce + ":" + message, 0, "")
    assert state.page == 3
    assert calls[0][0] == "pin"
    workspace.profile[0] = "B"
    page.javaScriptConsoleMessage(None, "__incremento_reference__:" + state.nonce + ":" + message, 0, "")
    assert len(calls) == 1
    state.close()
    page.javaScriptConsoleMessage(None, "__incremento_reference__:" + state.nonce + ":" + message, 0, "")
    assert len(calls) == 1


def test_pin_keeps_the_same_view_position_and_retires_previous_pinned_reader(workspace):
    from pdf_reader_state import PdfReaderState
    module = workspace.module
    def window(page):
        reader = module.ReferenceWindow.__new__(module.ReferenceWindow)
        reader.state = PdfReaderState("A", 7, "book.pdf", page=page, scroll_ratio=.5)
        reader.owner = None
        reader.view = SimpleNamespace(stop=lambda: None)
        reader.page = SimpleNamespace(deleteLater=lambda: None)
        reader.floating = True
        module._windows.append(reader)
        return reader
    old, new = window(2), window(40)
    old.floating = False
    original_view = new.view
    new.pin()
    assert old.state.closed
    assert not new.isFloating()
    assert new.view is original_view
    assert (new.state.page, new.state.scroll_ratio) == (40, .5)
    module.reset_for_profile_switch()
    assert new.state.closed
    assert module._windows == []


def test_profile_close_retires_pending_reference_load_before_ui_creation(workspace, monkeypatch):
    module = workspace.module
    opened = []
    monkeypatch.setattr(module, "ReferenceWindow", lambda *a, **kw: opened.append(kw))
    module.open_reference(7)
    pending = workspace.pending[0]
    module.reset_for_profile_switch()
    pending.options["success"](({"card_id": 7}, 10, 1, 0))
    assert opened == []


@pytest.mark.parametrize(
    "saved_page, requested_page, maximum, expected",
    [
        pytest.param(17, None, None, (17, .65), id="resume-saved-position"),
        pytest.param(None, None, None, (1, 0), id="unread-pdf"),
        pytest.param(17, 3, None, (3, .2), id="explicit-link"),
        pytest.param(17, None, 10, (10, 0), id="saved-page-beyond-reading-limit"),
    ],
)
def test_open_pdf_window_restores_the_document_position(
    workspace, monkeypatch, tmp_path, saved_page, requested_page, maximum, expected,
):
    from backend.pdf_manager import get_page, get_scroll_ratio, set_page, set_scroll_ratio

    module = workspace.module
    addon_dir = str(tmp_path)
    root = tmp_path / "user_files" / "A" / "pdfs"
    root.mkdir(parents=True)
    (root / "book.pdf").write_bytes(b"%PDF-synthetic")
    if saved_page is not None:
        set_page(addon_dir, "A", 7, saved_page)
        set_scroll_ratio(addon_dir, "A", 7, .65)
    collection = SimpleNamespace(
        get_card=lambda cid: SimpleNamespace(nid=4),
        get_note=lambda nid: {"PDF_Filename": "book.pdf", "Title": "Synthetic book"},
    )
    module.mw.col = collection
    monkeypatch.setattr(module, "_ADDON_DIR", addon_dir)
    if maximum is not None:
        monkeypatch.setattr(module, "get_pdf_daily_limit_status", lambda *args, **kwargs: {
            "enabled": True, "enforcement_mode": "hard_stop", "allowed_max_page": maximum,
        })
    opened = []

    def create_window(snapshot, **options):
        opened.append((options["page"], options["scroll_ratio"]))
        return SimpleNamespace(show=lambda: None)

    monkeypatch.setattr(module, "ReferenceWindow", create_window)

    if requested_page is None:
        module.open_reference(7, new_window=True)
    else:
        module.open_reference(7, requested_page, scroll_ratio=.2, new_window=True)
    pending = workspace.pending[0]
    pending.options["success"](pending.options["op"](collection))

    assert opened == [expected]
    assert get_page(addon_dir, "A", 7) == (saved_page or 1)
    assert get_scroll_ratio(addon_dir, "A", 7) == (.65 if saved_page else 0)


def test_side_controls_choice_is_saved_immediately_before_the_pane_can_close(workspace):
    from pdf_reader_state import PdfReaderState
    module, received = workspace.module, []
    window = module.ReferenceWindow.__new__(module.ReferenceWindow)
    window.state = PdfReaderState('A', 7, 'book.pdf', page=3)
    window.reader = SimpleNamespace(handle=received.append)
    message = 'incremento_pdf_controls:{"cardId":7,"collapsed":false}'
    window.command('reader', {'command': message})
    assert received == [message]
    assert workspace.pending == []


def test_preview_request_does_not_cancel_a_pending_pinned_reader(workspace, monkeypatch):
    module = workspace.module
    opened = []
    class Window:
        def __init__(self, snapshot, **options):
            self.beside = options['beside']
            opened.append(snapshot['card_id'])
        def isFloating(self): return not self.beside
        def show(self): pass
    monkeypatch.setattr(module, 'ReferenceWindow', Window)
    module.open_reference(7, beside=True)
    module.open_reference(8, beside=False)
    for pending, cid in zip(workspace.pending, [7, 8]):
        pending.options['success'](({'card_id': cid}, 10, 1, 0))
    assert opened == [7, 8]


def test_source_reveal_reuses_matching_open_pdf_and_rejects_stale_profile(workspace):
    module, calls = workspace.module, []
    view = SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=lambda script, callback: (calls.append(script), callback(True))), setFocus=lambda: None)
    dock = SimpleNamespace(_view=view, _reader_location={'profile': 'A'},
        show=lambda: None, isVisible=lambda: True)
    service = SimpleNamespace(_pdf_dock=dock, _current_pdf_card_id=7, _current_pdf_filename='book.pdf')
    snapshot = {'card_id': 7, 'filename': 'book.pdf', 'path': '/unused/book.pdf'}
    assert module._reveal_open_source(snapshot, 'A', 3, .4, .2, 'Exact passage', service=service)
    payload = json.loads(calls[0].split('?.(')[1].removesuffix(');'))
    assert payload == dict(cardId=7, page=3, scrollRatio=.4, pageY=.2, excerpt='Exact passage')
    assert not module._reveal_open_source(snapshot, 'B', 3, .4, .2, 'Exact passage', service=service)
    assert len(calls) == 1


@pytest.mark.parametrize('same_document', [False, True], ids=['another-pdf-open', 'viewer-not-ready'])
@pytest.mark.parametrize('focused', [False, True], ids=['dock', 'focus-window'])
def test_show_source_loads_existing_left_pdf_instead_of_creating_a_window(workspace, same_document, focused):
    module, callbacks, loaded = workspace.module, [], []
    page = SimpleNamespace(runJavaScript=lambda script, callback: callbacks.append(callback))
    view = SimpleNamespace(page=lambda: page, setFocus=lambda: None)
    dock = SimpleNamespace(_view=view, _reader_location={'profile': 'A', 'zoom': 1.5},
        show=lambda: None, isVisible=lambda: not focused)
    service = SimpleNamespace(_pdf_dock=dock, _current_pdf_card_id=7 if same_document else 99,
        _current_pdf_filename='book.pdf' if same_document else 'other.pdf',
        _pdf_reader_is_visible=lambda: True,
        show_pdf_in_dock=lambda *args, **kwargs: loaded.append((args, kwargs)))
    snapshot = {'card_id': 7, 'filename': 'book.pdf', 'path': '/unused/book.pdf'}
    assert module._reveal_open_source(snapshot, 'A', 3, .4, .2, 'Exact passage', service=service)
    if same_document:
        assert not loaded
        callbacks.pop()(False)
    assert len(loaded) == 1
    args, options = loaded[0]
    assert args == (7, 'book.pdf', 3, 1.5)
    assert options['jump_excerpt'] == 'Exact passage'
    assert options['scroll_ratio_override'] == .4 and options['page_y_override'] == .2
    assert not options['offer_due_review_prompt']
    assert service._pdf_dock is dock and not module._windows and not workspace.pending


@pytest.mark.parametrize('retire', ['profile', 'document', 'origin', 'close'])
def test_unready_pdf_source_callback_cannot_replace_a_newer_or_closed_reader(workspace, retire):
    module, callbacks, loaded, alive, visible = workspace.module, [], [], [True], [True]
    view = SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=lambda script, callback: callbacks.append(callback)), setFocus=lambda: None)
    dock = SimpleNamespace(_view=view, _reader_location={'profile': 'A'},
        show=lambda: None, isVisible=lambda: visible[0])
    service = SimpleNamespace(_pdf_dock=dock, _current_pdf_card_id=7, _current_pdf_filename='book.pdf',
        show_pdf_in_dock=lambda *args, **kwargs: loaded.append(args))
    snapshot = {'card_id': 7, 'filename': 'book.pdf', 'path': '/unused/book.pdf'}
    assert module._reveal_open_source(snapshot, 'A', 3, .4, .2, 'Exact passage',
        service=service, is_current=lambda: alive[0])
    if retire == 'profile':
        workspace.profile[0] = 'B'
    elif retire == 'document':
        service._current_pdf_card_id = 99
    elif retire == 'close':
        visible[0] = False
    else:
        alive[0] = False
    callbacks.pop()(False)
    assert not loaded and not module._windows and not workspace.pending


def test_unready_matching_side_pdf_reloads_inside_the_same_window(workspace):
    from pdf_reader_state import PdfReaderState
    module, callbacks, loaded = workspace.module, [], []
    state = PdfReaderState('A', 7, 'book.pdf', page=1)
    window = SimpleNamespace(state=state, _source_path='/unused/book.pdf', isVisible=lambda: True,
        page=SimpleNamespace(runJavaScript=lambda script, callback: callbacks.append(callback)),
        view=SimpleNamespace(setFocus=lambda: None),
        reload_reader=lambda result, **kwargs: loaded.append((result, kwargs)))
    module._windows.append(window)
    service = SimpleNamespace(_pdf_dock=None, _initial_pdf_annotation_result=lambda *args: {'reader_path': args[-1]})
    snapshot = {'card_id': 7, 'filename': 'book.pdf', 'path': '/unused/book.pdf'}
    assert module._reveal_open_source(snapshot, 'A', 3, .4, .2, 'Exact passage', service=service, maximum=8)
    callbacks.pop()(None)
    assert module._windows == [window] and not workspace.pending
    assert (state.page, state.scroll_ratio, state.max_page) == (3, .4, 8)
    assert loaded == [({'reader_path': '/unused/book.pdf'}, {'excerpt': 'Exact passage', 'page_y': .2})]


def test_source_request_reuses_main_reader_before_considering_another_window(workspace, monkeypatch):
    module, opened = workspace.module, []
    dock = SimpleNamespace(_reader_location={'profile': 'A'}, isVisible=lambda: True,
        _view=SimpleNamespace(setFocus=lambda: None))
    service = SimpleNamespace(_pdf_dock=dock, _current_pdf_card_id=99, _current_pdf_filename='other.pdf',
        show_pdf_in_dock=lambda *args, **kwargs: opened.append(args))
    reveal = module._reveal_open_source
    monkeypatch.setattr(module, '_reveal_open_source', lambda *args, **kwargs: reveal(*args, service=service, **kwargs))
    monkeypatch.setattr(module, 'ReferenceWindow', lambda *args, **kwargs: pytest.fail('Must reuse the left pane'))
    module.open_reference(7, 3, excerpt='Exact passage', reuse_source=True, beside=True)
    workspace.pending.pop().options['success'](({'card_id': 7, 'filename': 'book.pdf'}, 10, 3, 0))
    assert opened == [(7, 'book.pdf', 3, 1)]
    assert not module._windows


def test_source_preview_drops_result_after_the_collection_changes(workspace, monkeypatch):
    module, opened = workspace.module, []
    module.mw.col = object()
    monkeypatch.setattr(module, 'ReferenceWindow', lambda *args, **kwargs: opened.append(kwargs))
    module.open_reference(7)
    module.mw.col = object()
    workspace.pending[0].options['success'](({'card_id': 7}, 10, 1, 0))
    assert not opened


def test_deleted_or_relinked_reference_cannot_copy_a_misleading_citation(workspace, monkeypatch):
    from pdf_reader_state import PdfReaderState
    module, copied = workspace.module, []
    window = module.ReferenceWindow.__new__(module.ReferenceWindow)
    window.state = PdfReaderState('A', 7, 'original.pdf', page=3)
    window.windowTitle = lambda: 'Original'
    monkeypatch.setattr(module, 'set_reader_anchor_clipboard', lambda *args: copied.append(args))
    monkeypatch.setattr(module, 'resolve_pdf_reference', lambda *a: {'filename': 'replacement.pdf'})
    window.command('copy')
    assert copied == []
    with pytest.raises(ValueError):
        workspace.pending[0].options['op'](object())
    assert copied == []


def test_citation_keeps_its_captured_page_during_background_validation(workspace, monkeypatch):
    from pdf_reader_state import PdfReaderState
    from reader_links import reader_anchor_command_from_html
    module, copied = workspace.module, []
    window = module.ReferenceWindow.__new__(module.ReferenceWindow)
    window.state = PdfReaderState('A', 7, 'book.pdf', page=3)
    monkeypatch.setattr(module, 'set_reader_anchor_clipboard', lambda *args: copied.append(args))
    monkeypatch.setattr(module, 'resolve_pdf_reference', lambda *a: {
        'filename': 'book.pdf', 'path': '/unused/book.pdf', 'title': 'Source'})
    monkeypatch.setattr(module, 'get_pdf_daily_limit_status', lambda *a, **kw: {})
    window.command('copy')
    window.state.page = 8
    pending = workspace.pending[0]
    pending.options['success'](pending.options['op'](object()))
    command = reader_anchor_command_from_html(copied[0][0])
    assert json.loads(command.split(':', 1)[1])['page'] == 3


def test_visible_page_link_jump_keeps_the_reference_in_its_own_pane(workspace, monkeypatch):
    from pdf_reader_state import PdfReaderState
    module = workspace.module
    window = module.ReferenceWindow.__new__(module.ReferenceWindow)
    window.state = PdfReaderState('A', 7, 'book.pdf', page=3)
    window.owner, window.floating = object(), False
    window.page = SimpleNamespace(runJavaScript=lambda *args: None)
    created, opened = [], []
    class Bridge:
        def __init__(self, **options):
            self.options = options
            created.append(self)
        def current(self): return True
        def handle(self, payload): self.payload = payload
    monkeypatch.setitem(sys.modules, 'pdf_page_links', SimpleNamespace(PdfPageLinksBridge=Bridge))
    monkeypatch.setattr(module, 'open_reference', lambda *a, **kw: opened.append((a, kw)))
    window.command('page_links', {'operation': 'list', 'page': 3})
    assert created[0].payload['operation'] == 'list'
    created[0].options['open_pdf']({'card_id': 8}, {'target_page': 42, 'target_scroll': 0})
    assert opened[0][0] == (8, 42)
    assert opened[0][1]['beside'] is True
    assert opened[0][1]['owner'] is window.owner


def test_shared_reader_commands_are_bound_to_the_reference_nonce_and_profile(workspace):
    from pdf_reader_state import PdfReaderState
    module = workspace.module
    state = PdfReaderState('A', 7, 'book.pdf', page=2)
    calls = []
    page = module._ReferencePage(None, None, None, state, lambda *args: calls.append(args), full_reader=True)
    payload = json.dumps({'action': 'reader', 'command': 'incremento_pdf_hl_add:' + json.dumps({
        'cardId': 7, 'highlight': {'id': 'shared', 'page': 2}})})
    page.javaScriptConsoleMessage(None, '__incremento_reference__:wrong:' + payload, 0, '')
    assert calls == []
    page.javaScriptConsoleMessage(None, '__incremento_reference__:' + state.nonce + ':' + payload, 0, '')
    assert calls[0][0] == 'reader'
    workspace.profile[0] = 'B'
    page.javaScriptConsoleMessage(None, '__incremento_reference__:' + state.nonce + ':' + payload, 0, '')
    assert len(calls) == 1


def test_reference_byte_ranges_keep_nonce_profile_and_instance_ownership(workspace):
    from pdf_reader_state import PdfReaderState
    state = PdfReaderState('A', 7, 'book.pdf', page=2)
    calls, dispatched = [], []
    page = workspace.module._ReferencePage(None, None, None, state,
        lambda *args: dispatched.append(args), full_reader=True)
    page._range_bridge = SimpleNamespace(handle=lambda command: calls.append(command) or True)
    payload = json.dumps({'action': 'reader', 'command': 'incremento_pdf_range:{"cardId":7}'})
    page.javaScriptConsoleMessage(None, '__incremento_reference__:wrong:' + payload, 0, '')
    assert calls == []
    page.javaScriptConsoleMessage(None, '__incremento_reference__:' + state.nonce + ':' + payload, 0, '')
    assert calls == ['incremento_pdf_range:{"cardId":7}'] and dispatched == []
    workspace.profile[0] = 'B'
    page.javaScriptConsoleMessage(None, '__incremento_reference__:' + state.nonce + ':' + payload, 0, '')
    assert len(calls) == 1


def test_document_refresh_only_reaches_live_panes_for_that_profile_and_card(workspace):
    from pdf_reader_state import PdfReaderState
    calls = []
    for profile, cid, closed in [('A', 7, False), ('A', 8, False), ('B', 7, False), ('A', 7, True)]:
        state = PdfReaderState(profile, cid, 'book.pdf', closed=closed)
        workspace.module._windows.append(SimpleNamespace(state=state,
            reader=SimpleNamespace(refresh=lambda kind, key=(profile, cid, closed): calls.append((key, kind)))))
    workspace.module.refresh_reference_readers('A', 7, 'highlights')
    assert calls == [(('A', 7, False), 'highlights')]


def test_replaced_reader_file_refreshes_all_live_matching_panes_without_navigating(workspace):
    from pdf_reader_state import PdfReaderState
    calls = []
    for profile, cid, closed, page in [('A', 7, False, 3), ('A', 7, False, 9), ('A', 8, False, 1), ('B', 7, False, 2), ('A', 7, True, 4)]:
        state = PdfReaderState(profile, cid, 'book.pdf', closed=closed, page=page)
        workspace.module._windows.append(SimpleNamespace(state=state,
            reader=SimpleNamespace(refresh=lambda *_: None),
            reload_reader=lambda result, state=state, **kwargs: calls.append(
                (state.profile, state.card_id, state.page, result, kwargs))))
    result = {'reader_path': '/unused/reader.pdf', 'reader_changed': True}
    workspace.module.refresh_reference_readers('A', 7, 'highlights', annotation_result=result)
    assert calls == [('A', 7, 3, result, {'refresh': True}), ('A', 7, 9, result, {'refresh': True})]


def test_delayed_snapshot_uses_the_captured_page_for_its_citation(workspace, monkeypatch):
    from pdf_reader_state import PdfReaderState
    module = workspace.module
    window = module.ReferenceWindow.__new__(module.ReferenceWindow)
    window.state = PdfReaderState('A', 7, 'book.pdf', page=8)
    applied = []
    window._apply_action = lambda action, location, payload, snapshot: applied.append(location.page)
    monkeypatch.setattr(module, 'resolve_pdf_reference', lambda *a: {
        'filename': 'book.pdf', 'path': '/unused/book.pdf', 'title': 'Source'})
    monkeypatch.setattr(module, 'get_pdf_daily_limit_status', lambda *a, **kw: {})
    window.command('snapshot', {'cardId': 7, 'page': 3, 'image': 'data:image/png;base64,example'})
    pending = workspace.pending[0]
    pending.options['success'](pending.options['op'](object()))
    assert applied == [3]


def test_side_context_menu_copies_the_clicked_location_without_using_the_main_reader(workspace, monkeypatch):
    from pdf_reader_state import PdfReaderState
    window = workspace.module.ReferenceWindow.__new__(workspace.module.ReferenceWindow)
    window.state = PdfReaderState('A', 7, 'book.pdf', page=3)
    calls = []
    window.view = object()
    window.reader = SimpleNamespace(current=lambda: window.state.is_current(workspace.profile[0], window.state.nonce))
    window.command = lambda action, payload: calls.append((action, payload))
    menus = []
    def show(view, position, **options):
        menus.append(options)
        return True
    monkeypatch.setattr(workspace.module, 'show_reader_anchor_context_menu', show, raising=False)
    window.show_context_menu(SimpleNamespace(x=lambda: 20, y=lambda: 100))
    anchor = {'cardId': 7, 'page': 3, 'scrollRatio': .6}
    menus[0]['on_copy'](anchor)
    assert calls == [('copy', anchor)]
    window.state.close()
    menus[0]['on_copy'](anchor)
    assert len(calls) == 1


def test_side_context_copy_preserves_clicked_scroll_and_its_own_printed_label(workspace, monkeypatch):
    from pdf_reader_state import PdfReaderState
    from reader_links import reader_anchor_command_from_html
    module, copied = workspace.module, []
    window = module.ReferenceWindow.__new__(module.ReferenceWindow)
    window.state = PdfReaderState('A', 7, 'book.pdf', page=3)
    window.reader = SimpleNamespace(citation_page=lambda page: 'v' if page == 2 else str(page))
    monkeypatch.setattr(module, 'set_reader_anchor_clipboard', lambda *args: copied.append(args))
    monkeypatch.setattr(module, 'resolve_pdf_reference', lambda *args: {
        'filename': 'book.pdf', 'path': '/unused/book.pdf', 'title': 'Source'})
    monkeypatch.setattr(module, 'get_pdf_daily_limit_status', lambda *a, **kw: {})
    window.command('copy', {'cardId': 7, 'page': 2, 'scrollRatio': .7})
    op = workspace.pending[0].options
    op['success'](op['op'](object()))
    data = json.loads(reader_anchor_command_from_html(copied[0][0]).split(':', 1)[1])
    assert data['page'] == 2 and data['scroll_ratio'] == .7
    assert 'v' in copied[0][1]


def test_side_context_copy_preserves_a_long_unicode_passage(workspace, monkeypatch):
    from pdf_reader_state import PdfReaderState
    from reader_links import reader_anchor_command_from_html
    module, copied = workspace.module, []
    window = module.ReferenceWindow.__new__(module.ReferenceWindow)
    window.state = PdfReaderState('A', 7, 'book.pdf', page=3)
    monkeypatch.setattr(module, 'set_reader_anchor_clipboard', lambda *args: copied.append(args) or True)
    monkeypatch.setattr(module, 'resolve_pdf_reference', lambda *args: {
        'filename': 'book.pdf', 'path': '/unused/book.pdf', 'title': 'Side book'})
    monkeypatch.setattr(module, 'get_pdf_daily_limit_status', lambda *a, **kw: {})
    passage = {'quote': '讀' * 2000, 'prefix': '前' * 160, 'suffix': '後' * 160,
               'rects': [[.112345678, .212345678, .112345678, .112345678]] * 64}
    window.command('copy', {'cardId': 7, 'page': 2, 'scrollRatio': .7, 'passage': passage})
    op = workspace.pending[0].options
    op['success'](op['op'](object()))
    command = reader_anchor_command_from_html(copied[0][0])
    assert command is not None
    assert json.loads(command.split(':', 1)[1]) == {
        'card_id': 7, 'filename': 'book.pdf', 'page': 2, 'scroll_ratio': .7, 'passage': passage,
    }


def test_independent_pdf_requests_both_open_and_survive_later_previews(workspace, monkeypatch):
    module = workspace.module
    opened = []
    class Window:
        def __init__(self, snapshot, **options):
            self.independent = options.get('independent', False)
            self.beside = options['beside']
            self.card_id = snapshot['card_id']
            self.closed = False
            opened.append(self)
        def isFloating(self): return not self.beside
        def show(self): pass
        def close(self):
            self.closed = True
            module._windows.remove(self)
    monkeypatch.setattr(module, 'ReferenceWindow', Window)
    module.open_reference(7, new_window=True)
    module.open_reference(8, new_window=True)
    # Reverse completion order must not discard either explicit window.
    workspace.pending[1].options['success'](({'card_id': 8}, 10, 1, 0))
    workspace.pending[0].options['success'](({'card_id': 7}, 10, 1, 0))
    module.open_reference(9)
    workspace.pending[2].options['success'](({'card_id': 9}, 10, 1, 0))
    module.open_reference(10)
    workspace.pending[3].options['success'](({'card_id': 10}, 10, 1, 0))
    assert [(w.card_id, w.closed) for w in opened] == [(8, False), (7, False), (9, True), (10, False)]
    module.reset_for_profile_switch()
    assert module._windows == []


def test_workspace_pdf_is_placed_before_it_is_shown(workspace, monkeypatch):
    module = workspace.module
    opened = []

    class Window:
        def __init__(self, _snapshot, **options):
            self.managed = options.get('workspace_managed', False)
            self.visible = False

        def show(self):
            self.visible = True

    def place(window):
        assert window.managed and not window.visible
        window.show()
        opened.append(window)
        return True

    monkeypatch.setattr(module, 'ReferenceWindow', Window)
    module.open_reference(7, new_window=True, on_opened=place)
    workspace.pending[0].options['success'](({'card_id': 7}, 10, 1, 0))
    assert opened == module._windows and opened[0].visible


def test_pending_pdf_windows_are_bounded_and_profile_close_cancels_all(workspace, monkeypatch):
    module = workspace.module
    messages, opened = [], []
    monkeypatch.setattr(module, 'tooltip', messages.append)
    monkeypatch.setattr(module, 'ReferenceWindow', lambda *a, **kw: opened.append(kw))
    for cid in range(20):
        module.open_reference(cid + 1, new_window=True)
    assert len(workspace.pending) == 8
    assert messages
    module.reset_for_profile_switch()
    for pending in workspace.pending:
        pending.options['success'](({'card_id': 7}, 10, 1, 0))
    assert opened == []
    module.open_reference(7, new_window=True)
    assert len(workspace.pending) == 9, 'Closing the profile releases pending reservations'


def test_grouped_source_reveal_can_reuse_a_reader_at_the_tab_limit(workspace, monkeypatch):
    module = workspace.module
    monkeypatch.setattr(module, 'mw', SimpleNamespace(
        _incremento_workspace_layouts=SimpleNamespace(tabbed=True), col=object()))
    monkeypatch.setattr(module, '_windows', [object() for _ in range(8)])
    revealed = []
    monkeypatch.setattr(module, '_reveal_open_source', lambda *a, **kw: revealed.append(a) or True)
    module.open_reference(7, 3, reuse_source=True)
    assert len(workspace.pending) == 1, 'Reusing an open source does not need another reader slot'
    workspace.pending[0].options['success'](({'card_id': 7}, 10, 3, 0))
    assert len(revealed) == 1 and not module._pending_windows

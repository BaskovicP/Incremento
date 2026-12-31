"""Bounded reference windows, instance-owned bridges, and pin-to-reader layout."""
import json
from dataclasses import replace
from pathlib import Path

from aqt import mw
from aqt.operations import QueryOp
from aqt.qt import QApplication, QDockWidget, QSignalBlocker, Qt, QUrl
from aqt.utils import tooltip
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
from PyQt6.QtWebEngineWidgets import QWebEngineView

try:
    from ..backend.document_passages import normalize_passage
    from ..backend.i18n import get_custom_reader_payload, get_locale, t
    from ..backend.paths import get_active_profile
    from ..backend.pdf_reader_state import PdfReaderState, maximum_reference_page as _maximum_reference_page
    from ..backend.pdf_reference import resolve_pdf_reference
    from ..backend.pdf_manager import get_pdf_daily_limit_status, get_pdf_resume_position
    from .reader_links import make_reader_anchor_html, set_reader_anchor_clipboard, show_reader_anchor_context_menu
except ImportError:
    from backend.document_passages import normalize_passage
    from backend.i18n import get_custom_reader_payload, get_locale, t
    from backend.paths import get_active_profile
    from backend.pdf_reader_state import PdfReaderState, maximum_reference_page as _maximum_reference_page
    from backend.pdf_reference import resolve_pdf_reference
    from backend.pdf_manager import get_pdf_daily_limit_status, get_pdf_resume_position
    from frontend.reader_links import make_reader_anchor_html, set_reader_anchor_clipboard, show_reader_anchor_context_menu

_ADDON_DIR = str(Path(__file__).resolve().parent.parent)
_windows = []
_request = 0
_slot_requests = {False: 0, True: 0}
_MAX_WINDOWS = 8
_pending_windows = set()


class _ReferencePage(QWebEnginePage):
    def __init__(self, profile, parent, interceptor, state, handler, *, full_reader=False):
        super().__init__(profile, parent)
        self.interceptor, self.state, self.handler = interceptor, state, handler
        self.full_reader = full_reader

    def acceptNavigationRequest(self, url, navigation_type, is_main_frame):
        if is_main_frame and not self.interceptor.main_frame_url_is_allowed(url):
            return False
        return super().acceptNavigationRequest(url, navigation_type, is_main_frame)

    def javaScriptConsoleMessage(self, level, message, line, source):
        prefix = "__incremento_reference__:" + self.state.nonce + ":"
        maximum = 12_100_000 if self.full_reader else 24_000
        if not isinstance(message, str) or len(message) > maximum or not message.startswith(prefix):
            return
        try:
            payload = json.loads(message[len(prefix):])
            if self.state.receive(payload, profile=get_active_profile(), nonce=self.state.nonce):
                ranges = getattr(self, '_range_bridge', None)
                if (ranges is not None and payload.get('action') == 'reader'
                        and ranges.handle(payload.get('command'))):
                    return
                self.handler(payload.get("action"), payload)
        except (ValueError, TypeError, RuntimeError):
            return


def create_reference_view(parent, snapshot, state, handler, *, page_y=None, excerpt='', passage=None, choosing=False,
                          full_reader=False):
    """Share the restricted PDF engine between a reader and a destination dialog."""
    from . import pdf_dock
    engine_profile = QWebEngineProfile(parent)
    interceptor = pdf_dock._PdfRequestInterceptor(engine_profile)
    interceptor.set_pdf_path(snapshot['path'])
    engine_profile.setUrlRequestInterceptor(interceptor)
    page = _ReferencePage(engine_profile, parent, interceptor, state, handler, full_reader=full_reader)
    from .pdf_range_bridge import PdfRangeBridge
    nonce = state.nonce
    page._range_bridge = PdfRangeBridge(
        pdf_dock._submit_pdf_file_work,
        lambda value: page.runJavaScript('window.incrementoReceivePdfRange?.(' + json.dumps(value) + ');'),
        lambda profile, cid: state.is_current(get_active_profile(), nonce)
            and state.profile == profile and state.card_id == cid)
    byte_range = page._range_bridge.open(_ADDON_DIR, state.profile, state.card_id, snapshot['path'])
    settings = page.settings()
    settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
    for name in ('LocalContentCanAccessRemoteUrls', 'DnsPrefetchEnabled', 'JavascriptCanAccessClipboard',
                 'JavascriptCanOpenWindows', 'LocalStorageEnabled', 'PluginsEnabled', 'ScreenCaptureEnabled'):
        attribute = getattr(QWebEngineSettings.WebAttribute, name, None)
        if attribute is not None:
            settings.setAttribute(attribute, False)
    view = QWebEngineView(parent)
    view.setPage(page)
    config = {**snapshot, 'url': QUrl.fromLocalFile(snapshot['path']).toString(), 'byte_range': byte_range,
              'page': state.page, 'zoom': state.zoom, 'scroll_ratio': state.scroll_ratio, 'max_page': state.max_page,
              'worker': pdf_dock._WORKER_URL, 'locale': get_locale(), 'custom_language': get_custom_reader_payload(),
              'excerpt': excerpt, 'passage': passage, 'page_y': page_y, 'choose_destination': choosing}
    config.pop('path', None)
    nonce = state.nonce
    def loaded(ok):
        if not ok or not state.is_current(get_active_profile(), nonce):
            return
        prefix = '__incremento_reference__:' + nonce + ':'
        # The lightweight chooser sends JSON actions; the full reader and
        # shared PDF byte transport send prefixed command strings.
        payload = "{action:'reader',command:message}"
        if not full_reader:
            payload = "message.startsWith('incremento_pdf_range:') ? " + payload + " : JSON.parse(message)"
        bridge = (
            'window.incrementoReferenceCommand = payload => console.info(' + json.dumps(prefix) + ' + JSON.stringify(payload));'
            'window.pycmd = message => window.incrementoReferenceCommand(' + payload + ');')
        if full_reader:
            from .button_hints import pdf_button_hints_js
            bridge += pdf_button_hints_js(pdf_dock._config())
            try:
                from ..backend.webpage_math import annotation_math_script
            except ImportError:
                from backend.webpage_math import annotation_math_script
            page.runJavaScript(annotation_math_script())
        else:
            preferences = getattr(pdf_dock, '_config', dict)()
            bridge += 'window._incButtonHoverHelpEnabled=' + json.dumps(preferences.get('button_hover_help', True)) + ';'
        page.runJavaScript(
            bridge +
            'window._incReferencePending=' + json.dumps(config) + ';'
            'if(window.incrementoReferenceStart){window.incrementoReferenceStart(window._incReferencePending);'
            'window._incReferencePending=null;}')
    view.loadFinished.connect(loaded)
    if full_reader:
        pdf_dock.bind_pdf_view_shortcuts(view, page)
    url = QUrl(pdf_dock._DOCK_HTML)
    url.setQuery('reference=reader' if full_reader else 'reference=1')
    view.load(url)
    return view, page, engine_profile, interceptor


class ReferenceWindow(QDockWidget):
    def __init__(self, snapshot, *, profile, page, scroll_ratio, max_page, beside, owner, excerpt='', page_y=None,
                 passage=None, independent=False, zoom=1, embedded=False, workspace_managed=False):
        super().__init__(snapshot["title"], owner if embedded else mw)
        self.embedded = embedded
        self.state = PdfReaderState(profile, snapshot["card_id"], snapshot["filename"],
                                    page=min(max(1, page), max_page), scroll_ratio=scroll_ratio,
                                    max_page=max_page, zoom=zoom)
        self.owner = owner
        self.independent = independent or embedded
        self._source_path = snapshot['path']
        self._snapshot = dict(snapshot)
        try:
            from .pdf_shared_reader import SharedPdfReader
        except ImportError:
            from pdf_shared_reader import SharedPdfReader
        self.reader = SharedPdfReader(self)
        self._annotation_key = (self.reader.service._ADDON_DIR, profile, self.state.card_id, self.state.filename)
        self.setObjectName("incremento_pdf_reference_" + self.state.nonce)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setMinimumWidth(280)
        initial = self.reader.service._initial_pdf_annotation_result(profile, self.state.card_id, self._source_path)
        config = self.reader_config(initial)
        self._reader_path = config['path']
        self.view, self.page, self._engine_profile, self._interceptor = create_reference_view(
            self, config, self.state, self.command, excerpt=excerpt, page_y=page_y, passage=passage, full_reader=True)
        try:
            from .reader_coverage import install_pdf_tracker
        except ImportError:
            from frontend.reader_coverage import install_pdf_tracker
        install_pdf_tracker(self, _ADDON_DIR, profile, self.state.card_id, self.state.filename,
            mw=mw, view=self.view, current=self.reader.current)
        self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.view.customContextMenuRequested.connect(self.show_context_menu)
        self.view.loadFinished.connect(lambda ok: self.reader.sync_annotations() if ok and self.reader.current() else None)
        self.setWidget(self.view)
        if embedded:
            from aqt.qt import QWidget
            self.setTitleBarWidget(QWidget(self))
            self.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        elif not workspace_managed:
            mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self)
            self.setFloating(not beside)
            if beside:
                self.pin()
            else:
                self.resize(720, 650)
        self.topLevelChanged.connect(lambda floating: self._claim_slot())
        self.reader.service._annotation_queue.retain(self._annotation_key)

    def keep_window(self):
        """A deliberately moved reader is no longer a replaceable preview."""
        self.independent = True

    def _claim_slot(self):
        if self.state.closed or getattr(self, "independent", False):
            return
        beside = not self.isFloating()
        _slot_requests[beside] += 1
        for window in list(_windows):
            if (window is not self and not getattr(window, "independent", False)
                    and window.isFloating() == self.isFloating()):
                window.close()

    def pin(self):
        if self.state.closed or getattr(self, 'embedded', False):
            return
        workspace = getattr(mw, '_incremento_workspace_layouts', None)
        if workspace is not None and workspace.tabbed is True:
            self.keep_window()
            self.show()
            workspace.add_as_tab(self)
            return
        self.setFloating(False)
        self._claim_slot()
        owner = self.owner
        try:
            if owner is not None and not owner.isVisible():
                owner = None
        except RuntimeError:
            owner = None
        if owner is None and hasattr(mw, 'findChildren'):
            owner = next((dock for dock in mw.findChildren(QDockWidget)
                          if dock is not self and dock.isVisible() and dock.objectName() in {
                              'incremento_pdf_dock', 'incremento_epub_dock', 'incremento_web_dock'}), None)
        if owner is not None and owner is not self:
            try:
                if owner.isFloating():
                    # Qt emits a hide/show pair while reparenting a floating
                    # reader. Its document remains open; don't stop its timer.
                    with QSignalBlocker(owner):
                        owner.setFloating(False)
                owner.show()
                if mw.tabifiedDockWidgets(owner):
                    # splitDockWidget() cannot split a tab group. Add a column
                    # in the same area so both the group and destination show.
                    mw.addDockWidget(mw.dockWidgetArea(owner), self, Qt.Orientation.Horizontal)
                else:
                    mw.splitDockWidget(owner, self, Qt.Orientation.Horizontal)
                owner.raise_()
                self.owner = owner
            except RuntimeError:
                pass
        self.show()

    def trigger_extract(self, index):
        self.page.runJavaScript("window.incrementoHandleExtractShortcut?.(" + json.dumps(index) + ");")

    def show_context_menu(self, position):
        """Keep WebEngine's menu and copy a location belonging to this pane."""
        x, y = int(position.x()), int(position.y())
        def copy(anchor):
            if self.reader.current():
                self.command('copy', anchor)
        def populate(menu, anchor):
            if not self.reader.current() or not isinstance(anchor, dict):
                return
            try:
                from .recording_link_dialog import add_context_actions
                from .writing_excerpt_ui import add_context_actions as writing_actions
                from ..backend.recording_links import normalize_source
            except ImportError:
                from recording_link_dialog import add_context_actions
                from frontend.writing_excerpt_ui import add_context_actions as writing_actions
                from backend.recording_links import normalize_source
            try:
                source = normalize_source(dict(kind='pdf', card_id=self.state.card_id,
                    page=anchor['page'], scroll=anchor.get('scrollRatio', 0),
                    quote=str(self.view.selectedText() or '')[:2000]))
            except (KeyError, ValueError):
                return
            add_context_actions(menu, source, owner=self, is_current=self.reader.current)
            try:
                from .reader_coverage import add_coverage_actions
            except ImportError:
                from frontend.reader_coverage import add_coverage_actions
            add_coverage_actions(menu, getattr(self, '_coverage_tracker', None), anchor, owner=self, current=self.reader.current)
            writing_actions(menu, dict(source, quote=str(self.view.selectedText() or '')[:2001]), owner=self, is_current=self.reader.current)
        return show_reader_anchor_context_menu(self.view, position,
            resolver_script=f'window.incrementoPdfAnchorAtPoint?.({x}, {y}) || null;',
            on_copy=copy, action_label=t('reader_copy_link_to_place'), populate_menu=populate,
            highlight_is_current=self.reader.current)

    def reader_config(self, result):
        s, state = self.reader.service, self.state
        return {**self._snapshot, 'path': result['reader_path'],
            'native_highlights_visible': result.get('native_highlights_visible', False),
            'highlights': self.reader.storage('load_highlights'),
            'bookmarks': self.reader.storage('list_reader_bookmarks', 'pdf'),
            'read_page': self.reader.storage('get_read_page'), 'read_anchor': self.reader.storage('get_read_anchor'),
            'appearance': s.resolve_pdf_appearance_mode(self.reader.storage('get_pdf_appearance_mode')),
            'limit_status': self.reader.storage('get_pdf_daily_limit_status', current_page=state.page,
                                                count_current_page=False, persist_usage=False),
            'auto_highlight': s.configured_highlight_when_extracting(),
            'scroll_to_top': s.configured_scroll_to_top_on_page_change(),
            'show_delete': s.configured_pdf_show_highlight_delete_buttons(),
            'controls_collapsed': s.configured_pdf_controls_collapsed(profile=state.profile, reading_only=True),
            'default_highlight_color': s.configured_reader_default_highlight_color(s._config(), state.profile),
            'link_preview_zoom': s.configured_pdf_link_preview_zoom(),
            'link_preview_size': s.configured_pdf_link_preview_size(profile=state.profile)}

    def reload_reader(self, result, *, excerpt='', page_y=None, refresh=False):
        if not self.reader.current():
            return
        config = self.reader_config(result)
        self._reader_path = config['path']
        self._interceptor.set_pdf_path(config['path'])
        config['byte_range'] = self.page._range_bridge.open(_ADDON_DIR, self.state.profile,
            self.state.card_id, config['path'])
        config.update(url=QUrl.fromLocalFile(config.pop('path')).toString(),
            worker=self.reader.service._WORKER_URL, page=self.state.page, zoom=self.state.zoom,
            scroll_ratio=self.state.scroll_ratio, max_page=self.state.max_page,
            locale=get_locale(), custom_language=get_custom_reader_payload(), excerpt=excerpt, page_y=page_y)
        command = 'incrementoReferenceRefresh' if refresh else 'incrementoReferenceReload'
        self.page.runJavaScript(f'(window.{command} || (data => {{ window._incReferencePending = data; }}))('
                                + json.dumps(config) + ');')

    def extract_reader_selection(self, data):
        payload = dict(data)
        payload['index'] = payload.get('idx')
        self.command('extract', payload)

    def extract_reader_snapshot(self, data):
        self.command('snapshot', data)

    def command(self, action, payload=None):
        if self.state.closed or self.state.profile != get_active_profile():
            return
        if action == 'reader':
            # Position messages stay cheap. Other commands re-resolve the
            # captured card/file through Anki's serialized read-only operation.
            message = (payload or {}).get('command')
            try:
                from .pdf_shared_reader import READER_COMMANDS
            except ImportError:
                from pdf_shared_reader import READER_COMMANDS
            if not isinstance(message, str) or message.partition(':')[0] not in READER_COMMANDS:
                return
            if message.startswith(('incremento_fill_field:', 'incremento_pdf_snapshot:')):
                try:
                    data = json.loads(message.split(':', 1)[1])
                    if not isinstance(data, dict):
                        return
                    if message.startswith('incremento_fill_field:'):
                        self.extract_reader_selection(data)
                    elif data.get('cardId') == self.state.card_id and self.reader.page_allowed(data.get('page')):
                        self.extract_reader_snapshot(data)
                except (ValueError, TypeError):
                    pass
                return
            if message.startswith(('incremento_pdf_nav:', 'incremento_pdf_zoom:', 'incremento_pdf_scroll:',
                                   'incremento_pdf_find:', 'incremento_pdf_find_nav:', 'incremento_pdf_controls:',
                                   'incremento_pdf_page_labels:', 'incremento_reader_coverage:')):
                self.reader.handle(message)
            else:
                self.command('validated_reader', {'command': message})
        elif action == 'page_links':
            try:
                from .pdf_page_links import PdfPageLinksBridge
            except ImportError:
                from pdf_page_links import PdfPageLinksBridge
            bridge = getattr(self, '_page_links', None)
            if bridge is None or not bridge.current():
                nonce = self.state.nonce
                def current():
                    return self.state.is_current(get_active_profile(), nonce)
                def jump(snapshot, link):
                    open_reference(snapshot['card_id'], link['target_page'], scroll_ratio=link['target_scroll'],
                                   page_y=link.get('target_y'), passage=link.get('target_passage'), beside=not self.isFloating(),
                                   owner=self.owner, is_current=current)
                bridge = PdfPageLinksBridge(profile=self.state.profile, card_id=self.state.card_id,
                    filename=self.state.filename, source_path=getattr(self, '_source_path', None),
                    owner=self, is_current=current, open_pdf=jump,
                    reply=lambda data: self.page.runJavaScript('window.incrementoReceivePdfPageLinks?.(' + json.dumps(data) + ');'),
                    refresh=lambda: self.page.runJavaScript('window.incrementoRefreshPdfPageLinks?.();'))
                self._page_links = bridge
            bridge.handle(payload)
        elif action == 'position':
            bridge = getattr(self, '_page_links', None)
            if bridge is not None and bridge.location is not None and bridge.location[0] != self.state.page:
                bridge.close()
                self._page_links = None
        elif action == "pin":
            self.pin()
        elif action == "close":
            self.close()
        elif action in ('copy', 'extract', 'open', 'snapshot', 'validated_reader'):
            location = replace(self.state)
            payload = dict(payload or {})
            if action == 'copy' and 'page' in payload:
                page, ratio = payload.get('page'), payload.get('scrollRatio')
                if (type(payload.get('cardId')) is not int or payload['cardId'] != location.card_id
                        or type(page) is not int or not 1 <= page <= location.max_page
                        or type(ratio) not in (int, float) or not 0 <= ratio <= 1):
                    return
                location.page, location.scroll_ratio = page, ratio
            if action == 'snapshot':
                page = payload.get('page')
                if type(page) is not int or not 1 <= page <= location.max_page:
                    return
                if page != location.page:
                    location.page, location.scroll_ratio = page, 0
            source_path = getattr(self, '_source_path', None)
            def current():
                return self.state.is_current(get_active_profile(), location.nonce)
            def validate(col):
                if not current():
                    return None
                snapshot = resolve_pdf_reference(_ADDON_DIR, location.profile, col, location.card_id)
                if (snapshot['filename'] != location.filename
                        or (source_path is not None and snapshot['path'] != source_path)):
                    raise ValueError('Reference document changed')
                status = get_pdf_daily_limit_status(_ADDON_DIR, location.profile, location.card_id,
                                                   count_current_page=False, persist_usage=False)
                if location.page > _maximum_reference_page(status):
                    raise ValueError('Reference page is locked')
                snapshot['max_page'] = _maximum_reference_page(status)
                return snapshot
            def ready(snapshot):
                if current() and snapshot is not None:
                    if action == 'validated_reader':
                        self.state.max_page = snapshot['max_page']
                        self.reader.handle(payload['command'])
                    else:
                        self._apply_action(action, location, payload, snapshot)
            def failed(error):
                if current():
                    tooltip(t('reader_reference_unavailable'))
            QueryOp(parent=mw, op=validate, success=ready).failure(failed).run_in_background()

    def _apply_action(self, action, location, payload, snapshot):
        data = {'card_id': location.card_id, 'filename': location.filename,
                'page': location.page, 'scroll_ratio': location.scroll_ratio}
        if payload.get('passage'):
            try:
                data['passage'] = normalize_passage(payload['passage'])
            except ValueError:
                pass
        command = 'incremento_open_pdf_ref:' + json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        display_page = self.reader.citation_page(location.page) if hasattr(self, 'reader') else location.page
        label = t('reader_pdf_copied_label', title=snapshot['title'], page=display_page)
        citation = make_reader_anchor_html(command, label)
        if not citation and data.pop('passage', None):
            citation = make_reader_anchor_html('incremento_open_pdf_ref:' + json.dumps(data, ensure_ascii=False), label)
        if action == "open":
            from . import pdf_dock
            pdf_dock.show_pdf_in_dock(location.card_id, location.filename, location.page,
                                     location.zoom, via_link=True, offer_due_review_prompt=False,
                                     scroll_ratio_override=location.scroll_ratio)
            self.close()
        elif action == "copy":
            if set_reader_anchor_clipboard(citation, label):
                tooltip(t('reader_pdf_link_copied'))
        elif action == "extract":
            from . import add_card_dock
            from ..backend.content_safety import external_plain_text_to_anki_html
            index, text = payload.get("index"), payload.get("text")
            if type(index) is not int or not 0 <= index <= 3 or not isinstance(text, str) or not text.strip():
                return
            formatted = self.reader.service._pdf_extract_html(payload) if hasattr(self, 'reader') else external_plain_text_to_anki_html(text[:6000])
            add_card_dock.fill_dock_field(index, formatted,
                citation_html=citation, source_link_kind="pdf", mark_topic=True,
                source_card_id=location.card_id)
        elif action == 'snapshot':
            self.reader.service._handle_pdf_snapshot('incremento_pdf_snapshot:' + json.dumps(payload),
                citation_html=citation, source_card_id=location.card_id,
                is_current=lambda: self.state.is_current(get_active_profile(), location.nonce))

    def closeEvent(self, event):
        bridge = getattr(self, '_page_links', None)
        if bridge is not None:
            bridge.close()
        for name in ('_contents_popup', '_search_dialog', '_annotation_dialog'):
            dialog = getattr(self, name, None)
            if dialog is not None:
                dialog.close()
        self.state.close()
        reader = getattr(self, 'reader', None)
        if reader is not None:
            reader.service._annotation_queue.release(self._annotation_key)
        if self in _windows:
            _windows.remove(self)
        self.view.stop()
        self.page.deleteLater()
        super().closeEvent(event)


def reset_for_profile_switch():
    global _request
    _request += 1
    _pending_windows.clear()
    for window in list(_windows):
        window.close()


def focused_reference():
    focus = QApplication.focusWidget()
    if focus is None:
        return None
    for window in _windows:
        if not window.state.closed and (focus is window.view or window.view.isAncestorOf(focus)):
            return window
    return None


def refresh_default_highlight_color(profile, color):
    for window in list(_windows):
        if window.state.profile == profile and not window.state.closed:
            window.reader.reply('incrementoSetDefaultHighlightColor', color)


def refresh_button_hints(profile, config):
    from .button_hints import document_button_hints
    hints = document_button_hints(config, 'pdf')
    for window in list(_windows):
        if window.state.profile == profile and not window.state.closed:
            window.reader.reply('incrementoSetPdfButtonHints', hints)


def refresh_reference_readers(profile, card_id, kind, *, annotation_result=None):
    for window in list(_windows):
        state = window.state
        if not state.closed and state.profile == profile and state.card_id == card_id:
            reader = getattr(window, 'reader', None)
            if reader is not None:
                if annotation_result and annotation_result.get('reader_changed'):
                    window.reload_reader(annotation_result, refresh=True)
                else:
                    reader.refresh(kind)


def _reveal_open_source(snapshot, profile, page, scroll_ratio, page_y, excerpt, *, service=None,
                        is_current=lambda: True, maximum=1_000_000):
    if profile != get_active_profile() or not is_current():
        return False
    if service is None:
        from .pdf_shared_reader import reader_service
        service = reader_service()
    payload = dict(cardId=snapshot['card_id'], page=page, scrollRatio=scroll_ratio, pageY=page_y, excerpt=excerpt)
    script = 'window.incrementoRevealPdfExcerpt?.(' + json.dumps(payload) + ');'
    dock = service._pdf_dock
    visible = getattr(service, '_pdf_reader_is_visible', lambda: dock is not None and dock.isVisible())
    if dock is not None and visible() and getattr(dock, '_reader_location', {}).get('profile') == profile:
        view, card_id, filename = dock._view, service._current_pdf_card_id, service._current_pdf_filename
        def current():
            return (profile == get_active_profile() and is_current() and service._pdf_dock is dock
                    and visible() and dock._view is view and service._current_pdf_card_id == card_id
                    and service._current_pdf_filename == filename)
        def load_source():
            if current():
                service.show_pdf_in_dock(snapshot['card_id'], snapshot['filename'], page,
                    getattr(dock, '_reader_location', {}).get('zoom', 1), via_link=True,
                    jump_excerpt=excerpt, preserve_history=True, offer_due_review_prompt=False,
                    scroll_ratio_override=scroll_ratio, page_y_override=page_y)
        if card_id == snapshot['card_id'] and filename == snapshot['filename']:
            view.page().runJavaScript(script, lambda revealed: load_source() if revealed is not True else None)
        else:
            load_source()
        view.setFocus()
        return True
    for window in _windows:
        state = window.state
        if (not state.closed and window.isVisible() and state.profile == profile
                and state.card_id == snapshot['card_id'] and state.filename == snapshot['filename']
                and window._source_path == snapshot['path']):
            def reload_source(revealed, window=window, state=state):
                if (revealed is True or profile != get_active_profile() or not is_current()
                        or window.state is not state or state.closed or not window.isVisible()):
                    return
                state.page, state.scroll_ratio, state.max_page = page, scroll_ratio, maximum
                result = service._initial_pdf_annotation_result(profile, state.card_id, snapshot['path'])
                window.reload_reader(result, excerpt=excerpt, page_y=page_y)
            window.page.runJavaScript(script, reload_source)
            window.view.setFocus()
            return True
    return False


def open_reference(card_id, page=None, *, scroll_ratio=None, beside=False, owner=None, is_current=lambda: True,
                   excerpt='', page_y=None, passage=None, new_window=False, reuse_source=False, zoom=1,
                   on_opened=None):
    """Open at an explicit page or resume the saved position for this PDF."""
    try:
        try:
            from ..backend.document_passages import normalize_passage
        except ImportError:
            from backend.document_passages import normalize_passage
        passage = normalize_passage(passage)
    except ValueError:
        tooltip(t('reader_reference_unavailable'))
        return
    beside = bool(beside)
    workspace = getattr(mw, '_incremento_workspace_layouts', None)
    new_window = new_window or (workspace is not None and workspace.tabbed is True)
    if new_window and (len(_pending_windows) >= _MAX_WINDOWS
                       or (not reuse_source and len(_windows) + len(_pending_windows) >= _MAX_WINDOWS)):
        tooltip(t('workspace_pdf_window_limit', count=_MAX_WINDOWS))
        return
    token = object()
    if new_window:
        _pending_windows.add(token)
    else:
        _slot_requests[beside] += 1
    request, generation, profile = _slot_requests[beside], _request, get_active_profile()
    collection = getattr(mw, 'col', None)
    def request_current():
        return (profile == get_active_profile() and generation == _request
                and collection is getattr(mw, 'col', None)
                and (new_window or request == _slot_requests[beside]))
    if page is not None and (type(page) is not int or page < 1):
        page = 1
    if type(scroll_ratio) not in (float, int) or not 0 <= scroll_ratio <= 1:
        scroll_ratio = None
    if page_y is not None and (type(page_y) not in (float, int) or not 0 <= page_y <= 1):
        page_y = None
    def load(col):
        if not request_current():
            return None
        snapshot = resolve_pdf_reference(_ADDON_DIR, profile, col, card_id)
        if page is None:
            saved_page, saved_scroll = get_pdf_resume_position(_ADDON_DIR, profile, card_id)
        else:
            saved_page, saved_scroll = None, 0.0
        status = get_pdf_daily_limit_status(_ADDON_DIR, profile, card_id,
                                           current_page=saved_page,
                                           count_current_page=False, persist_usage=False)
        maximum = _maximum_reference_page(status)
        if saved_page is not None and saved_page > maximum:
            return snapshot, maximum, maximum, 0.0
        return snapshot, maximum, page or saved_page, saved_scroll if scroll_ratio is None else scroll_ratio
    def ready(result):
        if new_window and token not in _pending_windows:
            return
        _pending_windows.discard(token)
        if not request_current() or not is_current() or result is None:
            return
        snapshot, maximum, target_page, target_scroll = result
        if reuse_source:
            if target_page > maximum:
                tooltip(t('reader_reference_unavailable'))
                return
            if _reveal_open_source(snapshot, profile, target_page, target_scroll, page_y, str(excerpt or '')[:2000],
                                   maximum=maximum, is_current=lambda: request_current() and is_current()):
                return
        # Explicit windows coexist. Only legacy, unplaced previews are replaced.
        if beside and owner in _windows:
            # A link opened from a reference must not replace its own source.
            owner.keep_window()
        if not new_window:
            for old in list(_windows):
                if not getattr(old, 'independent', False) and old.isFloating() == (not beside):
                    old.close()
        if len(_windows) + len(_pending_windows) >= _MAX_WINDOWS:
            tooltip(t('workspace_pdf_window_limit', count=_MAX_WINDOWS))
            return
        window = ReferenceWindow(snapshot, profile=profile, page=target_page, scroll_ratio=target_scroll,
                                 max_page=maximum, beside=beside, owner=owner,
                                 excerpt=str(excerpt or '')[:2000], page_y=page_y, independent=new_window, zoom=zoom,
                                 workspace_managed=on_opened is not None,
                                 **({'passage': passage} if passage else {}))
        _windows.append(window)
        if on_opened is None:
            window.show()
        else:
            window.remember_reading_position = True
            if not on_opened(window):
                window.close()
    def failed(error):
        _pending_windows.discard(token)
        if request_current() and is_current():
            tooltip(t("reader_reference_unavailable"))
    try:
        QueryOp(parent=mw, op=load, success=ready).failure(failed).run_in_background()
    except Exception as error:
        failed(error)

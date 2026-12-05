"""Selected-text web search, with optional isolated persistent website storage."""

from aqt.qt import (
    QDockWidget, QEvent, QHBoxLayout, QKeySequence, QLabel, QLineEdit, QMainWindow, QMenu, QPushButton,
    QShortcut, QVBoxLayout, Qt, QUrl, QWidget, pyqtSignal,
)
from PyQt6.QtWebEngineCore import (
    QWebEnginePage, QWebEngineProfile, QWebEngineSettings, QWebEngineUrlRequestInterceptor,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView

try:
    from ..backend.content_safety import normalize_external_http_url
    from ..backend.i18n import t
    from ..backend.search_bookmarks import MAX_SEARCH_BOOKMARKS, read_search_bookmarks, save_search_bookmarks
except ImportError:
    from backend.content_safety import normalize_external_http_url
    from backend.i18n import t
    from backend.search_bookmarks import MAX_SEARCH_BOOKMARKS, read_search_bookmarks, save_search_bookmarks

from .file_shell import open_companion_url
from .browser_profiles import create_browser_profile, destroy_browser
from .selection_search import browser_address_url


def _http_url(url) -> bool:
    if not url.isValid():
        return False
    try:
        # The default display form decodes %20 into spaces, causing valid
        # search-result requests and links to fail the whitespace check.
        normalize_external_http_url(url.toString(QUrl.ComponentFormattingOption.FullyEncoded))
        return True
    except (TypeError, ValueError):
        return False


class _SearchRequests(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info) -> None:  # noqa: N802 - Qt API
        scheme = info.requestUrl().scheme().casefold()
        # Embedded data/blob resources cannot access local files or Anki's bridge.
        if scheme not in {"data", "blob"} and not _http_url(info.requestUrl()):
            info.block(True)


class _SearchPage(QWebEnginePage):
    def acceptNavigationRequest(self, url, _navigation_type, _is_main_frame) -> bool:  # noqa: N802
        return _http_url(url)

    def createWindow(self, _window_type):  # noqa: N802
        # User-clicked result links with target=_blank stay in this small window.
        return self

    def chooseFiles(self, _mode, _old_files, _accepted_types):  # noqa: N802
        return []


class _SearchAddressEdit(QLineEdit):
    def event(self, event):
        # Anki binds both keys at window scope. Let QLineEdit emit returnPressed.
        if (
            event.type() == QEvent.Type.ShortcutOverride
            and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and event.modifiers() in (Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.KeypadModifier)
        ):
            event.accept()
            return True
        return super().event(event)


class GoogleSearchDialog(QDockWidget):
    """Legacy entry-point name; the live browser can float, split, or join tabs."""

    finished = pyqtSignal(int)

    def __init__(self, parent=None, *, anki_profile, addon_dir=None, remember_logins=False, browser_profile=None):
        # Reader windows are floating docks whose ancestor is still Anki's main
        # window. Editor-owned searches retain their original cleanup lifetime.
        ancestor = parent
        while ancestor is not None:
            if isinstance(ancestor, QMainWindow):
                parent = ancestor
                break
            ancestor = ancestor.parentWidget()
        super().__init__(parent)
        self.setObjectName('incremento_search_dock')
        self.anki_profile = anki_profile
        self._addon_dir = addon_dir
        self._requested_url = QUrl()
        self._workspace_failed = False
        # Keep a remembered browser alive when hidden so rapidly reopening it
        # cannot create two profiles writing to the same Chromium database.
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, not remember_logins)
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.setWindowTitle(t("selection_search_title"))
        self.resize(760, 560)

        host = QWidget(self)
        self.setWidget(host)
        layout = QVBoxLayout(host)
        toolbar = QHBoxLayout()
        self._back = QPushButton(t("reader_back"))
        toolbar.addWidget(self._back)
        self._address = _SearchAddressEdit()
        address_label = t("selection_search_address")
        self._address.setAccessibleName(address_label)
        self._address.setPlaceholderText(address_label)
        self._address.returnPressed.connect(self._submit_address)
        toolbar.addWidget(self._address, 1)
        bookmarks = QPushButton(t("selection_search_bookmarks"))
        self._bookmarks_menu = QMenu(bookmarks)
        self._bookmarks_menu.aboutToShow.connect(self._populate_bookmarks)
        bookmarks.setMenu(self._bookmarks_menu)
        bookmarks.setEnabled(addon_dir is not None)
        toolbar.addWidget(bookmarks)
        external = QPushButton(t("reader_open_in_browser"))
        toolbar.addWidget(external)
        close = QPushButton(t("common_close"))
        toolbar.addWidget(close)
        layout.addLayout(toolbar)

        self._view = QWebEngineView(host)
        self._view.setAccessibleName(t("selection_search_results"))
        # Search never shares cookies or the reader's bridge with the Web dock.
        self._owns_profile = browser_profile is None
        self._profile = browser_profile if browser_profile is not None else (
            create_browser_profile(addon_dir, anki_profile, search=True) if remember_logins else QWebEngineProfile())
        # The view was added first and owns the page. Parenting the profile after
        # it also guarantees ordered cleanup if the originating editor closes.
        if self._owns_profile:
            self._profile.setParent(self)
            self._profile.downloadRequested.connect(lambda download: download.cancel())
            self._profile._incremento_search_requests = _SearchRequests(self._profile)
            self._profile.setUrlRequestInterceptor(self._profile._incremento_search_requests)
        self._requests = self._profile._incremento_search_requests
        self._page = _SearchPage(self._profile, self._view)
        self._view.setPage(self._page)
        for name in (
            "JavascriptCanOpenWindows", "JavascriptCanAccessClipboard", "JavascriptCanPaste",
            "LocalContentCanAccessFileUrls", "LocalContentCanAccessRemoteUrls",
            "PluginsEnabled", "FullScreenSupportEnabled", "ScreenCaptureEnabled",
            "HyperlinkAuditingEnabled", "AllowWindowActivationFromJavaScript", "NavigateOnDropEnabled",
        ):
            attribute = getattr(QWebEngineSettings.WebAttribute, name, None)
            if attribute is not None:
                self._page.settings().setAttribute(attribute, False)
        if hasattr(self._page, "permissionRequested"):
            self._page.permissionRequested.connect(lambda permission: permission.deny())
        else:
            self._page.featurePermissionRequested.connect(
                lambda origin, feature: self._page.setFeaturePermission(
                    origin, feature, QWebEnginePage.PermissionPolicy.PermissionDeniedByUser
                )
            )
        if hasattr(self._page, "fileSystemAccessRequested"):
            self._page.fileSystemAccessRequested.connect(lambda request: request.reject())
        layout.addWidget(self._view, 1)

        self._status = QLabel()
        self._status.setWordWrap(True)
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self._status)
        self._view.loadStarted.connect(self._loading)
        self._view.loadFinished.connect(self._loaded)
        self._view.urlChanged.connect(self._url_changed)
        self._view.titleChanged.connect(self._page_title)
        self._back.clicked.connect(self._view.back)
        self._back.setEnabled(False)
        external.clicked.connect(self._open_browser)
        close.clicked.connect(self.close)
        # Prevent Enter in the web view from activating a dialog button.
        for button in (self._back, bookmarks, external, close):
            button.setAutoDefault(False)
        self._escape = QShortcut(QKeySequence(QKeySequence.StandardKey.Cancel), self)
        self._escape.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._escape.activated.connect(self.close)
        self._address_shortcut = QShortcut(QKeySequence("Ctrl+L"), self)
        self._address_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._address_shortcut.activated.connect(self._focus_address)
        if isinstance(parent, QMainWindow):
            parent.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self)
        self.setFloating(True)
        self.resize(760, 560)

    def search(self, url: str) -> bool:
        target = QUrl(url)
        if not _http_url(target):
            return False
        self._requested_url = target
        self._workspace_url = target.toString(QUrl.ComponentFormattingOption.FullyEncoded)
        self._address.setText(self._workspace_url)
        self.setWindowTitle(target.host() or t('selection_search_title'))
        self._view.load(target)
        return True

    def _focus_address(self) -> None:
        self._address.setFocus()
        self._address.selectAll()

    def _submit_address(self) -> None:
        try:
            url = browser_address_url(self._address.text())
        except ValueError:
            url = ""
        if url is not None and not (url and self.search(url)):
            self._status.setText(t("selection_search_invalid_address"))

    def _populate_bookmarks(self) -> None:
        menu = self._bookmarks_menu
        menu.clear()
        try:
            bookmarks = read_search_bookmarks(self._addon_dir, self.anki_profile)
        except (OSError, ValueError) as error:
            self._status.setText(t("reader_web_bookmark_save_failed", error=error))
            menu.addAction(t("reader_no_bookmarks")).setEnabled(False)
            return
        current = self._view.url()
        address = (normalize_external_http_url(current.toString(QUrl.ComponentFormattingOption.FullyEncoded))
                   if _http_url(current) else "")
        add = menu.addAction(t("reader_bookmark"))
        add.setEnabled(bool(address) and address not in bookmarks and len(bookmarks) < MAX_SEARCH_BOOKMARKS)
        title = self._view.title()
        add.triggered.connect(lambda _checked=False, url=address, name=title: self._edit_bookmark(url, name))
        menu.addSeparator()
        if not bookmarks:
            menu.addAction(t("reader_no_bookmarks")).setEnabled(False)
            return
        for address, title in bookmarks.items():
            label = (title or QUrl(address).host()).replace("&", "&&")
            menu.addAction(label).triggered.connect(lambda _checked=False, url=address: self.search(url))
        menu.addSeparator()
        remove = menu.addMenu(t("common_remove"))
        for address, title in bookmarks.items():
            label = (title or QUrl(address).host()).replace("&", "&&")
            remove.addAction(label).triggered.connect(lambda _checked=False, url=address: self._edit_bookmark(url, None))

    def _edit_bookmark(self, address: str, title: str | None) -> None:
        try:
            bookmarks = read_search_bookmarks(self._addon_dir, self.anki_profile)
            if title is None:
                bookmarks.pop(address, None)
            elif len(bookmarks) < MAX_SEARCH_BOOKMARKS:
                bookmarks.setdefault(address, title)
            save_search_bookmarks(self._addon_dir, self.anki_profile, bookmarks)
        except (OSError, ValueError) as error:
            message = "reader_web_bookmark_delete_failed" if title is None else "reader_web_bookmark_save_failed"
            self._status.setText(t(message, error=error))

    def _url_changed(self, url) -> None:
        if _http_url(url):
            self._workspace_url = url.toString(QUrl.ComponentFormattingOption.FullyEncoded)
            if not self._address.isModified():
                self._address.setText(self._workspace_url)
        self._update_back()

    def _page_title(self, title):
        title = ' '.join(str(title).split())[:160]
        self.setWindowTitle(title or self._view.url().host() or t('selection_search_title'))

    def _loading(self):
        self._workspace_loading = True
        self._workspace_failed = False
        self._status.setText(t('selection_search_loading'))

    def _update_back(self, *_args) -> None:
        self._back.setEnabled(self._view.history().canGoBack())

    def _loaded(self, ok: bool) -> None:
        self._workspace_loading = False
        self._workspace_failed = not ok
        self._status.setText("" if ok else t("selection_search_failed"))
        self._update_back()

    def _open_browser(self) -> None:
        url = self._view.url()
        if self._workspace_failed:
            requested = self._page.requestedUrl()
            if _http_url(requested):
                url = requested
            elif _http_url(self._requested_url):
                url = self._requested_url
        if _http_url(url):
            open_companion_url(url.toString(QUrl.ComponentFormattingOption.FullyEncoded))

    def closeEvent(self, event) -> None:
        self._view.stop()
        super().closeEvent(event)
        if event.isAccepted():
            self.finished.emit(0)

    def reject(self) -> None:
        self.close()

    def dispose(self) -> None:
        destroy_browser(self, self._profile if self._owns_profile else None)

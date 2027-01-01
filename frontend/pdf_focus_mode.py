"""Put a live document reader across Anki's content area, retaining review controls."""

from aqt.qt import QEvent, QObject, QSignalBlocker, QStatusBar, QVBoxLayout, Qt


class PdfFocusMode(QObject):
    """Keep the dock layout and WebEngine instance intact across focus changes.

    A single reader uses Anki's central area. A tabbed reader uses its native
    dock group across the reading area. Anki still owns both reviewer web views.
    The saved preference survives restarts; changing cards restores Anki's pane.
    """

    def __init__(self, main_window, dock, view, *, enabled=False, save_preference=None,
                 state_changed=None, on_close=None):
        super().__init__(dock)
        self.main = main_window
        self.dock = dock
        self.active = False
        self._layout = None
        self._web = None
        self._web_was_hidden = False
        self._toolbar = None
        self._toolbar_was_hidden = False
        self.save_preference = save_preference
        self.state_changed = state_changed
        self.on_close = on_close
        self.enabled = bool(enabled)
        self.available = False
        self._title_bar = None
        self._footer = None
        self._hidden_central_widget = None
        self.host = view
        dock.setWidget(self.host)

    @property
    def using_dock_tabs(self) -> bool:
        return self._hidden_central_widget is not None

    def _target_layout(self):
        web = getattr(self.main, 'web', None)
        bottom = getattr(self.main, 'bottomWeb', None)
        if web is None or bottom is None:
            return None
        parent = web.parentWidget()
        layout = parent.layout() if parent is not None else None
        if not isinstance(layout, QVBoxLayout) or layout.indexOf(web) < 0:
            return None
        current = getattr(self.main, '_incremento_document_focus', None)
        footer_in_status_bar = current is not None and current._footer is not None and layout is current._layout
        if not footer_in_status_bar and layout.indexOf(bottom) <= layout.indexOf(web):
            return None
        return layout

    def set_split_footer(self, enabled: bool) -> None:
        """Keep Anki's existing bottom web view across the full dock layout."""
        if not self.active or enabled == (self._footer is not None):
            return
        bottom = self.main.bottomWeb
        visible = not bottom.isHidden()
        if enabled:
            index = self._layout.indexOf(bottom)
            if index < 0:
                return
            bar = self.main.findChild(QStatusBar, options=Qt.FindChildOption.FindDirectChildrenOnly)
            if bar is None:
                bar = self.main.statusBar()
                bar.setSizeGripEnabled(False)
                previously_visible = None  # Incremento owns this temporary status bar.
            else:
                previously_visible = not bar.isHidden()
            # The focus title and reader may be inserted before the web view.
            self._footer = bar, index - self._layout.indexOf(self._web), previously_visible
            self._layout.removeWidget(bottom)
            bar.addPermanentWidget(bottom, 1)
            bar.show()
        else:
            bar, offset, previously_visible = self._footer
            self._footer = None
            bar.removeWidget(bottom)
            self._layout.insertWidget(self._layout.indexOf(self._web) + offset, bottom)
            if previously_visible is None:
                self.main.setStatusBar(None)
                # Exclude the retired bar from the next lookup before Qt deletes it.
                bar.setParent(None)
            elif not previously_visible:
                bar.hide()
        bottom.setVisible(visible)

    def present(self, *, eligible: bool, title: str) -> None:
        self.dock.setWindowTitle(title)
        self.available = eligible and self._target_layout() is not None
        if self.available and self.enabled:
            self._enter()
        else:
            self._restore()
        if not self.active:
            self.dock.show()
            self.dock.raise_()
        self._notify()

    def request_enabled(self, enabled: bool) -> None:
        """Commit a toolbar request before changing layout or its pressed state."""
        if not self.available:
            return
        if self.save_preference is not None and not self.save_preference(enabled):
            self._notify()
            return
        self.set_enabled(enabled)

    def _notify(self) -> None:
        if self.state_changed is not None:
            self.state_changed()

    def set_enabled(self, enabled: bool) -> None:
        """Apply a preference already saved by Settings or loaded on reopening."""
        self.enabled = bool(enabled)
        if self.available:
            self._apply_enabled(bool(enabled))
        self._notify()

    def _apply_enabled(self, enabled: bool) -> None:
        if enabled and self.available:
            self._enter()
        else:
            self._restore()
            self.dock.show()

    def _enter(self) -> None:
        if self.active:
            return
        layout = self._target_layout()
        if layout is None:
            return
        previous = getattr(self.main, '_incremento_document_focus', None)
        if previous is not None and previous is not self:
            previous.stop()
        self.main._incremento_document_focus = self
        web = self.main.web
        self._layout, self._web = layout, web
        self._web_was_hidden = web.isHidden()
        web.installEventFilter(self)
        self._toolbar = getattr(self.main, 'toolbarWeb', None)
        if self._toolbar is not None:
            self._toolbar_was_hidden = self._toolbar.isHidden()
            self._toolbar.installEventFilter(self)
            # Anki's toolbar hide()/show() only change its HTML appearance.
            # Hide the widget itself to reclaim the space above the reader.
            self._toolbar.setVisible(False)
        self.active = True
        central = self.main.centralWidget()
        if (web.parentWidget() is central and not self.dock.isFloating()
                and any(not dock.isHidden() for dock in self.main.tabifiedDockWidgets(self.dock))):
            # Keep the native tab group intact. Qt can expand the whole group
            # across Anki once its ordinary central area is hidden.
            self._hidden_central_widget = central
            self._central_was_hidden = central.isHidden()
            self.set_split_footer(True)
            web.hide()
            central.hide()
            return
        # Moving the content is not a reader-close event. In particular, do not
        # clear the document identity, bridge nonce, progress or reading timer.
        with QSignalBlocker(self.dock):
            self.dock.setWidget(None)
            parent = web.parentWidget()
            workspace = getattr(self.main, '_incremento_workspace_layouts', None)
            if self._title_bar is None and workspace is not None:
                workspace.enable_dragging()
                self._title_bar = workspace._drag.create_focus_title_bar(self.dock, self._close)
            if self._title_bar is not None:
                self._title_bar.setParent(parent)
                layout.insertWidget(layout.indexOf(web), self._title_bar)
                self._title_bar.show()
            self.host.setParent(parent)
            layout.insertWidget(layout.indexOf(web), self.host, 1)
            web.hide()
            self.dock.hide()
            self.host.show()

    def eventFilter(self, watched, event):
        # Anki's asynchronous render/fade callbacks may show these widgets
        # again after focus was entered. Keep the reader's space exclusive
        # until restoration; the reviewer answer bar remains independent.
        if (self.active and (watched is self._web or watched is self._toolbar)
                and event.type() == QEvent.Type.Show):
            watched.hide()
            return True
        return super().eventFilter(watched, event)

    def _restore(self) -> None:
        if not self.active:
            return
        self.set_split_footer(False)
        self.active = False
        self._web.removeEventFilter(self)
        if self._toolbar is not None:
            self._toolbar.removeEventFilter(self)
        if getattr(self.main, "_incremento_document_focus", None) is self:
            self.main._incremento_document_focus = None
        if self._hidden_central_widget is not None:
            self._hidden_central_widget.setVisible(not self._central_was_hidden)
            self._hidden_central_widget = None
        else:
            with QSignalBlocker(self.dock):
                if self._title_bar is not None:
                    self._layout.removeWidget(self._title_bar)
                    self._title_bar.hide()
                    self._title_bar.setParent(self.dock)
                self._layout.removeWidget(self.host)
                self.host.hide()
                self.dock.setWidget(self.host)
                self.host.show()
        self._web.setVisible(not self._web_was_hidden)
        if self._toolbar is not None:
            self._toolbar.setVisible(not self._toolbar_was_hidden)
        self._layout = self._web = None
        self._toolbar = None

    def stop(self, *, reset: bool = False) -> None:
        self._restore()
        self.available = False
        if reset:
            self.enabled = False
        self._notify()

    def _close(self) -> None:
        if self.dock.close():
            self.stop()
            # The hidden dock does not emit visibilityChanged on close.
            if self.on_close is not None:
                self.on_close()

    def is_visible(self) -> bool:
        return self.host.isVisible() if self.active else self.dock.isVisible()

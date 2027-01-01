"""Exercise focus layout with real, offscreen Qt and synthetic review controls."""
import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent

import pytest


@pytest.mark.parametrize("focused", [False, True], ids=["split", "focus"])
@pytest.mark.parametrize("next_model", ["Basic", "Incremento EPUB"], ids=["ordinary", "epub"])
def test_add_cards_reviewer_refresh_keeps_pdf_until_another_reader_takes_over(focused, next_model):
    script = dedent('''
        import sys, types
        from pathlib import Path
        from runpy import run_path
        from unittest.mock import patch
        from PyQt6 import QtCore, QtWidgets
        from PyQt6.QtCore import QEventLoop, QTimer, Qt
        from PyQt6.QtWidgets import QApplication, QDockWidget, QLabel, QMainWindow, QVBoxLayout, QWidget

        root = Path.cwd()
        run_path(str(root / 'tests/conftest.py'))
        pdf = run_path(str(root / 'tests/test_pdf_dock.py'))['pdf_dock']
        qt = types.ModuleType('aqt.qt')
        for module in (QtCore, QtWidgets):
            for name in dir(module):
                setattr(qt, name, getattr(module, name))
        with patch.dict(sys.modules, {'aqt.qt': qt}):
            from frontend.pdf_focus_mode import PdfFocusMode

        app = QApplication(['pdf-add-refresh-test'])
        main = QMainWindow()
        main.resize(1000, 700)
        main.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        main.setCentralWidget(QWidget())
        layout = QVBoxLayout(main.centralWidget())
        main.web = QLabel('Synthetic ordinary question')
        main.bottomWeb = QLabel('Answer controls')
        layout.addWidget(main.web, 1)
        layout.addWidget(main.bottomWeb)
        dock = QDockWidget('PDF', main)
        main.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        view = QLabel('Synthetic PDF page')
        page = types.SimpleNamespace(runJavaScript=lambda _script: None)
        dock._view = types.SimpleNamespace(page=lambda: page)
        focused = sys.argv[1] == 'True'
        mode = PdfFocusMode(main, dock, view, enabled=focused)
        dock._pdf_focus_mode = mode
        regular_note = types.SimpleNamespace(id=6, mid=1, fields=['Synthetic item'])
        next_model = sys.argv[2]
        collection = types.SimpleNamespace(get_note=lambda _nid: regular_note,
                                           models=types.SimpleNamespace(get=lambda _mid: {'name': next_model}))
        source_card = types.SimpleNamespace(id=42, nid=5)
        regular_card = types.SimpleNamespace(id=43, nid=6)
        main.reviewer = types.SimpleNamespace(card=source_card)
        main.col = collection
        stopped, visibility = [], []

        with patch.multiple(pdf, mw=main, _pdf_dock=dock, _current_pdf_card_id=42,
                            _current_pdf_filename='synthetic.pdf', _active_profile=lambda: 'TestProfile',
                            _add_card_source_for_new_note=lambda: 'pdf', _cb_pdf_view_stopped=stopped.append,
                            get_page=lambda *a: 1, _extract_pdf_reference_from_note=lambda _note: {},
                            add_pdf_card_source=lambda *a, **kw: None,
                            _reconcile_pdf_page_sources=lambda *a: ([], {}), _push_pdf_highlights=lambda *a: None,
                            QTimer=QTimer):
            main.show()
            mode.present(eligible=True, title='PDF')
            app.processEvents()
            dock.visibilityChanged.connect(visibility.append)

            # Anki runs the Add success hook before its operation notification
            # refreshes the reviewer question in the same event-loop turn.
            pdf.on_add_cards_did_add_note(regular_note)
            main.reviewer.card = regular_card
            pdf.on_pdf_question_shown(regular_card)
            if next_model == 'Basic':
                assert view.isVisible() and mode.active == focused
                assert main.web.isHidden() == focused
                assert not visibility and not stopped

                loop = QEventLoop()
                QTimer.singleShot(0, loop.quit)
                loop.exec()
                pdf.on_pdf_question_shown(types.SimpleNamespace(id=44, nid=7))
            assert not view.isVisible() and not mode.active
            assert main.web.isVisible() and stopped == [42]
        main.close()
    ''')
    result = subprocess.run(
        [sys.executable, '-c', script, str(focused), next_model], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}, capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("floating", [False, True])
@pytest.mark.parametrize("reviewing", [False, True], ids=['decks', 'review'])
def test_pdf_focus_toggle_preserves_review_controls_and_restores_card_layout(floating, reviewing):
    script = dedent('''
        import ast, sys, types
        from pathlib import Path
        from PyQt6 import QtCore, QtWidgets
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication, QDockWidget, QLabel, QMainWindow, QPushButton, QVBoxLayout, QWidget
        qt = types.ModuleType('aqt.qt')
        for module in (QtCore, QtWidgets):
            for name in dir(module):
                setattr(qt, name, getattr(module, name))
        sys.modules['aqt'] = types.ModuleType('aqt')
        sys.modules['aqt.qt'] = qt
        from frontend.pdf_focus_mode import PdfFocusMode

        app = QApplication(['pdf-focus-test'])
        main = QMainWindow()
        main.state = 'review' if REVIEWING else 'deckBrowser'
        main.resize(1200, 800)
        main.setCentralWidget(QWidget())
        main.mainLayout = QVBoxLayout(main.centralWidget())
        main.mainLayout.setContentsMargins(0, 0, 0, 0)
        main.toolbarWeb = QLabel('Decks / Add / Browse / Stats / Sync')
        main.mainLayout.addWidget(main.toolbarWeb)
        main.web = QLabel('Synthetic flashcard' if REVIEWING else 'Deck list')
        main.web.setMinimumWidth(400)
        main.mainLayout.addWidget(main.web, 1)
        main.bottomWeb = QPushButton('Show Answer / Good')
        main.bottomWeb.setVisible(REVIEWING)
        main.mainLayout.addWidget(main.bottomWeb)
        answered = []
        main.bottomWeb.clicked.connect(lambda: answered.append(True))
        dock = QDockWidget('PDF', main)
        dock.setObjectName('pdf')
        view = QLabel('Synthetic document')
        main.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        mode = PdfFocusMode(main, dock, view)
        dock._pdf_focus_mode = mode
        assert dock.widget() is view, 'The dock must keep the original reader widget'
        dock.setFloating(FLOATING)
        main.show()
        dock.show()
        app.processEvents()
        initial_area = main.dockWidgetArea(dock)
        hidden_events = []
        dock.visibilityChanged.connect(hidden_events.append)

        # Exercise the actual reader-opening adapter too: the Decks regression
        # was its review-only gate, not the Qt layout itself.
        function = next(n for n in ast.parse(Path('frontend/pdf_dock.py').read_text()).body
                        if isinstance(n, ast.FunctionDef) and n.name == '_present_pdf_reader')
        namespace = {'mw': main, '_pdf_dock': dock, 'PDF_NOTE_TYPE': 'PDF',
                     'configured_pdf_focus_mode': lambda: False,
                     'pdf_display_label_from_filename': lambda filename, **kw: filename}
        exec(compile(ast.Module(body=[function], type_ignores=[]), 'frontend/pdf_dock.py', 'exec'), namespace)
        namespace['_present_pdf_reader'](55, {'Title': 'Research <paper>'}, 'synthetic.pdf')
        assert mode.available, 'Focus must be usable on Decks as well as during review'
        assert not mode.active
        assert main.toolbarWeb.isVisible()
        mode.request_enabled(not mode.enabled)
        app.processEvents()
        assert mode.active and mode.is_visible()
        assert main.web.isHidden()
        assert main.toolbarWeb.isHidden(), 'Focus must hide the top navigation bar'
        assert main.bottomWeb.isVisible() == REVIEWING
        assert view.isVisible()
        assert dock.windowTitle() == 'Research <paper>'
        assert view.width() >= main.width() - 10, 'The PDF must take the full window width, with no left card column'
        assert view.mapTo(main.centralWidget(), view.rect().topLeft()).y() == 0, 'The hidden toolbar must leave no empty strip'
        if REVIEWING:
            assert view.mapTo(main, view.rect().bottomLeft()).y() < main.bottomWeb.mapTo(main, main.bottomWeb.rect().topLeft()).y()
        assert hidden_events == [], 'Moving the live reader must not signal a closed PDF'
        main.bottomWeb.click()
        assert answered == [True]

        # Anki refreshes/fades its web views after asynchronous deck/reviewer
        # renders. Those later shows must not reveal a second pane under the PDF.
        for _ in range(3):
            main.web.show()
            main.toolbarWeb.show()
            app.processEvents()
            assert main.web.isHidden(), 'Anki refresh must not uncover the deck list below the reader'
            assert main.toolbarWeb.isHidden()
            assert view.isVisible() and main.bottomWeb.isVisible() == REVIEWING

        # Repeated PDF questions/reloads must not duplicate the embedded viewer.
        mode.present(eligible=True, title='Next PDF')
        mode.present(eligible=True, title='Next PDF')
        assert main.toolbarWeb.isHidden()
        assert main.mainLayout.count() == 4
        mode.request_enabled(not mode.enabled)
        app.processEvents()
        assert not mode.active and main.web.isVisible()
        assert main.toolbarWeb.isVisible()
        assert dock.isVisible() and dock.isFloating() == FLOATING
        assert main.dockWidgetArea(dock) == initial_area
        assert dock.widget() is view
        assert main.mainLayout.count() == 3
        main.web.hide()
        main.web.show()
        assert main.web.isVisible(), 'Leaving focus must release ordinary Anki visibility control'

        mode.request_enabled(not mode.enabled)
        # A regular flashcard, ending review, or closing the reader restores it.
        mode.stop()
        dock.hide()
        app.processEvents()
        assert main.web.isVisible() and main.bottomWeb.isVisible() == REVIEWING
        assert main.toolbarWeb.isVisible()
        assert not mode.active and not mode.is_visible()
        assert mode.enabled, 'Remember focus for the next PDF'
        mode.present(eligible=False, title='Reader unavailable')
        app.processEvents()
        assert main.web.isVisible() and not mode.active
        assert main.toolbarWeb.isVisible()
        assert not mode.available
        mode.present(eligible=True, title='Return to PDF')
        assert mode.active
        # Profile changes retire the embedded widget; the saved setting remains separate.
        mode.stop(reset=True)
        dock.hide()
        assert main.web.isVisible() and not mode.enabled
        assert main.toolbarWeb.isVisible()
        assert main.mainLayout.count() == 3
        main.close()
    ''').replace('FLOATING', repr(floating)).replace('REVIEWING', repr(reviewing))
    result = subprocess.run(
        [sys.executable, '-c', script], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}, capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize('reader', ['pdf', 'epub'])
def test_focused_reader_keeps_workspace_title_and_controls_at_the_top(reader):
    script = dedent('''
        import sys, types
        from unittest.mock import patch
        from PyQt6 import QtCore, QtGui, QtWidgets
        from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
        from PyQt6.QtWidgets import (
            QApplication, QDialog, QDockWidget, QLabel, QListWidget, QMainWindow,
            QStatusBar, QToolButton, QVBoxLayout, QWidget,
        )
        qt = types.ModuleType('aqt.qt')
        for module in (QtCore, QtGui, QtWidgets):
            for name in dir(module):
                setattr(qt, name, getattr(module, name))
        sys.modules['aqt'] = types.ModuleType('aqt')
        sys.modules['aqt.qt'] = qt
        from frontend.pdf_focus_mode import PdfFocusMode
        from frontend.workspace import WorkspaceLayouts
        from backend.i18n import t

        app = QApplication([])
        main = QMainWindow()
        main.resize(900, 700)
        main.setCentralWidget(QWidget())
        layout = QVBoxLayout(main.centralWidget())
        main.web, main.bottomWeb = QLabel('Card'), QLabel('Answers')
        layout.addWidget(main.web, 1)
        layout.addWidget(main.bottomWeb)
        reader = sys.argv[1]
        dock = QDockWidget(main)
        dock.setObjectName('incremento_' + reader + '_dock')
        main.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        if reader == 'epub':
            dock.setFloating(True)
        view = QLabel('Live reader')
        closed = []
        mode = PdfFocusMode(main, dock, view, enabled=True, on_close=lambda: closed.append('reader closed'))
        setattr(dock, '_' + reader + '_focus_mode', mode)
        workspace = WorkspaceLayouts(main)
        sources = []
        workspace.open_content = sources.append
        workspace.enable_dragging()
        main.show()

        mode.present(eligible=True, title='Read <this> document')
        app.processEvents()
        title_bar = layout.itemAt(0).widget()
        assert title_bar is not view, 'A title bar must appear above the focused reader'
        assert title_bar.isVisible() and layout.itemAt(1).widget() is view
        assert title_bar.geometry().bottom() < view.geometry().top()
        assert title_bar.findChild(QLabel).text() == 'Read <this> document'
        assert title_bar.findChild(QLabel).textFormat() == Qt.TextFormat.PlainText
        assert main.bottomWeb.isVisible()
        assert dock.isHidden()

        mode.present(eligible=True, title='Next document')
        assert title_bar.findChild(QLabel).text() == 'Next document'
        buttons = {button.accessibleName(): button for button in title_bar.findChildren(QToolButton)}
        assert list(buttons) == [
            t('workspace_new_tab'), t('workspace_switch_tabs'), t('workspace_float'), t('workspace_close'),
        ]
        buttons[t('workspace_new_tab')].click()
        assert sources == [dock]
        side = QDockWidget('Second document', main)
        side.setObjectName('incremento_pdf_reference_test')
        side_view = QLabel('Another live reader')
        side.setWidget(side_view)
        assert workspace.place_opened_pane(side, dock, beside=True)
        app.processEvents()
        assert mode.active and view.isVisible() and main.bottomWeb.isVisible()
        assert side.isVisible() and side.x() > view.x()
        assert not side.isFloating() and not side_view.visibleRegion().isEmpty()
        assert side_view.mapTo(main, QPoint()).x() > view.mapTo(main, QPoint()).x()
        assert main.bottomWeb.width() >= main.width() - 24, 'Deck and reviewer controls span both panes'
        mode.present(eligible=True, title='Next document')
        assert mode.active
        assert workspace.restore()
        app.processEvents()
        assert mode.active and side.isFloating() and side.isVisible()
        assert main.centralWidget().width() == main.width()
        assert main.bottomWeb.parentWidget() is main.centralWidget()
        assert main.findChild(QStatusBar) is None, 'The temporary focus status bar must be removed'
        assert workspace.place_opened_pane(side, dock, beside=True)
        app.processEvents()
        side.close()
        app.processEvents()
        assert main.centralWidget().width() == main.width()
        assert main.bottomWeb.parentWidget() is main.centralWidget()

        tab = QDockWidget('New document tab', main)
        tab.setObjectName('incremento_pdf_reference_tab')
        tab_view = QLabel('Live new tab')
        tab.setWidget(tab_view)
        assert workspace.place_opened_pane(tab, dock, beside=False)
        app.processEvents()
        assert mode.active and not main.web.isVisible()
        assert tab in main.tabifiedDockWidgets(dock)
        assert not tab_view.visibleRegion().isEmpty() and tab_view.width() >= main.width() - 24
        assert main.bottomWeb.isVisible() and main.bottomWeb.width() >= main.width() - 24
        assert workspace._tabs.select(dock)
        app.processEvents()
        assert not view.visibleRegion().isEmpty() and view.width() >= main.width() - 24
        assert workspace._tabs.select(tab)
        app.processEvents()
        assert not tab_view.visibleRegion().isEmpty() and mode.active
        mode.request_enabled(False)
        app.processEvents()
        assert main.web.isVisible() and main.bottomWeb.parentWidget() is main.centralWidget()
        assert tab in main.tabifiedDockWidgets(dock)
        mode.request_enabled(True)
        app.processEvents()
        assert mode.active and not main.web.isVisible()
        assert not tab_view.visibleRegion().isEmpty() and tab_view.width() >= main.width() - 24
        tab.close()
        app.processEvents()
        assert mode.active and not main.web.isVisible()
        assert workspace.restore()
        app.processEvents()
        assert mode.active and dock.isHidden() and layout.itemAt(1).widget() is view

        opened = []
        def choose_current(dialog):
            listing = dialog.findChild(QListWidget)
            opened.append([listing.item(i).text() for i in range(listing.count())])
            return QDialog.DialogCode.Accepted
        with patch.object(QDialog, 'exec', choose_current):
            buttons[t('workspace_switch_tabs')].click()
        assert len(opened) == 1 and len(opened[0]) == 1
        assert opened[0][0].startswith('Next document')
        assert mode.active and dock.isHidden()

        buttons[t('workspace_float')].click()
        app.processEvents()
        assert not mode.active and dock.isFloating() and dock.isVisible()
        assert dock.widget() is view and main.web.isVisible()
        assert layout.count() == 2 and not title_bar.isVisible()
        assert workspace.restore()
        app.processEvents()
        assert mode.active and title_bar.isVisible()

        start = title_bar.mapToGlobal(QPoint(12, title_bar.height() // 2))
        target = start + QPoint(100, 40)
        def mouse(bar, kind, position, button, pressed):
            event = QtGui.QMouseEvent(kind, QPointF(bar.mapFromGlobal(position)), QPointF(position),
                                      button, pressed, Qt.KeyboardModifier.NoModifier)
            QApplication.sendEvent(bar, event)
        left = Qt.MouseButton.LeftButton
        no_button = Qt.MouseButton.NoButton
        with patch.object(workspace._drag, '_drop_target', return_value=None):
            mouse(title_bar, QEvent.Type.MouseButtonPress, start, left, left)
            mouse(title_bar, QEvent.Type.MouseMove, target, no_button, left)
            normal_bar = dock.titleBarWidget()
            assert dock.isFloating() and normal_bar.isVisible() and not title_bar.isVisible()
            mouse(normal_bar, QEvent.Type.MouseButtonRelease, target, left, no_button)
        assert workspace.restore() and mode.active
        assert layout.itemAt(0).widget() is title_bar

        buttons[t('workspace_close')].click()
        app.processEvents()
        assert not mode.is_visible() and not mode.available
        assert dock.isHidden() and dock.widget() is view
        assert layout.count() == 2 and main.web.isVisible() and main.bottomWeb.isVisible()
        assert closed == ['reader closed']
        assert mode.enabled, 'Closing keeps the saved focus preference'
        assert main.findChild(QStatusBar) is None

        existing_bar = main.statusBar()
        existing_bar.hide()
        mode.present(eligible=True, title='Reopened document')
        mode.set_split_footer(True)
        assert main.bottomWeb.parentWidget() is existing_bar
        mode.stop()
        assert main.bottomWeb.parentWidget() is main.centralWidget()
        assert main.findChild(QStatusBar) is existing_bar and existing_bar.isHidden()
        main.setStatusBar(None)
        main.close()
        from PyQt6 import sip
        sip.delete(main)
    ''')
    result = subprocess.run(
        [sys.executable, '-c', script, reader], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}, capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize('toolbar_hidden', [False, True], ids=['visible-toolbar', 'hidden-toolbar'])
def test_saved_focus_button_restores_after_recreation_and_failed_save_keeps_layout(toolbar_hidden):
    script = dedent('''
        import sys, types
        from PyQt6 import QtCore, QtWidgets
        from PyQt6.QtWidgets import QApplication, QDockWidget, QLabel, QMainWindow, QVBoxLayout, QWidget
        qt = types.ModuleType('aqt.qt')
        for module in (QtCore, QtWidgets):
            for name in dir(module): setattr(qt, name, getattr(module, name))
        sys.modules['aqt'] = types.ModuleType('aqt')
        sys.modules['aqt.qt'] = qt
        from frontend.pdf_focus_mode import PdfFocusMode
        app = QApplication(['saved-pdf-focus-test'])
        saved = [False]
        states = []
        def save(enabled):
            saved[0] = enabled
            return True
        main = QMainWindow()
        main.setCentralWidget(QWidget())
        layout = QVBoxLayout(main.centralWidget())
        main.toolbarWeb = QLabel('Navigation')
        layout.addWidget(main.toolbarWeb)
        main.toolbarWeb.setVisible(not TOOLBAR_HIDDEN)
        main.web = QLabel('Card')
        main.bottomWeb = QLabel('Answers')
        layout.addWidget(main.web)
        layout.addWidget(main.bottomWeb)
        def create():
            dock = QDockWidget('PDF', main)
            main.addDockWidget(QtCore.Qt.DockWidgetArea.RightDockWidgetArea, dock)
            mode = PdfFocusMode(main, dock, QLabel('PDF'), enabled=saved[0], save_preference=save)
            mode.state_changed = lambda: states.append((mode.enabled, mode.available))
            return mode
        mode = create()
        main.show()
        mode.present(eligible=True, title='PDF')
        mode.request_enabled(not mode.enabled)
        assert saved == [True] and mode.active
        assert main.toolbarWeb.isHidden()
        assert states[-1] == (True, True)
        mode.stop(reset=True)
        mode.dock.hide()
        assert main.toolbarWeb.isHidden() == TOOLBAR_HIDDEN
        assert saved == [True], 'Closing a profile must not clear the saved choice'
        restored = create()
        restored.present(eligible=True, title='PDF')
        assert restored.enabled and restored.active and main.web.isHidden()
        assert main.toolbarWeb.isHidden()
        restored.save_preference = lambda enabled: False
        restored.request_enabled(not restored.enabled)
        assert restored.active and restored.enabled and main.web.isHidden()
        assert main.toolbarWeb.isHidden()
        assert states[-1] == (True, True)
        restored.save_preference = save
        restored.request_enabled(not restored.enabled)
        assert saved == [False] and not restored.active and main.web.isVisible()
        assert main.toolbarWeb.isHidden() == TOOLBAR_HIDDEN
        restored.stop(reset=True)
        restored.dock.hide()
        restored = create()
        restored.present(eligible=True, title='PDF')
        assert not restored.enabled and not restored.active and main.web.isVisible()
        assert main.toolbarWeb.isHidden() == TOOLBAR_HIDDEN
        # Settings changes update the same button without writing it a second time.
        restored.set_enabled(True)
        assert restored.active and saved == [False]
        assert main.toolbarWeb.isHidden()
        assert states[-1] == (True, True)
        restored.stop()
        assert main.toolbarWeb.isHidden() == TOOLBAR_HIDDEN
        main.close()
    ''').replace('TOOLBAR_HIDDEN', repr(toolbar_hidden))
    result = subprocess.run([sys.executable, '-c', script], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stdout + result.stderr


def test_pdf_focus_keeps_the_live_webengine_document_and_selection():
    script = dedent('''
        import sys, types
        from PyQt6 import QtCore, QtWidgets
        from PyQt6.QtCore import QCoreApplication, QEvent, QEventLoop, QTimer, Qt
        from PyQt6.QtQuick import QQuickWindow, QSGRendererInterface
        from PyQt6.QtWidgets import QApplication, QDockWidget, QMainWindow, QPushButton, QVBoxLayout, QWidget
        from PyQt6.QtWebEngineWidgets import QWebEngineView
        from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
        qt = types.ModuleType('aqt.qt')
        for module in (QtCore, QtWidgets):
            for name in dir(module):
                setattr(qt, name, getattr(module, name))
        sys.modules['aqt'] = types.ModuleType('aqt')
        sys.modules['aqt.qt'] = qt
        from frontend.pdf_focus_mode import PdfFocusMode
        QQuickWindow.setGraphicsApi(QSGRendererInterface.GraphicsApi.Software)
        app = QApplication(['pdf-focus-webengine-test'])
        profile = QWebEngineProfile()
        page = QWebEnginePage(profile)
        # Dispatch the first load from Qt's event loop before attaching the
        # standalone page to the headless dock's view.
        loop = QEventLoop()
        loads = []
        page.loadFinished.connect(lambda ok: (loads.append(ok), loop.quit()))
        timeout = QTimer()
        timeout.setSingleShot(True)
        timeout.timeout.connect(loop.quit)
        timeout.start(8000)
        QTimer.singleShot(0, lambda: page.setHtml('<p id="excerpt">Selected PDF text</p>'))
        loop.exec()
        assert loads == [True]
        timeout.stop()

        main = QMainWindow()
        main.resize(1000, 700)
        main.setCentralWidget(QWidget())
        layout = QVBoxLayout(main.centralWidget())
        main.web = QWidget()
        main.bottomWeb = QPushButton('Answer')
        layout.addWidget(main.web, 1)
        layout.addWidget(main.bottomWeb)
        dock = QDockWidget('PDF', main)
        main.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        view = QWebEngineView()
        view.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        view.setPage(page)
        mode = PdfFocusMode(main, dock, view)
        mode.present(eligible=True, title='Synthetic document')

        def js(code):
            values = []
            pending = QEventLoop()
            timer = QTimer()
            timer.setSingleShot(True)
            timer.timeout.connect(pending.quit)
            timer.start(5000)
            page.runJavaScript(code, lambda value: (values.append(value), pending.quit()))
            pending.exec()
            assert values, 'WebEngine did not respond'
            return values[0]
        js('window.readerToken = "preserved"; const r=document.createRange();'
           'r.selectNodeContents(document.getElementById("excerpt"));'
           'getSelection().removeAllRanges(); getSelection().addRange(r);')
        for enabled in (True, False):
            mode.request_enabled(enabled)
            app.processEvents()
            assert mode.active is enabled
            assert view.page() is page
            assert js('[window.readerToken, getSelection().toString()]') == ['preserved', 'Selected PDF text']
            assert loads == [True], 'Changing focus must not reload the PDF page'
        main.close()
        # Retire Chromium in dependency order, before interpreter shutdown.
        # The profile owns browser storage and must outlive its page.
        page.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        profile.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        main.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    ''')
    result = subprocess.run(
        [sys.executable, '-X', 'faulthandler', '-c', script], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'minimal', 'QTWEBENGINE_DISABLE_SANDBOX': '1',
             'QTWEBENGINE_CHROMIUM_FLAGS': '--disable-gpu --disable-gpu-compositing --disable-software-rasterizer --use-gl=disabled'},
        capture_output=True, text=True, timeout=25,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_switching_pdf_and_epub_focus_restores_only_the_active_reader():
    script = dedent('''
        import sys, types
        from PyQt6 import QtCore, QtWidgets
        from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel, QDockWidget
        from PyQt6.QtCore import Qt
        qt = types.ModuleType('aqt.qt')
        for module in (QtCore, QtWidgets):
            for name in dir(module):
                setattr(qt, name, getattr(module, name))
        sys.modules['aqt'] = types.ModuleType('aqt')
        sys.modules['aqt.qt'] = qt
        from frontend.pdf_focus_mode import PdfFocusMode
        app = QApplication([])
        main = QMainWindow()
        host = QWidget()
        main.setCentralWidget(host)
        layout = QVBoxLayout(host)
        main.toolbarWeb = QLabel('Navigation')
        layout.addWidget(main.toolbarWeb)
        main.web, main.bottomWeb = QLabel('Card'), QLabel('Answers')
        layout.addWidget(main.web)
        layout.addWidget(main.bottomWeb)
        modes = []
        for label in ('PDF', 'EPUB'):
            dock = QDockWidget(label, main)
            main.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
            modes.append(PdfFocusMode(main, dock, QLabel(label), enabled=True))
        main.show()
        modes[0].present(eligible=True, title='PDF')
        assert main.toolbarWeb.isHidden()
        modes[1].present(eligible=True, title='EPUB')
        assert not modes[0].active and modes[1].active
        assert main.web.isHidden() and not main.bottomWeb.isHidden()
        assert main.toolbarWeb.isHidden()
        assert layout.count() == 4
        modes[0].stop()  # A later old-reader hook must not uncover the card.
        assert main.web.isHidden()
        assert main.toolbarWeb.isHidden()
        main.web.show()
        main.toolbarWeb.show()
        assert main.web.isHidden() and main.toolbarWeb.isHidden()
        modes[1].stop()
        assert not main.web.isHidden() and layout.count() == 3
        assert main.toolbarWeb.isVisible()
        main.web.hide()
        main.web.show()
        assert main.web.isVisible(), 'Neither retired reader may suppress Anki after leaving focus'
    ''')
    result = subprocess.run([sys.executable, '-c', script], cwd=Path(__file__).resolve().parents[1],
                            env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'},
                            capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stdout + result.stderr

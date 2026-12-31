"""Study statistics follow the focused content in an isolated Qt application."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def test_study_clock_excludes_other_anki_windows_and_nonstudy_panes():
    script = dedent("""
        import ast
        from pathlib import Path
        from types import SimpleNamespace

        from aqt import gui_hooks
        from aqt.qt import QApplication, QDialog, QDockWidget, QEvent, QLineEdit, QMainWindow, QObject, Qt, QWindow
        from PyQt6.QtTest import QTest

        from backend.study_focus import CardTimer, ReadingTimer, StudyClock

        app = QApplication([])
        now = 0.0
        _study_clock = StudyClock(lambda: now)
        _video_study_clock = StudyClock(lambda: now)
        _reading_timer = ReadingTimer(lambda: now)
        _card_timer = CardTimer(lambda: now)
        _timer_mod = SimpleNamespace(reset_reading_timer=_reading_timer.reset)

        mw = QMainWindow()
        mw.col = object()
        mw.state = "review"
        mw.web = QLineEdit()
        mw.setCentralWidget(mw.web)
        mw.show()

        browser = QDialog(mw)
        browser_field = QLineEdit(browser)
        editor = QDockWidget(mw)
        editor.setObjectName("incremento_add_card_dock")
        editor_field = QLineEdit()
        editor.setWidget(editor_field)
        mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, editor)

        reader = QDockWidget(mw)
        reader.setObjectName("incremento_pdf_dock")
        pdf = QLineEdit()
        reader.setWidget(pdf)
        mw.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, reader)

        def focus(window, widget):
            window.show()
            window.activateWindow()
            app.processEvents()
            widget.setFocus()
            app.processEvents()
            assert app.focusWidget() is widget

        focus(mw, mw.web)
        tree = ast.parse(Path("__init__.py").read_text())
        register = next(node for node in tree.body
                        if isinstance(node, ast.FunctionDef) and node.name == "_register_study_focus")
        exec(compile(ast.Module(body=[register], type_ignores=[]), "__init__.py", "exec"), globals())
        _register_study_focus()
        _card_timer.start("Basic", focused=_study_clock.has_focus)
        assert _study_clock.focused
        assert not _video_study_clock.focused

        now += 5
        focus(browser, browser_field)
        assert not _study_clock.focused, "a separate Anki window must pause study statistics"
        now += 30
        browser.close()
        focus(mw, editor_field)
        assert not _study_clock.focused, "a docked editor must pause study statistics"
        now += 20
        assert _card_timer.elapsed == 5
        focus(mw, pdf)
        assert _study_clock.focused

        now += 3
        reader.setFloating(True)
        focus(reader, pdf)
        assert _study_clock.focused, "a floating PDF remains a study pane"
        now += 4
        reader.showMinimized()
        app.processEvents()
        assert not _study_clock.focused
        now += 10

        focus(mw, mw.web)
        assert _study_clock.focused
        now += 2
        mw.state = "deckBrowser"
        gui_hooks.state_did_change(mw.state, "review")
        assert not _study_clock.focused, "the deck list reuses the reviewer webview"
        now += 15
        assert _study_clock.elapsed() == 14
        assert _reading_timer.reading_seconds == 7
        assert _card_timer.elapsed == 14

        # A reader in Focus mode replaces the central content outside review.
        document_host = QLineEdit()
        mw.setCentralWidget(document_host)
        mw._incremento_document_focus = SimpleNamespace(host=document_host)
        document_host.show()
        focus(mw, document_host)
        assert _study_clock.focused
        now += 3
        _register_study_focus()
        focus(browser, browser_field)
        assert not _study_clock.focused
        assert _study_clock.elapsed() == 17
        assert _reading_timer.reading_seconds == 10

        video = QDockWidget(mw)
        video.setObjectName("incremento_video_dock")
        player = QLineEdit()
        video.setWidget(player)
        mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, video)
        browser.close()
        focus(mw, player)
        assert _video_study_clock.focused
        now += 60
        assert not _study_clock.focused
        assert not _video_study_clock.focused
        now += 50
        QTest.keyClick(player, Qt.Key.Key_Space)
        assert _video_study_clock.focused_since == now
        now += 5
        focus(mw, document_host)
        assert _study_clock.focused
        assert not _video_study_clock.focused
        assert _study_clock.elapsed() == 82
        assert _reading_timer.reading_seconds == 10

        gui_hooks.profile_will_close()
        now += 5
        QTest.keyClick(document_host, Qt.Key.Key_Space)
        assert _reading_timer.reading_seconds == 0
        gui_hooks.profile_did_open()
        now += 5
        assert _reading_timer.reading_seconds == 5
    """)
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


def test_reading_reminder_opens_once_and_can_be_dismissed_in_qt():
    script = dedent("""
        import sys

        from aqt.qt import QApplication, QMainWindow, Qt
        from backend import config_service
        from backend.i18n import initialize_language
        from backend.study_focus import CardTimer, ReadingTimer
        from types import SimpleNamespace

        sys.modules["config_service"] = config_service
        from frontend import timer_widget

        app = QApplication([])
        initialize_language("en")
        window = QMainWindow()
        timer_widget.mw = window
        now = 0.0
        timer_widget.reading_timer = ReadingTimer(lambda: now)
        timer_widget.card_timer = CardTimer(lambda: now)
        toolbar_widget = timer_widget._TimerWidget(window)
        window.setCentralWidget(toolbar_widget)
        window.show()
        app.processEvents()
        display = toolbar_widget.reading_display
        assert display.geometry().top() > toolbar_widget._display.geometry().bottom()
        assert display.geometry().center().x() == toolbar_widget._display.geometry().center().x()
        assert display.font().bold() and toolbar_widget._display.font().bold()
        assert display.font().family() == toolbar_widget._display.font().family()
        assert display.font().pixelSize() == toolbar_widget._display.font().pixelSize() - 3
        timer_widget.reading_timer.set_reminder_minutes(1)
        timer_widget.reading_timer.set_focused(True)
        now = 59
        display.refresh()
        assert display._reminder is None
        now = 60
        display.refresh()
        reminder = display._reminder
        assert reminder.isVisible()
        assert reminder.windowModality() == Qt.WindowModality.NonModal
        assert "1-minute" in reminder.text()
        assert display.text() == "Reading 00:01:00"
        display.refresh()
        assert display._reminder is reminder
        display.dismiss_reminder()
        display.refresh()
        assert display._reminder is None

        timer_widget._timer_widget = toolbar_widget
        timer_widget.configure_card_timer({
            "card_reminder_seconds": 5, "card_reminder_note_types": ["Cloze"],
        })
        card = SimpleNamespace(note=lambda: SimpleNamespace(note_type=lambda: {"name": "Cloze"}))
        timer_widget.on_timer_question_shown(card)
        assert display.text() == "Reading 00:00:00"
        now = 64
        display.refresh()
        assert display.text() == "Reading 00:00:04"
        assert display._reminder is None
        now = 65
        display.refresh()
        card_reminder = display._reminder
        assert "5 seconds" in card_reminder.text()
        choices = {button.text(): button for button in card_reminder.buttons()}
        assert set(choices) == {"Reset to zero", "Continue", "Snooze 3 min", "Snooze 5 min", "Snooze 10 min"}
        assert card_reminder.defaultButton() is choices["Continue"]
        choices["Reset to zero"].click()
        assert display._reminder is None
        assert display.text() == "Reading 00:00:00"
        now = 69
        display.refresh()
        assert display._reminder is None
        now = 70
        display.refresh()
        assert display._reminder is not None
        display._reminder.defaultButton().click()
        assert display.text() == "Reading 00:00:05"
        now = 76
        display.refresh()
        assert display.text() == "Reading 00:00:11"
        assert display._reminder is None

        timer_widget.on_timer_question_shown(card)
        now = 81
        display.refresh()
        choices = {button.text(): button for button in display._reminder.buttons()}
        choices["Snooze 3 min"].click()
        assert display._reminder is None
        assert display.text() == "Reading 00:00:05"
        now = 260
        display.refresh()
        assert display._reminder is None
        now = 261
        display.refresh()
        assert display._reminder is not None
        assert display.text() == "Reading 00:01:00"
        timer_widget.timer_on_card_answered(None, card, 3)
        display.refresh()
        assert display._reminder is None
        assert display.text() == "Reading 00:01:00"

        basic = SimpleNamespace(note=lambda: SimpleNamespace(note_type=lambda: {"name": "Basic"}))
        timer_widget.on_timer_question_shown(basic)
        assert display.text() == "Reading 00:00:00"
        now = 267
        display.refresh()
        assert display.text() == "Reading 00:00:06"
        assert display._reminder is None
        window.close()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr

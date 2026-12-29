"""Check that reader hints describe their actions and use active key bindings."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent

import pytest
from PyQt6.QtGui import QKeySequence

from frontend import button_hints


def test_pdf_hints_use_rebound_shortcuts_and_omit_cleared_keys(monkeypatch):
    monkeypatch.setattr(button_hints, "QKeySequence", QKeySequence)
    config = {"shortcuts": {"pdf_next_page": "Alt+N", "pdf_zoom_out": ""}}

    hints = button_hints.document_button_hints(config, "pdf")

    native_key = QKeySequence("Alt+N").toString(QKeySequence.SequenceFormat.NativeText)
    assert hints["next"] == f"Next PDF page ({native_key})"
    assert hints["zoom_out"] == "Zoom out"
    assert hints["bookmark"] == "Bookmark the current page as an interesting place"


@pytest.mark.parametrize("reader", ["pdf", "epub"])
def test_disabling_hover_help_removes_document_button_hints(reader):
    assert button_hints.document_button_hints({"button_hover_help": False}, reader) == {}


def test_epub_hints_display_the_default_editor_transfer_key(monkeypatch):
    monkeypatch.setattr(button_hints, "QKeySequence", QKeySequence)
    config = {"shortcuts": {"extract_card": "Alt+9", "pdf_next_page": "Alt+N"}}

    hints = button_hints.document_button_hints(config, "epub")

    native_key = QKeySequence("Ctrl+1").toString(QKeySequence.SequenceFormat.NativeText)
    assert hints["extract"] == f"Extract the current selection into the first Add Card field ({native_key})"
    assert hints["next"] == "Next page or next section"


def test_reader_hints_display_the_changed_transfer_key_and_omit_a_disabled_key(monkeypatch):
    monkeypatch.setattr(button_hints, "QKeySequence", QKeySequence)
    config = {"shortcuts": {"reader_extract_field_1": "Alt+9", "reader_highlight_selection": ""}}

    hints = button_hints.document_button_hints(config, "epub")

    native_key = QKeySequence("Alt+9").toString(QKeySequence.SequenceFormat.NativeText)
    assert hints["extract"] == f"Extract the current selection into the first Add Card field ({native_key})"
    assert hints["highlight"] == "Annotate selected text using the current style and color"


def test_native_hover_help_uses_live_shortcuts_only_on_incremento_controls():
    script = dedent('''
        from aqt.qt import QApplication, QEvent, QHelpEvent, QKeySequence, QPoint, QPushButton, QWidget
        from backend.i18n import initialize_language
        from frontend import qt_button_hints
        from types import SimpleNamespace

        app = QApplication(['button-hover-help-test'])
        initialize_language('hr')
        shown = []
        qt_button_hints.QToolTip = SimpleNamespace(showText=lambda _point, text, _widget: shown.append(text),
            hideText=lambda: None)
        qt_button_hints.configure_button_hover_help(True, {'contents': 'Alt+N'})
        host = QWidget()
        host.setProperty('incrementoButtonHints', True)
        button = QPushButton('Sadržaj', host)
        button.setAccessibleDescription('Otvori poglavlja')
        button.setProperty('incrementoHoverActionId', 'contents')
        native_button = QPushButton('Anki')

        def hover(widget):
            event = QHelpEvent(QEvent.Type.ToolTip, QPoint(1, 1), QPoint(10, 10))
            QApplication.sendEvent(widget, event)

        hover(native_button)
        assert shown == []
        hover(button)
        key = QKeySequence('Alt+N').toString(QKeySequence.SequenceFormat.NativeText)
        assert shown == [f'Otvori poglavlja ({key})']
        qt_button_hints.configure_button_hover_help(True, {'contents': ''})
        hover(button)
        assert shown[-1] == 'Otvori poglavlja'
        qt_button_hints.configure_button_hover_help(False, {'contents': 'Alt+N'})
        hover(button)
        assert shown == [f'Otvori poglavlja ({key})', 'Otvori poglavlja']
        assert button.accessibleDescription() == 'Otvori poglavlja'

        qt_button_hints.configure_button_hover_help(True, {})
        button.setAccessibleDescription('')
        button.setText('A book <with a subtitle>')
        hover(button)
        assert shown[-1] == '<span>A book &lt;with a subtitle&gt;</span>'
    ''')
    result = subprocess.run(
        [sys.executable, '-c', script], cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}, capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, result.stdout + result.stderr

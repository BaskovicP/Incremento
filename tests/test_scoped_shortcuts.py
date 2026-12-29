import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def test_focused_shortcut_takes_precedence_and_existing_controls_update_on_save():
    script = dedent('''
        from aqt.qt import (QAction, QApplication, QDialog, QEvent, QKeySequence, QKeySequenceEdit,
                            QLineEdit, QObject, QShortcut, Qt, QVBoxLayout, QWidget)
        from PyQt6.QtTest import QTest
        from frontend.scoped_shortcuts import (apply_scoped_shortcuts, bind_reader_extraction, bind_scoped_action,
            bind_scoped_shortcut, dispatch_scoped_shortcut)
        from frontend.settings_dialog import default_shortcuts, resolved_runtime_shortcuts

        class Filter(QObject):
            def eventFilter(self, watched, event):
                if event.type() in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress):
                    return dispatch_scoped_shortcut(event)
                return False

        app = QApplication([])
        event_filter = Filter(app)
        app.installEventFilter(event_filter)
        window = QWidget()
        layout = QVBoxLayout(window)
        reader, writer, other = (QLineEdit(window) for _ in range(3))
        for field in (reader, writer, other):
            layout.addWidget(field)

        called = []
        defaults = default_shortcuts()
        apply_scoped_shortcuts(defaults, defaults)
        palette = QShortcut(QKeySequence('Ctrl+K'), window)
        palette.activated.connect(lambda: called.append('palette'))
        bind_scoped_shortcut(writer, 'writing_insert_link', lambda: called.append('link'))
        bind_reader_extraction(reader, lambda index: called.append(index))
        tags = QAction('Quick Tags', other)
        tags.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        tags.triggered.connect(lambda: called.append('tags'))
        other.addAction(tags)
        bind_scoped_action(other, 'browser_quick_tags', tags)

        window.show()
        window.activateWindow()
        app.processEvents()
        writer.setFocus()
        QTest.keySequence(writer, QKeySequence('Ctrl+K'))
        other.setFocus()
        QTest.keySequence(other, QKeySequence('Ctrl+K'))
        QTest.keySequence(other, QKeySequence('Ctrl+T'))
        reader.setFocus()
        QTest.keySequence(reader, QKeySequence('Ctrl+4'))
        assert called == ['link', 'palette', 'tags', 3]

        overrides = {'writing_insert_link': '', 'reader_extract_field_4': 'Alt+4', 'browser_quick_tags': 'Alt+Y'}
        apply_scoped_shortcuts(resolved_runtime_shortcuts(overrides), defaults)
        QTest.keySequence(reader, QKeySequence('Ctrl+4'))
        QTest.keySequence(reader, QKeySequence('Meta+4'))
        QTest.keySequence(reader, QKeySequence('Alt+4'))
        writer.setFocus()
        QTest.keySequence(writer, QKeySequence('Ctrl+K'))
        other.setFocus()
        QTest.keySequence(other, QKeySequence('Ctrl+T'))
        QTest.keySequence(other, QKeySequence('Alt+Y'))
        assert tags.shortcut() == QKeySequence('Alt+Y')
        assert called == ['link', 'palette', 'tags', 3, 3, 'palette', 'tags']

        dialog = QDialog(window)
        dialog.setModal(True)
        dialog_layout = QVBoxLayout(dialog)
        key_editor = QKeySequenceEdit(dialog)
        dialog_layout.addWidget(key_editor)
        dialog.show()
        key_editor.setFocus()
        app.processEvents()
        QTest.keySequence(key_editor, QKeySequence('Alt+4'))
        assert key_editor.keySequence() == QKeySequence('Alt+4')
        assert called == ['link', 'palette', 'tags', 3, 3, 'palette', 'tags']

        app.removeEventFilter(event_filter)
        dialog.close()
        window.close()
    ''')
    result = subprocess.run(
        [sys.executable, '-c', script],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr

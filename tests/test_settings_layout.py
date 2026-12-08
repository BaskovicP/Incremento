"""Exercise real Qt sizing; widget stubs cannot detect translated text clipping."""
import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def test_translated_settings_fit_wrapped_text_at_supported_window_and_font_sizes(tmp_path):
    script = dedent('''
        import sys
        from aqt.qt import QApplication, QFont, QLabel, QStyleFactory
        from backend.i18n import initialize_language
        from frontend.settings_dialog import IncrementoSettingsDialog

        app = QApplication([])
        # QFormLayout's native macOS field sizing exposed the reported bug.
        styles = ['Fusion'] + (['macOS'] if 'macOS' in QStyleFactory.keys() else [])
        failures = []
        for style in styles:
            app.setStyle(style)
            for locale in ('en', 'hr', 'zh-Hans'):
                initialize_language(locale)
                for font_size, width in ((13, 720), (13, 1000), (18, 790)):
                    app.setFont(QFont('Arial', font_size))
                    dialog = IncrementoSettingsDialog({}, current_ui_language=locale,
                        language_pack_context=(sys.argv[1], 'Synthetic'))
                    dialog.resize(width, 640)
                    dialog.show()
                    for tab_index in range(dialog._tabs.count()):
                        dialog._tabs.setCurrentIndex(tab_index)
                        for _ in range(3):
                            app.processEvents()
                        for label in dialog._tabs.currentWidget().findChildren(QLabel):
                            if label.isVisible() and label.wordWrap():
                                required = label.heightForWidth(label.width())
                                if label.height() < required:
                                    failures.append((style, locale, font_size, width,
                                        tab_index, label.text(), label.height(), required))
                    dialog.close()
                    dialog.deleteLater()
                    app.processEvents()
        assert not failures, failures
    ''')
    result = subprocess.run(
        [sys.executable, '-c', script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'},
        capture_output=True, text=True, timeout=45,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_settings_search_selects_a_matching_control_across_tabs_without_saving(tmp_path):
    script = dedent('''
        import sys
        from PyQt6.QtTest import QTest
        from aqt.qt import QApplication, QComboBox, QElapsedTimer, QFrame, Qt
        from backend.i18n import initialize_language
        from frontend.settings_dialog import IncrementoSettingsDialog

        app = QApplication([])
        app.setStyle('Fusion')
        initialize_language('en')
        dialog = IncrementoSettingsDialog({}, language_pack_context=(sys.argv[1], 'Synthetic'))
        dialog.show()
        app.processEvents()

        tabs = dialog._tabs
        first_tab = tabs.currentWidget()
        search = next((combo for combo in first_tab.findChildren(QComboBox)
                       if combo.isEditable() and combo.accessibleName() == 'Search settings…'), None)
        assert search is not None, 'Search settings must be on the first tab'
        edit = search.lineEdit()
        search.setFocus()
        QTest.keyClicks(edit, 'no matching setting')
        dialog.activateWindow()
        app.processEvents()
        QTest.keyClick(edit, Qt.Key.Key_Return)
        app.processEvents()
        assert dialog.isVisible() and tabs.currentWidget() is first_tab

        for query, field, disabled in (
            ('target field', dialog._pdf_highlight_extract_field_spin, False),
            ('endS AT', dialog._day_end_edit, False),
            ('database editor', dialog._open_database_editor_btn, True),
            ('done tag', dialog._topic_done_tag_edit, False),
            ('counting mode', dialog._writing_word_count_mode_combo, False),
        ):
            tabs.setCurrentIndex(0)
            search.setFocus()
            edit.selectAll()
            QTest.keyClicks(edit, query)
            app.processEvents()
            popup = search.completer().popup()
            assert popup.isVisible(), query
            QTest.keyClick(popup, Qt.Key.Key_Down)
            QTest.keyClick(popup, Qt.Key.Key_Return)
            app.processEvents()
            tab = tabs.currentWidget()
            assert tab.widget().isAncestorOf(field), query
            assert tab.viewport().rect().contains(field.mapTo(tab.viewport(), field.rect().center())), query
            assert field.isEnabled() != disabled, query
            if not disabled:
                assert dialog.focusWidget() is field, query
            assert dialog.isVisible(), query

        tabs.setCurrentIndex(0)
        search.showPopup()
        app.processEvents()
        assert search.view().isVisible(), 'The dropdown lists settings without typing'
        labels = [search.itemText(i) for i in range(search.count())]
        assert any('Language' in label and 'Export' in label for label in labels)
        row = next(i for i, label in enumerate(labels)
                   if 'Shortcuts' in label and 'Command Palette' in label)
        view = search.view()
        index = search.model().index(row, 0)
        view.scrollTo(index)
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                         pos=view.visualRect(index).center())
        app.processEvents()
        assert tabs.tabText(tabs.currentIndex()) == 'Shortcuts'
        assert dialog.isVisible()

        highlight = tabs.currentWidget().findChild(QFrame, 'settingsSearchHighlight')
        assert highlight is not None and highlight.isVisible(), 'Show a highlight on the selected setting'
        field = dialog._editors['command_palette']
        assert highlight.rect().contains(highlight.mapFromGlobal(field.mapToGlobal(field.rect().center())))
        assert highlight.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        elapsed = QElapsedTimer()
        elapsed.start()
        while highlight.isVisible() and elapsed.elapsed() < 4000:
            QTest.qWait(20)
        assert not highlight.isVisible(), 'Remove the highlight automatically'
        assert elapsed.elapsed() >= 2000, 'Keep the highlight visible for a few seconds'
        dialog.close()
    ''')
    result = subprocess.run(
        [sys.executable, '-c', script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'},
        capture_output=True, text=True, timeout=45,
    )
    assert result.returncode == 0, result.stdout + result.stderr

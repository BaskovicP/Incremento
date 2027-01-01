"""Real Qt interactions, entirely offscreen and in disposable profiles."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent

import pytest


@pytest.mark.parametrize("from_new_tab", [False, True])
def test_bookshelf_opens_selected_pdf_and_epub_together(tmp_path, from_new_tab):
    script = dedent('''
        import sys, types
        from pathlib import Path
        from aqt.qt import QApplication
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.backend import paths
        from incremento.backend.i18n import t
        from incremento.frontend import pdf_bookshelf as shelf

        app = QApplication([])
        root = sys.argv[1]
        tab_picker = sys.argv[2] == 'True'
        paths.set_active_profile('Reading')
        shelf.mw = types.SimpleNamespace(addonManager=types.SimpleNamespace(getConfig=lambda *_: {}),
            col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root)))
        dialog = shelf._DocumentBookshelfDialog(addon_dir=root, tab_picker=tab_picker, entries=[
            shelf._BookshelfEntry('First PDF', 12, 'PDF'),
            shelf._BookshelfEntry('Second EPUB', 34, 'EPUB'),
            shelf._BookshelfEntry('Unselected PDF', 56, 'PDF'),
        ])
        dialog.show()
        app.processEvents()
        dialog._list.clearSelection()
        dialog._list.item(1).setSelected(True)
        dialog._list.item(0).setSelected(True)
        button = next(button for button in dialog.findChildren(shelf.QPushButton)
                      if button.text() == t('workspace_open_in_new_tabs'))
        assert button.isVisible() and button.isEnabled()
        button.click()
        assert dialog.reference_mode == 'tabs'
        assert dialog.tab_cards == (('PDF', 12), ('EPUB', 34))
        assert dialog.result() == dialog.DialogCode.Accepted
    ''')
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path), str(from_new_tab)],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_bookshelf_explains_each_reading_list_on_hover_and_when_opened(tmp_path):
    script = dedent('''
        import sys, types
        from pathlib import Path
        from aqt.qt import QApplication, QEvent, QHelpEvent, QLabel, QTextDocument
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.backend import paths
        from incremento.frontend import pdf_bookshelf as shelf
        from incremento.frontend import qt_button_hints

        app = QApplication([])
        # Capture tooltip presentation while exercising the real Qt help event.
        shown = []
        qt_button_hints.QToolTip = types.SimpleNamespace(
            showText=lambda point, text, widget: shown.append((point, text, widget)),
            hideText=lambda: None,
        )
        qt_button_hints.configure_button_hover_help(True, {})
        hover_filter = app._incremento_button_hover_help
        root = sys.argv[1]
        paths.set_active_profile('Reading')
        shelf.mw = types.SimpleNamespace(
            addonManager=types.SimpleNamespace(getConfig=lambda *_: {}),
            col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root)))
        dialog = shelf._DocumentBookshelfDialog(addon_dir=root, entries=[])
        tooltip = QTextDocument(dialog)
        dialog.show()
        app.processEvents()

        for button, panel, description in (
            (dialog._queue_button, dialog._queue_panel,
             'Rotate through books. Read next opens the first book and moves it to the end of the queue. '
             'For example, with Biology 101 followed by Chemistry 101, Read next opens Biology 101 '
             'and puts Chemistry 101 first.'),
            (dialog._plan_button, dialog._plan_panel,
             'Study your planned books in order in Incremento sessions. '
             'For example, if Biology 101 is first and Chemistry 101 is second, '
             'the session can pick Biology 101 if it meets your session settings. '
             'Chemistry 101 becomes eligible only after you mark Biology 101 complete.'),
        ):
            pos = button.rect().center()
            global_pos = button.mapToGlobal(pos)
            shown.clear()
            app.sendEvent(button, QHelpEvent(QEvent.Type.ToolTip, pos, global_pos))
            assert len(shown) == 1, button.text()
            point, text, widget = shown[0]
            assert point == global_pos and widget is button
            tooltip.setHtml(text)
            assert tooltip.toPlainText() == description, button.text()
            assert button.accessibleDescription() == description
            button.click()
            app.processEvents()
            assert any(label.isVisible() and label.text() == description for label in panel.findChildren(QLabel))

        # Retire the Python event filter before Qt tears down the application.
        app.removeEventFilter(hover_filter)
        del app._incremento_button_hover_help
        dialog.reject()
        dialog.deleteLater()
        hover_filter.deleteLater()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    ''')
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_reading_plan_reorders_advances_and_can_reopen_completed_books(tmp_path):
    script = dedent('''
        import sys, types
        from copy import deepcopy
        from pathlib import Path
        from aqt.qt import QApplication, QModelIndex, Qt
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.backend import paths
        from incremento.frontend import pdf_bookshelf as shelf
        app = QApplication([])
        root = sys.argv[1]
        paths.set_active_profile('Reading')
        saved = {}
        manager = types.SimpleNamespace(getConfig=lambda *_: deepcopy(saved),
                                        writeConfig=lambda _, cfg: saved.update(deepcopy(cfg)))
        shelf.mw = types.SimpleNamespace(addonManager=manager,
            col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root)))
        shelf._bookshelf_source_path = lambda entry, **kw: entry.source_filename
        entries = [shelf._BookshelfEntry('First', 1, 'PDF', source_filename='first.pdf'),
                   shelf._BookshelfEntry('Second', 2, 'EPUB', source_filename='second.epub')]

        def open_shelf(**kwargs):
            dialog = shelf._DocumentBookshelfDialog(addon_dir=root, entries=entries, **kwargs)
            dialog.show()
            app.processEvents()
            return dialog

        def saved_plan():
            return saved['bookshelf_reading_plan_by_profile']['Reading']

        dialog = open_shelf()
        dialog._queue_button.click()
        dialog._plan_button.click()
        panel = dialog._plan_panel
        assert panel.isVisible() and not dialog._queue_panel.isVisible()
        for row in range(dialog._list.count()):
            dialog._list.item(row).setSelected(True)
        panel._add.click()
        panel._add.click()
        assert saved_plan()['order'] == [1, 2] and saved_plan()['completed'] == []
        entry_tokens = saved_plan()['entry_tokens'].copy()
        assert set(entry_tokens) == {'1', '2'}
        assert panel.books.item(1).text() == '2. Second\\nWaiting for First'
        assert panel.books.model().moveRow(QModelIndex(), 1, QModelIndex(), 0)
        app.processEvents()
        assert saved_plan()['order'] == [2, 1]
        assert panel.books.item(1).text() == '2. First\\nWaiting for Second'
        panel.books.setCurrentRow(0)
        panel._complete.click()
        assert panel.books.item(0).text() == '1. Second\\nComplete'
        assert panel.books.currentItem().data(Qt.ItemDataRole.UserRole) == 1
        assert saved_plan() == {'order': [2, 1], 'completed': [2], 'entry_tokens': entry_tokens}
        dialog.reject()

        dialog = open_shelf()
        panel = dialog._plan_panel
        assert panel.books.item(1).text() == '2. First\\nNext in plan'
        panel._open_next.click()
        assert dialog.selected_card_id == 1 and not dialog.open_card_to_study
        assert saved_plan() == {'order': [2, 1], 'completed': [2], 'entry_tokens': entry_tokens}

        dialog = open_shelf()
        panel = dialog._plan_panel
        panel.books.setCurrentRow(0)
        panel._complete.click()
        assert saved_plan()['completed'] == []
        assert saved_plan()['entry_tokens']['2'] != entry_tokens['2']
        assert saved_plan()['entry_tokens']['1'] == entry_tokens['1']
        assert panel.books.item(1).text() == '2. First\\nWaiting for Second'
        dialog.reject()
        selector = open_shelf(selection_only=True)
        assert not hasattr(selector, '_plan_button')
        selector.reject()
        paths.set_active_profile('Other')
        dialog = open_shelf()
        assert dialog._plan_panel.books.count() == 0
        dialog.reject()
    ''')
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_reading_queue_reorders_and_rotates_across_bookshelf_visits(tmp_path):
    script = dedent('''
        import sys, types
        from copy import deepcopy
        from pathlib import Path
        from aqt.qt import QApplication, QAbstractItemView, QModelIndex, Qt
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.backend import paths
        from incremento.frontend import pdf_bookshelf as shelf
        app = QApplication([])
        root = sys.argv[1]
        paths.set_active_profile('Reading')
        shelf.configured_priority_lower_is_more_important = lambda: True
        shelf._bookshelf_source_path = lambda entry, **kw: entry.source_filename
        saved = {}
        def write_config(_package, config):
            saved.update(deepcopy(config))
        manager = types.SimpleNamespace(getConfig=lambda *_: deepcopy(saved), writeConfig=write_config)
        shelf.mw = types.SimpleNamespace(addonManager=manager,
            col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root)))
        entries = [shelf._BookshelfEntry('One', 1, 'PDF', source_filename='one.pdf'),
                   shelf._BookshelfEntry('Two', 2, 'EPUB', source_filename='two.epub'),
                   shelf._BookshelfEntry('Three', 3, 'PDF', source_filename='three.pdf')]
        def open_shelf(**kwargs):
            dialog = shelf._DocumentBookshelfDialog(addon_dir=root, entries=entries, **kwargs)
            dialog.show()
            app.processEvents()
            return dialog
        def order(dialog):
            queue = dialog._queue_list
            return [queue.item(i).data(Qt.ItemDataRole.UserRole).card_id for i in range(queue.count())]

        dialog = open_shelf()
        assert dialog._queue_panel.isHidden()
        dialog._queue_button.click()
        app.processEvents()
        assert dialog._queue_panel.isVisible() and dialog._queue_panel.width() >= 240
        for row in range(dialog._list.count()):
            dialog._list.item(row).setSelected(True)
        dialog._queue_add_button.click()
        dialog._queue_add_button.click()
        assert order(dialog) == [1, 3, 2]
        queue = dialog._queue_list
        assert queue.dragDropMode() == QAbstractItemView.DragDropMode.InternalMove
        assert queue.model().moveRow(QModelIndex(), 2, QModelIndex(), 0)
        app.processEvents()
        dialog.reject()

        dialog = open_shelf()
        assert order(dialog) == [2, 1, 3]
        dialog._search.setText('no matching title')
        dialog._refresh()
        assert dialog._list.count() == 0
        dialog._study_card_cb.setChecked(True)
        dialog._queue_next_button.click()
        assert dialog.selected_card_id == 2
        assert dialog.selected_card_type == 'EPUB'
        assert not dialog.open_card_to_study
        dialog.advance_reading_queue(2)

        for expected in [1, 3, 2]:
            dialog = open_shelf()
            dialog._queue_next_button.click()
            assert dialog.selected_card_id == expected
            dialog.advance_reading_queue(expected)
        dialog = open_shelf()
        assert order(dialog) == [1, 3, 2]
        dialog._queue_list.setCurrentRow(2)
        dialog._queue_up_button.click()
        assert order(dialog) == [1, 2, 3]
        dialog._queue_down_button.click()
        assert order(dialog) == [1, 3, 2]
        dialog._queue_list.setCurrentRow(1)
        dialog._queue_remove_button.click()
        assert order(dialog) == [1, 2]
        dialog.reject()

        selector = open_shelf(selection_only=True)
        assert not hasattr(selector, '_queue_button')
        selector.reject()
        paths.set_active_profile('Other')
        dialog = open_shelf()
        assert order(dialog) == []
        assert not dialog._queue_next_button.isEnabled()
        dialog.reject()
    ''')
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_bookshelf_custom_list_moves_keep_filters_pinned_and_persist_per_profile(tmp_path):
    script = dedent('''
        import sys, types
        from copy import deepcopy
        from pathlib import Path
        from aqt.qt import QApplication, QAbstractItemView, QModelIndex, Qt
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.backend import document_lists, paths
        from incremento.frontend import pdf_bookshelf as shelf
        app = QApplication([])
        root = sys.argv[1]
        paths.set_active_profile('Reading')
        stored = {}
        writes = []
        def write_config(_package, config):
            writes.append(deepcopy(config))
            stored.update(deepcopy(config))
        manager = types.SimpleNamespace(getConfig=lambda *_: deepcopy(stored), writeConfig=write_config)
        shelf.mw = types.SimpleNamespace(addonManager=manager,
            col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root)))
        shelf.configured_priority_lower_is_more_important = lambda: True
        alpha, middle, zulu = [document_lists.create_document_list(root, 'Reading', name)
                               for name in ('Alpha', 'Middle', 'Zulu')]
        entries = [shelf._BookshelfEntry('Book in Zulu', 1, 'PDF', source_filename='zulu.pdf',
                                         list_ids=(zulu,)),
                   shelf._BookshelfEntry('Unlisted book', 2, 'EPUB', source_filename='unlisted.epub')]
        pinned = ['all', 'unlisted', 'no_reason']
        def open_shelf():
            dialog = shelf._DocumentBookshelfDialog(addon_dir=root, entries=entries)
            dialog.show()
            app.processEvents()
            return dialog
        def order(widget):
            return [widget.item(row).data(Qt.ItemDataRole.UserRole) for row in range(widget.count())]
        def move(widget, source, destination):
            assert widget.model().moveRow(QModelIndex(), source, QModelIndex(), destination)
            app.processEvents()

        dialog = open_shelf()
        widget = dialog._list_sidebar
        assert order(widget) == pinned + [alpha, middle, zulu]
        assert widget.dragDropMode() == QAbstractItemView.DragDropMode.InternalMove
        for row in range(widget.count()):
            flags = widget.item(row).flags()
            assert bool(flags & Qt.ItemFlag.ItemIsDragEnabled) == (row >= len(pinned))
            assert not flags & Qt.ItemFlag.ItemIsDropEnabled
        widget.setCurrentRow(5)
        assert len(writes) == 1  # Selecting a list now saves its stable ID.
        assert writes[0]['bookshelf_selected_list_by_profile'] == {'Reading': zulu}
        move(widget, 5, 3)
        assert order(widget) == pinned + [zulu, alpha, middle]
        assert widget.currentItem().data(Qt.ItemDataRole.UserRole) == zulu
        assert dialog._list.count() == 1
        assert widget.currentItem().text() == 'Zulu  1'
        assert len(writes) == 2
        assert writes[-1]['bookshelf_list_order_by_profile'] == {'Reading': [zulu, alpha, middle]}
        move(widget, 3, 0)
        assert order(widget) == pinned + [zulu, alpha, middle]
        assert len(writes) == 2
        dialog.reject()

        document_lists.rename_document_list(root, 'Reading', zulu, 'Renamed')
        document_lists.delete_document_list(root, 'Reading', alpha)
        added = document_lists.create_document_list(root, 'Reading', 'A new list')
        dialog = open_shelf()
        assert order(dialog._list_sidebar) == pinned + [zulu, middle, added]
        assert dialog._list_sidebar.item(3).text() == 'Renamed  1'
        dialog.reject()

        paths.set_active_profile('Other')
        other_zulu, other_alpha, other_middle = [document_lists.create_document_list(root, 'Other', name)
                                                 for name in ('Zulu', 'Alpha', 'Middle')]
        dialog = open_shelf()
        assert order(dialog._list_sidebar) == pinned + [other_alpha, other_middle, other_zulu]
        move(dialog._list_sidebar, 4, 3)
        dialog.reject()

        paths.set_active_profile('Reading')
        dialog = open_shelf()
        assert order(dialog._list_sidebar) == pinned + [zulu, middle, added]
        dialog.reject()
    ''')
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_bookshelf_restores_last_list_and_visible_books_per_profile(tmp_path):
    script = dedent('''
        import sys, types, json
        from pathlib import Path
        from aqt.qt import QApplication, Qt
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.backend import document_lists, paths
        from incremento.frontend import pdf_bookshelf as shelf
        app = QApplication([])
        root = sys.argv[1]
        config_path = Path(root) / 'config.json'
        config_path.write_text('{}')
        writes = []
        def write_config(_package, config):
            writes.append(config['bookshelf_selected_list_by_profile'].copy())
            config_path.write_text(json.dumps(config))
        shelf.mw = types.SimpleNamespace(
            addonManager=types.SimpleNamespace(getConfig=lambda *_: json.loads(config_path.read_text()),
                                              writeConfig=write_config),
            col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root)))
        shelf.configured_priority_lower_is_more_important = lambda: True
        paths.set_active_profile('Reading')
        selected = document_lists.create_document_list(root, 'Reading', 'Learning')
        other = document_lists.create_document_list(root, 'Reading', 'Other books')
        entries = [shelf._BookshelfEntry('Learning book', 1, 'PDF', source_filename='one.pdf',
                                         list_ids=(selected,)),
                   shelf._BookshelfEntry('Other book', 2, 'EPUB', source_filename='two.epub',
                                         list_ids=(other,)),
                   shelf._BookshelfEntry('Unlisted', 3, 'PDF', source_filename='three.pdf')]
        def open_shelf(**kwargs):
            return shelf._DocumentBookshelfDialog(addon_dir=root, entries=entries, **kwargs)
        def select(dialog, scope):
            widget = dialog._list_sidebar
            widget.setCurrentItem(next(widget.item(i) for i in range(widget.count())
                                       if widget.item(i).data(Qt.ItemDataRole.UserRole) == scope))
        def assert_scope(dialog, scope, cards):
            assert dialog._list_sidebar.currentItem().data(Qt.ItemDataRole.UserRole) == scope
            assert {dialog._list.item(i).data(Qt.ItemDataRole.UserRole).card_id
                    for i in range(dialog._list.count())} == set(cards)

        dialog = open_shelf()
        assert_scope(dialog, 'all', [1, 2, 3])
        select(dialog, selected)
        assert_scope(dialog, selected, [1])
        dialog.reject()
        document_lists.rename_document_list(root, 'Reading', selected, 'Renamed')
        dialog = open_shelf()
        assert_scope(dialog, selected, [1])
        assert writes == [{'Reading': selected}]  # Opening is read-only.
        dialog.reject()

        # A temporary document picker must not overwrite normal bookshelf state.
        picker = open_shelf(selection_only=True)
        assert_scope(picker, 'all', [1, 2, 3])
        select(picker, other)
        picker.reject()
        assert writes == [{'Reading': selected}]

        paths.set_active_profile('Other')
        document_lists.create_document_list(root, 'Other', 'Unrelated list')
        dialog = open_shelf()
        assert_scope(dialog, 'all', [1, 2, 3])
        select(dialog, 'unlisted')
        assert_scope(dialog, 'unlisted', [3])
        dialog.reject()
        dialog = open_shelf()
        assert_scope(dialog, 'unlisted', [3])
        paths.set_active_profile('Reading')
        select(dialog, 'all')  # A stale dialog cannot change either profile's saved choice.
        dialog.reject()
        dialog = open_shelf()
        assert_scope(dialog, selected, [1])
        dialog.reject()
        document_lists.delete_document_list(root, 'Reading', selected)
        dialog = open_shelf()
        assert_scope(dialog, 'all', [1, 2, 3])
        select(dialog, 'no_reason')
        dialog.reject()
        dialog = open_shelf()
        assert_scope(dialog, 'no_reason', [1, 2, 3])
        select(dialog, 'all')
        dialog.reject()
        dialog = open_shelf()
        assert_scope(dialog, 'all', [1, 2, 3])
        dialog.reject()
        assert json.loads(config_path.read_text())['bookshelf_selected_list_by_profile'] == {
            'Reading': 'all', 'Other': 'unlisted'}
    ''')
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_typing_acquisition_source_does_not_rescan_lists_or_reason(tmp_path):
    # Source edits must do constant work, even with the maximum library size.
    script = dedent('''
        import sys, types
        from pathlib import Path
        from aqt.qt import QApplication
        from PyQt6.QtTest import QTest
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.frontend.document_details import BookDetailsEditor
        app = QApplication([])
        editor = BookDetailsEditor(sys.argv[1], 'Captured',
            available_lists=[(i + 1, f'List {i}') for i in range(500)])
        editor._reason.setPlainText('Reason ' * 280)
        changes = []
        editor.changed.connect(lambda: changes.append(editor._source.text()))
        reads = []
        original = editor.raw_details
        def read_details():
            reads.append(True)
            return original()
        editor.raw_details = read_details

        source = 'https://discord.com/channels/123456789/987654321'
        QTest.keyClicks(editor._source, source)

        assert editor._source.text() == source
        assert len(changes) == len(source)
        assert reads == [], f'Source typing scanned the other fields {len(reads)} times'
        assert editor.details()['source'] == source
        editor.close()
    ''')
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_pdf_source_typing_uses_loaded_shortcuts_and_refreshes_bindings_on_settings_change(tmp_path):
    # Exercise the app-wide shortcut filter as well as the actual import field.
    # Typing must never reread/normalize settings; explicit refreshes must do so.
    script = dedent('''
        import ast, json, sys, types
        from pathlib import Path
        import aqt
        from aqt.qt import QApplication, QAction, QEvent, QKeySequence, QObject, Qt
        from PyQt6.QtTest import QTest
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        app = QApplication([])
        root = sys.argv[1]
        from incremento.backend import paths
        paths.set_active_profile('Captured')
        aqt.mw = types.SimpleNamespace(col=types.SimpleNamespace(tags=types.SimpleNamespace(all=lambda: [])),
            addonManager=object(), taskman=types.SimpleNamespace(run_in_background=lambda *a, **kw: None))
        from incremento.frontend.pdf_dialog import AddPdfDialog
        from incremento.frontend.qt_button_hints import configure_button_hover_help
        from incremento.frontend.scoped_shortcuts import apply_scoped_shortcuts, dispatch_scoped_shortcut
        from incremento.frontend.settings_dialog import default_shortcuts, resolved_runtime_shortcuts
        dialog = AddPdfDialog(root, deck_names=['Topics'])
        source_pdf = str(Path(root) / 'synthetic.pdf')
        Path(source_pdf).write_bytes(b'%PDF-1.7')
        dialog._add_paths([source_pdf])
        editor = dialog._book_details
        editor._reason.setPlainText('Practise mental arithmetic')
        dialog.show()
        editor._source.setFocus()
        app.processEvents()

        config = json.loads((Path.cwd() / 'config.json').read_text())
        config['shortcuts'] = {'open_settings': 'Alt+9'}
        reads = []
        def load_config(*_args):
            reads.append(True)
            return config
        settings_action = QAction('Settings', dialog)
        triggered = []
        settings_action.triggered.connect(lambda: triggered.append(True))
        actions = {key: [] for key in resolved_runtime_shortcuts({})}
        actions['open_settings'] = [settings_action]
        namespace = dict(globals(), mw=aqt.mw, _shortcut_actions=actions, _runtime_shortcuts={},
            _load_addon_config=load_config,
            _migrate_persisted_config=lambda *_args: (load_config(), False))
        names = {'_apply_shortcuts_from_config', '_configured_shortcut_text',
                 '_event_matches_shortcut_text', '_invoke_shortcut_action', '_ConfiguredShortcutFilter'}
        tree = ast.parse((Path.cwd() / '__init__.py').read_text())
        nodes = [node for node in tree.body if getattr(node, 'name', '') in names]
        exec(compile(ast.Module(body=nodes, type_ignores=[]), '__init__.py', 'exec'), namespace)
        namespace['_apply_shortcuts_from_config']()
        assert len(reads) == 1
        shortcut_filter = namespace['_ConfiguredShortcutFilter'](app)
        app.installEventFilter(shortcut_filter)
        reads.clear()

        source = 'https://discord.com/channels/123456789/987654321'
        QTest.keyClicks(editor._source, source)
        app.processEvents()
        assert editor._source.text() == source
        assert reads == [], f'Typing reloaded settings {len(reads)} times'
        assert triggered == []
        assert editor.for_path(source_pdf)['source'] == source

        QTest.keyClick(editor._source, Qt.Key.Key_9, Qt.KeyboardModifier.AltModifier)
        assert triggered == [True]
        config['shortcuts']['open_settings'] = 'Alt+8'
        namespace['_apply_shortcuts_from_config']()
        assert len(reads) == 1
        reads.clear()
        QTest.keyClick(editor._source, Qt.Key.Key_9, Qt.KeyboardModifier.AltModifier)
        assert triggered == [True]
        QTest.keyClick(editor._source, Qt.Key.Key_8, Qt.KeyboardModifier.AltModifier)
        assert triggered == [True, True]
        assert reads == []
        assert settings_action.shortcut() == QKeySequence('Alt+8')
        # Retire both Python event filters before Qt tears down the application.
        app.removeEventFilter(shortcut_filter)
        hover_filter = app._incremento_button_hover_help
        app.removeEventFilter(hover_filter)
        del app._incremento_button_hover_help
        dialog.reject()
        dialog.deleteLater()
        shortcut_filter.deleteLater()
        hover_filter.deleteLater()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    ''')
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("view", ["covers", "reasons"])
def test_bookshelf_groups_a_selection_without_replacing_notes_or_other_lists(tmp_path, view):
    script = dedent('''
        import sys, types
        from concurrent.futures import Future
        from pathlib import Path
        from aqt.qt import QApplication, QInputDialog, QItemSelectionModel, QMenu, QMessageBox, Qt
        from PyQt6.QtTest import QTest
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.backend import document_lists as library, paths
        from incremento.frontend import pdf_bookshelf as shelf
        app = QApplication([])
        root, view = sys.argv[1:]
        paths.set_active_profile('Captured')
        shelf.configured_priority_lower_is_more_important = lambda: True
        pending = []
        shelf.mw = types.SimpleNamespace(col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root)),
            taskman=types.SimpleNamespace(run_in_background=lambda *a, **kw: pending.append((a, kw))))
        old = library.create_document_list(root, 'Captured', 'Reference')
        target = library.create_document_list(root, 'Captured', 'Maths')
        for kind, filename in [('pdf', 'one.pdf'), ('pdf', 'two.pdf'), ('epub', 'three.epub')]:
            library.save_document_details(root, 'Captured', kind, filename,
                {'reason': filename, 'source': 'A lecturer', 'list_ids': [old]})
        entries = [shelf._BookshelfEntry('One', 1, 'PDF', source_filename='one.pdf'),
                   shelf._BookshelfEntry('Two', 2, 'PDF', source_filename='two.pdf'),
                   shelf._BookshelfEntry('Three', 3, 'EPUB', source_filename='three.epub')]
        entries = shelf._with_library_details(entries, library.load_document_library(root, 'Captured'))
        dialog = shelf._DocumentBookshelfDialog(addon_dir=root, entries=entries)
        dialog._view_combo.setCurrentIndex(dialog._view_combo.findData(view))
        dialog.show()
        app.processEvents()
        items = {dialog._list.item(i).data(Qt.ItemDataRole.UserRole).card_id: dialog._list.item(i)
                 for i in range(dialog._list.count())}
        QTest.mouseClick(dialog._list.viewport(), Qt.MouseButton.LeftButton,
                         pos=dialog._list.visualItemRect(items[1]).center())
        dialog._book_details._reason.setPlainText('An unsaved reason')
        QTest.mouseClick(dialog._list.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier,
                         pos=dialog._list.visualItemRect(items[3]).center())
        selected = lambda: {item.data(Qt.ItemDataRole.UserRole).card_id for item in dialog._list.selectedItems()}
        assert selected() == {1, 3}, selected()
        assert not dialog._book_details.isEnabled()
        assert not dialog._open_button.isEnabled()
        QTest.mouseClick(dialog._list.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier,
                         pos=dialog._list.visualItemRect(items[3]).center())
        assert selected() == {1}
        assert dialog.selected_card_id == 1
        assert dialog._book_current_key == ('pdf', 'one.pdf')
        assert dialog._book_details._reason.toPlainText() == 'An unsaved reason'
        QTest.mouseClick(dialog._list.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier,
                         pos=dialog._list.visualItemRect(items[3]).center())
        QInputDialog.getItem = lambda *a, **kw: ('Maths', True)
        pending.clear()
        before = library.load_document_library(root, 'Captured')
        if view == 'covers':
            dialog._add_to_list_button.click()
        else:
            menus = []
            QMenu.exec = lambda menu, _position: menus.append(menu)
            dialog._show_context_menu(dialog._list.visualItemRect(items[1]).center())
            assert selected() == {1, 3}
            actions = {action.text(): action for action in menus[0].actions()}
            delete_label = shelf.t('reader_delete_selected')
            edit_tags_label = shelf.t('reader_library_quick_edit_tags')
            assert set(actions) == {shelf.t('reader_library_add_selected_to_list'),
                                    shelf.t('imports_priority_title') + '…', delete_label, edit_tags_label}
            assert not actions[delete_label].isEnabled()  # Fixture entries have no Anki notes.
            assert not actions[edit_tags_label].isEnabled()
            actions[shelf.t('reader_library_add_selected_to_list')].trigger()
        assert len(pending) == 1
        assert library.load_document_library(root, 'Captured') == before
        (work, done), options = pending.pop()
        assert options == {'uses_collection': False}
        future = Future()
        future.set_result(work())
        done(future)
        assert selected() == {1, 3}, selected()
        books = library.load_document_library(root, 'Captured')['books']
        assert books[('pdf', 'one.pdf')] == {'reason': 'one.pdf', 'source': 'A lecturer', 'list_ids': [old, target]}
        assert books[('epub', 'three.epub')]['list_ids'] == [old, target]
        assert books[('pdf', 'two.pdf')]['list_ids'] == [old]
        assert dialog._book_drafts[('pdf', 'one.pdf')] == {
            'reason': 'An unsaved reason', 'source': 'A lecturer', 'list_ids': [old, target]}
        dialog._list.clearSelection()
        dialog._list.setCurrentRow(0, QItemSelectionModel.SelectionFlag.ClearAndSelect)
        dialog._save_book_details()
        assert library.load_document_library(root, 'Captured')['books'][('pdf', 'one.pdf')]['list_ids'] == [old, target]
        QMessageBox.question = lambda *a, **kw: QMessageBox.StandardButton.Discard
        dialog.reject()
    ''')
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path), view],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("outcome", ["selection-change", "profile-switch", "close", "failure"])
def test_bulk_grouping_captures_selection_and_handles_stale_or_failed_callbacks(tmp_path, outcome):
    script = dedent('''
        import sys, types
        from concurrent.futures import Future
        from pathlib import Path
        from aqt.qt import QApplication, QInputDialog, QItemSelectionModel, Qt
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.backend import document_lists as library, paths
        from incremento.frontend import pdf_bookshelf as shelf
        app = QApplication([])
        root, outcome = sys.argv[1:]
        paths.set_active_profile('Captured')
        shelf.configured_priority_lower_is_more_important = lambda: True
        notices = []
        shelf.tooltip = lambda message, **kw: notices.append(message)
        pending = []
        shelf.mw = types.SimpleNamespace(col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root)),
            taskman=types.SimpleNamespace(run_in_background=lambda *a, **kw: pending.append(a)))
        target = library.create_document_list(root, 'Captured', 'Maths')
        entries = [shelf._BookshelfEntry(str(i), i, 'PDF', source_filename=f'{i}.pdf') for i in range(1, 4)]
        dialog = shelf._DocumentBookshelfDialog(addon_dir=root, entries=entries)
        dialog._list.selectAll()
        dialog._list.item(2).setSelected(False)
        QInputDialog.getItem = lambda *a, **kw: ('Maths', True)
        pending.clear()
        dialog._add_to_list_button.click()
        work, done = pending.pop()
        if outcome == 'selection-change':
            dialog._list.setCurrentRow(2, QItemSelectionModel.SelectionFlag.ClearAndSelect)
        elif outcome == 'profile-switch':
            paths.set_active_profile('Other')
        elif outcome == 'close':
            dialog.reject()
        else:
            library.delete_document_list(root, 'Captured', target)
        future = Future()
        try:
            future.set_result(work())
        except Exception as error:
            future.set_exception(error)
        done(future)
        books = library.load_document_library(root, 'Captured')['books']
        if outcome in ('close', 'failure'):
            assert books == {}
            assert all(entry.list_ids == () for entry in dialog._entries)
        else:
            assert set(books) == {('pdf', '1.pdf'), ('pdf', '2.pdf')}
        if outcome == 'selection-change':
            assert [item.data(Qt.ItemDataRole.UserRole).card_id for item in dialog._list.selectedItems()] == [3]
        if outcome == 'profile-switch':
            assert library.load_document_library(root, 'Other') == {'lists': [], 'books': {}}
            assert all(entry.list_ids == () for entry in dialog._entries)
        if outcome == 'failure':
            assert dialog._add_to_list_button.isEnabled()
            assert notices == [shelf.t('reader_library_group_error')]
        dialog.reject()
    ''')
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path), outcome],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_bookshelf_preserves_multi_selection_across_batches_and_respects_a_new_selection(tmp_path):
    script = dedent('''
        import sys, types
        from pathlib import Path
        from aqt.qt import QApplication, QItemSelectionModel, Qt
        from PyQt6.QtTest import QTest
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.frontend import pdf_bookshelf as shelf
        app = QApplication([])
        root = sys.argv[1]
        shelf._active_profile = lambda: 'Captured'
        shelf.configured_priority_lower_is_more_important = lambda: True
        shelf.mw = types.SimpleNamespace(col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root)),
            taskman=types.SimpleNamespace(run_in_background=lambda *a, **kw: None))
        entries = [shelf._BookshelfEntry(f'{i:03}', i, 'PDF', source_filename=f'{i}.pdf') for i in range(80)]
        dialog = shelf._DocumentBookshelfDialog(addon_dir=root, entries=entries)
        for _ in range(4): app.processEvents()
        dialog._list.clearSelection()
        for i in (5, 60): dialog._list.item(i).setSelected(True)
        selected = lambda: {item.data(Qt.ItemDataRole.UserRole).card_id for item in dialog._list.selectedItems()}
        dialog._refresh()
        dialog._refresh()  # A background result can refresh before the next batch mounts.
        for _ in range(4): app.processEvents()
        assert selected() == {5, 60}, selected()

        dialog._refresh()
        dialog._list.setCurrentRow(20, QItemSelectionModel.SelectionFlag.ClearAndSelect)
        for _ in range(4): app.processEvents()
        assert selected() == {20}, selected()
        dialog._view_combo.setCurrentIndex(dialog._view_combo.findData('reasons'))
        for _ in range(4): app.processEvents()
        dialog._list.setCurrentRow(0, QItemSelectionModel.SelectionFlag.ClearAndSelect)
        QTest.keyClick(dialog._list, Qt.Key.Key_Down, Qt.KeyboardModifier.ShiftModifier)
        assert selected() == {0, 1}, selected()
        QTest.keyClick(dialog._list, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        assert len(selected()) == 80
        dialog.reject()
    ''')
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_webpage_pdf_import_exposes_shared_list_and_acquisition_details(tmp_path):
    script = dedent('''
        import sys, types
        from pathlib import Path
        import aqt
        from aqt.qt import QApplication, QTimer, Qt
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        app = QApplication([])
        aqt.mw = types.SimpleNamespace(col=None)
        from incremento.backend import document_lists as library, paths
        from incremento.frontend.webpage_dialog import WebpageToPdfDialog
        root = sys.argv[1]
        paths.set_active_profile('Captured')
        list_id = library.create_document_list(root, 'Captured', 'Mental maths')
        dialog = WebpageToPdfDialog(addon_dir=root)
        editor = dialog._book_details
        def choose_lists():
            picker = app.activeModalWidget()
            picker._lists.item(0).setCheckState(Qt.CheckState.Checked)
            picker.accept()
        QTimer.singleShot(0, choose_lists)
        editor._edit_lists.click()
        editor._reason.setPlainText('Practise multiplication')
        editor._source.setText('A mathematics blog')

        assert dialog.document_details == {'reason': 'Practise multiplication',
            'source': 'A mathematics blog', 'list_ids': [list_id]}
        editor._reason.setPlainText('x' * 2001)
        dialog._url_edit.setText('https://example.org/article')
        dialog._on_import()
        assert dialog._pdf_path is None
        assert dialog._import_btn.isEnabled()
        assert dialog._status_lbl.text()
        editor._reason.clear()
        dialog.reject()
        assert library.load_document_library(root, 'Captured')['books'] == {}
    ''')
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_bookshelf_edits_shared_document_notes_filters_lists_and_keeps_import_drafts(tmp_path):
    script = dedent('''
        import sys, types
        from pathlib import Path
        from aqt.qt import QApplication, QInputDialog, QItemSelectionModel, QMessageBox, QTimer, Qt
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.backend import document_lists as library, paths
        from incremento.frontend import pdf_bookshelf as shelf
        from incremento.frontend.document_details import ImportBookDetails
        app = QApplication([])
        root = sys.argv[1]
        paths.set_active_profile('Captured')
        shelf._active_profile = paths.get_active_profile
        shelf.configured_priority_lower_is_more_important = lambda: True
        shelf._start = None
        config = {}
        shelf.mw = types.SimpleNamespace(col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda:root)),
            addonManager=types.SimpleNamespace(getConfig=lambda *_: dict(config),
                                              writeConfig=lambda _, values: config.update(values)),
            taskman=types.SimpleNamespace(run_in_background=lambda *a, **k:None))
        biology=library.create_document_list(root,'Captured','Biology')
        psychology=library.create_document_list(root,'Captured','Psychology')
        entries=[shelf._BookshelfEntry('Behave',1,'PDF',source_filename='shared.pdf'),
                 shelf._BookshelfEntry('A second card for Behave',2,'PDF',source_filename='shared.pdf'),
                 shelf._BookshelfEntry('An EPUB',3,'EPUB',source_filename='other.epub')]
        dialog=shelf._DocumentBookshelfDialog(addon_dir=root,entries=entries)
        editor=dialog._book_details
        assert dialog._splitter.count()==5  # Lists, covers, Details, and both collapsed reading panels.
        editor._reason.setPlainText('ChatGPT suggested it for biology.')
        editor._source.setText('A blog I liked')
        def choose_lists():
            picker = app.activeModalWidget()
            for i in range(picker._lists.count()):
                picker._lists.item(i).setCheckState(Qt.CheckState.Checked)
            picker.accept()
        QTimer.singleShot(0, choose_lists)
        editor._edit_lists.click()
        dialog._save_book_details()
        details=library.load_document_library(root,'Captured')['books'][('pdf','shared.pdf')]
        assert details['list_ids']==[biology,psychology]
        assert details['reason']=='ChatGPT suggested it for biology.'
        assert {e.saved_reason for e in dialog._entries if e.source_filename=='shared.pdf'}=={details['reason']}
        for i in range(dialog._list_sidebar.count()):
            if dialog._list_sidebar.item(i).data(Qt.ItemDataRole.UserRole)==biology:
                dialog._list_sidebar.setCurrentRow(i)
        assert dialog._list.count()==2
        dialog._search.setText('ChatGPT')
        dialog._filter_timer.timeout.emit()
        assert dialog._list.count()==2
        editor._reason.setPlainText('An unsaved edit')
        # A plain click replaces the selection; Ctrl/Cmd-click adds to it.
        dialog._list.setCurrentRow(1, QItemSelectionModel.SelectionFlag.ClearAndSelect)
        assert editor._reason.toPlainText()=='An unsaved edit'
        paths.set_active_profile('Other')
        dialog._save_book_details()
        assert library.load_document_library(root,'Captured')['books'][('pdf','shared.pdf')]==details
        paths.set_active_profile('Captured')
        dialog._save_book_details()
        assert dialog._list.count()==0  # The saved reason no longer matches ChatGPT.
        dialog._search.clear()
        dialog._filter_timer.timeout.emit()
        editor._reason.setPlainText('Keep this draft until I choose Save')
        QMessageBox.question=lambda *a,**kw:QMessageBox.StandardButton.Cancel
        dialog._accept_reference(beside=False)
        assert dialog.reference_mode=='main'
        assert not dialog._pdf_metadata_cancelled.is_set()
        assert library.load_document_library(root,'Captured')['books'][('pdf','shared.pdf')]['reason']=='An unsaved edit'
        QMessageBox.question=lambda *a,**kw:QMessageBox.StandardButton.Save
        dialog.reject()
        assert library.load_document_library(root,'Captured')['books'][('pdf','shared.pdf')]['reason']=='Keep this draft until I choose Save'

        imports=ImportBookDetails(root,'Captured')
        imports.set_path('one.pdf')
        imports._reason.setPlainText('First reason')
        imports._source.setText('First source')
        imports.set_path('two.epub')
        assert imports._reason.toPlainText()==''
        imports._reason.setPlainText('Second reason')
        imports.set_path('one.pdf')
        assert imports._reason.toPlainText()=='First reason'
        assert imports.for_path('two.epub')['reason']=='Second reason'
        assert imports.for_path('one.pdf')['source']=='First source'
        imports.close()
    ''')
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ,"QT_QPA_PLATFORM":"offscreen"},
        capture_output=True,text=True,timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_bookshelf_lists_pane_can_expand_right_and_shrink_with_the_divider(tmp_path):
    script = dedent('''
        import sys, types
        from pathlib import Path
        from aqt.qt import QApplication
        package = types.ModuleType('incremento')
        package.__path__ = [str(Path.cwd())]
        sys.modules['incremento'] = package
        from incremento.frontend import pdf_bookshelf as shelf
        app = QApplication([])
        root = sys.argv[1]
        shelf._active_profile = lambda: 'Captured'
        shelf.configured_priority_lower_is_more_important = lambda: True
        shelf.mw = types.SimpleNamespace(
            col=types.SimpleNamespace(media=types.SimpleNamespace(dir=lambda: root)),
            taskman=types.SimpleNamespace(run_in_background=lambda *a, **k: None),
        )
        dialog = shelf._DocumentBookshelfDialog(addon_dir=root, entries=[])
        dialog.resize(1800, 840)
        dialog.show()
        app.processEvents()

        sidebar = dialog._splitter.widget(0)
        initial_width = sidebar.width()
        dialog._splitter.moveSplitter(600, 1)
        app.processEvents()
        assert sidebar.width() >= 580, sidebar.width()
        assert dialog._list_sidebar.width() >= 560

        dialog._splitter.moveSplitter(initial_width, 1)
        app.processEvents()
        assert abs(sidebar.width() - initial_width) <= 2
        dialog.reject()
    ''')
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("kind", ["pdf", "epub"])
def test_native_import_dialog_passes_each_files_details_to_its_manager(tmp_path, kind):
    script = dedent('''
        import importlib, sys, types
        from pathlib import Path
        import aqt
        from aqt.qt import QApplication, QTimer, Qt
        app=QApplication([])
        package=types.ModuleType('incremento')
        package.__path__=[str(Path.cwd())]
        sys.modules['incremento']=package
        root,kind=sys.argv[1:]
        from incremento.backend import paths, document_lists as library, priority_manager
        paths.set_active_profile('Captured')
        col=types.SimpleNamespace(tags=types.SimpleNamespace(all=lambda:[]))
        aqt.mw=types.SimpleNamespace(col=col,taskman=types.SimpleNamespace(run_in_background=lambda *a,**k:None))
        module=importlib.import_module('incremento.frontend.'+kind+'_dialog')
        manager=importlib.import_module('incremento.backend.'+kind+'_manager')
        calls=[]
        setattr(manager,'add_'+kind+'_card',lambda *args,**kwargs:calls.append((args,kwargs)) or len(calls))
        priority_manager.set_priority=lambda *a,**k:None
        cls=getattr(module,'Add'+('Pdf' if kind=='pdf' else 'Epub')+'Dialog')
        dialog=cls(root,deck_names=['Topics'])
        names=[str(Path(root)/('first.'+kind)),str(Path(root)/('second.'+kind))]
        for path in names:
            Path(path).touch()
            dialog._add_paths([path])
        dialog._table.setCurrentCell(0,1)
        editor=dialog._book_details
        editor._reason.setPlainText('Recommended by ChatGPT')
        editor._source.setText('Conversation about biology')
        list_id=library.create_document_list(root,'Captured','Biology')
        editor.reload_lists()
        def choose_lists():
            picker=app.activeModalWidget()
            picker._lists.item(0).setCheckState(Qt.CheckState.Checked)
            picker.accept()
        QTimer.singleShot(0,choose_lists)
        editor._edit_lists.click()
        dialog._table.setCurrentCell(1,1)
        assert editor._reason.toPlainText()==''
        editor._reason.setPlainText('Found on a favourite blog')
        editor._source.setText('A blog')
        if kind=='pdf':
            # PDF creation now follows worker preparation and a serialized
            # collection operation. Keep this test focused on per-file details.
            from concurrent.futures import Future
            from aqt import operations
            col.add_custom_undo_entry=lambda _label:1
            col.merge_undo_entries=lambda _step:object()
            manager.prepare_pdf_import=lambda path,**kw:types.SimpleNamespace(
                path=path,page_texts=['Synthetic text'],close=lambda:None)
            def run_worker(work,done,**options):
                assert options=={'uses_collection':False}
                future=Future()
                future.set_result(work())
                done(future)
            aqt.mw.taskman.run_in_background=run_worker
            class CollectionOp:
                def __init__(self,parent,op):self.op=op
                def success(self,callback):self.done=callback;return self
                def failure(self,callback):self.fail=callback;return self
                def run_in_background(self):self.done(self.op(col))
            operations.CollectionOp=CollectionOp
            dialog._set_duplicate_names(set())
        dialog._start_add()
        for _ in range(10):app.processEvents()
        assert len(calls)==2
        assert [args[2] for args,kwargs in calls]==names
        assert [kwargs['profile'] for args,kwargs in calls]==['Captured','Captured']
        assert calls[0][1]['document_details']=={'reason':'Recommended by ChatGPT',
            'source':'Conversation about biology','list_ids':[list_id]}
        assert calls[1][1]['document_details']=={'reason':'Found on a favourite blog',
            'source':'A blog','list_ids':[]}
        dialog.close()
    ''')
    result=subprocess.run([sys.executable,"-c",script,str(tmp_path),kind],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ,"QT_QPA_PLATFORM":"offscreen"},capture_output=True,text=True,timeout=30)
    assert result.returncode == 0,result.stdout+result.stderr

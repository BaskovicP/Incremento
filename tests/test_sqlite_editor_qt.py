"""Exercise the independent editable grid and SQL console with Qt and SQLite."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def _run_editor(tmp_path, body):
    setup = dedent("""
        import sys
        from unittest.mock import patch
        from aqt.qt import QApplication, QInputDialog, Qt
        from backend.db import get_connection
        from frontend.sqlite_editor_dialog import SQLiteEditorDialog

        app = QApplication([])
        db = get_connection(sys.argv[1], 'Fixture')
        db.executemany("INSERT INTO priorities(card_id,priority) VALUES(?,?)",
                       [(n, 50.0) for n in range(1, 502)])
        db.commit()
        editor = SQLiteEditorDialog(sys.argv[1], 'Fixture')
    """)
    completed = subprocess.run(
        [sys.executable, "-c", setup + dedent(body), str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True, text=True, timeout=30,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


def test_sql_results_preserve_unlocked_table_rows_and_edit_targets(tmp_path):
    _run_editor(tmp_path, """
        item, = editor._table_list.findItems('priorities (table)', Qt.MatchFlag.MatchExactly)
        editor._table_list.setCurrentItem(item)
        assert editor._read_only
        with patch.object(QInputDialog, 'getText', return_value=('UNLOCK', True)):
            editor._unlock_btn.click()
        editor._next_rows_btn.click()
        # Use a different projection and order from the active grid on page two.
        editor._sql_edit.setPlainText('SELECT priority AS p FROM priorities ORDER BY card_id DESC LIMIT 1')
        editor._run_sql_btn.click()
        assert editor._result_table.horizontalHeaderItem(0).text() == 'p'
        assert editor._result_table.item(0, 0).text() == '50.0'
        for index, value in ((1, '7.25'), (2, '8.5')):
            if index == 2:
                editor._sql_edit.setPlainText('SELECT card_id FROM priorities WHERE 0')
                editor._run_sql_btn.click()
                assert editor._result_table.rowCount() == 0
            cid = int(editor._rows_table.item(index, 0).text())
            editor._rows_table.item(index, 1).setText(value)
            assert db.execute('SELECT priority FROM priorities WHERE card_id=?', (cid,)).fetchone()[0] == float(value)
        assert db.execute('SELECT count(*) FROM priorities WHERE priority = 50').fetchone()[0] == 499
        editor.close()
    """)


def test_sql_console_reports_truncation_only_when_another_row_exists(tmp_path):
    _run_editor(tmp_path, """
        for size in (499, 500, 501):
            editor._sql_edit.setPlainText(f'SELECT card_id FROM priorities ORDER BY card_id LIMIT {size}')
            editor._run_sql_btn.click()
            assert editor._result_table.rowCount() == min(size, 500)
            assert ('truncated' in editor._sql_status.text()) == (size > 500), editor._sql_status.text()
        editor.close()
    """)


def test_editing_a_primary_key_keeps_followup_edits_on_the_renamed_row(tmp_path):
    _run_editor(tmp_path, """
        table, = editor._table_list.findItems('priorities (table)', Qt.MatchFlag.MatchExactly)
        editor._table_list.setCurrentItem(table)
        with patch.object(QInputDialog, 'getText', return_value=('UNLOCK', True)):
            editor._unlock_btn.click()
        grid = editor._rows_table
        original_key = int(grid.item(0, 0).text())
        grid.item(0, 0).setText('1000')
        assert db.execute('SELECT priority FROM priorities WHERE card_id=1000').fetchone() == (50.0,)
        # The old key might now identify a completely different row.
        db.execute('INSERT INTO priorities(card_id,priority) VALUES(?,?)', (original_key, 95.0))
        db.commit()
        grid.item(0, 1).setText('32.5')
        assert db.execute('SELECT priority FROM priorities WHERE card_id=1000').fetchone() == (32.5,)
        assert db.execute('SELECT priority FROM priorities WHERE card_id=?', (original_key,)).fetchone() == (95.0,)
        editor.close()
    """)


def test_rejected_composite_key_edit_preserves_identity_and_releases_the_writer(tmp_path):
    _run_editor(tmp_path, """
        db.executemany('INSERT INTO pdf_text_index(card_id,page,text) VALUES(?,?,?)',
                       [(10, 1, 'one'), (10, 2, 'two'), (20, 1, 'other')])
        db.commit()
        table, = editor._table_list.findItems('pdf_text_index (table)', Qt.MatchFlag.MatchExactly)
        editor._table_list.setCurrentItem(table)
        with patch.object(QInputDialog, 'getText', return_value=('UNLOCK', True)):
            editor._unlock_btn.click()
        grid = editor._rows_table
        row = next(i for i in range(grid.rowCount()) if
                   (grid.item(i, 0).text(), grid.item(i, 1).text()) == ('10', '1'))
        grid.item(row, 1).setText('4')
        grid.item(row, 1).setText('2')  # (10, 2) already belongs to a different page.
        assert grid.item(row, 1).text() == '4'
        assert 'Cell update failed' in editor._sql_status.text()
        db.execute('PRAGMA busy_timeout = 25')
        db.execute("UPDATE pdf_text_index SET text='still editable' WHERE card_id=20 AND page=1")
        db.commit()
        grid.item(row, 2).setText('page four')
        assert db.execute('SELECT card_id,page,text FROM pdf_text_index ORDER BY card_id,page').fetchall() == [
            (10, 2, 'two'), (10, 4, 'page four'), (20, 1, 'still editable'),
        ]
        editor.close()
    """)

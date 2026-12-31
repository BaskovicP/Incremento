"""Check the rendered parent-child connectors with real Qt widgets."""

import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_branch_lines_connect_nested_children_and_end_at_last_sibling(theme):
    script = textwrap.dedent(
        """
        import sys
        from pathlib import Path
        from types import ModuleType

        from aqt.qt import QApplication, QTreeWidgetItem
        from PyQt6.QtGui import QColor, QPalette

        addon = ModuleType('test_addon')
        addon.__path__ = [str(Path.cwd())]
        sys.modules[addon.__name__] = addon
        from test_addon.frontend.knowledge_tree_dialog import _KnowledgeTreeWidget

        app = QApplication([])
        app.setStyle('Fusion')
        dark = sys.argv[1] == 'dark'
        palette = app.palette()
        palette.setColor(QPalette.ColorRole.Base, QColor('#242424' if dark else '#ffffff'))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor('#282828' if dark else '#f5f5f5'))
        palette.setColor(QPalette.ColorRole.Text, QColor('#f2f2f2' if dark else '#202020'))
        app.setPalette(palette)

        tree = _KnowledgeTreeWidget(lambda: None)
        tree.setIndentation(22)
        tree.setAlternatingRowColors(True)
        root = QTreeWidgetItem(tree, ['Parent'])
        first = QTreeWidgetItem(root, ['First child'])
        nested = QTreeWidgetItem(first, ['Grandchild'])
        last = QTreeWidgetItem(root, ['Last child'])
        other = QTreeWidgetItem(tree, ['Other root'])
        tree.expandAll()
        tree.show()
        app.processEvents()

        root_rect, first_rect, nested_rect, last_rect, other_rect = [
            tree.visualItemRect(item) for item in (root, first, nested, last, other)
        ]
        root_x = root_rect.left() - tree.indentation() // 2
        first_x = first_rect.left() - tree.indentation() // 2

        def has_line(image, x, y):
            return abs(image.pixelColor(x, y).red()
                       - image.pixelColor(x - 3, y).red()) >= 40

        image = tree.viewport().grab().toImage()
        assert has_line(image, root_x, root_rect.bottom()), 'Line starts below the parent'
        assert has_line(image, root_x, first_rect.bottom()), 'Line continues past the first child'
        assert has_line(image, root_x, nested_rect.center().y()), 'Line continues toward the next sibling'
        assert has_line(image, first_x, nested_rect.top()), 'Nested line starts under its own parent'
        assert image.pixelColor(first_x + 6, nested_rect.center().y()) != image.pixelColor(
            first_x + 6, nested_rect.bottom()
        ), 'Horizontal line leads toward the nested child'
        assert has_line(image, root_x, last_rect.top()), 'Line reaches the final child'
        assert not has_line(image, root_x, last_rect.bottom()), 'Line ends at the final child'
        assert not has_line(image, root_x, other_rect.top()), 'Unrelated roots have no connector'

        tree.collapseItem(root)
        app.processEvents()
        image = tree.viewport().grab().toImage()
        assert not has_line(image, root_x, root_rect.bottom()), 'Collapsed children leave no line'
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script, theme],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr

"""Verify fold choices at the Knowledge Tree and Mind Map entry points."""

import os
import subprocess
import sys
import textwrap
from pathlib import Path


def test_reopening_restores_explicit_fold_choices_for_each_view_and_profile(tmp_path):
    script = textwrap.dedent(
        """
        import sys
        from pathlib import Path
        from types import ModuleType, SimpleNamespace

        from aqt.qt import QApplication

        app = QApplication([])
        package = ModuleType("fold_addon")
        package.__path__ = [str(Path.cwd())]
        sys.modules[package.__name__] = package
        from fold_addon.frontend import knowledge_tree_dialog as ui

        def row(card_id, parent, title):
            return dict(card_id=card_id, parent_card_id=parent, title=title,
                        node_kind="topic", priority=50, sort_order=0)

        rows = [row(1, None, "Root"), row(2, 1, "Child"), row(3, 2, "Leaf")]
        snapshot = SimpleNamespace(ordered_rows=rows)

        def publish(self, ticket, success, failure, progress):
            success(snapshot)

        ui.KnowledgeTreeDialog._dispatch_snapshot = publish
        ui.KnowledgeTreeDialog._selected_pdf_target = lambda self, **kwargs: None
        ui.active_profile = lambda: "Study"

        def open_tree(profile="Study", select_card_id=None):
            return ui.KnowledgeTreeDialog(sys.argv[1], profile=profile, select_card_id=select_card_id)

        def item(dialog, card_id):
            return next(node for node in dialog._tree_items()
                        if node.data(0, ui._ROLE_CARD_ID) == card_id)

        tree = open_tree()
        assert item(tree, 1).isExpanded() and item(tree, 2).isExpanded()
        tree._select_card_id(3)
        tree._tree.collapseItem(item(tree, 1))
        tree._tree.collapseItem(item(tree, 2))
        tree.reload()
        assert not item(tree, 1).isExpanded(), "Refresh reopens a completely folded tree"

        def fold_map(dialog):
            assert dialog._canvas.layout_model.visible_card_count == 3
            dialog._toggle_branch(2)
            assert dialog._canvas.layout_model.visible_card_count == 2

        ui.KnowledgeTreeMindMapDialog.exec = fold_map
        tree._open_mind_map()
        tree.reject()

        tree = open_tree(select_card_id=3)
        assert item(tree, 2).isExpanded(), "Explicit reveal must still find a hidden card"
        tree.reject()
        tree = open_tree()
        assert not item(tree, 1).isExpanded(), "Reopening loses the collapsed tree"
        tree._tree.expandItem(item(tree, 1))
        assert not item(tree, 2).isExpanded(), "Nested folds must survive reopening a parent"

        def reveal_on_map(dialog):
            assert dialog._canvas.layout_model.visible_card_count == 2, "Reopening loses the map fold"
            dialog._search_edit.setText("Leaf")
            dialog._find_next()
            assert dialog._canvas.layout_model.visible_card_count == 3

        ui.KnowledgeTreeMindMapDialog.exec = reveal_on_map
        tree._open_mind_map()
        tree._open_mind_map()
        tree._on_profile_close()

        tree = open_tree()
        assert item(tree, 1).isExpanded() and not item(tree, 2).isExpanded()
        tree.reject()

        ui.active_profile = lambda: "Other"
        tree = open_tree(profile="Other")
        assert item(tree, 1).isExpanded() and item(tree, 2).isExpanded()
        ui.KnowledgeTreeMindMapDialog.exec = fold_map
        tree._open_mind_map()
        tree.reject()
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr

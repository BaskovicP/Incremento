"""Real-Anki regression checks for batch Topic/Item classification."""

from __future__ import annotations

import os
import subprocess
import sys
from textwrap import dedent


def test_batch_topic_item_classification_matches_runtime_rules():
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    script = dedent(
        r"""
        import os
        import tempfile

        from anki.collection import Collection

        from backend.cards import (
            clear_topic_item_cache,
            get_all_item_cards,
            get_all_topic_cards,
        )
        from backend.topic_scheduler import TopicCardClassifier


        root = tempfile.mkdtemp(prefix="incremento-card-classification-")
        col = Collection(os.path.join(root, "collection.anki2"))
        try:
            basic = col.models.by_name("Basic")
            topic_model = col.models.copy(basic)
            topic_model["id"] = 0
            topic_model["name"] = "Incremento PDF"
            col.models.add(topic_model)
            topic_model = col.models.by_name("Incremento PDF")

            counter = 0

            def add_card(model, deck_name, tags=()):
                global counter
                counter += 1
                note = col.new_note(model)
                note["Front"] = f"card-{counter}"
                note["Back"] = "answer"
                note.tags = list(tags)
                col.add_note(note, col.decks.id(deck_name))
                return int(note.card_ids()[0])

            by_note_type = add_card(topic_model, "General")
            by_tag = add_card(basic, "General", ["topic"])
            by_child_deck = add_card(basic, "Topics::Child")
            item_override = add_card(topic_model, "General", ["topic", "item"])
            ordinary_item = add_card(basic, "General")

            classifier = TopicCardClassifier(
                enabled_note_type_names=frozenset({"Incremento PDF"}),
                topic_tags=frozenset({"topic"}),
                item_tags=frozenset({"item"}),
                topics_deck_name="Topics",
            )
            clear_topic_item_cache()
            topics = get_all_topic_cards(
                ready_filter="is:new -is:suspended",
                col=col,
                topic_classifier=classifier,
            )
            items = get_all_item_cards(
                ready_filter="is:new -is:suspended",
                col=col,
                topic_classifier=classifier,
            )

            assert set(topics) == {by_note_type, by_tag, by_child_deck}
            assert set(items) == {item_override, ordinary_item}
            assert set(topics).isdisjoint(items)
        finally:
            col.close()

        print("real Anki batch card classification: ok")
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "batch card classification: ok" in result.stdout


def test_cloze_batch_from_topic_saves_parent_for_every_generated_card(tmp_path):
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    script = dedent(
        r"""
        import sys
        from contextlib import closing
        from pathlib import Path
        from types import ModuleType, SimpleNamespace

        from anki.collection import Collection

        addon = ModuleType("test_incremento")
        addon.__path__ = [str(Path.cwd())]
        sys.modules[addon.__name__] = addon

        from test_incremento.backend import knowledge_tree
        from test_incremento.backend.db import get_knowledge_tree_node
        from test_incremento.backend.note_metadata import build_incremento_metadata
        from test_incremento.backend.paths import set_active_profile
        from test_incremento.backend.study_resources import load_card_hierarchy
        from test_incremento.frontend import add_card_dock

        root = sys.argv[1]
        profile = "Synthetic"
        set_active_profile(profile)
        with closing(Collection(str(Path(root) / "collection.anki2"))) as col:
            add_card_dock.mw = SimpleNamespace(col=col)
            add_card_dock._ADDON_DIR = root
            add_card_dock._active_profile = lambda: profile
            # The collection that created the notes is authoritative, even
            # without a running Anki window in the tree persistence module.
            assert knowledge_tree.mw is None

            source = col.new_note(col.models.by_name("Basic"))
            source["Front"] = "Source Topic"
            source.tags = ["topic"]
            col.add_note(source, 1)
            parent_id = source.card_ids()[0]
            assert get_knowledge_tree_node(root, profile, parent_id) is None

            summary = add_card_dock.create_extract_batch_notes(
                note_type_name="Cloze", deck_name="Default",
                question_field="Text", answer_field="Back Extra",
                rows=[
                    {"question": "{{c1::Alpha}} and {{c2::Beta}}", "answer": "First"},
                    {"question": "{{c1::Gamma}}", "answer": "Second"},
                ],
                extract_options={"source": "reviewer", "source_card_id": parent_id},
                extract_context={
                    "parent_card_id": parent_id,
                    "metadata": build_incremento_metadata(
                        source_type="Extract", parent="Source Topic", parent_card_id=parent_id,
                    ),
                },
            )

            assert summary == {"created": 2, "skipped": 0, "failed": 0, "errors": []}
            parent = get_knowledge_tree_node(root, profile, parent_id)
            assert parent is not None, "source Topic is missing from the Knowledge Tree"
            assert parent["node_kind"] == "topic"
            assert parent["parent_card_id"] is None
            child_ids = set(col.find_cards("note:Cloze"))
            assert len(child_ids) == 3
            for card_id in child_ids:
                note = col.get_card(card_id).note()
                assert note["Incremento_Parent_Card_ID"] == str(parent_id)
                assert get_knowledge_tree_node(root, profile, card_id)["parent_card_id"] == parent_id
                assert [entry["card_id"] for entry in load_card_hierarchy(root, profile, col, card_id)] == [
                    parent_id, card_id,
                ]
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=repo_root,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr

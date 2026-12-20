"""Branch-scoped actions must scale with the branch, not the whole profile."""

from concurrent.futures import CancelledError
from threading import Event
from types import SimpleNamespace

import db
import knowledge_tree as tree
import knowledge_tree_postpone as postpone
import pytest


@pytest.fixture
def branch(tmp_path):
    addon, profile = str(tmp_path), "A"
    conn = db.get_connection(addon, profile)
    with conn:
        conn.executemany(
            "INSERT INTO knowledge_tree_nodes(card_id,parent_card_id,sort_order) VALUES(?,?,?)",
            [(10, None, 0), (22, 10, 0), (15, 10, 1), (25, 22, 0), (24, 15, 0)],
        )
        conn.executemany("INSERT INTO knowledge_tree_nodes(card_id) VALUES(?)",
                         ((n,) for n in range(1000, 6500)))
        conn.executemany(
            "INSERT INTO knowledge_tree_postpone_presets(name,branch_root_card_id) VALUES(?,?)",
            ((f"preset-{n}", n) for n in range(1000, 6500)),
        )
    yield addon, profile, conn
    db.close_connection()


def test_branch_reads_keep_sibling_order_relative_depth_and_profile_isolation(branch):
    addon, profile, _ = branch
    db.set_knowledge_tree_structure(addon, "B", [dict(card_id=10)])
    rows = tree.load_subtree_node_infos(addon, profile, 10)
    assert [(r["card_id"], r["depth"]) for r in rows] == [(10, 0), (22, 1), (15, 1), (25, 2), (24, 2)]
    rows = tree.load_subtree_node_infos(addon, profile, 22)
    assert [(r["card_id"], r["parent_card_id"], r["depth"]) for r in rows] == [(22, 10, 0), (25, 22, 1)]
    assert tree.load_subtree_node_infos(addon, profile, 23) == []
    assert [r["card_id"] for r in tree.load_subtree_node_infos(addon, "B", 10)] == [10]


def test_branch_operations_do_bounded_sql_work_for_a_leaf_in_a_large_profile(branch):
    addon, profile, conn = branch
    card = SimpleNamespace(id=25, nid=2, ivl=10, queue=2, type=2, did=1, due=1,
                           note=lambda: SimpleNamespace(fields=["Leaf"]))
    col = SimpleNamespace(get_card=lambda _: card, find_cards=lambda _: [25],
                          db=SimpleNamespace(all=lambda sql, *ids: [(25,)] if "SELECT id FROM cards" in sql else []))
    calls = []
    conn.set_progress_handler(lambda: calls.append(1) or 0, 1000)
    try:
        assert tree.build_branch_study_scope(addon, profile, 25, col=col)["card_ids"] == [25]
        assert tree.subtree_priority_stats(addon, profile, 25)["total_count"] == 1
        assert [r["card_id"] for r in tree.build_subset_review_rows(addon, profile, 25, col=col)] == [25]
        assert tree.shift_subtree_priorities(addon, profile, 25, 1) == 1
        preset = postpone.default_postpone_preset(branch_root_card_id=25)
        preset["adjust"]["subbranch_mode"] = postpone.SUBTREE_MODE_RESPECT
        assert postpone.simulate_postpone_plan(addon, profile, preset, col=col)["candidate_count"] == 1
        assert postpone.list_subbranch_presets(addon, profile, 25) == []
    finally:
        conn.set_progress_handler(None, 0)
    assert len(calls) < 10, f"Leaf operations executed at least {len(calls) * 1000} SQLite instructions"


def test_branch_study_keeps_live_descendants_of_a_missing_card_in_their_original_order(branch):
    addon, profile, _ = branch
    live = {15, 25, 24}
    col = SimpleNamespace(get_card=lambda _: None,
                          db=SimpleNamespace(all=lambda sql, *ids: [(cid,) for cid in ids if cid in live]))
    assert tree.build_branch_study_scope(addon, profile, 10, col=col) == {
        "root_card_id": 10, "root_title": "Card 10", "card_ids": [15, 25, 24],
    }


def test_deep_branch_read_can_cancel_midway_and_the_next_read_succeeds(branch):
    addon, profile, conn = branch
    with conn:
        conn.executemany("INSERT INTO knowledge_tree_nodes(card_id,parent_card_id) VALUES(?,?)",
                         ((n, n - 1 if n > 7000 else None) for n in range(7000, 8500)))
    cancel = Event()
    conn.set_trace_callback(lambda sql: cancel.set() if "knowledge_tree_nodes" in sql else None)
    try:
        with pytest.raises(CancelledError):
            tree.load_subtree_node_infos(addon, profile, 7000, cancel=cancel)
    finally:
        conn.set_trace_callback(None)
    rows = tree.load_subtree_node_infos(addon, profile, 7000)
    assert [r["depth"] for r in rows] == list(range(1500))


@pytest.mark.parametrize("mode, expected_delay", [
    (postpone.SUBTREE_MODE_RESPECT, 3.0),
    (postpone.SUBTREE_MODE_CONSERVATIVE, 1.2),
    (postpone.SUBTREE_MODE_LIBERAL, 3.0),
])
def test_nested_postpone_presets_apply_through_unselected_ancestors(branch, mode, expected_delay):
    addon, profile, _ = branch
    for cid, factor in [(22, 2.0), (25, 3.0)]:
        config = postpone.default_postpone_preset(branch_root_card_id=cid)
        config["item"]["delay_factor"] = factor
        postpone.save_postpone_preset(addon, profile, f"Settings {cid}", config, branch_root_card_id=cid)
    config = postpone.default_postpone_preset(branch_root_card_id=10)
    config["adjust"]["subbranch_mode"] = mode
    rows = tree.load_subtree_node_infos(addon, profile, 10)

    segments = postpone._build_segments(
        addon, profile, config, selected_root_card_id=10, candidate_ids=[15, 25], branch_rows=rows,
    )

    assert [(s["root_card_id"], s["card_ids"], s["config"]["item"]["delay_factor"])
            for s in segments] == [(10, [15], 1.2), (25, [25], expected_delay)]


def test_postpone_wide_subtree_uses_real_anki_eligibility_filter(tmp_path):
    import os
    import subprocess
    import sys
    from textwrap import dedent

    script = dedent("""
        import sys
        from pathlib import Path
        from anki.collection import Collection
        from backend import db, knowledge_tree_postpone as postpone

        root = Path(sys.argv[1])
        col = Collection(str(root / "col.anki2"))
        try:
            live = []
            for title in ("outside", "inside"):
                note = col.new_note(col.models.by_name("Basic"))
                note["Front"] = title
                col.add_note(note, 1)
                live.append(note.card_ids()[0])
            rows = [dict(card_id=i, parent_card_id=1 if i != 1 else None) for i in range(1, 1500)]
            rows.append(dict(card_id=live[1], parent_card_id=1))
            db.set_knowledge_tree_structure(str(root), "A", rows)
            config = postpone.default_postpone_preset(branch_root_card_id=1)
            config.update(method=postpone.METHOD_SKIP_TOP, skip_top_count=0)
            config["adjust"]["include_non_outstanding"] = True
            summary = postpone.simulate_postpone_plan(str(root), "A", config, col=col)
            assert summary["applied_ids"] == [live[1]], summary["applied_ids"]
        finally:
            col.close()
            db.close_connection()
    """)
    subprocess.run([sys.executable, "-c", script, str(tmp_path)], check=True,
                   env={**os.environ, "QT_QPA_PLATFORM": "offscreen"}, timeout=30)

"""Browser bulk priority changes only the captured selection, atomically and per profile."""

import ast
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import priority_manager
import browser_priority_toolbar
import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load_function(name, namespace):
    tree = ast.parse((ROOT / "__init__.py").read_text(encoding="utf-8"))
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name)
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(ROOT / "__init__.py"), "exec"), namespace)
    return namespace[name]


@pytest.fixture
def context(tmp_path, monkeypatch):
    pending, dialogs, messages = [], [], []
    state = SimpleNamespace(profile="BulkA", accepted=True, priority=17.1234, visible=True)
    anki_db = sqlite3.connect(":memory:")
    anki_db.execute("CREATE TABLE cards (id INTEGER PRIMARY KEY, ivl INTEGER)")
    anki_db.executemany("INSERT INTO cards VALUES (?, 12)", [(cid,) for cid in range(1, 1003)])
    collection = SimpleNamespace(db=SimpleNamespace(
        list=lambda sql, *args: [row[0] for row in anki_db.execute(sql, args)]))
    main = SimpleNamespace(col=collection)
    refreshed = []
    browser = SimpleNamespace(
        col=collection, isVisible=lambda: state.visible, search=lambda: refreshed.append(True),
        selected_cards=lambda: [1, 2],
    )

    class Query:
        def __init__(self, parent, op, success):
            self.op, self.success = op, success

        def failure(self, callback):
            self.failed = callback
            return self

        def run_in_background(self):
            pending.append(self)

        def finish(self):
            try:
                result = self.op(main.col)
            except Exception as exc:
                self.failed(exc)
            else:
                self.success(result)

    class Dialog:
        def __init__(self, **kwargs):
            dialogs.append(kwargs)

        def exec(self):
            return state.accepted

        @property
        def priority(self):
            return state.priority

    monkeypatch.setitem(sys.modules, "aqt.operations", SimpleNamespace(QueryOp=Query))
    namespace = dict(
        mw=main, _ADDON_DIR=str(tmp_path), _active_profile=lambda: state.profile, _profile_generation=0,
        PriorityDialog=Dialog, configured_priority_lower_is_more_important=lambda: False,
        _set_priorities=priority_manager.set_priorities,
        _sync_reviewer_priority_badge=lambda: None,
        _t=lambda key, **kw: kw["count_label"] if key == "root_browser_priority_scope" else key,
        _tn=lambda key, count, **kw: f"{count} {key}",
        showInfo=messages.append, tooltip=messages.append,
    )
    action = _load_function("_open_browser_priority_dialog", namespace)
    yield SimpleNamespace(
        action=action, namespace=namespace, state=state, main=main, browser=browser,
        pending=pending, dialogs=dialogs, messages=messages, refreshed=refreshed,
        anki_db=anki_db,
        priorities=lambda profile="BulkA": priority_manager.get_all_priorities(str(tmp_path), profile),
    )
    anki_db.close()


@pytest.mark.parametrize("priority", [0.0, 17.1234, 100.0])
def test_accepted_bulk_priority_saves_only_selected_cards_and_refreshes_after_commit(context, priority):
    c = context
    c.state.priority = priority
    selected = [1, 2, 2]
    c.action(c.browser, selected)
    selected.append(3)

    assert c.priorities() == {} and c.refreshed == []
    assert c.dialogs[0]["lower_is_more_important"] is False
    assert "2 " in c.dialogs[0]["card_label"]
    c.pending.pop().finish()

    assert c.priorities() == {1: priority, 2: priority}
    assert c.refreshed == [True]
    assert c.messages == ["root_browser_priority_saved"]
    assert c.anki_db.execute("SELECT DISTINCT ivl FROM cards").fetchall() == [(12,)]


def test_bulk_priority_handles_selection_larger_than_sql_parameter_batch(context):
    c = context
    c.action(c.browser, list(range(1, 1002)))
    c.pending.pop().finish()
    assert c.priorities() == dict.fromkeys(range(1, 1002), 17.1234)


@pytest.mark.parametrize("selection, accepted", [([], True), ([1], False)])
def test_empty_or_cancelled_bulk_priority_never_queues_a_write(context, selection, accepted):
    c = context
    c.state.accepted = accepted
    c.action(c.browser, selection)
    assert c.pending == [] and c.priorities() == {} and c.refreshed == []


def test_card_deleted_before_bulk_save_leaves_all_priorities_unchanged(context):
    c = context
    c.action(c.browser, [1, 2])
    c.anki_db.execute("DELETE FROM cards WHERE id=2")
    c.pending.pop().finish()
    assert c.priorities() == {} and c.refreshed == []
    assert c.messages == ["root_browser_priority_failed"]


@pytest.mark.parametrize("changed", ["profile", "collection", "closing"])
def test_stale_bulk_priority_worker_does_not_write(context, changed):
    c = context
    c.action(c.browser, [1, 2])
    if changed == "profile":
        c.state.profile = "BulkB"
    elif changed == "closing":
        c.namespace["_profile_generation"] += 1
    else:
        c.main.col = object()
    c.pending.pop().finish()
    assert c.priorities() == {} and c.priorities("BulkB") == {}
    assert c.refreshed == [] and c.messages == []


@pytest.mark.parametrize("changed", ["profile", "collection", "closed", "closing"])
def test_bulk_priority_completion_does_not_refresh_a_stale_or_closed_browser(context, changed):
    c = context
    c.action(c.browser, [1])
    query = c.pending.pop()
    result = query.op(c.main.col)
    if changed == "profile":
        c.state.profile = "BulkB"
    elif changed == "collection":
        c.main.col = object()
    elif changed == "closing":
        c.namespace["_profile_generation"] += 1
    else:
        c.state.visible = False
    query.success(result)
    assert c.priorities() == {1: 17.1234}
    assert c.refreshed == [] and c.messages == []


def test_bulk_priority_storage_failure_rolls_back_the_whole_selection(context):
    c = context
    conn = priority_manager.get_connection(c.namespace["_ADDON_DIR"], "BulkA")
    conn.execute("INSERT INTO priorities VALUES (1, 80)")
    conn.execute("CREATE TRIGGER reject_priority BEFORE INSERT ON priorities "
                 "WHEN NEW.card_id=2 BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END")
    conn.commit()
    c.action(c.browser, [1, 2])
    c.pending.pop().finish()
    assert c.priorities() == {1: 80.0} and c.refreshed == []
    assert c.messages == ["root_browser_priority_failed"]


@pytest.fixture
def browser_menu(context):
    c = context

    class Menu:
        def __init__(self, *args):
            self.actions, self.menus = [], []
            self.properties = {}

        def setProperty(self, key, value):
            self.properties[key] = value

        def addSeparator(self):
            pass

        def addAction(self, action):
            self.actions.append(action)

        def addMenu(self, menu):
            self.menus.append(menu)

    class Action:
        def __init__(self, text, parent):
            self.text = text
            self.triggered = SimpleNamespace(callback=None)

    c.namespace.update(
        QMenu=Menu, QAction=Action,
        _browser_priority_toolbar_mod=browser_priority_toolbar,
        qconnect=lambda signal, callback: setattr(signal, "callback", callback),
    )
    c.browser.selected_notes = lambda: [8]
    c.main.col.find_cards = lambda _query: [1, 2, 3]
    _load_function("_browser_selected_incremento_card_ids", c.namespace)
    build_menu = _load_function("_on_browser_context_menu", c.namespace)
    menu = Menu()
    build_menu(c.browser, menu)
    return {action.text: action.triggered.callback for action in menu.menus[0].actions}


@pytest.mark.parametrize("action,kind", [("root_browser_make_topic", "topic"), ("root_browser_make_item", "item")])
def test_browser_conversion_uses_the_selection_shown_when_the_menu_opened(context, browser_menu, action, kind):
    c = context
    converted = []
    c.namespace.update(_KT_NODE_KIND_TOPIC="topic", _KT_NODE_KIND_ITEM="item",
                       _kt_apply_node_kind_to_cards=lambda ids, value: converted.append((ids, value)) or {})
    _load_function("_convert_browser_selection_to_knowledge_kind", c.namespace)
    c.browser.selected_cards = lambda: [3]
    browser_menu[action]()
    assert converted == [([1, 2], kind)]


def test_browser_note_lookup_preserves_selection_order_and_batches_siblings(context):
    c = context
    c.anki_db.execute("ALTER TABLE cards ADD COLUMN nid INTEGER")
    c.anki_db.execute("UPDATE cards SET nid = (id + 1) / 2")
    statements = []

    def rows(sql, *params):
        statements.append(len(params))
        return c.anki_db.execute(sql, params).fetchall()

    c.main.col.db.all = rows
    def get_card(cid):
        # Anki constructs an unsaved card when get_card receives zero.
        return SimpleNamespace(nid=rows("SELECT nid FROM cards WHERE id = ?", cid)[0][0] if cid else 0)
    c.main.col.get_card = get_card
    lookup = _load_function("_ocr_note_ids_for_card_ids", c.namespace)
    ids = [1002, 1, "bad", 0, 1003, *range(1001, 0, -1), 1]
    assert lookup(ids) == [501, 1, *range(500, 1, -1)]
    assert len(statements) == 2 and max(statements) <= 900


@pytest.mark.parametrize("transition", ["none", "profile", "reopen", "closing"])
def test_browser_incremento_context_menu_applies_priority_to_its_captured_selection(context, browser_menu, transition):
    c = context
    if transition == "profile":
        c.state.profile = "BulkB"
    elif transition == "reopen":
        c.main.col = SimpleNamespace(db=c.main.col.db)
    elif transition == "closing":
        c.namespace["_profile_generation"] += 1
    if transition != "none":
        invoked = []
        c.namespace.update(dict.fromkeys((
            "_start_direct_browser_review", "_convert_browser_selection_to_knowledge_kind",
            "_open_custom_schedule_dialog", "_open_browser_a_factor_dialog",
            "_regenerate_pdf_covers_for_browser_selection", "_regenerate_epub_covers_for_browser_selection",
            "_ocr_browser_selection", "_show_browser_hidden_fields", "_show_browser_database_entries",
        ), lambda *args, **kwargs: invoked.append(args)))
        c.namespace.update(_KT_NODE_KIND_TOPIC="topic", _KT_NODE_KIND_ITEM="item")
        for trigger in browser_menu.values():
            trigger()
        for query in c.pending:
            query.finish()
        assert c.priorities() == {} and c.priorities("BulkB") == {}
        assert invoked == [] and c.dialogs == []
        return
    browser_menu["root_browser_set_priority"]()
    c.pending.pop().finish()
    assert c.priorities() == {1: 17.1234, 2: 17.1234}


@pytest.mark.parametrize(
    "prior_factor,edited_factor,expected_state,reopen",
    [(None, None, None, False), (None, 2.2, (2.2, 37.0, 37), False),
     (2.1, None, (2.1, 8.25, 8), False), (2.1, 2.2, (2.2, 8.25, 8), False),
     (None, 2.2, None, True)],
)
def test_single_card_priority_edit_preserves_the_effective_topic_interval(
    tmp_path, monkeypatch, prior_factor, edited_factor, expected_state, reopen,
):
    import db
    import topic_scheduler

    profile, cid = "PriorityProfile", 101
    if prior_factor:
        db.set_topic_schedule(str(tmp_path), profile, cid, prior_factor, 8, precise_interval=8.25)
    card = SimpleNamespace(id=cid, ivl=37, note=lambda: SimpleNamespace(fields=["Topic"]))
    main = SimpleNamespace(col=object(), reviewer=None)
    shown = {}
    monkeypatch.setattr(topic_scheduler, "is_topic_card", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(topic_scheduler, "_resolved_config", lambda _config: {"default_topic_a_factor": 1.7})
    monkeypatch.setitem(sys.modules, "priority_test.backend.topic_scheduler", topic_scheduler)
    monkeypatch.setitem(sys.modules, "priority_test.backend.db", db)

    def dialog(**options):
        shown.update(options)
        if reopen:
            main.col = object()
        return SimpleNamespace(priority=42, exec=lambda: True,
                               a_factor=edited_factor or options["current_a_factor"])

    action = _load_function("_open_priority_dialog_for_card", dict(
        __package__="priority_test", _ADDON_DIR=str(tmp_path), _active_profile=lambda: profile, _profile_generation=0,
        mw=main, get_priority=priority_manager.get_priority,
        set_priority=priority_manager.set_priority, PriorityDialog=dialog,
        configured_priority_lower_is_more_important=lambda: True,
        _t=lambda key, **kwargs: key, tooltip=lambda _text: None,
    ))
    assert action(card) is (not reopen)
    assert (shown["current_a_factor"], shown["current_interval"]) == (
        (prior_factor, 8) if prior_factor else (1.7, 37)
    )
    if reopen:
        assert cid not in priority_manager.get_all_priorities(str(tmp_path), profile)
    else:
        assert priority_manager.get_priority(str(tmp_path), profile, cid) == 42
    if expected_state is None:
        assert not db.topic_schedule_exists(str(tmp_path), profile, cid)
    else:
        assert db.get_topic_schedule_state(str(tmp_path), profile, cid) == expected_state


@pytest.mark.parametrize("selected,expected", [([41], [41]), ([41, 42], [41, 42])],
                         ids=["single-card-row", "all-cards-of-note-row"])
def test_browser_card_actions_respect_the_native_selection_without_adding_siblings(selected, expected):
    lookups = []
    collection = SimpleNamespace(find_cards=lambda query: lookups.append(query) or [41, 42])
    browser = SimpleNamespace(selected_cards=lambda: selected, selected_notes=lambda: [8], col=collection)
    action_ids = _load_function("_browser_selected_incremento_card_ids", {
        "mw": SimpleNamespace(col=collection), "_browser_priority_toolbar_mod": browser_priority_toolbar,
    })

    assert action_ids(browser) == expected
    assert lookups == []


def test_browser_card_actions_accept_an_older_note_only_selection():
    collection = SimpleNamespace(find_cards=lambda query: {"nid:8": [41, 42]}[query])
    browser = SimpleNamespace(selectedNotes=lambda: [8], col=collection)
    action_ids = _load_function("_browser_selected_incremento_card_ids", {
        "mw": SimpleNamespace(col=collection), "_browser_priority_toolbar_mod": browser_priority_toolbar,
    })
    assert action_ids(browser) == [41, 42]


@pytest.mark.parametrize("transition", ["complete", "switch-before-work", "close-during-read", "close-after-work"])
def test_browser_bulk_factor_loads_selection_in_worker_and_drops_stale_callbacks(context, transition):
    import db
    import topic_a_factor_bulk
    import topic_scheduler

    c = context
    card_reads = []
    config = {"default_topic_a_factor": 1.8}
    c.main.addonManager = object()
    def get_card(cid):
        card_reads.append(cid)
        if transition == "close-during-read" and cid == 21:
            c.namespace["_profile_generation"] += 1
        note = SimpleNamespace(tags=["topic" if cid == 21 else "item"], note_type=lambda: {"name": "Basic"})
        return SimpleNamespace(id=cid, ivl=9, note=lambda: note)
    c.main.col.get_card = get_card
    c.namespace.update(
        QInputDialog=SimpleNamespace(getDouble=lambda *_: (2.75, True)),
        _apply_bulk_topic_a_factor=topic_a_factor_bulk.apply_bulk_topic_a_factor,
        _is_topic_card=lambda card, **kwargs: card.topic,
        _load_addon_config=lambda *_: config,
        _configured_default_topic_a_factor=lambda cfg: cfg["default_topic_a_factor"],
        _resolve_topic_card_classifier=topic_scheduler.resolve_topic_card_classifier,
    )
    open_dialog = _load_function("_open_browser_a_factor_dialog", c.namespace)
    open_dialog(c.browser, [21, 22])
    assert card_reads == [] and c.messages == [] and c.refreshed == []
    query = c.pending.pop()
    if transition == "switch-before-work":
        c.state.profile = "other"
    result = query.op(c.main.col)
    if transition == "close-after-work":
        c.state.visible = False
    query.success(result)
    if transition in {"switch-before-work", "close-during-read"}:
        assert card_reads == ([] if transition == "switch-before-work" else [21, 22])
        assert not db.topic_schedule_exists(c.namespace["_ADDON_DIR"], "BulkA", 21)
    else:
        assert db.get_topic_schedule_state(c.namespace["_ADDON_DIR"], "BulkA", 21) == (2.75, 9.0, 9)
        assert not db.topic_schedule_exists(c.namespace["_ADDON_DIR"], "BulkA", 22)
    assert len(c.messages) == len(c.refreshed) == (1 if transition == "complete" else 0)

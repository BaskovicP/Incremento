"""The More menu changes reviewer controls without interrupting a card."""

import json
import ast
import copy
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from backend import i18n
from backend.config_service import configured_reviewer_button_visibility
from backend.item_skip import configured_item_skip_enabled, item_skip_due_label
from backend.topic_postpone import configured_topic_postpone_enabled, topic_postpone_due_label

from frontend import reviewer_button_visibility
from frontend.reviewer_button_visibility import (
    add_reviewer_button_visibility_menu,
    build_reviewer_button_visibility_js,
    effective_reviewer_button_visibility,
)


@pytest.fixture
def reviewer_controls():
    source = Path(__file__).resolve().parents[1] / "__init__.py"
    names = {
        "_add_reviewer_button_visibility_menu", "_sync_reviewer_button_visibility",
        "_reviewer_topic_postpone_enabled", "_reviewer_item_skip_enabled", "_incremento_link_handler",
    }
    nodes = [
        node for node in ast.parse(source.read_text()).body
        if isinstance(node, ast.FunctionDef) and node.name in names
    ]
    scripts, postponed, skipped = [], [], []
    reviewer = SimpleNamespace(
        card=SimpleNamespace(id=42, topic=True), state="answer",
        bottom=SimpleNamespace(web=SimpleNamespace(eval=scripts.append)),
    )
    mw = SimpleNamespace(state="review", reviewer=reviewer, addonManager=object())
    config = {"topic_postpone_mode": "timed", "topic_postpone_minutes": 45}

    def save(_manager, _name, value):
        config.clear()
        config.update(value)

    namespace = {
        **vars(reviewer_button_visibility),
        "__name__": "incremento",
        "mw": mw,
        "_active_profile": lambda: "TestProfile",
        "_load_addon_config": lambda *_: copy.deepcopy(config),
        "_save_addon_config": save,
        "_configured_topic_postpone_enabled": lambda cfg=None: configured_topic_postpone_enabled(
            config if cfg is None else cfg
        ),
        "_topic_postpone_due_label": lambda cfg=None: topic_postpone_due_label(
            config if cfg is None else cfg
        ),
        "_configured_item_skip_enabled": lambda cfg=None: configured_item_skip_enabled(
            config if cfg is None else cfg
        ),
        "_item_skip_due_label": item_skip_due_label,
        "_reviewer_topic_card": lambda card: card is not None and card.topic,
        "_t": i18n.t,
        "_perform_topic_postpone": lambda _reviewer, card: postponed.append(card.id),
        "_perform_item_skip_after_bury": lambda _reviewer, card: skipped.append(card.id),
        "_topic_review_actions": SimpleNamespace(handle_command=lambda *_: False),
        "_ORIGINAL_REVIEWER_LINK_HANDLER": lambda *_: None,
        "configured_reviewer_button_visibility": configured_reviewer_button_visibility,
        "configured_reviewer_button_group_visible": lambda cfg: cfg.get("reviewer_button_group_visible", True),
    }
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), namespace)

    def menu_actions():
        menu = _Menu()
        namespace["_add_reviewer_button_visibility_menu"](reviewer, menu)
        return [action for action in menu.submenus[0].actions if isinstance(action, _Action)]

    def button_action(key):
        return next(
            action for action in menu_actions()
            if action.title == i18n.t(f"reviewer_visibility_show_{key}")
        )

    return SimpleNamespace(
        reviewer=reviewer, config=config, scripts=scripts, postponed=postponed,
        skipped=skipped, button_action=button_action, menu_actions=menu_actions,
        sync=lambda: namespace["_sync_reviewer_button_visibility"](reviewer),
        click=lambda command: namespace["_incremento_link_handler"](reviewer, command),
    )


class _Action:
    def __init__(self, title):
        self.title = title
        self.checkable = False
        self.checked = None
        self.enabled = True
        self.triggered = self
        self.callback = None

    def setCheckable(self, enabled):
        self.checkable = enabled

    def setChecked(self, enabled):
        self.checked = enabled

    def setEnabled(self, enabled):
        self.enabled = enabled

    def connect(self, callback):
        self.callback = callback


class _Menu:
    def __init__(self):
        self.title = None
        self.actions = []
        self.submenus = []

    def addMenu(self, title):
        submenu = _Menu()
        submenu.title = title
        self.submenus.append(submenu)
        return submenu

    def addAction(self, title):
        action = _Action(title)
        self.actions.append(action)
        return action

    def addSeparator(self):
        self.actions.append("separator")


@pytest.mark.parametrize(
    ("locale", "title", "labels"),
    [("hr", "Gumbi za ponavljanje", [
        "Prikaži skup gumba za ponavljanje", "Prikaži gumb Gotovo", "Prikaži gumb Odgodi",
        "Prikaži gumb Preskoči (Kartice stavki i ostale kartice)", "Prikaži gumb Izdvoji",
    ]), ("zh-Hans", "复习按钮", [
        "显示复习按钮组", "显示完成按钮", "显示推迟按钮", "显示跳过按钮（知识项卡片及其他卡片）", "显示提取按钮",
    ])],
)
def test_more_menu_uses_selected_language_and_keeps_stable_toggle_keys(monkeypatch, locale, title, labels):
    monkeypatch.setattr(i18n, "_translator", i18n.Translator(locale))
    menu = _Menu()
    changes = []
    add_reviewer_button_visibility_menu(
        menu, {"done": False, "postpone": True, "extract": True},
        lambda key, value: changes.append((key, value)),
        on_group_toggle=lambda value: changes.append(("group", value)),
    )
    submenu = menu.submenus[0]
    assert submenu.title == title
    actions = [action for action in submenu.actions if isinstance(action, _Action)]
    assert [action.title for action in actions] == labels
    for action in actions:
        action.callback(False)
    assert changes == [("group", False), ("done", False), ("postpone", False), ("skip", False), ("extract", False)]


def test_more_menu_offers_independent_checked_buttons_and_saves_one_choice():
    menu = _Menu()
    changes = []
    visibility = {"done": True, "postpone": False, "extract": True}

    add_reviewer_button_visibility_menu(
        menu, visibility, lambda key, checked: changes.append((key, checked))
    )

    assert len(menu.submenus) == 1
    submenu = menu.submenus[0]
    assert submenu.title == "Review buttons"
    assert [(action.title, action.checkable, action.checked) for action in submenu.actions] == [
        ("Show Done button", True, True),
        ("Show Postpone button", True, False),
        ("Show Skip button (Item and other cards)", True, True),
        ("Show Extract button", True, True),
    ]
    submenu.actions[1].callback(True)
    assert changes == [("postpone", True)]


def test_show_postpone_in_more_can_enable_postponement_when_disabled(reviewer_controls):
    action = reviewer_controls.button_action("postpone")
    assert action.checked is False

    action.callback(True)

    assert reviewer_controls.button_action("postpone").checked is True
    assert configured_topic_postpone_enabled(reviewer_controls.config) is True
    assert topic_postpone_due_label(reviewer_controls.config) == "45m"

    reviewer_controls.button_action("postpone").callback(False)
    assert reviewer_controls.button_action("postpone").checked is False
    assert configured_topic_postpone_enabled(reviewer_controls.config) is True


def test_more_menu_marks_buttons_unavailable_on_other_card_types(reviewer_controls):
    reviewer_controls.button_action("postpone").callback(True)
    reviewer_controls.reviewer.card.topic = False

    group, done, postpone, skip, extract = reviewer_controls.menu_actions()

    assert [(action.title, action.enabled) for action in (group, done, postpone, skip, extract)] == [
        ("Show review button group", True),
        ("Show Done button (Topic cards)", False),
        ("Show Postpone button (Topic cards)", False),
        ("Show Skip button", True),
        ("Show Extract button", True),
    ]
    assert postpone.checked is True
    reviewer_controls.reviewer.card.topic = True
    topic_postpone = reviewer_controls.button_action("postpone")
    assert topic_postpone.enabled and topic_postpone.checked
    topic_skip = reviewer_controls.menu_actions()[3]
    assert topic_skip.title == "Show Skip button (Item and other cards)"
    assert topic_skip.enabled is False


def test_more_menu_hides_and_restores_the_current_skip_button_independently(reviewer_controls):
    reviewer_controls.reviewer.card.topic = False
    reviewer_controls.reviewer.state = "question"
    config = reviewer_controls.config
    config.update(item_skip_enabled=True, item_skip_minutes=45,
                  reviewer_button_visibility={"extract": True, "done": False})
    skip = reviewer_controls.button_action("skip")
    assert skip.enabled and skip.checked

    skip.callback(False)

    assert not reviewer_controls.button_action("skip").checked
    assert config["reviewer_button_visibility"] == {"extract": True, "done": False, "skip": False}
    script = "\n".join(reviewer_controls.scripts)
    assert "#incremento-item-skip-cell { display: none !important; }" in script
    assert "#incremento-reviewer-extract-cell { display: none !important; }" not in script
    reviewer_controls.scripts.clear()

    reviewer_controls.button_action("skip").callback(True)

    assert reviewer_controls.button_action("skip").checked
    assert config["reviewer_button_visibility"] == {"extract": True, "done": False, "skip": True}
    assert configured_item_skip_enabled(config) and item_skip_due_label(config) == "45m"
    script = "\n".join(reviewer_controls.scripts)
    assert "#incremento-item-skip-cell { display: none !important; }" not in script
    assert "showQuestion(" not in script
    assert reviewer_controls.skipped == []


@pytest.mark.parametrize(("key", "side", "locale", "label"), [
    ("postpone", "question", "hr", "Odgodi"), ("postpone", "answer", "zh-Hans", "推迟"),
    ("skip", "question", "hr", "Preskoči"), ("skip", "question", "zh-Hans", "跳过"),
])
def test_timed_reviewer_button_renders_and_acts_only_on_its_current_card_and_side(
    reviewer_controls, monkeypatch, key, side, locale, label,
):
    monkeypatch.setattr(i18n, "_translator", i18n.Translator(locale))
    reviewer = reviewer_controls.reviewer
    is_topic = key == "postpone"
    cell_id = "incremento-topic-postpone-cell" if is_topic else "incremento-item-skip-cell"
    actions = reviewer_controls.postponed if is_topic else reviewer_controls.skipped
    reviewer.card.topic = is_topic
    reviewer.state = side
    reviewer_controls.config["item_skip_minutes"] = 45

    action = reviewer_controls.button_action(key)
    assert not action.checked
    action.callback(True)
    reviewer_controls.sync()
    visible = reviewer_controls.scripts[:]
    reviewer_controls.scripts.clear()
    if is_topic:
        reviewer.card.topic = False
    else:
        reviewer.state = "answer"
    reviewer_controls.sync()

    harness = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const [side, label, cellId, visible, unavailable] = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const answer = {id: side === 'question' ? 'ansbut' : 'defease'};
const originalCell = {id: 'native', children: [answer]};
const extractCell = {id: 'incremento-reviewer-extract-cell'};
const cells = [originalCell, extractCell];
const row = {
  querySelector: selector => cells.find(cell => '#' + cell.id === selector) || null,
  appendChild: cell => cells.push(cell),
  insertBefore(cell, reference) {
    if (reference) cells.splice(cells.indexOf(reference), 0, cell);
    else this.appendChild(cell);
  },
};
answer.closest = tag => tag === 'tr' ? row : null;
const document = {
  getElementById: id => cells.find(cell => cell.id === id),
  querySelector: selector => selector.includes(side === 'question' ? '#ansbut' : 'button[data-ease]') ? answer : null,
  createElement: tag => ({
    tag, children: [], setAttribute(name, value) { this[name] = value; },
    appendChild(child) { this.children.push(child); },
    remove() { cells.splice(cells.indexOf(this), 1); },
  }),
};
let command;
const context = vm.createContext({document, pycmd: value => { command = value; }});
visible.forEach(script => vm.runInContext(script, context));
assert.deepEqual(cells.map(cell => cell.id), ['native', cellId, extractCell.id]);
assert.equal(originalCell.children[0], answer);
const [button] = cells[1].children;
assert.equal(button.tag, 'button');
assert.equal(button['data-ease'], undefined);
assert.equal(button.textContent, label);
assert.equal(button.children[0].textContent, '45m');
button.onclick();
unavailable.forEach(script => vm.runInContext(script, context));
assert.deepEqual(cells, [originalCell, extractCell]);
process.stdout.write(command);
"""
    result = subprocess.run(
        ["node", "-e", harness],
        input=json.dumps([side, label, cell_id, visible, reviewer_controls.scripts]),
        text=True, capture_output=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr

    reviewer_controls.click(result.stdout)
    assert actions == []
    reviewer.card.topic = is_topic
    reviewer.state = side
    reviewer_controls.click(result.stdout)
    assert actions == [42]
    reviewer.card.id = 43
    reviewer_controls.click(result.stdout)
    assert actions == [42]


def test_hidden_button_slots_reappear_immediately_without_rebuilding_card():
    hidden = build_reviewer_button_visibility_js(
        {"done": False, "postpone": False, "skip": False, "extract": False}
    )
    visible = build_reviewer_button_visibility_js(
        {"done": True, "postpone": True, "skip": True, "extract": True}
    )
    harness = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const [hidden, visible] = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const nodes = new Map();
const document = {
  getElementById: id => nodes.get(id),
  createElement: () => ({remove() { nodes.delete(this.id); }}),
  head: {appendChild(node) { nodes.set(node.id, node); }},
};
const context = vm.createContext({document});
vm.runInContext(hidden, context);
const style = nodes.get('incremento-reviewer-button-visibility');
for (const id of ['incremento-topic-done-cell', 'incremento-topic-postpone-cell',
                  'incremento-item-skip-cell', 'incremento-reviewer-extract-cell']) {
  assert.match(style.textContent, new RegExp('#' + id + '\\s*\\{\\s*display:\\s*none'));
}
assert.doesNotMatch(style.textContent, /#ansbut|button\[data-ease\]/);
vm.runInContext(visible, context);
assert.equal(nodes.has('incremento-reviewer-button-visibility'), false);
"""
    result = subprocess.run(
        ["node", "-e", harness], input=json.dumps([hidden, visible]),
        text=True, capture_output=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr


def test_group_collapse_restores_individual_button_preferences():
    preferences = {"done": False, "postpone": True, "skip": True, "extract": True}
    assert effective_reviewer_button_visibility(preferences, False) == {
        "done": False, "postpone": False, "skip": False, "extract": False,
    }
    assert effective_reviewer_button_visibility(preferences, True) == preferences
    assert preferences == {"done": False, "postpone": True, "skip": True, "extract": True}


def test_more_menu_offers_group_toggle_and_keeps_individual_preferences():
    menu = _Menu()
    changes = []
    add_reviewer_button_visibility_menu(
        menu, {"done": False, "postpone": True, "extract": True},
        lambda key, checked: changes.append((key, checked)),
        group_visible=False,
        on_group_toggle=lambda checked: changes.append(("group", checked)),
    )
    submenu = menu.submenus[0]
    assert submenu.actions[0].title == "Show review button group"
    assert submenu.actions[0].checked is False
    assert [(action.title, action.checked) for action in submenu.actions[2:]] == [
        ("Show Done button", False),
        ("Show Postpone button", True),
        ("Show Skip button (Item and other cards)", True),
        ("Show Extract button", True),
    ]
    assert all(action.enabled is False for action in submenu.actions[2:])
    submenu.actions[0].callback(True)
    assert changes == [("group", True)]


def test_reviewer_shortcut_toggles_only_group_for_current_profile():
    source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
    node = next(item for item in ast.parse(source).body
                if isinstance(item, ast.FunctionDef)
                and item.name == "_toggle_reviewer_button_group")
    reviewer = SimpleNamespace(card=SimpleNamespace(id=42))
    mw = SimpleNamespace(state="review", reviewer=reviewer, addonManager=object())
    config = {"reviewer_button_group_visible": True,
              "reviewer_button_visibility": {"done": False, "postpone": True, "extract": True},
              "future_setting": "keep"}
    writes = []
    updates = []

    def save(_manager, _name, value):
        writes.append(copy.deepcopy(value))
        config.clear()
        config.update(value)

    namespace = {
        "mw": mw,
        "_load_addon_config": lambda *_: copy.deepcopy(config),
        "_save_addon_config": save,
        "configured_reviewer_button_group_visible": lambda cfg: cfg.get("reviewer_button_group_visible", True),
        "_sync_reviewer_button_visibility": updates.append,
        "__name__": "incremento",
    }
    exec(compile(ast.Module(body=[node], type_ignores=[]), "__init__.py", "exec"), namespace)
    toggle = namespace[node.name]
    toggle()
    assert writes[-1] == {
        "reviewer_button_group_visible": False,
        "reviewer_button_visibility": {
            "done": False, "postpone": True, "extract": True,
        },
        "future_setting": "keep",
    }
    toggle()
    assert writes[-1]["reviewer_button_group_visible"] is True
    assert updates == [reviewer, reviewer]
    mw.state = "deckBrowser"
    toggle()
    assert len(writes) == 2


def test_more_menu_hook_syncs_visibility():
    source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
    assert "gui_hooks.reviewer_will_show_context_menu.append(_add_reviewer_button_visibility_menu)" in source
    assert "build_reviewer_button_visibility_js(" in source
    assert "effective_reviewer_button_visibility(" in source


def test_group_shortcut_uses_existing_configurable_action_registration():
    source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
    assert 'qconnect(_reviewer_buttons_shortcut.activated, _toggle_reviewer_button_group)' in source
    assert '_register_shortcut_action("toggle_reviewer_buttons", _reviewer_buttons_shortcut)' in source


def test_more_menu_saves_only_selected_button_and_ignores_stale_profile():
    source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
    node = next(
        item for item in ast.parse(source).body
        if isinstance(item, ast.FunctionDef)
        and item.name == "_add_reviewer_button_visibility_menu"
    )
    reviewer = SimpleNamespace(card=SimpleNamespace(id=42))
    mw = SimpleNamespace(state="review", reviewer=reviewer, addonManager=object())
    profile = ["Profile A"]
    config = {"reviewer_button_visibility": {
        "done": True, "postpone": True, "extract": True,
    }, "future_setting": "keep"}
    writes = []
    updates = []

    def save(_manager, _name, value):
        writes.append(copy.deepcopy(value))
        config.clear()
        config.update(value)

    namespace = {
        "mw": mw,
        "_active_profile": lambda: profile[0],
        "_load_addon_config": lambda *_: copy.deepcopy(config),
        "_save_addon_config": save,
        "configured_reviewer_button_visibility": configured_reviewer_button_visibility,
        "configured_reviewer_button_group_visible": lambda cfg: cfg.get("reviewer_button_group_visible", True),
        "_configured_topic_postpone_enabled": configured_topic_postpone_enabled,
        "_configured_item_skip_enabled": configured_item_skip_enabled,
        "_reviewer_topic_card": lambda card: card is reviewer.card,
        "add_reviewer_button_visibility_menu": add_reviewer_button_visibility_menu,
        "_sync_reviewer_button_visibility": updates.append,
        "__name__": "incremento",
    }
    exec(compile(ast.Module(body=[node], type_ignores=[]), "__init__.py", "exec"), namespace)
    menu = _Menu()
    namespace[node.name](reviewer, menu)
    actions = {action.title: action for action in menu.submenus[0].actions if isinstance(action, _Action)}
    actions["Show Done button"].callback(False)
    assert writes == [{"reviewer_button_visibility": {
        "done": False, "postpone": True, "extract": True,
    }, "future_setting": "keep"}]
    assert updates == [reviewer]

    actions["Show review button group"].callback(False)
    assert writes[-1] == {
        "reviewer_button_visibility": {
            "done": False, "postpone": True, "extract": True,
        },
        "reviewer_button_group_visible": False,
        "future_setting": "keep",
    }
    assert updates == [reviewer, reviewer]

    profile[0] = "Profile B"
    actions["Show Postpone button"].callback(False)
    actions["Show review button group"].callback(True)
    assert len(writes) == 2
    assert len(updates) == 2

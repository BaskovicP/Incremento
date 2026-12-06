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
from backend.topic_postpone import configured_topic_postpone_enabled, topic_postpone_due_label

from frontend import reviewer_button_visibility
from frontend.reviewer_button_visibility import (
    add_reviewer_button_visibility_menu,
    build_reviewer_button_visibility_js,
    effective_reviewer_button_visibility,
)


@pytest.fixture
def postpone_reviewer():
    source = Path(__file__).resolve().parents[1] / "__init__.py"
    names = {
        "_add_reviewer_button_visibility_menu", "_sync_reviewer_button_visibility",
        "_reviewer_topic_postpone_enabled", "_incremento_link_handler",
    }
    nodes = [
        node for node in ast.parse(source.read_text()).body
        if isinstance(node, ast.FunctionDef) and node.name in names
    ]
    scripts, postponed = [], []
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
        "_reviewer_topic_card": lambda card: card is not None and card.topic,
        "_t": i18n.t,
        "_perform_topic_postpone": lambda _reviewer, card: postponed.append(card.id),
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

    def show_postpone_action():
        return next(
            action for action in menu_actions()
            if action.title == i18n.t("reviewer_visibility_show_postpone")
        )

    return SimpleNamespace(
        reviewer=reviewer, config=config, scripts=scripts, postponed=postponed,
        show_postpone_action=show_postpone_action, menu_actions=menu_actions,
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
    [("hr", "Gumbi za ponavljanje", ["Prikaži skup gumba za ponavljanje", "Prikaži gumb Gotovo", "Prikaži gumb Odgodi", "Prikaži gumb Izdvoji"]),
     ("zh-Hans", "复习按钮", ["显示复习按钮组", "显示完成按钮", "显示推迟按钮", "显示提取按钮"])],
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
    assert changes == [("group", False), ("done", False), ("postpone", False), ("extract", False)]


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
        ("Show Extract button", True, True),
    ]
    submenu.actions[1].callback(True)
    assert changes == [("postpone", True)]


def test_show_postpone_in_more_can_enable_postponement_when_disabled(postpone_reviewer):
    action = postpone_reviewer.show_postpone_action()
    assert action.checked is False

    action.callback(True)

    assert postpone_reviewer.show_postpone_action().checked is True
    assert configured_topic_postpone_enabled(postpone_reviewer.config) is True
    assert topic_postpone_due_label(postpone_reviewer.config) == "45m"

    postpone_reviewer.show_postpone_action().callback(False)
    assert postpone_reviewer.show_postpone_action().checked is False
    assert configured_topic_postpone_enabled(postpone_reviewer.config) is True


def test_more_menu_marks_topic_only_buttons_unavailable_on_items(postpone_reviewer):
    postpone_reviewer.show_postpone_action().callback(True)
    postpone_reviewer.reviewer.card.topic = False

    group, done, postpone, extract = postpone_reviewer.menu_actions()

    assert [(action.title, action.enabled) for action in (group, done, postpone, extract)] == [
        ("Show review button group", True),
        ("Show Done button (Topic cards)", False),
        ("Show Postpone button (Topic cards)", False),
        ("Show Extract button", True),
    ]
    assert postpone.checked is True
    postpone_reviewer.reviewer.card.topic = True
    topic_postpone = postpone_reviewer.show_postpone_action()
    assert topic_postpone.enabled and topic_postpone.checked


@pytest.mark.parametrize(("side", "locale", "label"), [
    ("question", "hr", "Odgodi"), ("answer", "zh-Hans", "推迟"),
])
def test_topic_postpone_renders_and_runs_without_grading_either_side(
    postpone_reviewer, monkeypatch, side, locale, label,
):
    monkeypatch.setattr(i18n, "_translator", i18n.Translator(locale))
    postpone_reviewer.reviewer.state = side
    postpone_reviewer.show_postpone_action().callback(True)
    postpone_reviewer.sync()
    on_topic = postpone_reviewer.scripts[:]
    postpone_reviewer.scripts.clear()
    postpone_reviewer.reviewer.card.topic = False
    postpone_reviewer.sync()

    harness = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const [side, label, onTopic, onItem] = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const cells = [];
const answer = {id: side === 'question' ? 'ansbut' : 'defease'};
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
onTopic.forEach(script => vm.runInContext(script, context));
assert.deepEqual(cells.map(cell => cell.id), ['incremento-topic-postpone-cell']);
const [button] = cells[0].children;
assert.equal(button.tag, 'button');
assert.equal(button['data-ease'], undefined);
assert.equal(button.textContent, label);
assert.equal(button.children[0].textContent, '45m');
button.onclick();
onItem.forEach(script => vm.runInContext(script, context));
assert.equal(cells.length, 0);
process.stdout.write(command);
"""
    result = subprocess.run(
        ["node", "-e", harness],
        input=json.dumps([side, label, on_topic, postpone_reviewer.scripts]),
        text=True, capture_output=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr

    postpone_reviewer.click(result.stdout)
    assert postpone_reviewer.postponed == []
    postpone_reviewer.reviewer.card.topic = True
    postpone_reviewer.click(result.stdout)
    assert postpone_reviewer.postponed == [42]
    postpone_reviewer.reviewer.card.id = 43
    postpone_reviewer.click(result.stdout)
    assert postpone_reviewer.postponed == [42]


def test_hidden_button_slots_reappear_immediately_without_rebuilding_card():
    hidden = build_reviewer_button_visibility_js(
        {"done": False, "postpone": False, "extract": False}
    )
    visible = build_reviewer_button_visibility_js(
        {"done": True, "postpone": True, "extract": True}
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
for (const id of ['incremento-topic-done-cell', 'incremento-topic-postpone-cell', 'incremento-reviewer-extract-cell']) {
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
    preferences = {"done": False, "postpone": True, "extract": True}
    assert effective_reviewer_button_visibility(preferences, False) == {
        "done": False, "postpone": False, "extract": False,
    }
    assert effective_reviewer_button_visibility(preferences, True) == preferences
    assert preferences == {"done": False, "postpone": True, "extract": True}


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

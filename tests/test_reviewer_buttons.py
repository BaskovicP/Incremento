import ast
from functools import cached_property
from pathlib import Path
from types import SimpleNamespace

import pytest

import reviewer_buttons as buttons
import topic_scheduler


def test_reviewer_event_uses_one_config_snapshot_for_classification_and_buttons(monkeypatch):
    calls = []
    config = {"use_fail_pass_on_items": False}
    monkeypatch.setattr(buttons, "_resolved_config", lambda value=None: calls.append(value) or config)
    monkeypatch.setattr(buttons, "resolve_topic_card_classifier", lambda value: ("classifier", value), raising=False)
    monkeypatch.setattr(buttons, "is_topic_card", lambda card, **kwargs: calls.append(kwargs) or False)
    assert buttons.reviewer_button_mode(object()) == "standard"
    assert calls == [None, {"classifier": ("classifier", config)}]


def _load_answer_render(**dependencies):
    source = Path(__file__).resolve().parents[1] / "__init__.py"
    names = {
        "_ReviewerAnswerRender", "_current_answer_render", "_reviewer_button_mode",
        "_topic_review_buttons", "_incremento_default_ease", "_incremento_button_time",
        "_incremento_show_ease_buttons",
    }
    definitions = [
        node for node in ast.parse(source.read_text()).body
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in names
    ]
    namespace = {
        "cached_property": cached_property,
        "_sync_topic_answer_button_style": lambda _reviewer: None,
        "_sync_reviewer_extract_button": lambda _reviewer: None,
        "_reviewer_answer_render": None,
        **dependencies,
    }
    exec(compile(ast.Module(body=definitions, type_ignores=[]), str(source), "exec"), namespace)
    return namespace


def test_native_answer_render_reads_current_topic_schedule_once_and_redraws_with_new_config(monkeypatch):
    config = {"use_fail_pass_on_items": True, "topic_card_tags": ["topic"]}
    config_reads = []
    note_reads = []
    state_reads = []
    rule_reads = []

    def read_config(*_args):
        config_reads.append(True)
        return config.copy()

    def read_note():
        note_reads.append(True)
        return SimpleNamespace(tags=["topic"], note_type=lambda: {"name": "Basic"})

    def read_state(*_args, **_kwargs):
        state_reads.append(True)
        return 3.5, 10.0, 10

    def read_rule(*_args):
        rule_reads.append(True)
        return None

    monkeypatch.setattr(buttons, "_resolved_config", lambda cfg=None: read_config() if cfg is None else cfg)
    monkeypatch.setattr(topic_scheduler, "_resolved_config", lambda cfg=None: read_config() if cfg is None else cfg)
    monkeypatch.setattr(topic_scheduler, "get_topic_schedule_state", read_state)
    monkeypatch.setattr(topic_scheduler, "get_custom_schedule_rule", read_rule)
    monkeypatch.setattr(topic_scheduler, "_active_profile", lambda: "Synthetic")
    collection = SimpleNamespace(conf={"estTimes": True})
    main_window = SimpleNamespace(col=collection, addonManager=None)
    card = SimpleNamespace(id=11, ivl=10, note=read_note)
    reviewer = SimpleNamespace(card=card, mw=main_window)
    native_labels = ["native again", "native hard", "native good", "native easy"]
    rendered = []

    def native_render(active_reviewer):
        # Anki's native answer render asks for the default first, then passes
        # the list through its hook, then asks each visible button for a label.
        default = namespace["_incremento_default_ease"](active_reviewer)
        choices = namespace["_topic_review_buttons"](
            ((1, "Again"), (2, "Hard"), (3, "Good"), (4, "Easy")), active_reviewer, active_reviewer.card
        )
        rendered.append((default, [
            (name, namespace["_incremento_button_time"](active_reviewer, ease, native_labels))
            for ease, name in choices
        ]))

    namespace = _load_answer_render(
        mw=main_window,
        _active_profile=lambda: "Synthetic",
        _load_addon_config=read_config,
        _reviewer_button_mode_for_card=buttons.reviewer_button_mode,
        _item_fail_pass_buttons=buttons.item_fail_pass_buttons,
        _remap_item_fail_pass_ease=buttons.remap_item_fail_pass_ease,
        _topic_due_label=topic_scheduler.topic_due_label,
        _topic_due_labels=topic_scheduler.topic_due_labels,
        TOPIC_REVIEW_BUTTONS=topic_scheduler.TOPIC_REVIEW_BUTTONS,
        _ORIGINAL_REVIEWER_SHOW_EASE_BUTTONS=native_render,
        _ORIGINAL_REVIEWER_DEFAULT_EASE=lambda _reviewer: 3,
        _ORIGINAL_REVIEWER_BUTTON_TIME=lambda _reviewer, ease, labels: labels[ease - 1],
    )

    namespace["_incremento_show_ease_buttons"](reviewer)
    assert rendered.pop() == (2, [
        ("More", '<span class="nobold">32d</span>'),
        ("Same", '<span class="nobold">35d</span>'),
        ("Less", '<span class="nobold">38d</span>'),
    ])
    assert tuple(map(len, (config_reads, note_reads, state_reads, rule_reads))) == (1, 1, 1, 1)

    config["add_card_item_tags"] = ["topic"]
    namespace["_incremento_show_ease_buttons"](reviewer)
    assert rendered == [(2, [("Fail", "native again"), ("Pass", "native good")])]
    assert tuple(map(len, (config_reads, note_reads, state_reads, rule_reads))) == (2, 2, 1, 1)


@pytest.mark.parametrize("changed", ["card", "collection", "profile"])
def test_native_answer_render_discards_stale_scope_after_nested_failure(changed):
    profile = ["Synthetic"]
    mw = SimpleNamespace(col=object(), addonManager=None)
    outer = SimpleNamespace(card=object())
    inner = SimpleNamespace(card=object())
    config = {"mode": "topic"}

    def native_render(reviewer):
        if reviewer is inner:
            assert current_mode(inner, inner.card) == "standard"
            raise RuntimeError("native render failed")

        assert current_mode(outer, outer.card) == "topic"
        config["mode"] = "standard"
        with pytest.raises(RuntimeError, match="native render failed"):
            show_answers(inner)
        assert current_mode(outer, outer.card) == "topic"

        if changed == "card":
            outer.card = object()
        elif changed == "collection":
            mw.col = object()
        else:
            profile[0] = "Other"
        assert current_mode(outer, outer.card) == "standard"

    namespace = _load_answer_render(
        mw=mw,
        _active_profile=lambda: profile[0],
        _load_addon_config=lambda *_args: config.copy(),
        _reviewer_button_mode_for_card=lambda card, config=config: config["mode"],
        _ORIGINAL_REVIEWER_SHOW_EASE_BUTTONS=native_render,
    )
    show_answers = namespace["_incremento_show_ease_buttons"]
    current_mode = namespace["_reviewer_button_mode"]

    show_answers(outer)
    assert current_mode(outer, outer.card) == "standard"
    assert namespace["_reviewer_answer_render"] is None


def test_configured_use_fail_pass_on_items_reads_config():
    assert buttons.configured_use_fail_pass_on_items({}) is True
    assert buttons.configured_use_fail_pass_on_items(
        {"use_fail_pass_on_items": True}
    ) is True
    assert buttons.configured_use_fail_pass_on_items(
        {"use_fail_pass_on_items": False}
    ) is False


def test_item_pass_ease_for_button_count_is_always_good():
    assert buttons.item_pass_ease_for_button_count(2) == 3
    assert buttons.item_pass_ease_for_button_count(3) == 3
    assert buttons.item_pass_ease_for_button_count(4) == 3


def test_item_fail_pass_buttons_use_positional_shortcuts():
    assert buttons.item_fail_pass_buttons(4) == ((1, "Fail"), (2, "Pass"))
    assert buttons.item_fail_pass_buttons(3) == ((1, "Fail"), (2, "Pass"))
    assert buttons.item_fail_pass_buttons(2) == ((1, "Fail"), (2, "Pass"))


def test_item_pass_remaps_to_graduating_good_for_new_cards():
    class _Card:
        type = 0
        queue = 0

    card = _Card()
    assert buttons.item_pass_ease_for_card(card, 2) == 3
    assert buttons.remap_item_fail_pass_ease(card, 2) == 3
    assert buttons.item_fail_pass_buttons(2, card) == ((1, "Fail"), (2, "Pass"))


def test_item_pass_remaps_to_graduating_good_for_learning_cards():
    class _Card:
        type = 1
        queue = 1

    card = _Card()
    assert buttons.item_pass_ease_for_card(card, 2) == 3
    assert buttons.remap_item_fail_pass_ease(card, 2) == 3
    assert buttons.item_fail_pass_buttons(2, card) == ((1, "Fail"), (2, "Pass"))


def test_item_pass_remaps_to_good_for_review_cards():
    class _Card:
        type = 2
        queue = 2

    card = _Card()
    assert buttons.item_pass_ease_for_card(card, 4) == 3
    assert buttons.remap_item_fail_pass_ease(card, 2) == 3
    assert buttons.item_fail_pass_buttons(4, card) == ((1, "Fail"), (2, "Pass"))


def test_item_fail_always_remains_again():
    for card_type, queue in ((0, 0), (1, 1), (3, 3), (2, 2)):
        card = type("_Card", (), {"type": card_type, "queue": queue})()
        assert buttons.remap_item_fail_pass_ease(card, 1) == 1


def test_reviewer_button_mode_prefers_topic_cards():
    class _Card:
        pass

    card = _Card()
    original = buttons.is_topic_card
    try:
        buttons.is_topic_card = lambda _card, **_kwargs: True
        assert buttons.reviewer_button_mode(card, use_fail_pass_on_items=True) == "topic"
    finally:
        buttons.is_topic_card = original


def test_reviewer_button_mode_enables_items_fail_pass_for_non_topics():
    class _Card:
        pass

    card = _Card()
    original = buttons.is_topic_card
    try:
        buttons.is_topic_card = lambda _card, **_kwargs: False
        assert (
            buttons.reviewer_button_mode(card, use_fail_pass_on_items=True)
            == "items_fail_pass"
        )
        assert (
            buttons.reviewer_button_mode(card, use_fail_pass_on_items=False)
            == "standard"
        )
    finally:
        buttons.is_topic_card = original


def test_translated_buttons_preserve_positional_grading_contract():
    import backend.i18n as i18n
    old = i18n.get_locale()
    try:
        i18n.initialize_language('hr')
        assert buttons.item_fail_pass_buttons(4) == ((1, 'Ne znam'), (2, 'Znam'))
        assert buttons.remap_item_fail_pass_ease(None, 2) == 3
    finally:
        i18n.initialize_language(old)

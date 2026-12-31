import config_service
import pytest


@pytest.mark.parametrize('stored,expected', [(None, True), (False, False), ('off', False)])
def test_button_hover_help_defaults_on_and_respects_the_saved_preference(stored, expected):
    raw = {} if stored is None else {'button_hover_help': stored}
    assert config_service.normalize_config(raw)['button_hover_help'] is expected


@pytest.mark.parametrize('value,expected', [
    (None, {}), ([], {}),
    ({'A': {'mode': 'priority', 'reverse': True, 'random_seed': 42}},
     {'A': {'mode': 'priority', 'reverse': True, 'random_seed': 42}}),
    ({'A': {'mode': [], 'reverse': 'false', 'random_seed': True}, '': {}, 'B': None},
     {'A': {'mode': 'title', 'reverse': False, 'random_seed': 0}}),
])
def test_bookshelf_sort_preferences_normalize_without_mutating_input(value, expected):
    from copy import deepcopy
    raw = {'bookshelf_sort_by_profile': value, 'future': {'keep': True}}
    original = deepcopy(raw)
    normalized = config_service.normalize_config(raw)
    assert normalized['bookshelf_sort_by_profile'] == expected
    assert normalized['future'] == {'keep': True}
    assert raw == original
    assert config_service.normalize_config(normalized) == normalized


def test_bookshelf_reading_queues_keep_valid_card_ids_in_profile_order():
    queues = {'A': [8, 3, 8, True, -4, None, 2**63, 2], 'B': [2, 8], '': [7], 'Invalid': '3'}
    raw = {'bookshelf_reading_queue_by_profile': queues}
    normalized = config_service.normalize_config(raw)
    assert normalized['bookshelf_reading_queue_by_profile'] == {'A': [8, 3, 2], 'B': [2, 8]}
    assert queues['A'] == [8, 3, 8, True, -4, None, 2**63, 2]
    assert config_service.normalize_config(normalized) == normalized


def test_reading_plan_keeps_only_ordered_cards_and_scopes_completion_by_profile():
    plans = {
        'A': {'order': [9, True, 6, 9, -1, 2**63, 2], 'completed': [2, 99, 9, False]},
        'B': {'order': [9], 'completed': 'malformed'},
        '': {'order': [1]},
    }

    normalized = config_service.normalize_config({'bookshelf_reading_plan_by_profile': plans})

    assert normalized['bookshelf_reading_plan_by_profile'] == {
        'A': {'order': [9, 6, 2], 'completed': [9, 2]},
        'B': {'order': [9], 'completed': []},
    }
    assert config_service.normalize_config({})['bookshelf_reading_plan_by_profile'] == {}
    assert plans['A']['completed'] == [2, 99, 9, False]
    assert config_service.normalize_config(normalized) == normalized


@pytest.mark.parametrize('value,expected', [
    (None, {}), ([], {}),
    ({'A': 42, 'B': 'all', 'C': 'unlisted', 'D': 'no_reason', 'E': 2**63 - 1},
     {'A': 42, 'B': 'all', 'C': 'unlisted', 'D': 'no_reason', 'E': 2**63 - 1}),
    ({'A': True, 'B': 0, 'C': -1, 'D': 2**63, 'E': '42', 'F': [], 'G': {},
      'H': 1.0, 'I': 'unknown', '': 3, 'x' * 256: 4}, {}),
])
def test_bookshelf_selected_list_normalizes_profile_scoped_ids_and_builtin_filters(value, expected):
    raw = {'bookshelf_selected_list_by_profile': value}
    normalized = config_service.normalize_config(raw)
    assert normalized['bookshelf_selected_list_by_profile'] == expected
    assert config_service.normalize_config(normalized) == normalized


def test_bookshelf_list_order_defaults_to_alphabetical_for_legacy_config():
    assert config_service.normalize_config({})['bookshelf_list_order_by_profile'] == {}


def test_bookshelf_list_order_keeps_distinct_sqlite_ids_in_each_profile():
    order = {'A': [8, 3, 8, True, 0, -4, None, 2**63, 2**63 - 1], 'B': [3, 8],
             '': [7], 'Invalid': '3'}
    normalized = config_service.normalize_config({'bookshelf_list_order_by_profile': order})
    assert normalized['bookshelf_list_order_by_profile'] == {'A': [8, 3, 2**63 - 1], 'B': [3, 8]}
    assert order['A'] == [8, 3, 8, True, 0, -4, None, 2**63, 2**63 - 1]
    assert config_service.normalize_config(normalized) == normalized


@pytest.mark.parametrize('value,expected', [
    (None, ['read_progress', 'cards_created', 'page_count']),
    ('tags', ['read_progress', 'cards_created', 'page_count']),
    ({'tags': True}, ['read_progress', 'cards_created', 'page_count']),
    ([], []),
    (['tags', 'page_count', 'tags', 'unknown', None, {}], ['page_count', 'tags']),
])
def test_bookshelf_caption_choices_default_to_the_three_stats_and_allow_title_only(value, expected):
    raw = {'bookshelf_caption_fields': value, 'future': {'keep': True}}
    normalized = config_service.normalize_config(raw)
    assert normalized['bookshelf_caption_fields'] == expected
    assert normalized['future'] == raw['future']
    assert raw['bookshelf_caption_fields'] == value
    assert config_service.normalize_config(normalized) == normalized


@pytest.mark.parametrize('value,expected', [(True, True), (False, False), ('off', False), ('true', True), (None, False)])
def test_study_workspace_preference_normalizes_without_changing_saved_links_or_layouts(value, expected):
    raw = dict(study_workspace_enabled=value, future_setting={'keep': True},
               study_layout_by_profile={'A': {'book': {'focus': True}}})
    normalized = config_service.normalize_config(raw)
    assert normalized['study_workspace_enabled'] is expected
    assert normalized['study_layout_by_profile'] == raw['study_layout_by_profile']
    assert normalized['future_setting'] == {'keep': True}
    assert config_service.normalize_config(normalized) == normalized


def test_study_workspace_defaults_to_normal_review():
    import json
    from pathlib import Path

    shipped = json.loads((Path(__file__).resolve().parents[1] / 'config.json').read_text())
    assert config_service.normalize_config({})['study_workspace_enabled'] is False
    assert shipped['study_workspace_enabled'] is False


def test_annotation_default_is_yellow_and_saved_colors_are_normalized_per_profile():
    raw = {'reader_default_highlight_color_by_profile': {
        'A': ' #AbC ', 'B': 'BLUE', 'invalid': 'url(unsafe)', 'snapshot': 'snapshot',
        '': 'green', 'wrong-type': None}, 'future_setting': {'keep': True}}
    config = config_service.normalize_config(raw)
    assert config['reader_default_highlight_color_by_profile'] == {'A': '#aabbcc', 'B': 'blue'}
    assert config_service.configured_reader_default_highlight_color(config, 'A') == '#aabbcc'
    assert config_service.configured_reader_default_highlight_color(config, 'B') == 'blue'
    assert config_service.configured_reader_default_highlight_color(config, 'new') == 'yellow'
    assert config['future_setting'] == {'keep': True}
    assert raw['reader_default_highlight_color_by_profile']['A'] == ' #AbC '
    assert config_service.normalize_config(config) == config


@pytest.mark.parametrize('value', [None, [], True, 5, 'green'])
def test_malformed_annotation_defaults_fall_back_to_yellow(value):
    config = config_service.normalize_config({'reader_default_highlight_color_by_profile': value})
    assert config['reader_default_highlight_color_by_profile'] == {}
    assert config_service.configured_reader_default_highlight_color(config, 'A') == 'yellow'


def test_annotation_default_save_survives_reload_and_preserves_other_profiles_and_settings():
    from copy import deepcopy
    from types import SimpleNamespace
    stored = {'reader_default_highlight_color_by_profile': {'B': 'purple'}, 'future': {'keep': True}}
    def write(_key, value):
        stored.clear()
        stored.update(deepcopy(value))
    manager = SimpleNamespace(getConfig=lambda _key: deepcopy(stored), writeConfig=write)
    config_service.save_reader_default_highlight_color(manager, 'incremento', 'A', '#AbC')
    reloaded = config_service.load_addon_config(manager, 'incremento')
    assert reloaded['reader_default_highlight_color_by_profile'] == {'A': '#aabbcc', 'B': 'purple'}
    assert reloaded['future'] == {'keep': True}


def test_failed_annotation_default_save_cannot_change_the_stored_preference():
    from types import SimpleNamespace
    stored = {'reader_default_highlight_color_by_profile': {'A': 'green'}}
    def fail(*_args):
        raise OSError('Synthetic write failure')
    manager = SimpleNamespace(getConfig=lambda _key: stored, writeConfig=fail)
    with pytest.raises(OSError, match='Synthetic'):
        config_service.save_reader_default_highlight_color(manager, 'incremento', 'A', 'red')
    assert stored == {'reader_default_highlight_color_by_profile': {'A': 'green'}}


def test_study_layout_preferences_normalize_focus_and_ratios_without_mutating_other_profiles():
    from copy import deepcopy
    raw = {'study_layout_by_profile': {
        'A': {'book': {'focus': True, 'horizontal': .63, 'vertical': .58}, 'video': {'focus': False}},
        'B': {'video': {'horizontal': .38}},
        'bad': {'book': {'focus': 'false', 'horizontal': True, 'vertical': float('nan')}},
        '': {'book': {'focus': True}},
        'invalid': [],
    }, 'future_setting': {'keep': True}}
    before = deepcopy(raw)
    config = config_service.normalize_config(raw)
    assert config['study_layout_by_profile'] == {
        'A': {'book': {'focus': True, 'horizontal': .63, 'vertical': .58}, 'video': {'focus': False}},
        'B': {'video': {'horizontal': .38}}}
    assert raw == before
    assert config['future_setting'] == {'keep': True}
    assert config_service.normalize_config(config) == config


@pytest.mark.parametrize('value', [None, [], True, 'focus', 5])
def test_malformed_study_layout_preferences_fall_back_to_defaults(value):
    config = config_service.normalize_config({'study_layout_by_profile': value})
    assert config['study_layout_by_profile'] == {}


@pytest.mark.parametrize('ratio', [-1, 0, 1, 100, float('inf'), float('nan'), '0.6', True])
def test_invalid_study_pane_ratios_do_not_create_a_layout_choice(ratio):
    config = config_service.normalize_config({'study_layout_by_profile': {'A': {'book': {'horizontal': ratio}}}})
    assert config['study_layout_by_profile'] == {}


def test_epub_control_preferences_are_profile_scoped_and_independent_of_pdf():
    raw = {'epub_controls_collapsed_by_profile': {
        'A': {'main': False}, 'B': {'main': True}, 'bad': {'main': 'false'}},
        'pdf_controls_collapsed_by_profile': {'A': {'main': True, 'side': False}}}
    config = config_service.normalize_config(raw)
    assert config['epub_controls_collapsed_by_profile'] == {'A': {'main': False}, 'B': {'main': True}}
    assert config_service.configured_epub_controls_collapsed(config, 'A') is False
    assert config_service.configured_epub_controls_collapsed(config, 'B') is True
    assert config_service.configured_epub_controls_collapsed(config, 'missing') is None
    assert config_service.configured_pdf_controls_collapsed(config, 'A') is True
    assert config_service.configured_pdf_controls_collapsed(config, 'A', reading_only=True) is False
    assert raw['epub_controls_collapsed_by_profile']['bad'] == {'main': 'false'}


def test_pdf_control_visibility_remembers_each_reader_and_profile_without_mutating_input():
    from copy import deepcopy
    raw = {'pdf_controls_collapsed_by_profile': {
        'A': {'main': False, 'side': True}, 'B': {'main': True},
        'bad': {'main': 'false', 'side': 0}, 'invalid': [], '': {'main': True}},
        'future_setting': {'keep': True}}
    before = deepcopy(raw)
    config = config_service.normalize_config(raw)
    assert config['pdf_controls_collapsed_by_profile'] == {
        'A': {'main': False, 'side': True}, 'B': {'main': True}}
    assert config_service.configured_pdf_controls_collapsed(config, 'A') is False
    assert config_service.configured_pdf_controls_collapsed(config, 'A', reading_only=True) is True
    assert config_service.configured_pdf_controls_collapsed(config, 'B') is True
    assert config_service.configured_pdf_controls_collapsed(config, 'B', reading_only=True) is None
    assert config_service.configured_pdf_controls_collapsed(config, 'C') is None
    assert config['future_setting'] == {'keep': True}
    assert raw == before
    assert config_service.normalize_config(config) == config


@pytest.mark.parametrize('value', [None, [], True, 'false', 5])
def test_malformed_pdf_control_preferences_fall_back_to_unsaved(value):
    config = config_service.normalize_config({'pdf_controls_collapsed_by_profile': value})
    assert config['pdf_controls_collapsed_by_profile'] == {}
    assert config_service.configured_pdf_controls_collapsed(config, 'A') is None


@pytest.mark.parametrize("engine,remember,expected", [
    (None, None, ("google", False)),
    (" DUCKDUCKGO ", "yes", ("duckduckgo", True)),
    ("google", "false", ("google", False)),
    ([], {}, ("google", False)),
    ("https://untrusted.test/?q=", "invalid", ("google", False)),
])
def test_search_preferences_are_normalized_and_preserve_unknown_keys(engine, remember, expected):
    from copy import deepcopy
    raw = {"web_search_engine": engine, "search_remember_logins": remember, "future": [1]}
    before = deepcopy(raw)
    normalized = config_service.normalize_config(raw)
    assert (normalized["web_search_engine"], normalized["search_remember_logins"]) == expected
    assert normalized["future"] == [1]
    assert config_service.normalize_config(normalized) == normalized
    assert raw == before


@pytest.mark.parametrize("raw, expected", [
    (None, 1.5), (True, 1.5), (float("nan"), 1.5), (float("inf"), 1.5),
    ("2.5", 2.5), (0, 1.0), (9, 4.0), (2.13, 2.25),
])
def test_pdf_link_preview_zoom_is_finite_bounded_and_uses_quarter_steps(raw, expected):
    assert config_service.normalize_pdf_link_preview_zoom(raw) == expected


def test_pdf_link_preview_zoom_is_remembered_separately_for_each_profile():
    original = {"pdf_link_preview_zoom_by_profile": {"Profile A": 2.5, "Profile B": 1.75},
                "future_key": {"keep": True}}
    config = config_service.normalize_config(original)
    assert config_service.configured_pdf_link_preview_zoom(config, "Profile A") == 2.5
    assert config_service.configured_pdf_link_preview_zoom(config, "Profile B") == 1.75
    assert config_service.configured_pdf_link_preview_zoom(config, "Profile C") == 1.5
    assert config["future_key"] == {"keep": True}
    assert config_service.normalize_config(config) == config
    assert original["pdf_link_preview_zoom_by_profile"] == {"Profile A": 2.5, "Profile B": 1.75}


@pytest.mark.parametrize('raw, expected', [
    (None, None), ({}, None), ([], None),
    ({'width': True, 'height': 300}, None), ({'width': '700', 'height': 300}, None),
    ({'width': float('nan'), 'height': 300}, None),
    ({'width': 700, 'height': float('inf')}, None), ({'width': 0, 'height': 300}, None),
    ({'width': 700.4, 'height': 450.6}, {'width': 700, 'height': 451}),
    ({'width': 100, 'height': 80}, {'width': 280, 'height': 160}),
    ({'width': 1e9, 'height': 1e9}, {'width': 4096, 'height': 4096}),
])
def test_pdf_link_preview_size_is_validated_and_bounded(raw, expected):
    assert config_service.normalize_pdf_link_preview_size(raw) == expected


def test_pdf_link_preview_size_remembers_each_profile_without_mutating_input():
    from copy import deepcopy
    original = {'pdf_link_preview_size_by_profile': {
        'A': {'width': 760, 'height': 500}, 'B': {'width': 600, 'height': 400}, 'bad': None,
    }, 'future_key': True}
    untouched = deepcopy(original)
    config = config_service.normalize_config(original)
    assert config_service.configured_pdf_link_preview_size(config, 'A') == {'width': 760, 'height': 500}
    assert config_service.configured_pdf_link_preview_size(config, 'B') == {'width': 600, 'height': 400}
    assert config_service.configured_pdf_link_preview_size(config, 'C') is None
    assert 'bad' not in config['pdf_link_preview_size_by_profile']
    assert config['future_key'] is True
    assert config_service.normalize_config(config) == config
    assert original == untouched


@pytest.mark.parametrize("raw, expected", [
    ({}, "chrome"), ({"companion_browser": "firefox"}, "firefox"),
    ({"companion_browser": " CHROME "}, "chrome"),
    ({"companion_browser": "safari"}, "chrome"),
    ({"companion_browser": []}, "chrome"),
])
def test_companion_browser_defaults_to_chrome_and_preserves_other_settings(raw, expected):
    from copy import deepcopy
    original = {**raw, "future": {"keep": True}}
    before = deepcopy(original)
    result = config_service.normalize_config(original)
    assert result["companion_browser"] == expected
    assert result["future"] == {"keep": True}
    assert config_service.normalize_config(result) == result
    assert original == before


@pytest.mark.parametrize("raw, expected", [
    ({}, "item"),
    ({"extract_default_type": "topic"}, "topic"),
    ({"extract_default_type": " NONE "}, "none"),
    ({"extract_default_type": []}, "item"),
    ({"extract_default_type": "invalid"}, "item"),
    ({"extract_mark_topic": True}, "topic"),
    ({"extract_mark_topic": False}, "none"),
    ({"extract_default_type": "item", "extract_mark_topic": True}, "item"),
])
def test_extract_default_type_normalizes_and_preserves_other_settings(raw, expected):
    from copy import deepcopy

    original = {**raw, "future": {"keep": True}}
    before = deepcopy(original)
    normalized = config_service.normalize_config(original)

    assert normalized["extract_default_type"] == expected
    assert normalized["future"] == {"keep": True}
    assert config_service.normalize_config(normalized) == normalized
    assert original == before


@pytest.mark.parametrize("raw, expected", [
    ({}, True),
    ({"pdf_show_highlight_delete_buttons": False}, False),
    ({"pdf_show_highlight_delete_buttons": "off"}, False),
    ({"pdf_show_highlight_delete_buttons": "invalid"}, True),
])
def test_pdf_highlight_delete_button_setting_normalizes_without_touching_other_keys(raw, expected):
    config = {**raw, "future": {"keep": True}}
    normalized = config_service.normalize_config(config)
    assert normalized.get("pdf_show_highlight_delete_buttons", True) is expected
    assert normalized["future"] == {"keep": True}
    assert config_service.normalize_config(normalized) == normalized


@pytest.mark.parametrize("raw, expected", [
    ({}, "04:00"),
    ({"dialog": {"day_end_time": "05:30"}}, "05:30"),
    ({"day_end_time": None, "dialog": {"day_end_time": "05:30"}}, "05:30"),
    ({"day_end_time": "00:00", "dialog": {"day_end_time": "05:30"}}, "00:00"),
    ({"day_end_time": " 23:59 "}, "23:59"),
    ({"day_end_time": "24:00"}, "04:00"),
    ({"day_end_time": []}, "04:00"),
    ({"dialog": {"day_end_time": "bad"}}, "04:00"),
])
def test_shared_day_cutoff_migrates_legacy_dialog_and_prefers_settings(raw, expected):
    from copy import deepcopy

    original = deepcopy(raw)
    normalized = config_service.normalize_config(raw)

    assert normalized["day_end_time"] == expected
    assert config_service.normalize_config(normalized) == normalized
    assert raw == original


def test_shipped_defaults_preserve_legacy_cutoff_when_anki_merges_user_config():
    import json
    from pathlib import Path

    merged = json.loads((Path(__file__).resolve().parents[1] / "config.json").read_text())
    merged.update({"dialog": {"day_end_time": "02:45"}})

    assert config_service.normalize_config(merged)["day_end_time"] == "02:45"


@pytest.mark.parametrize("raw, expected", [
    ({}, (False, 5, "learning_leech")),
    ({"learning_leech_enabled": "yes", "learning_leech_threshold": "8",
      "learning_leech_tag": " needs::rewrite "}, (True, 8, "needs::rewrite")),
    ({"learning_leech_threshold": 0, "learning_leech_tag": "two tags"}, (False, 1, "learning_leech")),
    ({"learning_leech_threshold": 10000, "learning_leech_tag": "::"}, (False, 9999, "learning_leech")),
    ({"learning_leech_threshold": "bad", "learning_leech_tag": []}, (False, 5, "learning_leech")),
])
def test_learning_leech_settings_are_bounded_and_keep_other_config(raw, expected):
    original = {**raw, "future": {"keep": True}}
    normalized = config_service.normalize_config(original)
    assert tuple(normalized[key] for key in (
        "learning_leech_enabled", "learning_leech_threshold", "learning_leech_tag",
    )) == expected
    assert normalized["future"] == {"keep": True}
    assert original == {**raw, "future": {"keep": True}}
    assert config_service.normalize_config(normalized) == normalized


def test_legacy_document_mix_migrates_current_state_and_presets_once_without_mutating_input():
    from copy import deepcopy
    raw = {
        "config_schema_version": 2,
        "dialog": {"topics_slider": 100, "pdf_slider": 34, "future": {"keep": True}},
        "profiles": {"Half": {"topics_slider": 50, "pdf_slider": 50}},
    }
    original = deepcopy(raw)

    migrated = config_service.normalize_config(raw)

    assert migrated["dialog"] == {
        "topics_slider": 34, "pdf_slider": 0, "document_mix_version": 2, "future": {"keep": True},
    }
    assert migrated["scheduler_presets"]["Half"] == {
        "topics_slider": 25, "pdf_slider": 33, "document_mix_version": 2,
    }
    assert migrated["profiles"] == migrated["scheduler_presets"]
    assert config_service.normalize_config(migrated) == migrated
    assert raw == original


def test_new_topic_document_mix_is_not_reinterpreted_as_legacy():
    dialog = {"topics_slider": 40, "pdf_slider": 90, "document_mix_version": 2}
    normalized = config_service.normalize_config({"dialog": dialog, "scheduler_presets": {"New": dialog}})

    assert normalized["dialog"] == dialog
    assert normalized["scheduler_presets"]["New"] == dialog


@pytest.mark.parametrize("topics_slider", [0, 40, 100], ids=["all-topics", "mixed", "all-items"])
@pytest.mark.parametrize("pdf_slider", [0, 34, 50, 90, 100], ids=["all-docs", "screenshot", "half-docs", "few-docs", "no-docs"])
def test_document_mix_migration_preserves_legacy_three_way_targets_with_slider_rounding(topics_slider, pdf_slider):
    dialog = {"topics_slider": topics_slider, "pdf_slider": pdf_slider}
    migrated = config_service.normalize_config({"dialog": dialog})["dialog"]
    topics = 1 - migrated["topics_slider"] / 100
    docs = 1 - migrated["pdf_slider"] / 100
    actual = {"pdf": topics * docs, "topics": topics * (1 - docs), "items": 1 - topics}
    old_topics = 1 - topics_slider / 100
    old_docs = 1 - pdf_slider / 100

    assert actual == pytest.approx({
        "pdf": old_docs, "topics": old_topics * (1 - old_docs), "items": (1 - old_topics) * (1 - old_docs),
    }, abs=0.01)
    assert config_service.normalize_config({"dialog": migrated})["dialog"] == migrated


def test_future_document_mix_marker_and_unknown_preset_fields_are_preserved():
    dialog = {"topics_slider": 40, "pdf_slider": 90, "document_mix_version": 3, "future": {"keep": True}}
    result = config_service.normalize_config({"dialog": dialog, "scheduler_presets": {"Future": dialog}})

    assert result["dialog"] == dialog
    assert result["scheduler_presets"]["Future"] == dialog


@pytest.mark.parametrize("raw,expected", [(None,"auto"),("hr", "hr"),("zh_CN","zh-Hans"),
    ("en-US","en"),("invalid","auto"),([],"auto"),
    ("custom:pt_br", "custom:pt-BR"), ("custom:hr", "custom:hr"),
    ("custom:../../x", "auto")])
def test_ui_language_is_normalized_without_mutating_other_config(raw, expected):
    config = {"ui_language": raw, "future": {"kept": True}}
    assert config_service.normalize_config(config)["ui_language"] == expected
    assert config_service.normalize_config(config)["future"] == {"kept": True}
    assert config["ui_language"] == raw


def test_missing_ui_language_defaults_to_auto():
    assert config_service.normalize_config({})["ui_language"] == "auto"


@pytest.mark.parametrize(
    "raw_mode, expected_mode",
    [
        (None, "original"),
        ("original", "original"),
        ("dark", "dark"),
        ("night", "night"),
        (" DARK ", "dark"),
        ("sepia", "original"),
        ([], "original"),
    ],
)
def test_pdf_appearance_policy_is_normalized(raw_mode, expected_mode):
    normalized = config_service.normalize_config(
        {
            "pdf_default_appearance": raw_mode,
            "pdf_force_default_appearance": "yes",
            "future_setting": {"keep": True},
        }
    )

    assert normalized["pdf_default_appearance"] == expected_mode
    assert normalized["pdf_force_default_appearance"] is True
    assert normalized["future_setting"] == {"keep": True}


def test_missing_pdf_appearance_policy_defaults_to_original_without_force():
    normalized = config_service.normalize_config({})

    assert normalized["pdf_default_appearance"] == "original"
    assert normalized["pdf_force_default_appearance"] is False


@pytest.mark.parametrize('raw,expected', [(True, True), ('yes', True), ('false', False), (None, False), ({}, False)])
def test_pdf_focus_preference_is_normalized(raw, expected):
    assert config_service.normalize_config({'pdf_focus_mode': raw})['pdf_focus_mode'] is expected
    assert config_service.normalize_config({})['pdf_focus_mode'] is False


def test_pdf_snapshot_field_preferences_are_bounded_and_normalized():
    normalized = config_service.normalize_config(
        {
            "pdf_snapshot_auto_field_enabled": "yes",
            "pdf_snapshot_auto_fields": {
                " Basic ": " Back ",
                "": "ignored",
                "Missing field": "",
                42: "ignored",
            },
        }
    )

    assert normalized["pdf_snapshot_auto_field_enabled"] is True
    assert normalized["pdf_snapshot_auto_fields"] == {"Basic": "Back"}


def test_pdf_snapshot_field_preferences_default_to_asking_each_time():
    normalized = config_service.normalize_config({})

    assert normalized["pdf_snapshot_auto_field_enabled"] is False
    assert normalized["pdf_snapshot_auto_fields"] == {}


@pytest.mark.parametrize("raw, expected", [("yes", True), ("off", False)])
def test_pdf_link_hover_preview_preference_is_normalized(raw, expected):
    normalized = config_service.normalize_config(
        {"pdf_link_hover_preview_enabled": raw}
    )

    assert normalized["pdf_link_hover_preview_enabled"] is expected


def test_retired_deck_browser_chart_flag_is_not_a_default_but_legacy_value_survives():
    import json
    from pathlib import Path

    shipped = json.loads((Path(__file__).resolve().parents[1] / "config.json").read_text())
    assert "show_deck_browser_tag_charts" not in shipped
    assert "show_deck_browser_tag_charts" not in config_service.normalize_config({})
    legacy = config_service.normalize_config({"show_deck_browser_tag_charts": False})
    assert legacy["show_deck_browser_tag_charts"] is False


@pytest.mark.parametrize(
    ("raw", "expected"),
    [(None, 5), ("9", 9), (-4, 1), (999, 20), ("invalid", 5)],
)
def test_pdf_context_rows_are_bounded(raw, expected):
    config = {} if raw is None else {"pdf_context_rows": raw}

    assert config_service.configured_pdf_context_rows(config) == expected
    if raw is not None:
        assert config_service.normalize_config(config)["pdf_context_rows"] == expected


@pytest.mark.parametrize("raw, expected", [
    (None, "printed"), ("printed", "printed"), ("pdf", "pdf"),
    ("both", "both"), (" PDF ", "pdf"), ("unknown", "printed"),
    (False, "printed"), ({}, "printed"),
])
def test_pdf_citation_numbering_defaults_to_printed_and_accepts_pdf_or_both(raw, expected):
    config = {"pdf_citation_page_numbering": raw, "future_key": {"keep": True}}

    normalized = config_service.normalize_config(config)

    assert normalized["pdf_citation_page_numbering"] == expected
    assert config_service.configured_pdf_citation_page_numbering(config) == expected
    assert normalized["future_key"] == {"keep": True}
    assert config["pdf_citation_page_numbering"] == raw


@pytest.mark.parametrize("raw, expected", [
    ({}, "topic/done"),
    ({"topic_done_tag": "reading::finished"}, "reading::finished"),
    ({"topic_done_tag": "  topic/done  "}, "topic/done"),
    ({"topic_done_tag": ""}, "topic/done"),
    ({"topic_done_tag": None}, "topic/done"),
    ({"topic_done_tag": ["one", "two"]}, "topic/done"),
    ({"topic_done_tag": "two tags"}, "topic/done"),
    ({"topic_done_tag": "bad\u0000tag"}, "topic/done"),
    ({"topic_done_tag": "::"}, "topic/done"),
    ({"topic_done_tag": "x" * 256}, "topic/done"),
])
def test_done_tag_normalization_keeps_one_valid_tag_or_default(raw, expected):
    assert config_service.normalize_config(raw)["topic_done_tag"] == expected


def test_done_tag_round_trips_through_config_without_replacing_other_settings():
    from unittest.mock import Mock

    manager = Mock()
    config_service.save_addon_config(manager, "incremento", {
        "topic_done_tag": "  reading::finished  ", "future_setting": {"keep": True},
    })
    stored = manager.writeConfig.call_args.args[1]
    manager.getConfig.return_value = stored
    loaded = config_service.load_addon_config(manager, "incremento")
    assert loaded["topic_done_tag"] == "reading::finished"
    assert loaded["future_setting"] == {"keep": True}


def test_normalize_config_migrates_named_scheduler_profiles():
    result = config_service.normalize_config(
        {"profiles": {"Focus": {"session_card_count": 20}}}
    )

    assert result["config_schema_version"] == 3
    assert result["scheduler_presets"] == {
        "Focus": {"session_card_count": 20}
    }
    assert result["profiles"] == result["scheduler_presets"]


def test_normalize_config_clamps_high_risk_values_and_preserves_unknown():
    result = config_service.normalize_config(
        {
            "dialog": {
                "session_card_count": 100_000,
                "day_end_time": "99:99",
                "include_due": "false",
            },
            "topic_more_adjustment_percent": -5,
            "future_setting": {"keep": True},
        }
    )

    assert result["dialog"]["session_card_count"] == 9999
    assert result["dialog"]["day_end_time"] == "04:00"
    assert result["dialog"]["include_due"] is False
    assert result["topic_more_adjustment_percent"] == 0.0
    assert result["future_setting"] == {"keep": True}


def test_normalize_config_bounds_onboarding_and_session_setup_mode():
    result = config_service.normalize_config(
        {
            "onboarding_completed_version": "-4",
            "dialog": {"setup_mode": "expert"},
        }
    )

    assert result["onboarding_completed_version"] == 0
    assert result["dialog"]["setup_mode"] == "basic"

    advanced = config_service.normalize_config(
        {
            "onboarding_completed_version": "2",
            "dialog": {"setup_mode": " ADVANCED "},
        }
    )
    assert advanced["onboarding_completed_version"] == 2
    assert advanced["dialog"]["setup_mode"] == "advanced"


def test_normalize_config_repairs_reviewer_priority_badge_card_types():
    normalized = config_service.normalize_config(
        {
            "reviewer_priority_badge_card_types": {
                "topics": "false",
                "items": 0,
                "future_type": "keep",
            }
        }
    )

    assert normalized["reviewer_priority_badge_card_types"] == {
        "topics": False,
        "items": False,
        "future_type": "keep",
    }
    assert config_service.normalize_config(
        {"reviewer_priority_badge_card_types": "invalid"}
    )["reviewer_priority_badge_card_types"] == {
        "topics": True,
        "items": True,
    }


def test_reviewer_button_visibility_defaults_visible_and_preserves_disabled_choices():
    assert config_service.configured_reviewer_button_visibility({}) == {
        "done": True, "postpone": True, "skip": True, "extract": True,
    }
    normalized = config_service.normalize_config({
        "reviewer_button_visibility": {
            "done": "false", "postpone": True, "skip": "false", "extract": 0, "future": "keep",
        },
        "other_setting": "untouched",
    })
    assert normalized["reviewer_button_visibility"] == {
        "done": False, "postpone": True, "skip": False, "extract": False, "future": "keep",
    }
    assert normalized["other_setting"] == "untouched"
    assert config_service.configured_reviewer_button_visibility(normalized) == {
        "done": False, "postpone": True, "skip": False, "extract": False,
    }


def test_reviewer_button_group_toggle_normalizes_without_changing_individual_choices():
    assert config_service.configured_reviewer_button_group_visible({}) is True
    normalized = config_service.normalize_config({
        "reviewer_button_group_visible": "false",
        "reviewer_button_visibility": {"done": False, "postpone": True, "extract": True},
    })
    assert normalized["reviewer_button_group_visible"] is False
    assert config_service.configured_reviewer_button_group_visible(normalized) is False
    assert config_service.configured_reviewer_button_visibility(normalized) == {
        "done": False, "postpone": True, "skip": True, "extract": True,
    }


@pytest.mark.parametrize("raw, expected", [(False, False), ("false", False), ("true", True), (None, True)])
def test_parent_context_icon_defaults_visible_and_normalizes_saved_choice(raw, expected):
    assert config_service.configured_reviewer_parent_context_enabled({}) is True
    normalized = config_service.normalize_config({"reviewer_parent_context_enabled": raw})
    assert normalized["reviewer_parent_context_enabled"] is expected
    assert config_service.configured_reviewer_parent_context_enabled(normalized) is expected


def test_automatic_backup_config_is_profile_scoped_and_invalid_values_fail_closed():
    result = config_service.normalize_config({"automatic_backups": {
        "P": {"enabled": True, "directory": "/backup", "versions": 99,
              "on_close": True, "last_close_failed": True},
        "Q": {"enabled": True, "directory": "bad\x00path"},
    }})
    assert result["automatic_backups"]["P"]["enabled"] is True
    assert result["automatic_backups"]["P"]["versions"] == 20
    assert result["automatic_backups"]["P"]["on_close"] is True
    assert result["automatic_backups"]["P"]["last_close_failed"] is True
    assert result["automatic_backups"]["Q"]["enabled"] is False
    assert result["automatic_backups"]["Q"]["directory"] == ""


def test_migrate_persisted_config_writes_only_when_changed():
    class _Manager:
        def __init__(self):
            self.config = {"profiles": {}}
            self.writes = []

        def getConfig(self, _package):
            return self.config

        def writeConfig(self, _package, config):
            self.config = config
            self.writes.append(config)

    manager = _Manager()
    normalized, changed = config_service.migrate_persisted_config(manager, "incremento")
    assert changed is True
    assert len(manager.writes) == 1

    same, changed_again = config_service.migrate_persisted_config(manager, "incremento")
    assert changed_again is False
    assert same == normalized
    assert len(manager.writes) == 1


def test_pdf_toolbar_preserves_row_starts_and_individual_sizes_without_changing_old_layouts():
    legacy = {'active': True, 'items': ['search', 'zoom', 'extract']}
    layout = {**legacy, 'breaks': ['extract'], 'sizes': {'zoom': 125, 'search': 80}}
    raw = {'pdf_toolbar_by_profile': {'A': layout, 'B': legacy}}
    assert config_service.normalize_config(raw)['pdf_toolbar_by_profile'] == raw['pdf_toolbar_by_profile']


@pytest.mark.parametrize('bad', [
    {'breaks': ['search']}, {'breaks': ['other']}, {'breaks': ['zoom', 'zoom']},
    {'breaks': [{}]}, {'sizes': {'zoom': True}}, {'sizes': {'zoom': 79}},
    {'sizes': {'zoom': 151}}, {'sizes': {'other': 100}}, {'sizes': []},
])
def test_pdf_toolbar_rejects_malformed_row_starts_and_scales(bad):
    assert config_service.normalize_pdf_toolbar({'active': True, 'items': ['search', 'zoom'], **bad}) is None

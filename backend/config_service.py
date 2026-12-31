"""Versioned normalization and persistence for Incremento add-on config."""

from __future__ import annotations

import copy
import math
import re
from dataclasses import dataclass
from typing import Any, Mapping

try:
    from .i18n import normalize_language_choice
    from .highlight_colors import normalize_highlight_color
    from .reading_plan import READING_PLANS_KEY, normalize_reading_plans, reading_plan_from_config
except ImportError:
    from i18n import normalize_language_choice
    from highlight_colors import normalize_highlight_color
    from reading_plan import READING_PLANS_KEY, normalize_reading_plans, reading_plan_from_config

try:
    from .backup_schedule import normalize_policy
    from .workspace_layouts import normalize_workspaces, normalize_last_sessions
except ImportError:
    from backup_schedule import normalize_policy
    from workspace_layouts import normalize_workspaces, normalize_last_sessions


CONFIG_SCHEMA_VERSION = 3
DOCUMENT_MIX_VERSION = 2
DEFAULT_TOPIC_DONE_TAG = "topic/done"
DEFAULT_LEARNING_LEECH_TAG = "learning_leech"
DEFAULT_BOOKSHELF_CAPTION_FIELDS = ("read_progress", "cards_created", "page_count")
BOOKSHELF_CAPTION_FIELDS = (*DEFAULT_BOOKSHELF_CAPTION_FIELDS, "lists", "reason", "source", "tags", "priority", "format")
DEFAULT_REVIEWER_BUTTON_VISIBILITY = {
    "done": True,
    "postpone": True,
    "skip": True,
    "extract": True,
}
PDF_APPEARANCE_MODES = frozenset({"original", "dark", "night"})
MAX_PDF_SNAPSHOT_AUTO_FIELDS = 50
MAX_PDF_SNAPSHOT_FIELD_NAME_LENGTH = 255
_DAY_END_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")

_BOOLEAN_DEFAULTS = {
    "mcp_enabled": False,
    "mcp_allow_writes": False,
    "study_workspace_enabled": False,
    "priority_lower_is_more_important": True,
    "reviewer_button_group_visible": True,
    "button_hover_help": True,
    "reviewer_parent_context_enabled": True,
    "remember_browser_card_scroll": True,
    "show_priority_dialog_after_answer": False,
    "show_incremento_fields": False,
    "auto_timer_enabled": False,
    "use_fail_pass_on_items": False,
    "item_skip_enabled": False,
    "writing_wrap_enabled": True,
    "writing_focus_mode": False,
    "writing_highlight_current_line": True,
    "writing_restore_bookmark": True,
    "writing_backups_enabled": True,
    "writing_progress_visible": True,
    "auto_create_topics_deck": True,
    "topic_postpone_enabled": False,
    "pdf_force_default_appearance": False,
    "pdf_focus_mode": False,
    "epub_focus_mode": False,
    "pdf_link_hover_preview_enabled": True,
    "pdf_show_highlight_delete_buttons": True,
}

_NUMBER_LIMITS: dict[
    str,
    tuple[int | float, int | float, int | float, type[int] | type[float]],
] = {
    "onboarding_completed_version": (0, 0, 1_000, int),
    "item_skip_minutes": (30, 1, 525_600, int),
    "reading_reminder_minutes": (0, 0, 1440, int),
    "card_reminder_seconds": (0, 0, 3600, int),
    "topic_more_adjustment_percent": (10.0, 0.0, 100.0, float),
    "topic_less_adjustment_percent": (10.0, 0.0, 100.0, float),
    "topic_maximum_interval_days": (36_500, 1, 365_000, int),
    "default_topic_a_factor": (3.5, 1.1, 100.0, float),
    "pdf_context_rows": (5, 1, 20, int),
}


def _bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().casefold()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off", ""}:
            return False
    return bool(default)


def normalize_bookshelf_caption_fields(value: Any) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return list(DEFAULT_BOOKSHELF_CAPTION_FIELDS)
    selected = {field for field in value if isinstance(field, str)}
    return [field for field in BOOKSHELF_CAPTION_FIELDS if field in selected]


def normalize_bookshelf_sort_preferences(value: Any) -> dict:
    result: dict[str, dict[str, Any]] = {}
    if not isinstance(value, Mapping):
        return result
    for profile, choice in value.items():
        if not isinstance(profile, str) or not profile or len(profile) > 255 or not isinstance(choice, Mapping):
            continue
        mode = choice.get('mode')
        seed = choice.get('random_seed')
        result[profile] = {
            'mode': mode if mode in ('title', 'last_added', 'priority', 'due', 'reviews', 'annotations', 'random') else 'title',
            'reverse': choice.get('reverse') is True,
            'random_seed': seed if type(seed) is int and 0 <= seed < 2**63 else 0,
        }
    return result


def normalize_bookshelf_selected_lists(value: Any) -> dict[str, str | int]:
    if not isinstance(value, Mapping):
        return {}
    return {
        profile: scope for profile, scope in value.items()
        if isinstance(profile, str) and 0 < len(profile) <= 255
        and ((type(scope) is int and 0 < scope < 2**63)
             or (isinstance(scope, str) and scope in ('all', 'unlisted', 'no_reason')))
    }


def _normalize_ordered_ids_by_profile(value: Any) -> dict[str, list[int]]:
    if not isinstance(value, Mapping):
        return {}
    return {
        profile: list(dict.fromkeys(item_id for item_id in order if type(item_id) is int and 0 < item_id < 2**63))
        for profile, order in value.items()
        if isinstance(profile, str) and 0 < len(profile) <= 255 and isinstance(order, list)
    }


def normalize_pdf_controls_preferences(value: Any) -> dict:
    """Missing choices retain the reader's automatic initial layout."""
    result: dict[str, dict[str, bool]] = {}
    if not isinstance(value, Mapping):
        return result
    for profile, readers in value.items():
        if not isinstance(profile, str) or not profile or len(profile) > 255 or not isinstance(readers, Mapping):
            continue
        choices = {key: readers[key] for key in ('main', 'side') if type(readers.get(key)) is bool}
        if choices:
            result[profile] = choices
    return result


PDF_TOOLBAR_ITEMS = frozenset("""
    contents search page zoom fit_width
    pdf_appearance read_to_here exact_read_marker links_back page_links
    read_progress annotation_style mark_selection default_annotation_color palette
    more_colors highlight_when_extracting extract snapshot show_highlights
    bookmark show_bookmarks review_due review_all reading_limit
    regenerate_cover open_all_in_browser page_cards add_card finished_reading
""".split())


def normalize_pdf_toolbar(value: Any) -> dict | None:
    if not isinstance(value, Mapping) or type(value.get('active')) is not bool:
        return None
    items = value.get('items')
    if (not isinstance(items, list) or not 1 <= len(items) <= len(PDF_TOOLBAR_ITEMS)
            or not all(isinstance(item, str) and item in PDF_TOOLBAR_ITEMS for item in items)
            or len(set(items)) != len(items)):
        return None
    breaks = value.get('breaks', [])
    sizes = value.get('sizes', {})
    if (not isinstance(breaks, list) or len(breaks) >= len(items)
            or not all(isinstance(key, str) and key in items[1:] for key in breaks)
            or len(set(breaks)) != len(breaks)
            or not isinstance(sizes, Mapping) or len(sizes) > len(items)
            or not all(key in items and type(size) is int and 80 <= size <= 150
                       for key, size in sizes.items())):
        return None
    result = {'active': value['active'], 'items': list(items)}
    if breaks:
        result['breaks'] = [key for key in items if key in breaks]
    if sizes:
        result['sizes'] = dict(sizes)
    return result


def normalize_study_layout_preferences(value: Any) -> dict:
    """Only explicit per-view choices are saved; omitted values use the layout defaults."""
    result: dict[str, dict[str, dict[str, bool | float]]] = {}
    if not isinstance(value, Mapping):
        return result
    for profile, views in value.items():
        if not isinstance(profile, str) or not profile or len(profile) > 255 or not isinstance(views, Mapping):
            continue
        choices = {}
        for stage in ('book', 'video'):
            raw = views.get(stage)
            if not isinstance(raw, Mapping):
                continue
            view = {}
            if type(raw.get('focus')) is bool:
                view['focus'] = raw['focus']
            for orientation in ('horizontal', 'vertical'):
                ratio = raw.get(orientation)
                if isinstance(ratio, (int, float)) and not isinstance(ratio, bool) and .05 <= ratio <= .95:
                    view[orientation] = float(ratio)
            if view:
                choices[stage] = view
        if choices:
            result[profile] = choices
    return result


def configured_pdf_controls_collapsed(
    config: Mapping[str, Any] | None, profile: str, *, reading_only: bool = False,
) -> bool | None:
    preferences = normalize_pdf_controls_preferences((config or {}).get('pdf_controls_collapsed_by_profile'))
    return preferences.get(profile, {}).get('side' if reading_only else 'main')


def configured_epub_controls_collapsed(config: Mapping[str, Any] | None, profile: str) -> bool | None:
    preferences = normalize_pdf_controls_preferences((config or {}).get('epub_controls_collapsed_by_profile'))
    return preferences.get(profile, {}).get('main')


def normalize_reader_default_highlight_colors(value: Any) -> dict[str, str]:
    result: dict[str, str] = {}
    if isinstance(value, Mapping):
        for profile, color in value.items():
            if not isinstance(profile, str) or not profile or len(profile) > 255 or not isinstance(color, str):
                continue
            try:
                result[profile] = normalize_highlight_color(color)
            except ValueError:
                continue
    return result


def configured_reader_default_highlight_color(config: Mapping[str, Any] | None, profile: str) -> str:
    colors = normalize_reader_default_highlight_colors((config or {}).get('reader_default_highlight_color_by_profile'))
    return colors.get(profile, 'yellow')


def save_reader_default_highlight_color(addon_manager, addon_key: str, profile: str, color: str) -> str:
    if not isinstance(profile, str) or not profile or len(profile) > 255:
        raise ValueError('Invalid profile')
    color = normalize_highlight_color(color)
    config = normalize_config(addon_manager.getConfig(addon_key) or {})
    config['reader_default_highlight_color_by_profile'][profile] = color
    save_addon_config(addon_manager, addon_key, config)
    return color


def _number(value: Any, default, minimum, maximum, cast):
    try:
        resolved = float(value)
    except Exception:
        resolved = float(default)
    if resolved != resolved:
        resolved = float(default)
    bounded = min(float(maximum), max(float(minimum), resolved))
    return cast(bounded)


def configured_extract_default_type(config: Mapping[str, Any] | None = None) -> str:
    config = config or {}
    if "extract_default_type" not in config and "extract_mark_topic" in config:
        return "topic" if _bool(config["extract_mark_topic"], False) else "none"
    value = config.get("extract_default_type")
    kind = value.strip().casefold() if isinstance(value, str) else ""
    return kind if kind in {"item", "topic", "none"} else "item"


def normalize_document_mix(raw: Any) -> dict:
    """Migrate the old whole-session document share to a share within Topics.

    Keep the old three-way target as closely as whole-percent sliders allow.
    A per-setup marker protects saved presets and repeated reads from conversion.
    """
    dialog = copy.deepcopy(dict(raw)) if isinstance(raw, Mapping) else {}
    if "pdf_slider" not in dialog:
        return dialog
    if _number(dialog.get("document_mix_version"), 1, 1, 1_000, int) >= DOCUMENT_MIX_VERSION:
        return dialog
    old_items = _number(dialog.get("topics_slider"), 10, 0, 100, float) / 100
    documents = 1 - _number(dialog.get("pdf_slider"), 100, 0, 100, float) / 100
    topics = 1 - old_items * (1 - documents)
    dialog["topics_slider"] = round(100 * (1 - topics))
    dialog["pdf_slider"] = round(100 * (1 - documents / topics)) if topics > 0 else 100
    dialog["document_mix_version"] = DOCUMENT_MIX_VERSION
    return dialog


def _normalize_dialog(raw: Any) -> dict:
    dialog: dict[str, Any] = normalize_document_mix(raw)
    if "session_card_count" in dialog:
        dialog["session_card_count"] = _number(
            dialog.get("session_card_count"), 50, 1, 9999, int
        )
    for key, boolean_default in (
        ("auto_refill_session", False),
        ("include_new", True),
        ("include_learning", True),
        ("include_due", True),
        ("preserve_order", True),
        ("show_debug", False),
        ("use_live_preview", False),
    ):
        if key in dialog:
            dialog[key] = _bool(dialog.get(key), boolean_default)
    if "day_end_time" in dialog:
        day_end = str(dialog.get("day_end_time") or "04:00").strip()
        dialog["day_end_time"] = day_end if _DAY_END_RE.fullmatch(day_end) else "04:00"
    if "scheduler_scope" in dialog:
        scope = str(dialog.get("scheduler_scope") or "session").strip().casefold()
        dialog["scheduler_scope"] = scope if scope in {"session", "daily", "lifetime"} else "session"
    if "setup_mode" in dialog:
        setup_mode = str(dialog.get("setup_mode") or "basic").strip().casefold()
        dialog["setup_mode"] = setup_mode if setup_mode in {"basic", "advanced"} else "basic"
    return dialog


def configured_day_end_time(config: Mapping[str, Any] | None = None) -> str:
    """Resolve the shared study-day cutoff, retaining the old dialog value.

    The shipped default is null because Anki merges defaults before reading
    user config. This lets an existing dialog cutoff migrate on the first read.
    Session presets no longer own this setting.
    """
    config = config or {}
    value = config.get("day_end_time")
    if value is None:
        dialog = config.get("dialog")
        value = dialog.get("day_end_time") if isinstance(dialog, Mapping) else None
    text = value.strip() if isinstance(value, str) else ""
    return text if _DAY_END_RE.fullmatch(text) else "04:00"


def normalize_topic_done_tag(value: object) -> str:
    """Validate one note tag; an empty setting uses the shipped default."""
    if value is None:
        return DEFAULT_TOPIC_DONE_TAG
    if not isinstance(value, str):
        raise ValueError("Done tag must be a single text tag.")
    tag = value.strip() or DEFAULT_TOPIC_DONE_TAG
    if (
        len(tag) > 255
        or any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in tag)
        or not tag.strip(":")
        or any(not part for part in tag.split("::"))
    ):
        raise ValueError("Enter one valid Done tag, up to 255 characters, without spaces or empty :: levels.")
    return tag


def configured_topic_done_tag(config: Mapping[str, Any] | None = None) -> str:
    try:
        return normalize_topic_done_tag((config or {}).get("topic_done_tag"))
    except ValueError:
        return DEFAULT_TOPIC_DONE_TAG


def normalize_learning_leech_tag(value: object) -> str:
    """Validate a single learning-leech tag, retaining its stored spelling."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return DEFAULT_LEARNING_LEECH_TAG
    try:
        return normalize_topic_done_tag(value)
    except ValueError as exc:
        raise ValueError("Enter one valid learning-leech tag.") from exc


def configured_learning_leech(config: Mapping[str, Any] | None = None) -> tuple[bool, int, str]:
    values = config or {}
    try:
        tag = normalize_learning_leech_tag(values.get("learning_leech_tag"))
    except ValueError:
        tag = DEFAULT_LEARNING_LEECH_TAG
    return (
        _bool(values.get("learning_leech_enabled"), False),
        _number(values.get("learning_leech_threshold"), 5, 1, 9999, int),
        tag,
    )


def configured_reviewer_button_visibility(
    config: Mapping[str, Any] | None = None,
) -> dict[str, bool]:
    raw = (config or {}).get("reviewer_button_visibility")
    values = raw if isinstance(raw, Mapping) else {}
    return {
        name: _bool(values.get(name), default)
        for name, default in DEFAULT_REVIEWER_BUTTON_VISIBILITY.items()
    }


def configured_reviewer_button_group_visible(
    config: Mapping[str, Any] | None = None,
) -> bool:
    return _bool((config or {}).get("reviewer_button_group_visible"), True)


def configured_reviewer_parent_context_enabled(config: Mapping[str, Any] | None = None) -> bool:
    return _bool((config or {}).get("reviewer_parent_context_enabled"), True)


def configured_study_workspace_enabled(config: Mapping[str, Any] | None = None) -> bool:
    return _bool((config or {}).get('study_workspace_enabled'), _BOOLEAN_DEFAULTS['study_workspace_enabled'])


def normalize_pdf_appearance_mode(value: Any) -> str:
    """Return one supported PDF page appearance, defaulting safely to original."""
    if not isinstance(value, str):
        return "original"
    normalized = value.strip().casefold()
    return normalized if normalized in PDF_APPEARANCE_MODES else "original"


def configured_companion_browser(config: Mapping[str, Any] | None = None) -> str:
    value = (config or {}).get("companion_browser")
    browser = value.strip().casefold() if isinstance(value, str) else ""
    return browser if browser in {"chrome", "firefox"} else "chrome"


def configured_web_search_engine(config: Mapping[str, Any] | None = None) -> str:
    value = (config or {}).get("web_search_engine")
    engine = value.strip().casefold() if isinstance(value, str) else ""
    return engine if engine in {"google", "duckduckgo"} else "google"


def configured_search_remember_logins(config: Mapping[str, Any] | None = None) -> bool:
    return _bool((config or {}).get("search_remember_logins"), False)


def configured_pdf_default_appearance(
    config: Mapping[str, Any] | None = None,
) -> str:
    return normalize_pdf_appearance_mode((config or {}).get("pdf_default_appearance"))


def normalize_pdf_link_preview_zoom(raw: Any) -> float:
    try:
        zoom = float(raw) if not isinstance(raw, bool) else 1.5
    except (TypeError, ValueError, OverflowError):
        zoom = 1.5
    if not math.isfinite(zoom):
        zoom = 1.5
    return math.floor(min(4.0, max(1.0, zoom)) * 4 + 0.5) / 4


def configured_pdf_link_preview_zoom(config: Mapping[str, Any] | None, profile: str) -> float:
    values = (config or {}).get("pdf_link_preview_zoom_by_profile")
    return normalize_pdf_link_preview_zoom(values.get(profile) if isinstance(values, Mapping) else None)


def normalize_pdf_link_preview_size(raw: Any) -> dict[str, int] | None:
    if not isinstance(raw, Mapping):
        return None
    size = {}
    for key, minimum in (("width", 280), ("height", 160)):
        value = raw.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            return None
        try:
            if not math.isfinite(value):
                return None
        except OverflowError:
            return None
        size[key] = math.floor(min(4096, max(minimum, value)) + 0.5)
    return size


def configured_pdf_link_preview_size(config: Mapping[str, Any] | None, profile: str) -> dict[str, int] | None:
    values = (config or {}).get("pdf_link_preview_size_by_profile")
    return normalize_pdf_link_preview_size(values.get(profile) if isinstance(values, Mapping) else None)


def configured_pdf_force_default_appearance(
    config: Mapping[str, Any] | None = None,
) -> bool:
    return _bool((config or {}).get("pdf_force_default_appearance"), False)


def configured_pdf_snapshot_auto_field_enabled(
    config: Mapping[str, Any] | None = None,
) -> bool:
    return _bool((config or {}).get("pdf_snapshot_auto_field_enabled"), False)


def configured_pdf_context_rows(config: Mapping[str, Any] | None = None) -> int:
    """Return the shared before/after row count for PDF context previews."""
    return _number((config or {}).get("pdf_context_rows"), 5, 1, 20, int)


def configured_pdf_citation_page_numbering(config: Mapping[str, Any] | None = None) -> str:
    value = (config or {}).get("pdf_citation_page_numbering")
    mode = value.strip().casefold() if isinstance(value, str) else "printed"
    return mode if mode in {"printed", "pdf", "both"} else "printed"


def normalize_pdf_snapshot_auto_fields(value: Any) -> dict[str, str]:
    """Return a bounded note-type-to-field preference map."""
    if not isinstance(value, Mapping):
        return {}
    normalized: dict[str, str] = {}
    for raw_note_type, raw_field in value.items():
        if len(normalized) >= MAX_PDF_SNAPSHOT_AUTO_FIELDS:
            break
        if not isinstance(raw_note_type, str) or not isinstance(raw_field, str):
            continue
        note_type = raw_note_type.strip()[:MAX_PDF_SNAPSHOT_FIELD_NAME_LENGTH]
        field_name = raw_field.strip()[:MAX_PDF_SNAPSHOT_FIELD_NAME_LENGTH]
        if note_type and field_name:
            normalized[note_type] = field_name
    return normalized


def normalize_config(raw: Mapping[str, Any] | None) -> dict:
    """Return a validated config while preserving forward-compatible keys."""
    source = dict(raw or {})
    # Dialog normalization and the preset alias each make their own copies.
    config = copy.deepcopy({key: value for key, value in source.items()
                            if key not in {"dialog", "profiles", "scheduler_presets"}})
    config["companion_browser"] = configured_companion_browser(config)
    config["web_search_engine"] = configured_web_search_engine(config)
    config["search_remember_logins"] = configured_search_remember_logins(config)
    config["day_end_time"] = configured_day_end_time(source)
    config["ui_language"] = normalize_language_choice(config.get("ui_language"))
    config['study_workspace_enabled'] = configured_study_workspace_enabled(config)
    config['bookshelf_caption_fields'] = normalize_bookshelf_caption_fields(config.get('bookshelf_caption_fields'))
    config['bookshelf_sort_by_profile'] = normalize_bookshelf_sort_preferences(config.get('bookshelf_sort_by_profile'))
    config['bookshelf_selected_list_by_profile'] = normalize_bookshelf_selected_lists(config.get('bookshelf_selected_list_by_profile'))
    for key in ('bookshelf_reading_queue_by_profile', 'bookshelf_list_order_by_profile'):
        config[key] = _normalize_ordered_ids_by_profile(config.get(key))
    config[READING_PLANS_KEY] = normalize_reading_plans(config.get(READING_PLANS_KEY))
    config["config_schema_version"] = CONFIG_SCHEMA_VERSION
    config["extract_default_type"] = configured_extract_default_type(config)
    config["topic_done_tag"] = configured_topic_done_tag(config)
    (
        config["learning_leech_enabled"],
        config["learning_leech_threshold"],
        config["learning_leech_tag"],
    ) = configured_learning_leech(config)
    config["pdf_default_appearance"] = configured_pdf_default_appearance(config)
    toolbars = config.get('pdf_toolbar_by_profile')
    config['pdf_toolbar_by_profile'] = {
        profile: choice for profile, raw_toolbar in toolbars.items()
        if isinstance(profile, str) and 0 < len(profile) <= 255
        and (choice := normalize_pdf_toolbar(raw_toolbar)) is not None
    } if isinstance(toolbars, Mapping) else {}
    config['pdf_controls_collapsed_by_profile'] = normalize_pdf_controls_preferences(
        config.get('pdf_controls_collapsed_by_profile'))
    config['epub_controls_collapsed_by_profile'] = normalize_pdf_controls_preferences(
        config.get('epub_controls_collapsed_by_profile'))
    config['reader_default_highlight_color_by_profile'] = normalize_reader_default_highlight_colors(
        config.get('reader_default_highlight_color_by_profile'))
    config['study_layout_by_profile'] = normalize_study_layout_preferences(config.get('study_layout_by_profile'))
    config['workspace_layouts'] = normalize_workspaces(config.get('workspace_layouts'))
    config['workspace_last_sessions'] = normalize_last_sessions(config.get('workspace_last_sessions'))
    config['workspace_restore_last_session'] = config.get('workspace_restore_last_session') is not False
    preview_zooms = config.get("pdf_link_preview_zoom_by_profile")
    config["pdf_link_preview_zoom_by_profile"] = {
        profile: normalize_pdf_link_preview_zoom(value)
        for profile, value in (preview_zooms.items() if isinstance(preview_zooms, Mapping) else [])
        if isinstance(profile, str) and profile and len(profile) <= 255
    }
    preview_sizes = config.get("pdf_link_preview_size_by_profile")
    config["pdf_link_preview_size_by_profile"] = {
        profile: size
        for profile, value in (preview_sizes.items() if isinstance(preview_sizes, Mapping) else [])
        if isinstance(profile, str) and profile and len(profile) <= 255
        and (size := normalize_pdf_link_preview_size(value)) is not None
    }
    config["pdf_citation_page_numbering"] = configured_pdf_citation_page_numbering(config)
    config["pdf_force_default_appearance"] = configured_pdf_force_default_appearance(config)
    config.setdefault("pdf_focus_mode", False)
    config.setdefault("button_hover_help", True)
    config["pdf_snapshot_auto_field_enabled"] = (
        configured_pdf_snapshot_auto_field_enabled(config)
    )
    config["pdf_snapshot_auto_fields"] = normalize_pdf_snapshot_auto_fields(
        config.get("pdf_snapshot_auto_fields")
    )
    backup_profiles = config.get("automatic_backups")
    config["automatic_backups"] = {
        str(profile): normalize_policy(policy)
        for profile, policy in (
            backup_profiles.items() if isinstance(backup_profiles, Mapping) else []
        )
        if isinstance(profile, str) and profile and isinstance(policy, Mapping)
    }

    for key, boolean_default in _BOOLEAN_DEFAULTS.items():
        if key in config:
            config[key] = _bool(config.get(key), boolean_default)
    if "reviewer_priority_badge_card_types" in config:
        raw_badge_types = config["reviewer_priority_badge_card_types"]
        badge_types = (
            copy.deepcopy(dict(raw_badge_types))
            if isinstance(raw_badge_types, Mapping)
            else {}
        )
        for kind in ("topics", "items"):
            badge_types[kind] = _bool(badge_types.get(kind), True)
        config["reviewer_priority_badge_card_types"] = badge_types
    if "reviewer_button_visibility" in config:
        raw_visibility = config["reviewer_button_visibility"]
        config["reviewer_button_visibility"] = {
            **(copy.deepcopy(dict(raw_visibility)) if isinstance(raw_visibility, Mapping) else {}),
            **configured_reviewer_button_visibility(config),
        }
    for key, (number_default, minimum, maximum, cast) in _NUMBER_LIMITS.items():
        if key in config:
            config[key] = _number(
                config.get(key), number_default, minimum, maximum, cast
            )
    note_types = config.get("card_reminder_note_types")
    config["card_reminder_note_types"] = sorted({
        name for name in note_types if isinstance(name, str) and name.strip()
    }, key=str.casefold) if isinstance(note_types, (list, tuple)) else []

    config["dialog"] = _normalize_dialog(source.get("dialog"))

    # "profiles" was the historical name for scheduler presets and was often
    # confused with Anki profiles. Keep a synchronized compatibility alias
    # while new code and exported config use the explicit name.
    presets = source.get("scheduler_presets")
    if not isinstance(presets, Mapping):
        presets = source.get("profiles")
    normalized_presets = {
        str(name): _normalize_dialog(values)
        for name, values in (presets.items() if isinstance(presets, Mapping) else [])
        if str(name).strip() and isinstance(values, Mapping)
    }
    config["scheduler_presets"] = normalized_presets
    config["profiles"] = copy.deepcopy(normalized_presets)
    return config


def known_config_keys(config: Mapping[str, Any] | None = None) -> set[str]:
    """Keys the canonical normalizer understands, including absent defaults."""
    return set(normalize_config(config)) | set(_NUMBER_LIMITS) | set(_BOOLEAN_DEFAULTS)


@dataclass(frozen=True)
class ConfigSnapshot:
    raw: dict

    @property
    def dialog(self) -> dict:
        return copy.deepcopy(self.raw.get("dialog") or {})

    @property
    def scheduler_presets(self) -> dict[str, dict]:
        return copy.deepcopy(self.raw.get("scheduler_presets") or {})


def load_addon_config(addon_manager, addon_package: str) -> dict:
    current = addon_manager.getConfig(addon_package) or {}
    normalized = normalize_config(current)
    if isinstance(current, dict):
        current.clear()
        current.update(normalized)
        return current
    return normalized


def save_addon_config(addon_manager, addon_package: str, config: Mapping[str, Any]) -> dict:
    normalized = normalize_config(config)
    if isinstance(config, dict):
        config.clear()
        config.update(normalized)
        addon_manager.writeConfig(addon_package, config)
        return config
    addon_manager.writeConfig(addon_package, normalized)
    return normalized


def set_reading_plan_book_complete(
    addon_manager, addon_package: str, profile: str, card_id: int, *, complete: bool, col=None,
) -> bool | None:
    """Set explicit completion for a current plan member. Return whether it changed."""
    config = load_addon_config(addon_manager, addon_package)
    plan = reading_plan_from_config(config, profile)
    if card_id not in plan.order:
        return None
    if complete == (card_id in plan.completed_books((card_id,), col=col)):
        return False
    config[READING_PLANS_KEY][profile] = plan.with_completion(card_id, complete=complete).record()
    save_addon_config(addon_manager, addon_package, config)
    return True


def migrate_persisted_config(addon_manager, addon_package: str) -> tuple[dict, bool]:
    current = copy.deepcopy(addon_manager.getConfig(addon_package) or {})
    normalized = normalize_config(current)
    changed = normalized != current
    if changed:
        addon_manager.writeConfig(addon_package, normalized)
    return normalized, changed

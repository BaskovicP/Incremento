import copy
from functools import cached_property
from html import escape as _html_escape
import json
import os
import sqlite3
import time
import weakref
import zipfile
from urllib.parse import unquote

from aqt import mw, gui_hooks
from .backend.deps import activate_pymupdf as _activate_pymupdf
from .backend.i18n import initialize_language as _initialize_language, t as _t, tn as _tn
from .backend import language_packs as _language_packs
from .backend.config_service import load_addon_config as _load_initial_config

from anki import hooks as _anki_hooks
from anki import lang as _anki_language
from aqt.errors import show_exception
from aqt.reviewer import Reviewer
from aqt.utils import showInfo, tooltip
from aqt.operations.scheduling import bury_cards as _bury_cards_op
from aqt.qt import (
    QAction,
    QApplication,
    QDialog,
    QDialogButtonBox,
    QEvent,
    QFileDialog,
    QInputDialog,
    QMenu,
    QObject,
    QShortcut,
    QKeySequence,
    QTextBrowser,
    QTimer,
    QWindow,
    Qt,
    QVBoxLayout,
    qconnect,
)

from .frontend import deck_browser_stats as _deck_browser_stats_mod
from .backend.scheduler_config import load_scheduler_config
from .backend.statistics import (
    load_daily_history as _load_daily_stat_history,
    record_reading_page as _record_reading_page_stat,
)
from .backend.pdf_manager import (
    PDF_NOTE_TYPE,
    PDF_COVER_FIELD,
    find_live_pdf_card_by_filename,
    get_page,
    get_zoom,
    get_read_page,
    get_scroll_ratio,
    extract_pdf_pages_text,
    pdf_storage_abspath,
    regenerate_pdf_card_cover,
    sync_pdf_card_file_references,
)
from .backend.epub_manager import (
    EPUB_NOTE_TYPE,
    EPUB_FILE_FIELD,
    get_epub_progress,
    regenerate_epub_card_cover,
)
from .backend.video_manager import (
    VIDEO_NOTE_TYPE,
    LOCAL_VIDEO_FIELD,
    get_video_note_media,
    is_supported_video_url,
    resolve_video_url_for_embed,
    add_video_card,
    download_and_compress_video,
    import_local_video_file,
)
from .backend.audio_manager import add_audio_card
from .backend.study_resources import (
    is_incremento_card as _is_incremento_card,
    load_card_hierarchy as _load_card_hierarchy,
)
from .backend.writing_manager import (
    WRITING_FILE_FIELD,
    WRITING_NOTE_TYPE,
    add_writing_card,
    build_writing_relpath,
)
from .backend.reading_queue import (
    READING_QUEUES_KEY,
    first_readable_book,
    reading_queue_candidates,
    rotate_reading_queue,
)
from .backend.reading_plan import reading_plan_from_config
from .backend.local_file_manager import LOCAL_FILE_NOTE_TYPE, add_local_file_card
from .backend.note_metadata import (
    INCREMENTO_HIDDEN_FIELDS,
    build_incremento_metadata,
    derive_note_source_metadata,
    hidden_field_values,
    matches_hidden_field_reference,
)
from .backend.operation_journal import ImportOperation
from .backend.db import (
    get_connection,
    get_pdf_card_source_filename,
    get_pdf_referenced_filenames,
)
from .backend.priority_manager import (
    configured_show_priority_dialog_after_answer,
    configured_priority_lower_is_more_important,
    get_priority,
    set_priority,
    set_priorities as _set_priorities,
    get_all_priorities,
    invert_all_priorities,
)
from .backend.custom_schedule import (
    apply_custom_schedule_after_answer as _apply_custom_schedule_after_answer,
    ManualScheduleBatch as _ManualScheduleBatch,
    apply_rule_now_to_card as _apply_custom_schedule_now_to_card,
    clear_custom_schedule_rules as _clear_custom_schedule_rules,
    configured_custom_schedule_default_mode as _configured_custom_schedule_default_mode,
    configured_custom_schedule_presets as _configured_custom_schedule_presets,
    format_custom_schedule_rule as _format_custom_schedule_rule,
    prepare_custom_schedule_answer as _prepare_custom_schedule_answer,
    reconcile_custom_schedule_state_after_anki_operation as _reconcile_custom_schedule_state_after_anki_operation,
    register_diagnostic_event_callback as _register_custom_schedule_diagnostic_event_callback,
    reset_custom_schedule_answer_runtime_state as _reset_custom_schedule_answer_runtime_state,
    save_custom_schedule_rule as _save_custom_schedule_rule,
)
from .backend.topic_a_factor_bulk import (
    apply_bulk_topic_a_factor as _apply_bulk_topic_a_factor,
)
from .backend.web_manager import (
    WEB_NOTE_TYPE,
    configured_track_web_window_with_extension,
    configured_remember_browser_card_scroll,
    configured_prefer_web_card_resume_in_original_page,
    get_web_progress,
)
from .backend.reviewer_buttons import (
    configured_use_fail_pass_on_items as _configured_use_fail_pass_on_items,
    item_fail_pass_buttons as _item_fail_pass_buttons,
    remap_item_fail_pass_ease as _remap_item_fail_pass_ease,
    reviewer_button_mode as _reviewer_button_mode_for_card,
)
from .backend.item_skip import (
    configured_item_skip_enabled as _configured_item_skip_enabled,
    configured_item_skip_minutes as _configured_item_skip_minutes,
    item_skip_due_label as _item_skip_due_label,
    next_timed_item_skip_at as _next_timed_item_skip_at,
    release_expired_timed_item_skips as _release_expired_timed_item_skips,
    store_timed_item_skip as _store_timed_item_skip,
)
from .backend import browser_bridge as _browser_bridge_mod
from .frontend.mcp_connections import McpController, show_mcp_connections
from .frontend.browser_capture_source import dispatch_browser_capture, open_browser_capture_note, render_browser_capture_source
from .backend import diagnostics as _diagnostics_mod
from .backend.decks import create_topics_deck as _create_topics_deck
from .frontend.priority_dialog import PriorityDialog
from .frontend.custom_schedule_dialog import CustomScheduleDialog
from .frontend import timer_widget as _timer_mod
from .backend.topic_scheduler import (
    resolve_topic_card_classifier as _resolve_topic_card_classifier,
    TOPIC_REVIEW_BUTTONS,
    configured_default_topic_a_factor as _configured_default_topic_a_factor,
    configured_topic_less_adjustment_percent as _configured_topic_less_adjustment_percent,
    configured_topic_maximum_interval_days as _configured_topic_maximum_interval_days,
    configured_topic_more_adjustment_percent as _configured_topic_more_adjustment_percent,
    configured_topic_card_tags as _configured_topic_card_tags,
    configured_topic_card_types as _configured_topic_card_types,
    is_topic_card as _is_topic_card,
    on_topic_card_answered as _on_topic_card_answered,
    prepare_topic_answer as _prepare_topic_answer,
    reconcile_topic_state_after_anki_operation as _reconcile_topic_state_after_anki_operation,
    register_diagnostic_event_callback as _register_topic_diagnostic_event_callback,
    reset_topic_answer_runtime_state as _reset_topic_answer_runtime_state,
    topic_due_label as _topic_due_label,
    topic_due_labels as _topic_due_labels,
)
from .backend.topic_postpone import (
    TOPIC_POSTPONE_EASE as _TOPIC_POSTPONE_EASE,
    configured_topic_postpone_enabled as _configured_topic_postpone_enabled,
    configured_topic_postpone_mode as _configured_topic_postpone_mode,
    configured_topic_postpone_minutes as _configured_topic_postpone_minutes,
    has_session_postponed_cards as _has_session_postponed_cards,
    next_timed_postpone_at as _next_timed_postpone_at,
    postpone_topic_card as _postpone_topic_card,
    release_expired_timed_postpones as _release_expired_timed_postpones,
    release_session_postponed_cards as _release_session_postponed_cards,
    store_timed_topic_postpone as _store_timed_topic_postpone,
    topic_postpone_due_label as _topic_postpone_due_label,
)
from .frontend.timer_widget import (
    build_timer_toolbar,
    on_timer_question_shown as _on_timer_question_shown,
    timer_on_card_answered as _timer_on_card_answered,
)
from .frontend import pdf_dock as _pdf_dock_mod
from .frontend import epub_dock as _epub_dock_mod
from .frontend import reader_links as _reader_links_mod
from .frontend import selection_search as _selection_search_mod
from .frontend import writing_excerpt_ui as _writing_excerpt_ui_mod
from .frontend import document_link_ui as _document_link_ui_mod
from .frontend import study_workspace as _study_workspace_mod
from .frontend import reviewer_parent_context as _reviewer_parent_context_mod
from .frontend import recording_link_dialog as _recording_link_dialog_mod
from .frontend import card_resource_dialog as _card_resource_dialog_mod
from .frontend import pdf_reference_workspace as _pdf_reference_workspace_mod
from .frontend import epub_reference_workspace as _epub_reference_workspace_mod
from .frontend import video_dock as _video_dock_mod
from .frontend import web_dock as _web_dock_mod
from .frontend import writing_dock as _writing_dock_mod
from .frontend.workspace import WorkspaceLayouts, add_workspace_menu
from .frontend import local_file_dock as _local_file_dock_mod
from .frontend import add_card_dock as _add_card_dock_mod
from .frontend import image_rotation as _image_rotation_mod
from .frontend import browser_quick_tags as _browser_quick_tags_mod
from .frontend.extract_batch_dialog import ExtractBatchDialog
from .frontend import browser_priority_toolbar as _browser_priority_toolbar_mod
from .backend import review_time_tracker as _review_time_mod
from .backend.study_focus import (
    card_timer as _card_timer,
    reading_timer as _reading_timer,
    study_clock as _study_clock,
    video_study_clock as _video_study_clock,
)
from .backend.learning_leech import LearningLeechTracker
from .backend import anki_compat as _anki_compat
from .backend import reconciliation as _reconciliation_mod
from .backend import pdf_context_cards as _pdf_context_cards_mod
from .backend import pdf_context_snapshot as _pdf_context_snapshot_mod
from .backend import pdf_snapshot_cleanup as _pdf_snapshot_cleanup_mod
from .backend.pdf_highlights import load_highlights as _load_pdf_highlights
from .backend.search_repository import pdf_page_text as _pdf_page_text
from .backend.note_type_updates import (
    NoteTypeApplyError as _NoteTypeApplyError,
    apply_incremento_note_type_updates as _apply_incremento_note_type_updates,
    detect_incremento_note_type_updates as _detect_incremento_note_type_updates,
)
from .backend.db import (
    close_current_connection,
    create_database_checkpoint,
    find_card_database_entries,
    get_connection,
    get_card_browser_media_ref,
    get_custom_schedule_rule,
    get_knowledge_tree_node,
    prune_document_text_index_rows,
    prune_note_ocr_index_rows,
    get_recent_reviewer_tags,
    replace_pdf_text_index,
    search_pdf_text_index,
    touch_recent_reviewer_tags,
)
from .backend.reviewer_tags import append_missing_tags, normalize_tag_list
from .backend.paths import get_active_profile as _active_profile
from .backend import paths as _paths
from .backend import backup_schedule as _backup_schedule
from .backend.config_service import (
    configured_companion_browser,
    configured_reviewer_button_group_visible,
    configured_reviewer_parent_context_enabled,
    configured_reviewer_button_visibility,
    configured_topic_done_tag as _configured_topic_done_tag,
    load_addon_config as _load_addon_config,
    migrate_persisted_config as _migrate_persisted_config,
    save_addon_config as _save_addon_config,
)
from .backend.session import (
    diagnostic_session_snapshot,
    flush_active_document_review_time,
    register_diagnostic_event_callback,
    reset_session_counts,
    resume_incremento_session_on_review,
    get_session_counts,
    get_session_times,
    start_quick_open_review,
)
from .frontend.session_launcher import learnFunction
from .frontend.settings_dialog import (
    IncrementoSettingsDialog,
    default_shortcuts,
    localized_shortcut_action_specs,
    resolved_runtime_shortcuts,
)
from .frontend.scoped_shortcuts import apply_scoped_shortcuts, dispatch_scoped_shortcut
from .frontend.command_palette import (
    build_palette_commands,
    create_command_palette_dialog,
)
from .frontend.activity_center import create_activity_center_dialog
from .frontend.onboarding_dialog import (
    create_onboarding_dialog,
    mark_onboarding_complete,
    should_show_onboarding,
)
from .frontend.reviewer_extract_button import build_reviewer_extract_button_js
from .frontend.button_hints import editor_button_hints_js, native_shortcut_text, shortcut_hint
from .frontend.qt_button_hints import configure_button_hover_help
from .frontend.reviewer_button_style import build_reviewer_button_style_js
from .frontend.reviewer_button_visibility import (
    add_reviewer_button_visibility_menu,
    build_answer_button_hints_js,
    build_item_skip_button_js,
    build_reviewer_button_visibility_js,
    build_topic_postpone_button_js,
    effective_reviewer_button_visibility,
)
from .frontend.reviewer_topic_actions import TopicReviewActions
from .frontend.reviewer_priority_badge import (
    build_reviewer_priority_badge_js,
    configured_reviewer_priority_badge_card_types,
    should_show_reviewer_priority_badge,
)
from .frontend.reviewer_shortcuts import filter_reviewer_shortcuts
from .frontend.reviewer_focus import (
    register_reviewer_focus_restore_hooks,
    schedule_reviewer_focus_restore,
)
from .frontend.reviewer_tag_dialog import ReviewerTagDialog
from .frontend.pdf_search_lifecycle import PdfSearchLifecycle
from .frontend.profile_startup import prepare_profile_storage as _prepare_profile_storage
from .frontend.note_type_update_dialog import (
    ACTION_APPLY as _NOTE_TYPE_ACTION_APPLY,
    ACTION_SYNC_FIRST as _NOTE_TYPE_ACTION_SYNC_FIRST,
    IncrementoNoteTypeUpdateDialog,
)
from .backend.knowledge_tree import (
    NODE_KIND_ITEM as _KT_NODE_KIND_ITEM,
    NODE_KIND_TOPIC as _KT_NODE_KIND_TOPIC,
    apply_node_kind_to_cards as _kt_apply_node_kind_to_cards,
)
from .backend.reviewer_extract import (
    initial_extract_field_values as _initial_extract_field_values,
    knowledge_tree_link_state as _knowledge_tree_link_state,
)


# Optional dialogs stay out of startup. These factories retain the composition
# root's call boundary and import Qt views only when the user opens them.
def StatsDialog(*args, **kwargs):
    from .frontend.stats_dialog import StatsDialog as Dialog
    return Dialog(*args, **kwargs)


def _PdfQuickJumpDialog(*args, **kwargs):
    from .frontend.pdf_quick_jump import _PdfQuickJumpDialog as Dialog
    return Dialog(*args, **kwargs)


def _DocumentBookshelfDialog(*args, **kwargs):
    from .frontend.pdf_bookshelf import _DocumentBookshelfDialog as Dialog
    return Dialog(*args, **kwargs)


def _load_bookshelf_snapshot(*args, **kwargs):
    from .frontend.pdf_bookshelf import _load_bookshelf_snapshot as load
    return load(*args, **kwargs)


def _CurrentDocumentSearchDialog(*args, **kwargs):
    from .frontend.current_document_search_dialog import _CurrentDocumentSearchDialog as Dialog
    return Dialog(*args, **kwargs)


def _SearchAllDialog(*args, **kwargs):
    from .frontend.search_all import _SearchAllDialog as Dialog
    return Dialog(*args, **kwargs)


def show_database_entries_dialog(*args, **kwargs):
    from .frontend.database_entries_dialog import show_database_entries_dialog as show
    return show(*args, **kwargs)

_activate_pymupdf()

_workspace_layouts = WorkspaceLayouts(mw)
gui_hooks.profile_will_close.append(_workspace_layouts.close_profile)
_writing_workspace_picker = None

_learning_leech_tracker = LearningLeechTracker()

# Resolve only at addon startup. Saving Settings deliberately keeps the running
# reviewer/docks in their current language until the next Anki restart.
_startup_ui_language_choice = _load_initial_config(mw.addonManager, __name__).get("ui_language", "auto")
_initialize_language(
    _startup_ui_language_choice,
    getattr(_anki_language, "current_lang", "en"),
)

_ADDON_DIR = os.path.dirname(__file__)

_shortcut_actions: dict[str, list[object]] = {}
_runtime_shortcuts: dict[str, str] = resolved_runtime_shortcuts({})
_topic_postpone_timer: QTimer | None = None
_item_skip_timer: QTimer | None = None
_menu: QMenu | None = None
_direct_review_card_ids: list[int] = []
_direct_review_active = False
_timerToggleAction: QAction | None = None
_knowledge_tree_dialog = None
_configured_shortcut_filter = None
_ocr_sync_editors: "weakref.WeakSet[object]" = weakref.WeakSet()
_diagnostic_recorder: _diagnostics_mod.DiagnosticRecorder | None = None
_diagnostic_pending_final_interval: int | None = None
_command_palette_dialog = None
_onboarding_dialog = None
_activity_center_dialog = None
def _render_deck_browser_daily_stats(_deck_browser, content) -> None:
    _deck_browser_stats_mod.render_deck_browser_daily_stats(
        content,
        addon_dir=_ADDON_DIR,
        profile=_active_profile(),
        show_charts=False,
        show_learning_results=False,
    )


def _install_deck_browser_stats_hook(*_args) -> None:
    hook = getattr(gui_hooks, "deck_browser_will_render_content", None)
    if hook is None:
        return
    try:
        hook.remove(_render_deck_browser_daily_stats)
    except ValueError:
        pass
    hook.append(_render_deck_browser_daily_stats)


# Install immediately, then move the renderer to the end once all add-ons have
# loaded so it can remove Session Timer's inaccurate idle-time suffix.
_install_deck_browser_stats_hook()
gui_hooks.main_window_did_init.append(_install_deck_browser_stats_hook)


def configured_show_incremento_fields(cfg: dict | None = None) -> bool:
    config = cfg if cfg is not None else _load_addon_config(mw.addonManager, __name__)
    return bool(config.get("show_incremento_fields", False))


def configured_auto_create_topics_deck(cfg: dict | None = None) -> bool:
    config = cfg if cfg is not None else _load_addon_config(mw.addonManager, __name__)
    return bool(config.get("auto_create_topics_deck", True))


def configured_auto_create_topics_deck_profiles(cfg: dict | None = None) -> list[str]:
    config = cfg if cfg is not None else _load_addon_config(mw.addonManager, __name__)
    raw = config.get("auto_create_topics_deck_profiles", [])
    if isinstance(raw, str):
        parts = raw.replace(",", "\n").splitlines()
    elif isinstance(raw, (list, tuple, set)):
        parts = list(raw)
    else:
        parts = []

    names: list[str] = []
    seen: set[str] = set()
    for item in parts:
        name = str(item or "").strip()
        if not name:
            continue
        normalized = name.casefold()
        if normalized in seen:
            continue
        seen.add(normalized)
        names.append(name)
    return names


def should_auto_create_topics_deck(profile_name: str, cfg: dict | None = None) -> bool:
    if not configured_auto_create_topics_deck(cfg):
        return False
    selected_profiles = configured_auto_create_topics_deck_profiles(cfg)
    if not selected_profiles:
        return True
    target = str(profile_name or "").strip().casefold()
    return bool(target) and target in {name.casefold() for name in selected_profiles}


def _track_editor_for_ocr_sync(editor) -> None:
    try:
        _ocr_sync_editors.add(editor)
    except Exception:
        pass


def _register_shortcut_action(action_id: str, action_obj) -> None:
    targets = _shortcut_actions.setdefault(action_id, [])
    if action_obj not in targets:
        targets.append(action_obj)


def _apply_shortcuts_from_config() -> None:
    global _runtime_shortcuts
    cfg, _config_changed = _migrate_persisted_config(mw.addonManager, __name__)
    user_shortcuts = cfg.get("shortcuts") or {}
    _runtime_shortcuts = resolved_runtime_shortcuts(user_shortcuts)
    configure_button_hover_help(cfg.get("button_hover_help", True), _runtime_shortcuts)
    apply_scoped_shortcuts(_runtime_shortcuts, default_shortcuts())

    for action_id, action_targets in _shortcut_actions.items():
        shortcut_text = _runtime_shortcuts.get(action_id, "")
        seq = QKeySequence(shortcut_text) if shortcut_text else QKeySequence()
        for action_obj in action_targets:
            if hasattr(action_obj, "setShortcut"):
                action_obj.setShortcut(seq)
            elif hasattr(action_obj, "setKey"):
                action_obj.setKey(seq)


def _configured_shortcut_text(action_id: str) -> str:
    return str(_runtime_shortcuts.get(action_id, "") or "").strip()


def _event_matches_shortcut_text(event, shortcut_text: str) -> bool:
    sequence = shortcut_text.strip()
    if not sequence:
        return False
    qt_sequence = QKeySequence(sequence)
    if qt_sequence.count() != 1:
        return False
    if QKeySequence(event.keyCombination()) == qt_sequence:
        return True
    primary = sequence.split(",", 1)[0].strip()
    if not primary:
        return False

    parts = [part.strip() for part in primary.split("+") if part.strip()]
    if not parts:
        return False

    required_modifiers = Qt.KeyboardModifier.NoModifier
    key_name = ""
    for part in parts:
        normalized = part.lower()
        if normalized in {"ctrl", "control"}:
            required_modifiers |= Qt.KeyboardModifier.ControlModifier
        elif normalized in {"alt", "option"}:
            required_modifiers |= Qt.KeyboardModifier.AltModifier
        elif normalized in {"shift"}:
            required_modifiers |= Qt.KeyboardModifier.ShiftModifier
        elif normalized in {"meta", "cmd", "command"}:
            required_modifiers |= Qt.KeyboardModifier.MetaModifier
        else:
            key_name = part

    if not key_name:
        return False

    relevant_modifiers = (
        event.modifiers()
        & (
            Qt.KeyboardModifier.ControlModifier
            | Qt.KeyboardModifier.AltModifier
            | Qt.KeyboardModifier.ShiftModifier
            | Qt.KeyboardModifier.MetaModifier
        )
    )
    if relevant_modifiers != required_modifiers:
        return False

    named_keys = {
        "left": Qt.Key.Key_Left,
        "right": Qt.Key.Key_Right,
        "up": Qt.Key.Key_Up,
        "down": Qt.Key.Key_Down,
        "space": Qt.Key.Key_Space,
        "escape": Qt.Key.Key_Escape,
        "esc": Qt.Key.Key_Escape,
        "enter": Qt.Key.Key_Return,
        "return": Qt.Key.Key_Return,
        "tab": Qt.Key.Key_Tab,
    }
    named = named_keys.get(key_name.lower())
    if named is not None:
        return event.key() == named

    if len(key_name) == 1:
        char = key_name.upper()
        event_text = (event.text() or "").upper()
        if event_text == char:
            return True
        code = ord(char)
        if 65 <= code <= 90:
            return event.key() == getattr(Qt.Key, f"Key_{char}", None)
        if 48 <= code <= 57:
            return event.key() == getattr(Qt.Key, f"Key_{char}", None)

    return False


def _invoke_shortcut_action(action_id: str) -> bool:
    for action_obj in _shortcut_actions.get(action_id, []):
        try:
            if hasattr(action_obj, "trigger"):
                action_obj.trigger()
                return True
            activated = getattr(action_obj, "activated", None)
            if activated is not None and hasattr(activated, "emit"):
                activated.emit()
                return True
            triggered = getattr(action_obj, "triggered", None)
            if triggered is not None and hasattr(triggered, "emit"):
                triggered.emit()
                return True
        except Exception:
            continue
    return False


def _open_command_palette() -> None:
    """Open a searchable snapshot of currently registered Incremento actions."""
    global _command_palette_dialog
    existing = _command_palette_dialog
    if existing is not None:
        try:
            if existing.isVisible():
                existing.raise_()
                existing.activateWindow()
                return
        except Exception:
            _command_palette_dialog = None

    cfg = _load_addon_config(mw.addonManager, __name__)
    runtime_shortcuts = resolved_runtime_shortcuts(cfg.get("shortcuts") or {})
    commands = build_palette_commands(
        [spec for spec in localized_shortcut_action_specs()
         if spec["id"] != "command_palette" and not spec.get("scope")],
        _shortcut_actions,
        runtime_shortcuts,
        invoke=_invoke_shortcut_action,
        unavailable_reasons={
            "search_current_document": _t("root_palette_open_document"),
            "document_contents": _t("root_palette_open_document"),
            "pdf_prev_page": _t("root_palette_open_pdf_pages"),
            "pdf_next_page": _t("root_palette_open_pdf_pages"),
            "pdf_zoom_out": _t("root_palette_open_pdf_zoom"),
            "pdf_zoom_in": _t("root_palette_open_pdf_zoom"),
            "pdf_mark_read": _t("root_palette_open_pdf_read"),
            "extract_card": _t("root_palette_open_reader_extract"),
        },
    )
    dialog = create_command_palette_dialog(mw, commands)
    _command_palette_dialog = dialog

    def _clear_palette(*_args) -> None:
        global _command_palette_dialog
        if _command_palette_dialog is dialog:
            _command_palette_dialog = None

    try:
        dialog.finished.connect(_clear_palette)
    except Exception:
        pass
    dialog.show()
    dialog.raise_()
    dialog.activateWindow()


def _open_activity_center() -> None:
    global _activity_center_dialog
    existing = _activity_center_dialog
    if existing is not None:
        try:
            if existing.isVisible():
                existing.raise_()
                existing.activateWindow()
                return
        except Exception:
            _activity_center_dialog = None
    dialog = create_activity_center_dialog(mw)
    _activity_center_dialog = dialog

    def _clear(*_args) -> None:
        global _activity_center_dialog
        if _activity_center_dialog is dialog:
            _activity_center_dialog = None

    try:
        dialog.finished.connect(_clear)
    except Exception:
        pass
    dialog.show()
    dialog.raise_()
    dialog.activateWindow()


class _ConfiguredShortcutFilter(QObject):
    def eventFilter(self, watched, event):
        try:
            if event.type() not in (
                QEvent.Type.ShortcutOverride,
                QEvent.Type.KeyPress,
            ):
                return False

            if dispatch_scoped_shortcut(event):
                return True
            if QApplication.activeModalWidget() is not None:
                return False

            for action_id in tuple(_shortcut_actions.keys()):
                configured_text = _configured_shortcut_text(action_id)
                if not configured_text:
                    continue
                if not _event_matches_shortcut_text(event, configured_text):
                    continue

                event.accept()
                if event.type() == QEvent.Type.KeyPress:
                    return _invoke_shortcut_action(action_id)
                return True
            return False
        except Exception:
            return False


_ORIGINAL_REVIEWER_AFTER_ANSWERING = _anki_compat.original_reviewer_method(
    Reviewer, "_after_answering"
)


def _incremento_after_answering(self, ease: int) -> None:
    if not configured_show_priority_dialog_after_answer():
        _ORIGINAL_REVIEWER_AFTER_ANSWERING(self, ease)
        return

    original_next_card = self.nextCard

    def _next_card_with_priority_dialog() -> None:
        try:
            _open_priority_dialog_for_card(getattr(self, "card", None))
        except Exception as e:
            print(f"[Incremento] post-answer priority dialog error: {e}")
        original_next_card()

    self.nextCard = _next_card_with_priority_dialog
    try:
        _ORIGINAL_REVIEWER_AFTER_ANSWERING(self, ease)
    finally:
        self.nextCard = original_next_card


_anki_compat.install_reviewer_patch(
    Reviewer, "_after_answering", _incremento_after_answering
)

_ORIGINAL_REVIEWER_BUTTON_TIME = _anki_compat.original_reviewer_method(
    Reviewer, "_buttonTime"
)
_ORIGINAL_REVIEWER_DEFAULT_EASE = _anki_compat.original_reviewer_method(
    Reviewer, "_defaultEase"
)
_ORIGINAL_REVIEWER_SHORTCUT_KEYS = _anki_compat.original_reviewer_method(
    Reviewer, "_shortcutKeys"
)
_ORIGINAL_REVIEWER_ON_ENTER_KEY = _anki_compat.original_reviewer_method(
    Reviewer, "onEnterKey"
)
_ORIGINAL_REVIEWER_NEXT_CARD = _anki_compat.original_reviewer_method(
    Reviewer, "nextCard"
)
_ORIGINAL_REVIEWER_OP_EXECUTED = _anki_compat.original_reviewer_method(
    Reviewer, "op_executed"
)
_ORIGINAL_REVIEWER_SHOW_ANSWER_BUTTON = _anki_compat.original_reviewer_method(
    Reviewer, "_showAnswerButton"
)
_ORIGINAL_REVIEWER_SHOW_EASE_BUTTONS = _anki_compat.original_reviewer_method(
    Reviewer, "_showEaseButtons"
)
_ORIGINAL_REVIEWER_LINK_HANDLER = _anki_compat.original_reviewer_method(
    Reviewer, "_linkHandler"
)


def _reviewer_topic_card(card) -> bool:
    return _reviewer_button_mode_for_card(card) == "topic"


_topic_review_actions = TopicReviewActions(
    _reviewer_topic_card,
    _paths.get_active_profile,
    lambda: _configured_topic_done_tag(_load_addon_config(mw.addonManager, __name__)),
    get_reading_plan=lambda profile: reading_plan_from_config(_load_addon_config(mw.addonManager, __name__), profile),
)


class _ReviewerAnswerRender:
    """Reuse reads only inside one synchronous native answer render."""

    def __init__(self, reviewer):
        self.reviewer = reviewer
        self.card = getattr(reviewer, "card", None)
        self.collection = getattr(mw, "col", None)
        self.profile = _active_profile()

    @cached_property
    def config(self):
        try:
            return _load_addon_config(mw.addonManager, __name__)
        except Exception:
            return {}

    @cached_property
    def mode(self):
        return _reviewer_button_mode_for_card(self.card, config=self.config)

    @cached_property
    def topic_labels(self):
        return _topic_due_labels(self.card, (1, 2, 3), config=self.config)


_reviewer_answer_render: _ReviewerAnswerRender | None = None


def _current_answer_render(reviewer, card) -> _ReviewerAnswerRender | None:
    render = _reviewer_answer_render
    if (
        render is not None
        and render.reviewer is reviewer
        and render.card is card
        and render.collection is getattr(mw, "col", None)
        and render.profile == _active_profile()
    ):
        return render
    return None


def _reviewer_button_mode(reviewer, card):
    render = _current_answer_render(reviewer, card)
    return render.mode if render is not None else _reviewer_button_mode_for_card(card)


def _reviewer_topic_postpone_enabled(card, config: dict | None = None) -> bool:
    return _configured_topic_postpone_enabled(config) and _reviewer_topic_card(card)


def _reviewer_item_skip_enabled(card, config: dict | None = None) -> bool:
    return _configured_item_skip_enabled(config) and card is not None and not _reviewer_topic_card(card)


def _topic_review_buttons(_buttons, _reviewer, card):
    mode = _reviewer_button_mode(_reviewer, card)
    if mode == "topic":
        return TOPIC_REVIEW_BUTTONS
    if mode == "items_fail_pass":
        return _item_fail_pass_buttons()
    return _buttons


def _perform_topic_postpone(reviewer, card) -> None:
    action_failed = False

    def _failed(stage: str, exc: Exception) -> None:
        nonlocal action_failed
        action_failed = True
        _record_diagnostic_event(
            "review_action_failed",
            action="topic_postpone",
            stage=stage,
            error_type=type(exc).__name__,
        )

    try:
        mode = _configured_topic_postpone_mode()
        if mode == "session":
            _postpone_topic_card(card, mode="session", bury=False)
    except Exception as e:
        _failed("requested", e)
        print(f"[Incremento] topic postpone error: {e}")
        try:
            _anki_compat.advance_reviewer(reviewer)
        except Exception as advance_error:
            _failed("advance", advance_error)
        return

    def _after_bury(_changes) -> None:
        if mode == "timed":
            try:
                _store_timed_topic_postpone(
                    card,
                    minutes=_configured_topic_postpone_minutes(),
                    bury=False,
                )
            except Exception as e:
                _failed("store", e)
                print(f"[Incremento] topic postpone timed save error: {e}")
            try:
                _schedule_topic_postpone_timer()
            except Exception as e:
                _failed("timer", e)
                print(f"[Incremento] topic postpone timer error: {e}")
        try:
            if mode == "session":
                tooltip(_t("root_topic_postponed_session"))
            else:
                tooltip(
                    _t("root_topic_postponed_minutes", minutes=_configured_topic_postpone_minutes())
                )
        except Exception:
            pass
        try:
            current = getattr(reviewer, "card", None)
            if current is not None and getattr(current, "id", None) == getattr(card, "id", None):
                _anki_compat.advance_reviewer(reviewer)
        except Exception as e:
            _failed("advance", e)
            print(f"[Incremento] topic postpone nextCard error: {e}")
        if not action_failed:
            _record_diagnostic_event(
                "review_action_completed",
                action="topic_postpone",
                stage="completed",
            )

    def _after_bury_failure(exc: Exception) -> None:
        _failed("bury", exc)
        print(f"[Incremento] topic postpone bury error: {exc}")
        show_exception(parent=reviewer.mw, exception=exc)

    try:
        (
            _bury_cards_op(parent=reviewer.mw, card_ids=[card.id])
            .success(_after_bury)
            .failure(_after_bury_failure)
            .run_in_background()
        )
    except Exception as e:
        _failed("bury", e)
        print(f"[Incremento] topic postpone bury error: {e}")
        try:
            _anki_compat.advance_reviewer(reviewer)
        except Exception as advance_error:
            _failed("advance", advance_error)


def _perform_item_skip(reviewer, card) -> None:
    action_failed = False

    def _failed(stage: str, exc: Exception) -> None:
        nonlocal action_failed
        action_failed = True
        _record_diagnostic_event(
            "review_action_failed",
            action="item_skip",
            stage=stage,
            error_type=type(exc).__name__,
        )

    try:
        _store_timed_item_skip(
            card,
            minutes=_configured_item_skip_minutes(),
            bury=False,
        )
    except Exception as e:
        _failed("store", e)
        print(f"[Incremento] item skip error: {e}")
    try:
        _schedule_item_skip_timer()
    except Exception as e:
        _failed("timer", e)
        print(f"[Incremento] item skip timer error: {e}")
    try:
        tooltip(_t("root_item_skipped_minutes", minutes=_configured_item_skip_minutes()))
    except Exception:
        pass
    try:
        current = getattr(reviewer, "card", None)
        if current is not None and getattr(current, "id", None) == getattr(card, "id", None):
            _anki_compat.advance_reviewer(reviewer)
    except Exception as e:
        _failed("advance", e)
        print(f"[Incremento] item skip nextCard error: {e}")
    if not action_failed:
        _record_diagnostic_event(
            "review_action_completed",
            action="item_skip",
            stage="completed",
        )


def _perform_item_skip_after_bury(reviewer, card) -> None:
    def _after_bury(_changes) -> None:
        _perform_item_skip(reviewer, card)

    def _after_bury_failure(exc: Exception) -> None:
        _record_diagnostic_event(
            "review_action_failed",
            action="item_skip",
            stage="bury",
            error_type=type(exc).__name__,
        )
        print(f"[Incremento] item skip bury error: {exc}")
        show_exception(parent=reviewer.mw, exception=exc)

    try:
        (
            _bury_cards_op(parent=reviewer.mw, card_ids=[card.id])
            .success(_after_bury)
            .failure(_after_bury_failure)
            .run_in_background()
        )
    except Exception as e:
        _record_diagnostic_event(
            "review_action_failed",
            action="item_skip",
            stage="bury",
            error_type=type(e).__name__,
        )
        print(f"[Incremento] item skip bury error: {e}")
        try:
            _anki_compat.advance_reviewer(reviewer)
        except Exception as advance_error:
            _record_diagnostic_event(
                "review_action_failed",
                action="item_skip",
                stage="advance",
                error_type=type(advance_error).__name__,
            )


def _reset_collection_after_queue_change() -> None:
    try:
        mw.col.reset()
    except Exception:
        pass


def _reviewer_has_active_card() -> bool:
    try:
        reviewer = getattr(mw, "reviewer", None)
        return (
            getattr(mw, "state", None) == "review"
            and getattr(reviewer, "card", None) is not None
        )
    except Exception:
        return False


def _release_expired_topic_postpones_now(*, refresh: bool = True) -> list[int]:
    try:
        restored_ids = _release_expired_timed_postpones()
    except Exception:
        restored_ids = []
    if not restored_ids:
        return []
    if refresh:
        try:
            mw.reset()
        except Exception:
            pass
    else:
        _reset_collection_after_queue_change()
    return restored_ids


def _release_expired_item_skips_now(*, refresh: bool = True) -> list[int]:
    try:
        restored_ids = _release_expired_timed_item_skips()
    except Exception:
        restored_ids = []
    if not restored_ids:
        return []
    if refresh:
        try:
            mw.reset()
        except Exception:
            pass
    else:
        _reset_collection_after_queue_change()
    return restored_ids


def _ensure_topic_postpone_timer() -> QTimer:
    global _topic_postpone_timer
    if _topic_postpone_timer is None:
        _topic_postpone_timer = QTimer(mw)
        _topic_postpone_timer.setSingleShot(False)
        _topic_postpone_timer.setInterval(1000)
        _topic_postpone_timer.timeout.connect(_on_topic_postpone_timer_timeout)
    return _topic_postpone_timer


def _schedule_topic_postpone_timer() -> None:
    try:
        next_until = _next_timed_postpone_at()
    except Exception:
        next_until = None

    timer = _ensure_topic_postpone_timer()
    if next_until is None:
        timer.stop()
        return

    if not timer.isActive():
        timer.start()


def _ensure_item_skip_timer() -> QTimer:
    global _item_skip_timer
    if _item_skip_timer is None:
        _item_skip_timer = QTimer(mw)
        _item_skip_timer.setSingleShot(False)
        _item_skip_timer.setInterval(1000)
        _item_skip_timer.timeout.connect(_on_item_skip_timer_timeout)
    return _item_skip_timer


def _schedule_item_skip_timer() -> None:
    try:
        next_until = _next_timed_item_skip_at()
    except Exception:
        next_until = None

    timer = _ensure_item_skip_timer()
    if next_until is None:
        timer.stop()
        return

    if not timer.isActive():
        timer.start()


def _on_topic_postpone_timer_timeout() -> None:
    try:
        restored_ids = _release_expired_topic_postpones_now(
            refresh=not _reviewer_has_active_card()
        )
    except Exception:
        restored_ids = []

    try:
        if _next_timed_postpone_at() is None:
            _ensure_topic_postpone_timer().stop()
    except Exception:
        pass

    if not restored_ids:
        return


def _on_item_skip_timer_timeout() -> None:
    try:
        restored_ids = _release_expired_item_skips_now(
            refresh=not _reviewer_has_active_card()
        )
    except Exception:
        restored_ids = []

    try:
        if _next_timed_item_skip_at() is None:
            _ensure_item_skip_timer().stop()
    except Exception:
        pass

    if not restored_ids:
        return


def _release_expired_topic_postpones_on_overview(new_state: str, _old_state: str) -> None:
    if new_state != "overview":
        return
    try:
        _release_expired_topic_postpones_now()
    except Exception:
        pass
    try:
        _schedule_topic_postpone_timer()
    except Exception:
        pass


def _release_expired_item_skips_on_overview(new_state: str, _old_state: str) -> None:
    if new_state != "overview":
        return
    try:
        _release_expired_item_skips_now()
    except Exception:
        pass
    try:
        _schedule_item_skip_timer()
    except Exception:
        pass


def _topic_reviewer_will_answer_card(response, _reviewer, card):
    proceed, ease = response
    if not proceed:
        return response
    mode = _reviewer_button_mode_for_card(card)
    if mode == "topic":
        if (
            _configured_topic_postpone_enabled()
            and int(ease) == _TOPIC_POSTPONE_EASE
        ):
            QTimer.singleShot(0, lambda r=_reviewer, c=card: _perform_topic_postpone(r, c))
            return (False, ease)
        return (proceed, _prepare_topic_answer(card, ease))
    _prepare_custom_schedule_answer(card)
    if mode == "items_fail_pass":
        return (proceed, _remap_item_fail_pass_ease(card, ease))
    return response


def _learning_leech_reviewer_will_answer_card(response, _reviewer, card):
    _learning_leech_tracker.clear()
    proceed, ease = response
    if proceed:
        try:
            _learning_leech_tracker.prepare_answer(
                mw.col, _current_profile_name(), card, ease,
                _load_addon_config(mw.addonManager, __name__),
            )
        except Exception:
            _learning_leech_tracker.clear()
    return response


def _learning_leech_on_card_answered(_reviewer, card, ease):
    try:
        _learning_leech_tracker.finish_answer(mw.col, _current_profile_name(), card, ease)
    except Exception:
        _learning_leech_tracker.clear()


def _direct_review_v3_info(card):
    try:
        return _anki_compat.build_direct_review_v3_info(
            mw.col,
            card,
            [int(card.id), *_direct_review_card_ids]
        )
    except Exception as exc:
        _record_diagnostic_event(
            "explicit_review_failed",
            source="selected_cards",
            content_kind="other",
            stage="review",
            error_type=type(exc).__name__,
        )
        print(f"[Incremento] direct review queue build error: {exc}")
        return None


def _take_direct_review_card():
    global _direct_review_active
    if not _direct_review_active:
        return False, None, None

    while _direct_review_card_ids:
        card_id = _direct_review_card_ids.pop(0)
        try:
            card = mw.col.get_card(int(card_id))
        except Exception:
            card = None
        if card is None:
            continue
        try:
            if int(getattr(card, "queue", 0) or 0) < 0:
                continue
        except Exception:
            continue
        v3_info = _direct_review_v3_info(card)
        if v3_info is None:
            continue
        try:
            card.start_timer()
        except Exception:
            pass
        return True, card, v3_info

    _direct_review_active = False
    _record_diagnostic_event(
        "explicit_review_ended",
        source="selected_cards",
        content_kind="other",
    )
    return True, None, None


def _clear_direct_review_queue(*_args, **_kwargs) -> None:
    global _direct_review_active
    was_active = _direct_review_active
    _direct_review_card_ids.clear()
    _direct_review_active = False
    if was_active and bool(_kwargs.get("emit_diagnostic", True)):
        _record_diagnostic_event(
            "explicit_review_ended",
            source="selected_cards",
            content_kind="other",
        )


def _incremento_button_time(self, ease: int, v3_labels) -> str:
    card = getattr(self, "card", None)
    mode = _reviewer_button_mode(self, card)
    if mode == "items_fail_pass":
        return _ORIGINAL_REVIEWER_BUTTON_TIME(
            self,
            _remap_item_fail_pass_ease(card, ease),
            v3_labels,
        )
    if mode != "topic":
        return _ORIGINAL_REVIEWER_BUTTON_TIME(self, ease, v3_labels)
    if not self.mw.col.conf.get("estTimes"):
        return ""
    render = _current_answer_render(self, card)
    if render is not None and ease in (1, 2, 3):
        label = render.topic_labels.get(ease, "")
    else:
        label = _topic_due_label(card, ease)
    return f'<span class="nobold">{label}</span>' if label else ""


def _incremento_default_ease(self) -> int:
    card = getattr(self, "card", None)
    if _reviewer_button_mode(self, card) != "standard":
        return 2
    return _ORIGINAL_REVIEWER_DEFAULT_EASE(self)


def _shortcut_callback_uses_on_enter(self, callback) -> bool:
    try:
        callback_func = getattr(callback, "__func__", None)
        return (
            getattr(callback, "__self__", None) is self
            and callback_func
            in {
                getattr(self.onEnterKey, "__func__", None),
                _ORIGINAL_REVIEWER_ON_ENTER_KEY,
            }
        )
    except Exception:
        return False


def _incremento_shortcut_keys(self):
    shortcuts = list(_ORIGINAL_REVIEWER_SHORTCUT_KEYS(self))
    card = getattr(self, "card", None)
    mode = _reviewer_button_mode_for_card(card)
    if mode == "standard":
        return shortcuts

    hidden_answer_keys: set[str] = set()
    try:
        if mode == "topic":
            key = str(mw.pm.get_answer_key(4) or "")
            if key:
                hidden_answer_keys.add(key)
        else:
            visible_eases = {
                1,
                2,
            }
            for ease in (1, 2, 3, 4):
                key = str(mw.pm.get_answer_key(ease) or "")
                if key and ease not in visible_eases:
                    hidden_answer_keys.add(key)
    except Exception:
        hidden_answer_keys = set()

    return filter_reviewer_shortcuts(
        shortcuts,
        state=str(getattr(self, "state", "") or ""),
        hidden_answer_keys=hidden_answer_keys,
        is_on_enter_callback=lambda callback: _shortcut_callback_uses_on_enter(
            self, callback
        ),
    )


def _incremento_on_enter_key(self) -> None:
    card = getattr(self, "card", None)
    if (
        self.state == "answer"
        and _reviewer_button_mode_for_card(card) != "standard"
        and mw.pm.spacebar_rates_card()
    ):
        try:
            _anki_compat.answer_reviewer_card(self, 2)
        except _anki_compat.AnkiCompatibilityError:
            _ORIGINAL_REVIEWER_ON_ENTER_KEY(self)
        return
    _ORIGINAL_REVIEWER_ON_ENTER_KEY(self)


def _incremento_next_card(self) -> None:
    try:
        _release_expired_topic_postpones_now(refresh=False)
    except Exception:
        pass
    try:
        _schedule_topic_postpone_timer()
    except Exception:
        pass
    try:
        _release_expired_item_skips_now(refresh=False)
    except Exception:
        pass
    try:
        _schedule_item_skip_timer()
    except Exception:
        pass

    self.previous_card = self.card
    self.card = None
    self._v3 = None
    direct_handled, direct_card, direct_v3 = _take_direct_review_card()
    if direct_card is not None:
        self.card = direct_card
        self._v3 = direct_v3
    elif direct_handled:
        self.card = None
    else:
        _anki_compat.fetch_next_v3_card(self)

    if (
        not direct_handled
        and not self.card
        and _has_session_postponed_cards()
    ):
        try:
            restored_ids = _release_session_postponed_cards()
        except Exception:
            restored_ids = []
        if restored_ids:
            _anki_compat.fetch_next_v3_card(self)

    _anki_compat.update_reviewer_card_info(self)

    if not self.card:
        self.mw.moveToState("overview")
        return

    if self._reps is None:
        _anki_compat.initialize_reviewer_web(self)

    _anki_compat.show_reviewer_question(self)


def _incremento_op_executed(self, changes, handler, focused) -> bool:
    try:
        if getattr(changes, "study_queues", False):
            card = getattr(self, "card", None)
            card_id = int(card.id) if card is not None else None
            if _add_card_dock_mod.consume_reviewer_extract_queue_refresh_suppression(
                card_id
            ):
                return False
    except Exception:
        pass
    return _ORIGINAL_REVIEWER_OP_EXECUTED(self, changes, handler, focused)


def _incremento_show_answer_button(self) -> None:
    _ORIGINAL_REVIEWER_SHOW_ANSWER_BUTTON(self)
    _sync_reviewer_extract_button(self)


def _sync_topic_answer_button_style(reviewer) -> None:
    try:
        enabled = json.dumps(_reviewer_button_mode(reviewer, getattr(reviewer, "card", None)) == "topic")
        reviewer.bottom.web.eval(
            """
            (function() {
              var enabled = %s;
              var styleId = "incremento-topic-answer-button-style";
              var style = document.getElementById(styleId);
              var attempts = 0;
              function apply() {
                var buttons = document.querySelectorAll('button[data-ease]');
                if (!buttons.length) {
                  attempts += 1;
                  if (attempts < 10) {
                    setTimeout(apply, 40);
                  }
                  return;
                }
                if (!enabled) {
                  if (style) {
                    style.remove();
                  }
                  return;
                }
                if (!style) {
                  style = document.createElement("style");
                  style.id = styleId;
                  style.textContent = `
                    button[data-ease="1"] {
                      background: rgba(160, 92, 92, 0.12) !important;
                      border-color: rgba(160, 92, 92, 0.32) !important;
                      color: #d8b0b0 !important;
                    }
                    button[data-ease="1"]:hover,
                    button[data-ease="1"]:focus {
                      background: rgba(160, 92, 92, 0.18) !important;
                      border-color: rgba(160, 92, 92, 0.42) !important;
                      color: #e3bebe !important;
                    }
                    button[data-ease="3"] {
                      background: rgba(92, 124, 170, 0.12) !important;
                      border-color: rgba(92, 124, 170, 0.32) !important;
                      color: #b7c7df !important;
                    }
                    button[data-ease="3"]:hover,
                    button[data-ease="3"]:focus {
                      background: rgba(92, 124, 170, 0.18) !important;
                      border-color: rgba(92, 124, 170, 0.42) !important;
                      color: #c7d5ea !important;
                    }
                  `;
                  document.head.appendChild(style);
                }
              }
              if (!enabled) {
                if (style) {
                  style.remove();
                }
                return;
              }
              apply();
            })();
            """
            % enabled
        )
    except Exception:
        pass


def _sync_reviewer_extract_button(reviewer) -> None:
    try:
        reviewer.bottom.web.eval(build_reviewer_button_style_js())
    except Exception:
        pass
    try:
        cfg = _load_addon_config(mw.addonManager, __name__)
    except Exception:
        cfg = {}
    hover_help = cfg.get("button_hover_help", True)
    _sync_reviewer_button_visibility(reviewer, config=cfg)
    try:
        reviewer.bottom.web.eval(
            build_reviewer_extract_button_js(
                native_shortcut_text(_configured_shortcut_text("extract_card")), hover_help=hover_help
            )
        )
    except Exception:
        pass
    try:
        _topic_review_actions.sync(reviewer, hover_help=hover_help)
    except Exception:
        pass
    if reviewer.state == "answer":
        try:
            _sync_reviewer_answer_hints(reviewer, hover_help)
        except Exception:
            pass


def _sync_reviewer_answer_hints(reviewer, hover_help: bool) -> None:
    mode = _reviewer_button_mode(reviewer, getattr(reviewer, "card", None))
    keys = {
        "topic": ("reviewer_hover_more", "reviewer_hover_same", "reviewer_hover_less"),
        "items_fail_pass": ("reviewer_hover_fail", "reviewer_hover_pass"),
    }.get(mode)
    if not keys:
        return
    descriptions = {ease: _t(key) for ease, key in enumerate(keys, 1)}
    hints = {}
    if hover_help:
        for ease, description in descriptions.items():
            try:
                shortcut = native_shortcut_text(mw.pm.get_answer_key(ease) or "")
            except (AttributeError, TypeError, ValueError):
                shortcut = ""
            hints[ease] = shortcut_hint(description, shortcut)
    reviewer.bottom.web.eval(build_answer_button_hints_js(descriptions, hints))


def _sync_reviewer_button_visibility(reviewer, *, config: dict | None = None) -> None:
    try:
        cfg = _load_addon_config(mw.addonManager, __name__) if config is None else config
        hover_help = cfg.get("button_hover_help", True)
        reviewer.bottom.web.eval(
            build_reviewer_button_visibility_js(
                effective_reviewer_button_visibility(
                    configured_reviewer_button_visibility(cfg),
                    configured_reviewer_button_group_visible(cfg),
                )
            )
        )
        card = getattr(reviewer, "card", None)
        if reviewer.state in ("question", "answer") and _reviewer_topic_postpone_enabled(card, cfg):
            reviewer.bottom.web.eval(build_topic_postpone_button_js(
                f"incremento_topic_postpone:{card.id}", _topic_postpone_due_label(cfg), hover_help=hover_help
            ))
        else:
            reviewer.bottom.web.eval(build_topic_postpone_button_js(None))
        if reviewer.state == "question" and _reviewer_item_skip_enabled(card, cfg):
            reviewer.bottom.web.eval(build_item_skip_button_js(
                f"incremento_item_skip:{card.id}", _item_skip_due_label(cfg), hover_help=hover_help
            ))
        else:
            reviewer.bottom.web.eval(build_item_skip_button_js(None))
    except Exception:
        pass


def _add_reviewer_button_visibility_menu(reviewer, menu) -> None:
    if mw.state != "review" or mw.reviewer is not reviewer or reviewer.card is None:
        return
    profile = _active_profile()
    config = _load_addon_config(mw.addonManager, __name__)
    preferences = configured_reviewer_button_visibility(config)
    preferences["postpone"] = preferences["postpone"] and _configured_topic_postpone_enabled(config)
    preferences["skip"] = preferences["skip"] and _configured_item_skip_enabled(config)
    menu.addSeparator()

    def on_toggle(key: str, checked: bool) -> None:
        if (
            mw.state != "review" or mw.reviewer is not reviewer
            or reviewer.card is None or _active_profile() != profile
        ):
            return
        updated = _load_addon_config(mw.addonManager, __name__)
        visibility = dict(updated.get("reviewer_button_visibility") or {})
        visibility[key] = checked
        updated["reviewer_button_visibility"] = visibility
        if key == "postpone" and checked:
            updated["topic_postpone_enabled"] = True
        if key == "skip" and checked:
            updated["item_skip_enabled"] = True
        _save_addon_config(mw.addonManager, __name__, updated)
        _sync_reviewer_button_visibility(reviewer)

    def on_group_toggle(checked: bool) -> None:
        if (
            mw.state != "review" or mw.reviewer is not reviewer
            or reviewer.card is None or _active_profile() != profile
        ):
            return
        updated = _load_addon_config(mw.addonManager, __name__)
        updated["reviewer_button_group_visible"] = checked
        _save_addon_config(mw.addonManager, __name__, updated)
        _sync_reviewer_button_visibility(reviewer)

    add_reviewer_button_visibility_menu(
        menu, preferences, on_toggle,
        group_visible=configured_reviewer_button_group_visible(config),
        topic_card=_reviewer_topic_card(reviewer.card),
        on_group_toggle=on_group_toggle,
    )


def _toggle_reviewer_button_group() -> None:
    reviewer = getattr(mw, "reviewer", None)
    if mw.state != "review" or reviewer is None or reviewer.card is None:
        return
    cfg = _load_addon_config(mw.addonManager, __name__)
    cfg["reviewer_button_group_visible"] = not configured_reviewer_button_group_visible(cfg)
    _save_addon_config(mw.addonManager, __name__, cfg)
    _sync_reviewer_button_visibility(reviewer)


def _incremento_show_ease_buttons(self) -> None:
    global _reviewer_answer_render
    previous = _reviewer_answer_render
    _reviewer_answer_render = _ReviewerAnswerRender(self)
    try:
        _ORIGINAL_REVIEWER_SHOW_EASE_BUTTONS(self)
        _sync_topic_answer_button_style(self)
        _sync_reviewer_extract_button(self)
    finally:
        _reviewer_answer_render = previous


def _incremento_link_handler(self, url: str) -> None:
    if _topic_review_actions.handle_command(self, url):
        return
    if url == "incremento_extract_card":
        _extract_card()
        return
    if url.startswith("incremento_topic_postpone:"):
        card = getattr(self, "card", None)
        if (
            mw.state == "review" and mw.reviewer is self
            and self.state in ("question", "answer")
            and card is not None and url == f"incremento_topic_postpone:{card.id}"
            and _reviewer_topic_postpone_enabled(card)
        ):
            _perform_topic_postpone(self, card)
        return
    if url.startswith("incremento_item_skip:"):
        card = getattr(self, "card", None)
        if (
            mw.state == "review" and mw.reviewer is self and self.state == "question"
            and card is not None and url == f"incremento_item_skip:{card.id}"
            and _reviewer_item_skip_enabled(card)
        ):
            _perform_item_skip_after_bury(self, card)
        return
    _ORIGINAL_REVIEWER_LINK_HANDLER(self, url)


for _reviewer_method_name, _reviewer_replacement in (
    ("_buttonTime", _incremento_button_time),
    ("_defaultEase", _incremento_default_ease),
    ("_shortcutKeys", _incremento_shortcut_keys),
    ("onEnterKey", _incremento_on_enter_key),
    ("nextCard", _incremento_next_card),
    ("op_executed", _incremento_op_executed),
    ("_showAnswerButton", _incremento_show_answer_button),
    ("_showEaseButtons", _incremento_show_ease_buttons),
    ("_linkHandler", _incremento_link_handler),
):
    if (
        _reviewer_method_name == "nextCard"
        and not _anki_compat.custom_next_card_supported(Reviewer)
    ):
        continue
    _anki_compat.install_reviewer_patch(
        Reviewer, _reviewer_method_name, _reviewer_replacement
    )


mw.addonManager.setWebExports(__name__, r"web/.*")

# Last cards opened via the Quick Open dialog (used by Ctrl+L).
_last_opened_pdf_cid: int | None = None
_last_opened_writing_cid: int | None = None
_last_opened_document_cid: int | None = None
_profile_generation = 0


def _reset_reader_picker_state() -> None:
    global _last_opened_pdf_cid, _last_opened_writing_cid, _last_opened_document_cid, _profile_generation
    _last_opened_pdf_cid = _last_opened_writing_cid = _last_opened_document_cid = None
    # Anki's close hooks can run while mw.col still refers to the old collection.
    _profile_generation += 1


# Wire add_card_dock callbacks to pdf_dock.
_pdf_dock_mod.register_add_card_callbacks(
    _add_card_dock_mod.open_add_card_dock,
    _add_card_dock_mod.fill_dock_field,
    _add_card_dock_mod.get_add_card_dock,
)
_epub_dock_mod.register_add_card_callbacks(
    _add_card_dock_mod.open_add_card_dock,
    _add_card_dock_mod.fill_dock_field,
    _add_card_dock_mod.get_add_card_dock,
)
_pdf_dock_mod.register_pdf_view_callbacks(
    _review_time_mod.on_pdf_view_started,
    _review_time_mod.on_pdf_view_stopped,
)
_epub_dock_mod.register_epub_view_callbacks(
    _review_time_mod.on_pdf_view_started,
    _review_time_mod.on_pdf_view_stopped,
)


def _browser_selected_incremento_card_ids(browser) -> list[int]:
    # Anki resolves the active table mode here. In Cards mode, expanding
    # selected notes again would silently add unselected sibling cards.
    refs = _browser_priority_toolbar_mod.selected_browser_card_refs(browser)
    if refs:
        return [int(getattr(ref, "id", ref)) for ref in refs]

    # Older wrappers may expose only the note-selection API.
    for name in ("selected_notes", "selectedNotes"):
        method = getattr(browser, name, None)
        if not callable(method):
            continue
        try:
            note_ids = list(dict.fromkeys(int(nid) for nid in method() or ()))
        except Exception:
            continue
        if not note_ids:
            continue
        collection = getattr(browser, "col", None) or mw.col
        cards = []
        for start in range(0, len(note_ids), 900):
            batch = note_ids[start:start + 900]
            try:
                cards.extend(collection.find_cards("nid:" + ",".join(map(str, batch))))
            except Exception:
                return []
        return list(dict.fromkeys(int(cid) for cid in cards))
    return []


def _convert_browser_selection_to_knowledge_kind(browser, card_ids: list[int], node_kind: str) -> None:
    if not card_ids:
        showInfo(_t("root_browser_select_rows"))
        return

    result = _kt_apply_node_kind_to_cards(card_ids, node_kind)
    changed_count = int(result.get("changed_count") or 0)
    error_count = int(result.get("error_count") or 0)
    kind_key = (
        "root_browser_cards_to_topics"
        if node_kind == _KT_NODE_KIND_TOPIC
        else "root_browser_cards_to_items"
    )

    try:
        mw.col.reset()
    except Exception:
        pass
    try:
        browser.search()
    except Exception:
        pass

    converted = _tn(kind_key, changed_count)
    if error_count:
        showInfo(_t("root_browser_conversion_partial", converted=converted, failed=_tn("root_browser_failed_cards", error_count)))
        return
    tooltip(_t("root_browser_conversion_done", converted=converted))


def _open_custom_schedule_dialog(card_ids: list[int]) -> None:
    profile, collection, generation = _active_profile(), mw.col, _profile_generation

    def current():
        return mw.col is collection and _active_profile() == profile and _profile_generation == generation

    if collection is None or not current():
        return
    normalized_ids = sorted({int(card_id) for card_id in (card_ids or [])})
    if not normalized_ids:
        showInfo(_t("root_browser_select_rows"))
        return

    cfg = _load_addon_config(mw.addonManager, __name__)
    dlg = CustomScheduleDialog(_ADDON_DIR, normalized_ids, config=cfg, profile=profile, parent=mw)
    if not dlg.exec() or not current():
        return

    clear = dlg.clear_requested
    rule = {} if clear else dlg.selected_rule
    apply_now = not clear and dlg.apply_now

    def save(col):
        if col is not collection or not current():
            return None
        for start in range(0, len(normalized_ids), 900):
            chunk = normalized_ids[start:start + 900]
            marks = ",".join("?" for _ in chunk)
            if col.db.scalar(f"SELECT COUNT(*) FROM cards WHERE id IN ({marks})", *chunk) != len(chunk):
                raise ValueError("Selected cards no longer exist")
        if not current():
            return None
        if clear:
            return _clear_custom_schedule_rules(normalized_ids, profile=profile)
        return _save_custom_schedule_rule(
            normalized_ids, mode=str(rule.get("mode") or ""),
            interval_value=int(rule.get("interval_value") or 0),
            interval_unit=str(rule.get("interval_unit") or ""),
            preset_label=str(rule.get("preset_label") or ""), profile=profile,
        )

    def saved(updated):
        if updated is None or not current():
            return
        if clear:
            tooltip(_tn("root_browser_schedule_cleared", updated))
            return
        saved_count = _tn("root_browser_schedule_saved_cards", updated)
        summary = _format_custom_schedule_rule(rule)
        tooltip(_t("root_browser_schedule_saved", summary=summary, saved=saved_count))

    def failed(exc):
        if current():
            showInfo(_t("backend_activity_failed_detail", error=exc))

    if apply_now:
        from aqt.operations import QueryOp, on_op_finished
        classifier = _resolve_topic_card_classifier(cfg)

        def schedule(col):
            result = _ManualScheduleBatch(cfg, classifier, current)
            result.saved = save(col)
            if result.saved is None:
                return result
            for card_id in normalized_ids:
                if not current():
                    break
                try:
                    if _apply_custom_schedule_now_to_card(
                        card_id, rule, collection=col, profile=profile, batch=result,
                    ):
                        result.applied += 1
                except Exception:
                    continue
            return result

        def scheduled(result):
            if result.saved is None or not current():
                return
            result.publish_topic_edits()
            try:
                tooltip(_t("root_browser_schedule_saved_applied", summary=_format_custom_schedule_rule(rule),
                           saved=_tn("root_browser_schedule_saved_cards", result.saved), applied=result.applied))
            finally:
                on_op_finished(mw, result, None)

        # Use Anki's serialized collection worker. Its UI notifications require a live originating collection.
        QueryOp(parent=mw, op=schedule, success=scheduled).with_progress().failure(failed).run_in_background()
    else:
        from aqt.operations import QueryOp
        QueryOp(parent=mw, op=save, success=saved).failure(failed).run_in_background()


def _open_browser_priority_dialog(browser, card_ids: list[int]) -> None:
    """Assign one priority to the captured Browser selection atomically."""
    from aqt.operations import QueryOp

    selected_ids = tuple(dict.fromkeys(int(card_id) for card_id in card_ids))
    if not selected_ids:
        showInfo(_t("root_browser_select_rows"))
        return

    profile, collection = _active_profile(), mw.col
    generation = _profile_generation
    dlg = PriorityDialog(
        card_label=_t(
            "root_browser_priority_scope",
            count_label=_tn("root_browser_selected_card", len(selected_ids)),
        ),
        lower_is_more_important=configured_priority_lower_is_more_important(),
        parent=browser,
    )
    if not dlg.exec():
        return
    priority = dlg.priority

    def current():
        return mw.col is collection and _active_profile() == profile and _profile_generation == generation

    def ui_current():
        try:
            return current() and browser.isVisible()
        except RuntimeError:  # Browser Qt object was deleted while saving.
            return False

    def save(col):
        if col is not collection or not current():
            return False
        for start in range(0, len(selected_ids), 900):
            chunk = selected_ids[start:start + 900]
            marks = ",".join("?" for _ in chunk)
            live_ids = set(col.db.list(f"SELECT id FROM cards WHERE id IN ({marks})", *chunk))
            if live_ids != set(chunk):
                raise ValueError("Selected cards no longer exist")
        if not current():
            return False
        _set_priorities(_ADDON_DIR, profile, ((cid, priority) for cid in selected_ids))
        return True

    def saved(updated):
        if not updated or not ui_current():
            return
        browser.search()
        _sync_reviewer_priority_badge()
        tooltip(_t(
            "root_browser_priority_saved",
            priority=f"{priority:.4f}",
            count_label=_tn("root_browser_selected_card", len(selected_ids)),
        ))

    def failed(_exc):
        if ui_current():
            showInfo(_t("root_browser_priority_failed"))

    QueryOp(parent=mw, op=save, success=saved).failure(failed).run_in_background()


def _open_browser_a_factor_dialog(browser, card_ids: list[int]) -> None:
    from aqt.operations import QueryOp

    selected = tuple(dict.fromkeys(int(cid) for cid in card_ids))
    if not selected:
        showInfo(_t("root_browser_select_rows"))
        return

    profile, collection = _active_profile(), mw.col
    generation = _profile_generation
    config = _load_addon_config(mw.addonManager, __name__)
    value, accepted = QInputDialog.getDouble(
        browser, _t("root_browser_a_factor_title"), _t("root_browser_a_factor_label"),
        _configured_default_topic_a_factor(config), 1.1, 100.0, 3,
    )
    if not accepted:
        return
    classifier = _resolve_topic_card_classifier(config)

    def current():
        return mw.col is collection and profile == _active_profile() and generation == _profile_generation

    def save(col):
        if col is not collection or not current():
            return None
        return _apply_bulk_topic_a_factor(
            _ADDON_DIR, profile, selected, value, collection=col, classifier=classifier, still_current=current,
        )

    def ui_current():
        try:
            return current() and browser.isVisible()
        except RuntimeError:
            return False

    def saved(result):
        if result is None or not ui_current():
            return
        updated, skipped, errors = result["updated"], result["skipped"], result["errors"]
        if not updated:
            if errors:
                showInfo(_t("root_browser_a_factor_no_updates_error", failed=_tn("root_browser_failed_cards", errors)))
            else:
                showInfo(_t("root_browser_no_topic_cards"))
            return
        browser.search()
        _sync_reviewer_priority_badge()
        msg = _t("root_browser_a_factor_set", value=f"{value:.3f}", updated=_tn("root_browser_topic_cards", updated))
        if skipped:
            msg += " " + _tn("root_browser_skipped_non_topic", skipped)
        if errors:
            msg += " " + _tn("root_browser_failed_cards", errors) + "."
        tooltip(msg)

    def failed(_error):
        if ui_current():
            showInfo(_t("root_browser_a_factor_no_updates_error", failed=_tn("root_browser_failed_cards", len(selected))))

    QueryOp(parent=mw, op=save, success=saved).failure(failed).run_in_background()


def _browser_document_cover_cards(collection, selected_ids: list[int], note_type: str) -> tuple[list[int], int]:
    """Take the first selected card per matching note, in the Browser's order."""
    documents = []
    seen_notes = set()
    skipped = 0
    for start in range(0, len(selected_ids), 900):
        batch = selected_ids[start:start + 900]
        marks = ",".join("?" for _ in batch)
        matches = dict(collection.db.all(
            "SELECT c.id, c.nid FROM cards c CROSS JOIN notes n ON n.id=c.nid "
            "CROSS JOIN notetypes m ON m.id=n.mid "
            f"WHERE c.id IN ({marks}) AND m.name = ? COLLATE BINARY",
            *batch, note_type,
        ))
        for cid in batch:
            nid = matches.get(cid)
            if nid is None:
                skipped += 1
            elif nid not in seen_notes:
                seen_notes.add(nid)
                documents.append(cid)
    return documents, skipped


def _regenerate_pdf_covers_for_browser_selection(browser, card_ids: list[int]) -> None:
    _regenerate_browser_covers(browser, card_ids, "pdf", PDF_NOTE_TYPE, regenerate_pdf_card_cover)


def _regenerate_epub_covers_for_browser_selection(browser, card_ids: list[int]) -> None:
    _regenerate_browser_covers(browser, card_ids, "epub", EPUB_NOTE_TYPE, regenerate_epub_card_cover)


def _regenerate_browser_covers(browser, card_ids, kind, note_type, regenerate) -> None:
    collection, profile, generation = mw.col, _active_profile(), _profile_generation

    def current():
        return mw.col is collection and _profile_generation == generation and _active_profile() == profile

    try:
        documents, skipped = _browser_document_cover_cards(collection, card_ids, note_type)
    except Exception as exc:
        showInfo(_t("root_note_formats_inspect_failed", error=exc))
        return
    if not documents:
        showInfo(_t(f"root_browser_no_{kind}_cards"))
        return

    regenerated = 0
    cleared = 0
    failures = []
    progress = mw.progress
    progress.start(label=_t(f"root_browser_cover_progress_{kind}_label"), immediate=True)
    try:
        for index, card_id in enumerate(documents, start=1):
            try:
                progress.update(label=_t(f"root_browser_cover_progress_{kind}", index=index, total=len(documents)))
            except Exception:
                pass
            # A progress callback can close or replace the collection between documents.
            if not current():
                return
            try:
                if regenerate(_ADDON_DIR, collection, card_id):
                    regenerated += 1
                else:
                    cleared += 1
            except Exception as exc:
                failures.append(_t("root_browser_cover_failed_card", card_id=card_id, error=exc))
    finally:
        try:
            progress.finish()
        except RuntimeError:
            pass  # Qt may have disposed of the progress window during shutdown.

    if not current():
        return
    try:
        collection.reset()
    except Exception:
        pass
    try:
        browser.search()
    except Exception:
        pass
    message = _t(f"root_browser_cover_summary_{kind}",
                 regenerated=_tn(f"root_browser_{kind}_covers", regenerated), cleared=cleared)
    if skipped:
        message += " " + _tn(f"root_browser_skipped_non_{kind}", skipped)
    if failures:
        details = "\n".join(failures[:10])
        if len(failures) > 10:
            details += "\n" + _t("root_browser_more_failures", count=len(failures) - 10)
        showInfo(message + "\n\n" + _t("root_browser_failures_heading") + "\n" + details)
    else:
        tooltip(message)


def _format_database_entry_value(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bytes):
        return repr(value)
    return str(value)


def _format_browser_database_entries(payload: dict[str, object]) -> str:
    card_ids = [int(card_id) for card_id in list(payload.get("card_ids") or [])]
    entries = list(payload.get("entries") or [])
    by_card = {}
    for entry in entries:
        by_card.setdefault(int((entry or {}).get("card_id") or 0), []).append(entry)
    lines = [
        _t("root_browser_database_selected_ids") + ": " + ", ".join(str(card_id) for card_id in card_ids),
        _t("root_browser_database_profile", profile=payload.get('profile') or ''),
        _t("root_browser_database_path", path=payload.get('db_path') or ''),
    ]
    separator = "-" * 72
    for card_id in card_ids:
        card_entries = by_card.get(card_id, [])
        if not card_entries and payload.get("partial_card_group"):
            # This card may have rows on another page of the same selection.
            continue
        lines.extend(["", separator, _t("root_browser_database_card", card_id=card_id)])
        if not card_entries:
            lines.append(_t("root_browser_database_no_rows", card_id=card_id))
            continue

        current_group = ""
        for entry in sorted(
            card_entries,
            key=lambda item: (
                str(item.get("table") or ""),
                str(item.get("column") or ""),
                int(item.get("rowid") or 0),
            ),
        ):
            group = f"{entry.get('table')}.{entry.get('column')}"
            if group != current_group:
                current_group = group
                lines.extend(["", group])
            if entry.get("virtual"):
                row_label = _t("root_browser_database_effective_values")
            else:
                rowid = entry.get("rowid")
                row_label = _t("root_browser_database_rowid", rowid=rowid) if rowid is not None else _t("root_browser_database_row")
            lines.append(f"  {row_label}")
            values = dict(entry.get("values") or {})
            columns = list(entry.get("columns") or values.keys())
            truncated = set(entry.get("truncated_columns") or ())
            for column in columns:
                value = values.get(column)
                suffix = "…" if column in truncated else ""
                lines.append(f"    {column}: {_format_database_entry_value(value)}{suffix}")
    return "\n".join(lines)


def _add_effective_topic_schedule_entries(payload, *, col, classifier, default_a_factor):
    from .backend.topic_a_factor_bulk import selected_topic_intervals

    candidates = payload["topic_default_candidates"]
    if not candidates:
        return payload
    intervals, _ = selected_topic_intervals(candidates, collection=col, classifier=classifier)
    entries = list(payload["entries"])
    for card_id, interval in intervals:
        entries.append(
            {
                "card_id": card_id,
                "table": "topic_schedule (effective default)",
                "column": "card_id",
                "rowid": None,
                "columns": ["card_id", "a_factor", "interval", "persisted"],
                "values": {
                    "card_id": card_id,
                    "a_factor": default_a_factor,
                    "interval": max(1, int(interval or 0)),
                    "persisted": "no",
                },
                "virtual": True,
            }
        )
    return {**payload, "entries": entries}


def _show_browser_database_entries(card_ids: list[int]) -> None:
    from .frontend.latest_query import LatestQuery
    from aqt.operations import QueryOp
    profile, collection, generation = _active_profile(), mw.col, _profile_generation
    if not card_ids:
        showInfo(_t("root_browser_select_rows"))
        return
    config = _load_addon_config(mw.addonManager, __name__)
    classifier = _resolve_topic_card_classifier(config)
    default_a_factor = _configured_default_topic_a_factor(config)
    def dispatch(ticket, success, failure, _progress):
        def cancelled():
            return ticket.cancel.is_set() or generation != _profile_generation

        def read(col):
            if col is not collection or cancelled():
                return None
            payload = find_card_database_entries(_ADDON_DIR, profile, card_ids,
                        cursor=ticket.payload[1], cancelled=cancelled)
            if cancelled():
                return None
            payload = _add_effective_topic_schedule_entries(
                payload, col=col, classifier=classifier, default_a_factor=default_a_factor,
            )
            return _format_browser_database_entries(payload), payload.get("next_cursor")
        QueryOp(parent=mw, op=read, success=success).failure(failure).run_in_background()
    def success(request, result):
        if result is not None:
            request[0].set_page(*result)
    queries = LatestQuery(dispatch=dispatch, success=success,
        failure=lambda request, error: request[0].set_page(_t("root_browser_database_read_failed", error=error), None),
        accept=lambda request: generation == _profile_generation and collection is mw.col and profile == _active_profile())
    def load_page(dialog, cursor):
        dialog._previous_page.setEnabled(False)
        dialog._next_page.setEnabled(False)
        queries.submit((dialog, cursor))
    show_database_entries_dialog(mw, text="…", load_page=load_page, on_close=lambda *_: queries.close())


def _start_direct_browser_review(card_ids: list[int]) -> None:
    global _direct_review_active
    requested_ids = list(card_ids or [])
    requested_count = len(requested_ids)
    _record_diagnostic_event(
        "explicit_review_requested",
        source="selected_cards",
        content_kind="other",
        requested_count=requested_count,
        preserve_order=True,
    )
    _record_diagnostic_event(
        "explicit_review_build_started",
        source="selected_cards",
        content_kind="other",
    )
    if not _anki_compat.custom_next_card_supported(Reviewer):
        _record_diagnostic_event(
            "explicit_review_failed",
            source="selected_cards",
            content_kind="other",
            stage="compatibility",
            error_type="UnsupportedAnkiReviewerAPI",
        )
        showInfo(_t("root_browser_review_unsupported"))
        return
    normalized_ids: list[int] = []
    seen: set[int] = set()
    skipped = 0

    for raw_card_id in requested_ids:
        try:
            card_id = int(raw_card_id)
        except Exception:
            skipped += 1
            continue
        if card_id <= 0 or card_id in seen:
            continue
        seen.add(card_id)
        try:
            card = mw.col.get_card(card_id)
        except Exception:
            card = None
        if card is None:
            skipped += 1
            continue
        try:
            if int(getattr(card, "queue", 0) or 0) < 0:
                skipped += 1
                continue
        except Exception:
            skipped += 1
            continue
        normalized_ids.append(card_id)

    _record_diagnostic_event(
        "explicit_review_build_finished",
        source="selected_cards",
        content_kind="other",
        requested_count=requested_count,
        selected_count=len(normalized_ids),
        unavailable_count=skipped,
    )

    if not normalized_ids:
        showInfo(_t("root_browser_no_selected_cards"))
        return

    try:
        first_card = mw.col.get_card(normalized_ids[0])
    except Exception:
        first_card = None
    if first_card is None or _direct_review_v3_info(first_card) is None:
        showInfo(_t("root_browser_review_queue_failed"))
        return

    _direct_review_card_ids[:] = normalized_ids
    _direct_review_active = True

    if skipped:
        tooltip(_t("root_browser_review_start_skipped", studying=_tn("root_browser_review_studying", len(normalized_ids)), skipped=_tn("root_browser_review_skipped", skipped)))

    try:
        if getattr(mw, "state", None) == "review" and getattr(mw, "reviewer", None):
            _anki_compat.advance_reviewer(mw.reviewer)
        else:
            mw.moveToState("review")
        _record_diagnostic_event(
            "explicit_review_started",
            source="selected_cards",
            content_kind="other",
            selected_count=len(normalized_ids),
        )
    except Exception as exc:
        _record_diagnostic_event(
            "explicit_review_failed",
            source="selected_cards",
            content_kind="other",
            stage="activation",
            error_type=type(exc).__name__,
        )
        _clear_direct_review_queue(emit_diagnostic=False)
        showInfo(_t("root_browser_review_start_failed", error=exc))


def _on_browser_context_menu(browser, menu: QMenu) -> None:
    card_ids = _browser_selected_incremento_card_ids(browser)
    if not card_ids:
        return

    menu.addSeparator()
    submenu = QMenu(_t("root_menu_incremento"), menu)
    submenu.setProperty("incrementoButtonHints", True)
    count_label = _tn("root_browser_selected_card", len(card_ids))
    profile, collection, generation = _active_profile(), mw.col, _profile_generation

    def add_action(label, callback):
        action = QAction(label, submenu)

        def trigger(_checked=False):
            if mw.col is collection and generation == _profile_generation and profile == _active_profile():
                callback()

        qconnect(action.triggered, trigger)
        submenu.addAction(action)

    add_action(_t("root_browser_study_selected", count_label=count_label),
               lambda: _start_direct_browser_review(card_ids))
    submenu.addSeparator()
    add_action(_t("root_browser_make_topic", count_label=count_label),
               lambda: _convert_browser_selection_to_knowledge_kind(browser, card_ids, _KT_NODE_KIND_TOPIC))
    add_action(_t("root_browser_make_item", count_label=count_label),
               lambda: _convert_browser_selection_to_knowledge_kind(browser, card_ids, _KT_NODE_KIND_ITEM))
    submenu.addSeparator()
    add_action(_t("root_browser_set_priority", count_label=count_label),
               lambda: _open_browser_priority_dialog(browser, card_ids))
    add_action(_t("root_browser_set_a_factor", count_label=count_label),
               lambda: _open_browser_a_factor_dialog(browser, card_ids))
    add_action(_t("root_browser_custom_schedule", count_label=count_label),
               lambda: _open_custom_schedule_dialog(card_ids))
    add_action(_t("root_browser_regenerate_pdf_covers", count_label=count_label),
               lambda: _regenerate_pdf_covers_for_browser_selection(browser, card_ids))
    add_action(_t("root_browser_regenerate_epub_covers", count_label=count_label),
               lambda: _regenerate_epub_covers_for_browser_selection(browser, card_ids))
    add_action(_t("root_browser_ocr_image_text", count_label=count_label),
               lambda: _ocr_browser_selection(card_ids))
    add_action(_t("root_browser_show_hidden_fields", count_label=count_label),
               lambda: _show_browser_hidden_fields(card_ids))
    add_action(_t("root_browser_show_database_entries", count_label=count_label),
               lambda: _show_browser_database_entries(card_ids))
    menu.addMenu(submenu)


def _open_pdf_reference(
    card_id: int,
    page: int,
    filename: str = "",
    excerpt: str = "",
    highlight_id: str = "",
    scroll_ratio: float | None = None,
) -> None:
    clean_filename = str(filename or "").strip()
    clean_excerpt = str(excerpt or "").strip()
    clean_highlight_id = str(highlight_id or "").strip()
    live_card_id = int(card_id or 0)
    try:
        if live_card_id > 0:
            card = mw.col.get_card(live_card_id)
            note = mw.col.get_note(card.nid)
            note_filename = str(note["PDF_Filename"] or "").strip()
            if note_filename:
                clean_filename = sync_pdf_card_file_references(
                    _ADDON_DIR,
                    _active_profile(),
                    mw.col,
                    live_card_id,
                ) or note_filename
    except Exception:
        pass

    if not clean_filename:
        try:
            clean_filename = get_pdf_card_source_filename(_ADDON_DIR, _active_profile(), live_card_id, page)
        except Exception:
            clean_filename = ""
    if not clean_filename:
        try:
            clean_filename = get_pdf_card_source_filename(_ADDON_DIR, _active_profile(), live_card_id, 0)
        except Exception:
            clean_filename = ""

    if not clean_filename and live_card_id <= 0:
        return

    if clean_filename:
        try:
            resolved_card_id = find_live_pdf_card_by_filename(mw.col, clean_filename)
            if resolved_card_id is not None:
                live_card_id = resolved_card_id
        except Exception:
            pass

    zoom = get_zoom(_ADDON_DIR, _active_profile(), live_card_id or card_id)
    if live_card_id > 0:
        _pdf_dock_mod.show_pdf_in_dock(
            live_card_id,
            clean_filename,
            page,
            zoom,
            via_link=True,
            jump_excerpt=clean_excerpt,
            jump_highlight_id=clean_highlight_id,
            scroll_ratio_override=scroll_ratio,
        )
    else:
        _pdf_dock_mod.show_pdf_in_dock(
            0,
            clean_filename,
            page,
            zoom,
            via_link=True,
            jump_excerpt=clean_excerpt,
            jump_highlight_id=clean_highlight_id,
            offer_due_review_prompt=False,
            scroll_ratio_override=scroll_ratio,
        )


def _on_js_message(handled, message, context) -> tuple:
    if not isinstance(message, str) or not message.startswith("incremento_"):
        return handled

    if message == "incremento_open_add_card":
        _add_card_dock_mod.open_add_card_dock()
        return (True, None)

    if message.startswith("incremento_selection_state:"):
        try:
            data = json.loads(message[len("incremento_selection_state:") :])
            _add_card_dock_mod.update_selection_state(
                str(data.get("source") or ""),
                has_text=bool(data.get("hasText")),
            )
        except Exception:
            pass
        return (True, None)

    if message.startswith("incremento_fill_field:"):
        try:
            data = json.loads(message[len("incremento_fill_field:") :])
            _add_card_dock_mod.fill_dock_field(int(data["idx"]), data["text"])
        except Exception:
            pass
        return (True, None)

    if message.startswith("incremento_transfer_selection:"):
        try:
            idx = int(message[len("incremento_transfer_selection:") :])
            _add_card_dock_mod.transfer_selection_to_field(idx)
        except Exception:
            pass
        return (True, None)

    if message.startswith("incremento_extract_options:"):
        try:
            data = json.loads(message[len("incremento_extract_options:") :])
            mark_topic = bool(data.get("markTopic"))
            _add_card_dock_mod.set_current_extract_options(
                priority=data.get("priority"),
                mark_topic=mark_topic,
                link_to_knowledge_tree=bool(data.get("linkToKnowledgeTree")),
            )
            _add_card_dock_mod.sync_pending_extract_options_from_current()
            editor = _add_card_dock_mod._dock_editor()
            if editor is not None:
                _add_card_dock_mod._push_extract_mark_topic_sync_suspension()
                try:
                    _add_card_dock_mod.apply_extract_topic_mark_to_editor(editor, mark_topic)
                finally:
                    _add_card_dock_mod._pop_extract_mark_topic_sync_suspension()
                _add_card_dock_mod.schedule_extract_draft_autosave(editor)
        except Exception:
            pass
        return (True, None)

    if message.startswith("incremento_scratch_priority:"):
        try:
            data = json.loads(message[len("incremento_scratch_priority:") :])
            editor = _add_card_dock_mod._current_add_mode_editor(context)
            if editor is not None:
                _add_card_dock_mod.set_scratch_priority_for_editor(
                    editor,
                    data.get("priority"),
                )
        except Exception:
            pass
        return (True, None)

    if message == "incremento_open_extract_batch":
        try:
            snapshot = _add_card_dock_mod.snapshot_extract_batch_state(
                editor=_add_card_dock_mod._current_add_mode_editor(context),
            )
        except Exception as exc:
            showInfo(str(exc))
            return (True, None)
        try:
            dlg = ExtractBatchDialog(snapshot, parent=mw)
            if dlg.exec():
                summary = _add_card_dock_mod.create_extract_batch_notes(
                    note_type_name=str(snapshot.get("note_type_name") or ""),
                    deck_name=str(snapshot.get("deck_name") or ""),
                    question_field=dlg.question_field,
                    answer_field=dlg.answer_field,
                    rows=dlg.preview_rows,
                    extract_options=dict(snapshot.get("extract_options") or {}),
                    extract_context=dict(snapshot.get("extract_context") or {}),
                )
                created = int(summary.get("created") or 0)
                skipped = int(summary.get("skipped") or 0)
                failed = int(summary.get("failed") or 0)
                lines = [_t("root_batch_created", count=created), _t("root_batch_skipped", count=skipped), _t("root_batch_failed", count=failed)]
                errors = list(summary.get("errors") or [])
                if errors:
                    lines.extend(["", *errors[:10]])
                showInfo("\n".join(lines))
                if created:
                    try:
                        mw.reset()
                    except Exception:
                        pass
        except Exception as exc:
            showInfo(_t("root_batch_create_failed", error=exc))
        return (True, None)

    if message.startswith("incremento_open_card:"):
        try:
            note_id = int(message[len("incremento_open_card:") :])
            QTimer.singleShot(0, lambda nid=note_id: _pdf_dock_mod.show_pdf_page_card_preview(nid))
        except Exception:
            pass
        return (True, None)

    if message.startswith("incremento_open_pdf_ref:"):
        try:
            data = json.loads(message[len("incremento_open_pdf_ref:") :])
            _pdf_reference_workspace_mod.open_reference(
                int(data.get("card_id") or 0),
                int(data.get("page") or 1),
                scroll_ratio=data.get("scroll_ratio", 0),
                owner=_pdf_dock_mod._pdf_dock,
                passage=data.get("passage"),
                excerpt=str(data.get("excerpt") or "") if data.get("scroll_ratio") is None else "",
            )
        except Exception:
            pass
        return (True, None)

    if message.startswith("incremento_open_pdf:"):
        parts = message.split(":")
        if len(parts) == 3:
            try:
                _open_pdf_reference(int(parts[1]), int(parts[2]))
            except Exception:
                pass
        return (True, None)

    if message.startswith("incremento_open_web:"):
        parts = message.split(":", 2)
        if len(parts) == 3:
            try:
                card_id = int(parts[1])
                target_url = unquote(parts[2])
                _web_dock_mod.open_web_location(card_id, target_url)
            except Exception:
                pass
        return (True, None)

    if message.startswith("incremento_open_epub:"):
        try:
            anchor = _epub_dock_mod.parse_epub_anchor_command(message)
            if anchor is not None:
                _epub_dock_mod.open_epub_location(
                    int(anchor["card_id"]),
                    int(anchor["section_index"]),
                    focus_offset=int(anchor["focus_offset"]),
                    scroll_ratio_override=anchor.get("scroll_ratio"),
                    **({"passage": anchor["passage"]} if anchor.get("passage") else {}),
                )
        except Exception:
            pass
        return (True, None)

    if message.startswith("incremento_open_video:"):
        parts = message.split(":")
        if len(parts) == 3:
            try:
                card_id = int(parts[1])
                position = float(parts[2])
                card = mw.col.get_card(card_id)
                note = mw.col.get_note(card.nid)
                try:
                    url = note["YouTube_URL"]
                except Exception:
                    url = ""
                media = get_video_note_media(note)
                QTimer.singleShot(
                    0,
                    lambda: _video_dock_mod.show_video_in_dock(
                        card_id,
                        url,
                        position,
                        media.get("local_video_file") or "",
                        target_subtitle_file=media.get("target_subtitle_file") or "",
                        target_subtitle_label=media.get("target_subtitle_label") or "",
                        reference_subtitle_file=media.get("reference_subtitle_file") or "",
                        reference_subtitle_label=media.get("reference_subtitle_label") or "",
                    ),
                )
            except Exception:
                pass
        return (True, None)

    return handled


def _repair_legacy_pdf_reference_links(text: str, card, context: str) -> str:
    try:
        repaired = _pdf_dock_mod.repair_legacy_pdf_reference_links_html(text)
    except Exception:
        repaired = text
    try:
        repaired = _reader_links_mod.collapsible_pdf_snapshot_previews(repaired)
    except Exception:
        pass
    try:
        cfg = _load_addon_config(mw.addonManager, __name__)
        if not bool(cfg.get("pdf_link_hover_preview_enabled", True)):
            return repaired
        profile = _active_profile()
        return _reader_links_mod.decorate_pdf_reference_link_previews(
            repaired,
            lambda card_id, page: _pdf_page_text(
                _ADDON_DIR,
                profile,
                card_id,
                page,
                max_chars=250_000,
            ),
            context_rows=_pdf_dock_mod.configured_pdf_context_rows(cfg),
        )
    except Exception:
        return repaired


def _register_selection_search_hooks() -> None:
    for hook, callback in (
        (gui_hooks.webview_will_show_context_menu, _selection_search_mod.add_selection_search_action),
        (gui_hooks.editor_will_show_context_menu, _selection_search_mod.add_selection_search_action),
        (gui_hooks.profile_will_close, _selection_search_mod.reset_for_profile_switch),
    ):
        hook.remove(callback)
        hook.append(callback)


def _add_document_link_context_actions(view, menu):
    card = getattr(getattr(mw, "reviewer", None), "card", None)
    if card is None or view is not getattr(getattr(mw, "reviewer", None), "web", None):
        return
    profile, card_id = _active_profile(), int(card.id)
    def current():
        active = getattr(getattr(mw, "reviewer", None), "card", None)
        return (_active_profile() == profile and mw.state == 'review'
                and active is not None and int(active.id) == card_id)
    source = {"card_id": card_id, "kind": "card", "quote": str(view.selectedText() or "")[:2000]}
    _recording_link_dialog_mod.add_context_actions(menu, source, is_current=current)
    _writing_excerpt_ui_mod.add_context_actions(menu, dict(source, quote=str(view.selectedText() or '')[:2001]), is_current=current)
    for key, callback in (("reader_reference_add", _document_link_ui_mod.link_pdf),
                           ("reader_reference_links", _document_link_ui_mod.show_links)):
        action = menu.addAction(_t(key))
        action.setProperty("incrementoButtonHints", True)
        action.triggered.connect(lambda checked=False, fn=callback: fn(source, is_current=current) if current() else None)


_register_selection_search_hooks()

gui_hooks.reviewer_did_show_question.append(_study_workspace_mod.reviewer_shown)
gui_hooks.reviewer_did_show_answer.append(_study_workspace_mod.reviewer_shown)
gui_hooks.reviewer_will_end.append(_study_workspace_mod.reset)
gui_hooks.profile_will_close.append(_study_workspace_mod.reset)
gui_hooks.profile_will_close.append(_recording_link_dialog_mod.reset)
gui_hooks.profile_will_close.append(_writing_excerpt_ui_mod.reset)
gui_hooks.profile_will_close.append(_card_resource_dialog_mod.reset)
gui_hooks.webview_did_receive_js_message.append(_study_workspace_mod.on_js_message)

for _hook, _callback in (
    (gui_hooks.reviewer_did_show_question, _reviewer_parent_context_mod.reviewer_shown),
    (gui_hooks.reviewer_did_show_answer, _reviewer_parent_context_mod.reviewer_shown),
    (gui_hooks.reviewer_will_end, _reviewer_parent_context_mod.reset),
    (gui_hooks.profile_will_close, _reviewer_parent_context_mod.reset),
    (gui_hooks.webview_did_receive_js_message, _reviewer_parent_context_mod.on_js_message),
):
    _hook.remove(_callback)
    _hook.append(_callback)


def _close_website_browsers() -> None:
    _selection_search_mod.reset_for_profile_switch()
    _web_dock_mod.reset_for_profile_switch()


def _register_website_browser_shutdown() -> None:
    gui_hooks.profile_will_close.remove(_web_dock_mod.reset_for_profile_switch)
    gui_hooks.profile_will_close.append(_web_dock_mod.reset_for_profile_switch)
    try:
        mw.app.aboutToQuit.disconnect(_close_website_browsers)
    except (TypeError, RuntimeError):
        pass
    mw.app.aboutToQuit.connect(_close_website_browsers)


_register_website_browser_shutdown()


def _register_document_link_hooks():
    gui_hooks.webview_will_show_context_menu.remove(_add_document_link_context_actions)
    gui_hooks.webview_will_show_context_menu.append(_add_document_link_context_actions)


_register_document_link_hooks()


def _register_study_focus() -> None:
    app = QApplication.instance()
    if app is None:
        _study_clock.set_focused(False)
        _video_study_clock.set_focused(False)
        _reading_timer.set_focused(False)
        _card_timer.set_focused(False)
        return

    video_pane = "incremento_video_dock"
    reading_panes = {
        "incremento_pdf_dock",
        "incremento_epub_dock",
        "incremento_web_dock",
        "study-book-panel",
    }
    reference_prefixes = ("incremento_pdf_reference_", "incremento_epub_reference_")
    study_panes = reading_panes | {
        video_pane,
        "incremento_writing_dock",
        "study-player-panel",
    }
    profile_open = getattr(mw, "col", None) is not None

    def study_pane(widget) -> str | None:
        document_focus = getattr(mw, "_incremento_document_focus", None)
        document_host = getattr(document_focus, "host", None)
        review_views = (getattr(mw, "web", None), getattr(mw, "bottomWeb", None))
        while widget is not None:
            if widget is document_host:
                return "study-book-panel"
            if mw.state == "review" and widget in review_views:
                return "review"
            name = widget.objectName()
            if name in study_panes or name.startswith(reference_prefixes):
                return name
            # A dialog parented to a reader or the main window has its own focus.
            if widget.isWindow():
                break
            widget = widget.parentWidget()
        return None

    def update_focus(*_args) -> None:
        window = app.focusWindow()
        widget = app.focusWidget()
        # Qt can report the old widget while switching native windows.
        pane = study_pane(widget) if (
            app.applicationState() == Qt.ApplicationState.ApplicationActive
            and window is not None
            and window.visibility() not in (QWindow.Visibility.Hidden, QWindow.Visibility.Minimized)
            and widget is not None
            and widget.window().windowHandle() is window
        ) else None
        _study_clock.set_focused(pane is not None)
        _video_study_clock.set_focused(pane == video_pane)
        _card_timer.set_focused(profile_open and pane is not None and mw.state == "review")
        _reading_timer.set_focused(
            profile_open and pane is not None
            and (pane in reading_panes or pane.startswith(reference_prefixes)),
        )

    def open_profile() -> None:
        nonlocal profile_open
        profile_open = True
        update_focus()

    def close_profile() -> None:
        nonlocal profile_open
        profile_open = False
        _timer_mod.reset_reading_timer()

    activity_events = {
        QEvent.Type.KeyPress,
        QEvent.Type.ShortcutOverride,
        QEvent.Type.MouseButtonPress,
        QEvent.Type.MouseButtonDblClick,
        QEvent.Type.Wheel,
        QEvent.Type.TouchBegin,
        QEvent.Type.TouchUpdate,
    }

    class StudyInputFilter(QObject):
        def eventFilter(self, watched, event):
            kind = event.type()
            if (
                kind in activity_events
                and event.spontaneous()
                and (kind not in (QEvent.Type.KeyPress, QEvent.Type.ShortcutOverride) or not event.isAutoRepeat())
            ):
                _study_clock.note_activity()
                _video_study_clock.note_activity()
                _reading_timer.note_activity()
                _card_timer.note_activity()
            return False

    visibility_connection = None

    def watch_window(window) -> None:
        nonlocal visibility_connection
        if visibility_connection is not None:
            QObject.disconnect(visibility_connection)
        # A window can hide or minimize before Qt changes the focus window.
        visibility_connection = window.visibilityChanged.connect(update_focus) if window is not None else None
        update_focus()

    previous_disconnect = getattr(app, "_incremento_disconnect_study_focus", None)
    if previous_disconnect is not None:
        previous_disconnect()
    input_filter = StudyInputFilter(app)
    app.installEventFilter(input_filter)
    connections = (
        app.applicationStateChanged.connect(update_focus),
        app.focusWindowChanged.connect(watch_window),
        app.focusChanged.connect(update_focus),
    )
    hooks = (
        (gui_hooks.state_did_change, update_focus),
        (gui_hooks.profile_did_open, open_profile),
        (gui_hooks.profile_will_close, close_profile),
    )
    for hook, callback in hooks:
        hook.append(callback)

    def disconnect() -> None:
        app.removeEventFilter(input_filter)
        input_filter.deleteLater()
        for hook, callback in hooks:
            hook.remove(callback)
        for connection in (*connections, visibility_connection):
            if connection is not None:
                QObject.disconnect(connection)

    app._incremento_disconnect_study_focus = disconnect
    watch_window(app.focusWindow())


gui_hooks.add_cards_did_add_note.append(_pdf_dock_mod.on_add_cards_did_add_note)
gui_hooks.add_cards_did_add_note.append(_epub_dock_mod.on_add_cards_did_add_note)
gui_hooks.add_cards_did_add_note.append(_web_dock_mod.on_add_cards_did_add_note)
gui_hooks.add_cards_did_add_note.append(_add_card_dock_mod.on_add_cards_did_add_note)

gui_hooks.reviewer_did_show_question.append(_on_timer_question_shown)
gui_hooks.reviewer_will_end.append(_timer_mod.stop_card_timer)
gui_hooks.reviewer_did_show_question.append(_review_time_mod.on_reviewer_question_shown)
gui_hooks.reviewer_did_show_question.append(_pdf_dock_mod.on_pdf_question_shown)
gui_hooks.reviewer_did_show_question.append(_epub_dock_mod.on_epub_question_shown)
gui_hooks.reviewer_did_show_question.append(_video_dock_mod.on_video_question_shown)
gui_hooks.reviewer_did_show_question.append(_web_dock_mod.on_web_question_shown)
gui_hooks.reviewer_did_show_question.append(_writing_dock_mod.on_writing_question_shown)
gui_hooks.reviewer_did_show_question.append(_local_file_dock_mod.on_local_file_question_shown)
gui_hooks.reviewer_did_show_question.append(_add_card_dock_mod.refresh_reviewer_extract_source)
gui_hooks.reviewer_did_show_answer.append(_review_time_mod.on_reviewer_answer_shown)
gui_hooks.state_did_change.append(_review_time_mod.on_state_did_change)
gui_hooks.reviewer_did_answer_card.append(_timer_on_card_answered)
gui_hooks.reviewer_did_answer_card.append(_review_time_mod.on_reviewer_card_answered)
gui_hooks.reviewer_did_answer_card.append(_on_topic_card_answered)
gui_hooks.reviewer_did_answer_card.append(_apply_custom_schedule_after_answer)
gui_hooks.reviewer_did_answer_card.append(_learning_leech_on_card_answered)
gui_hooks.reviewer_will_init_answer_buttons.append(_topic_review_buttons)
gui_hooks.reviewer_will_show_context_menu.append(_topic_review_actions.add_context_menu)
gui_hooks.reviewer_will_show_context_menu.append(_add_reviewer_button_visibility_menu)
gui_hooks.profile_will_close.append(_topic_review_actions.reset)
gui_hooks.profile_will_close.append(_review_time_mod.on_profile_will_close)
gui_hooks.profile_did_open.append(reset_session_counts)
gui_hooks.state_will_change.append(resume_incremento_session_on_review)
gui_hooks.profile_will_close.append(_add_card_dock_mod.reset_reviewer_extract_session)
gui_hooks.profile_will_close.append(_pdf_dock_mod.reset_for_profile_switch)
gui_hooks.profile_will_close.append(_epub_dock_mod.reset_for_profile_switch)


def _reset_writing_workspace() -> None:
    global _writing_workspace_picker
    if _writing_workspace_picker is not None:
        _writing_workspace_picker.close()
        _writing_workspace_picker.deleteLater()
        _writing_workspace_picker = None
    _workspace_layouts.reset()
    _writing_dock_mod.reset_for_profile_switch()


gui_hooks.profile_will_close.append(_reset_writing_workspace)
gui_hooks.reviewer_will_answer_card.append(_topic_reviewer_will_answer_card)
gui_hooks.reviewer_will_answer_card.append(_learning_leech_reviewer_will_answer_card)
gui_hooks.reviewer_will_end.append(_clear_direct_review_queue)
gui_hooks.reviewer_will_end.append(lambda: _release_session_postponed_cards())
gui_hooks.state_did_change.append(_release_expired_topic_postpones_on_overview)
gui_hooks.state_did_change.append(_release_expired_item_skips_on_overview)
gui_hooks.reviewer_will_end.append(_pdf_dock_mod.on_pdf_reviewer_will_end)
gui_hooks.reviewer_will_end.append(_epub_dock_mod.on_epub_reviewer_will_end)
gui_hooks.reviewer_will_end.append(_video_dock_mod.on_video_reviewer_will_end)
gui_hooks.reviewer_will_end.append(_web_dock_mod.on_web_reviewer_will_end)
gui_hooks.reviewer_will_end.append(_writing_dock_mod.on_writing_reviewer_will_end)
gui_hooks.reviewer_will_end.append(_local_file_dock_mod.on_local_file_reviewer_will_end)
gui_hooks.profile_will_close.append(_video_dock_mod.flush_video_progress)
if hasattr(gui_hooks, "card_will_show"):
    gui_hooks.card_will_show.append(_repair_legacy_pdf_reference_links)
    gui_hooks.card_will_show.append(render_browser_capture_source)
gui_hooks.webview_did_receive_js_message.append(_on_js_message)


def _diagnostic_addon_version() -> str:
    try:
        addon_id = mw.addonManager.addonFromModule(__name__)
        addon_meta = getattr(mw.addonManager, "addon_meta", None)
        if callable(addon_meta):
            metadata = addon_meta(addon_id)
        else:
            metadata = mw.addonManager.addonMeta(addon_id)
        for key in ("human_version", "version"):
            if isinstance(metadata, dict):
                value = metadata.get(key)
            else:
                value = getattr(metadata, key, None)
            if value:
                return str(value)
    except Exception:
        pass
    return "unknown"


def _diagnostic_enabled_addon_count() -> int:
    try:
        addon_ids = list(mw.addonManager.allAddons() or [])
    except Exception:
        return 0
    enabled = 0
    for addon_id in addon_ids:
        try:
            if mw.addonManager.isEnabled(addon_id):
                enabled += 1
        except Exception:
            continue
    return enabled


def _diagnostic_environment_values() -> dict[str, object]:
    metadata = getattr(getattr(mw, "pm", None), "meta", {}) or {}
    anki_version = metadata.get("ankiVersion", "unknown") if isinstance(metadata, dict) else "unknown"
    if not anki_version or anki_version == "unknown":
        try:
            from anki.buildinfo import version as anki_version
        except Exception:
            anki_version = "unknown"
    return {
        "anki_version": str(anki_version or "unknown"),
        "addon_version": _diagnostic_addon_version(),
        "enabled_addons": _diagnostic_enabled_addon_count(),
    }


def _record_diagnostic_event(event: str, fields: dict | None = None, **kwargs) -> None:
    global _diagnostic_pending_final_interval
    payload = dict(fields or {})
    payload.update(kwargs)
    if event in {"topic_schedule_applied", "custom_schedule_applied"}:
        try:
            scheduled_interval = int(payload.get("scheduled_interval_days") or 0)
            _diagnostic_pending_final_interval = (
                scheduled_interval if scheduled_interval > 0 else None
            )
        except Exception:
            _diagnostic_pending_final_interval = None
    recorder = _diagnostic_recorder
    if recorder is None:
        return
    try:
        recorder.record(event, **payload)
    except Exception:
        # Diagnostics must never interfere with normal Anki or Incremento work.
        pass


def _record_diagnostic_state_change(new_state: str, old_state: str) -> None:
    _record_diagnostic_event(
        "ui_state_changed",
        from_state=old_state,
        to_state=new_state,
    )


def _diagnostic_operation_scope(handler) -> str:
    return _diagnostics_mod.operation_scope_for(handler, __name__)


def _record_diagnostic_operation(changes, handler=None) -> None:
    _record_diagnostic_event(
        "anki_operation_completed",
        scope=_diagnostic_operation_scope(handler),
        browser_sidebar_changed=bool(getattr(changes, "browser_sidebar", False)),
        browser_table_changed=bool(getattr(changes, "browser_table", False)),
        card_changed=bool(getattr(changes, "card", False)),
        note_changed=bool(getattr(changes, "note", False)),
        note_text_changed=bool(getattr(changes, "note_text", False)),
        deck_changed=bool(getattr(changes, "deck", False)),
        deck_config_changed=bool(getattr(changes, "deck_config", False)),
        config_changed=bool(getattr(changes, "config", False)),
        notetype_changed=bool(getattr(changes, "notetype", False)),
        schema_changed=bool(getattr(changes, "schema", False)),
        study_queues_changed=bool(getattr(changes, "study_queues", False)),
        tag_changed=bool(getattr(changes, "tag", False)),
    )


def _diagnostic_content_kind(card) -> str:
    """Classify only shipped Incremento note types; never export a model name."""
    try:
        note = mw.col.get_note(card.nid)
        model = mw.col.models.get(note.mid)
        model_name = str((model or {}).get("name") or "")
    except Exception:
        return "other"
    return {
        PDF_NOTE_TYPE: "pdf",
        EPUB_NOTE_TYPE: "epub",
        VIDEO_NOTE_TYPE: "video",
        WEB_NOTE_TYPE: "web",
        WRITING_NOTE_TYPE: "writing",
        LOCAL_FILE_NOTE_TYPE: "local_file",
    }.get(model_name, "other")


def _diagnostic_card_fields(card) -> dict[str, object]:
    def _number(name: str, default: int = 0) -> int:
        try:
            return int(getattr(card, name, default) or 0)
        except Exception:
            return default

    return {
        "card_type": _number("type"),
        "queue": _number("queue"),
        "interval_days": max(0, _number("ivl")),
        "content_kind": _diagnostic_content_kind(card),
    }


def _diagnostic_ui_health_fields() -> dict[str, object]:
    """Return identifiers-free Qt state useful for diagnosing input locks."""
    app = QApplication.instance()
    try:
        active_modal = app.activeModalWidget() if app is not None else None
    except Exception:
        active_modal = None
    try:
        active_popup = app.activePopupWidget() if app is not None else None
    except Exception:
        active_popup = None

    progress = getattr(mw, "progress", None)
    try:
        progress_levels = int(progress.busy() or 0) if progress is not None else 0
    except Exception:
        progress_levels = 0
    progress_window = getattr(progress, "_win", None) if progress is not None else None
    try:
        progress_window_visible = bool(
            progress_window is not None and progress_window.isVisible()
        )
    except Exception:
        progress_window_visible = False

    reviewer_web = getattr(mw, "web", None)
    try:
        main_window_enabled = bool(mw.isEnabled())
    except Exception:
        main_window_enabled = False
    try:
        reviewer_web_enabled = bool(
            reviewer_web is not None and reviewer_web.isEnabled()
        )
    except Exception:
        reviewer_web_enabled = False
    try:
        background_operations = max(
            0, int(getattr(mw, "_background_op_count", 0) or 0)
        )
    except Exception:
        background_operations = 0

    return {
        "main_window_enabled": main_window_enabled,
        "reviewer_web_enabled": reviewer_web_enabled,
        "active_modal": active_modal is not None,
        "active_popup": active_popup is not None,
        "progress_levels": progress_levels,
        "progress_window_visible": progress_window_visible,
        "background_operations": background_operations,
    }


def _record_diagnostic_question(card) -> None:
    global _diagnostic_pending_final_interval
    # Clear a result that could not be consumed because another hook aborted a
    # previous answer. This is runtime state only; no card identifier is kept.
    _diagnostic_pending_final_interval = None
    _record_diagnostic_event("review_question_shown", **_diagnostic_card_fields(card))
    expected_profile = _active_profile()

    def _probe_if_current_profile() -> None:
        if expected_profile != _active_profile():
            return
        _record_diagnostic_event(
            "review_ui_probe", **_diagnostic_ui_health_fields()
        )

    # Run after question-shown hooks and zero-delay reader callbacks.  If a
    # hidden dialog or stale Anki progress window steals input, this probe runs
    # inside that event loop and captures only safe booleans/counters.
    QTimer.singleShot(250, _probe_if_current_profile)


def _record_diagnostic_answer(_reviewer, card, ease: int) -> None:
    global _diagnostic_pending_final_interval
    card_fields = _diagnostic_card_fields(card)
    if _diagnostic_pending_final_interval is not None:
        card_fields["interval_days"] = _diagnostic_pending_final_interval
    _diagnostic_pending_final_interval = None
    _record_diagnostic_event(
        "review_answered",
        rating=ease,
        **card_fields,
    )


def _close_diagnostic_profile() -> None:
    global _diagnostic_pending_final_interval, _diagnostic_recorder
    _record_diagnostic_event("profile_closing")
    if _diagnostic_recorder is not None:
        # Profile shutdown is UI-thread work. Stop accepting immediately and
        # let the daemon worker drain without delaying Anki's transition.
        _diagnostic_recorder.close(timeout=0.0)
    _diagnostic_recorder = None
    _diagnostic_pending_final_interval = None


def _persist_reader_page_stat(
    document_type: str,
    card_id: int,
    page_number: int,
    day_end_time: str,
) -> None:
    """Profile-aware boundary for best-effort reader page statistics."""
    try:
        _record_reading_page_stat(
            _ADDON_DIR,
            _active_profile(),
            document_type,
            card_id,
            page_number,
            day_end_time=day_end_time,
        )
    except Exception:
        # Supplemental statistics must never interrupt reader navigation.
        return


def _load_reader_daily_stat(day_end_time: str) -> dict:
    try:
        history = _load_daily_stat_history(
            _ADDON_DIR,
            _active_profile(),
            days=1,
            day_end_time=day_end_time,
        )
        if history and isinstance(history[0].get("reading"), dict):
            return dict(history[0]["reading"])
    except Exception:
        pass
    return {"pdf_pages": 0, "epub_pages": 0, "pages": 0}


register_diagnostic_event_callback(_record_diagnostic_event)
_register_topic_diagnostic_event_callback(_record_diagnostic_event)
_register_custom_schedule_diagnostic_event_callback(_record_diagnostic_event)
_timer_mod.register_reading_page_callback(_persist_reader_page_stat)
_timer_mod.register_reading_history_loader(_load_reader_daily_stat)


def _activate_profile_language(profile: str | None) -> None:
    """Load only this profile's pack, using the preference captured at startup."""
    pack = None
    if profile and _startup_ui_language_choice.startswith("custom:"):
        pack = _language_packs.load_pack(_ADDON_DIR, profile, _startup_ui_language_choice[7:])
    _initialize_language(
        _startup_ui_language_choice, getattr(_anki_language, "current_lang", "en"),
        custom_pack=pack,
    )
    _retranslate_incremento_menu()


_pdf_search_lifecycle = None


def _close_pdf_search_lifecycle() -> None:
    global _pdf_search_lifecycle
    if _pdf_search_lifecycle is not None:
        _pdf_search_lifecycle.close()
        _pdf_search_lifecycle = None


def _pdf_notes_will_be_deleted(col, note_ids) -> None:
    if _pdf_search_lifecycle is not None:
        _pdf_search_lifecycle.notes_will_be_deleted(col, note_ids)


def _pdf_search_collection_changed(changes, handler=None) -> None:
    if _pdf_search_lifecycle is not None:
        _pdf_search_lifecycle.collection_changed(changes, handler)


def _on_profile_did_open() -> None:
    """Activate per-profile paths and run one-time migration on first load."""
    global _diagnostic_pending_final_interval, _diagnostic_recorder, _pdf_search_lifecycle
    _reset_reader_picker_state()
    _stop_postpone_runtime_timers()
    profile = _current_profile_name()
    cfg = _load_addon_config(mw.addonManager, __name__)
    _reset_topic_answer_runtime_state()
    _selection_search_mod.configure_search(cfg)
    _reset_custom_schedule_answer_runtime_state()
    _learning_leech_tracker.clear()
    _diagnostic_pending_final_interval = None
    # Reset Qt WebEngine profile singletons before migration so they are
    # recreated with the correct per-profile storage path on next use.
    _video_dock_mod.reset_for_profile_switch()
    _web_dock_mod.reset_for_profile_switch()
    _pdf_dock_mod.reset_for_profile_switch()
    _epub_dock_mod.reset_for_profile_switch()
    _close_pdf_search_lifecycle()
    _reset_writing_workspace()
    _paths.set_active_profile(profile)
    collection = mw.col
    _pdf_search_lifecycle = PdfSearchLifecycle(
        _ADDON_DIR, profile, collection, parent=mw, taskman=mw.taskman,
        valid=lambda: mw.col is collection and _active_profile() == profile,
    )
    _activate_profile_language(profile)
    preparation = _prepare_profile_storage(mw, _ADDON_DIR, profile)
    if mw.col is not collection or _current_profile_name() != profile:
        return
    _initialize_topic_postpone_runtime()
    _initialize_item_skip_runtime()
    if _diagnostic_recorder is not None:
        # A defensive profile-open without its matching close must not leave a
        # second recorder accepting events for the previous profile.
        _diagnostic_recorder.close(timeout=0.0)
    _diagnostic_recorder = _diagnostics_mod.DiagnosticRecorder(_ADDON_DIR, profile)
    environment = _diagnostic_environment_values()
    _record_diagnostic_event("profile_opened")
    if preparation is not None:
        _record_diagnostic_event("profile_storage_prepared", **preparation)
    _record_diagnostic_event("addon_started", **environment)
    compatibility = _anki_compat.compatibility_report(Reviewer, mw.col)
    _record_diagnostic_event(
        "anki_compatibility_checked",
        required_methods=compatibility.required_methods,
        missing_methods=compatibility.missing_methods,
        private_scheduler_available=compatibility.private_scheduler_available,
        custom_next_card_supported=compatibility.custom_next_card_supported,
    )
    try:
        if should_auto_create_topics_deck(profile, cfg):
            _create_topics_deck()
    except Exception:
        pass
    QTimer.singleShot(0, lambda: _workspace_layouts.start_profile()
        if mw.col is collection and _current_profile_name() == profile else None)


_anki_hooks.notes_will_be_deleted.append(_pdf_notes_will_be_deleted)
gui_hooks.operation_did_execute.append(_pdf_search_collection_changed)
gui_hooks.profile_will_close.append(_reset_reader_picker_state)
gui_hooks.profile_will_close.append(_close_pdf_search_lifecycle)
gui_hooks.profile_did_open.append(_on_profile_did_open)
gui_hooks.profile_will_close.append(_close_diagnostic_profile)
gui_hooks.profile_will_close.append(lambda: _activate_profile_language(None))


def _start_profile_reconciliation() -> None:
    """Recover interrupted imports without scanning the full collection."""
    from aqt.operations import QueryOp

    profile = _active_profile()
    if not _reconciliation_mod.pending_import_recovery_needed(
        _ADDON_DIR,
        profile,
    ):
        _record_diagnostic_event(
            "profile_reconciled",
            stale_rows=0,
            repaired_links=0,
            pending_recovered=0,
            pending_rolled_back=0,
        )
        return

    def reconcile(col):
        if profile != _active_profile():
            return {}
        return _reconciliation_mod.reconcile_pending_imports(
            _ADDON_DIR,
            profile,
            col,
        )

    def succeeded(result) -> None:
        if profile != _active_profile():
            return
        _record_diagnostic_event(
            "profile_reconciled",
            stale_rows=int((result or {}).get("stale_rows", 0)),
            repaired_links=int((result or {}).get("repaired_links", 0)),
            pending_recovered=int((result or {}).get("pending_recovered", 0)),
            pending_rolled_back=int((result or {}).get("pending_rolled_back", 0)),
        )

    def failed(exc: Exception) -> None:
        if profile == _active_profile():
            _record_diagnostic_event(
                "profile_reconciliation_failed",
                error_type=type(exc).__name__,
            )

    QueryOp(parent=mw, op=reconcile, success=succeeded).failure(failed).run_in_background()


gui_hooks.profile_did_open.append(_start_profile_reconciliation)


def _reset_answer_schedule_runtime_state() -> None:
    _reset_topic_answer_runtime_state()
    _reset_custom_schedule_answer_runtime_state()
    _learning_leech_tracker.clear()


gui_hooks.profile_will_close.append(_reset_answer_schedule_runtime_state)


_note_type_update_prompted_profiles: set[str] = set()


def _start_native_anki_sync() -> None:
    """Open Anki's own sync flow after Incremento's explanatory dialog closes."""
    try:
        _anki_compat.start_native_sync(mw)
    except Exception as exc:
        showInfo(_t("root_sync_start_failed", error=exc))


def _show_incremento_note_type_updates(*, manual: bool = False) -> None:
    profile = _active_profile()
    if not profile or mw.col is None:
        return
    if not manual and profile in _note_type_update_prompted_profiles:
        return

    try:
        pending = _detect_incremento_note_type_updates(mw.col)
    except Exception as exc:
        if manual:
            showInfo(_t("root_note_formats_inspect_failed", error=exc))
        return
    if not pending:
        if manual:
            showInfo(_t("root_note_formats_current"))
        return

    _note_type_update_prompted_profiles.add(profile)
    dialog = IncrementoNoteTypeUpdateDialog(pending, parent=mw)
    if not dialog.exec():
        return

    if dialog.selected_action == _NOTE_TYPE_ACTION_SYNC_FIRST:
        # A successful native sync will trigger sync_did_finish and show the
        # consent dialog again with a freshly inspected collection.
        _note_type_update_prompted_profiles.discard(profile)
        showInfo(_t("root_note_formats_sync_first"))
        QTimer.singleShot(0, _start_native_anki_sync)
        return

    if dialog.selected_action != _NOTE_TYPE_ACTION_APPLY:
        return

    # Re-detect after the modal dialog so only still-pending updates are saved.
    try:
        latest = _detect_incremento_note_type_updates(mw.col)
        originally_shown = {update.note_type for update in pending}
        approved = tuple(
            update for update in latest if update.note_type in originally_shown
        )
        applied = _apply_incremento_note_type_updates(mw.col, approved)
    except _NoteTypeApplyError as exc:
        _note_type_update_prompted_profiles.discard(profile)
        already_applied = ", ".join(exc.applied) or _t("root_note_formats_none_confirmed")
        showInfo(_t("root_note_formats_apply_partial", note_type=exc.note_type, applied=already_applied, error=exc.cause))
        return
    except Exception as exc:
        _note_type_update_prompted_profiles.discard(profile)
        showInfo(_t("root_note_formats_apply_failed", error=exc))
        return

    if not applied:
        showInfo(_t("root_note_formats_already_current"))
        return

    showInfo(_t("root_note_formats_applied"))
    QTimer.singleShot(0, _start_native_anki_sync)


def _schedule_incremento_note_type_update_check(*_args) -> None:
    QTimer.singleShot(0, lambda: _show_incremento_note_type_updates(manual=False))


def _schedule_note_type_update_after_profile_open(*_args) -> None:
    """Wait for Anki's automatic opening sync instead of racing it."""
    try:
        auto_sync_pending = bool(mw.can_auto_sync())
    except Exception:
        auto_sync_pending = False
    if not auto_sync_pending:
        _schedule_incremento_note_type_update_check()


def _stop_postpone_runtime_timers() -> None:
    # A previous profile's pollers must not synchronously open the new DB while
    # its upgrade is running in the preparation dialog's event loop.
    for timer in (_topic_postpone_timer, _item_skip_timer):
        if timer is not None:
            timer.stop()


def _initialize_topic_postpone_runtime() -> None:
    try:
        _release_expired_topic_postpones_now()
    except Exception:
        pass
    try:
        _schedule_topic_postpone_timer()
    except Exception:
        pass


def _initialize_item_skip_runtime() -> None:
    try:
        _release_expired_item_skips_now()
    except Exception:
        pass
    try:
        _schedule_item_skip_timer()
    except Exception:
        pass


gui_hooks.profile_will_close.append(_stop_postpone_runtime_timers)
_browser_bridge_mod.configure_browser_capture(dispatcher=dispatch_browser_capture, opener=open_browser_capture_note)


def _configure_companion_browser(config=None) -> None:
    from .frontend.file_shell import configure_companion_browser
    cfg = config if config is not None else _load_addon_config(mw.addonManager, __name__)
    selected = configured_companion_browser(cfg)
    configure_companion_browser(selected)
    _browser_bridge_mod.configure_companion_browser(selected)


gui_hooks.profile_did_open.append(_configure_companion_browser)
gui_hooks.profile_did_open.append(
    lambda: _browser_bridge_mod.start_browser_bridge(_ADDON_DIR)
)
gui_hooks.profile_will_close.append(_browser_bridge_mod.stop_browser_bridge)

_mcp_controller = McpController(
    mw, _ADDON_DIR,
    lambda: _load_addon_config(mw.addonManager, __name__),
    lambda config: _save_mcp_settings(config),
    actions=lambda: _describe_mcp_native_actions(),
    open_writing_cards=lambda: _writing_dock_mod.open_writing_card_ids(),
)
gui_hooks.profile_did_open.append(_mcp_controller.configure)
gui_hooks.profile_will_close.append(_mcp_controller.close_profile)


def _save_mcp_settings(config) -> None:
    """Persist through the canonical boundary and refresh existing UI adapters."""
    _save_addon_config(mw.addonManager,__name__,config)
    profile=_active_profile()
    _study_workspace_mod.apply_settings(config)
    color=_pdf_dock_mod.configured_reader_default_highlight_color(config,profile)
    _pdf_dock_mod.refresh_default_highlight_color(profile,color)
    _epub_dock_mod.refresh_default_highlight_color(profile,color)
    _pdf_dock_mod.apply_pdf_focus_preference(config)
    _epub_dock_mod.apply_epub_focus_preference(config)
    _configure_companion_browser(config)
    _selection_search_mod.configure_search(config)
    _apply_shortcuts_from_config()
    _add_card_dock_mod.refresh_add_card_dock_controls()
    _sync_reviewer_priority_badge()


def _describe_mcp_native_actions() -> list[dict]:
    from .frontend.mcp_actions import describe_actions
    return describe_actions(globals().get("_menu"), _shortcut_actions)


def _open_mcp_connections() -> None:
    show_mcp_connections(_mcp_controller, mw)


def _dispatch_prepared_pdf_import(normalized, success, failure, *, is_cancelled):
    from .frontend.pdf_import import start_prepared_pdf_import
    start_prepared_pdf_import(normalized, success, failure, is_cancelled=is_cancelled)


_browser_bridge_mod.register_pdf_import_dispatch(_dispatch_prepared_pdf_import)


def _close_profile_database() -> None:
    """Release the UI thread's handle without disrupting live workers."""
    close_current_connection(_ADDON_DIR, _active_profile())


gui_hooks.profile_will_close.append(_close_profile_database)


def _install_reviewer_selection_bridge(_card=None) -> None:
    reviewer = getattr(mw, "reviewer", None)
    web = getattr(reviewer, "web", None)
    if web is None:
        return
    try:
        web.eval(
            "(function() {"
            "  if (window._incrementoSelectionBridgeInstalled) { return; }"
            "  window._incrementoSelectionBridgeInstalled = true;"
            "  document.addEventListener('selectionchange', function() {"
            "    var sel = window.getSelection ? window.getSelection() : null;"
            "    var text = sel ? sel.toString().trim() : '';"
            "    if (!text) { return; }"
            "    window._incrementoLastSelection = text;"
            "    pycmd('incremento_selection_state:' + JSON.stringify({source: 'reviewer', hasText: true}));"
            "  });"
            "})();"
        )
    except Exception:
        pass


def _sync_reviewer_priority_badge(_card=None) -> None:
    reviewer = getattr(mw, "reviewer", None)
    web = getattr(reviewer, "web", None)
    if web is None:
        return

    priority = None
    a_factor = None
    browser_time_seconds = None
    custom_schedule_text = ""
    card = getattr(reviewer, "card", None)
    try:
        badge_config = _load_addon_config(mw.addonManager, __name__)
    except Exception:
        badge_config = {}
    is_topic = _is_topic_card(card, classifier=_resolve_topic_card_classifier(badge_config)) if card is not None else False
    if _is_incremento_card(
        _ADDON_DIR, _active_profile(), getattr(mw, 'col', None), card, config=badge_config,
    ) and should_show_reviewer_priority_badge(
        is_topic=is_topic,
        config=badge_config,
    ):
        try:
            priority = get_priority(_ADDON_DIR, _active_profile(), int(card.id))
        except Exception:
            priority = None
        try:
            if is_topic:
                from .backend.topic_scheduler import effective_topic_schedule_state

                a_factor, _, _ = effective_topic_schedule_state(
                    _ADDON_DIR, _active_profile(), card, config=badge_config,
                )
        except Exception:
            a_factor = None
        try:
            is_web_card = False
            try:
                note = mw.col.get_note(card.nid)
                model = mw.col.models.get(note.mid)
                is_web_card = bool(model is not None and model.get("name") == WEB_NOTE_TYPE)
            except Exception:
                is_web_card = False
            if is_web_card:
                browser_ref = get_web_progress(
                    _ADDON_DIR,
                    _active_profile(),
                    int(card.id),
                )
            else:
                browser_ref = get_card_browser_media_ref(
                    _ADDON_DIR,
                    _active_profile(),
                    int(card.id),
                )
            seconds = float(browser_ref.get("media_seconds") or 0.0)
            if seconds > 0:
                browser_time_seconds = seconds
        except Exception:
            browser_time_seconds = None
        try:
            rule = get_custom_schedule_rule(
                _ADDON_DIR,
                _active_profile(),
                int(card.id),
            )
            custom_schedule_text = _format_custom_schedule_rule(rule)
        except Exception:
            custom_schedule_text = ""

    try:
        web.eval(
            build_reviewer_priority_badge_js(
                priority,
                a_factor=a_factor,
                browser_time_seconds=browser_time_seconds,
                custom_schedule_text=custom_schedule_text,
                lower_is_more_important=configured_priority_lower_is_more_important(badge_config),
            )
        )
    except Exception:
        pass


gui_hooks.reviewer_did_show_question.append(_install_reviewer_selection_bridge)
gui_hooks.reviewer_did_show_answer.append(_install_reviewer_selection_bridge)
gui_hooks.reviewer_did_show_question.append(_sync_reviewer_priority_badge)
gui_hooks.reviewer_did_show_answer.append(_sync_reviewer_priority_badge)


def _restore_reviewer_focus_after_incremento_hooks(_card) -> None:
    schedule_reviewer_focus_restore(
        mw,
        timer=QTimer,
        application=QApplication.instance(),
    )


register_reviewer_focus_restore_hooks(
    gui_hooks,
    _restore_reviewer_focus_after_incremento_hooks,
)


def _complete_incremento_onboarding() -> None:
    config = _load_addon_config(mw.addonManager, __name__)
    updated = mark_onboarding_complete(config)
    _save_addon_config(mw.addonManager, __name__, updated)


def _show_incremento_onboarding(*, force: bool = False) -> None:
    global _onboarding_dialog
    config = _load_addon_config(mw.addonManager, __name__)
    if not force and not should_show_onboarding(config):
        return
    existing = _onboarding_dialog
    if existing is not None:
        try:
            if existing.isVisible():
                existing.raise_()
                existing.activateWindow()
                return
        except Exception:
            _onboarding_dialog = None

    dialog = create_onboarding_dialog(
        mw,
        on_complete=_complete_incremento_onboarding,
        actions={
            "add_pdf": addPdfFunction,
            "start_learning": learnFunction,
            "export_user_data": exportFunction,
        },
    )
    _onboarding_dialog = dialog

    def _clear_onboarding(*_args) -> None:
        global _onboarding_dialog
        if _onboarding_dialog is dialog:
            _onboarding_dialog = None

    try:
        dialog.finished.connect(_clear_onboarding)
    except Exception:
        pass
    dialog.show()
    dialog.raise_()
    dialog.activateWindow()


def _schedule_incremento_onboarding() -> None:
    def _show_when_ready(attempt: int = 0) -> None:
        try:
            modal = QApplication.activeModalWidget()
        except Exception:
            modal = None
        if modal is not None:
            if attempt < 8:
                QTimer.singleShot(500, lambda: _show_when_ready(attempt + 1))
            return
        _show_incremento_onboarding()

    QTimer.singleShot(2400, _show_when_ready)


def _check_deps_first_run() -> None:
    """On first run after install, show the dependency setup dialog if anything is missing."""
    from .backend.deps import status
    config = _load_addon_config(mw.addonManager, __name__)
    if config.get("deps_notified"):
        return
    s = status()
    if s["pymupdf"] and s["tesseract"] and s["ffmpeg"]:
        # Everything present — mark as notified and skip
        config["deps_notified"] = True
        _save_addon_config(mw.addonManager, __name__, config)
        return
    # Something is missing — show the setup dialog once
    config["deps_notified"] = True
    _save_addon_config(mw.addonManager, __name__, config)

    def _show():
        from .backend.deps import show_setup_dialog
        show_setup_dialog(mw)

    # Defer slightly so Anki finishes loading before the dialog appears
    from aqt.qt import QTimer
    QTimer.singleShot(1500, _show)


gui_hooks.main_window_did_init.append(_check_deps_first_run)
gui_hooks.main_window_did_init.append(_schedule_incremento_onboarding)


def _build_timer_toolbar() -> None:
    build_timer_toolbar(_timerToggleAction)


# ── Option+P quick-jump to PDF ────────────────────────────────────────────────


def _open_pdf_quick_jump() -> None:
    collection, generation = mw.col, _profile_generation
    if collection is None:
        return
    dlg = _PdfQuickJumpDialog(
        mw,
        addon_dir=_ADDON_DIR,
        last_opened_pdf_cid=_last_opened_pdf_cid,
        last_opened_writing_cid=_last_opened_writing_cid,
    )
    if not dlg.exec() or mw.col is not collection or _profile_generation != generation:
        return
    cid = dlg.selected_card_id
    if cid is None:
        return
    try:
        if dlg.selected_card_type == "EPUB":
            _open_epub_card(cid)
            if dlg.open_card_to_study:
                start_quick_open_review(cid)
        elif dlg.selected_card_type == "WRITING":
            _open_writing_card(cid, relpath=dlg.selected_relpath)
        else:
            _open_pdf_card(cid, preserve_history=dlg.preserve_history)
            if dlg.open_card_to_study:
                start_quick_open_review(cid)
    except Exception as e:
        showInfo(_t("root_document_open_failed", error=e))


def _open_pdf_workspace_window() -> None:
    _open_document_bookshelf(new_window=True)


def _open_workspace_cards(cards, *, profile, current, source=None, beside=False) -> None:
    anchor = source if source is not None else _workspace_layouts.document_tab_anchor()

    def place(dock):
        nonlocal anchor
        if not current():
            return False
        if source is None and anchor not in _workspace_layouts.visible_panes():
            anchor = _workspace_layouts.document_tab_anchor()
        if not _workspace_layouts.place_opened_pane(dock, anchor, beside=beside):
            return False
        if anchor is None:
            anchor = dock
        return True

    for kind, card_id in cards:
        if not current():
            break
        try:
            if kind == "PDF":
                _pdf_reference_workspace_mod.open_reference(
                    card_id, owner=source, new_window=True, is_current=current, on_opened=place,
                    zoom=get_zoom(_ADDON_DIR, profile, card_id),
                )
            elif kind == "EPUB":
                section, scroll, _ = get_epub_progress(_ADDON_DIR, profile, card_id)
                _epub_reference_workspace_mod.open_reference(
                    dict(card_id=card_id, section=section, offset=-1, scroll=scroll),
                    owner=source, is_current=current, on_opened=place,
                )
            elif kind == "WRITING" and _open_writing_card(card_id, keep_open=True):
                place(_writing_dock_mod._writing_dock)
        except Exception as exc:
            if current():
                showInfo(_t("root_document_open_failed", error=exc))


def _choose_workspace_tab_content(source) -> None:
    from aqt.operations import QueryOp
    from .frontend.pdf_quick_jump import load_workspace_tab_entries

    profile, collection, generation = _active_profile(), mw.col, _profile_generation
    if collection is None:
        return

    def profile_current():
        return (
            mw.col is collection and _profile_generation == generation
            and _active_profile() == profile
        )

    def current():
        return profile_current() and source in _workspace_layouts.visible_panes()

    def load(col):
        if col is collection and profile_current():
            return load_workspace_tab_entries(_ADDON_DIR, collection=col, profile=profile)
        return None

    def failed(exc):
        if current():
            showInfo(_t("root_document_open_failed", error=exc))

    def choose(entries):
        if entries is None or not current():
            return
        dlg = _PdfQuickJumpDialog(
            mw, addon_dir=_ADDON_DIR, last_opened_pdf_cid=_last_opened_pdf_cid,
            last_opened_writing_cid=_last_opened_writing_cid, workspace_entries=entries,
        )
        try:
            if not dlg.exec() or not current():
                return
            if dlg.open_in_bookshelf:
                _open_document_bookshelf(
                    tab_source=source,
                    tab_card_id=dlg.selected_card_id if dlg.selected_card_type != "WRITING" else None,
                )
            elif dlg.selected_card_id is not None:
                _open_workspace_cards([(dlg.selected_card_type, dlg.selected_card_id)], profile=profile,
                                      current=current, source=source, beside=dlg.open_beside)
        except Exception as exc:
            failed(exc)
        finally:
            mw.deferred_delete_and_garbage_collect(dlg)

    try:
        QueryOp(parent=mw, op=load, success=choose).failure(failed).run_in_background()
    except Exception as exc:
        failed(exc)


def _open_document_bookshelf(*, new_window: bool = False, tab_source=None, tab_card_id: int | None = None) -> None:
    from aqt.operations import QueryOp

    captured_profile = _active_profile()
    captured_collection, generation = mw.col, _profile_generation
    if captured_collection is None:
        return

    def current() -> bool:
        return (mw.col is captured_collection and _active_profile() == captured_profile
                and _profile_generation == generation)

    def load_entries(col):
        if col is not captured_collection or not current():
            return None
        return _load_bookshelf_snapshot(
            _ADDON_DIR,
            captured_profile,
            collection=col,
        )

    def show_bookshelf(snapshot) -> None:
        if snapshot is None or not current():
            return
        entries, attachment_counts, cached_covers = snapshot
        if new_window:
            entries = [entry for entry in entries if entry.kind == 'PDF']
        dlg = _DocumentBookshelfDialog(
            mw,
            addon_dir=_ADDON_DIR,
            last_opened_card_id=tab_card_id or _last_opened_document_cid,
            entries=list(entries or []),
            attachment_counts=dict(attachment_counts or {}),
            cached_covers=cached_covers,
            selection_only=new_window,
            tab_picker=tab_source is not None,
            import_pdf=addPdfFunction,
            import_epub=addEpubFunction,
        )
        try:
            choose_book(dlg)
        finally:
            mw.deferred_delete_and_garbage_collect(dlg)

    def choose_book(dlg) -> None:
        if new_window:
            dlg.setWindowTitle(_t('workspace_open_pdf_window'))
        accepted = dlg.exec()
        if not current():
            return
        if not new_window:
            _refresh_reading_queue_controls()
        if not accepted:
            return
        if dlg.reference_mode == "tabs":
            def tabs_current():
                return current() and (tab_source is None or tab_source in _workspace_layouts.visible_panes())

            if tabs_current():
                _open_workspace_cards(dlg.tab_cards, profile=captured_profile,
                                      current=tabs_current, source=tab_source)
            return
        card_id = dlg.selected_card_id
        if card_id is None:
            return
        try:
            if new_window or dlg.reference_mode == 'window':
                _pdf_reference_workspace_mod.open_reference(
                    card_id, new_window=True, owner=_pdf_dock_mod._pdf_dock)
                return
            if dlg.reference_mode in ("preview", "beside"):
                _pdf_reference_workspace_mod.open_reference(
                    card_id, beside=dlg.reference_mode == "beside", owner=_pdf_dock_mod._pdf_dock)
                return
            queued = dlg.reference_mode == "queue"
            # The main readers save each book's position as the queue rotates.
            reader_options = {"reading_queue": True} if queued else {}
            if dlg.selected_card_type == "EPUB":
                _open_epub_card(card_id, **reader_options)
            else:
                _open_pdf_card(card_id, preserve_history=dlg.preserve_history, **reader_options)
            if queued:
                dlg.advance_reading_queue(card_id)
            elif dlg.open_card_to_study:
                start_quick_open_review(card_id)
        except Exception as exc:
            showInfo(_t("root_document_open_failed", error=exc))

    def failed(exc: Exception) -> None:
        if current():
            showInfo(_t("root_bookshelf_load_failed", error=exc))

    try:
        (
            QueryOp(parent=mw, op=load_entries, success=show_bookshelf)
            .failure(failed)
            .run_in_background()
        )
    except Exception as exc:
        failed(exc)


def _open_writing_beside(*, arrange: bool = True) -> None:
    global _writing_workspace_picker
    from .frontend.writing_workspace import WritingPicker

    if _writing_workspace_picker is not None:
        _writing_workspace_picker.close()
        _writing_workspace_picker.deleteLater()

    _writing_workspace_picker = WritingPicker(mw,
        open_card=lambda cid: _open_writing_beside_card(cid, arrange=arrange), new_writing=addWritingFunction)
    _writing_workspace_picker.show()


def _open_writing_beside_card(card_id, *, arrange=True):
    try:
        opened = _open_writing_card(card_id, keep_open=True)
        if opened and arrange:
            _workspace_layouts.beside(_writing_dock_mod._writing_dock)
        return opened
    except Exception as exc:
        showInfo(_t("root_document_open_failed", error=exc))
        return False


def _open_writing_card(card_id: int, *, relpath: str = "", keep_open: bool = False) -> bool:
    global _last_opened_writing_cid
    card = mw.col.get_card(card_id)
    note = mw.col.get_note(card.nid)
    if (note.note_type() or {}).get("name") != WRITING_NOTE_TYPE:
        return False
    title = str(note["Title"] or "").strip()
    stored_relpath = str(relpath or note[WRITING_FILE_FIELD] or "").strip()
    if not stored_relpath:
        stored_relpath = build_writing_relpath(title=title or f"writing-{card.id}")
        try:
            note[WRITING_FILE_FIELD] = stored_relpath
            mw.col.update_note(note)
        except Exception:
            pass
    if _writing_dock_mod.show_writing_in_dock(card.id, title, stored_relpath, keep_open=keep_open) is False:
        return False
    _last_opened_writing_cid = int(card.id)
    return True


def _open_pdf_card(
    card_id: int,
    page: int | None = None,
    search_query: str = "",
    jump_excerpt: str = "",
    preserve_history: bool = False,
    *,
    reading_queue: bool = False,
) -> None:
    global _last_opened_document_cid, _last_opened_pdf_cid
    card = mw.col.get_card(card_id)
    note = mw.col.get_note(card.nid)
    filename = note["PDF_Filename"]
    open_page = page if page is not None else get_page(_ADDON_DIR, _active_profile(), card_id)
    zoom = get_zoom(_ADDON_DIR, _active_profile(), card_id)
    read_page = get_read_page(_ADDON_DIR, _active_profile(), card_id)
    _last_opened_pdf_cid = card_id
    _last_opened_document_cid = card_id
    if _workspace_layouts.tabbed and not reading_queue:
        _pdf_reference_workspace_mod.open_reference(card_id, open_page, new_window=True,
            owner=_pdf_dock_mod._pdf_dock, excerpt=jump_excerpt or search_query, zoom=zoom,
            scroll_ratio=get_scroll_ratio(_ADDON_DIR, _active_profile(), card_id) if page is None else 0)
        return
    _pdf_dock_mod.show_pdf_in_dock(
        card_id,
        filename,
        open_page,
        zoom,
        read_page=read_page,
        search_query=search_query,
        jump_excerpt=jump_excerpt,
        preserve_history=preserve_history,
        offer_due_review_prompt=not reading_queue,
    )
    if _workspace_layouts.tabbed:
        _workspace_layouts.add_as_tab(_pdf_dock_mod._pdf_dock)


def _open_epub_card(
    card_id: int,
    section_index: int | None = None,
    *,
    focus_offset: int = -1,
    search_query: str = "",
    reading_queue: bool = False,
) -> None:
    global _last_opened_document_cid
    card = mw.col.get_card(card_id)
    note = mw.col.get_note(card.nid)
    filename = note[EPUB_FILE_FIELD]
    current_section, current_ratio, _is_finished = get_epub_progress(_ADDON_DIR, _active_profile(), card_id)
    if _workspace_layouts.tabbed and not reading_queue:
        _epub_reference_workspace_mod.open_reference(dict(card_id=card_id,
            section=current_section if section_index is None else int(section_index),
            offset=focus_offset, scroll=current_ratio), owner=_epub_dock_mod._epub_dock,
            search_query=search_query)
        _last_opened_document_cid = card_id
        return
    _epub_dock_mod.show_epub_in_dock(
        card_id,
        filename,
        section_index=current_section if section_index is None else int(section_index),
        scroll_ratio=current_ratio,
        focus_offset=focus_offset,
        search_query=search_query,
        offer_due_review_prompt=not reading_queue,
    )
    _last_opened_document_cid = card_id
    if _workspace_layouts.tabbed:
        _workspace_layouts.add_as_tab(_epub_dock_mod._epub_dock)


_reading_queue_open_is_current = None


def _refresh_reading_queue_controls() -> None:
    _pdf_dock_mod.refresh_pdf_reading_queue()
    _epub_dock_mod.refresh_epub_reading_queue()


def _read_next_queued_book(card_id: int, *, is_current) -> None:
    from aqt.operations import QueryOp

    global _reading_queue_open_is_current
    if not is_current() or (_reading_queue_open_is_current and _reading_queue_open_is_current()):
        return
    profile, collection = _active_profile(), mw.col
    if not profile or collection is None:
        return
    try:
        config = _load_addon_config(mw.addonManager, __name__)
    except Exception as exc:
        showInfo(_t("root_document_open_failed", error=exc))
        return
    candidates = reading_queue_candidates(config, profile, card_id)
    if not candidates:
        _refresh_reading_queue_controls()
        return
    order = list(config[READING_QUEUES_KEY][profile])

    def current():
        return (profile == _active_profile() and mw.col is collection and is_current())

    def load(col):
        if col is collection:
            return first_readable_book(_ADDON_DIR, profile, col, candidates)
        return None

    def ready(book):
        global _reading_queue_open_is_current
        if _reading_queue_open_is_current is not current:
            return
        try:
            if not current():
                return
            latest = _load_addon_config(mw.addonManager, __name__)
            if latest[READING_QUEUES_KEY].get(profile) != order:
                _refresh_reading_queue_controls()
                tooltip(_t("reader_bookshelf_queue_changed"))
                return
            if book is None:
                tooltip(_t("reader_bookshelf_queue_unavailable"))
                return
            target_id, kind = book
            opener = _open_epub_card if kind == "EPUB" else _open_pdf_card
            opener(target_id, reading_queue=True)
            if profile == _active_profile() and mw.col is collection:
                latest = _load_addon_config(mw.addonManager, __name__)
                queues = latest[READING_QUEUES_KEY]
                rotated = rotate_reading_queue(order, card_id, target_id)
                if queues.get(profile) == order and rotated != order:
                    _save_addon_config(mw.addonManager, __name__, {
                        **latest, READING_QUEUES_KEY: {**queues, profile: rotated},
                    })
        except Exception as exc:
            showInfo(_t("root_document_open_failed", error=exc))
        finally:
            if _reading_queue_open_is_current is current:
                _reading_queue_open_is_current = None

    _reading_queue_open_is_current = current
    try:
        QueryOp(parent=mw, op=load, success=ready).failure(lambda _error: ready(None)).run_in_background()
    except Exception:
        ready(None)


_pdf_dock_mod.register_reading_queue_next_callback(_read_next_queued_book)
_epub_dock_mod.register_reading_queue_next_callback(_read_next_queued_book)


def _open_search_all(initial_query: str = "") -> None:
    dialog = _SearchAllDialog(
        mw,
        addon_dir=_ADDON_DIR,
        open_pdf_card=_open_pdf_card,
        open_epub_card=_open_epub_card,
        initial_query=initial_query,
    )
    try:
        dialog.exec()
    finally:
        mw.deferred_delete_and_garbage_collect(dialog)


def _open_current_document_search() -> bool:
    if _pdf_dock_mod.open_current_document_find():
        return True
    if _epub_dock_mod.open_current_document_find():
        return True
    return False


def _open_current_document_contents() -> bool:
    if _pdf_dock_mod.open_current_document_contents():
        return True
    return _epub_dock_mod.open_current_document_contents()


def _open_current_document_search_results() -> bool:
    profile, collection, generation = _active_profile(), mw.col, _profile_generation
    context = _pdf_dock_mod.current_pdf_search_context()
    if context is not None:
        kind = "pdf"
        current_card_id = _pdf_dock_mod.current_pdf_card_id
        search_hits = _pdf_dock_mod.current_card_pdf_search_hits
        open_hit = _pdf_dock_mod.open_current_pdf_search_hit
    else:
        context = _epub_dock_mod.current_epub_search_context()
        if context is None:
            return False
        kind = "epub"
        current_card_id = _epub_dock_mod.current_epub_card_id
        search_hits = _epub_dock_mod.current_card_epub_search_hits
        open_hit = _epub_dock_mod.open_current_epub_search_hit

    card_id = int(context.get("cardId") or 0)

    def current():
        return (generation == _profile_generation and collection is mw.col
                and profile == _active_profile() and card_id == current_card_id())

    dialog = _CurrentDocumentSearchDialog(
        mw,
        request_is_current=current,
        document_kind=kind,
        document_label=str(context.get("documentLabel") or kind.upper()),
        initial_query=str(context.get("query") or ""),
        search_hits_fn=lambda query, cancel=None: search_hits(card_id, query, profile=profile, cancel=cancel),
        open_hit_fn=lambda hit, index, query: open_hit(hit, index, query, hits=dialog._hits),
        open_search_all_fn=_open_search_all,
    )
    try:
        dialog.exec()
    finally:
        mw.deferred_delete_and_garbage_collect(dialog)
    return True


_pdf_dock_mod.register_current_document_search_results_callback(_open_current_document_search_results)
_epub_dock_mod.register_current_document_search_results_callback(_open_current_document_search_results)


def _current_reviewer_card_id() -> int | None:
    reviewer = getattr(mw, "reviewer", None)
    card = getattr(reviewer, "card", None) if reviewer else None
    if card is None:
        return None
    try:
        return int(card.id)
    except Exception:
        return None


def _current_reviewer_video_card():
    reviewer = getattr(mw, "reviewer", None)
    card = getattr(reviewer, "card", None) if reviewer else None
    if card is None:
        return None
    try:
        note = card.note()
        model = mw.col.models.get(note.mid)
    except Exception:
        return None
    if model is None or model.get("name") != VIDEO_NOTE_TYPE:
        return None
    return card


def _download_current_reviewer_video_locally() -> None:
    if _current_reviewer_video_card() is None:
        tooltip(_t("root_reviewer_no_video_card"))
        return
    _video_dock_mod.download_current_video_locally()


def _configure_current_reviewer_video_captions() -> None:
    if _current_reviewer_video_card() is None:
        tooltip(_t("root_reviewer_no_video_card"))
        return
    _video_dock_mod.configure_current_video_captions()


def _open_knowledge_tree(*, select_card_id: int | None = None) -> None:
    global _knowledge_tree_dialog

    if select_card_id is None:
        select_card_id = _current_reviewer_card_id()

    current_profile = _active_profile()
    if _knowledge_tree_dialog is not None:
        try:
            if getattr(_knowledge_tree_dialog, "_profile", None) == current_profile:
                _knowledge_tree_dialog.reload(
                    select_card_id=select_card_id,
                    focus_card_id=select_card_id,
                )
                _knowledge_tree_dialog.show()
                _knowledge_tree_dialog.raise_()
                _knowledge_tree_dialog.activateWindow()
                return
            _knowledge_tree_dialog.close()
        except RuntimeError:
            _knowledge_tree_dialog = None

    from .frontend.knowledge_tree_dialog import KnowledgeTreeDialog

    dlg = KnowledgeTreeDialog(
        _ADDON_DIR,
        profile=current_profile,
        select_card_id=select_card_id,
        focus_card_id=select_card_id,
        open_priority_for_card=_open_priority_dialog_for_card,
        open_branch_study=_study_knowledge_tree_branch,
        parent=mw,
    )

    def _on_closed(*_args) -> None:
        global _knowledge_tree_dialog
        _knowledge_tree_dialog = None

    qconnect(dlg.finished, _on_closed)
    _knowledge_tree_dialog = dlg
    dlg.show()
    dlg.raise_()
    dlg.activateWindow()


def _reveal_current_card_in_knowledge_tree() -> None:
    card_id = _current_reviewer_card_id()
    if card_id is None:
        tooltip(_t("root_reviewer_no_active_card"))
        return
    _open_knowledge_tree(select_card_id=card_id)


def _go_to_parent_in_knowledge_tree() -> None:
    from aqt.operations import QueryOp

    card_id = _current_reviewer_card_id()
    if card_id is None:
        tooltip(_t("root_reviewer_no_active_card"))
        return

    profile, collection = _active_profile(), mw.col

    def current():
        return (_active_profile() == profile and mw.col is collection
                and _current_reviewer_card_id() == card_id)

    def loaded(path):
        if not current():
            return
        if not path:
            tooltip(_t("root_reviewer_card_not_in_tree"))
        elif len(path) < 2:
            tooltip(_t("root_reviewer_card_at_tree_top"))
        else:
            _open_knowledge_tree(select_card_id=path[-2]['card_id'])

    def load(col):
        return _load_card_hierarchy(_ADDON_DIR, profile, col, card_id) if col is collection else []

    def failed(_error):
        if current():
            tooltip(_t('study_resource_unavailable'))

    QueryOp(parent=mw, op=load, success=loaded).failure(failed).run_in_background()


_branch_study_reads = None


def _study_knowledge_tree_branch(card_id: int) -> None:
    global _branch_study_reads
    from .backend.knowledge_tree import build_branch_study_scope
    from .frontend.background_reads import BackgroundReads
    profile, collection = _active_profile(), mw.col
    if (_branch_study_reads is None or _branch_study_reads.profile != profile
            or _branch_study_reads.collection is not collection):
        if _branch_study_reads is not None:
            _branch_study_reads.close()
        _branch_study_reads = BackgroundReads(mw, profile)
    def read(col, cancel):
        return build_branch_study_scope(_ADDON_DIR, profile, int(card_id), col=col, cancel=cancel)
    def done(scope):
        if not scope or not scope.get("card_ids"):
            tooltip(_t("root_reviewer_branch_empty"))
            return
        learnFunction(branch_scope=scope)
    _branch_study_reads.submit(read, done,
                              lambda error: showInfo(_t("root_branch_study_failed", error=error)))


def _trigger_pdf_viewer_action(action: str) -> None:
    _pdf_dock_mod.trigger_viewer_action(action)


_pdf_jump_shortcut = QShortcut(QKeySequence("Ctrl+Alt+P"), mw)
_pdf_jump_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(_pdf_jump_shortcut.activated, _open_pdf_quick_jump)
_register_shortcut_action("quick_open_pdf", _pdf_jump_shortcut)

_document_bookshelf_shortcut = QShortcut(QKeySequence("Alt+Shift+P"), mw)
_document_bookshelf_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(_document_bookshelf_shortcut.activated, _open_document_bookshelf)
_register_shortcut_action("document_bookshelf", _document_bookshelf_shortcut)

_configured_shortcut_filter = _ConfiguredShortcutFilter(QApplication.instance() or mw)
(QApplication.instance() or mw).installEventFilter(_configured_shortcut_filter)
_register_study_focus()
_reader_stats_timer = QTimer(mw)
qconnect(_reader_stats_timer.timeout, _review_time_mod.flush_reader_time)
_reader_stats_timer.start(15_000)


def showStatsFunction() -> None:
    _review_time_mod.flush_reader_time()
    flush_active_document_review_time()
    _review_time_mod.flush_resumed_session_document_time()
    base_time = get_session_times() or {"type": {}, "tags": {}}
    runtime_time = _review_time_mod.get_runtime_session_time() or {
        "type": {},
        "tags": {},
    }
    merged_time = {"type": {}, "tags": {}}
    for key in ("type", "tags"):
        for src in (base_time.get(key, {}), runtime_time.get(key, {})):
            for name, value in src.items():
                merged_time[key][name] = merged_time[key].get(name, 0.0) + float(value)

    cfg = load_scheduler_config()
    dlg = StatsDialog(
        addon_dir=os.path.dirname(__file__),
        session_counts=get_session_counts(),
        session_time=merged_time,
        day_end_time=cfg.day_end_time,
        parent=mw,
    )
    dlg.exec()


def importSuperMemoFunction() -> None:
    """Select, preflight, and import a native SuperMemo collection."""
    import tempfile
    from pathlib import Path

    from aqt.operations import CollectionOp
    from aqt.qt import QMessageBox

    from .backend.supermemo_format import (
        extract_supermemo_archive,
        locate_supermemo_collection,
        parse_supermemo_collection,
    )
    from .backend.supermemo_import import (
        import_supermemo_collection,
        is_supermemo_cloze_element,
    )

    source_path, _selected_filter = QFileDialog.getOpenFileName(
        mw,
        _t("imports_supermemo_select"),
        "",
        _t("imports_supermemo_file_filter"),
    )
    if not source_path:
        return

    source = Path(source_path)
    if source.suffix.casefold() not in {".zip", ".kno"}:
        showInfo(
            _t(
                "imports_supermemo_failed",
                error=_t("imports_supermemo_unsupported_file"),
            )
        )
        return

    profile = _active_profile()
    collection = mw.col
    mw.progress.start(label=_t("imports_supermemo_preparing"), immediate=True)

    def prepare():
        temporary = None
        try:
            if source.suffix.casefold() == ".zip":
                temporary = tempfile.TemporaryDirectory(prefix="incremento-supermemo-")
                kno_path, collection_dir = extract_supermemo_archive(
                    source,
                    Path(temporary.name),
                )
            else:
                kno_path, collection_dir = locate_supermemo_collection(source)
            parsed = parse_supermemo_collection(kno_path, collection_dir)
            return parsed, temporary
        except Exception:
            if temporary is not None:
                temporary.cleanup()
            raise

    def prepared_done(future) -> None:
        mw.progress.finish()
        try:
            parsed, temporary = future.result()
        except Exception as exc:
            showInfo(_t("imports_supermemo_failed", error=exc))
            return
        if collection is not mw.col or profile != _active_profile():
            if temporary is not None:
                temporary.cleanup()
            showInfo(_t("imports_supermemo_stale"))
            return

        importable = [
            element
            for element in parsed.elements
            if element.element_type in {0, 1, 4} and not element.deleted
        ]
        topics = sum(element.element_type in {0, 4} for element in importable)
        items = sum(element.element_type == 1 for element in importable)
        cloze = sum(is_supermemo_cloze_element(element) for element in importable)
        media = len({media.file_id for element in importable for media in element.media})
        skipped = len(parsed.elements) - len(importable)
        history = sum(len(element.history) for element in importable)
        summary = _t(
            "imports_supermemo_preflight_summary",
            collection=parsed.name,
            elements=len(importable),
            topics=topics,
            items=items,
            cloze=cloze,
            media=media,
            history=history,
            optimization=len(parsed.optimization_files),
            skipped=skipped,
        )
        summary += "\n\n" + _t("imports_supermemo_non_undoable")
        answer = QMessageBox.question(
            mw,
            _t("imports_supermemo_preflight_title"),
            summary,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            if temporary is not None:
                temporary.cleanup()
            return

        default_deck = _t("imports_supermemo_default_deck", collection=parsed.name)
        deck_name, accepted = QInputDialog.getText(
            mw,
            _t("imports_supermemo_deck_title"),
            _t("imports_supermemo_deck_prompt"),
            text=default_deck,
        )
        deck_name = str(deck_name or "").strip()
        if not accepted or not deck_name:
            if temporary is not None:
                temporary.cleanup()
            return

        def operation(col):
            if col is not collection or profile != _active_profile():
                raise RuntimeError(_t("imports_supermemo_stale"))
            return import_supermemo_collection(
                _ADDON_DIR,
                profile,
                col,
                parsed,
                deck_name=deck_name,
            )

        def success(result) -> None:
            if temporary is not None:
                temporary.cleanup()
            if profile != _active_profile():
                return
            mw.col.reset()
            showInfo(
                _t(
                    "imports_supermemo_complete",
                    created=result.created,
                    existing=result.skipped_existing,
                    history=result.history_rows,
                    cloze=result.cloze_cards,
                    media=result.media_files,
                    deck=deck_name,
                )
            )

        def failed(exc) -> None:
            if temporary is not None:
                temporary.cleanup()
            if profile == _active_profile():
                showInfo(_t("imports_supermemo_failed", error=exc))

        CollectionOp(mw, operation).success(success).failure(failed).run_in_background()

    mw.taskman.run_in_background(prepare, prepared_done, uses_collection=False)


def rebuildPdfCardContextsFunction() -> None:
    """Rebuild syncable PDF passage screenshots on every matching Anki note."""
    from anki.collection import OpChanges
    from aqt.operations import CollectionOp
    from aqt.utils import askUser

    cfg = _load_addon_config(mw.addonManager, __name__)
    context_rows = _pdf_dock_mod.configured_pdf_context_rows(cfg)
    if not askUser(
        _t("root_pdf_context_rebuild_confirm", rows=context_rows),
        parent=mw,
    ):
        return

    profile = _active_profile()
    collection = mw.col
    progress_state = (0, 0)

    def progress(completed: int, total: int) -> None:
        nonlocal progress_state
        progress_state = (int(completed), int(total))

    def progress_update(_backend_progress, update) -> None:
        completed, total = progress_state
        update.label = f"{_t('root_pdf_context_rebuild_progress')} {completed}/{total}"
        update.value = completed
        update.max = total

    def operation(col):
        if col is not collection or profile != _active_profile():
            raise RuntimeError(_t("root_pdf_context_rebuild_stale"))
        snapshot_cache: dict[tuple[int, int, str, str], str] = {}
        highlight_cache: dict[int, list] = {}

        def snapshot_loader(payload: dict, excerpt: str) -> str:
            if profile != _active_profile():
                raise RuntimeError(_t("root_pdf_context_rebuild_stale"))
            try:
                card_id = int(payload["card_id"])
                page = int(payload["page"])
                highlight_id = str(payload.get("highlight_id") or "").strip()
            except (KeyError, TypeError, ValueError, OverflowError):
                return ""
            key = (card_id, page, str(excerpt or ""), highlight_id)
            if key in snapshot_cache:
                return snapshot_cache[key]
            try:
                card = col.get_card(card_id)
                note = col.get_note(card.nid)
                filename = str(note["PDF_Filename"] or "").strip()
            except (KeyError, TypeError, ValueError, AttributeError):
                snapshot_cache[key] = ""
                return ""
            pdf_path = pdf_storage_abspath(filename, profile=profile)
            if not pdf_path:
                snapshot_cache[key] = ""
                return ""
            if card_id not in highlight_cache:
                try:
                    highlight_cache[card_id] = _load_pdf_highlights(
                        _ADDON_DIR,
                        profile,
                        card_id,
                    )
                except Exception:
                    highlight_cache[card_id] = []
            highlight_rects = None
            if highlight_id:
                for highlight in highlight_cache[card_id]:
                    if (
                        str(highlight.get("id") or "") == highlight_id
                        and int(highlight.get("page", 0) or 0) == page
                    ):
                        highlight_rects = highlight.get("rects")
                        break
            image = _pdf_context_snapshot_mod.render_pdf_context_snapshot(
                pdf_path,
                page_number=page,
                excerpt=excerpt,
                context_rows=context_rows,
                highlight_rects=highlight_rects,
            )
            stored = _pdf_context_snapshot_mod.add_snapshot_to_anki_media(col, image)
            snapshot_cache[key] = stored
            return stored

        def transform_field(field_html: str) -> tuple[str, int, int]:
            return _reader_links_mod.rebuild_pdf_reference_card_snapshots(
                field_html,
                snapshot_loader,
                preview_label=_t("root_pdf_context_source_preview"),
            )

        return _pdf_context_cards_mod.rebuild_all_pdf_context_cards(
            col,
            transform_field,
            undo_label=_t("root_pdf_context_rebuild_undo"),
            empty_changes_factory=OpChanges,
            progress=progress,
        )

    def success(result) -> None:
        if profile != _active_profile():
            return
        showInfo(
            _t(
                "root_pdf_context_rebuild_complete",
                scanned=result.scanned_notes,
                changed=result.changed_notes,
                updated=result.updated_contexts,
                skipped=result.skipped_contexts,
            )
        )

    def failure(exc: Exception) -> None:
        if profile == _active_profile():
            showInfo(_t("root_pdf_context_rebuild_failed", error=exc))

    (
        CollectionOp(mw, operation)
        .success(success)
        .failure(failure)
        .with_backend_progress(progress_update)
        .run_in_background()
    )


def _snapshot_cleanup_add_cards_is_open() -> bool:
    return any(
        widget.__class__.__name__ == "AddCards" and widget.isVisible()
        for widget in QApplication.allWidgets()
    )


def _snapshot_cleanup_draft_fields(profile: str) -> tuple[str, ...]:
    from .backend.extraction_drafts import (
        extraction_draft_path,
        load_extraction_draft,
    )
    path = extraction_draft_path(_ADDON_DIR, profile)
    if not path.exists() and not path.is_symlink():
        return ()
    draft = load_extraction_draft(_ADDON_DIR, profile)
    if draft is None:
        raise RuntimeError(_t("root_pdf_snapshot_cleanup_invalid_draft"))
    return tuple(str(field) for field in draft.get("fields", ()))


def addPdfFunction() -> None:
    from .frontend.pdf_dialog import AddPdfDialog

    deck_names = [d.name for d in mw.col.decks.all_names_and_ids()]
    dlg = AddPdfDialog(addon_dir=_ADDON_DIR, deck_names=deck_names, default_deck="Topics", parent=mw)
    if not dlg.exec():
        return

    created = dlg.created
    failed = dlg.failed
    deck = dlg.deck_name

    if not created and not failed:
        return

    def _fmt_size(path: str) -> str:
        try:
            b = os.path.getsize(path)
            return f"{b / 1_048_576:.1f} MB" if b >= 1_048_576 else f"{b // 1024} KB"
        except OSError:
            return "?"

    if created:
        lines = [_tn("root_import_pdf_added", len(created), deck=deck) + "\n"]
        for path, title in created:
            lines.append(f"• {title}")
            lines.append(f"  {os.path.basename(path)}  ·  {_fmt_size(path)}")
        if failed:
            lines.append("\n" + _t("root_batch_failed", count=len(failed)))
            for path, msg in failed[:10]:
                lines.append(f"• {os.path.basename(path)}: {msg}")
            if len(failed) > 10:
                lines.append("  " + _t("root_more_failures", count=len(failed) - 10))
        showInfo("\n".join(lines))
    else:
        failed_lines = "\n".join(
            f"• {os.path.basename(p)}: {msg}" for p, msg in failed[:10]
        )
        extra = "\n" + _t("root_more_failures", count=len(failed) - 10) if len(failed) > 10 else ""
        showInfo(_t("root_import_pdf_all_failed", count=len(failed), details=failed_lines, extra=extra))


def addEpubFunction() -> None:
    from .frontend.epub_dialog import AddEpubDialog

    deck_names = [d.name for d in mw.col.decks.all_names_and_ids()]
    dlg = AddEpubDialog(addon_dir=_ADDON_DIR, deck_names=deck_names, default_deck="Topics", parent=mw)
    if not dlg.exec():
        return

    created = dlg.created
    failed = dlg.failed
    deck = dlg.deck_name

    if not created and not failed:
        return

    if created:
        lines = [_tn("root_import_epub_added", len(created), deck=deck) + "\n"]
        for path, title in created:
            lines.append(f"• {title}")
            lines.append(f"  {os.path.basename(path)}")
        if failed:
            lines.append("\n" + _t("root_batch_failed", count=len(failed)))
            for path, msg in failed[:10]:
                lines.append(f"• {os.path.basename(path)}: {msg}")
            if len(failed) > 10:
                lines.append("  " + _t("root_more_failures", count=len(failed) - 10))
        showInfo("\n".join(lines))
    else:
        failed_lines = "\n".join(
            f"• {os.path.basename(p)}: {msg}" for p, msg in failed[:10]
        )
        extra = "\n" + _t("root_more_failures", count=len(failed) - 10) if len(failed) > 10 else ""
        showInfo(_t("root_import_epub_all_failed", count=len(failed), details=failed_lines, extra=extra))


def addMarkdownDocumentFunction() -> None:
    from .frontend.markdown_document_dialog import AddMarkdownDocumentDialog

    deck_names = [d.name for d in mw.col.decks.all_names_and_ids()]
    dlg = AddMarkdownDocumentDialog(_ADDON_DIR, deck_names, default_deck="Topics", parent=mw)
    if dlg.exec() and dlg.created:
        showInfo(_t("root_import_markdown_documents_added", count=len(dlg.created), deck=dlg.deck_name), textFormat="plain")


def importNotebookCitationsFunction() -> None:
    from .frontend.notebook_citation_import_dialog import NotebookCitationImportDialog

    dlg = NotebookCitationImportDialog(addon_dir=_ADDON_DIR, parent=mw)
    dlg.exec()


def exportFunction() -> None:
    import datetime
    from aqt.qt import QFileDialog, QMessageBox

    choice = QMessageBox(mw)
    choice.setWindowTitle(_t("root_backup_full_title"))
    choice.setText(_t("root_backup_choice_description"))
    export_button = choice.addButton(_t("root_backup_export_now"), QMessageBox.ButtonRole.AcceptRole)
    automatic_button = choice.addButton(
        _t("root_backup_automatic_button"), QMessageBox.ButtonRole.ActionRole
    )
    choice.addButton(QMessageBox.StandardButton.Cancel).setText(_t("common_cancel"))
    choice.exec()
    if choice.clickedButton() is automatic_button:
        configureAutomaticBackupsFunction()
        return
    if choice.clickedButton() is not export_button:
        return

    today = datetime.date.today().isoformat()
    profile = _active_profile()
    default_name = os.path.expanduser(
        f"~/incremento_{profile}_full_backup_{today}.zip"
    )
    path, _ = QFileDialog.getSaveFileName(
        mw, _t("root_backup_file_dialog_title"), default_name, _t("root_backup_file_filter")
    )
    if path:
        _start_full_backup(path if path.lower().endswith(".zip") else path + ".zip")


def restoreFullBackupFunction() -> None:
    """Restore a validated full ZIP into the currently open Anki profile."""
    from .frontend.full_restore import restore_full_backup

    profile = _active_profile()
    config = _load_addon_config(mw.addonManager, __name__)
    restore_full_backup(
        mw,
        addon_dir=_ADDON_DIR,
        profile_key=profile,
        profile_name=_current_profile_name(),
        current_config=config,
        save_config=lambda updated: _save_addon_config(
            mw.addonManager, __name__, updated
        ),
        backup_running=lambda: _full_backup_running,
        reset_close_gate=_reset_close_backup_gate,
    )


_auto_backup_timer: QTimer | None = None
_auto_backup_generation = 0
_full_backup_running = False
_backup_idle_callbacks: list = []
_close_backup_gate = None


def configureAutomaticBackupsFunction() -> None:
    from .frontend.automatic_backup_dialog import AutomaticBackupDialog

    profile = _active_profile()
    cfg = _load_addon_config(mw.addonManager, __name__)
    policies = cfg.get("automatic_backups", {})
    dlg = AutomaticBackupDialog(
        _current_profile_name(), _paths.get_user_files_dir(_ADDON_DIR, profile),
        policies.get(profile, {}), mw,
    )
    if not dlg.exec():
        return
    policies[profile] = dlg.policy
    cfg["automatic_backups"] = policies
    _save_addon_config(mw.addonManager, __name__, cfg)
    if dlg.policy["enabled"] and dlg.policy["interval_hours"]:
        _attempt_automatic_backup("interval", profile, _auto_backup_generation)


def _attempt_automatic_backup(trigger: str, profile: str, generation: int) -> None:
    if generation != _auto_backup_generation or _active_profile() != profile:
        return
    cfg = _load_addon_config(mw.addonManager, __name__)
    policy = _backup_schedule.normalize_policy(cfg.get("automatic_backups", {}).get(profile))
    if not _backup_schedule.is_due(policy, trigger, time.time()):
        return
    try:
        folder = _backup_schedule.validate_destination(
            policy["directory"], _paths.get_user_files_dir(_ADDON_DIR, profile)
        )
        path = _backup_schedule.next_backup_path(folder, profile, policy["versions"])
    except (OSError, ValueError) as exc:
        tooltip(_t("root_backup_folder_unavailable", error=exc))
        return
    _start_full_backup(str(path), automatic_policy=policy)


def _start_automatic_backups() -> None:
    global _auto_backup_timer, _auto_backup_generation
    _auto_backup_generation += 1
    generation = _auto_backup_generation
    profile = _active_profile()
    try:
        cfg = _load_addon_config(mw.addonManager, __name__)
        policy = _backup_schedule.normalize_policy(
            cfg.get("automatic_backups", {}).get(profile)
        )
        if policy["last_close_failed"]:
            tooltip(_t("root_backup_close_failed"))
    except Exception:
        pass
    if _auto_backup_timer is not None:
        _auto_backup_timer.stop()
    _auto_backup_timer = QTimer(mw)
    _auto_backup_timer.setInterval(15 * 60 * 1000)
    _auto_backup_timer.timeout.connect(
        lambda: _attempt_automatic_backup("interval", profile, generation)
    )
    _auto_backup_timer.start()
    QTimer.singleShot(
        12000, lambda: _attempt_automatic_backup("open", profile, generation)
    )


def _stop_automatic_backups() -> None:
    global _auto_backup_generation
    _auto_backup_generation += 1
    if _auto_backup_timer is not None:
        _auto_backup_timer.stop()


def _record_close_backup_result(profile: str, *, failed: bool) -> None:
    """Keep a non-sensitive failure marker visible after Anki restarts."""
    try:
        cfg = _load_addon_config(mw.addonManager, __name__)
        policies = cfg.get("automatic_backups", {})
        if profile not in policies:
            return
        policy = _backup_schedule.normalize_policy(policies[profile])
        policy["last_close_failed"] = bool(failed)
        policies[profile] = policy
        cfg["automatic_backups"] = policies
        _save_addon_config(mw.addonManager, __name__, cfg)
    except Exception:
        pass


def _prepare_profile_close(resume_close) -> None:
    """Keep the collection alive until any active and requested close export ends."""
    profile = _active_profile()
    if _full_backup_running:
        _backup_idle_callbacks.append(lambda: _prepare_profile_close(resume_close))
        return
    cfg = _load_addon_config(mw.addonManager, __name__)
    policy = _backup_schedule.normalize_policy(
        cfg.get("automatic_backups", {}).get(profile)
    )
    if not _backup_schedule.is_due(policy, "close", time.time()):
        resume_close()
        return
    try:
        folder = _backup_schedule.validate_destination(
            policy["directory"], _paths.get_user_files_dir(_ADDON_DIR, profile)
        )
        path = _backup_schedule.next_backup_path(folder, profile, policy["versions"])
    except (OSError, ValueError) as exc:
        tooltip(_t("root_backup_close_folder_unavailable", error=exc))
        _record_close_backup_result(profile, failed=True)
        resume_close()
        return
    if _start_full_backup(str(path), automatic_policy=policy, close_triggered=True):
        _backup_idle_callbacks.append(resume_close)
    else:
        _record_close_backup_result(profile, failed=True)
        resume_close()


def _install_close_backup_gate() -> None:
    global _close_backup_gate
    if _close_backup_gate is not None:
        return
    from .frontend.backup_close_gate import ProfileCloseBackupGate

    _close_backup_gate = ProfileCloseBackupGate(mw, _prepare_profile_close)
    _close_backup_gate.install()


def _reset_close_backup_gate() -> None:
    if _close_backup_gate is not None:
        _close_backup_gate.reset()


gui_hooks.profile_did_open.append(_start_automatic_backups)
gui_hooks.profile_did_open.append(_reset_close_backup_gate)
gui_hooks.profile_will_close.append(_stop_automatic_backups)
gui_hooks.main_window_did_init.append(_install_close_backup_gate)


def _start_full_backup(
    path: str, *, automatic_policy: dict | None = None, close_triggered: bool = False
) -> bool:
    import datetime
    import tempfile
    from pathlib import Path

    from anki import hooks
    from .backend.backup_media import FullBackupPackageExporter
    from .backend.db import get_connection, DB_NAME
    from .backend.export_bundle import snapshot_profile_database, snapshot_tree, walk_profile_tree, write_snapshot_summaries
    from .backend.restore_bundle import verify_profile_file_counts
    from .frontend.backup_progress import AutomaticBackupProgress, ManualBackupProgress
    from .backend.activity_log import (
        start_activity, update_activity, finish_activity, fail_activity,
    )

    global _full_backup_running
    if _full_backup_running:
        if automatic_policy is None:
            tooltip(_t("root_backup_already_running"))
        return False
    today = datetime.date.today().isoformat()
    profile = _active_profile()
    profile_display_name = _current_profile_name()
    user_files_dir = str(_paths.get_user_files_dir(_ADDON_DIR, profile))
    try:
        destination = _backup_schedule.validate_destination(
            os.path.dirname(os.path.abspath(path)), Path(user_files_dir)
        )
        path = str(destination / os.path.basename(path))
        if Path(path).is_symlink():
            raise ValueError("The backup ZIP cannot replace a symbolic link.")
        staging_directory = _backup_schedule.backup_staging_directory(
            destination,
            automatic=automatic_policy is not None,
        )
        archive_fd, archive_tmp_path = tempfile.mkstemp(
            prefix=".incremento-backup-", suffix=".zip", dir=str(staging_directory),
        )
    except (OSError, ValueError) as exc:
        if automatic_policy is None:
            showInfo(_t("root_backup_destination_unavailable", error=exc))
        else:
            tooltip(_t("root_backup_auto_destination_unavailable", error=exc))
        return False
    os.close(archive_fd)
    try:
        config = _load_addon_config(mw.addonManager, __name__)
    except Exception:
        os.remove(archive_tmp_path)
        raise
    collection = mw.col
    activity_id = start_activity(
        _t("root_backup_activity_title"), category=_t("root_backup_activity_category"), detail=_t("root_backup_activity_preparing"),
    )
    progress = AutomaticBackupProgress(mw) if automatic_policy is not None else ManualBackupProgress(mw)
    try:
        progress.start()
    except Exception as exc:
        fail_activity(activity_id, _t("root_backup_progress_failed", error=exc))
        os.remove(archive_tmp_path)
        return False
    _full_backup_running = True

    def _restore_instructions() -> str:
        return "\n".join(
            [
                "Incremento Current-Profile Backup Restore",
                "==============================",
                "",
                "This archive contains:",
                "1. anki/all_decks.apkg  -> Anki cards, scheduling, and referenced media",
                f"2. user_files/{profile}/ -> Incremento profile files and database",
                "3. config.json          -> Incremento add-on settings",
                "",
                "Recommended restore order:",
                "1. Install Anki.",
                "2. Install the Incremento add-on.",
                "3. Open the Anki profile you want to replace.",
                "4. Choose Incremento -> Restore Full Backup and select this ZIP.",
                "5. Review the pre-check and confirm replacement.",
                "6. Verify cards, media, PDFs, writing notes, highlights, and progress.",
                "7. Re-enable automatic collection/media sync only after checking the restored profile.",
                "",
                "Notes:",
                f"- This backup belongs to the Anki profile: {profile_display_name}",
                "- Both the APKG and Incremento runtime snapshot cover that profile only.",
                "- The runtime snapshot includes PDFs, EPUBs, videos, writing files, browser profiles, and the database.",
                "- A safety backup of the current Anki collection is made before replacement.",
                "- Automatic-backup folder settings for existing profiles are retained.",
                "- AnkiWeb is not checked; a later ordinary sync may merge remote changes or deletions.",
                "- If this restored collection should replace AnkiWeb, force a one-way Upload.",
                "  Download replaces the restored cards; media sync always merges separately.",
            ]
        )

    def _progress(label: str) -> None:
        update_activity(activity_id, detail=label)
        progress.update(label)

    try:
        # This touches Qt/WebEngine-owned dock state and must stay on the main
        # thread. The archive worker only receives already-flushed files.
        _video_dock_mod.flush_video_progress()
    except Exception:
        pass

    def _task():
        if _active_profile() != profile:
            raise RuntimeError("The active profile changed before backup started")
        # Initialize a new profile before opening the independent snapshot reader.
        get_connection(_ADDON_DIR, profile)

        # Keep the package and full profile copy on the ZIP's filesystem too;
        # the system temp folder may be on a nearly full internal drive.
        with tempfile.TemporaryDirectory(
            prefix="incremento_export_", dir=staging_directory,
        ) as tmp_dir:
            tmp_root = Path(tmp_dir)
            apkg_path = tmp_root / "all_decks.apkg"
            db_snapshot_path = tmp_root / DB_NAME
            stage_root = tmp_root / "bundle"
            user_files_stage = stage_root / "user_files"
            staged_stats = _paths.get_stats_path(str(stage_root), profile)
            profile_stage = staged_stats.parent
            profile_stage.mkdir(parents=True, exist_ok=True)

            _progress(_t("root_backup_activity_snapshotting"))
            database = snapshot_profile_database(_ADDON_DIR, profile, db_snapshot_path, staged_stats)

            _progress(_t("root_backup_activity_creating_package"))
            exporter = FullBackupPackageExporter(collection)
            exporter.includeSched = True
            exporter.includeMedia = True
            exporter.did = None
            exporter.cids = None

            def _exported_media_count(cnt: int) -> None:
                _progress(_t("root_backup_exported_media", count=cnt))

            hooks.media_files_did_export.append(_exported_media_count)
            try:
                exporter.exportInto(str(apkg_path))
            finally:
                hooks.media_files_did_export.remove(_exported_media_count)

            if _active_profile() != profile:
                raise RuntimeError("The active profile changed while backup was running")

            _progress(_t("root_backup_activity_snapshotting"))
            user_files_stats = snapshot_tree(
                user_files_dir,
                str(profile_stage),
                skip_relpaths={DB_NAME, f"{DB_NAME}-wal", f"{DB_NAME}-shm", staged_stats.name},
            )
            if staged_stats.is_file():
                user_files_stats["files_copied"] += 1
                user_files_stats["bytes_copied"] += staged_stats.stat().st_size
            if _active_profile() != profile:
                raise RuntimeError("The active profile changed while backup was running")

            _progress(_t("root_backup_activity_writing_zip"))
            with zipfile.ZipFile(archive_tmp_path, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.write(apkg_path, "anki/all_decks.apkg")
                zf.write(db_snapshot_path, f"user_files/{profile}/{DB_NAME}")

                for root, _, filenames in walk_profile_tree(user_files_stage):
                    for filename in filenames:
                        file_path = Path(root) / filename
                        arcname = file_path.relative_to(stage_root).as_posix()
                        zf.write(file_path, arcname)

                zf.writestr("config.json", json.dumps(config, ensure_ascii=False, indent=2))
                zf.writestr("restore.txt", _restore_instructions())
                counts = write_snapshot_summaries(zf, db_snapshot_path, str(stage_root), profile)

                manifest = {
                    "schema_version": 2,
                    "export_date": today,
                    "addon": "Incremento",
                    "scope": "current_profile",
                    "anki_version": getattr(mw.pm, "meta", {}).get(
                        "ankiVersion", "unknown"
                    ),
                    "profile": profile_display_name,
                    "profile_storage_key": profile,
                    "database": database,
                    "counts": {
                        "anki_cards_exported": int(getattr(exporter, "count", 0) or 0),
                        **counts,
                        "user_files_copied": int(user_files_stats["files_copied"]) + 1,
                        "user_files_skipped": int(user_files_stats["files_skipped"]),
                        "user_files_bytes": int(user_files_stats["bytes_copied"])
                        + int(db_snapshot_path.stat().st_size),
                    },
                    "files": {
                        "anki/all_decks.apkg": "All decks from the current Anki profile, including scheduling and media",
                        f"user_files/{profile}/": "Incremento runtime snapshot for the current profile (PDFs, EPUBs, videos, writing, browser profiles, database)",
                        "config.json": "Incremento add-on config",
                        "restore.txt": "Restore instructions for a fresh install",
                        "data/priorities.json": "Card priorities (human-readable copy)",
                        "data/pdf_progress.json": "PDF reading positions, zoom levels, and appearance choices",
                        "data/highlights.json": "PDF text highlights",
                        "data/stats.json": "Session, daily and lifetime statistics",
                    },
                }
                zf.writestr(
                    "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2)
                )

            _progress(_t("admin_full_restore_checking_backup"))
            with zipfile.ZipFile(archive_tmp_path, "r") as check_zip:
                verify_profile_file_counts(
                    manifest["counts"], (entry for entry in check_zip.infolist()
                                         if entry.filename.startswith(f"user_files/{profile}/") and not entry.is_dir()),
                )
                corrupt_member = check_zip.testzip()
            if corrupt_member:
                raise RuntimeError("Backup ZIP validation failed")
            if _active_profile() != profile:
                raise RuntimeError("The active profile changed while backup was running")
            os.replace(archive_tmp_path, path)

            retention_error = None
            if automatic_policy is not None:
                try:
                    _backup_schedule.prune_backups(
                        Path(path).parent, profile, automatic_policy["versions"],
                        protected=Path(path),
                    )
                except OSError as exc:
                    retention_error = str(exc)

            return {
                "anki_cards_exported": int(getattr(exporter, "count", 0) or 0),
                "priority_count": counts["priorities"],
                "user_files_copied": int(user_files_stats["files_copied"]) + 1,
                "user_files_skipped": int(user_files_stats["files_skipped"]),
                "retention_error": retention_error,
            }

    def _on_done(fut) -> None:
        global _full_backup_running
        _full_backup_running = False
        if profile != _active_profile():
            try:
                os.remove(archive_tmp_path)
            except OSError:
                pass
            fail_activity(activity_id, _t("root_backup_profile_changed"))
            if close_triggered:
                _record_close_backup_result(profile, failed=True)
            return
        try:
            result = fut.result()
        except Exception as e:
            try:
                os.remove(archive_tmp_path)
            except OSError:
                pass
            message = _t("root_backup_failed_auto" if automatic_policy else "root_backup_failed_manual", error=e)
            fail_activity(activity_id, message)
            if close_triggered:
                _record_close_backup_result(profile, failed=True)
            tooltip(message)
            return

        finish_activity(activity_id, detail=_t("root_backup_saved_to", path=path))

        if automatic_policy is not None:
            try:
                cfg = _load_addon_config(mw.addonManager, __name__)
                policies = cfg.get("automatic_backups", {})
                current = _backup_schedule.normalize_policy(policies.get(profile))
                if current["enabled"] and current["directory"] == automatic_policy["directory"]:
                    current["last_success"] = time.time()
                    if close_triggered:
                        current["last_close_failed"] = False
                    policies[profile] = current
                    cfg["automatic_backups"] = policies
                    _save_addon_config(mw.addonManager, __name__, cfg)
            except Exception:
                tooltip(_t("root_backup_schedule_timestamp_failed"))
            if result["retention_error"]:
                tooltip(_t("root_backup_retention_failed", error=result['retention_error']))
            else:
                tooltip(_t("root_backup_automatic_saved"))
            return

        tooltip(_t("root_backup_saved"))

    def _on_done_and_resume(fut) -> None:
        global _backup_idle_callbacks
        try:
            _on_done(fut)
        finally:
            try:
                progress.finish()
            finally:
                callbacks = _backup_idle_callbacks
                _backup_idle_callbacks = []
                for callback in callbacks:
                    QTimer.singleShot(0, callback)

    try:
        mw.taskman.run_in_background(_task, _on_done_and_resume)
    except Exception as exc:
        _full_backup_running = False
        fail_activity(activity_id, _t("root_backup_start_failed", error=exc))
        progress.finish()
        try:
            os.remove(archive_tmp_path)
        except OSError:
            pass
        return False
    return True


def exportSupportBundleFunction() -> None:
    """Export redacted settings and recent typed diagnostics for bug reports."""
    import datetime
    from aqt.qt import QFileDialog

    global _diagnostic_recorder

    today = datetime.date.today().isoformat()
    default_name = os.path.expanduser(f"~/incremento_support_bundle_{today}.zip")
    path, _ = QFileDialog.getSaveFileName(
        mw,
        _t("root_support_export_title"),
        default_name,
        _t("root_backup_file_filter"),
    )
    if not path:
        return
    if not path.casefold().endswith(".zip"):
        path += ".zip"

    profile = _active_profile()
    if _diagnostic_recorder is None:
        _diagnostic_recorder = _diagnostics_mod.DiagnosticRecorder(
            _ADDON_DIR,
            profile,
        )
    recorder = _diagnostic_recorder
    _record_diagnostic_event("support_bundle_requested")

    current_config = copy.deepcopy(_load_addon_config(mw.addonManager, __name__))
    try:
        with open(os.path.join(_ADDON_DIR, "config.json"), "r", encoding="utf-8") as handle:
            default_config = json.load(handle)
    except Exception:
        default_config = {}
    environment = _diagnostic_environment_values()
    runtime_state = {
        "ui_state": str(getattr(mw, "state", "unknown") or "unknown"),
        "ui_interaction": _diagnostic_ui_health_fields(),
        "incremento_session": diagnostic_session_snapshot(),
    }

    mw.progress.start(label=_t("root_support_progress"), immediate=True)

    def _task():
        return _diagnostics_mod.build_support_bundle(
            path,
            addon_dir=_ADDON_DIR,
            profile=profile,
            recorder=recorder,
            config=current_config,
            default_config=default_config,
            environment=environment,
            runtime_state=runtime_state,
        )

    def _on_done(future) -> None:
        mw.progress.finish()
        try:
            result = future.result()
        except Exception as exc:
            _record_diagnostic_event(
                "support_bundle_failed",
                error_type=_diagnostics_mod.safe_exception_type(exc),
            )
            showInfo(_t("root_support_create_failed", error=exc))
            return

        _record_diagnostic_event(
            "support_bundle_created",
            event_count=result.get("event_count", 0),
            bundle_bytes=result.get("bundle_bytes", 0),
        )
        showInfo(_t("root_support_created", count=result.get('event_count', 0), path=path))

    # The bundle reads its own SQLite connection and fixed shipped files. It
    # must not wait behind a stalled CollectionOp, which is often the problem
    # the user is trying to capture.
    mw.taskman.run_in_background(_task, _on_done, uses_collection=False)


def _extract_card() -> None:
    """Option+X: open an empty extract, retaining selection for explicit transfer."""
    reviewer = getattr(mw, "reviewer", None)
    card = getattr(reviewer, "card", None) if reviewer else None
    if card is None:
        return
    mw.reviewer.web.page().runJavaScript(
        "window.getSelection()?.toString() || ''",
        lambda text: _on_extract_selection(text.strip(), card),
    )


def _on_extract_selection(selected_text: str, parent_card) -> None:
    parent_note = parent_card.note()
    initial_field_values = _initial_extract_field_values(parent_note, selected_text)

    parent_label = (
        parent_note.fields[0][:60].strip()
        if parent_note.fields
        else f"Card {parent_card.id}"
    )
    parent_source = derive_note_source_metadata(parent_note)
    metadata = build_incremento_metadata(
        source_type="Extract",
        source_title=parent_source.get("source_title") or parent_label,
        source_link=parent_source.get("source_link") or "",
        source_author=parent_source.get("source_author") or "",
        parent=parent_label,
        parent_card_id=getattr(parent_card, "id", None),
    )
    parent_in_tree = get_knowledge_tree_node(
        _ADDON_DIR,
        _active_profile(),
        int(getattr(parent_card, "id", 0) or 0),
    ) is not None
    tree_link_state = _knowledge_tree_link_state(parent_in_tree)
    _add_card_dock_mod.prepare_reviewer_extract(
        selected_text=selected_text,
        note_type_name="",
        deck_name="",
        field_values=initial_field_values,
        metadata=metadata,
        parent_card_id=int(getattr(parent_card, "id", 0) or 0),
        priority=_add_card_dock_mod.source_card_priority_for_card(
            getattr(parent_card, "id", None)
        ),
        mark_topic=_add_card_dock_mod.configured_extract_mark_topic(),
        knowledge_tree_link_enabled=bool(tree_link_state.get("enabled")),
        link_to_knowledge_tree=bool(tree_link_state.get("checked")),
        knowledge_tree_tooltip=str(tree_link_state.get("tooltip") or ""),
    )


def _open_priority_dialog_for_card(card) -> bool:
    """Open the priority assignment dialog for a specific card."""
    from .backend.topic_scheduler import effective_topic_schedule_state, is_topic_card

    if card is None:
        return False

    profile = _active_profile()
    collection = mw.col
    generation = _profile_generation
    current = get_priority(_ADDON_DIR, profile, card.id)
    note = card.note()
    label_text = note.fields[0][:80].strip() if note.fields else ""

    a_factor = None
    interval = None
    if is_topic_card(card):
        a_factor, _, interval = effective_topic_schedule_state(_ADDON_DIR, profile, card)

    dlg = PriorityDialog(
        current_priority=current,
        card_label=label_text,
        current_a_factor=a_factor,
        current_interval=interval,
        lower_is_more_important=configured_priority_lower_is_more_important(),
        parent=mw,
    )
    if dlg.exec():
        if profile != _active_profile() or mw.col is not collection or generation != _profile_generation:
            return False
        edited_factor = dlg.a_factor if dlg.a_factor != a_factor else None
        try:
            set_priority(_ADDON_DIR, profile, card.id, dlg.priority, a_factor=edited_factor,
                         default_interval=getattr(card, "ivl", 1))
        except Exception:
            showInfo(_t("backend_activity_failed"))
            return False
        msg = _t("root_reviewer_priority_set", priority=f"{dlg.priority:.0f}")
        if edited_factor is not None:
            msg += _t("root_reviewer_a_factor_set", value=f"{edited_factor:.3f}")
        reviewer = getattr(mw, "reviewer", None)
        current_card = getattr(reviewer, "card", None) if reviewer else None
        if current_card is not None and getattr(current_card, "id", None) == getattr(card, "id", None):
            _sync_reviewer_priority_badge()
        tooltip(msg)
        return True
    return False


_browser_priority_toolbar_mod.register_open_priority_dialog_callback(_open_priority_dialog_for_card)


def _open_priority_dialog() -> None:
    """Open the priority assignment dialog for the currently reviewed card."""
    reviewer = getattr(mw, "reviewer", None)
    card = getattr(reviewer, "card", None) if reviewer else None
    if card is None:
        showInfo(_t("root_reviewer_no_review_card"))
        return
    _open_priority_dialog_for_card(card)


def _open_reviewer_tag_dialog() -> None:
    from aqt.operations import CollectionOp

    collection = mw.col
    profile = _active_profile()
    generation = _profile_generation

    def is_current(col):
        return col is collection and _profile_generation == generation and _active_profile() == profile

    reviewer = getattr(mw, "reviewer", None)
    card = getattr(reviewer, "card", None) if reviewer else None
    if card is None:
        showInfo(_t("root_reviewer_no_review_card"))
        return
    try:
        note = card.note()
    except Exception:
        note = None
    if note is None:
        showInfo(_t("root_reviewer_note_load_failed"))
        return

    try:
        all_tags = sorted(collection.tags.all(), key=lambda value: (str(value).lower(), str(value)))
    except Exception:
        all_tags = []
    current_tags = normalize_tag_list(getattr(note, "tags", []) or [])
    recent_tags = get_recent_reviewer_tags(_ADDON_DIR, profile, limit=10)
    note_id = int(card.nid)
    dlg = ReviewerTagDialog(
        current_tags=current_tags,
        recent_tags=recent_tags,
        all_tags=all_tags,
        parent=mw,
    )
    try:
        if not dlg.exec() or not is_current(mw.col):
            return
        selected_tags = normalize_tag_list(dlg.selected_tags())
    finally:
        mw.deferred_delete_and_garbage_collect(dlg)
    if not selected_tags:
        return
    added_tags = []

    def append_tags(col):
        if not is_current(col):
            raise RuntimeError("Reviewer collection changed.")
        _, added = append_missing_tags(col.get_note(note_id).tags, selected_tags)
        added_tags.extend(added)
        return col.tags.bulk_add([note_id], " ".join(selected_tags))

    def saved(result):
        if not is_current(mw.col):
            return
        if not result.count or not added_tags:
            tooltip(_t("root_reviewer_tags_present"))
            return
        touch_recent_reviewer_tags(_ADDON_DIR, profile, added_tags, limit=10)
        summary = ", ".join(added_tags[:4])
        if len(added_tags) > 4:
            summary += ", ..."
        tooltip(_t("root_reviewer_tags_added", tags=summary))

    def failed(_error):
        if is_current(mw.col):
            showInfo(_t("backend_activity_failed"))

    CollectionOp(parent=mw, op=append_tags).success(saved).failure(failed).run_in_background()


_priority_shortcut = QShortcut(QKeySequence("Alt+P"), mw)
_priority_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(_priority_shortcut.activated, _open_priority_dialog)
_register_shortcut_action("set_priority", _priority_shortcut)

_extract_shortcut = QShortcut(QKeySequence("Alt+X"), mw)
_extract_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(_extract_shortcut.activated, _extract_card)
_register_shortcut_action("extract_card", _extract_shortcut)

_reviewer_buttons_shortcut = QShortcut(QKeySequence(), mw)
_reviewer_buttons_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(_reviewer_buttons_shortcut.activated, _toggle_reviewer_button_group)
_register_shortcut_action("toggle_reviewer_buttons", _reviewer_buttons_shortcut)

_reviewer_tag_shortcut = QShortcut(QKeySequence("Alt+T"), mw)
_reviewer_tag_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(_reviewer_tag_shortcut.activated, _open_reviewer_tag_dialog)
_register_shortcut_action("append_tags_reviewer", _reviewer_tag_shortcut)

_pdf_prev_page_shortcut = QShortcut(QKeySequence("Ctrl+Alt+Left"), mw)
_pdf_prev_page_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(
    _pdf_prev_page_shortcut.activated,
    lambda: _trigger_pdf_viewer_action("prev_page"),
)
_register_shortcut_action("pdf_prev_page", _pdf_prev_page_shortcut)

_pdf_next_page_shortcut = QShortcut(QKeySequence("Ctrl+Alt+Right"), mw)
_pdf_next_page_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(
    _pdf_next_page_shortcut.activated,
    lambda: _trigger_pdf_viewer_action("next_page"),
)
_register_shortcut_action("pdf_next_page", _pdf_next_page_shortcut)

_pdf_zoom_out_shortcut = QShortcut(QKeySequence("Ctrl+Alt+-"), mw)
_pdf_zoom_out_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(
    _pdf_zoom_out_shortcut.activated,
    lambda: _trigger_pdf_viewer_action("zoom_out"),
)
_register_shortcut_action("pdf_zoom_out", _pdf_zoom_out_shortcut)

_pdf_zoom_in_shortcut = QShortcut(QKeySequence("Ctrl+Alt+="), mw)
_pdf_zoom_in_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(
    _pdf_zoom_in_shortcut.activated,
    lambda: _trigger_pdf_viewer_action("zoom_in"),
)
_register_shortcut_action("pdf_zoom_in", _pdf_zoom_in_shortcut)

_pdf_mark_read_shortcut = QShortcut(QKeySequence("Ctrl+Alt+M"), mw)
_pdf_mark_read_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
qconnect(
    _pdf_mark_read_shortcut.activated,
    lambda: _trigger_pdf_viewer_action("mark_read"),
)
_register_shortcut_action("pdf_mark_read", _pdf_mark_read_shortcut)


def addAudioFunction() -> None:
    """Incremento -> Add Content -> Add Audio"""
    source_path, _selected_filter = QFileDialog.getOpenFileName(
        mw,
        _t("root_audio_choose_title"),
        "",
        _t("root_audio_file_filter"),
    )
    if not source_path:
        return

    title = os.path.splitext(os.path.basename(source_path))[0] or _t(
        "root_audio_untitled"
    )
    profile = _active_profile()
    collection = mw.col

    from aqt.operations import CollectionOp

    def operation(col):
        if col is not collection or _active_profile() != profile:
            raise RuntimeError(_t("root_audio_profile_changed"))
        return add_audio_card(
            _ADDON_DIR,
            profile,
            col,
            source_path=source_path,
            title=title,
            deck_name="Topics",
            tags=["topic"],
        )

    def success(_card_id) -> None:
        if _active_profile() == profile:
            tooltip(_t("root_audio_added", title=title))

    def failure(exc: Exception) -> None:
        if _active_profile() == profile:
            showInfo(_t("root_audio_add_failed", error=exc))

    (
        CollectionOp(mw, operation)
        .success(success)
        .failure(failure)
        .run_in_background()
    )


def addVideoFunction() -> None:
    """Incremento -> Add Content -> Add Video"""
    deck_names = [d.name for d in mw.col.decks.all_names_and_ids()]
    from .frontend.add_video_dialog import AddVideoDialog

    dlg = AddVideoDialog(deck_names, default_deck="Topics", addon_dir=_ADDON_DIR, parent=mw)
    if not dlg.exec():
        return
    source_mode = dlg.source_mode
    deck_name = dlg.deck_name
    tags = dlg.tags
    active_profile = _active_profile()

    if source_mode in ("youtube", "vimeo"):
        url = resolve_video_url_for_embed(dlg.video_url)
        if not url:
            showInfo(_t("root_video_enter_url"))
            return
        if not is_supported_video_url(url):
            showInfo(_t("root_video_invalid_url"))
            return
        title = dlg.title or url
        max_height = dlg.download_max_height
        original_quality = dlg.download_original_quality
    else:
        url = ""
        local_path = dlg.local_video_path
        if not local_path:
            showInfo(_t("root_video_choose_file"))
            return
        if not os.path.isfile(local_path):
            showInfo(_t("root_video_file_missing"))
            return
        title = dlg.title or os.path.splitext(os.path.basename(local_path))[0]
        max_height = None
        original_quality = False
        local_encode_mode = dlg.local_encode_mode

    import_operation: ImportOperation | None = None

    def _add_card(local_relpath: str = "", youtube_url: str = url) -> bool:
        try:
            metadata = None
            if import_operation is not None:
                metadata = build_incremento_metadata(
                    source_type="Video",
                    source_title=title,
                    source_link=local_relpath or youtube_url,
                    content_id=import_operation.content_id,
                )
            card_id = add_video_card(
                mw.col,
                youtube_url,
                title,
                deck_name=deck_name,
                tags=tags,
                local_video_file=local_relpath,
                metadata=metadata,
            )
            if import_operation is not None:
                note_id = int(mw.col.get_card(int(card_id)).nid)
                import_operation.bind_anki(card_id=int(card_id), note_id=note_id)
                import_operation.commit(storage_key=local_relpath)
            mw.col.reset()
            if local_relpath:
                tooltip(_t("root_video_added_local", title=title, deck=deck_name))
            else:
                tooltip(_t("root_video_added", title=title, deck=deck_name))
            return True
        except Exception as e:
            if import_operation is not None:
                import_operation.rollback(error_code=type(e).__name__)
            showInfo(_t("root_video_add_failed", error=e))
            return False

    if source_mode == "local":
        import_operation = ImportOperation(
            _ADDON_DIR, active_profile, "video"
        )
        try:
            label = (
                _t("root_video_importing_local")
                if local_encode_mode == "original"
                else _t("root_video_importing_encoding")
            )
            mw.progress.start(
                label=label,
                immediate=True,
                value=0,
                max=100,
            )
        except TypeError:
            mw.progress.start(label=label, immediate=True)

        def _progress_main(percent: int, label: str) -> None:
            try:
                mw.progress.update(label=label, value=int(percent), max=100)
            except TypeError:
                mw.progress.update(label=label)

        def _progress_cb(percent: int, label: str) -> None:
            mw.taskman.run_on_main(
                lambda p=percent, label_text=label: _progress_main(p, label_text)
            )

        def _task():
            return import_local_video_file(
                _ADDON_DIR,
                active_profile,
                local_path,
                encode_mode=local_encode_mode,
                progress_cb=_progress_cb,
                created_relpath_cb=import_operation.track_created_relpath,
            )

        def _on_done(fut) -> None:
            mw.progress.finish()
            try:
                local_relpath = fut.result()
            except Exception as e:
                import_operation.rollback(error_code=type(e).__name__)
                showInfo(_t("root_video_local_import_failed", error=e))
                return
            if _active_profile() != active_profile:
                import_operation.rollback(error_code="profile_changed")
                showInfo(_t("root_video_profile_changed"))
                return
            _add_card(local_relpath=local_relpath, youtube_url="")

        mw.taskman.run_in_background(_task, _on_done, uses_collection=False)
        return

    if not dlg.download_locally:
        _add_card()
        return

    import_operation = ImportOperation(
        _ADDON_DIR, active_profile, "video"
    )

    try:
        label = (
            _t("root_video_downloading_original")
            if original_quality
            else _t("root_video_downloading_compressing")
        )
        mw.progress.start(
            label=label,
            immediate=True,
            value=0,
            max=100,
        )
    except TypeError:
        mw.progress.start(label=label, immediate=True)

    def _progress_main(percent: int, label: str) -> None:
        try:
            mw.progress.update(label=label, value=int(percent), max=100)
        except TypeError:
            mw.progress.update(label=label)

    def _progress_cb(percent: int, label: str) -> None:
        mw.taskman.run_on_main(
            lambda p=percent, label_text=label: _progress_main(p, label_text)
        )

    def _task():
        return download_and_compress_video(
            _ADDON_DIR,
            active_profile,
            url,
            overwrite=(max_height is not None) or original_quality,
            progress_cb=_progress_cb,
            max_height=max_height,
            original_quality=original_quality,
            created_relpath_cb=import_operation.track_created_relpath,
        )

    def _on_done(fut) -> None:
        mw.progress.finish()
        try:
            local_relpath = fut.result()
        except Exception as e:
            import_operation.rollback(error_code=type(e).__name__)
            showInfo(_t("root_video_download_failed", error=e))
            return
        if _active_profile() != active_profile:
            import_operation.rollback(error_code="profile_changed")
            showInfo(_t("root_video_profile_changed"))
            return
        _add_card(local_relpath=local_relpath)

    mw.taskman.run_in_background(_task, _on_done, uses_collection=False)


def addWritingFunction() -> int | None:
    """Incremento -> Add Content -> Add Markdown Writing"""
    from .frontend.add_writing_dialog import AddWritingDialog

    deck_names = [d.name for d in mw.col.decks.all_names_and_ids()]
    dlg = AddWritingDialog(deck_names, default_deck="Topics", parent=mw)
    if not dlg.exec():
        return

    title = dlg.title.strip()
    if not title:
        showInfo(_t("root_writing_enter_title"))
        return

    try:
        metadata = None
        if dlg.import_mode == "webpage_markdown" and dlg.source_url:
            metadata = build_incremento_metadata(
                source_type="Web",
                source_title=title,
                source_link=dlg.source_url,
            )
        card_id = add_writing_card(
            _ADDON_DIR,
            mw.col,
            title=title,
            deck_name=dlg.deck_name,
            tags=dlg.tags,
            initial_markdown=dlg.initial_markdown,
            preferred_filename=dlg.filename,
            metadata=metadata,
        )
        mw.col.reset()
        tooltip(_t("root_writing_card_added", title=title, deck=dlg.deck_name))
        return card_id
    except Exception as e:
        showInfo(_t("root_writing_add_failed", error=e))


def _new_writing_tab() -> None:
    card_id = addWritingFunction()
    if card_id is not None:
        _open_writing_card(card_id, keep_open=True)


_writing_dock_mod.configure_writing_tab_actions(
    open_existing=lambda: _open_writing_beside(arrange=False), new_writing=_new_writing_tab,
    open_card=_open_writing_beside_card,
)


def addLocalFileFunction() -> None:
    """Incremento -> Add Content -> Add Local File"""
    from .frontend.add_local_file_dialog import AddLocalFileDialog

    deck_names = [d.name for d in mw.col.decks.all_names_and_ids()]
    dlg = AddLocalFileDialog(deck_names, default_deck="Topics", parent=mw)
    if not dlg.exec():
        return

    source_path = dlg.source_path
    if not source_path:
        showInfo(_t("root_local_file_choose"))
        return
    if not os.path.isfile(source_path):
        showInfo(_t("root_local_file_missing"))
        return

    title = dlg.title or os.path.splitext(os.path.basename(source_path))[0]

    try:
        add_local_file_card(
            _ADDON_DIR,
            _active_profile(),
            mw.col,
            source_path=source_path,
            title=title,
            deck_name=dlg.deck_name,
            tags=dlg.tags,
            mode=dlg.storage_mode,
            note_text=dlg.note_text,
        )
        mw.col.reset()
        tooltip(_t("root_local_file_added", title=title, deck=dlg.deck_name))
    except Exception as e:
        showInfo(_t("root_local_file_add_failed", error=e))


def addWebpageDocumentFunction() -> None:
    from .frontend.webpage_document_dialog import WebpageDocumentDialog
    dialog = WebpageDocumentDialog(_ADDON_DIR, [d.name for d in mw.col.decks.all_names_and_ids()],
                                   parent=mw, on_open=_open_epub_card)
    dialog.show()


def addWebpageFunction() -> None:
    from .frontend.webpage_dialog import WebpagePdfResultDialog, WebpageToPdfDialog
    from .backend.pdf_manager import add_pdf_card
    from .frontend.file_shell import activate_anki_window
    from aqt.operations import CollectionOp
    from types import SimpleNamespace

    profile, collection = _active_profile(), mw.col

    def save_pdf(dlg):
        pdf_path = str(dlg.pdf_path or "")
        title, url, tags = dlg.title_text, dlg.source_url, list(dlg.tags_to_apply)
        details = dlg.document_details
        generation = dlg._import_generation
        handoff = dlg.browser_handoff_completed
        cancelled = dlg._capture_cancel

        def cleanup():
            try:
                os.remove(pdf_path)
            except OSError:
                pass

        def operation(col):
            if col is not collection or _active_profile() != profile or cancelled.is_set():
                raise RuntimeError(_t("imports_webpage_cancelled"))
            undo_step = col.add_custom_undo_entry(_t("imports_webpage_to_pdf"))
            card_id = add_pdf_card(
                _ADDON_DIR, col, pdf_path, title, tags=tags, profile=profile,
                document_details=details,
                metadata=build_incremento_metadata(source_type="Web", source_title=title, source_link=url or ""),
            )
            return SimpleNamespace(card_id=card_id, changes=col.merge_undo_entries(undo_step))

        def success(result):
            cleanup()
            if not dlg._import_current(generation, profile):
                return
            dlg._cancel_btn.setEnabled(True)
            dlg.prepare_next_import()
            if handoff:
                activate_anki_window(mw)
            result_dialog = WebpagePdfResultDialog(mw, title, profile, lambda: _open_pdf_card(result.card_id))
            result_dialog.show()

        def failure(error):
            cleanup()
            if dlg._import_current(generation, profile):
                dlg._cancel_btn.setEnabled(True)
                dlg._set_busy(False)
                dlg._status_lbl.setText(_t("root_webpage_pdf_failed", error=error))

        # Once the bounded collection mutation is queued, it must finish before
        # another import can start. Conversion remains freely cancellable.
        dlg._cancel_btn.setEnabled(False)
        try:
            CollectionOp(dlg, operation).success(success).failure(failure).run_in_background()
        except Exception as error:
            failure(error)

    dlg = WebpageToPdfDialog(mw, addon_dir=_ADDON_DIR, save_pdf=save_pdf)
    dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dlg.show()


def reindexPdfTextFunction() -> None:
    import threading
    from concurrent.futures import CancelledError
    from aqt.operations import QueryOp
    from .backend.pdf_search import collect_pdf_index_sources, resolve_pdf_index_documents
    from .backend.search_indexer import IndexResult, index_pdf_documents

    profile, collection, generation = _active_profile(), mw.col, _profile_generation
    if collection is None:
        return
    cancelled = threading.Event()
    progress = mw.progress
    latest_progress = (0, 0)
    displayed_progress = (0, 0)

    def current():
        return generation == _profile_generation and profile == _active_profile() and collection is mw.col

    def report(completed, total):
        nonlocal latest_progress
        latest_progress = (completed, total)

    def poll():
        nonlocal displayed_progress
        if not current() or progress.want_cancel():
            cancelled.set()
            return
        completed, total = latest_progress
        if total and displayed_progress != (completed, total):
            displayed_progress = (completed, total)
            progress.update(label=_t("root_pdf_reindex_progress", completed=completed, total=total),
                            value=completed, max=total)

    timer = QTimer(mw)
    timer.timeout.connect(poll)
    progress.start(label=_t("root_pdf_reindex_background"), immediate=True)
    timer.start(100)

    def finish():
        timer.stop()
        timer.deleteLater()
        progress.finish()

    def discover(col):
        if col is not collection or not current() or cancelled.is_set():
            raise CancelledError()
        card_ids = col.find_cards(f'note:"{PDF_NOTE_TYPE}"')
        sources = collect_pdf_index_sources(_ADDON_DIR, profile, col, card_ids, cancel=cancelled)
        return len(card_ids), sources

    def failed(error):
        finish()
        if current():
            if isinstance(error, CancelledError):
                showInfo(_t("root_pdf_reindex_cancelled"))
            else:
                showInfo(_t("root_pdf_list_failed", error=error))

    def discovered(snapshot):
        count, sources = snapshot
        if not current() or not count or cancelled.is_set():
            finish()
            if current():
                showInfo(_t("root_pdf_reindex_cancelled" if cancelled.is_set() else "root_browser_no_pdf_reindex"))
            return

        def work():
            if not current():
                raise CancelledError()
            try:
                documents = resolve_pdf_index_documents(_ADDON_DIR, profile, sources, cancel=cancelled)
            except CancelledError:
                return 0, IndexResult(0, 0, 0, 0, True)
            if not documents:
                return count, IndexResult(0, 0, 0, 0, cancelled.is_set())
            report(0, len(documents))
            result = index_pdf_documents(_ADDON_DIR, profile, documents, force=True,
                                         cancelled=lambda: cancelled.is_set() or not current(), progress=report)
            return count - len(documents), result

        def done(future):
            finish()
            if not current():
                return
            try:
                missing, result = future.result()
            except Exception as error:
                showInfo(_t("root_pdf_reindex_failed", error=error))
                return
            if not result.total and not result.cancelled:
                showInfo(_t("root_browser_no_pdf_files"))
                return
            status = "root_pdf_reindex_cancelled" if result.cancelled else "root_pdf_reindex_complete"
            showInfo(_t(status) + "\n\n" + "\n".join([
                _t("root_pdf_reindex_processed", count=result.indexed),
                _t("root_pdf_reindex_skipped", count=result.skipped),
                _t("root_pdf_reindex_missing", count=missing),
                _t("root_pdf_reindex_errors", count=result.failed),
            ]))

        try:
            mw.taskman.run_in_background(work, done, uses_collection=False)
        except Exception as error:
            failed(error)

    try:
        QueryOp(parent=mw, op=discover, success=discovered).failure(failed).run_in_background()
    except Exception as error:
        failed(error)


def _ocr_note_ids_for_card_ids(card_ids: list[int] | None = None) -> list[int]:
    if card_ids is None:
        try:
            return list(mw.col.db.list("SELECT DISTINCT nid FROM cards"))
        except Exception:
            return []

    ids = []
    for raw_id in card_ids:
        try:
            cid = int(raw_id)
        except (TypeError, ValueError, OverflowError):
            continue
        if 0 < cid < 2 ** 63:
            ids.append(cid)

    note_ids = {}
    for start in range(0, len(ids), 900):
        batch = ids[start:start + 900]
        marks = ",".join("?" for _ in batch)
        rows = mw.col.db.all(f"SELECT id, nid FROM cards WHERE id IN ({marks})", *batch)
        note_ids.update(rows)
    return list(dict.fromkeys(note_ids[cid] for cid in ids if cid in note_ids))


def _run_note_ocr_scan(note_ids: list[int], *, label: str) -> None:
    from .backend.image_ocr import ocr_note_images, tesseract_ready_message

    if not note_ids:
        showInfo(_t("root_browser_no_eligible_cards"))
        return

    missing_dep = tesseract_ready_message()
    if missing_dep:
        showInfo(_t("root_ocr_tesseract_required", details=missing_dep))
        return

    media_dir = ""
    try:
        media_dir = mw.col.media.dir()
    except Exception as exc:
        showInfo(_t("root_ocr_media_access_failed", error=exc))
        return

    scanned = 0
    updated = 0
    skipped_special = 0
    no_images = 0
    missing_images = 0
    failures: list[str] = []

    mw.progress.start(label=label, immediate=True)
    try:
        total = len(note_ids)
        for idx, note_id in enumerate(note_ids, start=1):
            try:
                mw.progress.update(label=_t("root_ocr_progress", index=idx, total=total, label=label))
            except Exception:
                pass
            try:
                note = mw.col.get_note(int(note_id))
            except Exception as exc:
                failures.append(f"nid:{note_id}: {exc}")
                continue
            scanned += 1
            try:
                result = ocr_note_images(
                    _ADDON_DIR,
                    _active_profile(),
                    note,
                    media_dir=media_dir,
                )
            except Exception as exc:
                failures.append(f"nid:{note_id}: {exc}")
                continue
            if not result.get("supported"):
                skipped_special += 1
                continue
            if not result.get("images_found"):
                no_images += 1
            if result.get("updated"):
                updated += 1
            missing_images += len(list(result.get("missing_images") or []))
            for msg in list(result.get("errors") or []):
                failures.append(f"nid:{note_id}: {msg}")
    finally:
        mw.progress.finish()

    try:
        mw.col.reset()
    except Exception:
        pass

    lines = [_t("root_ocr_complete", label=label) + "\n"]
    lines.append(_t("root_ocr_scanned", count=scanned))
    lines.append(_t("root_ocr_updated", count=updated))
    lines.append(_t("root_ocr_skipped_types", count=skipped_special))
    lines.append(_t("root_ocr_no_images", count=no_images))
    lines.append(_t("root_ocr_missing_images", count=missing_images))
    if failures:
        lines.append(_t("root_pdf_reindex_errors", count=len(failures)))
        for msg in failures[:10]:
            lines.append(f"  • {msg}")
        if len(failures) > 10:
            lines.append("  " + _t("root_more_failures", count=len(failures) - 10))
    showInfo("\n".join(lines))


def _rebuild_ocr_cache_for_note_ids(note_ids: list[int], *, label: str) -> None:
    from .backend.image_ocr import rebuild_note_ocr_index_from_field, supported_image_ocr_note

    if not note_ids:
        showInfo(_t("root_browser_no_eligible_cards"))
        return

    rebuilt = 0
    skipped_special = 0
    blank = 0
    failures: list[str] = []

    mw.progress.start(label=label, immediate=True)
    try:
        total = len(note_ids)
        for idx, note_id in enumerate(note_ids, start=1):
            try:
                mw.progress.update(label=_t("root_ocr_progress", index=idx, total=total, label=label))
            except Exception:
                pass
            try:
                note = mw.col.get_note(int(note_id))
            except Exception as exc:
                failures.append(f"nid:{note_id}: {exc}")
                continue
            if not supported_image_ocr_note(note):
                skipped_special += 1
                continue
            try:
                text = rebuild_note_ocr_index_from_field(_ADDON_DIR, _active_profile(), note)
            except Exception as exc:
                failures.append(f"nid:{note_id}: {exc}")
                continue
            if text:
                rebuilt += 1
            else:
                blank += 1
    finally:
        mw.progress.finish()

    lines = [_t("root_ocr_complete", label=label) + "\n"]
    lines.append(_t("root_ocr_rebuilt", count=rebuilt))
    lines.append(_t("root_ocr_blank", count=blank))
    lines.append(_t("root_ocr_skipped_types", count=skipped_special))
    if failures:
        lines.append(_t("root_pdf_reindex_errors", count=len(failures)))
        for msg in failures[:10]:
            lines.append(f"  • {msg}")
        if len(failures) > 10:
            lines.append("  " + _t("root_more_failures", count=len(failures) - 10))
    showInfo("\n".join(lines))


def ocrImageTextFunction() -> None:
    _run_note_ocr_scan(
        _ocr_note_ids_for_card_ids(),
        label=_t("root_ocr_image_text_label"),
    )


def reindexImageOcrCacheFunction() -> None:
    _rebuild_ocr_cache_for_note_ids(
        _ocr_note_ids_for_card_ids(),
        label=_t("root_ocr_reindex_label"),
    )


def _ocr_browser_selection(card_ids: list[int]) -> None:
    if not card_ids:
        showInfo(_t("root_browser_select_rows"))
        return
    _run_note_ocr_scan(
        _ocr_note_ids_for_card_ids(card_ids),
        label=_t("root_ocr_image_text_label"),
    )


def _show_browser_hidden_fields(card_ids: list[int]) -> None:
    if not card_ids:
        showInfo(_t("root_browser_select_rows"))
        return

    note_ids = _ocr_note_ids_for_card_ids(card_ids)
    if not note_ids:
        showInfo(_t("root_browser_no_notes"))
        return

    chunks: list[str] = []
    for note_id in note_ids:
        try:
            note = mw.col.get_note(int(note_id))
            model = mw.col.models.get(note.mid)
            model_name = str((model or {}).get("name") or _t("root_hidden_fields_note")).strip() or _t("root_hidden_fields_note")
        except Exception as exc:
            chunks.append(_t("root_hidden_fields_load_failed", note_id=note_id, error=exc))
            continue

        title = ""
        try:
            title = str((list(getattr(note, "fields", []) or [""])[:1] or [""])[0] or "").strip()
        except Exception:
            title = ""
        header = _t("root_hidden_fields_header", note_id=note_id, model=model_name)
        if title:
            header += "\n" + _t("root_hidden_fields_note_title", title=title)

        rows = hidden_field_values(note)
        if not rows:
            body = _t("root_hidden_fields_none")
        else:
            lines: list[str] = []
            for field_name in INCREMENTO_HIDDEN_FIELDS:
                match = next((value for name, value in rows if name == field_name), None)
                if match is None:
                    continue
                value_text = str(match or "").strip()
                lines.append(f"{field_name}:\n{value_text or _t('root_hidden_fields_empty')}")
            body = "\n\n".join(lines) if lines else _t("root_hidden_fields_none")
        chunks.append(f"{header}\n\n{body}")

    dlg = QDialog(mw)
    dlg.setProperty("incrementoButtonHints", True)
    dlg.setWindowTitle(_t("root_hidden_fields_title"))
    dlg.resize(860, 620)
    layout = QVBoxLayout(dlg)
    browser = QTextBrowser(dlg)
    browser.setReadOnly(True)
    browser.setOpenExternalLinks(True)
    separator = "\n\n" + ("-" * 72) + "\n\n"
    browser.setPlainText(separator.join(chunks))
    layout.addWidget(browser, 1)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=dlg)
    buttons.button(QDialogButtonBox.StandardButton.Close).setText(_t("admin_entries_close"))
    buttons.rejected.connect(dlg.reject)
    buttons.accepted.connect(dlg.accept)
    layout.addWidget(buttons)
    dlg.exec()


def _sync_incremento_editor_button_hints(editor, *, enabled: bool | None = None) -> None:
    try:
        if enabled is None:
            enabled = _load_addon_config(mw.addonManager, __name__)["button_hover_help"]
        editor.web.eval(editor_button_hints_js(enabled))
    except (AttributeError, RuntimeError):
        pass


def _refresh_open_editor_button_hints(enabled: bool) -> None:
    for editor in list(_ocr_sync_editors):
        _sync_incremento_editor_button_hints(editor, enabled=enabled)


def _hide_incremento_hidden_fields_in_editor(editor) -> None:
    _track_editor_for_ocr_sync(editor)
    if configured_show_incremento_fields():
        return
    note = getattr(editor, "note", None)
    if note is None:
        return

    field_names: list[str] = []
    hidden_indexes: list[int] = []
    try:
        for idx, field in enumerate(list(note.note_type().get("flds") or [])):
            field_name = str((field or {}).get("name") or "").strip()
            if field_name in INCREMENTO_HIDDEN_FIELDS:
                field_names.append(field_name)
                hidden_indexes.append(idx)
    except Exception:
        field_names = []
        hidden_indexes = []
    if not field_names:
        return

    hidden_json = json.dumps(field_names)
    hidden_index_json = json.dumps(hidden_indexes)
    editor.web.eval(
        f"""
(() => {{
  const hidden = new Set({hidden_json});
  const hiddenIndexes = new Set({hidden_index_json});
  const hide = () => {{
    document.querySelectorAll(".field-container").forEach((container, idx) => {{
      const label = (container.querySelector(".field-name")?.textContent || "").trim();
      if (!hidden.has(label) && !hiddenIndexes.has(idx)) {{
        return;
      }}
      container.style.display = "none";
      container.dataset.incrementoHiddenField = "1";
    }});
  }};
  hide();
  requestAnimationFrame(hide);
  setTimeout(hide, 60);
}})();
"""
    )


def _filter_incremento_hidden_browser_columns(columns) -> None:
    if configured_show_incremento_fields():
        return
    for key, column in list((columns or {}).items()):
        candidates = [
            str(key or "").strip(),
            str(getattr(column, "cards_mode_label", "") or "").strip(),
            str(getattr(column, "notes_mode_label", "") or "").strip(),
        ]
        if any(matches_hidden_field_reference(candidate) for candidate in candidates):
            columns.pop(key, None)


def _sync_ocr_index_for_open_editor_notes(changes, handler=None) -> None:
    if not bool(getattr(changes, "note_text", False)):
        return

    try:
        from .backend.image_ocr import rebuild_note_ocr_index_from_field, supported_image_ocr_note
    except Exception:
        return

    synced_note_ids: set[int] = set()
    for editor in list(_ocr_sync_editors):
        note = getattr(editor, "note", None)
        note_id = int(getattr(note, "id", 0) or 0) if note is not None else 0
        if note is None or note_id <= 0 or note_id in synced_note_ids:
            continue
        try:
            if not supported_image_ocr_note(note):
                continue
            rebuild_note_ocr_index_from_field(_ADDON_DIR, _active_profile(), note)
            synced_note_ids.add(note_id)
        except Exception:
            continue


def _prune_incremento_hidden_browser_active_columns(browser) -> None:
    if configured_show_incremento_fields():
        return
    table = getattr(browser, "table", None)
    state = getattr(table, "_state", None)
    if state is None:
        return

    active_columns = list(getattr(state, "active_columns", []) or [])
    filtered_columns = [
        column_key
        for column_key in active_columns
        if not matches_hidden_field_reference(column_key)
    ]
    if filtered_columns == active_columns:
        return

    try:
        setattr(state, "_active_columns", filtered_columns)
    except Exception:
        pass

    col = getattr(browser, "col", None)
    if col is None:
        return
    try:
        if bool(getattr(state, "is_notes_mode", lambda: False)()):
            col.set_browser_note_columns(filtered_columns)
        else:
            col.set_browser_card_columns(filtered_columns)
    except Exception:
        return


def _prune_stale_progress_rows() -> dict[str, int]:
    """
    Remove progress rows whose card_id no longer exists.
    Returns per-table deleted counts.
    """
    conn = get_connection(_ADDON_DIR, _active_profile())
    counts = {"pdf_progress": 0, "video_progress": 0, "web_progress": 0}
    live_ids = _all_live_card_ids_any_profile()
    total_deleted = 0

    for table in ("pdf_progress", "video_progress", "web_progress"):
        try:
            rows = conn.execute(f"SELECT card_id FROM {table}").fetchall()
        except Exception:
            continue
        stale_ids = []
        for row in rows:
            try:
                cid = int(row[0])
            except Exception:
                continue
            if cid not in live_ids:
                stale_ids.append(cid)
        if not stale_ids:
            continue
        conn.executemany(
            f"DELETE FROM {table} WHERE card_id = ?",
            [(cid,) for cid in stale_ids],
        )
        counts[table] = len(stale_ids)
        total_deleted += len(stale_ids)

    if total_deleted:
        conn.commit()
    return counts


def _prune_stale_ocr_rows() -> dict[str, int]:
    """Delete OCR cache rows whose note_id or card_id no longer exists."""
    return prune_note_ocr_index_rows(
        _ADDON_DIR,
        _active_profile(),
        live_note_ids=_all_live_note_ids_any_profile(),
        live_card_ids=_all_live_card_ids_any_profile(),
    )


def _prune_stale_document_text_index_rows() -> dict[str, int]:
    """Delete PDF/EPUB search-index rows whose card_id no longer exists."""
    return prune_document_text_index_rows(
        _ADDON_DIR,
        _active_profile(),
        live_card_ids=_all_live_card_ids_any_profile(),
    )


def _format_pruned_progress_summary(counts: dict[str, int]) -> str:
    pdf_n = int(counts.get("pdf_progress", 0) or 0)
    video_n = int(counts.get("video_progress", 0) or 0)
    web_n = int(counts.get("web_progress", 0) or 0)
    total = pdf_n + video_n + web_n
    if total <= 0:
        return ""
    return _t("root_cleanup_progress_summary", total=total, pdf=pdf_n, video=video_n, web=web_n)


def _format_pruned_document_text_index_summary(counts: dict[str, int]) -> str:
    pdf_n = int(counts.get("pdf_text_index", 0) or 0)
    epub_n = int(counts.get("epub_text_index", 0) or 0)
    total = int(counts.get("document_text_index_total", 0) or 0)
    if total <= 0:
        return ""
    return _t("root_cleanup_index_summary", total=total, pdf=pdf_n, epub=epub_n)


def _format_pruned_ocr_summary(counts: dict[str, int]) -> str:
    missing_note = int(counts.get("note_ocr_index_missing_note", 0) or 0)
    missing_card = int(counts.get("note_ocr_index_missing_card", 0) or 0)
    total = int(counts.get("note_ocr_index_total", 0) or 0)
    if total <= 0:
        return ""
    return _t("root_cleanup_ocr_summary", total=total, notes=missing_note, cards=missing_card)


def _current_profile_name() -> str:
    pm = getattr(mw, "pm", None)
    if pm is None:
        return "Unknown"
    for attr in ("name", "profileName"):
        v = getattr(pm, attr, None)
        try:
            if callable(v):
                got = v()
            else:
                got = v
            if got:
                return str(got)
        except Exception:
            continue
    return "Unknown"


def _available_profile_names() -> list[str]:
    pm = getattr(mw, "pm", None)
    names: set[str] = set()
    current_name = _current_profile_name()
    if current_name and current_name != "Unknown":
        names.add(current_name)
    if pm is None:
        return sorted(names, key=str.casefold)

    base = getattr(pm, "base", None)
    try:
        base = base() if callable(base) else base
    except Exception:
        base = None
    if not base or not os.path.isdir(base):
        return sorted(names, key=str.casefold)

    for name in os.listdir(base):
        pdir = os.path.join(base, name)
        if not os.path.isdir(pdir):
            continue
        if os.path.isfile(os.path.join(pdir, "collection.anki2")):
            names.add(str(name))
    return sorted(names, key=str.casefold)


def _iter_other_profile_collections() -> list[tuple[str, str]]:
    """Return [(profile_name, collection_db_path)] for profiles other than current."""
    pm = getattr(mw, "pm", None)
    if pm is None:
        return []

    base = getattr(pm, "base", None)
    try:
        base = base() if callable(base) else base
    except Exception:
        base = None
    if not base or not os.path.isdir(base):
        return []

    current_name = _current_profile_name()
    current_folder = None
    pf = getattr(pm, "profileFolder", None)
    try:
        current_folder = pf() if callable(pf) else pf
    except Exception:
        current_folder = None
    if current_folder:
        current_folder = os.path.realpath(str(current_folder))

    out: list[tuple[str, str]] = []
    for name in sorted(os.listdir(base)):
        pdir = os.path.join(base, name)
        if not os.path.isdir(pdir):
            continue
        if name == current_name:
            continue
        if current_folder and os.path.realpath(pdir) == current_folder:
            continue
        db_path = os.path.join(pdir, "collection.anki2")
        if os.path.isfile(db_path):
            out.append((name, db_path))
    return out


def _all_live_card_ids_any_profile() -> set[int]:
    """Union of card IDs from current + other profiles."""
    live_ids = set(int(cid) for cid in mw.col.db.list("SELECT id FROM cards"))
    for _, db_path in _iter_other_profile_collections():
        conn = None
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            for (cid,) in conn.execute("SELECT id FROM cards"):
                try:
                    live_ids.add(int(cid))
                except Exception:
                    pass
        except Exception:
            continue
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    return live_ids


def _all_live_note_ids_any_profile() -> set[int]:
    """Union of note IDs from current + other profiles."""
    live_ids = set(int(nid) for nid in mw.col.db.list("SELECT id FROM notes"))
    for _, db_path in _iter_other_profile_collections():
        conn = None
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            for (nid,) in conn.execute("SELECT id FROM notes"):
                try:
                    live_ids.add(int(nid))
                except Exception:
                    pass
        except Exception:
            continue
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    return live_ids


def _profiles_referencing_files(candidates: list[str], kind: str) -> dict[str, list[str]]:
    """
    For each candidate filename, return profile names that reference it in notes.flds
    or in profile-local source tables.
    kind: "pdf" or "video".
    """
    refs: dict[str, list[str]] = {}
    if not candidates:
        return refs

    for profile_name, db_path in _iter_other_profile_collections():
        conn = None
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            for fname in candidates:
                tokens = [fname]
                if kind == "video":
                    tokens = [f"videos/{fname}", fname]
                hit = False
                for token in tokens:
                    row = conn.execute(
                        "SELECT 1 FROM notes WHERE instr(flds, ?) > 0 LIMIT 1",
                        (token,),
                    ).fetchone()
                    if row:
                        hit = True
                        break
                if not hit and kind == "pdf":
                    row = conn.execute(
                        "SELECT 1 FROM pdf_card_sources WHERE pdf_filename = ? LIMIT 1",
                        (fname,),
                    ).fetchone()
                    if row:
                        hit = True
                if hit:
                    refs.setdefault(fname, []).append(profile_name)
        except Exception:
            continue
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    return refs


def _partition_any_profile_ties(candidates: list[str], kind: str) -> tuple[list[str], list[str], dict[str, list[str]]]:
    """Split candidates into (deletable, protected, refs_map)."""
    refs_map = _profiles_referencing_files(candidates, kind)
    protected = sorted([f for f in candidates if f in refs_map])
    deletable = [f for f in candidates if f not in refs_map]
    return deletable, protected, refs_map


def _backfill_pdf_source_filenames() -> None:
    try:
        conn = get_connection(_ADDON_DIR, _active_profile())
        note_ids = mw.col.find_notes(f'note:"{PDF_NOTE_TYPE}"')
        for nid in note_ids:
            try:
                note = mw.col.get_note(nid)
                filename = str(note["PDF_Filename"] or "").strip()
                if not filename:
                    continue
                card_ids = mw.col.find_cards(f"nid:{nid}")
                if not card_ids:
                    continue
                try:
                    sync_pdf_card_file_references(
                        _ADDON_DIR,
                        _active_profile(),
                        mw.col,
                        int(card_ids[0]),
                    )
                except Exception:
                    conn.execute(
                        "UPDATE pdf_card_sources SET pdf_filename = ? "
                        "WHERE pdf_card_id = ? AND pdf_filename != ?",
                        (filename, int(card_ids[0]), filename),
                    )
            except Exception:
                continue
        conn.commit()
    except Exception:
        pass


def _count_stale_progress_rows() -> dict[str, int]:
    """Return per-table stale row counts without deleting."""
    conn = get_connection(_ADDON_DIR, _active_profile())
    counts = {"pdf_progress": 0, "video_progress": 0, "web_progress": 0}
    live_ids = _all_live_card_ids_any_profile()
    for table in ("pdf_progress", "video_progress", "web_progress"):
        try:
            rows = conn.execute(f"SELECT card_id FROM {table}").fetchall()
        except Exception:
            continue
        stale = 0
        for row in rows:
            try:
                cid = int(row[0])
            except Exception:
                continue
            if cid not in live_ids:
                stale += 1
        counts[table] = stale
    return counts


def _count_stale_ocr_rows() -> dict[str, int]:
    """Return stale OCR cache row counts without deleting."""
    conn = get_connection(_ADDON_DIR, _active_profile())
    counts = {
        "note_ocr_index_missing_note": 0,
        "note_ocr_index_missing_card": 0,
        "note_ocr_index_total": 0,
    }
    live_note_ids = _all_live_note_ids_any_profile()
    live_card_ids = _all_live_card_ids_any_profile()
    try:
        rows = conn.execute("SELECT note_id, card_id FROM note_ocr_index").fetchall()
    except Exception:
        return counts
    for note_id, card_id in rows:
        try:
            normalized_note_id = int(note_id or 0)
            normalized_card_id = int(card_id or 0)
        except Exception:
            continue
        if normalized_note_id not in live_note_ids:
            counts["note_ocr_index_missing_note"] += 1
            counts["note_ocr_index_total"] += 1
            continue
        if normalized_card_id not in live_card_ids:
            counts["note_ocr_index_missing_card"] += 1
            counts["note_ocr_index_total"] += 1
    return counts


def _count_stale_document_text_index_rows() -> dict[str, int]:
    """Return stale PDF/EPUB search-index row counts without deleting."""
    conn = get_connection(_ADDON_DIR, _active_profile())
    counts = {
        "pdf_text_index": 0,
        "epub_text_index": 0,
        "document_text_index_total": 0,
    }
    live_card_ids = _all_live_card_ids_any_profile()
    for table in ("pdf_text_index", "epub_text_index"):
        try:
            rows = conn.execute(f"SELECT card_id FROM {table}").fetchall()
        except Exception:
            continue
        stale = 0
        for (card_id,) in rows:
            try:
                normalized_card_id = int(card_id or 0)
            except Exception:
                continue
            if normalized_card_id not in live_card_ids:
                stale += 1
        counts[table] = stale
        counts["document_text_index_total"] += stale
    return counts


def _scan_orphan_pdfs() -> tuple[str, list[str], int]:
    from .backend.pdf_manager import get_pdf_dir

    _backfill_pdf_source_filenames()
    pdf_dir = get_pdf_dir()
    disk_files = {
        f for f in os.listdir(pdf_dir)
        if f.lower().endswith(".pdf")
    }
    if not disk_files:
        return pdf_dir, [], 0

    referenced = set()
    try:
        note_ids = mw.col.find_notes(f'note:"{PDF_NOTE_TYPE}"')
        for nid in note_ids:
            note = mw.col.get_note(nid)
            fname = str(note["PDF_Filename"] or "").strip()
            if fname:
                referenced.add(fname)
    except Exception:
        pass
    try:
        referenced.update(get_pdf_referenced_filenames(_ADDON_DIR, _active_profile()))
    except Exception:
        pass

    orphans = sorted(disk_files - referenced)
    total_bytes = 0
    for fname in orphans:
        fpath = os.path.join(pdf_dir, fname)
        try:
            total_bytes += os.path.getsize(fpath)
        except OSError:
            pass
    return pdf_dir, orphans, total_bytes


def _scan_orphan_videos() -> tuple[str, list[str], int]:
    videos_dir = str(_paths.get_videos_dir(_ADDON_DIR, _active_profile()))
    if not os.path.isdir(videos_dir):
        return videos_dir, [], 0

    disk_files = [
        f
        for f in os.listdir(videos_dir)
        if f.lower().endswith((".mp4", ".mkv", ".webm", ".mov", ".m4v"))
        and os.path.isfile(os.path.join(videos_dir, f))
    ]
    if not disk_files:
        return videos_dir, [], 0

    disk_map = {f.lower(): f for f in disk_files}
    card_ids = mw.col.find_cards(f'note:"{VIDEO_NOTE_TYPE}"')
    referenced: set[str] = set()
    for cid in card_ids:
        note = mw.col.get_card(cid).note()
        try:
            rel = (note[LOCAL_VIDEO_FIELD] or "").strip()
        except Exception:
            rel = ""
        if not rel:
            continue
        basename = os.path.basename(rel.replace("\\", "/")).strip()
        if basename:
            referenced.add(basename.lower())

    orphans = [disk_map[k] for k in sorted(set(disk_map.keys()) - referenced)]
    total_bytes = 0
    for fname in orphans:
        fpath = os.path.join(videos_dir, fname)
        try:
            total_bytes += os.path.getsize(fpath)
        except OSError:
            pass
    return videos_dir, orphans, total_bytes


def cleanupNonActiveProfileDataFunction() -> None:
    """
    Clean orphan files, stale rows, and unused Anki-media images together.
    """
    from anki.collection import OpChanges
    from aqt.operations import CollectionOp

    if _snapshot_cleanup_add_cards_is_open():
        showInfo(_t("root_pdf_snapshot_cleanup_close_add"))
        return

    profile = _active_profile()
    collection = mw.col

    def format_size(size: int) -> str:
        if size >= 1_048_576:
            return f"{size / 1_048_576:.1f} MB"
        if size >= 1024:
            return f"{size / 1024:.1f} KB"
        return f"{size} B"

    try:
        pdf_dir, orphan_pdfs_all, _pdf_bytes_all = _scan_orphan_pdfs()
        videos_dir, orphan_videos_all, _video_bytes_all = _scan_orphan_videos()
        orphan_pdfs, protected_pdfs, pdf_refs_map = _partition_any_profile_ties(orphan_pdfs_all, "pdf")
        orphan_videos, protected_videos, video_refs_map = _partition_any_profile_ties(orphan_videos_all, "video")
        pdf_bytes = 0
        for fname in orphan_pdfs:
            try:
                pdf_bytes += os.path.getsize(os.path.join(pdf_dir, fname))
            except OSError:
                pass
        video_bytes = 0
        for fname in orphan_videos:
            try:
                video_bytes += os.path.getsize(os.path.join(videos_dir, fname))
            except OSError:
                pass
        stale_counts = _count_stale_progress_rows()
        stale_text_index_counts = _count_stale_document_text_index_rows()
        stale_ocr_counts = _count_stale_ocr_rows()
        unused_image_preview = _pdf_snapshot_cleanup_mod.find_unused_attached_images(
            collection,
            protected_fields=_snapshot_cleanup_draft_fields(profile),
        )
    except Exception as e:
        showInfo(_t("root_cleanup_profile_scan_failed", error=e))
        return

    stale_total = sum(int(stale_counts.get(k, 0) or 0) for k in ("pdf_progress", "video_progress", "web_progress"))
    stale_text_index_total = int(stale_text_index_counts.get("document_text_index_total", 0) or 0)
    stale_ocr_total = int(stale_ocr_counts.get("note_ocr_index_total", 0) or 0)
    if (
        not orphan_pdfs
        and not orphan_videos
        and stale_total <= 0
        and stale_text_index_total <= 0
        and stale_ocr_total <= 0
        and not unused_image_preview.filenames
    ):
        showInfo(_t("root_cleanup_profile_none"))
        return

    profile_name = _current_profile_name()
    total_bytes = pdf_bytes + video_bytes
    total_str = (
        f"{total_bytes / 1_048_576:.1f} MB"
        if total_bytes >= 1_048_576
        else f"{total_bytes // 1024} KB"
    )

    lines = [
        _t("root_cleanup_active_profile", profile=profile_name),
        "",
        _t("root_cleanup_profile_explanation"),
        "",
        _t("root_cleanup_pdf_files", count=len(orphan_pdfs)),
        _t("root_cleanup_video_files", count=len(orphan_videos)),
        _t("root_cleanup_unused_images", count=len(unused_image_preview.filenames),
           size=format_size(unused_image_preview.total_bytes)),
        _t("root_cleanup_progress_rows", count=stale_total, pdf=stale_counts.get('pdf_progress', 0), video=stale_counts.get('video_progress', 0), web=stale_counts.get('web_progress', 0)),
        _t("root_cleanup_index_rows", count=stale_text_index_total, pdf=stale_text_index_counts.get('pdf_text_index', 0), epub=stale_text_index_counts.get('epub_text_index', 0)),
        _t("root_cleanup_cache_rows", count=stale_ocr_total, notes=stale_ocr_counts.get('note_ocr_index_missing_note', 0), cards=stale_ocr_counts.get('note_ocr_index_missing_card', 0)),
    ]
    if protected_pdfs:
        lines.append(_t("root_cleanup_protected_pdfs", count=len(protected_pdfs)))
    if protected_videos:
        lines.append(_t("root_cleanup_protected_videos", count=len(protected_videos)))
    if orphan_pdfs:
        lines.append(_t("root_cleanup_pdf_folder", path=pdf_dir))
    if orphan_videos:
        lines.append(_t("root_cleanup_video_folder", path=videos_dir))
    if total_bytes > 0:
        lines.append(_t("root_cleanup_recoverable_space", size=total_str))
    if unused_image_preview.filenames:
        lines.append(_t("root_cleanup_unused_images_trash_note"))
    if protected_pdfs:
        lines.append("")
        lines.append(_t("root_cleanup_skipped_pdfs_heading"))
        preview = protected_pdfs[:6]
        for fname in preview:
            profs = ", ".join(pdf_refs_map.get(fname, []))
            lines.append(_t("root_cleanup_file_profiles", filename=fname, profiles=profs))
        if len(protected_pdfs) > len(preview):
            lines.append("  " + _t("root_more_failures", count=len(protected_pdfs) - len(preview)))
    if protected_videos:
        lines.append("")
        lines.append(_t("root_cleanup_skipped_videos_heading"))
        preview = protected_videos[:6]
        for fname in preview:
            profs = ", ".join(video_refs_map.get(fname, []))
            lines.append(_t("root_cleanup_file_profiles", filename=fname, profiles=profs))
        if len(protected_videos) > len(preview):
            lines.append("  " + _t("root_more_failures", count=len(protected_videos) - len(preview)))
    lines.append("")
    lines.append(_t("root_cleanup_delete_now"))

    from aqt.utils import askUser
    if not askUser("\n".join(lines), title=_t("root_menu_cleanup_profile_data")):
        return
    if profile != _active_profile() or collection is not mw.col:
        showInfo(_t("root_unused_images_cleanup_stale"))
        return
    if _snapshot_cleanup_add_cards_is_open():
        showInfo(_t("root_pdf_snapshot_cleanup_close_add"))
        return

    deleted_pdfs = 0
    deleted_videos = 0
    errors: list[str] = []

    for fname in orphan_pdfs:
        fpath = os.path.join(pdf_dir, fname)
        try:
            os.remove(fpath)
            deleted_pdfs += 1
        except OSError as e:
            errors.append(f"PDF {fname}: {e}")

    for fname in orphan_videos:
        fpath = os.path.join(videos_dir, fname)
        try:
            os.remove(fpath)
            deleted_videos += 1
        except OSError as e:
            errors.append(f"Video {fname}: {e}")

    try:
        pruned_counts = _prune_stale_progress_rows()
    except Exception as e:
        pruned_counts = {"pdf_progress": 0, "video_progress": 0, "web_progress": 0}
        errors.append(_t("root_cleanup_rows_error", error=e))
    try:
        pruned_text_index_counts = _prune_stale_document_text_index_rows()
    except Exception as e:
        pruned_text_index_counts = {
            "pdf_text_index": 0,
            "epub_text_index": 0,
            "document_text_index_total": 0,
        }
        errors.append(_t("root_cleanup_index_error", error=e))
    try:
        pruned_ocr_counts = _prune_stale_ocr_rows()
    except Exception as e:
        pruned_ocr_counts = {
            "note_ocr_index_missing_note": 0,
            "note_ocr_index_missing_card": 0,
            "note_ocr_index_total": 0,
        }
        errors.append(_t("root_cleanup_cache_error", error=e))

    summary = [
        _t("root_cleanup_deleted_pdfs", deleted=deleted_pdfs, total=len(orphan_pdfs)),
        _t("root_cleanup_deleted_videos", deleted=deleted_videos, total=len(orphan_videos)),
    ]
    pruned_summary = _format_pruned_progress_summary(pruned_counts)
    if pruned_summary:
        summary.append("")
        summary.append(pruned_summary)
    pruned_text_index_summary = _format_pruned_document_text_index_summary(pruned_text_index_counts)
    if pruned_text_index_summary:
        summary.append("")
        summary.append(pruned_text_index_summary)
    pruned_ocr_summary = _format_pruned_ocr_summary(pruned_ocr_counts)
    if pruned_ocr_summary:
        summary.append("")
        summary.append(pruned_ocr_summary)
    if total_bytes > 0:
        summary.append("")
        summary.append(_t("root_cleanup_recovered_space", size=total_str))
    if errors:
        summary.append("")
        summary.append(_t("root_pdf_reindex_errors", count=len(errors)))
        summary.extend([f"• {e}" for e in errors[:20]])
        if len(errors) > 20:
            summary.append("• " + _t("root_more_failures", count=len(errors) - 20))

    if not unused_image_preview.filenames:
        showInfo("\n".join(summary))
        return

    def remove_unused_images(col):
        if col is not collection or profile != _active_profile():
            raise RuntimeError(_t("root_unused_images_cleanup_stale"))
        return _pdf_snapshot_cleanup_mod.trash_unused_attached_images(
            col,
            unused_image_preview.filenames,
            protected_fields=_snapshot_cleanup_draft_fields(profile),
            empty_changes_factory=OpChanges,
        )

    def unused_images_removed(result) -> None:
        if profile != _active_profile() or collection is not mw.col:
            return
        summary.append("")
        summary.append(
            _t(
                "root_unused_images_cleanup_complete",
                count=len(result.filenames),
                size=format_size(result.total_bytes),
            )
        )
        showInfo("\n".join(summary))

    def unused_images_failed(exc: Exception) -> None:
        if profile != _active_profile() or collection is not mw.col:
            return
        summary.append("")
        summary.append(_t("root_unused_images_cleanup_failed", error=exc))
        showInfo("\n".join(summary))

    (
        CollectionOp(mw, remove_unused_images)
        .success(unused_images_removed)
        .failure(unused_images_failed)
        .run_in_background()
    )


def _save_settings_with_language_pack(cfg: dict, pending_pack: dict | None, profile: str) -> None:
    """Restore a staged language pack if the settings write fails."""
    previous = None
    if pending_pack is not None:
        previous = _language_packs.load_pack(_ADDON_DIR, profile, pending_pack["locale"])
    try:
        if pending_pack is not None:
            _language_packs.save_pack(_ADDON_DIR, profile, pending_pack)
        _save_addon_config(mw.addonManager, __name__, cfg)
    except Exception:
        if pending_pack is not None:
            if previous is None:
                _language_packs.delete_pack(_ADDON_DIR, profile, pending_pack["locale"])
            else:
                _language_packs.save_pack(_ADDON_DIR, profile, previous)
        raise


def openSettingsFunction() -> None:
    settings_profile = _current_profile_name()
    cfg = copy.deepcopy(_load_addon_config(mw.addonManager, __name__))
    previous_priority_direction = configured_priority_lower_is_more_important(cfg)
    note_type_names = sorted(m.name for m in mw.col.models.all_names_and_ids())
    dlg = IncrementoSettingsDialog(
        cfg.get("shortcuts") or {},
        current_ui_language=cfg.get("ui_language", "auto"),
        language_pack_context=(_ADDON_DIR, settings_profile),
        note_type_names=note_type_names,
        current_extract_notetype=_add_card_dock_mod.configured_extract_notetype_name(cfg),
        current_extract_priority=_add_card_dock_mod.configured_extract_priority(cfg),
        current_extract_priority_multiplier=_add_card_dock_mod.configured_extract_priority_multiplier(cfg),
        current_extract_default_type=_add_card_dock_mod.configured_extract_default_type(cfg),
        current_extract_copy_source_tags=_add_card_dock_mod.configured_extract_copy_source_tags(cfg),
        current_extract_highlight_when_extracting=_pdf_dock_mod.configured_highlight_when_extracting(cfg),
        current_pdf_show_highlight_delete_buttons=_pdf_dock_mod.configured_pdf_show_highlight_delete_buttons(cfg),
        current_reader_default_highlight_color=_pdf_dock_mod.configured_reader_default_highlight_color(cfg, settings_profile),
        current_pdf_highlight_extract_field=_pdf_dock_mod.configured_pdf_highlight_extract_field(cfg),
        current_pdf_snapshot_auto_field_enabled=_pdf_dock_mod.configured_pdf_snapshot_auto_field_enabled(cfg),
        current_pdf_link_hover_preview_enabled=bool(cfg.get("pdf_link_hover_preview_enabled", True)),
        current_pdf_context_rows=_pdf_dock_mod.configured_pdf_context_rows(cfg),
        current_pdf_citation_page_numbering=_pdf_dock_mod.configured_pdf_citation_page_numbering(cfg),
        extract_source_links=_add_card_dock_mod.configured_extract_source_links(cfg),
        current_priority_lower_is_more_important=configured_priority_lower_is_more_important(cfg),
        current_show_priority_dialog_after_answer=configured_show_priority_dialog_after_answer(cfg),
        current_reviewer_priority_badge_card_types=configured_reviewer_priority_badge_card_types(cfg),
        current_reviewer_button_visibility=configured_reviewer_button_visibility(cfg),
        current_reviewer_button_group_visible=configured_reviewer_button_group_visible(cfg),
        current_button_hover_help=cfg["button_hover_help"],
        current_reviewer_parent_context_enabled=configured_reviewer_parent_context_enabled(cfg),
        current_study_workspace_enabled=cfg['study_workspace_enabled'],
        current_workspace_restore_last_session=cfg['workspace_restore_last_session'],
        current_bookshelf_caption_fields=cfg['bookshelf_caption_fields'],
        current_show_incremento_fields=configured_show_incremento_fields(cfg),
        current_day_end_time=cfg.get("day_end_time", "04:00"),
        current_remember_browser_card_scroll=configured_remember_browser_card_scroll(cfg),
        current_pdf_scroll_to_top_on_page_change=_pdf_dock_mod.configured_scroll_to_top_on_page_change(cfg),
        current_pdf_default_appearance=_pdf_dock_mod.configured_pdf_default_appearance(cfg),
        current_pdf_link_preview_zoom=_pdf_dock_mod.configured_pdf_link_preview_zoom(cfg, settings_profile),
        current_pdf_force_default_appearance=_pdf_dock_mod.configured_pdf_force_default_appearance(cfg),
        current_pdf_focus_mode=_pdf_dock_mod.configured_pdf_focus_mode(cfg),
        current_epub_focus_mode=_epub_dock_mod.configured_epub_focus_mode(cfg),
        current_prefer_web_card_resume_in_original_page=configured_prefer_web_card_resume_in_original_page(cfg),
        current_track_web_window_with_extension=configured_track_web_window_with_extension(cfg),
        current_companion_browser=configured_companion_browser(cfg),
        current_mcp_enabled=cfg.get("mcp_enabled", False),
        current_mcp_allow_writes=cfg.get("mcp_allow_writes", False),
        current_web_search_engine=cfg.get("web_search_engine", "google"),
        current_search_remember_logins=cfg.get("search_remember_logins", False),
        current_use_fail_pass_on_items=_configured_use_fail_pass_on_items(cfg),
        current_learning_leech_enabled=cfg["learning_leech_enabled"],
        current_learning_leech_threshold=cfg["learning_leech_threshold"],
        current_learning_leech_tag=cfg["learning_leech_tag"],
        current_item_skip_enabled=_configured_item_skip_enabled(cfg),
        current_item_skip_minutes=_configured_item_skip_minutes(cfg),
        current_auto_timer_enabled=_timer_mod.configured_auto_timer_enabled(cfg),
        current_auto_timer_card_types=_timer_mod.configured_auto_timer_card_types(cfg),
        current_auto_timer_tags=_timer_mod.configured_auto_timer_tags(cfg),
        current_auto_timer_minutes=_timer_mod.configured_auto_timer_minutes(cfg),
        current_timer_completion_beep=_timer_mod.configured_timer_completion_beep_enabled(cfg),
        current_reading_reminder_minutes=cfg.get("reading_reminder_minutes", 0),
        current_card_reminder_seconds=cfg.get("card_reminder_seconds", 0),
        current_card_reminder_note_types=cfg.get("card_reminder_note_types", []),
        current_topic_card_types=_configured_topic_card_types(cfg),
        current_topic_card_tags=_configured_topic_card_tags(cfg),
        current_default_topic_a_factor=_configured_default_topic_a_factor(cfg),
        current_topic_more_adjustment_percent=_configured_topic_more_adjustment_percent(cfg),
        current_topic_less_adjustment_percent=_configured_topic_less_adjustment_percent(cfg),
        current_topic_maximum_interval_days=_configured_topic_maximum_interval_days(cfg),
        current_topic_done_tag=_configured_topic_done_tag(cfg),
        current_add_card_topic_tags=_add_card_dock_mod.configured_add_card_topic_tags(cfg),
        current_add_card_item_tags=_add_card_dock_mod.configured_add_card_item_tags(cfg),
        current_auto_create_topics_deck=configured_auto_create_topics_deck(cfg),
        current_auto_create_topics_deck_profiles=configured_auto_create_topics_deck_profiles(cfg),
        available_profile_names=_available_profile_names(),
        current_topic_postpone_enabled=_configured_topic_postpone_enabled(cfg),
        current_topic_postpone_mode=cfg.get("topic_postpone_mode", "timed"),
        current_topic_postpone_minutes=cfg.get("topic_postpone_minutes", 30),
        current_writing_wrap_enabled=_writing_dock_mod.configured_writing_wrap_enabled(cfg),
        current_writing_focus_mode=_writing_dock_mod.configured_writing_focus_mode(cfg),
        current_writing_preview_visible=_writing_dock_mod.configured_writing_preview_visible(cfg),
        current_writing_highlight_current_line=_writing_dock_mod.configured_writing_highlight_current_line(cfg),
        current_writing_restore_bookmark=_writing_dock_mod.configured_writing_restore_bookmark(cfg),
        current_writing_backups_enabled=_writing_dock_mod.configured_writing_backups_enabled(cfg),
        current_writing_backup_tiers=_writing_dock_mod.configured_writing_backup_tiers(cfg),
        current_writing_progress_visible=_writing_dock_mod.configured_writing_progress_visible(cfg),
        current_writing_progress_default_scope=_writing_dock_mod.configured_writing_progress_default_scope(cfg),
        current_writing_word_count_mode=_writing_dock_mod.configured_writing_word_count_mode(cfg),
        current_custom_schedule_default_mode=_configured_custom_schedule_default_mode(cfg),
        current_custom_schedule_presets=_configured_custom_schedule_presets(cfg),
        open_database_editor_callback=_open_database_editor,
        parent=mw,
    )
    if not dlg.exec():
        return

    if settings_profile != _current_profile_name():
        showInfo(_t("settings_language_profile_changed"))
        return

    # Reader controls and study layouts are saved directly, independently of Settings.
    latest_reader_config = _load_addon_config(mw.addonManager, __name__)
    for reader_preference in ('pdf_toolbar_by_profile', 'pdf_controls_collapsed_by_profile', 'epub_controls_collapsed_by_profile',
                              'bookshelf_sort_by_profile', 'bookshelf_list_order_by_profile',
                              'bookshelf_selected_list_by_profile',
                              'bookshelf_reading_queue_by_profile',
                              'study_layout_by_profile', 'workspace_layouts', 'workspace_last_sessions',
                              'reader_default_highlight_color_by_profile', 'pdf_link_preview_size_by_profile'):
        cfg[reader_preference] = copy.deepcopy(latest_reader_config.get(reader_preference, {}))
    if dlg.reader_default_highlight_color_changed:
        cfg['reader_default_highlight_color_by_profile'][settings_profile] = dlg.reader_default_highlight_color
    cfg['bookshelf_caption_fields'] = (dlg.bookshelf_caption_fields if dlg.bookshelf_caption_fields_changed
                                      else latest_reader_config['bookshelf_caption_fields'])
    cfg["ui_language"] = dlg.ui_language
    cfg["shortcuts"] = dlg.shortcuts_map
    cfg["extract_notetype"] = dlg.extract_notetype_name
    cfg["extract_priority"] = dlg.extract_priority
    cfg["extract_priority_multiplier"] = dlg.extract_priority_multiplier
    extract_default_type_changed = (
        _add_card_dock_mod.configured_extract_default_type(cfg) != dlg.extract_default_type
    )
    cfg["extract_default_type"] = dlg.extract_default_type
    cfg.pop("extract_mark_topic", None)
    cfg["extract_copy_source_tags"] = dlg.extract_copy_source_tags
    cfg["highlight_when_extracting"] = dlg.extract_highlight_when_extracting
    cfg["pdf_show_highlight_delete_buttons"] = dlg.pdf_show_highlight_delete_buttons
    cfg["pdf_highlight_extract_field"] = dlg.pdf_highlight_extract_field
    cfg["pdf_snapshot_auto_field_enabled"] = dlg.pdf_snapshot_auto_field_enabled
    cfg["pdf_link_hover_preview_enabled"] = dlg.pdf_link_hover_preview_enabled
    cfg["pdf_context_rows"] = dlg.pdf_context_rows
    cfg["pdf_citation_page_numbering"] = dlg.pdf_citation_page_numbering
    cfg["extract_source_links"] = dlg.extract_source_links
    cfg["priority_lower_is_more_important"] = dlg.priority_lower_is_more_important
    cfg["show_priority_dialog_after_answer"] = dlg.show_priority_dialog_after_answer
    cfg["reviewer_priority_badge_card_types"] = dlg.reviewer_priority_badge_card_types
    visibility = dict(cfg.get("reviewer_button_visibility") or {})
    visibility.update(dlg.reviewer_button_visibility)
    cfg["reviewer_button_visibility"] = visibility
    cfg["reviewer_button_group_visible"] = dlg.reviewer_button_group_visible
    cfg["button_hover_help"] = dlg.button_hover_help
    cfg["reviewer_parent_context_enabled"] = dlg.reviewer_parent_context_enabled
    cfg['study_workspace_enabled'] = dlg.study_workspace_enabled
    cfg['workspace_restore_last_session'] = dlg.workspace_restore_last_session
    cfg["show_incremento_fields"] = dlg.show_incremento_fields
    cfg["day_end_time"] = dlg.day_end_time
    cfg["remember_browser_card_scroll"] = dlg.remember_browser_card_scroll
    cfg["pdf_scroll_to_top_on_page_change"] = dlg.pdf_scroll_to_top_on_page_change
    cfg["pdf_default_appearance"] = dlg.pdf_default_appearance
    cfg["pdf_link_preview_zoom_by_profile"][settings_profile] = dlg.pdf_link_preview_zoom
    cfg["pdf_force_default_appearance"] = dlg.pdf_force_default_appearance
    cfg["pdf_focus_mode"] = dlg.pdf_focus_mode
    cfg["epub_focus_mode"] = dlg.epub_focus_mode
    cfg["prefer_web_card_resume_in_original_page"] = dlg.prefer_web_card_resume_in_original_page
    cfg["track_web_window_with_extension"] = dlg.track_web_window_with_extension
    cfg["companion_browser"] = dlg.companion_browser
    cfg["mcp_enabled"] = dlg.mcp_enabled
    cfg["mcp_allow_writes"] = dlg.mcp_allow_writes
    cfg["web_search_engine"] = dlg.web_search_engine
    cfg["search_remember_logins"] = dlg.search_remember_logins
    cfg["use_fail_pass_on_items"] = dlg.use_fail_pass_on_items
    cfg["learning_leech_enabled"] = dlg.learning_leech_enabled
    cfg["learning_leech_threshold"] = dlg.learning_leech_threshold
    cfg["learning_leech_tag"] = dlg.learning_leech_tag
    cfg["item_skip_enabled"] = dlg.item_skip_enabled
    cfg["item_skip_minutes"] = dlg.item_skip_minutes
    cfg["auto_timer_enabled"] = dlg.auto_timer_enabled
    cfg["auto_timer_card_types"] = dlg.auto_timer_card_types
    cfg["auto_timer_tags"] = dlg.auto_timer_tags
    cfg["auto_timer_minutes"] = dlg.auto_timer_minutes
    cfg["timer_completion_beep"] = dlg.timer_completion_beep
    cfg["reading_reminder_minutes"] = dlg.reading_reminder_minutes
    cfg["card_reminder_seconds"] = dlg.card_reminder_seconds
    cfg["card_reminder_note_types"] = dlg.card_reminder_note_types
    cfg["topic_card_types"] = dlg.topic_card_types
    cfg["topic_card_tags"] = dlg.topic_card_tags
    cfg["default_topic_a_factor"] = dlg.default_topic_a_factor
    cfg["topic_more_adjustment_percent"] = dlg.topic_more_adjustment_percent
    cfg["topic_less_adjustment_percent"] = dlg.topic_less_adjustment_percent
    cfg["topic_maximum_interval_days"] = dlg.topic_maximum_interval_days
    cfg["topic_done_tag"] = dlg.topic_done_tag
    cfg["add_card_topic_tags"] = dlg.add_card_topic_tags
    cfg["add_card_item_tags"] = dlg.add_card_item_tags
    cfg["auto_create_topics_deck"] = dlg.auto_create_topics_deck
    cfg["auto_create_topics_deck_profiles"] = dlg.auto_create_topics_deck_profiles
    cfg["topic_postpone_enabled"] = dlg.topic_postpone_enabled
    cfg["topic_postpone_mode"] = dlg.topic_postpone_mode
    cfg["topic_postpone_minutes"] = dlg.topic_postpone_minutes
    cfg["writing_wrap_enabled"] = dlg.writing_wrap_enabled
    cfg["writing_focus_mode"] = dlg.writing_focus_mode
    cfg["writing_preview_visible"] = dlg.writing_preview_visible
    cfg["writing_highlight_current_line"] = dlg.writing_highlight_current_line
    cfg["writing_restore_bookmark"] = dlg.writing_restore_bookmark
    cfg["writing_backups_enabled"] = dlg.writing_backups_enabled
    cfg["writing_backup_tiers"] = dlg.writing_backup_tiers
    cfg["writing_progress_visible"] = dlg.writing_progress_visible
    cfg["writing_progress_default_scope"] = dlg.writing_progress_default_scope
    cfg["writing_word_count_mode"] = dlg.writing_word_count_mode
    cfg["custom_schedule_default_mode"] = dlg.custom_schedule_default_mode
    cfg["custom_schedule_presets"] = dlg.custom_schedule_presets
    try:
        _save_settings_with_language_pack(cfg, dlg.pending_language_pack, settings_profile)
    except Exception:
        showInfo(_t("settings_save_failed"))
        return
    _reading_timer.set_reminder_minutes(dlg.reading_reminder_minutes)
    _timer_mod.configure_card_timer(cfg)
    default_color = _pdf_dock_mod.configured_reader_default_highlight_color(cfg, settings_profile)
    _study_workspace_mod.apply_settings(cfg)
    _pdf_dock_mod.refresh_default_highlight_color(settings_profile, default_color)
    _epub_dock_mod.refresh_default_highlight_color(settings_profile, default_color)
    _configure_companion_browser(cfg)
    _mcp_controller.configure()
    _selection_search_mod.configure_search(cfg)
    if extract_default_type_changed:
        _add_card_dock_mod.set_current_extract_options(
            mark_topic=dlg.extract_default_type == "topic",
            mark_item=dlg.extract_default_type == "item",
        )
    try:
        if mw.state == "deckBrowser":
            mw.deckBrowser.refresh()
    except Exception:
        pass
    _sync_reviewer_priority_badge()
    _apply_shortcuts_from_config()
    if mw.state == "review" and getattr(mw, "reviewer", None) is not None:
        _sync_reviewer_extract_button(mw.reviewer)
        _reviewer_parent_context_mod.reviewer_shown()
    try:
        if _web_dock_mod._runtime.dock is not None:
            checked = bool(dlg.track_web_window_with_extension)
            _web_dock_mod._runtime.track_window_with_extension = checked
            _web_dock_mod._runtime.dock._track_cb.setChecked(checked)
    except Exception:
        pass
    _pdf_dock_mod.apply_pdf_focus_preference(cfg)
    _epub_dock_mod.apply_epub_focus_preference(cfg)
    try:
        _pdf_dock_mod._pdf_dock._view.page().runJavaScript(
            f"window.incrementoSetAutoHighlightOnExtract && window.incrementoSetAutoHighlightOnExtract({json.dumps(dlg.extract_highlight_when_extracting)});"
        )
    except Exception:
        pass
    try:
        _pdf_dock_mod._pdf_dock._view.page().runJavaScript(
            "window.incrementoSetPdfHighlightDeleteButtons && "
            f"window.incrementoSetPdfHighlightDeleteButtons({json.dumps(dlg.pdf_show_highlight_delete_buttons)});"
        )
    except Exception:
        pass
    try:
        _pdf_dock_mod._pdf_dock._view.page().runJavaScript(
            f"window.incrementoSetScrollToTopOnPageChange && window.incrementoSetScrollToTopOnPageChange({json.dumps(dlg.pdf_scroll_to_top_on_page_change)});"
        )
    except Exception:
        pass
    try:
        resolved_pdf_appearance = _pdf_dock_mod.resolved_current_pdf_appearance(cfg)
        _pdf_dock_mod._pdf_dock._view.page().runJavaScript(
            "window.incrementoSetPdfAppearanceMode && "
            f"window.incrementoSetPdfAppearanceMode({json.dumps(resolved_pdf_appearance)});"
        )
    except Exception:
        pass
    try:
        _pdf_dock_mod._pdf_dock._view.page().runJavaScript(
            "window.incrementoSetPdfLinkPreviewZoom && "
            f"window.incrementoSetPdfLinkPreviewZoom({json.dumps(dlg.pdf_link_preview_zoom)});"
        )
    except Exception:
        pass
    try:
        if getattr(_epub_dock_mod, "_epub_dock", None) is not None:
            _epub_dock_mod._epub_dock._highlight_extract_cb.blockSignals(True)
            _epub_dock_mod._epub_dock._highlight_extract_cb.setChecked(
                bool(dlg.extract_highlight_when_extracting)
            )
            _epub_dock_mod._epub_dock._highlight_extract_cb.blockSignals(False)
            _epub_dock_mod._epub_dock._view.page().runJavaScript(
                f"window.incrementoSetAutoHighlightOnExtract && window.incrementoSetAutoHighlightOnExtract({json.dumps(dlg.extract_highlight_when_extracting)});"
            )
    except Exception:
        pass
    _pdf_dock_mod.apply_pdf_button_hints(cfg)
    _pdf_reference_workspace_mod.refresh_button_hints(settings_profile, cfg)
    _epub_dock_mod.apply_epub_button_hints(cfg)
    _refresh_open_editor_button_hints(cfg["button_hover_help"])
    _add_card_dock_mod.refresh_add_card_dock_controls()
    if dlg.priority_lower_is_more_important != previous_priority_direction:
        from aqt.utils import askUser

        direction_label = (
            _t("root_settings_priority_lower")
            if dlg.priority_lower_is_more_important
            else _t("root_settings_priority_higher")
        )
        if askUser(
            "\n".join(
                [
                    _t("root_settings_priority_changed"),
                    _t("root_settings_priority_direction", direction=direction_label),
                    "",
                    _t("root_settings_priority_invert_question"),
                    _t("root_settings_priority_invert_detail"),
                    _t("root_settings_priority_invert_example"),
                ]
            ),
            title=_t("root_settings_priority_invert_title"),
        ):
            try:
                updated = invert_all_priorities(_ADDON_DIR, _active_profile())
            except Exception as exc:
                showInfo(_t("root_settings_priority_invert_failed", error=exc))
            else:
                tooltip(_tn("root_settings_priority_inverted", updated))
                return
    tooltip(_t("root_settings_updated"))


def _open_database_editor() -> None:
    from .frontend.sqlite_editor_dialog import SQLiteEditorDialog

    profile = _active_profile()
    collection = mw.col
    generation = _profile_generation

    def ready(future):
        if _profile_generation != generation or profile != _active_profile() or mw.col is not collection:
            return
        try:
            checkpoint = future.result()
        except Exception as exc:
            showInfo(_t("root_database_editor_failed", error=exc))
            return
        dialog = SQLiteEditorDialog(_ADDON_DIR, profile, checkpoint_info=checkpoint, parent=mw)
        try:
            dialog.exec()
        finally:
            dialog.deleteLater()

    mw.taskman.with_progress(
        lambda: create_database_checkpoint(_ADDON_DIR, profile, label="sqlite_editor"),
        ready, parent=mw, label=_t("root_database_checkpoint_progress"), uses_collection=False,
    )


def openAboutFunction() -> None:
    points = "".join(f"<li>{_html_escape(_t(key))}</li>" for key in (
        "root_about_add_review",
        "root_about_open_docks",
        "root_about_extract",
        "root_about_track",
        "root_about_chrome_extension",
    ))
    showInfo(
        f"<h2>Incremento</h2>"
        f"<p><b>{_html_escape(_t('root_about_author'))}</b> Paulo Baskovic</p>"
        f"<p>{_html_escape(_t('root_about_intro'))}</p>"
        f"<p><b>{_html_escape(_t('root_about_general_info'))}</b></p>"
        f"<ul>{points}</ul>"
        f"<p><b>{_html_escape(_t('root_about_disclaimer_label'))}</b> {_html_escape(_t('root_about_disclaimer'))}</p>"
        f"<p><b>{_html_escape(_t('root_about_license_label'))}</b> {_html_escape(_t('root_about_license'))}</p>"
        f"<p><b>🙏 {_html_escape(_t('root_about_credits_label'))}</b></p>"
        f"<p>{_html_escape(_t('root_about_credits', name='Ameen Shokoya'))} 🧪 💡</p>"
    )


def _retranslate_incremento_menu() -> None:
    """Refresh existing actions on profile changes without duplicating shortcuts."""
    if _menu is None:
        return

    def visit(menu):
        for action in [menu.menuAction(), *menu.actions()]:
            key = action.property("incremento_translation_key")
            if key:
                action.setText(_t(key))
        for action in menu.actions():
            if action.menu() is not None:
                visit(action.menu())

    visit(_menu)


def _ensure_settings_menu_action() -> None:
    if _menu is None:
        return
    for act in _menu.actions():
        if act.objectName() == "incremento_open_settings":
            return

    action = QAction(_t("root_menu_settings"), mw)
    action.setProperty("incremento_translation_key", "root_menu_settings")
    action.setObjectName("incremento_open_settings")
    action.setMenuRole(QAction.MenuRole.NoRole)
    qconnect(action.triggered, openSettingsFunction)

    inserted = False
    for act in _menu.actions():
        if act.isSeparator():
            _menu.insertAction(act, action)
            inserted = True
            break
    if not inserted:
        _menu.addAction(action)

    _register_shortcut_action("open_settings", action)
    _apply_shortcuts_from_config()


# ── Incremento top-level menu ─────────────────────────────────────────────────

def _build_incremento_menu() -> None:
    """Build and attach the Incremento menu, or re-attach it if Anki removed it."""
    global _menu, _timerToggleAction

    menubar = mw.menuBar()
    if menubar is None:
        return

    # Already attached — nothing to do.
    for act in menubar.actions():
        if act.objectName() == "incremento_menu":
            _menu = act.menu()
            menubar.update()
            return

    _menu = QMenu(_t("root_menu_incremento"), menubar)
    _menu.setProperty("incrementoButtonHints", True)
    _menu.menuAction().setProperty("incremento_translation_key", "root_menu_incremento")
    _menu.menuAction().setObjectName("incremento_menu")
    menubar.addMenu(_menu)

    _startAction = QAction(_t("root_menu_start_learning"), mw)
    _startAction.setProperty("incremento_translation_key", "root_menu_start_learning")
    qconnect(_startAction.triggered, learnFunction)
    _menu.addAction(_startAction)
    _register_shortcut_action("start_learning", _startAction)

    _commandPaletteAction = QAction(_t("root_menu_command_palette"), mw)
    _commandPaletteAction.setProperty("incremento_translation_key", "root_menu_command_palette")
    qconnect(_commandPaletteAction.triggered, _open_command_palette)
    _menu.addAction(_commandPaletteAction)
    _register_shortcut_action("command_palette", _commandPaletteAction)

    _activityCenterAction = QAction(_t("root_menu_activity_center"), mw)
    _activityCenterAction.setProperty("incremento_translation_key", "root_menu_activity_center")
    qconnect(_activityCenterAction.triggered, _open_activity_center)
    _menu.addAction(_activityCenterAction)
    add_workspace_menu(_menu, _workspace_layouts, _open_writing_beside, open_pdf=_open_pdf_workspace_window,
                       register_action=_register_shortcut_action, open_content=_choose_workspace_tab_content)
    _register_shortcut_action("activity_center", _activityCenterAction)

    _settingsAction = QAction(_t("root_menu_settings"), mw)
    _settingsAction.setProperty("incremento_translation_key", "root_menu_settings")
    _settingsAction.setObjectName("incremento_open_settings")
    _settingsAction.setMenuRole(QAction.MenuRole.NoRole)
    qconnect(_settingsAction.triggered, openSettingsFunction)
    _menu.addAction(_settingsAction)
    _register_shortcut_action("open_settings", _settingsAction)

    _aboutAction = QAction(_t("root_menu_about"), mw)
    _aboutAction.setProperty("incremento_translation_key", "root_menu_about")
    _aboutAction.setMenuRole(QAction.MenuRole.NoRole)
    qconnect(_aboutAction.triggered, openAboutFunction)
    _menu.addAction(_aboutAction)

    _gettingStartedAction = QAction(_t("root_menu_getting_started"), mw)
    _gettingStartedAction.setProperty("incremento_translation_key", "root_menu_getting_started")
    _gettingStartedAction.setMenuRole(QAction.MenuRole.NoRole)
    qconnect(
        _gettingStartedAction.triggered,
        lambda _checked=False: _show_incremento_onboarding(force=True),
    )
    _menu.addAction(_gettingStartedAction)
    _register_shortcut_action("getting_started", _gettingStartedAction)

    _menu.addSeparator()

    _addContentMenu = QMenu(_t("root_menu_add_content"), _menu)
    _addContentMenu.menuAction().setProperty("incremento_translation_key", "root_menu_add_content")
    _menu.addMenu(_addContentMenu)

    _addPdfAction = QAction(_t("root_menu_add_pdf"), mw)
    _addPdfAction.setProperty("incremento_translation_key", "root_menu_add_pdf")
    qconnect(_addPdfAction.triggered, addPdfFunction)
    _addContentMenu.addAction(_addPdfAction)
    _register_shortcut_action("add_pdf", _addPdfAction)

    _addEpubAction = QAction(_t("root_menu_add_epub"), mw)
    _addEpubAction.setProperty("incremento_translation_key", "root_menu_add_epub")
    qconnect(_addEpubAction.triggered, addEpubFunction)
    _addContentMenu.addAction(_addEpubAction)
    _register_shortcut_action("add_epub", _addEpubAction)

    _addMarkdownDocumentAction = QAction(_t("root_menu_add_markdown_document"), mw)
    _addMarkdownDocumentAction.setProperty("incremento_translation_key", "root_menu_add_markdown_document")
    qconnect(_addMarkdownDocumentAction.triggered, addMarkdownDocumentFunction)
    _addContentMenu.addAction(_addMarkdownDocumentAction)
    _register_shortcut_action("add_markdown_document", _addMarkdownDocumentAction)

    _editMarkdownDocumentAction = QAction(_t("root_menu_edit_markdown_document"), mw)
    _editMarkdownDocumentAction.setProperty("incremento_translation_key", "root_menu_edit_markdown_document")
    qconnect(_editMarkdownDocumentAction.triggered, _epub_dock_mod.edit_current_markdown_document)
    _menu.addAction(_editMarkdownDocumentAction)
    _register_shortcut_action("edit_markdown_document", _editMarkdownDocumentAction)

    _addWebpageDocumentAction = QAction(_t("imports_webpage_document"), mw)
    _addWebpageDocumentAction.setProperty("incremento_translation_key", "imports_webpage_document")
    qconnect(_addWebpageDocumentAction.triggered, addWebpageDocumentFunction)
    _addContentMenu.addAction(_addWebpageDocumentAction)
    _register_shortcut_action("add_webpage_document", _addWebpageDocumentAction)

    _exportMarkdownDocumentAction = QAction(_t("imports_export_document"), mw)
    _exportMarkdownDocumentAction.setProperty("incremento_translation_key", "imports_export_document")
    qconnect(_exportMarkdownDocumentAction.triggered, _epub_dock_mod.export_current_markdown_document)
    _menu.addAction(_exportMarkdownDocumentAction)
    _register_shortcut_action("export_markdown_document", _exportMarkdownDocumentAction)

    _addWebpageAction = QAction(_t("root_menu_webpage_to_pdf"), mw)
    _addWebpageAction.setProperty("incremento_translation_key", "root_menu_webpage_to_pdf")
    qconnect(_addWebpageAction.triggered, addWebpageFunction)
    _addContentMenu.addAction(_addWebpageAction)
    _register_shortcut_action("webpage_to_pdf", _addWebpageAction)

    _addAudioAction = QAction(_t("root_menu_add_audio"), mw)
    _addAudioAction.setProperty("incremento_translation_key", "root_menu_add_audio")
    qconnect(_addAudioAction.triggered, addAudioFunction)
    _addContentMenu.addAction(_addAudioAction)
    _register_shortcut_action("add_audio", _addAudioAction)

    _addVideoAction = QAction(_t("root_menu_add_video"), mw)
    _addVideoAction.setProperty("incremento_translation_key", "root_menu_add_video")
    qconnect(_addVideoAction.triggered, addVideoFunction)
    _addContentMenu.addAction(_addVideoAction)
    _register_shortcut_action("youtube_video", _addVideoAction)

    _addWritingAction = QAction(_t("root_menu_add_markdown"), mw)
    _addWritingAction.setProperty("incremento_translation_key", "root_menu_add_markdown")
    qconnect(_addWritingAction.triggered, addWritingFunction)
    _addContentMenu.addAction(_addWritingAction)
    _register_shortcut_action("add_writing", _addWritingAction)

    _addWebAction = QAction(_t("root_menu_web_page"), mw)
    _addWebAction.setProperty("incremento_translation_key", "root_menu_web_page")
    qconnect(_addWebAction.triggered, _web_dock_mod.add_web_function)
    _addContentMenu.addAction(_addWebAction)
    _register_shortcut_action("add_web_page", _addWebAction)

    _addLocalFileAction = QAction(_t("root_menu_add_local_file"), mw)
    _addLocalFileAction.setProperty("incremento_translation_key", "root_menu_add_local_file")
    qconnect(_addLocalFileAction.triggered, addLocalFileFunction)
    _addContentMenu.addAction(_addLocalFileAction)
    _register_shortcut_action("add_local_file", _addLocalFileAction)

    _downloadCurrentVideoAction = QAction(_t("root_menu_download_video"), mw)
    _downloadCurrentVideoAction.setProperty("incremento_translation_key", "root_menu_download_video")
    qconnect(
        _downloadCurrentVideoAction.triggered,
        lambda _checked=False: _download_current_reviewer_video_locally(),
    )
    _menu.addAction(_downloadCurrentVideoAction)
    _register_shortcut_action("download_current_video", _downloadCurrentVideoAction)

    _configureCurrentVideoCaptionsAction = QAction(_t("root_menu_configure_captions"), mw)
    # Qt can merge “Configure…” into Anki’s Preferences on macOS.
    _configureCurrentVideoCaptionsAction.setMenuRole(QAction.MenuRole.NoRole)
    _configureCurrentVideoCaptionsAction.setProperty("incremento_translation_key", "root_menu_configure_captions")
    qconnect(
        _configureCurrentVideoCaptionsAction.triggered,
        lambda _checked=False: _configure_current_reviewer_video_captions(),
    )
    _menu.addAction(_configureCurrentVideoCaptionsAction)
    _register_shortcut_action("configure_current_video_captions", _configureCurrentVideoCaptionsAction)

    _knowledgeTreeAction = QAction(_t("root_menu_open_knowledge_tree"), mw)
    _knowledgeTreeAction.setProperty("incremento_translation_key", "root_menu_open_knowledge_tree")
    qconnect(_knowledgeTreeAction.triggered, lambda _checked=False: _open_knowledge_tree())
    _menu.addAction(_knowledgeTreeAction)
    _register_shortcut_action("open_knowledge_tree", _knowledgeTreeAction)

    _revealCurrentTreeAction = QAction(_t("root_menu_reveal_current_tree"), mw)
    _revealCurrentTreeAction.setProperty("incremento_translation_key", "root_menu_reveal_current_tree")
    qconnect(
        _revealCurrentTreeAction.triggered,
        lambda _checked=False: _reveal_current_card_in_knowledge_tree(),
    )
    _menu.addAction(_revealCurrentTreeAction)
    _register_shortcut_action("reveal_current_knowledge_tree", _revealCurrentTreeAction)

    _goToParentTreeAction = QAction(_t("root_menu_go_parent_tree"), mw)
    _goToParentTreeAction.setProperty("incremento_translation_key", "root_menu_go_parent_tree")
    qconnect(
        _goToParentTreeAction.triggered,
        lambda _checked=False: _go_to_parent_in_knowledge_tree(),
    )
    _menu.addAction(_goToParentTreeAction)
    _register_shortcut_action("go_to_parent_knowledge_tree", _goToParentTreeAction)
    _study_workspace_mod.register_tree_navigation(
        invoke_action=_invoke_shortcut_action,
        reveal_card=lambda card_id: _open_knowledge_tree(select_card_id=card_id),
    )

    _menu.addSeparator()

    _timerToggleAction = QAction(_t("root_menu_focus_timer"), mw)
    _timerToggleAction.setProperty("incremento_translation_key", "root_menu_focus_timer")
    _timerToggleAction.setCheckable(True)
    _timerToggleAction.setChecked(True)  # default; corrected by _build_timer_toolbar

    def _on_timer_toggle(checked: bool) -> None:
        if _timer_mod._timer_toolbar is not None:
            _timer_mod._timer_toolbar.setVisible(checked)
        cfg = _load_addon_config(mw.addonManager, __name__)
        cfg["show_timer"] = checked
        _save_addon_config(mw.addonManager, __name__, cfg)

    qconnect(_timerToggleAction.triggered, _on_timer_toggle)
    _menu.addAction(_timerToggleAction)
    _register_shortcut_action("toggle_focus_timer", _timerToggleAction)

    _menu.addSeparator()

    _utilsMenu = QMenu(_t("root_menu_utils"), _menu)
    _utilsMenu.menuAction().setProperty("incremento_translation_key", "root_menu_utils")
    _menu.addMenu(_utilsMenu)

    def _check_deps_manual() -> None:
        from .backend.deps import show_setup_dialog
        show_setup_dialog(mw, force=True)

    _checkDepsAction = QAction(_t("root_menu_check_deps"), mw)
    _checkDepsAction.setProperty("incremento_translation_key", "root_menu_check_deps")
    qconnect(_checkDepsAction.triggered, _check_deps_manual)
    _utilsMenu.addAction(_checkDepsAction)

    _cardFormatUpdatesAction = QAction(_t("root_menu_card_format_updates"), mw)
    _cardFormatUpdatesAction.setProperty("incremento_translation_key", "root_menu_card_format_updates")
    qconnect(
        _cardFormatUpdatesAction.triggered,
        lambda _checked=False: _show_incremento_note_type_updates(manual=True),
    )
    _utilsMenu.addAction(_cardFormatUpdatesAction)

    _utilsMenu.addSeparator()

    _importSuperMemoAction = QAction(_t("root_menu_import_supermemo"), mw)
    _importSuperMemoAction.setProperty("incremento_translation_key", "root_menu_import_supermemo")
    qconnect(_importSuperMemoAction.triggered, importSuperMemoFunction)
    _utilsMenu.addAction(_importSuperMemoAction)

    _reindexPdfTextAction = QAction(_t("root_menu_reindex_pdf_text"), mw)
    _reindexPdfTextAction.setProperty("incremento_translation_key", "root_menu_reindex_pdf_text")
    qconnect(_reindexPdfTextAction.triggered, reindexPdfTextFunction)
    _utilsMenu.addAction(_reindexPdfTextAction)

    _rebuildPdfCardContextsAction = QAction(_t("root_menu_rebuild_pdf_card_contexts"), mw)
    _rebuildPdfCardContextsAction.setProperty(
        "incremento_translation_key", "root_menu_rebuild_pdf_card_contexts"
    )
    qconnect(
        _rebuildPdfCardContextsAction.triggered,
        rebuildPdfCardContextsFunction,
    )
    _utilsMenu.addAction(_rebuildPdfCardContextsAction)

    _importNotebookCitationsAction = QAction(_t("root_menu_import_notebook_citations"), mw)
    _importNotebookCitationsAction.setProperty("incremento_translation_key", "root_menu_import_notebook_citations")
    qconnect(_importNotebookCitationsAction.triggered, importNotebookCitationsFunction)
    _utilsMenu.addAction(_importNotebookCitationsAction)

    _ocrImageTextAction = QAction(_t("root_menu_ocr_image_text"), mw)
    _ocrImageTextAction.setProperty("incremento_translation_key", "root_menu_ocr_image_text")
    qconnect(_ocrImageTextAction.triggered, ocrImageTextFunction)
    _utilsMenu.addAction(_ocrImageTextAction)

    _reindexImageOcrCacheAction = QAction(_t("root_menu_reindex_ocr_cache"), mw)
    _reindexImageOcrCacheAction.setProperty("incremento_translation_key", "root_menu_reindex_ocr_cache")
    qconnect(_reindexImageOcrCacheAction.triggered, reindexImageOcrCacheFunction)
    _utilsMenu.addAction(_reindexImageOcrCacheAction)

    _cleanupNonActiveProfileDataAction = QAction(_t("root_menu_cleanup_profile_data"), mw)
    _cleanupNonActiveProfileDataAction.setProperty("incremento_translation_key", "root_menu_cleanup_profile_data")
    qconnect(_cleanupNonActiveProfileDataAction.triggered, cleanupNonActiveProfileDataFunction)
    _utilsMenu.addAction(_cleanupNonActiveProfileDataAction)

    _statsAction = QAction(_t("root_menu_statistics"), mw)
    _statsAction.setProperty("incremento_translation_key", "root_menu_statistics")
    qconnect(_statsAction.triggered, showStatsFunction)
    _menu.addAction(_statsAction)
    _register_shortcut_action("statistics", _statsAction)

    _quickOpenPdfAction = QAction(_t("root_menu_quick_open_content"), mw)
    _quickOpenPdfAction.setProperty("incremento_translation_key", "root_menu_quick_open_content")
    qconnect(_quickOpenPdfAction.triggered, _open_pdf_quick_jump)
    _menu.addAction(_quickOpenPdfAction)
    _register_shortcut_action("quick_open_pdf", _quickOpenPdfAction)

    _documentBookshelfAction = QAction(_t("root_menu_document_bookshelf"), mw)
    _documentBookshelfAction.setProperty("incremento_translation_key", "root_menu_document_bookshelf")
    qconnect(_documentBookshelfAction.triggered, _open_document_bookshelf)
    _menu.addAction(_documentBookshelfAction)
    _register_shortcut_action("document_bookshelf", _documentBookshelfAction)
    reference_action = QAction(_t("reader_reference_pin"), mw)
    qconnect(reference_action.triggered, lambda: _document_link_ui_mod.choose_reference(owner=_pdf_dock_mod._pdf_dock))
    _menu.addAction(reference_action)
    _register_shortcut_action("pin_reference", reference_action)

    _searchCurrentAction = QAction(_t("root_menu_find_current_document"), mw)
    _searchCurrentAction.setProperty("incremento_translation_key", "root_menu_find_current_document")
    qconnect(_searchCurrentAction.triggered, _open_current_document_search)
    _menu.addAction(_searchCurrentAction)
    _register_shortcut_action("search_current_document", _searchCurrentAction)

    _contentsAction = QAction(_t("reader_contents"), mw)
    _contentsAction.setProperty("incremento_translation_key", "reader_contents")
    qconnect(_contentsAction.triggered, _open_current_document_contents)
    _menu.addAction(_contentsAction)
    _register_shortcut_action("document_contents", _contentsAction)

    _searchAllAction = QAction(_t("root_menu_search_all"), mw)
    _searchAllAction.setProperty("incremento_translation_key", "root_menu_search_all")
    qconnect(_searchAllAction.triggered, _open_search_all)
    _menu.addAction(_searchAllAction)
    _register_shortcut_action("search_all", _searchAllAction)

    _mcpConnectionsAction = QAction(_t("mcp_connections_title"), mw)
    _mcpConnectionsAction.setProperty("incremento_translation_key", "mcp_connections_title")
    qconnect(_mcpConnectionsAction.triggered, _open_mcp_connections)
    _menu.addAction(_mcpConnectionsAction)
    _register_shortcut_action("mcp_connections", _mcpConnectionsAction)

    _menu.addSeparator()

    _supportBundleAction = QAction(_t("root_menu_export_support_bundle"), mw)
    _supportBundleAction.setProperty("incremento_translation_key", "root_menu_export_support_bundle")
    qconnect(_supportBundleAction.triggered, exportSupportBundleFunction)
    _menu.addAction(_supportBundleAction)
    _register_shortcut_action("export_support_bundle", _supportBundleAction)

    _exportAction = QAction(_t("root_menu_export_full_backup"), mw)
    _exportAction.setProperty("incremento_translation_key", "root_menu_export_full_backup")
    qconnect(_exportAction.triggered, exportFunction)
    _menu.addAction(_exportAction)
    _register_shortcut_action("export_user_data", _exportAction)

    _restoreAction = QAction(_t("root_menu_restore_full_backup"), mw)
    _restoreAction.setProperty("incremento_translation_key", "root_menu_restore_full_backup")
    qconnect(_restoreAction.triggered, restoreFullBackupFunction)
    _menu.addAction(_restoreAction)
    _register_shortcut_action("restore_full_backup", _restoreAction)

    _autoBackupAction = QAction(_t("root_menu_configure_auto_backups"), mw)
    # Qt can merge “Configure…” into Anki’s Preferences on macOS.
    _autoBackupAction.setMenuRole(QAction.MenuRole.NoRole)
    _autoBackupAction.setProperty("incremento_translation_key", "root_menu_configure_auto_backups")
    qconnect(_autoBackupAction.triggered, configureAutomaticBackupsFunction)
    _menu.addAction(_autoBackupAction)
    _register_shortcut_action("configure_auto_backups", _autoBackupAction)

    _apply_shortcuts_from_config()
    _ensure_settings_menu_action()
    menubar.update()


# Build menu first (sets _timerToggleAction), then build timer toolbar which uses it.
gui_hooks.main_window_did_init.append(_build_incremento_menu)
gui_hooks.main_window_did_init.append(_build_timer_toolbar)
gui_hooks.main_window_did_init.append(_schedule_note_type_update_after_profile_open)
gui_hooks.profile_did_open.append(_schedule_note_type_update_after_profile_open)
gui_hooks.sync_did_finish.append(_schedule_incremento_note_type_update_check)
gui_hooks.state_did_change.append(lambda *_: _build_incremento_menu())
gui_hooks.state_did_change.append(_record_diagnostic_state_change)
gui_hooks.operation_did_execute.append(_sync_ocr_index_for_open_editor_notes)
gui_hooks.operation_did_execute.append(_record_diagnostic_operation)
gui_hooks.reviewer_did_show_question.append(_record_diagnostic_question)
gui_hooks.reviewer_did_answer_card.append(_record_diagnostic_answer)
gui_hooks.undo_state_did_change.append(_reconcile_topic_state_after_anki_operation)
gui_hooks.undo_state_did_change.append(
    _reconcile_custom_schedule_state_after_anki_operation
)
gui_hooks.browser_will_show.append(_prune_incremento_hidden_browser_active_columns)
gui_hooks.editor_did_load_note.append(_hide_incremento_hidden_fields_in_editor)
gui_hooks.editor_did_load_note.append(_sync_incremento_editor_button_hints)
gui_hooks.editor_will_process_mime.append(
    _reader_links_mod.force_reader_anchor_rich_paste
)
gui_hooks.browser_did_fetch_columns.append(_filter_incremento_hidden_browser_columns)
gui_hooks.browser_will_show_context_menu.append(_on_browser_context_menu)
gui_hooks.browser_menus_did_init.append(
    lambda browser: _browser_quick_tags_mod.install_browser_quick_tag_action(
        browser,
        _ADDON_DIR,
    )
)

# Reuse the existing journaled import paths from the recording-link picker.
_recording_link_dialog_mod.configure_importers(video=addVideoFunction, audio=addAudioFunction)
_card_resource_dialog_mod.configure_importers(pdf=addPdfFunction, video=addVideoFunction, audio=addAudioFunction)

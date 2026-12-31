"""PDF viewer dock (QWebEngineView + PDF.js / React).

All state globals, the _PdfDockPage class, and the lifecycle functions live here
so __init__.py is not the only place these reside.

Circular-import problem: the PDF dock needs _open_add_card_dock and _fill_dock_field
which live in __init__.py. These are registered after import via register_add_card_callbacks().
Until that function is called the callbacks are None — they are never called at module-load
time so there is no practical issue.
"""

import json
try:
    from ..backend.document_passages import normalize_passage
    from ..backend.annotation_notes import note_display_html
    from ..backend.pdf_reader_state import maximum_reference_page
except ImportError:
    from backend.document_passages import normalize_passage
    from backend.annotation_notes import note_display_html
    from backend.pdf_reader_state import maximum_reference_page
import os
import re
import secrets
import sqlite3
import time
from html import escape, unescape
from pathlib import Path
from unicodedata import normalize

from aqt import mw
from aqt.qt import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDockWidget,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTimer,
    Qt,
    QDialog,
    QLabel,
    QPushButton,
    QPixmap,
    QSpinBox,
    QTextBrowser,
    QTextEdit,
    qconnect,
)
from aqt.utils import showInfo, tooltip

try:
    from .reading_plan_actions import apply_reading_plan_action, reading_plan_action
except ImportError:
    from reading_plan_actions import apply_reading_plan_action, reading_plan_action
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineSettings,
    QWebEngineUrlRequestInterceptor,
)
from PyQt6.QtCore import QUrl

try:
    from ..backend.i18n import get_custom_reader_payload, get_locale, t, tn
except ImportError:
    from backend.i18n import get_custom_reader_payload, get_locale, t, tn

try:
    from .reader_links import (
        normalize_reader_anchor_scroll_ratio,
        open_external_reader_link,
        pdf_snapshot_reference_html,
        pdf_text_context_reference_html,
        reader_anchor_command_from_html,
        repair_legacy_pdf_reference_links_html,
        set_reader_anchor_clipboard,
        show_reader_anchor_context_menu,
    )
except ImportError:
    from reader_links import (  # type: ignore
        normalize_reader_anchor_scroll_ratio,
        open_external_reader_link,
        pdf_snapshot_reference_html,
        pdf_text_context_reference_html,
        reader_anchor_command_from_html,
        repair_legacy_pdf_reference_links_html,
        set_reader_anchor_clipboard,
        show_reader_anchor_context_menu,
    )

try:
    from ..backend.paths import get_active_profile as _active_profile, get_pdf_annotation_reader_path
    from ..backend.reading_queue import reading_queue_candidates
    from ..backend.epub_manager import EPUB_NOTE_TYPE
    from ..backend.local_file_manager import LOCAL_FILE_NOTE_TYPE
    from ..backend.video_manager import VIDEO_NOTE_TYPE
    from ..backend.web_manager import WEB_NOTE_TYPE
    from ..backend.writing_manager import WRITING_NOTE_TYPE
    from ..backend.content_safety import external_plain_text_to_anki_html
    from ..backend.config_service import (
        configured_reader_default_highlight_color,
        save_reader_default_highlight_color,
        configured_pdf_default_appearance as _configured_pdf_default_appearance,
        normalize_pdf_toolbar,
        configured_pdf_controls_collapsed as _configured_pdf_controls_collapsed,
        configured_pdf_link_preview_zoom as _configured_pdf_link_preview_zoom,
        normalize_pdf_link_preview_zoom,
        configured_pdf_link_preview_size as _configured_pdf_link_preview_size,
        normalize_pdf_link_preview_size,
        configured_pdf_context_rows as _configured_pdf_context_rows,
        configured_pdf_citation_page_numbering as _configured_pdf_citation_page_numbering,
        configured_pdf_force_default_appearance as _configured_pdf_force_default_appearance,
        configured_pdf_snapshot_auto_field_enabled as _configured_pdf_snapshot_auto_field_enabled,
        load_addon_config,
        MAX_PDF_SNAPSHOT_AUTO_FIELDS,
        normalize_pdf_snapshot_auto_fields,
        normalize_pdf_appearance_mode,
        save_addon_config,
    )
    from ..backend.search_repository import pdf_page_text as _pdf_page_text
    from ..backend.pdf_context_snapshot import (
        MAX_EXCERPT_CHARS,
        add_snapshot_to_anki_media,
        render_pdf_context_snapshot,
    )
    from ..backend.anki_compat import show_reviewer_question
except ImportError:
    from paths import get_active_profile as _active_profile, get_pdf_annotation_reader_path
    from reading_queue import reading_queue_candidates
    from epub_manager import EPUB_NOTE_TYPE
    from local_file_manager import LOCAL_FILE_NOTE_TYPE
    from video_manager import VIDEO_NOTE_TYPE
    from web_manager import WEB_NOTE_TYPE
    from writing_manager import WRITING_NOTE_TYPE
    from content_safety import external_plain_text_to_anki_html  # type: ignore
    from config_service import (  # type: ignore
        configured_reader_default_highlight_color,
        save_reader_default_highlight_color,
        configured_pdf_default_appearance as _configured_pdf_default_appearance,
        normalize_pdf_toolbar,
        configured_pdf_controls_collapsed as _configured_pdf_controls_collapsed,
        configured_pdf_link_preview_zoom as _configured_pdf_link_preview_zoom,
        normalize_pdf_link_preview_zoom,
        configured_pdf_link_preview_size as _configured_pdf_link_preview_size,
        normalize_pdf_link_preview_size,
        configured_pdf_context_rows as _configured_pdf_context_rows,
        configured_pdf_citation_page_numbering as _configured_pdf_citation_page_numbering,
        configured_pdf_force_default_appearance as _configured_pdf_force_default_appearance,
        configured_pdf_snapshot_auto_field_enabled as _configured_pdf_snapshot_auto_field_enabled,
        load_addon_config,
        MAX_PDF_SNAPSHOT_AUTO_FIELDS,
        normalize_pdf_snapshot_auto_fields,
        normalize_pdf_appearance_mode,
        save_addon_config,
    )
    from search_repository import pdf_page_text as _pdf_page_text  # type: ignore
    from pdf_context_snapshot import (  # type: ignore
        MAX_EXCERPT_CHARS,
        add_snapshot_to_anki_media,
        render_pdf_context_snapshot,
    )
    from anki_compat import show_reviewer_question  # type: ignore

try:
    from ..backend.pdf_manager import (
        PDF_NOTE_TYPE,
        get_page,
        get_due_pdf_source_cards,
        get_pdf_daily_limit_settings,
        get_pdf_due_review_prompt_settings,
        get_pdf_daily_limit_status,
        get_pdf_appearance_mode,
        get_zoom,
        get_scroll_ratio,
        get_read_anchor,
        get_read_page,
        pdf_storage_abspath,
        pdf_display_label_from_filename,
        regenerate_pdf_card_cover,
        repair_pdf_card_filename,
        replace_pdf_card_file,
        save_pdf_daily_limit_settings,
        save_pdf_due_review_prompt_settings,
        set_page,
        set_pdf_daily_limit_override,
        set_pdf_appearance_mode,
        set_scroll_ratio,
        set_zoom,
        set_read_page,
    )
except ImportError:
    from pdf_manager import (
        PDF_NOTE_TYPE,
        get_page,
        get_due_pdf_source_cards,
        get_pdf_daily_limit_settings,
        get_pdf_due_review_prompt_settings,
        get_pdf_daily_limit_status,
        get_pdf_appearance_mode,
        get_zoom,
        get_scroll_ratio,
        get_read_anchor,
        get_read_page,
        pdf_storage_abspath,
        pdf_display_label_from_filename,
        regenerate_pdf_card_cover,
        repair_pdf_card_filename,
        replace_pdf_card_file,
        save_pdf_daily_limit_settings,
        save_pdf_due_review_prompt_settings,
        set_page,
        set_pdf_daily_limit_override,
        set_pdf_appearance_mode,
        set_scroll_ratio,
        set_zoom,
        set_read_page,
    )
try:
    from ..backend.pdf_highlights import (
        add_highlight,
        load_highlights,
        remove_highlight,
        update_highlight,
        update_highlight_note,
    )
except ImportError:
    from pdf_highlights import (  # type: ignore
        add_highlight,
        load_highlights,
        remove_highlight,
        update_highlight,
        update_highlight_note,
    )
try:
    from .pdf_annotation_sync import (PdfAnnotationSyncQueue, sync_error_text,
        defer_annotation_sync, cancel_deferred_annotation_sync)
    from ..backend.pdf_annotations import pdf_annotation_sync_state
except ImportError:
    from pdf_annotation_sync import (PdfAnnotationSyncQueue, sync_error_text,
        defer_annotation_sync, cancel_deferred_annotation_sync)
    from pdf_annotations import pdf_annotation_sync_state
try:
    from ..backend.reader_bookmarks import (
        add_reader_bookmark,
        delete_reader_bookmark,
        list_reader_bookmarks,
    )
except ImportError:
    from reader_bookmarks import add_reader_bookmark, delete_reader_bookmark, list_reader_bookmarks  # type: ignore
try:
    from .highlight_note_dialog import HighlightNoteDialog
except ImportError:
    from highlight_note_dialog import HighlightNoteDialog  # type: ignore
try:
    from ..backend.db import (
        add_pdf_card_source,
        delete_pdf_card_source_for_highlight,
        delete_pdf_card_sources_for_note_ids,
        get_pdf_card_sources,
        get_pdf_card_source_for_highlight,
        get_pdf_card_sources_for_highlights,
        get_pdf_document_source_note_ids,
        get_pdf_page_card_counts,
        search_pdf_text_index_for_card,
    )
except ImportError:
    from db import (  # type: ignore
        add_pdf_card_source,
        delete_pdf_card_source_for_highlight,
        delete_pdf_card_sources_for_note_ids,
        get_pdf_card_sources,
        get_pdf_card_source_for_highlight,
        get_pdf_card_sources_for_highlights,
        get_pdf_document_source_note_ids,
        get_pdf_page_card_counts,
        search_pdf_text_index_for_card,
    )
try:
    from ..backend.note_metadata import visible_field_names
except ImportError:
    from note_metadata import visible_field_names
try:
    from . import timer_widget as _timer_mod
except ImportError:
    import timer_widget as _timer_mod  # type: ignore
try:
    from ..backend.session import INCREMENTO_PDF_REVIEW_DECK, start_explicit_review
except ImportError:
    from session import INCREMENTO_PDF_REVIEW_DECK, start_explicit_review  # type: ignore

# ── Addon root ────────────────────────────────────────────────────────────────

_ADDON_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
)
_ADDON_PKG = __name__.split(".")[0] if "." in __name__ else "incremento"

_DOCK_HTML_PATH = os.path.join(_ADDON_DIR, "web", "pdf_dock.html")
_DOCK_HTML = QUrl.fromLocalFile(_DOCK_HTML_PATH).toString()

_WORKER_URL = bytes(
    QUrl.fromLocalFile(
        os.path.join(_ADDON_DIR, "web", "pdfjs", "pdf.worker.min.js")
    ).toEncoded()
).decode()

# ── Module state ──────────────────────────────────────────────────────────────

_pdf_dock = None
_pdf_showing_missing_screen = False
_current_pdf_card_id = None
_current_pdf_filename = None
_current_pdf_page_labels: tuple[str, ...] = ()
_current_pdf_search_query = ""
_current_pdf_search_hits: list[dict] = []
_current_pdf_search_hit_index = -1
_pdf_via_link = False  # True when dock was opened via a cross-reference link
_pdf_preserve_history = False
_suppress_due_review_prompt_card_id: int | None = None
_suppress_due_review_prompt_until = 0.0
_PDF_ADD_PROMPT_SUPPRESSION_SECONDS = 5.0
_PDF_REF_EXCERPT_MAX_CHARS = 320
_MAX_PDF_BRIDGE_MESSAGE_CHARS = 12_000_000
_MAX_PDF_SNAPSHOT_BYTES = 8 * 1024 * 1024
_pdf_annotation_generation = 0


def _submit_pdf_file_work(work, done):
    # Range reads and annotation sync use captured paths and supplemental
    # storage. They must never hold Anki's serialized collection executor.
    return mw.taskman.run_in_background(work, done, uses_collection=False)


_annotation_queue = PdfAnnotationSyncQueue(
    _submit_pdf_file_work,
    defer=defer_annotation_sync, cancel_deferred=cancel_deferred_annotation_sync)


def reset_for_profile_switch() -> None:
    global _pdf_find_jobs
    if _pdf_find_jobs is not None:
        _pdf_find_jobs.close()
        _pdf_find_jobs = None
    """Retire file workers and reader callbacks before profile storage changes."""
    global _pdf_dock
    try:
        from . import pdf_reference_workspace, document_link_ui
    except ImportError:
        import pdf_reference_workspace
        import document_link_ui
    pdf_reference_workspace.reset_for_profile_switch()
    document_link_ui.reset_for_profile_switch()
    if _pdf_dock is not None and hasattr(_pdf_dock, '_passage_history'):
        _pdf_dock._passage_history.clear()
    _annotation_queue.reset()
    _hide_pdf_dock_for_inactive_context()
    if _pdf_dock is not None:
        try:
            focus_mode = getattr(_pdf_dock, '_pdf_focus_mode', None)
            if focus_mode is not None:
                focus_mode.stop(reset=True)
            dialog = getattr(_pdf_dock, '_annotation_dialog', None)
            if dialog:
                dialog.reject()
        except RuntimeError:
            pass


def _pdf_annotation_context_matches(profile, card_id, filename, dock, generation):
    return (_active_profile() == profile and current_pdf_card_id() == card_id
            and _current_pdf_filename == filename and _pdf_dock is dock
            and _pdf_annotation_generation == generation)


def _reload_current_pdf_annotations(result):
    cid, dock = current_pdf_card_id(), _pdf_dock
    if cid is None or dock is None or _pdf_showing_missing_screen:
        return

    pending = getattr(dock, '_pdf_pending_host_start', None)
    if pending is not None and pending['context'] == (
        _active_profile(), cid, _current_pdf_filename, _pdf_annotation_generation
    ):
        pending['annotations'] = result
        return

    path = result.get('reader_path')
    if not path or not os.path.exists(path):
        return
    try:
        page = dock._view.page()
        prepare_document_load = getattr(page, 'prepare_document_load', None)
        if callable(prepare_document_load):
            prepare_document_load(path, cid)
        payload = json.dumps({
            'cardId': cid,
            'highlights': _pdf_highlights_payload(cid),
            'nativeHighlightsVisible': bool(result.get('native_highlights_visible')),
        })
        _refresh_pdf_bridge(page)
        page.runJavaScript(
            _pdf_source_js(page, path)
            + f"{{const refresh = {payload};"
            "if (window._incPdfPending?.cardId === refresh.cardId) {"
            "window._incPdfHighlights = refresh.highlights;"
            "window._pdfNativeHighlightsVisible = refresh.nativeHighlightsVisible;"
            "} else {window.incrementoPdfRefresh?.(refresh);}}"
        )
    except (AttributeError, OSError, RuntimeError, ValueError):
        return
    if result.get('reader_changed'):
        _refresh_reference_pdf_state(cid, 'highlights', annotation_result=result)


def _live_pdf_location(card_id):
    location = getattr(_pdf_dock, '_reader_location', None)
    if (isinstance(location, dict) and location.get('profile') == _active_profile()
            and location.get('card_id') == card_id == _current_pdf_card_id
            and location.get('filename') == _current_pdf_filename):
        return location
    return None


def _track_pdf_location(card_id, **values):
    location = _live_pdf_location(card_id)
    if location is None:
        return
    page = values.get('page')
    if page is not None and (type(page) is not int or not 1 <= page <= 1_000_000):
        return
    location.update(values)


def capture_current_pdf_scroll(on_ready=None):
    """Capture the visible page's last user scroll before its view is retired."""
    dock, cid = _pdf_dock, current_pdf_card_id()
    location = _live_pdf_location(cid)
    if location is None:
        if on_ready is not None:
            on_ready(None)
        return
    profile, collection = location['profile'], getattr(mw, 'col', None)
    save_progress = not (_pdf_preserve_history or _pdf_via_link)
    pending = getattr(dock, '_pending_pdf_scroll_captures', None)
    if pending is None:
        pending = dock._pending_pdf_scroll_captures = {}
    key = id(location)
    if key in pending:
        if on_ready is not None:
            pending[key].append(on_ready)
        return
    pending[key] = [] if on_ready is None else [on_ready]
    original_ratio = location['scroll_ratio']

    def captured(payload):
        callbacks = pending.pop(key, None)
        if callbacks is None:
            return
        live = _live_pdf_location(cid)
        same_context = (dock is _pdf_dock and profile == _active_profile()
                        and collection is getattr(mw, 'col', None))
        ratio = normalize_reader_anchor_scroll_ratio(payload.get('scrollRatio')) if isinstance(payload, dict) else None
        if (same_context and ratio is not None and type(payload.get('cardId')) is int
                and payload['cardId'] == cid and type(payload.get('page')) is int
                and payload['page'] == location['page'] and location['scroll_ratio'] == original_ratio):
            location.update(scroll_ratio=ratio, page_y=None)
            if save_progress and not location.get('find_transient') and (live is None or live is location):
                try:
                    if get_page(_ADDON_DIR, profile, cid) == location['page']:
                        set_scroll_ratio(_ADDON_DIR, profile, cid, ratio)
                except (OSError, sqlite3.Error):
                    pass
        for callback in callbacks:
            callback(location if same_context else None)

    try:
        dock._view.page().runJavaScript('window.incrementoPdfCaptureResumePosition?.() ?? null', captured)
    except (AttributeError, RuntimeError, TypeError):
        captured(None)


def _initial_pdf_annotation_result(profile, card_id, managed_path):
    """Choose a usable reader immediately while interchange runs in the background."""
    reader = get_pdf_annotation_reader_path(_ADDON_DIR, profile, card_id)
    if reader.is_file() and not reader.is_symlink():
        return {'reader_path': str(reader)}
    return {'reader_path': managed_path, 'native_highlights_visible': True}


def _refresh_reference_pdf_state(card_id, kind, *, annotation_result=None):
    try:
        from .pdf_reference_workspace import refresh_reference_readers
    except ImportError:
        try:
            from pdf_reference_workspace import refresh_reference_readers
        except ImportError:
            return
    if annotation_result is None:
        refresh_reference_readers(_active_profile(), card_id, kind)
    else:
        refresh_reference_readers(_active_profile(), card_id, kind, annotation_result=annotation_result)


def _schedule_pdf_annotation_sync(*, source_path=None, callback=None, refresh=False, immediate=False):
    cid = current_pdf_card_id()
    dock = _pdf_dock
    if cid is None or dock is None or not _current_pdf_filename:
        return
    profile, filename, generation = _active_profile(), _current_pdf_filename, _pdf_annotation_generation
    _refresh_reference_pdf_state(cid, 'highlights')
    def done(result, error):
        if not _pdf_annotation_context_matches(profile, cid, filename, dock, generation):
            return
        if error:
            tooltip(sync_error_text(error))
        else:
            try:
                bridge = getattr(dock._view.page(), '_range_bridge', None)
                live_source = getattr(bridge, 'source', None)
                managed_replaced = (result.get('changed') and result.get('reader_path') and live_source
                    and str(live_source.path) != result['reader_path'])
                if refresh or managed_replaced or result.get('reader_changed') or result.get('appearance_changed'):
                    _reload_current_pdf_annotations(result)
                    if not result.get('reader_changed'):
                        _refresh_reference_pdf_state(cid, 'highlights')
                else:
                    _push_pdf_highlights(cid)
                if result.get('conflicts'):
                    tooltip(t('reader_pdf_sync_conflicts'))
            except RuntimeError:
                return
        if callback:
            callback(result, error)
    _annotation_queue.request(_ADDON_DIR, profile, cid, filename, source_path=source_path, callback=done, immediate=immediate,
                              callback_key=callback or ('reader-refresh', generation))


def _show_pdf_annotation_sync_dialog():
    cid = current_pdf_card_id()
    if cid is None or _pdf_dock is None:
        return
    try:
        from .pdf_annotation_dialog import show_pdf_annotation_dialog
    except ImportError:
        from pdf_annotation_dialog import show_pdf_annotation_dialog
    profile, filename = _active_profile(), _current_pdf_filename
    dock, generation = _pdf_dock, _pdf_annotation_generation
    state = pdf_annotation_sync_state(_ADDON_DIR, profile, cid) or {}
    def request(source, done):
        if _pdf_annotation_context_matches(profile, cid, filename, dock, generation):
            _schedule_pdf_annotation_sync(source_path=source, callback=done, refresh=True, immediate=True)
    show_pdf_annotation_dialog(_pdf_dock, _pdf_storage_path(filename), state.get('source_path', ''),
                               request)


def _path_is_within_root(root: str | Path | None, candidate: str | Path) -> bool:
    if not root:
        return False
    try:
        root_path = Path(root).resolve()
        candidate_path = Path(candidate).resolve()
        candidate_path.relative_to(root_path)
        return True
    except (OSError, RuntimeError, ValueError):
        return False


def _config(config: dict | None = None) -> dict:
    if config is not None:
        return config or {}
    try:
        return load_addon_config(mw.addonManager, _ADDON_PKG)
    except Exception:
        return {}


def configured_highlight_when_extracting(config: dict | None = None) -> bool:
    cfg = _config(config)
    return bool(cfg.get("highlight_when_extracting", True))


def apply_pdf_button_hints(config: dict | None = None, *, view=None) -> None:
    if view is None:
        if _pdf_dock is None:
            return
        view = _pdf_dock._view
    try:
        from .button_hints import pdf_button_hints_js
    except ImportError:
        from button_hints import pdf_button_hints_js
    view.page().runJavaScript(pdf_button_hints_js(_config(config)))


def configured_pdf_show_highlight_delete_buttons(config: dict | None = None) -> bool:
    return bool(_config(config).get("pdf_show_highlight_delete_buttons", True))


def configured_pdf_highlight_extract_field(config: dict | None = None) -> int:
    cfg = _config(config)
    try:
        value = int(cfg.get("pdf_highlight_extract_field", 1))
    except Exception:
        value = 1
    return max(1, min(20, value))


def configured_pdf_snapshot_auto_field_enabled(config: dict | None = None) -> bool:
    return _configured_pdf_snapshot_auto_field_enabled(_config(config))


def configured_pdf_context_rows(config: dict | None = None) -> int:
    return _configured_pdf_context_rows(_config(config))


def configured_pdf_citation_page_numbering(config: dict | None = None) -> str:
    return _configured_pdf_citation_page_numbering(_config(config))


def configured_pdf_snapshot_auto_fields(config: dict | None = None) -> dict[str, str]:
    return normalize_pdf_snapshot_auto_fields(
        _config(config).get("pdf_snapshot_auto_fields")
    )


def resolve_pdf_snapshot_field_index(
    note_type_name: str,
    field_names: list[str],
    config: dict | None = None,
) -> int:
    """Resolve a remembered field only for the same note type and live field name."""
    if not configured_pdf_snapshot_auto_field_enabled(config):
        return -1
    remembered = configured_pdf_snapshot_auto_fields(config).get(
        str(note_type_name or "").strip()
    )
    if not remembered:
        return -1
    try:
        return list(field_names).index(remembered)
    except ValueError:
        return -1


def _remember_pdf_snapshot_field(note_type_name: str, field_name: str) -> None:
    note_type = str(note_type_name or "").strip()
    target_field = str(field_name or "").strip()
    if not note_type or not target_field:
        return
    cfg = dict(_config())
    remembered = configured_pdf_snapshot_auto_fields(cfg)
    if note_type not in remembered and len(remembered) >= MAX_PDF_SNAPSHOT_AUTO_FIELDS:
        remembered.pop(next(iter(remembered)))
    remembered[note_type] = target_field
    cfg["pdf_snapshot_auto_field_enabled"] = True
    cfg["pdf_snapshot_auto_fields"] = remembered
    try:
        save_addon_config(mw.addonManager, _ADDON_PKG, cfg)
    except Exception:
        return


def configured_scroll_to_top_on_page_change(config: dict | None = None) -> bool:
    cfg = _config(config)
    return bool(cfg.get("pdf_scroll_to_top_on_page_change", True))


def configured_pdf_focus_mode(config: dict | None = None) -> bool:
    return bool(_config(config).get('pdf_focus_mode', False))


def configured_pdf_controls_collapsed(config: dict | None = None, *, profile: str | None = None,
                                    reading_only: bool = False) -> bool | None:
    return _configured_pdf_controls_collapsed(_config(config),
        profile if profile is not None else _active_profile(), reading_only=reading_only)


def save_pdf_controls_collapsed(collapsed: bool, *, profile: str | None = None,
                               reading_only: bool = False) -> bool:
    profile = profile if profile is not None else _active_profile()
    if type(collapsed) is not bool or not profile or profile != _active_profile():
        return False
    try:
        cfg = load_addon_config(mw.addonManager, _ADDON_PKG)
        values = cfg['pdf_controls_collapsed_by_profile']
        values.setdefault(profile, {})['side' if reading_only else 'main'] = collapsed
        save_addon_config(mw.addonManager, _ADDON_PKG, cfg)
    except Exception:
        return False
    return True


def save_pdf_focus_mode(enabled: bool) -> bool:
    try:
        cfg = load_addon_config(mw.addonManager, _ADDON_PKG)
        cfg['pdf_focus_mode'] = bool(enabled)
        save_addon_config(mw.addonManager, _ADDON_PKG, cfg)
    except Exception:
        tooltip(t('reader_pdf_focus_save_failed'))
        return False
    return True


def apply_pdf_focus_preference(config: dict | None = None) -> None:
    focus_mode = getattr(_pdf_dock, '_pdf_focus_mode', None)
    if focus_mode is not None:
        focus_mode.set_enabled(configured_pdf_focus_mode(config))


def _pdf_focus_state_js() -> str:
    focus_mode = getattr(_pdf_dock, '_pdf_focus_mode', None)
    state = {'cardId': current_pdf_card_id(),
             'enabled': bool(focus_mode is not None and focus_mode.enabled),
             'available': bool(focus_mode is not None and focus_mode.available)}
    return (
        f'window._incPdfFocusState = {json.dumps(state)};'
        'window.incrementoSetPdfFocusState?.(window._incPdfFocusState);'
    )


def _push_pdf_focus_state() -> None:
    if _pdf_dock is not None:
        _pdf_dock._view.page().runJavaScript(_pdf_focus_state_js())


def configured_pdf_default_appearance(config: dict | None = None) -> str:
    return _configured_pdf_default_appearance(_config(config))


def configured_pdf_link_preview_zoom(config: dict | None = None, profile: str | None = None) -> float:
    return _configured_pdf_link_preview_zoom(_config(config), profile if profile is not None else _active_profile())


def configured_pdf_link_preview_size(config: dict | None = None, profile: str | None = None) -> dict | None:
    return _configured_pdf_link_preview_size(_config(config), profile if profile is not None else _active_profile())


def save_pdf_link_preview_size(size: object, *, profile: str) -> bool:
    normalized = normalize_pdf_link_preview_size(size)
    if normalized is None or not profile or profile != _active_profile():
        return False
    try:
        cfg = dict(_config())
        if _configured_pdf_link_preview_size(cfg, profile) == normalized:
            return True
        values = dict(cfg.get('pdf_link_preview_size_by_profile') or {})
        values[profile] = normalized
        cfg['pdf_link_preview_size_by_profile'] = values
        save_addon_config(mw.addonManager, _ADDON_PKG, cfg)
        return True
    except (AttributeError, TypeError, ValueError, RuntimeError, OSError):
        return False


def configured_pdf_force_default_appearance(config: dict | None = None) -> bool:
    return _configured_pdf_force_default_appearance(_config(config))


def resolve_pdf_appearance_mode(
    saved_mode: str | None,
    config: dict | None = None,
) -> str:
    """Resolve per-document appearance against the optional global force policy."""
    cfg = _config(config)
    default_mode = configured_pdf_default_appearance(cfg)
    if configured_pdf_force_default_appearance(cfg):
        return default_mode
    if isinstance(saved_mode, str) and saved_mode.strip().casefold() in {
        "original",
        "dark",
        "night",
    }:
        return normalize_pdf_appearance_mode(saved_mode)
    return default_mode


def resolved_current_pdf_appearance(config: dict | None = None) -> str:
    """Resolve the active PDF after a live Settings policy change."""
    card_id = current_pdf_card_id()
    saved_mode = None
    if card_id is not None:
        try:
            saved_mode = get_pdf_appearance_mode(
                _ADDON_DIR,
                _active_profile(),
                card_id,
            )
        except Exception:
            saved_mode = None
    return resolve_pdf_appearance_mode(saved_mode, config)


def current_pdf_card_id() -> int | None:
    try:
        card_id = int(_current_pdf_card_id) if _current_pdf_card_id is not None else 0
        return card_id if card_id > 0 else None
    except Exception:
        return None


def _clear_current_pdf_context() -> int | None:
    global _current_pdf_card_id, _current_pdf_filename
    global _current_pdf_page_labels
    global _current_pdf_search_query, _current_pdf_search_hits, _current_pdf_search_hit_index
    global _pdf_via_link, _pdf_preserve_history, _pdf_showing_missing_screen
    global _pdf_annotation_generation
    _close_pdf_page_links()
    _pdf_annotation_generation += 1
    previous_card_id = current_pdf_card_id()
    _current_pdf_card_id = None
    _current_pdf_filename = None
    _current_pdf_page_labels = ()
    _current_pdf_search_query = ""
    _current_pdf_search_hits = []
    _current_pdf_search_hit_index = -1
    _pdf_via_link = False
    _pdf_preserve_history = False
    _pdf_showing_missing_screen = False
    return previous_card_id


def _stop_current_pdf_view() -> None:
    capture_current_pdf_scroll()
    focus_mode = getattr(_pdf_dock, '_pdf_focus_mode', None)
    if focus_mode is not None:
        focus_mode.stop()
    previous_card_id = _clear_current_pdf_context()
    if previous_card_id is None or not _cb_pdf_view_stopped:
        return
    try:
        _cb_pdf_view_stopped(previous_card_id)
    except Exception:
        pass


def _hide_pdf_dock_for_inactive_context() -> None:
    global _pdf_dock
    _stop_current_pdf_view()
    if _pdf_dock is None:
        return
    try:
        _pdf_dock.hide()
    except RuntimeError:
        _pdf_dock = None


def _pdf_reader_is_visible() -> bool:
    if _pdf_dock is None:
        return False
    try:
        focus_mode = getattr(_pdf_dock, '_pdf_focus_mode', None)
        return focus_mode.is_visible() if focus_mode is not None else _pdf_dock.isVisible()
    except RuntimeError:
        return False


def _present_pdf_reader(card_id: int, note, filename: str) -> None:
    focus_mode = getattr(_pdf_dock, '_pdf_focus_mode', None)
    if focus_mode is None:
        _pdf_dock.show()
        _pdf_dock.raise_()
        return
    title = pdf_display_label_from_filename(filename, fallback='PDF')
    try:
        title = str(note['Title'] or '').strip() or title
    except (KeyError, TypeError):
        pass
    focus_mode.set_enabled(configured_pdf_focus_mode())
    # Focus belongs to the open reader, including PDFs opened from the bookshelf
    # on Decks/Overview or as references. The next-card hook restores card UI.
    focus_mode.present(eligible=True, title=title)




def _suppress_next_due_review_prompt_for_pdf_add(card_id: int) -> None:
    global _suppress_due_review_prompt_card_id, _suppress_due_review_prompt_until
    try:
        normalized_card_id = int(card_id)
    except Exception:
        normalized_card_id = 0
    if normalized_card_id <= 0:
        return
    _suppress_due_review_prompt_card_id = normalized_card_id
    _suppress_due_review_prompt_until = time.monotonic() + _PDF_ADD_PROMPT_SUPPRESSION_SECONDS


def _consume_due_review_prompt_suppression(card_id: int) -> bool:
    global _suppress_due_review_prompt_card_id, _suppress_due_review_prompt_until
    try:
        normalized_card_id = int(card_id)
    except Exception:
        normalized_card_id = 0
    now = time.monotonic()
    if (
        normalized_card_id <= 0
        or _suppress_due_review_prompt_card_id != normalized_card_id
        or now > float(_suppress_due_review_prompt_until or 0.0)
    ):
        if now > float(_suppress_due_review_prompt_until or 0.0):
            _suppress_due_review_prompt_card_id = None
            _suppress_due_review_prompt_until = 0.0
        return False
    _suppress_due_review_prompt_card_id = None
    _suppress_due_review_prompt_until = 0.0
    return True


def _browse_note_in_browser(note_id: int) -> None:
    _browse_note_ids_in_browser([note_id])


def _browse_note_ids_in_browser(
    note_ids: list[int], *, empty_message: str = "", oldest_first: bool = False
) -> bool:
    ordered: list[int] = []
    seen: set[int] = set()
    for raw_note_id in list(note_ids or []):
        try:
            note_id = int(raw_note_id or 0)
        except Exception:
            note_id = 0
        if note_id <= 0 or note_id in seen:
            continue
        seen.add(note_id)
        ordered.append(note_id)

    if not ordered:
        if empty_message:
            tooltip(empty_message)
        return False

    try:
        from aqt import dialogs

        browser = dialogs.open("Browser", mw)
        if oldest_first:
            # Anki sorts the results independently of the nid query order.
            browser.table._state.sort_column = "noteCrt"
            browser.table._state.sort_backwards = False
            browser.table._set_sort_indicator()
        browser.search_for(" OR ".join(f"nid:{note_id}" for note_id in ordered))
        return True
    except Exception:
        return False


def _open_all_pdf_cards_in_browser(card_id: int) -> None:
    note_ids = _live_pdf_document_source_note_ids(int(card_id))
    _browse_note_ids_in_browser(
        note_ids,
        empty_message=t("reader_pdf_no_cards"),
        oldest_first=True,
    )


def _note_exists(note_id: int) -> bool:
    try:
        if int(note_id or 0) <= 0 or not getattr(mw, "col", None):
            return False
        note = mw.col.get_note(int(note_id))
    except Exception:
        return False
    return note is not None


def _resolve_pdf_highlight_extract_field_index(config: dict | None = None) -> int:
    return configured_pdf_highlight_extract_field(config) - 1


def _sorted_pdf_highlights(highlights: list[dict]) -> list[dict]:
    def _sort_key(row: dict) -> tuple[int, float, float, str]:
        rects = list(row.get("rects") or [])
        first = rects[0] if rects else {}
        return (
            int(row.get("page", 0) or 0),
            float(first.get("y", 10**9) or 10**9),
            float(first.get("x", 10**9) or 10**9),
            str(row.get("id") or ""),
        )

    return sorted(list(highlights or []), key=_sort_key)


def _reconcile_pdf_highlight_sources(
    pdf_card_id: int, highlights: list[dict], *, profile: str,
) -> dict[str, dict]:
    if int(pdf_card_id or 0) <= 0:
        return {}
    highlight_ids = [
        str(row.get("id") or "").strip()
        for row in highlights
        if str(row.get("id") or "").strip()
    ]
    source_map = get_pdf_card_sources_for_highlights(
        _ADDON_DIR,
        profile,
        int(pdf_card_id),
        highlight_ids,
    )
    note_ids = sorted({int(row.get("note_id", 0) or 0) for row in source_map.values()} - {0})
    live_note_ids: set[int] = set()
    try:
        collection = mw.col
        for start in range(0, len(note_ids), 900):
            chunk = note_ids[start:start + 900]
            placeholders = ",".join("?" for _ in chunk)
            live_note_ids.update(collection.db.list(
                f"SELECT id FROM notes WHERE id IN ({placeholders})", *chunk,
            ))
    except Exception:
        # A failed collection read cannot establish that any source was deleted.
        return source_map
    stale_note_ids: set[int] = set()
    stale_highlight_ids: list[str] = []
    for highlight_id, row in list(source_map.items()):
        note_id = int(row.get("note_id", 0) or 0)
        if note_id <= 0 or note_id in live_note_ids:
            continue
        stale_note_ids.add(note_id)
        stale_highlight_ids.append(highlight_id)
    if stale_note_ids:
        delete_pdf_card_sources_for_note_ids(
            _ADDON_DIR,
            profile,
            int(pdf_card_id),
            stale_note_ids,
        )
        for highlight_id in stale_highlight_ids:
            source_map.pop(highlight_id, None)
    return source_map


def _pdf_highlights_payload(pdf_card_id: int) -> list[dict]:
    profile = _active_profile()
    highlights = _sorted_pdf_highlights(
        load_highlights(_ADDON_DIR, profile, int(pdf_card_id))
    )
    source_map = _reconcile_pdf_highlight_sources(int(pdf_card_id), highlights, profile=profile)
    payload: list[dict] = []
    for row in highlights:
        enriched = dict(row)
        highlight_id = str(row.get("id") or "").strip()
        source_row = source_map.get(highlight_id) or {}
        enriched["linked_note_id"] = int(source_row.get("note_id", 0) or 0)
        # Nonempty highlight IDs have a unique (pdf_card_id, highlight_id)
        # source row; the reconciled map already contains its exact 0/1 count.
        enriched["linked_highlight_count"] = int(highlight_id in source_map)
        payload.append(enriched)
    return payload


def _push_pdf_highlights(card_id: int | None = None) -> None:
    _refresh_reference_pdf_state(card_id or _current_pdf_card_id, 'highlights')
    if _pdf_dock is None:
        return
    try:
        cid = int(card_id if card_id is not None else _current_pdf_card_id)
    except Exception:
        cid = 0
    if cid <= 0:
        return
    payload = json.dumps(_pdf_highlights_payload(cid))
    try:
        _pdf_dock._view.page().runJavaScript(
            f"window.incrementoReceivePdfHighlights && window.incrementoReceivePdfHighlights({payload});"
        )
    except Exception:
        pass


def _reconcile_pdf_page_sources(
    pdf_card_id: int,
    page: int | None = None,
) -> tuple[list[dict], dict[int, int]]:
    if int(pdf_card_id or 0) <= 0:
        return [], {}

    if page is None:
        page = get_page(_ADDON_DIR, _active_profile(), int(pdf_card_id))

    cards = get_pdf_card_sources(_ADDON_DIR, _active_profile(), int(pdf_card_id), int(page))
    stale_note_ids = {
        int(row.get("note_id", 0) or 0)
        for row in cards
        if int(row.get("note_id", 0) or 0) > 0 and not _note_exists(int(row.get("note_id", 0) or 0))
    }
    if stale_note_ids:
        delete_pdf_card_sources_for_note_ids(
            _ADDON_DIR,
            _active_profile(),
            int(pdf_card_id),
            stale_note_ids,
        )
        cards = get_pdf_card_sources(_ADDON_DIR, _active_profile(), int(pdf_card_id), int(page))

    live_cards = [
        row
        for row in cards
        if int(row.get("note_id", 0) or 0) > 0 and _note_exists(int(row.get("note_id", 0) or 0))
    ]
    counts = get_pdf_page_card_counts(_ADDON_DIR, _active_profile(), int(pdf_card_id))
    return live_cards, counts


def _live_pdf_document_source_note_ids(pdf_card_id: int) -> list[int]:
    note_ids = get_pdf_document_source_note_ids(_ADDON_DIR, _active_profile(), int(pdf_card_id))
    stale_note_ids = [note_id for note_id in note_ids if not _note_exists(note_id)]
    if stale_note_ids:
        delete_pdf_card_sources_for_note_ids(
            _ADDON_DIR,
            _active_profile(),
            int(pdf_card_id),
            stale_note_ids,
        )
        note_ids = get_pdf_document_source_note_ids(_ADDON_DIR, _active_profile(), int(pdf_card_id))
    return [note_id for note_id in note_ids if _note_exists(note_id)]


def _load_pdf_page_note_preview(note_id: int) -> dict | None:
    try:
        nid = int(note_id)
    except Exception:
        return None
    if nid <= 0 or not getattr(mw, "col", None):
        return None

    try:
        note = mw.col.get_note(nid)
    except Exception:
        return None
    if note is None:
        return None

    try:
        model = note.note_type() or {}
        all_field_names = [
            str((field or {}).get("name") or "").strip()
            for field in list(model.get("flds") or [])
        ]
    except Exception:
        all_field_names = []

    field_names = visible_field_names(all_field_names)
    fields: list[dict[str, str]] = []
    for field_name in field_names:
        try:
            raw_value = str(note[field_name] or "")
        except Exception:
            raw_value = ""
        value = raw_value.strip()
        if not value:
            continue
        fields.append({"name": field_name, "value": value})

    title = ""
    if fields:
        title = fields[0]["value"].splitlines()[0].strip()
    if not title:
        title = t("reader_note_number", number=nid)

    tags = []
    try:
        tags = [str(tag).strip() for tag in list(getattr(note, "tags", []) or []) if str(tag).strip()]
    except Exception:
        tags = []

    card_count = 0
    try:
        card_count = len(list(note.cards() or []))
    except Exception:
        card_count = 0

    return {
        "note_id": nid,
        "title": title,
        "fields": fields,
        "tags": tags,
        "card_count": int(card_count),
    }


def _render_pdf_page_note_preview_html(payload: dict) -> str:
    title = escape(str(payload.get("title") or ""))
    note_id = int(payload.get("note_id") or 0)
    fields = list(payload.get("fields") or [])
    tags = [str(tag).strip() for tag in list(payload.get("tags") or []) if str(tag).strip()]
    card_count = int(payload.get("card_count") or 0)

    parts = [
        f"<div style='font-size:15px; font-weight:600; margin-bottom:4px;'>{title}</div>",
        (
            "<div style='color:#8892a0; font-size:12px; margin-bottom:10px;'>"
            + escape(t("reader_note_id", number=note_id))
            + (" · " + escape(tn("reader_note_cards", card_count)) if card_count > 0 else "")
            + "</div>"
        ),
    ]
    if tags:
        parts.append(
            "<div style='margin-bottom:10px;'>"
            f"<span style='color:#8892a0; font-size:12px;'>{escape(t('reader_tags'))}:</span> "
            f"{escape(', '.join(tags))}</div>"
        )

    if fields:
        for field in fields:
            field_name = escape(str(field.get("name") or ""))
            value = escape(str(field.get("value") or "")).replace("\n", "<br>")
            parts.append(
                "<div style='margin-bottom:12px;'>"
                f"<div style='font-weight:600; margin-bottom:4px;'>{field_name}</div>"
                "<div style='white-space:normal; line-height:1.45; "
                "background:rgba(255,255,255,0.04); border:1px solid rgba(140,140,140,0.25); "
                f"border-radius:6px; padding:8px 10px;'>{value}</div>"
                "</div>"
            )
    else:
        parts.append(f"<div style='color:#8892a0;'>{escape(t('reader_note_no_visible_fields'))}</div>")
    return "".join(parts)


def show_pdf_page_card_preview(note_id: int) -> bool:
    payload = _load_pdf_page_note_preview(note_id)
    if not payload:
        return False

    dlg = QDialog(mw)
    dlg.setProperty("incrementoButtonHints", True)
    dlg.setWindowTitle(t("reader_pdf_page_card_preview"))
    dlg.resize(780, 560)
    layout = QVBoxLayout(dlg)

    browser = QTextBrowser(dlg)
    browser.setReadOnly(True)
    browser.setOpenExternalLinks(True)
    browser.setHtml(_render_pdf_page_note_preview_html(payload))
    layout.addWidget(browser, 1)

    buttons = QDialogButtonBox(parent=dlg)
    open_btn = buttons.addButton(t("reader_open_in_browser"), QDialogButtonBox.ButtonRole.ActionRole)
    close_btn = buttons.addButton(QDialogButtonBox.StandardButton.Close)
    close_btn.setText(t("reader_close"))
    qconnect(
        open_btn.clicked,
        lambda _checked=False, nid=int(payload["note_id"]): _browse_note_in_browser(nid),
    )
    qconnect(close_btn.clicked, dlg.accept)
    layout.addWidget(buttons)
    dlg.exec()
    return True


def _pdf_limit_summary_text(status: dict) -> str:
    if not status.get("enabled"):
        return t("reader_pdf_no_limit")
    limit = int(status.get("daily_page_limit", 0) or 0)
    used = int(status.get("pages_used", 0) or 0)
    remaining = int(status.get("pages_remaining", 0) or 0)
    mode = str(status.get("enforcement_mode") or "warning")
    if mode not in {"warning", "soft_lock", "hard_stop"}:
        mode = "warning"
    return t(
        "reader_pdf_limit_summary",
        used=used,
        limit=limit,
        remaining=remaining,
        mode=t(f"reader_limit_{mode}"),
    )


class _PdfReadingLimitDialog(QDialog):
    def __init__(self, parent, *, settings: dict, status: dict):
        super().__init__(parent)
        self.setWindowTitle(t("reader_pdf_limit_title"))
        self.setModal(True)
        self.resize(430, 220)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        summary = QLabel(self._summary_text(status))
        summary.setWordWrap(True)
        summary.setStyleSheet(
            "QLabel { background: rgba(74,144,217,0.10); border: 1px solid rgba(74,144,217,0.35); "
            "border-radius: 6px; padding: 8px; }"
        )
        layout.addWidget(summary)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)

        self._enabled = QCheckBox(t("reader_pdf_limit_enabled"))
        self._enabled.setChecked(bool(settings.get("enabled")))
        form.addRow(t("reader_enabled"), self._enabled)

        row = QWidget(self)
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(6)

        self._limit_spin = QSpinBox(self)
        self._limit_spin.setRange(1, 5000)
        self._limit_spin.setValue(max(1, int(settings.get("daily_page_limit", 10) or 10)))
        row_layout.addWidget(self._limit_spin)

        self._mode = QComboBox(self)
        self._mode.addItem(t("reader_warning_only"), "warning")
        self._mode.addItem(t("reader_soft_lock_override"), "soft_lock")
        self._mode.addItem(t("reader_hard_stop"), "hard_stop")
        idx = self._mode.findData(str(settings.get("enforcement_mode") or "warning"))
        self._mode.setCurrentIndex(max(0, idx))
        row_layout.addWidget(self._mode, 1)
        form.addRow(t("reader_limit"), row)

        hint = QLabel(t("reader_day_end_hint"))
        hint.setStyleSheet("color: gray; font-size: 11px;")
        hint.setWordWrap(True)
        form.addRow("", hint)
        layout.addLayout(form)

        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setText(t("reader_ok"))
        self._buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(t("reader_cancel"))
        qconnect(self._buttons.accepted, self.accept)
        qconnect(self._buttons.rejected, self.reject)
        layout.addWidget(self._buttons)

        qconnect(self._enabled.toggled, self._sync_enabled_state)
        self._sync_enabled_state()

    @staticmethod
    def _summary_text(status: dict) -> str:
        return _pdf_limit_summary_text(status)

    def _sync_enabled_state(self) -> None:
        enabled = self._enabled.isChecked()
        self._limit_spin.setEnabled(enabled)
        self._mode.setEnabled(enabled)

    def result_settings(self) -> dict:
        return {
            "enabled": self._enabled.isChecked(),
            "daily_page_limit": int(self._limit_spin.value()),
            "enforcement_mode": str(self._mode.currentData() or "warning"),
        }


def _summarize_due_review_pages(due_cards: list[dict]) -> str:
    pages = sorted({int(row.get("page", 0) or 0) for row in due_cards if int(row.get("page", 0) or 0) > 0})
    if not pages:
        return t("reader_earlier_pages")
    if len(pages) <= 6:
        return ", ".join(str(page) for page in pages)
    preview = ", ".join(str(page) for page in pages[:6])
    return t("reader_more_pages", preview=preview, count=len(pages) - 6)


def _pdf_due_review_details_html(due_cards: list[dict]) -> str:
    lines = []
    for row in due_cards[:20]:
        title = escape(str(row.get("title") or t("reader_card_number", number=row.get("card_id"))), quote=True)
        excerpt = escape(str(row.get("excerpt") or "").strip(), quote=True)
        due_state = str(row.get("due_state") or "due").casefold()
        state = escape(t(f"reader_due_state_{due_state}") if due_state in {"due", "new", "learning", "review"} else t("reader_due_state_due"), quote=True)
        detail = f"{escape(t('reader_page_number', page=int(row.get('page', 0) or 0)))} — {title} <span style='color:#8892a0;'>({state})</span>"
        if excerpt:
            detail += f"<br><span style='color:#8892a0;'>{excerpt}</span>"
        lines.append(f"<div style='margin-bottom:8px;'>{detail}</div>")
    if len(due_cards) > 20:
        lines.append(f"<div style='color:#8892a0;'>{escape(tn('reader_more_due_cards', len(due_cards) - 20))}</div>")
    return "".join(lines)


class _PdfDueReviewPromptDialog(QDialog):
    def __init__(self, parent, *, due_cards: list[dict], settings: dict, current_page: int):
        super().__init__(parent)
        self._review_now = False
        self.setWindowTitle(t("reader_pdf_review_due_title"))
        self.setModal(True)
        self.resize(520, 360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        count = len(due_cards)
        earlier_pages = _summarize_due_review_pages(due_cards)
        summary = QLabel(tn("reader_pdf_due_summary", count, current_page=current_page, pages=earlier_pages))
        summary.setWordWrap(True)
        summary.setStyleSheet(
            "QLabel { background: rgba(74,144,217,0.10); border: 1px solid rgba(74,144,217,0.35); "
            "border-radius: 6px; padding: 8px; }"
        )
        layout.addWidget(summary)

        detail_label = QLabel(t("reader_review_due_hint"))
        detail_label.setWordWrap(True)
        layout.addWidget(detail_label)

        details = QTextEdit(self)
        details.setReadOnly(True)
        details.setMinimumHeight(180)
        details.setHtml(self._details_html(due_cards))
        layout.addWidget(details, 1)

        self._offer_on_open = QCheckBox(t("reader_pdf_offer_due"))
        self._offer_on_open.setChecked(bool(settings.get("enabled", True)))
        layout.addWidget(self._offer_on_open)

        buttons = QDialogButtonBox(parent=self)
        self._review_btn = buttons.addButton(t("reader_review_now"), QDialogButtonBox.ButtonRole.AcceptRole)
        self._skip_btn = buttons.addButton(t("reader_not_now"), QDialogButtonBox.ButtonRole.RejectRole)
        qconnect(self._review_btn.clicked, self._accept_review)
        qconnect(self._skip_btn.clicked, self.reject)
        layout.addWidget(buttons)

    @staticmethod
    def _details_html(due_cards: list[dict]) -> str:
        return _pdf_due_review_details_html(due_cards)

    def _accept_review(self) -> None:
        self._review_now = True
        self.accept()

    def review_requested(self) -> bool:
        return self._review_now

    def offer_on_open_enabled(self) -> bool:
        return bool(self._offer_on_open.isChecked())

# ── Callback injection (breaks circular import with __init__.py) ──────────────

_cb_open_add_card_dock = None  # () -> None
_cb_fill_dock_field = None  # (idx: int, text: str) -> None
_cb_get_add_card_dock = None  # () -> QDockWidget | None
_cb_pdf_view_started = None  # (card_id: int) -> None
_cb_pdf_view_stopped = None  # (card_id: int | None) -> None
_cb_open_current_document_search_results = None  # () -> bool
_cb_reading_queue_next = None


def register_add_card_callbacks(open_fn, fill_fn, get_dock_fn) -> None:
    """Called by __init__.py after its own functions are defined.

    Must be called before any PDF card is reviewed.  In practice it is called
    at module-load time of __init__.py, which is always before the reviewer
    opens.
    """
    global _cb_open_add_card_dock, _cb_fill_dock_field, _cb_get_add_card_dock
    _cb_open_add_card_dock = open_fn
    _cb_fill_dock_field = fill_fn
    _cb_get_add_card_dock = get_dock_fn


def register_pdf_view_callbacks(start_fn, stop_fn) -> None:
    global _cb_pdf_view_started, _cb_pdf_view_stopped
    _cb_pdf_view_started = start_fn
    _cb_pdf_view_stopped = stop_fn


def register_current_document_search_results_callback(open_fn) -> None:
    global _cb_open_current_document_search_results
    _cb_open_current_document_search_results = open_fn


def register_reading_queue_next_callback(open_fn) -> None:
    global _cb_reading_queue_next
    _cb_reading_queue_next = open_fn


def _pdf_reading_queue_js(card_id: int) -> str:
    config, profile = _config(), _active_profile()
    candidates = reading_queue_candidates(config, profile, card_id)
    state = {
        "cardId": card_id,
        "label": t("reader_bookshelf_queue_next") if candidates else "",
        "plan": reading_plan_action(config, profile, card_id, col=getattr(mw, "col", None)),
    }
    return (f"window._incPdfReadingQueueNext = {json.dumps(state)};"
            "window.incrementoSetPdfReadingQueueNext?.(window._incPdfReadingQueueNext);")


def refresh_pdf_reading_queue() -> None:
    card_id = current_pdf_card_id()
    if _pdf_dock is None or card_id is None or _pdf_showing_missing_screen:
        return
    try:
        _pdf_dock._view.page().runJavaScript(_pdf_reading_queue_js(card_id))
    except (AttributeError, RuntimeError):
        pass


def _add_card_source_for_new_note() -> str:
    try:
        try:
            from . import add_card_dock as _add_card_dock_mod
        except Exception:
            import add_card_dock as _add_card_dock_mod  # type: ignore

        pending = _add_card_dock_mod.pending_extract_options()
        pending_source = str((pending or {}).get("source") or "").strip()
        if pending_source:
            return pending_source
        return str(_add_card_dock_mod.recent_fill_source() or "").strip()
    except Exception:
        return ""


def _add_card_dock_module():
    try:
        from . import add_card_dock as _add_card_dock_mod
    except Exception:
        import add_card_dock as _add_card_dock_mod  # type: ignore
    return _add_card_dock_mod


def _current_reviewer_card_id() -> int | None:
    try:
        reviewer = getattr(mw, "reviewer", None)
        card = getattr(reviewer, "card", None) if reviewer is not None else None
        card_id = int(card.id) if card is not None else 0
        return card_id if card_id > 0 else None
    except Exception:
        return None


# ── Citation helper (called by _fill_dock_field in __init__.py) ───────────────


def _normalize_pdf_reference_excerpt(
    text: str | None,
    *,
    max_chars: int = _PDF_REF_EXCERPT_MAX_CHARS,
) -> str:
    raw = str(text or "")
    if not raw.strip():
        return ""
    raw = re.sub(r"</?(?:br|p|div|li)\b[^>]*>", " ", raw, flags=re.I)
    raw = re.sub(r"<[^>]+>", "", raw)
    raw = unescape(raw)
    raw = re.sub(r"\s+", " ", raw).strip()
    return raw[:max_chars].strip()


def _pdf_search_snippet(plain: str, offset: int, max_len: int = 180) -> str:
    start = max(0, offset - (max_len // 3))
    end = min(len(plain), start + max_len)
    snippet = plain[start:end]
    if start > 0:
        snippet = "..." + snippet
    if end < len(plain):
        snippet += "..."
    return snippet


def current_card_pdf_search_hits(card_id: int, query: str, *, limit: int = 250, profile: str | None = None,
                                 cancel=None, max_page: int = 1_000_000) -> list[dict]:
    try:
        normalized_card_id = int(card_id or 0)
    except Exception:
        normalized_card_id = 0
    normalized_query = " ".join(normalize("NFKC", str(query or "")[:200]).split())
    if normalized_card_id <= 0 or not normalized_query or limit <= 0:
        return []
    if cancel is not None:
        try:
            from ..backend.db import CompiledSearch
        except ImportError:
            from db import CompiledSearch
        normalized_query = CompiledSearch(normalized_query, cancel=cancel)
    rows = search_pdf_text_index_for_card(
        _ADDON_DIR,
        profile or _active_profile(),
        normalized_card_id,
        normalized_query,
        limit=limit, max_page=max_page,
    )
    pattern = re.compile(re.escape(normalized_query.lower()))
    hits = []
    for page, text in sorted(rows):
        if cancel is not None and cancel.is_set():
            break
        plain = " ".join(normalize("NFKC", text).split())
        for occurrence, match in enumerate(pattern.finditer(plain.lower())):
            offset = match.start()
            hits.append({"page": page, "occurrence": occurrence,
                         "snippet": _pdf_search_snippet(plain, offset),
                         "excerpt": _pdf_search_snippet(plain, offset, max_len=260)})
            if len(hits) >= limit:
                return hits
    return hits


def current_pdf_search_context() -> dict | None:
    card_id = current_pdf_card_id()
    if card_id is None or _pdf_dock is None:
        return None
    try:
        if not _pdf_reader_is_visible():
            return None
    except Exception:
        return None
    return {
        "documentKind": "pdf",
        "documentLabel": pdf_display_label_from_filename(str(_current_pdf_filename or ""), fallback="PDF"),
        "cardId": int(card_id),
        "query": str(_current_pdf_search_query or ""),
        "hits": list(_current_pdf_search_hits or []),
    }


def _sync_pdf_search_state(
    query: str,
    hits: list[dict],
    active_index: int = -1,
) -> None:
    global _current_pdf_search_query, _current_pdf_search_hits, _current_pdf_search_hit_index
    _current_pdf_search_query = str(query or "")
    _current_pdf_search_hits = list(hits or [])
    _current_pdf_search_hit_index = int(active_index) if hits else -1
    if _current_pdf_search_hit_index < -1:
        _current_pdf_search_hit_index = -1


def _emit_pdf_search_state(*, jump=False, pending=False, replace_query=False) -> None:
    if _pdf_dock is None:
        return
    payload = {
        "query": _current_pdf_search_query,
        "hits": _current_pdf_search_hits,
        "activeIndex": _current_pdf_search_hit_index,
        "jump": jump,
        "pending": pending,
        "replaceQuery": replace_query,
    }
    js = (
        "window.incrementoReceivePdfSearchState && "
        f"window.incrementoReceivePdfSearchState({json.dumps(payload)});"
    )
    try:
        _pdf_dock._view.page().runJavaScript(js)
    except Exception:
        pass


def _normalize_pdf_page_label(value: object) -> str:
    if (
        not isinstance(value, str)
        or len(value) > 128
        or any(ord(char) < 32 or ord(char) == 127 for char in value)
    ):
        return ""
    return value.strip()


def _receive_pdf_page_labels(data: object) -> None:
    global _current_pdf_page_labels
    if (
        not isinstance(data, dict)
        or "labels" not in data
        or isinstance(data.get("cardId"), bool)
        or not isinstance(data.get("cardId"), int)
        or data.get("cardId") != current_pdf_card_id()
        or not _current_pdf_filename
        or data.get("filename") != _current_pdf_filename
    ):
        return
    labels = data.get("labels")
    if labels is None:
        _current_pdf_page_labels = ()
    elif (
        isinstance(labels, list)
        and 0 < len(labels) <= 20_000
        and all(isinstance(label, str) and len(label) <= 128
                and not any(ord(char) < 32 or ord(char) == 127 for char in label)
                for label in labels)
    ):
        _current_pdf_page_labels = tuple(label.strip() for label in labels)


def _pdf_citation_display_page(page: int, page_label: object = None) -> str:
    label = _normalize_pdf_page_label(page_label)
    if not label and 0 < page <= len(_current_pdf_page_labels):
        label = _current_pdf_page_labels[page - 1]
    mode = configured_pdf_citation_page_numbering()
    if mode == "pdf" or not label:
        return str(page)
    if mode == "both" and label != str(page):
        return t("reader_pdf_citation_page_both", label=label, page=page)
    return label


def _current_pdf_display_label() -> str:
    """Prefer the saved document title over a generated storage filename."""
    card_id = current_pdf_card_id()
    if card_id is not None:
        try:
            card = mw.col.get_card(card_id)
            note = mw.col.get_note(card.nid)
            title = note["Title"]
            if isinstance(title, str) and title.strip():
                return title.strip()
        except Exception:
            pass
    return pdf_display_label_from_filename(str(_current_pdf_filename or ""))


def pdf_citation(
    excerpt_text: str | None = None,
    *,
    highlight_id: str = "",
    page: int | None = None,
    page_label: str | None = None,
    scroll_ratio: float | None = None,
    passage: dict | None = None,
) -> str:
    """Display a printed label while reopening the physical PDF page."""
    card_id = current_pdf_card_id()
    if not card_id or not _current_pdf_filename:
        return ""
    resolved_page = int(page or get_page(_ADDON_DIR, _active_profile(), card_id) or 1)
    display_page = _pdf_citation_display_page(resolved_page, page_label)
    name = _current_pdf_display_label()
    payload = {
        "card_id": int(card_id),
        "filename": str(_current_pdf_filename or "").strip(),
        "page": resolved_page,
    }
    excerpt = _normalize_pdf_reference_excerpt(excerpt_text)
    if excerpt:
        payload["excerpt"] = excerpt
    normalized_highlight_id = str(highlight_id or "").strip()
    if normalized_highlight_id:
        payload["highlight_id"] = normalized_highlight_id
    normalized_scroll_ratio = normalize_reader_anchor_scroll_ratio(scroll_ratio)
    if normalized_scroll_ratio is not None:
        payload["scroll_ratio"] = normalized_scroll_ratio
    if passage:
        try:
            payload['passage'] = normalize_passage(passage)
        except ValueError:
            return ''
    cmd = "incremento_open_pdf_ref:" + json.dumps(payload, ensure_ascii=False)
    onclick = escape(f"pycmd({json.dumps(cmd)}); return false;", quote=True)
    return (
        f"<a onclick=\"{onclick}\" "
        f'style="cursor:pointer; color:#4a90d9; text-decoration:none;">'
        f'{escape(t("reader_pdf_citation_label", page=display_page, title=name))}</a>'
    )


def pdf_reference_html_for_citation(
    excerpt_html: object,
    citation_html: object,
) -> str:
    """Build a PDF reference with a screenshot or matched indexed-text preview."""
    command = reader_anchor_command_from_html(citation_html)
    prefix = "incremento_open_pdf_ref:"
    if command is None or not command.startswith(prefix):
        return ""
    try:
        payload = json.loads(command[len(prefix) :])
        card_id = int(payload["card_id"])
        page = int(payload["page"])
        filename = str(payload["filename"] or "").strip()
    except (KeyError, TypeError, ValueError, OverflowError, json.JSONDecodeError):
        return ""
    profile = _active_profile()
    pdf_path = pdf_storage_abspath(filename, profile=profile)
    if not pdf_path:
        return ""
    excerpt = _normalize_pdf_reference_excerpt(
        str(excerpt_html or ""), max_chars=MAX_EXCERPT_CHARS
    ) or str(payload.get("excerpt") or "").strip()

    highlight_rects = None
    highlight_id = str(payload.get("highlight_id") or "").strip()
    if highlight_id:
        try:
            for highlight in load_highlights(_ADDON_DIR, profile, card_id):
                if (
                    str(highlight.get("id") or "") == highlight_id
                    and int(highlight.get("page", 0) or 0) == page
                ):
                    highlight_rects = highlight.get("rects")
                    # The card field can also contain a note about the passage.
                    excerpt = _normalize_pdf_reference_excerpt(
                        external_plain_text_to_anki_html(highlight.get("text")),
                        max_chars=MAX_EXCERPT_CHARS,
                    ) or excerpt
                    break
        except Exception:
            highlight_rects = None
    context_rows = configured_pdf_context_rows()
    preview_label = t("reader_pdf_source_preview")
    try:
        image = render_pdf_context_snapshot(
            pdf_path,
            page_number=page,
            excerpt=excerpt,
            context_rows=context_rows,
            highlight_rects=highlight_rects,
        )
        media_filename = add_snapshot_to_anki_media(mw.col, image) if image else ""
        if media_filename:
            return pdf_snapshot_reference_html(
                excerpt_html,
                citation_html,
                media_filename,
                preview_label=preview_label,
            )
    except Exception:
        # Optional rendering/media failures must not hide available text context.
        pass
    try:
        page_text = _pdf_page_text(_ADDON_DIR, profile, card_id, page, max_chars=250_000)
    except Exception:
        return ""
    return pdf_text_context_reference_html(
        excerpt_html,
        citation_html,
        page_text,
        excerpt=excerpt,
        context_rows=context_rows,
        preview_label=preview_label,
    )


def _normalize_pdf_context_anchor(data: object) -> dict[str, int | float | str] | None:
    if not isinstance(data, dict):
        return None
    try:
        current_card_id = int(_current_pdf_card_id or 0)
        card_id = int(data.get("cardId") or 0)
        page = int(data.get("page") or 0)
    except (TypeError, ValueError, OverflowError):
        return None
    scroll_ratio = normalize_reader_anchor_scroll_ratio(data.get("scrollRatio"))
    if (
        current_card_id <= 0
        or card_id != current_card_id
        or page <= 0
        or page > 1_000_000
        or scroll_ratio is None
    ):
        return None
    anchor: dict[str, int | float | str] = {
        "card_id": card_id,
        "page": page,
        "scroll_ratio": scroll_ratio,
    }
    page_label = _normalize_pdf_page_label(data.get("pageLabel"))
    if page_label:
        anchor["page_label"] = page_label
    return anchor


def _copy_pdf_context_anchor(data: object) -> bool:
    anchor = _normalize_pdf_context_anchor(data)
    if anchor is None or not _current_pdf_filename:
        return False
    page = int(anchor["page"])
    page_label = str(anchor.get("page_label") or "")
    html = pdf_citation(
        page=page,
        page_label=page_label,
        scroll_ratio=float(anchor["scroll_ratio"]), passage=data.get("passage"),
    )
    label = _current_pdf_display_label()
    display_page = _pdf_citation_display_page(page, page_label)
    if not html or not set_reader_anchor_clipboard(html, t("reader_pdf_copied_label", title=label, page=display_page)):
        return False
    tooltip(t("reader_pdf_link_copied"))
    return True


def _close_pdf_page_links():
    bridge = getattr(_pdf_dock, '_page_links', None) if _pdf_dock is not None else None
    if bridge is not None:
        bridge.close()
        _pdf_dock._page_links = None


def _handle_pdf_page_links(payload):
    if _pdf_dock is None:
        return False
    try:
        from .pdf_page_links import PdfPageLinksBridge
    except ImportError:
        from pdf_page_links import PdfPageLinksBridge
    bridge = getattr(_pdf_dock, '_page_links', None)
    if bridge is None or not bridge.current():
        _close_pdf_page_links()
        profile, card_id, filename, dock = _active_profile(), _current_pdf_card_id, _current_pdf_filename, _pdf_dock
        generation = _pdf_annotation_generation
        viewer = dock._view.page()
        def current():
            return (profile == _active_profile() and card_id == _current_pdf_card_id
                    and filename == _current_pdf_filename and dock is _pdf_dock
                    and generation == _pdf_annotation_generation)
        def jump(snapshot, link):
            _follow_pdf_passage(snapshot, link)
        bridge = PdfPageLinksBridge(profile=profile, card_id=card_id, filename=filename,
            owner=dock, is_current=current, open_pdf=jump,
            reply=lambda data: viewer.runJavaScript('window.incrementoReceivePdfPageLinks?.(' + json.dumps(data) + ');'),
            refresh=lambda: viewer.runJavaScript('window.incrementoRefreshPdfPageLinks?.();'))
        dock._page_links = bridge
    return bridge.handle(payload)


def _open_pdf_document_links(payload, *, create):
    if (not isinstance(payload, dict) or type(payload.get("cardId")) is not int
            or payload["cardId"] != _current_pdf_card_id or payload["cardId"] <= 0
            or type(payload.get("page")) is not int or not 1 <= payload["page"] <= 1_000_000):
        return False
    try:
        from . import document_link_ui
    except ImportError:
        import document_link_ui
    profile, card_id, filename, dock = _active_profile(), _current_pdf_card_id, _current_pdf_filename, _pdf_dock
    generation = _pdf_annotation_generation
    def current():
        return (profile == _active_profile() and card_id == _current_pdf_card_id
                and filename == _current_pdf_filename and dock is _pdf_dock
                and generation == _pdf_annotation_generation)
    source = {"card_id": card_id, "kind": "pdf", "page": payload["page"],
              "quote": str(payload.get("quote") or "")[:2000]}
    if payload.get("passage"):
        source["passage"] = payload["passage"]
    action = document_link_ui.link_pdf if create else document_link_ui.show_links
    action(source, owner=dock, is_current=current)
    return True


def _show_pdf_reader_context_menu(view, position) -> bool:
    try:
        x = int(position.x())
        y = int(position.y())
    except (AttributeError, TypeError, ValueError, OverflowError):
        return False
    profile = _active_profile()
    card_id = _current_pdf_card_id
    filename = _current_pdf_filename
    viewer_page = view.page()
    nonce = viewer_page._bridge_nonce
    writing_selection = str(view.selectedText() or "")[:2001] if callable(getattr(view, "selectedText", None)) else ""
    selected_text = writing_selection[:2000]
    request = object()
    view._incremento_image_menu_request = request

    def is_current(menu, *, menu_visible=True):
        try:
            return (
                _pdf_dock is not None and _pdf_dock._view is view and _pdf_reader_is_visible()
                and _active_profile() == profile and _current_pdf_card_id == card_id
                and _current_pdf_filename == filename and viewer_page._bridge_nonce == nonce
                and view._incremento_image_menu_request is request
                and (not menu_visible or getattr(view, "_incremento_reader_anchor_context_menu", None) is menu)
            )
        except (AttributeError, RuntimeError):
            return False

    def populate_menu(menu, payload):
        if not is_current(menu) or not isinstance(payload, dict):
            return
        anchor = _normalize_pdf_context_anchor(payload)
        if anchor is not None:
            try:
                from .recording_link_dialog import add_context_actions
                from .writing_excerpt_ui import add_context_actions as writing_actions
            except ImportError:
                from recording_link_dialog import add_context_actions
                from frontend.writing_excerpt_ui import add_context_actions as writing_actions
            writing_actions(menu, dict(kind='pdf', card_id=card_id, page=anchor['page'],
                scroll=anchor.get('scroll_ratio', 0), quote=writing_selection), owner=_pdf_dock,
                is_current=lambda: is_current(menu, menu_visible=False))
            add_context_actions(menu, dict(kind='pdf', card_id=card_id, page=anchor['page'],
                scroll=anchor.get('scroll_ratio', 0), quote=selected_text), owner=_pdf_dock,
                is_current=lambda: is_current(menu, menu_visible=False))
            for key, create in (("reader_reference_add", True), ("reader_reference_links", False)):
                action = menu.addAction(t(key))
                action.triggered.connect(lambda checked=False, new=create: _open_pdf_document_links(
                    {"cardId": card_id, "page": anchor["page"], "quote": selected_text, "passage": payload.get("passage")}, create=new) if is_current(menu) else None)
        if anchor is not None:
            try:
                from .reader_coverage import add_coverage_actions
            except ImportError:
                from frontend.reader_coverage import add_coverage_actions
            add_coverage_actions(menu, getattr(_pdf_dock, '_coverage_tracker', None), anchor,
                owner=_pdf_dock, current=lambda: is_current(menu, menu_visible=False))
        point = payload.get("imagePoint")
        if anchor is None or not isinstance(point, dict) or not filename:
            return
        pdf_path = pdf_storage_abspath(filename, profile=profile)
        if not pdf_path:
            return
        try:
            from .pdf_image_copy import add_pdf_image_copy_action
        except ImportError:
            from pdf_image_copy import add_pdf_image_copy_action
        add_pdf_image_copy_action(
            menu, pdf_path=pdf_path, point={**point, "page": anchor["page"]},
            is_current=lambda: is_current(menu), run_in_background=mw.taskman.run_in_background,
        )

    resolver_script = (
        "(() => { const anchor = window.incrementoPdfAnchorAtPoint "
        f"? window.incrementoPdfAnchorAtPoint({x}, {y}) : null;"
        "if (!anchor) return null; return { ...anchor, imagePoint: "
        f"window.incrementoPdfImagePointAtPoint?.({x}, {y}) || null }}; }})();"
    )
    return show_reader_anchor_context_menu(
        view,
        position,
        resolver_script=resolver_script,
        on_copy=_copy_pdf_context_anchor,
        action_label=t("reader_copy_link_to_place"),
        populate_menu=populate_menu,
        highlight_is_current=lambda: is_current(None, menu_visible=False),
    )


_PDF_REF_HIGHLIGHT_RE = re.compile(r'"highlight_id"\s*:\s*"([^"]+)"')
_PDF_REF_PAGE_RE = re.compile(r'"page"\s*:\s*(\d+)')


def _extract_pdf_reference_from_note(note) -> dict[str, object]:
    for field in list(getattr(note, "fields", []) or []):
        field_text = unescape(str(field or "")).replace('\\"', '"')
        highlight_match = _PDF_REF_HIGHLIGHT_RE.search(field_text)
        if not highlight_match:
            continue
        page_match = _PDF_REF_PAGE_RE.search(field_text)
        try:
            page = int(page_match.group(1)) if page_match else 0
        except Exception:
            page = 0
        return {
            "highlight_id": str(highlight_match.group(1) or "").strip(),
            "page": page if page > 0 else None,
        }
    return {}


# ── pycmd message protocol constants ─────────────────────────────────────────
# All pycmd messages from the PDF viewer JS are prefixed with _PYCMD_BRIDGE.
# Each handler constant names one message type, making typos compile-time errors.

_PYCMD_BRIDGE = "__incremento_pycmd__:"
_MSG_NAV = "incremento_pdf_nav:"
_MSG_ZOOM = "incremento_pdf_zoom:"
_MSG_SCROLL = "incremento_pdf_scroll:"
_MSG_APPEARANCE = "incremento_pdf_appearance:"
_MSG_LINK_PREVIEW_ZOOM = "incremento_pdf_link_preview_zoom:"
_MSG_LINK_PREVIEW_SIZE = "incremento_pdf_link_preview_size:"
_MSG_PAGE_LABELS = "incremento_pdf_page_labels:"
_MSG_HL_ADD = "incremento_pdf_hl_add:"
_MSG_HL_UPDATE = "incremento_pdf_hl_update:"
_MSG_HL_COLOR = "incremento_pdf_hl_color:"
_MSG_ANNOTATIONS = "incremento_pdf_annotations"
_MSG_HL_DEL = "incremento_pdf_hl_del:"
_MSG_MARK_READ = "incremento_pdf_mark_read:"
_MSG_CMD1 = "incremento_pdf_cmd1:"
_MSG_OPEN_ADD_CARD = "incremento_open_add_card"
_MSG_FILL_FIELD = "incremento_fill_field:"
_MSG_SNAPSHOT = "incremento_pdf_snapshot:"
_MSG_FINISHED = "incremento_pdf_finished:"
_MSG_PLAN_COMPLETION = "incremento_pdf_plan_completion:"
_MSG_OPEN_CARD = "incremento_open_card:"
_MSG_OPEN_ALL_CARDS = "incremento_open_all_pdf_cards:"
_MSG_OPEN_PAGE_CARDS = "incremento_open_page_cards:"
_MSG_SELECTION_STATE = "incremento_selection_state:"
_MSG_LIMIT_SETTINGS = "incremento_pdf_limit_settings:"
_MSG_LIMIT_OVERRIDE = "incremento_pdf_limit_override:"
_MSG_DUE_REVIEW = "incremento_pdf_due_review:"
_MSG_REVIEW_ALL = "incremento_pdf_review_all:"
_MSG_REPAIR_MISSING = "incremento_pdf_repair_missing:"
_MSG_REGENERATE_COVER = "incremento_pdf_regenerate_cover:"
_MSG_HL_NOTE = "incremento_pdf_hl_note:"
_MSG_HL_CARD = "incremento_pdf_hl_card:"
_MSG_HL_BULK_CARDS = "incremento_pdf_hl_bulk_cards"
_MSG_BOOKMARK_ADD = "incremento_pdf_bookmark_add:"
_MSG_BOOKMARK_DELETE = "incremento_pdf_bookmark_delete:"
_MSG_BOOKMARK_LIST = "incremento_pdf_bookmark_list:"
_MSG_FIND = "incremento_pdf_find:"
_MSG_FIND_NAV = "incremento_pdf_find_nav:"
_MSG_OPEN_FIND_DIALOG = "incremento_pdf_open_find_dialog"
_MSG_OPEN_LINK = "incremento_pdf_open_link:"
_MSG_READ_NEXT = "incremento_pdf_read_next:"


def _refresh_pdf_bridge(page) -> None:
    """Install the current one-load command capability in the trusted viewer."""
    try:
        nonce = str(page.bridge_nonce() or "")
    except (AttributeError, RuntimeError, TypeError):
        return
    if not nonce:
        return
    bridge_prefix = f"{_PYCMD_BRIDGE}{nonce}:"
    page.runJavaScript(
        "window.pycmd = function(msg) {"
        f"console.log({json.dumps(bridge_prefix)} + String(msg));"
        "};"
    )


def _pdf_source_js(page, path) -> str:
    file_url = QUrl.fromLocalFile(path).toString() + '?incremento=' + secrets.token_hex(8)
    return (
        f"window._pdfWorkerSrc    = {json.dumps(_WORKER_URL)};"
        f"window._pdfFileUrl      = {json.dumps(file_url)};"
        f"window._incPdfByteRange = {json.dumps(getattr(page, 'byte_range_descriptor', None))};"
    )


def _current_pdf_limit_status(card_id: int, *, current_page: int | None = None) -> dict:
    try:
        return get_pdf_daily_limit_status(
            _ADDON_DIR,
            _active_profile(),
            int(card_id),
            current_page=current_page,
        )
    except Exception:
        return {"enabled": False}


def _push_pdf_limit_status(status: dict) -> None:
    if _pdf_dock is None:
        return
    try:
        _pdf_dock._view.page().runJavaScript(
            "window.incrementoReceivePdfLimitStatus && "
            f"window.incrementoReceivePdfLimitStatus({json.dumps(status)});"
        )
    except Exception:
        pass


def _pdf_storage_path(filename: str) -> str:
    return pdf_storage_abspath(filename)


def _missing_pdf_html(filename: str, expected_path: str) -> str:
    escaped_name = escape(str(filename or "").strip() or t("reader_missing_filename"))
    escaped_path = escape(str(expected_path or "").strip())
    onclick = escape(f"pycmd({json.dumps(_MSG_REPAIR_MISSING)}); return false;", quote=True)
    locale = escape(get_locale(), quote=True)
    return f"""
<!DOCTYPE html>
<html lang="{locale}">
<head>
<meta charset="UTF-8">
<style>
html, body {{
  margin: 0;
  min-height: 100%;
  background: #181818;
  color: #e7e7e7;
  font-family: sans-serif;
}}
.wrap {{
  max-width: 720px;
  margin: 48px auto;
  padding: 0 24px;
}}
.panel {{
  background: #232323;
  border: 1px solid #474747;
  border-radius: 12px;
  padding: 20px 22px;
}}
.title {{
  font-size: 22px;
  font-weight: 700;
  margin-bottom: 10px;
}}
.copy {{
  line-height: 1.5;
  margin-bottom: 14px;
}}
.path {{
  font-family: monospace;
  font-size: 12px;
  white-space: pre-wrap;
  word-break: break-all;
  background: #111;
  border-radius: 8px;
  padding: 10px 12px;
  margin-bottom: 16px;
}}
button {{
  background: #3f6db3;
  color: white;
  border: 0;
  border-radius: 8px;
  padding: 10px 16px;
  font-size: 14px;
  cursor: pointer;
}}
button:hover {{
  background: #4b7bc7;
}}
</style>
</head>
<body>
  <div class="wrap">
    <div class="panel">
      <div class="title">{escape(t('reader_pdf_missing_title'))}</div>
      <div class="copy">
        {escape(t('reader_pdf_missing_explanation'))}
      </div>
      <div class="copy"><b>{escape(t('reader_expected_file'))}</b> {escaped_name}</div>
      <div class="path">{escaped_path}</div>
      <button onclick="{onclick}">{escape(t('reader_choose_replacement_pdf'))}</button>
    </div>
  </div>
</body>
</html>
""".strip()


def _show_missing_pdf_screen(filename: str) -> None:
    global _pdf_showing_missing_screen
    if _pdf_dock is None:
        return
    expected_path = _pdf_storage_path(filename)
    _pdf_showing_missing_screen = True
    _pdf_dock._pdf_pending_host_start = None
    _pdf_dock._view.setHtml(_missing_pdf_html(filename, expected_path), QUrl(_DOCK_HTML))


def _repair_missing_pdf() -> None:
    card_id = current_pdf_card_id()
    filename = str(_current_pdf_filename or "").strip()
    if card_id is None or not filename:
        showInfo(t("reader_pdf_repair_card_missing"))
        return
    selected_path, _ = QFileDialog.getOpenFileName(
        mw,
        t("reader_choose_replacement_pdf"),
        "",
        t("reader_pdf_file_filter"),
    )
    if not selected_path:
        return
    try:
        new_filename = replace_pdf_card_file(
            _ADDON_DIR,
            mw.col,
            int(card_id),
            selected_path,
            profile=_active_profile(),
        )
        page = get_page(_ADDON_DIR, _active_profile(), int(card_id))
        zoom = get_zoom(_ADDON_DIR, _active_profile(), int(card_id))
        read_page = get_read_page(_ADDON_DIR, _active_profile(), int(card_id))
        tooltip(t("reader_pdf_relinked"))
        show_pdf_in_dock(
            int(card_id),
            new_filename,
            page,
            zoom,
            read_page=read_page,
            preserve_history=False,
            offer_due_review_prompt=False,
        )
    except Exception as exc:
        showInfo(t("reader_pdf_relink_failed", error=exc))


def _regenerate_pdf_cover() -> None:
    card_id = current_pdf_card_id()
    if card_id is None:
        showInfo(t("reader_pdf_cover_card_missing"))
        return
    try:
        cover_filename = regenerate_pdf_card_cover(_ADDON_DIR, mw.col, int(card_id))
    except FileNotFoundError as exc:
        showInfo(t("reader_pdf_cover_failed", error=exc))
        return
    except Exception as exc:
        showInfo(t("reader_pdf_cover_failed", error=exc))
        return

    mw.col.reset()
    reviewer = getattr(mw, "reviewer", None)
    current_card = getattr(reviewer, "card", None) if reviewer is not None else None
    try:
        current_card_id = int(getattr(current_card, "id", 0) or 0)
    except Exception:
        current_card_id = 0
    if reviewer is not None and current_card_id == int(card_id):
        try:
            reviewer.card.load()
        except Exception:
            pass
        try:
            show_reviewer_question(reviewer)
        except Exception:
            pass
    if cover_filename:
        tooltip(t("reader_pdf_cover_regenerated"))
    else:
        tooltip(t("reader_pdf_cover_cleared"))


def refresh_default_highlight_color(profile: str, color: str) -> None:
    if profile != _active_profile():
        return
    if _pdf_dock is not None:
        _pdf_dock._view.page().runJavaScript(
            f'window.incrementoSetDefaultHighlightColor?.({json.dumps(color)});')
    try:
        from .pdf_reference_workspace import refresh_default_highlight_color as refresh_references
    except ImportError:
        from pdf_reference_workspace import refresh_default_highlight_color as refresh_references
    refresh_references(profile, color)


def _choose_pdf_highlight_color(data: dict) -> None:
    if not isinstance(data, dict):
        return
    try:
        from .highlight_color_dialog import choose_highlight_color, refresh_reader_default_highlight_color
    except ImportError:
        from highlight_color_dialog import choose_highlight_color, refresh_reader_default_highlight_color
    try:
        from ..backend.highlight_colors import normalize_highlight_color
    except ImportError:
        from highlight_colors import normalize_highlight_color
    cid = current_pdf_card_id()
    dock = _pdf_dock
    if cid is None or dock is None or type(data.get('cardId')) is not int or data['cardId'] != cid:
        return
    choose_default = data.get('defaultColor') is True
    color = normalize_highlight_color(data.get('currentColor', 'yellow'))
    context = (_active_profile(), cid, _current_pdf_filename, dock, _pdf_annotation_generation)
    selected = choose_highlight_color(dock, color, addon_dir=_ADDON_DIR, profile=context[0], default_color=choose_default)
    if not _pdf_annotation_context_matches(*context):
        return
    if choose_default and selected is not None:
        try:
            selected = save_reader_default_highlight_color(mw.addonManager, _ADDON_PKG, context[0], selected)
        except Exception:
            selected = None
            showInfo(t('settings_save_failed'))
        else:
            refresh_reader_default_highlight_color(context[0], selected)
    dock._view.page().runJavaScript(
        'window.incrementoPickPdfHighlightColor && '
        f'window.incrementoPickPdfHighlightColor({json.dumps(selected)});')


def _edit_pdf_highlight_note(hl_id: str) -> None:
    card_id = current_pdf_card_id()
    profile = _active_profile()
    filename, dock = _current_pdf_filename, _pdf_dock
    collection = getattr(mw, 'col', None)
    if card_id is None:
        showInfo(t("reader_pdf_highlight_card_missing"))
        return
    highlight = next(
        (
            row
            for row in load_highlights(_ADDON_DIR, profile, int(card_id))
            if str(row.get("id") or "") == str(hl_id or "")
        ),
        None,
    )
    if not highlight:
        showInfo(t("reader_pdf_highlight_missing"))
        return
    expected = (str(highlight.get('note') or ''), str(highlight.get('note_html') or ''))
    target_id = str(highlight.get('id') or '')

    def is_current():
        return (_active_profile() == profile and getattr(mw, 'col', None) is collection
                and current_pdf_card_id() == card_id and _current_pdf_filename == filename and _pdf_dock is dock)

    def save(dialog):
        try:
            updated = update_highlight_note(_ADDON_DIR, profile, int(card_id), target_id,
                dialog.note_text(), note_html=dialog.note_html(), expected_note=expected)
        except Exception as exc:
            return t('reader_pdf_highlight_note_save_failed', error=exc)
        if not updated:
            return t('reader_note_editor_changed')
        escaped_id = json.dumps(str(updated.get('id') or ''))
        escaped_note = json.dumps(str(updated.get('note') or ''))
        escaped_html = json.dumps(str(updated.get('note_html') or ''))
        try:
            dock._view.page().runJavaScript(
                'window.incrementoUpdatePdfHighlightNote && '
                f'window.incrementoUpdatePdfHighlightNote({escaped_id}, {escaped_note}, {escaped_html});'
            )
        except Exception:
            pass
        tooltip(t('reader_pdf_highlight_note_saved'))
        _schedule_pdf_annotation_sync()
        return None

    HighlightNoteDialog.show_for_annotation(mw,
        key=(_ADDON_DIR, profile, id(collection), 'pdf', int(card_id), target_id),
        title=t('reader_pdf_highlight_note_title'), excerpt=str(highlight.get('text') or ''),
        current_note=expected[0], current_note_html=expected[1], is_current=is_current, save=save)


def _current_pdf_highlight_by_id(hl_id: str) -> dict | None:
    card_id = current_pdf_card_id()
    if card_id is None:
        return None
    return next(
        (
            row
            for row in load_highlights(_ADDON_DIR, _active_profile(), int(card_id))
            if str(row.get("id") or "") == str(hl_id or "")
        ),
        None,
    )


def _open_or_create_pdf_highlight_card(hl_id: str) -> None:
    card_id = current_pdf_card_id()
    if card_id is None:
        showInfo(t("reader_pdf_highlight_card_missing"))
        return
    highlight = _current_pdf_highlight_by_id(hl_id)
    if not highlight:
        showInfo(t("reader_pdf_highlight_missing"))
        return

    source_row = get_pdf_card_source_for_highlight(
        _ADDON_DIR,
        _active_profile(),
        int(card_id),
        str(hl_id or ""),
    )
    note_id = int((source_row or {}).get("note_id", 0) or 0)
    if note_id > 0 and _note_exists(note_id):
        show_pdf_page_card_preview(note_id)
        return
    if source_row and note_id > 0 and not _note_exists(note_id):
        delete_pdf_card_source_for_highlight(
            _ADDON_DIR,
            _active_profile(),
            int(card_id),
            str(hl_id or ""),
        )

    excerpt = str(highlight.get("text") or "").strip()
    if not excerpt:
        tooltip(t("reader_pdf_highlight_empty"))
        return
    if _cb_open_add_card_dock:
        _cb_open_add_card_dock()
    target_field_idx = _resolve_pdf_highlight_extract_field_index()
    citation_html = pdf_citation(
        excerpt,
        highlight_id=str(hl_id or ""),
        page=int(highlight.get("page", 1) or 1),
    )
    if _cb_fill_dock_field:
        field_html = external_plain_text_to_anki_html(excerpt)
        annotation_html = note_display_html(highlight)
        if annotation_html:
            field_html += "<br><br>" + annotation_html
        _cb_fill_dock_field(
            target_field_idx,
            field_html,
            citation_html=citation_html,
            source_link_kind="pdf",
            mark_topic=True,
        )
    tooltip(t("reader_pdf_highlight_sent", number=target_field_idx + 1))


def _pdf_highlight_bulk_snapshot() -> dict[str, object]:
    add_card_dock = _add_card_dock_module()
    add_card_dock.prepare_pending_extract_from_source_fill("pdf")
    if _cb_open_add_card_dock:
        _cb_open_add_card_dock()
    snapshot = dict(add_card_dock.snapshot_add_card_target_state(min_visible_fields=1))
    target_field_idx = _resolve_pdf_highlight_extract_field_index()
    current_visible_fields = [
        str(name or "").strip()
        for name in list(snapshot.get("visible_fields") or [])
        if str(name or "").strip()
    ]
    note_type_options: list[dict[str, object]] = []
    seen_note_types: set[str] = set()
    try:
        all_models = list(mw.col.models.all() or [])
    except Exception:
        all_models = []
    current_note_type_name = str(snapshot.get("note_type_name") or "").strip()
    current_model = snapshot.get("note_type_model") or {}
    if current_model:
        all_models.insert(0, current_model)
    for model in all_models:
        note_type_name = str((model or {}).get("name") or "").strip()
        if not note_type_name or note_type_name in seen_note_types:
            continue
        model_fields = [
            str((field or {}).get("name") or "").strip()
            for field in list((model or {}).get("flds") or [])
            if str((field or {}).get("name") or "").strip()
        ]
        model_visible_fields = visible_field_names(model_fields)
        if target_field_idx < 0 or target_field_idx >= len(model_visible_fields):
            continue
        seen_note_types.add(note_type_name)
        note_type_options.append(
            {
                "name": note_type_name,
                "visible_fields": list(model_visible_fields),
                "target_field": model_visible_fields[target_field_idx],
                "target_field_index": target_field_idx,
            }
        )
    current_target_field = ""
    if 0 <= target_field_idx < len(current_visible_fields):
        current_target_field = current_visible_fields[target_field_idx]
    if not note_type_options:
        raise RuntimeError(
            t("reader_pdf_no_compatible_note_type")
        )
    note_type_options.sort(
        key=lambda spec: (
            0 if str(spec.get("name") or "") == current_note_type_name and str(spec.get("target_field") or "") == current_target_field else 1,
            str(spec.get("name") or "").lower(),
        )
    )
    default_note_type = note_type_options[0]
    snapshot["note_type_name"] = str(default_note_type.get("name") or "").strip()
    snapshot["visible_fields"] = list(default_note_type.get("visible_fields") or [])
    snapshot["target_field"] = str(default_note_type.get("target_field") or "").strip()
    snapshot["target_field_index"] = int(default_note_type.get("target_field_index", 0) or 0)
    deck_names: list[str] = []
    seen_deck_names: set[str] = set()
    current_deck_name = str(snapshot.get("deck_name") or "").strip()
    if current_deck_name:
        deck_names.append(current_deck_name)
        seen_deck_names.add(current_deck_name)
    try:
        for deck in list(mw.col.decks.all_names_and_ids() or []):
            deck_name = str(getattr(deck, "name", "") or "")
            if not deck_name or deck_name in seen_deck_names:
                continue
            seen_deck_names.add(deck_name)
            deck_names.append(deck_name)
    except Exception:
        pass
    snapshot["note_type_options"] = note_type_options
    snapshot["deck_names"] = deck_names
    return snapshot


def _pdf_highlight_bulk_generated_text(highlight: dict) -> str:
    excerpt = str(highlight.get("text") or "").strip()
    citation_html = pdf_citation(
        excerpt,
        highlight_id=str(highlight.get("id") or ""),
        page=int(highlight.get("page", 1) or 1),
    )
    if citation_html and _add_card_dock_module().should_add_extract_source_link("pdf"):
        reference_html = pdf_reference_html_for_citation(excerpt, citation_html)
        return reference_html or excerpt + "<br>" + citation_html
    return excerpt


def _missing_pdf_highlight_card_rows(
    pdf_card_id: int,
    snapshot: dict[str, object] | None = None,
) -> list[dict[str, object]]:
    if int(pdf_card_id or 0) <= 0:
        return []
    resolved_snapshot = dict(snapshot or _pdf_highlight_bulk_snapshot())
    target_field = str(resolved_snapshot.get("target_field") or "").strip()
    visible_fields = [
        str(name or "").strip()
        for name in list(resolved_snapshot.get("visible_fields") or [])
        if str(name or "").strip()
    ]
    rows: list[dict[str, object]] = []
    for highlight in _pdf_highlights_payload(int(pdf_card_id)):
        highlight_id = str(highlight.get("id") or "").strip()
        text = str(highlight.get("text") or "").strip()
        linked_note_id = int(highlight.get("linked_note_id", 0) or 0)
        if not highlight_id or linked_note_id > 0 or not text:
            continue
        generated_text = _pdf_highlight_bulk_generated_text(highlight)
        fields = {field_name: "" for field_name in visible_fields}
        if target_field:
            fields[target_field] = generated_text
        rows.append(
            {
                "highlight_id": highlight_id,
                "page": int(highlight.get("page", 0) or 0),
                "text": text,
                "note": str(highlight.get("note") or "").strip(),
                "generated_text": generated_text,
                "linked_note_id": linked_note_id,
                "fields": fields,
                "create": True,
                "valid": bool(str(fields.get(target_field) or "").strip()),
            }
        )
    return rows


def create_pdf_highlight_batch_notes(
    *,
    pdf_card_id: int,
    pdf_filename: str,
    snapshot: dict[str, object],
    rows: list[dict],
) -> dict[str, object]:
    if mw is None or getattr(mw, "col", None) is None:
        raise RuntimeError(t("reader_anki_collection_unavailable"))

    add_card_dock = _add_card_dock_module()
    note_type_name = str(snapshot.get("note_type_name") or "").strip()
    model = mw.col.models.by_name(note_type_name)
    if model is None:
        raise RuntimeError(t("reader_note_type_missing", name=note_type_name))
    add_card_dock._ensure_incremento_metadata_fields_saved(mw.col.models, model)

    deck_name = str(snapshot.get("deck_name") or "").strip()
    deck_id = snapshot.get("deck_id")
    deck = None
    if deck_id is not None:
        try:
            deck = mw.col.decks.get(int(deck_id))
        except Exception:
            deck = None
    if deck is None and deck_name:
        deck = mw.col.decks.by_name(deck_name)
    if deck is None:
        created_deck_name = deck_name or "Topics"
        deck_id = mw.col.decks.add_normal_deck_with_name(created_deck_name).id
    else:
        deck_id = deck["id"]

    visible_fields = [
        str(name or "").strip()
        for name in list(snapshot.get("visible_fields") or [])
        if str(name or "").strip()
    ]
    target_field = str(snapshot.get("target_field") or "").strip()
    if target_field not in visible_fields:
        raise RuntimeError(t("reader_pdf_target_field_hidden"))

    summary: dict[str, object] = {
        "created": 0,
        "skipped": 0,
        "failed": 0,
        "errors": [],
        "created_note_ids": [],
    }
    base_options = dict(snapshot.get("extract_options") or {})
    base_context = dict(snapshot.get("extract_context") or {})
    normalized_filename = str(pdf_filename or "").strip()

    for index, row in enumerate(list(rows or []), start=1):
        highlight_id = str((row or {}).get("highlight_id") or "").strip()
        fields = dict((row or {}).get("fields") or {})
        target_text = str(fields.get(target_field) or "").strip()
        if not highlight_id or not target_text:
            summary["skipped"] = int(summary["skipped"]) + 1
            continue
        source_row = get_pdf_card_source_for_highlight(
            _ADDON_DIR,
            _active_profile(),
            int(pdf_card_id),
            highlight_id,
        )
        linked_note_id = int((source_row or {}).get("note_id", 0) or 0)
        if linked_note_id > 0 and _note_exists(linked_note_id):
            summary["skipped"] = int(summary["skipped"]) + 1
            continue
        if source_row and linked_note_id > 0 and not _note_exists(linked_note_id):
            delete_pdf_card_source_for_highlight(
                _ADDON_DIR,
                _active_profile(),
                int(pdf_card_id),
                highlight_id,
            )
        try:
            note = mw.col.new_note(model)
            for field_name in visible_fields:
                note[field_name] = str(fields.get(field_name) or "")
            note.note_type()["did"] = deck_id
            added = mw.col.add_note(note, deck_id)
            if not added:
                raise RuntimeError("Anki rejected the note.")
            applied_options = add_card_dock.apply_extract_options_to_note(
                note,
                dict(base_options),
            ) or dict(base_options)
            add_card_dock.apply_extract_context_to_note(
                note,
                options=applied_options,
                context=dict(base_context),
            )
            if str((applied_options or {}).get("source") or "").strip():
                add_card_dock.mark_reviewer_extract_note_added(applied_options)
            add_card_dock._notify_video_extract_note_added(note, applied_options)
            add_pdf_card_source(
                _ADDON_DIR,
                _active_profile(),
                int(pdf_card_id),
                int((row or {}).get("page", 1) or 1),
                note.id,
                str((row or {}).get("text") or "")[:200],
                normalized_filename,
                highlight_id=highlight_id,
            )
            summary["created"] = int(summary["created"]) + 1
            note_ids = list(summary["created_note_ids"])
            note_ids.append(int(note.id))
            summary["created_note_ids"] = note_ids
        except Exception as exc:
            summary["failed"] = int(summary["failed"]) + 1
            errors = list(summary["errors"])
            errors.append(t("reader_pdf_batch_row_error", index=index, highlight_id=highlight_id, error=exc))
            summary["errors"] = errors

    return summary


def _refresh_pdf_highlight_card_links(pdf_card_id: int) -> None:
    if _pdf_dock is None or int(pdf_card_id or 0) <= 0:
        return
    try:
        current_page = get_page(_ADDON_DIR, _active_profile(), int(pdf_card_id))
        cards, counts = _reconcile_pdf_page_sources(int(pdf_card_id), current_page)
        data = {"page": current_page, "cards": cards, "pageCounts": counts}
        js = (
            "window.incrementoReceivePageCards && "
            f"window.incrementoReceivePageCards({json.dumps(data)})"
        )
        _pdf_dock._view.page().runJavaScript(js)
        _push_pdf_highlights(int(pdf_card_id))
    except Exception:
        pass


def _open_pdf_highlight_bulk_create_dialog() -> None:
    card_id = current_pdf_card_id()
    if card_id is None:
        showInfo(t("reader_pdf_current_missing"))
        return
    try:
        snapshot = _pdf_highlight_bulk_snapshot()
    except Exception as exc:
        showInfo(t("reader_pdf_add_target_failed", error=exc))
        return

    rows = _missing_pdf_highlight_card_rows(int(card_id), snapshot)
    if not rows:
        tooltip(t("reader_pdf_no_unlinked_highlights"))
        return

    try:
        try:
            from .pdf_highlight_bulk_dialog import PdfHighlightBulkDialog
        except Exception:
            from pdf_highlight_bulk_dialog import PdfHighlightBulkDialog  # type: ignore
        dlg = PdfHighlightBulkDialog(snapshot, rows, parent=mw)
    except Exception as exc:
        showInfo(t("reader_pdf_bulk_dialog_failed", error=exc))
        return

    if dlg.exec() != QDialog.DialogCode.Accepted:
        return

    summary = create_pdf_highlight_batch_notes(
        pdf_card_id=int(card_id),
        pdf_filename=str(_current_pdf_filename or ""),
        snapshot=dlg.selected_snapshot,
        rows=dlg.selected_rows,
    )
    _refresh_pdf_highlight_card_links(int(card_id))

    created = int(summary.get("created", 0) or 0)
    skipped = int(summary.get("skipped", 0) or 0)
    failed = int(summary.get("failed", 0) or 0)
    if failed:
        errors = "\n".join(str(error) for error in list(summary.get("errors") or []))
        showInfo(t("reader_pdf_batch_result", created=created, skipped=skipped, failed=failed, errors=errors))
    else:
        tooltip(t("reader_pdf_batch_success", created=created, skipped=skipped))


def _pdf_bookmarks_payload(card_id: int) -> list[dict]:
    try:
        return list_reader_bookmarks(_ADDON_DIR, _active_profile(), int(card_id), "pdf")
    except Exception:
        return []


def _push_pdf_bookmarks(card_id: int | None = None) -> None:
    _refresh_reference_pdf_state(card_id or _current_pdf_card_id, 'bookmarks')
    if _pdf_dock is None:
        return
    try:
        cid = int(card_id if card_id is not None else _current_pdf_card_id)
    except Exception:
        cid = 0
    if cid <= 0:
        return
    payload = json.dumps(_pdf_bookmarks_payload(cid))
    try:
        _pdf_dock._view.page().runJavaScript(
            f"window.incrementoReceivePdfBookmarks && window.incrementoReceivePdfBookmarks({payload});"
        )
    except Exception:
        pass


_pdf_find_jobs = None


def _update_pdf_search(query: str, *, active_index: int = 0) -> None:
    global _pdf_find_jobs
    try:
        from .document_query import DocumentQuery
    except ImportError:
        from document_query import DocumentQuery
    card_id, input_query = current_pdf_card_id(), str(query or "")
    if _pdf_find_jobs is not None:
        _pdf_find_jobs.cancel()
    _sync_pdf_search_state(input_query if card_id is not None else "", [], -1)
    _emit_pdf_search_state(pending=card_id is not None and bool(input_query.strip()))
    if card_id is None or not input_query.strip():
        return
    maximum = maximum_reference_page(_current_pdf_limit_status(card_id))
    if _pdf_find_jobs is None:
        def read(profile, cid, text, cancel):
            return current_card_pdf_search_hits(cid, text.strip(), profile=profile, cancel=cancel)
        def publish(request, hits):
            hits = [hit for hit in hits if hit["page"] <= request["max_page"]]
            index = max(0, min(request["active_index"], len(hits) - 1)) if hits else -1
            _sync_pdf_search_state(request["query"], hits, index)
            _emit_pdf_search_state(jump=index >= 0)
        _pdf_find_jobs = DocumentQuery(mw, read=read, publish=publish,
            current=lambda request: (_pdf_dock is not None and current_pdf_card_id() == request["card_id"]
                and _active_profile() == request["profile"] and _current_pdf_search_query == request["query"]
                and _pdf_annotation_generation == request["generation"]))
    _pdf_find_jobs.submit(_active_profile(), card_id, input_query, active_index=int(active_index),
                          generation=_pdf_annotation_generation, max_page=maximum)


def _open_pdf_search_hit(hit_index: int) -> None:
    card_id = current_pdf_card_id()
    if card_id is None or not _current_pdf_search_hits:
        return
    resolved_index = max(0, min(int(hit_index), len(_current_pdf_search_hits) - 1))
    _sync_pdf_search_state(_current_pdf_search_query, _current_pdf_search_hits, resolved_index)
    _emit_pdf_search_state(jump=True)


def _add_pdf_bookmark(card_id: int, page: int) -> None:
    try:
        add_reader_bookmark(
            _ADDON_DIR,
            _active_profile(),
            int(card_id),
            "pdf",
            {"page": max(1, int(page))},
        )
    except Exception as exc:
        showInfo(t("reader_pdf_bookmark_save_failed", error=exc))
        return
    _push_pdf_bookmarks(int(card_id))
    tooltip(t("reader_pdf_bookmark_saved"))


def _open_pdf_contents(payload: object) -> bool:
    """Only the authenticated current viewer may open a contents picker."""
    if not isinstance(payload, dict) or _pdf_dock is None:
        return False
    try:
        card_id = int(payload.get("cardId", 0))
        total = int(payload.get("totalPages", 0))
        token = int(payload.get("token", -1))
        location = payload.get("location") or {}
        page_number = int(location.get("page", 0))
        ratio = normalize_reader_anchor_scroll_ratio(location.get("scrollRatio"))
    except (TypeError, ValueError, OverflowError, AttributeError):
        return False
    if card_id != current_pdf_card_id() or not 1 <= page_number <= total or token < 0 or ratio is None:
        return False
    try:
        from ..backend.reader_contents import normalize_contents_entries
        from .reader_contents_popup import ReaderContentsPopup
    except ImportError:
        from backend.reader_contents import normalize_contents_entries
        from reader_contents_popup import ReaderContentsPopup
    dock = _pdf_dock
    viewer_page = dock._view.page()
    nonce = viewer_page._bridge_nonce
    profile = _active_profile()

    def is_current():
        return (_pdf_dock is dock and _active_profile() == profile
                and current_pdf_card_id() == card_id and viewer_page._bridge_nonce == nonce
                and _pdf_reader_is_visible())

    def open_entry(entry):
        if is_current():
            viewer_page.runJavaScript("window.incrementoPdfContentsJump && window.incrementoPdfContentsJump("
                                      + json.dumps(entry) + "," + str(token) + ");")

    def save_place(label):
        if not is_current():
            return
        try:
            add_reader_bookmark(_ADDON_DIR, profile, card_id, "pdf",
                                {"page": page_number, "scroll_ratio": ratio}, label=label, replace_label=True)
            _push_pdf_bookmarks(card_id)
            tooltip(t("reader_pdf_bookmark_saved"))
        except Exception as exc:
            showInfo(t("reader_pdf_bookmark_save_failed", error=exc))

    previous = getattr(dock, "_contents_popup", None)
    if previous is not None:
        previous.close()
        previous.deleteLater()
    popup = ReaderContentsPopup(dock, entries=normalize_contents_entries(payload.get("entries"), "pdf", total),
                                bookmarks=_pdf_bookmarks_payload(card_id), current_position=page_number,
                                kind="pdf", is_current=is_current, open_entry=open_entry, save_place=save_place)
    dock._contents_popup = popup
    popup.show_at(dock._view)
    return True


def _delete_pdf_bookmark(card_id: int, bookmark_id: str) -> None:
    try:
        delete_reader_bookmark(
            _ADDON_DIR,
            _active_profile(),
            int(card_id),
            "pdf",
            str(bookmark_id or ""),
        )
    except Exception as exc:
        showInfo(t("reader_pdf_bookmark_delete_failed", error=exc))
        return
    _push_pdf_bookmarks(int(card_id))


def _open_pdf_limit_dialog(card_id: int) -> None:
    settings = get_pdf_daily_limit_settings(_ADDON_DIR, _active_profile(), int(card_id))
    status = _current_pdf_limit_status(
        int(card_id),
        current_page=get_page(_ADDON_DIR, _active_profile(), int(card_id)),
    )
    dlg = _PdfReadingLimitDialog(mw, settings=settings, status=status)
    if not dlg.exec():
        return
    new_settings = dlg.result_settings()
    save_pdf_daily_limit_settings(
        _ADDON_DIR,
        _active_profile(),
        int(card_id),
        enabled=bool(new_settings.get("enabled")),
        daily_page_limit=int(new_settings.get("daily_page_limit", 0) or 0),
        enforcement_mode=str(new_settings.get("enforcement_mode") or "warning"),
    )
    refreshed = _current_pdf_limit_status(
        int(card_id),
        current_page=get_page(_ADDON_DIR, _active_profile(), int(card_id)),
    )
    _push_pdf_limit_status(refreshed)
    if refreshed.get("enabled"):
        tooltip(
            t(
                "reader_pdf_limit_saved",
                count=refreshed["daily_page_limit"],
                mode=t(f"reader_limit_{refreshed['enforcement_mode']}")
                if refreshed.get("enforcement_mode") in {"warning", "soft_lock", "hard_stop"}
                else t("reader_limit_warning"),
            )
        )
    else:
        tooltip(t("reader_pdf_limit_disabled"))


def _start_due_pdf_review(card_id: int, *, current_page: int, due_cards: list[dict]) -> None:
    selected_ids = [int(row["card_id"]) for row in due_cards if int(row.get("card_id", 0) or 0) > 0]
    if not selected_ids:
        tooltip(t("reader_pdf_no_due_cards"))
        return

    try:
        note = mw.col.get_note(mw.col.get_card(int(card_id)).nid)
        filename = str(note["PDF_Filename"])
    except Exception:
        filename = str(_current_pdf_filename or "")
    if not filename:
        showInfo(t("reader_pdf_reopen_failed"))
        return

    zoom = get_zoom(_ADDON_DIR, _active_profile(), int(card_id))
    read_page = get_read_page(_ADDON_DIR, _active_profile(), int(card_id))

    current_deck = {}
    try:
        current_deck = mw.col.decks.current() or {}
    except Exception:
        current_deck = {}
    previous_did = current_deck.get("id")

    def _restore_pdf() -> None:
        try:
            if previous_did:
                mw.col.decks.select(previous_did)
        except Exception:
            pass
        QTimer.singleShot(
            0,
            lambda: show_pdf_in_dock(
                int(card_id),
                filename,
                int(current_page),
                zoom,
                read_page=read_page,
                preserve_history=False,
                offer_due_review_prompt=False,
            ),
        )

    started = start_explicit_review(
        selected_ids,
        deck_name=INCREMENTO_PDF_REVIEW_DECK,
        preserve_order=True,
        empty_message=t("reader_pdf_due_unavailable"),
        on_finished=_restore_pdf,
        diagnostic_source="pdf_due_review",
        diagnostic_content_kind="pdf",
    )
    if not started:
        return


def _start_all_pdf_review(card_id: int, *, current_page: int) -> bool:
    try:
        note = mw.col.get_note(mw.col.get_card(int(card_id)).nid)
        filename = str(note["PDF_Filename"] or "").strip()
    except Exception:
        filename = str(_current_pdf_filename or "").strip()
    if not filename:
        showInfo(t("reader_pdf_reopen_failed"))
        return False

    zoom = get_zoom(_ADDON_DIR, _active_profile(), int(card_id))
    read_page = get_read_page(_ADDON_DIR, _active_profile(), int(card_id))

    try:
        previous_did = (mw.col.decks.current() or {}).get("id")
    except Exception:
        previous_did = None

    def _restore_pdf() -> None:
        try:
            if previous_did:
                mw.col.decks.select(previous_did)
        except Exception:
            pass
        QTimer.singleShot(
            0,
            lambda: show_pdf_in_dock(
                int(card_id),
                filename,
                max(1, int(current_page or 1)),
                zoom,
                read_page=read_page,
                preserve_history=False,
                offer_due_review_prompt=False,
            ),
        )

    try:
        from .media_review_dialog import start_attached_media_review
    except ImportError:
        from media_review_dialog import start_attached_media_review  # type: ignore

    return start_attached_media_review(
        addon_dir=_ADDON_DIR,
        profile=_active_profile(),
        source_card_id=int(card_id),
        media_label="PDF",
        media_kind="pdf",
        deck_name=INCREMENTO_PDF_REVIEW_DECK,
        current_position=max(1, int(current_page or 1)),
        on_finished=_restore_pdf,
        parent=mw,
    )


def _offer_due_review_for_pdf(
    card_id: int,
    *,
    current_page: int | None = None,
    force: bool = False,
) -> None:
    page = max(1, int(current_page or get_page(_ADDON_DIR, _active_profile(), int(card_id)) or 1))
    settings = get_pdf_due_review_prompt_settings(_ADDON_DIR, _active_profile(), int(card_id))
    if not force and not settings.get("enabled", True):
        return

    due_cards = get_due_pdf_source_cards(
        _ADDON_DIR,
        _active_profile(),
        int(card_id),
        page,
    )
    if not due_cards:
        if force:
            tooltip(t("reader_pdf_no_due_to_page"))
        return

    dlg = _PdfDueReviewPromptDialog(
        mw,
        due_cards=due_cards,
        settings=settings,
        current_page=page,
    )
    result = dlg.exec()
    new_enabled = dlg.offer_on_open_enabled()
    if new_enabled != bool(settings.get("enabled", True)):
        save_pdf_due_review_prompt_settings(
            _ADDON_DIR,
            _active_profile(),
            int(card_id),
            enabled=new_enabled,
        )
    if result and dlg.review_requested():
        _start_due_pdf_review(int(card_id), current_page=page, due_cards=due_cards)


# ── pycmd bridge (console.log interceptor) ───────────────────────────────────


def _pdf_extract_html(payload: dict) -> str:
    """Build field HTML from bounded PDF text runs without accepting document HTML."""
    text = payload.get("text", "")
    fallback = external_plain_text_to_anki_html(text)
    runs = payload.get("runs")
    if not isinstance(text, str) or not isinstance(runs, list) or len(runs) > 8192:
        return fallback
    if len(text) > 200_000:
        return fallback
    parts = []
    plain_parts = []
    total_chars = 0
    for run in runs:
        if not isinstance(run, dict) or not isinstance(run.get("text"), str):
            return fallback
        if not isinstance(run.get("bold", False), bool) or not isinstance(
            run.get("italic", False), bool
        ):
            return fallback
        piece = run["text"]
        total_chars += len(piece)
        if total_chars > len(text):
            return fallback
        plain_parts.append(piece)
        rendered = external_plain_text_to_anki_html(piece)
        if run.get("italic"):
            rendered = f"<em>{rendered}</em>"
        if run.get("bold"):
            rendered = f"<strong>{rendered}</strong>"
        parts.append(rendered)
    if "".join(plain_parts) != text:
        return fallback
    return "".join(parts)


def _follow_pdf_passage(snapshot, link):
    try:
        from .reader_navigation import ReaderReturnHistory
    except ImportError:
        from frontend.reader_navigation import ReaderReturnHistory
    if not hasattr(_pdf_dock, '_passage_history'):
        _pdf_dock._passage_history = ReaderReturnHistory()
    source = _live_pdf_location(_current_pdf_card_id)
    if source:
        _pdf_dock._passage_history.push(_active_profile(), source)
    show_pdf_in_dock(snapshot['card_id'], snapshot['filename'], link['target_page'],
        via_link=True, preserve_history=True, offer_due_review_prompt=False,
        scroll_ratio_override=link['target_scroll'], page_y_override=link.get('target_y'),
        jump_passage=link.get('target_passage'))


def _return_pdf_passage():
    history = getattr(_pdf_dock, '_passage_history', None)
    location = history.pop(_active_profile()) if history else None
    if not location:
        return
    from aqt.operations import QueryOp
    profile, dock, generation = _active_profile(), _pdf_dock, _pdf_annotation_generation
    collection = getattr(mw, 'col', None)
    def load(col):
        try:
            from ..backend.pdf_reference import resolve_pdf_reference
        except ImportError:
            from backend.pdf_reference import resolve_pdf_reference
        snapshot = resolve_pdf_reference(_ADDON_DIR, profile, col, location['card_id'])
        if snapshot['filename'] != location['filename']:
            raise ValueError('Return document changed')
        return snapshot
    def ready(snapshot):
        if (profile == _active_profile() and dock is _pdf_dock and generation == _pdf_annotation_generation
                and collection is getattr(mw, 'col', None)):
            show_pdf_in_dock(snapshot['card_id'], snapshot['filename'], location['page'], location['zoom'],
                via_link=True, preserve_history=True, offer_due_review_prompt=False,
                scroll_ratio_override=location['scroll_ratio'])
    QueryOp(parent=mw, op=load, success=ready).failure(
        lambda error: tooltip(t('reader_reference_unavailable')) if profile == _active_profile() else None).run_in_background()


def _handle_pdf_js_message(msg: str) -> None:
    if msg.startswith('incremento_pdf_controls:'):
        if len(msg) > 4096:
            return
        try:
            payload = json.loads(msg.split(':', 1)[1])
        except (TypeError, ValueError):
            return
        if not isinstance(payload, dict):
            return
        cid, collapsed = payload.get('cardId'), payload.get('collapsed')
        if type(cid) is not int or cid <= 0 or cid != current_pdf_card_id():
            return
        if 'toolbar' in payload:
            toolbar = normalize_pdf_toolbar(payload['toolbar'])
            profile = _active_profile()
            if toolbar and profile:
                try:
                    cfg = load_addon_config(mw.addonManager, _ADDON_PKG)
                    cfg['pdf_toolbar_by_profile'][profile] = toolbar
                    save_addon_config(mw.addonManager, _ADDON_PKG, cfg)
                except Exception:
                    tooltip(t('settings_save_failed'))
        elif type(collapsed) is bool:
            save_pdf_controls_collapsed(collapsed)
    elif msg.startswith('incremento_pdf_focus:'):
        if len(msg) > 512:
            return
        try:
            payload = json.loads(msg.split(':', 1)[1])
        except (TypeError, ValueError):
            return
        if not isinstance(payload, dict):
            return
        cid, enabled = payload.get('cardId'), payload.get('enabled')
        if (type(cid) is not int or cid <= 0 or cid != current_pdf_card_id()
                or type(enabled) is not bool):
            return
        focus_mode = getattr(_pdf_dock, '_pdf_focus_mode', None)
        if focus_mode is not None:
            focus_mode.request_enabled(enabled)
    elif msg.startswith('incremento_pdf_page_links:'):
        if len(msg) <= 10_000:
            try:
                _handle_pdf_page_links(json.loads(msg.split(':', 1)[1]))
            except (TypeError, ValueError):
                pass
    elif msg.startswith(("incremento_pdf_link_document:", "incremento_pdf_document_links:")):
        if len(msg) <= 10_000:
            try:
                _open_pdf_document_links(json.loads(msg.split(":", 1)[1]),
                                         create=msg.startswith("incremento_pdf_link_document:"))
            except (TypeError, ValueError):
                pass
    elif msg.startswith("incremento_pdf_contents:"):
        if len(msg) <= 1_000_000:
            try:
                _open_pdf_contents(json.loads(msg.removeprefix("incremento_pdf_contents:")))
            except (TypeError, ValueError):
                pass
    elif msg.startswith(_MSG_PAGE_LABELS):
        if len(msg) <= 1_000_000:
            try:
                _receive_pdf_page_labels(json.loads(msg[len(_MSG_PAGE_LABELS):]))
            except (TypeError, ValueError):
                pass
    elif msg.startswith('incremento_reader_coverage:'):
        try:
            tracker = getattr(_pdf_dock, '_coverage_tracker', None)
            if tracker is not None:
                tracker.receive(json.loads(msg.partition(':')[2]))
        except (ValueError, TypeError):
            pass
    elif msg == 'incremento_pdf_passage_back:':
        _return_pdf_passage()
    elif msg.startswith(_MSG_NAV):
        parts = msg.split(":")
        if len(parts) == 3 or (len(parts) == 4 and parts[3] == "find"):
            try:
                cid = int(parts[1])
                pg = int(parts[2])
                if cid > 0:
                    current_pg = get_page(_ADDON_DIR, _active_profile(), cid)
                    status_before = _current_pdf_limit_status(cid, current_page=current_pg)
                    allowed_max = status_before.get("allowed_max_page")
                    is_blocking = bool(
                        status_before.get("enabled")
                        and status_before.get("enforcement_mode") in {"soft_lock", "hard_stop"}
                        and not status_before.get("override_enabled")
                        and allowed_max is not None
                        and pg > current_pg
                        and pg > int(allowed_max)
                    )
                    if is_blocking:
                        _push_pdf_limit_status(status_before)
                        return
                    _close_pdf_page_links()
                    _track_pdf_location(cid, page=pg, scroll_ratio=0, page_y=None,
                                        find_transient=len(parts) == 4 and pg != current_pg)
                    if len(parts) == 3 and not _pdf_via_link and not _pdf_preserve_history:
                        set_page(_ADDON_DIR, _active_profile(), cid, pg)
                    _timer_mod.record_pdf_page_read(cid, pg)
                    _push_pdf_limit_status(_current_pdf_limit_status(cid, current_page=pg))
            except ValueError:
                pass
    elif msg.startswith(_MSG_ZOOM):
        parts = msg.split(":")
        if len(parts) == 3:
            try:
                live_zoom = float(parts[2])
                if 0 < live_zoom <= 20:
                    _track_pdf_location(int(parts[1]), zoom=live_zoom)
                if int(parts[1]) > 0 and not _pdf_preserve_history:
                    set_zoom(_ADDON_DIR, _active_profile(), int(parts[1]), float(parts[2]))
            except ValueError:
                pass
    elif msg.startswith(_MSG_SCROLL):
        try:
            payload = json.loads(msg[len(_MSG_SCROLL) :])
            cid = int(payload.get("cardId", 0) or 0)
            ratio = normalize_reader_anchor_scroll_ratio(payload.get('scrollRatio'))
            location = _live_pdf_location(cid)
            if 'page' in payload and (type(payload['page']) is not int
                                      or location is None or payload['page'] != location['page']):
                return
            if ratio is None:
                return
            _track_pdf_location(cid, scroll_ratio=ratio, page_y=None)
            if cid > 0 and not _pdf_preserve_history and not _pdf_via_link and not (location or {}).get('find_transient'):
                set_scroll_ratio(_ADDON_DIR, _active_profile(), cid, ratio)
        except Exception:
            pass
    elif msg.startswith(_MSG_LINK_PREVIEW_SIZE):
        try:
            payload = json.loads(msg[len(_MSG_LINK_PREVIEW_SIZE):])
            if not isinstance(payload, dict):
                return
            cid = payload.get('cardId')
            if type(cid) is not int or cid <= 0 or cid != current_pdf_card_id():
                return
            save_pdf_link_preview_size(payload.get('size'), profile=_active_profile())
        except (TypeError, ValueError):
            pass
    elif msg.startswith(_MSG_LINK_PREVIEW_ZOOM):
        try:
            payload = json.loads(msg[len(_MSG_LINK_PREVIEW_ZOOM):])
            cid = payload.get("cardId")
            zoom = payload.get("zoom")
            if (type(cid) is not int or cid <= 0 or cid != current_pdf_card_id()
                    or type(zoom) not in (int, float) or not 1 <= zoom <= 4):
                return
            profile = _active_profile()
            cfg = dict(_config())
            values = dict(cfg.get("pdf_link_preview_zoom_by_profile") or {})
            values[profile] = normalize_pdf_link_preview_zoom(zoom)
            cfg["pdf_link_preview_zoom_by_profile"] = values
            save_addon_config(mw.addonManager, _ADDON_PKG, cfg)
        except (AttributeError, TypeError, ValueError, RuntimeError, OSError):
            pass
    elif msg.startswith(_MSG_APPEARANCE):
        try:
            payload = json.loads(msg[len(_MSG_APPEARANCE) :])
            cid = int(payload.get("cardId", 0) or 0)
            mode = str(payload.get("mode") or "").strip().casefold()
            if cid != current_pdf_card_id() or mode not in {"original", "dark", "night"}:
                return
            set_pdf_appearance_mode(
                _ADDON_DIR,
                _active_profile(),
                cid,
                mode,
            )
        except Exception:
            pass
    elif msg.startswith(_MSG_HL_COLOR):
        try:
            _choose_pdf_highlight_color(json.loads(msg[len(_MSG_HL_COLOR):]))
        except (ValueError, TypeError, RuntimeError):
            pass
    elif msg.startswith(_MSG_HL_ADD):
        try:
            data = json.loads(msg[len(_MSG_HL_ADD) :])
            if int(data['cardId']) != current_pdf_card_id():
                return
            add_highlight(_ADDON_DIR, _active_profile(), int(data["cardId"]), data["highlight"])
            _schedule_pdf_annotation_sync()
            if data.get("openNote") is True:
                _edit_pdf_highlight_note(str(data["highlight"]["id"]))
        except Exception as e:
            print(f"[Incremento] pdf_dock: highlight add failed: {e}")
    elif msg.startswith(_MSG_HL_UPDATE):
        try:
            data = json.loads(msg[len(_MSG_HL_UPDATE) :])
            if int(data["cardId"]) != current_pdf_card_id():
                return
            if update_highlight(
                _ADDON_DIR,
                _active_profile(),
                int(data["cardId"]),
                data["highlight"],
            ):
                _schedule_pdf_annotation_sync()
        except Exception as e:
            print(f"[Incremento] pdf_dock: highlight update failed: {e}")
    elif msg.startswith(_MSG_HL_DEL):
        try:
            data = json.loads(msg[len(_MSG_HL_DEL) :])
            card_id = int(data["cardId"])
            if card_id != current_pdf_card_id():
                return
            highlight_id = str(data["id"] or "")
            remove_highlight(_ADDON_DIR, _active_profile(), card_id, highlight_id)
            delete_pdf_card_source_for_highlight(
                _ADDON_DIR,
                _active_profile(),
                card_id,
                highlight_id,
            )
            _schedule_pdf_annotation_sync()
        except Exception as e:
            print(f"[Incremento] pdf_dock: highlight delete failed: {e}")
    elif msg == _MSG_ANNOTATIONS:
        _show_pdf_annotation_sync_dialog()
    elif msg.startswith(_MSG_MARK_READ):
        payload_raw = msg[len(_MSG_MARK_READ) :]
        try:
            if payload_raw.lstrip().startswith("{"):
                payload = json.loads(payload_raw)
                cid = int(payload.get("cardId", 0) or 0)
                read_page = int(payload.get("readPage", 0) or 0)
                read_anchor = payload.get("anchor")
            else:
                parts = msg.split(":")
                if len(parts) != 3:
                    raise ValueError
                cid = int(parts[1])
                read_page = int(parts[2])
                read_anchor = None
            if cid > 0:
                status = _current_pdf_limit_status(cid, current_page=max(1, read_page or 1))
                allowed_max = status.get("allowed_max_page")
                is_blocking = bool(
                    status.get("enabled")
                    and status.get("enforcement_mode") in {"soft_lock", "hard_stop"}
                    and not status.get("override_enabled")
                    and allowed_max is not None
                    and read_page > int(allowed_max)
                )
                if is_blocking:
                    _push_pdf_limit_status(status)
                    return
                if not _pdf_preserve_history or _pdf_via_link:
                    set_read_page(
                        _ADDON_DIR,
                        _active_profile(),
                        cid,
                        read_page,
                        read_anchor if isinstance(read_anchor, dict) else None,
                    )
                    _refresh_reference_pdf_state(cid, 'reading')
                    tracker = getattr(_pdf_dock, '_coverage_tracker', None)
                    if tracker is not None:
                        tracker.refresh()
                _push_pdf_limit_status(status)
        except ValueError:
            pass
    elif msg.startswith(_MSG_CMD1):
        text = msg[len(_MSG_CMD1) :]
        if text:
            QTimer.singleShot(0, lambda t=text: _on_pdf_selection(0, t))
    elif msg == _MSG_OPEN_ADD_CARD:
        if _cb_open_add_card_dock:
            _cb_open_add_card_dock()
    elif msg.startswith(_MSG_FILL_FIELD):
        try:
            data = json.loads(msg[len(_MSG_FILL_FIELD) :])
            if _cb_fill_dock_field:
                _cb_fill_dock_field(
                    int(data["idx"]),
                    _pdf_extract_html(data),
                    mark_topic=True,
                )
        except Exception:
            pass
    elif msg.startswith(_MSG_SELECTION_STATE):
        try:
            data = json.loads(msg[len(_MSG_SELECTION_STATE) :])
            from . import add_card_dock as _add_card_dock_mod

            _add_card_dock_mod.update_selection_state(
                "pdf",
                has_text=bool(data.get("hasText")),
            )
        except Exception:
            pass
    elif msg.startswith(_MSG_OPEN_LINK):
        try:
            data = json.loads(msg[len(_MSG_OPEN_LINK) :])
            card_id = int(data.get("cardId", 0) or 0)
            if card_id <= 0 or card_id != int(_current_pdf_card_id or 0):
                return
            if not open_external_reader_link(data.get("url")):
                tooltip(t("reader_pdf_link_blocked"))
        except Exception:
            pass
    elif msg.startswith(_MSG_LIMIT_SETTINGS):
        try:
            cid = int(msg[len(_MSG_LIMIT_SETTINGS) :])
            if cid > 0:
                _open_pdf_limit_dialog(cid)
        except Exception as e:
            showInfo(t("reader_pdf_limit_edit_failed", error=e))
    elif msg.startswith(_MSG_LIMIT_OVERRIDE):
        try:
            cid = int(msg[len(_MSG_LIMIT_OVERRIDE) :])
            if cid > 0:
                status = set_pdf_daily_limit_override(
                    _ADDON_DIR,
                    _active_profile(),
                    cid,
                    enabled=True,
                    current_page=get_page(_ADDON_DIR, _active_profile(), cid),
                )
                _push_pdf_limit_status(status)
                tooltip(t("reader_pdf_limit_overridden"))
        except Exception as e:
            showInfo(t("reader_pdf_limit_override_failed", error=e))
    elif msg.startswith(_MSG_DUE_REVIEW):
        try:
            parts = msg.split(":")
            if len(parts) == 3:
                cid = int(parts[1])
                if cid > 0:
                    _offer_due_review_for_pdf(
                        cid,
                        current_page=int(parts[2]),
                        force=True,
                    )
        except Exception as e:
            showInfo(t("reader_pdf_due_review_failed", error=e))
    elif msg.startswith(_MSG_REVIEW_ALL):
        try:
            parts = msg.split(":")
            if len(parts) == 3:
                cid = int(parts[1])
                if cid > 0:
                    _start_all_pdf_review(
                        cid,
                        current_page=int(parts[2]),
                    )
        except Exception as e:
            showInfo(t("reader_pdf_attached_review_failed", error=e))
    elif msg.startswith(_MSG_HL_NOTE):
        try:
            payload = json.loads(msg[len(_MSG_HL_NOTE) :])
            _edit_pdf_highlight_note(str(payload.get("id") or ""))
        except Exception as e:
            showInfo(t("reader_pdf_highlight_note_edit_failed", error=e))
    elif msg.startswith(_MSG_HL_CARD):
        try:
            payload = json.loads(msg[len(_MSG_HL_CARD) :])
            _open_or_create_pdf_highlight_card(str(payload.get("id") or ""))
        except Exception as e:
            showInfo(t("reader_pdf_highlight_workflow_failed", error=e))
    elif msg == _MSG_HL_BULK_CARDS:
        try:
            _open_pdf_highlight_bulk_create_dialog()
        except Exception as e:
            showInfo(t("reader_pdf_bulk_workflow_failed", error=e))
    elif msg.startswith(_MSG_BOOKMARK_ADD):
        try:
            payload = json.loads(msg[len(_MSG_BOOKMARK_ADD) :])
            cid = int(payload.get("cardId", 0) or 0)
            page = int(payload.get("page", 1) or 1)
            if cid > 0:
                _add_pdf_bookmark(cid, page)
        except Exception as e:
            showInfo(t("reader_pdf_bookmark_save_failed", error=e))
    elif msg.startswith(_MSG_BOOKMARK_DELETE):
        try:
            payload = json.loads(msg[len(_MSG_BOOKMARK_DELETE) :])
            cid = int(payload.get("cardId", 0) or 0)
            if cid > 0:
                _delete_pdf_bookmark(cid, str(payload.get("id") or ""))
        except Exception as e:
            showInfo(t("reader_pdf_bookmark_delete_failed", error=e))
    elif msg.startswith(_MSG_BOOKMARK_LIST):
        try:
            cid = int(msg[len(_MSG_BOOKMARK_LIST) :])
            if cid > 0:
                _push_pdf_bookmarks(cid)
        except Exception:
            pass
    elif msg.startswith(_MSG_FIND):
        try:
            payload = json.loads(msg[len(_MSG_FIND) :])
            query = str(payload.get("query") or "")[:200]
            _update_pdf_search(query)
        except Exception:
            pass
    elif msg.startswith(_MSG_FIND_NAV):
        try:
            payload = json.loads(msg[len(_MSG_FIND_NAV) :])
            direction = int(payload.get("direction", 0) or 0)
            if not _current_pdf_search_hits:
                return
            if direction == 0:
                target_index = int(payload.get("index", _current_pdf_search_hit_index) or 0)
            else:
                base_index = _current_pdf_search_hit_index if _current_pdf_search_hit_index >= 0 else 0
                target_index = base_index + (1 if direction > 0 else -1)
            target_index = max(0, min(target_index, len(_current_pdf_search_hits) - 1))
            _open_pdf_search_hit(target_index)
        except Exception:
            pass
    elif msg == _MSG_OPEN_FIND_DIALOG:
        try:
            open_current_document_search_results()
        except Exception:
            pass
    elif msg.startswith(_MSG_REPAIR_MISSING):
        target = msg[len(_MSG_REPAIR_MISSING):]
        if not target or target == str(current_pdf_card_id()):
            _repair_missing_pdf()
    elif msg.startswith(_MSG_REGENERATE_COVER):
        _regenerate_pdf_cover()
    elif msg.startswith(_MSG_SNAPSHOT):
        QTimer.singleShot(0, lambda m=msg: _handle_pdf_snapshot(m))
    elif msg.startswith(_MSG_FINISHED):
        try:
            card_id = int(msg[len(_MSG_FINISHED) :])
            if card_id > 0 and card_id == current_pdf_card_id():
                profile = _active_profile()
                if reading_plan_action(_config(), profile, card_id, col=mw.col) is not None:
                    apply_reading_plan_action(mw.addonManager, _ADDON_PKG, profile, card_id, complete=True, col=mw.col)
                    refresh_pdf_reading_queue()
                    return
                mw.col.sched.suspend_cards([card_id])
                mw.col.reset()
                tooltip(t("reader_pdf_card_suspended"))
                if _pdf_dock:
                    _pdf_dock.hide()
        except Exception as e:
            showInfo(t("reader_pdf_suspend_failed", error=e))
    elif msg.startswith(_MSG_OPEN_CARD):
        try:
            note_id = int(msg[len(_MSG_OPEN_CARD) :])
            QTimer.singleShot(0, lambda nid=note_id: show_pdf_page_card_preview(nid))
        except Exception:
            pass
    elif msg.startswith(_MSG_OPEN_ALL_CARDS):
        try:
            card_id = int(msg[len(_MSG_OPEN_ALL_CARDS) :])
            if card_id > 0:
                QTimer.singleShot(0, lambda cid=card_id: _open_all_pdf_cards_in_browser(cid))
        except Exception:
            pass
    elif msg.startswith(_MSG_OPEN_PAGE_CARDS):
        try:
            payload = json.loads(msg[len(_MSG_OPEN_PAGE_CARDS) :])
            note_ids = payload if isinstance(payload, list) else []
            QTimer.singleShot(
                0,
                lambda ids=note_ids: _browse_note_ids_in_browser(
                    ids,
                    empty_message=t("reader_pdf_no_page_cards"),
                ),
            )
        except Exception:
            pass
    elif msg.startswith("incremento_get_page_cards:"):
        try:
            parts = msg.split(":")
            if len(parts) == 3:
                cid = int(parts[1])
                page = int(parts[2])
                if cid > 0:
                    cards, counts = _reconcile_pdf_page_sources(cid, page)
                else:
                    cards = []
                    counts = {}
                data = {"page": page, "cards": cards, "pageCounts": counts}
                js = (
                    "window.incrementoReceivePageCards && "
                    f"window.incrementoReceivePageCards({json.dumps(data)})"
                )
                QTimer.singleShot(
                    0,
                    lambda j=js: (
                        _pdf_dock._view.page().runJavaScript(j)
                        if _pdf_dock
                        else None
                    ),
                )
        except Exception:
            pass


def _pdf_request_url_is_allowed(
    viewer_root: str | Path,
    pdf_path: str | Path | None,
    url: QUrl,
) -> bool:
    try:
        scheme = str(url.scheme() or "").casefold()
        if scheme == "file":
            candidate = Path(url.toLocalFile()).resolve()
            active_pdf = Path(pdf_path).resolve() if pdf_path else None
            return _path_is_within_root(viewer_root, candidate) or (
                active_pdf is not None and candidate == active_pdf
            )
        return scheme in {"about", "blob", "data"}
    except (OSError, RuntimeError, TypeError, ValueError):
        return False


def _pdf_main_frame_url_is_allowed(viewer_path: str | Path, url: QUrl) -> bool:
    """Keep top-level navigation on the shipped viewer document only."""
    try:
        scheme = str(url.scheme() or "").casefold()
        if scheme == "about":
            return True
        if scheme != "file":
            return False
        return Path(url.toLocalFile()).resolve() == Path(viewer_path).resolve()
    except (OSError, RuntimeError, TypeError, ValueError):
        return False


def _dispatch_pdf_bridge_message(page, message: str) -> None:
    expected_prefix = (
        f"{_PYCMD_BRIDGE}{page._bridge_nonce}:"
        if page._bridge_nonce
        else ""
    )
    try:
        active_card_id = int(_current_pdf_card_id or 0)
    except (TypeError, ValueError):
        active_card_id = 0
    if (
        not expected_prefix
        or len(message) > _MAX_PDF_BRIDGE_MESSAGE_CHARS
        or not message.startswith(expected_prefix)
        or page._bridge_card_id != active_card_id
    ):
        return
    command = message[len(expected_prefix):]
    if command.startswith((_MSG_READ_NEXT, _MSG_PLAN_COMPLETION, _MSG_FINISHED)):
        dock = _pdf_dock

        def current():
            return (dock is not None and _pdf_dock is dock and current_pdf_card_id() == active_card_id
                    and _pdf_reader_is_visible() and dock._view.page() is page
                    and page._bridge_nonce and expected_prefix == f"{_PYCMD_BRIDGE}{page._bridge_nonce}:")

        if active_card_id <= 0 or not current():
            return
        if command == f"{_MSG_READ_NEXT}{active_card_id}" and _cb_reading_queue_next:
            _cb_reading_queue_next(active_card_id, is_current=current)
        if command.startswith((_MSG_PLAN_COMPLETION, _MSG_FINISHED)):
            profile = _active_profile()
            if profile != getattr(page, "_bridge_profile", None):
                return
            prefix = f"{_MSG_PLAN_COMPLETION}{active_card_id}:"
            if command in (prefix + "0", prefix + "1"):
                apply_reading_plan_action(mw.addonManager, _ADDON_PKG, profile, active_card_id,
                                          complete=command.endswith("1"), col=mw.col)
                refresh_pdf_reading_queue()
            elif command == f"{_MSG_FINISHED}{active_card_id}":
                _handle_pdf_js_message(command)
        return
    ranges = getattr(page, '_range_bridge', None)
    if ranges is not None and ranges.handle(command):
        return
    _handle_pdf_js_message(command)


class _PdfRequestInterceptor(QWebEngineUrlRequestInterceptor):
    """Allow only shipped viewer assets and the one PDF currently being read."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._viewer_root = Path(_ADDON_DIR, "web").resolve()
        self._pdf_path: Path | None = None

    def set_pdf_path(self, path: str | Path | None) -> None:
        try:
            self._pdf_path = Path(path).resolve() if path else None
        except (OSError, RuntimeError, ValueError):
            self._pdf_path = None

    def url_is_allowed(self, url: QUrl) -> bool:
        return _pdf_request_url_is_allowed(self._viewer_root, self._pdf_path, url)

    def main_frame_url_is_allowed(self, url: QUrl) -> bool:
        return _pdf_main_frame_url_is_allowed(_DOCK_HTML_PATH, url)

    def interceptRequest(self, info) -> None:
        if not self.url_is_allowed(info.requestUrl()):
            info.block(True)


class _PdfDockPage(QWebEnginePage):
    """Authenticated command boundary for the local PDF viewer application."""

    def __init__(self, profile, parent, interceptor: _PdfRequestInterceptor):
        super().__init__(profile, parent)
        self._interceptor = interceptor
        self._bridge_nonce = ""
        self._bridge_card_id = 0

    def prepare_document_load(self, pdf_path: str | Path | None, card_id: int) -> None:
        self._interceptor.set_pdf_path(pdf_path)
        self._bridge_nonce = secrets.token_urlsafe(24)
        self._bridge_profile = _active_profile()
        try:
            self._bridge_card_id = max(0, int(card_id))
        except (TypeError, ValueError):
            self._bridge_card_id = 0
        if not hasattr(self, '_range_bridge'):
            try:
                from .pdf_range_bridge import PdfRangeBridge
            except ImportError:
                from pdf_range_bridge import PdfRangeBridge
            self._range_bridge = PdfRangeBridge(
                _submit_pdf_file_work,
                lambda value: self.runJavaScript('window.incrementoReceivePdfRange?.(' + json.dumps(value) + ');'),
                lambda profile, cid: _active_profile() == profile
                    and current_pdf_card_id() == cid == self._bridge_card_id)
        self.byte_range_descriptor = self._range_bridge.open(_ADDON_DIR, _active_profile(),
            self._bridge_card_id, pdf_path if self._bridge_card_id > 0 else None)

    def bridge_nonce(self) -> str:
        return self._bridge_nonce

    def acceptNavigationRequest(self, url, navigation_type, is_main_frame):
        if is_main_frame and not self._interceptor.main_frame_url_is_allowed(url):
            return False
        return super().acceptNavigationRequest(url, navigation_type, is_main_frame)

    def javaScriptConsoleMessage(self, level, message, line, source):
        del level, line, source
        _dispatch_pdf_bridge_message(self, message)


def _focused_pdf_extraction_view():
    """Extraction belongs to a focused reader, never to an editor or modal."""
    if QApplication.activeModalWidget() is not None or QApplication.activePopupWidget() is not None:
        return None
    try:
        from .pdf_reference_workspace import focused_reference
    except ImportError:
        from pdf_reference_workspace import focused_reference
    reference = focused_reference()
    if reference is not None:
        return reference.view
    focus = QApplication.focusWidget()
    if focus is None or _pdf_dock is None or not _pdf_reader_is_visible():
        return None
    view = _pdf_dock._view
    return view if focus is view or view.isAncestorOf(focus) else None


def bind_pdf_view_shortcuts(view, page) -> None:
    try:
        from .scoped_shortcuts import bind_reader_extraction, bind_scoped_shortcut, use_native_reader_shortcuts
    except ImportError:
        from scoped_shortcuts import bind_reader_extraction, bind_scoped_shortcut, use_native_reader_shortcuts

    use_native_reader_shortcuts(page)
    js = page.runJavaScript
    bind_reader_extraction(view, lambda idx: js(f"window.incrementoHandleExtractShortcut?.({idx});"))
    bind_scoped_shortcut(view, "reader_highlight_selection", lambda: js("window.incrementoHighlightPdfSelection?.();"))
    bind_scoped_shortcut(view, "search_current_document", lambda: js("window.incrementoPdfOpenFind?.();"))


# ── Snapshot handler ──────────────────────────────────────────────────────────


try:
    from .snapshot_math_dialog import add_snapshot_math_action
except ImportError:
    from snapshot_math_dialog import add_snapshot_math_action


def _pdf_snapshot_add_card_fields() -> tuple[str, list[str]]:
    note_type_name = ""
    field_names: list[str] = []
    try:
        dock = _cb_get_add_card_dock() if _cb_get_add_card_dock else None
        if dock:
            note = dock.widget().editor.note
            if note:
                note_type = note.note_type() or {}
                note_type_name = str(note_type.get("name") or "").strip()
                field_names = [
                    str(field.get("name") or "").strip()
                    for field in list(note_type.get("flds") or [])
                    if str(field.get("name") or "").strip()
                ]
    except Exception:
        pass
    if not field_names:
        field_names = [t("reader_field_number", number=i + 1) for i in range(4)]
    return note_type_name, field_names


def _show_pdf_snapshot_field_picker(
    field_names: list[str],
    preview_pixmap,
) -> tuple[int, bool]:
    picker = QDialog(mw)
    picker.setProperty("incrementoButtonHints", True)
    picker.setWindowTitle(t("reader_insert_snapshot_title"))
    picker.setFixedWidth(340)
    layout = QVBoxLayout(picker)
    layout.setContentsMargins(16, 16, 16, 16)
    layout.setSpacing(0)

    preview_lbl = QLabel()
    scaled = preview_pixmap.scaled(300, 180, Qt.AspectRatioMode.KeepAspectRatio,
                                  Qt.TransformationMode.SmoothTransformation)
    preview_lbl.setPixmap(scaled)
    preview_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(preview_lbl)

    card_id, filename, dock = _current_pdf_card_id, _current_pdf_filename, _pdf_dock
    add_snapshot_math_action(picker, layout, preview_pixmap, is_current=lambda: (
        _current_pdf_card_id == card_id and _current_pdf_filename == filename and _pdf_dock is dock
    ))

    layout.addSpacing(14)
    layout.addWidget(QLabel(t("reader_insert_image_into")))
    layout.addSpacing(8)

    chosen_idx = [-1]

    def _make_handler(idx):
        def _handler():
            chosen_idx[0] = idx
            picker.accept()

        return _handler

    for i, name in enumerate(field_names):
        btn = QPushButton(name)
        btn.setStyleSheet("text-align: left; padding: 7px 12px;")
        btn.clicked.connect(_make_handler(i))
        layout.addWidget(btn)
        layout.addSpacing(4)

    remember_cb = QCheckBox(t("reader_always_use_snapshot_field"))
    remember_cb.setAccessibleName(t("reader_always_use_snapshot_field"))
    layout.addSpacing(4)
    layout.addWidget(remember_cb)

    layout.addSpacing(8)
    cancel_btn = QPushButton(t("reader_cancel"))
    cancel_btn.clicked.connect(picker.reject)
    layout.addWidget(cancel_btn)

    if not picker.exec() or chosen_idx[0] < 0:
        return -1, False
    return chosen_idx[0], bool(remember_cb.isChecked())


def _select_pdf_snapshot_field(
    note_type_name: str,
    field_names: list[str],
    preview_pixmap,
) -> int:
    remembered_idx = resolve_pdf_snapshot_field_index(note_type_name, field_names)
    if remembered_idx >= 0:
        return remembered_idx
    chosen_idx, remember = _show_pdf_snapshot_field_picker(field_names, preview_pixmap)
    if remember and 0 <= chosen_idx < len(field_names):
        _remember_pdf_snapshot_field(note_type_name, field_names[chosen_idx])
    return chosen_idx


def _handle_pdf_snapshot(msg: str, *, citation_html=None, source_card_id=None, is_current=lambda: True) -> None:
    """Save snapshot image to media and fill a chosen field in the Add Card dock."""
    import base64 as _b64
    import tempfile as _tmp
    from PyQt6.QtGui import QImage

    try:
        if not is_current():
            return
        data = json.loads(msg[len("incremento_pdf_snapshot:") :])
        img_b64 = str(data["image"] or "")
        if "," in img_b64:
            img_b64 = img_b64.split(",", 1)[1]
        if not img_b64 or len(img_b64) > ((_MAX_PDF_SNAPSHOT_BYTES * 4) // 3) + 8:
            raise ValueError(t("reader_pdf_snapshot_too_large"))
        img_bytes = _b64.b64decode(img_b64, validate=True)
        if not img_bytes or len(img_bytes) > _MAX_PDF_SNAPSHOT_BYTES:
            raise ValueError(t("reader_pdf_snapshot_empty_or_large"))

        with _tmp.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(img_bytes)
            tmp_path = f.name
        try:
            media_filename = mw.col.media.add_file(tmp_path)
        finally:
            os.unlink(tmp_path)

        # Open Add Card dock and read its current field names
        if _cb_open_add_card_dock:
            _cb_open_add_card_dock()
        note_type_name, field_names = _pdf_snapshot_add_card_fields()

        # Build pixmap preview
        pixmap = QPixmap.fromImage(QImage.fromData(img_bytes))
        chosen_idx = _select_pdf_snapshot_field(
            note_type_name,
            field_names,
            pixmap,
        )
        if chosen_idx < 0 or not is_current():
            return

        if source_card_id is not None:
            _add_card_dock_module().fill_dock_field(chosen_idx,
                f'<img src="{escape(media_filename, quote=True)}">',
                citation_html=citation_html, source_link_kind='pdf', source_card_id=source_card_id)
        elif _cb_fill_dock_field:
            _cb_fill_dock_field(
                chosen_idx,
                f'<img src="{escape(media_filename, quote=True)}">',
            )
    except Exception as e:
        showInfo(t("reader_pdf_snapshot_failed", error=e))


# ── Dock construction ─────────────────────────────────────────────────────────


def _build_pdf_dock():
    global _pdf_dock

    dock = QDockWidget(t("reader_pdf_viewer_title"), mw)
    dock.setObjectName("incremento_pdf_dock")
    dock.setMinimumWidth(550)

    profile = QWebEngineProfile(dock)
    interceptor = _PdfRequestInterceptor(profile)
    profile.setUrlRequestInterceptor(interceptor)
    page = _PdfDockPage(profile, dock, interceptor)
    # Allow file:// page to load other file:// resources (worker, PDF)
    s = page.settings()
    s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
    s.setAttribute(
        QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False
    )
    for attribute_name in (
        "DnsPrefetchEnabled",
        "JavascriptCanAccessClipboard",
        "JavascriptCanOpenWindows",
        "LocalStorageEnabled",
        "PluginsEnabled",
        "ScreenCaptureEnabled",
    ):
        attribute = getattr(QWebEngineSettings.WebAttribute, attribute_name, None)
        if attribute is not None:
            s.setAttribute(attribute, False)

    view = QWebEngineView(dock)
    view.setPage(page)
    view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    qconnect(
        view.customContextMenuRequested,
        lambda position, current_view=view: _show_pdf_reader_context_menu(
            current_view,
            position,
        ),
    )

    def _on_visibility_changed(visible: bool = False) -> None:
        global _pdf_find_jobs
        if visible or not dock.isHidden():
            # Qt emits False for an inactive tab; the document is still open.
            return
        if _pdf_find_jobs is not None and not _pdf_reader_is_visible():
            _pdf_find_jobs.close()
            _pdf_find_jobs = None
        _stop_current_pdf_view()

    try:
        from .pdf_focus_mode import PdfFocusMode
    except ImportError:
        from pdf_focus_mode import PdfFocusMode
    dock._pdf_focus_mode = PdfFocusMode(
        mw, dock, view, enabled=configured_pdf_focus_mode(), save_preference=save_pdf_focus_mode,
        state_changed=_push_pdf_focus_state, on_close=_on_visibility_changed,
    )
    dock._pdf_profile = profile
    dock._pdf_request_interceptor = interceptor
    dock._view = view
    dock._capture_pdf_scroll = capture_current_pdf_scroll

    bind_pdf_view_shortcuts(view, page)

    mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
    dock.visibilityChanged.connect(_on_visibility_changed)

    # Inject the nonce-bound bridge after every local viewer load.
    def _on_load_finished(ok):
        if ok:
            _refresh_pdf_bridge(view.page())
            if view.url().toString() == _DOCK_HTML:
                apply_pdf_button_hints(view=view)
                try:
                    from ..backend.webpage_math import annotation_math_script
                except ImportError:
                    from backend.webpage_math import annotation_math_script
                view.page().runJavaScript(annotation_math_script())
            view.page().runJavaScript(
                # Cache the most recent text selection for the extract dialog.
                "document.addEventListener('selectionchange', function() {"
                "  var s = window.getSelection();"
                "  var text = s ? s.toString().trim() : '';"
                "  if (text) {"
                "    window._lastPdfSelection = text;"
                "    window.pycmd('incremento_selection_state:' + JSON.stringify({source: 'pdf', hasText: true}));"
                "  }"
                "});"
            )

    view.loadFinished.connect(_on_load_finished)

    _pdf_dock = dock
    return dock


def _on_pdf_selection(idx: int, text: str) -> None:
    text = (text or "").strip()
    if text:
        safe_html = external_plain_text_to_anki_html(text)
        if _cb_open_add_card_dock:
            _cb_open_add_card_dock()
        if _cb_fill_dock_field:
            QTimer.singleShot(
                150,
                lambda: _cb_fill_dock_field(idx, safe_html, mark_topic=True),
            )


def _pdf_action_view():
    view = _focused_pdf_extraction_view()
    if view is not None:
        return view
    if _pdf_dock is not None and _pdf_reader_is_visible():
        return _pdf_dock._view
    return None


def trigger_viewer_action(action: str) -> bool:
    """Reader shortcuts belong to the focused pane, with the main reader as fallback."""
    view = _pdf_action_view()
    if view is None:
        return False

    js_by_action = {
        "prev_page": "window.incrementoPdfNav && window.incrementoPdfNav(-1);",
        "next_page": "window.incrementoPdfNav && window.incrementoPdfNav(1);",
        "zoom_out": "window.incrementoPdfZoom && window.incrementoPdfZoom(-1);",
        "zoom_in": "window.incrementoPdfZoom && window.incrementoPdfZoom(1);",
        "mark_read": "window.incrementoPdfMarkRead && window.incrementoPdfMarkRead();",
        "open_find": "window.incrementoPdfOpenFind && window.incrementoPdfOpenFind();",
        "contents": "window.incrementoPdfOpenContents && window.incrementoPdfOpenContents();",
    }
    js = js_by_action.get(action)
    if not js:
        return False
    try:
        view.page().runJavaScript(js)
        return True
    except Exception:
        return False


def open_current_document_find() -> bool:
    return trigger_viewer_action("open_find")


def open_current_document_search_results() -> bool:
    if _cb_open_current_document_search_results is None:
        return False
    try:
        return bool(_cb_open_current_document_search_results())
    except Exception:
        return False


def open_current_pdf_search_hit(hit: dict, index: int, query: str, *, hits: list[dict]) -> bool:
    if current_pdf_card_id() is None:
        return False
    if not 0 <= index < len(hits) or hits[index] != hit:
        return False
    if _pdf_find_jobs is not None:
        _pdf_find_jobs.cancel()
    _sync_pdf_search_state(query, hits, index)
    _emit_pdf_search_state(jump=True, replace_query=True)
    return True


def open_current_document_contents() -> bool:
    return trigger_viewer_action("contents")


# ── Show PDF in dock ──────────────────────────────────────────────────────────


def show_pdf_in_dock(
    card_id,
    filename,
    page,
    zoom=1.0,
    via_link=False,
    read_page=0,
    search_query="",
    jump_excerpt="",
    jump_highlight_id="",
    search_hits: list[dict] | None = None,
    active_search_hit_index: int = -1,
    preserve_history=False,
    offer_due_review_prompt=True,
    scroll_ratio_override: float | None = None,
    _annotation_result: dict | None = None,
    page_y_override: float | None = None,
    jump_passage: dict | None = None,
    _resume_captured: bool = False,
) -> None:
    global _pdf_dock, _current_pdf_card_id, _current_pdf_filename, _pdf_via_link, _pdf_preserve_history
    global _pdf_showing_missing_screen
    global _pdf_annotation_generation
    global _current_pdf_page_labels
    if not via_link and _pdf_dock is not None and hasattr(_pdf_dock, '_passage_history'):
        _pdf_dock._passage_history.clear()
    if _annotation_result is None:
        _pdf_annotation_generation += 1
        if _pdf_dock is not None:
            try:
                popup = getattr(_pdf_dock, "_contents_popup", None)
                if popup is not None:
                    popup.close()
                dialog = getattr(_pdf_dock, '_annotation_dialog', None)
                if dialog:
                    dialog.reject()
            except RuntimeError:
                pass
    try:
        normalized_card_id = int(card_id)
    except Exception:
        normalized_card_id = 0
    resolved_filename = str(filename or "").strip()
    note = None
    if normalized_card_id > 0:
        try:
            card = mw.col.get_card(normalized_card_id) if getattr(mw, "col", None) else None
            note = mw.col.get_note(card.nid) if card is not None else None
            note_filename = str(note["PDF_Filename"] or "").strip() if note is not None else ""
        except Exception:
            note_filename = ""
        if note_filename:
            resolved_filename = note_filename

    if normalized_card_id > 0 and resolved_filename and not os.path.exists(_pdf_storage_path(resolved_filename)):
        try:
            repaired_filename = repair_pdf_card_filename(
                _ADDON_DIR,
                _active_profile(),
                mw.col,
                normalized_card_id,
                missing_filename=resolved_filename,
            )
        except Exception:
            repaired_filename = ""
        if repaired_filename:
            resolved_filename = repaired_filename

    if _annotation_result is None and not _resume_captured:
        dock, profile, generation = _pdf_dock, _active_profile(), _pdf_annotation_generation
        previous = getattr(dock, '_reader_location', None)
        if (previous and previous['profile'] == profile and previous['card_id'] == normalized_card_id
                and previous['filename'] == resolved_filename):
            pending = getattr(dock, '_pending_pdf_scroll_captures', {}).get(id(previous))
            still_open = _live_pdf_location(normalized_card_id) is previous
            if still_open or pending is not None:
                def reopen_after_capture(location):
                    if (dock is _pdf_dock and profile == _active_profile()
                            and generation == _pdf_annotation_generation and location is previous):
                        show_pdf_in_dock(
                            card_id, resolved_filename, page, zoom, via_link, read_page, search_query,
                            jump_excerpt, jump_highlight_id, search_hits, active_search_hit_index,
                            preserve_history, offer_due_review_prompt, scroll_ratio_override,
                            page_y_override=page_y_override, jump_passage=jump_passage, _resume_captured=True,
                        )
                if still_open:
                    capture_current_pdf_scroll(reopen_after_capture)
                else:
                    pending.append(reopen_after_capture)
                return
        capture_current_pdf_scroll()
    _current_pdf_card_id = normalized_card_id if normalized_card_id > 0 else 0
    _current_pdf_filename = resolved_filename
    _current_pdf_page_labels = ()
    _pdf_via_link = via_link
    _pdf_preserve_history = bool(preserve_history)
    if _pdf_dock is None:
        _build_pdf_dock()
    else:
        try:
            _pdf_dock.widget()
        except RuntimeError:
            _pdf_dock = None
            _build_pdf_dock()

    secured_pdf_path = _pdf_storage_path(resolved_filename)
    if _annotation_result is None and normalized_card_id > 0 and os.path.exists(secured_pdf_path):
        profile, generation, dock = _active_profile(), _pdf_annotation_generation, _pdf_dock
        key = (_ADDON_DIR, profile, normalized_card_id, resolved_filename)
        _annotation_queue.cancel_except(key)
        initial_result = _initial_pdf_annotation_result(
            profile, normalized_card_id, secured_pdf_path)
        show_pdf_in_dock(
            card_id, resolved_filename, page, zoom, via_link, read_page,
            search_query, jump_excerpt, jump_highlight_id, search_hits,
            active_search_hit_index, preserve_history, offer_due_review_prompt,
            scroll_ratio_override, _annotation_result=initial_result, page_y_override=page_y_override, jump_passage=jump_passage,
        )
        def prepared(result, error):
            if not _pdf_annotation_context_matches(profile, normalized_card_id, resolved_filename, dock, generation):
                return
            if error:
                tooltip(sync_error_text(error))
                return
            if initial_result.get('native_highlights_visible') and result.get('reader_matches_managed'):
                # The new copy looks identical. Keep the existing byte source,
                # decoded pages and selection until the managed PDF changes.
                return
            if (result.get('reader_path') != initial_result.get('reader_path')
                    or result.get('reader_changed') or result.get('appearance_changed')
                    or bool(result.get('native_highlights_visible')) != bool(initial_result.get('native_highlights_visible'))):
                _reload_current_pdf_annotations(result)
            elif result.get('changed') or result.get('imported') or result.get('conflicts'):
                _push_pdf_highlights(normalized_card_id)
                _refresh_reference_pdf_state(normalized_card_id, 'highlights')
        _annotation_queue.request(
            *key,
            callback=prepared,
            callback_key=('reader-open', generation),
            automatic=True,
            dirty=False,
        )
        return
    if _annotation_result:
        secured_pdf_path = _annotation_result['reader_path']
    try:
        _pdf_dock._view.setEnabled(True)
        _pdf_dock.setWindowTitle(t('reader_pdf_viewer_title'))
    except AttributeError:
        pass
    try:
        secured_page = _pdf_dock._view.page()
        prepare_document_load = getattr(secured_page, "prepare_document_load", None)
        if callable(prepare_document_load):
            prepare_document_load(
                secured_pdf_path if os.path.exists(secured_pdf_path) else None,
                _current_pdf_card_id,
            )
    except Exception as exc:
        showInfo(t("reader_pdf_secure_failed", error=exc))
        return

    _present_pdf_reader(normalized_card_id, note, resolved_filename)

    if _cb_pdf_view_started:
        try:
            _cb_pdf_view_started(_current_pdf_card_id)
        except Exception:
            pass

    if not os.path.exists(secured_pdf_path):
        _show_missing_pdf_screen(resolved_filename)
        tooltip(t("reader_pdf_file_missing_tooltip"))
        return

    resolved_read_page = int(read_page or 0)
    if normalized_card_id > 0 and resolved_read_page <= 0:
        try:
            resolved_read_page = int(
                get_read_page(_ADDON_DIR, _active_profile(), normalized_card_id) or 0
            )
        except Exception:
            resolved_read_page = 0

    hls = _pdf_highlights_payload(card_id) if int(card_id or 0) > 0 else []
    bookmarks = _pdf_bookmarks_payload(card_id)
    limit_status = _current_pdf_limit_status(card_id, current_page=page)
    read_anchor = get_read_anchor(_ADDON_DIR, _active_profile(), card_id)
    saved_scroll_ratio = get_scroll_ratio(_ADDON_DIR, _active_profile(), card_id)
    requested_scroll_ratio = normalize_reader_anchor_scroll_ratio(scroll_ratio_override)
    requested_page_y = normalize_reader_anchor_scroll_ratio(page_y_override)
    scroll_ratio = (
        requested_scroll_ratio
        if requested_scroll_ratio is not None
        else saved_scroll_ratio
    )
    _pdf_dock._reader_location = {'profile': _active_profile(), 'card_id': normalized_card_id,
        'filename': resolved_filename, 'page': page, 'zoom': zoom,
        'scroll_ratio': scroll_ratio, 'page_y': requested_page_y}
    try:
        normalized_passage = normalize_passage(jump_passage)
    except ValueError:
        normalized_passage = {}
    try:
        from .reader_coverage import install_pdf_tracker
    except ImportError:
        from frontend.reader_coverage import install_pdf_tracker
    if normalized_card_id > 0:
        profile, dock, generation = _active_profile(), _pdf_dock, _pdf_annotation_generation
        collection = getattr(mw, 'col', None)
        install_pdf_tracker(dock, _ADDON_DIR, profile, normalized_card_id, resolved_filename,
            mw=mw, view=dock._view, current=lambda: profile == _active_profile()
                and dock is _pdf_dock and _current_pdf_card_id == normalized_card_id
                and _current_pdf_filename == resolved_filename and generation == _pdf_annotation_generation
                and collection is getattr(mw, 'col', None))
    normalized_jump_excerpt = _normalize_pdf_reference_excerpt(jump_excerpt)
    reader_locale = get_locale()
    custom_reader_language = get_custom_reader_payload()
    try:
        saved_appearance = get_pdf_appearance_mode(
            _ADDON_DIR,
            _active_profile(),
            int(card_id),
        )
    except Exception:
        saved_appearance = None
    appearance_mode = resolve_pdf_appearance_mode(saved_appearance)
    controls_collapsed = configured_pdf_controls_collapsed()
    toolbar = _config().get('pdf_toolbar_by_profile', {}).get(_active_profile())

    if search_hits is None:
        if str(search_query or "").strip():
            search_hits = current_card_pdf_search_hits(int(card_id), str(search_query or ""))
        else:
            search_hits = []
    resolved_search_index = int(active_search_hit_index)
    if resolved_search_index < 0 and search_hits:
        resolved_search_index = 0
    _sync_pdf_search_state(str(search_query or ""), list(search_hits or []), resolved_search_index)

    js = (
        _pdf_focus_state_js() +
        _pdf_reading_queue_js(normalized_card_id) +
        _pdf_source_js(secured_page, secured_pdf_path) +
        f"window._incPdfHighlights = {json.dumps(hls)};"
        f"window._pdfNativeHighlightsVisible = {json.dumps(bool((_annotation_result or {}).get('native_highlights_visible')))};"
        f"window._incPdfBookmarks = {json.dumps(bookmarks)};"
        f"window._incDocumentBackAvailable = {json.dumps(bool(getattr(_pdf_dock, '_passage_history', None) and _pdf_dock._passage_history.available(_active_profile())))};"
        f"window.incrementoSetDocumentBackAvailable?.(window._incDocumentBackAvailable);"
        f"window._incPdfPending   = {{cardId: {card_id}, filename: {json.dumps(resolved_filename)}, page: {page}, zoom: {zoom}, scrollRatio: {scroll_ratio}, readPage: {resolved_read_page}, readAnchor: {json.dumps(read_anchor)}, searchQuery: {json.dumps(search_query or '')}, searchHits: {json.dumps(search_hits or [])}, activeSearchHitIndex: {int(resolved_search_index)}, jumpPassage: {json.dumps(normalized_passage)}, jumpExcerpt: {json.dumps(normalized_jump_excerpt)}, jumpHighlightId: {json.dumps(str(jump_highlight_id or ''))}, scrollToReadAnchor: {json.dumps(bool(via_link and requested_scroll_ratio is None))}, limitStatus: {json.dumps(limit_status)}, autoHighlightOnExtract: {json.dumps(configured_highlight_when_extracting())}, scrollToTopOnPageChange: {json.dumps(configured_scroll_to_top_on_page_change())}, bookmarks: {json.dumps(bookmarks)}, locale: {json.dumps(reader_locale)}, customLanguage: {json.dumps(custom_reader_language)}, appearanceMode: {json.dumps(appearance_mode)}, showHighlightDeleteButtons: {json.dumps(configured_pdf_show_highlight_delete_buttons())}, linkPreviewZoom: {json.dumps(configured_pdf_link_preview_zoom())}, pageY: {json.dumps(requested_page_y)}, toolbar: {json.dumps(toolbar)}, controlsCollapsed: {json.dumps(controls_collapsed)}, defaultHighlightColor: {json.dumps(configured_reader_default_highlight_color(_config(), _active_profile()))}, linkPreviewSize: {json.dumps(configured_pdf_link_preview_size())} }};"
        f"typeof incrementoPdfStart === 'function' && "
        f"(window._incPdfPending = null,"
        f" incrementoPdfStart({card_id}, {json.dumps(resolved_filename)}, {page}, {zoom}, {scroll_ratio}, {resolved_read_page}, {json.dumps(read_anchor)}, {json.dumps(search_query or '')}, {json.dumps(search_hits or [])}, {int(resolved_search_index)}, {json.dumps(normalized_jump_excerpt)}, {json.dumps(str(jump_highlight_id or ''))}, {json.dumps(bool(via_link and requested_scroll_ratio is None))}, {json.dumps(limit_status)}, {json.dumps(configured_highlight_when_extracting())}, {json.dumps(configured_scroll_to_top_on_page_change())}, {json.dumps(bookmarks)}, {json.dumps(reader_locale)}, {json.dumps(custom_reader_language)}, {json.dumps(appearance_mode)}, {json.dumps(configured_pdf_show_highlight_delete_buttons())}, {json.dumps(configured_pdf_link_preview_zoom())}, {json.dumps(requested_page_y)}, {json.dumps(controls_collapsed)}, {json.dumps(configured_reader_default_highlight_color(_config(), _active_profile()))}, {json.dumps(configured_pdf_link_preview_size())}, {json.dumps(normalized_passage)}, {json.dumps(toolbar)}));"
    )

    dock, view = _pdf_dock, _pdf_dock._view
    was_showing_missing_screen = _pdf_showing_missing_screen
    _pdf_showing_missing_screen = False
    context = (_active_profile(), normalized_card_id, resolved_filename, _pdf_annotation_generation)
    pending = getattr(dock, '_pdf_pending_host_start', None)
    if pending is not None:
        # Qt can report the viewer URL before its JavaScript document is ready.
        pending.update(context=context, script=js, annotations=None)
    elif was_showing_missing_screen or view.url().toString() != _DOCK_HTML:
        pending = dock._pdf_pending_host_start = dict(context=context, script=js, annotations=None)

        def _on_first_load(ok):
            try:
                view.loadFinished.disconnect(_on_first_load)
            except RuntimeError:
                return
            if dock._pdf_pending_host_start is not pending:
                return
            dock._pdf_pending_host_start = None
            profile, cid, filename, generation = pending['context']
            if ok and _pdf_annotation_context_matches(profile, cid, filename, dock, generation):
                view.page().runJavaScript(pending['script'])
                if pending['annotations'] is not None:
                    _reload_current_pdf_annotations(pending['annotations'])

        view.loadFinished.connect(_on_first_load)
        view.load(QUrl(_DOCK_HTML))
    else:
        _refresh_pdf_bridge(view.page())
        view.page().runJavaScript(js)

    if offer_due_review_prompt and not _consume_due_review_prompt_suppression(int(card_id)):
        QTimer.singleShot(
            0,
            lambda cid=int(card_id), pg=int(page): _offer_due_review_for_pdf(
                cid,
                current_page=pg,
                force=False,
            ),
        )


# ── Reviewer hooks ────────────────────────────────────────────────────────────


def on_pdf_question_shown(card) -> None:
    try:
        if card is None:
            _hide_pdf_dock_for_inactive_context()
            return
        try:
            note = mw.col.get_note(card.nid)
            model = mw.col.models.get(note.mid)
        except Exception:
            _hide_pdf_dock_for_inactive_context()
            return
        model_name = (model or {}).get("name")
        if model_name != PDF_NOTE_TYPE:
            add_refresh = getattr(_pdf_dock, '_pdf_add_refresh', None)
            if (add_refresh is not None and add_refresh[0] is mw.col
                    and add_refresh[1:] == (_active_profile(), _pdf_annotation_generation, current_pdf_card_id())
                    and model_name and model_name not in {
                        EPUB_NOTE_TYPE, LOCAL_FILE_NOTE_TYPE, VIDEO_NOTE_TYPE, WEB_NOTE_TYPE, WRITING_NOTE_TYPE,
                    }
                    and _pdf_reader_is_visible()):
                _pdf_dock._pdf_add_refresh = None
                return
            _hide_pdf_dock_for_inactive_context()
            return
        try:
            filename = note["PDF_Filename"]
        except (KeyError, TypeError):
            _hide_pdf_dock_for_inactive_context()
            return
        location = _live_pdf_location(card.id)
        if (location is not None and location['filename'] == str(filename or '').strip()
                and not (_pdf_via_link or _pdf_preserve_history or _pdf_showing_missing_screen)
                and _pdf_reader_is_visible()):
            # Anki can redraw the current question after a collection operation.
            # Keep the active PDF view and its position through that redraw.
            try:
                title = str(note['Title'] or '').strip()
            except (KeyError, TypeError):
                title = ''
            _pdf_dock.setWindowTitle(title or pdf_display_label_from_filename(filename, fallback='PDF'))
            return
        page = get_page(_ADDON_DIR, _active_profile(), card.id)
        zoom = get_zoom(_ADDON_DIR, _active_profile(), card.id)
        read_page = get_read_page(_ADDON_DIR, _active_profile(), card.id)
        # Never launch an automatic modal dialog from inside Anki's
        # reviewer-question transition.  On macOS that dialog can be placed
        # behind the newly raised dock while its application-modal state keeps
        # the reviewer and deck browser from accepting clicks.  The dock's
        # explicit Review Due / Review All controls remain available, and
        # automatic prompts still apply when a PDF is opened outside reviewer.
        show_pdf_in_dock(
            card.id,
            filename,
            page,
            zoom,
            read_page=read_page,
            offer_due_review_prompt=False,
        )
    except Exception as e:
        _hide_pdf_dock_for_inactive_context()
        print(f"[Incremento] on_pdf_question_shown error: {e}")


def on_pdf_reviewer_will_end() -> None:
    _hide_pdf_dock_for_inactive_context()


def on_add_cards_did_add_note(note) -> None:
    """When a card is saved in the AddCards dock, record it against the current PDF context."""
    try:
        tracked_pdf_card_id = int(_current_pdf_card_id or 0)
    except Exception:
        tracked_pdf_card_id = 0
    if tracked_pdf_card_id <= 0:
        return
    source = _add_card_source_for_new_note()
    if source:
        if source != "pdf":
            return
    else:
        reviewer_card_id = _current_reviewer_card_id()
        if reviewer_card_id is not None and reviewer_card_id != tracked_pdf_card_id:
            return
    _suppress_next_due_review_prompt_for_pdf_add(tracked_pdf_card_id)
    page = get_page(_ADDON_DIR, _active_profile(), tracked_pdf_card_id)
    pdf_reference = _extract_pdf_reference_from_note(note)
    highlight_id = str(pdf_reference.get("highlight_id") or "")
    if highlight_id:
        try:
            page = int(pdf_reference.get("page") or page)
        except Exception:
            pass
    import re as _re

    parts = []
    for field in (note.fields or [])[:2]:
        plain = _re.sub(r"<[^>]+>", "", field).strip()[:120]
        if plain:
            parts.append(plain)
    excerpt = " / ".join(parts)[:200]
    try:
        add_pdf_card_source(
            _ADDON_DIR,
            _active_profile(),
            tracked_pdf_card_id,
            page,
            note.id,
            excerpt,
            str(_current_pdf_filename or "").strip(),
            highlight_id=highlight_id,
        )
    except Exception:
        pass
    if _pdf_dock is None:
        return
    try:
        cards, counts = _reconcile_pdf_page_sources(tracked_pdf_card_id, page)
        data = {"page": page, "cards": cards, "pageCounts": counts}
        js = (
            "window.incrementoReceivePageCards && "
            f"window.incrementoReceivePageCards({json.dumps(data)})"
        )
        _pdf_dock._view.page().runJavaScript(js)
        _push_pdf_highlights(tracked_pdf_card_id)
    except Exception:
        pass

    # The Add success hook runs before Anki refreshes its study queue. Keep
    # this reader visible through that refresh, including its Focus layout.
    dock = _pdf_dock
    if _pdf_reader_is_visible():
        add_refresh = (getattr(mw, 'col', None), _active_profile(), _pdf_annotation_generation, tracked_pdf_card_id)
        dock._pdf_add_refresh = add_refresh

        def expire_add_refresh():
            if getattr(dock, '_pdf_add_refresh', None) is add_refresh:
                dock._pdf_add_refresh = None

        QTimer.singleShot(0, expire_add_refresh)


def get_selected_text(callback) -> None:
    if _pdf_dock is None:
        callback("")
        return
    try:
        _pdf_dock._view.page().runJavaScript(
            "(function(){ return (window._lastPdfSelection || '').trim(); })();",
            lambda text: callback(text or ""),
        )
    except Exception:
        callback("")

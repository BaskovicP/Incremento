from __future__ import annotations

import json
try:
    from ..backend.document_passages import normalize_passage, parse_epub_reference
except ImportError:
    from backend.document_passages import normalize_passage, parse_epub_reference
import os
import re
import secrets
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from aqt import mw

try:
    from ..backend.highlight_colors import normalize_highlight_color
    from ..backend.annotation_notes import note_display_html
    from ..backend.annotation_styles import ANNOTATION_STYLES, normalize_annotation_style
except ImportError:
    from highlight_colors import normalize_highlight_color
    from annotation_notes import note_display_html
    from annotation_styles import ANNOTATION_STYLES, normalize_annotation_style
from aqt.qt import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDockWidget,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QFormLayout,
    QHBoxLayout,
    QKeySequence,
    QLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPoint,
    QPushButton,
    QRect,
    QScrollArea,
    QShortcut,
    QSize,
    QSizePolicy,
    QSpinBox,
    QTextBrowser,
    QTextEdit,
    QTimer,
    QToolButton,
    QVBoxLayout,
    QWidget,
    Qt,
    QUrl,
    qconnect,
)
from aqt.utils import showInfo, tooltip

try:
    from .reading_plan_actions import apply_reading_plan_action, reading_plan_action
except ImportError:
    from reading_plan_actions import apply_reading_plan_action, reading_plan_action
from PyQt6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineScript,
    QWebEngineSettings,
    QWebEngineUrlRequestInterceptor,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView

try:
    from ..backend.i18n import get_locale, t, tn
except ImportError:
    from backend.i18n import get_locale, t, tn

try:
    from .reader_links import (
        normalize_external_reader_url,
        normalize_reader_anchor_scroll_ratio,
        open_external_reader_link,
        set_reader_anchor_clipboard,
        show_reader_anchor_context_menu,
    )
except ImportError:
    from reader_links import (  # type: ignore
        normalize_external_reader_url,
        normalize_reader_anchor_scroll_ratio,
        open_external_reader_link,
        set_reader_anchor_clipboard,
        show_reader_anchor_context_menu,
    )

try:
    from .reader_shell import (
        configure_reader_shell_buttons,
        reader_toolbar_action_text,
        reader_toolbar_clone_spec,
        reader_toolbar_expanded_group_rows,
    )
except ImportError:
    from reader_shell import (  # type: ignore
        configure_reader_shell_buttons,
        reader_toolbar_action_text,
        reader_toolbar_clone_spec,
        reader_toolbar_expanded_group_rows,
    )

try:
    from ..backend.paths import get_active_profile as _active_profile
    from ..backend.reading_queue import reading_queue_candidates
    from ..backend.content_safety import external_plain_text_to_anki_html
    from ..backend.config_service import (load_addon_config, save_addon_config, configured_epub_controls_collapsed,
        configured_reader_default_highlight_color, save_reader_default_highlight_color)
    from ..backend.anki_compat import show_reviewer_question
except ImportError:
    from paths import get_active_profile as _active_profile
    from reading_queue import reading_queue_candidates
    from content_safety import external_plain_text_to_anki_html  # type: ignore
    from config_service import (load_addon_config, save_addon_config, configured_epub_controls_collapsed,
        configured_reader_default_highlight_color, save_reader_default_highlight_color)  # type: ignore
    from anki_compat import show_reviewer_question  # type: ignore

try:
    from ..backend.epub_manager import (
        EPUB_FILE_FIELD,
        EPUB_NOTE_TYPE,
        get_due_epub_source_cards,
        get_epub_daily_limit_settings,
        get_epub_due_review_prompt_settings,
        get_epub_font_scale,
        get_epub_daily_limit_status,
        get_epub_progress,
        get_epub_extract_dir,
        get_read_anchor,
        get_read_section_index,
        get_epub_section_path,
        epub_metadata_identity,
        load_epub_metadata,
        regenerate_epub_card_cover,
        save_epub_daily_limit_settings,
        save_epub_due_review_prompt_settings,
        set_epub_progress,
        set_epub_daily_limit_override,
        set_epub_font_scale,
        set_read_section_index,
        ensure_epub_note_type,
    )
except ImportError:
    from epub_manager import (  # type: ignore
        EPUB_FILE_FIELD,
        EPUB_NOTE_TYPE,
        get_due_epub_source_cards,
        get_epub_daily_limit_settings,
        get_epub_due_review_prompt_settings,
        get_epub_font_scale,
        get_epub_daily_limit_status,
        get_epub_progress,
        get_epub_extract_dir,
        get_read_anchor,
        get_read_section_index,
        get_epub_section_path,
        epub_metadata_identity,
        load_epub_metadata,
        regenerate_epub_card_cover,
        save_epub_daily_limit_settings,
        save_epub_due_review_prompt_settings,
        set_epub_progress,
        set_epub_daily_limit_override,
        set_epub_font_scale,
        set_read_section_index,
        ensure_epub_note_type,
    )
try:
    from ..backend.epub_highlights import (
        add_highlight,
        count_highlights,
        load_highlights,
        remove_highlight,
        update_highlight,
        update_highlight_note,
        update_highlight_color,
    )
except ImportError:
    from epub_highlights import (  # type: ignore
        add_highlight,
        count_highlights,
        load_highlights,
        remove_highlight,
        update_highlight,
        update_highlight_note,
        update_highlight_color,
    )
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
        add_epub_card_source,
        get_epub_card_sources,
        get_epub_document_source_note_ids,
        get_epub_section_card_counts,
        search_epub_text_index_for_card,
    )
except ImportError:
    from db import (  # type: ignore
        add_epub_card_source,
        get_epub_card_sources,
        get_epub_document_source_note_ids,
        get_epub_section_card_counts,
        search_epub_text_index_for_card,
    )
try:
    from ..backend.session import INCREMENTO_EPUB_REVIEW_DECK, start_explicit_review
except ImportError:
    from session import INCREMENTO_EPUB_REVIEW_DECK, start_explicit_review  # type: ignore


_ADDON_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
)
_ADDON_PKG = __name__.split(".")[0] if "." in __name__ else "incremento"

_epub_dock = None
_current_epub_card_id: int | None = None
_current_epub_filename: str | None = None
_epub_metadata_cache_key = None
_epub_metadata_cache: dict = {}
_epub_section_path_cache: tuple[str, ...] | None = None
_epub_reverse_path_cache: dict[str, int] = {}
_current_epub_section_index = 0
_current_epub_scroll_ratio = 0.0
_current_epub_finished = False
_current_epub_font_scale = 1.0
_current_epub_read_anchor: dict | None = None
_last_selection_meta: dict[str, object] = {}
_pending_focus_offset = -1
_pending_restore_ratio = 0.0
_pending_search_query = ""
_pending_epub_link_fragment = ""
_epub_link_back_history: list[dict[str, object]] = []
_pending_epub_passage = None
_epub_passage_visit = False
_current_epub_search_query = ""
_current_epub_search_hits: list[dict] = []
_current_epub_search_hit_index = -1
_pending_explicit_navigation = False

_cb_open_add_card_dock = None
_cb_fill_dock_field = None
_cb_get_add_card_dock = None
_cb_epub_view_started = None
_cb_epub_view_stopped = None
_cb_open_current_document_search_results = None
_cb_reading_queue_next = None

_PYCMD_BRIDGE = "__incremento_epub__:"
_MSG_FILL_FIELD = "incremento_epub_fill_field:"
_MSG_HL_ADD = "incremento_epub_hl_add:"
_MSG_HL_UPDATE = "incremento_epub_hl_update:"
_MSG_HL_DEL = "incremento_epub_hl_del:"
_MSG_HL_COLOR = "incremento_epub_hl_color:"
_MSG_HL_NOTE = "incremento_epub_hl_note:"
_MSG_PROGRESS = "incremento_epub_progress:"
_MSG_MARK_READ = "incremento_epub_mark_read:"
_MSG_SECTION_NAV = "incremento_epub_section_nav:"
_MSG_PAGE_JUMP = "incremento_epub_page_jump:"
_MSG_SNAPSHOT = "incremento_epub_snapshot:"
_MSG_OPEN_LINK = "incremento_epub_open_link:"
_MSG_SELECTION_STATE = "incremento_selection_state:"
_MAX_EPUB_BRIDGE_MESSAGE_CHARS = 1_000_000
_MAX_EPUB_SELECTION_CHARS = 200_000
_MAX_EPUB_LINK_BACK_HISTORY = 32

_EPUB_CONTROL_GROUPS = (("navigation", ""), ("reading", ""), ("annotation", ""), ("review", ""))
_EPUB_TOOLBAR_TEXT: dict[str, str] = {}


def _refresh_epub_toolbar_text() -> None:
    """Resolve display labels after the addon's locale has been initialized."""
    global _EPUB_CONTROL_GROUPS, _EPUB_TOOLBAR_TEXT
    _EPUB_CONTROL_GROUPS = tuple(
        (group_id, label)
        for group_id, label, _sections in reader_toolbar_clone_spec("epub")
    )
    _EPUB_TOOLBAR_TEXT = reader_toolbar_action_text("epub")

_EPUB_HIGHLIGHT_COLORS = {
    "yellow": "#FFE000",
    "green": "#00C850",
    "blue": "#1E90FF",
    "pink": "#FF508C",
    "aqua": "#2DD4BF",
    "orange": "#FB923C",
    "red": "#F87171",
    "purple": "#A855F7",
}

_current_epub_page_index = 0
_current_epub_total_pages = 0
_current_epub_section_page = 1
_current_epub_section_pages = 1
_current_epub_read_section_index = 0
_current_epub_highlight_color = "yellow"
_current_epub_annotation_style = "highlight"
_current_epub_limit_state: dict[str, object] = {}


def _normalize_epub_link_back_location(location: object) -> dict[str, object] | None:
    if not isinstance(location, dict):
        return None
    try:
        card_id = int(location.get("card_id") or 0)
        filename = str(location.get("filename") or "").strip()
        section_index = int(location.get("section_index", -1))
    except (TypeError, ValueError, OverflowError):
        return None
    scroll_ratio = normalize_reader_anchor_scroll_ratio(location.get("scroll_ratio"))
    if (
        card_id <= 0
        or not filename
        or len(filename) > 4096
        or section_index < 0
        or section_index > 1_000_000
        or scroll_ratio is None
    ):
        return None
    return {
        "card_id": card_id,
        "filename": filename,
        "section_index": section_index,
        "scroll_ratio": scroll_ratio,
    }


def _push_epub_link_back_history(
    history: object,
    location: object,
) -> list[dict[str, object]]:
    normalized_history = []
    if isinstance(history, list):
        for item in history:
            normalized = _normalize_epub_link_back_location(item)
            if normalized is not None:
                normalized_history.append(normalized)
    normalized_location = _normalize_epub_link_back_location(location)
    if normalized_location is not None:
        normalized_history.append(normalized_location)
    return normalized_history[-_MAX_EPUB_LINK_BACK_HISTORY:]


def _take_epub_link_back_history(
    history: object,
) -> tuple[dict[str, object] | None, list[dict[str, object]]]:
    normalized_history = _push_epub_link_back_history(history, None)
    if not normalized_history:
        return None, []
    return normalized_history[-1], normalized_history[:-1]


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


def _resolve_epub_reader_link(
    href: object,
    *,
    content_root: str | Path,
    current_section_path: str | Path,
    section_paths: list[str | Path],
) -> dict | None:
    """Resolve a sanitized EPUB link without allowing web-view navigation."""
    raw = str(href or "")
    candidate = raw.strip()
    if (
        not candidate
        or candidate != raw
        or len(candidate) > 4096
        or "\\" in candidate
        or any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in candidate)
    ):
        return None

    external_url = normalize_external_reader_url(candidate)
    if external_url is not None:
        return {"kind": "external", "url": external_url}

    try:
        parsed = urlsplit(candidate)
    except (TypeError, ValueError):
        return None
    if parsed.scheme or parsed.netloc or parsed.query:
        return None

    path_text = unquote(parsed.path or "")
    fragment = unquote(parsed.fragment or "")
    if (
        len(path_text) > 2048
        or len(fragment) > 1024
        or "\\" in path_text
        or "\\" in fragment
        or any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in path_text + fragment)
    ):
        return None

    try:
        root = Path(content_root).resolve()
        current = Path(current_section_path).resolve()
    except (OSError, RuntimeError, ValueError):
        return None
    if not _path_is_within_root(root, current):
        return None
    relative_path = Path(path_text)
    if relative_path.is_absolute():
        return None
    try:
        target = current if not path_text else (current.parent / relative_path).resolve()
    except (OSError, RuntimeError, ValueError):
        return None
    if not _path_is_within_root(root, target):
        return None

    for section_index, section_path in enumerate(section_paths):
        try:
            resolved_section = Path(section_path).resolve()
        except (OSError, RuntimeError, ValueError):
            continue
        if resolved_section == target and _path_is_within_root(root, resolved_section):
            return {
                "kind": "internal",
                "section_index": int(section_index),
                "fragment": fragment,
            }
    return None


def _run_epub_javascript(page, script: str, callback=None) -> None:
    """Run Incremento code outside the untrusted EPUB's JavaScript world."""
    world_id = int(QWebEngineScript.ScriptWorldId.ApplicationWorld.value)
    try:
        if callback is None:
            page.runJavaScript(script, world_id)
        else:
            page.runJavaScript(script, world_id, callback)
    except TypeError:
        # Test doubles and older compatibility shims may expose only the legacy
        # overload. Supported Anki/Qt versions use ApplicationWorld above.
        if callback is None:
            page.runJavaScript(script)
        else:
            page.runJavaScript(script, callback)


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


def _set_highlight_when_extracting(enabled: bool) -> None:
    cfg = _config()
    cfg["highlight_when_extracting"] = bool(enabled)
    try:
        save_addon_config(mw.addonManager, _ADDON_PKG, cfg)
    except Exception:
        return


def _record_timer_epub_page_read(card_id: int | None, page_index: int | None) -> None:
    if card_id is None or page_index is None:
        return
    try:
        try:
            from . import timer_widget as _timer_mod
        except Exception:
            import timer_widget as _timer_mod  # type: ignore
        _timer_mod.record_epub_page_read(int(card_id), int(page_index))
    except Exception:
        pass


def _epub_search_snippet(text: str, query: str, max_len: int = 180) -> str:
    plain = " ".join(str(text or "").split())
    if not plain:
        return ""
    lowered = plain.lower()
    needle = str(query or "").strip().lower()
    idx = lowered.find(needle) if needle else -1
    if idx < 0:
        for token in [tok for tok in re.findall(r"\w+", needle) if len(tok) >= 2]:
            idx = lowered.find(token)
            if idx >= 0:
                break
    if idx < 0:
        return plain[:max_len]
    start = max(0, idx - (max_len // 3))
    end = min(len(plain), start + max_len)
    snippet = plain[start:end]
    if start > 0:
        snippet = "..." + snippet
    if end < len(plain):
        snippet += "..."
    return snippet


def _first_query_offset(text: str, query: str) -> int:
    lowered = str(text or "").lower()
    needle = str(query or "").strip().lower()
    if not lowered or not needle:
        return -1
    idx = lowered.find(needle)
    if idx >= 0:
        return idx
    for token in [tok for tok in re.findall(r"\w+", needle) if len(tok) >= 2]:
        idx = lowered.find(token)
        if idx >= 0:
            return idx
    return -1


def current_card_epub_search_hits(card_id: int, query: str, *, limit: int = 250, profile: str | None = None, cancel=None) -> list[dict]:
    try:
        normalized_card_id = int(card_id or 0)
    except Exception:
        normalized_card_id = 0
    normalized_query = str(query or "").strip()
    if normalized_card_id <= 0 or not normalized_query:
        return []
    if cancel is not None:
        try:
            from ..backend.db import CompiledSearch
        except ImportError:
            from db import CompiledSearch
        normalized_query = CompiledSearch(normalized_query, cancel=cancel)
    rows = search_epub_text_index_for_card(
        _ADDON_DIR,
        profile or _active_profile(),
        normalized_card_id,
        normalized_query,
        limit=limit,
    )
    hits: list[dict] = []
    for section_index, title, text in rows:
        section_title = str(title or "").strip() or t("reader_section_number", number=int(section_index) + 1)
        hits.append(
            {
                "sectionIndex": int(section_index),
                "sectionTitle": section_title,
                "snippet": _epub_search_snippet(text or title or "", normalized_query),
                "focusOffset": _first_query_offset(text or "", normalized_query),
            }
        )
    return hits


def current_epub_search_context() -> dict | None:
    card_id = current_epub_card_id()
    if card_id is None or _epub_dock is None:
        return None
    try:
        if not _epub_reader_is_visible():
            return None
    except Exception:
        return None
    raw_label = str(_current_epub_filename or "").strip()
    label = os.path.splitext(os.path.basename(raw_label))[0].strip() if raw_label else ""
    if not label:
        label = "EPUB"
    return {
        "documentKind": "epub",
        "documentLabel": label,
        "cardId": int(card_id),
        "query": str(_current_epub_search_query or ""),
        "hits": list(_current_epub_search_hits or []),
    }


class _FlowLayout(QLayout):
    def __init__(
        self,
        parent=None,
        margin: int = 0,
        h_spacing: int = 6,
        v_spacing: int = 6,
        *,
        center_lines: bool = False,
    ):
        super().__init__(parent)
        self._items: list[Any] = []
        self._h_spacing = h_spacing
        self._v_spacing = v_spacing
        self._center_lines = bool(center_lines)
        self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self) -> QSize:
        width = 0
        height = 0
        count = 0
        for item in self._items:
            widget = item.widget()
            if widget is not None and widget.isHidden():
                continue
            hint = item.sizeHint()
            width += hint.width() + (self._h_spacing if count else 0)
            height = max(height, hint.height())
            count += 1
        margins = self.contentsMargins()
        return QSize(width + margins.left() + margins.right(), height + margins.top() + margins.bottom())

    def minimumSize(self) -> QSize:
        size = QSize(0, 0)
        for item in self._items:
            widget = item.widget()
            if widget is not None and widget.isHidden():
                continue
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        margins = self.contentsMargins()
        area = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        lines: list[tuple[list[tuple[Any, QSize]], int, int]] = []
        line: list[tuple[Any, QSize]] = []
        line_width = 0
        line_height = 0
        for item in self._items:
            widget = item.widget()
            if widget is not None and widget.isHidden():
                continue
            hint = item.sizeHint()
            # Nested groups may wrap their own actions. Give them the available
            # width and ask for the resulting height instead of clipping them.
            width = max(item.minimumSize().width(), min(hint.width(), area.width()))
            height = item.heightForWidth(width) if item.hasHeightForWidth() else hint.height()
            hint = QSize(width, max(item.minimumSize().height(), height))
            proposed_width = line_width + (self._h_spacing if line else 0) + hint.width()
            if line and proposed_width > area.width():
                lines.append((line, line_width, line_height))
                line = []
                line_width = 0
                line_height = 0
            if line:
                line_width += self._h_spacing
            line.append((item, hint))
            line_width += hint.width()
            line_height = max(line_height, hint.height())
        if line:
            lines.append((line, line_width, line_height))

        y = area.y()
        for line_index, (line_items, resolved_width, resolved_height) in enumerate(lines):
            x = area.x()
            if self._center_lines and resolved_width < area.width():
                x += (area.width() - resolved_width) // 2
            for item_index, (item, hint) in enumerate(line_items):
                if not test_only:
                    item.setGeometry(QRect(QPoint(x, y), hint))
                x += hint.width()
                if item_index + 1 < len(line_items):
                    x += self._h_spacing
            y += resolved_height
            if line_index + 1 < len(lines):
                y += self._v_spacing

        return (y - rect.y()) + margins.bottom()


class _EpubControlsArea(QScrollArea):
    """Keep the expanded toolbar usable without consuming the whole reader."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMaximumHeight(360)
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def heightForWidth(self, width: int) -> int:
        content = self.widget()
        if content is None:
            return 0
        available = max(1, width - self.verticalScrollBar().sizeHint().width())
        height = content.heightForWidth(available)
        return min(self.maximumHeight(), max(0, height if height >= 0 else content.sizeHint().height()))

    def sizeHint(self) -> QSize:
        return QSize(640, self.heightForWidth(max(300, self.width())))

    def minimumSizeHint(self) -> QSize:
        content = self.widget()
        width = content.minimumSizeHint().width() if content is not None else 0
        return QSize(width + self.verticalScrollBar().sizeHint().width(), min(64, self.sizeHint().height()))


def current_epub_card_id() -> int | None:
    try:
        return int(_current_epub_card_id) if _current_epub_card_id is not None else None
    except Exception:
        return None


def register_add_card_callbacks(open_fn, fill_fn, get_dock_fn) -> None:
    global _cb_open_add_card_dock, _cb_fill_dock_field, _cb_get_add_card_dock
    _cb_open_add_card_dock = open_fn
    _cb_fill_dock_field = fill_fn
    _cb_get_add_card_dock = get_dock_fn


def register_epub_view_callbacks(start_fn, stop_fn) -> None:
    global _cb_epub_view_started, _cb_epub_view_stopped
    _cb_epub_view_started = start_fn
    _cb_epub_view_stopped = stop_fn


def register_current_document_search_results_callback(open_fn) -> None:
    global _cb_open_current_document_search_results
    _cb_open_current_document_search_results = open_fn


def register_reading_queue_next_callback(open_fn) -> None:
    global _cb_reading_queue_next
    _cb_reading_queue_next = open_fn


def refresh_epub_reading_queue() -> None:
    dock = _epub_dock
    queue_button = getattr(dock, "_read_next_book_btn", None)
    plan_button = getattr(dock, "_plan_complete_btn", None)
    if queue_button is None and plan_button is None:
        return
    config, profile, card_id = _config(), _active_profile(), current_epub_card_id()
    has_queue = bool(reading_queue_candidates(config, profile, card_id))
    plan_action = reading_plan_action(config, profile, card_id, col=getattr(mw, "col", None))
    if queue_button is not None:
        queue_button.setVisible(has_queue)
    if plan_button is not None:
        dock._plan_completion_target = (profile, card_id, plan_action["complete"]) if plan_action else None
        if plan_action:
            plan_button.setText(plan_action["label"])
            plan_button.setAccessibleName(plan_action["label"])
        plan_button.setVisible(plan_action is not None)
        dock._finished_status.setVisible(plan_action is None)
        if getattr(dock, "_book_actions", None) is not None:
            dock._book_actions.setVisible(has_queue or plan_action is not None)


def _toggle_epub_plan_completion() -> None:
    target = getattr(_epub_dock, "_plan_completion_target", None)
    if target is None or not _epub_reader_is_visible():
        return
    profile, card_id, complete = target
    if profile != _active_profile() or card_id != current_epub_card_id():
        return
    apply_reading_plan_action(mw.addonManager, _ADDON_PKG, profile, card_id,
                              complete=complete, col=getattr(mw, "col", None))
    refresh_epub_reading_queue()


def _read_next_epub_queued_book() -> None:
    dock, card_id = _epub_dock, current_epub_card_id()

    def current():
        return _epub_dock is dock and current_epub_card_id() == card_id and _epub_reader_is_visible()

    if card_id and _cb_reading_queue_next and current():
        _cb_reading_queue_next(card_id, is_current=current)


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


def epub_anchor_link_html(
    *,
    card_id: int,
    section_index: int,
    focus_offset: int,
    scroll_ratio: float,
    label: str,
    passage: dict | None = None,
) -> str:
    normalized_ratio = normalize_reader_anchor_scroll_ratio(scroll_ratio)
    try:
        normalized_card_id = int(card_id)
        normalized_section_index = int(section_index)
        normalized_offset = max(-1, int(focus_offset))
    except (TypeError, ValueError, OverflowError):
        return ""
    if (
        normalized_card_id <= 0
        or normalized_section_index < 0
        or normalized_section_index > 1_000_000
        or normalized_offset > 50_000_000
        or normalized_ratio is None
    ):
        return ""
    ratio_text = f"{normalized_ratio:.6f}".rstrip("0").rstrip(".") or "0"
    cmd = (
        f"incremento_open_epub:{normalized_card_id}:{normalized_section_index}:"
        f"{normalized_offset}:{ratio_text}"
    )
    if passage:
        try:
            passage = normalize_passage(passage, 'epub')
        except ValueError:
            return ''
        cmd = 'incremento_open_epub:' + json.dumps(dict(card_id=normalized_card_id,
            section_index=normalized_section_index, focus_offset=normalized_offset,
            scroll_ratio=normalized_ratio, passage=passage), ensure_ascii=False)
    onclick = escape(f"pycmd({json.dumps(cmd)}); return false;", quote=True)
    return (
        f'<a onclick="{onclick}" '
        f'style="cursor:pointer; color:#4a90d9; text-decoration:none;">'
        f"{escape(str(label or f'Section {normalized_section_index + 1}'))}</a>"
    )


def parse_epub_anchor_command(message: object) -> dict | None:
    return parse_epub_reference(message)


def _normalize_epub_context_anchor(data: object) -> dict[str, int | float] | None:
    if not isinstance(data, dict):
        return None
    try:
        current_card_id = int(_current_epub_card_id or 0)
        card_id = int(data.get("cardId") or 0)
        section_index = int(data.get("sectionIndex", -1))
        focus_offset = int(data.get("focusOffset", -1))
    except (TypeError, ValueError, OverflowError):
        return None
    scroll_ratio = normalize_reader_anchor_scroll_ratio(data.get("scrollRatio"))
    try:
        sections = _current_sections()
        current_section_index = int(_current_epub_section_index)
    except (TypeError, ValueError, OverflowError):
        return None
    if (
        current_card_id <= 0
        or card_id != current_card_id
        or section_index != current_section_index
        or section_index < 0
        or section_index >= len(sections)
        or focus_offset < -1
        or focus_offset > 50_000_000
        or scroll_ratio is None
    ):
        return None
    return {
        "card_id": card_id,
        "section_index": section_index,
        "focus_offset": focus_offset,
        "scroll_ratio": scroll_ratio,
    }


def _copy_epub_context_anchor(data: object) -> bool:
    anchor = _normalize_epub_context_anchor(data)
    if anchor is None:
        return False
    section_title = _current_epub_section_title()
    html = epub_anchor_link_html(**anchor, label=section_title, passage=data.get("passage"))
    book_title = Path(str(_current_epub_filename or "EPUB")).stem.strip() or "EPUB"
    plain_text = f"{book_title} — {section_title}"
    if not html or not set_reader_anchor_clipboard(html, plain_text):
        return False
    tooltip(t("reader_epub_link_copied"))
    return True


def _show_epub_reader_context_menu(view, position) -> bool:
    try:
        x = int(position.x())
        y = int(position.y())
    except (AttributeError, TypeError, ValueError, OverflowError):
        return False
    resolver_script = (
        "window.incrementoEpubAnchorAtPoint "
        f"? window.incrementoEpubAnchorAtPoint({x}, {y}) : null;"
    )
    profile, card_id, page = _active_profile(), _current_epub_card_id, view.page()
    nonce = page.bridge_nonce()
    def current():
        try:
            return (_active_profile() == profile and _current_epub_card_id == card_id
                    and _epub_dock is not None and _epub_dock._view is view and _epub_reader_is_visible()
                    and page.bridge_nonce() == nonce)
        except RuntimeError:
            return False
    def populate(menu, payload):
        anchor = _normalize_epub_context_anchor(payload)
        if anchor is not None and current():
            try:
                from .recording_link_dialog import add_context_actions
                from .writing_excerpt_ui import add_context_actions as writing_actions
            except ImportError:
                from recording_link_dialog import add_context_actions
                from frontend.writing_excerpt_ui import add_context_actions as writing_actions
            try:
                from .reader_coverage import add_coverage_actions
            except ImportError:
                from frontend.reader_coverage import add_coverage_actions
            add_coverage_actions(menu, getattr(_epub_dock, '_coverage_tracker', None),
                dict(section=anchor['section_index'], passage=payload.get('passage'),
                     readRange=payload.get('readRange'), coverage=payload.get('coverage')),
                owner=_epub_dock, current=current)
            writing_actions(menu, dict(kind='epub', card_id=card_id, section=anchor['section_index'],
                offset=anchor['focus_offset'], scroll=anchor['scroll_ratio'], quote=str(view.selectedText() or '')[:2001]),
                owner=_epub_dock, is_current=current)
            add_context_actions(menu, dict(kind='epub', card_id=card_id, section=anchor['section_index'],
                offset=anchor['focus_offset'], scroll=anchor['scroll_ratio'], quote=str(view.selectedText() or '')[:2000]),
                owner=_epub_dock, is_current=current)
    return show_reader_anchor_context_menu(
        view,
        position,
        resolver_script=resolver_script,
        on_copy=_copy_epub_context_anchor,
        run_javascript=lambda script, callback: _run_epub_javascript(
            view.page(),
            script,
            callback,
        ),
        action_label=t("reader_copy_link_to_place"),
        populate_menu=populate,
        highlight_is_current=current,
    )


def _current_study_source_type() -> str:
    if not _current_epub_card_id or not _current_epub_filename or not getattr(mw, 'col', None):
        return ""
    try:
        note = mw.col.get_card(_current_epub_card_id).note()
        if ((note.note_type() or {}).get('name') == 'Incremento EPUB'
                and note['EPUB_Filename'] == _current_epub_filename):
            return str(note['Incremento_Source_Type'])
    except Exception:
        pass
    return ""


def is_current_markdown_document() -> bool:
    return _current_study_source_type() == 'Markdown'


def edit_current_markdown_document() -> None:
    if not is_current_markdown_document():
        showInfo(t('imports_markdown_edit_unavailable'), textFormat='plain')
        return
    try:
        from .markdown_edit_dialog import EditMarkdownDocumentDialog
    except ImportError:
        from frontend.markdown_edit_dialog import EditMarkdownDocumentDialog
    profile, card_id, filename = _active_profile(), _current_epub_card_id, _current_epub_filename
    section, ratio = _current_epub_section_index, _current_epub_scroll_ratio
    note = mw.col.get_card(card_id).note()
    title = str(note['Incremento_Source_Title'] or Path(filename).stem)
    def current():
        return (_current_epub_card_id == card_id and _current_epub_filename == filename
                and _active_profile() == profile)
    def refresh():
        if current():
            show_epub_in_dock(card_id, filename, section_index=section, scroll_ratio=ratio,
                              offer_due_review_prompt=False)
    dialog = EditMarkdownDocumentDialog(_ADDON_DIR, profile, card_id, filename, title,
        is_current=current, on_saved=refresh, parent=mw)
    dialog.exec()


def export_current_markdown_document() -> None:
    if _current_study_source_type() not in {'Markdown', 'HTML'}:
        showInfo(t('imports_markdown_edit_unavailable'), textFormat='plain')
        return
    try:
        from .markdown_export import export_document
    except ImportError:
        from frontend.markdown_export import export_document
    profile, cid, filename = _active_profile(), _current_epub_card_id, _current_epub_filename
    note = mw.col.get_card(cid).note()
    title = str(note['Incremento_Source_Title'] or Path(filename).stem)
    export_document(_ADDON_DIR, profile, filename, title, parent=mw,
        is_current=lambda: _active_profile() == profile and _current_epub_card_id == cid
        and _current_epub_filename == filename)


def epub_citation() -> str:
    if not _current_epub_card_id or not _current_epub_filename:
        return ""
    try:
        meta = _current_metadata()
        sections = meta.get("sections") or []
        section = sections[_current_epub_section_index] if 0 <= _current_epub_section_index < len(sections) else None
        title = str((section or {}).get("title") or "").strip() or t("reader_section_number", number=_current_epub_section_index + 1)
    except Exception:
        title = t("reader_section_number", number=_current_epub_section_index + 1)
    start_offset = int(_last_selection_meta.get("startOffset", -1) or -1)
    return epub_anchor_link_html(
        card_id=int(_current_epub_card_id),
        section_index=int(_current_epub_section_index),
        focus_offset=start_offset,
        scroll_ratio=float(_current_epub_scroll_ratio),
        label=title,
    )


def _epub_limit_summary_text(status: dict) -> str:
    if not status.get("enabled"):
        return t("reader_epub_no_limit")
    limit = int(status.get("daily_page_limit", status.get("daily_section_limit", 0)) or 0)
    used = int(status.get("pages_used", status.get("sections_used", 0)) or 0)
    remaining = int(status.get("pages_remaining", status.get("sections_remaining", 0)) or 0)
    mode = str(status.get("enforcement_mode") or "warning")
    if mode not in {"warning", "soft_lock", "hard_stop"}:
        mode = "warning"
    return t(
        "reader_epub_limit_summary",
        used=used,
        limit=limit,
        remaining=remaining,
        mode=t(f"reader_limit_{mode}"),
    )


class _EpubReadingLimitDialog(QDialog):
    def __init__(self, parent, *, settings: dict, status: dict):
        super().__init__(parent)
        self.setWindowTitle(t("reader_epub_limit_title"))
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

        self._enabled = QCheckBox(t("reader_epub_limit_enabled"))
        self._enabled.setChecked(bool(settings.get("enabled")))
        form.addRow(t("reader_enabled"), self._enabled)

        row = QWidget(self)
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(6)

        self._limit_spin = QSpinBox(self)
        self._limit_spin.setRange(1, 5000)
        self._limit_spin.setValue(max(1, int(settings.get("daily_page_limit", settings.get("daily_section_limit", 5)) or 5)))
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
        return _epub_limit_summary_text(status)

    def _sync_enabled_state(self) -> None:
        enabled = self._enabled.isChecked()
        self._limit_spin.setEnabled(enabled)
        self._mode.setEnabled(enabled)

    def result_settings(self) -> dict:
        return {
            "enabled": self._enabled.isChecked(),
            "daily_section_limit": int(self._limit_spin.value()),
            "enforcement_mode": str(self._mode.currentData() or "warning"),
        }


def _summarize_due_review_sections(due_cards: list[dict]) -> str:
    sections = sorted(
        {
            int(row.get("section_index", 0) or 0) + 1
            for row in due_cards
            if int(row.get("section_index", 0) or 0) >= 0
        }
    )
    if not sections:
        return t("reader_earlier_sections")
    if len(sections) <= 6:
        return ", ".join(str(section) for section in sections)
    preview = ", ".join(str(section) for section in sections[:6])
    return t("reader_more_sections", preview=preview, count=len(sections) - 6)


def _epub_due_review_details_html(due_cards: list[dict]) -> str:
    lines = []
    for row in due_cards[:20]:
        title = escape(str(row.get("title") or t("reader_card_number", number=row.get("card_id"))), quote=True)
        excerpt = escape(str(row.get("excerpt") or "").strip(), quote=True)
        due_state = str(row.get("due_state") or "due").casefold()
        state = escape(t(f"reader_due_state_{due_state}") if due_state in {"due", "new", "learning", "review"} else t("reader_due_state_due"), quote=True)
        detail = (
            f"{escape(t('reader_section_number', number=int(row.get('section_index', 0) or 0) + 1))} — {title} "
            f"<span style='color:#8892a0;'>({state})</span>"
        )
        if excerpt:
            detail += f"<br><span style='color:#8892a0;'>{excerpt}</span>"
        lines.append(f"<div style='margin-bottom:8px;'>{detail}</div>")
    if len(due_cards) > 20:
        lines.append(
            f"<div style='color:#8892a0;'>{escape(tn('reader_more_due_cards', len(due_cards) - 20))}</div>"
        )
    return "".join(lines)


class _EpubDueReviewPromptDialog(QDialog):
    def __init__(self, parent, *, due_cards: list[dict], settings: dict, current_section_index: int):
        super().__init__(parent)
        self._review_now = False
        self.setWindowTitle(t("reader_epub_review_due_title"))
        self.setModal(True)
        self.resize(520, 360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        count = len(due_cards)
        earlier_sections = _summarize_due_review_sections(due_cards)
        summary = QLabel(tn("reader_epub_due_summary", count, sections=earlier_sections))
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

        self._offer_on_open = QCheckBox(t("reader_epub_offer_due"))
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
        return _epub_due_review_details_html(due_cards)

    def _accept_review(self) -> None:
        self._review_now = True
        self.accept()

    def review_requested(self) -> bool:
        return self._review_now

    def offer_on_open_enabled(self) -> bool:
        return bool(self._offer_on_open.isChecked())


class _EpubSoftLimitDialog(QDialog):
    def __init__(self, parent, *, status: dict, target_page_index: int):
        super().__init__(parent)
        self._override = False
        self.setWindowTitle(t("reader_epub_limit_title"))
        self.setModal(True)
        self.resize(420, 180)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        allowed = int(status.get("allowed_max_page", status.get("allowed_max_section", 0)) or 0) + 1
        target = int(target_page_index) + 1
        summary = QLabel(t("reader_epub_soft_limit_summary", allowed=allowed, target=target))
        summary.setWordWrap(True)
        layout.addWidget(summary)

        details = QLabel(t("reader_soft_limit_hint"))
        details.setWordWrap(True)
        details.setStyleSheet("color: gray;")
        layout.addWidget(details)

        buttons = QDialogButtonBox(parent=self)
        self._override_btn = buttons.addButton(t("reader_override_today"), QDialogButtonBox.ButtonRole.AcceptRole)
        self._cancel_btn = buttons.addButton(t("reader_cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        qconnect(self._override_btn.clicked, self._accept_override)
        qconnect(self._cancel_btn.clicked, self.reject)
        layout.addWidget(buttons)

    def _accept_override(self) -> None:
        self._override = True
        self.accept()

    def override_requested(self) -> bool:
        return self._override


def _current_epub_limit_status(
    card_id: int,
    *,
    current_section_index: int | None = None,
    current_page_index: int | None = None,
) -> dict:
    try:
        return get_epub_daily_limit_status(
            _ADDON_DIR,
            _active_profile(),
            int(card_id),
            current_section_index=current_section_index,
            current_page_index=current_page_index,
        )
    except Exception:
        return {"enabled": False}


def _open_epub_limit_dialog(card_id: int) -> None:
    global _current_epub_limit_state
    settings = get_epub_daily_limit_settings(_ADDON_DIR, _active_profile(), int(card_id))
    status = _current_epub_limit_status(
        int(card_id),
        current_section_index=_current_epub_section_index,
        current_page_index=_current_epub_page_index,
    )
    dlg = _EpubReadingLimitDialog(mw, settings=settings, status=status)
    if not dlg.exec():
        return
    new_settings = dlg.result_settings()
    refreshed = save_epub_daily_limit_settings(
        _ADDON_DIR,
        _active_profile(),
        int(card_id),
        enabled=bool(new_settings.get("enabled")),
        daily_section_limit=int(new_settings.get("daily_section_limit", 0) or 0),
        enforcement_mode=str(new_settings.get("enforcement_mode") or "warning"),
    )
    _current_epub_limit_state = _current_epub_limit_status(
        int(card_id),
        current_section_index=_current_epub_section_index,
        current_page_index=_current_epub_page_index,
    )
    _update_epub_limit_status_control()
    if refreshed.get("enabled"):
        tooltip(
            t(
                "reader_epub_limit_saved",
                count=refreshed["daily_page_limit"],
                mode=t(f"reader_limit_{refreshed['enforcement_mode']}")
                if refreshed.get("enforcement_mode") in {"warning", "soft_lock", "hard_stop"}
                else t("reader_limit_warning"),
            )
        )
    else:
        tooltip(t("reader_epub_limit_disabled"))


def _start_due_epub_review(card_id: int, *, current_section_index: int, due_cards: list[dict]) -> None:
    selected_ids = [int(row["card_id"]) for row in due_cards if int(row.get("card_id", 0) or 0) > 0]
    if not selected_ids:
        tooltip(t("reader_epub_no_due_cards"))
        return

    try:
        note = mw.col.get_note(mw.col.get_card(int(card_id)).nid)
        filename = str(note[EPUB_FILE_FIELD])
    except Exception:
        filename = str(_current_epub_filename or "")
    if not filename:
        showInfo(t("reader_epub_reopen_failed"))
        return

    current_deck = {}
    try:
        current_deck = mw.col.decks.current() or {}
    except Exception:
        current_deck = {}
    previous_did = current_deck.get("id")

    scroll_ratio = _current_epub_scroll_ratio
    read_section_index = get_read_section_index(_ADDON_DIR, _active_profile(), int(card_id))

    def _restore_epub() -> None:
        try:
            if previous_did:
                mw.col.decks.select(previous_did)
        except Exception:
            pass

        def _restore() -> None:
            show_epub_in_dock(
                int(card_id),
                filename,
                section_index=int(current_section_index),
                scroll_ratio=scroll_ratio,
                offer_due_review_prompt=False,
            )
            try:
                set_read_section_index(_ADDON_DIR, _active_profile(), int(card_id), read_section_index)
            except Exception:
                pass

        QTimer.singleShot(0, _restore)

    started = start_explicit_review(
        selected_ids,
        deck_name=INCREMENTO_EPUB_REVIEW_DECK,
        preserve_order=True,
        empty_message=t("reader_epub_due_unavailable"),
        on_finished=_restore_epub,
        diagnostic_source="epub_due_review",
        diagnostic_content_kind="epub",
    )
    if not started:
        return


def _start_all_epub_review(card_id: int) -> bool:
    try:
        note = mw.col.get_note(mw.col.get_card(int(card_id)).nid)
        filename = str(note[EPUB_FILE_FIELD] or "").strip()
    except Exception:
        filename = str(_current_epub_filename or "").strip()
    if not filename:
        showInfo(t("reader_epub_reopen_failed"))
        return False

    section_index = max(0, int(_current_epub_section_index or 0))
    scroll_ratio = float(_current_epub_scroll_ratio or 0.0)
    read_section_index = get_read_section_index(
        _ADDON_DIR,
        _active_profile(),
        int(card_id),
    )
    try:
        previous_did = (mw.col.decks.current() or {}).get("id")
    except Exception:
        previous_did = None

    def _restore_epub() -> None:
        try:
            if previous_did:
                mw.col.decks.select(previous_did)
        except Exception:
            pass

        def _restore() -> None:
            show_epub_in_dock(
                int(card_id),
                filename,
                section_index=section_index,
                scroll_ratio=scroll_ratio,
                offer_due_review_prompt=False,
            )
            try:
                set_read_section_index(
                    _ADDON_DIR,
                    _active_profile(),
                    int(card_id),
                    read_section_index,
                )
            except Exception:
                pass

        QTimer.singleShot(0, _restore)

    try:
        from .media_review_dialog import start_attached_media_review
    except ImportError:
        from media_review_dialog import start_attached_media_review  # type: ignore

    return start_attached_media_review(
        addon_dir=_ADDON_DIR,
        profile=_active_profile(),
        source_card_id=int(card_id),
        media_label="EPUB",
        media_kind="epub",
        deck_name=INCREMENTO_EPUB_REVIEW_DECK,
        current_position=section_index,
        on_finished=_restore_epub,
        parent=mw,
    )


def _offer_due_review_for_epub(
    card_id: int,
    *,
    current_section_index: int | None = None,
    force: bool = False,
) -> None:
    section_index = max(
        0,
        int(current_section_index if current_section_index is not None else _current_epub_section_index),
    )
    settings = get_epub_due_review_prompt_settings(_ADDON_DIR, _active_profile(), int(card_id))
    if not force and not settings.get("enabled", True):
        return

    due_cards = get_due_epub_source_cards(
        _ADDON_DIR,
        _active_profile(),
        int(card_id),
        section_index,
    )
    if not due_cards:
        if force:
            tooltip(t("reader_epub_no_due_to_section"))
        return

    dlg = _EpubDueReviewPromptDialog(
        mw,
        due_cards=due_cards,
        settings=settings,
        current_section_index=section_index,
    )
    result = dlg.exec()
    new_enabled = dlg.offer_on_open_enabled()
    if new_enabled != bool(settings.get("enabled", True)):
        save_epub_due_review_prompt_settings(
            _ADDON_DIR,
            _active_profile(),
            int(card_id),
            enabled=new_enabled,
        )
    if result and dlg.review_requested():
        _start_due_epub_review(int(card_id), current_section_index=section_index, due_cards=due_cards)


def _check_epub_limit_before_navigation(target_page_index: int) -> bool:
    global _current_epub_limit_state
    if _current_epub_card_id is None:
        return True
    status = _current_epub_limit_status(
        int(_current_epub_card_id),
        current_section_index=_current_epub_section_index,
        current_page_index=_current_epub_page_index,
    )
    allowed_max = status.get("allowed_max_page", status.get("allowed_max_section"))
    is_blocking = bool(
        status.get("enabled")
        and status.get("enforcement_mode") in {"soft_lock", "hard_stop"}
        and not status.get("override_enabled")
        and allowed_max is not None
        and int(target_page_index) > int(allowed_max)
    )
    if not is_blocking:
        return True
    if status.get("enforcement_mode") == "soft_lock" and status.get("can_override"):
        dlg = _EpubSoftLimitDialog(
            mw,
            status=status,
            target_page_index=int(target_page_index),
        )
        if dlg.exec() and dlg.override_requested():
            _current_epub_limit_state = set_epub_daily_limit_override(
                _ADDON_DIR,
                _active_profile(),
                int(_current_epub_card_id),
                enabled=True,
                current_section_index=_current_epub_section_index,
                current_page_index=_current_epub_page_index,
            )
            _update_epub_limit_status_control()
            tooltip(t("reader_epub_limit_overridden"))
            return True
    return False


class _EpubRequestInterceptor(QWebEngineUrlRequestInterceptor):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._allowed_root: Path | None = None

    def set_allowed_root(self, root: str | Path | None) -> None:
        try:
            self._allowed_root = Path(root).resolve() if root else None
        except (OSError, RuntimeError, ValueError):
            self._allowed_root = None

    def url_is_allowed(self, url: QUrl) -> bool:
        scheme = str(url.scheme() or "").casefold()
        if scheme == "file":
            return _path_is_within_root(self._allowed_root, url.toLocalFile())
        return scheme in {"about", "blob", "data"}

    def interceptRequest(self, info) -> None:
        if not self.url_is_allowed(info.requestUrl()):
            info.block(True)


class _EpubDockPage(QWebEnginePage):
    def __init__(self, profile, parent, interceptor: _EpubRequestInterceptor):
        super().__init__(profile, parent)
        self._interceptor = interceptor
        self._bridge_nonce = ""
        self._main_document: Path | None = None

    def prepare_document_load(
        self,
        content_root: str | Path,
        document_path: str | Path,
    ) -> None:
        self._interceptor.set_allowed_root(content_root)
        try:
            candidate = Path(document_path).resolve()
            self._main_document = (
                candidate
                if _path_is_within_root(content_root, candidate)
                else None
            )
        except (OSError, RuntimeError, ValueError):
            self._main_document = None
        if self._main_document is None:
            raise ValueError("EPUB document is outside its extraction root.")
        self._bridge_nonce = secrets.token_urlsafe(24)

    def bridge_nonce(self) -> str:
        return self._bridge_nonce

    def acceptNavigationRequest(self, url, navigation_type, is_main_frame):
        if is_main_frame:
            if str(url.scheme() or "").casefold() != "file":
                return False
            try:
                if Path(url.toLocalFile()).resolve() != self._main_document:
                    return False
            except (OSError, RuntimeError, ValueError):
                return False
        return super().acceptNavigationRequest(url, navigation_type, is_main_frame)

    def javaScriptConsoleMessage(self, level, message, line, source):
        del level, line, source
        expected_prefix = (
            f"{_PYCMD_BRIDGE}{self._bridge_nonce}:"
            if self._bridge_nonce
            else ""
        )
        if (
            not expected_prefix
            or len(message) > _MAX_EPUB_BRIDGE_MESSAGE_CHARS
            or not message.startswith(expected_prefix)
        ):
            return
        msg = message[len(expected_prefix) :]
        if msg.startswith(_MSG_SELECTION_STATE):
            try:
                data = json.loads(msg[len(_MSG_SELECTION_STATE) :])
                from . import add_card_dock as _add_card_dock_mod

                _add_card_dock_mod.update_selection_state(
                    "epub",
                    has_text=bool(data.get("hasText")),
                )
            except Exception:
                pass
            return
        if msg.startswith(_MSG_FILL_FIELD):
            try:
                data = json.loads(msg[len(_MSG_FILL_FIELD) :])
                if not _epub_bridge_card_matches(data):
                    return
                _on_epub_selection(
                    int(data.get("idx", 0)),
                    str(data.get("text") or ""),
                    int(data.get("startOffset", -1) or -1),
                    int(data.get("endOffset", -1) or -1),
                )
            except Exception as exc:
                print(f"[Incremento] epub_dock fill failed: {exc}")
            return
        if msg.startswith(_MSG_HL_ADD):
            try:
                data = json.loads(msg[len(_MSG_HL_ADD) :])
                if not _epub_bridge_card_matches(data):
                    return
                add_highlight(_ADDON_DIR, _active_profile(), int(data["cardId"]), data["highlight"])
                _update_sources_panel()
                _refresh_epub_references()
                if data.get("openNote") is True:
                    _edit_current_epub_highlight_note(str(data["highlight"]["id"]))
            except Exception as exc:
                print(f"[Incremento] epub_dock highlight add failed: {exc}")
            return
        if msg.startswith(_MSG_HL_UPDATE):
            try:
                data = json.loads(msg[len(_MSG_HL_UPDATE) :])
                if not _epub_bridge_card_matches(data):
                    return
                if update_highlight(
                    _ADDON_DIR,
                    _active_profile(),
                    int(data["cardId"]),
                    data["highlight"],
                ):
                    _update_sources_panel()
                    _refresh_epub_references()
            except Exception as exc:
                print(f"[Incremento] epub_dock highlight update failed: {exc}")
            return
        if msg.startswith(_MSG_HL_DEL):
            try:
                data = json.loads(msg[len(_MSG_HL_DEL) :])
                if not _epub_bridge_card_matches(data):
                    return
                remove_highlight(_ADDON_DIR, _active_profile(), int(data["cardId"]), str(data["id"]))
                _update_sources_panel()
                _refresh_epub_references()
            except Exception as exc:
                print(f"[Incremento] epub_dock highlight remove failed: {exc}")
            return
        if msg.startswith(_MSG_HL_COLOR):
            try:
                data = json.loads(msg[len(_MSG_HL_COLOR):])
                if _epub_bridge_card_matches(data):
                    if 'color' in data:
                        _set_current_epub_mark_appearance(data, color=True)
                    else:
                        _recolor_current_epub_highlight(str(data.get('id') or ''))
            except (ValueError, TypeError):
                pass
            return
        if msg.startswith('incremento_epub_hl_style:'):
            try:
                data = json.loads(msg.split(':', 1)[1])
                if _epub_bridge_card_matches(data):
                    _set_current_epub_mark_appearance(data)
            except (ValueError, TypeError):
                pass
            return
        if msg.startswith(_MSG_HL_NOTE):
            try:
                data = json.loads(msg[len(_MSG_HL_NOTE) :])
                if _epub_bridge_card_matches(data):
                    _edit_current_epub_highlight_note(str(data.get("id") or ""))
            except Exception as exc:
                print(f"[Incremento] epub_dock highlight note failed: {exc}")
            return
        if msg.startswith('incremento_reader_coverage:'):
            try:
                data = json.loads(msg.partition(':')[2])
                tracker = getattr(_epub_dock, '_coverage_tracker', None)
                if tracker and _epub_bridge_card_matches(data) and data.get('position') == _current_epub_section_index:
                    tracker.receive(data)
            except (ValueError, TypeError):
                pass
            return
        if msg.startswith('incremento_epub_passage_status:'):
            try:
                data = json.loads(msg.partition(':')[2])
                if _epub_bridge_card_matches(data):
                    tooltip(t('reader_passage_unavailable'))
            except (ValueError, TypeError):
                pass
            return
        if msg.startswith(_MSG_PROGRESS):
            try:
                data = json.loads(msg[len(_MSG_PROGRESS) :])
                if not _epub_bridge_card_matches(data):
                    return
                _record_progress(
                    int(data.get("sectionIndex", _current_epub_section_index) or 0),
                    float(data.get("scrollRatio", 0.0) or 0.0),
                    page_index=int(data.get("pageIndex", _current_epub_page_index) or 0),
                    total_pages=int(data.get("totalPages", _current_epub_total_pages) or 0),
                    section_page=int(data.get("sectionPage", _current_epub_section_page) or 1),
                    section_pages=int(data.get("sectionPages", _current_epub_section_pages) or 1),
                )
            except Exception:
                pass
            return
        if msg.startswith(_MSG_MARK_READ):
            try:
                data = json.loads(msg[len(_MSG_MARK_READ) :])
                _set_epub_read_marker(
                    int(data.get("cardId", _current_epub_card_id or 0) or 0),
                    int(data.get("sectionIndex", _current_epub_section_index) or 0),
                    data.get("anchor"),
                )
            except Exception as exc:
                print(f"[Incremento] epub_dock read marker failed: {exc}")
            return
        if msg.startswith(_MSG_SECTION_NAV):
            try:
                data = json.loads(msg[len(_MSG_SECTION_NAV) :])
                _jump_section_boundary(int(data.get("delta", 0) or 0))
            except Exception:
                pass
            return
        if msg.startswith(_MSG_PAGE_JUMP):
            try:
                data = json.loads(msg[len(_MSG_PAGE_JUMP) :])
                if not _epub_bridge_card_matches(data):
                    return
                _jump_to_epub_page_location(
                    int(data.get("sectionIndex", 0) or 0),
                    int(data.get("sectionPage", 1) or 1),
                    int(data.get("sectionPages", 1) or 1),
                    int(data.get("pageIndex", 0) or 0),
                )
            except Exception:
                pass
            return
        if msg.startswith(_MSG_OPEN_LINK):
            try:
                data = json.loads(msg[len(_MSG_OPEN_LINK) :])
                if not _epub_bridge_card_matches(data):
                    return
                href = str(data.get("href") or "")
                if "sourceScrollRatio" in data:
                    _open_epub_reader_link(
                        href,
                        source_scroll_ratio=data.get("sourceScrollRatio"),
                    )
                else:
                    _open_epub_reader_link(href)
            except Exception:
                pass
            return
        if msg.startswith(_MSG_SNAPSHOT):
            try:
                data = json.loads(msg[len(_MSG_SNAPSHOT) :])
                if not _epub_bridge_card_matches(data):
                    return
            except Exception:
                return
            QTimer.singleShot(0, lambda m=msg: _handle_epub_snapshot(m))


def _epub_bridge_card_matches(data: object) -> bool:
    if not isinstance(data, dict) or _current_epub_card_id is None:
        return False
    try:
        return int(data.get("cardId") or 0) == int(_current_epub_card_id)
    except (TypeError, ValueError):
        return False


def _build_page_script(
    *,
    card_id: int,
    section_index: int,
    scroll_ratio: float,
    text_scale: float,
    read_anchor: dict | None,
    focus_offset: int,
    search_query: str,
    highlights: list[dict],
    bridge_nonce: str,
    clickable_links: bool = False,
    link_fragment: str = "",
    highlight_color: str = "yellow",
    default_highlight_color: str = "yellow",
    annotation_style: str = "highlight",
    sections: list[dict] | None = None,
    appearance: str = "original",
    passage: dict | None = None,
    track_coverage: bool = True,
    preserve_layout: bool = False,
) -> str:
    try:
        from .epub_passages import EPUB_PASSAGE_SCRIPT
    except (ImportError, KeyError):
        from frontend.epub_passages import EPUB_PASSAGE_SCRIPT
    sections = _current_sections() if sections is None else sections
    section_lengths = [max(1, len(str(section.get("text") or ""))) for section in sections]
    try:
        resolved_highlight_color = normalize_highlight_color(highlight_color)
    except ValueError:
        resolved_highlight_color = "yellow"
    try:
        default_highlight_color = normalize_highlight_color(default_highlight_color)
    except ValueError:
        default_highlight_color = 'yellow'
    state = {
        "cardId": int(card_id),
        "passage": passage if isinstance(passage, dict) else {},
        "trackCoverage": bool(track_coverage),
        "appearance": appearance if appearance in ("original", "dark", "night") else "original",
        "sectionIndex": int(section_index),
        "scrollRatio": max(0.0, min(float(scroll_ratio), 1.0)),
        "textScale": max(0.7, min(float(text_scale), 2.2)),
        "preserveLayout": bool(preserve_layout),
        "readAnchor": read_anchor if isinstance(read_anchor, dict) else None,
        "autoHighlightOnExtract": configured_highlight_when_extracting(),
        "focusOffset": int(focus_offset),
        "searchQuery": str(search_query or ""),
        "highlights": highlights,
        "sectionLengths": section_lengths,
        "clickableLinks": bool(clickable_links),
        "linkFragment": str(link_fragment or "")[:1024],
        "highlightColor": resolved_highlight_color,
        "defaultHighlightColor": default_highlight_color,
        "annotationStyle": annotation_style if annotation_style in (
            'highlight', 'underline', 'squiggly', 'dashed', 'dotted', 'strikeout') else 'highlight',
        "styleLabels": {style: t(f'reader_style_{style}') for style in (
            'highlight', 'underline', 'squiggly', 'dashed', 'dotted', 'strikeout')},
        "colorLabels": {color: t(f'reader_color_{color}') for color in _EPUB_HIGHLIGHT_COLORS},
        "locale": get_locale(),
        "messages": {
            "markSelection": t("reader_mark_selection"),
            "addNote": t("reader_add_note"),
            "addHighlightNote": t("reader_add_highlight_note"),
            "editHighlightNote": t("reader_edit_highlight_note"),
            "deleteHighlight": t("reader_delete_highlight"),
            "resizeHighlight": t("reader_highlight_actions"),
            "highlightActions": t("reader_highlight_actions"),
            "changeColor": t("reader_epub_change_highlight_color"),
            "style": t("reader_annotation_style"),
            "appearance": t("reader_annotation_appearance"),
            "chooseColor": t("reader_choose_annotation_color"),
            "moreColors": t("reader_more_colors"),
            "stoppedAt": t("reader_stopped_at", text="{text}"),
            "stoppingPoint": t("reader_stopping_point"),
            "readMarker": t("reader_read_marker"),
        },
    }
    return f"""
    (function() {{
      const STATE = {json.dumps(state)};
      document.documentElement.lang = STATE.locale;
      const BRIDGE = {json.dumps(_PYCMD_BRIDGE)} + {json.dumps(str(bridge_nonce))} + ':';
      const HIGHLIGHT_COLORS = {json.dumps(tuple(_EPUB_HIGHLIGHT_COLORS))};
      const HIGHLIGHT_DATA = new Map();
      const SOLID_COLORS = {json.dumps(_EPUB_HIGHLIGHT_COLORS)};
      function normalizeAnnotationStyle(value) {{
        return Object.prototype.hasOwnProperty.call(STATE.styleLabels, value) ? value : 'highlight';
      }}
      function applyHighlightStyle(node, value, color) {{
        const style = normalizeAnnotationStyle(value);
        color = normalizeHighlightColor(color) || 'yellow';
        const solid = SOLID_COLORS[color] || color;
        node.dataset.style = style;
        node.dataset.color = color;
        node.style.backgroundColor = style !== 'highlight' ? 'transparent' : color.charAt(0) === '#'
          ? 'rgba(' + [1,3,5].map(i => parseInt(color.slice(i,i+2),16)).join(',') + ',0.42)' : '';
        node.style.textDecorationLine = style === 'highlight' ? 'none' : style === 'strikeout' ? 'line-through' : 'underline';
        node.style.textDecorationStyle = style === 'squiggly' ? 'wavy'
          : ['dashed','dotted'].includes(style) ? style : 'solid';
        node.style.textDecorationColor = solid;
        node.style.textDecorationThickness = '1.5px';
        node.style.textUnderlineOffset = '0.14em';
        node.style.textDecorationSkipInk = 'none';
      }}
      function normalizeHighlightColor(value) {{
        const color = String(value || '').trim().toLowerCase();
        if (HIGHLIGHT_COLORS.indexOf(color) >= 0) return color;
        if (/^#[0-9a-f]{{3}}$/.test(color)) return '#' + color.slice(1).split('').map(c => c + c).join('');
        return /^#[0-9a-f]{{6}}$/.test(color) ? color : null;
      }}
      function send(msg) {{
        console.log(BRIDGE + msg);
      }}
      function normText(text) {{
        return String(text || '').replace(/\\s+/g, ' ').trim();
      }}
      function ensureStyle() {{
        if (document.getElementById('incremento-epub-style')) return;
        const style = document.createElement('style');
        style.id = 'incremento-epub-style';
        style.textContent = `
          html.incremento-epub-scaled {{
            overflow-x: hidden !important;
          }}
          html.incremento-epub-scaled body {{
            font-size: var(--incremento-epub-font-size, 100%) !important;
            box-sizing: border-box !important;
            min-width: 0 !important;
            max-width: 100% !important;
            width: auto !important;
            margin-left: 0 !important;
            margin-right: 0 !important;
            padding-left: max(24px, env(safe-area-inset-left)) !important;
            padding-right: max(36px, env(safe-area-inset-right)) !important;
            overflow-x: hidden !important;
            overflow-wrap: break-word;
            word-break: normal;
          }}
          html.incremento-epub-scaled body * {{
            box-sizing: border-box !important;
            max-width: 100% !important;
          }}
          html.incremento-epub-scaled img,
          html.incremento-epub-scaled svg,
          html.incremento-epub-scaled video,
          html.incremento-epub-scaled canvas,
          html.incremento-epub-scaled table {{
            max-width: 100% !important;
            height: auto !important;
          }}
          html.incremento-epub-scaled h1,
          html.incremento-epub-scaled h2,
          html.incremento-epub-scaled h3,
          html.incremento-epub-scaled h4,
          html.incremento-epub-scaled h5,
          html.incremento-epub-scaled h6,
          html.incremento-epub-scaled p,
          html.incremento-epub-scaled li,
          html.incremento-epub-scaled blockquote {{
            white-space: normal !important;
          }}
          html.incremento-epub-scaled pre {{
            white-space: pre-wrap !important;
          }}
          html:not(.incremento-epub-links-enabled) a[href] {{
            pointer-events: none !important;
            cursor: text !important;
          }}
          html.incremento-epub-links-enabled a[href] {{
            cursor: pointer !important;
            text-decoration: underline !important;
            text-decoration-color: rgba(96, 165, 250, 0.82) !important;
            text-decoration-thickness: 1px !important;
          }}
          span.incremento-epub-highlight {{
            background: rgba(255, 225, 120, 0.75);
            border-radius: 2px;
            cursor: pointer;
          }}
          span.incremento-epub-highlight[data-color="yellow"] {{ background: rgba(255,220,0,0.45); }}
          span.incremento-epub-highlight[data-color="green"] {{ background: rgba(0,200,80,0.4); }}
          span.incremento-epub-highlight[data-color="blue"] {{ background: rgba(30,144,255,0.4); }}
          span.incremento-epub-highlight[data-color="pink"] {{ background: rgba(255,80,140,0.4); }}
          span.incremento-epub-highlight[data-color="aqua"] {{ background: rgba(45,212,191,0.42); }}
          span.incremento-epub-highlight[data-color="orange"] {{ background: rgba(251,146,60,0.42); }}
          span.incremento-epub-highlight[data-color="red"] {{ background: rgba(248,113,113,0.42); }}
          span.incremento-epub-highlight[data-color="purple"] {{ background: rgba(168,85,247,0.4); }}
          span.incremento-epub-highlight[data-note-present="1"] {{
            box-shadow: inset 0 -1px 0 rgba(37, 99, 235, 0.55);
          }}
          #incremento-epub-highlight-actions,
          #incremento-epub-selection-actions {{
            position: absolute;
            z-index: 2147483200;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px;
            border-radius: 999px;
            background: rgba(20, 24, 31, 0.96);
            border: 1px solid rgba(255,255,255,0.14);
            box-shadow: 0 10px 24px rgba(0,0,0,0.28);
          }}
          #incremento-epub-selection-actions {{
            border-radius: 8px;
            user-select: none;
          }}
          #incremento-epub-selection-actions[hidden] {{ display: none; }}
          #incremento-epub-selection-actions button {{
            display: grid;
            place-items: center;
            width: 32px;
            height: 32px;
            padding: 0;
            border: 1px solid #94a3b8;
            border-radius: 6px;
            background: #1e293b;
            color: white;
            cursor: pointer;
          }}
          #incremento-epub-selection-actions svg {{ width: 21px; height: 21px; }}
          #incremento-epub-annotation-palette button:focus-visible {{
            outline: 2px solid #fff;
            outline-offset: 2px;
          }}
          #incremento-epub-highlight-actions button {{
            width: 24px;
            height: 24px;
            border: none;
            border-radius: 999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            padding: 0;
          }}
          #incremento-epub-highlight-actions button svg {{
            width: 13px;
            height: 13px;
            display: block;
          }}
          #incremento-epub-highlight-note-btn {{
            background: rgba(55, 65, 81, 0.94);
            color: #f8fafc;
          }}
          #incremento-epub-highlight-note-btn[data-has-note="1"] {{
            background: rgba(37, 99, 235, 0.96);
            color: #eff6ff;
            box-shadow: 0 0 0 1px rgba(191, 219, 254, 0.22);
          }}
          #incremento-epub-highlight-delete-btn {{
            background: rgba(127, 29, 29, 0.96);
            color: #fee2e2;
          }}
          #incremento-epub-highlight-resize-btn {{
            background: rgba(3, 105, 161, 0.96);
            color: #e0f2fe;
          }}
          .incremento-epub-resize-handle,
          .incremento-epub-selection-resize-handle {{
            position: absolute;
            z-index: 2147483300;
            width: 28px;
            height: 30px;
            margin: 0;
            padding: 0;
            border: 0;
            background: transparent;
            cursor: ew-resize;
            touch-action: none;
          }}
          .incremento-epub-resize-handle::before,
          .incremento-epub-selection-resize-handle::before {{
            content: '';
            position: absolute;
            left: 13px;
            width: 2px;
            height: 14px;
            border-radius: 2px;
            background: rgb(14, 116, 144);
            box-shadow: 0 0 0 1px rgba(255,255,255,0.78);
          }}
          .incremento-epub-resize-handle::after,
          .incremento-epub-selection-resize-handle::after {{
            content: '';
            position: absolute;
            left: 7px;
            width: 14px;
            height: 14px;
            border-radius: 50%;
            border: 2px solid #fff;
            box-sizing: border-box;
            background: rgb(14, 116, 144);
            box-shadow: 0 1px 4px rgba(0,0,0,0.45);
          }}
          .incremento-epub-resize-handle[data-endpoint="start"]::before,
          .incremento-epub-selection-resize-handle[data-endpoint="start"]::before {{ top: 14px; }}
          .incremento-epub-resize-handle[data-endpoint="start"]::after,
          .incremento-epub-selection-resize-handle[data-endpoint="start"]::after {{ top: 1px; }}
          .incremento-epub-resize-handle[data-endpoint="end"]::before,
          .incremento-epub-selection-resize-handle[data-endpoint="end"]::before {{ top: 0; }}
          .incremento-epub-resize-handle[data-endpoint="end"]::after,
          .incremento-epub-selection-resize-handle[data-endpoint="end"]::after {{ top: 14px; }}
          #incremento-epub-read-marker {{
            position: absolute;
            z-index: 2147483000;
            display: inline-flex;
            align-items: center;
            gap: 10px;
            padding: 10px 12px 10px 10px;
            border-radius: 14px;
            background: linear-gradient(135deg, rgba(8,145,178,0.96), rgba(14,116,144,0.96));
            color: #ecfeff;
            font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            font-size: 12px;
            font-weight: 800;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            border: 1px solid rgba(103,232,249,0.6);
            box-shadow: 0 10px 24px rgba(0,0,0,0.28);
            pointer-events: none;
          }}
          #incremento-epub-read-marker .incremento-epub-read-marker-arrow {{
            font-size: 26px;
            line-height: 1;
          }}
        `;
        document.head.appendChild(style);
      }}
      window.incrementoSetEpubAppearance = function(mode) {{
        mode = ['original', 'dark', 'night'].includes(mode) ? mode : 'original';
        const old = document.getElementById('incremento-epub-appearance');
        if (old) old.remove();
        if (mode === 'original') return;
        const style = document.createElement('style');
        style.id = 'incremento-epub-appearance';
        const background = mode === 'night' ? '#15120f' : '#1e1e1e';
        const foreground = mode === 'night' ? '#d9c7a4' : '#dedede';
        style.textContent = 'html,body {{background:' + background + '!important;color:' + foreground + '!important}}'
          + 'body :not(img):not(svg):not(svg *):not(a):not(a *):not(.incremento-epub-highlight)'
          + ':not([id^="incremento-"]):not([id^="incremento-"] *)'
          + '{{background-color:transparent!important;color:inherit!important}}'
          + 'a {{color:#8ab4f8!important}}';
        document.head.appendChild(style);
      }};
      window.incrementoSetEpubAppearance(STATE.appearance);
      function applyTextScale(scale) {{
        const clamped = Math.max(0.7, Math.min(Number(scale) || 1, 2.2));
        if (STATE.preserveLayout) {{
          document.documentElement.classList.remove('incremento-epub-scaled');
          if (!STATE.snapshotBaseZoom) {{
            STATE.snapshotBaseZoom = parseFloat(window.getComputedStyle(document.documentElement).zoom) || 1;
          }}
          document.documentElement.style.zoom = String(STATE.snapshotBaseZoom * clamped);
          window._incrementoEpubTextScale = clamped;
          return;
        }}
        document.documentElement.classList.add('incremento-epub-scaled');
        document.documentElement.style.setProperty(
          '--incremento-epub-font-size',
          (clamped * 100).toFixed(0) + '%'
        );
        window._incrementoEpubTextScale = clamped;
      }}
      window.incrementoSetEpubTextScale = applyTextScale;
      function applyClickableLinks(value) {{
        STATE.clickableLinks = !!value;
        document.documentElement.classList.toggle(
          'incremento-epub-links-enabled',
          STATE.clickableLinks
        );
      }}
      window.incrementoSetEpubClickableLinks = function(value) {{
        applyClickableLinks(value);
      }};
      window.incrementoOpenEpubAnchor = function(fragment) {{
        const value = String(fragment || '');
        if (!value) {{
          window.scrollTo(0, 0);
          setTimeout(reportProgress, 40);
          return true;
        }}
        const byId = document.getElementById(value);
        const named = document.getElementsByName ? document.getElementsByName(value) : [];
        const target = byId || (named && named.length ? named[0] : null);
        if (!target || !target.scrollIntoView) return false;
        target.scrollIntoView({{ block: 'start' }});
        setTimeout(reportProgress, 40);
        return true;
      }};
      function textNodes() {{
        const root = document.body || document.documentElement;
        if (!root) return [];
        const walker = document.createTreeWalker(
          root,
          NodeFilter.SHOW_TEXT,
          {{
            acceptNode(node) {{
              if (!node.nodeValue || !node.nodeValue.length) return NodeFilter.FILTER_REJECT;
              const parent = node.parentElement;
              if (!parent) return NodeFilter.FILTER_REJECT;
              if (/^(SCRIPT|STYLE|NOSCRIPT)$/i.test(parent.tagName || '')) return NodeFilter.FILTER_REJECT;
              if (parent.closest && parent.closest('#incremento-epub-read-marker')) return NodeFilter.FILTER_REJECT;
              if (parent.closest && parent.closest('#incremento-epub-highlight-actions')) return NodeFilter.FILTER_REJECT;
              if (parent.closest && parent.closest('#incremento-epub-selection-actions')) return NodeFilter.FILTER_REJECT;
              if (parent.closest && parent.closest('#incremento-epub-annotation-palette')) return NodeFilter.FILTER_REJECT;
              if (parent.closest && parent.closest('.incremento-epub-resize-handle')) return NodeFilter.FILTER_REJECT;
              if (parent.closest && parent.closest('.incremento-epub-selection-resize-handle')) return NodeFilter.FILTER_REJECT;
              return NodeFilter.FILTER_ACCEPT;
            }},
          }}
        );
        const nodes = [];
        while (walker.nextNode()) {{
          nodes.push(walker.currentNode);
        }}
        return nodes;
      }}
      function pointFromOffset(target, preferNext = false) {{
        let remain = Math.max(0, Number(target) || 0);
        const nodes = textNodes();
        for (const node of nodes) {{
          const len = node.nodeValue.length;
          if (remain < len || (!preferNext && remain === len)) {{
            return {{ node, offset: remain }};
          }}
          remain -= len;
        }}
        if (nodes.length) {{
          const last = nodes[nodes.length - 1];
          return {{ node: last, offset: last.nodeValue.length }};
        }}
        return null;
      }}
      function offsetFromPoint(node, offset) {{
        let total = 0;
        for (const textNode of textNodes()) {{
          if (textNode === node) {{
            return total + Math.max(0, Math.min(Number(offset) || 0, textNode.nodeValue.length));
          }}
          total += textNode.nodeValue.length;
        }}
        return total;
      }}
      {EPUB_PASSAGE_SCRIPT}
      function unwrapHighlightNode(node) {{
        if (!node || !node.parentNode) return;
        while (node.firstChild) {{
          node.parentNode.insertBefore(node.firstChild, node);
        }}
        node.remove();
      }}
      function unwrapHighlight(node) {{
        if (!node) return;
        const id = String(node.dataset.id || '');
        highlightNodesById(id).forEach(unwrapHighlightNode);
        HIGHLIGHT_DATA.delete(id);
      }}
      function iconSvg(kind) {{
        // XHTML innerHTML needs an explicit SVG namespace to render the icons.
        if (kind === 'mark') {{
          return (
            '<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true" viewBox="0 0 24 24">' +
            '<path d="M5 14 16 3l5 5-11 11H5v-5Zm2-2 5 5M3 22h18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>' +
            '</svg>'
          );
        }}
        if (kind === 'delete') {{
          return (
            '<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true" viewBox="0 0 16 16">' +
            '<path d="M4.2 4.2l7.6 7.6M11.8 4.2l-7.6 7.6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>' +
            '</svg>'
          );
        }}
        if (kind === 'resize') {{
          return (
            '<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true" viewBox="0 0 16 16">' +
            '<path d="M2.5 8h11M2.5 8l2.4-2.4M2.5 8l2.4 2.4M13.5 8l-2.4-2.4M13.5 8l-2.4 2.4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>' +
            '</svg>'
          );
        }}
        return (
          '<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true" viewBox="0 0 16 16">' +
          '<path d="M3 2.5h6.5L13 6v7a.5.5 0 0 1-.5.5h-9A.5.5 0 0 1 3 13z" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/>' +
          '<path d="M9.5 2.5V6H13" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/>' +
          '<path d="M5.2 8.1h5.2M5.2 10.2h4" fill="none" stroke="currentColor" stroke-width="1.1" stroke-linecap="round"/>' +
          '</svg>'
        );
      }}
      function removeHighlightActionMenu() {{
        const existing = document.getElementById('incremento-epub-highlight-actions');
        if (existing && existing.parentNode) {{
          existing.parentNode.removeChild(existing);
        }}
        window._incrementoEpubHighlightActionTarget = null;
      }}
      function positionHighlightActionMenu(rect, menu) {{
        const menuWidth = menu.offsetWidth || 58;
        const menuHeight = menu.offsetHeight || 32;
        const left = Math.min(
          window.scrollX + window.innerWidth - menuWidth - 8,
          Math.max(window.scrollX + 8, window.scrollX + rect.right - menuWidth)
        );
        const preferredTop = window.scrollY + rect.top - menuHeight - 10;
        const fallbackTop = window.scrollY + rect.bottom + 8;
        const top = preferredTop > window.scrollY + 8 ? preferredTop : fallbackTop;
        menu.style.left = Math.round(left) + 'px';
        menu.style.top = Math.round(top) + 'px';
      }}
      function syncHighlightActionMenu(target) {{
        const menu = document.getElementById('incremento-epub-highlight-actions');
        if (!menu || !target) return;
        const noteButton = document.getElementById('incremento-epub-highlight-note-btn');
        const resizeButton = document.getElementById('incremento-epub-highlight-resize-btn');
        const deleteButton = document.getElementById('incremento-epub-highlight-delete-btn');
        const hasNote = target.dataset.notePresent === '1';
        if (noteButton) {{
          noteButton.dataset.hasNote = hasNote ? '1' : '0';
          noteButton.title = hasNote ? STATE.messages.editHighlightNote : STATE.messages.addHighlightNote;
          noteButton.setAttribute('aria-label', noteButton.title);
        }}
        if (deleteButton) {{
          deleteButton.title = STATE.messages.deleteHighlight;
          deleteButton.setAttribute('aria-label', STATE.messages.deleteHighlight);
        }}
        if (resizeButton) {{
          resizeButton.title = STATE.messages.resizeHighlight;
          resizeButton.setAttribute('aria-label', STATE.messages.resizeHighlight);
        }}
        positionHighlightActionMenu(target.getBoundingClientRect(), menu);
      }}
      function updateHighlightNodeNote(target, note, noteHtml) {{
        if (!target) return;
        const trimmed = String(note || '').trim();
        target.dataset.note = String(note || '');
        target.dataset.notePresent = trimmed || String(noteHtml || '').includes('<img ') ? '1' : '0';
        target.title = trimmed || STATE.messages.highlightActions;
      }}
      function openHighlightActionMenu(target) {{
        if (!target) return;
        let menu = document.getElementById('incremento-epub-highlight-actions');
        if (!menu) {{
          menu = document.createElement('div');
          menu.id = 'incremento-epub-highlight-actions';
          const noteButton = document.createElement('button');
          noteButton.type = 'button';
          noteButton.id = 'incremento-epub-highlight-note-btn';
          noteButton.innerHTML = iconSvg('note');
          noteButton.addEventListener('click', function(event) {{
            event.preventDefault();
            event.stopPropagation();
            const currentTarget = window._incrementoEpubHighlightActionTarget;
            if (!currentTarget) return;
            send('incremento_epub_hl_note:' + JSON.stringify({{
              cardId: STATE.cardId,
              id: String(currentTarget.dataset.id || ''),
            }}));
            removeHighlightActionMenu();
          }});
          const resizeButton = document.createElement('button');
          resizeButton.type = 'button';
          resizeButton.id = 'incremento-epub-highlight-resize-btn';
          resizeButton.innerHTML = iconSvg('resize');
          resizeButton.addEventListener('click', function(event) {{
            event.preventDefault();
            event.stopPropagation();
            const currentTarget = window._incrementoEpubHighlightActionTarget;
            if (!currentTarget) return;
            resizeHighlightRange(currentTarget);
            removeHighlightActionMenu();
          }});
          const deleteButton = document.createElement('button');
          deleteButton.type = 'button';
          deleteButton.id = 'incremento-epub-highlight-delete-btn';
          deleteButton.innerHTML = iconSvg('delete');
          deleteButton.addEventListener('click', function(event) {{
            event.preventDefault();
            event.stopPropagation();
            const currentTarget = window._incrementoEpubHighlightActionTarget;
            if (!currentTarget) return;
            const id = String(currentTarget.dataset.id || '');
            if (window._incrementoEpubHighlightResize
                && window._incrementoEpubHighlightResize.highlight.id === id) {{
              removeHighlightResizeHandles();
            }}
            unwrapHighlight(currentTarget);
            removeHighlightActionMenu();
            send('incremento_epub_hl_del:' + JSON.stringify({{ cardId: STATE.cardId, id }}));
          }});
          const colorButton = document.createElement('button');
          colorButton.type = 'button';
          colorButton.id = 'incremento-epub-highlight-color-btn';
          colorButton.textContent = '●';
          colorButton.title = STATE.messages.changeColor;
          colorButton.setAttribute('aria-label', STATE.messages.changeColor);
          colorButton.addEventListener('click', function(event) {{
            event.preventDefault();
            event.stopPropagation();
            const current = window._incrementoEpubHighlightActionTarget;
            if (current) send('incremento_epub_hl_color:' + JSON.stringify({{
              cardId: STATE.cardId, id: String(current.dataset.id || ''),
            }}));
            removeHighlightActionMenu();
          }});
          const styleButton = document.createElement('button');
          styleButton.type = 'button';
          styleButton.textContent = 'Aa';
          styleButton.title = STATE.messages.style;
          styleButton.setAttribute('aria-label', STATE.messages.style);
          styleButton.setAttribute('aria-haspopup', 'dialog');
          styleButton.addEventListener('click', function(event) {{
            event.preventDefault();
            event.stopPropagation();
            const current = window._incrementoEpubHighlightActionTarget;
            if (current) showAnnotationStylePalette(current);
          }});
          menu.appendChild(styleButton);
          menu.appendChild(colorButton);
          menu.appendChild(noteButton);
          menu.appendChild(resizeButton);
          menu.appendChild(deleteButton);
          document.body.appendChild(menu);
        }}
        window._incrementoEpubHighlightActionTarget = target;
        syncHighlightActionMenu(target);
      }}
      window.incrementoUpdateEpubHighlightColor = function(id, value) {{
        const color = normalizeHighlightColor(value);
        if (!color) return false;
        const stored = HIGHLIGHT_DATA.get(String(id));
        if (stored) stored.color = color;
        highlightNodesById(id).forEach(function(node) {{
          applyHighlightStyle(node, node.dataset.style, color);
        }});
        const resize = window._incrementoEpubHighlightResize;
        if (resize && resize.highlight.id === id) {{
          resize.highlight.color = color;
          resize.original.color = color;
        }}
        return true;
      }};
      window.incrementoUpdateEpubHighlightStyle = function(id, value) {{
        const style = normalizeAnnotationStyle(value);
        const stored = HIGHLIGHT_DATA.get(String(id));
        if (!stored) return false;
        stored.style = style;
        highlightNodesById(id).forEach(node => applyHighlightStyle(node, style, node.dataset.color));
        const resize = window._incrementoEpubHighlightResize;
        if (resize && resize.highlight.id === id) {{
          resize.highlight.style = style;
          resize.original.style = style;
        }}
        return true;
      }};
      let paletteEvents = null;
      function removeAnnotationStylePalette() {{
        if (paletteEvents) paletteEvents.abort();
        paletteEvents = null;
        const old = document.getElementById('incremento-epub-annotation-palette');
        if (old) old.remove();
      }}
      function showAnnotationStylePalette(target) {{
        removeAnnotationStylePalette();
        const id = String(target.dataset.id || '');
        const rect = target.getBoundingClientRect();
        const palette = document.createElement('div');
        palette.id = 'incremento-epub-annotation-palette';
        palette.setAttribute('role', 'dialog');
        palette.setAttribute('aria-label', STATE.messages.appearance);
        palette.style.cssText = 'position:fixed;z-index:2147483300;width:248px;max-width:calc(100vw - 16px);'
          + 'max-height:calc(100vh - 16px);overflow-y:auto;box-sizing:border-box;padding:10px;border-radius:10px;'
          + 'background:#1f2937;color:#f9fafb;border:1px solid #64748b;box-shadow:0 4px 16px #0005;'
          + 'font:12px system-ui,sans-serif';
        const heading = document.createElement('div');
        heading.textContent = STATE.messages.style;
        heading.style.marginBottom = '6px';
        palette.appendChild(heading);
        const grid = document.createElement('div');
        grid.setAttribute('role', 'group');
        grid.setAttribute('aria-label', STATE.messages.style);
        grid.style.cssText = 'display:grid;grid-template-columns:1fr 1fr;gap:4px;margin-bottom:10px';
        const choices = [];
        function refresh() {{
          const stored = HIGHLIGHT_DATA.get(id);
          choices.forEach(function(button) {{
            const active = button.dataset.style === normalizeAnnotationStyle(stored && stored.style);
            button.setAttribute('aria-pressed', String(active));
            button.style.background = active ? '#334155' : 'transparent';
            button.style.borderColor = active ? '#93c5fd' : '#64748b';
          }});
        }}
        Object.keys(STATE.styleLabels).forEach(function(style) {{
          const button = document.createElement('button');
          button.type = 'button';
          button.dataset.style = style;
          button.setAttribute('aria-label', STATE.styleLabels[style]);
          button.style.cssText = 'display:flex;align-items:center;gap:6px;min-height:34px;padding:5px 6px;'
            + 'font:inherit;color:inherit;border:1px solid #64748b;border-radius:5px;cursor:pointer';
          const sample = document.createElement('span');
          sample.textContent = 'Aa';
          sample.setAttribute('aria-hidden', 'true');
          sample.style.cssText = 'font-size:16px;line-height:22px';
          applyHighlightStyle(sample, style, target.dataset.color);
          if (style === 'highlight') {{
            sample.style.color = '#111827';
            sample.style.backgroundColor = SOLID_COLORS[target.dataset.color] || target.dataset.color;
          }}
          button.appendChild(sample);
          button.appendChild(document.createTextNode(STATE.styleLabels[style]));
          button.addEventListener('click', function() {{
            window.incrementoUpdateEpubHighlightStyle(id, style);
            send('incremento_epub_hl_style:' + JSON.stringify({{cardId: STATE.cardId, id, style}}));
            refresh();
          }});
          choices.push(button);
          grid.appendChild(button);
        }});
        palette.appendChild(grid);
        const colorHeading = document.createElement('div');
        colorHeading.textContent = STATE.messages.chooseColor;
        colorHeading.style.marginBottom = '8px';
        palette.appendChild(colorHeading);
        const colors = document.createElement('div');
        colors.style.cssText = 'display:flex;flex-wrap:wrap;gap:4px';
        HIGHLIGHT_COLORS.forEach(function(color) {{
          const button = document.createElement('button');
          button.type = 'button';
          button.title = STATE.colorLabels[color];
          button.setAttribute('aria-label', STATE.colorLabels[color]);
          button.style.cssText = 'width:24px;height:24px;padding:0;border:1px solid #ffffff99;border-radius:50%;cursor:pointer';
          button.style.background = SOLID_COLORS[color];
          const current = HIGHLIGHT_DATA.get(id);
          button.textContent = current && current.color === color ? '✓' : '';
          button.setAttribute('aria-pressed', String(!!current && current.color === color));
          button.addEventListener('click', function() {{
            window.incrementoUpdateEpubHighlightColor(id, color);
            send('incremento_epub_hl_color:' + JSON.stringify({{cardId: STATE.cardId, id, color}}));
            removeAnnotationStylePalette();
          }});
          colors.appendChild(button);
        }});
        palette.appendChild(colors);
        const custom = document.createElement('button');
        custom.type = 'button';
        custom.textContent = STATE.messages.moreColors;
        custom.style.cssText = 'margin-top:8px;padding:2px 6px;background:transparent;'
          + 'color:inherit;border:1px solid #94a3b8;border-radius:4px;cursor:pointer;font:inherit';
        custom.addEventListener('click', function() {{
          send('incremento_epub_hl_color:' + JSON.stringify({{cardId: STATE.cardId, id}}));
          removeAnnotationStylePalette();
        }});
        palette.appendChild(custom);
        document.body.appendChild(palette);
        refresh();
        const box = palette.getBoundingClientRect();
        palette.style.left = Math.max(8, Math.min(rect.left, window.innerWidth - box.width - 8)) + 'px';
        palette.style.top = Math.max(8, Math.min(rect.bottom + 12, window.innerHeight - box.height - 8)) + 'px';
        const restore = document.activeElement;
        (grid.querySelector('[aria-pressed="true"]') || choices[0]).focus({{preventScroll:true}});
        paletteEvents = new AbortController();
        const options = {{signal: paletteEvents.signal}};
        document.addEventListener('pointerdown', function(event) {{
          if (!palette.contains(event.target)) removeAnnotationStylePalette();
        }}, {{...options, capture:true}});
        document.addEventListener('keydown', function(event) {{
          if (event.key === 'Escape') {{
            event.preventDefault();
            event.stopPropagation();
            removeAnnotationStylePalette();
            if (restore && restore.isConnected) restore.focus({{preventScroll:true}});
          }}
        }}, options);
        window.addEventListener('resize', removeAnnotationStylePalette, options);
        window.addEventListener('scroll', removeAnnotationStylePalette, {{...options, capture:true}});
      }}
      window.incrementoUpdateEpubHighlightNote = function(id, note, noteHtml) {{
        const stored = HIGHLIGHT_DATA.get(String(id));
        if (stored) stored.note = String(note || '');
        if (stored) stored.note_html = String(noteHtml || '');
        const targets = highlightNodesById(id);
        targets.forEach(function(target) {{ updateHighlightNodeNote(target, note, noteHtml); }});
        const target = window._incrementoEpubHighlightActionTarget;
        if (target && targets.indexOf(target) >= 0) {{
          syncHighlightActionMenu(target);
        }}
      }};
      function applyHighlight(hl) {{
        const startOffset = Math.max(0, Number(hl.startOffset) || 0);
        const endOffset = Math.max(0, Number(hl.endOffset) || 0);
        if (endOffset <= startOffset) return false;
        const color = normalizeHighlightColor(hl.color) || 'yellow';
        let offset = 0;
        let firstWrapper = null;
        // Wrap text runs in place. Extracting one cross-paragraph range clones
        // block elements into an inline span, reflowing text and hiding its tint.
        for (const node of textNodes()) {{
          const length = node.nodeValue.length;
          const localStart = Math.max(0, startOffset - offset);
          const localEnd = Math.min(length, endOffset - offset);
          offset += length;
          if (localEnd <= localStart) continue;
          const range = document.createRange();
          range.setStart(node, localStart);
          range.setEnd(node, localEnd);
          const wrapper = document.createElement('span');
          wrapper.className = 'incremento-epub-highlight';
          wrapper.dataset.id = String(hl.id || '');
          wrapper.dataset.startOffset = String(startOffset);
          wrapper.dataset.endOffset = String(endOffset);
          applyHighlightStyle(wrapper, hl.style, color);
          updateHighlightNodeNote(wrapper, hl.note || '', hl.note_html || '');
          wrapper.appendChild(range.extractContents());
          range.insertNode(wrapper);
          if (!firstWrapper) firstWrapper = wrapper;
          if (offset >= endOffset) break;
        }}
        if (firstWrapper) HIGHLIGHT_DATA.set(String(hl.id || ''), Object.assign({{}}, hl));
        return firstWrapper || false;
      }}
      function selectionMeta() {{
        const sel = window.getSelection ? window.getSelection() : null;
        if (!sel || !sel.rangeCount) return null;
        const range = sel.getRangeAt(0);
        if (range.collapsed) return null;
        const text = normText(sel.toString());
        if (!text) return null;
        return {{
          text,
          startOffset: offsetFromPoint(range.startContainer, range.startOffset),
          endOffset: offsetFromPoint(range.endContainer, range.endOffset),
        }};
      }}
      function rangeRect(range) {{
        if (!range) return null;
        const rects = Array.from(range.getClientRects()).filter(function(rect) {{
          return rect && rect.width >= 0 && rect.height > 0;
        }});
        return rects.length ? rects[rects.length - 1] : null;
      }}
      function rectForOffset(offset) {{
        const point = pointFromOffset(offset, true);
        if (!point || !point.node) return null;
        const len = point.node.nodeValue.length;
        const startOffset = Math.max(0, Math.min(point.offset, len));
        const endOffset = Math.max(startOffset, Math.min(startOffset + 1, len));
        const range = document.createRange();
        range.setStart(point.node, startOffset);
        range.setEnd(point.node, endOffset);
        let rect = rangeRect(range);
        if ((!rect || rect.height <= 0) && startOffset > 0) {{
          range.setStart(point.node, startOffset - 1);
          range.setEnd(point.node, startOffset);
          rect = rangeRect(range);
        }}
        return rect;
      }}
      function caretRangeAtPoint(x, y) {{
        if (document.caretRangeFromPoint) {{
          return document.caretRangeFromPoint(x, y);
        }}
        if (document.caretPositionFromPoint) {{
          const pos = document.caretPositionFromPoint(x, y);
          if (pos && pos.offsetNode) {{
            const range = document.createRange();
            range.setStart(pos.offsetNode, pos.offset);
            range.collapse(true);
            return range;
          }}
        }}
        return null;
      }}
      function preciseSelectionRange(anchor, caret) {{
        if (!anchor || !caret || typeof caret.compareBoundaryPoints !== 'function') return null;
        try {{
          const next = document.createRange();
          const caretIsBeforeAnchor = caret.compareBoundaryPoints(0, anchor) < 0;
          if (caretIsBeforeAnchor) {{
            next.setStart(caret.startContainer, caret.startOffset);
            next.setEnd(anchor.startContainer, anchor.startOffset);
          }} else {{
            next.setStart(anchor.startContainer, anchor.startOffset);
            next.setEnd(caret.startContainer, caret.startOffset);
          }}
          return next;
        }} catch (err) {{
          return null;
        }}
      }}
      function preciseCaretVisualPoint(caret) {{
        if (!caret) return null;
        try {{
          let rect = caret.getBoundingClientRect ? caret.getBoundingClientRect() : null;
          let useRightEdge = false;
          if (!rect || !Number.isFinite(rect.top) || !(Number(rect.height) > 0)) {{
            const node = caret.startContainer;
            const length = node && node.nodeType === 3 ? String(node.nodeValue || '').length : 0;
            if (!length) return null;
            const offset = Math.max(0, Math.min(Number(caret.startOffset) || 0, length));
            const probe = document.createRange();
            if (offset < length) {{
              probe.setStart(node, offset);
              probe.setEnd(node, offset + 1);
            }} else {{
              probe.setStart(node, offset - 1);
              probe.setEnd(node, offset);
              useRightEdge = true;
            }}
            rect = probe.getBoundingClientRect ? probe.getBoundingClientRect() : null;
          }}
          if (!rect || !Number.isFinite(rect.top) || !(Number(rect.height) > 0)) return null;
          return {{
            x: Number(useRightEdge ? rect.right : rect.left),
            y: Number(rect.top) + (Number(rect.height) / 2),
            height: Number(rect.height),
          }};
        }} catch (err) {{
          return null;
        }}
      }}
      function preciseMergedTextRows(rects) {{
        const rows = [];
        rects.sort(function(a, b) {{ return a.top - b.top || a.left - b.left; }}).forEach(function(rect) {{
          const row = rows.find(function(candidate) {{
            const overlap = Math.min(candidate.bottom, rect.bottom) - Math.max(candidate.top, rect.top);
            const minHeight = Math.min(candidate.height, rect.height);
            const horizontalGap = Math.max(0, rect.left - candidate.right, candidate.left - rect.right);
            return overlap >= minHeight * 0.45
              && horizontalGap <= Math.max(candidate.height, rect.height) * 4;
          }});
          if (!row) {{
            rows.push(Object.assign({{}}, rect));
            return;
          }}
          row.top = Math.min(row.top, rect.top);
          row.bottom = Math.max(row.bottom, rect.bottom);
          row.left = Math.min(row.left, rect.left);
          row.right = Math.max(row.right, rect.right);
          row.height = Math.max(row.height, rect.height);
        }});
        return rows;
      }}
      function preciseTextRowRects(nodes) {{
        const rows = [];
        try {{
          for (const node of nodes) {{
            if (rows.length >= 4000) break;
            const range = document.createRange();
            range.selectNodeContents(node);
            const rects = range.getClientRects ? Array.from(range.getClientRects()) : [];
            for (const rect of rects) {{
              if (!rect || !(Number(rect.height) > 0) || !(Number(rect.width) >= 0)) continue;
              rows.push({{
                top: Number(rect.top), bottom: Number(rect.bottom),
                left: Number(rect.left), right: Number(rect.right),
                height: Number(rect.height),
              }});
              if (rows.length >= 4000) break;
            }}
          }}
        }} catch (err) {{
          return [];
        }}
        return preciseMergedTextRows(rows);
      }}
      function preciseNearestRow(rows, x, y) {{
        let nearest = null;
        let nearestDistance = Infinity;
        for (const row of rows) {{
          const verticalDistance = y < row.top ? row.top - y : (y > row.bottom ? y - row.bottom : 0);
          const horizontalDistance = x < row.left ? row.left - x : (x > row.right ? x - row.right : 0);
          const distance = verticalDistance * 10000 + horizontalDistance;
          if (distance < nearestDistance) {{
            nearest = row;
            nearestDistance = distance;
          }}
        }}
        return nearest;
      }}
      function preciseStickyRow(session, candidate, y) {{
        const active = session.activeRow;
        if (!active || active === candidate) {{
          session.activeRow = candidate;
          return candidate;
        }}
        const goingDown = candidate.top > active.top;
        const gap = goingDown
          ? Math.max(0, candidate.top - active.bottom)
          : Math.max(0, active.top - candidate.bottom);
        const hysteresis = Math.min(gap * 0.2, Math.max(active.height, candidate.height) * 0.25);
        const midpoint = goingDown
          ? (active.bottom + candidate.top) / 2 + hysteresis
          : (candidate.bottom + active.top) / 2 - hysteresis;
        if ((goingDown && y < midpoint) || (!goingDown && y > midpoint)) return active;
        session.activeRow = candidate;
        return candidate;
      }}
      function preciseIsWordCharacter(character) {{
        return !!character && !/[\\s.,;:!?()[\\]{{}}"“”‘’/\\\\|…—–-]/u.test(character);
      }}
      function preciseMagneticWordCaret(caret, clientX) {{
        const node = caret && caret.startContainer;
        if (!node || node.nodeType !== 3) return caret;
        const text = String(node.nodeValue || '');
        const offset = Math.max(0, Math.min(Number(caret.startOffset) || 0, text.length));
        const candidates = [];
        for (let boundary = Math.max(0, offset - 1); boundary <= Math.min(text.length, offset + 1); boundary += 1) {{
          if (preciseIsWordCharacter(text[boundary - 1]) === preciseIsWordCharacter(text[boundary])) continue;
          const range = document.createRange();
          range.setStart(node, boundary);
          range.collapse(true);
          const point = preciseCaretVisualPoint(range);
          if (!point) continue;
          const threshold = Math.max(2, Math.min(6, point.height * 0.22));
          const distance = Math.abs(point.x - Number(clientX));
          if (distance <= threshold) candidates.push({{ range, distance }});
        }}
        candidates.sort(function(a, b) {{ return a.distance - b.distance; }});
        return candidates.length ? candidates[0].range : caret;
      }}
      function preciseCaretAtPoint(session, clientX, clientY) {{
        const x = Number(clientX);
        const y = Number(clientY);
        const nativeCaret = caretRangeAtPoint(x, y);
        const nativePoint = preciseCaretVisualPoint(nativeCaret);
        const nativeIsNearby = nativePoint
          && Math.abs(nativePoint.y - y) <= Math.max(6, nativePoint.height * 1.5);
        if (!session.rows.length) return nativeCaret;
        const nearest = preciseNearestRow(session.rows, x, y);
        if (!nearest) return nativeCaret;
        const targetRow = preciseStickyRow(session, nearest, y);
        const pointerInsideTarget = x >= targetRow.left && x <= targetRow.right
          && y >= targetRow.top && y <= targetRow.bottom;
        if (nativeIsNearby && pointerInsideTarget && targetRow === nearest) {{
          return preciseMagneticWordCaret(nativeCaret, x);
        }}
        const inset = Math.min(1, Math.max(0, targetRow.height / 4));
        const probeX = Math.max(targetRow.left + inset, Math.min(x, targetRow.right - inset));
        const probeY = Math.max(targetRow.top + inset, Math.min(y, targetRow.bottom - inset));
        const snapped = caretRangeAtPoint(probeX, probeY);
        const resolved = snapped && snapped.startContainer && session.nodes.has(snapped.startContainer)
          ? snapped : nativeCaret;
        if (x < targetRow.left || x > targetRow.right) return resolved;
        return preciseMagneticWordCaret(resolved, probeX);
      }}
      function preciseCaretMovementMatchesPointer(session, caret, clientY) {{
        const nextPointerY = Number(clientY);
        const nextPoint = preciseCaretVisualPoint(caret);
        const previousPointerY = session.lastPointerY;
        const previousPoint = session.lastCaretPoint;
        session.lastPointerY = nextPointerY;
        if (!nextPoint) return true;
        if (!previousPoint || !Number.isFinite(previousPointerY) || !Number.isFinite(nextPointerY)) {{
          session.lastCaretPoint = nextPoint;
          return true;
        }}
        const pointerDelta = nextPointerY - previousPointerY;
        const caretDelta = nextPoint.y - previousPoint.y;
        const lineHeight = Math.max(1, previousPoint.height, nextPoint.height);
        const movesOpposite = Math.abs(pointerDelta) >= 1
          && pointerDelta * caretDelta < 0
          && Math.abs(caretDelta) > lineHeight * 0.75;
        const leapsPastPointer = Math.abs(caretDelta) > Math.abs(pointerDelta) + lineHeight * 2.25;
        if (movesOpposite || leapsPastPointer) return false;
        session.lastCaretPoint = nextPoint;
        return true;
      }}
      function replaceEpubSelection(range) {{
        const selection = window.getSelection ? window.getSelection() : null;
        if (!selection || !range) return false;
        selection.removeAllRanges();
        selection.addRange(range);
        return true;
      }}
      function releasePreciseSelectionPointer(session) {{
        if (!session || session.pointerId === null || session.pointerId === undefined
            || !session.captureTarget || !session.captureTarget.releasePointerCapture) return;
        try {{
          session.captureTarget.releasePointerCapture(session.pointerId);
        }} catch (err) {{}}
      }}
      function blockNativeSelectionDuringPreciseDrag(event) {{
        if (window._incrementoEpubPreciseSelectionDrag) event.preventDefault();
      }}
      function beginPreciseSelectionDrag(event) {{
        if (window._incrementoEpubPreciseSelectionDrag) {{
          event.preventDefault();
          return;
        }}
        if (event.button !== 0 || Number(event.detail || 1) > 1
            || (typeof window.PointerEvent === 'function' && event.isPrimary === false)
            || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
        const target = event.target;
        if (target && target.closest && target.closest(
          'a[href],button,input,textarea,select,[contenteditable="true"],#incremento-epub-highlight-actions'
        )) return;
        const nodes = textNodes();
        const nodeSet = new Set(nodes);
        const rows = preciseTextRowRects(nodes);
        const initialSession = {{ nodes: nodeSet, rows }};
        const caret = preciseCaretAtPoint(initialSession, event.clientX, event.clientY);
        if (!caret || !caret.startContainer || !nodeSet.has(caret.startContainer)) return;
        event.preventDefault();
        const anchor = typeof caret.cloneRange === 'function' ? caret.cloneRange() : caret;
        if (anchor.collapse) anchor.collapse(true);
        if (!replaceEpubSelection(anchor)) return;
        const pointerId = Number.isFinite(event.pointerId) ? event.pointerId : null;
        window._incrementoEpubPreciseSelectionDrag = {{
          anchor,
          nodes: nodeSet,
          rows,
          moved: false,
          pointerId,
          captureTarget: target || null,
          lastPointerY: Number(event.clientY),
          lastCaretPoint: preciseCaretVisualPoint(caret),
          activeRow: initialSession.activeRow,
        }};
        window._incrementoEpubSelectionHandlesRequested = false;
        if (pointerId !== null && target && target.setPointerCapture) {{
          try {{ target.setPointerCapture(pointerId); }} catch (err) {{}}
        }}
      }}
      function updatePreciseSelectionDrag(event) {{
        const session = window._incrementoEpubPreciseSelectionDrag;
        if (!session) return false;
        event.preventDefault();
        const caret = preciseCaretAtPoint(session, event.clientX, event.clientY);
        if (!caret || !caret.startContainer || !session.nodes.has(caret.startContainer)) return false;
        if (!preciseCaretMovementMatchesPointer(session, caret, event.clientY)) return false;
        const next = preciseSelectionRange(session.anchor, caret);
        if (!next || !replaceEpubSelection(next)) return false;
        session.moved = session.moved || !next.collapsed;
        if (!next.collapsed) window._incrementoEpubSelectionHandlesRequested = true;
        return true;
      }}
      function finishPreciseSelectionDrag(event) {{
        const session = window._incrementoEpubPreciseSelectionDrag;
        if (!session) return;
        updatePreciseSelectionDrag(event);
        const moved = session.moved;
        releasePreciseSelectionPointer(session);
        window._incrementoEpubPreciseSelectionDrag = null;
        if (moved) {{
          window._incrementoEpubSuppressSelectionClick = true;
          setTimeout(function() {{ window._incrementoEpubSuppressSelectionClick = false; }}, 0);
        }}
        reportSelection();
      }}
      function cancelPreciseSelectionDrag() {{
        const session = window._incrementoEpubPreciseSelectionDrag;
        if (!session) return;
        releasePreciseSelectionPointer(session);
        window._incrementoEpubPreciseSelectionDrag = null;
        window._incrementoEpubSelectionHandlesRequested = false;
        reportSelection();
      }}
      function removeSelectionResizeHandles() {{
        document.querySelectorAll('.incremento-epub-selection-resize-handle').forEach(function(handle) {{
          handle.remove();
        }});
        window._incrementoEpubSelectionResize = null;
      }}
      function syncSelectionResizeHandles(meta) {{
        if (!meta) return;
        const first = rectForOffset(meta.startOffset);
        const last = rectForOffset(Math.max(meta.startOffset, meta.endOffset - 1));
        const startHandle = document.querySelector('.incremento-epub-selection-resize-handle[data-endpoint="start"]');
        const endHandle = document.querySelector('.incremento-epub-selection-resize-handle[data-endpoint="end"]');
        if (first && startHandle) {{
          startHandle.style.left = Math.round(window.scrollX + first.left - 14) + 'px';
          startHandle.style.top = Math.round(window.scrollY + first.top - 30) + 'px';
        }}
        if (last && endHandle) {{
          endHandle.style.left = Math.round(window.scrollX + last.right - 14) + 'px';
          endHandle.style.top = Math.round(window.scrollY + last.bottom) + 'px';
        }}
      }}
      function setResizePointerOrigin(session, event, startOffset, endOffset) {{
        const isStart = session.endpoint === 'start';
        const rect = rectForOffset(isStart ? startOffset : Math.max(startOffset, endOffset - 1));
        session.pointerOffsetX = 0;
        session.pointerOffsetY = 0;
        session.activeRow = null;
        if (!rect) return;
        const x = Number(isStart ? rect.left : rect.right);
        const y = Number(rect.top) + Number(rect.height) / 2;
        if (Number.isFinite(Number(event.clientX))) session.pointerOffsetX = Number(event.clientX) - x;
        if (Number.isFinite(Number(event.clientY))) session.pointerOffsetY = Number(event.clientY) - y;
        session.activeRow = preciseNearestRow(session.rows, x, y);
      }}
      function moveSelectionResizeEndpoint(event) {{
        const session = window._incrementoEpubSelectionResize;
        if (!session) return false;
        if (session.pointerId !== null && Number(event.pointerId) !== session.pointerId) return false;
        const x = Number(event.clientX) - session.pointerOffsetX;
        const y = Number(event.clientY) - session.pointerOffsetY;
        const caret = preciseCaretAtPoint(session, x, y);
        if (!caret || !caret.startContainer || !session.nodes.has(caret.startContainer)) return false;
        try {{
          const next = document.createRange();
          if (session.endpoint === 'start') {{
            next.setStart(caret.startContainer, caret.startOffset);
            next.setEnd(session.range.endContainer, session.range.endOffset);
          }} else {{
            next.setStart(session.range.startContainer, session.range.startOffset);
            next.setEnd(caret.startContainer, caret.startOffset);
          }}
          if (next.collapsed) return false;
          const selection = window.getSelection ? window.getSelection() : null;
          if (!selection) return false;
          selection.removeAllRanges();
          selection.addRange(next);
          session.range = next;
          const meta = selectionMeta();
          if (meta) syncSelectionResizeHandles(meta);
          return true;
        }} catch (err) {{
          return false;
        }}
      }}
      function beginSelectionResize(event) {{
        const selection = window.getSelection ? window.getSelection() : null;
        if (!selection || selection.isCollapsed || !selection.rangeCount) return;
        const range = selection.getRangeAt(0);
        const nodes = textNodes();
        const nodeSet = new Set(nodes);
        const rows = preciseTextRowRects(nodes);
        event.preventDefault();
        event.stopPropagation();
        const session = {{
          endpoint: String(event.currentTarget.dataset.endpoint || ''),
          range: range.cloneRange(),
          original: range.cloneRange(),
          pointerId: Number.isFinite(Number(event.pointerId)) ? Number(event.pointerId) : null,
          nodes: nodeSet,
          rows,
        }};
        setResizePointerOrigin(session, event,
          offsetFromPoint(range.startContainer, range.startOffset),
          offsetFromPoint(range.endContainer, range.endOffset));
        window._incrementoEpubSelectionResize = session;
        if (event.currentTarget.setPointerCapture) event.currentTarget.setPointerCapture(event.pointerId);
      }}
      function finishSelectionResize(event) {{
        if (!window._incrementoEpubSelectionResize) return;
        moveSelectionResizeEndpoint(event);
        if (event.currentTarget && event.currentTarget.releasePointerCapture) {{
          try {{ event.currentTarget.releasePointerCapture(event.pointerId); }} catch (err) {{}}
        }}
        window._incrementoEpubSelectionResize = null;
        reportSelection();
      }}
      function cancelSelectionResize(event) {{
        const session = window._incrementoEpubSelectionResize;
        if (!session) return;
        const selection = window.getSelection ? window.getSelection() : null;
        if (selection) {{
          selection.removeAllRanges();
          selection.addRange(session.original);
        }}
        if (event.currentTarget && event.currentTarget.releasePointerCapture) {{
          try {{ event.currentTarget.releasePointerCapture(event.pointerId); }} catch (err) {{}}
        }}
        window._incrementoEpubSelectionResize = null;
        reportSelection();
      }}
      function renderSelectionResizeHandles(meta) {{
        if (!meta) {{
          removeSelectionResizeHandles();
          return;
        }}
        let handles = document.querySelectorAll('.incremento-epub-selection-resize-handle');
        if (handles.length !== 2) {{
          handles.forEach(function(handle) {{ handle.remove(); }});
          ['start', 'end'].forEach(function(endpoint) {{
            const handle = document.createElement('button');
            handle.type = 'button';
            handle.className = 'incremento-epub-selection-resize-handle';
            handle.dataset.endpoint = endpoint;
            handle.title = STATE.messages.resizeHighlight;
            handle.setAttribute('aria-label', STATE.messages.resizeHighlight);
            handle.addEventListener('pointerdown', beginSelectionResize);
            handle.addEventListener('pointermove', moveSelectionResizeEndpoint);
            handle.addEventListener('pointerup', finishSelectionResize);
            handle.addEventListener('pointercancel', cancelSelectionResize);
            document.body.appendChild(handle);
          }});
          handles = document.querySelectorAll('.incremento-epub-selection-resize-handle');
        }}
        syncSelectionResizeHandles(meta);
      }}
      function highlightNodesById(id) {{
        const targetId = String(id || '');
        return Array.from(document.querySelectorAll('span.incremento-epub-highlight')).filter(function(node) {{
          return String(node.dataset.id || '') === targetId;
        }});
      }}
      function highlightNodeById(id) {{
        return highlightNodesById(id)[0] || null;
      }}
      function highlightFromNode(target) {{
        if (!target) return null;
        const startOffset = Math.max(0, Number(target.dataset.startOffset) || 0);
        const endOffset = Math.max(0, Number(target.dataset.endOffset) || 0);
        if (endOffset <= startOffset) return null;
        const stored = HIGHLIGHT_DATA.get(String(target.dataset.id || ''));
        return {{
          id: String(target.dataset.id || ''),
          sectionIndex: STATE.sectionIndex,
          color: normalizeHighlightColor(target.dataset.color) || 'yellow',
          style: normalizeAnnotationStyle(target.dataset.style),
          text: normText((stored && stored.text) || target.textContent || ''),
          note: String(target.dataset.note || ''),
          note_html: String((stored && stored.note_html) || ''),
          startOffset,
          endOffset,
        }};
      }}
      function removeHighlightResizeHandles() {{
        document.querySelectorAll('.incremento-epub-resize-handle').forEach(function(handle) {{
          handle.remove();
        }});
        window._incrementoEpubHighlightResize = null;
      }}
      function syncHighlightResizeHandles() {{
        const session = window._incrementoEpubHighlightResize;
        if (!session) return;
        const first = rectForOffset(session.highlight.startOffset);
        const last = rectForOffset(Math.max(session.highlight.startOffset, session.highlight.endOffset - 1));
        const startHandle = document.querySelector('.incremento-epub-resize-handle[data-endpoint="start"]');
        const endHandle = document.querySelector('.incremento-epub-resize-handle[data-endpoint="end"]');
        if (first && startHandle) {{
          startHandle.style.left = Math.round(window.scrollX + first.left - 14) + 'px';
          startHandle.style.top = Math.round(window.scrollY + first.top - 30) + 'px';
        }}
        if (last && endHandle) {{
          endHandle.style.left = Math.round(window.scrollX + last.right - 14) + 'px';
          endHandle.style.top = Math.round(window.scrollY + last.bottom) + 'px';
        }}
      }}
      function applyResizedHighlight(session, nextHighlight) {{
        const current = session.target || highlightNodeById(nextHighlight.id);
        if (current) unwrapHighlight(current);
        const nextTarget = applyHighlight(nextHighlight);
        if (!nextTarget) return false;
        session.target = nextTarget;
        session.highlight = nextHighlight;
        const active = session.activeRow;
        const nodes = textNodes();
        session.nodes = new Set(nodes);
        session.rows = preciseTextRowRects(nodes);
        if (active) {{
          session.activeRow = preciseNearestRow(
            session.rows,
            (active.left + active.right) / 2,
            (active.top + active.bottom) / 2
          );
        }}
        syncHighlightResizeHandles();
        return true;
      }}
      function updateHighlightResize(event) {{
        const session = window._incrementoEpubHighlightResize;
        if (!session || !session.dragging) return false;
        if (session.pointerId !== null && Number(event.pointerId) !== session.pointerId) return false;
        const x = Number(event.clientX) - session.pointerOffsetX;
        const y = Number(event.clientY) - session.pointerOffsetY;
        const caret = preciseCaretAtPoint(session, x, y);
        if (!caret || !caret.startContainer || !session.nodes.has(caret.startContainer)) return false;
        const offset = offsetFromPoint(caret.startContainer, caret.startOffset);
        let startOffset = session.highlight.startOffset;
        let endOffset = session.highlight.endOffset;
        if (session.endpoint === 'start') startOffset = offset;
        else endOffset = offset;
        if (!Number.isFinite(startOffset) || !Number.isFinite(endOffset) || endOffset <= startOffset) return false;
        if (startOffset === session.highlight.startOffset && endOffset === session.highlight.endOffset) return false;
        const start = pointFromOffset(startOffset);
        const end = pointFromOffset(endOffset);
        if (!start || !end) return false;
        const range = document.createRange();
        range.setStart(start.node, Math.min(start.offset, start.node.nodeValue.length));
        range.setEnd(end.node, Math.min(end.offset, end.node.nodeValue.length));
        if (range.collapsed) return false;
        const next = Object.assign({{}}, session.highlight, {{
          startOffset,
          endOffset,
          text: normText(range.toString()),
        }});
        if (!next.text) return false;
        return applyResizedHighlight(session, next);
      }}
      function finishHighlightResize(event) {{
        const session = window._incrementoEpubHighlightResize;
        if (!session || !session.dragging) return;
        updateHighlightResize(event);
        session.dragging = false;
        session.pointerId = null;
        if (event.currentTarget && event.currentTarget.releasePointerCapture) {{
          try {{ event.currentTarget.releasePointerCapture(event.pointerId); }} catch (err) {{}}
        }}
        send('incremento_epub_hl_update:' + JSON.stringify({{
          cardId: STATE.cardId,
          highlight: session.highlight,
        }}));
        session.original = Object.assign({{}}, session.highlight);
        session.endpoint = '';
      }}
      function cancelHighlightResize(event) {{
        const session = window._incrementoEpubHighlightResize;
        if (!session || !session.dragging) return;
        session.dragging = false;
        session.pointerId = null;
        applyResizedHighlight(session, session.original);
        if (event.currentTarget && event.currentTarget.releasePointerCapture) {{
          try {{ event.currentTarget.releasePointerCapture(event.pointerId); }} catch (err) {{}}
        }}
        removeHighlightResizeHandles();
      }}
      function beginHighlightResize(event) {{
        const session = window._incrementoEpubHighlightResize;
        if (!session) return;
        event.preventDefault();
        event.stopPropagation();
        session.endpoint = String(event.currentTarget.dataset.endpoint || '');
        session.dragging = true;
        session.pointerId = Number.isFinite(Number(event.pointerId)) ? Number(event.pointerId) : null;
        setResizePointerOrigin(session, event, session.highlight.startOffset, session.highlight.endOffset);
        if (event.currentTarget.setPointerCapture) event.currentTarget.setPointerCapture(event.pointerId);
      }}
      function resizeHighlightRange(target) {{
        const highlight = highlightFromNode(target);
        if (!highlight) return false;
        removeHighlightResizeHandles();
        const resizeNodes = textNodes();
        const session = {{
          target,
          highlight,
          original: Object.assign({{}}, highlight),
          endpoint: '',
          dragging: false,
          pointerId: null,
          nodes: new Set(resizeNodes),
          rows: preciseTextRowRects(resizeNodes),
          activeRow: null,
        }};
        window._incrementoEpubHighlightResize = session;
        ['start', 'end'].forEach(function(endpoint) {{
          const handle = document.createElement('button');
          handle.type = 'button';
          handle.className = 'incremento-epub-resize-handle';
          handle.dataset.endpoint = endpoint;
          handle.title = STATE.messages.resizeHighlight;
          handle.setAttribute('aria-label', STATE.messages.resizeHighlight);
          handle.addEventListener('pointerdown', beginHighlightResize);
          handle.addEventListener('pointermove', updateHighlightResize);
          handle.addEventListener('pointerup', finishHighlightResize);
          handle.addEventListener('pointercancel', cancelHighlightResize);
          document.body.appendChild(handle);
        }});
        syncHighlightResizeHandles();
        return true;
      }}
      function currentCaretRange() {{
        const x = Math.max(24, Math.floor(window.innerWidth * 0.5));
        const y = Math.max(24, Math.floor(window.innerHeight * 0.48));
        return caretRangeAtPoint(x, y);
      }}
      function bestVisibleTextAnchor() {{
        const nodes = textNodes();
        if (!nodes.length) return null;
        const viewportMid = window.innerHeight / 2;
        let best = null;
        let bestDistance = Infinity;
        for (const node of nodes) {{
          const range = document.createRange();
          range.selectNodeContents(node);
          const rects = Array.from(range.getClientRects()).filter(function(rect) {{
            return rect && rect.width > 0 && rect.height > 0 && rect.bottom >= 0 && rect.top <= window.innerHeight;
          }});
          for (const rect of rects) {{
            const distance = Math.abs((rect.top + (rect.height / 2)) - viewportMid);
            if (distance < bestDistance) {{
              best = {{ node, rect }};
              bestDistance = distance;
            }}
          }}
        }}
        if (!best) return null;
        return {{
          sectionIndex: STATE.sectionIndex,
          offset: offsetFromPoint(best.node, best.node.nodeValue.length),
          text: normText(best.node.nodeValue).slice(0, 240),
        }};
      }}
      function buildReadAnchor() {{
        const sel = window.getSelection ? window.getSelection() : null;
        if (sel && !sel.isCollapsed && sel.rangeCount) {{
          const meta = selectionMeta();
          if (meta) {{
            return {{
              sectionIndex: STATE.sectionIndex,
              offset: Math.max(0, Number(meta.endOffset) || 0),
              text: meta.text.slice(0, 240),
            }};
          }}
        }}
        const caret = currentCaretRange();
        if (caret && caret.startContainer) {{
          const offset = offsetFromPoint(caret.startContainer, caret.startOffset);
          if (Number.isFinite(offset) && offset >= 0) {{
            return {{
              sectionIndex: STATE.sectionIndex,
              offset,
              text: normText(caret.startContainer.nodeValue || '').slice(0, 240),
            }};
          }}
        }}
        return bestVisibleTextAnchor();
      }}
      window.incrementoEpubAnchorAtPoint = function(clientX, clientY) {{
        const x = Number(clientX);
        const y = Number(clientY);
        if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
        const target = document.elementFromPoint(x, y);
        if (!target || !document.documentElement.contains(target)) return null;

        let focusOffset = -1;
        const caret = caretRangeAtPoint(x, y);
        if (caret && caret.startContainer) {{
          const offset = offsetFromPoint(caret.startContainer, caret.startOffset);
          if (Number.isFinite(offset) && offset >= 0) focusOffset = offset;
        }}
        if (focusOffset < 0) {{
          const fallback = bestVisibleTextAnchor();
          if (fallback && Number.isFinite(Number(fallback.offset))) {{
            focusOffset = Math.max(0, Number(fallback.offset));
          }}
        }}
        const scrollMaximum = maxScroll();
        const scrollRatio = scrollMaximum > 0
          ? Math.max(0, Math.min(Number(window.scrollY || 0) / scrollMaximum, 1))
          : 0;
        const highlightNode = target.closest('span.incremento-epub-highlight');
        const highlightText = HIGHLIGHT_DATA.get(highlightNode?.dataset.id)?.text;
        return {{
          cardId: STATE.cardId,
          sectionIndex: STATE.sectionIndex,
          focusOffset, passage: currentPassage(), readRange: selectionCoverage(), coverage: visibleCoverage(),
          scrollRatio,
          ...(highlightText ? {{highlightText}} : {{}}),
        }};
      }};
      window.incrementoEpubCurrentLocation = function() {{
        const meta = selectionMeta();
        const anchor = bestVisibleTextAnchor();
        return {{cardId: STATE.cardId, sectionIndex: STATE.sectionIndex,
          passage: currentPassage(), readRange: selectionCoverage(), coverage: visibleCoverage(),
          focusOffset: meta ? meta.startOffset : (anchor ? anchor.offset : -1),
          scrollRatio: maxScroll() > 0 ? window.scrollY / maxScroll() : 0}};
      }};
      window.incrementoReplaceEpubHighlights = function(rows) {{
        removeAnnotationStylePalette();
        removeHighlightActionMenu();
        removeHighlightResizeHandles();
        document.querySelectorAll('span.incremento-epub-highlight').forEach(unwrapHighlightNode);
        HIGHLIGHT_DATA.clear();
        rows.forEach(applyHighlight);
      }};
      function removeReadMarker() {{
        const old = document.getElementById('incremento-epub-read-marker');
        if (old) old.remove();
      }}
      function renderReadMarker() {{
        removeReadMarker();
        const anchor = STATE.readAnchor;
        if (!anchor || Number(anchor.sectionIndex) !== Number(STATE.sectionIndex)) return;
        const rect = rectForOffset(anchor.offset);
        if (!rect) return;
        const marker = document.createElement('div');
        marker.id = 'incremento-epub-read-marker';
        marker.title = anchor.text ? STATE.messages.stoppedAt.replace('{{text}}', () => anchor.text) : STATE.messages.stoppingPoint;
        const arrow = document.createElement('span');
        arrow.className = 'incremento-epub-read-marker-arrow';
        arrow.textContent = '↦';
        const label = document.createElement('span');
        label.textContent = STATE.messages.readMarker;
        marker.appendChild(arrow);
        marker.appendChild(label);
        document.body.appendChild(marker);
        const left = Math.max(12, rect.left + window.scrollX - 178);
        const top = Math.max(8, rect.top + window.scrollY + (rect.height / 2) - 18);
        marker.style.left = left.toFixed(0) + 'px';
        marker.style.top = top.toFixed(0) + 'px';
      }}
      function selectionRect() {{
        const sel = window.getSelection ? window.getSelection() : null;
        if (!sel || !sel.rangeCount) return null;
        const range = sel.getRangeAt(0);
        if (range.collapsed) return null;
        const rect = range.getBoundingClientRect();
        if (!rect || rect.width <= 1 || rect.height <= 1) return null;
        return {{
          x: Math.max(0, Math.round(rect.left)),
          y: Math.max(0, Math.round(rect.top)),
          width: Math.max(1, Math.round(rect.width)),
          height: Math.max(1, Math.round(rect.height)),
        }};
      }}
      document.getElementById('incremento-epub-selection-actions')?.remove();
      let selectionActions = null;
      function syncSelectionActions(hasSelection) {{
        const selection = window.getSelection();
        const rect = hasSelection && selection?.rangeCount && !selection.isCollapsed
          ? rangeRect(selection.getRangeAt(0)) : null;
        if (!rect || rect.bottom < 0 || rect.top >= window.innerHeight
            || window._incrementoEpubPreciseSelectionDrag) {{
          if (selectionActions) selectionActions.hidden = true;
          return;
        }}
        if (!selectionActions) {{
          selectionActions = document.createElement('div');
          selectionActions.id = 'incremento-epub-selection-actions';
          for (const [icon, label, openNote] of [
            ['mark', STATE.messages.markSelection, false],
            ['note', STATE.messages.addNote, true],
          ]) {{
            const button = document.createElement('button');
            button.type = 'button';
            button.title = label;
            button.setAttribute('aria-label', label);
            button.innerHTML = iconSvg(icon);
            button.addEventListener('mousedown', event => event.preventDefault());
            button.addEventListener('click', event => {{
              if (event.isTrusted && window.incrementoAddEpubHighlight(null, STATE.defaultHighlightColor, openNote)) {{
                selectionActions.hidden = true;
              }}
            }});
            selectionActions.appendChild(button);
          }}
          document.body.appendChild(selectionActions);
        }}
        selectionActions.hidden = false;
        positionHighlightActionMenu(rect, selectionActions);
      }}
      function reportSelection() {{
        const meta = selectionMeta();
        syncSelectionActions(Boolean(meta));
        if (!meta) {{
          removeSelectionResizeHandles();
          return;
        }}
        window._lastEpubSelection = meta.text;
        window._lastEpubSelectionMeta = meta;
        if (!window._incrementoEpubSelectionHandlesRequested) removeSelectionResizeHandles();
        else renderSelectionResizeHandles(meta);
        send('incremento_selection_state:' + JSON.stringify({{ source: 'epub', hasText: true }}));
      }}
      function pageStep() {{
        return Math.max(1, Math.floor(window.innerHeight * 0.92));
      }}
      function maxScroll() {{
        const doc = document.documentElement || document.body;
        return Math.max(0, ((doc && doc.scrollHeight) || 0) - window.innerHeight);
      }}
      function sectionPageCount() {{
        return Math.max(1, Math.ceil(maxScroll() / pageStep()) + 1);
      }}
      function currentSectionPage() {{
        return Math.max(1, Math.min(sectionPageCount(), Math.floor(window.scrollY / pageStep()) + 1));
      }}
      function estimatedSectionPages() {{
        const lengths = Array.isArray(STATE.sectionLengths) ? STATE.sectionLengths : [];
        const currentLength = Math.max(1, Number(lengths[STATE.sectionIndex]) || 1);
        const charsPerPage = Math.max(300, currentLength / sectionPageCount());
        return lengths.map(function(length) {{
          return Math.max(1, Math.ceil(Math.max(1, Number(length) || 1) / charsPerPage));
        }});
      }}
      function pageMetrics() {{
        const pages = estimatedSectionPages();
        let before = 0;
        for (let i = 0; i < Math.min(STATE.sectionIndex, pages.length); i += 1) {{
          before += pages[i];
        }}
        const total = Math.max(1, pages.reduce(function(sum, value) {{ return sum + value; }}, 0));
        const sectionPage = currentSectionPage();
        const sectionPages = sectionPageCount();
        return {{
          sectionPage: sectionPage,
          sectionPages: sectionPages,
          pageIndex: Math.max(0, before + sectionPage - 1),
          totalPages: total,
        }};
      }}
      function reportProgress() {{
        const doc = document.documentElement || document.body;
        const scrollMax = maxScroll();
        const ratio = scrollMax > 0 ? Math.max(0, Math.min(window.scrollY / scrollMax, 1)) : 0;
        const metrics = pageMetrics();
        send('incremento_epub_progress:' + JSON.stringify({{
          cardId: STATE.cardId,
          sectionIndex: STATE.sectionIndex,
          scrollRatio: ratio,
          sectionPage: metrics.sectionPage,
          sectionPages: metrics.sectionPages,
          pageIndex: metrics.pageIndex,
          totalPages: metrics.totalPages,
        }}));
        if (STATE.trackCoverage && !document.hidden) {{
          const coverage = visibleCoverage();
          if (coverage) send('incremento_reader_coverage:' + JSON.stringify({{cardId: STATE.cardId,
            position: STATE.sectionIndex, ...coverage}}));
        }}
      }}
      document.addEventListener('visibilitychange', reportProgress);
      function clearSelection() {{
        const sel = window.getSelection ? window.getSelection() : null;
        if (sel) {{
          sel.removeAllRanges();
        }}
      }}
      window.incrementoSetAutoHighlightOnExtract = function(value) {{
        STATE.autoHighlightOnExtract = !!value;
      }};
      window.incrementoSetEpubHighlightColor = function(value) {{
        STATE.highlightColor = normalizeHighlightColor(value) || 'yellow';
        return STATE.highlightColor;
      }};
      window.incrementoSetEpubAnnotationStyle = function(value) {{
        STATE.annotationStyle = normalizeAnnotationStyle(value);
      }};
      window.incrementoSetDefaultHighlightColor = function(value) {{
        STATE.defaultHighlightColor = normalizeHighlightColor(value) || 'yellow';
      }};
      window.incrementoSetEpubReadAnchor = function(anchor) {{
        STATE.readAnchor = anchor || null;
        renderReadMarker();
      }};
      window.incrementoToggleEpubReadMarker = function() {{
        const anchor = buildReadAnchor();
        if (!anchor) return false;
        STATE.readAnchor = anchor;
        renderReadMarker();
        send('incremento_epub_mark_read:' + JSON.stringify({{
          cardId: STATE.cardId,
          sectionIndex: STATE.sectionIndex,
          anchor,
        }}));
        return true;
      }};
      let pendingHighlightSelection = null;
      window.incrementoRememberEpubHighlightSelection = function() {{
        pendingHighlightSelection = selectionMeta();
      }};
      window.incrementoPickEpubHighlightColor = function(value) {{
        const meta = pendingHighlightSelection;
        pendingHighlightSelection = null;
        const color = normalizeHighlightColor(value);
        if (!color) return;
        window.incrementoSetEpubHighlightColor(color);
        if (meta) window.incrementoAddEpubHighlight(meta, color);
      }};
      window.incrementoAddEpubHighlight = function(savedSelection = null, color = STATE.defaultHighlightColor, openNote = false) {{
        const meta = savedSelection || selectionMeta();
        if (!meta) return false;
        const hl = {{
          id: 'hl-' + Date.now().toString(16) + '-' + Math.random().toString(16).slice(2, 8),
          sectionIndex: STATE.sectionIndex,
          color: normalizeHighlightColor(color) || 'yellow',
          style: STATE.annotationStyle,
          text: meta.text,
          startOffset: meta.startOffset,
          endOffset: meta.endOffset,
        }};
        clearSelection();
        window._incrementoEpubSelectionHandlesRequested = false;
        removeSelectionResizeHandles();
        removeHighlightResizeHandles();
        const target = applyHighlight(hl);
        if (!target) return false;
        send('incremento_epub_hl_add:' + JSON.stringify({{
          cardId: STATE.cardId, highlight: hl, ...(openNote ? {{ openNote: true }} : {{}}),
        }}));
        window._lastEpubSelectionMeta = meta;
        window._lastEpubSelection = meta.text;
        return true;
      }};
      window.incrementoSnapshotEpubSelection = function() {{
        const meta = selectionMeta();
        const rect = selectionRect();
        if (!meta || !rect) return false;
        send('incremento_epub_snapshot:' + JSON.stringify({{
          cardId: STATE.cardId,
          text: meta.text,
          rect,
        }}));
        return true;
      }};
      window.incrementoFillEpubField = function(idx) {{
        const meta = selectionMeta() || window._lastEpubSelectionMeta || null;
        if (!meta || !meta.text) return false;
        if (STATE.autoHighlightOnExtract) {{
          window.incrementoAddEpubHighlight();
        }}
        send('incremento_epub_fill_field:' + JSON.stringify({{
          cardId: STATE.cardId,
          idx: Math.max(0, Math.min(3, Number(idx) || 0)),
          text: String(meta.text || '').slice(0, {_MAX_EPUB_SELECTION_CHARS}),
          startOffset: Number(meta.startOffset || -1),
          endOffset: Number(meta.endOffset || -1),
        }}));
        return true;
      }};
      window.incrementoEpubPageNav = function(delta) {{
        const dir = Number(delta) < 0 ? -1 : 1;
        const step = pageStep();
        const scrollMax = maxScroll();
        const currentY = Math.max(0, window.scrollY || 0);
        if (dir > 0) {{
          if (currentY + step >= scrollMax - 2) {{
            send('incremento_epub_section_nav:' + JSON.stringify({{ cardId: STATE.cardId, delta: 1 }}));
          }} else {{
            window.scrollTo(0, Math.min(scrollMax, currentY + step));
            setTimeout(reportProgress, 40);
          }}
          return;
        }}
        if (currentY <= 2) {{
          send('incremento_epub_section_nav:' + JSON.stringify({{ cardId: STATE.cardId, delta: -1 }}));
        }} else {{
          window.scrollTo(0, Math.max(0, currentY - step));
          setTimeout(reportProgress, 40);
        }}
      }};
      window.incrementoGoToEpubPage = function(pageNumber) {{
        const pages = estimatedSectionPages();
        const total = Math.max(1, pages.reduce(function(sum, value) {{ return sum + value; }}, 0));
        const targetPage = Math.max(1, Math.min(total, Math.round(Number(pageNumber) || 1)));
        let remaining = targetPage;
        let targetSection = 0;
        for (let i = 0; i < pages.length; i += 1) {{
          if (remaining <= pages[i]) {{
            targetSection = i;
            break;
          }}
          remaining -= pages[i];
          targetSection = Math.min(i + 1, pages.length - 1);
        }}
        const targetSectionPages = Math.max(1, Number(pages[targetSection]) || 1);
        const targetSectionPage = Math.max(1, Math.min(targetSectionPages, remaining));
        send('incremento_epub_page_jump:' + JSON.stringify({{
          cardId: STATE.cardId,
          sectionIndex: targetSection,
          sectionPage: targetSectionPage,
          sectionPages: targetSectionPages,
          pageIndex: targetPage - 1,
        }}));
        return true;
      }};
      ensureStyle();
      applyTextScale(STATE.textScale);
      applyClickableLinks(STATE.clickableLinks);
      window._incrementoEpubSelectionHandlesRequested = false;
      removeSelectionResizeHandles();
      removeHighlightResizeHandles();
      document.querySelectorAll('span.incremento-epub-highlight').forEach(unwrapHighlightNode);
      const highlights = Array.isArray(STATE.highlights) ? STATE.highlights.slice() : [];
      highlights.sort(function(a, b) {{ return Number(a.startOffset || 0) - Number(b.startOffset || 0); }});
      for (const hl of highlights) {{
        try {{ applyHighlight(hl); }} catch (err) {{}}
      }}
      renderReadMarker();
      document.removeEventListener('selectionchange', window._incrementoEpubSelectionListener, true);
      window._incrementoEpubSelectionListener = reportSelection;
      document.addEventListener('selectionchange', window._incrementoEpubSelectionListener, true);

      document.removeEventListener('mousedown', window._incrementoEpubPreciseSelectionStart, true);
      document.removeEventListener('pointerdown', window._incrementoEpubPreciseSelectionStart, true);
      document.removeEventListener('mousemove', window._incrementoEpubPreciseSelectionMove, true);
      document.removeEventListener('pointermove', window._incrementoEpubPreciseSelectionMove, true);
      document.removeEventListener('mouseup', window._incrementoEpubPreciseSelectionEnd, true);
      document.removeEventListener('pointerup', window._incrementoEpubPreciseSelectionEnd, true);
      document.removeEventListener('pointercancel', window._incrementoEpubPreciseSelectionCancel, true);
      document.removeEventListener('mousedown', window._incrementoEpubPreciseSelectionBlocker, true);
      document.removeEventListener('selectstart', window._incrementoEpubPreciseSelectionBlocker, true);
      document.removeEventListener('dragstart', window._incrementoEpubPreciseSelectionBlocker, true);
      window._incrementoEpubPreciseSelectionDrag = null;
      window._incrementoEpubPreciseSelectionStart = beginPreciseSelectionDrag;
      window._incrementoEpubPreciseSelectionMove = updatePreciseSelectionDrag;
      window._incrementoEpubPreciseSelectionEnd = finishPreciseSelectionDrag;
      window._incrementoEpubPreciseSelectionCancel = cancelPreciseSelectionDrag;
      window._incrementoEpubPreciseSelectionBlocker = blockNativeSelectionDuringPreciseDrag;
      const preciseUsesPointerEvents = typeof window.PointerEvent === 'function';
      const preciseStartEvent = preciseUsesPointerEvents ? 'pointerdown' : 'mousedown';
      const preciseMoveEvent = preciseUsesPointerEvents ? 'pointermove' : 'mousemove';
      const preciseEndEvent = preciseUsesPointerEvents ? 'pointerup' : 'mouseup';
      document.addEventListener(preciseStartEvent, window._incrementoEpubPreciseSelectionStart, true);
      document.addEventListener(preciseMoveEvent, window._incrementoEpubPreciseSelectionMove, true);
      document.addEventListener(preciseEndEvent, window._incrementoEpubPreciseSelectionEnd, true);
      if (preciseUsesPointerEvents) {{
        document.addEventListener('pointercancel', window._incrementoEpubPreciseSelectionCancel, true);
      }}
      document.addEventListener('mousedown', window._incrementoEpubPreciseSelectionBlocker, true);
      document.addEventListener('selectstart', window._incrementoEpubPreciseSelectionBlocker, true);
      document.addEventListener('dragstart', window._incrementoEpubPreciseSelectionBlocker, true);

      window.removeEventListener('resize', window._incrementoEpubResizeListener, true);
      window._incrementoEpubResizeListener = function() {{
        setTimeout(renderReadMarker, 40);
        if (selectionActions) syncSelectionActions(true);
      }};
      window.addEventListener('resize', window._incrementoEpubResizeListener, true);

      document.removeEventListener('keydown', window._incrementoEpubKeyListener, true);
      window._incrementoEpubKeyListener = function(event) {{
        if (window._incrementoNativeReaderShortcuts || !event.isTrusted) return;
        const key = String(event.key || '');
        if ((event.metaKey || event.ctrlKey) && !event.altKey && !event.shiftKey && /^[1-4]$/.test(key)) {{
          if (window.incrementoFillEpubField(Number(key) - 1)) {{
            event.preventDefault();
          }}
          return;
        }}
        if (event.altKey && !event.metaKey && !event.ctrlKey && (event.code === 'KeyH' || /^h$/i.test(key))) {{
          if (window.incrementoAddEpubHighlight()) {{
            event.preventDefault();
          }}
          return;
        }}
        if (event.altKey && !event.metaKey && !event.ctrlKey && (event.code === 'KeyS' || /^s$/i.test(key))) {{
          if (window.incrementoSnapshotEpubSelection && window.incrementoSnapshotEpubSelection()) {{
            event.preventDefault();
          }}
        }}
      }};
      document.addEventListener('keydown', window._incrementoEpubKeyListener, true);

      document.removeEventListener('click', window._incrementoEpubClickListener, true);
      window._incrementoEpubClickListener = function(event) {{
        if (!event.isTrusted) return;
        if (window._incrementoEpubSuppressSelectionClick) {{
          window._incrementoEpubSuppressSelectionClick = false;
          event.preventDefault();
          event.stopPropagation();
          return;
        }}
        const resizeHandle = event.target && event.target.closest
          ? event.target.closest('.incremento-epub-resize-handle, .incremento-epub-selection-resize-handle')
          : null;
        if (resizeHandle) return;
        const actionMenu = document.getElementById('incremento-epub-highlight-actions');
        if (actionMenu?.contains(event.target) || selectionActions?.contains(event.target)) {{
          return;
        }}
        window._incrementoEpubSelectionHandlesRequested = false;
        removeSelectionResizeHandles();
        removeHighlightResizeHandles();
        const linkTarget = event.target && event.target.closest
          ? event.target.closest('a[href]')
          : null;
        if (linkTarget) {{
          event.preventDefault();
          event.stopPropagation();
          if (STATE.clickableLinks) {{
            const scrollMaximum = maxScroll();
            const sourceScrollRatio = scrollMaximum > 0
              ? Math.max(0, Math.min(Number(window.scrollY || 0) / scrollMaximum, 1))
              : 0;
            send('incremento_epub_open_link:' + JSON.stringify({{
              cardId: STATE.cardId,
              href: String(linkTarget.getAttribute('href') || ''),
              sourceScrollRatio,
            }}));
          }}
          return;
        }}
        const target = event.target && event.target.closest
          ? event.target.closest('span.incremento-epub-highlight')
          : null;
        if (!target) {{
          removeHighlightActionMenu();
          return;
        }}
        event.preventDefault();
        event.stopPropagation();
        if (window._incrementoEpubHighlightActionTarget === target) {{
          removeHighlightActionMenu();
          return;
        }}
        resizeHighlightRange(target);
        openHighlightActionMenu(target);
      }};
      document.addEventListener('click', window._incrementoEpubClickListener, true);

      if (window._incrementoEpubScrollTimer) {{
        clearTimeout(window._incrementoEpubScrollTimer);
      }}
      document.removeEventListener('scroll', window._incrementoEpubScrollListener, true);
      window._incrementoEpubScrollListener = function() {{
        clearTimeout(window._incrementoEpubScrollTimer);
        if (window._incrementoEpubHighlightActionTarget) {{
          syncHighlightActionMenu(window._incrementoEpubHighlightActionTarget);
        }}
        syncHighlightResizeHandles();
        const selection = window.getSelection ? window.getSelection() : null;
        if (selection && !selection.isCollapsed && selection.rangeCount) {{
          syncSelectionResizeHandles(selectionMeta());
          if (selectionActions) syncSelectionActions(true);
        }}
        window._incrementoEpubScrollTimer = setTimeout(reportProgress, 140);
      }};
      document.addEventListener('scroll', window._incrementoEpubScrollListener, true);

      setTimeout(function() {{
        if (STATE.linkFragment) {{
          window.incrementoOpenEpubAnchor(STATE.linkFragment);
        }} else if (Number(STATE.focusOffset) >= 0) {{
          const point = pointFromOffset(STATE.focusOffset);
          if (point && point.node && point.node.parentElement && point.node.parentElement.scrollIntoView) {{
            point.node.parentElement.scrollIntoView({{ block: 'center' }});
          }}
        }} else if (Number(STATE.scrollRatio) > 0) {{
          window.scrollTo(0, maxScroll() * Number(STATE.scrollRatio));
        }}
        if (STATE.searchQuery) {{
          try {{
            window.find(STATE.searchQuery, false, false, true, false, false, false);
          }} catch (err) {{}}
        }}
        if (STATE.passage && STATE.passage.quote && !revealPassage(STATE.passage)) {{
          send('incremento_epub_passage_status:' + JSON.stringify({{cardId: STATE.cardId, matched: false}}));
        }}
        renderReadMarker();
        reportProgress();
      }}, 60);
    }})();
    """


def _make_epub_button(
    dock,
    text: str,
    tooltip_text: str,
    *,
    icon=None,
    checkable: bool = False,
    icon_only: bool = False,
    accent: str = "",
) -> QToolButton:
    btn = QToolButton(dock)
    btn.setText(text)
    btn.setToolTip(tooltip_text)
    btn.setAutoRaise(False)
    btn.setCheckable(checkable)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setToolButtonStyle(
        Qt.ToolButtonStyle.ToolButtonIconOnly
        if icon_only
        else (
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon
            if icon is not None
            else Qt.ToolButtonStyle.ToolButtonTextOnly
        )
    )
    btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    if icon is not None:
        btn.setIcon(icon)
    base_style = (
        "QToolButton {"
        " padding: 3px 12px;"
        " border-radius: 4px;"
        " border: 1px solid #555;"
        " background: #333;"
        " color: #ddd;"
        " font-size: 13px;"
        " }"
        "QToolButton:hover { background: #444; }"
        "QToolButton:pressed { background: #4a4a4a; }"
        "QToolButton:disabled { color: #777; background: #292929; border-color: #444; }"
    )
    if checkable:
        base_style += (
            "QToolButton:checked {"
            " background: rgba(74,144,217,0.24);"
            " border-color: rgba(74,144,217,0.65);"
            " color: #eef5ff;"
            " }"
        )
    if accent:
        base_style += accent
    btn.setStyleSheet(base_style)
    return btn


def _epub_appearance():
    if _current_epub_card_id is None:
        return 'original'
    try:
        from ..backend.epub_appearance import get_appearance
    except ImportError:
        from backend.epub_appearance import get_appearance
    return get_appearance(_ADDON_DIR, _active_profile(), _current_epub_card_id)


def _set_epub_appearance(mode):
    if _epub_dock is None or _current_epub_card_id is None:
        return
    try:
        from ..backend.epub_appearance import set_appearance
    except ImportError:
        from backend.epub_appearance import set_appearance
    set_appearance(_ADDON_DIR, _active_profile(), _current_epub_card_id, mode)
    _apply_epub_appearance(mode)
    _refresh_epub_references(state='appearance')


def _apply_epub_appearance(mode):
    _run_epub_javascript(_epub_dock._view.page(),
        f'window.incrementoSetEpubAppearance({json.dumps(mode)});')
    for name in ('_appearance_combo', '_compact_appearance_combo'):
        combo = getattr(_epub_dock, name, None)
        if combo is not None:
            combo.blockSignals(True)
            combo.setCurrentIndex(combo.findData(mode))
            combo.blockSignals(False)


def _make_epub_appearance_combo(parent):
    combo = QComboBox(parent)
    combo.setAccessibleName(t('reader_epub_appearance'))
    for mode in ('original', 'dark', 'night'):
        combo.addItem(t('reader_pdf_appearance_' + mode), mode)
    combo.activated.connect(lambda index: _set_epub_appearance(combo.itemData(index)))
    return combo


def _make_epub_page_links_button(parent) -> QToolButton:
    label = _EPUB_TOOLBAR_TEXT["page_links"]
    reason = t("reader_epub_connections_hint")
    button = _make_epub_button(parent, label, reason)
    button.setAccessibleName(label)
    button.setAccessibleDescription(reason)
    button.clicked.connect(lambda: _open_epub_connections())
    return button


def _capture_epub_location(callback):
    if _epub_dock is None or _current_epub_card_id is None:
        return
    dock, profile, card, section = _epub_dock, _active_profile(), _current_epub_card_id, _current_epub_section_index
    page = dock._view.page()
    nonce = page.bridge_nonce()
    def ready(value):
        if (dock is not _epub_dock or profile != _active_profile() or card != _current_epub_card_id
                or section != _current_epub_section_index or nonce != page.bridge_nonce()):
            return
        if isinstance(value, dict) and value.get('cardId') == card:
            callback({'card_id': card, 'section': section, 'offset': value.get('focusOffset', -1),
                      'scroll': value.get('scrollRatio', _current_epub_scroll_ratio), 'passage': value.get('passage')})
    _run_epub_javascript(page, 'window.incrementoEpubCurrentLocation && window.incrementoEpubCurrentLocation();', ready)


def _open_epub_connections():
    try:
        from .epub_reference_workspace import show_connections
    except ImportError:
        from epub_reference_workspace import show_connections
    _capture_epub_location(lambda location: show_connections(location, owner=_epub_dock))


def _choose_epub_reference():
    try:
        from .epub_reference_workspace import choose_reference
    except ImportError:
        from epub_reference_workspace import choose_reference
    choose_reference(owner=_epub_dock)


def configured_epub_focus_mode(config=None):
    return bool(_config(config).get('epub_focus_mode', False))


def save_epub_focus_mode(enabled):
    try:
        cfg = load_addon_config(mw.addonManager, _ADDON_PKG)
        cfg['epub_focus_mode'] = bool(enabled)
        save_addon_config(mw.addonManager, _ADDON_PKG, cfg)
    except Exception:
        tooltip(t('reader_epub_focus_save_failed'))
        return False
    return True


def apply_epub_focus_preference(config=None):
    mode = getattr(_epub_dock, '_epub_focus_mode', None)
    if mode is not None:
        mode.set_enabled(configured_epub_focus_mode(config))


def _sync_epub_focus_buttons():
    mode = getattr(_epub_dock, '_epub_focus_mode', None)
    if mode is None:
        return
    for name in ('_focus_btn', '_compact_focus_btn'):
        button = getattr(_epub_dock, name, None)
        if button is not None:
            button.blockSignals(True)
            button.setChecked(mode.enabled)
            button.setEnabled(mode.available)
            button.blockSignals(False)


def _epub_reader_is_visible():
    if _epub_dock is None:
        return False
    mode = getattr(_epub_dock, '_epub_focus_mode', None)
    return mode.is_visible() if mode is not None else _epub_dock.isVisible()


def _stop_epub_focus():
    mode = getattr(_epub_dock, '_epub_focus_mode', None)
    if mode is not None:
        mode.stop()


def reset_for_profile_switch():
    global _current_epub_annotation_style
    _current_epub_annotation_style = 'highlight'
    global _epub_find_jobs
    if _epub_find_jobs is not None:
        _epub_find_jobs.close()
        _epub_find_jobs = None
    _clear_epub_find_state()
    global _epub_dock, _current_epub_card_id, _current_epub_filename, _epub_link_back_history
    try:
        from .epub_reference_workspace import reset_for_profile_switch as reset_references
    except ImportError:
        from epub_reference_workspace import reset_for_profile_switch as reset_references
    reset_references()
    _stop_epub_focus()
    _clear_epub_metadata_cache()
    dock, _epub_dock = _epub_dock, None
    _current_epub_card_id = _current_epub_filename = None
    _epub_link_back_history = []
    if _epub_dock is not None and hasattr(_epub_dock, '_passage_history'):
        _epub_dock._passage_history.clear()
    if dock is not None:
        dock._view.page()._bridge_nonce = ''
        dock.hide()
        dock.deleteLater()


def _make_epub_chip(parent, text: str) -> QLabel:
    label = QLabel(text, parent)
    label.setStyleSheet(
        "QLabel {"
        " color: #9ca6b4;"
        " background: rgba(255,255,255,0.04);"
        " border: 1px solid rgba(255,255,255,0.10);"
        " border-radius: 9px;"
        " padding: 2px 8px;"
        " font-size: 11px;"
        " }"
    )
    return label


def _make_epub_toggle(parent, text: str, *, checked: bool = False) -> QCheckBox:
    toggle = QCheckBox(text, parent)
    toggle.setChecked(bool(checked))
    toggle.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
    toggle.setCursor(Qt.CursorShape.PointingHandCursor)
    toggle.setStyleSheet(
        "QCheckBox {"
        " color: #d9dee7;"
        " spacing: 6px;"
        " padding: 2px 0;"
        " }"
        "QCheckBox::indicator {"
        " width: 14px;"
        " height: 14px;"
        " border-radius: 4px;"
        " border: 1px solid rgba(255,255,255,0.18);"
        " background: rgba(255,255,255,0.04);"
        " }"
        "QCheckBox::indicator:checked {"
        " border-color: rgba(74,144,217,0.75);"
        " background: rgba(74,144,217,0.30);"
        " }"
    )
    return toggle


def _compact_cluster(parent, *buttons):
    """Wrap related controls as a unit unless the entire pane is narrower."""
    cluster = QWidget(parent)
    flow = _FlowLayout(cluster, margin=0, h_spacing=2, v_spacing=4)
    for button in buttons:
        flow.addWidget(button)
    return cluster


def _make_epub_toolbar_stack(parent, title: str, *widgets: QWidget) -> QWidget:
    """Keep related actions inline, with a quiet optional subgroup label."""
    stack = QWidget(parent)
    stack.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
    row = QHBoxLayout(stack)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(8)
    if title:
        label = QLabel(title, stack)
        label.setStyleSheet("color: #a7a7af; font-size: 11px; font-weight: 600;")
        row.addWidget(label)
    actions = QWidget(stack)
    actions.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
    actions_row = _FlowLayout(actions, margin=0, h_spacing=6, v_spacing=6)
    for widget in widgets:
        actions_row.addWidget(widget)
    row.addWidget(actions)
    return stack


def _make_epub_progress_meter(
    parent,
    percent_label: QLabel,
    segments_host: QWidget,
) -> QWidget:
    """Create PDF's unlabelled, bordered read-progress meter."""
    meter = QFrame(parent)
    meter.setObjectName("incremento_epub_progress_meter")
    meter.setFrameShape(QFrame.Shape.NoFrame)
    meter.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    meter.setStyleSheet(
        "QFrame#incremento_epub_progress_meter {"
        " background: rgba(20,20,20,0.45);"
        " border: 1px solid rgba(120,120,120,0.35);"
        " border-radius: 10px;"
        " }"
    )
    row = QHBoxLayout(meter)
    row.setContentsMargins(8, 6, 8, 6)
    row.setSpacing(8)
    row.addWidget(percent_label)
    row.addWidget(segments_host)
    return meter


def _make_epub_compound_group(parent, title: str, *stacks: QWidget) -> QWidget:
    """Give each tool family a full-width, named row with wrapping actions."""
    frame = QFrame(parent)
    frame.setObjectName("incremento_epub_toolbar_group")
    frame.setAccessibleName(title)
    frame.setFrameShape(QFrame.Shape.NoFrame)
    frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    frame.setStyleSheet(
        "QFrame#incremento_epub_toolbar_group {"
        " border-top: 1px solid #39393e;"
        " }"
    )
    outer = _FlowLayout(frame, h_spacing=12, v_spacing=8)
    outer.setContentsMargins(8, 6, 8, 6)
    heading = QLabel(title, frame)
    heading.setStyleSheet("color: #c7c7cd; font-size: 11px; font-weight: 600;")
    heading.setFixedSize(110, 30)
    heading.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    heading.setWordWrap(True)
    outer.addWidget(heading)
    actions = QWidget(frame)
    row = _FlowLayout(actions, h_spacing=14, v_spacing=8)
    for stack in stacks:
        row.addWidget(stack)
    outer.addWidget(actions)
    return frame


def _epub_read_progress_state(
    *,
    read_section_index: int,
    section_count: int,
) -> dict[str, object]:
    """Return the EPUB equivalent of PDF's read range and ten-segment meter."""
    total = max(0, int(section_count or 0))
    if total <= 0:
        return {
            "read_count": 0,
            "percent": 0,
            "filled_segments": 0,
            "range_text": "",
        }
    read_count = max(0, min(int(read_section_index) + 1, total))
    percent = max(0, min(100, (read_count * 100 + (total // 2)) // total))
    filled = max(0, min(10, round((percent / 100) * 10)))
    return {
        "read_count": read_count,
        "percent": percent,
        "filled_segments": filled,
        "range_text": t("reader_read_sections", count=read_count) if read_count else "",
    }


def _normalize_epub_control_visibility(value: object) -> dict[str, bool]:
    source = value if isinstance(value, dict) else {}
    return {
        group_id: bool(source.get(group_id, True))
        for group_id, _label in _EPUB_CONTROL_GROUPS
    }


def _refresh_epub_dock_minimum_width() -> None:
    dock = _epub_dock
    if dock is None:
        return

    def refresh() -> None:
        if _epub_dock is dock:
            controls_scroll = getattr(dock, "_controls_scroll", None)
            if controls_scroll is not None:
                controls_scroll.updateGeometry()
            dock.setMinimumWidth(300)

    # Let Qt propagate new size hints through the nested toolbar first. A
    # synchronous reset immediately reuses the old minimum and locks it again.
    QTimer.singleShot(0, refresh)


def _apply_epub_control_visibility(value: object) -> None:
    if _epub_dock is None:
        return
    visibility = _normalize_epub_control_visibility(value)
    _epub_dock._epub_control_visibility = visibility
    groups = getattr(_epub_dock, "_control_groups", {})
    collapsed = getattr(_epub_dock, "_controls_collapsed", False)
    panel = getattr(_epub_dock, "_compact_panel", None)
    for group_id, visible in visibility.items():
        group = groups.get(group_id) if isinstance(groups, dict) else None
        if group is not None:
            group.setVisible(panel == group_id if collapsed else visible)
    group_layout = getattr(_epub_dock, "_control_groups_layout", None)
    invalidate = getattr(group_layout, "invalidate", None)
    if callable(invalidate):
        invalidate()
    for row_layout in getattr(_epub_dock, "_control_group_rows", ()):
        invalidate_row = getattr(row_layout, "invalidate", None)
        if callable(invalidate_row):
            invalidate_row()
    _refresh_epub_dock_minimum_width()


def save_epub_controls_collapsed(collapsed: bool, *, profile: str) -> bool:
    if type(collapsed) is not bool or not profile or profile != _active_profile():
        return False
    try:
        cfg = load_addon_config(mw.addonManager, _ADDON_PKG)
        cfg.setdefault('epub_controls_collapsed_by_profile', {}).setdefault(profile, {})['main'] = collapsed
        save_addon_config(mw.addonManager, _ADDON_PKG, cfg)
    except Exception:
        return False
    return True


def _set_epub_controls_collapsed(collapsed: bool, *, remember: bool = True) -> None:
    if _epub_dock is None:
        return
    is_collapsed = bool(collapsed)
    _epub_dock._controls_collapsed = is_collapsed
    _epub_dock._compact_panel = None
    _epub_dock._controls_expanded.setVisible(not is_collapsed)
    _epub_dock._controls_compact.setVisible(is_collapsed)
    if hasattr(_epub_dock, '_expanded_control_actions'):
        _epub_dock._expanded_control_actions.setVisible(not is_collapsed)
        for button in (_epub_dock._highlights_btn, _epub_dock._extract_btn,
                       _epub_dock._bookmark_add_btn, _epub_dock._all_review_btn):
            button.setVisible(not is_collapsed)
        _epub_dock._compact_options.setVisible(False)
        for button in _epub_dock._compact_drawer_buttons.values():
            button.setChecked(False)
        _apply_epub_control_visibility(_epub_dock._epub_control_visibility)
    if remember:
        save_epub_controls_collapsed(is_collapsed, profile=getattr(_epub_dock, '_controls_profile', ''))
    _refresh_epub_dock_minimum_width()


def _toggle_epub_compact_panel(panel: str) -> None:
    dock = _epub_dock
    if dock is None or not dock._controls_collapsed:
        return
    dock._compact_panel = None if dock._compact_panel == panel else panel
    dock._controls_expanded.setVisible(dock._compact_panel in ('annotation', 'review'))
    dock._compact_options.setVisible(dock._compact_panel == 'more')
    for name, button in dock._compact_drawer_buttons.items():
        button.setChecked(dock._compact_panel == name)
    _apply_epub_control_visibility(dock._epub_control_visibility)


def _make_epub_action_proxy(parent, original: QToolButton) -> QToolButton:
    """Use the same action path in compact and expanded controls."""
    proxy = _make_epub_button(parent, original.text(), original.toolTip(), checkable=original.isCheckable())
    proxy.setAccessibleName(original.accessibleName() or original.text())
    proxy.clicked.connect(lambda _checked=False: original.click())
    proxy.setEnabled(original.isEnabled())
    proxy.setChecked(original.isChecked())
    original._compact_proxies = [*getattr(original, '_compact_proxies', []), proxy]
    return proxy


def apply_epub_button_hints(config: dict | None = None) -> None:
    dock = _epub_dock
    if dock is None:
        return
    try:
        from .button_hints import document_button_hints
    except ImportError:
        from button_hints import document_button_hints
    hints = document_button_hints(_config(config), "epub")
    for action, button_names in (
        ("contents", ("_contents_btn", "_compact_contents_btn")),
        ("search", ("_search_btn", "_compact_search_btn")),
        ("previous", ("_prev_btn", "_compact_prev_btn")),
        ("next", ("_next_btn", "_compact_next_btn")),
        ("zoom_out", ("_text_smaller_btn",)),
        ("zoom_in", ("_text_larger_btn",)),
        ("mark_read", ("_read_to_here_btn",)),
        ("extract", ("_extract_btn",)),
        ("bookmark", ("_bookmark_add_btn",)),
        ("review_all", ("_all_review_btn",)),
        ("highlight", ("_highlight_btn",)),
        ("snapshot", ("_snapshot_btn",)),
    ):
        for name in button_names:
            button = getattr(dock, name)
            tooltip = hints.get(action, "")
            button.setToolTip(tooltip)
            for proxy in getattr(button, "_compact_proxies", ()):
                proxy.setToolTip(tooltip)


def _sync_epub_compact_action_states() -> None:
    for name in ('_highlight_btn', '_highlights_btn', '_read_to_here_btn', '_extract_btn', '_bookmark_add_btn', '_all_review_btn',
                 '_text_smaller_btn', '_text_larger_btn', '_read_marker_btn', '_limit_btn', '_cover_btn'):
        original = getattr(_epub_dock, name, None)
        for proxy in getattr(original, '_compact_proxies', ()):
            proxy.blockSignals(True)
            proxy.setEnabled(original.isEnabled())
            proxy.setChecked(original.isChecked())
            proxy.setToolTip(original.toolTip())
            if name == '_highlights_btn':
                proxy.setText(original.text().removeprefix('📑 '))
                proxy.setAccessibleName(proxy.text())
            proxy.blockSignals(False)


def _show_epub_control_chooser() -> None:
    if _epub_dock is None:
        return
    dialog = QDialog(mw)
    dialog.setProperty("incrementoButtonHints", True)
    dialog.setWindowTitle(t("reader_customize_epub_controls"))
    dialog.setModal(True)
    dialog.setAccessibleName(t("reader_customize_epub_accessible"))
    layout = QVBoxLayout(dialog)
    intro = QLabel(t("reader_customize_epub_intro"), dialog)
    intro.setWordWrap(True)
    layout.addWidget(intro)

    current = _normalize_epub_control_visibility(
        getattr(_epub_dock, "_epub_control_visibility", {})
    )
    checkboxes: dict[str, QCheckBox] = {}
    for group_id, label in _EPUB_CONTROL_GROUPS:
        checkbox = QCheckBox(label, dialog)
        checkbox.setChecked(current[group_id])
        checkbox.setAccessibleName(t("reader_show_epub_controls", group=label))
        checkboxes[group_id] = checkbox
        layout.addWidget(checkbox)

    actions = QHBoxLayout()
    show_all = QPushButton(t("reader_show_all"), dialog)
    actions.addWidget(show_all)
    actions.addStretch(1)
    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
        parent=dialog,
    )
    buttons.button(QDialogButtonBox.StandardButton.Ok).setText(t("reader_ok"))
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(t("reader_cancel"))
    actions.addWidget(buttons)
    layout.addLayout(actions)

    def _show_all_groups() -> None:
        for checkbox in checkboxes.values():
            checkbox.setChecked(True)

    qconnect(show_all.clicked, _show_all_groups)
    qconnect(buttons.accepted, dialog.accept)
    qconnect(buttons.rejected, dialog.reject)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return
    _apply_epub_control_visibility(
        {group_id: checkbox.isChecked() for group_id, checkbox in checkboxes.items()}
    )


def _sync_epub_link_back_buttons() -> None:
    if _epub_dock is None:
        return
    location, _remaining = _take_epub_link_back_history(_epub_link_back_history)
    available = bool(
        location
        and int(location["card_id"]) == int(_current_epub_card_id or 0)
        and str(location["filename"]) == str(_current_epub_filename or "")
    )
    history = getattr(_epub_dock, '_passage_history', None)
    cross_document = bool(history and history.available(_active_profile()))
    tooltip_text = (
        t("reader_jump_back_section", number=int(location['section_index']) + 1)
        if available and location is not None
        else t("reader_epub_jump_back_hint")
    )
    for name in ("_jump_back_btn", "_compact_jump_back_btn"):
        button = getattr(_epub_dock, name, None)
        if button is None:
            continue
        button.setEnabled(available or cross_document)
        button.setToolTip(t("reader_return_document") if cross_document and not available else tooltip_text)
        button.setAccessibleDescription(tooltip_text)


def _build_epub_dock() -> None:
    global _epub_dock

    _refresh_epub_toolbar_text()

    dock = QDockWidget("EPUB", mw)
    dock.setObjectName("incremento_epub_dock")
    dock.setMinimumWidth(300)
    dock._controls_profile = _active_profile()

    container = QWidget(dock)
    layout = QVBoxLayout(container)
    layout.setContentsMargins(6, 6, 6, 6)
    layout.setSpacing(6)

    # Retain legacy programmatic controls without letting unlaid Qt children
    # float at the dock origin over Anki's native Close/Float buttons.
    legacy_controls_host = QWidget(dock)
    legacy_controls_host.setVisible(False)
    dock._legacy_controls_host = legacy_controls_host

    dock._prev_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["previous_page"],
        t("reader_epub_previous_tooltip"),
    )
    dock._contents_btn = _make_epub_button(dock, t("reader_contents"), t("reader_contents_hint"))
    dock._next_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["next_page"],
        t("reader_epub_next_tooltip"),
    )
    dock._location_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["page_location"].format(current="—", total="—"),
        t("reader_epub_go_to_page"),
    )
    dock._location_btn.setMinimumWidth(170)
    dock._location_btn.setStyleSheet(
        dock._location_btn.styleSheet()
        + "QToolButton { font-size: 15px; font-weight: 700; }"
    )
    dock._title_lbl = dock._location_btn
    dock._cards_chip = _make_epub_chip(legacy_controls_host, t("reader_epub_cards_count", count=0))
    dock._highlights_chip = _make_epub_chip(legacy_controls_host, t("reader_epub_highlights_zero"))
    dock._highlight_extract_cb = _make_epub_toggle(
        dock,
        t("reader_highlight_when_extracting"),
        checked=configured_highlight_when_extracting(),
    )

    dock._add_card_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["add_card"],
        t("reader_epub_add_card_tooltip"),
    )
    dock._extract_btn = _make_epub_button(
        legacy_controls_host,
        t("reader_extract"),
        t("reader_epub_extract_tooltip"),
    )
    dock._browser_btn = _make_epub_button(
        legacy_controls_host,
        t("reader_browser"),
        t("reader_epub_browser_tooltip"),
    )
    dock._all_cards_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["open_all_in_browser"],
        t("reader_epub_open_all_cards"),
    )
    dock._due_review_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["review_due"],
        t("reader_epub_review_due_tooltip"),
    )
    dock._all_review_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["review_all"],
        t("reader_epub_review_all_tooltip"),
    )
    dock._limit_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["reading_limit"],
        t("reader_epub_limit_tooltip"),
    )
    dock._text_smaller_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["zoom_out"],
        t("reader_decrease_text_size"),
    )
    dock._text_scale_lbl = QLabel("100%", dock)
    dock._text_scale_lbl.setMinimumWidth(54)
    dock._text_scale_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    dock._text_scale_lbl.setStyleSheet("font-size: 15px; font-weight: 700; color: #d9dee7;")
    dock._text_larger_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["zoom_in"],
        t("reader_increase_text_size"),
    )
    dock._highlight_btn = _make_epub_button(
        dock,
        t("reader_mark_selection"),
        t("reader_epub_highlight_tooltip"),
    )
    dock._annotation_style_combo = QComboBox(dock)
    for style in ANNOTATION_STYLES:
        dock._annotation_style_combo.addItem(t(f'reader_style_{style}'), style)
    dock._annotation_style_combo.setCurrentIndex(ANNOTATION_STYLES.index(_current_epub_annotation_style))
    dock._annotation_style_combo.setAccessibleName(t('reader_annotation_style'))
    dock._annotation_style_combo.setToolTip(t('reader_annotation_style_help'))
    dock._highlight_color_buttons = {}
    for color_name, solid_color in _EPUB_HIGHLIGHT_COLORS.items():
        color_btn = _make_epub_button(
            dock,
            "",
            t("reader_highlight_color", color=t(f"reader_color_{color_name}")),
            checkable=True,
            icon_only=True,
            accent=(
                f"QToolButton {{ background: {solid_color}; border: 2px solid transparent;"
                " border-radius: 6px; padding: 0; }"
                f"QToolButton:checked {{ background: {solid_color}; border: 2px solid white; }}"
            ),
        )
        color_btn.setFixedSize(22, 22)
        color_btn.setAccessibleName(t("reader_use_highlight_color", color=t(f"reader_color_{color_name}")))
        color_btn.setChecked(color_name == _current_epub_highlight_color)
        dock._highlight_color_buttons[color_name] = color_btn
    dock._more_colors_btn = _make_epub_button(
        dock, _EPUB_TOOLBAR_TEXT["more_colors"], t("reader_choose_annotation_color"),
    )
    dock._default_color_btn = _make_epub_button(
        dock, _EPUB_TOOLBAR_TEXT['default_annotation_color'], t('reader_default_annotation_color_help'),
    )
    try:
        from .highlight_color_dialog import set_default_color_button
    except ImportError:
        from highlight_color_dialog import set_default_color_button
    set_default_color_button(dock._default_color_btn,
        configured_reader_default_highlight_color(_config(), _active_profile()))
    dock._snapshot_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["snapshot"],
        t("reader_epub_snapshot_tooltip"),
    )
    dock._cover_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["regenerate_cover"],
        t("reader_epub_cover_tooltip"),
    )
    dock._bookmark_add_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["bookmark"],
        t("reader_epub_bookmark_tooltip"),
    )
    dock._read_marker_btn = _make_epub_button(
        dock,
        t("reader_exact_read_marker"),
        t("reader_epub_exact_marker_tooltip"),
        checkable=True,
        accent=(
            "QToolButton:checked { background: rgba(14,165,233,0.24);"
            " border-color: rgba(14,165,233,0.72); color: #ecfeff; }"
        ),
    )
    dock._read_to_here_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["read_to_here"],
        t("reader_epub_read_to_here_tooltip"),
        checkable=True,
        accent=(
            "QToolButton { border-color: rgba(34,197,94,0.60); }"
            "QToolButton:checked { background: rgba(34,197,94,0.30);"
            " border-color: rgba(34,197,94,0.70); color: #86efac; }"
        ),
    )
    dock._read_range_chip = _make_epub_chip(dock, "")
    dock._bookmarks_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["bookmarks"].format(count=0),
        t("reader_epub_bookmarks_tooltip"),
        checkable=True,
    )
    dock._highlights_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["highlights"].format(count=0),
        t("reader_epub_highlights_tooltip"),
        checkable=True,
    )
    dock._sources_btn = _make_epub_button(
        legacy_controls_host,
        t("reader_details"),
        t("reader_epub_details_tooltip"),
        checkable=True,
    )
    dock._page_cards_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["page_cards"].format(count=0),
        t("reader_epub_page_cards_tooltip", count=0),
    )
    dock._page_cards_btn.setVisible(False)
    dock._finished_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["finished_reading"],
        t("reader_epub_finished_tooltip"),
        checkable=True,
        accent=(
            "QToolButton { border-color: rgba(178,79,79,0.35); background: rgba(140,48,48,0.10); }"
            "QToolButton:hover { background: rgba(140,48,48,0.16); border-color: rgba(178,79,79,0.55); }"
            "QToolButton:checked { background: rgba(77,156,92,0.22); border-color: rgba(77,156,92,0.60); }"
        ),
    )
    dock._links_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["clickable_links"].format(state=t("reader_off")),
        t("reader_epub_links_enable"),
        checkable=True,
    )
    dock._jump_back_btn = _make_epub_button(
        dock,
        _EPUB_TOOLBAR_TEXT["jump_back"],
        t("reader_epub_jump_back_hint"),
    )
    dock._page_links_btn = _make_epub_page_links_button(dock)
    dock._customize_controls_btn = _make_epub_button(
        dock,
        t("reader_customize_controls"),
        t("reader_epub_choose_controls"),
    )
    dock._minimize_controls_btn = _make_epub_button(
        dock,
        t("reader_minimize_controls_label"),
        t("reader_epub_minimize_controls"),
    )
    dock._progress_percent_lbl = QLabel("0%", dock)
    dock._progress_percent_lbl.setMinimumWidth(36)
    dock._progress_percent_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    dock._progress_percent_lbl.setStyleSheet("font-size: 12px; font-weight: 700; color: #d9dee7;")
    dock._progress_segments_host = QWidget(dock)
    progress_segments_layout = QHBoxLayout(dock._progress_segments_host)
    progress_segments_layout.setContentsMargins(0, 0, 0, 0)
    progress_segments_layout.setSpacing(3)
    dock._progress_segments = []
    for _index in range(10):
        segment = QFrame(dock._progress_segments_host)
        segment.setFixedSize(14, 20)
        dock._progress_segments.append(segment)
        progress_segments_layout.addWidget(segment)
    configure_reader_shell_buttons(
        "epub",
        {
            "back": dock._prev_btn,
            "extract": dock._extract_btn,
            "bookmark": dock._bookmark_add_btn,
            "review_all": dock._all_review_btn,
            "status": dock._finished_btn,
        },
        preserve_text={"back", "bookmark", "review_all", "status"},
    )
    dock._finished_btn.setToolTip(t("reader_epub_finished_tooltip"))
    dock._links_btn.setAccessibleName(t("reader_epub_links_accessible"))
    dock._jump_back_btn.setAccessibleName(t("reader_epub_jump_back_accessible"))
    dock._customize_controls_btn.setAccessibleName(t("reader_customize_epub_accessible"))
    dock._minimize_controls_btn.setAccessibleName(t("reader_epub_minimize_accessible"))
    dock._location_btn.setAccessibleName(t("reader_epub_page_location_accessible"))
    dock._cards_chip.setAccessibleName(t("reader_epub_card_count_accessible"))
    dock._highlights_chip.setAccessibleName(t("reader_epub_highlight_count_accessible"))

    controls_host = QFrame(dock)
    controls_host.setObjectName("incremento_epub_controls")
    controls_host.setStyleSheet(
        "QFrame#incremento_epub_controls {"
        " background: rgba(30,30,30,0.96);"
        " border-top: 1px solid rgba(130,130,130,0.35);"
        " border-radius: 8px;"
        " }"
    )
    controls_layout = QVBoxLayout(controls_host)
    controls_layout.setContentsMargins(6, 5, 6, 6)
    controls_layout.setSpacing(5)
    queue_next_label = t("reader_bookshelf_queue_next")
    dock._book_actions = QWidget(controls_host)
    book_flow = _FlowLayout(dock._book_actions, margin=0, h_spacing=6, v_spacing=4)
    dock._read_next_book_btn = _make_epub_button(dock._book_actions, queue_next_label, queue_next_label)
    dock._read_next_book_btn.hide()
    qconnect(dock._read_next_book_btn.clicked, _read_next_epub_queued_book)
    book_flow.addWidget(dock._read_next_book_btn)
    plan_label = t("reader_bookshelf_plan_mark_complete")
    dock._plan_complete_btn = _make_epub_button(dock._book_actions, plan_label, t("reader_bookshelf_plan"))
    dock._plan_complete_btn.hide()
    qconnect(dock._plan_complete_btn.clicked, _toggle_epub_plan_completion)
    book_flow.addWidget(dock._plan_complete_btn)
    dock._book_actions.hide()
    controls_layout.addWidget(dock._book_actions)

    controls_expanded = QWidget(controls_host)
    expanded_layout = QVBoxLayout(controls_expanded)
    expanded_layout.setContentsMargins(0, 0, 0, 0)
    expanded_layout.setSpacing(4)
    control_actions_host = QWidget(controls_expanded)
    dock._expanded_control_actions = control_actions_host
    control_actions = _FlowLayout(control_actions_host, margin=0, h_spacing=6, v_spacing=4)
    dock._focus_btn = _make_epub_button(controls_expanded, t('reader_epub_focus_mode'),
                                       t('reader_epub_focus_mode_hint'), checkable=True)
    dock._reference_btn = _make_epub_button(controls_expanded, t('reader_epub_reference'),
                                           t('reader_epub_reference_hint'))
    dock._focus_btn.clicked.connect(lambda checked: dock._epub_focus_mode.request_enabled(checked))
    dock._reference_btn.clicked.connect(_choose_epub_reference)
    dock._appearance_combo = _make_epub_appearance_combo(controls_expanded)
    control_actions.addWidget(dock._focus_btn)
    control_actions.addWidget(dock._reference_btn)
    control_actions.addWidget(dock._customize_controls_btn)
    control_actions.addWidget(dock._minimize_controls_btn)
    expanded_layout.addWidget(control_actions_host)

    toolbar_spec = reader_toolbar_clone_spec("epub")
    toolbar_rows = reader_toolbar_expanded_group_rows("epub")
    groups_host = QWidget(controls_expanded)
    groups_layout = QVBoxLayout(groups_host)
    groups_layout.setContentsMargins(0, 0, 0, 0)
    groups_layout.setSpacing(6)

    dock._search_btn = _make_epub_button(groups_host, t('reader_search'), t('reader_epub_search_accessible'))
    dock._search_btn.clicked.connect(open_current_document_find)
    navigate_stack = _make_epub_toolbar_stack(
        groups_host,
        "",
        dock._contents_btn,
        dock._search_btn,
        dock._prev_btn,
        dock._location_btn,
        dock._next_btn,
    )
    zoom_stack = _make_epub_toolbar_stack(
        groups_host,
        t("reader_zoom"),
        dock._text_smaller_btn,
        dock._text_scale_lbl,
        dock._text_larger_btn,
    )
    appearance_stack = _make_epub_toolbar_stack(
        groups_host, t("reader_epub_appearance"), dock._appearance_combo,
    )
    reading_stack = _make_epub_toolbar_stack(
        groups_host,
        "",
        dock._read_to_here_btn,
        dock._read_marker_btn,
        dock._links_btn,
        dock._jump_back_btn,
        dock._page_links_btn,
        dock._read_range_chip,
    )
    progress_meter = _make_epub_progress_meter(
        groups_host,
        dock._progress_percent_lbl,
        dock._progress_segments_host,
    )
    annotate_stack = _make_epub_toolbar_stack(
        groups_host,
        "",
        dock._annotation_style_combo,
        dock._highlight_btn,
        dock._default_color_btn,
        *dock._highlight_color_buttons.values(),
        dock._more_colors_btn,
        dock._highlight_extract_cb,
    )
    # Keep appearance controls a wrapping cluster beside Capture on wide panes.
    annotate_stack.setMaximumWidth(650)
    capture_stack = _make_epub_toolbar_stack(
        groups_host,
        t("reader_capture"),
        dock._extract_btn,
        dock._snapshot_btn,
        dock._highlights_btn,
        dock._bookmark_add_btn,
        dock._bookmarks_btn,
    )
    review_stack = _make_epub_toolbar_stack(
        groups_host,
        "",
        dock._due_review_btn,
        dock._all_review_btn,
        dock._limit_btn,
        dock._cover_btn,
    )
    cards_stack = _make_epub_toolbar_stack(
        groups_host,
        t("reader_cards"),
        dock._all_cards_btn,
        dock._page_cards_btn,
        dock._add_card_btn,
    )
    dock._finished_status = _make_epub_toolbar_stack(
        groups_host,
        t("reader_status"),
        dock._finished_btn,
    )
    control_groups = {
        "navigation": _make_epub_compound_group(groups_host, t("reader_navigation"), navigate_stack, zoom_stack, appearance_stack),
        "reading": _make_epub_compound_group(groups_host, t("reader_reading"), reading_stack, progress_meter),
        "annotation": _make_epub_compound_group(groups_host, t("reader_annotation_capture"), annotate_stack, capture_stack),
        "review": _make_epub_compound_group(groups_host, t("reader_review_cards"), review_stack, cards_stack, dock._finished_status),
    }
    if tuple(control_groups) != tuple(group_id for group_id, _label, _sections in toolbar_spec):
        raise RuntimeError("EPUB toolbar groups no longer match the PDF reference contract.")
    control_group_rows = []
    for row_group_ids in toolbar_rows:
        row_host = QWidget(groups_host)
        row_layout = QVBoxLayout(row_host)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(6)
        for group_id in row_group_ids:
            row_layout.addWidget(control_groups[group_id])
        groups_layout.addWidget(row_host)
        control_group_rows.append(row_layout)
    expanded_layout.addWidget(groups_host)

    dock._limit_status_widget = QFrame(controls_expanded)
    dock._limit_status_widget.setStyleSheet(
        "QFrame { background: rgba(245,158,11,0.10);"
        " border: 1px solid rgba(245,158,11,0.35); border-radius: 8px; }"
    )
    limit_status_layout = QHBoxLayout(dock._limit_status_widget)
    limit_status_layout.setContentsMargins(10, 5, 10, 5)
    dock._limit_status_lbl = QLabel("", dock._limit_status_widget)
    dock._limit_status_lbl.setWordWrap(True)
    dock._limit_status_lbl.setStyleSheet("color: #f6c86b; font-size: 12px;")
    limit_status_layout.addWidget(dock._limit_status_lbl, 1)
    dock._limit_status_widget.setVisible(False)
    controls_layout.addWidget(dock._limit_status_widget)

    controls_compact = QWidget(controls_host)
    compact_column = QVBoxLayout(controls_compact)
    compact_column.setContentsMargins(0, 0, 0, 0)
    compact_column.setSpacing(6)
    compact_navigation = QWidget(controls_compact)
    compact_layout = _FlowLayout(compact_navigation, margin=0, h_spacing=6, v_spacing=4)
    compact_column.addWidget(compact_navigation)
    dock._compact_contents_btn = _make_epub_button(controls_compact, t("reader_contents"), t("reader_contents_hint"))
    dock._compact_prev_btn = _make_epub_button(
        controls_compact,
        _EPUB_TOOLBAR_TEXT["previous_page"],
        t("reader_epub_previous_tooltip"),
    )
    dock._compact_location_btn = _make_epub_button(
        controls_compact,
        _EPUB_TOOLBAR_TEXT["page_location"].format(current="—", total="—"),
        t("reader_epub_go_to_page"),
    )
    dock._compact_location_btn.setMinimumWidth(132)
    dock._compact_title_lbl = dock._compact_location_btn
    dock._compact_next_btn = _make_epub_button(
        controls_compact,
        _EPUB_TOOLBAR_TEXT["next_page"],
        t("reader_epub_next_tooltip"),
    )
    dock._compact_scale_lbl = QLabel("100%", controls_compact)
    dock._compact_scale_lbl.setMinimumWidth(48)
    dock._compact_scale_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    dock._compact_scale_lbl.setStyleSheet("font-weight: 700; color: #d4d4d8;")
    dock._compact_links_btn = _make_epub_button(
        controls_compact,
        _EPUB_TOOLBAR_TEXT["clickable_links"].format(state=t("reader_off")),
        t("reader_epub_links_enable"),
        checkable=True,
    )
    dock._compact_jump_back_btn = _make_epub_button(
        controls_compact,
        _EPUB_TOOLBAR_TEXT["jump_back"],
        t("reader_epub_jump_back_hint"),
    )
    dock._compact_page_links_btn = _make_epub_page_links_button(controls_compact)
    dock._show_controls_btn = _make_epub_button(
        controls_compact,
        t("reader_show_controls"),
        t("reader_epub_show_full_controls"),
    )
    dock._compact_customize_controls_btn = _make_epub_button(
        controls_compact,
        t("reader_customize"),
        t("reader_epub_choose_controls"),
    )
    configure_reader_shell_buttons(
        "epub",
        {"back": dock._compact_prev_btn},
        preserve_text={"back"},
    )
    dock._compact_location_btn.setAccessibleName(t("reader_epub_compact_location_accessible"))
    dock._compact_links_btn.setAccessibleName(t("reader_epub_links_accessible"))
    dock._compact_jump_back_btn.setAccessibleName(t("reader_epub_jump_back_accessible"))
    controls_host.setAccessibleName(t("reader_epub_controls_accessible"))
    dock._compact_search_btn = _make_epub_button(controls_compact, t('reader_search'), t('reader_epub_search_accessible'))
    dock._compact_search_btn.clicked.connect(open_current_document_find)
    dock._compact_smaller_btn = _make_epub_action_proxy(controls_compact, dock._text_smaller_btn)
    dock._compact_larger_btn = _make_epub_action_proxy(controls_compact, dock._text_larger_btn)
    compact_layout.addWidget(dock._compact_contents_btn)
    compact_layout.addWidget(dock._compact_search_btn)
    compact_layout.addWidget(_compact_cluster(compact_navigation, dock._compact_prev_btn,
                                             dock._compact_location_btn, dock._compact_next_btn))
    compact_layout.addWidget(_compact_cluster(compact_navigation, dock._compact_smaller_btn,
                                             dock._compact_scale_lbl, dock._compact_larger_btn))

    compact_actions = QWidget(controls_compact)
    actions_flow = _FlowLayout(compact_actions, margin=0, h_spacing=6, v_spacing=4)
    compact_column.addWidget(compact_actions)
    dock._compact_read_btn = _make_epub_action_proxy(compact_actions, dock._read_to_here_btn)
    dock._compact_read_btn.setStyleSheet(dock._read_to_here_btn.styleSheet()
        + 'QToolButton { background: #17452e; border-color: #328059; color: #9ce7b7; }')
    dock._compact_highlight_btn = _make_epub_action_proxy(compact_actions, dock._highlight_btn)
    dock._compact_highlight_btn.setText(dock._annotation_style_combo.currentText())
    dock._compact_highlight_btn.setAccessibleName(dock._annotation_style_combo.currentText())
    dock._compact_highlight_btn.setAccessibleDescription(t('reader_mark_selection'))
    dock._compact_highlight_btn.setIcon(dock._default_color_btn.icon())
    dock._compact_highlight_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    dock._annotation_style_combo.currentTextChanged.connect(dock._compact_highlight_btn.setText)
    dock._annotation_style_combo.currentTextChanged.connect(dock._compact_highlight_btn.setAccessibleName)
    dock._compact_highlights_btn = _make_epub_action_proxy(compact_actions, dock._highlights_btn)
    dock._compact_highlights_btn.setText(t('reader_highlights_count', count=0))
    dock._compact_extract_btn = _make_epub_action_proxy(compact_actions, dock._extract_btn)
    dock._compact_bookmark_btn = _make_epub_action_proxy(compact_actions, dock._bookmark_add_btn)
    dock._compact_bookmark_btn.setText(f"☆ {t('reader_bookmark')}")
    dock._compact_review_btn = _make_epub_action_proxy(compact_actions, dock._all_review_btn)
    dock._compact_review_btn.setText(t('reader_review_all'))
    dock._compact_annotate_btn = _make_epub_button(compact_actions, t('reader_annotate'), t('reader_annotation_capture'), checkable=True)
    dock._compact_review_options_btn = _make_epub_button(compact_actions, '▾', t('reader_review_cards'), checkable=True)
    dock._compact_review_options_btn.setAccessibleName(t('reader_review_cards'))
    dock._compact_more_btn = _make_epub_button(compact_actions, t('reader_more'), t('reader_choose_controls'), checkable=True)
    dock._compact_drawer_buttons = {'annotation': dock._compact_annotate_btn,
        'review': dock._compact_review_options_btn, 'more': dock._compact_more_btn}
    for name, button in dock._compact_drawer_buttons.items():
        button.clicked.connect(lambda _checked=False, panel=name: _toggle_epub_compact_panel(panel))
    for widget in (dock._compact_read_btn, dock._compact_highlight_btn, dock._compact_annotate_btn,
                   dock._compact_highlights_btn, dock._compact_extract_btn, dock._compact_bookmark_btn,
                   _compact_cluster(compact_actions, dock._compact_review_btn, dock._compact_review_options_btn)):
        actions_flow.addWidget(widget)

    compact_status = QWidget(controls_compact)
    status_flow = _FlowLayout(compact_status, margin=0, h_spacing=6, v_spacing=4)
    compact_column.addWidget(compact_status)
    for widget in (dock._compact_links_btn, dock._compact_jump_back_btn, dock._compact_page_links_btn):
        status_flow.addWidget(widget)
    progress = QWidget(compact_status)
    progress_column = QVBoxLayout(progress)
    progress_column.setContentsMargins(8, 0, 4, 0)
    progress_column.setSpacing(4)
    dock._compact_progress_lbl = QLabel(t('reader_linear_progress', percent=0), progress)
    dock._compact_progress_lbl.setStyleSheet('color: #c8c8cf; font-size: 12px;')
    dock._compact_progress = QProgressBar(progress)
    dock._compact_progress.setRange(0, 100)
    dock._compact_progress.setValue(0)
    dock._compact_progress.setTextVisible(False)
    dock._compact_progress.setFixedHeight(4)
    dock._compact_progress.setMinimumWidth(140)
    dock._compact_progress.setAccessibleName(t('reader_read_progress'))
    dock._compact_progress.setStyleSheet('QProgressBar { border: none; border-radius: 2px; background: #444; }'
        'QProgressBar::chunk { background: #6bc694; border-radius: 2px; }')
    progress_column.addWidget(dock._compact_progress_lbl)
    progress_column.addWidget(dock._compact_progress)
    status_flow.addWidget(progress)
    status_flow.addWidget(_compact_cluster(compact_status, dock._compact_more_btn, dock._show_controls_btn))
    # Keep emphasis on the current marking tool, read state and palette.
    emphasized = (dock._compact_read_btn, dock._compact_highlight_btn, dock._read_to_here_btn,
                  dock._finished_btn, dock._highlight_btn, *dock._highlight_color_buttons.values())
    for button in controls_compact.findChildren(QToolButton) + groups_host.findChildren(QToolButton):
        if button in emphasized:
            continue
        button.setStyleSheet(button.styleSheet() + (
            'QToolButton { padding: 3px 8px; border-radius: 6px; }'
            'QToolButton:!checked:!hover:!pressed:!focus { background: transparent; border-color: transparent; }'
            'QToolButton:focus { border: 1px solid #79baff; }'
        ))
    dock._compact_options = QWidget(controls_compact)
    options_flow = _FlowLayout(dock._compact_options, margin=0, h_spacing=6, v_spacing=6)
    compact_column.addWidget(dock._compact_options)
    dock._compact_focus_btn = _make_epub_button(dock._compact_options, t('reader_epub_focus_mode'),
                                               t('reader_epub_focus_mode_hint'), checkable=True)
    dock._compact_reference_btn = _make_epub_button(dock._compact_options, t('reader_epub_reference'),
                                                   t('reader_epub_reference_hint'))
    dock._compact_focus_btn.clicked.connect(lambda checked: dock._epub_focus_mode.request_enabled(checked))
    dock._compact_reference_btn.clicked.connect(_choose_epub_reference)
    dock._compact_appearance_combo = _make_epub_appearance_combo(dock._compact_options)
    for widget in (dock._compact_appearance_combo, dock._compact_focus_btn, dock._compact_reference_btn,
                   dock._compact_customize_controls_btn):
        options_flow.addWidget(widget)
    for original in (dock._read_marker_btn, dock._limit_btn, dock._cover_btn):
        options_flow.addWidget(_make_epub_action_proxy(dock._compact_options, original))
    dock._compact_options.setVisible(False)
    controls_layout.addWidget(controls_compact)
    controls_layout.addWidget(controls_expanded)
    dock._coverage_label = QLabel('', controls_host)
    dock._coverage_label.setWordWrap(True)
    dock._coverage_label.setAccessibleName(t('reader_coverage_accessible'))
    dock._coverage_label.hide()
    controls_layout.addWidget(dock._coverage_label)
    dock._markdown_edit_btn = QPushButton(t('imports_markdown_edit_button'), controls_host)
    dock._markdown_edit_btn.setAccessibleName(t('imports_markdown_edit_button'))
    dock._markdown_edit_btn.clicked.connect(edit_current_markdown_document)
    dock._markdown_edit_btn.setVisible(False)
    markdown_actions = QHBoxLayout()
    markdown_actions.addStretch()
    markdown_actions.addWidget(dock._markdown_edit_btn)
    dock._markdown_export_btn = QPushButton(t('imports_export_document'), controls_host)
    dock._markdown_export_btn.setAccessibleName(t('imports_export_document'))
    dock._markdown_export_btn.clicked.connect(export_current_markdown_document)
    dock._markdown_export_btn.setVisible(False)
    markdown_actions.addWidget(dock._markdown_export_btn)
    controls_layout.addLayout(markdown_actions)
    controls_compact.setVisible(False)
    dock._controls_host = controls_host
    dock._controls_expanded = controls_expanded
    dock._controls_compact = controls_compact
    dock._controls_collapsed = False
    dock._compact_panel = None
    dock._control_groups = control_groups
    dock._control_groups_layout = groups_layout
    dock._control_group_rows = tuple(control_group_rows)
    dock._epub_control_visibility = _normalize_epub_control_visibility({})

    find_bar = QWidget(groups_host)
    find_layout = _FlowLayout(find_bar, margin=0, h_spacing=6, v_spacing=6, center_lines=True)
    dock._find_label = QLabel(t("reader_find"), find_bar)
    dock._find_label.setStyleSheet("color: #d4d4d8; font-weight: 600;")
    dock._find_input = QLineEdit(find_bar)
    dock._find_input.setPlaceholderText(t("reader_epub_search_placeholder"))
    dock._find_input.setFixedWidth(260)
    dock._find_count_lbl = QLabel("", find_bar)
    dock._find_count_lbl.setStyleSheet("color: #a0aec0; font-size: 12px;")
    dock._find_prev_btn = QPushButton(t("reader_prev_short"), find_bar)
    dock._find_next_btn = QPushButton(t("reader_next_short"), find_bar)
    dock._find_close_btn = QPushButton(t("reader_close"), find_bar)
    dock._find_all_btn = QPushButton(t("reader_all"), find_bar)
    find_layout.addWidget(dock._find_label)
    find_layout.addWidget(dock._find_input)
    find_layout.addWidget(dock._find_count_lbl)
    find_layout.addWidget(dock._find_prev_btn)
    find_layout.addWidget(dock._find_next_btn)
    find_layout.addWidget(dock._find_close_btn)
    find_layout.addWidget(dock._find_all_btn)
    find_bar.setVisible(False)
    dock._find_bar = find_bar
    dock._find_input.setAccessibleName(t("reader_epub_search_accessible"))
    QShortcut(QKeySequence("Escape"), find_bar).activated.connect(_close_epub_find_bar)
    controls_layout.insertWidget(1, find_bar)

    profile = QWebEngineProfile(dock)
    interceptor = _EpubRequestInterceptor(profile)
    profile.setUrlRequestInterceptor(interceptor)
    page = _EpubDockPage(profile, dock, interceptor)
    s = page.settings()
    s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
    s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False)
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
        lambda position, current_view=view: _show_epub_reader_context_menu(
            current_view,
            position,
        ),
    )
    bind_epub_view_shortcuts(view, page, open_current_document_find, _adjust_epub_text_scale)
    dock._epub_profile = profile
    dock._epub_request_interceptor = interceptor
    dock._view = view
    layout.addWidget(view, stretch=1)

    dock._sources = QTextBrowser()
    dock._sources.setMaximumHeight(120)
    dock._sources.setOpenLinks(False)
    dock._sources.setOpenExternalLinks(False)
    dock._sources.anchorClicked.connect(_open_source_link)
    dock._sources.setVisible(False)
    dock._sources_scope = "all"
    layout.addWidget(dock._sources)

    dock._bookmarks_panel = QTextBrowser()
    dock._bookmarks_panel.setMaximumHeight(150)
    dock._bookmarks_panel.setOpenLinks(False)
    dock._bookmarks_panel.setOpenExternalLinks(False)
    dock._bookmarks_panel.anchorClicked.connect(_open_epub_bookmark_link)
    dock._bookmarks_panel.setVisible(False)
    layout.addWidget(dock._bookmarks_panel)
    controls_scroll = _EpubControlsArea(container)
    controls_scroll.setWidget(dock._controls_host)
    controls_scroll.setAccessibleName(t("reader_epub_controls_accessible"))
    dock._controls_scroll = controls_scroll
    layout.addWidget(controls_scroll)

    def _on_visibility_changed(visible: bool = False) -> None:
        global _epub_find_jobs
        if visible or not dock.isHidden():
            # Qt emits False for an inactive tab; the document is still open.
            return
        if _epub_find_jobs is not None and not _epub_reader_is_visible():
            _epub_find_jobs.close()
            _epub_find_jobs = None
        _clear_epub_metadata_cache()
        if _cb_epub_view_stopped:
            try:
                _cb_epub_view_stopped(_current_epub_card_id)
            except Exception:
                pass

    try:
        from .pdf_focus_mode import PdfFocusMode
    except ImportError:
        from pdf_focus_mode import PdfFocusMode
    dock._epub_focus_mode = PdfFocusMode(mw, dock, container,
        enabled=configured_epub_focus_mode(), save_preference=save_epub_focus_mode,
        state_changed=_sync_epub_focus_buttons, on_close=_on_visibility_changed)
    mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
    dock.visibilityChanged.connect(_on_visibility_changed)

    qconnect(dock._prev_btn.clicked, lambda: _jump_relative(-1))
    qconnect(dock._next_btn.clicked, lambda: _jump_relative(1))
    qconnect(dock._location_btn.clicked, _open_epub_page_jump_dialog)
    qconnect(dock._extract_btn.clicked, lambda: _trigger_epub_extract_shortcut(0))
    qconnect(dock._add_card_btn.clicked, lambda: _cb_open_add_card_dock and _cb_open_add_card_dock())
    qconnect(dock._browser_btn.clicked, _browse_current_epub_note)
    qconnect(dock._all_cards_btn.clicked, _open_all_epub_cards_in_browser)
    qconnect(dock._page_cards_btn.clicked, _open_current_epub_page_cards_in_browser)
    qconnect(
        dock._due_review_btn.clicked,
        lambda: _current_epub_card_id
        and _offer_due_review_for_epub(int(_current_epub_card_id), force=True),
    )
    qconnect(
        dock._all_review_btn.clicked,
        lambda: _current_epub_card_id
        and _start_all_epub_review(int(_current_epub_card_id)),
    )
    qconnect(dock._limit_btn.clicked, lambda: _current_epub_card_id and _open_epub_limit_dialog(int(_current_epub_card_id)))
    qconnect(dock._text_smaller_btn.clicked, lambda: _adjust_epub_text_scale(-0.1))
    qconnect(dock._text_larger_btn.clicked, lambda: _adjust_epub_text_scale(0.1))
    qconnect(dock._links_btn.toggled, _toggle_epub_clickable_links)
    qconnect(dock._jump_back_btn.clicked, _jump_back_from_epub_link)
    qconnect(dock._contents_btn.clicked, open_current_document_contents)
    qconnect(dock._compact_contents_btn.clicked, open_current_document_contents)
    qconnect(dock._compact_prev_btn.clicked, lambda: _jump_relative(-1))
    qconnect(dock._compact_next_btn.clicked, lambda: _jump_relative(1))
    qconnect(dock._compact_location_btn.clicked, _open_epub_page_jump_dialog)
    qconnect(dock._compact_links_btn.toggled, _toggle_epub_clickable_links)
    qconnect(dock._compact_jump_back_btn.clicked, _jump_back_from_epub_link)
    qconnect(dock._customize_controls_btn.clicked, _show_epub_control_chooser)
    qconnect(dock._compact_customize_controls_btn.clicked, _show_epub_control_chooser)
    qconnect(
        dock._minimize_controls_btn.clicked,
        lambda: _set_epub_controls_collapsed(True),
    )
    qconnect(
        dock._show_controls_btn.clicked,
        lambda: _set_epub_controls_collapsed(False),
    )
    qconnect(dock._highlight_btn.clicked, _request_highlight)
    qconnect(dock._annotation_style_combo.currentIndexChanged, _select_epub_annotation_style)
    qconnect(dock._snapshot_btn.clicked, _request_snapshot)
    qconnect(dock._cover_btn.clicked, _regenerate_epub_cover)
    qconnect(dock._read_to_here_btn.clicked, _mark_epub_read_to_here)
    qconnect(dock._read_marker_btn.clicked, _request_read_marker)
    qconnect(dock._bookmark_add_btn.clicked, _add_current_epub_bookmark)
    qconnect(dock._bookmarks_btn.clicked, _toggle_epub_bookmarks_panel)
    qconnect(dock._sources_btn.clicked, lambda: _toggle_epub_sources_panel("all"))
    qconnect(
        dock._highlights_btn.clicked,
        lambda: _toggle_epub_sources_panel("highlights"),
    )
    qconnect(dock._finished_btn.clicked, _toggle_finished)
    qconnect(dock._highlight_extract_cb.toggled, _on_extract_highlight_toggle_changed)
    qconnect(dock._find_input.textChanged, _apply_epub_find_query)
    qconnect(dock._find_prev_btn.clicked, lambda: _step_epub_search(-1))
    qconnect(dock._find_next_btn.clicked, lambda: _step_epub_search(1))
    qconnect(dock._find_close_btn.clicked, _close_epub_find_bar)
    qconnect(dock._find_all_btn.clicked, open_current_document_search_results)
    for color_name, color_btn in dock._highlight_color_buttons.items():
        qconnect(
            color_btn.clicked,
            lambda _checked=False, selected=color_name: _select_epub_highlight_color(
                selected,
                create_highlight=True,
            ),
        )
    qconnect(dock._more_colors_btn.clicked, _choose_epub_highlight_color)
    qconnect(dock._default_color_btn.clicked, _choose_epub_default_highlight_color)
    qconnect(view.loadFinished, _on_load_finished)
    qconnect(view.urlChanged, _on_view_url_changed)

    _epub_dock = dock
    apply_epub_button_hints()
    saved_collapsed = configured_epub_controls_collapsed(_config(), dock._controls_profile)
    _set_epub_controls_collapsed(saved_collapsed if saved_collapsed is not None else True, remember=False)
    _sync_epub_link_back_buttons()
    _sync_epub_find_bar()


def _current_epub_section_title() -> str:
    sections = _current_sections()
    if 0 <= int(_current_epub_section_index) < len(sections):
        title = str(sections[int(_current_epub_section_index)].get("title") or "").strip()
        if title:
            return title
    return t("reader_section_number", number=int(_current_epub_section_index) + 1)


def _sync_epub_find_bar() -> None:
    if _epub_dock is None:
        return
    total_hits = len(_current_epub_search_hits)
    active_index = _current_epub_search_hit_index
    if hasattr(_epub_dock, "_find_input"):
        _epub_dock._find_input.blockSignals(True)
        _epub_dock._find_input.setText(str(_current_epub_search_query or ""))
        _epub_dock._find_input.blockSignals(False)
    if hasattr(_epub_dock, "_find_count_lbl"):
        if not _current_epub_search_query:
            _epub_dock._find_count_lbl.setText("")
        elif total_hits <= 0:
            _epub_dock._find_count_lbl.setText(t("reader_zero_results"))
        else:
            _epub_dock._find_count_lbl.setText(f"{active_index + 1} / {total_hits}")
    if hasattr(_epub_dock, "_find_prev_btn"):
        enabled = total_hits > 0
        _epub_dock._find_prev_btn.setEnabled(enabled)
        _epub_dock._find_next_btn.setEnabled(enabled)


def _clear_epub_find_state() -> None:
    global _current_epub_search_query, _current_epub_search_hits, _current_epub_search_hit_index
    if _epub_find_jobs is not None:
        _epub_find_jobs.cancel()
    _current_epub_search_query = ""
    _current_epub_search_hits = []
    _current_epub_search_hit_index = -1


def _close_epub_find_bar() -> None:
    if _epub_dock is None:
        return
    _clear_epub_find_state()
    _epub_dock._find_bar.setVisible(False)
    _sync_epub_find_bar()
    _refresh_epub_dock_minimum_width()


def open_current_document_find() -> bool:
    reference = _focused_epub_reference()
    if reference is not None:
        reference.search.setFocus()
        return True
    if _epub_dock is None:
        return False
    try:
        if not _epub_reader_is_visible():
            return False
        _epub_dock._find_bar.setVisible(True)
        _epub_dock._find_input.setFocus()
        _epub_dock._find_input.selectAll()
        _sync_epub_find_bar()
        _refresh_epub_dock_minimum_width()
        return True
    except Exception:
        return False


def open_current_document_search_results() -> bool:
    if _cb_open_current_document_search_results is None:
        return False
    try:
        return bool(_cb_open_current_document_search_results())
    except Exception:
        return False


_epub_find_jobs = None


def _apply_epub_find_query(query: str) -> None:
    global _epub_find_jobs, _current_epub_search_query, _current_epub_search_hits, _current_epub_search_hit_index
    try:
        from .document_query import DocumentQuery
    except ImportError:
        from document_query import DocumentQuery
    normalized_query = str(query or "").strip()
    if _epub_find_jobs is not None:
        _epub_find_jobs._queries.invalidate()
    _current_epub_search_query = normalized_query
    _current_epub_search_hits, _current_epub_search_hit_index = [], -1
    _sync_epub_find_bar()
    if _current_epub_card_id is None or not normalized_query:
        return
    if _epub_find_jobs is None:
        def read(profile, cid, text, cancel):
            return current_card_epub_search_hits(cid, text, profile=profile, cancel=cancel)
        def publish(request, hits):
            global _current_epub_search_hits, _current_epub_search_hit_index
            _current_epub_search_hits = hits
            _current_epub_search_hit_index = 0 if hits else -1
            _sync_epub_find_bar()
            if hits:
                _open_epub_search_hit(0, offer_due_review_prompt=False)
        _epub_find_jobs = DocumentQuery(mw, read=read, publish=publish,
            current=lambda request: (_epub_dock is not None and _current_epub_card_id == request["card_id"]
                and _active_profile() == request["profile"] and _current_epub_search_query == request["query"]))
    _epub_find_jobs.submit(_active_profile(), _current_epub_card_id, normalized_query)


def _open_epub_search_hit(index: int, *, offer_due_review_prompt: bool = False) -> None:
    global _current_epub_search_hit_index
    if _current_epub_card_id is None or not _current_epub_search_hits:
        return
    resolved_index = max(0, min(int(index), len(_current_epub_search_hits) - 1))
    hit = _current_epub_search_hits[resolved_index]
    _current_epub_search_hit_index = resolved_index
    _sync_epub_find_bar()
    show_epub_in_dock(
        int(_current_epub_card_id),
        str(_current_epub_filename or ""),
        section_index=int(hit.get("sectionIndex", 0) or 0),
        scroll_ratio=0.0,
        focus_offset=int(hit["focusOffset"]) if hit.get("focusOffset") is not None else -1,
        search_query=_current_epub_search_query,
        offer_due_review_prompt=offer_due_review_prompt,
        preserve_link_history=True, **({'preserve_resume': True} if _epub_passage_visit else {}),
    )


def _step_epub_search(delta: int) -> None:
    if not _current_epub_search_hits:
        return
    base_index = _current_epub_search_hit_index if _current_epub_search_hit_index >= 0 else 0
    _open_epub_search_hit(base_index + int(delta), offer_due_review_prompt=False)


def open_current_epub_search_hit(hit: dict, index: int, query: str, *, hits: list[dict] | None = None) -> bool:
    global _current_epub_search_query, _current_epub_search_hits
    card_id = current_epub_card_id()
    if card_id is None:
        return False
    if hits is None:
        # Older callers provide a single hit without the result list.
        hits = current_card_epub_search_hits(int(card_id), query)
        if hit in hits:
            index = hits.index(hit)
        elif not 0 <= index < len(hits):
            hits, index = [hit], 0
    elif not 0 <= index < len(hits) or hits[index] != hit:
        return False
    if _epub_find_jobs is not None:
        _epub_find_jobs.cancel()
    _current_epub_search_query = str(query or "").strip()
    _current_epub_search_hits = list(hits)
    _open_epub_search_hit(index)
    return True


def _epub_bookmarks() -> list[dict]:
    if _current_epub_card_id is None:
        return []
    try:
        return list_reader_bookmarks(
            _ADDON_DIR,
            _active_profile(),
            int(_current_epub_card_id),
            "epub",
        )
    except Exception:
        return []


def _refresh_epub_bookmarks_panel() -> None:
    if _epub_dock is None:
        return
    bookmarks = _epub_bookmarks()
    _epub_dock._bookmarks_btn.setText(
        _EPUB_TOOLBAR_TEXT["bookmarks"].format(count=len(bookmarks))
    )
    _epub_dock._bookmarks_btn.setToolTip(
        t("reader_epub_bookmarks_saved_tooltip", count=len(bookmarks))
    )
    _epub_dock._bookmarks_btn.blockSignals(True)
    _epub_dock._bookmarks_btn.setChecked(bool(_epub_dock._bookmarks_panel.isVisible()))
    _epub_dock._bookmarks_btn.blockSignals(False)
    if not getattr(_epub_dock, "_bookmarks_panel", None):
        return
    html = ["<div style='font-family:sans-serif;font-size:12px'>"]
    html.append(f"<b>{escape(t('reader_interesting_bookmarks'))}</b>")
    if bookmarks:
        html.append("<ul>")
        for bookmark in bookmarks:
            bookmark_id = escape(str(bookmark.get("id") or ""))
            label = escape(str(bookmark.get("label") or t("reader_bookmark")))
            location = bookmark.get("location") or {}
            section = int(location.get("section_index", 0) or 0) + 1
            html.append(
                "<li>"
                f"<span>{label}</span> <span style='color:#888'>{escape(t('reader_section_number', number=section))}</span> "
                f"<a href='inc://epub-bookmark-open/{bookmark_id}'>{escape(t('reader_jump'))}</a> "
                f"<a href='inc://epub-bookmark-delete/{bookmark_id}' style='color:#c66'>{escape(t('reader_delete'))}</a>"
                "</li>"
            )
        html.append("</ul>")
    else:
        html.append(f"<div style='color:#888;padding:6px 0 0'>{escape(t('reader_no_bookmarks'))}</div>")
    html.append("</div>")
    _epub_dock._bookmarks_panel.setHtml("".join(html))


def _add_current_epub_bookmark() -> None:
    if _current_epub_card_id is None:
        return
    try:
        add_reader_bookmark(
            _ADDON_DIR,
            _active_profile(),
            int(_current_epub_card_id),
            "epub",
            {
                "section_index": int(_current_epub_section_index),
                "scroll_ratio": float(_current_epub_scroll_ratio),
                "section_title": _current_epub_section_title(),
            },
        )
    except Exception as exc:
        showInfo(t("reader_epub_bookmark_save_failed", error=exc))
        return
    if _epub_dock is not None:
        _epub_dock._bookmarks_panel.setVisible(True)
    _refresh_epub_bookmarks_panel()
    tooltip(t("reader_epub_bookmark_saved"))


def _regenerate_epub_cover() -> None:
    if _current_epub_card_id is None:
        showInfo(t("reader_epub_cover_card_missing"))
        return
    try:
        cover_filename = regenerate_epub_card_cover(_ADDON_DIR, mw.col, int(_current_epub_card_id))
    except FileNotFoundError as exc:
        showInfo(t("reader_epub_cover_failed", error=exc))
        return
    except Exception as exc:
        showInfo(t("reader_epub_cover_failed", error=exc))
        return

    try:
        mw.col.reset()
    except Exception:
        pass
    reviewer = getattr(mw, "reviewer", None)
    current_card = getattr(reviewer, "card", None) if reviewer is not None else None
    try:
        current_card_id = int(getattr(current_card, "id", 0) or 0)
    except Exception:
        current_card_id = 0
    if reviewer is not None and current_card_id == int(_current_epub_card_id):
        try:
            reviewer.card.load()
        except Exception:
            pass
        try:
            show_reviewer_question(reviewer)
        except Exception:
            pass
    if cover_filename:
        tooltip(t("reader_epub_cover_regenerated"))
    else:
        tooltip(t("reader_epub_cover_cleared"))


def _read_marker_on_current_section() -> bool:
    if not isinstance(_current_epub_read_anchor, dict):
        return False
    try:
        return int(_current_epub_read_anchor.get("sectionIndex", -1)) == int(_current_epub_section_index)
    except Exception:
        return False


def _push_epub_read_anchor() -> None:
    if _epub_dock is None:
        return
    _run_epub_javascript(
        _epub_dock._view.page(),
        f"window.incrementoSetEpubReadAnchor && window.incrementoSetEpubReadAnchor({json.dumps(_current_epub_read_anchor)});"
    )


def _set_epub_read_marker(card_id: int, section_index: int, anchor) -> None:
    global _current_epub_read_anchor, _current_epub_read_section_index
    if int(card_id or 0) <= 0 or _current_epub_card_id is None or int(card_id) != int(_current_epub_card_id):
        return
    if anchor is not None and not isinstance(anchor, dict):
        anchor = None
    try:
        set_read_section_index(
            _ADDON_DIR,
            _active_profile(),
            int(card_id),
            int(section_index),
            anchor,
        )
        _current_epub_read_section_index = max(0, int(section_index))
        _current_epub_read_anchor = get_read_anchor(_ADDON_DIR, _active_profile(), int(card_id))
    except Exception as exc:
        showInfo(t("reader_epub_marker_save_failed", error=exc))
        return
    _push_epub_read_anchor()
    _update_title_and_buttons()
    _refresh_epub_references(state='read_progress')
    tracker = getattr(_epub_dock, '_coverage_tracker', None)
    if tracker is not None:
        tracker.refresh()
    tooltip(t("reader_epub_marker_updated" if _current_epub_read_anchor else "reader_epub_marker_cleared"))


def _mark_epub_read_to_here() -> None:
    """Mirror PDF's progress-only marker and remove any exact text anchor."""
    global _current_epub_read_anchor, _current_epub_read_section_index
    if _current_epub_card_id is None:
        return
    try:
        saved_index = get_read_section_index(
            _ADDON_DIR,
            _active_profile(),
            int(_current_epub_card_id),
        )
        next_index = (
            0
            if int(_current_epub_section_index) <= int(saved_index)
            else int(_current_epub_section_index)
        )
        set_read_section_index(
            _ADDON_DIR,
            _active_profile(),
            int(_current_epub_card_id),
            next_index,
            None,
        )
        _current_epub_read_section_index = next_index
        _current_epub_read_anchor = None
    except Exception as exc:
        showInfo(t("reader_epub_progress_save_failed", error=exc))
        return
    _push_epub_read_anchor()
    _update_title_and_buttons()
    _refresh_epub_references(state='read_progress')
    tracker = getattr(_epub_dock, '_coverage_tracker', None)
    if tracker is not None:
        tracker.refresh()
    tooltip(t("reader_epub_progress_updated"))


def _request_read_marker() -> None:
    if _epub_dock is None or _current_epub_card_id is None:
        return
    if QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier:
        _set_epub_read_marker(int(_current_epub_card_id), int(_current_epub_section_index), None)
        return
    _run_epub_javascript(
        _epub_dock._view.page(),
        "window.incrementoToggleEpubReadMarker && window.incrementoToggleEpubReadMarker();"
    )


def _toggle_epub_bookmarks_panel() -> None:
    if _epub_dock is None:
        return
    _refresh_epub_bookmarks_panel()
    visible = not _epub_dock._bookmarks_panel.isVisible()
    _epub_dock._bookmarks_panel.setVisible(visible)
    _epub_dock._bookmarks_btn.blockSignals(True)
    _epub_dock._bookmarks_btn.setChecked(visible)
    _epub_dock._bookmarks_btn.blockSignals(False)


def _toggle_epub_sources_panel(scope: str = "all") -> None:
    if _epub_dock is None:
        return
    resolved_scope = "highlights" if str(scope) == "highlights" else "all"
    previous_scope = str(getattr(_epub_dock, "_sources_scope", "all"))
    visible = not (
        _epub_dock._sources.isVisible()
        and previous_scope == resolved_scope
    )
    _epub_dock._sources_scope = resolved_scope
    _epub_dock._sources.setVisible(visible)
    _update_sources_panel()
    _epub_dock._sources_btn.blockSignals(True)
    _epub_dock._sources_btn.setChecked(visible and resolved_scope == "all")
    _epub_dock._sources_btn.blockSignals(False)
    _epub_dock._highlights_btn.blockSignals(True)
    _epub_dock._highlights_btn.setChecked(visible and resolved_scope == "highlights")
    _epub_dock._highlights_btn.blockSignals(False)
    _sync_epub_compact_action_states()


def _open_epub_bookmark_link(url: QUrl) -> None:
    if _current_epub_card_id is None or _current_epub_filename is None:
        return
    s = url.toString()
    bookmark_id = s.rsplit("/", 1)[-1]
    if s.startswith("inc://epub-bookmark-delete/"):
        try:
            delete_reader_bookmark(
                _ADDON_DIR,
                _active_profile(),
                int(_current_epub_card_id),
                "epub",
                bookmark_id,
            )
        except Exception as exc:
            showInfo(t("reader_epub_bookmark_delete_failed", error=exc))
        _refresh_epub_bookmarks_panel()
        return
    if not s.startswith("inc://epub-bookmark-open/"):
        return
    bookmark = next((item for item in _epub_bookmarks() if str(item.get("id") or "") == bookmark_id), None)
    if not bookmark:
        return
    location = bookmark.get("location") or {}
    show_epub_in_dock(
        int(_current_epub_card_id),
        _current_epub_filename,
        section_index=int(location.get("section_index", 0) or 0),
        scroll_ratio=float(location.get("scroll_ratio", 0.0) or 0.0),
        offer_due_review_prompt=False,
        preserve_link_history=True, **({'preserve_resume': True} if _epub_passage_visit else {}),
    )


def _open_source_link(url: QUrl) -> None:
    try:
        s = url.toString()
        if s.startswith("inc://card/"):
            note_id = int(s.rsplit("/", 1)[1])
            _browse_note_ids_in_browser([note_id])
        elif s.startswith("inc://epub-highlight-note/"):
            _edit_current_epub_highlight_note(s.rsplit("/", 1)[1])
        elif s.startswith("inc://epub-highlight-delete/"):
            _delete_current_epub_highlight(s.rsplit("/", 1)[1])
        elif s.startswith(('https://', 'http://')):
            open_external_reader_link(s)
    except Exception:
        pass


def _browse_note_ids_in_browser(note_ids: list[int], *, empty_message: str = "") -> bool:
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
        if getattr(browser, "table", None) is not None:
            browser.table._state.sort_column = "noteCrt"
            browser.table._state.sort_backwards = False
            browser.table._set_sort_indicator()
        browser.search_for(" OR ".join(f"nid:{note_id}" for note_id in ordered))
        return True
    except Exception:
        return False


def _open_all_epub_cards_in_browser() -> None:
    if _current_epub_card_id is None:
        return
    note_ids = get_epub_document_source_note_ids(
        _ADDON_DIR,
        _active_profile(),
        int(_current_epub_card_id),
    )
    _browse_note_ids_in_browser(note_ids, empty_message=t("reader_epub_no_cards"))


def _open_current_epub_page_cards_in_browser() -> bool:
    if _current_epub_card_id is None:
        return False
    rows = get_epub_card_sources(
        _ADDON_DIR,
        _active_profile(),
        int(_current_epub_card_id),
        int(_current_epub_section_index),
    )
    note_ids = [int(row.get("note_id") or 0) for row in rows]
    return _browse_note_ids_in_browser(
        note_ids,
        empty_message=t("reader_epub_no_page_cards"),
    )


def _current_section_highlights() -> list[dict]:
    if _current_epub_card_id is None:
        return []
    return load_highlights(_ADDON_DIR, _active_profile(), int(_current_epub_card_id),
                           section_index=int(_current_epub_section_index))


def _edit_current_epub_highlight_note(hl_id: str) -> None:
    if _current_epub_card_id is None:
        return
    profile, card_id, filename, dock = _active_profile(), _current_epub_card_id, _current_epub_filename, _epub_dock
    collection = getattr(mw, 'col', None)
    highlight = next(
        (row for row in _current_section_highlights() if str(row.get("id") or "") == str(hl_id or "")),
        None,
    )
    if not highlight:
        showInfo(t("reader_epub_highlight_missing"))
        return
    expected = (str(highlight.get('note') or ''), str(highlight.get('note_html') or ''))
    target_id = str(highlight.get('id') or '')

    def is_current():
        return (_active_profile() == profile and getattr(mw, 'col', None) is collection
                and _current_epub_card_id == card_id and _current_epub_filename == filename and _epub_dock is dock)

    def save(dialog):
        try:
            updated = update_highlight_note(_ADDON_DIR, profile, int(card_id), target_id,
                dialog.note_text(), note_html=dialog.note_html(), expected_note=expected)
        except Exception as exc:
            return t('reader_epub_highlight_note_save_failed', error=exc)
        if not updated:
            return t('reader_note_editor_changed')
        escaped_id = json.dumps(str(updated.get('id') or ''))
        escaped_note = json.dumps(str(updated.get('note') or ''))
        escaped_html = json.dumps(str(updated.get('note_html') or ''))
        try:
            _run_epub_javascript(
                dock._view.page(), 'window.incrementoUpdateEpubHighlightNote && '
                f'window.incrementoUpdateEpubHighlightNote({escaped_id}, {escaped_note}, {escaped_html});'
            )
        except Exception:
            pass
        _update_sources_panel()
        _refresh_epub_references()
        tooltip(t('reader_epub_highlight_note_saved'))
        return None

    HighlightNoteDialog.show_for_annotation(mw,
        key=(_ADDON_DIR, profile, id(collection), 'epub', int(card_id), target_id),
        title=t('reader_epub_highlight_note_title'), excerpt=str(highlight.get('text') or ''),
        current_note=expected[0], current_note_html=expected[1], is_current=is_current, save=save)


def _recolor_current_epub_highlight(hl_id):
    try:
        from .highlight_color_dialog import choose_highlight_color
    except ImportError:
        from highlight_color_dialog import choose_highlight_color
    context = (_active_profile(), _current_epub_card_id, _current_epub_section_index)
    target = next((h for h in _current_section_highlights() if h['id'] == hl_id), None)
    if target is None:
        return
    color = choose_highlight_color(_epub_dock, target['color'], addon_dir=_ADDON_DIR, profile=context[0])
    if not color or context != (_active_profile(), _current_epub_card_id, _current_epub_section_index):
        return
    if update_highlight_color(_ADDON_DIR, context[0], context[1], hl_id, color):
        _run_epub_javascript(_epub_dock._view.page(),
            f'window.incrementoUpdateEpubHighlightColor({json.dumps(hl_id)}, {json.dumps(color)});')
        _update_sources_panel()
        _refresh_epub_references()


def _set_current_epub_mark_appearance(data, *, color=False):
    """A style-only edit cannot overwrite another pane's note or range."""
    try:
        from ..backend.epub_highlights import update_highlight_style
    except ImportError:
        from epub_highlights import update_highlight_style
    hl_id = str(data.get('id') or '')
    if not any(row['id'] == hl_id for row in _current_section_highlights()):
        return
    profile, card_id = _active_profile(), int(_current_epub_card_id)
    update = update_highlight_color if color else update_highlight_style
    value = data.get('color' if color else 'style')
    if update(_ADDON_DIR, profile, card_id, hl_id, value):
        _update_sources_panel()
        _refresh_epub_references()


def _refresh_epub_references(*, state='highlights'):
    # Avoid creating a reference workspace for users who only open the main reader.
    import sys
    workspace = sys.modules.get(f'{__package__}.epub_reference_workspace') or sys.modules.get('epub_reference_workspace')
    if workspace is not None:
        refresh = {'highlights': workspace.refresh_readers, 'appearance': workspace.refresh_appearance,
                   'read_progress': workspace.refresh_read_progress}[state]
        refresh(_active_profile(), _current_epub_card_id, include_main=False)


def _delete_current_epub_highlight(hl_id: str) -> None:
    if _current_epub_card_id is None:
        return
    try:
        remove_highlight(_ADDON_DIR, _active_profile(), int(_current_epub_card_id), str(hl_id or ""))
    except Exception as exc:
        showInfo(t("reader_epub_highlight_remove_failed", error=exc))
        return
    try:
        _load_current_section()
    except Exception:
        _update_sources_panel()
    _refresh_epub_references()
    tooltip(t("reader_epub_highlight_removed"))


def _browse_current_epub_note() -> None:
    if _current_epub_card_id is None:
        return
    try:
        card = mw.col.get_card(int(_current_epub_card_id))
        note_id = int(card.nid)
        _browse_note_ids_in_browser([note_id])
    except Exception:
        pass


def _focused_epub_reference():
    import sys
    workspace = sys.modules.get(f'{__package__}.epub_reference_workspace') or sys.modules.get('epub_reference_workspace')
    return workspace.focused_reference() if workspace is not None else None


def _trigger_epub_extract_shortcut(idx: int) -> None:
    reference = _focused_epub_reference()
    if reference is not None:
        reference.js(f'window.incrementoFillEpubField({max(0, min(3, int(idx)))});')
        return
    if _epub_dock is None or not _epub_reader_is_visible():
        return
    try:
        _run_epub_javascript(
            _epub_dock._view.page(),
            "window.incrementoFillEpubField && "
            f"window.incrementoFillEpubField({max(0, min(3, int(idx)))});",
        )
    except Exception:
        pass


def bind_epub_view_shortcuts(view, page, find, zoom) -> None:
    try:
        from .scoped_shortcuts import bind_reader_extraction, bind_scoped_shortcut, use_native_reader_shortcuts
    except ImportError:
        from scoped_shortcuts import bind_reader_extraction, bind_scoped_shortcut, use_native_reader_shortcuts

    use_native_reader_shortcuts(page)

    def js(script):
        _run_epub_javascript(page, script)

    bind_reader_extraction(view, lambda idx: js(f"window.incrementoFillEpubField?.({idx});"))
    bind_scoped_shortcut(view, "reader_highlight_selection", lambda: js("window.incrementoAddEpubHighlight?.();"))
    bind_scoped_shortcut(view, "epub_snapshot_selection", lambda: js("window.incrementoSnapshotEpubSelection?.();"))
    bind_scoped_shortcut(view, "epub_text_smaller", lambda: zoom(-0.1))
    bind_scoped_shortcut(view, "epub_text_larger", lambda: zoom(0.1))
    bind_scoped_shortcut(view, "search_current_document", find)


try:
    from .snapshot_math_dialog import add_snapshot_math_action
except ImportError:
    from snapshot_math_dialog import add_snapshot_math_action


def _handle_epub_snapshot(msg: str) -> None:
    import tempfile as _tmp

    if _epub_dock is None:
        return
    try:
        data = json.loads(msg[len(_MSG_SNAPSHOT) :])
        if not _epub_bridge_card_matches(data):
            return
        rect = data.get("rect") or {}
        x = max(0, int(rect.get("x", 0) or 0))
        y = max(0, int(rect.get("y", 0) or 0))
        width = max(1, int(rect.get("width", 0) or 0))
        height = max(1, int(rect.get("height", 0) or 0))

        view_pixmap = _epub_dock._view.grab()
        if view_pixmap.isNull():
            raise RuntimeError(t("reader_epub_snapshot_capture_failed"))

        max_width = max(0, view_pixmap.width() - x)
        max_height = max(0, view_pixmap.height() - y)
        width = min(width, max_width)
        height = min(height, max_height)
        if width <= 1 or height <= 1:
            raise RuntimeError(t("reader_epub_snapshot_outside_view"))

        snapshot = view_pixmap.copy(x, y, width, height)
        if snapshot.isNull():
            raise RuntimeError(t("reader_epub_snapshot_crop_failed"))

        with _tmp.NamedTemporaryFile(suffix=".png", delete=False) as f:
            tmp_path = f.name
        try:
            if not snapshot.save(tmp_path, "PNG"):
                raise RuntimeError(t("reader_epub_snapshot_encode_failed"))
            media_filename = mw.col.media.add_file(tmp_path)
        finally:
            try:
                os.unlink(tmp_path)
            except Exception:
                pass

        if _cb_open_add_card_dock:
            _cb_open_add_card_dock()

        field_names = []
        try:
            dock = _cb_get_add_card_dock() if _cb_get_add_card_dock else None
            if dock:
                note = dock.widget().editor.note
                if note:
                    field_names = [f["name"] for f in note.note_type()["flds"]]
        except Exception:
            pass
        if not field_names:
            field_names = [t("reader_field_number", number=i + 1) for i in range(4)]

        scaled = snapshot.scaledToWidth(300, Qt.TransformationMode.SmoothTransformation)
        if scaled.height() > 180:
            scaled = snapshot.scaledToHeight(180, Qt.TransformationMode.SmoothTransformation)

        picker = QDialog(mw)
        picker.setProperty("incrementoButtonHints", True)
        picker.setWindowTitle(t("reader_insert_snapshot_title"))
        picker.setFixedWidth(340)
        layout = QVBoxLayout(picker)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(0)

        preview_lbl = QLabel()
        preview_lbl.setPixmap(scaled)
        preview_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(preview_lbl)

        card_id, filename, dock = _current_epub_card_id, _current_epub_filename, _epub_dock
        add_snapshot_math_action(picker, layout, snapshot, is_current=lambda: (
            _current_epub_card_id == card_id and _current_epub_filename == filename and _epub_dock is dock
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

        layout.addSpacing(8)
        cancel_btn = QPushButton(t("reader_cancel"))
        cancel_btn.clicked.connect(picker.reject)
        layout.addWidget(cancel_btn)

        if not picker.exec() or chosen_idx[0] < 0:
            return

        if _cb_fill_dock_field:
            _cb_fill_dock_field(
                chosen_idx[0],
                f'<img src="{escape(media_filename, quote=True)}">',
                include_pdf_citation=False,
                source_link_kind="epub",
            )
    except Exception as exc:
        showInfo(t("reader_epub_snapshot_failed", error=exc))


def _clear_epub_metadata_cache() -> None:
    global _epub_metadata_cache_key, _epub_metadata_cache, _epub_section_path_cache, _epub_reverse_path_cache
    _epub_metadata_cache_key = None
    _epub_metadata_cache = {}
    _epub_section_path_cache = None
    _epub_reverse_path_cache = {}


def _current_metadata() -> dict:
    global _epub_metadata_cache_key, _epub_metadata_cache, _epub_section_path_cache, _epub_reverse_path_cache
    if not _current_epub_filename:
        return {}
    profile, filename = _active_profile(), _current_epub_filename
    def identity():
        return (_ADDON_DIR, profile, filename, load_epub_metadata,
                epub_metadata_identity(_ADDON_DIR, filename, profile=profile))
    key = identity()
    if key != _epub_metadata_cache_key:
        metadata = load_epub_metadata(_ADDON_DIR, filename, profile=profile)
        _epub_metadata_cache = metadata
        _epub_metadata_cache_key = identity()
        _epub_section_path_cache = None
        _epub_reverse_path_cache = {}
    return _epub_metadata_cache


def _current_section_path(index: int) -> str:
    return get_epub_section_path(_ADDON_DIR, _current_epub_filename, index,
                                 profile=_active_profile(), metadata=_current_metadata())


def _current_section_paths() -> tuple[str, ...]:
    global _epub_section_path_cache, _epub_reverse_path_cache
    metadata = _current_metadata()
    if _epub_section_path_cache is None:
        _epub_section_path_cache = tuple(
            _current_section_path(index) for index in range(len(metadata.get("sections") or []))
        )
        _epub_reverse_path_cache = {}
        for index, path in enumerate(_epub_section_path_cache):
            _epub_reverse_path_cache.setdefault(os.path.normpath(path), index)
    return _epub_section_path_cache


def _current_sections() -> list[dict]:
    return list((_current_metadata().get("sections") or []))


def _update_epub_progress_controls(section_count: int) -> None:
    if _epub_dock is None:
        return
    state = _epub_read_progress_state(
        read_section_index=_current_epub_read_section_index,
        section_count=section_count,
    )
    percent = int(state["percent"])
    if hasattr(_epub_dock, '_compact_progress'):
        _epub_dock._compact_progress.setValue(percent)
        _epub_dock._compact_progress_lbl.setText(t('reader_linear_progress', percent=percent))
        _epub_dock._compact_read_btn.setChecked(
            bool(section_count > 0 and _current_epub_section_index <= _current_epub_read_section_index))
    filled = int(state["filled_segments"])
    range_text = str(state["range_text"])
    _epub_dock._progress_percent_lbl.setText(
        _EPUB_TOOLBAR_TEXT["zoom_percent"].format(percent=percent)
    )
    _epub_dock._progress_segments_host.setToolTip(
        t("reader_epub_read_progress", read=int(state["read_count"]), total=max(0, int(section_count)))
    )
    for index, segment in enumerate(_epub_dock._progress_segments):
        segment.setStyleSheet(
            "QFrame {"
            + (
                "background: rgba(14,165,233,0.85); border: 1px solid rgba(14,165,233,0.95);"
                if index < filled
                else "background: rgba(80,80,80,0.28); border: 1px solid rgba(130,130,130,0.55);"
            )
            + " border-radius: 4px; }"
        )
    _epub_dock._read_range_chip.setText(range_text)
    _epub_dock._read_range_chip.setVisible(bool(range_text))
    _epub_dock._read_to_here_btn.blockSignals(True)
    _epub_dock._read_to_here_btn.setChecked(
        bool(section_count > 0 and _current_epub_section_index <= _current_epub_read_section_index)
    )
    _epub_dock._read_to_here_btn.blockSignals(False)
    scale_text = _EPUB_TOOLBAR_TEXT["zoom_percent"].format(
        percent=f"{round(float(_current_epub_font_scale) * 100):.0f}"
    )
    _epub_dock._text_scale_lbl.setText(scale_text)
    _epub_dock._compact_scale_lbl.setText(scale_text)


def _update_epub_limit_status_control() -> None:
    if _epub_dock is None:
        return
    status = _current_epub_limit_state if isinstance(_current_epub_limit_state, dict) else {}
    enabled = bool(status.get("enabled"))
    _epub_dock._limit_status_widget.setVisible(enabled)
    if not enabled:
        _epub_dock._limit_status_lbl.setText("")
        return
    used = max(0, int(status.get("pages_used", status.get("sections_used", 0)) or 0))
    limit = max(0, int(status.get("daily_page_limit", status.get("daily_section_limit", 0)) or 0))
    remaining = max(0, int(status.get("pages_remaining", status.get("sections_remaining", 0)) or 0))
    mode_code = str(status.get("enforcement_mode") or "warning")
    if mode_code not in {"warning", "soft_lock", "hard_stop"}:
        mode_code = "warning"
    mode = t(f"reader_limit_{mode_code}")
    _epub_dock._limit_status_lbl.setText(
        t(
            "reader_epub_limit_status_override" if bool(status.get("override_enabled")) else "reader_epub_limit_status",
            used=used,
            limit=limit,
            remaining=remaining,
            mode=mode,
        )
    )


def _update_title_and_buttons(*, position_only: bool = False) -> None:
    if _epub_dock is None:
        return
    markdown_edit = getattr(_epub_dock, '_markdown_edit_btn', None)
    markdown_export = getattr(_epub_dock, '_markdown_export_btn', None)
    if markdown_edit is not None or markdown_export is not None:
        source_type = _current_study_source_type()
        if markdown_edit is not None:
            markdown_edit.setVisible(source_type == 'Markdown')
        if markdown_export is not None:
            markdown_export.setVisible(source_type in {'Markdown', 'HTML'})
    sections = _current_sections()
    count = len(sections)
    title_text = _EPUB_TOOLBAR_TEXT["page_location"].format(
        current="—",
        total="—",
    )
    location_tooltip = t("reader_epub_page_location_accessible")
    if count:
        idx = max(0, min(_current_epub_section_index, count - 1))
        section = sections[idx]
        if _current_epub_total_pages > 0:
            title_text = _EPUB_TOOLBAR_TEXT["page_location"].format(
                current=_current_epub_page_index + 1,
                total=_current_epub_total_pages,
            )
        else:
            title_text = _EPUB_TOOLBAR_TEXT["page_location"].format(
                current=idx + 1,
                total=count,
            )
        location_tooltip = str(section.get("title") or t("reader_section_number", number=idx + 1))
        _epub_dock._prev_btn.setEnabled(idx > 0 or _current_epub_scroll_ratio > 0.001)
        _epub_dock._next_btn.setEnabled(idx + 1 < count or _current_epub_scroll_ratio < 0.999)
    else:
        _epub_dock._prev_btn.setEnabled(False)
        _epub_dock._next_btn.setEnabled(False)
    _epub_dock._location_btn.setText(title_text)
    _epub_dock._location_btn.setToolTip(
        t("reader_epub_go_to_page_detail", location=location_tooltip)
    )
    compact_location = getattr(_epub_dock, "_compact_location_btn", None)
    if compact_location is not None:
        compact_location.setText(title_text)
        compact_location.setToolTip(t("reader_epub_go_to_page_detail", location=location_tooltip))
    compact_prev = getattr(_epub_dock, "_compact_prev_btn", None)
    if compact_prev is not None:
        compact_prev.setEnabled(_epub_dock._prev_btn.isEnabled())
    compact_next = getattr(_epub_dock, "_compact_next_btn", None)
    if compact_next is not None:
        compact_next.setEnabled(_epub_dock._next_btn.isEnabled())
    has_card = _current_epub_card_id is not None
    can_jump_to_page = bool(has_card and _current_epub_total_pages > 0)
    _epub_dock._location_btn.setEnabled(can_jump_to_page)
    if compact_location is not None:
        compact_location.setEnabled(can_jump_to_page)
    _epub_dock._browser_btn.setEnabled(has_card)
    _epub_dock._due_review_btn.setEnabled(has_card)
    _epub_dock._all_review_btn.setEnabled(has_card)
    _epub_dock._limit_btn.setEnabled(has_card)
    _epub_dock._text_smaller_btn.setEnabled(has_card)
    _epub_dock._text_larger_btn.setEnabled(has_card)
    _epub_dock._links_btn.setEnabled(has_card)
    compact_links = getattr(_epub_dock, "_compact_links_btn", None)
    if compact_links is not None:
        compact_links.setEnabled(has_card)
    _epub_dock._highlight_btn.setEnabled(has_card)
    style_combo = getattr(_epub_dock, '_annotation_style_combo', None)
    if style_combo is not None:
        style_combo.setEnabled(has_card)
    _epub_dock._add_card_btn.setEnabled(has_card)
    _epub_dock._all_cards_btn.setEnabled(has_card)
    _epub_dock._snapshot_btn.setEnabled(has_card)
    _epub_dock._cover_btn.setEnabled(has_card)
    _epub_dock._read_marker_btn.setEnabled(has_card)
    _epub_dock._read_to_here_btn.setEnabled(has_card)
    _epub_dock._bookmark_add_btn.setEnabled(has_card)
    _epub_dock._bookmarks_btn.setEnabled(has_card)
    _epub_dock._sources_btn.setEnabled(has_card)
    _epub_dock._highlights_btn.setEnabled(has_card)
    _epub_dock._page_cards_btn.setEnabled(has_card)
    _epub_dock._finished_btn.blockSignals(True)
    _epub_dock._finished_btn.setChecked(bool(_current_epub_finished))
    _epub_dock._finished_btn.blockSignals(False)
    _epub_dock._read_marker_btn.blockSignals(True)
    _epub_dock._read_marker_btn.setChecked(bool(_read_marker_on_current_section()))
    _epub_dock._read_marker_btn.blockSignals(False)
    _epub_dock._bookmarks_btn.blockSignals(True)
    _epub_dock._bookmarks_btn.setChecked(bool(_epub_dock._bookmarks_panel.isVisible()))
    _epub_dock._bookmarks_btn.blockSignals(False)
    _epub_dock._sources_btn.blockSignals(True)
    _epub_dock._sources_btn.setChecked(bool(_epub_dock._sources.isVisible()))
    _epub_dock._sources_btn.blockSignals(False)
    _epub_dock._highlights_btn.blockSignals(True)
    _epub_dock._highlights_btn.setChecked(
        bool(
            _epub_dock._sources.isVisible()
            and getattr(_epub_dock, "_sources_scope", "all") == "highlights"
        )
    )
    _epub_dock._highlights_btn.blockSignals(False)
    _update_epub_progress_controls(count)
    _sync_epub_compact_action_states()
    _update_epub_limit_status_control()
    if not position_only:
        _refresh_epub_bookmarks_panel()
    _sync_epub_link_back_buttons()


def _update_sources_panel() -> None:
    if _epub_dock is None or _current_epub_card_id is None:
        return
    counts = get_epub_section_card_counts(_ADDON_DIR, _active_profile(), _current_epub_card_id,
                                         section_index=int(_current_epub_section_index))
    count = int(counts.get(_current_epub_section_index, 0) or 0)
    highlight_count = count_highlights(_ADDON_DIR, _active_profile(), int(_current_epub_card_id),
                                       section_index=int(_current_epub_section_index))
    _epub_dock._cards_chip.setText(t("reader_epub_cards_count", count=count))
    _epub_dock._cards_chip.setToolTip(tn("reader_epub_section_cards", count))
    _epub_dock._highlights_chip.setText(t("reader_epub_highlights_count", count=highlight_count))
    _epub_dock._highlights_chip.setToolTip(tn("reader_epub_section_highlights", highlight_count))
    _epub_dock._sources_btn.setToolTip(
        t("reader_epub_details_counts", cards=count, highlights=highlight_count)
    )
    _epub_dock._highlights_btn.setText(
        _EPUB_TOOLBAR_TEXT["highlights"].format(count=highlight_count)
    )
    _epub_dock._highlights_btn.setToolTip(
        t("reader_epub_highlights_section_tooltip", count=highlight_count)
    )
    _sync_epub_compact_action_states()
    _epub_dock._page_cards_btn.setText(
        _EPUB_TOOLBAR_TEXT["page_cards"].format(count=count)
    )
    _epub_dock._page_cards_btn.setVisible(count > 0)
    _epub_dock._page_cards_btn.setToolTip(
        tn("reader_epub_page_cards_tooltip", count)
    )
    if not _epub_dock._sources.isVisible():
        return
    cards = get_epub_card_sources(_ADDON_DIR, _active_profile(), _current_epub_card_id, _current_epub_section_index)
    highlights = _current_section_highlights()
    scope = str(getattr(_epub_dock, "_sources_scope", "all"))
    html = ["<div style='font-family:sans-serif;font-size:12px'>"]
    if scope != "highlights" and cards:
        html.append(f"<b>{escape(t('reader_epub_cards_from_section'))}</b><ul>")
        for item in cards:
            note_id = int(item.get("note_id") or 0)
            excerpt = escape(str(item.get("excerpt") or ""))
            html.append(
                f"<li><a href='inc://card/{note_id}'>{escape(t('reader_note_number', number=note_id))}</a>"
                f" <span style='color:#888'>{excerpt}</span></li>"
            )
        html.append("</ul>")
    elif scope != "highlights":
        html.append(f"<div style='color:#888;padding:2px 0 10px'>{escape(t('reader_epub_no_section_cards'))}</div>")

    if highlights:
        html.append(f"<b>{escape(t('reader_epub_highlights_in_section'))}</b><ul>")
        for highlight in highlights:
            highlight_id = escape(str(highlight.get("id") or ""))
            text = escape(str(highlight.get("text") or "").strip() or t("reader_no_text"))
            note = note_display_html(highlight)
            action_label = escape(t("reader_edit_note" if note else "reader_add_note"))
            html.append(
                "<li>"
                f"<span>{text}</span>"
                f" <a href='inc://epub-highlight-note/{highlight_id}'>{action_label}</a>"
                f" <a href='inc://epub-highlight-delete/{highlight_id}' style='color:#c66'>{escape(t('reader_delete'))}</a>"
            )
            if note:
                html.append(
                    f"<div style='color:#9ec4ff;padding-top:2px'>{escape(t('reader_note_label'))}: {note}</div>"
                )
            html.append("</li>")
        html.append("</ul>")
    else:
        html.append(f"<div style='color:#888;padding:6px 0 0'>{escape(t('reader_epub_no_section_highlights'))}</div>")
    html.append("</div>")
    _epub_dock._sources.setHtml("".join(html))


def _record_progress(
    section_index: int,
    scroll_ratio: float,
    *,
    page_index: int | None = None,
    total_pages: int | None = None,
    section_page: int | None = None,
    section_pages: int | None = None,
) -> None:
    global _current_epub_section_index, _current_epub_scroll_ratio
    global _current_epub_page_index, _current_epub_total_pages, _current_epub_section_page, _current_epub_section_pages
    global _current_epub_limit_state
    if _current_epub_card_id is None:
        return
    previous_section = _current_epub_section_index
    _current_epub_section_index = max(0, int(section_index))
    _current_epub_scroll_ratio = max(0.0, min(float(scroll_ratio), 1.0))
    if page_index is not None:
        _current_epub_page_index = max(0, int(page_index))
        _record_timer_epub_page_read(_current_epub_card_id, _current_epub_page_index)
    if total_pages is not None:
        _current_epub_total_pages = max(0, int(total_pages))
    if section_page is not None:
        _current_epub_section_page = max(1, int(section_page))
    if section_pages is not None:
        _current_epub_section_pages = max(1, int(section_pages))
    try:
        if not _epub_passage_visit:
            set_epub_progress(
                _ADDON_DIR,
                _active_profile(),
                _current_epub_card_id,
                section_index=_current_epub_section_index,
                scroll_ratio=_current_epub_scroll_ratio,
                is_finished=_current_epub_finished,
            )
        _current_epub_limit_state = get_epub_daily_limit_status(
            _ADDON_DIR,
            _active_profile(),
            _current_epub_card_id,
            current_section_index=_current_epub_section_index,
            current_page_index=_current_epub_page_index,
        )
    except Exception:
        pass
    _update_title_and_buttons(position_only=True)
    if previous_section != _current_epub_section_index:
        _update_sources_panel()


def _section_index_from_path(local_path: str) -> int | None:
    if not _current_epub_filename:
        return None
    normalized = os.path.normpath(local_path or "")
    try:
        _current_section_paths()
        index = _epub_reverse_path_cache.get(normalized)
        # A cached identity never bypasses the fresh containment check.
        return index if index is not None and os.path.normpath(_current_section_path(index)) == normalized else None
    except (OSError, RuntimeError, ValueError):
        return None


def _open_epub_reader_link(
    href: str,
    *,
    source_scroll_ratio: object = None,
) -> bool:
    global _epub_link_back_history
    if (
        _epub_dock is None
        or _current_epub_card_id is None
        or not _current_epub_filename
    ):
        return False
    try:
        sections = _current_sections()
        section_paths = list(_current_section_paths())
        if not section_paths:
            return False
        current_index = max(0, min(_current_epub_section_index, len(section_paths) - 1))
        resolved = _resolve_epub_reader_link(
            href,
            content_root=get_epub_extract_dir(
                _current_epub_filename,
                profile=_active_profile(),
            ),
            current_section_path=section_paths[current_index],
            section_paths=section_paths,
        )
    except Exception:
        resolved = None

    if resolved is None:
        tooltip(t("reader_epub_link_blocked"))
        return False
    if resolved["kind"] == "external":
        if open_external_reader_link(resolved["url"]):
            return True
        tooltip(t("reader_epub_link_open_failed"))
        return False

    target_index = int(resolved["section_index"])
    fragment = str(resolved.get("fragment") or "")
    if target_index > current_index and not _check_epub_limit_before_navigation(
        _current_epub_page_index + 1
    ):
        return False

    source_ratio = normalize_reader_anchor_scroll_ratio(source_scroll_ratio)
    if source_ratio is None:
        source_ratio = max(0.0, min(float(_current_epub_scroll_ratio), 1.0))
    _epub_link_back_history = _push_epub_link_back_history(
        _epub_link_back_history,
        {
            "card_id": int(_current_epub_card_id),
            "filename": str(_current_epub_filename),
            "section_index": int(current_index),
            "scroll_ratio": source_ratio,
        },
    )
    _sync_epub_link_back_buttons()
    if target_index == current_index:
        _run_epub_javascript(
            _epub_dock._view.page(),
            "window.incrementoOpenEpubAnchor && "
            f"window.incrementoOpenEpubAnchor({json.dumps(fragment)});",
        )
        return True

    _record_progress(_current_epub_section_index, _current_epub_scroll_ratio)
    show_epub_in_dock(
        int(_current_epub_card_id),
        _current_epub_filename,
        section_index=target_index,
        scroll_ratio=0.0,
        link_fragment=fragment,
        offer_due_review_prompt=False,
        preserve_link_history=True, **({'preserve_resume': True} if _epub_passage_visit else {}),
    )
    return True


def _open_epub_contents_entry(entry: dict, *, source_scroll_ratio: object = None) -> bool:
    """Explore chapters without advancing the separate read-to-here marker."""
    global _epub_link_back_history
    if _epub_dock is None or _current_epub_card_id is None:
        return False
    try:
        target = int(entry["section_index"])
        ratio = normalize_reader_anchor_scroll_ratio(entry.get("scroll_ratio", 0))
        fragment = str(entry.get("fragment") or "")
    except (KeyError, ValueError, TypeError, OverflowError):
        return False
    if not 0 <= target < len(_current_sections()) or ratio is None or len(fragment) > 1024:
        return False
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in fragment):
        return False
    if target > _current_epub_section_index and not _check_epub_limit_before_navigation(_current_epub_page_index + 1):
        return False
    source_ratio = normalize_reader_anchor_scroll_ratio(source_scroll_ratio)
    if source_ratio is None:
        source_ratio = _current_epub_scroll_ratio
    _epub_link_back_history = _push_epub_link_back_history(_epub_link_back_history, {
        "card_id": int(_current_epub_card_id), "filename": str(_current_epub_filename),
        "section_index": _current_epub_section_index, "scroll_ratio": source_ratio,
    })
    _record_progress(_current_epub_section_index, source_ratio)
    show_epub_in_dock(int(_current_epub_card_id), _current_epub_filename, section_index=target,
                      scroll_ratio=ratio, link_fragment=fragment, offer_due_review_prompt=False,
                      preserve_link_history=True)
    return True


def open_current_document_contents() -> bool:
    dock = _epub_dock
    if dock is None or _current_epub_card_id is None or not _epub_reader_is_visible():
        return False
    try:
        from ..backend.reader_contents import epub_contents
        from .reader_contents_popup import ReaderContentsPopup
    except ImportError:
        from backend.reader_contents import epub_contents
        from reader_contents_popup import ReaderContentsPopup
    profile, card_id, filename = _active_profile(), _current_epub_card_id, _current_epub_filename
    viewer_page = dock._view.page()
    nonce = viewer_page.bridge_nonce()
    request = object()
    dock._contents_request = request
    cached = getattr(dock, "_contents_cache", None)

    def is_current():
        return (_epub_dock is dock and _active_profile() == profile and _current_epub_card_id == card_id
                and _current_epub_filename == filename and viewer_page.bridge_nonce() == nonce
                and dock._contents_request is request and _epub_reader_is_visible())

    def load():
        if cached and cached[0] == (profile, filename):
            return cached[1]
        metadata = load_epub_metadata(_ADDON_DIR, filename, profile=profile)
        return epub_contents(Path(get_epub_extract_dir(filename, profile=profile)), metadata)

    def loaded(future):
        if not is_current():
            return
        try:
            entries = future.result()
        except Exception:
            entries = []
        dock._contents_cache = ((profile, filename), entries)

        def with_position(callback):
            def positioned(value):
                ratio = normalize_reader_anchor_scroll_ratio(value)
                if ratio is not None and is_current():
                    callback(ratio)
            _run_epub_javascript(viewer_page,
                "(() => { const max = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);"
                " return max > 0 ? Math.max(0, Math.min(1, window.scrollY / max)) : 0; })();", positioned)

        def save_at_position(label, ratio):
            if not is_current():
                return
            try:
                add_reader_bookmark(_ADDON_DIR, profile, card_id, "epub", {
                    "section_index": _current_epub_section_index, "scroll_ratio": ratio,
                    "section_title": _current_epub_section_title(),
                }, label=label, replace_label=True)
                _refresh_epub_bookmarks_panel()
                tooltip(t("reader_epub_bookmark_saved"))
            except Exception as exc:
                showInfo(t("reader_epub_bookmark_save_failed", error=exc))

        def open_entry(entry):
            if is_current():
                with_position(lambda ratio: _open_epub_contents_entry(entry, source_scroll_ratio=ratio))

        def save_place(label):
            if is_current():
                with_position(lambda ratio: save_at_position(label, ratio))

        previous = getattr(dock, "_contents_popup", None)
        if previous is not None:
            previous.close()
            previous.deleteLater()
        popup = ReaderContentsPopup(dock, entries=entries, bookmarks=_epub_bookmarks(),
                                    current_position=_current_epub_section_index, kind="epub",
                                    is_current=is_current, open_entry=open_entry, save_place=save_place)
        dock._contents_popup = popup
        popup.show_at(dock._view)

    mw.taskman.run_in_background(load, loaded)
    return True


def _follow_epub_passage(snapshot, target):
    try:
        from .reader_navigation import ReaderReturnHistory
    except ImportError:
        from frontend.reader_navigation import ReaderReturnHistory
    def open_target(source=None):
        if source is not None:
            if not hasattr(_epub_dock, '_passage_history'):
                _epub_dock._passage_history = ReaderReturnHistory()
            _epub_dock._passage_history.push(_active_profile(), {**source, 'filename': _current_epub_filename})
        show_epub_in_dock(target['card_id'], snapshot['filename'], section_index=target['section'],
            focus_offset=target['offset'], scroll_ratio=target['scroll'], passage=target.get('passage'),
            offer_due_review_prompt=False, preserve_resume=True)
    if _current_epub_card_id is not None and _epub_dock is not None:
        _capture_epub_location(open_target)
    else:
        open_target()


def _return_epub_passage():
    history = getattr(_epub_dock, '_passage_history', None)
    location = history.pop(_active_profile()) if history else None
    if not location:
        return False
    from aqt.operations import QueryOp
    profile, dock = _active_profile(), _epub_dock
    collection = getattr(mw, 'col', None)
    context = (_current_epub_card_id, _current_epub_filename, _current_epub_section_index)
    def load(col):
        try:
            from ..backend.epub_reference import resolve_epub_reference
        except ImportError:
            from backend.epub_reference import resolve_epub_reference
        snapshot = resolve_epub_reference(_ADDON_DIR, profile, col, location['card_id'])
        if snapshot['filename'] != location['filename']:
            raise ValueError('Return document changed')
        return snapshot
    def ready(snapshot):
        if (profile == _active_profile() and dock is _epub_dock and collection is getattr(mw, 'col', None)
                and context == (_current_epub_card_id, _current_epub_filename, _current_epub_section_index)):
            show_epub_in_dock(location['card_id'], snapshot['filename'], section_index=location['section'],
                focus_offset=location['offset'], scroll_ratio=location['scroll'], passage=location.get('passage'),
                offer_due_review_prompt=False, preserve_resume=True)
    QueryOp(parent=mw, op=load, success=ready).failure(
        lambda error: tooltip(t('reader_epub_reference_unavailable')) if profile == _active_profile() else None).run_in_background()
    return True


def _jump_back_from_epub_link() -> bool:
    global _epub_link_back_history
    location, remaining = _take_epub_link_back_history(_epub_link_back_history)
    if location is None:
        _epub_link_back_history = []
        returned = _return_epub_passage()
        _sync_epub_link_back_buttons()
        return returned
    if (
        int(location["card_id"]) != int(_current_epub_card_id or 0)
        or str(location["filename"]) != str(_current_epub_filename or "")
    ):
        _epub_link_back_history = []
        _sync_epub_link_back_buttons()
        return False
    _epub_link_back_history = remaining
    show_epub_in_dock(
        int(location["card_id"]),
        str(location["filename"]),
        section_index=int(location["section_index"]),
        scroll_ratio=float(location["scroll_ratio"]),
        offer_due_review_prompt=False,
        preserve_link_history=True, **({'preserve_resume': True} if _epub_passage_visit else {}),
    )
    _sync_epub_link_back_buttons()
    return True


def _on_view_url_changed(url: QUrl) -> None:
    global _current_epub_section_index, _pending_focus_offset, _pending_restore_ratio, _pending_search_query, _pending_explicit_navigation
    idx = _section_index_from_path(url.toLocalFile())
    if idx is None:
        return
    _current_epub_section_index = idx
    if not _pending_explicit_navigation:
        _pending_focus_offset = -1
        _pending_restore_ratio = 0.0
        _pending_search_query = ""
    _pending_explicit_navigation = False
    _record_progress(_current_epub_section_index, 0.0 if _pending_focus_offset >= 0 else _current_epub_scroll_ratio)


def _on_load_finished(ok: bool) -> None:
    global _pending_epub_passage
    global _pending_focus_offset, _pending_restore_ratio, _pending_search_query
    global _pending_epub_link_fragment
    if not ok or _epub_dock is None or _current_epub_card_id is None:
        return
    highlights = _current_section_highlights()
    default_color = configured_reader_default_highlight_color(_config(), _active_profile())
    js = _build_page_script(
        card_id=_current_epub_card_id,
        section_index=_current_epub_section_index,
        scroll_ratio=_pending_restore_ratio if _pending_focus_offset < 0 else 0.0,
        text_scale=_current_epub_font_scale,
        read_anchor=_current_epub_read_anchor,
        focus_offset=_pending_focus_offset,
        search_query=_pending_search_query,
        highlights=highlights,
        bridge_nonce=_epub_dock._view.page().bridge_nonce(),
        clickable_links=bool(_epub_dock._links_btn.isChecked()),
        link_fragment=_pending_epub_link_fragment,
        highlight_color=_current_epub_highlight_color,
        annotation_style=_current_epub_annotation_style,
        default_highlight_color=default_color,
        appearance=_epub_appearance(),
        preserve_layout=_current_study_source_type() == 'HTML',
        passage=_pending_epub_passage,
    )
    _pending_epub_passage = None
    try:
        from .reader_coverage import install_epub_tracker
    except ImportError:
        from frontend.reader_coverage import install_epub_tracker
    profile, card_id, filename, dock = _active_profile(), _current_epub_card_id, _current_epub_filename, _epub_dock
    install_epub_tracker(dock, _ADDON_DIR, profile, card_id, filename, mw=mw, view=dock._view,
        current=lambda: profile == _active_profile() and dock is _epub_dock
            and card_id == _current_epub_card_id and filename == _current_epub_filename,
        lengths=[max(1, len(str(section.get('text') or ''))) for section in _current_sections()])
    _run_epub_javascript(_epub_dock._view.page(), js)
    refresh_default_highlight_color(_active_profile(), default_color)
    for name in ('_appearance_combo', '_compact_appearance_combo'):
        combo = getattr(_epub_dock, name, None)
        if combo is not None:
            combo.blockSignals(True)
            combo.setCurrentIndex(combo.findData(_epub_appearance()))
            combo.blockSignals(False)
    _pending_focus_offset = -1
    _pending_restore_ratio = _current_epub_scroll_ratio
    _pending_search_query = ""
    _pending_epub_link_fragment = ""
    _update_title_and_buttons()
    _update_sources_panel()


def _load_current_section() -> None:
    if _epub_dock is None or _current_epub_filename is None:
        return
    try:
        path = _current_section_path(_current_epub_section_index)
    except Exception as exc:
        showInfo(t("reader_epub_section_open_failed", error=exc))
        return
    try:
        content_root = get_epub_extract_dir(
            _current_epub_filename,
            profile=_active_profile(),
        )
        _epub_dock._view.page().prepare_document_load(content_root, path)
    except Exception as exc:
        showInfo(t("reader_epub_section_secure_failed", error=exc))
        return
    _epub_dock._view.load(QUrl.fromLocalFile(path))


def show_epub_in_dock(
    card_id: int,
    filename: str,
    *,
    section_index: int,
    scroll_ratio: float = 0.0,
    focus_offset: int = -1,
    search_query: str = "",
    link_fragment: str = "",
    offer_due_review_prompt: bool = True,
    preserve_link_history: bool = False,
    passage: dict | None = None,
    preserve_resume: bool = False,
) -> None:
    global _epub_dock, _current_epub_card_id, _current_epub_filename, _current_epub_section_index
    global _current_epub_scroll_ratio, _current_epub_finished, _current_epub_font_scale, _current_epub_read_anchor, _pending_focus_offset, _pending_restore_ratio
    global _current_epub_page_index, _current_epub_total_pages, _current_epub_section_page, _current_epub_section_pages
    global _current_epub_read_section_index, _current_epub_limit_state
    global _pending_search_query, _pending_epub_link_fragment, _pending_explicit_navigation, _last_selection_meta
    global _current_epub_search_query
    global _epub_link_back_history, _pending_epub_passage, _epub_passage_visit
    _pending_epub_passage = passage
    _epub_passage_visit = preserve_resume

    if _epub_dock is None:
        _build_epub_dock()

    same_document = (
        int(_current_epub_card_id or 0) == int(card_id)
        and str(_current_epub_filename or "") == str(filename or "").strip()
    )
    requested_query = str(search_query or "").strip()
    if not same_document or (requested_query and requested_query != _current_epub_search_query):
        _clear_epub_find_state()
    if not same_document:
        _clear_epub_metadata_cache()
    popup = getattr(_epub_dock, "_contents_popup", None)
    if popup is not None:
        popup.close()
    if not preserve_link_history or not same_document:
        _epub_dock._contents_cache = None
    if not preserve_link_history or not same_document:
        _epub_link_back_history = []

    if not same_document and hasattr(_epub_dock, '_coverage_label'):
        _epub_dock._coverage_label.hide()
    if not preserve_resume and hasattr(_epub_dock, '_passage_history'):
        _epub_dock._passage_history.clear()
    _current_epub_card_id = int(card_id)
    _current_epub_filename = str(filename or "").strip()
    _current_epub_section_index = max(0, int(section_index))
    _current_epub_scroll_ratio = max(0.0, min(float(scroll_ratio), 1.0))
    _current_epub_page_index = max(0, _current_epub_section_index)
    _current_epub_total_pages = 0
    _current_epub_section_page = 1
    _current_epub_section_pages = 1
    _record_timer_epub_page_read(_current_epub_card_id, _current_epub_page_index)
    _pending_focus_offset = int(focus_offset)
    _pending_restore_ratio = _current_epub_scroll_ratio
    _pending_search_query = str(search_query or "")
    raw_link_fragment = str(link_fragment or "")[:1024]
    _pending_epub_link_fragment = (
        ""
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in raw_link_fragment)
        else raw_link_fragment
    )
    if requested_query:
        _current_epub_search_query = requested_query
    _pending_explicit_navigation = True
    _last_selection_meta = {}
    _, _, _current_epub_finished = get_epub_progress(_ADDON_DIR, _active_profile(), _current_epub_card_id)
    _current_epub_font_scale = get_epub_font_scale(_ADDON_DIR, _active_profile(), _current_epub_card_id)
    _current_epub_read_section_index = get_read_section_index(
        _ADDON_DIR,
        _active_profile(),
        _current_epub_card_id,
    )
    _current_epub_read_anchor = get_read_anchor(_ADDON_DIR, _active_profile(), _current_epub_card_id)
    _current_epub_limit_state = get_epub_daily_limit_status(
        _ADDON_DIR,
        _active_profile(),
        _current_epub_card_id,
        current_section_index=_current_epub_section_index,
        current_page_index=_current_epub_page_index,
        count_current_page=False,
        persist_usage=False,
    )

    _update_title_and_buttons()
    _update_sources_panel()
    _sync_epub_find_bar()
    _sync_epub_link_back_buttons()
    refresh_epub_reading_queue()
    mode = getattr(_epub_dock, '_epub_focus_mode', None)
    if mode is not None:
        mode.set_enabled(configured_epub_focus_mode())
        mode.present(eligible=True, title=_epub_dock.windowTitle())
    else:
        _epub_dock.show()
        _epub_dock.raise_()
    if _cb_epub_view_started:
        try:
            _cb_epub_view_started(int(card_id))
        except Exception:
            pass
    _load_current_section()
    if offer_due_review_prompt:
        QTimer.singleShot(
            0,
            lambda cid=int(card_id), idx=int(section_index): _offer_due_review_for_epub(
                cid,
                current_section_index=idx,
                force=False,
            ),
        )


def open_epub_location(
    card_id: int,
    section_index: int | None = None,
    *,
    focus_offset: int = -1,
    search_query: str = "",
    scroll_ratio_override: float | None = None,
    passage: dict | None = None,
) -> None:
    card = mw.col.get_card(card_id)
    note = mw.col.get_note(card.nid)
    filename = note[EPUB_FILE_FIELD]
    current_section, current_ratio, _is_finished = get_epub_progress(_ADDON_DIR, _active_profile(), card_id)
    requested_ratio = normalize_reader_anchor_scroll_ratio(scroll_ratio_override)
    show_epub_in_dock(
        card_id,
        filename,
        section_index=current_section if section_index is None else int(section_index),
        scroll_ratio=requested_ratio if requested_ratio is not None else current_ratio,
        focus_offset=focus_offset,
        search_query=search_query,
        **({'passage': passage} if passage else {}),
    )


def _on_epub_selection(idx: int, text: str, start_offset: int, end_offset: int) -> None:
    global _last_selection_meta
    cleaned = str(text or "").strip()
    field_index = int(idx)
    if (
        not cleaned
        or len(cleaned) > _MAX_EPUB_SELECTION_CHARS
        or field_index < 0
        or field_index > 3
        or _cb_fill_dock_field is None
    ):
        return
    _last_selection_meta = {
        "text": cleaned,
        "startOffset": int(start_offset),
        "endOffset": int(end_offset),
    }
    if _cb_open_add_card_dock:
        _cb_open_add_card_dock()
    _cb_fill_dock_field(
        field_index,
        external_plain_text_to_anki_html(cleaned),
        include_pdf_citation=False,
        citation_html=epub_citation(),
        source_link_kind="epub",
        mark_topic=True,
    )


def _jump_relative(delta: int) -> None:
    if _epub_dock is None or _current_epub_card_id is None:
        return
    if int(delta) > 0 and not _check_epub_limit_before_navigation(_current_epub_page_index + 1):
        return
    _record_progress(_current_epub_section_index, _current_epub_scroll_ratio)
    _run_epub_javascript(
        _epub_dock._view.page(),
        f"window.incrementoEpubPageNav && window.incrementoEpubPageNav({1 if int(delta) > 0 else -1});"
    )


def _open_epub_page_jump_dialog() -> None:
    if _epub_dock is None or _current_epub_card_id is None or _current_epub_total_pages <= 0:
        return
    dialog = QDialog(mw)
    dialog.setProperty("incrementoButtonHints", True)
    dialog.setWindowTitle(t("reader_epub_go_to_page"))
    dialog.setModal(True)
    form = QFormLayout(dialog)
    page_input = QSpinBox(dialog)
    page_input.setRange(1, int(_current_epub_total_pages))
    page_input.setValue(max(1, int(_current_epub_page_index) + 1))
    page_input.selectAll()
    form.addRow(t("reader_page_label"), page_input)
    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
        parent=dialog,
    )
    buttons.button(QDialogButtonBox.StandardButton.Ok).setText(t("reader_ok"))
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(t("reader_cancel"))
    form.addRow(buttons)
    qconnect(buttons.accepted, dialog.accept)
    qconnect(buttons.rejected, dialog.reject)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return
    target_page = max(1, min(int(page_input.value()), int(_current_epub_total_pages)))
    _run_epub_javascript(
        _epub_dock._view.page(),
        "window.incrementoGoToEpubPage && "
        f"window.incrementoGoToEpubPage({target_page});",
    )


def _jump_to_epub_page_location(
    section_index: int,
    section_page: int,
    section_pages: int,
    page_index: int,
) -> None:
    if _current_epub_card_id is None or not _current_epub_filename:
        return
    target_page_index = max(0, int(page_index))
    if target_page_index > _current_epub_page_index and not _check_epub_limit_before_navigation(
        target_page_index
    ):
        return
    total_in_section = max(1, int(section_pages))
    target_in_section = max(1, min(int(section_page), total_in_section))
    ratio = (
        0.0
        if total_in_section <= 1
        else (target_in_section - 1) / (total_in_section - 1)
    )
    _record_progress(_current_epub_section_index, _current_epub_scroll_ratio)
    show_epub_in_dock(
        int(_current_epub_card_id),
        str(_current_epub_filename),
        section_index=max(0, int(section_index)),
        scroll_ratio=max(0.0, min(float(ratio), 1.0)),
        offer_due_review_prompt=False,
        preserve_link_history=True, **({'preserve_resume': True} if _epub_passage_visit else {}),
    )


def _jump_section_boundary(delta: int) -> None:
    sections = _current_sections()
    if not sections or _current_epub_filename is None or _current_epub_card_id is None:
        return
    next_idx = max(0, min(_current_epub_section_index + int(delta), len(sections) - 1))
    if next_idx == _current_epub_section_index:
        return
    if next_idx > _current_epub_section_index and not _check_epub_limit_before_navigation(_current_epub_page_index + 1):
        return
    _record_progress(_current_epub_section_index, _current_epub_scroll_ratio)
    show_epub_in_dock(
        _current_epub_card_id,
        _current_epub_filename,
        section_index=next_idx,
        scroll_ratio=0.0 if int(delta) > 0 else 1.0,
        offer_due_review_prompt=False,
        preserve_link_history=True, **({'preserve_resume': True} if _epub_passage_visit else {}),
    )


def _select_epub_annotation_style(_index: int) -> None:
    global _current_epub_annotation_style
    if _epub_dock is None:
        return
    _current_epub_annotation_style = normalize_annotation_style(_epub_dock._annotation_style_combo.currentData())
    _run_epub_javascript(_epub_dock._view.page(),
        'window.incrementoSetEpubAnnotationStyle && window.incrementoSetEpubAnnotationStyle('
        + json.dumps(_current_epub_annotation_style) + ');')


def _select_epub_highlight_color(color: str, *, create_highlight: bool = False) -> None:
    global _current_epub_highlight_color
    try:
        resolved = normalize_highlight_color(color)
    except ValueError:
        return
    _current_epub_highlight_color = resolved
    if _epub_dock is None:
        return
    for name, button in getattr(_epub_dock, "_highlight_color_buttons", {}).items():
        button.blockSignals(True)
        button.setChecked(name == resolved)
        button.blockSignals(False)
    script = (
        "window.incrementoSetEpubHighlightColor && "
        f"window.incrementoSetEpubHighlightColor({json.dumps(resolved)});"
    )
    if create_highlight:
        script += f"window.incrementoAddEpubHighlight && window.incrementoAddEpubHighlight(null, {json.dumps(resolved)});"
    _run_epub_javascript(_epub_dock._view.page(), script)


def _choose_epub_highlight_color() -> None:
    try:
        from .highlight_color_dialog import choose_highlight_color
    except ImportError:
        from highlight_color_dialog import choose_highlight_color
    dock = _epub_dock
    if dock is None or _current_epub_card_id is None:
        return
    page = dock._view.page()
    context = (_active_profile(), _current_epub_card_id, _current_epub_filename,
               _current_epub_section_index, page.bridge_nonce())
    def matches():
        return (_epub_dock is dock and context == (
            _active_profile(), _current_epub_card_id, _current_epub_filename,
            _current_epub_section_index, page.bridge_nonce()))
    def remembered(_result):
        if not matches():
            return
        color = choose_highlight_color(
            dock, _current_epub_highlight_color, addon_dir=_ADDON_DIR, profile=context[0],
        )
        if not matches():
            return
        if color:
            _select_epub_highlight_color(color)
        _run_epub_javascript(page, 'window.incrementoPickEpubHighlightColor && '
                             f'window.incrementoPickEpubHighlightColor({json.dumps(color)});')
    _run_epub_javascript(page, 'window.incrementoRememberEpubHighlightSelection && '
                         'window.incrementoRememberEpubHighlightSelection();', remembered)


def refresh_default_highlight_color(profile: str, color: str) -> None:
    if profile != _active_profile():
        return
    if _epub_dock is not None:
        _run_epub_javascript(_epub_dock._view.page(),
            f'window.incrementoSetDefaultHighlightColor?.({json.dumps(color)});')
        button = getattr(_epub_dock, '_default_color_btn', None)
        if button is not None:
            try:
                from .highlight_color_dialog import set_default_color_button
            except ImportError:
                from highlight_color_dialog import set_default_color_button
            set_default_color_button(button, color)
            _epub_dock._compact_highlight_btn.setIcon(button.icon())
    try:
        from .epub_reference_workspace import refresh_default_highlight_color as refresh_references
    except ImportError:
        from epub_reference_workspace import refresh_default_highlight_color as refresh_references
    refresh_references(profile, color)


def _choose_epub_default_highlight_color() -> None:
    try:
        from .highlight_color_dialog import choose_highlight_color, refresh_reader_default_highlight_color
    except ImportError:
        from highlight_color_dialog import choose_highlight_color, refresh_reader_default_highlight_color
    dock = _epub_dock
    if dock is None or _current_epub_card_id is None:
        return
    page = dock._view.page()
    context = (_active_profile(), _current_epub_card_id, _current_epub_filename, page.bridge_nonce())
    color = choose_highlight_color(dock, configured_reader_default_highlight_color(_config(), context[0]),
        addon_dir=_ADDON_DIR, profile=context[0], default_color=True)
    if color is None or _epub_dock is not dock or context != (
            _active_profile(), _current_epub_card_id, _current_epub_filename, page.bridge_nonce()):
        return
    try:
        color = save_reader_default_highlight_color(mw.addonManager, _ADDON_PKG, context[0], color)
    except Exception:
        showInfo(t('settings_save_failed'))
        return
    refresh_reader_default_highlight_color(context[0], color)


def _request_highlight() -> None:
    if _epub_dock is None:
        return
    _run_epub_javascript(_epub_dock._view.page(),
        'window.incrementoAddEpubHighlight && window.incrementoAddEpubHighlight();')


def _request_snapshot() -> None:
    if _epub_dock is None:
        return
    _run_epub_javascript(
        _epub_dock._view.page(),
        "window.incrementoSnapshotEpubSelection && window.incrementoSnapshotEpubSelection();"
    )


def _toggle_epub_clickable_links(checked: bool) -> None:
    if _epub_dock is None:
        return
    if not _EPUB_TOOLBAR_TEXT:
        _refresh_epub_toolbar_text()
    enabled = bool(checked)
    tooltip_text = (
        t("reader_epub_links_disable")
        if enabled
        else t("reader_epub_links_enable")
    )
    for name in ("_links_btn", "_compact_links_btn"):
        button = getattr(_epub_dock, name, None)
        if button is None:
            continue
        button.blockSignals(True)
        button.setChecked(enabled)
        button.setText(
            _EPUB_TOOLBAR_TEXT["clickable_links"].format(
                state=t("reader_on" if enabled else "reader_off")
            )
        )
        button.setToolTip(tooltip_text)
        button.setAccessibleDescription(tooltip_text)
        button.blockSignals(False)
    _run_epub_javascript(
        _epub_dock._view.page(),
        "window.incrementoSetEpubClickableLinks && "
        f"window.incrementoSetEpubClickableLinks({json.dumps(enabled)});",
    )


def _on_extract_highlight_toggle_changed(checked: bool) -> None:
    _set_highlight_when_extracting(bool(checked))
    if _epub_dock is None:
        return
    _run_epub_javascript(
        _epub_dock._view.page(),
        f"window.incrementoSetAutoHighlightOnExtract && window.incrementoSetAutoHighlightOnExtract({json.dumps(bool(checked))});"
    )


def _adjust_epub_text_scale(delta: float) -> None:
    global _current_epub_font_scale
    reference = _focused_epub_reference()
    if reference is not None:
        reference.zoom(delta)
        return
    if _current_epub_card_id is None:
        return
    try:
        _current_epub_font_scale = set_epub_font_scale(
            _ADDON_DIR,
            _active_profile(),
            int(_current_epub_card_id),
            float(_current_epub_font_scale) + float(delta),
        )
        _load_current_section()
    except Exception as exc:
        showInfo(t("reader_epub_text_size_failed", error=exc))


def _toggle_finished(checked: bool) -> None:
    global _current_epub_finished
    _current_epub_finished = bool(checked)
    if _current_epub_card_id is None:
        return
    try:
        set_epub_progress(
            _ADDON_DIR,
            _active_profile(),
            _current_epub_card_id,
            section_index=_current_epub_section_index,
            scroll_ratio=_current_epub_scroll_ratio,
            is_finished=_current_epub_finished,
        )
    except Exception:
        pass


def on_epub_question_shown(card) -> None:
    global _epub_dock
    try:
        if card is None:
            return
        note = mw.col.get_note(card.nid)
        model = mw.col.models.get(note.mid)
        if model is None or model.get("name") != EPUB_NOTE_TYPE:
            if _epub_dock is not None:
                try:
                    _stop_epub_focus()
                    _epub_dock.hide()
                    if _cb_epub_view_stopped:
                        _cb_epub_view_stopped(_current_epub_card_id)
                except RuntimeError:
                    _epub_dock = None
            return
        filename = note[EPUB_FILE_FIELD]
        section_index, scroll_ratio, _is_finished = get_epub_progress(_ADDON_DIR, _active_profile(), card.id)
        show_epub_in_dock(
            card.id,
            filename,
            section_index=section_index,
            scroll_ratio=scroll_ratio,
            # A modal prompt opened from the question-shown hook can be hidden
            # behind the raised reader dock on macOS and leave Anki apparently
            # frozen.  Keep reviewer entry non-modal; Review Due / Review All
            # remain available in the EPUB dock.
            offer_due_review_prompt=False,
        )
    except Exception as exc:
        print(f"[Incremento] on_epub_question_shown error: {exc}")


def on_epub_reviewer_will_end() -> None:
    global _epub_dock
    if _epub_dock is not None:
        try:
            _stop_epub_focus()
            _epub_dock.hide()
            if _cb_epub_view_stopped:
                _cb_epub_view_stopped(_current_epub_card_id)
        except RuntimeError:
            _epub_dock = None


def on_add_cards_did_add_note(note) -> None:
    if getattr(note, "_incremento_epub_source_recorded", False):
        _update_sources_panel()
        return
    if _current_epub_card_id is None:
        return
    source = _add_card_source_for_new_note()
    if source and source != "epub":
        return
    import re as _re

    parts = []
    for field in (note.fields or [])[:2]:
        plain = _re.sub(r"<[^>]+>", "", field).strip()[:120]
        if plain:
            parts.append(plain)
    excerpt = " / ".join(parts)[:200]
    try:
        add_epub_card_source(
            _ADDON_DIR,
            _active_profile(),
            _current_epub_card_id,
            _current_epub_section_index,
            note.id,
            excerpt,
        )
    except Exception:
        pass
    _update_sources_panel()

    cid = _current_epub_card_id

    def _restore_epub_dock() -> None:
        if _current_epub_card_id != cid:
            return
        try:
            if _epub_dock is not None and not _epub_reader_is_visible():
                _epub_dock.show()
        except RuntimeError:
            pass

    QTimer.singleShot(0, _restore_epub_dock)


def get_selected_text(callback) -> None:
    if _epub_dock is None:
        callback("")
        return
    try:
        _run_epub_javascript(
            _epub_dock._view.page(),
            "(function(){ return (window._lastEpubSelection || '').trim(); })();",
            lambda text: callback(str(text or "").strip()),
        )
    except Exception:
        callback("")


def sync_epub_note_type() -> None:
    try:
        ensure_epub_note_type(mw.col)
    except Exception:
        pass

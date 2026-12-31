"""
add_card_dock.py — persistent Add Card dock widget.

Wraps Anki's native AddCards dialog inside a QDockWidget so it stays
open across card reviews.

Public API:
    open_add_card_dock() — show or rebuild the dock
    fill_dock_field(idx, text) — append text (with PDF citation) to field idx
    do_fill(idx, text) — inner fill, bypasses citation
    get_add_card_dock() — return the current dock instance (may be None)
"""

import json
import os
import time
import weakref

from aqt import mw
from aqt import gui_hooks
from aqt.qt import (
    QDockWidget,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTimer,
    Qt,
    QVBoxLayout,
    QWidget,
)
from aqt.utils import tooltip

try:
    from .reader_links import prepare_pdf_previews_for_editor
except ImportError:
    from reader_links import prepare_pdf_previews_for_editor

try:
    from ..backend.i18n import t
except ImportError:
    from backend.i18n import t  # type: ignore

try:
    from ..backend.config_service import (
        load_addon_config,
        configured_extract_default_type as _configured_extract_default_type,
    )
except ImportError:
    from config_service import (  # type: ignore
        load_addon_config,
        configured_extract_default_type as _configured_extract_default_type,
    )

try:
    from ..backend.extraction_drafts import (
        clear_extraction_draft,
        load_extraction_draft,
        save_extraction_draft,
    )
    from ..backend.paths import get_active_profile as _active_profile
    from ..backend.web_extract_anchors import (
        MAX_PENDING_WEB_EXTRACT_RECORDS,
        normalize_web_extract_record,
        normalize_web_extract_records,
    )
except ImportError:
    from extraction_drafts import (  # type: ignore
        clear_extraction_draft,
        load_extraction_draft,
        save_extraction_draft,
    )
    from paths import get_active_profile as _active_profile  # type: ignore
    from web_extract_anchors import (  # type: ignore
        MAX_PENDING_WEB_EXTRACT_RECORDS,
        normalize_web_extract_record,
        normalize_web_extract_records,
    )

try:
    from ..backend.reviewer_tags import append_missing_tags
except Exception:
    try:
        from reviewer_tags import append_missing_tags  # type: ignore
    except Exception:
        append_missing_tags = None  # type: ignore

try:
    from ..backend.reviewer_extract import (
        knowledge_tree_link_state, initial_extract_field_values,
        extract_source_field_values, has_extract_content,
    )
except Exception:
    try:
        from reviewer_extract import (  # type: ignore
            knowledge_tree_link_state, initial_extract_field_values,
            extract_source_field_values, has_extract_content,
        )
    except Exception:
        knowledge_tree_link_state = None  # type: ignore

_add_card_dock = None  # QDockWidget instance, persists across card reviews
_SELECTION_TTL_SEC = 20.0
_last_selection_source = ""
_last_selection_text = ""
_last_selection_seen = 0.0
_last_add_mode_editor = None
_current_extract_priority: float | None = None
_current_extract_mark_topic: bool | None = None
_current_extract_mark_item: bool | None = None
_current_extract_link_to_knowledge_tree: bool | None = None
_pending_extract_options: dict | None = None
_suspend_extract_mark_topic_sync_depth = 0
_pending_extract_context: dict | None = None
_reviewer_extract_session: dict | None = None
_suppress_next_reviewer_queue_refresh: dict | None = None
_last_fill_source = ""
_last_fill_seen = 0.0
_tracked_tag_button_editors: list[weakref.ReferenceType] = []
_scratch_priority_token_counter = 0
_draft_autosave_generation = 0
_restoring_extract_draft = False
_DRAFT_OWNER_ATTR = "_incremento_add_card_draft_owner"
_REVIEWER_EXTRACT_SNAPSHOT_ATTR = "_incremento_reviewer_extract_snapshot"
_REVIEWER_EXTRACT_SOURCE_ATTR = "_incremento_reviewer_extract_source_card_id"
_WEB_EXTRACT_RECORDS_ATTR = "_incremento_web_extract_records"
_ADDON_PKG = __name__.split(".")[0] if "." in __name__ else "incremento"
_ADDON_DIR = os.path.dirname(os.path.dirname(__file__))
_DEFAULT_SCRATCH_PRIORITY = 50.0
_DEFAULT_EXTRACT_SOURCE_LINKS = {
    "pdf": True,
    "epub": True,
    "web": True,
    "parent": True,
}
_DEFAULT_ADD_CARD_TOPIC_TAGS = ["topic"]
_DEFAULT_ADD_CARD_ITEM_TAGS = ["item"]
_ADD_CARD_PRIORITY_BUTTON_ID = "incremento-add-card-priority"
_EXTRACT_BATCH_BUTTON_ID = "incremento-add-card-batch-qa"
_TOPIC_TAG_BUTTON_ID = "incremento-add-card-topic-tag"
_ITEM_TAG_BUTTON_ID = "incremento-add-card-item-tag"
_STAGED_VIDEO_CLIP_PREFIX = "incremento-video-clip-"


def _clamp_priority(value) -> float:
    try:
        number = float(value)
    except Exception:
        number = _DEFAULT_SCRATCH_PRIORITY
    return round(max(0.0, min(100.0, number)), 4)


def _config(config: dict | None = None) -> dict:
    if config is not None:
        return config or {}
    try:
        return load_addon_config(mw.addonManager, _ADDON_PKG)
    except Exception:
        return {}


def _detach_embedded_window_menu_bar(window) -> None:
    """Prevent an embedded QMainWindow from overriding Anki's native menu bar."""
    try:
        window.setMenuBar(None)
    except Exception:
        pass


def _normalize_text(text) -> str:
    return str(text or "").replace("\u2029", "\n").strip()


def _normalize_tag_list(raw_tags, default: list[str] | None = None) -> list[str]:
    if isinstance(raw_tags, str):
        parts = raw_tags.replace("\n", ",").split(",")
    elif isinstance(raw_tags, (list, tuple, set)):
        parts = list(raw_tags)
    elif default is not None:
        parts = list(default)
    else:
        parts = []

    tags: list[str] = []
    seen: set[str] = set()
    for item in parts:
        tag = str(item or "").strip()
        if not tag:
            continue
        normalized = tag.lower()
        if normalized in seen:
            continue
        seen.add(normalized)
        tags.append(tag)
    return tags


def _has_recent_selection() -> bool:
    return bool(_last_selection_source) and (
        time.monotonic() - _last_selection_seen
    ) < _SELECTION_TTL_SEC


def _set_transfer_buttons_visible(editor, visible: bool) -> None:
    try:
        editor.web.eval(
            f"""
            (function() {{
              var visible = {json.dumps(bool(visible))};
              if (!window.incrementoTransferButtons) {{
                return;
              }}
              window.incrementoTransferButtons.setVisible(visible);
            }})();
            """
        )
    except Exception:
        pass


def _dock_editor():
    dock = get_add_card_dock()
    if dock is None:
        return None
    dlg = getattr(dock, "_addcards_dialog", None)
    if dlg is not None:
        return getattr(dlg, "editor", None)
    try:
        return dock.widget().editor
    except Exception:
        return None


def note_owns_add_card_draft(note) -> bool:
    """Return whether a saved note came from Incremento's embedded Add dock."""
    return bool(note is not None and getattr(note, _DRAFT_OWNER_ATTR, False))


def web_extract_records_for_note(note) -> list[dict]:
    """Return the bounded transient Web-anchor snapshot attached at note add."""
    return normalize_web_extract_records(
        getattr(note, _WEB_EXTRACT_RECORDS_ATTR, []) if note is not None else [],
        limit=MAX_PENDING_WEB_EXTRACT_RECORDS,
    )


def _snapshot_web_extract_records_on_note(note, context: dict) -> None:
    if not note_owns_add_card_draft(note):
        return
    records = normalize_web_extract_records(
        context.get("web_extract_records") or [],
        limit=MAX_PENDING_WEB_EXTRACT_RECORDS,
    )
    if not records:
        return
    try:
        setattr(note, _WEB_EXTRACT_RECORDS_ATTR, records)
    except Exception:
        pass


def _mark_add_card_draft_owner(note=None) -> bool:
    target = note
    if target is None:
        target = getattr(_dock_editor(), "note", None)
    if target is None:
        return False
    try:
        setattr(target, _DRAFT_OWNER_ATTR, True)
        return True
    except Exception:
        return False


def _is_live_add_mode_editor(editor) -> bool:
    try:
        return bool(
            editor is not None
            and getattr(editor, "addMode", False)
            and getattr(editor, "note", None) is not None
        )
    except Exception:
        return False


def _same_note(left, right) -> bool:
    if left is right and left is not None:
        return True
    try:
        left_id = int(getattr(left, "id", 0) or 0)
        right_id = int(getattr(right, "id", 0) or 0)
    except Exception:
        return False
    return left_id > 0 and left_id == right_id


def _current_add_mode_editor(context=None):
    # Editor webviews pass their owning Editor as the JS bridge context. Prefer
    # it so a native Add window never updates the embedded dock's note (or vice
    # versa) when both are open.
    if _is_live_add_mode_editor(context):
        return context
    editor = _dock_editor()
    if _is_live_add_mode_editor(editor):
        return editor
    global _last_add_mode_editor
    try:
        if _is_live_add_mode_editor(_last_add_mode_editor):
            return _last_add_mode_editor
    except Exception:
        _last_add_mode_editor = None
    return None


def _iter_tracked_tag_button_editors():
    alive: list[weakref.ReferenceType] = []
    editors = []
    for ref in _tracked_tag_button_editors:
        try:
            editor = ref()
        except Exception:
            editor = None
        if editor is None:
            continue
        alive.append(ref)
        editors.append(editor)
    if len(alive) != len(_tracked_tag_button_editors):
        _tracked_tag_button_editors[:] = alive
    return editors


def _track_tag_button_editor(editor) -> None:
    for existing in _iter_tracked_tag_button_editors():
        if existing is editor:
            return
    try:
        _tracked_tag_button_editors.append(weakref.ref(editor))
    except Exception:
        pass


def configured_extract_notetype_name(config: dict | None = None) -> str:
    cfg = _config(config)
    return str((cfg or {}).get("extract_notetype") or "").strip()


def configured_extract_priority(config: dict | None = None) -> float:
    cfg = _config(config)
    if "extract_priority" in cfg:
        return _clamp_priority(cfg.get("extract_priority"))
    lower_is_more_important = bool(cfg.get("priority_lower_is_more_important", True))
    return 40.0 if lower_is_more_important else 60.0


def configured_extract_priority_multiplier(config: dict | None = None) -> float:
    cfg = _config(config)
    lower_is_more_important = bool(cfg.get("priority_lower_is_more_important", True))
    default = 0.98 if lower_is_more_important else 1.02
    try:
        value = float(cfg.get("extract_priority_multiplier", default))
    except Exception:
        value = default
    return round(max(0.01, min(10.0, value)), 4)


def calculate_extract_priority(
    source_priority,
    config: dict | None = None,
    *,
    fallback_priority=None,
) -> float:
    cfg = _config(config)
    fallback = configured_extract_priority(cfg) if fallback_priority is None else _clamp_priority(fallback_priority)
    try:
        source = float(source_priority)
    except Exception:
        return fallback
    return _clamp_priority(source * configured_extract_priority_multiplier(cfg))


def configured_extract_default_type(config: dict | None = None) -> str:
    return _configured_extract_default_type(_config(config))


def configured_extract_mark_topic(config: dict | None = None) -> bool:
    return configured_extract_default_type(config) == "topic"


def configured_extract_copy_source_tags(config: dict | None = None) -> bool:
    cfg = _config(config)
    return bool(cfg.get("extract_copy_source_tags", False))


def configured_add_card_topic_tags(config: dict | None = None) -> list[str]:
    cfg = _config(config)
    return _normalize_tag_list(
        (cfg or {}).get("add_card_topic_tags"),
        default=_DEFAULT_ADD_CARD_TOPIC_TAGS,
    )


def configured_add_card_item_tags(config: dict | None = None) -> list[str]:
    cfg = _config(config)
    return _normalize_tag_list(
        (cfg or {}).get("add_card_item_tags"),
        default=_DEFAULT_ADD_CARD_ITEM_TAGS,
    )


def configured_extract_source_links(config: dict | None = None) -> dict[str, bool]:
    cfg = _config(config)
    raw = (cfg or {}).get("extract_source_links", _DEFAULT_EXTRACT_SOURCE_LINKS)
    if isinstance(raw, bool):
        return {key: bool(raw) for key in _DEFAULT_EXTRACT_SOURCE_LINKS}
    if not isinstance(raw, dict):
        return dict(_DEFAULT_EXTRACT_SOURCE_LINKS)
    merged = dict(_DEFAULT_EXTRACT_SOURCE_LINKS)
    for key in merged:
        if key in raw:
            merged[key] = bool(raw.get(key))
    return merged


def should_add_extract_source_link(kind: str, config: dict | None = None) -> bool:
    return bool(configured_extract_source_links(config).get(str(kind or "").strip(), True))


def _note_has_content(note) -> bool:
    if note is None:
        return False
    try:
        if any(str(val or "").strip() for val in list(getattr(note, "fields", []) or [])):
            return True
    except Exception:
        pass
    try:
        if any(str(tag or "").strip() for tag in list(getattr(note, "tags", []) or [])):
            return True
    except Exception:
        pass
    return False


def should_apply_extract_notetype(
    configured_name: str,
    current_name: str,
    *,
    note_has_content: bool,
) -> bool:
    target = str(configured_name or "").strip()
    current = str(current_name or "").strip()
    return bool(target) and target != current and not note_has_content


def _ensure_incremento_metadata_fields_saved(models, model) -> bool:
    try:
        from ..backend.note_metadata import ensure_incremento_metadata_fields
    except Exception:
        try:
            from note_metadata import ensure_incremento_metadata_fields  # type: ignore
        except Exception:
            return False

    try:
        return bool(ensure_incremento_metadata_fields(models, model, save=True))
    except TypeError:
        try:
            changed = bool(ensure_incremento_metadata_fields(models, model))
        except Exception:
            return False
        if changed:
            try:
                models.update_dict(model)
            except Exception:
                return False
        return changed
    except Exception:
        return False


def _apply_configured_extract_notetype() -> None:
    dock = get_add_card_dock()
    if dock is None:
        return

    dlg = getattr(dock, "_addcards_dialog", None)
    editor = getattr(dlg, "editor", None) if dlg is not None else None
    if dlg is None or editor is None:
        return

    configured_name = configured_extract_notetype_name()
    if not configured_name:
        return

    try:
        model = mw.col.models.by_name(configured_name)
    except Exception:
        model = None
    if model is None:
        return

    note = getattr(editor, "note", None)
    current_name = ""
    try:
        if note is not None:
            current_name = str(note.note_type().get("name") or "")
    except Exception:
        current_name = ""

    if not should_apply_extract_notetype(
        configured_name,
        current_name,
        note_has_content=_note_has_content(note),
    ):
        return

    deck_id = None
    try:
        deck_id = dlg.deck_chooser.selected_deck_id
    except Exception:
        deck_id = None

    try:
        _ensure_incremento_metadata_fields_saved(mw.col.models, model)
        dlg.set_note_type(model["id"])
        if deck_id is not None:
            dlg.set_deck(deck_id)
    except Exception:
        return

    _set_transfer_buttons_visible(editor, _has_recent_selection())


def _inject_transfer_buttons(editor) -> None:
    note = getattr(editor, "note", None)
    field_names = []
    try:
        if note:
            field_names = [f["name"] for f in note.note_type()["flds"]]
    except Exception:
        field_names = []
    try:
        pending_options = pending_extract_options() or {}
        has_recent_selection = _has_recent_selection()
        options_visible = has_recent_selection or bool(pending_options)
        if _current_extract_priority is not None:
            extract_priority = _extract_priority_for_transfer()
        elif pending_options.get("priority") is not None:
            extract_priority = _clamp_priority(pending_options.get("priority"))
        elif has_recent_selection:
            extract_priority = source_relative_extract_priority_for_source(
                _last_selection_source
            )
        else:
            extract_priority = configured_extract_priority()
        scratch_priority = scratch_priority_for_editor(editor)

        if _current_extract_mark_topic is not None:
            extract_mark_topic = _extract_mark_topic_for_transfer()
        elif "mark_topic" in pending_options:
            extract_mark_topic = bool(pending_options.get("mark_topic"))
        else:
            extract_mark_topic = configured_extract_mark_topic()

        tree_context = pending_extract_context() or {}
        tree_link_enabled = bool(tree_context.get("knowledge_tree_link_enabled"))
        if _current_extract_link_to_knowledge_tree is not None:
            tree_link_checked = bool(_current_extract_link_to_knowledge_tree)
        elif "link_to_knowledge_tree" in pending_options:
            tree_link_checked = bool(pending_options.get("link_to_knowledge_tree"))
        else:
            tree_link_checked = bool(tree_context.get("link_to_knowledge_tree"))
        tree_link_tooltip = str(tree_context.get("knowledge_tree_tooltip") or "")
        extract_source = str(
            pending_options.get("source") or _last_fill_source or _last_selection_source
        ).strip().lower()
        source_labels = {
            "pdf": "PDF", "epub": "EPUB",
            "web": t("reader_web_name"), "video": t("reader_video_name"),
            "writing": t("reader_writing"), "selection": t("add_card_selection"),
        }
        extract_source_label = source_labels.get(extract_source, t("add_card_selection"))
        extract_labels = {
            "composer": t("add_card_extract_composer"),
            "autosaves": t("add_card_draft_autosaves"),
            "priority": t("add_card_priority"),
            "topic": t("add_card_topic"),
            "tree_child": t("add_card_tree_child"),
            "batch": t("add_card_batch_qa"),
            "selection": t("add_card_selection"),
            "card_priority": t("add_card_card_priority"),
            "field_number": t("reader_field_number", number="{number}"),
            "insert_into_field": t("editor_insert_selected_text_into_field", field="{field}"),
        }
        editor.web.eval(
            f"""
            (function() {{
              var visible = {json.dumps(has_recent_selection)};
              var optionsVisible = {json.dumps(options_visible)};
              var fieldNames = {json.dumps(field_names)};
              var defaultExtractPriority = {json.dumps(extract_priority)};
              var defaultScratchPriority = {json.dumps(scratch_priority)};
              var defaultExtractTopic = {json.dumps(extract_mark_topic)};
              var defaultExtractTreeLink = {json.dumps(tree_link_checked)};
              var extractTreeLinkEnabled = {json.dumps(tree_link_enabled)};
              var extractTreeLinkTooltip = {json.dumps(tree_link_tooltip)};
              var extractSourceLabel = {json.dumps(extract_source_label)};
              var extractLabels = {json.dumps(extract_labels)};
              if (!window.incrementoTransferButtons) {{
                var styleId = 'incremento-transfer-style';
                if (!document.getElementById(styleId)) {{
                  var style = document.createElement('style');
                  style.id = styleId;
                  style.textContent = `
                    .incremento-transfer-btn {{
                      width: 24px;
                      height: 24px;
                      margin-left: 6px;
                      border: 1px solid rgba(120, 132, 156, 0.38);
                      border-radius: 999px;
                      background: transparent;
                      color: #98a2b3;
                      cursor: pointer;
                      display: none;
                      align-items: center;
                      justify-content: center;
                      font-size: 13px;
                      line-height: 1;
                      vertical-align: middle;
                    }}
                    .incremento-transfer-btn:hover {{
                      background: rgba(72, 128, 255, 0.12);
                      color: #7fb0ff;
                      border-color: rgba(45, 91, 209, 0.38);
                    }}
                    .incremento-extract-options {{
                      display: none;
                      align-items: center;
                      flex-wrap: wrap;
                      gap: 8px;
                      margin: 7px 0 9px;
                      padding: 7px 9px;
                      border: 1px solid rgba(120, 132, 156, 0.28);
                      border-radius: 10px;
                      background: rgba(72, 128, 255, 0.08);
                      color: inherit;
                      font-size: 12px;
                    }}
                    .incremento-extract-heading {{
                      font-size: 13px;
                    }}
                    .incremento-extract-source {{
                      padding: 2px 7px;
                      border-radius: 999px;
                      background: rgba(72, 128, 255, 0.16);
                      font-weight: 700;
                    }}
                    .incremento-extract-save-state {{
                      color: #98a2b3;
                      white-space: nowrap;
                    }}
                    .incremento-extract-options input[type="number"] {{
                      width: 62px;
                      padding: 2px 5px;
                      border-radius: 6px;
                      border: 1px solid rgba(120, 132, 156, 0.42);
                      background: rgba(255, 255, 255, 0.92);
                      color: #101828;
                      font-weight: 700;
                    }}
                    .incremento-extract-options label {{
                      display: inline-flex;
                      align-items: center;
                      gap: 4px;
                      white-space: nowrap;
                    }}
                    .incremento-scratch-priority {{
                      display: none;
                      align-items: center;
                      gap: 8px;
                      margin: 7px 0 9px;
                      padding: 6px 0 0;
                      color: inherit;
                      font-size: 12px;
                    }}
                    .incremento-scratch-priority label {{
                      display: inline-flex;
                      align-items: center;
                      gap: 6px;
                      white-space: nowrap;
                    }}
                    .incremento-scratch-priority input[type="number"] {{
                      width: 70px;
                      padding: 2px 5px;
                      border-radius: 6px;
                      border: 1px solid rgba(120, 132, 156, 0.42);
                      background: rgba(255, 255, 255, 0.92);
                      color: #101828;
                      font-weight: 700;
                    }}
                    .incremento-extract-batch-btn {{
                      margin-left: auto;
                      padding: 4px 10px;
                      border-radius: 8px;
                      border: 1px solid rgba(45, 91, 209, 0.3);
                      background: rgba(255, 255, 255, 0.86);
                      color: #1d4ed8;
                      font-size: 12px;
                      font-weight: 700;
                      cursor: pointer;
                    }}
                    .incremento-extract-batch-btn:hover {{
                      background: rgba(255, 255, 255, 0.96);
                    }}
                  `;
                  document.head.appendChild(style);
                }}

                window.incrementoTransferButtons = {{
                  visible: false,
                  optionsVisible: optionsVisible,
                  fieldNames: [],
                  extractPriority: defaultExtractPriority,
                  scratchPriority: defaultScratchPriority,
                  extractTopic: defaultExtractTopic,
                  extractTreeLink: defaultExtractTreeLink,
                  syncExtractOptions: function() {{
                    pycmd('incremento_extract_options:' + JSON.stringify({{
                      priority: this.extractPriority,
                      markTopic: this.extractTopic,
                      linkToKnowledgeTree: this.extractTreeLink
                    }}));
                  }},
                  syncScratchPriority: function() {{
                    pycmd('incremento_scratch_priority:' + JSON.stringify({{
                      priority: this.scratchPriority
                    }}));
                  }},
                  fieldNodes: function() {{
                    var explicit = Array.from(
                      document.querySelectorAll(
                        '[contenteditable="true"][id^="f"], div[id^="f"][contenteditable], textarea[id^="f"]'
                      )
                    );
                    if (explicit.length) {{
                      return explicit;
                    }}
                    return Array.from(document.querySelectorAll('[contenteditable="true"], textarea'))
                      .filter(function(el) {{
                        return !el.closest('.note-editor-toolbar');
                      }});
                  }},
                  fieldIndex: function(field, fallbackIdx) {{
                    var match = /^f(\\d+)$/.exec(field.id || '');
                    if (match) {{
                      return Number(match[1]);
                    }}
                    var ord = field.getAttribute('data-ord');
                    if (ord !== null && ord !== '') {{
                      return Number(ord);
                    }}
                    return fallbackIdx;
                  }},
                  fieldHost: function(field) {{
                    return (
                      field.closest('[data-field-ord]')
                      || field.closest('.field')
                      || field.closest('[class*="field"]')
                      || field.parentElement
                    );
                  }},
                  actionHost: function(host, idx) {{
                    if (!host) {{
                      return null;
                    }}
                    var fieldName = this.fieldNames[idx] || '';
                    var candidates = Array.from(host.querySelectorAll('div, header, section'));
                    var named = candidates.filter(function(el) {{
                      var text = (el.textContent || '').trim();
                      return text && fieldName && text.indexOf(fieldName) !== -1;
                    }});
                    var namedWithButtons = named.find(function(el) {{
                      return !!el.querySelector('button');
                    }});
                    if (namedWithButtons) {{
                      var buttonParent = Array.from(namedWithButtons.querySelectorAll('button'))
                        .map(function(btn) {{ return btn.parentElement; }})
                        .find(function(el) {{ return !!el; }});
                      return buttonParent || namedWithButtons;
                    }}
                    var anyButtonParent = Array.from(host.querySelectorAll('button'))
                      .map(function(btn) {{ return btn.parentElement; }})
                      .find(function(el) {{ return !!el; }});
                    return anyButtonParent || host;
                  }},
                  ensureExtractOptions: function() {{
                    var firstField = this.fieldNodes()[0];
                    if (!firstField) {{
                      return null;
                    }}
                    var host = this.fieldHost(firstField) || firstField.parentElement;
                    if (!host) {{
                      return null;
                    }}
                    var panel = document.getElementById('incremento-extract-options');
                    if (!panel) {{
                      panel = document.createElement('div');
                      panel.id = 'incremento-extract-options';
                      panel.className = 'incremento-extract-options';
                      panel.setAttribute('aria-label', extractLabels.composer);
                      panel.innerHTML = [
                        '<strong class="incremento-extract-heading">' + extractLabels.composer + '</strong>',
                        '<span id="incremento-extract-source" class="incremento-extract-source"></span>',
                        '<span class="incremento-extract-save-state" aria-live="polite">' + extractLabels.autosaves + '</span>',
                        '<label>' + extractLabels.priority + ' <input id="incremento-extract-priority" type="number" min="0" max="100" step="0.1"></label>',
                        '<label><input id="incremento-extract-topic" type="checkbox"> ' + extractLabels.topic + '</label>',
                        '<label id="incremento-extract-tree-link-wrap"><input id="incremento-extract-tree-link" type="checkbox"> ' + extractLabels.tree_child + '</label>',
                        '<button id="incremento-extract-batch" class="incremento-extract-batch-btn" type="button">' + extractLabels.batch + '</button>'
                      ].join('');
                      host.parentElement.insertBefore(panel, host);
                      var prio = panel.querySelector('#incremento-extract-priority');
                      var topic = panel.querySelector('#incremento-extract-topic');
                      var treeLink = panel.querySelector('#incremento-extract-tree-link');
                      var treeLinkWrap = panel.querySelector('#incremento-extract-tree-link-wrap');
                      var batchBtn = panel.querySelector('#incremento-extract-batch');
                      var sourceBadge = panel.querySelector('#incremento-extract-source');
                      sourceBadge.textContent = extractSourceLabel || extractLabels.selection;
                      prio.value = String(this.extractPriority);
                      topic.checked = !!this.extractTopic;
                      treeLink.checked = !!this.extractTreeLink;
                      treeLink.disabled = !extractTreeLinkEnabled;
                      treeLinkWrap.style.display = extractTreeLinkEnabled ? 'inline-flex' : 'none';
                      treeLinkWrap.title = extractTreeLinkTooltip;
                      prio.addEventListener('change', function() {{
                        var value = Number(prio.value);
                        if (!Number.isFinite(value)) {{
                          value = defaultExtractPriority;
                        }}
                        value = Math.max(0, Math.min(100, value));
                        prio.value = String(value);
                        window.incrementoTransferButtons.extractPriority = value;
                        window.incrementoTransferButtons.syncExtractOptions();
                      }});
                      topic.addEventListener('change', function() {{
                        window.incrementoTransferButtons.extractTopic = !!topic.checked;
                        window.incrementoTransferButtons.syncExtractOptions();
                      }});
                      treeLink.addEventListener('change', function() {{
                        window.incrementoTransferButtons.extractTreeLink = !!treeLink.checked;
                        window.incrementoTransferButtons.syncExtractOptions();
                      }});
                      batchBtn.addEventListener('click', function(evt) {{
                        evt.preventDefault();
                        evt.stopPropagation();
                        pycmd('incremento_open_extract_batch');
                      }});
                      this.syncExtractOptions();
                    }}
                    return panel;
                  }},
                  ensureScratchPriority: function() {{
                    var firstField = this.fieldNodes()[0];
                    if (!firstField) {{
                      return null;
                    }}
                    var host = this.fieldHost(firstField) || firstField.parentElement;
                    if (!host || !host.parentElement) {{
                      return null;
                    }}
                    var panel = document.getElementById('incremento-scratch-priority');
                    if (!panel) {{
                      panel = document.createElement('div');
                      panel.id = 'incremento-scratch-priority';
                      panel.className = 'incremento-scratch-priority';
                      panel.innerHTML = [
                        '<label>' + extractLabels.card_priority + ' <input id="incremento-scratch-priority-input" type="number" min="0" max="100" step="0.1"></label>'
                      ].join('');
                      host.parentElement.insertBefore(panel, host);
                      var input = panel.querySelector('#incremento-scratch-priority-input');
                      input.value = String(this.scratchPriority);
                      var syncScratchPriorityInput = function(normalizeDisplay) {{
                        var rawValue = String(input.value || '').trim();
                        if (!rawValue) {{
                          return;
                        }}
                        var value = Number(rawValue);
                        if (!Number.isFinite(value)) {{
                          if (!normalizeDisplay) {{
                            return;
                          }}
                          value = defaultScratchPriority;
                        }}
                        value = Math.max(0, Math.min(100, value));
                        if (normalizeDisplay) {{
                          input.value = String(value);
                        }}
                        window.incrementoTransferButtons.scratchPriority = value;
                        window.incrementoTransferButtons.syncScratchPriority();
                      }};
                      input.addEventListener('input', function() {{
                        syncScratchPriorityInput(false);
                      }});
                      input.addEventListener('change', function() {{
                        syncScratchPriorityInput(true);
                      }});
                      this.syncScratchPriority();
                    }}
                    return panel;
                  }},
                  render: function() {{
                    var panel = this.ensureExtractOptions();
                    var scratchPanel = this.ensureScratchPriority();
                    if (panel) {{
                      panel.style.display = this.optionsVisible ? 'flex' : 'none';
                    }}
                    if (scratchPanel) {{
                      scratchPanel.style.display = this.optionsVisible ? 'none' : 'flex';
                    }}
                    this.fieldNodes().forEach(function(field, fallbackIdx) {{
                      var idx = window.incrementoTransferButtons.fieldIndex(field, fallbackIdx);
                      var host = window.incrementoTransferButtons.fieldHost(field);
                      var actionHost = window.incrementoTransferButtons.actionHost(host, idx);
                      if (!actionHost) {{
                        return;
                      }}
                      var selector = '.incremento-transfer-btn[data-idx="' + idx + '"]';
                      var btn = actionHost.querySelector(selector);
                      if (!btn) {{
                        btn = document.createElement('button');
                        btn.type = 'button';
                        btn.className = 'incremento-transfer-btn';
                        btn.dataset.idx = String(idx);
                        var name = window.incrementoTransferButtons.fieldNames[idx] || extractLabels.field_number.replace('{{number}}', String(idx + 1));
                        btn.title = extractLabels.insert_into_field.replace('{{field}}', function() {{ return name; }});
                        btn.ariaLabel = btn.title;
                        btn.innerHTML = '&#x21E2;';
                        btn.addEventListener('mousedown', function(evt) {{
                          evt.preventDefault();
                          evt.stopPropagation();
                        }});
                        btn.addEventListener('click', function(evt) {{
                          evt.preventDefault();
                          evt.stopPropagation();
                          pycmd('incremento_transfer_selection:' + idx);
                        }});
                        actionHost.appendChild(btn);
                      }}
                      btn.style.display = window.incrementoTransferButtons.visible
                        ? 'inline-flex'
                        : 'none';
                    }});
                  }},
                  setFieldNames: function(names) {{
                    this.fieldNames = Array.isArray(names) ? names.slice() : [];
                  }},
                  setVisible: function(nextVisible) {{
                    this.visible = !!nextVisible;
                    this.render();
                  }},
                  setOptionsVisible: function(nextVisible) {{
                    this.optionsVisible = !!nextVisible;
                    this.render();
                  }},
                }};

                if (!window.incrementoTransferButtonsObserver) {{
                  window.incrementoTransferButtonsObserver = new MutationObserver(function() {{
                    if (window.incrementoTransferButtons) {{
                      window.incrementoTransferButtons.render();
                    }}
                  }});
                  window.incrementoTransferButtonsObserver.observe(document.body, {{
                    childList: true,
                    subtree: true,
                  }});
                }}
              }}

              if (window.incrementoTransferButtons) {{
                window.incrementoTransferButtons.optionsVisible = optionsVisible;
                window.incrementoTransferButtons.extractPriority = defaultExtractPriority;
                window.incrementoTransferButtons.scratchPriority = defaultScratchPriority;
                window.incrementoTransferButtons.extractTopic = defaultExtractTopic;
                window.incrementoTransferButtons.extractTreeLink = defaultExtractTreeLink;
                var existingPanel = document.getElementById('incremento-extract-options');
                var existingScratchPanel = document.getElementById('incremento-scratch-priority');
                if (existingPanel) {{
                  var existingPrio = existingPanel.querySelector('#incremento-extract-priority');
                  var existingTopic = existingPanel.querySelector('#incremento-extract-topic');
                  var existingTreeLink = existingPanel.querySelector('#incremento-extract-tree-link');
                  var existingTreeLinkWrap = existingPanel.querySelector('#incremento-extract-tree-link-wrap');
                  var existingSourceBadge = existingPanel.querySelector('#incremento-extract-source');
                  if (existingPrio) {{
                    existingPrio.value = String(defaultExtractPriority);
                  }}
                  if (existingTopic) {{
                    existingTopic.checked = !!defaultExtractTopic;
                  }}
                  if (existingTreeLink) {{
                    existingTreeLink.checked = !!defaultExtractTreeLink;
                    existingTreeLink.disabled = !extractTreeLinkEnabled;
                  }}
                  if (existingTreeLinkWrap) {{
                    existingTreeLinkWrap.style.display = extractTreeLinkEnabled ? 'inline-flex' : 'none';
                    existingTreeLinkWrap.title = extractTreeLinkTooltip;
                  }}
                  if (existingSourceBadge) {{
                    existingSourceBadge.textContent = extractSourceLabel || extractLabels.selection;
                  }}
                  window.incrementoTransferButtons.syncExtractOptions();
                }}
                if (existingScratchPanel) {{
                  var existingScratchInput = existingScratchPanel.querySelector('#incremento-scratch-priority-input');
                  if (existingScratchInput) {{
                    existingScratchInput.value = String(defaultScratchPriority);
                  }}
                }}
              }}
              window.incrementoTransferButtons.setFieldNames(fieldNames);
              window.incrementoTransferButtons.setVisible(visible);
            }})();
            """
        )
    except Exception:
        pass
    try:
        _apply_extract_topic_default_to_editor(editor)
    except Exception:
        pass


def _note_tags(note) -> list[str]:
    try:
        return [
            str(tag or "").strip()
            for tag in list(getattr(note, "tags", []) or [])
            if str(tag or "").strip()
        ]
    except Exception:
        return []


def _set_note_tags(note, tags: list[str]) -> None:
    try:
        note.tags = list(tags)
    except Exception:
        pass


def _stored_auto_extract_tag_keys_for_editor(editor) -> set[str]:
    if editor is None:
        return set()
    try:
        stored = getattr(editor, "_incremento_auto_extract_tag_keys", []) or []
    except Exception:
        return set()
    return {
        str(tag or "").strip().lower()
        for tag in list(stored)
        if str(tag or "").strip()
    }


def _auto_extract_tag_keys_for_editor(editor, note) -> set[str]:
    if editor is None or note is None:
        return set()
    try:
        if getattr(editor, "_incremento_auto_extract_tag_note", None) is not note:
            return set()
    except Exception:
        return set()
    return _stored_auto_extract_tag_keys_for_editor(editor)


def _set_auto_extract_tag_keys_for_editor(editor, note, tags) -> None:
    if editor is None:
        return
    normalized = sorted(
        {
            str(tag or "").strip().lower()
            for tag in list(tags or [])
            if str(tag or "").strip()
        }
    )
    try:
        setattr(editor, "_incremento_auto_extract_tag_note", note)
        setattr(editor, "_incremento_auto_extract_tag_keys", normalized)
    except Exception:
        pass


def _carry_auto_extract_tag_keys_to_note(editor, note) -> set[str]:
    """Keep ownership of Anki's sticky auto-tags when Add loads a new note."""
    if editor is None or note is None:
        return set()
    try:
        previous_note = getattr(editor, "_incremento_auto_extract_tag_note", None)
    except Exception:
        previous_note = None
    if previous_note is note:
        return _auto_extract_tag_keys_for_editor(editor, note)

    inherited_keys = _stored_auto_extract_tag_keys_for_editor(editor).intersection(
        {tag.lower() for tag in _note_tags(note)}
    )
    _set_auto_extract_tag_keys_for_editor(editor, note, inherited_keys)
    return inherited_keys


def _carry_auto_extract_tag_keys_after_add(added_note) -> None:
    """Bind sticky auto-tags to Anki's next blank note without waiting for JS."""
    for editor in _iter_tracked_tag_button_editors():
        try:
            if getattr(editor, "_incremento_auto_extract_tag_note", None) is not added_note:
                continue
            next_note = getattr(editor, "note", None)
        except Exception:
            continue
        if next_note is None or next_note is added_note:
            continue
        _carry_auto_extract_tag_keys_to_note(editor, next_note)


def _release_auto_extract_tag_keys_for_editor(editor, note, tags) -> None:
    """Treat explicitly toggled tags as user-owned instead of extract-owned."""
    released_keys = {
        str(tag or "").strip().lower()
        for tag in list(tags or [])
        if str(tag or "").strip()
    }
    if not released_keys:
        return
    remaining = _carry_auto_extract_tag_keys_to_note(editor, note) - released_keys
    _set_auto_extract_tag_keys_for_editor(editor, note, remaining)


def _replace_auto_extract_tags(
    editor,
    note,
    *,
    source_tags=None,
    mark_topic: bool = False,
    mark_item: bool = False,
) -> bool:
    if note is None:
        return False

    source_list = _normalize_tag_list(source_tags or [])
    classification_tags = (
        configured_add_card_topic_tags() if mark_topic
        else configured_add_card_item_tags() if mark_item else []
    )
    desired_auto_tags = _normalize_tag_list(list(source_list) + list(classification_tags))
    previous_auto_keys = _auto_extract_tag_keys_for_editor(editor, note)

    existing_tags = _note_tags(note)
    # Tags that predated Incremento's current extract remain user-owned even
    # when they happen to match the new source. Only remove tags that the
    # extract flow can prove it added (or that Anki carried to the next note).
    updated = [
        tag for tag in existing_tags if tag.lower() not in previous_auto_keys
    ]
    updated_keys = {tag.lower() for tag in updated}
    desired_auto_keys: set[str] = set()
    for tag in desired_auto_tags:
        lowered = tag.lower()
        if lowered in updated_keys:
            continue
        updated.append(tag)
        updated_keys.add(lowered)
        desired_auto_keys.add(lowered)

    changed = updated != existing_tags or previous_auto_keys != desired_auto_keys
    if changed:
        _set_note_tags(note, updated)
    _set_auto_extract_tag_keys_for_editor(editor, note, desired_auto_keys)
    return changed


def _set_editor_web_tags(editor, tags: list[str]) -> None:
    try:
        editor.web.eval(
            f"""
            require("anki/ui").loaded.then(() => {{
                setTags({json.dumps(list(tags or []))});
                triggerChanges();
            }});
            """
        )
    except Exception:
        pass


def _editor_tags(editor, note) -> list[str]:
    try:
        tags_widget = getattr(editor, "tags", None)
        if tags_widget is not None and hasattr(tags_widget, "text"):
            raw = str(tags_widget.text() or "")
            if hasattr(mw.col, "tags"):
                return _normalize_tag_list(mw.col.tags.split(raw))
            return _normalize_tag_list(raw)
    except Exception:
        pass
    return _note_tags(note)


def _set_editor_tags(editor, tags: list[str]) -> None:
    note = getattr(editor, "note", None)
    if note is not None:
        _set_note_tags(note, tags)
    _set_editor_web_tags(editor, tags)
    try:
        tags_widget = getattr(editor, "tags", None)
        if tags_widget is None:
            return
        if getattr(tags_widget, "col", None) != mw.col:
            tags_widget.setCol(mw.col)
        tags_widget.setText(" ".join(tags))
        if hasattr(tags_widget, "update"):
            tags_widget.update()
        if hasattr(tags_widget, "repaint"):
            tags_widget.repaint()
    except Exception:
        pass


def _sync_editor_tag_widget(editor) -> None:
    try:
        tags_widget = getattr(editor, "tags", None)
        note = getattr(editor, "note", None)
        if tags_widget is None or note is None:
            if note is not None:
                _set_editor_web_tags(editor, _note_tags(note))
            return
        if getattr(tags_widget, "col", None) != mw.col:
            tags_widget.setCol(mw.col)
        tags_widget.setText(note.string_tags().strip())
        _set_editor_web_tags(editor, _note_tags(note))
        if hasattr(tags_widget, "update"):
            tags_widget.update()
        if hasattr(tags_widget, "repaint"):
            tags_widget.repaint()
    except Exception:
        pass


def _schedule_editor_tag_widget_sync(editor) -> None:
    _sync_editor_tag_widget(editor)
    try:
        QTimer.singleShot(0, lambda editor=editor: _sync_editor_tag_widget(editor))
        QTimer.singleShot(40, lambda editor=editor: _sync_editor_tag_widget(editor))
    except Exception:
        pass


def _schedule_add_card_tag_button_refresh(editor) -> None:
    _refresh_add_card_tag_buttons_for_editor(editor)
    try:
        QTimer.singleShot(0, lambda editor=editor: _refresh_add_card_tag_buttons_for_editor(editor))
        QTimer.singleShot(80, lambda editor=editor: _refresh_add_card_tag_buttons_for_editor(editor))
        QTimer.singleShot(180, lambda editor=editor: _refresh_add_card_tag_buttons_for_editor(editor))
    except Exception:
        pass


def _note_has_any_tags(note, wanted_tags: list[str]) -> bool:
    normalized_wanted = {tag.lower() for tag in _normalize_tag_list(wanted_tags)}
    if not normalized_wanted:
        return False
    note_tag_set = {tag.lower() for tag in _note_tags(note)}
    return bool(note_tag_set.intersection(normalized_wanted))


def _apply_extract_topic_default_to_editor(editor) -> None:
    if not _has_recent_selection():
        return
    mark_topic = _extract_mark_topic_for_transfer()
    mark_item = _extract_mark_item_for_transfer()
    if not mark_topic and not mark_item:
        return
    note = getattr(editor, "note", None)
    if note is None:
        return
    tags = configured_add_card_topic_tags() if mark_topic else configured_add_card_item_tags()
    opposite = configured_add_card_item_tags() if mark_topic else configured_add_card_topic_tags()
    button_id = _TOPIC_TAG_BUTTON_ID if mark_topic else _ITEM_TAG_BUTTON_ID
    if _note_has_any_tags(note, opposite):
        return
    before_keys = {tag.lower() for tag in _note_tags(note)}
    if not copy_source_tags_to_note(note, tags):
        _set_add_card_tag_button_state(editor, button_id, True)
        return
    added_keys = {
        tag.lower() for tag in _note_tags(note) if tag.lower() not in before_keys
    }
    if added_keys:
        owned_keys = _auto_extract_tag_keys_for_editor(editor, note)
        _set_auto_extract_tag_keys_for_editor(editor, note, owned_keys | added_keys)
    _set_editor_tags(editor, _note_tags(note))
    _schedule_editor_tag_widget_sync(editor)
    _set_add_card_tag_button_state(editor, button_id, True)
    _schedule_add_card_tag_button_refresh(editor)


def _push_extract_mark_topic_sync_suspension() -> None:
    global _suspend_extract_mark_topic_sync_depth
    _suspend_extract_mark_topic_sync_depth += 1


def _pop_extract_mark_topic_sync_suspension() -> None:
    global _suspend_extract_mark_topic_sync_depth
    _suspend_extract_mark_topic_sync_depth = max(0, _suspend_extract_mark_topic_sync_depth - 1)


def _extract_mark_topic_sync_suspended() -> bool:
    return _suspend_extract_mark_topic_sync_depth > 0


def _schedule_editor_note_reload(editor) -> None:
    try:
        QTimer.singleShot(0, lambda editor=editor: editor.loadNote())
        QTimer.singleShot(60, lambda editor=editor: editor.loadNote())
    except Exception:
        pass


def _note_has_all_tags(note, wanted_tags: list[str]) -> bool:
    normalized_wanted = {tag.lower() for tag in _normalize_tag_list(wanted_tags)}
    if not normalized_wanted:
        return False
    note_tag_set = {tag.lower() for tag in _note_tags(note)}
    return normalized_wanted.issubset(note_tag_set)


def add_topic_tags_to_note(note) -> bool:
    normalized_tags = configured_add_card_topic_tags()
    if not normalized_tags or note is None:
        return False
    existing_tags = _note_tags(note)
    existing_set = {tag.lower() for tag in existing_tags}
    changed = False
    updated = list(existing_tags)
    for tag in normalized_tags:
        lowered = tag.lower()
        if lowered in existing_set:
            continue
        updated.append(tag)
        existing_set.add(lowered)
        changed = True
    if changed:
        _set_note_tags(note, updated)
    return changed


def copy_source_note_tags_to_note(note, source_note) -> list[str]:
    if note is None or source_note is None or append_missing_tags is None:
        return []
    try:
        updated_tags, added_tags = append_missing_tags(
            getattr(note, "tags", []) or [],
            getattr(source_note, "tags", []) or [],
        )
    except Exception:
        return []
    if not added_tags:
        return []
    _set_note_tags(note, updated_tags)
    return list(added_tags)


def _classification_tag_set() -> set[str]:
    return {
        tag.lower()
        for tag in (
            configured_add_card_topic_tags() + configured_add_card_item_tags()
        )
        if str(tag or "").strip()
    }


def copy_source_tags_to_note(note, source_tags, *, exclude_tags=None) -> list[str]:
    if note is None or append_missing_tags is None:
        return []
    source_list = _normalize_tag_list(source_tags or [])
    excluded = {
        str(tag or "").strip().lower()
        for tag in list(exclude_tags or [])
        if str(tag or "").strip()
    }
    if excluded:
        source_list = [tag for tag in source_list if tag.lower() not in excluded]
    if not source_list:
        return []
    try:
        updated_tags, added_tags = append_missing_tags(
            getattr(note, "tags", []) or [],
            source_list,
        )
    except Exception:
        return []
    if not added_tags:
        return []
    _set_note_tags(note, updated_tags)
    return list(added_tags)


def source_note_tags_for_card(source_card_id: int | None) -> list[str]:
    if source_card_id is None:
        return []
    try:
        source_card = mw.col.get_card(int(source_card_id))
        if source_card is None:
            return []
        source_note = source_card.note()
        return _normalize_tag_list(getattr(source_note, "tags", []) or [])
    except Exception:
        return []


def _source_extract_metadata_for_card(source: str, source_card_id: int | None) -> dict:
    if source_card_id is None:
        return {}
    try:
        source_card_id = int(source_card_id)
    except Exception:
        return {}
    try:
        source_card = mw.col.get_card(source_card_id)
        source_note = source_card.note()
    except Exception:
        return {}

    parent_label = ""
    try:
        fields = list(getattr(source_note, "fields", []) or [])
        if fields:
            parent_label = str(fields[0] or "").strip()[:60]
    except Exception:
        parent_label = ""
    if not parent_label:
        parent_label = f"Card {source_card_id}"

    try:
        from ..backend.note_metadata import build_incremento_metadata, derive_note_source_metadata
    except Exception:
        try:
            from note_metadata import build_incremento_metadata, derive_note_source_metadata  # type: ignore
        except Exception:
            return {}

    try:
        parent_source = derive_note_source_metadata(source_note)
    except Exception:
        parent_source = {}

    source_title = str((parent_source or {}).get("source_title") or parent_label).strip()
    source_link = str((parent_source or {}).get("source_link") or "").strip()
    source_author = str((parent_source or {}).get("source_author") or "").strip()
    return build_incremento_metadata(
        source_type="Extract",
        source_title=source_title,
        source_link=source_link,
        source_author=source_author,
        parent=parent_label,
        parent_card_id=source_card_id,
    )


def copy_source_card_tags_to_note(note, source_card_id: int | None, *, exclude_tags=None) -> list[str]:
    if note is None or source_card_id is None:
        return []
    return copy_source_tags_to_note(
        note,
        source_note_tags_for_card(source_card_id),
        exclude_tags=exclude_tags,
    )


def _toggle_note_tag_set(note, wanted_tags: list[str]) -> bool:
    normalized_wanted = _normalize_tag_list(wanted_tags)
    if not normalized_wanted:
        return False

    wanted_set = {tag.lower() for tag in normalized_wanted}
    existing_tags = _note_tags(note)
    existing_set = {tag.lower() for tag in existing_tags}
    has_all = wanted_set.issubset(existing_set)

    if has_all:
        updated = [tag for tag in existing_tags if tag.lower() not in wanted_set]
        _set_note_tags(note, updated)
        return False

    updated = list(existing_tags)
    for tag in normalized_wanted:
        lowered = tag.lower()
        if lowered not in existing_set:
            updated.append(tag)
            existing_set.add(lowered)
    _set_note_tags(note, updated)
    return True


def _activate_exclusive_note_tag_set(
    note,
    wanted_tags: list[str],
    unwanted_tags: list[str] | None = None,
) -> None:
    normalized_wanted = _normalize_tag_list(wanted_tags)
    normalized_unwanted = _normalize_tag_list(unwanted_tags or [])
    if not normalized_wanted:
        return

    unwanted_set = {tag.lower() for tag in normalized_unwanted}
    updated = [
        tag for tag in _note_tags(note)
        if tag.lower() not in unwanted_set
    ]
    existing_set = {tag.lower() for tag in updated}
    for tag in normalized_wanted:
        lowered = tag.lower()
        if lowered in existing_set:
            continue
        updated.append(tag)
        existing_set.add(lowered)
    _set_note_tags(note, updated)


def _finalize_editor_tag_change(editor) -> None:
    _set_editor_tags(editor, _note_tags(getattr(editor, "note", None)))
    _schedule_editor_tag_widget_sync(editor)
    try:
        if getattr(editor, "tags", None) is not None and hasattr(editor, "on_tag_focus_lost"):
            editor.on_tag_focus_lost()
            _schedule_editor_note_reload(editor)
        elif not getattr(editor, "addMode", False) and hasattr(editor, "_save_current_note"):
            editor._save_current_note()
            _schedule_editor_note_reload(editor)
        else:
            gui_hooks.editor_did_update_tags(getattr(editor, "note", None))
    except Exception:
        pass
    if getattr(editor, "addMode", False):
        try:
            gui_hooks.editor_did_update_tags(getattr(editor, "note", None))
        except Exception:
            pass
    _refresh_add_card_tag_buttons_for_editor(editor)


def _set_editor_tag_selection(
    editor,
    tags: list[str],
    *,
    enabled: bool,
    opposite_tags: list[str] | None = None,
    empty_message: str = "",
) -> bool:
    note = getattr(editor, "note", None)
    if note is None:
        return False
    normalized_tags = _normalize_tag_list(tags)
    if not normalized_tags:
        if empty_message:
            tooltip(empty_message)
        _refresh_add_card_tag_buttons_for_editor(editor)
        return False

    current_tags = _editor_tags(editor, note)
    if current_tags != _note_tags(note):
        _set_note_tags(note, current_tags)

    changed = False
    if enabled:
        before = _note_tags(note)
        _activate_exclusive_note_tag_set(note, normalized_tags, opposite_tags)
        changed = _note_tags(note) != before
    elif _note_has_any_tags(note, normalized_tags):
        _toggle_note_tag_set(note, normalized_tags)
        changed = True

    if not changed:
        _refresh_add_card_tag_buttons_for_editor(editor)
        return False

    _finalize_editor_tag_change(editor)
    return True


def _ensure_add_card_tag_button_styles(editor) -> None:
    try:
        editor.web.eval(
            """
            (function() {
              var styleId = 'incremento-add-card-tag-buttons-style';
              if (document.getElementById(styleId)) {
                return;
              }
              var style = document.createElement('style');
              style.id = styleId;
              style.textContent = `
                button#incremento-add-card-topic-tag,
                button#incremento-add-card-item-tag {
                  min-width: 28px;
                  padding: 0 9px;
                  font-weight: 800;
                  letter-spacing: 0.02em;
                }
                button#incremento-add-card-topic-tag {
                  margin-left: 10px;
                  color: #5cff95;
                  border-color: rgba(92, 255, 149, 0.25);
                }
                button#incremento-add-card-item-tag {
                  margin-left: 6px;
                  color: #5aa8ff;
                  border-color: rgba(90, 168, 255, 0.25);
                }
                button#incremento-add-card-topic-tag[data-incremento-active="1"] {
                  background: rgba(55, 255, 132, 0.18);
                  color: #72ffab;
                  border-color: rgba(92, 255, 149, 0.58);
                  box-shadow: inset 0 0 0 1px rgba(92, 255, 149, 0.18);
                }
                button#incremento-add-card-item-tag[data-incremento-active="1"] {
                  background: rgba(74, 149, 255, 0.18);
                  color: #76b8ff;
                  border-color: rgba(90, 168, 255, 0.58);
                  box-shadow: inset 0 0 0 1px rgba(90, 168, 255, 0.18);
                }
              `;
              document.head.appendChild(style);
            })();
            """
        )
    except Exception:
        pass


def _set_add_card_tag_button_state(editor, button_id: str, active: bool) -> None:
    try:
        label = "T" if button_id == _TOPIC_TAG_BUTTON_ID else "I"
        title = (
            t("add_card_topic_button_tooltip")
            if button_id == _TOPIC_TAG_BUTTON_ID
            else t("add_card_item_button_tooltip")
        )
        editor.web.eval(
            f"""
            (function() {{
              var attempts = 0;
              function apply() {{
                var btn = document.getElementById({json.dumps(button_id)});
                if (!btn) {{
                  var buttons = Array.from(document.querySelectorAll('button'));
                  btn = buttons.find(function(candidate) {{
                    return (
                      (candidate.getAttribute('title') || '').indexOf({json.dumps(title)}) !== -1
                      || (candidate.textContent || '').trim() === {json.dumps(label)}
                    );
                  }});
                }}
                if (!btn) {{
                  attempts += 1;
                  if (attempts < 8) {{
                    setTimeout(apply, 60);
                  }}
                  return;
                }}
                btn.setAttribute('data-incremento-active', {json.dumps("1" if active else "0")});
                btn.setAttribute('aria-pressed', {json.dumps("true" if active else "false")});
                if ({json.dumps(bool(active))}) {{
                  btn.style.background = {json.dumps("rgba(55, 255, 132, 0.18)" if button_id == _TOPIC_TAG_BUTTON_ID else "rgba(74, 149, 255, 0.18)")};
                  btn.style.color = {json.dumps("#72ffab" if button_id == _TOPIC_TAG_BUTTON_ID else "#76b8ff")};
                  btn.style.borderColor = {json.dumps("rgba(92, 255, 149, 0.58)" if button_id == _TOPIC_TAG_BUTTON_ID else "rgba(90, 168, 255, 0.58)")};
                }} else {{
                  btn.style.background = '';
                  btn.style.color = '';
                  btn.style.borderColor = '';
                }}
              }}
              apply();
            }})();
            """
        )
    except Exception:
        pass


def _refresh_add_card_tag_buttons_for_editor(editor) -> None:
    note = getattr(editor, "note", None)
    if note is None:
        return
    _ensure_add_card_tag_button_styles(editor)
    _set_add_card_tag_button_state(
        editor,
        _TOPIC_TAG_BUTTON_ID,
        _note_has_all_tags(note, configured_add_card_topic_tags()),
    )
    _set_add_card_tag_button_state(
        editor,
        _ITEM_TAG_BUTTON_ID,
        _note_has_all_tags(note, configured_add_card_item_tags()),
    )


def _next_scratch_priority_editor_token() -> str:
    global _scratch_priority_token_counter
    _scratch_priority_token_counter += 1
    return str(_scratch_priority_token_counter)


def _scratch_priority_editor_token(editor) -> str:
    token = str(getattr(editor, "_incremento_scratch_priority_token", "") or "").strip()
    if token:
        return token
    token = _next_scratch_priority_editor_token()
    try:
        setattr(editor, "_incremento_scratch_priority_token", token)
    except Exception:
        pass
    return token


def _scratch_priority_attr_name(token: str) -> str:
    return f"_incremento_scratch_priority_{str(token or '').strip()}"


def _set_note_scratch_priority(note, token: str, priority) -> float:
    value = _clamp_priority(priority)
    if note is None:
        return value
    attr_name = _scratch_priority_attr_name(token)
    try:
        setattr(note, attr_name, value)
        setattr(note, "_incremento_scratch_priority_active_token", str(token))
    except Exception:
        pass
    return value


def scratch_priority_for_editor(editor) -> float:
    note = getattr(editor, "note", None)
    token = _scratch_priority_editor_token(editor)
    if note is None:
        return _DEFAULT_SCRATCH_PRIORITY
    attr_name = _scratch_priority_attr_name(token)
    try:
        if hasattr(note, attr_name):
            return _clamp_priority(getattr(note, attr_name))
    except Exception:
        pass
    return _set_note_scratch_priority(note, token, _DEFAULT_SCRATCH_PRIORITY)


def set_scratch_priority_for_editor(editor, priority) -> float:
    note = getattr(editor, "note", None)
    token = _scratch_priority_editor_token(editor)
    return _set_note_scratch_priority(note, token, priority)


def scratch_priority_for_note(note) -> float:
    if note is None:
        return _DEFAULT_SCRATCH_PRIORITY
    token = str(getattr(note, "_incremento_scratch_priority_active_token", "") or "").strip()
    if token:
        attr_name = _scratch_priority_attr_name(token)
        try:
            if hasattr(note, attr_name):
                return _clamp_priority(getattr(note, attr_name))
        except Exception:
            pass
    try:
        for key, value in vars(note).items():
            if str(key).startswith("_incremento_scratch_priority_"):
                return _clamp_priority(value)
    except Exception:
        pass
    return _DEFAULT_SCRATCH_PRIORITY


def set_current_extract_options(priority=None, mark_topic=None, link_to_knowledge_tree=None, *, mark_item=None) -> None:
    global _current_extract_priority, _current_extract_mark_topic, _current_extract_mark_item
    global _current_extract_link_to_knowledge_tree
    if priority is not None:
        _current_extract_priority = _clamp_priority(priority)
    if mark_topic is not None:
        topic_changed = bool(mark_topic) != _extract_mark_topic_for_transfer()
        _current_extract_mark_topic = bool(mark_topic)
        if topic_changed or _current_extract_mark_item is None:
            _current_extract_mark_item = (
                not mark_topic and configured_extract_default_type() == "item"
            )
    if mark_item is not None:
        _current_extract_mark_item = bool(mark_item) and not _extract_mark_topic_for_transfer()
    if link_to_knowledge_tree is not None:
        _current_extract_link_to_knowledge_tree = bool(link_to_knowledge_tree)


def _extract_priority_for_transfer() -> float:
    if _current_extract_priority is not None:
        return _clamp_priority(_current_extract_priority)
    return configured_extract_priority()


def _extract_mark_topic_for_transfer() -> bool:
    if _current_extract_mark_topic is not None:
        return bool(_current_extract_mark_topic)
    return configured_extract_mark_topic()


def _extract_mark_item_for_transfer() -> bool:
    if _current_extract_mark_item is not None:
        return bool(_current_extract_mark_item)
    return configured_extract_default_type(_config()) == "item"


def _extract_link_to_knowledge_tree_for_transfer() -> bool:
    if _current_extract_link_to_knowledge_tree is not None:
        return bool(_current_extract_link_to_knowledge_tree)
    return bool((pending_extract_context() or {}).get("link_to_knowledge_tree"))


def _priority_for_card_id(card_id: int | None) -> float | None:
    if card_id is None:
        return None
    try:
        from ..backend.priority_manager import get_priority
        from ..backend.paths import get_active_profile as _active_profile
    except Exception:
        try:
            from priority_manager import get_priority  # type: ignore
            from paths import get_active_profile as _active_profile  # type: ignore
        except Exception:
            return None
    try:
        return float(get_priority(_ADDON_DIR, _active_profile(), int(card_id)))
    except Exception:
        return None


def _source_card_id_for_transfer(source: str) -> int | None:
    source = str(source or "").strip()
    try:
        if source == "pdf":
            from . import pdf_dock

            return pdf_dock.current_pdf_card_id()
        if source == "epub":
            from . import epub_dock

            return epub_dock.current_epub_card_id()
        if source == "web":
            from . import web_dock

            return web_dock.current_web_card_id()
        if source == "writing":
            from . import writing_dock

            return writing_dock.current_writing_card_id()
        if source == "video":
            try:
                from . import video_dock
            except Exception:
                import video_dock  # type: ignore

            return video_dock.current_video_card_id()
        if source == "reviewer":
            reviewer = getattr(mw, "reviewer", None)
            card = getattr(reviewer, "card", None) if reviewer else None
            return int(card.id) if card is not None else None
    except Exception:
        return None
    return None


def source_relative_extract_priority_for_card(card_id: int | None) -> float:
    return calculate_extract_priority(_priority_for_card_id(card_id))


def source_relative_extract_priority_for_source(source: str) -> float:
    return source_relative_extract_priority_for_card(_source_card_id_for_transfer(source))


def source_card_priority_for_card(card_id: int | None, config: dict | None = None) -> float:
    priority = _priority_for_card_id(card_id)
    if priority is None:
        return configured_extract_priority(config)
    return _clamp_priority(priority)


def set_pending_extract_options(
    *,
    priority=None,
    mark_topic: bool | None = None,
    mark_item: bool | None = None,
    link_to_knowledge_tree: bool | None = None,
    source: str = "",
    source_card_id: int | None = None,
    source_position: float | None = None,
) -> dict:
    global _pending_extract_options, _reviewer_extract_session
    if source != "reviewer":
        _reviewer_extract_session = None
    resolved_source_card_id = source_card_id
    if resolved_source_card_id is None:
        resolved_source_card_id = _source_card_id_for_transfer(source)
    source_tags = source_note_tags_for_card(resolved_source_card_id)
    _pending_extract_options = {
        "priority": _clamp_priority(
            configured_extract_priority() if priority is None else priority
        ),
        "mark_topic": configured_extract_mark_topic() if mark_topic is None else bool(mark_topic),
        "link_to_knowledge_tree": (
            _extract_link_to_knowledge_tree_for_transfer()
            if link_to_knowledge_tree is None
            else bool(link_to_knowledge_tree)
        ),
        "source": str(source or ""),
        "source_card_id": (
            int(resolved_source_card_id) if resolved_source_card_id is not None else None
        ),
        "source_card_id_is_snapshot": True,
        "source_tags": source_tags,
        "seen": time.monotonic(),
    }
    _pending_extract_options["mark_item"] = (
        not _pending_extract_options["mark_topic"] and (
            _extract_mark_item_for_transfer() if mark_item is None else bool(mark_item)
        )
    )
    if source_position is not None:
        try:
            normalized_position = float(source_position)
        except (TypeError, ValueError):
            normalized_position = -1.0
        if normalized_position >= 0:
            _pending_extract_options["source_position"] = normalized_position
    return dict(_pending_extract_options)


def clear_pending_extract_options() -> None:
    global _pending_extract_options
    _pending_extract_options = None


def pending_extract_options() -> dict | None:
    return dict(_pending_extract_options) if _pending_extract_options else None


def _source_card_id_from_extract_options(options: dict | None) -> int | None:
    try:
        raw_source_card_id = (options or {}).get("source_card_id")
        if raw_source_card_id is not None:
            return int(raw_source_card_id)
        if bool((options or {}).get("source_card_id_is_snapshot")):
            return None
    except Exception:
        return None
    try:
        source = str((options or {}).get("source") or "").strip()
    except Exception:
        source = ""
    if not source:
        return None
    return _source_card_id_for_transfer(source)


def prepare_pending_extract_from_source_fill(source: str, *, mark_topic: bool = False,
                                            source_card_id: int | None = None,
                                            source_position: float | None = None) -> dict | None:
    normalized_source = str(source or "").strip()
    if normalized_source not in {"pdf", "epub", "web", "writing", "video"}:
        return None

    explicit_source = source_card_id is not None
    if not explicit_source:
        source_card_id = _source_card_id_for_transfer(normalized_source)
    priority = (source_relative_extract_priority_for_card(source_card_id) if explicit_source
                else source_relative_extract_priority_for_source(normalized_source))
    # A fresh extract from a source card should start from that source-relative
    # priority, not from a prior manual override left in the Add Card dialog.
    set_current_extract_options(priority=priority)
    options = set_pending_extract_options(
        priority=priority,
        mark_topic=mark_topic,
        link_to_knowledge_tree=True,
        source=normalized_source,
        source_card_id=source_card_id,
        **({"source_position": source_position} if source_position is not None else {}),
    )
    if source_card_id is not None:
        set_pending_extract_context(
            metadata=_source_extract_metadata_for_card(normalized_source, source_card_id),
            parent_card_id=source_card_id,
            knowledge_tree_link_enabled=False,
            link_to_knowledge_tree=True,
            knowledge_tree_tooltip=t("add_card_knowledge_tree_lineage_tooltip"),
            preserve_web_extract_records=True,
        )
    else:
        # A missing/standalone source must never inherit provenance from the
        # previously open PDF, EPUB, web page, writing card, or video.
        _clear_pending_extract_context_except_web_records()
    return options


def set_pending_extract_context(
    *,
    metadata: dict | None = None,
    parent_card_id: int | None = None,
    knowledge_tree_link_enabled: bool = False,
    link_to_knowledge_tree: bool = False,
    knowledge_tree_tooltip: str = "",
    preserve_web_extract_records: bool = False,
) -> dict:
    global _pending_extract_context
    previous_context = dict(_pending_extract_context or {})
    previous_parent = previous_context.get("parent_card_id")
    same_parent = False
    try:
        same_parent = (
            previous_parent is not None
            and parent_card_id is not None
            and int(previous_parent) == int(parent_card_id)
        )
    except Exception:
        same_parent = False
    retained_staged_media = (
        _staged_extract_media_names(previous_context) if same_parent else []
    )
    if not same_parent:
        _trash_pending_extract_media(previous_context)
    retained_web_records = (
        pending_web_extract_records() if preserve_web_extract_records else []
    )
    _pending_extract_context = {
        "metadata": dict(metadata or {}),
        "parent_card_id": int(parent_card_id) if parent_card_id is not None else None,
        "knowledge_tree_link_enabled": bool(knowledge_tree_link_enabled),
        "link_to_knowledge_tree": bool(link_to_knowledge_tree),
        "knowledge_tree_tooltip": str(knowledge_tree_tooltip or ""),
        "seen": time.monotonic(),
    }
    if retained_web_records:
        _pending_extract_context["web_extract_records"] = retained_web_records
    if retained_staged_media:
        _pending_extract_context["staged_media_files"] = retained_staged_media
    return dict(_pending_extract_context)


def _staged_extract_media_names(context: dict | None = None) -> list[str]:
    raw_names = list((context or {}).get("staged_media_files") or [])
    names: list[str] = []
    for raw_name in raw_names:
        name = str(raw_name or "").strip()
        if (
            name
            and os.path.basename(name) == name
            and name.startswith(_STAGED_VIDEO_CLIP_PREFIX)
            and name.lower().endswith(".mp4")
            and name not in names
        ):
            names.append(name)
    return names


def _trash_pending_extract_media(context: dict | None = None) -> None:
    names = _staged_extract_media_names(context)
    if not names:
        return
    try:
        mw.col.media.trash_files(names)
    except Exception:
        pass


def register_pending_extract_media(
    media_name: str,
    *,
    source_card_id: int | None = None,
) -> bool:
    """Keep one generated clip with the active draft, or trash it if stale."""
    global _pending_extract_context
    candidate_context = {"staged_media_files": [media_name]}
    names = _staged_extract_media_names(candidate_context)
    if not names:
        return False
    options = pending_extract_options() or {}
    try:
        matches_source = (
            str(options.get("source") or "") == "video"
            and source_card_id is not None
            and int(options.get("source_card_id")) == int(source_card_id)
        )
    except Exception:
        matches_source = False
    if not matches_source:
        _trash_pending_extract_media(candidate_context)
        return False
    context = dict(_pending_extract_context or {})
    staged = _staged_extract_media_names(context)
    for name in names:
        if name not in staged:
            staged.append(name)
    context["staged_media_files"] = staged
    context["seen"] = time.monotonic()
    _pending_extract_context = context
    _schedule_extract_draft_autosave(_dock_editor())
    return True


def clear_pending_extract_context(*, discard_staged_media: bool = True) -> None:
    global _pending_extract_context
    if discard_staged_media:
        _trash_pending_extract_media(_pending_extract_context)
    _pending_extract_context = None


def pending_extract_context() -> dict | None:
    return dict(_pending_extract_context) if _pending_extract_context else None


def pending_web_extract_records() -> list[dict]:
    raw_records = (_pending_extract_context or {}).get("web_extract_records") or []
    return normalize_web_extract_records(
        raw_records,
        limit=MAX_PENDING_WEB_EXTRACT_RECORDS,
    )


def append_pending_web_extract_record(record: object) -> bool:
    """Attach one validated Web selection to the active unsaved Add note."""
    global _pending_extract_context
    normalized = normalize_web_extract_record(record)
    if normalized is None:
        return False
    records = pending_web_extract_records()
    normalized_key = (
        int(normalized["webCardId"]),
        str(normalized["url"]),
        str(normalized["anchor"]["id"]),
    )
    existing_keys = {
        (int(item["webCardId"]), str(item["url"]), str(item["anchor"]["id"]))
        for item in records
    }
    if normalized_key not in existing_keys:
        records.append(normalized)
        if len(records) > MAX_PENDING_WEB_EXTRACT_RECORDS:
            records = records[-MAX_PENDING_WEB_EXTRACT_RECORDS:]
    records = normalize_web_extract_records(
        records,
        limit=MAX_PENDING_WEB_EXTRACT_RECORDS,
    )
    context = dict(_pending_extract_context or {})
    context["web_extract_records"] = records
    context["seen"] = time.monotonic()
    _pending_extract_context = context
    _schedule_extract_draft_autosave(_dock_editor())
    return any(
        int(item["webCardId"]) == int(normalized["webCardId"])
        and item["url"] == normalized["url"]
        and item["anchor"]["id"] == normalized["anchor"]["id"]
        for item in records
    )


def remove_pending_web_extract_record(record: object) -> bool:
    """Remove one staged Web marker after a confirmed field-fill failure."""
    global _pending_extract_context
    normalized = normalize_web_extract_record(record)
    if normalized is None:
        return False
    key = (
        int(normalized["webCardId"]),
        str(normalized["url"]),
        str(normalized["anchor"]["id"]),
    )
    records = pending_web_extract_records()
    retained = [
        item
        for item in records
        if (
            int(item["webCardId"]),
            str(item["url"]),
            str(item["anchor"]["id"]),
        )
        != key
    ]
    if len(retained) == len(records):
        return False
    context = dict(_pending_extract_context or {})
    if retained:
        context["web_extract_records"] = retained
    else:
        context.pop("web_extract_records", None)
    context["seen"] = time.monotonic()
    _pending_extract_context = context or None
    _schedule_extract_draft_autosave(_dock_editor())
    return True


def _clear_pending_extract_context_except_web_records() -> None:
    global _pending_extract_context
    _trash_pending_extract_media(_pending_extract_context)
    retained = pending_web_extract_records()
    _pending_extract_context = (
        {"web_extract_records": retained, "seen": time.monotonic()}
        if retained
        else None
    )


def sync_pending_extract_options_from_current() -> dict | None:
    global _pending_extract_options
    if _reviewer_extract_session is not None:
        refresh_reviewer_extract_source(refresh_controls=False)
        return pending_extract_options()
    options = pending_extract_options()
    if options and options.get("source") in {"pdf", "epub"}:
        # A tag edit belongs to the draft's captured document, even when
        # the text selection has moved or came from a reference pane.
        options["mark_topic"] = _extract_mark_topic_for_transfer()
        options["mark_item"] = _extract_mark_item_for_transfer()
        _pending_extract_options = options
        return pending_extract_options()
    source = str(_last_selection_source or "").strip()
    if not source:
        return None
    return set_pending_extract_options(
        priority=_extract_priority_for_transfer(),
        mark_topic=_extract_mark_topic_for_transfer(),
        link_to_knowledge_tree=_extract_link_to_knowledge_tree_for_transfer(),
        source=source,
    )


def recent_fill_source(ttl_sec: float = 30.0) -> str:
    try:
        if time.monotonic() - float(_last_fill_seen) <= float(ttl_sec):
            return str(_last_fill_source or "")
    except Exception:
        pass
    return ""


def _card_ids_for_note(note) -> list[int]:
    note_id = getattr(note, "id", None)
    try:
        cards = note.cards()
        ids = [int(card.id) for card in cards if getattr(card, "id", None) is not None]
        if ids:
            return ids
    except Exception:
        pass
    if note_id is None:
        return []
    try:
        return [int(cid) for cid in mw.col.find_cards(f"nid:{int(note_id)}")]
    except Exception:
        return []


def _save_note_tag_changes(note) -> None:
    try:
        mw.col.update_note(note)
        return
    except Exception:
        pass
    try:
        note.flush()
    except Exception:
        pass


def apply_priority_to_note_cards(note, priority: float) -> int:
    try:
        from ..backend.priority_manager import set_priority
        from ..backend.paths import get_active_profile as _active_profile
    except Exception:
        try:
            from priority_manager import set_priority  # type: ignore
            from paths import get_active_profile as _active_profile  # type: ignore
        except Exception:
            return 0

    changed = 0
    for card_id in _card_ids_for_note(note):
        try:
            set_priority(_ADDON_DIR, _active_profile(), int(card_id), _clamp_priority(priority))
            changed += 1
        except Exception:
            pass
    return changed


def apply_extract_options_to_note(note, options: dict | None) -> dict | None:
    if note is None or not options:
        return None
    applied = dict(options)
    tags_changed = False
    copied_tags: list[str] = []
    classification_excludes = _classification_tag_set()
    if configured_extract_copy_source_tags():
        copied_tags = copy_source_tags_to_note(
            note,
            applied.get("source_tags") or [],
            exclude_tags=classification_excludes,
        )
        if not copied_tags:
            copied_tags = copy_source_card_tags_to_note(
                note,
                applied.get("source_card_id"),
                exclude_tags=classification_excludes,
            )
        tags_changed = bool(copied_tags)
    added_tags = copy_source_tags_to_note(note, applied.get("tags") or [])
    tags_changed = tags_changed or bool(added_tags)
    tags_before_classification = _note_tags(note)
    if bool(applied.get("mark_topic")):
        _activate_exclusive_note_tag_set(
            note,
            configured_add_card_topic_tags(),
            configured_add_card_item_tags(),
        )
    elif bool(applied.get("mark_item")):
        _activate_exclusive_note_tag_set(
            note,
            configured_add_card_item_tags(),
            configured_add_card_topic_tags(),
        )
    tags_changed = tags_changed or _note_tags(note) != tags_before_classification
    if tags_changed:
        _save_note_tag_changes(note)
    changed = apply_priority_to_note_cards(note, float(applied.get("priority", 50.0)))
    applied["copied_source_tags"] = copied_tags
    applied["added_tags"] = added_tags
    applied["priority_cards_changed"] = changed
    return applied


def consume_pending_extract_options_for_note(note) -> dict | None:
    options = pending_extract_options()
    if not options:
        return None
    clear_pending_extract_options()
    return apply_extract_options_to_note(note, options)


def apply_extract_context_to_note(
    note,
    options: dict | None = None,
    context: dict | None = None,
) -> dict | None:
    if note is None:
        return None
    applied_context = dict(context or {})
    if not applied_context and _source_card_id_from_extract_options(options) is None:
        return None

    metadata = dict(applied_context.get("metadata") or {})
    metadata_saved = False
    if metadata:
        try:
            from ..backend.note_metadata import (
                apply_incremento_metadata,
                ensure_incremento_metadata_fields,
            )
        except Exception:
            try:
                from note_metadata import apply_incremento_metadata, ensure_incremento_metadata_fields  # type: ignore
            except Exception:
                apply_incremento_metadata = None  # type: ignore
                ensure_incremento_metadata_fields = None  # type: ignore
        if apply_incremento_metadata is not None and ensure_incremento_metadata_fields is not None:
            try:
                metadata_fields_changed = _ensure_incremento_metadata_fields_saved(
                    mw.col.models,
                    note.note_type() or {},
                )
                if metadata_fields_changed:
                    try:
                        note.load()
                    except Exception:
                        pass
                apply_incremento_metadata(note, metadata)
                _save_note_tag_changes(note)
                metadata_saved = True
            except Exception as exc:
                applied_context["metadata_error"] = str(exc)

    link_error = ""
    source_card_id = applied_context.get("parent_card_id")
    if source_card_id is None:
        source_card_id = _source_card_id_from_extract_options(options)
    if source_card_id is not None:
        try:
            from ..backend.knowledge_tree import (
                NODE_KIND_ITEM,
                NODE_KIND_TOPIC,
                ensure_extract_lineage_cards_in_tree,
            )
            from ..backend.paths import get_active_profile as _active_profile
        except Exception:
            try:
                from knowledge_tree import (  # type: ignore
                    NODE_KIND_ITEM,
                    NODE_KIND_TOPIC,
                    ensure_extract_lineage_cards_in_tree,
                )
                from paths import get_active_profile as _active_profile  # type: ignore
            except Exception:
                ensure_extract_lineage_cards_in_tree = None  # type: ignore
                _active_profile = None  # type: ignore
                NODE_KIND_ITEM = "item"  # type: ignore
                NODE_KIND_TOPIC = "topic"  # type: ignore
        if ensure_extract_lineage_cards_in_tree is not None and _active_profile is not None:
            try:
                created_card_ids = _card_ids_for_note(note)
                if created_card_ids:
                    is_topic = _note_has_all_tags(note, configured_add_card_topic_tags())
                    result = ensure_extract_lineage_cards_in_tree(
                        _ADDON_DIR,
                        _active_profile(),
                        col=getattr(mw, "col", None),
                        source_card_id=int(source_card_id),
                        created_card_ids=created_card_ids,
                        created_node_kind=(
                            NODE_KIND_TOPIC if is_topic else NODE_KIND_ITEM
                        ),
                    )
                    errors = list((result or {}).get("errors") or [])
                    if errors:
                        link_error = str(errors[0].get("error") or "")
            except Exception as exc:
                link_error = str(exc)

    applied_context["metadata_saved"] = metadata_saved
    applied_context["knowledge_tree_link_error"] = link_error
    return applied_context


def consume_pending_extract_context_for_note(note, options: dict | None = None) -> dict | None:
    context = pending_extract_context()
    if not context:
        if _source_card_id_from_extract_options(options) is None:
            return None
        context = {}
    else:
        clear_pending_extract_context(discard_staged_media=False)
    _snapshot_web_extract_records_on_note(note, context)
    return apply_extract_context_to_note(note, options=options, context=context)


def snapshot_add_card_target_state(*, editor=None, min_visible_fields: int = 1) -> dict:
    editor = editor if _is_live_add_mode_editor(editor) else _dock_editor()
    if editor is None or getattr(editor, "note", None) is None:
        raise RuntimeError(t("add_card_dock_unavailable"))
    if editor is _dock_editor():
        refresh_reviewer_extract_source()

    note = editor.note
    note_type = note.note_type() or {}
    note_type_name = str(note_type.get("name") or "").strip()
    field_names = [
        str((field or {}).get("name") or "").strip()
        for field in list(note_type.get("flds") or [])
        if str((field or {}).get("name") or "").strip()
    ]
    try:
        from ..backend.note_metadata import visible_field_names
    except Exception:
        try:
            from note_metadata import visible_field_names  # type: ignore
        except Exception:
            def visible_field_names(names):  # type: ignore
                return list(names)
    visible_fields = visible_field_names(field_names)
    min_fields = max(1, int(min_visible_fields or 1))
    if len(visible_fields) < min_fields:
        if min_fields == 2:
            field_message = t("add_card_two_visible_fields")
        elif min_fields == 1:
            field_message = t("add_card_one_visible_field")
        else:
            field_message = t("add_card_visible_fields", count=min_fields)
        raise RuntimeError(
            t(
                "add_card_note_type_needs_fields",
                name=note_type_name or t("add_card_unknown"),
                fields=field_message,
            )
        )

    deck_name = ""
    deck_id = None
    dlg = getattr(editor, "parentWindow", None)
    if dlg is None:
        dock = get_add_card_dock()
        dlg = getattr(dock, "_addcards_dialog", None) if dock is not None else None
    try:
        deck_id = getattr(getattr(dlg, "deck_chooser", None), "selected_deck_id", None)
    except Exception:
        deck_id = None
    if deck_id is not None:
        try:
            deck = mw.col.decks.get(int(deck_id))
            deck_name = str((deck or {}).get("name") or "").strip()
        except Exception:
            deck_name = ""

    owns_dock_extract = editor is _dock_editor()
    options = (pending_extract_options() or {}) if owns_dock_extract else {}
    context = (pending_extract_context() or {}) if options else {}
    if not options and owns_dock_extract and _reviewer_extract_session is None and _has_recent_selection():
        source = str(_last_selection_source or "").strip()
        source_card_id = _source_card_id_for_transfer(source)
        options = {
            "priority": _extract_priority_for_transfer(),
            "mark_topic": False,
            "link_to_knowledge_tree": _extract_link_to_knowledge_tree_for_transfer(),
            "source": source,
            "source_card_id": source_card_id,
            "source_card_id_is_snapshot": True,
            "source_tags": source_note_tags_for_card(source_card_id),
        }
        if source_card_id is not None:
            context = {
                "metadata": _source_extract_metadata_for_card(source, source_card_id),
                "parent_card_id": source_card_id,
                "knowledge_tree_link_enabled": False,
                "link_to_knowledge_tree": True,
                "knowledge_tree_tooltip": t("add_card_knowledge_tree_lineage_tooltip"),
            }
    if not options:
        options = {
            "priority": scratch_priority_for_editor(editor),
            "mark_topic": _note_has_all_tags(note, configured_add_card_topic_tags()),
            "mark_item": _note_has_all_tags(note, configured_add_card_item_tags()),
        }

    batch_options = dict(options)
    mark_topic = bool(batch_options.get("mark_topic"))
    mark_item = bool(batch_options.get("mark_item")) and not mark_topic
    batch_options["mark_topic"] = mark_topic
    batch_options["mark_item"] = mark_item
    classification_tags = _classification_tag_set()
    default_tags = [
        tag for tag in _note_tags(note)
        if tag.lower() not in classification_tags
    ]
    return {
        "note_type_model": dict(note_type),
        "note_type_name": note_type_name,
        "deck_id": int(deck_id) if deck_id is not None else None,
        "deck_name": deck_name,
        "visible_fields": list(visible_fields),
        "extract_options": batch_options,
        "extract_context": dict(context),
        "default_classification": "topic" if mark_topic else "item" if mark_item else "other",
        "default_tags": default_tags,
    }


def snapshot_extract_batch_state(*, editor=None) -> dict:
    state = snapshot_add_card_target_state(editor=editor, min_visible_fields=2)
    visible_fields = list(state.get("visible_fields") or [])
    state["question_field"] = visible_fields[0]
    state["answer_field"] = visible_fields[1]
    return state


def batch_extract_options_for_row(row: dict, base_options: dict | None = None) -> dict:
    options = dict(base_options or {})
    source = dict(row or {})
    if "priority" in source:
        options["priority"] = _clamp_priority(source.get("priority"))
    classification = str(source.get("classification") or "").strip().lower()
    if classification in {"topic", "item", "other"}:
        options["mark_topic"] = classification == "topic"
        options["mark_item"] = classification == "item"
    if "tags" in source:
        options["tags"] = _normalize_tag_list(source.get("tags") or [])
    return options


def create_extract_batch_notes(
    *,
    note_type_name: str,
    deck_name: str,
    question_field: str,
    answer_field: str,
    rows: list[dict],
    extract_options: dict | None = None,
    extract_context: dict | None = None,
) -> dict[str, object]:
    if question_field == answer_field:
        raise ValueError(t("add_card_question_answer_fields_different"))
    if mw is None or getattr(mw, "col", None) is None:
        raise RuntimeError(t("add_card_collection_unavailable"))

    model = mw.col.models.by_name(str(note_type_name or "").strip())
    if model is None:
        raise RuntimeError(t("add_card_note_type_not_found", name=note_type_name))
    _ensure_incremento_metadata_fields_saved(mw.col.models, model)

    deck = mw.col.decks.by_name(str(deck_name or "").strip()) if str(deck_name or "").strip() else None
    if deck is None:
        deck_id = mw.col.decks.add_normal_deck_with_name(str(deck_name or "Topics")).id
    else:
        deck_id = deck["id"]

    created_count = 0
    skipped_count = 0
    failed_count = 0
    errors: list[str] = []
    base_options = dict(extract_options or {})
    base_context = dict(extract_context or {})

    for index, row in enumerate(list(rows or []), start=1):
        question = str((row or {}).get("question") or "").strip()
        answer = str((row or {}).get("answer") or "").strip()
        if not question or not answer:
            skipped_count += 1
            continue
        try:
            note = mw.col.new_note(model)
            note[question_field] = question
            note[answer_field] = answer
            note.note_type()["did"] = deck_id
            added = mw.col.add_note(note, deck_id)
            if not added:
                raise RuntimeError(t("add_card_note_rejected"))
            row_options = batch_extract_options_for_row(row, base_options)
            applied_options = apply_extract_options_to_note(note, row_options) or row_options
            saved_context = apply_extract_context_to_note(
                note,
                options=applied_options,
                context=dict(base_context),
            )
            link_error = (saved_context or {}).get("knowledge_tree_link_error")
            if link_error:
                errors.append(f"Row {index}: {t('knowledge_tree_link_failed', error=link_error)}")
            if str((applied_options or {}).get("source") or "").strip():
                mark_reviewer_extract_note_added(applied_options)
            _notify_epub_extract_note_added(note, applied_options)
            _notify_video_extract_note_added(note, applied_options)
            created_count += 1
        except Exception as exc:
            failed_count += 1
            errors.append(f"Row {index}: {exc}")

    return {
        "created": created_count,
        "skipped": skipped_count,
        "failed": failed_count,
        "errors": errors,
    }


def mark_reviewer_extract_note_added(options: dict | None) -> None:
    global _suppress_next_reviewer_queue_refresh
    parent_card_id = _source_card_id_from_extract_options(options)
    if parent_card_id is None:
        return
    _suppress_next_reviewer_queue_refresh = {
        "parent_card_id": parent_card_id,
        "seen": time.monotonic(),
    }


def consume_reviewer_extract_queue_refresh_suppression(
    current_card_id: int | None = None,
    *,
    ttl_sec: float = 5.0,
) -> bool:
    global _suppress_next_reviewer_queue_refresh
    state = _suppress_next_reviewer_queue_refresh
    if not state:
        return False
    _suppress_next_reviewer_queue_refresh = None
    try:
        if time.monotonic() - float(state.get("seen") or 0.0) > float(ttl_sec):
            return False
    except Exception:
        return False
    parent_card_id = state.get("parent_card_id")
    if parent_card_id is None or current_card_id is None:
        return True
    try:
        return int(parent_card_id) == int(current_card_id)
    except Exception:
        return False


def _notify_video_extract_note_added(note, options: dict | None) -> None:
    if str((options or {}).get("source") or "").strip() != "video":
        return
    try:
        source_card_id = int(str((options or {}).get("source_card_id")))
    except Exception:
        return
    created_card_ids = _card_ids_for_note(note)
    try:
        from . import video_dock
    except Exception:
        try:
            import video_dock  # type: ignore
        except Exception:
            return
    try:
        source_position = (options or {}).get("source_position")
        if source_position is None:
            video_dock.on_video_extract_note_added(source_card_id, created_card_ids)
        else:
            video_dock.on_video_extract_note_added(
                source_card_id,
                created_card_ids,
                source_position=source_position,
            )
    except Exception:
        pass


def _save_epub_extract_source(profile, card_id, section, note_id, excerpt):
    try:
        from ..backend.db import add_epub_card_source
    except ImportError:
        from db import add_epub_card_source
    add_epub_card_source(_ADDON_DIR, profile, card_id, section, note_id, excerpt)


def _notify_epub_extract_note_added(note, options):
    import re
    if not options or options.get('source') != 'epub' or options.get('source_position') is None:
        return
    try:
        cid, section = int(options['source_card_id']), int(options['source_position'])
        if cid <= 0 or not 0 <= section <= 1_000_000:
            return
        # Suppress the legacy main-reader hook even when this write fails: its
        # currently displayed book is not the captured source of this note.
        note._incremento_epub_source_recorded = True
        excerpt = ' / '.join(re.sub(r'<[^>]+>', '', str(f)).strip()[:120]
                             for f in (note.fields or [])[:2])[:200]
        _save_epub_extract_source(_active_profile(), cid, section, note.id, excerpt)
    except Exception:
        # The Anki note is already saved. Supplemental source storage must not
        # interrupt its remaining add hooks or fall back to the unrelated book.
        return


def on_add_cards_did_add_note(note) -> None:
    owns_dock_draft = note_owns_add_card_draft(note)
    snapshot = getattr(note, _REVIEWER_EXTRACT_SNAPSHOT_ATTR, None) if owns_dock_draft else None
    if snapshot is not None:
        saved_options, saved_context = snapshot
        # A newer reviewer question may already have prepared the next draft.
        # Finalize this note against the source captured when Add was pressed.
        if _pending_extract_options is saved_options:
            clear_pending_extract_options()
        if _pending_extract_context is saved_context:
            clear_pending_extract_context(discard_staged_media=False)
        options = apply_extract_options_to_note(note, saved_options)
        apply_extract_context_to_note(note, options=options, context=saved_context)
    else:
        options = consume_pending_extract_options_for_note(note) if owns_dock_draft else None
    if not options:
        apply_priority_to_note_cards(note, scratch_priority_for_note(note))
    if owns_dock_draft:
        _notify_epub_extract_note_added(note, options)
        _notify_video_extract_note_added(note, options)
        mark_reviewer_extract_note_added(options)
        if snapshot is None:
            consume_pending_extract_context_for_note(note, options)
    _carry_auto_extract_tag_keys_after_add(note)
    if owns_dock_draft:
        _clear_saved_extract_draft()


def _capture_extract_draft(editor=None) -> dict | None:
    dock_editor = _dock_editor()
    if dock_editor is None or (editor is not None and editor is not dock_editor):
        return None
    editor = dock_editor
    note = getattr(editor, "note", None)
    if note is None or not getattr(editor, "addMode", False):
        return None
    try:
        if int(getattr(note, "id", 0) or 0) != 0:
            return None
    except Exception:
        return None
    if not has_extract_content(note):
        return None
    refresh_reviewer_extract_source(refresh_controls=False)
    fields = [str(value or "") for value in list(getattr(note, "fields", []) or [])]
    try:
        setattr(note, _DRAFT_OWNER_ATTR, True)
    except Exception:
        pass

    try:
        note_type_name = str((note.note_type() or {}).get("name") or "").strip()
    except Exception:
        note_type_name = ""
    deck_name = ""
    dock = get_add_card_dock()
    dialog = getattr(dock, "_addcards_dialog", None) if dock is not None else None
    try:
        deck_id = getattr(getattr(dialog, "deck_chooser", None), "selected_deck_id")
        deck_name = str((mw.col.decks.get(int(deck_id)) or {}).get("name") or "").strip()
    except Exception:
        deck_name = ""
    options = pending_extract_options() or {}
    source = str(
        options.get("source") or _last_fill_source or _last_selection_source or ""
    ).strip()
    return {
        "source": source,
        "note_type": note_type_name,
        "deck": deck_name,
        "fields": fields,
        "tags": _note_tags(note),
        "extract_options": options,
        "extract_context": pending_extract_context() or {},
    }


def _save_extract_draft_now(editor=None) -> bool:
    if _restoring_extract_draft:
        return False
    draft = _capture_extract_draft(editor)
    if draft is None:
        return False
    try:
        save_extraction_draft(_ADDON_DIR, _active_profile(), draft)
        return True
    except Exception:
        # Autosave must never interrupt typing or extraction.
        return False


def _schedule_extract_draft_autosave(editor=None, *, delay_ms: int = 700) -> None:
    global _draft_autosave_generation
    owner = _dock_editor()
    if owner is None or (editor is not None and editor is not owner):
        return
    profile = _active_profile()
    _draft_autosave_generation += 1
    generation = _draft_autosave_generation

    def _save_if_latest() -> None:
        if generation != _draft_autosave_generation or profile != _active_profile():
            return
        _save_extract_draft_now(owner)

    QTimer.singleShot(max(0, int(delay_ms)), _save_if_latest)


def schedule_extract_draft_autosave(editor=None) -> None:
    """Public bridge used when composer controls change outside Python hooks."""
    _schedule_extract_draft_autosave(editor)


def _clear_saved_extract_draft() -> None:
    try:
        clear_extraction_draft(_ADDON_DIR, _active_profile())
    except Exception:
        pass


def _load_saved_extract_draft() -> dict | None:
    try:
        return load_extraction_draft(_ADDON_DIR, _active_profile())
    except Exception:
        return None


def _restore_extract_draft(editor, draft: dict, *, dialog=None) -> bool:
    global _pending_extract_options, _pending_extract_context
    global _reviewer_extract_session
    global _current_extract_priority, _current_extract_mark_topic
    global _current_extract_mark_item
    global _current_extract_link_to_knowledge_tree, _restoring_extract_draft

    if editor is None or not isinstance(draft, dict):
        return False
    _restoring_extract_draft = True
    try:
        _set_editor_note_type_and_deck(
            editor,
            str(draft.get("note_type") or ""),
            str(draft.get("deck") or ""),
        )
        live_editor = getattr(dialog, "editor", None) or _dock_editor() or editor
        note = getattr(live_editor, "note", None)
        if note is None:
            return False
        _mark_add_card_draft_owner(note)
        fields = list(draft.get("fields") or [])
        for index in range(min(len(fields), len(list(getattr(note, "fields", []) or [])))):
            note.fields[index] = str(fields[index] or "")
        _set_note_tags(note, list(draft.get("tags") or []))

        options = dict(draft.get("extract_options") or {})
        context = dict(draft.get("extract_context") or {})
        _pending_extract_options = options or None
        _pending_extract_context = context or None
        _reviewer_extract_session = None
        if options.get("source") == "reviewer":
            _start_reviewer_extract_session(options.get("source_card_id"))
        if options.get("priority") is not None:
            _current_extract_priority = _clamp_priority(options.get("priority"))
        if "mark_topic" in options:
            _current_extract_mark_topic = bool(options.get("mark_topic"))
        _current_extract_mark_item = bool(options.get("mark_item"))
        if "link_to_knowledge_tree" in options:
            _current_extract_link_to_knowledge_tree = bool(
                options.get("link_to_knowledge_tree")
            )

        try:
            live_editor.loadNote()
        except Exception:
            pass
        _set_editor_tags(live_editor, _note_tags(note))
        _schedule_editor_tag_widget_sync(live_editor)
        _schedule_add_card_tag_button_refresh(live_editor)
        _inject_transfer_buttons(live_editor)
        _notify_web_extract_highlights_changed()
        return True
    finally:
        _restoring_extract_draft = False


def _create_extract_draft_banner(dock, dialog, draft: dict):
    banner = QWidget(dock)
    banner.setObjectName("incremento_extract_draft_banner")
    banner.setStyleSheet(
        "QWidget#incremento_extract_draft_banner {"
        "background: rgba(245, 158, 11, 0.14);"
        "border: 1px solid rgba(245, 158, 11, 0.42);"
        "border-radius: 8px; padding: 5px; }"
    )
    row = QHBoxLayout(banner)
    row.setContentsMargins(8, 5, 8, 5)
    source = str(draft.get("source") or "extract").strip().upper()
    label = QLabel(t("add_card_draft_found", source=source), banner)
    label.setWordWrap(True)
    label.setAccessibleName(t("add_card_draft_accessible"))
    row.addWidget(label, 1)
    restore_button = QPushButton(t("add_card_draft_restore"), banner)
    restore_button.setAccessibleName(t("add_card_draft_restore_accessible"))
    discard_button = QPushButton(t("add_card_draft_discard"), banner)
    discard_button.setAccessibleName(t("add_card_draft_discard_accessible"))
    row.addWidget(restore_button)
    row.addWidget(discard_button)

    def _restore() -> None:
        if _restore_extract_draft(dialog.editor, draft, dialog=dialog):
            banner.hide()
            tooltip(t("add_card_draft_restored"))

    def _discard() -> None:
        _clear_discarded_extract_draft()
        banner.hide()
        tooltip(t("add_card_draft_discarded"))

    restore_button.clicked.connect(_restore)
    discard_button.clicked.connect(_discard)
    return banner


def _clear_discarded_extract_draft() -> None:
    """Drop all transient state owned by an abandoned Add Card draft."""
    global _current_extract_priority, _current_extract_mark_topic
    global _current_extract_mark_item
    global _current_extract_link_to_knowledge_tree
    global _last_selection_source, _last_selection_text, _last_selection_seen
    global _last_fill_source, _last_fill_seen
    global _reviewer_extract_session

    _reviewer_extract_session = None
    _clear_saved_extract_draft()
    clear_pending_extract_options()
    clear_pending_extract_context()
    _current_extract_priority = None
    _current_extract_mark_topic = None
    _current_extract_mark_item = None
    _current_extract_link_to_knowledge_tree = None
    _last_selection_source = ""
    _last_selection_text = ""
    _last_selection_seen = 0.0
    _last_fill_source = ""
    _last_fill_seen = 0.0
    try:
        from . import web_dock

        web_dock.discard_pending_web_extract_records()
    except Exception:
        pass
    _notify_web_extract_highlights_changed()


def _notify_web_extract_highlights_changed() -> None:
    try:
        from . import web_dock

        web_dock.refresh_web_extraction_highlights()
    except Exception:
        pass


def _forget_tracked_editor(editor) -> None:
    if editor is None:
        return
    retained: list[weakref.ReferenceType] = []
    for ref in _tracked_tag_button_editors:
        try:
            candidate = ref()
        except Exception:
            candidate = None
        if candidate is not None and candidate is not editor:
            retained.append(ref)
    _tracked_tag_button_editors[:] = retained


def _retire_embedded_add_dialog(dlg) -> None:
    """Remove the dock shell after Anki closes its embedded AddCards child."""
    global _add_card_dock, _last_add_mode_editor

    current_dock = _add_card_dock
    if (
        current_dock is None
        or getattr(current_dock, "_addcards_dialog", None) is not dlg
    ):
        return

    editor = getattr(dlg, "editor", None)
    _add_card_dock = None
    if _last_add_mode_editor is editor:
        _last_add_mode_editor = None
    _forget_tracked_editor(editor)
    _clear_discarded_extract_draft()

    # Anki has already scheduled the embedded AddCards instance for deletion.
    # Retire its QDockWidget parent as well so a blank dock cannot remain.
    try:
        current_dock.hide()
    except (AttributeError, RuntimeError):
        pass
    try:
        mw.removeDockWidget(current_dock)
    except (AttributeError, RuntimeError):
        pass
    try:
        current_dock.deleteLater()
    except (AttributeError, RuntimeError):
        pass


def _install_embedded_add_dialog_hooks(dlg) -> None:
    if dlg is None or getattr(dlg, "_incremento_embedded_add_hooks_installed", False):
        return

    original_add_current_note = getattr(dlg, "_add_current_note", None)
    original_close = getattr(dlg, "_close", None)

    if callable(original_add_current_note):
        def _wrapped_add_current_note():
            note = getattr(getattr(dlg, "editor", None), "note", None)
            if note is None:
                return original_add_current_note()
            if getattr(note, "id", None) != 0:
                return

            note_can_be_added = getattr(dlg, "_note_can_be_added", None)
            if not callable(note_can_be_added):
                return original_add_current_note()
            if not note_can_be_added(note):
                return

            deck_chooser = getattr(dlg, "deck_chooser", None)
            target_deck_id = getattr(deck_chooser, "selected_deck_id", None)
            if target_deck_id is None:
                return original_add_current_note()

            try:
                from aqt.operations.note import add_note
                from aqt.sound import av_player
                from aqt.utils import tr
            except Exception:
                return original_add_current_note()

            try:
                setattr(note, _DRAFT_OWNER_ATTR, True)
            except Exception:
                pass

            # A retry must resolve the current source again after a failed add.
            if hasattr(note, _REVIEWER_EXTRACT_SNAPSHOT_ATTR):
                delattr(note, _REVIEWER_EXTRACT_SNAPSHOT_ATTR)
            refresh_reviewer_extract_source(refresh_controls=False)
            if _reviewer_extract_session is not None:
                setattr(note, _REVIEWER_EXTRACT_SNAPSHOT_ATTR, (
                    _pending_extract_options, _pending_extract_context,
                ))
            collection = getattr(mw, "col", None)
            profile = _active_profile()
            owning_dock = get_add_card_dock()

            def on_success(changes) -> None:
                if getattr(mw, "col", None) is not collection or _active_profile() != profile:
                    return
                if owning_dock is not None and get_add_card_dock() is not owning_dock:
                    return
                dlg._last_added_note = note
                dlg.addHistory(note)
                tooltip(tr.importing_cards_added(count=changes.count), period=500)
                av_player.stop_and_clear_queue()
                try:
                    gui_hooks.add_cards_did_add_note(note)
                finally:
                    # Extraction may add provenance fields to the note type.
                    # Initialize the next editor from the finalized schema.
                    dlg._load_new_note(sticky_fields_from=note)
                    _carry_auto_extract_tag_keys_after_add(note)
                refresh_reviewer_extract_source(getattr(getattr(mw, "reviewer", None), "card", None))

            mark_reviewer_extract_note_added(pending_extract_options())
            add_note(parent=dlg, note=note, target_deck_id=target_deck_id).success(
                on_success
            ).run_in_background()

        dlg._add_current_note = _wrapped_add_current_note

    if callable(original_close):
        def _wrapped_close():
            try:
                return original_close()
            finally:
                _retire_embedded_add_dialog(dlg)

        dlg._close = _wrapped_close

    dlg._incremento_embedded_add_hooks_installed = True


def _set_editor_note_type_and_deck(editor, note_type_name: str, deck_name: str) -> None:
    dock = get_add_card_dock()
    dlg = getattr(dock, "_addcards_dialog", None) if dock is not None else None
    if dlg is None or editor is None:
        return

    configured_note_type = str(note_type_name or "").strip()
    if configured_note_type:
        try:
            model = mw.col.models.by_name(configured_note_type)
        except Exception:
            model = None
        if model is not None:
            _ensure_incremento_metadata_fields_saved(mw.col.models, model)
            try:
                dlg.set_note_type(model["id"])
            except Exception:
                pass

    configured_deck = str(deck_name or "").strip()
    if configured_deck:
        try:
            deck = mw.col.decks.by_name(configured_deck)
        except Exception:
            deck = None
        if deck is not None:
            try:
                dlg.set_deck(deck["id"])
            except Exception:
                pass


def _apply_reviewer_extract_source_to_note(
    note, *, source_field_values: dict | None = None, force: bool = False,
) -> bool:
    context = pending_extract_context() or {}
    parent_card_id = context.get("parent_card_id")
    if (
        not force
        and hasattr(note, _REVIEWER_EXTRACT_SOURCE_ATTR)
        and getattr(note, _REVIEWER_EXTRACT_SOURCE_ATTR) == parent_card_id
    ):
        return False
    if source_field_values is None:
        source_field_values = {}
        if parent_card_id is not None:
            try:
                source_note = mw.col.get_card(int(parent_card_id)).note()
                source_field_values = initial_extract_field_values(source_note, "")
            except Exception:
                pass
    changed = False
    for name, value in extract_source_field_values(
        note, context.get("metadata"), source_field_values,
    ).items():
        try:
            if note[name] != value:
                note[name] = value
                changed = True
        except (KeyError, TypeError, ValueError):
            continue
    setattr(note, _REVIEWER_EXTRACT_SOURCE_ATTR, parent_card_id)
    return changed


def _prime_editor_note_for_extract(
    editor,
    field_values: dict[str, str],
    mark_topic: bool,
    source_tags=None,
    *,
    reset_tags: bool = True,
) -> None:
    note = getattr(editor, "note", None)
    if note is None:
        return
    try:
        for index in range(len(list(getattr(note, "fields", []) or []))):
            note.fields[index] = ""
    except Exception:
        pass
    if reset_tags:
        _set_note_tags(note, [])
        _set_auto_extract_tag_keys_for_editor(editor, note, [])
    for field_name, value in dict(field_values or {}).items():
        try:
            if field_name in note:
                note[field_name] = str(value or "")
        except Exception:
            pass
    classification_excludes = _classification_tag_set()
    applied_source_tags = []
    if configured_extract_copy_source_tags():
        applied_source_tags = [
            tag
            for tag in _normalize_tag_list(source_tags or [])
            if tag.lower() not in classification_excludes
        ]
    _replace_auto_extract_tags(
        editor,
        note,
        source_tags=applied_source_tags,
        mark_topic=mark_topic,
        mark_item=bool((pending_extract_options() or {}).get("mark_item")),
    )
    _apply_reviewer_extract_source_to_note(note, source_field_values=field_values, force=True)
    try:
        editor.loadNote()
    except Exception:
        pass
    _set_editor_tags(editor, _note_tags(note))
    _schedule_editor_tag_widget_sync(editor)
    _schedule_add_card_tag_button_refresh(editor)
    _schedule_extract_draft_autosave(editor)


def _apply_pending_extract_tags_to_editor(
    editor,
    *,
    mark_topic: bool = False,
) -> bool:
    note = getattr(editor, "note", None)
    if note is None:
        return False

    options = pending_extract_options() or {}
    classification_excludes = _classification_tag_set()
    source_tags: list[str] = []
    if configured_extract_copy_source_tags():
        source_tags = options.get("source_tags") or []
        if not source_tags:
            source_tags = source_note_tags_for_card(
                _source_card_id_from_extract_options(options)
            )
        source_tags = [
            tag
            for tag in _normalize_tag_list(source_tags)
            if tag.lower() not in classification_excludes
        ]

    tags_changed = _replace_auto_extract_tags(
        editor,
        note,
        source_tags=source_tags,
        mark_topic=mark_topic,
        mark_item=bool(options.get("mark_item")) and not mark_topic,
    )
    if mark_topic and options.get("source") in {"pdf", "epub"}:
        before = _note_tags(note)
        _activate_exclusive_note_tag_set(
            note,
            configured_add_card_topic_tags(),
            configured_add_card_item_tags(),
        )
        tags_changed = tags_changed or _note_tags(note) != before

    if tags_changed:
        _set_editor_tags(editor, _note_tags(note))
        _schedule_editor_tag_widget_sync(editor)
        _schedule_add_card_tag_button_refresh(editor)
    return tags_changed


def prepare_reviewer_extract(
    *,
    selected_text: str,
    note_type_name: str,
    deck_name: str,
    field_values: dict[str, str],
    metadata: dict | None,
    parent_card_id: int | None,
    priority: float,
    mark_topic: bool,
    knowledge_tree_link_enabled: bool,
    link_to_knowledge_tree: bool,
    knowledge_tree_tooltip: str = "",
) -> None:
    open_add_card_dock()
    _start_reviewer_extract_session(parent_card_id)
    update_selection_state(
        "reviewer",
        text=selected_text,
        has_text=bool(str(selected_text or "").strip()),
    )
    set_current_extract_options(
        priority=priority,
        mark_topic=mark_topic,
        mark_item=not mark_topic and configured_extract_default_type() == "item",
        link_to_knowledge_tree=link_to_knowledge_tree,
    )
    set_pending_extract_options(
        priority=priority,
        mark_topic=mark_topic,
        link_to_knowledge_tree=link_to_knowledge_tree,
        source="reviewer",
        source_card_id=parent_card_id,
    )
    tree_state = (
        knowledge_tree_link_state(bool(knowledge_tree_link_enabled))
        if knowledge_tree_link_state is not None
        else {
            "enabled": bool(knowledge_tree_link_enabled),
            "checked": bool(link_to_knowledge_tree),
            "tooltip": str(knowledge_tree_tooltip or ""),
        }
    )
    if knowledge_tree_tooltip:
        tree_state["tooltip"] = knowledge_tree_tooltip
    set_pending_extract_context(
        metadata=metadata,
        parent_card_id=parent_card_id,
        knowledge_tree_link_enabled=bool(tree_state.get("enabled")),
        link_to_knowledge_tree=bool(
            tree_state.get("checked") and link_to_knowledge_tree
        ),
        knowledge_tree_tooltip=str(tree_state.get("tooltip") or ""),
    )
    editor = _dock_editor()
    if editor is None:
        return
    _set_editor_note_type_and_deck(editor, note_type_name, deck_name)
    editor = _dock_editor() or editor
    _prime_editor_note_for_extract(
        editor,
        field_values,
        mark_topic,
        (pending_extract_options() or {}).get("source_tags") or [],
    )
    _inject_transfer_buttons(editor)


def _start_reviewer_extract_session(source_card_id: int | None) -> None:
    global _reviewer_extract_session
    _reviewer_extract_session = {
        "collection": getattr(mw, "col", None),
        "profile": _active_profile(),
        "source_card_id": source_card_id,
        "field_source_card_id": source_card_id,
    }


def reset_reviewer_extract_session() -> None:
    """Stop following a reviewer when its profile closes; retain saved drafts."""
    global _reviewer_extract_session, _draft_autosave_generation
    global _current_extract_mark_topic, _current_extract_mark_item
    global _last_selection_source, _last_selection_text, _last_selection_seen
    _reviewer_extract_session = None
    _current_extract_mark_topic = None
    _current_extract_mark_item = None
    _draft_autosave_generation += 1
    if _last_selection_source == "reviewer":
        _last_selection_source = ""
        _last_selection_text = ""
        _last_selection_seen = 0.0
    if (pending_extract_options() or {}).get("source") == "reviewer":
        clear_pending_extract_options()
        clear_pending_extract_context(discard_staged_media=False)


def refresh_reviewer_extract_source(_card=None, *, refresh_controls: bool = True) -> None:
    """Keep an open reviewer extraction attached to the current review card."""
    global _reviewer_extract_session
    session = _reviewer_extract_session
    if session is None:
        return
    if (
        getattr(mw, "col", None) is not session["collection"]
        or _active_profile() != session["profile"]
    ):
        reset_reviewer_extract_session()
        return

    editor = _dock_editor()
    if not _is_live_add_mode_editor(editor):
        return
    # Never retag a note that has already been submitted for background saving.
    if getattr(editor.note, "id", 0) != 0 or hasattr(editor.note, _REVIEWER_EXTRACT_SNAPSHOT_ATTR):
        return
    card_id = (
        _source_card_id_for_transfer("reviewer")
        if getattr(mw, "state", None) == "review" else None
    )
    if card_id is None:
        session["source_card_id"] = None
        clear_pending_extract_options()
        clear_pending_extract_context()
        source_fields_changed = _apply_reviewer_extract_source_to_note(editor.note)
        _apply_pending_extract_tags_to_editor(editor)
        if source_fields_changed and refresh_controls:
            editor.loadNote()
        return

    if _card is not None and getattr(_card, "id", None) != card_id:
        return
    source_changed = session["source_card_id"] != card_id
    if source_changed:
        set_current_extract_options(priority=source_card_priority_for_card(card_id))
    session["source_card_id"] = card_id
    mark_topic = _extract_mark_topic_for_transfer()
    set_pending_extract_options(
        priority=_extract_priority_for_transfer(),
        mark_topic=mark_topic,
        link_to_knowledge_tree=True,
        source="reviewer",
        source_card_id=card_id,
    )
    set_pending_extract_context(
        metadata=_source_extract_metadata_for_card("reviewer", card_id),
        parent_card_id=card_id,
        link_to_knowledge_tree=True,
        knowledge_tree_tooltip=t("add_card_knowledge_tree_lineage_tooltip"),
    )
    # Autosave and Add can already have refreshed metadata for this card.
    # Only question notifications replace text; track that separately.
    if session["field_source_card_id"] != card_id and _card is not None:
        session["field_source_card_id"] = card_id
        update_selection_state("reviewer", text="", has_text=False)
        _prime_editor_note_for_extract(
            editor, initial_extract_field_values(_card.note(), ""), mark_topic,
            (pending_extract_options() or {}).get("source_tags") or [],
            reset_tags=False,
        )
    else:
        source_fields_changed = _apply_reviewer_extract_source_to_note(editor.note)
        _apply_pending_extract_tags_to_editor(editor, mark_topic=mark_topic)
        if source_fields_changed and refresh_controls:
            editor.loadNote()
    if refresh_controls:
        _inject_transfer_buttons(editor)


def refresh_add_card_tag_buttons() -> None:
    for editor in _iter_tracked_tag_button_editors():
        _refresh_add_card_tag_buttons_for_editor(editor)


def refresh_add_card_dock_controls() -> None:
    _refresh_transfer_buttons()
    refresh_add_card_tag_buttons()


def _toggle_editor_tag_button(
    editor,
    tags: list[str],
    empty_message: str,
    *,
    opposite_tags: list[str] | None = None,
) -> None:
    normalized_tags = _normalize_tag_list(tags)
    note = getattr(editor, "note", None)
    if note is None:
        return
    _set_editor_tag_selection(
        editor,
        normalized_tags,
        enabled=not _note_has_all_tags(note, normalized_tags),
        opposite_tags=opposite_tags,
        empty_message=empty_message,
    )


def apply_extract_topic_mark_to_editor(editor, mark_topic: bool) -> bool:
    if not mark_topic and _extract_mark_item_for_transfer():
        return _set_editor_tag_selection(
            editor,
            configured_add_card_item_tags(),
            enabled=True,
            opposite_tags=configured_add_card_topic_tags(),
            empty_message=t("add_card_no_item_button_tags"),
        )
    return _set_editor_tag_selection(
        editor,
        configured_add_card_topic_tags(),
        enabled=bool(mark_topic),
        opposite_tags=configured_add_card_item_tags(),
        empty_message=t("add_card_no_topic_button_tags"),
    )


def _sync_extract_mark_topic_from_note(note) -> None:
    if note is None:
        return
    mark_topic = _note_has_all_tags(note, configured_add_card_topic_tags())
    item_active = _note_has_all_tags(note, configured_add_card_item_tags())
    if item_active:
        mark_topic = False
    set_current_extract_options(mark_topic=mark_topic, mark_item=item_active)
    sync_pending_extract_options_from_current()
    _refresh_transfer_buttons()


def _on_topic_tag_button(editor) -> None:
    _release_auto_extract_tag_keys_for_editor(
        editor,
        getattr(editor, "note", None),
        configured_add_card_topic_tags() + configured_add_card_item_tags(),
    )
    _toggle_editor_tag_button(
        editor,
        configured_add_card_topic_tags(),
        t("add_card_no_topic_button_tags"),
        opposite_tags=configured_add_card_item_tags(),
    )
    _sync_extract_mark_topic_from_note(getattr(editor, "note", None))


def _on_item_tag_button(editor) -> None:
    _release_auto_extract_tag_keys_for_editor(
        editor,
        getattr(editor, "note", None),
        configured_add_card_topic_tags() + configured_add_card_item_tags(),
    )
    _toggle_editor_tag_button(
        editor,
        configured_add_card_item_tags(),
        t("add_card_no_item_button_tags"),
        opposite_tags=configured_add_card_topic_tags(),
    )
    _sync_extract_mark_topic_from_note(getattr(editor, "note", None))


def _priority_dialog_class():
    try:
        from .priority_dialog import PriorityDialog
    except Exception:
        from priority_dialog import PriorityDialog  # type: ignore
    return PriorityDialog


def _on_add_card_priority_button(editor) -> None:
    if not _is_live_add_mode_editor(editor):
        return
    try:
        dialog_class = _priority_dialog_class()
        lower_is_more_important = bool(
            _config().get("priority_lower_is_more_important", True)
        )
        dlg = dialog_class(
            current_priority=scratch_priority_for_editor(editor),
            card_label=t("add_card_priority_dialog_label"),
            lower_is_more_important=lower_is_more_important,
            parent=getattr(editor, "parentWindow", None) or mw,
        )
        if not dlg.exec():
            return
        value = set_scratch_priority_for_editor(editor, dlg.priority)
        _inject_transfer_buttons(editor)
        tooltip(t("add_card_priority_set", value=f"{value:g}"))
    except Exception:
        tooltip(t("add_card_priority_open_failed"))


def _on_extract_batch_button(editor) -> None:
    if not _is_live_add_mode_editor(editor):
        return
    try:
        editor.web.eval("pycmd('incremento_open_extract_batch');")
    except Exception:
        tooltip(t("add_card_batch_open_failed"))


def _add_add_card_tag_toolbar_buttons(buttons, editor) -> None:
    if getattr(editor, "addMode", False):
        buttons.append(
            editor.addButton(
                None,
                "incrementoSetNewCardPriority",
                _on_add_card_priority_button,
                tip=t("add_card_priority_button_tooltip"),
                label="P",
                id=_ADD_CARD_PRIORITY_BUTTON_ID,
                disables=False,
            )
        )
        buttons.append(
            editor.addButton(
                None,
                "incrementoOpenBatchQA",
                _on_extract_batch_button,
                tip=t("add_card_batch_qa"),
                label="Q/A",
                id=_EXTRACT_BATCH_BUTTON_ID,
                disables=False,
            )
        )
    buttons.append(
        editor.addButton(
            None,
            "incrementoToggleTopicTag",
            _on_topic_tag_button,
            tip=t("add_card_topic_button_tooltip"),
            label="T",
            id=_TOPIC_TAG_BUTTON_ID,
            disables=False,
        )
    )
    buttons.append(
        editor.addButton(
            None,
            "incrementoToggleItemTag",
            _on_item_tag_button,
            tip=t("add_card_item_button_tooltip"),
            label="I",
            id=_ITEM_TAG_BUTTON_ID,
            disables=False,
        )
    )


def _on_editor_did_load_note(editor) -> None:
    global _last_add_mode_editor
    note = getattr(editor, "note", None)
    if note is None:
        return
    prepare_pdf_previews_for_editor(editor)
    _track_tag_button_editor(editor)
    if getattr(editor, "addMode", False):
        _last_add_mode_editor = editor
        _carry_auto_extract_tag_keys_to_note(editor, note)
        scratch_priority_for_editor(editor)
        _inject_transfer_buttons(editor)
    _refresh_add_card_tag_buttons_for_editor(editor)


def _on_editor_did_update_tags(note) -> None:
    for editor in _iter_tracked_tag_button_editors():
        current_note = getattr(editor, "note", None)
        if current_note is None:
            continue
        if _same_note(current_note, note):
            if getattr(editor, "addMode", False) and not _extract_mark_topic_sync_suspended():
                _sync_extract_mark_topic_from_note(current_note)
            _refresh_add_card_tag_buttons_for_editor(editor)
            if getattr(editor, "addMode", False):
                _schedule_extract_draft_autosave(editor)


def _on_editor_did_fire_typing_timer(note) -> None:
    for editor in _iter_tracked_tag_button_editors():
        if not getattr(editor, "addMode", False):
            continue
        current_note = getattr(editor, "note", None)
        if _same_note(current_note, note):
            _schedule_extract_draft_autosave(editor)
            return


gui_hooks.editor_did_load_note.append(_on_editor_did_load_note)
gui_hooks.editor_did_init_buttons.append(_add_add_card_tag_toolbar_buttons)
gui_hooks.editor_did_update_tags.append(_on_editor_did_update_tags)
_typing_timer_hook = getattr(gui_hooks, "editor_did_fire_typing_timer", None)
if _typing_timer_hook is not None:
    _typing_timer_hook.append(_on_editor_did_fire_typing_timer)


def build_add_card_dock():
    """Embed the native AddCards dialog into a left dock widget."""
    global _add_card_dock
    from aqt.addcards import AddCards

    dock = QDockWidget(t("add_card_title"), mw)
    dock.setObjectName("incremento_add_card_dock")
    dock.setMinimumWidth(400)

    # Open the native dialog; hide it before the event loop renders it as a
    # floating window, then reparent it into the dock as a plain widget.
    saved_draft = _load_saved_extract_draft()
    dlg = AddCards(mw)
    dlg.hide()
    _detach_embedded_window_menu_bar(dlg)
    container = QWidget(dock)
    container_layout = QVBoxLayout(container)
    container_layout.setContentsMargins(0, 0, 0, 0)
    container_layout.setSpacing(6)
    dlg.setParent(container)
    dlg.setWindowFlags(Qt.WindowType.Widget)
    if saved_draft:
        draft_banner = _create_extract_draft_banner(dock, dlg, saved_draft)
        container_layout.addWidget(draft_banner)
        dock._extract_draft_banner = draft_banner
    container_layout.addWidget(dlg, 1)
    dock.setWidget(container)
    dock._addcards_dialog = dlg
    _install_embedded_add_dialog_hooks(dlg)

    mw.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)
    _add_card_dock = dock
    dlg.show()
    _apply_configured_extract_notetype()
    _inject_transfer_buttons(dlg.editor)

    def _set_field(idx, text, mark_topic: bool = False):
        note = dlg.editor.note
        if note and 0 <= int(idx) < len(note.fields):
            existing = note.fields[idx]
            note.fields[idx] = (existing + '<br><br>' + text) if existing else text
            tags_changed = _apply_pending_extract_tags_to_editor(
                dlg.editor,
                mark_topic=mark_topic,
            )
            try:
                dlg.editor.loadNote()
            except Exception:
                pass
            _set_transfer_buttons_visible(dlg.editor, _has_recent_selection())
            if mark_topic or tags_changed:
                _set_editor_tags(dlg.editor, _note_tags(note))
                _schedule_editor_tag_widget_sync(dlg.editor)
                _schedule_add_card_tag_button_refresh(dlg.editor)
                if mark_topic:
                    _set_add_card_tag_button_state(dlg.editor, _TOPIC_TAG_BUTTON_ID, True)
            _schedule_extract_draft_autosave(dlg.editor)
            return True
        return False

    dock._set_field = _set_field
    return dock


def open_add_card_dock():
    global _add_card_dock
    if _add_card_dock is not None:
        try:
            _add_card_dock.show()
            _add_card_dock.raise_()
            _apply_configured_extract_notetype()
            editor = _dock_editor()
            if editor is not None:
                _inject_transfer_buttons(editor)
            return
        except RuntimeError:
            _add_card_dock = None
    build_add_card_dock()


def fill_dock_field(
    idx,
    text,
    include_pdf_citation: bool = True,
    citation_html: str | None = None,
    source_link_kind: str | None = None,
    mark_topic: bool = False,
    on_complete=None,
    source_card_id: int | None = None,
    source_position: float | None = None,
):
    global _add_card_dock, _last_fill_source, _last_fill_seen
    citation = citation_html
    link_kind = str(source_link_kind or "").strip()
    pdf_dock_module = None
    if citation is None and include_pdf_citation:
        link_kind = link_kind or "pdf"
        try:
            from . import pdf_dock as pdf_dock_module

            citation = pdf_dock_module.pdf_citation(excerpt_text=text)
        except Exception:
            citation = None
    if citation and (not link_kind or should_add_extract_source_link(link_kind)):
        if link_kind == "pdf" and source_card_id is None:
            try:
                if pdf_dock_module is None:
                    from . import pdf_dock as pdf_dock_module
                reference_html = pdf_dock_module.pdf_reference_html_for_citation(
                    text,
                    citation,
                )
            except Exception:
                reference_html = ""
            text = reference_html or text + '<br>' + citation
        else:
            text = text + '<br>' + citation
    if link_kind:
        source_options = {"source_card_id": source_card_id} if source_card_id is not None else {}
        if source_position is not None:
            source_options["source_position"] = source_position
        prepare_pending_extract_from_source_fill(link_kind, mark_topic=bool(mark_topic), **source_options)
    _last_fill_source = link_kind
    _last_fill_seen = time.monotonic()
    if _add_card_dock is None:
        try:
            build_add_card_dock()
        except Exception:
            _add_card_dock = None
            _notify_fill_complete(on_complete, False)
            return False

        target_dock = _add_card_dock
        target_profile = _active_profile()
        target_note = getattr(_dock_editor(), "note", None)

        def _delayed_fill():
            if (target_dock is not _add_card_dock or target_profile != _active_profile()
                    or target_note is not getattr(_dock_editor(), "note", None)):
                _notify_fill_complete(on_complete, False)
                return
            success = do_fill(idx, text, mark_topic=mark_topic)
            try:
                _refresh_transfer_buttons()
                QTimer.singleShot(80, _refresh_transfer_buttons)
            finally:
                _notify_fill_complete(on_complete, success)

        try:
            QTimer.singleShot(600, _delayed_fill)
        except Exception:
            _notify_fill_complete(on_complete, False)
            return False
        return
    try:
        _add_card_dock.show()
        _add_card_dock.raise_()
        _apply_configured_extract_notetype()
        success = do_fill(idx, text, mark_topic=mark_topic)
        _refresh_transfer_buttons()
        QTimer.singleShot(80, _refresh_transfer_buttons)
        _notify_fill_complete(on_complete, success)
        return success
    except Exception:
        _add_card_dock = None
        _notify_fill_complete(on_complete, False)
        return False


def _notify_fill_complete(callback, success: bool) -> None:
    if not callable(callback):
        return
    try:
        callback(bool(success))
    except Exception:
        pass


def do_fill(idx, text, *, mark_topic: bool = False) -> bool:
    if _add_card_dock is None:
        return False
    try:
        result = _add_card_dock._set_field(idx, text, mark_topic=mark_topic)
        # Older test doubles and reload-surviving dock instances returned None
        # after a successful update. Only an explicit False is rejection.
        success = result is not False
        if success:
            _mark_add_card_draft_owner()
        return success
    except (RuntimeError, AttributeError, TypeError, ValueError):
        return False


def get_add_card_dock():
    return _add_card_dock


def _refresh_transfer_buttons() -> None:
    for editor in _iter_tracked_tag_button_editors():
        if not getattr(editor, "addMode", False):
            continue
        try:
            scratch_priority_for_editor(editor)
            _inject_transfer_buttons(editor)
        except Exception:
            pass


def _expire_selection_if_stale(expected_seen: float) -> None:
    if expected_seen != _last_selection_seen:
        return
    _refresh_transfer_buttons()


def update_selection_state(
    source: str, text: str | None = None, has_text: bool | None = None
) -> None:
    global _last_selection_source, _last_selection_text, _last_selection_seen
    cleaned = _normalize_text(text) if text is not None else ""
    if cleaned:
        _last_selection_text = cleaned
        has_text = True
    if has_text is False and not cleaned:
        return
    if not has_text and not cleaned:
        return
    _last_selection_source = str(source or _last_selection_source or "")
    _last_selection_seen = time.monotonic()
    _refresh_transfer_buttons()
    QTimer.singleShot(
        int((_SELECTION_TTL_SEC + 0.2) * 1000),
        lambda seen=_last_selection_seen: _expire_selection_if_stale(seen),
    )


def _resolve_reviewer_selection(callback) -> None:
    reviewer = getattr(mw, "reviewer", None)
    web = getattr(reviewer, "web", None)
    if web is None:
        callback("")
        return
    try:
        web.page().runJavaScript(
            "(function(){ return (window._incrementoLastSelection || "
            "(window.getSelection && window.getSelection().toString()) || '').trim(); })();",
            lambda text: callback(_normalize_text(text)),
        )
    except Exception:
        callback("")


def _resolve_selection_from_source(source: str, callback) -> None:
    if source == "pdf":
        try:
            from .pdf_dock import get_selected_text

            get_selected_text(lambda text: callback(source, _normalize_text(text)))
            return
        except Exception:
            pass
    elif source == "epub":
        try:
            from .epub_dock import get_selected_text

            get_selected_text(lambda text: callback(source, _normalize_text(text)))
            return
        except Exception:
            pass
    elif source == "reviewer":
        _resolve_reviewer_selection(lambda text: callback(source, text))
        return
    elif source == "web":
        try:
            from .web_dock import get_selected_text

            get_selected_text(lambda text: callback(source, _normalize_text(text)))
            return
        except Exception:
            pass
    elif source == "writing":
        try:
            from .writing_dock import get_selected_text

            callback(source, _normalize_text(get_selected_text()))
            return
        except Exception:
            pass
    callback(source, "")


def transfer_selection_to_field(idx: int) -> None:
    if not _has_recent_selection():
        tooltip(t("add_card_select_text_first"))
        return

    source = _last_selection_source
    fallback_text = _last_selection_text if source == "writing" else ""

    expected_profile = str(_active_profile() or "")
    source_card_id = _source_card_id_for_transfer(source)
    destination_note = getattr(_dock_editor(), "note", None)

    def _apply(
        resolved_source: str,
        resolved_text: str,
        web_extract_record: dict | None = None,
    ) -> None:
        if (str(_active_profile() or "") != expected_profile
                or _source_card_id_for_transfer(source) != source_card_id
                or getattr(_dock_editor(), "note", None) is not destination_note):
            return
        text = resolved_text or fallback_text
        text = _normalize_text(text)
        if not text:
            tooltip(t("add_card_select_text_first"))
            return
        priority = (
            _extract_priority_for_transfer()
            if _current_extract_priority is not None
            else source_relative_extract_priority_for_source(resolved_source)
        )
        mark_topic = resolved_source in {"pdf", "epub"} or _extract_mark_topic_for_transfer()
        set_pending_extract_options(
            priority=priority,
            mark_topic=mark_topic,
            link_to_knowledge_tree=_extract_link_to_knowledge_tree_for_transfer(),
            source=resolved_source,
        )
        on_complete = None
        if resolved_source == "web" and web_extract_record is not None:
            marker_staged = False
            try:
                from .web_dock import _accept_web_extract_record

                marker_staged = bool(
                    _accept_web_extract_record(
                        web_extract_record,
                        expected_profile=expected_profile,
                    )
                )
            except Exception:
                marker_staged = False
            fill_completion_seen = False

            def _web_fill_completed(success: bool) -> None:
                nonlocal fill_completion_seen
                if fill_completion_seen:
                    return
                fill_completion_seen = True
                if success or not marker_staged:
                    return
                try:
                    from .web_dock import _remove_pending_web_extract_record

                    _remove_pending_web_extract_record(
                        web_extract_record,
                        expected_profile=expected_profile,
                    )
                except Exception:
                    pass

            on_complete = _web_fill_completed

        fill_result = fill_dock_field(
            idx,
            text,
            include_pdf_citation=(resolved_source == "pdf"),
            source_link_kind=resolved_source if resolved_source in {"pdf", "epub", "web"} else None,
            citation_html=(
                _web_citation()
                if resolved_source == "web"
                else _epub_citation()
            ),
            mark_topic=mark_topic,
            on_complete=on_complete,
        )
        if fill_result is False and callable(on_complete):
            on_complete(False)

    def _web_citation() -> str | None:
        try:
            from .web_dock import web_citation

            return web_citation()
        except Exception:
            return None

    def _epub_citation() -> str | None:
        if source != "epub":
            return None
        try:
            from .epub_dock import epub_citation

            return epub_citation()
        except Exception:
            return None

    if source == "web":
        try:
            from .web_dock import get_selected_extraction

            get_selected_extraction(
                lambda text, record: _apply("web", text, record)
            )
            return
        except Exception:
            pass
    _resolve_selection_from_source(source, _apply)

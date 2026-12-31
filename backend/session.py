"""
session.py — learnFunction and session-scope statistics state.

Owns the in-memory session counts and the full card-picking / filtered-deck
creation logic that was previously inline in __init__.py.

Public API:
    INCREMENTO_DECK       — filtered deck name constant
    INCREMENTO_QUICK_OPEN_REVIEW_DECK — filtered deck for quick-open study
    incremento_session_deck_name() — map an optional dialog profile to a deck name
    is_incremento_session_deck_name() — predicate for Incremento session decks
    learnFunction()       — dialog-agnostic session orchestration entry point
    start_quick_open_review() — study one quick-open doc card in a filtered deck
    reset_session_counts() — clear in-memory session counts
    get_session_counts()  — return a copy of the current session counts
    diagnostic_session_snapshot() — privacy-safe active-session counters/flags
    register_diagnostic_event_callback() — install the optional event sink
"""

import copy
from concurrent.futures import CancelledError


try:
    from .i18n import t, tn
except ImportError:
    from backend.i18n import t, tn
import os
import re
import types
from dataclasses import asdict, dataclass, field
from typing import Callable

from aqt import mw, gui_hooks
from aqt.utils import showInfo
from aqt.qt import QApplication, QTimer
try:
    from anki.consts import DYN_DUE, DYN_OLDEST
except Exception:
    DYN_OLDEST = 0
    DYN_DUE = 6

from .scheduler import NO_TAGS_KEY
from .config_service import configured_day_end_time, load_addon_config
from .reading_plan import ReadingPlan, reading_plan_from_config
from .statistics import StatsManager, _empty, _empty_time
from .study_focus import review_time_limit, study_clock
from .scheduler_config import MAX_SESSION_CARD_COUNT, SchedulerConfig, _config_from_dialog_dict
from .session_checkpoint import load_session_checkpoint, save_session_checkpoint
from .session_selection import INCREMENTO_DECK, SessionPicker, incremento_session_deck_name
from .paths import get_active_profile as _active_profile
from .topic_scheduler import resolve_topic_card_classifier
from .topic_postpone import release_expired_timed_postpones
from .anki_compat import install_one_shot_next_card_override, session_webviews_ready

# Compatibility seam for callers/tests that inject a dialog factory. Shipped
# UI entry points pass SchedulerConfigDialog through frontend.session_launcher;
# backend never imports frontend.
SchedulerConfigDialog = None

_ADDON_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
)
_ADDON_PKG = __name__.split(".")[0]  # "incremento"

INCREMENTO_PDF_REVIEW_DECK = "Incremento PDF Review"
INCREMENTO_EPUB_REVIEW_DECK = "Incremento EPUB Review"
INCREMENTO_VIDEO_REVIEW_DECK = "Incremento Video Review"
INCREMENTO_QUICK_OPEN_REVIEW_DECK = "Incremento Quick Open Review"

# Most-recent reviewed session counts, updated as cards are answered.
# Accessed via get_session_counts() from __init__.py for the stats dialog.
_session_counts: dict = {"type": {}, "tags": {}, "mode": {}}
_session_times: dict = _empty_time()
_active_incremento_session_state = None
_paused_incremento_session: tuple[object, int, Callable[[int], None]] | None = None
_review_transition = 0
_diagnostic_event_callback = None
_session_debug_callback = None
_session_launch_generation = 0
_COLLECTION_UI_SETTLE_MS = 100
_INITIAL_SESSION_UI_SETTLE_MS = 20
_SESSION_REDRAW_CHECK_MS = 15


class _DuplicateLiveQueueEntriesError(RuntimeError):
    """Raised when Anki's live queue contains duplicate entries for one card."""


@dataclass
class _ActiveIncrementoSessionState:
    cfg: object
    stats: StatsManager
    picker: SessionPicker
    session_deck_name: str
    window_size: int
    preserve_order: bool
    picked_meta: dict[int, dict]
    selected_ids: list[int]
    reviewed_ids: set[int] = field(default_factory=set)
    question_started_at: dict[int, tuple[float, float]] = field(default_factory=dict)
    measured_review_seconds: dict[int, float] = field(default_factory=dict)
    recorded_review_seconds: dict[int, float] = field(default_factory=dict)
    last_shown_cid: int | None = None
    auto_refill_enabled: bool = False
    session_closed: bool = False
    refill_retry_pending: bool = False
    deck_id: int | None = None
    review_run: int = 0
    restore_next_card: Callable[[], None] | None = None


@dataclass
class _FilteredDeckBuildResult:
    deck_id: int | None
    changes: object
    admitted_ids: list[int] = field(default_factory=list)
    reminder_skipped_ids: list[int] = field(default_factory=list)


@dataclass
class _SessionSelectionOperationResult:
    picker: SessionPicker
    stats: StatsManager
    selected_ids: list[int]
    picked_meta: dict[int, dict]
    session_time_snapshot: dict


@dataclass
class _SessionBuildOperationResult:
    changes: object
    picker: SessionPicker
    stats: StatsManager
    selected_ids: list[int]
    picked_meta: dict[int, dict]
    session_time_snapshot: dict
    deck_id: int | None


@dataclass
class _RefillOperationResult:
    changes: object
    live_queue_ids: list[int]
    new_ids: list[int]
    outcome: str = "other"


@dataclass
class ExplicitReviewSelection:
    card_ids: list[int]
    notice: str = ""


@dataclass
class _ExplicitReviewOperationResult:
    changes: object
    requested_ids: list[int]
    selected_ids: list[int]
    unavailable_ids: list[int]
    deck_id: int | None
    reminder_skipped_ids: list[int] = field(default_factory=list)
    selection_notice: str = ""


def _empty_op_changes():
    from anki.collection import OpChanges

    return OpChanges()


def _merge_op_changes(target, *operation_results) -> None:
    for result in operation_results:
        if result is None:
            continue
        changes = getattr(result, "changes", result)
        if changes is None:
            continue
        try:
            target.MergeFrom(changes)
        except (TypeError, ValueError):
            # Compatibility with older/mocked Anki APIs that do not expose
            # protobuf operation changes. The actual mutation still succeeds.
            continue


def _run_collection_operation(
    *,
    parent,
    op,
    success,
    failure=None,
    initiator=None,
) -> None:
    """Run a collection mutation without blocking Qt's main event loop."""
    from aqt.operations import CollectionOp

    operation = CollectionOp(parent, op).success(success)
    if failure is not None:
        operation = operation.failure(failure)
    operation.run_in_background(initiator=initiator)


def _run_collection_query(
    *,
    parent,
    op,
    success,
    failure=None,
) -> None:
    """Run a read-only collection query without application-modal progress.

    Session selection can be expensive on large collections, but it does not
    mutate Anki. A no-progress ``QueryOp`` keeps that work serialized with
    collection access without disabling every deck-browser click while it
    runs or waits behind another collection task.
    """
    from aqt.operations import QueryOp

    operation = QueryOp(parent=parent, op=op, success=success)
    if failure is not None:
        operation = operation.failure(failure)
    operation.run_in_background()


def _run_collection_mutation_without_progress(
    *,
    parent,
    op,
    success,
    failure=None,
    initiator=None,
) -> None:
    """Run a short collection mutation without an application-modal dialog.

    ``CollectionOp`` always creates an application-modal progress dialog, even
    when a filtered-deck rebuild completes in a few milliseconds.  Entering the
    reviewer while macOS is tearing down that native modal can leave the main
    window unable to accept clicks.  ``QueryOp`` uses the same serialized
    collection executor and background-operation hooks without creating that
    dialog.  Dispatching ``on_op_finished`` preserves the normal undo/UI change
    notifications expected from the returned ``OpChanges``.

    This helper is intentionally reserved for bounded, fast mutations such as
    the already-selected Incremento session deck build.
    """
    from aqt.operations import QueryOp, on_op_finished

    collection = mw.col

    def _success_with_changes(result) -> None:
        if result is None or mw.col is not collection:
            return
        if result.changes is not None:
            on_op_finished(mw, result, initiator)
        success(result)

    operation = QueryOp(parent=parent, op=op, success=_success_with_changes)
    if failure is not None:
        operation = operation.failure(failure)
    operation.run_in_background()


def _begin_session_launch() -> int:
    """Return a monotonically increasing token for the newest session request."""
    global _session_launch_generation
    _session_launch_generation += 1
    return _session_launch_generation


def _is_current_session_launch(token: int, profile: str) -> bool:
    """Reject results from a superseded request or a previous profile."""
    return (
        int(token) == int(_session_launch_generation)
        and str(profile or "") == str(_active_profile() or "")
    )


def _defer_collection_ui_action(callback) -> None:
    """Run UI work after the current CollectionOp and native modal UI settle.

    ``CollectionOp`` invokes its success callback immediately before it
    dispatches collection-change hooks.  Its application-modal progress dialog
    is closed before the callback, but on macOS the native modal state can take
    another event-loop turn to disappear.  A short, progress-independent delay
    avoids entering the reviewer underneath that stale native modal state.

    Do not use ``ProgressManager.single_shot()`` here: that helper retries
    forever while *any* Anki progress level is active, so an unrelated or stale
    nested progress level can prevent session activation indefinitely.
    """
    QTimer.singleShot(_COLLECTION_UI_SETTLE_MS, callback)


def _defer_initial_session_activation(callback, is_current) -> None:
    """Use a short UI settle time after the no-progress build's change hooks."""
    def activate() -> None:
        if is_current():
            callback()

    def check_window(remaining_ms: int) -> None:
        if not is_current():
            return
        try:
            ready = (
                mw.isVisible() and mw.isEnabled() and not mw.isMinimized()
                and QApplication.activeModalWidget() is None
                and QApplication.modalWindow() is None
                and QApplication.activePopupWidget() is None
            )
        except (AttributeError, RuntimeError):
            ready = False
        if ready and session_webviews_ready(mw):
            activate()
        elif not ready or remaining_ms <= _SESSION_REDRAW_CHECK_MS:
            # Preserve the original wait if the window's native UI has not
            # settled. Avoid waiting on Anki's global progress manager.
            QTimer.singleShot(remaining_ms, activate)
        else:
            QTimer.singleShot(
                _SESSION_REDRAW_CHECK_MS,
                lambda: check_window(remaining_ms - _SESSION_REDRAW_CHECK_MS),
            )

    QTimer.singleShot(
        _INITIAL_SESSION_UI_SETTLE_MS,
        lambda: check_window(_COLLECTION_UI_SETTLE_MS - _INITIAL_SESSION_UI_SETTLE_MS),
    )


def _defer_profile_ui_action(profile: str, callback, *, collection=None) -> None:
    """Defer UI work, dropping a stale callback after a profile switch."""
    def _run_if_current() -> None:
        if str(profile or "") != str(_active_profile() or ""):
            return
        if collection is not None and getattr(mw, "col", None) is not collection:
            return
        callback()

    _defer_collection_ui_action(_run_if_current)


def _optional_col_kwargs(col) -> dict:
    return {"col": col} if col is not None else {}


def is_incremento_session_deck_name(deck_name: str | None) -> bool:
    name = str(deck_name or "").strip()
    if not name:
        return False
    if name == INCREMENTO_DECK:
        return True
    prefix = f"{INCREMENTO_DECK} ("
    return name.startswith(prefix) and name.endswith(")") and len(name) > len(prefix) + 1


def session_tracks_review_card(deck_name: str, card_id: int) -> bool:
    """Identify cards whose aggregate time is owned by a running Session."""
    state = _active_incremento_session_state
    return bool(
        state is not None
        and not state.session_closed
        and state.session_deck_name == deck_name
        and card_id in state.picked_meta
    )


def reset_session_counts() -> None:
    from .review_time_tracker import reset_runtime_session_time

    global _session_counts, _session_times, _paused_incremento_session
    _session_counts = _empty()
    _session_times = _empty_time()
    _paused_incremento_session = None
    reset_runtime_session_time()


def resume_incremento_session_on_review(new_state: str, _old_state: str) -> None:
    """Reconnect the last auto-refill session when its deck is studied again."""
    global _review_transition
    _review_transition += 1
    if new_state != "review" or _active_incremento_session_state is not None:
        return
    collection = getattr(mw, "col", None)
    if collection is None:
        return
    deck_id = collection.decks.selected()
    paused = _paused_incremento_session
    if paused is not None and paused[:2] == (collection, deck_id):
        paused[2](_review_transition)
        return
    name = collection.decks.name_if_exists(deck_id)
    if is_incremento_session_deck_name(name):
        _resume_saved_incremento_session(collection, deck_id, name, _review_transition)


def get_session_counts() -> dict:
    """Return the last session's counts (live reference — do not mutate)."""
    return _session_counts


def get_session_times() -> dict:
    """Return review-time stats for the last/active session."""
    return _session_times


def snapshot_mcp_session() -> dict | None:
    """Bounded, restart-safe descriptor of native session tracking."""
    from dataclasses import asdict

    state = _active_incremento_session_state
    if state is None:
        return None
    if len(state.selected_ids) > 500:
        raise ValueError("MCP session controls support at most 500 admitted cards.")
    return {
        "config": asdict(state.cfg), "picker": asdict(state.picker.snapshot()),
        "times": copy.deepcopy(_session_times), "counts": copy.deepcopy(_session_counts),
        "deck_name": state.session_deck_name, "reviewed_ids": sorted(state.reviewed_ids),
        "measured": dict(state.measured_review_seconds), "last_shown": state.last_shown_cid,
        "recorded": dict(state.recorded_review_seconds),
    }


def restore_mcp_session(descriptor, *, col, addon_dir: str, profile: str, deck_id: int) -> None:
    """Reuse native activation, answer tracking and refill after reconnecting."""
    global _session_counts, _session_times
    from .scheduler_config import SchedulerConfig

    if len(descriptor["picker"]["selected_ids"]) > 500:
        raise ValueError("MCP session descriptor exceeds its card budget.")
    cfg = SchedulerConfig(**descriptor["config"])
    cfg.show_debug = False
    config = load_addon_config(mw.addonManager, _ADDON_PKG)
    picker = SessionPicker(cfg, addon_dir, col=col, profile=profile, snapshot=descriptor["picker"],
                           session_deck_name=descriptor["deck_name"],
                           reading_plan=reading_plan_from_config(config, profile))
    result = _SessionBuildOperationResult(
        _empty_op_changes(), picker, picker.stats, list(picker.selected_ids),
        copy.deepcopy(picker.picked_meta), copy.deepcopy(descriptor["times"]), deck_id,
    )
    col.decks.select(deck_id)
    _activate_incremento_session(result, cfg=cfg, branch_scope=None, session_deck_name=descriptor["deck_name"])
    state = _active_incremento_session_state
    if state is not None:
        state.reviewed_ids = {int(cid) for cid in descriptor.get("reviewed_ids", [])}
        state.measured_review_seconds = {int(cid): float(value) for cid, value in descriptor.get("measured", {}).items()}
        state.recorded_review_seconds = {int(cid): float(value) for cid, value in descriptor.get("recorded", {}).items()}
        state.last_shown_cid = descriptor.get("last_shown")
        state.stats.session_time = copy.deepcopy(descriptor["times"])
        _session_counts = copy.deepcopy(descriptor.get("counts", _empty()))
        _session_times = copy.deepcopy(descriptor["times"])


def register_diagnostic_event_callback(callback) -> None:
    """Install a best-effort sink that receives only typed, content-free fields."""
    global _diagnostic_event_callback
    _diagnostic_event_callback = callback if callable(callback) else None


def register_session_debug_callback(callback) -> None:
    """Install the optional frontend renderer for scheduled-order debugging."""
    global _session_debug_callback
    _session_debug_callback = callback if callable(callback) else None


def _emit_diagnostic_event(event: str, **fields) -> None:
    callback = _diagnostic_event_callback
    if callback is None:
        return
    try:
        callback(str(event), dict(fields))
    except Exception:
        # Diagnostics must never alter scheduling or reviewer control flow.
        pass


def record_media_review_inspection_started(content_kind: str) -> None:
    _emit_diagnostic_event(
        "media_review_inspection_started",
        content_kind=content_kind,
    )


def record_media_review_inspection_finished(
    content_kind: str,
    candidate_count: int,
) -> None:
    _emit_diagnostic_event(
        "media_review_inspection_finished",
        content_kind=content_kind,
        candidate_count=candidate_count,
    )


def record_media_review_inspection_failed(
    content_kind: str,
    exc: Exception,
) -> None:
    _emit_diagnostic_event(
        "media_review_inspection_failed",
        content_kind=content_kind,
        error_type=type(exc).__name__,
    )


def diagnostic_session_snapshot() -> dict[str, object]:
    """Return counters/flags only; never expose card ids, tags, or deck names."""
    state = _active_incremento_session_state
    if state is None:
        return {
            "active": False,
            "selected_count": 0,
            "reviewed_count": 0,
            "window_size": 0,
            "auto_refill": False,
            "refill_pending": False,
            "closed": False,
        }
    return {
        "active": not bool(state.session_closed),
        "selected_count": len(state.selected_ids),
        "reviewed_count": len(state.reviewed_ids),
        "window_size": max(0, int(state.window_size or 0)),
        "auto_refill": bool(state.auto_refill_enabled),
        "refill_pending": bool(state.refill_retry_pending),
        "closed": bool(state.session_closed),
    }


def _record_session_count(card_type: str, tag: str | None, mode: str) -> None:
    """Track cards actually answered in the current Incremento session."""
    _session_counts["type"][card_type] = _session_counts["type"].get(card_type, 0) + 1
    _session_counts["mode"][mode] = _session_counts["mode"].get(mode, 0) + 1
    if tag is not None:
        _session_counts["tags"][tag] = _session_counts["tags"].get(tag, 0) + 1


def _ensure_filtered_decks_can_be_emptied(col, deck_ids) -> None:
    from .media_review import filtered_decks_with_zero_due_retries

    if filtered_decks_with_zero_due_retries(col, deck_ids):
        raise ValueError(t("backend_session_reminder_pending_zero"))


def _prepare_filtered_review_deck(
    selected_ids: list[int],
    *,
    deck_name: str,
    preserve_order: bool,
    reschedule: bool = True,
    select_deck: bool = True,
    col=None,
    return_result: bool = False,
    release_from_other_filtered_decks: bool = False,
    confirmed_filtered_deck_ids: frozenset[int] | None = None,
    retain_learning_dates: bool = False,
) -> int | _FilteredDeckBuildResult:
    collection = col if col is not None else mw.col
    changes = _empty_op_changes() if return_result else None
    normalized_ids: list[int] = []
    seen: set[int] = set()
    for raw in selected_ids or []:
        try:
            cid = int(raw)
        except Exception:
            continue
        if cid <= 0 or cid in seen:
            continue
        seen.add(cid)
        normalized_ids.append(cid)
    if not normalized_ids:
        raise ValueError(t('backend_session_invalid_ids'))

    existing = collection.decks.by_name(deck_name)
    if existing:
        if not existing.get("dyn"):
            raise RuntimeError(t("backend_session_normal_deck", deck=deck_name))
        did = existing["id"]
    else:
        did = None

    # A preview can outlive a deleted, buried or moved card. Resolve admission
    # in bounded batches before emptying or creating any filtered deck.
    from .media_review import reminder_home_due_is_zero

    candidate_rows = {}
    for start in range(0, len(normalized_ids), 900):
        batch = normalized_ids[start:start + 900]
        marks = ",".join("?" for _ in batch)
        for cid, current_deck, original_deck, due, original_due, queue in collection.db.all(
            f"SELECT id,did,odid,due,odue,queue FROM cards WHERE id IN ({marks})", *batch
        ):
            if queue >= 0:
                candidate_rows[cid] = (current_deck, original_deck, due, original_due)

    eligible = []
    reminder_skipped = []
    conflicting_deck_ids = set()
    for cid in normalized_ids:
        if cid not in candidate_rows:
            continue
        current_deck, original_deck, due, original_due = candidate_rows[cid]
        in_other_filtered = original_deck and current_deck != did
        if in_other_filtered and not release_from_other_filtered_decks:
            continue
        if not reschedule and reminder_home_due_is_zero(due, original_deck, original_due):
            reminder_skipped.append(cid)
            continue
        eligible.append(cid)
        if in_other_filtered:
            conflicting_deck_ids.add(current_deck)
    if not eligible:
        if return_result:
            return _FilteredDeckBuildResult(None, changes, [], reminder_skipped)
        if reminder_skipped:
            raise ValueError(tn("backend_session_reminder_skipped", len(reminder_skipped)))
        raise ValueError(t("backend_session_no_cards"))
    normalized_ids = eligible

    if confirmed_filtered_deck_ids is not None and conflicting_deck_ids - confirmed_filtered_deck_ids:
        raise ValueError(t("backend_session_filtered_decks_changed"))

    # Rebuilding empties the existing target under its current mode. A
    # Preview retry in that deck or a foreign deck can be an unrelated card.
    affected_decks = set(conflicting_deck_ids)
    if did is not None:
        affected_decks.add(did)
    _ensure_filtered_decks_can_be_emptied(collection, affected_decks)

    learning_due = {}
    if retain_learning_dates and did is not None:
        # Queue entries omit repeats beyond Anki's learn-ahead window. Look up
        # only this deck's learning queues before the rebuild resets their due.
        learning_due = dict(collection.db.all(
            "SELECT id, due FROM cards WHERE did = ? AND queue IN (1, 3) AND due >= 0",
            did,
        ))
        normalized_ids.extend(cid for cid in learning_due if cid not in seen)

    # One search node keeps large sessions below SQLite's expression limit.
    search = "cid:" + ",".join(str(cid) for cid in normalized_ids)

    for conflicting_deck_id in sorted(conflicting_deck_ids):
        current_deck = collection.decks.get(conflicting_deck_id)
        if current_deck and current_deck.get("dyn"):
            empty_result = collection.sched.empty_filtered_deck(
                conflicting_deck_id
            )
            if changes is not None:
                _merge_op_changes(changes, empty_result)

    if did is None:
        did = collection.decks.new_filtered(deck_name)

    fdu = collection.sched.get_or_create_filtered_deck(did)
    fdu.config.reschedule = bool(reschedule)
    del fdu.config.search_terms[:]
    fdu.config.search_terms.add(
        search=search,
        limit=len(normalized_ids),
        order=DYN_DUE if preserve_order else DYN_OLDEST,
    )
    # Anki's add/update operation atomically empties and rebuilds the target
    # filtered deck.  Calling empty_filtered_deck() first leaves the live
    # session empty if the update fails, while calling rebuild_filtered_deck()
    # afterwards performs the same rebuild twice.  The redundant second call
    # can be rejected by newer Anki backends while the reviewer is active.
    op = collection.sched.add_or_update_filtered_deck(fdu)
    if changes is not None:
        _merge_op_changes(changes, op)

    members = set(collection.db.list("SELECT id FROM cards WHERE did = ?", int(op.id)))
    admitted_ids = [cid for cid in normalized_ids if cid in members]
    if preserve_order or learning_due:
        # Anki uses negative filtered-deck positions. Positive positions on
        # review cards are calendar days and can make the queue disappear.
        position = -len(normalized_ids)
        cards_to_update = []
        for cid in (admitted_ids if preserve_order else learning_due.keys() & members):
            card = collection.get_card(cid)
            if cid in learning_due:
                new_due = learning_due[cid]
            elif card.odue:
                new_due = position
                position += 1
            else:
                # Zero is Anki's "no saved due" sentinel. On exit Anki keeps
                # this card's current due, so its original position must survive.
                continue
            if card.due != new_due:
                card.due = new_due
                cards_to_update.append(card)
        if cards_to_update:
            update_cards = getattr(collection, "update_cards", None)
            if callable(update_cards):
                try:
                    update_result = update_cards(cards_to_update, skip_undo_entry=True)
                except TypeError:
                    update_result = update_cards(cards_to_update)
                if changes is not None:
                    _merge_op_changes(changes, update_result)
            else:
                for card in cards_to_update:
                    try:
                        update_result = collection.update_card(card, skip_undo_entry=True)
                    except TypeError:
                        update_result = collection.update_card(card)
                    if changes is not None:
                        _merge_op_changes(changes, update_result)

    if select_deck and admitted_ids:
        collection.decks.select(op.id)
    if return_result:
        return _FilteredDeckBuildResult(int(op.id), changes, admitted_ids, reminder_skipped)
    return int(op.id)


def _empty_filtered_deck_by_name(
    deck_name: str,
    *,
    col=None,
    return_result: bool = False,
) -> bool | _FilteredDeckBuildResult:
    collection = col if col is not None else mw.col
    changes = _empty_op_changes() if return_result else None
    name = str(deck_name or "").strip()
    if not name:
        return _FilteredDeckBuildResult(None, changes) if return_result else False
    existing = collection.decks.by_name(name)
    if not existing or not existing.get("dyn"):
        return _FilteredDeckBuildResult(None, changes) if return_result else False
    _ensure_filtered_decks_can_be_emptied(collection, [existing["id"]])
    empty_result = collection.sched.empty_filtered_deck(existing["id"])
    if changes is not None:
        _merge_op_changes(changes, empty_result)
        return _FilteredDeckBuildResult(int(existing["id"]), changes)
    return True


def _sync_filtered_deck_by_name(
    deck_name: str,
    selected_ids: list[int],
    *,
    preserve_order: bool,
    col=None,
) -> bool:
    normalized_ids: list[int] = []
    seen: set[int] = set()
    for raw in selected_ids or []:
        try:
            cid = int(raw)
        except Exception:
            continue
        if cid <= 0 or cid in seen:
            continue
        seen.add(cid)
        normalized_ids.append(cid)

    if not normalized_ids:
        return bool(_empty_filtered_deck_by_name(deck_name, **_optional_col_kwargs(col)))

    _prepare_filtered_review_deck(
        normalized_ids,
        deck_name=deck_name,
        preserve_order=preserve_order,
        select_deck=False,
        **_optional_col_kwargs(col),
    )
    return True


def _session_deck_id_by_name(deck_name: str, *, col=None) -> int | None:
    collection = col if col is not None else mw.col
    name = str(deck_name or "").strip()
    if not name:
        return None
    existing = collection.decks.by_name(name)
    if not existing or not existing.get("dyn"):
        return None
    try:
        return int(existing["id"])
    except Exception:
        return None


def _queue_entry_card_id(entry) -> int | None:
    candidates = []
    if isinstance(entry, int):
        candidates.append(entry)
    for attr in ("id", "card_id", "cid"):
        candidates.append(getattr(entry, attr, None))

    nested_card = getattr(entry, "card", None)
    if nested_card is not None:
        if isinstance(nested_card, int):
            candidates.append(nested_card)
        for attr in ("id", "card_id", "cid"):
            candidates.append(getattr(nested_card, attr, None))

    for raw in candidates:
        try:
            cid = int(raw)
        except Exception:
            continue
        if cid > 0:
            return cid
    return None


def _queue_entry_matches_deck(entry, deck_id: int) -> bool:
    try:
        wanted = int(deck_id)
    except Exception:
        return True
    if wanted <= 0:
        return True

    seen_deck_metadata = False
    for raw in (
        getattr(entry, "did", None),
        getattr(entry, "deck_id", None),
        getattr(getattr(entry, "card", None), "did", None),
        getattr(getattr(entry, "card", None), "deck_id", None),
    ):
        try:
            did = int(raw)
        except Exception:
            continue
        if did <= 0:
            continue
        seen_deck_metadata = True
        if did == wanted:
            return True

    # When Anki omits deck metadata on a queue entry, keep the card rather than
    # accidentally hiding a real session card from refill accounting.
    return not seen_deck_metadata


def _live_filtered_queue_ids(
    deck_id: int,
    fetch_limit: int,
    *,
    scheduled_ids: set[int] | None = None,
    col=None,
) -> list[int]:
    collection = col if col is not None else mw.col
    try:
        queued = collection.sched.get_queued_cards(fetch_limit=fetch_limit)
    except TypeError:
        queued = collection.sched.get_queued_cards(fetch_limit)

    entries = getattr(queued, "cards", queued)
    ordered_ids: list[int] = []
    scheduled: set[int] = set()
    for raw in (scheduled_ids or set()):
        try:
            cid = int(raw)
        except Exception:
            continue
        if cid > 0:
            scheduled.add(cid)
    for entry in list(entries or []):
        cid = _queue_entry_card_id(entry)
        if cid is None:
            continue
        if scheduled:
            if cid in scheduled:
                ordered_ids.append(cid)
            continue
        if _queue_entry_matches_deck(entry, deck_id):
            ordered_ids.append(cid)
    return ordered_ids


def _has_duplicate_ordered_ids(ordered_ids: list[int]) -> bool:
    seen: set[int] = set()
    for raw in ordered_ids or []:
        try:
            cid = int(raw)
        except Exception:
            continue
        if cid <= 0:
            continue
        if cid in seen:
            return True
        seen.add(cid)
    return False


def _unreviewed_live_queue_ids(
    live_queue_ids: list[int],
    reviewed_ids: set[int],
) -> list[int]:
    reviewed: set[int] = set()
    for raw in reviewed_ids or set():
        try:
            cid = int(raw)
        except Exception:
            continue
        if cid > 0:
            reviewed.add(cid)
    if not reviewed:
        return list(live_queue_ids)
    return [cid for cid in live_queue_ids if cid not in reviewed]


def _live_queue_fetch_limit(state: _ActiveIncrementoSessionState) -> int:
    """Bound queue reads by cards actually admitted, not a huge requested cap."""
    selected_count = len(set(state.selected_ids or []))
    if selected_count <= 0:
        return max(20, min(max(0, int(state.window_size or 0)), 100))
    window_size = max(0, int(state.window_size or 0))
    active_capacity = min(selected_count, window_size) if window_size else selected_count
    return max(active_capacity * 3, active_capacity + 20)


def _snapshot_picker_state(picker) -> object:
    snapshot = getattr(picker, "snapshot", None)
    if callable(snapshot):
        return ("picker_snapshot", snapshot())
    return (
        "basic",
        {
            "selected_ids": list(getattr(picker, "selected_ids", []) or []),
            "picked_meta": copy.deepcopy(getattr(picker, "picked_meta", {}) or {}),
            "picked_ids": set(getattr(picker, "picked_ids", set()) or set()),
        },
    )


def _restore_picker_state(picker, snapshot: object) -> None:
    kind, payload = snapshot
    if kind == "picker_snapshot":
        restore = getattr(picker, "_restore_snapshot", None)
        if callable(restore):
            restore(payload)
            return
    if not isinstance(payload, dict):
        return
    selected_ids = list(payload.get("selected_ids") or [])
    picked_meta = copy.deepcopy(payload.get("picked_meta") or {})
    setattr(picker, "selected_ids", selected_ids)
    setattr(picker, "picked_meta", picked_meta)
    if hasattr(picker, "picked_ids"):
        picked_ids = payload.get("picked_ids")
        if isinstance(picked_ids, set):
            setattr(picker, "picked_ids", set(picked_ids))
        else:
            setattr(picker, "picked_ids", set(selected_ids))


def _rebuild_filtered_deck_with_exact_ids(
    deck_name: str,
    ordered_ids: list[int],
    preserve_order: bool,
    *,
    col=None,
    return_result: bool = False,
) -> bool | _FilteredDeckBuildResult:
    normalized_ids: list[int] = []
    for raw in ordered_ids or []:
        try:
            cid = int(raw)
        except Exception:
            continue
        if cid > 0:
            normalized_ids.append(cid)

    if not normalized_ids:
        kwargs = _optional_col_kwargs(col)
        if return_result:
            kwargs["return_result"] = True
        return _empty_filtered_deck_by_name(deck_name, **kwargs)

    if _has_duplicate_ordered_ids(normalized_ids):
        raise _DuplicateLiveQueueEntriesError(
            t('backend_session_duplicate_ids')
        )

    kwargs = _optional_col_kwargs(col)
    if return_result:
        kwargs["return_result"] = True
    result = _prepare_filtered_review_deck(
        normalized_ids,
        deck_name=deck_name,
        preserve_order=preserve_order,
        select_deck=False,
        retain_learning_dates=True,
        **kwargs,
    )
    return result if return_result else True


def _maybe_auto_refill_active_session(
    state: _ActiveIncrementoSessionState,
    *,
    col=None,
    return_result: bool = False,
    reading_plan: ReadingPlan | None = None,
) -> dict[str, list[int]] | _RefillOperationResult | None:
    def _result(
        live_ids: list[int],
        new_ids: list[int],
        changes=None,
        *,
        outcome: str = "other",
    ):
        if return_result:
            return _RefillOperationResult(
                changes=changes if changes is not None else _empty_op_changes(),
                live_queue_ids=list(live_ids),
                new_ids=list(new_ids),
                outcome=str(outcome or "other"),
            )
        return {"live_queue_ids": list(live_ids), "new_ids": list(new_ids)}

    if not state.auto_refill_enabled:
        return _result([], [], outcome="disabled") if return_result else None
    if state.session_closed:
        return _result([], [], outcome="closed")

    deck_id = _session_deck_id_by_name(
        state.session_deck_name,
        **_optional_col_kwargs(col),
    )
    if deck_id is None:
        return _result([], [], outcome="missing_deck") if return_result else None

    fetch_limit = _live_queue_fetch_limit(state)
    live_queue_ids = _live_filtered_queue_ids(
        deck_id,
        fetch_limit=fetch_limit,
        scheduled_ids=set(state.selected_ids),
        **_optional_col_kwargs(col),
    )
    if _has_duplicate_ordered_ids(live_queue_ids):
        return _result(live_queue_ids, [], outcome="duplicate_queue")

    picker = state.picker
    blocked_live_ids = set()
    if reading_plan is not None:
        picker.refresh_reading_plan(reading_plan, col=col if col is not None else mw.col)
        blocked_live_ids = picker.reading_plan_excluded.intersection(live_queue_ids)
    retained_live_ids = [cid for cid in live_queue_ids if cid not in blocked_live_ids]

    # Answered new cards often remain in Anki's queue as learning/relearning
    # repeats. Keep them in the filtered deck, but do not let them occupy the
    # live window reserved for not-yet-answered session cards.
    unreviewed_live_queue_ids = _unreviewed_live_queue_ids(
        retained_live_ids,
        state.reviewed_ids,
    )
    if len(unreviewed_live_queue_ids) >= state.window_size and not blocked_live_ids:
        return _result(live_queue_ids, [], outcome="window_full")

    missing = max(0, state.window_size - len(unreviewed_live_queue_ids))
    picker_snapshot = _snapshot_picker_state(picker)
    try:
        unreviewed_blocked = blocked_live_ids - state.reviewed_ids
        if unreviewed_blocked:
            picker.discard_unavailable(unreviewed_blocked, temporary=True)
        new_ids = picker.pick_for_refill(
            len(picker.selected_ids) + missing, deck_id=deck_id, col=col if col is not None else mw.col,
        ) if missing else []
        if not new_ids and not blocked_live_ids:
            return _result(live_queue_ids, [], outcome="exhausted")
        if state.session_closed:
            _restore_picker_state(state.picker, picker_snapshot)
            return _result(live_queue_ids, [], outcome="closed")
        rebuild_result = _rebuild_filtered_deck_with_exact_ids(
            state.session_deck_name,
            retained_live_ids + new_ids,
            preserve_order=state.preserve_order,
            return_result=True,
            **_optional_col_kwargs(col),
        )
    except Exception:
        _restore_picker_state(state.picker, picker_snapshot)
        raise
    admitted = set(rebuild_result.admitted_ids)
    unavailable = set(new_ids) - admitted
    if unavailable:
        state.picker.discard_unavailable(unavailable)
    new_ids = [cid for cid in new_ids if cid in admitted]
    state.selected_ids = list(state.picker.selected_ids)
    state.picked_meta = copy.deepcopy(state.picker.picked_meta)
    changes = getattr(rebuild_result, "changes", None) if return_result else None
    return _result(live_queue_ids, new_ids, changes, outcome="added" if new_ids else "exhausted")


def _schedule_deferred_auto_refill(
    state: _ActiveIncrementoSessionState,
    *,
    reason: str,
) -> None:
    if not state.auto_refill_enabled:
        _emit_diagnostic_event(
            "incremento_session_refill_skipped",
            reason="disabled",
        )
        return
    if state.session_closed:
        _emit_diagnostic_event(
            "incremento_session_refill_skipped",
            reason="closed",
        )
        return
    if state.refill_retry_pending:
        _emit_diagnostic_event(
            "incremento_session_refill_skipped",
            reason="already_pending",
        )
        return
    state.refill_retry_pending = True
    diagnostic_reason = "card_answered" if reason == "card-answered" else "other"
    _emit_diagnostic_event(
        "incremento_session_refill_requested",
        reason=diagnostic_reason,
    )

    def _run() -> None:
        if state.session_closed:
            state.refill_retry_pending = False
            _emit_diagnostic_event(
                "incremento_session_refill_finished",
                live_count=0,
                added_count=0,
                outcome="closed",
            )
            return

        def _op(col):
            result = _maybe_auto_refill_active_session(
                state,
                col=col,
                return_result=True,
                reading_plan=reading_plan,
            )
            if result.outcome not in {"closed", "missing_deck"} and state.deck_id is not None:
                _save_incremento_checkpoint(
                    col, state.deck_id, state.cfg, state.picker, state.reviewed_ids,
                    counts=counts, times=times,
                )
            return result

        def _success(result) -> None:
            state.refill_retry_pending = False
            _emit_diagnostic_event(
                "incremento_session_refill_finished",
                live_count=len(list(getattr(result, "live_queue_ids", []) or [])),
                added_count=len(list(getattr(result, "new_ids", []) or [])),
                outcome=str(getattr(result, "outcome", "other") or "other"),
            )
            if bool(getattr(state.cfg, "show_debug", False)):
                print(f"[Incremento] deferred auto-refill ({reason}): {result}")

        def _failure(exc: Exception) -> None:
            state.refill_retry_pending = False
            _emit_diagnostic_event(
                "incremento_session_refill_failed",
                reason=diagnostic_reason,
                error_type=type(exc).__name__,
            )
            print(f"[Incremento] deferred auto-refill error ({reason}): {exc}")

        try:
            counts = copy.deepcopy(_session_counts)
            times = copy.deepcopy(_session_times)
            profile = getattr(state.picker, "profile", None)
            reading_plan = (reading_plan_from_config(load_addon_config(mw.addonManager, _ADDON_PKG), profile)
                            if profile else None)
            # The deferred advance reloads the review queue after the mutation.
            _run_collection_operation(
                parent=mw,
                op=_op,
                success=_success,
                failure=_failure,
                initiator=getattr(mw, "reviewer", None),
            )
        except Exception as exc:
            _failure(exc)

    QTimer.singleShot(0, _run)


def _defer_next_card_until_refill_finishes(
    state: _ActiveIncrementoSessionState,
    reviewer,
) -> bool:
    """Do not show the next card while refill may rebuild its filtered deck."""
    if reviewer is None or not state.auto_refill_enabled:
        return False

    review_run = state.review_run

    def _replacement_factory(original_next, restore):
        def _wait_then_continue() -> None:
            if state.session_closed or state.review_run != review_run:
                return
            if state.refill_retry_pending:
                QTimer.singleShot(25, _wait_then_continue)
                return
            if str(getattr(mw, "state", "review") or "") != "review":
                return
            original_next()

        def _deferred_next() -> None:
            restore()
            state.restore_next_card = None
            QTimer.singleShot(0, _wait_then_continue)

        def _cancel() -> None:
            if getattr(reviewer, "nextCard", None) is _deferred_next:
                restore()

        state.restore_next_card = _cancel
        return _deferred_next

    return install_one_shot_next_card_override(
        reviewer,
        _replacement_factory,
    )


def _session_review_seconds(state: _ActiveIncrementoSessionState, cid: int, now: float) -> float:
    measured = state.measured_review_seconds.get(cid)
    if measured is not None:
        return measured
    timing = state.question_started_at.get(cid)
    if timing is None:
        return 0.0
    started, limit = timing
    return min(limit, max(0.0, now - started))


def _session_review_result(cid: int, meta: dict, seconds: float):
    return types.SimpleNamespace(
        card=cid,
        card_type=meta["card_type"],
        tag=None if meta["tag"] == NO_TAGS_KEY else meta["tag"],
        mode=meta["mode"],
        review_seconds=seconds,
    )


def flush_active_document_review_time() -> None:
    """Save new focused time for the current PDF or EPUB before loading Statistics."""
    global _session_times

    state = _active_incremento_session_state
    if state is None or state.session_closed or mw.state != "review":
        return
    cid = state.last_shown_cid
    card = getattr(mw.reviewer, "card", None)
    if cid is None or cid != getattr(card, "id", None) or cid in state.reviewed_ids:
        return
    meta = state.picked_meta.get(cid)
    if meta is None or meta["card_type"] not in {"pdf", "epub"}:
        return

    total = _session_review_seconds(state, cid, study_clock.elapsed())
    seconds = total - state.recorded_review_seconds.get(cid, 0.0)
    if seconds <= 0:
        return
    try:
        state.stats.record_time_only(_session_review_result(cid, meta, seconds), seconds)
    except Exception:
        # Keep Statistics available and retry this interval on the next save.
        return
    state.recorded_review_seconds[cid] = total
    _session_times = copy.deepcopy(state.stats.session_time)


def _record_incremento_answer(
    state: _ActiveIncrementoSessionState,
    card,
) -> None:
    global _session_times

    cid = card.id
    if cid not in state.picked_meta and cid in state.selected_ids:
        # Older decks know their members but did not save per-card picker metadata.
        state.reviewed_ids.add(cid)
        state.question_started_at.pop(cid, None)
        state.measured_review_seconds.pop(cid, None)
        return
    if cid in state.picked_meta and cid not in state.reviewed_ids:
        state.reviewed_ids.add(cid)
        total = _session_review_seconds(state, cid, study_clock.elapsed())
        seconds = max(0.0, total - state.recorded_review_seconds.pop(cid, 0.0))
        state.question_started_at.pop(cid, None)
        state.measured_review_seconds.pop(cid, None)
        result = _session_review_result(cid, state.picked_meta[cid], seconds)
        if study_clock.focused:
            state.stats.record(result, state.cfg.scheduler_scope)
            _record_session_count(result.card_type, result.tag, result.mode)
        elif seconds > 0:
            state.stats.record_time_only(result, seconds)
        _session_times = copy.deepcopy(state.stats.session_time)

    return None


def _flush_unanswered_time_for_state(state: _ActiveIncrementoSessionState) -> None:
    global _session_times
    if state.session_closed:
        return
    state.session_closed = True

    now = study_clock.elapsed()
    pending_ids = dict.fromkeys((*state.measured_review_seconds, *state.question_started_at))
    for cid in pending_ids:
        if cid in state.reviewed_ids or cid not in state.picked_meta:
            continue
        total = _session_review_seconds(state, cid, now)
        seconds = total - state.recorded_review_seconds.get(cid, 0.0)
        if seconds > 0:
            result = _session_review_result(cid, state.picked_meta[cid], seconds)
            state.stats.record_time_only(result, seconds)
            state.recorded_review_seconds[cid] = total

    _session_times = copy.deepcopy(state.stats.session_time)


def _normalize_explicit_review_ids(selected_ids) -> list[int]:
    normalized_ids: list[int] = []
    seen: set[int] = set()
    for cid in selected_ids or []:
        try:
            value = int(cid)
        except Exception:
            continue
        if value <= 0 or value in seen:
            continue
        seen.add(value)
        normalized_ids.append(value)
    return normalized_ids


def _register_explicit_review_finished_callback(
    on_finished,
    *,
    diagnostic_source: str = "other",
    diagnostic_content_kind: str = "other",
) -> None:

    finished = False
    profile, collection = _active_profile(), getattr(mw, "col", None)

    def _finish_once() -> None:
        nonlocal finished
        if finished:
            return
        finished = True
        for hook_list, fn in (
            (gui_hooks.reviewer_will_end, _on_reviewer_end),
            (gui_hooks.state_did_change, _on_state_did_change),
        ):
            try:
                hook_list.remove(fn)
            except ValueError:
                pass
        if _active_profile() != profile or getattr(mw, "col", None) is not collection:
            return
        _emit_diagnostic_event(
            "explicit_review_ended",
            source=diagnostic_source,
            content_kind=diagnostic_content_kind,
        )
        if on_finished is None:
            return
        try:
            on_finished()
        except Exception as e:
            _emit_diagnostic_event(
                "explicit_review_failed",
                source=diagnostic_source,
                content_kind=diagnostic_content_kind,
                stage="review",
                error_type=type(e).__name__,
            )
            print(f"[Incremento] explicit review finish callback error: {e}")

    def _on_reviewer_end() -> None:
        _finish_once()

    def _on_state_did_change(new_state: str, old_state: str) -> None:
        if old_state == "review" and new_state != "review":
            _finish_once()

    gui_hooks.reviewer_will_end.append(_on_reviewer_end)
    gui_hooks.state_did_change.append(_on_state_did_change)


def start_explicit_review(
    selected_ids: list[int],
    *,
    deck_name: str = INCREMENTO_DECK,
    preserve_order: bool = True,
    empty_message: str | None = None,
    on_finished=None,
    diagnostic_source: str = "selected_cards",
    diagnostic_content_kind: str = "other",
) -> bool:
    if empty_message is None:
        empty_message = t("backend_session_empty_review")
    normalized_ids = _normalize_explicit_review_ids(selected_ids)
    _emit_diagnostic_event(
        "explicit_review_requested",
        source=diagnostic_source,
        content_kind=diagnostic_content_kind,
        requested_count=len(normalized_ids),
        preserve_order=bool(preserve_order),
    )

    if not normalized_ids:
        _emit_diagnostic_event(
            "explicit_review_build_finished",
            source=diagnostic_source,
            content_kind=diagnostic_content_kind,
            requested_count=0,
            selected_count=0,
            unavailable_count=0,
        )
        if empty_message:
            showInfo(empty_message)
        return False

    try:
        _emit_diagnostic_event(
            "explicit_review_build_started",
            source=diagnostic_source,
            content_kind=diagnostic_content_kind,
        )
        deck_result = _prepare_filtered_review_deck(
            normalized_ids,
            deck_name=deck_name,
            preserve_order=preserve_order,
            select_deck=True,
            return_result=True,
        )
    except Exception as e:
        _emit_diagnostic_event(
            "explicit_review_failed",
            source=diagnostic_source,
            content_kind=diagnostic_content_kind,
            stage="deck_build",
            error_type=type(e).__name__,
        )
        showInfo(str(e))
        return False

    admitted_count = len(deck_result.admitted_ids)
    unavailable_count = len(normalized_ids) - admitted_count
    _emit_diagnostic_event(
        "explicit_review_build_finished",
        source=diagnostic_source,
        content_kind=diagnostic_content_kind,
        requested_count=len(normalized_ids),
        selected_count=admitted_count,
        unavailable_count=unavailable_count,
    )
    if not admitted_count:
        if empty_message:
            showInfo(empty_message)
        return False
    if unavailable_count:
        showInfo(tn("backend_session_unavailable_partial", unavailable_count))
    try:
        mw.moveToState("review")
    except Exception as exc:
        _emit_diagnostic_event(
            "explicit_review_failed",
            source=diagnostic_source,
            content_kind=diagnostic_content_kind,
            stage="activation",
            error_type=type(exc).__name__,
        )
        showInfo(t("backend_session_enter_failed", error=exc))
        return False
    _register_explicit_review_finished_callback(
        on_finished,
        diagnostic_source=diagnostic_source,
        diagnostic_content_kind=diagnostic_content_kind,
    )
    _emit_diagnostic_event(
        "explicit_review_started",
        source=diagnostic_source,
        content_kind=diagnostic_content_kind,
        selected_count=admitted_count,
    )
    return True


def start_explicit_review_from_selector(
    select_ids,
    *,
    deck_name: str = INCREMENTO_DECK,
    preserve_order: bool = True,
    reschedule: bool = True,
    empty_message: str | None = None,
    error_message: str | None = None,
    on_finished=None,
    diagnostic_source: str = "selected_cards",
    diagnostic_content_kind: str = "other",
    diagnostic_media_order: str | None = None,
    diagnostic_media_card_kind: str | None = None,
    diagnostic_media_tree_scope: str | None = None,
    diagnostic_media_range: str | None = None,
    diagnostic_media_state: str | None = None,
    diagnostic_limit: int | None = None,
    release_from_other_filtered_decks: bool = False,
    confirmed_filtered_deck_ids: frozenset[int] | None = None,
) -> bool:
    """Resolve and build an explicit review in a background collection operation."""
    if empty_message is None:
        empty_message = t("backend_session_empty_review")
    if error_message is None:
        error_message = t("backend_session_start_error")
    if not callable(select_ids):
        _emit_diagnostic_event(
            "explicit_review_failed",
            source=diagnostic_source,
            content_kind=diagnostic_content_kind,
            stage="selection",
            error_type="TypeError",
        )
        showInfo(t("backend_session_missing_selector", error_message=error_message))
        return False

    profile = _active_profile()
    collection = getattr(mw, "col", None)
    if collection is None:
        return False

    def is_current() -> bool:
        return _active_profile() == profile and getattr(mw, "col", None) is collection

    request_fields = {
        "source": diagnostic_source,
        "content_kind": diagnostic_content_kind,
        "requested_count": 0,
        "preserve_order": bool(preserve_order),
    }
    for key, value in (
        ("media_order", diagnostic_media_order),
        ("media_card_kind", diagnostic_media_card_kind),
        ("media_tree_scope", diagnostic_media_tree_scope),
        ("media_range", diagnostic_media_range),
        ("media_state", diagnostic_media_state),
        ("limit", diagnostic_limit),
    ):
        if value is not None:
            request_fields[key] = value
    _emit_diagnostic_event("explicit_review_requested", **request_fields)
    failure_stage = {"value": "selection"}

    def _build(col) -> _ExplicitReviewOperationResult:
        if col is not collection or not is_current():
            raise CancelledError()
        failure_stage["value"] = "selection"
        _emit_diagnostic_event(
            "explicit_review_build_started",
            source=diagnostic_source,
            content_kind=diagnostic_content_kind,
        )
        selection = select_ids(col)
        if not is_current():
            raise CancelledError()
        if not isinstance(selection, ExplicitReviewSelection):
            selection = ExplicitReviewSelection(card_ids=selection)
        normalized_ids = _normalize_explicit_review_ids(selection.card_ids)
        if not normalized_ids:
            _emit_diagnostic_event(
                "explicit_review_build_finished",
                source=diagnostic_source,
                content_kind=diagnostic_content_kind,
                requested_count=0,
                selected_count=0,
                unavailable_count=0,
            )
            return _ExplicitReviewOperationResult(
                changes=_empty_op_changes(),
                requested_ids=[],
                selected_ids=[],
                unavailable_ids=[],
                deck_id=None,
                selection_notice=selection.notice,
            )
        failure_stage["value"] = "deck_build"
        prepare_kwargs = {
            "deck_name": deck_name,
            "preserve_order": preserve_order,
            "reschedule": reschedule,
            "select_deck": False,
            "col": col,
            "return_result": True,
        }
        if release_from_other_filtered_decks:
            prepare_kwargs["release_from_other_filtered_decks"] = True
            prepare_kwargs["confirmed_filtered_deck_ids"] = confirmed_filtered_deck_ids
        deck_result = _prepare_filtered_review_deck(normalized_ids, **prepare_kwargs)
        included_ids = deck_result.admitted_ids
        included_id_set = set(included_ids)
        unavailable_ids = [
            card_id for card_id in normalized_ids if card_id not in included_id_set
        ]
        if included_ids:
            col.decks.select(int(deck_result.deck_id))
        _emit_diagnostic_event(
            "explicit_review_build_finished",
            source=diagnostic_source,
            content_kind=diagnostic_content_kind,
            requested_count=len(normalized_ids),
            selected_count=len(included_ids),
            unavailable_count=len(unavailable_ids),
        )
        return _ExplicitReviewOperationResult(
            changes=deck_result.changes,
            requested_ids=normalized_ids,
            selected_ids=included_ids,
            unavailable_ids=unavailable_ids,
            deck_id=deck_result.deck_id,
            reminder_skipped_ids=deck_result.reminder_skipped_ids,
            selection_notice=selection.notice,
        )

    def _finish_success(result: _ExplicitReviewOperationResult) -> None:
        messages = [result.selection_notice] if result.selection_notice else []
        if result.reminder_skipped_ids:
            messages.append(tn("backend_session_reminder_skipped", len(result.reminder_skipped_ids)))
        unavailable_count = len(result.unavailable_ids) - len(result.reminder_skipped_ids)
        if not result.selected_ids or result.deck_id is None:
            if empty_message:
                messages.insert(0, empty_message)
            if unavailable_count:
                messages.append(tn("backend_session_unavailable_linked", unavailable_count))
            if messages:
                showInfo("\n\n".join(messages))
            return
        if unavailable_count:
            messages.append(tn("backend_session_unavailable_partial", unavailable_count))
        if messages:
            showInfo("\n\n".join(messages))
        if not is_current():
            return
        try:
            mw.moveToState("review")
        except Exception as exc:
            _emit_diagnostic_event(
                "explicit_review_failed",
                source=diagnostic_source,
                content_kind=diagnostic_content_kind,
                stage="activation",
                error_type=type(exc).__name__,
            )
            showInfo(f"{error_message}:\n{exc}")
            return
        if not is_current():
            return
        _register_explicit_review_finished_callback(
            on_finished,
            diagnostic_source=diagnostic_source,
            diagnostic_content_kind=diagnostic_content_kind,
        )
        _emit_diagnostic_event(
            "explicit_review_started",
            source=diagnostic_source,
            content_kind=diagnostic_content_kind,
            selected_count=len(result.selected_ids),
        )

    def _success(result: _ExplicitReviewOperationResult) -> None:
        _defer_profile_ui_action(profile, lambda: _finish_success(result), collection=collection)

    def _failure(exc: Exception) -> None:
        if not is_current() or isinstance(exc, CancelledError):
            return
        _emit_diagnostic_event(
            "explicit_review_failed",
            source=diagnostic_source,
            content_kind=diagnostic_content_kind,
            stage=str(failure_stage.get("value") or "other"),
            error_type=type(exc).__name__,
        )
        _defer_profile_ui_action(
            profile,
            lambda: showInfo(f"{error_message}:\n{exc}"), collection=collection,
        )

    try:
        _run_collection_operation(
            parent=mw,
            op=_build,
            success=_success,
            failure=_failure,
            initiator=select_ids,
        )
    except Exception as exc:
        _failure(exc)
        return False
    return True


def start_quick_open_review(card_id: int) -> bool:
    try:
        normalized_id = int(card_id)
    except Exception:
        showInfo(t('backend_session_no_selected'))
        return False

    if normalized_id <= 0:
        showInfo(t('backend_session_no_selected'))
        return False

    return start_explicit_review(
        [normalized_id],
        deck_name=INCREMENTO_QUICK_OPEN_REVIEW_DECK,
        preserve_order=True,
        empty_message=t('backend_session_no_selected'),
        diagnostic_source="quick_open",
    )


def _show_scheduled_debug(
    selected_ids: list[int],
    picked_meta: dict[int, dict],
    branch_scope: dict | None,
) -> None:
    callback = _session_debug_callback
    if callback is not None:
        callback(selected_ids, picked_meta, branch_scope)


def _activate_incremento_session(
    result: _SessionBuildOperationResult,
    *,
    cfg,
    branch_scope: dict | None,
    session_deck_name: str,
) -> None:
    global _active_incremento_session_state, _paused_incremento_session, _session_counts, _session_times

    # Selection counts are scheduler bookkeeping. The public session counts
    # intentionally track cards actually answered by the reviewer.
    _session_counts = _empty()
    _session_times = copy.deepcopy(result.session_time_snapshot)

    if not result.selected_ids:
        _emit_diagnostic_event(
            "incremento_session_not_started",
            reason="no_cards",
        )
        branch_title = str((branch_scope or {}).get("root_title") or "").strip()
        if branch_title:
            showInfo(t("backend_session_branch_empty", title=branch_title))
        else:
            showInfo(t('backend_session_no_cards'))
        return

    if bool(getattr(cfg, "show_debug", False)):
        _show_scheduled_debug(result.selected_ids, result.picked_meta, branch_scope)

    state = _ActiveIncrementoSessionState(
        cfg=cfg,
        stats=result.stats,
        picker=result.picker,
        session_deck_name=session_deck_name,
        window_size=max(0, int(cfg.session_card_count or 0)),
        preserve_order=bool(cfg.preserve_order),
        picked_meta=copy.deepcopy(result.picked_meta),
        selected_ids=list(result.selected_ids),
        auto_refill_enabled=bool(getattr(cfg, "auto_refill_session", False)),
        deck_id=result.deck_id,
    )
    _active_incremento_session_state = state
    _paused_incremento_session = None
    collection = getattr(mw, "col", None)
    _emit_diagnostic_event(
        "incremento_session_phase",
        phase="activation_started",
        selected_count=len(state.selected_ids),
    )
    remove_hooks, mark_entered_review = _attach_incremento_session_hooks(state, collection)
    try:
        mw.moveToState("review")
        QTimer.singleShot(0, mark_entered_review)
    except Exception as exc:
        state.session_closed = True
        remove_hooks()
        if _active_incremento_session_state is state:
            _active_incremento_session_state = None
        _emit_diagnostic_event(
            "incremento_session_activation_failed",
            error_type=type(exc).__name__,
        )
        showInfo(t("backend_session_enter_incremento_failed", error=exc))


def _attach_incremento_session_hooks(state: _ActiveIncrementoSessionState, collection):
    deck_id = state.deck_id
    entered_review = False

    def _mark_entered_review() -> None:
        nonlocal entered_review
        if entered_review or state.session_closed:
            return
        if str(getattr(mw, "state", "") or "") != "review":
            return
        entered_review = True
        _emit_diagnostic_event(
            "incremento_session_phase",
            phase="entered_review",
            selected_count=len(state.selected_ids),
        )
        _emit_diagnostic_event(
            "incremento_session_started",
            selected_count=len(state.selected_ids),
            window_size=state.window_size,
            auto_refill=state.auto_refill_enabled,
            preserve_order=state.preserve_order,
        )

    def _on_card_shown(card) -> None:
        try:
            state.last_shown_cid = card.id
            # A redisplayed question still has only the unused part of its time limit.
            recorded = state.recorded_review_seconds.get(card.id, 0.0)
            state.question_started_at[card.id] = (study_clock.elapsed() - recorded, review_time_limit(card))
        except Exception:
            pass

    def _on_answer_shown(card) -> None:
        """Freeze duration at answer reveal (question -> answer shown)."""
        try:
            cid = card.id
            if cid in state.measured_review_seconds:
                return
            if cid in state.question_started_at:
                state.measured_review_seconds[cid] = _session_review_seconds(state, cid, study_clock.elapsed())
        except Exception:
            pass

    def _on_card_answered(reviewer, card, ease: int) -> None:
        try:
            _record_incremento_answer(state, card)
        except Exception as e:
            _emit_diagnostic_event(
                "incremento_session_answer_tracking_failed",
                error_type=type(e).__name__,
            )
            print(f"[Incremento] _on_card_answered error: {e}")
        _emit_diagnostic_event(
            "incremento_session_card_answered",
            rating=ease,
            reviewed_count=len(state.reviewed_ids),
            selected_count=len(state.selected_ids),
        )
        if state.auto_refill_enabled:
            if _defer_next_card_until_refill_finishes(state, reviewer):
                _schedule_deferred_auto_refill(state, reason="card-answered")
            else:
                _emit_diagnostic_event(
                    "incremento_session_refill_skipped",
                    reason="advance_not_deferred",
                )
                print("[Incremento] auto-refill skipped: reviewer advance could not be deferred")

    # Attach only for the lifetime of a reviewer visit.
    def _attach_session_hooks() -> None:
        gui_hooks.reviewer_did_show_question.append(_on_card_shown)
        gui_hooks.reviewer_did_show_answer.append(_on_answer_shown)
        gui_hooks.reviewer_did_answer_card.append(_on_card_answered)
        gui_hooks.reviewer_will_end.append(_on_reviewer_end)
        gui_hooks.state_did_change.append(_on_state_did_change)

    def _remove_session_hooks() -> None:
        for hook_list, fn in (
            (gui_hooks.reviewer_will_end, _on_reviewer_end),
            (gui_hooks.state_did_change, _on_state_did_change),
            (gui_hooks.reviewer_did_show_question, _on_card_shown),
            (gui_hooks.reviewer_did_show_answer, _on_answer_shown),
            (gui_hooks.reviewer_did_answer_card, _on_card_answered),
        ):
            try:
                hook_list.remove(fn)
            except ValueError:
                pass

    def _on_reviewer_end() -> None:
        global _active_incremento_session_state, _paused_incremento_session
        try:
            _flush_unanswered_time_for_state(state)
        except Exception as e:
            _emit_diagnostic_event(
                "incremento_session_exit_tracking_failed",
                error_type=type(e).__name__,
            )
            print(f"[Incremento] _on_reviewer_end time-only stats error: {e}")

        _emit_diagnostic_event(
            "incremento_session_ended",
            reviewed_count=len(state.reviewed_ids),
            selected_count=len(state.selected_ids),
            refill_pending=bool(state.refill_retry_pending),
        )

        _remove_session_hooks()
        if state.restore_next_card is not None:
            state.restore_next_card()
            state.restore_next_card = None

        # Anki already returns completed cards to their home decks and keeps
        # unfinished learning/relearning cards in the filtered deck. Rebuilding
        # here would perform collection work inside reviewer_will_end, block the
        # UI, and race any auto-refill operation still finishing in the
        # background. Leave Anki's live filtered-deck queue untouched.
        if _active_incremento_session_state is state:
            _active_incremento_session_state = None
            if state.auto_refill_enabled and collection is not None and deck_id is not None:
                _paused_incremento_session = (collection, deck_id, _resume)

    def _on_state_did_change(new_state: str, old_state: str) -> None:
        if new_state == "review" and old_state != "review":
            _mark_entered_review()
        if old_state == "review" and new_state != "review":
            _on_reviewer_end()

    def _resume(transition: int) -> None:
        if collection.decks.name_if_exists(deck_id) != state.session_deck_name:
            return

        def _replacement_factory(original_next, restore):
            def _wait_then_continue() -> None:
                global _active_incremento_session_state, _paused_incremento_session
                if transition != _review_transition or getattr(mw, "col", None) is not collection:
                    return
                if state.refill_retry_pending:
                    QTimer.singleShot(25, _wait_then_continue)
                    return
                if _active_incremento_session_state is not state:
                    paused = _paused_incremento_session
                    if paused is None or paused[2] is not _resume or collection.decks.selected() != deck_id:
                        original_next()
                        return
                    _paused_incremento_session = None
                    _active_incremento_session_state = state
                    state.review_run += 1
                    state.session_closed = False
                    state.last_shown_cid = None
                    state.question_started_at.clear()
                    state.measured_review_seconds.clear()
                    _attach_session_hooks()
                    _schedule_deferred_auto_refill(state, reason="session-resumed")
                    QTimer.singleShot(0, _wait_then_continue)
                    return
                original_next()

            def _deferred_next() -> None:
                restore()
                QTimer.singleShot(0, _wait_then_continue)

            return _deferred_next

        install_one_shot_next_card_override(mw.reviewer, _replacement_factory)

    _attach_session_hooks()
    return _remove_session_hooks, _mark_entered_review


def _save_incremento_checkpoint(col, deck_id, cfg, picker, reviewed_ids, *, counts, times) -> None:
    profile = getattr(picker, "profile", None)
    if not profile or not isinstance(cfg, SchedulerConfig):
        return
    try:
        deck = col.decks.get(deck_id, default=False)
        if not deck or not deck.get("dyn"):
            return
        checkpoint = {
            "deck_name": deck["name"],
            "terms": deck["terms"],
            "config": asdict(cfg),
        }
        if cfg.auto_refill_session:
            checkpoint.update(
                branch_scope=picker.branch_scope,
                picker=asdict(picker.snapshot()),
                reviewed_ids=sorted(reviewed_ids),
                counts=counts,
                times=times,
            )
        save_session_checkpoint(_ADDON_DIR, profile, deck_id, checkpoint)
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(f"[Incremento] Could not save session checkpoint ({type(exc).__name__})")


def _restore_incremento_checkpoint(col, deck_id: int, name: str, profile: str, config: dict):
    deck = col.decks.get(deck_id, default=False)
    if not deck or deck.get("name") != name or not deck.get("dyn") or not deck.get("resched"):
        return None

    terms = deck.get("terms") or []
    checkpoint = load_session_checkpoint(_ADDON_DIR, profile, deck_id)
    if checkpoint is None:
        # Older Incremento decks use a single exact-ID term. Use the matching
        # saved preset, or the last saved setup for the unnamed deck.
        if len(terms) != 1 or not re.fullmatch(r"cid:[0-9]+(?:,[0-9]+)*", terms[0][0]):
            return None
        if name == INCREMENTO_DECK:
            settings = config.get("dialog") or {}
        else:
            preset = name[len(INCREMENTO_DECK) + 2:-1]
            settings = config.get("scheduler_presets", {}).get(preset, {})
        cfg = _config_from_dialog_dict(settings)
        cfg.day_end_time = configured_day_end_time(config)
        cfg.priority_lower_is_more_important = config.get("priority_lower_is_more_important", True)
        if not cfg.auto_refill_session:
            return None
        checkpoint = {"picker": {"selected_ids": [int(cid) for cid in terms[0][0][4:].split(",")]}}
    else:
        if checkpoint.get("deck_name") != name or checkpoint.get("terms") != terms:
            return None
        cfg = SchedulerConfig(**checkpoint["config"])
        if cfg.auto_refill_session is not True or not 1 <= cfg.session_card_count <= MAX_SESSION_CARD_COUNT:
            return None

    snapshot = checkpoint["picker"]
    picker = SessionPicker(
        cfg, _ADDON_DIR, col=col, profile=profile, session_deck_name=name,
        snapshot=snapshot, branch_scope=checkpoint.get("branch_scope"),
        topic_classifier=resolve_topic_card_classifier(config, scheduler_config=cfg),
        reading_plan=reading_plan_from_config(config, profile),
    )
    saved_times = checkpoint.get("times")
    if saved_times:
        picker.stats.session_time = saved_times
    state = _ActiveIncrementoSessionState(
        cfg=cfg, stats=picker.stats, picker=picker, session_deck_name=name,
        window_size=cfg.session_card_count, preserve_order=cfg.preserve_order,
        picked_meta=copy.deepcopy(picker.picked_meta), selected_ids=list(snapshot["selected_ids"]),
        reviewed_ids=set(checkpoint.get("reviewed_ids", [])), auto_refill_enabled=True, deck_id=deck_id,
    )
    return state, checkpoint.get("counts") or _empty()


def _resume_saved_incremento_session(collection, deck_id: int, name: str, transition: int) -> None:
    profile = _active_profile()
    reviewer = mw.reviewer

    def _is_current() -> bool:
        return _review_transition == transition and getattr(mw, "col", None) is collection

    def _replacement_factory(original_next, restore):
        def _success(recovered) -> None:
            global _active_incremento_session_state, _paused_incremento_session, _session_counts, _session_times
            if not _is_current():
                return
            if recovered is None or collection.decks.selected() != deck_id:
                original_next()
                return
            state, _session_counts = recovered
            _session_times = copy.deepcopy(state.stats.session_time)
            _active_incremento_session_state = state
            _paused_incremento_session = None
            _, mark_entered_review = _attach_incremento_session_hooks(state, collection)
            mark_entered_review()
            if _defer_next_card_until_refill_finishes(state, reviewer):
                _schedule_deferred_auto_refill(state, reason="session-resumed")
                reviewer.nextCard()
            else:
                original_next()

        def _failure(exc) -> None:
            print(f"[Incremento] Could not restore session checkpoint ({type(exc).__name__})")
            _success(None)

        def _run() -> None:
            if not _is_current():
                return
            try:
                config = load_addon_config(mw.addonManager, _ADDON_PKG)
                _run_collection_query(
                    parent=mw,
                    op=lambda col: _restore_incremento_checkpoint(col, deck_id, name, profile, config)
                    if col is collection else None,
                    success=_success, failure=_failure,
                )
            except Exception as exc:
                _failure(exc)

        def _deferred_next() -> None:
            restore()
            QTimer.singleShot(0, _run)

        return _deferred_next

    install_one_shot_next_card_override(reviewer, _replacement_factory)


def learnFunction(
    *,
    branch_scope: dict | None = None,
    dialog_factory=None,
    dispose_dialog=None,
    dialog_saves_on_accept: bool = False,
) -> None:
    """Configure and start a session using a frontend-supplied dialog factory."""
    try:
        release_expired_timed_postpones()
    except Exception:
        pass

    factory = dialog_factory or SchedulerConfigDialog
    if factory is None:
        showInfo(t('backend_session_dialog_unavailable'))
        return

    dlg = factory(
        mw,
        on_clear_session=reset_session_counts,
        branch_scope=branch_scope,
    )
    try:
        if not dlg.exec():
            return
        if not dialog_saves_on_accept:
            dlg.save_config()
        addon_config = load_addon_config(mw.addonManager, _ADDON_PKG)
        cfg = dlg.to_config()
        preview_override = (
            dlg.get_preview_override() if hasattr(dlg, "get_preview_override") else None
        )
        dialog_profile_name = (
            dlg.selected_dialog_profile_name()
            if hasattr(dlg, "selected_dialog_profile_name")
            else None
        )
    finally:
        if dispose_dialog is not None:
            dispose_dialog(dlg)

    _emit_diagnostic_event(
        "incremento_session_requested",
        branch_scoped=bool(branch_scope),
        target_count=max(0, int(getattr(cfg, "session_card_count", 0) or 0)),
        auto_refill=bool(getattr(cfg, "auto_refill_session", False)),
        include_new=bool(getattr(cfg, "include_new", True)),
        include_learning=bool(getattr(cfg, "include_learning", True)),
        include_due=bool(getattr(cfg, "include_due", True)),
    )

    session_deck_name = incremento_session_deck_name(dialog_profile_name)
    branch_scope_copy = copy.deepcopy(branch_scope)
    preview_copy = copy.deepcopy(preview_override)
    collection = mw.col
    profile = _active_profile()
    reading_plan = reading_plan_from_config(addon_config, profile)
    launch_token = _begin_session_launch()
    topic_classifier = resolve_topic_card_classifier(
        copy.deepcopy(addon_config),
        scheduler_config=cfg,
    )

    def _launch_is_current() -> bool:
        return mw.col is collection and _is_current_session_launch(launch_token, profile)

    def _select_session(col) -> _SessionSelectionOperationResult:
        _emit_diagnostic_event(
            "incremento_session_phase",
            phase="selection_started",
            selected_count=0,
        )
        preview_snapshot = (preview_copy or {}).get("picker_snapshot")
        if preview_copy and preview_snapshot is None:
            preview_snapshot = {
                "scheduler_counts": copy.deepcopy(preview_copy.get("session_counts") or {}),
                "session_counts": copy.deepcopy(preview_copy.get("session_counts") or {}),
                "selected_ids": list(preview_copy.get("selected_ids") or []),
                "picked_meta": copy.deepcopy(preview_copy.get("picked_meta") or {}),
            }

        picker = SessionPicker(
            cfg,
            _ADDON_DIR,
            branch_scope=branch_scope_copy,
            snapshot=preview_snapshot,
            col=col,
            topic_classifier=topic_classifier,
            profile=profile,
            session_deck_name=session_deck_name,
            reading_plan=reading_plan,
        )
        if not preview_copy or len(picker.selected_ids) < len(preview_copy.get("selected_ids", ())):
            picker.pick_until(cfg.session_card_count)

        selected_ids = list(picker.selected_ids)
        _emit_diagnostic_event(
            "incremento_session_phase",
            phase="selection_finished",
            selected_count=len(selected_ids),
        )
        picked_meta = copy.deepcopy(picker.picked_meta)
        session_time_snapshot = copy.deepcopy(
            (preview_copy or {}).get("session_time", picker.stats.session_time)
        )
        return _SessionSelectionOperationResult(
            picker=picker,
            stats=picker.stats,
            selected_ids=selected_ids,
            picked_meta=picked_meta,
            session_time_snapshot=session_time_snapshot,
        )

    def _build_session_deck(
        col,
        selection: _SessionSelectionOperationResult,
        latest_plan: ReadingPlan,
    ) -> _SessionBuildOperationResult | None:
        # A queued operation may receive a replacement collection, even when
        # Anki has reopened a profile with the same name.
        if col is not collection or not _launch_is_current():
            return None
        picker = selection.picker
        if latest_plan.order or reading_plan.order:
            previous_exclusions = picker.reading_plan_excluded
            picker.refresh_reading_plan(latest_plan, col=col)
            if picker.reading_plan_excluded != previous_exclusions:
                picker.discard_unavailable(picker.reading_plan_excluded.intersection(picker.selected_ids), temporary=True)
                picker.pick_until(cfg.session_card_count)
        selected_ids = list(picker.selected_ids)
        if not selected_ids:
            return _SessionBuildOperationResult(
                changes=None,
                picker=selection.picker,
                stats=selection.stats,
                selected_ids=[],
                picked_meta=copy.deepcopy(picker.picked_meta),
                session_time_snapshot=copy.deepcopy(selection.session_time_snapshot),
                deck_id=None,
            )
        _emit_diagnostic_event(
            "incremento_session_phase",
            phase="deck_build_started",
            selected_count=len(selected_ids),
        )
        deck_result = _prepare_filtered_review_deck(
            selected_ids,
            deck_name=session_deck_name,
            preserve_order=bool(cfg.preserve_order),
            select_deck=True,
            col=col,
            return_result=True,
        )
        unavailable = set(selected_ids) - set(deck_result.admitted_ids)
        if unavailable:
            selection.picker.discard_unavailable(unavailable)
        selected_ids = deck_result.admitted_ids
        if deck_result.deck_id is not None:
            _save_incremento_checkpoint(
                col, deck_result.deck_id, cfg, picker, (),
                counts=_empty(), times=selection.session_time_snapshot,
            )
        _emit_diagnostic_event(
            "incremento_session_phase",
            phase="deck_build_finished",
            selected_count=len(selected_ids),
        )
        return _SessionBuildOperationResult(
            changes=deck_result.changes,
            picker=selection.picker,
            stats=selection.stats,
            selected_ids=selected_ids,
            picked_meta=copy.deepcopy(selection.picker.picked_meta),
            session_time_snapshot=copy.deepcopy(selection.session_time_snapshot),
            deck_id=deck_result.deck_id,
        )

    def _activate_if_current(result: _SessionBuildOperationResult) -> None:
        if not _launch_is_current():
            return
        _activate_incremento_session(
            result,
            cfg=cfg,
            branch_scope=branch_scope_copy,
            session_deck_name=session_deck_name,
        )

    def _build_success(result: _SessionBuildOperationResult) -> None:
        if not _launch_is_current():
            return
        _emit_diagnostic_event(
            "incremento_session_build_succeeded",
            selected_count=len(result.selected_ids),
            auto_refill=bool(getattr(cfg, "auto_refill_session", False)),
        )
        _emit_diagnostic_event(
            "incremento_session_phase",
            phase="activation_scheduled",
            selected_count=len(result.selected_ids),
        )
        # The no-progress mutation already dispatched collection-change hooks.
        # Leave time for Qt to finish closing the setup dialog before review.
        def activate() -> None:
            _activate_if_current(result)

        if result.deck_id is not None and result.selected_ids and not getattr(cfg, "show_debug", False):
            _defer_initial_session_activation(activate, _launch_is_current)
        else:
            _defer_collection_ui_action(activate)

    def _show_failure_if_current(exc: Exception) -> None:
        if not _launch_is_current():
            return
        showInfo(t("backend_session_start_incremento_failed", error=exc))

    def _failure(exc: Exception) -> None:
        _emit_diagnostic_event(
            "incremento_session_build_failed",
            error_type=type(exc).__name__,
        )
        _defer_profile_ui_action(
            profile,
            lambda: _show_failure_if_current(exc),
        )

    def _queue_deck_build(operation) -> None:
        try:
            _run_collection_mutation_without_progress(
                parent=mw,
                op=operation,
                success=_build_success,
                failure=_failure,
                initiator=operation,
            )
        except Exception as exc:
            _failure(exc)

    def _selection_success(selection: _SessionSelectionOperationResult) -> None:
        if not _launch_is_current():
            return
        latest_plan = reading_plan_from_config(load_addon_config(mw.addonManager, _ADDON_PKG), profile)
        if not selection.selected_ids and not (latest_plan.order or reading_plan.order):
            result = _build_session_deck(collection, selection, latest_plan)
            if result is not None:
                _build_success(result)
            return

        def _build(col):
            return _build_session_deck(col, selection, latest_plan)

        _queue_deck_build(_build)

    if preview_copy:
        # Restoring a ready preview is a short read-only operation. Reuse its
        # snapshot and validate deck admission in the same serialized worker.
        def _build_from_preview(col):
            if col is not collection or not _launch_is_current():
                return None
            return _build_session_deck(col, _select_session(col), reading_plan)

        _queue_deck_build(_build_from_preview)
        return

    try:
        _run_collection_query(
            parent=mw,
            op=_select_session,
            success=_selection_success,
            failure=_failure,
        )
    except Exception as exc:
        _failure(exc)

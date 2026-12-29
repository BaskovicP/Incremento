"""Custom recurring schedule rules for browser-selected cards."""

from __future__ import annotations

try:
    from .i18n import t, tn
except ImportError:
    from backend.i18n import t, tn


import os
from collections import deque
from datetime import date, datetime, timedelta
from calendar import monthrange

from aqt import mw

try:
    from .config_service import load_addon_config
    from .answer_schedule import (
        ReviewRevlogTracker,
        answer_revlog_snapshot,
        apply_review_interval,
        card_schedule_snapshot,
        current_answer_undo_step,
        is_nonrescheduling_filtered_card,
        new_answer_revlog_id,
        restore_card_schedule,
    )
    from .db import (
        clear_custom_schedule_rule,
        clear_custom_schedule_rules as _clear_rules,
        commit_custom_schedule_review,
        get_custom_schedule_rule,
        restore_manual_topic_state,
        reconcile_custom_schedule_review_state,
        set_custom_schedule_rules as _save_rules,
        set_manual_topic_interval,
    )
    from .paths import get_active_profile as _active_profile
    from .topic_scheduler import (
        configured_default_topic_a_factor,
        consume_handled_topic_answer,
        effective_topic_maximum_interval_days,
        is_topic_card,
    )
except ImportError:
    from config_service import load_addon_config  # type: ignore
    from answer_schedule import (  # type: ignore
        ReviewRevlogTracker,
        answer_revlog_snapshot,
        apply_review_interval,
        card_schedule_snapshot,
        current_answer_undo_step,
        is_nonrescheduling_filtered_card,
        new_answer_revlog_id,
        restore_card_schedule,
    )
    from db import (  # type: ignore
        clear_custom_schedule_rule,
        clear_custom_schedule_rules as _clear_rules,
        commit_custom_schedule_review,
        get_custom_schedule_rule,
        restore_manual_topic_state,
        reconcile_custom_schedule_review_state,
        set_custom_schedule_rules as _save_rules,
        set_manual_topic_interval,
    )
    from paths import get_active_profile as _active_profile  # type: ignore
    from topic_scheduler import (  # type: ignore
        configured_default_topic_a_factor,
        consume_handled_topic_answer,
        effective_topic_maximum_interval_days,
        is_topic_card,
    )

_ADDON_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
)
_PENDING_CUSTOM_SCHEDULE_ANSWERS: dict[int, dict] = {}
_CUSTOM_SCHEDULE_REVLOG_TRACKER = ReviewRevlogTracker()
_MANUAL_TOPIC_REVLOG_TRACKER = ReviewRevlogTracker()
_TopicState = tuple[float, float, int]
_MANUAL_TOPIC_EDITS: dict[tuple[str, int, int], tuple[_TopicState | None, _TopicState]] = {}
# Keep more than Anki's 30 native undo entries without retaining an entire bulk selection.
_MAX_MANUAL_UNDO_EDITS = 128
_diagnostic_event_callback = None


class ManualScheduleBatch:
    """Carry native changes and confirmed topic edits from Anki's worker to the UI."""

    def __init__(self, config, classifier, still_current):
        from anki.collection import OpChanges

        self.config = config
        self.classifier = classifier
        self.still_current = still_current
        self.changes = OpChanges()
        self.saved = None
        self.applied = 0
        self.topic_edits = deque(maxlen=_MAX_MANUAL_UNDO_EDITS)

    def publish_topic_edits(self):
        for key, states in self.topic_edits:
            _remember_manual_topic_edit(key, states)

MODE_FIXED_REPEAT = "fixed_repeat"
MODE_MINIMUM_CADENCE = "minimum_cadence"
MODE_ONE_TIME = "one_time"
VALID_MODES = {MODE_FIXED_REPEAT, MODE_MINIMUM_CADENCE, MODE_ONE_TIME}

UNIT_DAYS = "days"
UNIT_WEEKS = "weeks"
UNIT_MONTHS = "months"
VALID_UNITS = {UNIT_DAYS, UNIT_WEEKS, UNIT_MONTHS}

_DEFAULT_MODE = MODE_MINIMUM_CADENCE
_DEFAULT_PRESETS = [
    {"builtin_id": "daily", "label": "Daily", "interval_value": 1, "interval_unit": UNIT_DAYS},
    {"builtin_id": "every_2_days", "label": "Every 2 days", "interval_value": 2, "interval_unit": UNIT_DAYS},
    {"builtin_id": "every_3_days", "label": "Every 3 days", "interval_value": 3, "interval_unit": UNIT_DAYS},
    {"builtin_id": "weekly", "label": "Weekly", "interval_value": 1, "interval_unit": UNIT_WEEKS},
    {"builtin_id": "every_2_weeks", "label": "Every 2 weeks", "interval_value": 2, "interval_unit": UNIT_WEEKS},
    {"builtin_id": "monthly", "label": "Monthly", "interval_value": 1, "interval_unit": UNIT_MONTHS},
]


def register_diagnostic_event_callback(callback) -> None:
    """Install the privacy-safe event sink supplied by the add-on entry point."""
    global _diagnostic_event_callback
    _diagnostic_event_callback = callback if callable(callback) else None


def _emit_diagnostic_event(event: str, **fields) -> None:
    callback = _diagnostic_event_callback
    if callback is None:
        return
    try:
        callback(str(event), dict(fields))
    except Exception:
        pass


def _resolved_config(config: dict | None = None) -> dict:
    if config is not None:
        return config or {}
    try:
        addon_name = __name__.split(".")[0]
        resolved = load_addon_config(mw.addonManager, addon_name)
        return resolved if isinstance(resolved, dict) else {}
    except Exception:
        return {}


def normalize_custom_schedule_mode(value) -> str:
    raw = str(value or "").strip().lower()
    if raw in VALID_MODES:
        return raw
    return _DEFAULT_MODE


def normalize_custom_schedule_unit(value) -> str:
    raw = str(value or "").strip().lower()
    if raw in VALID_UNITS:
        return raw
    return UNIT_DAYS


def normalize_custom_schedule_interval_value(value) -> int:
    try:
        parsed = int(value)
    except Exception:
        parsed = 2
    return max(1, min(999, parsed))


def normalize_custom_schedule_preset(raw: dict | None, index: int = 0) -> dict:
    raw = raw or {}
    interval_value = normalize_custom_schedule_interval_value(raw.get("interval_value"))
    interval_unit = normalize_custom_schedule_unit(raw.get("interval_unit"))
    label = str(raw.get("label") or "").strip()
    if not label:
        label = format_custom_schedule_value(interval_value, interval_unit)
    normalized = {
        "label": label[:120],
        "interval_value": interval_value,
        "interval_unit": interval_unit,
        "sort_order": max(0, int(raw.get("sort_order", index) or index)),
    }
    builtin_id = str(raw.get("builtin_id") or "")
    for builtin in _DEFAULT_PRESETS:
        if builtin_id == builtin["builtin_id"] and all(
            normalized[key] == builtin[key]
            for key in ("label", "interval_value", "interval_unit")
        ):
            normalized["builtin_id"] = builtin_id
            break
    return normalized


def configured_custom_schedule_default_mode(config: dict | None = None) -> str:
    cfg = _resolved_config(config)
    return normalize_custom_schedule_mode(cfg.get("custom_schedule_default_mode"))


def configured_custom_schedule_presets(config: dict | None = None) -> list[dict]:
    cfg = _resolved_config(config)
    raw = cfg.get("custom_schedule_presets")
    if not isinstance(raw, list):
        raw = list(_DEFAULT_PRESETS)
    normalized: list[dict] = []
    seen: set[tuple[str, int, str]] = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            continue
        preset = normalize_custom_schedule_preset(item, index=index)
        key = (
            str(preset["label"]).strip().lower(),
            int(preset["interval_value"]),
            str(preset["interval_unit"]),
        )
        if key in seen:
            continue
        seen.add(key)
        normalized.append(preset)
    if not normalized:
        normalized = [normalize_custom_schedule_preset(item, index=i) for i, item in enumerate(_DEFAULT_PRESETS)]
    normalized.sort(key=lambda item: (int(item["sort_order"]), str(item["label"]).lower()))
    return normalized


def normalize_custom_schedule_rule(rule: dict | None) -> dict:
    base = rule or {}
    return {
        "card_id": int(base.get("card_id") or 0),
        "enabled": bool(base.get("enabled", True)),
        "mode": normalize_custom_schedule_mode(base.get("mode")),
        "interval_value": normalize_custom_schedule_interval_value(base.get("interval_value")),
        "interval_unit": normalize_custom_schedule_unit(base.get("interval_unit")),
        "preset_label": str(base.get("preset_label") or "").strip()[:120],
        "created_at": int(base.get("created_at") or 0),
        "updated_at": int(base.get("updated_at") or 0),
        "revision": max(0, int(base.get("revision") or 0)),
    }


def format_custom_schedule_value(interval_value: int, interval_unit: str) -> str:
    interval_value = normalize_custom_schedule_interval_value(interval_value)
    interval_unit = normalize_custom_schedule_unit(interval_unit)
    singular = {
        UNIT_DAYS: "day",
        UNIT_WEEKS: "week",
        UNIT_MONTHS: "month",
    }[interval_unit]
    plural = singular + "s"
    noun = singular if interval_value == 1 else plural
    return f"Every {interval_value} {noun}"


def display_custom_schedule_value(interval_value: int, interval_unit: str) -> str:
    value = normalize_custom_schedule_interval_value(interval_value)
    unit = normalize_custom_schedule_unit(interval_unit)
    return tn("backend_schedule_" + unit, value)


def display_custom_schedule_preset(preset: dict) -> str:
    """Only explicitly marked, unedited builtins get a translated display label."""
    normalized = normalize_custom_schedule_preset(preset)
    if normalized.get("builtin_id"):
        return t("backend_schedule_preset_" + normalized["builtin_id"])
    return str(normalized["label"])


def format_custom_schedule_mode(mode: str) -> str:
    return t("backend_schedule_mode_" + normalize_custom_schedule_mode(mode))


def format_custom_schedule_rule(rule: dict | None) -> str:
    if not rule:
        return ""
    normalized = normalize_custom_schedule_rule(rule)
    if not normalized.get("enabled"):
        return ""
    label = str(normalized.get("preset_label") or "").strip()
    if not label:
        label = display_custom_schedule_value(
            int(normalized["interval_value"]),
            str(normalized["interval_unit"]),
        )
    return f"{label} · {format_custom_schedule_mode(str(normalized['mode']))}"


def add_calendar_months(start: date, months: int) -> date:
    months = max(1, int(months))
    total_month = (start.month - 1) + months
    year = start.year + total_month // 12
    month = (total_month % 12) + 1
    day = min(start.day, monthrange(year, month)[1])
    return date(year, month, day)


def anki_logical_today(*, collection=None) -> date:
    """Return the calendar date at the start of Anki's current logical day."""
    try:
        col = collection or mw.col
        next_day_at = int(col.sched.day_cutoff)
        if next_day_at > 0:
            next_rollover_date = datetime.fromtimestamp(next_day_at).date()
            return next_rollover_date - timedelta(days=1)
    except Exception:
        pass
    return date.today()


def rule_days_from_today(
    interval_value: int,
    interval_unit: str,
    *,
    today: date | None = None,
) -> int:
    today = today or anki_logical_today()
    interval_value = normalize_custom_schedule_interval_value(interval_value)
    interval_unit = normalize_custom_schedule_unit(interval_unit)
    if interval_unit == UNIT_DAYS:
        return interval_value
    if interval_unit == UNIT_WEEKS:
        return interval_value * 7
    target = add_calendar_months(today, interval_value)
    return max(1, (target - today).days)


def resolve_topic_custom_schedule(
    requested_days: int,
    rule: dict | None,
    *,
    today: date | None = None,
    maximum_interval_days: int = 36500,
) -> dict:
    """Resolve one final topic interval before either scheduler writes state.

    Topic A-factor scheduling supplies ``requested_days``. An enabled custom
    rule then has explicit precedence: exact and one-time rules replace it,
    while minimum cadence only pulls a later topic interval closer.
    """
    maximum = max(1, min(36500, int(maximum_interval_days or 36500)))
    requested = max(1, min(maximum, int(requested_days or 1)))
    if not rule or not bool(rule.get("enabled")):
        return {
            "interval_days": requested,
            "mode": "",
            "rule": None,
            "consumed_one_time": False,
        }

    normalized = normalize_custom_schedule_rule(rule)
    target_days = min(
        maximum,
        rule_days_from_today(
            int(normalized["interval_value"]),
            str(normalized["interval_unit"]),
            today=today,
        ),
    )
    mode = str(normalized["mode"])
    if mode == MODE_MINIMUM_CADENCE:
        final_days = min(requested, target_days)
    else:
        final_days = target_days
    return {
        "interval_days": max(1, min(maximum, int(final_days))),
        "mode": mode,
        "rule": normalized,
        "consumed_one_time": mode == MODE_ONE_TIME,
    }


def _current_card_interval_days(card) -> int | None:
    try:
        interval = int(getattr(card, "ivl", 0) or 0)
    except Exception:
        interval = 0
    if interval > 0:
        return interval
    return None


def apply_rule_now_to_card(
    card_id: int, rule: dict | None = None, *, today: date | None = None,
    collection=None, profile: str | None = None, batch: ManualScheduleBatch | None = None,
) -> bool:
    col = mw.col if collection is None else collection
    profile = _active_profile() if profile is None else profile
    normalized = normalize_custom_schedule_rule(
        rule or get_custom_schedule_rule(_ADDON_DIR, profile, int(card_id))
    )
    if not normalized.get("enabled"):
        return False
    try:
        card = col.get_card(int(card_id))
    except Exception:
        card = None
    if card is None:
        return False

    target_days = rule_days_from_today(
        int(normalized["interval_value"]),
        str(normalized["interval_unit"]),
        today=today or anki_logical_today(collection=col),
    )
    mode = str(normalized["mode"])
    config = batch.config if batch is not None else None
    topic_card = is_topic_card(card, col=col, classifier=batch.classifier if batch is not None else None)
    if topic_card:
        target_days = min(target_days, effective_topic_maximum_interval_days(card, config))
    if mode == MODE_MINIMUM_CADENCE:
        current_days = _current_card_interval_days(card)
        if current_days is not None and current_days <= target_days:
            return False

    if batch is not None and not batch.still_current():
        return False
    if topic_card and mode == MODE_FIXED_REPEAT:
        changes = _apply_manual_topic_interval(
            col, profile, int(card_id), target_days, configured_default_topic_a_factor(config), batch,
        )
    elif topic_card:
        _step, changes = _set_manual_topic_due(col, int(card_id), target_days)
    else:
        changes = col.sched.set_due_date([int(card_id)], str(target_days))
    if batch is not None:
        batch.changes.MergeFrom(changes)
    if mode == MODE_ONE_TIME:
        clear_custom_schedule_rule(_ADDON_DIR, profile, int(card_id))
    return True


def _latest_manual_revlog(col, card_id: int) -> int:
    return int(col.db.scalar(
        "SELECT id FROM revlog WHERE cid=? AND ease=0 AND type=4 ORDER BY id DESC LIMIT 1", card_id,
    ) or 0)


def _set_manual_topic_due(col, card_id: int, days: int):
    changes = col.sched.set_due_date([card_id], str(days))
    step = current_answer_undo_step(collection=col)
    correction_applied = False
    try:
        card = col.get_card(card_id)
        # Even "5!" may produce a different interval on cards with an FSRS memory state.
        if card.ivl != days:
            if step <= 0:
                raise RuntimeError("Anki manual scheduling undo step is unavailable")
            card.ivl = days
            col.update_card(card)
            correction_applied = True
            changes = col.merge_undo_entries(step)
    except Exception:
        latest = current_answer_undo_step(collection=col)
        if step > 0 and latest == step:
            col.undo()
        elif correction_applied and latest == step + 1:
            # The correction committed but its merge failed. Both steps are ours.
            col.undo()
            col.undo()
        raise
    return step, changes


def _apply_manual_topic_interval(col, profile: str, card_id: int, days: int, default_factor, batch):
    previous_log = _latest_manual_revlog(col, card_id)
    before, after = set_manual_topic_interval(
        _ADDON_DIR, profile, card_id, days, default_a_factor=default_factor,
    )
    native_step = 0
    try:
        native_step, changes = _set_manual_topic_due(col, card_id, days)
        revlog_id = _latest_manual_revlog(col, card_id)
        if revlog_id <= previous_log:
            raise RuntimeError("Anki did not record the manual schedule change")
    except Exception:
        try:
            if native_step > 0 and current_answer_undo_step(collection=col) == native_step:
                col.undo()
        finally:
            restore_manual_topic_state(_ADDON_DIR, profile, card_id, expected=after, replacement=before)
        raise
    if before != after:
        edit = ((profile, card_id, revlog_id), (before, after))
        if batch is None:
            _remember_manual_topic_edit(*edit)
        else:
            batch.topic_edits.append(edit)
    return changes


def _remember_manual_topic_edit(key, states):
    _MANUAL_TOPIC_EDITS[key] = states
    _MANUAL_TOPIC_REVLOG_TRACKER.track(*key)
    if len(_MANUAL_TOPIC_EDITS) > _MAX_MANUAL_UNDO_EDITS:
        oldest = next(iter(_MANUAL_TOPIC_EDITS))
        _MANUAL_TOPIC_REVLOG_TRACKER.discard(*oldest)
        del _MANUAL_TOPIC_EDITS[oldest]


def _reconcile_manual_topic_intervals(undo_info, col) -> None:
    if undo_info is None or col is None or not _MANUAL_TOPIC_EDITS:
        return
    for profile, cid, current, previous in _MANUAL_TOPIC_REVLOG_TRACKER.transitions(undo_info, collection=col):
        for revlog_id in sorted(previous - current, reverse=True):
            before, after = _MANUAL_TOPIC_EDITS[profile, cid, revlog_id]
            restore_manual_topic_state(_ADDON_DIR, profile, cid, expected=after, replacement=before)
        for revlog_id in sorted(current - previous):
            before, after = _MANUAL_TOPIC_EDITS[profile, cid, revlog_id]
            restore_manual_topic_state(_ADDON_DIR, profile, cid, expected=before, replacement=after)
    for key in list(_MANUAL_TOPIC_EDITS):
        if not _MANUAL_TOPIC_REVLOG_TRACKER.tracks(*key):
            del _MANUAL_TOPIC_EDITS[key]


def prepare_custom_schedule_answer(card) -> None:
    """Capture the rule and pre-answer revlog for a non-topic review."""
    if card is None:
        return
    try:
        card_id = int(card.id)
    except Exception:
        return
    _PENDING_CUSTOM_SCHEDULE_ANSWERS.pop(card_id, None)
    try:
        if is_topic_card(card):
            return
        profile = _active_profile()
        rule = get_custom_schedule_rule(_ADDON_DIR, profile, card_id)
    except Exception as exc:
        _emit_diagnostic_event(
            "custom_schedule_failed",
            mode="none",
            stage="prepare",
            error_type=type(exc).__name__,
            restore_failed=False,
        )
        print(f"[Incremento] custom schedule preparation error: {exc}")
        return
    if not rule or not bool(rule.get("enabled")):
        return
    snapshot_valid, previous_revlog_id = answer_revlog_snapshot(
        card_id,
        collection=getattr(mw, "col", None),
    )
    if not snapshot_valid:
        _emit_diagnostic_event(
            "custom_schedule_failed",
            mode=normalize_custom_schedule_mode(rule.get("mode")),
            stage="revlog_snapshot",
            error_type="RuntimeError",
            restore_failed=False,
        )
        print("[Incremento] custom schedule preparation error: revlog query failed")
        return
    _PENDING_CUSTOM_SCHEDULE_ANSWERS[card_id] = {
        "profile": profile,
        "rule": normalize_custom_schedule_rule(rule),
        "previous_revlog_id": previous_revlog_id,
        "preview_only": is_nonrescheduling_filtered_card(
            card,
            collection=getattr(mw, "col", None),
        ),
    }


def reset_custom_schedule_answer_runtime_state() -> None:
    _PENDING_CUSTOM_SCHEDULE_ANSWERS.clear()
    _CUSTOM_SCHEDULE_REVLOG_TRACKER.clear()
    _MANUAL_TOPIC_REVLOG_TRACKER.clear()
    _MANUAL_TOPIC_EDITS.clear()


def reconcile_custom_schedule_state_after_anki_operation(undo_info=None) -> None:
    try:
        _reconcile_manual_topic_intervals(undo_info, getattr(mw, "col", None))
        transitions = _CUSTOM_SCHEDULE_REVLOG_TRACKER.transitions(
            undo_info,
            collection=getattr(mw, "col", None),
        )
    except Exception as exc:
        _emit_diagnostic_event(
            "custom_schedule_reconcile_failed",
            error_type=type(exc).__name__,
        )
        print(f"[Incremento] custom schedule undo/redo tracking error: {exc}")
        return
    for profile, card_id, current, previous in transitions:
        try:
            reconcile_custom_schedule_review_state(
                _ADDON_DIR,
                profile,
                card_id,
                current,
                previous,
            )
        except Exception as exc:
            _emit_diagnostic_event(
                "custom_schedule_reconcile_failed",
                error_type=type(exc).__name__,
            )
            print(f"[Incremento] custom schedule undo/redo reconciliation error: {exc}")


def apply_custom_schedule_after_answer(reviewer, card, ease: int) -> None:
    del reviewer, ease
    if card is None:
        return
    # Topic scheduling resolves custom-rule precedence and persists both
    # results atomically in topic_scheduler.on_topic_card_answered(). Running
    # this hook as well would create a second due-date operation and history.
    if consume_handled_topic_answer(int(card.id)) or is_topic_card(card):
        return
    try:
        card_id = int(card.id)
    except Exception:
        return
    pending = _PENDING_CUSTOM_SCHEDULE_ANSWERS.pop(card_id, None)
    if not isinstance(pending, dict):
        return
    try:
        profile = str(pending.get("profile") or _active_profile())
        normalized = normalize_custom_schedule_rule(pending.get("rule"))
        previous_revlog_id = max(0, int(pending.get("previous_revlog_id") or 0))
        target_days = rule_days_from_today(
            int(normalized["interval_value"]),
            str(normalized["interval_unit"]),
        )
        mode = str(normalized["mode"])
    except Exception as exc:
        _emit_diagnostic_event(
            "custom_schedule_failed",
            mode="none",
            stage="resolve",
            error_type=type(exc).__name__,
            restore_failed=False,
        )
        print(f"[Incremento] custom schedule resolution error: {exc}")
        return
    if bool(pending.get("preview_only")):
        _emit_diagnostic_event(
            "custom_schedule_skipped",
            mode=mode,
            reason="preview",
            target_interval_days=target_days,
        )
        return
    try:
        latest_card = mw.col.get_card(card_id)
    except Exception:
        latest_card = card
    previous_interval = _current_card_interval_days(latest_card) or 0

    if mode == MODE_MINIMUM_CADENCE:
        current_days = _current_card_interval_days(latest_card)
        if current_days is not None and current_days <= target_days:
            _emit_diagnostic_event(
                "custom_schedule_skipped",
                mode=mode,
                reason="minimum_already_met",
                current_interval_days=current_days,
                target_interval_days=target_days,
            )
            return

    try:
        answer_undo_step = current_answer_undo_step(
            collection=getattr(mw, "col", None)
        )
    except Exception as exc:
        _emit_diagnostic_event(
            "custom_schedule_failed",
            mode=mode,
            stage="undo_step",
            error_type=type(exc).__name__,
            restore_failed=False,
        )
        print(f"[Incremento] custom schedule undo-step error: {exc}")
        return
    if answer_undo_step <= 0:
        _emit_diagnostic_event(
            "custom_schedule_failed",
            mode=mode,
            stage="undo_step",
            error_type="RuntimeError",
            restore_failed=False,
        )
        print("[Incremento] custom schedule error: Anki answer undo step is unavailable")
        return
    try:
        revlog_id = new_answer_revlog_id(
            card_id,
            previous_revlog_id,
            collection=getattr(mw, "col", None),
        )
    except Exception as exc:
        _emit_diagnostic_event(
            "custom_schedule_failed",
            mode=mode,
            stage="revlog",
            error_type=type(exc).__name__,
            restore_failed=False,
        )
        print(f"[Incremento] custom schedule revlog error: {exc}")
        return
    if revlog_id <= 0:
        _emit_diagnostic_event(
            "custom_schedule_failed",
            mode=mode,
            stage="revlog",
            error_type="RuntimeError",
            restore_failed=False,
        )
        print("[Incremento] custom schedule error: Anki did not create a new answer revlog")
        return

    try:
        post_answer_snapshot = card_schedule_snapshot(latest_card)
    except Exception as exc:
        _emit_diagnostic_event(
            "custom_schedule_failed",
            mode=mode,
            stage="load_state",
            error_type=type(exc).__name__,
            restore_failed=False,
        )
        print(f"[Incremento] custom schedule snapshot error: {exc}")
        return
    failure_stage = "apply"
    restore_failed = False
    try:
        apply_review_interval(
            card_id,
            target_days,
            answer_undo_step=answer_undo_step,
            collection=getattr(mw, "col", None),
        )
        failure_stage = "commit"
        commit_custom_schedule_review(
            _ADDON_DIR,
            profile,
            card_id,
            anki_revlog_id=revlog_id,
            scheduled_interval=target_days,
            custom_schedule_mode=mode,
            custom_schedule_rule=normalized,
            consumed_one_time=mode == MODE_ONE_TIME,
        )
    except Exception as exc:
        try:
            restore_card_schedule(
                card_id,
                post_answer_snapshot,
                answer_undo_step=answer_undo_step,
                collection=getattr(mw, "col", None),
            )
        except Exception as restore_error:
            restore_failed = True
            print(
                "[Incremento] failed to restore Anki schedule after custom error: "
                f"{restore_error}"
            )
        _emit_diagnostic_event(
            "custom_schedule_failed",
            mode=mode,
            stage=failure_stage,
            error_type=type(exc).__name__,
            restore_failed=restore_failed,
        )
        print(f"[Incremento] custom schedule error: {exc}")
        return
    try:
        _CUSTOM_SCHEDULE_REVLOG_TRACKER.track(profile, card_id, revlog_id)
    except Exception as exc:
        _emit_diagnostic_event(
            "custom_schedule_reconcile_failed",
            error_type=type(exc).__name__,
        )
        print(f"[Incremento] custom schedule review tracking error: {exc}")
    _emit_diagnostic_event(
        "custom_schedule_applied",
        mode=mode,
        previous_interval_days=previous_interval,
        scheduled_interval_days=target_days,
        consumed_one_time=mode == MODE_ONE_TIME,
    )


def save_custom_schedule_rule(
    card_ids: list[int] | tuple[int, ...] | set[int],
    *,
    mode: str,
    interval_value: int,
    interval_unit: str,
    preset_label: str = "",
    profile: str | None = None,
) -> int:
    return _save_rules(
        _ADDON_DIR, _active_profile() if profile is None else profile, card_ids or (),
        mode=mode, interval_value=interval_value, interval_unit=interval_unit, preset_label=preset_label,
    )


def clear_custom_schedule_rules(
    card_ids: list[int] | tuple[int, ...] | set[int], *, profile: str | None = None,
) -> int:
    return _clear_rules(_ADDON_DIR, _active_profile() if profile is None else profile, card_ids or ())

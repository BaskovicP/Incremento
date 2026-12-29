"""Shared session card selection logic used by runtime and UI preview."""

from __future__ import annotations

import copy
from collections import Counter
from dataclasses import dataclass, field
from typing import NamedTuple

try:
    from . import cards as card_utils
    from .scheduler import DOCUMENT_FILTER, NO_TAGS_KEY, exclude_tags_from_filter, get_card_from_scheduler
    from .statistics import StatsManager
    from .scheduler_preview import apportion_counts, compute_content_counts
    from .paths import get_active_profile as _active_profile
    from .reading_plan import ReadingPlan
except ImportError:
    import cards as card_utils  # type: ignore
    from scheduler import DOCUMENT_FILTER, NO_TAGS_KEY, exclude_tags_from_filter, get_card_from_scheduler  # type: ignore
    from statistics import StatsManager  # type: ignore
    from scheduler_preview import apportion_counts, compute_content_counts  # type: ignore
    from paths import get_active_profile as _active_profile  # type: ignore
    from reading_plan import ReadingPlan  # type: ignore


_YOUTUBE_FILTER = 'note:"Incremento Video"'
_WEBPAGE_FILTER = 'note:"Incremento Web"'
_MAX_CONSECUTIVE_PICK_MISSES = 64
INCREMENTO_DECK = "Incremento Session"


def incremento_session_deck_name(dialog_profile_name: str | None = None) -> str:
    """Use one target-deck identity in preview, startup, and session refill."""
    name = str(dialog_profile_name or "").strip()
    return f"{INCREMENTO_DECK} ({name})" if name else INCREMENTO_DECK


@dataclass
class SessionPickerSnapshot:
    scheduler_counts: dict = field(default_factory=dict)
    session_counts: dict = field(default_factory=dict)
    selected_ids: list[int] = field(default_factory=list)
    picked_meta: dict[int, dict] = field(default_factory=dict)
    ordered_priority_picked: dict[str, int] = field(default_factory=dict)


class SessionSelectionResult(NamedTuple):
    selected_ids: list[int]
    picked_meta: dict[int, dict]
    stats: StatsManager
    picker_snapshot: SessionPickerSnapshot
    reading_plan_pending: tuple[int, ...] = ()


def _attempt_pick_loop(
    *,
    pick_fn,
    target_reached_fn,
    max_attempts: int,
    max_consecutive_misses: int,
) -> None:
    """Pick until the target is met or the candidate pools appear exhausted.

    Retry budgets used to grow with the requested session size.  A manually
    configured 9,999-card session could consequently perform tens of thousands
    of identical failed searches after the last eligible card was selected.
    Keep enough retries for weighted/tagged fallbacks, but make exhaustion a
    fixed-cost operation.
    """
    attempts = 0
    consecutive_misses = 0
    safe_max_attempts = max(0, int(max_attempts or 0))
    safe_max_misses = min(
        max(1, int(max_consecutive_misses or 1)),
        _MAX_CONSECUTIVE_PICK_MISSES,
    )
    while attempts < safe_max_attempts and consecutive_misses < safe_max_misses:
        if target_reached_fn():
            break
        attempts += 1
        if pick_fn():
            consecutive_misses = 0
        else:
            consecutive_misses += 1


def _record_selected_card(
    *,
    card_id: int,
    card_type: str,
    tag: str | None,
    mode: str,
    stage: str,
    selected_ids: list[int],
    picked_meta: dict[int, dict],
    added_to_filtered: set[int],
    scheduler_counts: dict,
    session_counts: dict,
    extra_meta: dict | None = None,
) -> None:
    for counts in (scheduler_counts, session_counts):
        counts["type"][card_type] = counts["type"].get(card_type, 0) + 1
        counts["mode"][mode] = counts["mode"].get(mode, 0) + 1
        if tag:
            counts["tags"][tag] = counts["tags"].get(tag, 0) + 1
    meta = {
        "card_type": card_type,
        "tag": tag,
        "mode": mode,
        "selection_stage": stage,
    }
    if extra_meta:
        meta.update(extra_meta)
    picked_meta[card_id] = meta
    added_to_filtered.add(card_id)
    selected_ids.append(card_id)


def _resolved_document_type(card_id: int, *, col=None) -> str:
    try:
        kwargs = {"col": col} if col is not None else {}
        return card_utils.get_document_card_type(card_id, **kwargs) or "pdf"
    except Exception:
        return "pdf"


def _collect_tag_priority_candidates(
    cfg,
    *,
    tag: str,
    topics_filter: str,
    items_filter: str,
    pdf_filter: str,
    youtube_filter: str,
    webpage_filter: str,
    col=None,
    topic_classifier=None,
) -> dict[int, tuple[str, str | None]]:
    candidates: dict[int, tuple[str, str | None]] = {}
    collection_kwargs = {"col": col} if col is not None else {}
    pool_ids = [
        ("pdf", card_utils.get_pdf_cards_by_tag(tag, pdf_filter=pdf_filter, **collection_kwargs)),
        ("youtube", card_utils.get_youtube_cards_by_tag(tag, youtube_filter=youtube_filter, **collection_kwargs)),
        ("webpage", card_utils.get_webpage_cards_by_tag(tag, webpage_filter=webpage_filter, **collection_kwargs)),
        *card_utils.ordered_tag_ready_pools(tag, topics_filter=topics_filter, items_filter=items_filter,
                                           ready_filter=cfg.ready_filter, col=col, topic_classifier=topic_classifier),
    ]
    for card_type, ids in pool_ids:
        meta = (card_type, tag)
        for card_id in ids:
            try:
                cid = int(card_id)
            except Exception:
                continue
            if cid <= 0 or cid in candidates:
                continue
            candidates[cid] = meta
    return candidates


def _collect_content_type_priority_candidates(
    *,
    cfg,
    content_type: str,
    pdf_filter: str,
    youtube_filter: str,
    webpage_filter: str,
    col=None,
) -> dict[int, tuple[str, str | None]]:
    collection_kwargs = {"col": col} if col is not None else {}
    source_by_type = {
        "pdf": (
            lambda: card_utils.get_all_pdf_cards(pdf_filter=pdf_filter, **collection_kwargs),
            lambda tag: card_utils.get_pdf_cards_by_tag(tag, pdf_filter=pdf_filter, **collection_kwargs),
        ),
        "youtube": (
            lambda: card_utils.get_all_youtube_cards(youtube_filter=youtube_filter, **collection_kwargs),
            lambda tag: card_utils.get_youtube_cards_by_tag(tag, youtube_filter=youtube_filter, **collection_kwargs),
        ),
        "webpage": (
            lambda: card_utils.get_all_webpage_cards(webpage_filter=webpage_filter, **collection_kwargs),
            lambda tag: card_utils.get_webpage_cards_by_tag(tag, webpage_filter=webpage_filter, **collection_kwargs),
        ),
    }
    if content_type not in source_by_type:
        return {}
    all_fn, tag_fn = source_by_type[content_type]

    tag_weights = {
        str(tag): max(0.0, float(weight or 0.0))
        for tag, weight in (getattr(cfg, "tag_weights", {}) or {}).items()
        if str(tag)
    }
    has_full_tag_budget = sum(tag_weights.values()) >= 1.0 - 1e-6
    strict_tags = bool(
        getattr(cfg, "use_tags", False)
        and tag_weights
        and (has_full_tag_budget or not getattr(cfg, "include_rest", True))
        and not getattr(cfg, "allow_content_tag_fallback", False)
    )

    candidates: dict[int, tuple[str, str | None]] = {}

    def _add_ids(ids, tag: str | None) -> None:
        for card_id in ids:
            try:
                cid = int(card_id)
            except Exception:
                continue
            if cid <= 0 or cid in candidates:
                continue
            candidates[cid] = (content_type, tag)

    if strict_tags:
        for tag in tag_weights:
            _add_ids(tag_fn(tag), tag)
    else:
        _add_ids(all_fn(), None)
    return candidates


def _normalized_priority_order_entries(cfg) -> list[dict]:
    if not getattr(cfg, "priority_order_enabled", False):
        return []
    entries: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for raw in list(getattr(cfg, "priority_order_entries", []) or []):
        if not isinstance(raw, dict):
            continue
        kind = str(raw.get("kind") or "").strip()
        value = str(raw.get("value") or "").strip()
        try:
            order = int(raw.get("order"))
        except Exception:
            continue
        if order <= 0:
            continue
        if kind == "tag":
            if not value:
                continue
            key_value = value.casefold()
        elif kind == "content_type":
            value = value.lower()
            if value not in {"pdf", "youtube", "webpage"}:
                continue
            key_value = value
        else:
            continue
        key = (kind, key_value)
        if key in seen:
            continue
        seen.add(key)
        entries.append({"kind": kind, "value": value, "order": order})
    return entries


def _ordered_priority_tiers(entries: list[dict]) -> list[tuple[int, list[dict]]]:
    grouped: dict[int, list[dict]] = {}
    for entry in entries:
        grouped.setdefault(int(entry["order"]), []).append(entry)
    return sorted(grouped.items())


def _expected_content_counts(cfg, total_target_count: int) -> dict[str, int]:
    target_count = max(0, int(total_target_count or 0))
    pdf_rate = float(getattr(cfg, "pdf_rate", 0.0) or 0.0)
    topics_rate = float(getattr(cfg, "topics_rate", 0.0) or 0.0)
    return compute_content_counts(target_count, topics_rate, pdf_rate)


def _ordered_tag_quota_targets(cfg, total_target_count: int) -> dict[str, int]:
    """Round each content bucket once and collect its contributions to every tag."""
    tag_weights = dict(getattr(cfg, "tag_weights", {}) or {})
    real_weights = {
        str(key): max(0.0, float(value or 0.0))
        for key, value in tag_weights.items()
        if str(key)
    }
    total_weight = sum(real_weights.values())
    if total_weight <= 0.0:
        return {}
    if total_weight <= 1.0:
        shares = dict(real_weights)
        if bool(getattr(cfg, "include_rest", True)):
            shares[NO_TAGS_KEY] = max(0.0, 1.0 - total_weight)
    else:
        shares = {key: value / total_weight for key, value in real_weights.items()}
        if bool(getattr(cfg, "include_rest", True)):
            shares[NO_TAGS_KEY] = 0.0

    targets: Counter[str] = Counter()
    for content_total in _expected_content_counts(cfg, total_target_count).values():
        targets.update(apportion_counts(content_total, shares))
    return {tag: targets[tag] for tag in real_weights if tag in tag_weights}


def _normalize_branch_scope(branch_scope: dict | None) -> dict | None:
    if not isinstance(branch_scope, dict):
        return None

    normalized_ids: list[int] = []
    seen: set[int] = set()
    for raw_card_id in list(branch_scope.get("card_ids") or []):
        try:
            card_id = int(raw_card_id)
        except Exception:
            continue
        if card_id in seen:
            continue
        seen.add(card_id)
        normalized_ids.append(card_id)

    root_card_id = branch_scope.get("root_card_id")
    try:
        normalized_root = None if root_card_id is None else int(root_card_id)
    except Exception:
        normalized_root = None

    return {
        "root_card_id": normalized_root,
        "root_title": str(branch_scope.get("root_title") or "").strip(),
        "card_ids": normalized_ids,
    }


def _cid_clause(card_ids: list[int]) -> str:
    if not card_ids:
        return ""
    return "cid:" + ",".join(str(card_id) for card_id in card_ids)


def reading_plan_admission(plan: ReadingPlan, *, col) -> tuple[tuple[int, ...], frozenset[int]]:
    if not plan.order:
        return (), frozenset()
    live_ids = set(col.find_cards(f"{_cid_clause(list(plan.order))} {DOCUMENT_FILTER}"))
    pending = plan.pending(live_ids, col=col)
    return pending, frozenset(live_ids.difference(pending[:1]))


def _admission_filter(target_deck_id: int | None) -> str:
    decks = f"(-deck:filtered OR did:{target_deck_id})" if target_deck_id else "-deck:filtered"
    return f"{decks} -is:buried -is:suspended"


def _compose_filter(base_filter: str, branch_clause: str) -> str:
    base = str(base_filter or "").strip()
    branch = str(branch_clause or "").strip()
    if base and branch:
        return f"({base}) {branch}"
    if branch:
        return branch
    return base


def _tag_exclusion_clause(tags: set[str]) -> str:
    normalized = [str(tag).strip() for tag in sorted(tags) if str(tag).strip()]
    if not normalized:
        return ""
    if len(normalized) == 1:
        return f"-tag:{normalized[0]}"
    return "-(" + " OR ".join(f"tag:{tag}" for tag in normalized) + ")"


def _priority_entry_key(kind: str, value: str) -> str:
    normalized_kind = str(kind or "").strip()
    normalized_value = str(value or "").strip()
    if normalized_kind == "tag":
        normalized_value = normalized_value.casefold()
    elif normalized_kind == "content_type":
        normalized_value = normalized_value.lower()
    return f"{normalized_kind}:{normalized_value}"


class SessionPicker:
    def __init__(
        self,
        cfg,
        addon_dir: str,
        *,
        branch_scope: dict | None = None,
        snapshot: SessionPickerSnapshot | dict | None = None,
        col=None,
        topic_classifier=None,
        profile: str | None = None,
        session_deck_name: str | None = None,
        reading_plan: ReadingPlan = ReadingPlan(),
    ) -> None:
        card_utils.clear_topic_item_cache()
        self.cfg = cfg
        self.addon_dir = addon_dir
        self.col = col
        self.topic_classifier = topic_classifier
        self.profile = profile
        self.branch_scope = _normalize_branch_scope(branch_scope)
        self._branch_scope_requested = branch_scope is not None
        self._branch_scope_empty = bool(
            self._branch_scope_requested
            and (self.branch_scope is None or not self.branch_scope.get("card_ids"))
        )

        resolved_profile = profile if profile is not None else _active_profile()
        self.stats = StatsManager(addon_dir, resolved_profile, day_end_time=cfg.day_end_time)
        self.scheduler_counts = copy.deepcopy(self.stats.counts_for(cfg.scheduler_scope))
        self.session_counts = self.stats.session
        self.selected_ids: list[int] = []
        self.picked_meta: dict[int, dict] = {}
        self.picked_ids: set[int] = set()
        self._unavailable_ids: set[int] = set()
        self._document_item_counts: dict[str, int] = {}
        self._scheduler_pool_cache: dict = {}
        self.reading_plan_pending: tuple[int, ...] = ()
        self.reading_plan_excluded: frozenset[int] = frozenset()
        self._session_tag_pools: card_utils.SessionTagPools | None = None
        self._refill_pools: dict[int, card_utils.CandidatePool] | None = None
        priority_order_entries = _normalized_priority_order_entries(cfg)
        self._priority_tiers = _ordered_priority_tiers(priority_order_entries)
        if self._priority_tiers and self.col is not None and self.topic_classifier is None:
            self.topic_classifier = card_utils.resolve_topic_card_classifier(scheduler_config=cfg)
        self.ordered_priority_picked: dict[str, int] = {}

        branch_clause = _cid_clause(list((self.branch_scope or {}).get("card_ids") or []))
        if session_deck_name is not None and col is not None:
            # Anki can rebuild this session's own unfinished cards, but cannot
            # admit buried cards or steal cards from another filtered deck.
            target_deck = col.decks.by_name(session_deck_name)
            target_id = int(target_deck["id"]) if target_deck and target_deck.get("dyn") else None
            branch_clause = _compose_filter(branch_clause, _admission_filter(target_id))
        self.topics_filter = _compose_filter(cfg.topics_filter, branch_clause)
        self.items_filter = _compose_filter(cfg.items_filter, branch_clause)
        self.pdf_filter = _compose_filter(DOCUMENT_FILTER, branch_clause)
        self.youtube_filter = _compose_filter(_YOUTUBE_FILTER, branch_clause)
        self.webpage_filter = _compose_filter(_WEBPAGE_FILTER, branch_clause)
        # A caller's ungrouped OR query may match cards outside the tag. A
        # branch/admission clause groups both user filters before adding tags.
        self._can_share_tag_pools = bool(branch_clause) or not (cfg.topics_filter or cfg.items_filter)

        active_tags = {
            str(tag): weight for tag, weight in (cfg.tag_weights or {}).items()
            if cfg.use_tags and weight > 0
        }
        ordered_tag_values = {
            entry["value"] for entry in priority_order_entries
            if entry["kind"] == "tag" and entry["value"] in active_tags
        }
        self.remaining_tag_weights = {
            tag: weight for tag, weight in active_tags.items() if tag not in ordered_tag_values
        }
        # Once every selected tag has had its ordered quota, only an explicit
        # media fallback may search outside those tags when Other is disabled.
        self.fill_tag_weights = self.remaining_tag_weights or (active_tags if not cfg.include_rest else {})
        self.remaining_use_tags = bool(self.fill_tag_weights)

        remaining_tag_exclusion = _tag_exclusion_clause(ordered_tag_values)
        self.remaining_topics_filter = _compose_filter(self.topics_filter, remaining_tag_exclusion)
        self.remaining_items_filter = _compose_filter(self.items_filter, remaining_tag_exclusion)
        self.remaining_pdf_filter = _compose_filter(self.pdf_filter, remaining_tag_exclusion)
        self.remaining_youtube_filter = _compose_filter(self.youtube_filter, remaining_tag_exclusion)
        self.remaining_webpage_filter = _compose_filter(self.webpage_filter, remaining_tag_exclusion)

        self.refresh_reading_plan(reading_plan, col=col)
        if snapshot is not None:
            self._restore_snapshot(snapshot)
            self.discard_unavailable(self.reading_plan_excluded.intersection(self.selected_ids), temporary=True)

    def refresh_reading_plan(self, plan: ReadingPlan, *, col) -> None:
        self.reading_plan_pending, excluded = reading_plan_admission(plan, col=col)
        if excluded != self.reading_plan_excluded:
            self.reading_plan_excluded = excluded
            self._refresh_picked_ids()
            # A previously blocked card can be earlier in an existing pool.
            self._rewind_pool_cursors()

    def _refresh_picked_ids(self) -> None:
        self.picked_ids = set(self.selected_ids) | self._unavailable_ids | self.reading_plan_excluded

    def pick_until(self, total_target_count: int) -> list[int]:
        if self._branch_scope_empty:
            return []
        target_count = max(0, int(total_target_count or 0))
        start_len = len(self.selected_ids)
        if target_count <= start_len:
            return []

        if self.col is not None and self._can_share_tag_pools and self.cfg.use_tags:
            self._session_tag_pools = card_utils.SessionTagPools(
                tag for tag, weight in (self.cfg.tag_weights or {}).items() if weight > 0
            )
        try:
            self._pick_ordered_priority_until(target_count)
            can_fill = bool(self.remaining_tag_weights) or not self.fill_tag_weights or self.cfg.allow_content_tag_fallback
            if len(self.selected_ids) < target_count and can_fill:
                if self.cfg.enforce_priority:
                    self._pick_strict_until(target_count)
                else:
                    self._pick_soft_until(target_count)
        finally:
            self._session_tag_pools = None

        return list(self.selected_ids[start_len:])

    def pick_next(self) -> int | None:
        new_ids = self.pick_until(len(self.selected_ids) + 1)
        return new_ids[0] if new_ids else None

    def pick_for_refill(self, target: int, *, deck_id: int, col) -> list[int]:
        pools = {}
        self._refill_pools = pools
        try:
            proposed = self.pick_until(target)
        finally:
            self._refill_pools = None
        if not proposed:
            return []
        grouped = {}
        for cid in proposed:
            grouped.setdefault(pools[cid], []).append(cid)
        admission = _admission_filter(deck_id)
        valid = set()
        for criterion, ids in grouped.items():
            valid.update(criterion.matching_ids(ids, admission=admission, col=col, topic_classifier=self.topic_classifier))
        rejected = set(proposed) - valid
        if not rejected:
            return proposed
        self.discard_unavailable(rejected)
        # A changed tag, type or deck can leave a card eligible in another
        # pool. Let the fresh picker credit that pool with the correct quota.
        reconsider = col.find_cards(f"{_cid_clause(sorted(rejected))} {admission}")
        self._unavailable_ids.difference_update(reconsider)
        self.picked_ids.difference_update(reconsider)
        card_utils.clear_topic_item_cache()
        self._scheduler_pool_cache.clear()
        # Refresh once with the same serialized collection and retain the
        # surviving picks. No per-deleted-card retry loop is needed.
        return [cid for cid in proposed if cid in valid] + self.pick_until(target)

    def discard_unavailable(self, card_ids, *, temporary: bool = False) -> None:
        """Release quotas for cards Anki declined; cached pools must skip them."""
        removed = set(card_ids)
        if not removed:
            return
        if not temporary:
            self._unavailable_ids.update(removed)
        self.selected_ids = [cid for cid in self.selected_ids if cid not in removed]
        self._refresh_picked_ids()
        for cid in removed:
            meta = self.picked_meta.pop(cid, None)
            if not meta:
                continue
            kind, tag, mode = meta["card_type"], meta["tag"], meta["mode"]
            for counts in (self.session_counts, self.scheduler_counts):
                for group, key in (("type", kind), ("tags", tag), ("mode", mode)):
                    if key in counts[group]:
                        counts[group][key] -= 1
                        if counts[group][key] == 0:
                            del counts[group][key]
            if meta.get("study_kind") == "items" and kind in self._document_item_counts:
                self._document_item_counts[kind] -= 1
                if not self._document_item_counts[kind]:
                    del self._document_item_counts[kind]
            if meta.get("selection_stage") == "ordered_priority":
                key = _priority_entry_key(meta["priority_order_kind"], meta["priority_order_value"])
                if self.ordered_priority_picked.get(key):
                    self.ordered_priority_picked[key] -= 1

    def snapshot(self) -> SessionPickerSnapshot:
        return SessionPickerSnapshot(
            scheduler_counts=copy.deepcopy(self.scheduler_counts),
            session_counts=copy.deepcopy(self.session_counts),
            selected_ids=list(self.selected_ids),
            picked_meta=copy.deepcopy(self.picked_meta),
            ordered_priority_picked=copy.deepcopy(self.ordered_priority_picked),
        )

    def result(self) -> SessionSelectionResult:
        return SessionSelectionResult(
            selected_ids=list(self.selected_ids),
            picked_meta=copy.deepcopy(self.picked_meta),
            stats=self.stats,
            picker_snapshot=self.snapshot(),
            reading_plan_pending=self.reading_plan_pending,
        )

    def _restore_snapshot(self, snapshot: SessionPickerSnapshot | dict) -> None:
        snap = snapshot.__dict__ if isinstance(snapshot, SessionPickerSnapshot) else dict(snapshot or {})

        scheduler_counts = copy.deepcopy(snap.get("scheduler_counts") or {})
        session_counts = copy.deepcopy(snap.get("session_counts") or {})
        selected_ids = []
        picked_ids: set[int] = set()
        for raw_card_id in list(snap.get("selected_ids") or []):
            try:
                cid = int(raw_card_id)
            except Exception:
                continue
            if cid <= 0 or cid in picked_ids:
                continue
            picked_ids.add(cid)
            selected_ids.append(cid)

        picked_meta: dict[int, dict] = {}
        for raw_card_id, meta in dict(snap.get("picked_meta") or {}).items():
            try:
                cid = int(raw_card_id)
            except Exception:
                continue
            if cid <= 0 or cid not in picked_ids:
                continue
            picked_meta[cid] = copy.deepcopy(meta or {})

        self.scheduler_counts = scheduler_counts or copy.deepcopy(self.stats.counts_for(self.cfg.scheduler_scope))
        self.session_counts = session_counts or {"type": {}, "tags": {}, "mode": {}}
        self.stats.session = self.session_counts
        self.selected_ids = selected_ids
        self._refresh_picked_ids()
        self.picked_meta = picked_meta
        self._document_item_counts = {}
        for meta in picked_meta.values():
            if meta.get("study_kind") == "items" and meta.get("card_type") in {"pdf", "epub"}:
                kind = meta["card_type"]
                self._document_item_counts[kind] = self._document_item_counts.get(kind, 0) + 1
        self.ordered_priority_picked = {
            str(key): max(0, int(value or 0))
            for key, value in dict(snap.get("ordered_priority_picked") or {}).items()
        }
        # A failed filtered-deck rebuild may roll selected_ids back while the
        # cached priority cursor has already advanced.  Rewind only cursors;
        # the immutable sorted order remains valid and avoids another DB sort.
        self._rewind_pool_cursors()

    def _rewind_pool_cursors(self) -> None:
        for key in list(self._scheduler_pool_cache):
            if (
                isinstance(key, tuple)
                and key
                and key[0] in {"scheduler_priority_cursor", "scheduler_random_cursor"}
            ):
                self._scheduler_pool_cache.pop(key, None)

    def _pick(
        self,
        use_tags: bool,
        tag_weights: dict,
        force_card_type=None,
        force_mode=None,
        *,
        topics_filter_override: str | None = None,
        items_filter_override: str | None = None,
        pdf_filter_override: str | None = None,
        youtube_filter_override: str | None = None,
        webpage_filter_override: str | None = None,
    ) -> bool:
        balancing_counts = self.scheduler_counts
        if self._document_item_counts:
            balancing_counts = {**self.scheduler_counts, "type": dict(self.scheduler_counts["type"])}
            for kind, amount in self._document_item_counts.items():
                balancing_counts["type"][kind] -= amount
                balancing_counts["type"]["items"] = balancing_counts["type"].get("items", 0) + amount
        result = get_card_from_scheduler(
            counts=balancing_counts,
            topics_rate=self.cfg.topics_rate,
            random_rate=self.cfg.random_rate,
            use_tags=use_tags,
            tag_weights=tag_weights,
            exclude_ids=self.picked_ids,
            force_card_type=force_card_type,
            force_mode=force_mode,
            topics_filter=self.topics_filter if topics_filter_override is None else topics_filter_override,
            items_filter=self.items_filter if items_filter_override is None else items_filter_override,
            ready_filter=self.cfg.ready_filter,
            pdf_rate=self.cfg.pdf_rate,
            pdf_filter=self.pdf_filter if pdf_filter_override is None else pdf_filter_override,
            youtube_filter=self.youtube_filter if youtube_filter_override is None else youtube_filter_override,
            webpage_filter=self.webpage_filter if webpage_filter_override is None else webpage_filter_override,
            addon_dir=self.addon_dir,
            priority_lower_is_more_important=self.cfg.priority_lower_is_more_important,
            allow_content_tag_fallback=bool(getattr(self.cfg, "allow_content_tag_fallback", False)),
            include_rest=bool(getattr(self.cfg, "include_rest", True)),
            pool_cache=self._scheduler_pool_cache,
            refill_pools=self._refill_pools,
            col=self.col,
            topic_classifier=self.topic_classifier,
            profile=self.profile,
            session_tag_pools=self._session_tag_pools,
        )
        if result.card is None:
            return False
        study_kind = getattr(result, "study_kind", None)
        if study_kind == "items" and result.card_type in {"pdf", "epub"}:
            kind = result.card_type
            self._document_item_counts[kind] = self._document_item_counts.get(kind, 0) + 1
        _record_selected_card(
            card_id=result.card,
            card_type=result.card_type,
            tag=result.tag,
            mode=result.mode,
            stage="scheduler",
            selected_ids=self.selected_ids,
            picked_meta=self.picked_meta,
            added_to_filtered=self.picked_ids,
            scheduler_counts=self.scheduler_counts,
            session_counts=self.session_counts,
            extra_meta={"study_kind": study_kind} if study_kind else None,
        )
        return True

    def _phase_retry_budget(self, target: int, current: int) -> tuple[int, int]:
        deficit = max(1, target - current)
        return max(deficit * 12, 24), max(deficit * 4, 8)

    def _picked_content_type_count(self, content_type: str) -> int:
        if content_type in {"topics", "items"}:
            counts = self.session_counts.get("type") or {}
            document_items = sum(self._document_item_counts.values())
            if content_type == "items":
                return int(counts.get("items", 0) or 0) + document_items
            return sum(int(counts.get(kind, 0) or 0) for kind in ("topics", "pdf", "epub")) - document_items
        if content_type == "pdf":
            return sum(
                int((self.session_counts.get("type") or {}).get(kind, 0) or 0)
                for kind in ("pdf", "epub")
            )
        return int((self.session_counts.get("type") or {}).get(content_type, 0) or 0)

    def _pick_ordered_priority_until(self, total_target_count: int) -> None:
        tag_weights = getattr(self.cfg, "tag_weights", {}) or {}
        content_weights = getattr(self.cfg, "content_type_weights", {}) or {}
        tag_targets = None
        for order, tier_entries in self._priority_tiers:
            if len(self.selected_ids) >= total_target_count:
                break

            quota_targets: dict[str, int] = {}
            candidates_by_entry: dict[str, dict[int, tuple[str, str | None]]] = {}
            entry_meta: dict[str, dict] = {}
            for entry in tier_entries:
                kind, value = entry["kind"], entry["value"]
                entry_key = _priority_entry_key(kind, value)
                if kind == "tag":
                    if value not in tag_weights:
                        continue
                    if tag_targets is None:
                        tag_targets = _ordered_tag_quota_targets(self.cfg, total_target_count)
                    quota_target = tag_targets.get(value, 0)
                else:
                    quota_target = round(float(content_weights.get(value, 0.0) or 0.0) * total_target_count)
                if quota_target <= self.ordered_priority_picked.get(entry_key, 0):
                    continue
                quota_targets[entry_key] = quota_target
                entry_meta[entry_key] = entry

                if kind == "tag":
                    entry_candidates = _collect_tag_priority_candidates(
                        self.cfg,
                        tag=value,
                        topics_filter=self.topics_filter,
                        items_filter=self.items_filter,
                        pdf_filter=self.pdf_filter,
                        youtube_filter=self.youtube_filter,
                        webpage_filter=self.webpage_filter,
                        col=self.col,
                        topic_classifier=self.topic_classifier,
                    )
                else:
                    entry_candidates = _collect_content_type_priority_candidates(
                        cfg=self.cfg,
                        content_type=value,
                        pdf_filter=self.pdf_filter,
                        youtube_filter=self.youtube_filter,
                        webpage_filter=self.webpage_filter,
                        col=self.col,
                    )

                candidates_by_entry[entry_key] = entry_candidates

            if not quota_targets:
                continue

            sort_kwargs = {
                "addon_dir": self.addon_dir,
                "lower_is_more_important": self.cfg.priority_lower_is_more_important,
            }
            if self.col is not None:
                sort_kwargs["col"] = self.col
            if self.profile is not None:
                sort_kwargs["profile"] = self.profile
            if self._refill_pools is not None and total_target_count == len(self.selected_ids) + 1:
                sort_kwargs["first_live_only"] = True
            tier_ids = dict.fromkeys(cid for candidates in candidates_by_entry.values() for cid in candidates
                                     if cid not in self.picked_ids)
            ordered_tier_ids = card_utils.sort_cards_for_priority_mode(list(tier_ids), **sort_kwargs)
            selected = []
            slots = total_target_count - len(self.selected_ids)
            for card_id in ordered_tier_ids:
                if len(selected) >= slots:
                    break
                selected_entry_key = next(
                    (
                        key for key, target in quota_targets.items()
                        if self.ordered_priority_picked.get(key, 0) < target and card_id in candidates_by_entry[key]
                    ),
                    None,
                )
                if selected_entry_key is None:
                    continue

                self.ordered_priority_picked[selected_entry_key] = (
                    self.ordered_priority_picked.get(selected_entry_key, 0) + 1
                )
                selected.append((card_id, selected_entry_key, *candidates_by_entry[selected_entry_key][card_id]))

            unclassified = [cid for cid, _, kind, _ in selected if kind == "unclassified"]
            topics = set()
            if unclassified:
                topic_ids, _ = card_utils.partition_topic_items(self.col, self.topic_classifier, unclassified)
                topics = set(topic_ids)
            for card_id, selected_entry_key, card_type, tag in selected:
                if card_type == "unclassified":
                    card_type = "topics" if card_id in topics else "items"
                if self._refill_pools is not None:
                    pool_filter = getattr(self, f"{card_type}_filter")
                    ready = self.cfg.ready_filter if card_type in {"topics", "items"} else None
                    self._refill_pools[card_id] = card_utils.CandidatePool(card_type, pool_filter, tag, ready)
                if card_type == "pdf":
                    card_type = _resolved_document_type(card_id, col=self.col)
                _record_selected_card(
                    card_id=card_id,
                    card_type=card_type,
                    tag=tag,
                    mode="priority",
                    stage="ordered_priority",
                    selected_ids=self.selected_ids,
                    picked_meta=self.picked_meta,
                    added_to_filtered=self.picked_ids,
                    scheduler_counts=self.scheduler_counts,
                    session_counts=self.session_counts,
                    extra_meta={
                        "priority_order": order,
                        "priority_order_kind": entry_meta[selected_entry_key]["kind"],
                        "priority_order_value": entry_meta[selected_entry_key]["value"],
                    },
                )

    def _pick_strict_until(self, total_target_count: int) -> None:
        for phase_id in self.cfg.phase_order:
            if not self.cfg.phases_enabled.get(phase_id, True):
                continue
            if len(self.selected_ids) >= total_target_count:
                break

            if phase_id == "content_types" and self.cfg.content_type_weights:
                for ct, weight in self.cfg.content_type_weights.items():
                    if weight <= 0:
                        continue
                    ct_target = round(weight * total_target_count)
                    current_count = self._picked_content_type_count(ct)
                    max_attempts, max_misses = self._phase_retry_budget(ct_target, current_count)
                    _attempt_pick_loop(
                        pick_fn=lambda ct=ct: self._pick(
                            use_tags=self.remaining_use_tags,
                            tag_weights=self.fill_tag_weights,
                            force_card_type=ct,
                            topics_filter_override=self.remaining_topics_filter,
                            items_filter_override=self.remaining_items_filter,
                            pdf_filter_override=self.remaining_pdf_filter,
                            youtube_filter_override=self.remaining_youtube_filter,
                            webpage_filter_override=self.remaining_webpage_filter,
                        ),
                        target_reached_fn=lambda ct=ct, ct_target=ct_target: (
                            self._picked_content_type_count(ct) >= ct_target
                            or len(self.selected_ids) >= total_target_count
                        ),
                        max_attempts=max_attempts,
                        max_consecutive_misses=max_misses,
                    )

            elif phase_id == "tags" and self.cfg.use_tags:
                ordered = sorted(self.remaining_tag_weights.items(), key=lambda x: x[1], reverse=True)
                for tag, weight in ordered:
                    tag_target = round(weight * total_target_count)
                    current_count = int((self.session_counts.get("tags") or {}).get(tag, 0) or 0)
                    max_attempts, max_misses = self._phase_retry_budget(tag_target, current_count)
                    _attempt_pick_loop(
                        pick_fn=lambda tag=tag: self._pick(use_tags=True, tag_weights={tag: 1.0}),
                        target_reached_fn=lambda tag=tag, tag_target=tag_target: (
                            int((self.session_counts.get("tags") or {}).get(tag, 0) or 0) >= tag_target
                            or len(self.selected_ids) >= total_target_count
                        ),
                        max_attempts=max_attempts,
                        max_consecutive_misses=max_misses,
                    )

            elif phase_id == "type":
                topics_target = round(self.cfg.topics_rate * total_target_count)
                items_target = total_target_count - topics_target
                for forced_type, type_target in [
                    ("topics", topics_target),
                    ("items", items_target),
                ]:
                    current_count = self._picked_content_type_count(forced_type)
                    max_attempts, max_misses = self._phase_retry_budget(type_target, current_count)
                    _attempt_pick_loop(
                        pick_fn=lambda forced_type=forced_type: self._pick(
                            use_tags=self.remaining_use_tags,
                            tag_weights=self.fill_tag_weights,
                            force_card_type=forced_type,
                            topics_filter_override=self.remaining_topics_filter,
                            items_filter_override=self.remaining_items_filter,
                            pdf_filter_override=self.remaining_pdf_filter,
                            youtube_filter_override=self.remaining_youtube_filter,
                            webpage_filter_override=self.remaining_webpage_filter,
                        ),
                        target_reached_fn=lambda forced_type=forced_type, type_target=type_target: (
                            self._picked_content_type_count(forced_type) >= type_target
                            or len(self.selected_ids) >= total_target_count
                        ),
                        max_attempts=max_attempts,
                        max_consecutive_misses=max_misses,
                    )

            elif phase_id == "mode":
                priority_target = round((1 - self.cfg.random_rate) * total_target_count)
                random_target = total_target_count - priority_target
                for forced_mode, mode_target in [
                    ("priority", priority_target),
                    ("random", random_target),
                ]:
                    current_count = int((self.session_counts.get("mode") or {}).get(forced_mode, 0) or 0)
                    max_attempts, max_misses = self._phase_retry_budget(mode_target, current_count)
                    _attempt_pick_loop(
                        pick_fn=lambda forced_mode=forced_mode: self._pick(
                            use_tags=self.remaining_use_tags,
                            tag_weights=self.fill_tag_weights,
                            force_mode=forced_mode,
                            topics_filter_override=self.remaining_topics_filter,
                            items_filter_override=self.remaining_items_filter,
                            pdf_filter_override=self.remaining_pdf_filter,
                            youtube_filter_override=self.remaining_youtube_filter,
                            webpage_filter_override=self.remaining_webpage_filter,
                        ),
                        target_reached_fn=lambda forced_mode=forced_mode, mode_target=mode_target: (
                            int((self.session_counts.get("mode") or {}).get(forced_mode, 0) or 0) >= mode_target
                            or len(self.selected_ids) >= total_target_count
                        ),
                        max_attempts=max_attempts,
                        max_consecutive_misses=max_misses,
                    )

        if self.cfg.include_rest or not self.cfg.use_tags:
            _attempt_pick_loop(
                pick_fn=self._pick_rest,
                target_reached_fn=lambda: len(self.selected_ids) >= total_target_count,
                max_attempts=max(total_target_count * 12, 120),
                max_consecutive_misses=max(total_target_count * 2, 20),
            )

    def _pick_soft_until(self, total_target_count: int) -> None:
        _attempt_pick_loop(
            pick_fn=lambda: self._pick(
                use_tags=self.remaining_use_tags,
                tag_weights=self.fill_tag_weights,
                topics_filter_override=self.remaining_topics_filter,
                items_filter_override=self.remaining_items_filter,
                pdf_filter_override=self.remaining_pdf_filter,
                youtube_filter_override=self.remaining_youtube_filter,
                webpage_filter_override=self.remaining_webpage_filter,
            ),
            target_reached_fn=lambda: len(self.selected_ids) >= total_target_count,
            max_attempts=max(total_target_count * 20, 200),
            max_consecutive_misses=max(total_target_count * 3, 30),
        )
        if self.remaining_use_tags and self.cfg.include_rest and len(self.selected_ids) < total_target_count:
            _attempt_pick_loop(
                pick_fn=self._pick_rest,
                target_reached_fn=lambda: len(self.selected_ids) >= total_target_count,
                max_attempts=max(total_target_count * 12, 120),
                max_consecutive_misses=max(total_target_count * 2, 20),
            )

    def _pick_rest(self) -> bool:
        tags = self.cfg.tag_weights if self.cfg.use_tags else {}
        return self._pick(
            use_tags=bool(tags),
            tag_weights={NO_TAGS_KEY: 1.0} if tags else {},
            topics_filter_override=exclude_tags_from_filter(self.remaining_topics_filter, tags),
            items_filter_override=exclude_tags_from_filter(self.remaining_items_filter, tags),
            pdf_filter_override=exclude_tags_from_filter(self.remaining_pdf_filter, tags),
            youtube_filter_override=exclude_tags_from_filter(self.remaining_youtube_filter, tags),
            webpage_filter_override=exclude_tags_from_filter(self.remaining_webpage_filter, tags),
        )


def select_session_cards(
    cfg,
    addon_dir: str,
    *,
    branch_scope: dict | None = None,
    col=None,
    topic_classifier=None,
    profile: str | None = None,
    session_deck_name: str | None = None,
    reading_plan: ReadingPlan = ReadingPlan(),
) -> SessionSelectionResult:
    """Run the scheduler pick loop and return selected card IDs + pick metadata."""
    picker = SessionPicker(
        cfg,
        addon_dir,
        branch_scope=branch_scope,
        col=col,
        topic_classifier=topic_classifier,
        profile=profile,
        session_deck_name=session_deck_name,
        reading_plan=reading_plan,
    )
    picker.pick_until(cfg.session_card_count)
    return picker.result()

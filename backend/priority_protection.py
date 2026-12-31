"""Read the most important cards still due in today's profile-wide pool."""

from __future__ import annotations

from dataclasses import dataclass
import time

from .cards import partition_topic_items
from .db import get_connection
from .priority_manager import get_sort_priorities
from .reading_plan import ReadingPlan
from .session_selection import reading_plan_admission
from .statistics import _logical_day_bounds_ms
from .topic_scheduler import TopicCardClassifier


PROTECTION_KINDS = ("items", "topics")


def get_priority_goals(addon_dir: str, profile: str) -> dict[str, float | None]:
    goals: dict[str, float | None] = dict.fromkeys(PROTECTION_KINDS)
    goals.update(get_connection(addon_dir, profile).execute(
        "SELECT card_kind, target FROM priority_protection_goals",
    ).fetchall())
    return goals


def set_priority_goals(
    addon_dir: str, profile: str, goals: dict[str, float | None],
) -> dict[str, float | None]:
    """Replace both goal preferences atomically. None disables a goal."""
    targets: dict[str, float | None] = {}
    for kind in PROTECTION_KINDS:
        target = goals[kind]
        if target is not None and (isinstance(target, bool) or not 0 <= target <= 100):
            raise ValueError("A priority goal must be between 0 and 100.")
        targets[kind] = round(target, 4) if target is not None else None
    with get_connection(addon_dir, profile) as conn:
        for kind, target in targets.items():
            if target is None:
                conn.execute("DELETE FROM priority_protection_goals WHERE card_kind = ?", (kind,))
            else:
                conn.execute(
                    "INSERT INTO priority_protection_goals (card_kind, target) VALUES (?, ?) "
                    "ON CONFLICT(card_kind) DO UPDATE SET target = excluded.target",
                    (kind, target),
                )
    return targets


@dataclass(frozen=True)
class ProtectionCard:
    card_id: int
    title: str
    deferred: bool


@dataclass(frozen=True)
class ProtectionCutoff:
    priority: float | None = None
    cards: tuple[ProtectionCard, ...] = ()
    lower_is_more_important: bool = True

    def reaches_goal(self, target: float) -> bool:
        """A card tied with the target still needs to be covered."""
        if self.priority is None:
            return True
        if self.lower_is_more_important:
            return self.priority > target
        return self.priority < target


def priority_protection_from_collection(
    collection, addon_dir: str, profile: str, day_end_time: str, *,
    classifier: TopicCardClassifier, plan: ReadingPlan,
    lower_is_more_important: bool, should_cancel=None,
) -> dict[str, ProtectionCutoff] | None:
    """Use home due dates and the current logical day's rescheduling answers.

    Buried cards keep their home due dates. Counting them keeps a skip or
    temporary postpone from making protection appear to improve.
    """
    _, waiting = reading_plan_admission(plan, col=collection)
    start, end = _logical_day_bounds_ms(day_end_time)
    today = int(collection.sched.today)
    now = int(time.time())
    # Filtered-deck positions and preview delays live in due. The original
    # value can legitimately be zero (a review scheduled on collection day 0).
    # Learning cards use either a Unix timestamp or an Anki day number. When
    # burying replaces the queue, the original scale is still visible in due.
    # Native early reviews in rescheduling filtered decks use type 3 too.
    # Their previous interval or scheduling factor distinguishes them from Preview.
    # Keep SELECT as the first SQL keyword. Anki's DB proxy clears Undo for WITH.
    rows = collection.db.all(
        """
        SELECT id, queue IN (-3, -2) FROM (
            SELECT id, type, queue, CASE WHEN odid != 0 THEN odue ELSE due END AS home_due
            FROM cards WHERE type IN (1, 2, 3) AND queue IN (-3, -2, 1, 2, 3, 4)
        )
        WHERE CASE
            WHEN type IN (1, 3) AND home_due >= 1000000000 THEN home_due <= ?
            ELSE home_due <= ?
        END
        AND id NOT IN (
            SELECT cid FROM revlog WHERE id >= ? AND id < ?
            AND (type IN (0, 1, 2) OR (type = 3 AND (lastIvl > 0 OR factor > 0)))
            AND ease BETWEEN 1 AND 4
        )
        """,
        now, today, start, end,
    )
    if should_cancel is not None and should_cancel():
        return None

    due = {cid: bool(deferred) for cid, deferred in rows if cid not in waiting}
    empty_cutoff = ProtectionCutoff(lower_is_more_important=lower_is_more_important)
    if not due:
        return dict.fromkeys(PROTECTION_KINDS, empty_cutoff)

    topics, items = partition_topic_items(collection, classifier, due)
    if should_cancel is not None and should_cancel():
        return None

    priorities = get_sort_priorities(addon_dir, profile, list(due))
    most_important = min if lower_is_more_important else max
    cutoffs = {}
    for kind, card_ids in (("items", items), ("topics", topics)):
        if not card_ids:
            cutoffs[kind] = empty_cutoff
            continue
        priority = most_important(priorities.get(cid, 50.0) for cid in card_ids)
        tied = [cid for cid in card_ids if priorities.get(cid, 50.0) == priority]
        cards = []
        for offset in range(0, len(tied), 500):
            if should_cancel is not None and should_cancel():
                return None
            batch = tied[offset:offset + 500]
            slots = ",".join("?" for _ in batch)
            titles = collection.db.all(
                "SELECT c.id, substr(n.sfld, 1, 300) FROM cards c "
                f"JOIN notes n ON n.id = c.nid WHERE c.id IN ({slots})",
                *batch,
            )
            cards.extend(ProtectionCard(cid, str(title or ""), due[cid]) for cid, title in titles)
        cards.sort(key=lambda card: (card.title.casefold(), card.card_id))
        cutoffs[kind] = ProtectionCutoff(priority, tuple(cards), lower_is_more_important)
    return cutoffs

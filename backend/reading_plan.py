"""Profile-local reading order and explicit completion."""

from collections.abc import Mapping
from dataclasses import dataclass
from itertools import islice
import json
import re
from uuid import uuid4


READING_PLANS_KEY = "bookshelf_reading_plan_by_profile"
MAX_PLAN_BOOKS = 500
REVIEWER_DONE_KEY = "incrp"
_LEGACY_ENTRY_TOKEN = "legacy"
_ENTRY_TOKEN_RE = re.compile(r"[0-9a-f]{16}")


def _new_entry_token() -> str:
    return uuid4().hex[:16]


@dataclass(frozen=True)
class ReadingPlan:
    order: tuple[int, ...] = ()
    completed: frozenset[int] = frozenset()
    entry_tokens: tuple[tuple[int, str], ...] = ()

    @classmethod
    def from_record(cls, value) -> "ReadingPlan":
        if not isinstance(value, Mapping) or not isinstance(value.get("order"), list):
            return cls()
        order = tuple(dict.fromkeys(
            cid for cid in islice(value["order"], MAX_PLAN_BOOKS)
            if type(cid) is int and 0 < cid < 2**63
        ))
        raw_completed = value.get("completed")
        completed = {
            cid for cid in islice(raw_completed, MAX_PLAN_BOOKS) if type(cid) is int
        } if isinstance(raw_completed, list) else set()
        raw_tokens = value.get("entry_tokens")
        tokens = tuple(
            (cid, token) for cid in order
            if isinstance(token := raw_tokens.get(str(cid)), str) and _ENTRY_TOKEN_RE.fullmatch(token)
        ) if isinstance(raw_tokens, Mapping) else ()
        return cls(order, frozenset(completed.intersection(order)), tokens)

    def record(self) -> dict:
        record: dict = {"order": list(self.order), "completed": [cid for cid in self.order if cid in self.completed]}
        if self.entry_tokens:
            record["entry_tokens"] = {str(cid): token for cid, token in self.entry_tokens}
        return record

    def with_order(self, order: tuple[int, ...]) -> "ReadingPlan":
        prior_tokens = dict(self.entry_tokens)
        prior_ids = set(self.order)
        tokens = tuple((cid, prior_tokens[cid] if cid in prior_tokens else _new_entry_token())
                       for cid in order if cid in prior_tokens or cid not in prior_ids)
        return ReadingPlan(order, self.completed.intersection(order), tokens)

    def with_completion(self, card_id: int, *, complete: bool) -> "ReadingPlan":
        if complete:
            return ReadingPlan(self.order, self.completed | {card_id}, self.entry_tokens)
        # An explicit reopen takes precedence over an earlier native Done,
        # even if Anki later redoes an action for the previous plan entry.
        tokens = dict(self.entry_tokens)
        tokens[card_id] = _new_entry_token()
        return ReadingPlan(self.order, self.completed - {card_id},
                           tuple((cid, tokens[cid]) for cid in self.order if cid in tokens))

    def reviewer_token(self, card_id: int) -> str | None:
        if card_id in self.order and card_id not in self.completed:
            return dict(self.entry_tokens).get(card_id, _LEGACY_ENTRY_TOKEN)
        return None

    def completed_books(self, available_ids, *, col=None) -> frozenset[int]:
        """Include undoable reviewer completions for the current plan entries."""
        candidates = set(self.order).intersection(available_ids).difference(self.completed)
        db = getattr(col, "db", None)
        if not candidates or db is None:
            return self.completed

        # Anki stores the card custom-data JSON string under cd in cards.data.
        # Fetch it in one bounded read, including for suspended cards.
        slots = ",".join("?" for _ in candidates)
        rows = db.all(
            f"SELECT id, CASE WHEN json_valid(data) THEN json_extract(data, '$.cd') END "
            f"FROM cards WHERE id IN ({slots})",
            *sorted(candidates),
        )
        tokens = dict(self.entry_tokens)
        completed = set(self.completed)
        for cid, data in rows:
            try:
                marker = json.loads(data or "{}")
            except (TypeError, ValueError):
                continue
            if isinstance(marker, dict) and marker.get(REVIEWER_DONE_KEY) == tokens.get(cid, _LEGACY_ENTRY_TOKEN):
                completed.add(cid)
        return frozenset(completed)

    def pending(self, available_ids, *, col=None) -> tuple[int, ...]:
        completed = self.completed_books(available_ids, col=col)
        return tuple(cid for cid in self.order if cid in available_ids and cid not in completed)


def reading_plan_from_config(config: Mapping, profile: str) -> ReadingPlan:
    plans = config.get(READING_PLANS_KEY)
    return ReadingPlan.from_record(plans.get(profile)) if isinstance(plans, Mapping) else ReadingPlan()


def normalize_reading_plans(plans) -> dict:
    if not isinstance(plans, Mapping):
        return {}
    return {
        profile: plan.record()
        for profile, value in plans.items()
        if isinstance(profile, str) and 0 < len(profile) <= 255
        and (plan := ReadingPlan.from_record(value)).order
    }

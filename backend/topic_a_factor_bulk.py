"""Bulk helpers for topic-card A-factor updates."""

try:
    from .db import set_topic_a_factors
except ImportError:
    from db import set_topic_a_factors  # type: ignore


def _topic_intervals_via_cards(card_ids, get_card, is_topic_card):
    intervals = []
    skipped = 0
    for cid in card_ids:
        try:
            card = get_card(cid)
        except Exception:
            continue
        try:
            eligible = is_topic_card(card)
        except Exception:
            eligible = False
        if eligible:
            intervals.append((cid, getattr(card, "ivl", 0)))
        else:
            skipped += 1
    return intervals, skipped


def selected_topic_intervals(card_ids, *, collection, classifier):
    """Return (topic id/interval pairs, item count) for a captured selection."""
    try:
        from .cards import _bulk_classify_candidate_ids, _supports_bulk_topic_classification
        from .topic_scheduler import is_topic_card
    except ImportError:
        from cards import _bulk_classify_candidate_ids, _supports_bulk_topic_classification
        from topic_scheduler import is_topic_card

    partition = None
    if _supports_bulk_topic_classification(collection, classifier):
        partition = _bulk_classify_candidate_ids(card_ids, collection=collection, classifier=classifier)
    if partition is None:
        return _topic_intervals_via_cards(
            card_ids, collection.get_card, lambda card: is_topic_card(card, classifier=classifier, col=collection),
        )
    topics, items = partition
    intervals = []
    for start in range(0, len(topics), 900):
        batch = topics[start:start + 900]
        marks = ",".join("?" for _ in batch)
        intervals.extend(collection.db.all(f"SELECT id, ivl FROM cards WHERE id IN ({marks})", *batch))
    return intervals, len(items)


def apply_bulk_topic_a_factor(
    addon_dir: str,
    profile: str,
    card_ids,
    a_factor: float,
    *,
    get_card=None,
    is_topic_card=None,
    collection=None,
    classifier=None,
    still_current=None,
) -> dict[str, int] | None:
    """Set one A-factor for the selected topic cards.

    Non-topic cards are intentionally skipped because Incremento only uses
    A-factor scheduling for topic cards.
    """
    value = round(float(a_factor), 3)
    if not 1.1 <= value <= 100.0:
        raise ValueError("A-Factor must be between 1.1 and 100.0")

    normalized_ids: list[int] = []
    seen: set[int] = set()
    for raw_card_id in card_ids or []:
        try:
            card_id = int(raw_card_id)
        except Exception:
            continue
        if card_id in seen:
            continue
        seen.add(card_id)
        normalized_ids.append(card_id)

    if collection is not None:
        eligible_cards, skipped = selected_topic_intervals(normalized_ids, collection=collection, classifier=classifier)
    else:
        eligible_cards, skipped = _topic_intervals_via_cards(normalized_ids, get_card, is_topic_card)
    errors = len(normalized_ids) - skipped - len(eligible_cards)
    if still_current is not None and not still_current():
        return None
    try:
        set_topic_a_factors(addon_dir, profile, eligible_cards, value)
        updated = len(eligible_cards)
    except Exception:
        errors += len(eligible_cards)
        updated = 0

    return {
        "selected": len(normalized_ids),
        "updated": updated,
        "skipped": skipped,
        "errors": errors,
    }

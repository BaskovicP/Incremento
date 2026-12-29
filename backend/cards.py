import re
import weakref
from typing import NamedTuple

from aqt import mw

try:
    from .priority_manager import get_sort_priorities
    from .epub_manager import DOCUMENT_FILTER, EPUB_NOTE_TYPE
    from .topic_scheduler import is_topic_card, resolve_topic_card_classifier
    from .paths import get_active_profile as _active_profile
    from .topic_review_actions import reader_revisit_filter
except ImportError:
    from priority_manager import get_sort_priorities  # type: ignore
    from epub_manager import DOCUMENT_FILTER, EPUB_NOTE_TYPE  # type: ignore
    from topic_scheduler import is_topic_card, resolve_topic_card_classifier  # type: ignore
    from paths import get_active_profile as _active_profile  # type: ignore
    from topic_review_actions import reader_revisit_filter

all_ready_cards_filter = "(is:new OR (is:learn is:due) OR (is:review is:due)) -is:suspended"
PDF_NOTE_TYPE = "Incremento PDF"
_TOPIC_ITEM_CACHE: dict[tuple, tuple[object, tuple[int, ...]]] = {}
_SQL_VARIABLE_CHUNK_SIZE = 900
_SESSION_TAG_BATCH_THRESHOLD = 6
_MIN_SHARED_TAGS = 12
_MAX_SHARED_TAGS = 256
_MAX_SHARED_TAG_CANDIDATES = 50_000
_MAX_SHARED_TAG_MEMBERSHIPS = 200_000
_LITERAL_SESSION_TAG = re.compile(r"[a-zA-Z0-9-]+(?:::[a-zA-Z0-9-]+)*")


def _collection(col=None):
    return col if col is not None else mw.col


def _card_due_map(card_ids, *, col=None) -> dict[int, int]:
    """Return due values for card_ids without exceeding SQLite variable limits."""
    due_map: dict[int, int] = {}
    ids = list(card_ids)
    try:
        collection = _collection(col)
        database = collection.db
    except AttributeError:
        # Unit-level callers and shutdown races may not have a live Anki
        # collection. Priority ordering can still use explicit priorities and
        # stable card ids without due-date tie breaking.
        return due_map
    for start in range(0, len(ids), _SQL_VARIABLE_CHUNK_SIZE):
        chunk = ids[start : start + _SQL_VARIABLE_CHUNK_SIZE]
        if not chunk:
            continue
        placeholders = ",".join("?" * len(chunk))
        rows = database.all(
            f"SELECT id, due FROM cards WHERE id IN ({placeholders})", *chunk
        )
        due_map.update({row[0]: row[1] for row in rows})
    return due_map


def _sort_by_due(card_ids, *, col=None):
    """Return card_ids sorted by ascending due date (most overdue first).

    Fetches due dates in bounded chunks to avoid SQLite's variable limit.
    """
    if not card_ids:
        return list(card_ids)
    ids = list(card_ids)
    due_map = _card_due_map(ids, col=col)
    ids.sort(key=lambda cid: due_map.get(cid, 0))
    return ids


def clear_topic_item_cache() -> None:
    _TOPIC_ITEM_CACHE.clear()


def _collection_identity_ref(collection):
    """Return an identity reference without retaining normal collections."""
    try:
        return weakref.ref(collection)
    except TypeError:
        # Some lightweight wrappers cannot be weak-referenced. Retaining those
        # until this bounded cache is cleared is safer than trusting a reused id().
        return lambda: collection


def sort_cards_for_priority_mode(
    card_ids,
    addon_dir: str | None = None,
    lower_is_more_important: bool = True,
    *,
    col=None,
    profile: str | None = None,
    first_live_only: bool = False,
):
    """Return card_ids ordered for priority mode using priority first, due second."""
    if not card_ids:
        return list(card_ids)

    ids = list(card_ids)
    priority_map = {}
    if addon_dir:
        resolved_profile = profile if profile is not None else _active_profile()
        priority_map = get_sort_priorities(addon_dir, resolved_profile, ids)

    if first_live_only and col is not None and len(ids) > _SQL_VARIABLE_CHUNK_SIZE:
        if priority_map:
            best = min if lower_is_more_important else max
            priority = best(priority_map.get(cid, 50) for cid in ids)
            ids = [cid for cid in ids if priority_map.get(cid, 50) == priority]
        return _first_live_card_by_due(col, ids)

    due_map = _card_due_map(ids, col=col)
    if lower_is_more_important:
        ids.sort(
            key=lambda cid: (
                priority_map.get(cid, 50.0),
                due_map.get(cid, 0),
                cid,
            )
        )
    else:
        ids.sort(
            key=lambda cid: (
                -priority_map.get(cid, 50.0),
                due_map.get(cid, 0),
                cid,
            )
        )
    return ids[:1] if first_live_only else ids


def _first_live_card_by_due(col, ids):
    """Find the earliest live candidate without transferring every card's due value."""
    if len(ids) == 1:
        return ids
    # For a dense pool, its earliest member often appears in the collection's
    # first few rows by due. Keep the collection scan bounded by the pool size.
    if len(ids) > _SQL_VARIABLE_CHUNK_SIZE and not col.db.all(
        "SELECT 1 FROM cards LIMIT 1 OFFSET ?", 2 * len(ids)
    ):
        candidates = set(ids)
        for cid, in col.db.all("SELECT id FROM cards ORDER BY due, id LIMIT 64"):
            if cid in candidates:
                return [cid]
    # The minimum of the chunk minima is the exact minimum of the pool.
    minima = []
    for start in range(0, len(ids), _SQL_VARIABLE_CHUNK_SIZE):
        batch = ids[start:start + _SQL_VARIABLE_CHUNK_SIZE]
        params = ",".join("?" for _ in batch)
        minima.extend(col.db.all(f"SELECT due, id FROM cards WHERE id IN ({params}) ORDER BY due, id LIMIT 1", *batch))
    return [min(minima)[1]] if minima else []


def get_all_ready_card_ids(*, col=None):
    return _collection(col).find_cards(all_ready_cards_filter)


def _normalized_query(*parts: str) -> str:
    return " ".join(str(part or "").strip() for part in parts if str(part or "").strip()).strip()


class CandidatePool(NamedTuple):
    """The Anki search and Topic/Item classification that produced a scheduler pick."""

    kind: str
    search: str
    tag: str | None = None
    ready_filter: str | None = None

    def matching_ids(self, ids, *, admission: str, col, topic_classifier):
        ready = self.ready_filter
        if ready is None:  # Media pools use their explicit Revisit date.
            ready = f"-is:suspended {reader_revisit_filter(col)}"
        search = _normalized_query(self.search, f"tag:{self.tag}" if self.tag else "", ready)
        matches = set()
        for start in range(0, len(ids), _SQL_VARIABLE_CHUNK_SIZE):
            batch = ids[start:start + _SQL_VARIABLE_CHUNK_SIZE]
            restricted = f"cid:{','.join(map(str, batch))} {admission} ({search})"
            eligible = col.find_cards(restricted)
            if eligible and self.kind in {"topics", "items", "pdf_topics"}:
                classifier = topic_classifier or resolve_topic_card_classifier()
                topics, items = partition_topic_items(col, classifier, eligible)
                eligible = items if self.kind == "items" else topics
            matches.update(eligible)
        return matches


def _supports_bulk_topic_classification(collection, classifier) -> bool:
    """Return whether the real Anki collection can use the batch classifier.

    Lightweight mocks and third-party wrappers keep the historical card API
    path.  The shipped Anki ``Collection`` has a stable cards/notes schema and
    is safe to classify with one bounded SQL scan instead of loading every
    card and note through the backend separately.
    """
    collection_type = type(collection)
    if (
        collection_type.__module__ != "anki.collection"
        or collection_type.__name__ != "Collection"
    ):
        return False
    return (
        isinstance(getattr(classifier, "enabled_note_type_names", None), frozenset)
        and isinstance(getattr(classifier, "topic_tags", None), frozenset)
        and isinstance(getattr(classifier, "item_tags", None), frozenset)
        and isinstance(getattr(classifier, "topics_deck_name", None), str)
    )


def _bulk_classify_candidate_ids(
    candidate_ids,
    *,
    collection,
    classifier,
    tags_by_id: dict[int, list[str]] | None = None,
    tag_rows_by_id: dict[int, tuple[int, str]] | None = None,
) -> tuple[list[int], list[int]] | None:
    """Partition due-ordered candidates without per-card backend round trips.

    Return ``None`` only when the optimized path itself is unavailable, which
    lets callers fall back to ``is_topic_card()``.  Missing/corrupt card rows
    are omitted just as they are when ``Collection.get_card()`` fails.
    """
    ordered_ids = [int(card_id) for card_id in candidate_ids]
    if not ordered_ids:
        return [], []

    metadata: dict[int, tuple[int, int, int, str]] = {}
    due_column = ", c.due" if tag_rows_by_id is not None else ""
    try:
        for start in range(0, len(ordered_ids), _SQL_VARIABLE_CHUNK_SIZE):
            chunk = ordered_ids[start : start + _SQL_VARIABLE_CHUNK_SIZE]
            placeholders = ",".join("?" * len(chunk))
            rows = collection.db.all(
                f"SELECT c.id, c.did, c.odid, n.mid, n.tags{due_column} "
                "FROM cards c JOIN notes n ON n.id = c.nid "
                f"WHERE c.id IN ({placeholders})",
                *chunk,
            )
            for row in rows:
                if tag_rows_by_id is None:
                    card_id, deck_id, original_deck_id, note_type_id, raw_tags = row
                else:
                    card_id, deck_id, original_deck_id, note_type_id, raw_tags, due = row
                    tag_rows_by_id[int(card_id)] = (int(due), str(raw_tags or ""))
                metadata[int(card_id)] = (
                    int(deck_id or 0),
                    int(original_deck_id or 0),
                    int(note_type_id or 0),
                    str(raw_tags or ""),
                )
    except Exception:
        return None

    model_names: dict[int, str] = {}
    deck_names: dict[int, str] = {}

    def _model_name(note_type_id: int) -> str:
        if note_type_id not in model_names:
            try:
                model = collection.models.get(note_type_id)
                model_names[note_type_id] = (
                    str(model.get("name") or "").strip()
                    if isinstance(model, dict)
                    else ""
                )
            except Exception:
                model_names[note_type_id] = ""
        return model_names[note_type_id]

    def _deck_name(deck_id: int) -> str:
        if deck_id not in deck_names:
            try:
                deck = collection.decks.get(deck_id)
                deck_names[deck_id] = (
                    str(deck.get("name") or "").strip()
                    if isinstance(deck, dict)
                    else ""
                )
            except Exception:
                deck_names[deck_id] = ""
        return deck_names[deck_id]

    enabled_note_types = classifier.enabled_note_type_names
    topic_tags = classifier.topic_tags
    item_tags = classifier.item_tags
    topics_deck_name = str(classifier.topics_deck_name or "").strip() or "Topics"

    topic_ids: list[int] = []
    item_ids: list[int] = []
    for card_id in ordered_ids:
        row = metadata.get(card_id)
        if row is None:
            continue
        deck_id, original_deck_id, note_type_id, raw_tags = row
        # Statistics also needs the first non-classification tag, in note order.
        note_tags = raw_tags.split()
        if tags_by_id is not None:
            tags_by_id[card_id] = note_tags
        tags = {tag.casefold() for tag in note_tags}
        if tags & item_tags:
            item_ids.append(card_id)
            continue

        effective_deck_name = _deck_name(original_deck_id or deck_id)
        in_topics_deck = bool(
            effective_deck_name == topics_deck_name
            or effective_deck_name.startswith(topics_deck_name + "::")
        )
        if (
            _model_name(note_type_id) in enabled_note_types
            or bool(tags & topic_tags)
            or in_topics_deck
        ):
            topic_ids.append(card_id)
        else:
            item_ids.append(card_id)

    return topic_ids, item_ids


def partition_topic_items(collection, classifier, candidate_ids):
    if _supports_bulk_topic_classification(collection, classifier):
        classified = _bulk_classify_candidate_ids(
            candidate_ids,
            collection=collection,
            classifier=classifier,
        )
        if classified is not None:
            return classified


    topic_ids = []
    item_ids = []
    for card_id in candidate_ids:
        try:
            card = collection.get_card(card_id)
        except Exception:
            continue
        if card is None:
            continue
        try:
            try:
                is_topic = bool(
                    is_topic_card(card, classifier=classifier, col=collection)
                )
            except TypeError:
                # Keep compatibility with test/third-party wrappers that
                # still expose the historical one-argument callable.
                is_topic = bool(is_topic_card(card))
        except Exception:
            is_topic = False
        if is_topic:
            topic_ids.append(int(card_id))
        else:
            item_ids.append(int(card_id))
    return topic_ids, item_ids


class SessionTagPools:
    """Share tagged candidates during a single serialized session selection."""

    def __init__(self, tags):
        self.tags = {tag.lower() for tag in tags if self._literal(tag)}
        self.misses = {}
        self.by_filter = {}

    @staticmethod
    def _literal(tag):
        return (isinstance(tag, str) and len(tag) <= 128 and tag.lower() != "none"
                and not tag.lower().startswith(("re:", "nc:"))
                and _LITERAL_SESSION_TAG.fullmatch(tag) is not None)

    def get(self, collection, classifier, base_filter, ready_filter, tag):
        if (not _MIN_SHARED_TAGS <= len(self.tags) <= _MAX_SHARED_TAGS
                or not self._literal(tag) or tag.lower() not in self.tags
                or not _supports_bulk_topic_classification(collection, classifier)):
            return None

        key = (base_filter, ready_filter, getattr(classifier, "cache_key", None))
        if key not in self.by_filter:
            tried = self.misses.setdefault(key, set())
            tried.add(tag.lower())
            # Keep sparse requests on Anki's cheaper individual searches.
            if len(tried) < _SESSION_TAG_BATCH_THRESHOLD:
                return None
            self.by_filter[key] = self._load(collection, classifier, base_filter, ready_filter)

        pools = self.by_filter[key]
        return pools.get(tag.lower()) if pools is not None else None

    def _load(self, collection, classifier, base_filter, ready_filter):
        # Both Anki tag searches join notes and apply one unindexed predicate.
        # Keep the query shape and native tie order, and capture only cards
        # with one of the requested tags or a descendant of one.
        alternation = "|".join(sorted(self.tags))
        query = _normalized_query(base_filter, f'"tag:re:^(?:{alternation})(?:::|$)"', ready_filter)
        try:
            ids = collection.find_cards(query)
        except Exception:
            return None
        if len(ids) > _MAX_SHARED_TAG_CANDIDATES:
            return None
        tag_rows: dict[int, tuple[int, str]] = {}
        partition = _bulk_classify_candidate_ids(
            ids, collection=collection, classifier=classifier, tag_rows_by_id=tag_rows,
        )
        if partition is None:
            return None
        pools = {tag: ([], []) for tag in self.tags}
        memberships = 0
        for kind, card_ids in enumerate(partition):
            for cid in card_ids:
                _, text = tag_rows[cid]
                # Anki stores tags between ASCII spaces. Leave unusual legacy
                # data to its native matcher.
                if text and (not text.startswith(" ") or not text.endswith(" ") or "\n" in text):
                    return None
                matched = set()
                for tag in text.split(" "):
                    if len(tag) > 512:
                        return None
                    # The ASCII literals also match Unicode's Kelvin sign
                    # and long s under the native case-insensitive regex.
                    tag = tag.lower().replace("ſ", "s")
                    while tag:
                        if tag in pools:
                            matched.add(tag)
                        tag = tag.rpartition("::")[0]
                memberships += len(matched)
                if memberships > _MAX_SHARED_TAG_MEMBERSHIPS:
                    return None
                for tag in matched:
                    pools[tag][kind].append(cid)
        due_by_id = {cid: due for cid, (due, _) in tag_rows.items()}
        for topics, items in pools.values():
            topics.sort(key=due_by_id.__getitem__)
            items.sort(key=due_by_id.__getitem__)
        return pools


def _classified_ready_cards(
    kind: str,
    *,
    extra_filter: str = "",
    ready_filter: str = all_ready_cards_filter,
    col=None,
    topic_classifier=None,
    tag=None,
    session_tag_pools=None,
):
    if kind not in {"topics", "items"}:
        raise ValueError(f"Unsupported classified kind: {kind}")

    collection = _collection(col)
    classifier = topic_classifier or resolve_topic_card_classifier()
    query = _normalized_query(extra_filter, f"tag:{tag}" if tag is not None else "", ready_filter)
    classifier_key = getattr(classifier, "cache_key", None)
    cache_base = (
        id(collection),
        query,
        classifier_key,
    )
    cache_key = cache_base + (kind,)
    cached = _TOPIC_ITEM_CACHE.get(cache_key)
    if cached is not None:
        cached_collection_ref, cached_ids = cached
        if cached_collection_ref() is collection:
            return list(cached_ids)
        _TOPIC_ITEM_CACHE.pop(cache_key, None)

    partition = None
    if session_tag_pools is not None:
        partition = session_tag_pools.get(collection, classifier, extra_filter, ready_filter, tag)
    if partition is None:
        candidate_ids = _sort_by_due(collection.find_cards(query), col=collection)
        partition = partition_topic_items(collection, classifier, candidate_ids)
    topic_ids, item_ids = partition
    collection_ref = _collection_identity_ref(collection)
    _TOPIC_ITEM_CACHE[cache_base + ("topics",)] = (collection_ref, tuple(topic_ids))
    _TOPIC_ITEM_CACHE[cache_base + ("items",)] = (collection_ref, tuple(item_ids))
    return list(topic_ids if kind == "topics" else item_ids)


def ordered_tag_ready_pools(tag, *, topics_filter, items_filter, ready_filter, col, topic_classifier):
    """Find live ordered-tag matches; classify shared filter matches after the quota selects them."""
    if col is not None and _supports_bulk_topic_classification(col, topic_classifier):
        def live_ids(query):
            return col.find_cards(_normalized_query(query, f"tag:{tag}", ready_filter))

        if topics_filter == items_filter:
            return [("unclassified", live_ids(topics_filter))]
        topics, _ = partition_topic_items(col, topic_classifier, live_ids(topics_filter))
        _, items = partition_topic_items(col, topic_classifier, live_ids(items_filter))
        return [("topics", topics), ("items", items)]

    kwargs = {"col": col} if col is not None else {}
    if topic_classifier is not None:
        kwargs["topic_classifier"] = topic_classifier
    return [
        ("topics", get_topic_cards_by_tag(tag, topics_filter=topics_filter, ready_filter=ready_filter, **kwargs)),
        ("items", get_item_cards_by_tag(tag, items_filter=items_filter, ready_filter=ready_filter, **kwargs)),
    ]


def get_all_topic_cards(
    topics_filter: str = "",
    ready_filter: str = all_ready_cards_filter,
    *,
    col=None,
    topic_classifier=None,
):
    return _classified_ready_cards(
        "topics",
        extra_filter=topics_filter,
        ready_filter=ready_filter,
        col=col,
        topic_classifier=topic_classifier,
    )


def get_all_item_cards(
    items_filter: str = "",
    ready_filter: str = all_ready_cards_filter,
    *,
    col=None,
    topic_classifier=None,
):
    return _classified_ready_cards(
        "items",
        extra_filter=items_filter,
        ready_filter=ready_filter,
        col=col,
        topic_classifier=topic_classifier,
    )

def get_topic_cards_by_tag(
    tag: str,
    topics_filter: str = "",
    ready_filter: str = all_ready_cards_filter,
    *,
    col=None,
    topic_classifier=None,
    session_tag_pools=None,
):
    return _classified_ready_cards(
        "topics",
        extra_filter=topics_filter,
        tag=str(tag),
        session_tag_pools=session_tag_pools,
        ready_filter=ready_filter,
        col=col,
        topic_classifier=topic_classifier,
    )


def get_item_cards_by_tag(
    tag: str,
    items_filter: str = "",
    ready_filter: str = all_ready_cards_filter,
    *,
    col=None,
    topic_classifier=None,
    session_tag_pools=None,
):
    return _classified_ready_cards(
        "items",
        extra_filter=items_filter,
        tag=str(tag),
        session_tag_pools=session_tag_pools,
        ready_filter=ready_filter,
        col=col,
        topic_classifier=topic_classifier,
    )


def count_ready_topic_cards(
    topics_filter: str = "",
    ready_filter: str = all_ready_cards_filter,
    *,
    col=None,
    topic_classifier=None,
) -> int:
    return len(get_all_topic_cards(
        topics_filter=topics_filter,
        ready_filter=ready_filter,
        col=col,
        topic_classifier=topic_classifier,
    ))


def count_ready_item_cards(
    items_filter: str = "",
    ready_filter: str = all_ready_cards_filter,
    *,
    col=None,
    topic_classifier=None,
) -> int:
    return len(get_all_item_cards(
        items_filter=items_filter,
        ready_filter=ready_filter,
        col=col,
        topic_classifier=topic_classifier,
    ))


def count_ready_topic_cards_by_tag(
    tag: str,
    topics_filter: str = "",
    ready_filter: str = all_ready_cards_filter,
    *,
    col=None,
    topic_classifier=None,
) -> int:
    return len(get_topic_cards_by_tag(
        tag,
        topics_filter=topics_filter,
        ready_filter=ready_filter,
        col=col,
        topic_classifier=topic_classifier,
    ))


def count_ready_item_cards_by_tag(
    tag: str,
    items_filter: str = "",
    ready_filter: str = all_ready_cards_filter,
    *,
    col=None,
    topic_classifier=None,
) -> int:
    return len(get_item_cards_by_tag(
        tag,
        items_filter=items_filter,
        ready_filter=ready_filter,
        col=col,
        topic_classifier=topic_classifier,
    ))


def get_all_pdf_cards(pdf_filter: str = DOCUMENT_FILTER, *, col=None, topic_only=False, topic_classifier=None):
    """Return non-suspended documents except explicitly deferred topics."""
    collection = _collection(col)
    if topic_only:
        return get_all_topic_cards(
            topics_filter=pdf_filter,
            ready_filter=f"-is:suspended {reader_revisit_filter(collection)}",
            col=collection,
            topic_classifier=topic_classifier,
        )
    return _sort_by_due(collection.find_cards(f"{pdf_filter} -is:suspended {reader_revisit_filter(collection)}"), col=collection)


def get_document_card_type(card_id: int, *, col=None) -> str | None:
    """Return the concrete Incremento document type for a card id."""
    try:
        collection = _collection(col)
        card = collection.get_card(int(card_id))
        note = collection.get_note(card.nid)
        model = collection.models.get(note.mid)
        name = model.get("name") if model else ""
    except Exception:
        return None
    if name == EPUB_NOTE_TYPE:
        return "epub"
    if name == PDF_NOTE_TYPE:
        return "pdf"
    return None


def get_all_youtube_cards(youtube_filter: str = 'note:"Incremento Video"', *, col=None):
    """Return non-suspended videos except explicitly deferred topics."""
    collection = _collection(col)
    return _sort_by_due(collection.find_cards(f"{youtube_filter} -is:suspended {reader_revisit_filter(collection)}"), col=collection)


def get_all_webpage_cards(webpage_filter: str = 'note:"Incremento Web"', *, col=None):
    """Return non-suspended webpages except explicitly deferred topics."""
    collection = _collection(col)
    return _sort_by_due(collection.find_cards(f"{webpage_filter} -is:suspended {reader_revisit_filter(collection)}"), col=collection)


def get_pdf_cards_by_tag(tag: str, pdf_filter: str = DOCUMENT_FILTER, *, col=None, topic_only=False, topic_classifier=None):
    collection = _collection(col)
    if topic_only:
        return get_topic_cards_by_tag(
            tag, topics_filter=pdf_filter,
            ready_filter=f"-is:suspended {reader_revisit_filter(collection)}",
            col=collection, topic_classifier=topic_classifier,
        )
    return _sort_by_due(
        collection.find_cards(f"{pdf_filter} tag:{tag} -is:suspended {reader_revisit_filter(collection)}"),
        col=collection,
    )


def get_youtube_cards_by_tag(
    tag: str,
    youtube_filter: str = 'note:"Incremento Video"',
    *,
    col=None,
):
    collection = _collection(col)
    return _sort_by_due(
        collection.find_cards(f"{youtube_filter} tag:{tag} -is:suspended {reader_revisit_filter(collection)}"),
        col=collection,
    )


def get_webpage_cards_by_tag(
    tag: str,
    webpage_filter: str = 'note:"Incremento Web"',
    *,
    col=None,
):
    collection = _collection(col)
    return _sort_by_due(
        collection.find_cards(f"{webpage_filter} tag:{tag} -is:suspended {reader_revisit_filter(collection)}"),
        col=collection,
    )

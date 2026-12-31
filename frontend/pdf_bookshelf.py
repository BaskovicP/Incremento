"""Visual bookshelf for opening Incremento PDF and EPUB documents by cover."""

from __future__ import annotations

import html
import math
import os
import random
import re
import stat
import sys
import threading
import unicodedata
from collections import Counter, defaultdict, deque
from collections.abc import Container, Mapping
from dataclasses import dataclass, replace
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from types import SimpleNamespace
try:
    from .bounded_cache import ByteLRU, thumbnail_window
except ImportError:
    from bounded_cache import ByteLRU, thumbnail_window

from aqt import mw
from aqt.qt import (
    QAbstractItemView,
    QCheckBox,
    QColor,
    QComboBox,
    QCompleter,
    QDialog,
    QDialogButtonBox,
    QEvent,
    QHBoxLayout,
    QHeaderView,
    QIcon,
    QImage,
    QImageReader,
    QInputDialog,
    QItemSelectionModel,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPalette,
    QPainter,
    QPen,
    QPixmap,
    QPushButton,
    QRect,
    QScrollArea,
    QSize,
    QSignalBlocker,
    QStyle,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QSplitter,
    QTimer,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
    Qt,
    qconnect,
)
from aqt.utils import askUser, tooltip
from PyQt6 import sip
from PyQt6.QtPdf import QPdfDocument
try:
    from ..backend.i18n import t, tn
except ImportError:
    from backend.i18n import t, tn

try:
    from ..backend.paths import get_active_profile as _active_profile
    from ..backend.reading_queue import READING_QUEUES_KEY, rotate_reading_queue
    from ..backend.reading_plan import MAX_PLAN_BOOKS, READING_PLANS_KEY, ReadingPlan, reading_plan_from_config
    from ..backend import document_lists as _document_lists
    from ..backend import bookshelf_cover_cache as _cover_cache
    from ..backend.config_service import load_addon_config, save_addon_config, normalize_bookshelf_caption_fields
except ImportError:
    from paths import get_active_profile as _active_profile
    from reading_queue import READING_QUEUES_KEY, rotate_reading_queue
    from reading_plan import MAX_PLAN_BOOKS, READING_PLANS_KEY, ReadingPlan, reading_plan_from_config
    import document_lists as _document_lists
    import bookshelf_cover_cache as _cover_cache
    from config_service import load_addon_config, save_addon_config, normalize_bookshelf_caption_fields

try:
    from ..backend.pdf_manager import (
        PDF_COVER_FIELD,
        PDF_NOTE_TYPE,
        pdf_storage_abspath,
        plan_pdf_source_deletion,
        unlink_planned_pdf_sources,
    )
    from ..backend.epub_manager import (
        EPUB_COVER_FIELD,
        EPUB_FILE_FIELD,
        EPUB_NOTE_TYPE,
        epub_storage_abspath,
    )
    from ..backend.media_review import (
        inspect_document_attachments,
        linked_media_attachment_card_ids,
        load_media_review_tree_snapshot,
    )
    from ..backend.document_library import load_document_notes
    from ..backend.document_library_stats import load_document_statistics
    from ..backend.document_statistics import document_progress_from_collection
    from ..backend.priority_manager import configured_priority_lower_is_more_important, get_priorities, set_priorities
    from ..backend.topic_scheduler import resolve_topic_card_classifier
except ImportError:
    from pdf_manager import (  # type: ignore
        PDF_COVER_FIELD, PDF_NOTE_TYPE, pdf_storage_abspath, plan_pdf_source_deletion, unlink_planned_pdf_sources,
    )
    from epub_manager import EPUB_COVER_FIELD, EPUB_FILE_FIELD, EPUB_NOTE_TYPE, epub_storage_abspath  # type: ignore
    from media_review import (  # type: ignore
        inspect_document_attachments,
        linked_media_attachment_card_ids,
        load_media_review_tree_snapshot,
    )
    from document_library import load_document_notes  # type: ignore
    from document_library_stats import load_document_statistics  # type: ignore
    from document_statistics import document_progress_from_collection  # type: ignore
    from priority_manager import configured_priority_lower_is_more_important, get_priorities, set_priorities  # type: ignore
    from topic_scheduler import resolve_topic_card_classifier  # type: ignore

try:
    from .file_shell import reveal_local_file
except ImportError:
    from file_shell import reveal_local_file


_PREVIEW_WIDTH = 160
_ADDON_PKG = __name__.split(".")[0] if "." in __name__ else "incremento"
_SUMMARY_FIELDS = frozenset({"read_progress", "cards_created", "page_count"})
_PREVIEW_HEIGHT = 220
_TILE_WIDTH = 172
_TILE_HEIGHT = 280
_QUEUE_TILE_WIDTH = 144
_QUEUE_COVER_SIZE = (76, 104)
_REASON_ROW_HEIGHT = 170
# UI-thread-only, shared across shelf dialogs; never persisted or unbounded.
_THUMBNAIL_CACHE = ByteLRU(24 * 1024 * 1024)
_COVER_RENDER_VERSION = 1
_KIND_ALL = "ALL"
_KIND_PDF = "PDF"
_KIND_EPUB = "EPUB"
_LIBRARY_LIST_ORDER_KEY = "bookshelf_list_order_by_profile"
_LIBRARY_SELECTED_LIST_KEY = "bookshelf_selected_list_by_profile"
_LIBRARY_FILTERS = (
    ("all", "reader_library_all_books"),
    ("unlisted", "reader_library_unlisted"),
    ("no_reason", "reader_library_no_reason"),
)
_TAG_MODE_OR = "OR"
_TAG_MODE_AND = "AND"
_STATISTIC_SORTS = frozenset({"due", "reviews", "annotations"})
_MAX_TAG_FILTER_CHARS = 4_096
_MAX_TAG_FILTER_TERMS = 64
_MAX_TAG_SUGGESTIONS = 10_000
_MANAGED_FILENAME_UUID_RE = re.compile(r"-[0-9a-f]{32}$", re.IGNORECASE)
_VISIBLE_DUPLICATE_SUFFIX_RE = re.compile(r"\s+\[\d+\]\s*$")
_DUPLICATE_NOISE_TOKENS = frozenset(
    {
        "a",
        "an",
        "and",
        "book",
        "copy",
        "document",
        "edition",
        "epub",
        "for",
        "in",
        "of",
        "on",
        "pdf",
        "scan",
        "the",
        "to",
    }
)
_MAX_DUPLICATE_FEATURE_BUCKET = 64
_MAX_EXACT_TITLE_BUCKET = 128
_MAX_PDF_METADATA_TITLE_CHARS = 2_048
_ATTACHMENT_BADGE_ROLE = int(Qt.ItemDataRole.UserRole) + 1
_BOOK_METRIC_ROLE = int(Qt.ItemDataRole.UserRole) + 2
_BOOK_SUMMARY_ROLE = int(Qt.ItemDataRole.UserRole) + 3
_GENERIC_PDF_METADATA_TITLES = frozenset(
    {
        "document",
        "pdf",
        "scan",
        "unknown",
        "untitled",
    }
)


@dataclass(frozen=True)
class _BookshelfEntry:
    title: str
    card_id: int
    kind: str
    cover_filename: str = ""
    source_filename: str = ""
    priority: float | None = None
    tags: tuple[str, ...] = ()
    note_id: int = 0
    metadata_title: str = ""
    saved_reason: str = ""
    saved_source: str = ""
    list_ids: tuple[int, ...] = ()
    list_names: tuple[str, ...] = ()

    @property
    def library_key(self) -> tuple[str, str] | None:
        try:
            return _document_lists.document_key(self.kind, self.source_filename)
        except ValueError:
            return None


def _with_library_details(entries, snapshot):
    names = dict(snapshot["lists"])
    result = []
    for entry in entries:
        details = snapshot["books"].get(entry.library_key, {})
        ids = tuple(details.get("list_ids", ()))
        result.append(replace(entry, saved_reason=details.get("reason", ""),
            saved_source=details.get("source", ""), list_ids=ids,
            list_names=tuple(names[i] for i in ids if i in names)))
    return result


def _shuffled_bookshelf_order(entries, *, rng=None) -> dict[int, int]:
    ids = [entry.card_id for entry in entries]
    (rng or random).shuffle(ids)
    return {card_id: index for index, card_id in enumerate(ids)}


def _sort_bookshelf_entries(
    entries,
    mode: str,
    *,
    reverse: bool = False,
    counts=None,
    random_order=None,
    priority_lower_is_more_important: bool = True,
) -> list[_BookshelfEntry]:
    """Keep ties alphabetical and random ranks stable across filter changes."""
    alphabetical = sorted(entries, key=lambda entry: (entry.title.casefold(), entry.card_id))
    if mode == "random":
        ranks = random_order or {}
        return sorted(alphabetical, key=lambda entry: ranks.get(entry.card_id, len(ranks)))
    if mode == "last_added":
        # Anki note IDs encode creation time, even if cards are regenerated later.
        return sorted(alphabetical, key=lambda entry: entry.note_id, reverse=not reverse)
    if mode == "priority":
        def priority(entry):
            value = float(entry.priority) if entry.priority is not None else 50.0
            return value if math.isfinite(value) else 50.0
        return sorted(alphabetical, key=priority, reverse=(not priority_lower_is_more_important) != reverse)
    if mode in _STATISTIC_SORTS:
        values = counts or {}
        return sorted(alphabetical, key=lambda entry: values.get(entry.card_id, 0), reverse=not reverse)
    return sorted(alphabetical, key=lambda entry: entry.title.casefold(), reverse=reverse)


@dataclass(frozen=True)
class _DuplicateFingerprint:
    kind: str
    title: str
    origin: str
    metadata_title: str
    title_tokens: frozenset[str]
    origin_tokens: frozenset[str]
    metadata_tokens: frozenset[str]
    title_trigrams: frozenset[str]
    origin_trigrams: frozenset[str]
    metadata_trigrams: frozenset[str]
    title_numbers: frozenset[str]
    origin_numbers: frozenset[str]
    metadata_numbers: frozenset[str]


def _bookshelf_theme_colors(background_lightness: int) -> tuple[str, str]:
    """Return readable caption and secondary text colors for the active theme."""
    if int(background_lightness) < 128:
        return "#f4f4f5", "#b8bcc4"
    return "#202124", "#5f6368"


def _note_tags(raw_tags) -> tuple[str, ...]:
    """Return bounded, display-ready note tags without case-folding their labels."""
    if isinstance(raw_tags, str):
        raw_tags = raw_tags.split()
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw_tag in raw_tags:
        tag = str(raw_tag or "").strip()
        key = tag.casefold()
        if not tag or len(tag) > 512 or key in seen:
            continue
        cleaned.append(tag)
        seen.add(key)
        if len(cleaned) >= 512:
            break
    return tuple(cleaned)


def _parse_bookshelf_tag_query(raw_query: object) -> tuple[str, ...]:
    """Parse a bounded, case-insensitive list of exact Anki tag names."""
    candidate = str(raw_query or "")[:_MAX_TAG_FILTER_CHARS]
    terms: list[str] = []
    seen: set[str] = set()
    for raw_term in re.split(r"[\s,;]+", candidate):
        term = raw_term.strip().casefold()
        if not term or len(term) > 512 or term in seen:
            continue
        terms.append(term)
        seen.add(term)
        if len(terms) >= _MAX_TAG_FILTER_TERMS:
            break
    return tuple(terms)


def _is_bookshelf_tag_delimiter(character: str) -> bool:
    return character in ",;" or character.isspace()


def _bookshelf_tag_token_bounds(query: str, cursor_position: int) -> tuple[int, int]:
    raw_query = str(query or "")
    try:
        cursor = max(0, min(len(raw_query), int(cursor_position)))
    except (TypeError, ValueError):
        cursor = len(raw_query)

    start = cursor
    while start > 0 and not _is_bookshelf_tag_delimiter(raw_query[start - 1]):
        start -= 1

    end = cursor
    while end < len(raw_query) and not _is_bookshelf_tag_delimiter(raw_query[end]):
        end += 1
    return start, end


def _complete_bookshelf_tag_query(
    query: object,
    completion: object,
    cursor_position: int,
) -> tuple[str, int]:
    """Replace only the tag token at the cursor with a selected suggestion."""
    raw_query = str(query or "")
    try:
        cursor = max(0, min(len(raw_query), int(cursor_position)))
    except (TypeError, ValueError):
        cursor = len(raw_query)
    tag = str(completion or "").strip()
    if (
        not tag
        or len(tag) > 512
        or any(_is_bookshelf_tag_delimiter(character) for character in tag)
    ):
        return raw_query, cursor

    start, end = _bookshelf_tag_token_bounds(raw_query, cursor)
    completed_query = f"{raw_query[:start]}{tag}{raw_query[end:]}"
    return completed_query, start + len(tag)


def _bookshelf_tag_suggestions(
    entries: list[_BookshelfEntry],
) -> tuple[str, ...]:
    """Return relevant tags ranked by document frequency, then by name."""
    labels: dict[str, str] = {}
    counts: dict[str, int] = {}
    for entry in entries:
        seen_on_entry: set[str] = set()
        for raw_tag in entry.tags:
            tag = str(raw_tag or "").strip()
            key = tag.casefold()
            if (
                not tag
                or len(tag) > 512
                or key in seen_on_entry
            ):
                continue
            if key not in labels:
                if len(labels) >= _MAX_TAG_SUGGESTIONS or any(
                    _is_bookshelf_tag_delimiter(character) for character in tag
                ):
                    continue
                labels[key] = tag
                counts[key] = 0
            seen_on_entry.add(key)
            counts[key] += 1

    ranked_keys = sorted(
        labels,
        key=lambda key: (-counts[key], labels[key].casefold(), labels[key]),
    )
    return tuple(labels[key] for key in ranked_keys)


def _normalized_bookshelf_duplicate_label(value: object) -> str:
    label = html.unescape(str(value or ""))
    label = re.sub(r"<[^>]*>", " ", label)
    label = unicodedata.normalize("NFKC", label)
    label = label.replace("\u200b", "").strip()
    label = _VISIBLE_DUPLICATE_SUFFIX_RE.sub("", label)
    decomposed = unicodedata.normalize("NFKD", label.casefold())
    label = "".join(
        character
        if character.isalnum()
        else " "
        for character in decomposed
        if not unicodedata.combining(character)
    )
    return " ".join(label.split())


def _bookshelf_origin_label(entry: _BookshelfEntry) -> str:
    raw_source = str(entry.source_filename or "").strip().replace("\\", "/")
    source_name = raw_source.rsplit("/", 1)[-1]
    source_stem = os.path.splitext(source_name)[0]
    source_stem = _MANAGED_FILENAME_UUID_RE.sub("", source_stem)
    return _normalized_bookshelf_duplicate_label(source_stem)


def _bookshelf_metadata_title_label(entry: _BookshelfEntry) -> str:
    if str(entry.kind or "").strip().upper() != _KIND_PDF:
        return ""
    label = _normalized_bookshelf_duplicate_label(entry.metadata_title)
    return "" if label in _GENERIC_PDF_METADATA_TITLES else label


def _clean_pdf_metadata_title(value: object) -> str:
    raw = str(value or "")[:_MAX_PDF_METADATA_TITLE_CHARS]
    printable = "".join(
        character if character.isprintable() else " "
        for character in raw
    )
    return " ".join(printable.split())


def _read_pdf_metadata_title(pdf_path: str) -> str:
    """Read the standard PDF Title property without exposing parser failures."""
    if not pdf_path or not os.path.isfile(pdf_path):
        return ""
    document = QPdfDocument(None)
    try:
        document.load(pdf_path)
        title_field = QPdfDocument.MetaDataField.Title
        return _clean_pdf_metadata_title(document.metaData(title_field))
    except Exception:
        return ""
    finally:
        document.close()


@lru_cache(maxsize=4_096)
def _cached_pdf_metadata_title_for_signature(
    pdf_path: str,
    modified_ns: int,
    size: int,
) -> str:
    del modified_ns, size
    return _read_pdf_metadata_title(pdf_path)


def _cached_pdf_metadata_title(pdf_path: str) -> str:
    try:
        stat = os.stat(pdf_path)
    except OSError:
        return ""
    return _cached_pdf_metadata_title_for_signature(
        pdf_path,
        int(stat.st_mtime_ns),
        int(stat.st_size),
    )


def _load_pdf_metadata_titles(
    entries: list[_BookshelfEntry],
    *,
    profile: str,
    cancelled: threading.Event | None = None,
) -> dict[int, str]:
    """Read PDF metadata titles in a worker for one captured profile."""
    titles: dict[int, str] = {}
    for entry in entries:
        if cancelled is not None and cancelled.is_set():
            break
        if entry.kind != _KIND_PDF or not entry.source_filename:
            continue
        try:
            source_path = pdf_storage_abspath(
                entry.source_filename,
                profile=profile,
            )
        except Exception:
            continue
        if not source_path or not os.path.isfile(source_path):
            continue
        title = _cached_pdf_metadata_title(source_path)
        if title:
            titles[entry.card_id] = title
    return titles


def _duplicate_tokens(label: str) -> frozenset[str]:
    return frozenset(
        token
        for token in str(label or "").split()
        if token and token not in _DUPLICATE_NOISE_TOKENS
    )


def _duplicate_trigrams(tokens: frozenset[str]) -> frozenset[str]:
    trigrams: set[str] = set()
    for token in tokens:
        padded = f"^{token}$"
        if len(padded) < 3:
            trigrams.add(padded)
            continue
        trigrams.update(
            padded[index : index + 3]
            for index in range(len(padded) - 2)
        )
    return frozenset(trigrams)


def _duplicate_fingerprint(entry: _BookshelfEntry) -> _DuplicateFingerprint:
    title = _normalized_bookshelf_duplicate_label(entry.title)
    origin = _bookshelf_origin_label(entry)
    metadata_title = _bookshelf_metadata_title_label(entry)
    title_all_tokens = frozenset(title.split())
    origin_all_tokens = frozenset(origin.split())
    metadata_all_tokens = frozenset(metadata_title.split())
    title_tokens = _duplicate_tokens(title)
    origin_tokens = _duplicate_tokens(origin)
    metadata_tokens = _duplicate_tokens(metadata_title)
    return _DuplicateFingerprint(
        kind=str(entry.kind or "").strip().upper(),
        title=title,
        origin=origin,
        metadata_title=metadata_title,
        title_tokens=title_tokens,
        origin_tokens=origin_tokens,
        metadata_tokens=metadata_tokens,
        title_trigrams=_duplicate_trigrams(title_tokens),
        origin_trigrams=_duplicate_trigrams(origin_tokens),
        metadata_trigrams=_duplicate_trigrams(metadata_tokens),
        title_numbers=frozenset(
            token for token in title_all_tokens if token.isdecimal()
        ),
        origin_numbers=frozenset(
            token for token in origin_all_tokens if token.isdecimal()
        ),
        metadata_numbers=frozenset(
            token for token in metadata_all_tokens if token.isdecimal()
        ),
    )


def _duplicate_feature_weights(
    feature_sets: list[frozenset[str]],
) -> dict[str, float]:
    document_count = max(1, len(feature_sets))
    frequencies: Counter[str] = Counter()
    for features in feature_sets:
        frequencies.update(features)
    return {
        feature: 1.0 + math.log((document_count + 1) / (frequency + 1))
        for feature, frequency in frequencies.items()
    }


def _weighted_duplicate_overlap(
    left: frozenset[str],
    right: frozenset[str],
    weights: dict[str, float],
) -> tuple[float, float]:
    """Return the shared weight and weighted Jaccard score."""
    intersection = left & right
    if not intersection:
        return 0.0, 0.0
    intersection_weight = sum(weights.get(feature, 1.0) for feature in intersection)
    union_weight = sum(weights.get(feature, 1.0) for feature in left | right)
    return intersection_weight, intersection_weight / union_weight


def _duplicate_channel_matches(
    left_label: str,
    right_label: str,
    left_tokens: frozenset[str],
    right_tokens: frozenset[str],
    left_trigrams: frozenset[str],
    right_trigrams: frozenset[str],
    left_numbers: frozenset[str],
    right_numbers: frozenset[str],
    token_weights: dict[str, float],
    trigram_weights: dict[str, float],
    *,
    exact_origin: bool = False,
) -> bool:
    if not left_label or not right_label:
        return False
    if left_numbers != right_numbers and (left_numbers or right_numbers):
        return False
    if left_label == right_label:
        if exact_origin:
            return True
        informative_chars = sum(len(token) for token in left_tokens)
        return len(left_label) >= 8 and informative_chars >= 6
    if min(len(left_label), len(right_label)) < 6:
        return False

    _, trigram_jaccard = _weighted_duplicate_overlap(
        left_trigrams,
        right_trigrams,
        trigram_weights,
    )
    if trigram_jaccard < 0.45:
        return False
    token_overlap, token_jaccard = _weighted_duplicate_overlap(left_tokens, right_tokens, token_weights)
    if token_jaccard >= 0.72:
        return True
    token_containment = 0.0
    if token_overlap:
        token_containment = token_overlap / min(
            sum(token_weights.get(feature, 1.0) for feature in left_tokens),
            sum(token_weights.get(feature, 1.0) for feature in right_tokens),
        )
    length_ratio = min(len(left_label), len(right_label)) / max(
        len(left_label), len(right_label)
    )
    return bool(
        (
            token_containment >= 0.88
            and trigram_jaccard >= 0.52
            and length_ratio >= 0.45
        )
        or (
            trigram_jaccard >= 0.78
            and token_containment >= 0.28
            and length_ratio >= 0.60
        )
        or (
            trigram_jaccard >= 0.84
            and len(left_tokens) == len(right_tokens) == 1
            and length_ratio >= 0.75
        )
    )


class _DuplicateMatches(Mapping):
    """Exact-origin groups share one tuple; fuzzy edges remain direct edges."""

    def __init__(self, entries, fuzzy, groups):
        self.entries = entries
        self.fuzzy = fuzzy
        self.groups = groups
        self.members = {
            entries[index].card_id: index for index in set(fuzzy) | set(groups)
        }

    @property
    def stored_reference_count(self):
        distinct = {id(group): group for group in self.groups.values()}
        return (sum(len(group) for group in distinct.values()) + len(self.groups)
                + sum(len(edges) for edges in self.fuzzy.values()))

    def __iter__(self):
        return iter(self.members)

    def __len__(self):
        return len(self.members)

    def __contains__(self, card_id):
        return card_id in self.members

    def __getitem__(self, card_id):
        index = self.members[card_id]
        peers = set(self.fuzzy.get(index, ()))
        peers.update(self.groups.get(index, ()))
        peers.discard(index)
        return tuple(self.entries[peer] for peer in sorted(peers))

    def without_cards(self, card_ids: set[int]):
        """Prune cached candidates without reopening PDFs or expanding shared groups."""
        removed = {self.members[card_id] for card_id in self.members.keys() & card_ids}
        if not removed:
            return self
        fuzzy = {}
        for index, peers in self.fuzzy.items():
            if index not in removed and (remaining := peers - removed):
                fuzzy[index] = remaining
        groups = {}
        remaining_groups = {}
        for index, group in self.groups.items():
            if index in removed:
                continue
            key = id(group)
            if key not in remaining_groups:
                remaining_groups[key] = tuple(peer for peer in group if peer not in removed)
            if len(remaining_groups[key]) > 1:
                groups[index] = remaining_groups[key]
        return _DuplicateMatches(self.entries, fuzzy, groups)


def _bookshelf_duplicate_matches(
    entries: list[_BookshelfEntry],
) -> Mapping[int, tuple[_BookshelfEntry, ...]]:
    """Return direct fuzzy matches using rare words and character trigrams."""
    if len(entries) < 2:
        return {}
    fingerprints = [_duplicate_fingerprint(entry) for entry in entries]
    title_token_weights = _duplicate_feature_weights(
        [fingerprint.title_tokens for fingerprint in fingerprints]
    )
    origin_token_weights = _duplicate_feature_weights(
        [fingerprint.origin_tokens for fingerprint in fingerprints]
    )
    metadata_token_weights = _duplicate_feature_weights(
        [fingerprint.metadata_tokens for fingerprint in fingerprints]
    )
    title_trigram_weights = _duplicate_feature_weights(
        [fingerprint.title_trigrams for fingerprint in fingerprints]
    )
    origin_trigram_weights = _duplicate_feature_weights(
        [fingerprint.origin_trigrams for fingerprint in fingerprints]
    )
    metadata_trigram_weights = _duplicate_feature_weights(
        [fingerprint.metadata_trigrams for fingerprint in fingerprints]
    )

    exact_origins: defaultdict[tuple[str, str], list[int]] = defaultdict(list)
    exact_titles: defaultdict[tuple[str, str], list[int]] = defaultdict(list)
    exact_metadata_titles: defaultdict[tuple[str, str], list[int]] = defaultdict(list)
    feature_buckets: defaultdict[tuple[str, str, str], list[int]] = defaultdict(list)
    for index, fingerprint in enumerate(fingerprints):
        if fingerprint.origin:
            exact_origins[fingerprint.kind, fingerprint.origin].append(index)
        if fingerprint.title:
            exact_titles[fingerprint.kind, fingerprint.title].append(index)
        if fingerprint.metadata_title:
            exact_metadata_titles[
                fingerprint.kind,
                fingerprint.metadata_title,
            ].append(index)
        for channel, tokens, trigrams in (
            ("title", fingerprint.title_tokens, fingerprint.title_trigrams),
            ("origin", fingerprint.origin_tokens, fingerprint.origin_trigrams),
            (
                "metadata",
                fingerprint.metadata_tokens,
                fingerprint.metadata_trigrams,
            ),
        ):
            for token in tokens:
                feature_buckets[fingerprint.kind, channel, f"t:{token}"].append(index)
            for trigram in trigrams:
                feature_buckets[fingerprint.kind, channel, f"g:{trigram}"].append(index)

    matches: defaultdict[int, set[int]] = defaultdict(set)
    origin_groups: dict[int, tuple[int, ...]] = {}
    for indexes in exact_origins.values():
        by_numbers = defaultdict(list)
        for index in indexes:
            by_numbers[fingerprints[index].origin_numbers].append(index)
        for group in by_numbers.values():
            if len(group) > 1:
                shared = tuple(group)
                origin_groups.update((index, shared) for index in group)

    def link(left_index: int, right_index: int) -> None:
        if left_index == right_index:
            return
        if left_index in origin_groups and origin_groups[left_index] is origin_groups.get(right_index):
            return
        matches[left_index].add(right_index)
        matches[right_index].add(left_index)

    for indexes in exact_titles.values():
        if len(indexes) > _MAX_EXACT_TITLE_BUCKET:
            continue
        for left_index, right_index in combinations(indexes, 2):
            left = fingerprints[left_index]
            right = fingerprints[right_index]
            if _duplicate_channel_matches(
                left.title,
                right.title,
                left.title_tokens,
                right.title_tokens,
                left.title_trigrams,
                right.title_trigrams,
                left.title_numbers,
                right.title_numbers,
                title_token_weights,
                title_trigram_weights,
            ):
                link(left_index, right_index)

    for indexes in exact_metadata_titles.values():
        if len(indexes) > _MAX_EXACT_TITLE_BUCKET:
            continue
        for left_index, right_index in combinations(indexes, 2):
            left = fingerprints[left_index]
            right = fingerprints[right_index]
            if _duplicate_channel_matches(
                left.metadata_title,
                right.metadata_title,
                left.metadata_tokens,
                right.metadata_tokens,
                left.metadata_trigrams,
                right.metadata_trigrams,
                left.metadata_numbers,
                right.metadata_numbers,
                metadata_token_weights,
                metadata_trigram_weights,
            ):
                link(left_index, right_index)

    candidate_pairs: set[tuple[int, int]] = set()
    for indexes in feature_buckets.values():
        unique_indexes = sorted(set(indexes))
        if not (1 < len(unique_indexes) <= _MAX_DUPLICATE_FEATURE_BUCKET):
            continue
        candidate_pairs.update(combinations(unique_indexes, 2))

    for left_index, right_index in candidate_pairs:
        if left_index in origin_groups and origin_groups[left_index] is origin_groups.get(right_index):
            continue
        if left_index in matches and right_index in matches[left_index]:
            continue
        left = fingerprints[left_index]
        right = fingerprints[right_index]
        # Candidate pairs share a feature bucket, so their formats already match.
        if _duplicate_channel_matches(
            left.title,
            right.title,
            left.title_tokens,
            right.title_tokens,
            left.title_trigrams,
            right.title_trigrams,
            left.title_numbers,
            right.title_numbers,
            title_token_weights,
            title_trigram_weights,
        ) or _duplicate_channel_matches(
            left.origin,
            right.origin,
            left.origin_tokens,
            right.origin_tokens,
            left.origin_trigrams,
            right.origin_trigrams,
            left.origin_numbers,
            right.origin_numbers,
            origin_token_weights,
            origin_trigram_weights,
            exact_origin=True,
        ) or _duplicate_channel_matches(
            left.metadata_title,
            right.metadata_title,
            left.metadata_tokens,
            right.metadata_tokens,
            left.metadata_trigrams,
            right.metadata_trigrams,
            left.metadata_numbers,
            right.metadata_numbers,
            metadata_token_weights,
            metadata_trigram_weights,
        ):
            link(left_index, right_index)

    return _DuplicateMatches(entries, matches, origin_groups)


def _bookshelf_note_ids(entries: list[_BookshelfEntry]) -> tuple[int, ...]:
    note_ids: list[int] = []
    seen: set[int] = set()
    for entry in entries:
        try:
            note_id = int(entry.note_id)
        except (TypeError, ValueError):
            continue
        if note_id <= 0 or note_id in seen:
            continue
        note_ids.append(note_id)
        seen.add(note_id)
    return tuple(note_ids)


def _bookshelf_attachment_card_ids_by_document(
    addon_dir: str,
    profile: str,
    entries: list[_BookshelfEntry],
    *,
    col,
) -> dict[int, tuple[int, ...]]:
    attached_by_document: dict[int, tuple[int, ...]] = {}
    tree_snapshot = None
    for entry in entries:
        if entry.kind not in {_KIND_PDF, _KIND_EPUB} or entry.card_id <= 0:
            continue
        if tree_snapshot is None:
            tree_snapshot = load_media_review_tree_snapshot(addon_dir, profile)
        linked_card_ids = linked_media_attachment_card_ids(
            addon_dir,
            profile,
            int(entry.card_id),
            col=col,
            media_kind=entry.kind.casefold(),
            include_tree_descendants=True,
            tree_snapshot=tree_snapshot,
        )
        attached: set[int] = set()
        for raw_card_id in linked_card_ids:
            try:
                card_id = int(raw_card_id)
            except (TypeError, ValueError):
                continue
            if card_id > 0:
                attached.add(card_id)
        attached_by_document[entry.card_id] = tuple(sorted(attached))
    return attached_by_document


def _bookshelf_attachment_counts(
    addon_dir: str,
    profile: str,
    entries: list[_BookshelfEntry],
    *,
    col,
) -> dict[int, int]:
    return {
        card_id: len(card_ids)
        for card_id, card_ids in _bookshelf_attachment_card_ids_by_document(
            addon_dir,
            profile,
            entries,
            col=col,
        ).items()
    }


def _bookshelf_entry_has_attachment_badge(
    entry: _BookshelfEntry,
    *,
    duplicates_only: bool,
    attachment_counts: dict[int, int],
) -> bool:
    return bool(
        duplicates_only
        and int(attachment_counts.get(entry.card_id, 0) or 0) > 0
    )


def _bookshelf_summary_text(summary, fields=None, entry=None, *, reason_view=False) -> str:
    fields = normalize_bookshelf_caption_fields(fields)
    values = summary or {}
    read, total, cards = values.get("read"), values.get("total"), values.get("cards")
    estimated = values.get("unit") == "estimated_pages"
    labels = {
        "read_progress": t("reader_bookshelf_read_to_estimated_page" if estimated else "reader_bookshelf_read_to_page", page=read)
        if read is not None else t("reader_bookshelf_read_unavailable"),
        "cards_created": tn("reader_bookshelf_cards_created", cards) if cards is not None else t("reader_bookshelf_cards_unavailable"),
        "page_count": tn("reader_bookshelf_estimated_pages" if estimated else "reader_bookshelf_total_pages", total)
        if total is not None else t("reader_bookshelf_pages_unavailable"),
    }
    if values.get('viewed_percent') is not None:
        labels['read_progress'] = '\n'.join((
            t('reader_coverage_viewed', percent=f"{values['viewed_percent']:.1f}".rstrip('0').rstrip('.')),
            t('reader_coverage_marked', percent=f"{values['marked_percent']:.1f}".rstrip('0').rstrip('.'))))
    if entry:
        labels.update({
            "lists": " · ".join(entry.list_names) or t("reader_library_unlisted"),
            "reason": entry.saved_reason or t("reader_library_add_reason"),
            "source": entry.saved_source or t("reader_none"),
            "tags": ", ".join(entry.tags[:20]) or t("reader_none"),
            "priority": t("reader_bookshelf_priority_value", value=int(round(entry.priority)))
                        if entry.priority is not None else t("reader_bookshelf_default_priority"),
            "format": entry.kind,
        })
    lines = []
    for field in fields:
        if reason_view and field in {"lists", "reason"}:
            continue
        if field in _SUMMARY_FIELDS and summary is None:
            if t("reader_bookshelf_info_loading") not in lines:
                lines.append(t("reader_bookshelf_info_loading"))
        elif field in labels:
            for line in labels[field].splitlines() if field == 'read_progress' else [labels[field]]:
                lines.append(" ".join(line.split())[:256])
    return "\n".join(lines)


class _BookshelfItemDelegate(QStyledItemDelegate):
    """Paint attachment status above Qt's cover/selection rendering."""

    def __init__(self, parent, *, compact_covers: bool = False):
        super().__init__(parent)
        self._compact_covers = compact_covers

    def paint(self, painter, option, index) -> None:
        entry = index.data(Qt.ItemDataRole.UserRole)
        custom_icon_rect = self._paint_book(painter, option, index, entry) if isinstance(entry, _BookshelfEntry) else None
        if custom_icon_rect is None:
            super().paint(painter, option, index)
        try:
            attachment_count = int(index.data(_ATTACHMENT_BADGE_ROLE) or 0)
        except (TypeError, ValueError):
            attachment_count = 0
        if attachment_count <= 0:
            return

        initialized_option = QStyleOptionViewItem(option)
        self.initStyleOption(initialized_option, index)
        widget = initialized_option.widget
        style = widget.style() if widget is not None else None
        icon_rect = (
            style.subElementRect(
                QStyle.SubElement.SE_ItemViewItemDecoration,
                initialized_option,
                widget,
            )
            if style is not None
            else None
        )
        if custom_icon_rect is not None:
            icon_rect = custom_icon_rect
        if icon_rect is not None and icon_rect.isValid() and icon_rect.width() >= 36:
            icon_left = icon_rect.left()
            icon_top = icon_rect.top()
            icon_width = icon_rect.width()
            try:
                actual_size = initialized_option.icon.actualSize(icon_rect.size())
                if 36 <= actual_size.width() < icon_rect.width():
                    icon_left += (icon_rect.width() - actual_size.width()) // 2
                    icon_width = actual_size.width()
                if 36 <= actual_size.height() < icon_rect.height():
                    icon_top += (icon_rect.height() - actual_size.height()) // 2
            except (AttributeError, RuntimeError):
                pass
        else:
            icon_width = min(
                _PREVIEW_WIDTH,
                max(36, initialized_option.rect.width()),
            )
            icon_left = initialized_option.rect.left() + max(
                0,
                (initialized_option.rect.width() - icon_width) // 2,
            )
            icon_top = initialized_option.rect.top() + 4

        diameter = 32
        margin = 7
        left = icon_left + icon_width - diameter - margin
        top = icon_top + margin

        painter.save()
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            outline_pen = QPen(QColor("#0b4f25"))
            outline_pen.setWidth(2)
            painter.setPen(outline_pen)
            painter.setBrush(QColor("#188038"))
            painter.drawEllipse(left, top, diameter, diameter)
            check_pen = QPen(QColor("#ffffff"))
            check_pen.setWidth(4)
            check_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            check_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(check_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawLine(left + 8, top + 16, left + 14, top + 22)
            painter.drawLine(left + 14, top + 22, left + 25, top + 10)
        finally:
            painter.restore()

    def _paint_book(self, painter, option, index, entry):
        initialized = QStyleOptionViewItem(option)
        self.initStyleOption(initialized, index)
        view = initialized.widget
        reason_view = not self._compact_covers and view is not None and view.viewMode() == QListView.ViewMode.ListMode
        rect = initialized.rect.adjusted(4, 4, -4, -4)
        if self._compact_covers:
            rect.setWidth(min(rect.width(), _QUEUE_TILE_WIDTH))
            rect.moveCenter(initialized.rect.center())
        palette = initialized.palette
        base = palette.color(QPalette.ColorRole.Base)
        accent = palette.color(QPalette.ColorRole.Highlight)
        text = palette.color(QPalette.ColorRole.Text)
        muted = QColor(text)
        muted.setAlpha(185)
        selected = bool(initialized.state & QStyle.StateFlag.State_Selected)
        background = QColor.fromRgbF(*(base_component * .92 + accent_component * .08
            for base_component, accent_component in zip(base.getRgbF()[:3], accent.getRgbF()[:3], strict=True))) if selected else base
        painter.save()
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setClipRect(rect)
            painter.setBrush(background)
            painter.setPen(QPen(accent if selected else palette.color(QPalette.ColorRole.Mid), 1.5 if selected else .5))
            painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 7, 7)
            cover_width, cover_height = _QUEUE_COVER_SIZE if self._compact_covers else (100, 138)
            icon_rect = (QRect(rect.left()+10, rect.top()+12, 44, 66) if reason_view else
                         QRect(rect.center().x()-cover_width//2, rect.top()+12, cover_width, cover_height))
            pixmap = initialized.icon.pixmap(icon_rect.size())
            # QIcon returns physical pixels at the screen's device pixel ratio.
            # Layout and drawPixmap's target rectangle use logical coordinates.
            cover_size = pixmap.deviceIndependentSize().toSize()
            centered = QRect(icon_rect.center().x()-cover_size.width()//2,
                             icon_rect.center().y()-cover_size.height()//2,
                             cover_size.width(), cover_size.height())
            painter.setClipRect(icon_rect, Qt.ClipOperation.IntersectClip)
            painter.drawPixmap(centered, pixmap)
            painter.setClipRect(rect)
            x = rect.left()+66 if reason_view else rect.left()+11
            y = rect.top()+10 if reason_view else icon_rect.bottom()+10
            width = rect.right()-x-10
            caption_rect = QRect(x, y, width, rect.bottom()-y-4)
            painter.setClipRect(caption_rect, Qt.ClipOperation.IntersectClip)
            font = initialized.font
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(text)
            line_height = painter.fontMetrics().height()
            painter.drawText(QRect(x,y,width,line_height*2), Qt.TextFlag.TextWordWrap, entry.title)
            y += line_height*2
            font.setBold(False)
            painter.setFont(font)
            painter.setPen(muted)
            if reason_view:
                names = " · ".join(entry.list_names) or t("reader_library_unlisted")
                painter.drawText(QRect(x,y,width,line_height), Qt.AlignmentFlag.AlignLeft,
                                 painter.fontMetrics().elidedText(names, Qt.TextElideMode.ElideRight, width))
                y += line_height
            if reason_view:
                reason = " ".join(entry.saved_reason.split()) or t("reader_library_add_reason")
                painter.drawText(QRect(x,y,width,line_height), Qt.AlignmentFlag.AlignLeft,
                                 painter.fontMetrics().elidedText(reason, Qt.TextElideMode.ElideRight, width))
                y += line_height
            summary = index.data(_BOOK_SUMMARY_ROLE) or ""
            painter.setPen(text)
            for line in str(summary).splitlines():
                painter.drawText(QRect(x,y,width,line_height), Qt.AlignmentFlag.AlignLeft,
                                 painter.fontMetrics().elidedText(line, Qt.TextElideMode.ElideRight, width))
                y += line_height
            metric = index.data(_BOOK_METRIC_ROLE)
            if metric:
                painter.drawText(QRect(x,rect.bottom()-line_height-5,width,line_height), Qt.AlignmentFlag.AlignLeft, str(metric))
            painter.setClipRect(rect)
            if initialized.state & QStyle.StateFlag.State_HasFocus:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                pen = QPen(accent, 1)
                pen.setStyle(Qt.PenStyle.DotLine)
                painter.setPen(pen)
                painter.drawRoundedRect(rect.adjusted(3,3,-3,-3), 5, 5)
            return centered
        finally:
            painter.restore()


def _bookshelf_delete_confirmation(
    *,
    document_count: int,
    keep_one: bool,
    source_files=(),
) -> str:
    if source_files:
        from PyQt6.QtCore import QLocale

        size = QLocale().formattedDataSize(sum(item.size for item in source_files), 1, QLocale.DataSizeFormat.DataSizeSIFormat)
        return tn("reader_bookshelf_delete_pdf_sources_confirm", len(source_files), size=size)
    if keep_one:
        return tn("reader_bookshelf_delete_others_confirm", document_count)
    if document_count > 1:
        return tn("reader_bookshelf_delete_selected_confirm", document_count)
    return t("reader_bookshelf_delete_confirm")


class _BookshelfDeleteDialog(QDialog):
    def __init__(self, parent, *, document_count: int, permanent: bool):
        super().__init__(parent)
        self.setObjectName("bookshelfDeleteReview")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle(t("reader_bookshelf_delete_review_title"))
        self.resize(760, 460)
        self._closed = False
        qconnect(self.finished, self._mark_closed)

        layout = QVBoxLayout(self)
        self._summary = QLabel(t("reader_bookshelf_checking_attached_cards"))
        self._summary.setWordWrap(True)
        layout.addWidget(self._summary)
        self._tree = QTreeWidget()
        self._tree.setAccessibleName(t("reader_bookshelf_delete_review_title"))
        self._tree.setHeaderLabels([t("reader_bookshelf_delete_review_document_card"),
                                    t("reader_type"), t("reader_position"), t("reader_details")])
        self._tree.setUniformRowHeights(True)
        self._tree.header().setStretchLastSection(False)
        self._tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._tree.header().setResizeContentsPrecision(60)
        for column in (1, 2, 3):
            self._tree.header().setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self._tree, 1)
        self._impact = QLabel()
        self._impact.setWordWrap(True)
        layout.addWidget(self._impact)

        buttons = QDialogButtonBox(self)
        self._delete = buttons.addButton(
            t("reader_delete") if permanent else tn("reader_bookshelf_delete_review_action", document_count),
            QDialogButtonBox.ButtonRole.DestructiveRole,
        )
        self._delete.setObjectName("bookshelfConfirmDelete")
        self._delete.setAutoDefault(False)
        self._delete.setEnabled(False)
        cancel = buttons.addButton(t("reader_cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        cancel.setDefault(True)
        cancel.setFocus()
        qconnect(self._delete.clicked, self.accept)
        qconnect(buttons.rejected, self.reject)
        layout.addWidget(buttons)

    def _mark_closed(self, _result: int) -> None:
        self._closed = True

    def accept(self) -> None:
        if self._delete.isEnabled():
            super().accept()

    def show_failure(self, message: str) -> None:
        self._summary.setText(message)

    def show_review(self, targets, rows_by_document, *, deleted_notes: set[int], impact: str, file_count: int) -> None:
        try:
            from .media_review_dialog import media_position_label
            from .render_batches import build_in_batches
        except ImportError:
            from media_review_dialog import media_position_label
            from render_batches import build_in_batches

        occurrences = Counter(row["card_id"] for rows in rows_by_document.values() for row in rows)
        includes_selected = any(row["note_id"] in deleted_notes for rows in rows_by_document.values() for row in rows)
        if includes_selected:
            summary = (tn("reader_bookshelf_delete_review_card_count", len(occurrences)) + "\n"
                       + t("reader_bookshelf_delete_review_selected_warning"))
        else:
            summary = (tn("reader_bookshelf_delete_attached_warning", len(occurrences)) if occurrences
                       else tn("reader_bookshelf_delete_review_card_count", 0))
        self._summary.setText(summary)
        self._impact.setText(impact)
        if file_count:
            self._delete.setText(tn("reader_bookshelf_delete_review_permanent_action", file_count))

        first_book = None

        def tree_items():
            for entry in targets:
                rows = rows_by_document[entry.card_id]
                yield None, [entry.title, "", "", tn("reader_bookshelf_delete_review_card_count", len(rows))]
                for row in rows:
                    yield entry.kind.casefold(), row

        def render(pair) -> None:
            nonlocal parent_item, first_book
            kind, row = pair
            if kind is None:
                parent_item = QTreeWidgetItem(self._tree, row)
                font = self._tree.font()
                font.setBold(True)
                parent_item.setFont(0, font)
                parent_item.setToolTip(0, row[0])
                return
            label = row["card_label"]
            details = []
            if occurrences[row["card_id"]] > 1:
                details.append(t("reader_bookshelf_delete_review_shared"))
            if row["note_id"] in deleted_notes:
                details.append(t("reader_bookshelf_delete_review_selected_card"))
            item = QTreeWidgetItem(parent_item, [
                label, t("reader_topic") if row["is_topic"] else t("reader_item"),
                media_position_label(kind, row["media_position"]), " · ".join(details),
            ])
            item.setToolTip(0, label)
            if first_book is None:
                first_book = parent_item
                first_book.setExpanded(True)

        parent_item = None
        build_in_batches(tree_items(), render, valid=lambda: not self._closed and not sip.isdeleted(self),
                         done=lambda: self._delete.setEnabled(True))


def _without_bookshelf_notes(
    entries: list[_BookshelfEntry],
    note_ids: tuple[int, ...],
) -> list[_BookshelfEntry]:
    deleted = {int(note_id) for note_id in note_ids if int(note_id) > 0}
    return [entry for entry in entries if entry.note_id not in deleted]


def _with_pdf_metadata_titles(
    entries: list[_BookshelfEntry],
    titles: dict[int, str],
) -> list[_BookshelfEntry]:
    return [
        replace(entry, metadata_title=titles[entry.card_id])
        if entry.kind == _KIND_PDF and titles.get(entry.card_id)
        else entry
        for entry in entries
    ]


class _BookshelfTagCompleter(QCompleter):
    """Complete the active tag token without replacing the whole query."""

    def splitPath(self, path: str) -> list[str]:
        query = str(path or "")
        widget = self.widget()
        try:
            cursor = int(widget.cursorPosition())
        except (AttributeError, RuntimeError, TypeError, ValueError):
            cursor = len(query)
        start, _end = _bookshelf_tag_token_bounds(query, cursor)
        return [query[start:cursor]]

    def pathFromIndex(self, index) -> str:
        completion = str(super().pathFromIndex(index) or "")
        widget = self.widget()
        try:
            query = str(widget.text() or "")
            cursor = int(widget.cursorPosition())
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return completion
        completed_query, completed_cursor = _complete_bookshelf_tag_query(
            query,
            completion,
            cursor,
        )

        def restore_cursor() -> None:
            try:
                if widget.text() == completed_query:
                    widget.setCursorPosition(completed_cursor)
            except (AttributeError, RuntimeError):
                return

        QTimer.singleShot(0, restore_cursor)
        return completed_query


def _load_bookshelf_entries(
    addon_dir: str,
    *,
    collection=None,
    profile: str | None = None,
) -> list[_BookshelfEntry]:
    """Return every live PDF/EPUB note, including suspended reading cards."""
    col = collection or mw.col
    captured_profile = str(profile) if profile is not None else str(_active_profile() or "")
    entries: list[_BookshelfEntry] = []
    note_specs = (
        (PDF_NOTE_TYPE, _KIND_PDF, PDF_COVER_FIELD, "PDF_Filename"),
        (EPUB_NOTE_TYPE, _KIND_EPUB, EPUB_COVER_FIELD, EPUB_FILE_FIELD),
    )
    for note_type, kind, cover_field, source_field in note_specs:
        try:
            note_ids = col.find_notes(f'note:"{note_type}"')
        except Exception:
            continue
        for note in load_document_notes(col, note_ids):
            card_id = note.card_id
            title = note.fields.get("Title", "").strip()
            if not title:
                title = note.first_field.strip()
            title = html.unescape(re.sub(r"<[^>]*>", "", title)).strip()

            entries.append(
                _BookshelfEntry(
                    title=title or str(note.note_id),
                    card_id=card_id,
                    kind=kind,
                    cover_filename=note.fields.get(cover_field, "").strip(),
                    source_filename=note.fields.get(source_field, "").strip(),
                    tags=_note_tags(note.tags),
                    note_id=note.note_id,
                )
            )

    if not entries:
        return []
    try:
        priorities = get_priorities(addon_dir, captured_profile, (entry.card_id for entry in entries))
        entries = [replace(entry, priority=priorities[entry.card_id]) if entry.card_id in priorities else entry
                   for entry in entries]
    except Exception:
        pass
    try:
        entries = _with_library_details(entries, _document_lists.load_document_library(addon_dir, captured_profile))
    except Exception:
        pass
    return sorted(entries, key=lambda entry: (entry.title.casefold(), entry.card_id))


def _load_bookshelf_snapshot(
    addon_dir: str,
    profile: str,
    *,
    collection=None,
) -> tuple[list[_BookshelfEntry], dict[int, int], dict]:
    """Load the shelf without waiting for optional duplicate/badge analysis."""
    col = collection or mw.col
    entries = _load_bookshelf_entries(
        addon_dir, collection=col, profile=profile,
    )
    covers = {}
    try:
        media_dir = str(col.media.dir() or '')
    except (AttributeError, RuntimeError):
        return entries, {}, covers
    # Only the first tile batch: no library-wide cache scan or PDF decoding.
    for entry in entries[:40]:
        source = _bookshelf_thumbnail_source(entry, media_dir=media_dir, profile=profile)
        if source is not None:
            pixels = _cover_cache.read(addon_dir, profile, source[2])
            if pixels is not None and source == _bookshelf_thumbnail_source(entry, media_dir=media_dir, profile=profile):
                covers[source[2]] = pixels
    return entries, {}, covers


def _filter_bookshelf_entries(
    entries: list[_BookshelfEntry],
    query: str,
    kind: str = _KIND_ALL,
    *,
    tag_query: str = "",
    tag_mode: str = _TAG_MODE_OR,
    duplicates_only: bool = False,
    duplicate_card_ids: Container[int] | None = None,
    missing_files_only: bool = False,
    missing_pdf_card_ids: set[int] | None = None,
    library_scope: str | int = "all",
) -> list[_BookshelfEntry]:
    needle = str(query or "").strip().casefold()
    normalized_kind = str(kind or _KIND_ALL).strip().upper()
    requested_tags = _parse_bookshelf_tag_query(tag_query)
    normalized_tag_mode = (
        _TAG_MODE_AND
        if str(tag_mode or "").strip().upper() == _TAG_MODE_AND
        else _TAG_MODE_OR
    )
    if duplicate_card_ids is None:
        duplicate_card_ids = _bookshelf_duplicate_matches(entries) if duplicates_only else ()

    def matches_tags(entry: _BookshelfEntry) -> bool:
        if not requested_tags:
            return True
        entry_tags = {
            str(tag or "").strip().casefold()
            for tag in entry.tags
            if str(tag or "").strip()
        }
        if normalized_tag_mode == _TAG_MODE_AND:
            return all(tag in entry_tags for tag in requested_tags)
        return any(tag in entry_tags for tag in requested_tags)

    return [
        entry
        for entry in entries
        if (normalized_kind == _KIND_ALL or entry.kind == normalized_kind)
        and (not needle or needle in " ".join((entry.title, entry.saved_reason, entry.saved_source)).casefold())
        and (library_scope == "all"
             or library_scope == "unlisted" and not entry.list_ids
             or library_scope == "no_reason" and not entry.saved_reason.strip()
             or isinstance(library_scope, int) and library_scope in entry.list_ids)
        and matches_tags(entry)
        and (not duplicates_only or entry.card_id in duplicate_card_ids)
        and (not missing_files_only or (
            entry.kind == _KIND_PDF and entry.card_id in (missing_pdf_card_ids or ())
        ))
    ]


def _bookshelf_count_text(
    all_entries: list[_BookshelfEntry],
    visible_entries: list[_BookshelfEntry],
    kind: str,
) -> str:
    normalized_kind = str(kind or _KIND_ALL).strip().upper()
    eligible = [
        entry
        for entry in all_entries
        if normalized_kind == _KIND_ALL or entry.kind == normalized_kind
    ]
    total = len(eligible)
    visible = len(visible_entries)
    kind_key = {
        _KIND_ALL: "reader_bookshelf_document_count",
        _KIND_PDF: "reader_bookshelf_pdf_count",
        _KIND_EPUB: "reader_bookshelf_epub_count",
    }.get(normalized_kind, "reader_bookshelf_document_count")
    count_label = tn(kind_key, total)
    if not total:
        return t({
            _KIND_ALL: "reader_bookshelf_no_documents",
            _KIND_PDF: "reader_bookshelf_no_pdfs",
            _KIND_EPUB: "reader_bookshelf_no_epubs",
        }.get(normalized_kind, "reader_bookshelf_no_documents"))
    if visible != total:
        return t("reader_bookshelf_showing", visible=visible, total=count_label)
    if normalized_kind == _KIND_ALL:
        pdf_count = sum(entry.kind == _KIND_PDF for entry in eligible)
        epub_count = sum(entry.kind == _KIND_EPUB for entry in eligible)
        return t("reader_bookshelf_all_summary", documents=count_label, pdfs=tn("reader_bookshelf_pdf_count", pdf_count), epubs=tn("reader_bookshelf_epub_count", epub_count))
    return count_label


def _bookshelf_source_path(entry: _BookshelfEntry, *, profile: str) -> str:
    """Return an existing document file contained in its captured profile."""
    if not profile or not entry.source_filename:
        return ""
    resolver = {
        _KIND_PDF: pdf_storage_abspath,
        _KIND_EPUB: epub_storage_abspath,
    }.get(entry.kind)
    if resolver is None:
        return ""
    try:
        path = resolver(entry.source_filename, profile=profile)
        return path if path and os.path.isfile(path) else ""
    except (OSError, RuntimeError, ValueError):
        return ""


def _load_missing_pdf_card_ids(
    entries: list[_BookshelfEntry],
    *,
    profile: str,
    cancelled: threading.Event | None = None,
) -> set[int]:
    """Check source files through profile containment, independently of covers."""
    missing: set[int] = set()
    for entry in entries:
        if cancelled is not None and cancelled.is_set():
            break
        if entry.kind == _KIND_PDF and not _bookshelf_source_path(entry, profile=profile):
            missing.add(entry.card_id)
    return missing


def _existing_media_preview_path(media_dir: str, cover_filename: str) -> str:
    """Resolve an Anki media preview without allowing it to escape media.dir()."""
    raw = str(cover_filename or "").strip()
    if not raw or not media_dir:
        return ""
    try:
        root = Path(media_dir).resolve()
        candidate = (root / raw).resolve()
        candidate.relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return ""
    return str(candidate) if candidate.is_file() else ""


def _render_pdf_first_page(pdf_path: str, render_width: int = _PREVIEW_WIDTH):
    """Render one small first-page image; safe to call in Anki's task worker."""
    if not pdf_path or not os.path.isfile(pdf_path):
        return None
    doc = QPdfDocument(None)
    try:
        doc.load(pdf_path)
        if doc.pageCount() <= 0:
            return None
        page_size = doc.pagePointSize(0)
        page_width = float(page_size.width() or 0)
        page_height = float(page_size.height() or 0)
        render_height = int(render_width * 1.414)
        if page_width > 0 and page_height > 0:
            scale = min(render_width / page_width, render_width * 2 / page_height)
            render_width = max(1, int(page_width * scale))
            render_height = max(1, int(page_height * scale))
        image = doc.render(0, QSize(render_width, render_height))
        return image if image is not None and not image.isNull() else None
    except Exception:
        return None
    finally:
        doc.close()


def _bookshelf_thumbnail_source(entry: _BookshelfEntry, *, media_dir: str, profile: str) -> tuple[str, bool, tuple] | None:
    """Validate containment and source identity for both memory and disk lookups."""
    try:
        cover_path = _existing_media_preview_path(media_dir, entry.cover_filename)
        path = cover_path or (
            pdf_storage_abspath(entry.source_filename, profile=profile)
            if entry.kind == _KIND_PDF else ""
        )
        if not path:
            return None
        signature = os.stat(path)
        if not stat.S_ISREG(signature.st_mode):
            return None
    except (OSError, RuntimeError, ValueError):
        return None
    stored_cover = bool(cover_path)
    key = (_COVER_RENDER_VERSION, _PREVIEW_WIDTH, _PREVIEW_WIDTH * 2,
           profile, path, stored_cover, signature.st_dev, signature.st_ino,
           signature.st_size, signature.st_mtime_ns, signature.st_ctime_ns)
    return path, stored_cover, key


def _image_from_cached_pixels(pixels):
    width, height, data = pixels
    return QImage(data, width, height, width * 4, QImage.Format.Format_RGBA8888).copy()


class _LibrarySidebar(QListWidget):
    def _over_pinned_filter(self, event) -> bool:
        item = self.itemAt(event.position().toPoint())
        return item is not None and isinstance(item.data(Qt.ItemDataRole.UserRole), str)

    def dragMoveEvent(self, event) -> None:
        if self._over_pinned_filter(event):
            event.ignore()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event) -> None:
        if self._over_pinned_filter(event):
            event.ignore()
        else:
            super().dropEvent(event)


class _ReadingPlanPanel(QWidget):
    """A compact, ordered list that stays visible while selecting books."""

    def __init__(self, shelf, plan: ReadingPlan):
        super().__init__(shelf)
        self._shelf = shelf
        self.plan = plan
        self._books = {}
        self._completed = frozenset()
        self._next_id = None
        self.setMinimumWidth(255)
        layout = QVBoxLayout(self)
        description = QLabel(t("reader_bookshelf_plan_description"))
        description.setTextFormat(Qt.TextFormat.PlainText)
        description.setWordWrap(True)
        layout.addWidget(description)
        self._status = QLabel()
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._status.setWordWrap(True)
        layout.addWidget(self._status)
        self._add = QPushButton(t("reader_bookshelf_queue_add"))
        self._open_next = QPushButton(t("reader_bookshelf_plan_open_next"))
        layout.addWidget(self._add)
        layout.addWidget(self._open_next)

        self.books = QListWidget()
        self.books.setAccessibleName(t("reader_bookshelf_plan"))
        self.books.setAccessibleDescription(t("reader_bookshelf_plan_reorder_hint"))
        self.books.setWordWrap(True)
        self.books.setStyleSheet("QListWidget::item { padding: 5px 6px; }")
        self.books.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.books.setDragDropOverwriteMode(False)

        row = QHBoxLayout()
        self._complete = QPushButton()
        self._remove = QPushButton(t("reader_bookshelf_plan_remove"))
        row.addWidget(self._complete, 1)
        row.addWidget(self._remove)
        layout.addLayout(row)
        self._up = QPushButton()
        self._down = QPushButton()
        for button, icon, key, direction in (
            (self._up, QStyle.StandardPixmap.SP_ArrowUp, "reader_bookshelf_queue_up", -1),
            (self._down, QStyle.StandardPixmap.SP_ArrowDown, "reader_bookshelf_queue_down", 1),
        ):
            button.setIcon(self.style().standardIcon(icon))
            button.setAccessibleName(t(key))
            button.setToolTip(t(key))
            qconnect(button.clicked, lambda _checked=False, step=direction: self._move(step))
            row.addWidget(button)
        for button in (self._add, self._open_next, self._complete, self._remove, self._up, self._down):
            button.setAutoDefault(False)
        layout.addWidget(self.books, 1)

        qconnect(self._add.clicked, self.add_selection)
        qconnect(self._open_next.clicked, lambda: self._open(self._next_id))
        qconnect(self._complete.clicked, self._toggle_complete)
        qconnect(self._remove.clicked, self._remove_selected)
        qconnect(self.books.itemActivated, lambda item: self._open(item.data(Qt.ItemDataRole.UserRole)))
        qconnect(self.books.currentItemChanged, self.update_actions)
        self.books.model().rowsMoved.connect(self._save_order, Qt.ConnectionType.QueuedConnection)

    def refresh(self, *, select_id=None, advance=False) -> None:
        selected = self._selected_id() if select_id is None else select_id
        plan = self.plan
        planned_ids = set(plan.order)
        self._books = {entry.card_id: entry for entry in self._shelf._entries if entry.card_id in planned_ids}
        self._completed = plan.completed_books(self._books, col=getattr(mw, "col", None))
        pending = tuple(cid for cid in plan.order if cid in self._books and cid not in self._completed)
        self._next_id = pending[0] if pending else None
        if advance or selected not in planned_ids:
            selected = self._next_id
        with QSignalBlocker(self.books):
            self.books.clear()
            prerequisite = None
            for position, cid in enumerate(plan.order, 1):
                entry = self._books.get(cid)
                title = entry.title if entry else t("reader_bookshelf_plan_missing")
                if entry is None:
                    status = t("reader_bookshelf_plan_unavailable")
                elif cid in self._completed:
                    status = t("reader_bookshelf_plan_complete")
                else:
                    status = (t("reader_bookshelf_plan_waiting", title=prerequisite)
                              if prerequisite is not None else t("reader_bookshelf_plan_next"))
                    prerequisite = title
                item = QListWidgetItem(f"{position}. {title}\n{status}")
                item.setToolTip("<qt>" + html.escape(f"{title} — {status}") + "</qt>")
                item.setData(Qt.ItemDataRole.UserRole, cid)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDropEnabled)
                self.books.addItem(item)
                if cid == selected:
                    self.books.setCurrentItem(item)
            if self.books.currentRow() < 0 and self.books.count():
                self.books.setCurrentRow(0)
        if self._next_id is not None:
            self._status.setText(t("reader_bookshelf_plan_progress",
                                   complete=len(self._books) - len(pending), total=len(self._books)))
        elif self._books:
            self._status.setText(t("reader_bookshelf_plan_finished"))
        else:
            self._status.setText(t("reader_bookshelf_plan_empty"))
        self.update_actions()

    def _selected_id(self):
        item = self.books.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def _addable(self) -> tuple[int, ...]:
        existing = set(self.plan.order)
        # Follow the visible shelf order for a multi-selection.
        book_list = self._shelf._list
        return tuple(dict.fromkeys(
            entry.card_id for item in sorted(book_list.selectedItems(), key=book_list.row)
            if isinstance(entry := item.data(Qt.ItemDataRole.UserRole), _BookshelfEntry)
            and entry.source_filename and entry.card_id not in existing
        ))

    def update_actions(self, *_args) -> None:
        cid = self._selected_id()
        row = self.books.currentRow()
        completed = cid in self._completed
        self._complete.setText(t("reader_bookshelf_plan_reopen") if completed
                               else t("reader_bookshelf_plan_mark_complete"))
        self._complete.setEnabled(cid in self._books)
        self._remove.setEnabled(cid is not None)
        self._up.setEnabled(row > 0)
        self._down.setEnabled(0 <= row < self.books.count() - 1)
        self._open_next.setEnabled(self._next_id is not None)
        self._add.setEnabled(len(self.plan.order) < MAX_PLAN_BOOKS and bool(self._addable()))

    def _save(self, plan: ReadingPlan, *, select_id=None, advance=False) -> None:
        if not self._shelf._library_current():
            return
        try:
            config = load_addon_config(mw.addonManager, _ADDON_PKG)
            profile = self._shelf._profile
            current = reading_plan_from_config(config, profile)
            if current != self.plan:
                self.plan = current
                tooltip(t("reader_bookshelf_plan_changed"), parent=self)
            elif plan != current:
                saved = config[READING_PLANS_KEY]
                save_addon_config(mw.addonManager, _ADDON_PKG, {
                    **config, READING_PLANS_KEY: {**saved, profile: plan.record()},
                })
                self.plan = plan
        except Exception:
            tooltip(t("settings_save_failed"), parent=self)
        self.refresh(select_id=select_id, advance=advance)

    def add_selection(self) -> None:
        added = self._addable()
        if not added:
            return
        if len(self.plan.order) + len(added) > MAX_PLAN_BOOKS:
            tooltip(t("reader_bookshelf_plan_limit", count=MAX_PLAN_BOOKS), parent=self)
            return
        self._save(self.plan.with_order(self.plan.order + added), select_id=added[0])

    def _save_order(self, *_args) -> None:
        order = tuple(self.books.item(row).data(Qt.ItemDataRole.UserRole) for row in range(self.books.count()))
        if order != self.plan.order:
            self._save(self.plan.with_order(order))

    def _move(self, offset: int) -> None:
        row = self.books.currentRow()
        target = row + offset
        if 0 <= row < self.books.count() and 0 <= target < self.books.count():
            order = list(self.plan.order)
            cid = order.pop(row)
            order.insert(target, cid)
            self._save(self.plan.with_order(tuple(order)), select_id=cid)

    def _toggle_complete(self) -> None:
        cid = self._selected_id()
        if cid in self._books:
            self._save(self.plan.with_completion(cid, complete=cid not in self._completed),
                       advance=cid == self._next_id)

    def _remove_selected(self) -> None:
        cid = self._selected_id()
        self._save(self.plan.with_order(tuple(book for book in self.plan.order if book != cid)))

    def _open(self, cid) -> None:
        entry = self._books.get(cid)
        if entry is not None:
            self._shelf._accept_plan_entry(entry)


class _DocumentBookshelfDialog(QDialog):
    """A searchable, progressively loaded grid of PDF and EPUB covers."""

    def __init__(
        self,
        parent=None,
        *,
        addon_dir: str,
        last_opened_card_id: int | None = None,
        entries: list[_BookshelfEntry] | None = None,
        attachment_counts: dict[int, int] | None = None,
        cached_covers: dict | None = None,
        selection_only: bool = False,
        tab_picker: bool = False,
        import_pdf=None,
        import_epub=None,
    ):
        super().__init__(parent)
        self._addon_dir = str(addon_dir)
        try:
            config = load_addon_config(mw.addonManager, _ADDON_PKG)
        except Exception:
            config = {}
        self._caption_fields = normalize_bookshelf_caption_fields(config.get("bookshelf_caption_fields"))
        self._tab_picker = tab_picker
        self._selection_only = selection_only or tab_picker
        self._reference_mode = "main"
        self.tab_cards: tuple[tuple[str, int], ...] = ()
        self._queued_entry: _BookshelfEntry | None = None
        try:
            self._profile = str(_active_profile() or "")
        except Exception:
            self._profile = ""
        sort_preferences = config.get("bookshelf_sort_by_profile", {}).get(self._profile, {})
        self._queue_ids = config.get(READING_QUEUES_KEY, {}).get(self._profile, [])
        self._random_seed = sort_preferences.get("random_seed", 0)
        self._entries = (
            list(entries)
            if entries is not None
            else _load_bookshelf_entries(addon_dir)
        )
        self._last_opened_card_id = last_opened_card_id
        self._book_drafts: dict[tuple[str, str], dict] = {}
        self._book_current_key = None
        self._library_scope: str | int = ("all" if self._selection_only else
            config.get(_LIBRARY_SELECTED_LIST_KEY, {}).get(self._profile, "all"))
        self._library_lists: list[tuple[int, str]] = []
        self._library_list_order = config.get(_LIBRARY_LIST_ORDER_KEY, {}).get(self._profile, [])
        self._list_update_pending = False
        self._tag_update_pending = False
        self._selection_revision = 0
        self._selection_restore_ids: set[int] = set()
        self._thumbnail_generation = 0
        self._thumbnail_queue: deque[_BookshelfEntry] = deque()
        self._thumbnail_cache = _THUMBNAIL_CACHE
        self._thumbnail_visible: dict[int, QListWidgetItem] = {}
        self._queue_thumbnail_visible: dict[int, QListWidgetItem] = {}
        self._thumbnail_attempted = set()
        self._thumbnail_busy = False
        self._duplicate_matches: Mapping[int, tuple[_BookshelfEntry, ...]] = {}
        self._attachment_counts = {
            int(card_id): max(0, int(count or 0))
            for card_id, count in dict(attachment_counts or {}).items()
            if int(card_id) > 0
        }
        self._attachment_checked_card_ids = set(self._attachment_counts)
        self._attachment_scan_in_progress = False
        self._attachment_scan_generation = 0
        self._delete_check_in_progress = False
        self._pdf_metadata_cancelled = threading.Event()
        # Parent teardown and a failed exec() can destroy the dialog without finished().
        self.destroyed.connect(self._pdf_metadata_cancelled.set)
        self._missing_files_cancelled = threading.Event()
        self._missing_pdf_card_ids: set[int] | None = None
        self._missing_files_pending = False
        self._missing_files_generation = 0
        self._statistics_cancelled = threading.Event()
        self._statistics_cache: dict[str, dict[int, int]] = {}
        self._statistics_pending = False
        self._book_summaries: dict[int, dict] = {}
        self._summary_pending = False
        self._summary_cancelled = threading.Event()
        self._sort_generation = 0
        self._random_order: dict[int, int] = {}
        self._sort_reset_selection = False
        self._priority_lower_is_more_important = configured_priority_lower_is_more_important()
        self._metadata_scan_pending = True
        self._analysis_generation = 0
        try:
            self._media_dir = str(mw.col.media.dir() or "")
        except Exception:
            self._media_dir = ""
        if cached_covers:
            for entry in self._entries[:40]:
                source = self._thumbnail_source(entry)
                if source and source[2] in cached_covers:
                    image = _image_from_cached_pixels(cached_covers[source[2]])
                    self._thumbnail_cache.put(source[2], QIcon(QPixmap.fromImage(image)),
                                              _PREVIEW_WIDTH * _PREVIEW_WIDTH * 2 * 4)

        self.setWindowTitle(t("reader_bookshelf_title"))
        self.resize(1320, 840)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        title = QLabel(f"<b>{t('reader_bookshelf_title')}</b>")
        title.setStyleSheet("font-size: 20px;")
        heading = QHBoxLayout()
        heading.addWidget(title)
        heading.addStretch()
        for callback, key in ((import_pdf, "reader_library_add_pdf"), (import_epub, "reader_library_add_epub")):
            if callback is not None and not self._selection_only:
                button = QPushButton(t(key))
                qconnect(button.clicked, lambda _checked=False, cb=callback: self._import_books(cb))
                heading.addWidget(button)
        layout.addLayout(heading)

        hint = QLabel(t("reader_library_intro"))
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(self._splitter, 1)
        sidebar = QWidget()
        sidebar.setMinimumWidth(150)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 8, 0)
        side_heading = QHBoxLayout()
        side_heading.addWidget(QLabel(t("reader_library_lists")))
        side_heading.addStretch()
        new_list = QPushButton("+")
        new_list.setFixedWidth(32)
        new_list.setAccessibleName(t("reader_library_new_list"))
        qconnect(new_list.clicked, self._create_library_list)
        side_heading.addWidget(new_list)
        side_layout.addLayout(side_heading)
        self._list_sidebar = _LibrarySidebar()
        self._list_sidebar.setAccessibleName(t("reader_library_lists"))
        self._list_sidebar.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self._list_sidebar.setDragDropOverwriteMode(False)
        self._list_sidebar.model().rowsMoved.connect(self._library_lists_reordered, Qt.ConnectionType.QueuedConnection)
        self._list_sidebar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        qconnect(self._list_sidebar.currentItemChanged, self._library_scope_changed)
        qconnect(self._list_sidebar.customContextMenuRequested, self._library_list_menu)
        side_layout.addWidget(self._list_sidebar, 1)
        side_hint = QLabel(t("reader_library_lists_hint"))
        side_hint.setWordWrap(True)
        side_layout.addWidget(side_hint)
        self._splitter.addWidget(sidebar)
        center = QWidget()
        self._splitter.addWidget(center)
        layout = QVBoxLayout(center)
        layout.setContentsMargins(6, 0, 6, 0)

        kind_row = QHBoxLayout()
        kind_row.addWidget(QLabel(t("reader_show_label")))
        self._kind_combo = QComboBox()
        self._kind_combo.addItem(t("reader_bookshelf_all_documents"), _KIND_ALL)
        self._kind_combo.addItem(t("reader_bookshelf_pdfs"), _KIND_PDF)
        self._kind_combo.addItem(t("reader_bookshelf_epubs"), _KIND_EPUB)
        kind_row.addWidget(self._kind_combo)
        self._view_combo = QComboBox()
        self._view_combo.addItem(t("reader_library_cover_view"), "covers")
        self._view_combo.addItem(t("reader_library_reason_view"), "reasons")
        self._view_combo.setAccessibleName(t("reader_library_view"))
        kind_row.addWidget(self._view_combo)
        self._duplicates_only_cb = QCheckBox(
            t("reader_bookshelf_duplicates_only")
        )
        more_filters = QPushButton(t("reader_library_more_filters"))
        more_filters.setCheckable(True)
        kind_row.addWidget(more_filters)
        kind_row.addStretch(1)
        layout.addLayout(kind_row)

        advanced_filters = QWidget()
        advanced_layout = QVBoxLayout(advanced_filters)
        advanced_layout.setContentsMargins(0, 0, 0, 0)
        advanced_layout.addWidget(self._duplicates_only_cb)
        layout.addWidget(advanced_filters)
        advanced_filters.hide()
        qconnect(more_filters.toggled, advanced_filters.setVisible)
        # Reading PDF metadata is a whole-library scan. Start it only when the
        # advanced filters are first requested, and reuse an in-flight result.
        qconnect(more_filters.toggled, lambda expanded: self._start_pdf_metadata_scan()
                 if expanded and self._analysis_generation == 0 else None)

        files_row = QHBoxLayout()
        self._missing_files_only_cb = QCheckBox(t("reader_bookshelf_missing_files_only"))
        self._missing_files_only_cb.setToolTip(t("reader_bookshelf_missing_files_hint"))
        files_row.addWidget(self._missing_files_only_cb)
        self._check_files_button = QPushButton(t("reader_bookshelf_check_files_again"))
        self._check_files_button.setEnabled(False)
        files_row.addWidget(self._check_files_button)
        files_row.addStretch(1)
        advanced_layout.addLayout(files_row)

        sort_row = QHBoxLayout()
        sort_row.addWidget(QLabel(t("reader_bookshelf_sort_by")))
        self._sort_combo = QComboBox()
        for mode, key in (
            ("title", "reader_bookshelf_sort_title"),
            ("last_added", "reader_bookshelf_sort_last_added"),
            ("priority", "reader_bookshelf_sort_priority"),
            ("due", "reader_bookshelf_sort_due"),
            ("reviews", "reader_bookshelf_sort_reviews"),
            ("annotations", "reader_bookshelf_sort_annotations"),
            ("random", "reader_bookshelf_sort_random"),
        ):
            self._sort_combo.addItem(t(key), mode)
        self._sort_combo.setCurrentIndex(self._sort_combo.findData(sort_preferences.get("mode", "title")))
        self._sort_combo.setAccessibleName(t("reader_bookshelf_sort_by"))
        self._sort_combo.setToolTip(t("reader_bookshelf_sort_hint"))
        sort_row.addWidget(self._sort_combo)
        self._reverse_sort_cb = QCheckBox(t("reader_bookshelf_reverse_order"))
        self._reverse_sort_cb.setChecked(sort_preferences.get("reverse", False))
        sort_row.addWidget(self._reverse_sort_cb)
        self._shuffle_button = QPushButton(t("reader_bookshelf_shuffle_again"))
        self._shuffle_button.setEnabled(False)
        qconnect(self._shuffle_button.clicked, self._shuffle_again)
        sort_row.addWidget(self._shuffle_button)
        sort_row.addStretch(1)
        layout.addLayout(sort_row)

        self._search = QLineEdit()
        self._search.setPlaceholderText(t("reader_library_search"))
        self._search.setClearButtonEnabled(True)
        layout.addWidget(self._search)

        tag_row = QHBoxLayout()
        tag_row.addWidget(QLabel(t("reader_tags_label")))
        self._tag_search = QLineEdit()
        self._tag_search.setPlaceholderText(
            t("reader_bookshelf_filter_tags_placeholder")
        )
        self._tag_search.setClearButtonEnabled(True)
        self._tag_search.setMaxLength(_MAX_TAG_FILTER_CHARS)
        self._tag_search.setToolTip(
            t("reader_bookshelf_filter_tags_hint")
        )
        self._tag_search.setAccessibleName(t("reader_bookshelf_tag_filter_accessible"))
        tag_row.addWidget(self._tag_search, 1)

        tag_suggestions = _bookshelf_tag_suggestions(self._entries)
        self._tag_completer = _BookshelfTagCompleter(
            list(tag_suggestions),
            self._tag_search,
        )
        self._tag_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._tag_completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self._tag_completer.setCompletionMode(
            QCompleter.CompletionMode.PopupCompletion
        )
        self._tag_completer.setMaxVisibleItems(12)
        self._tag_search.setCompleter(self._tag_completer)

        self._browse_tags_button = QPushButton(t("reader_bookshelf_browse_tags"))
        self._browse_tags_button.setAccessibleName(t("reader_bookshelf_browse_tags_accessible"))
        self._browse_tags_button.setEnabled(bool(tag_suggestions))
        self._browse_tags_button.setToolTip(
            t("reader_bookshelf_browse_tags_hint")
            if tag_suggestions
            else t("reader_bookshelf_no_tags")
        )
        tag_row.addWidget(self._browse_tags_button)

        self._tag_mode_combo = QComboBox()
        self._tag_mode_combo.addItem(t("reader_bookshelf_any_tag"), _TAG_MODE_OR)
        self._tag_mode_combo.addItem(t("reader_bookshelf_all_tags"), _TAG_MODE_AND)
        self._tag_mode_combo.setToolTip(
            t("reader_bookshelf_tag_mode_hint")
        )
        tag_row.addWidget(self._tag_mode_combo)
        layout.addLayout(tag_row)

        self._count_label = QLabel("")
        try:
            background_lightness = self.palette().color(
                QPalette.ColorRole.Window
            ).lightness()
        except Exception:
            background_lightness = 255
        self._caption_color, muted_color = _bookshelf_theme_colors(
            background_lightness
        )
        self._count_label.setStyleSheet(f"color: {muted_color};")
        count_row = QHBoxLayout()
        count_row.addWidget(self._count_label, 1)
        self._edit_tags_button = QPushButton(t("reader_library_quick_edit_tags"))
        self._edit_tags_button.setAutoDefault(False)
        self._edit_tags_button.setToolTip(t("reader_library_multi_select_hint"))
        self._edit_tags_button.setVisible(not self._selection_only)
        qconnect(self._edit_tags_button.clicked, self._edit_selected_tags)
        count_row.addWidget(self._edit_tags_button)
        self._add_to_list_button = QPushButton(t("reader_library_add_selected_to_list"))
        self._add_to_list_button.setAutoDefault(False)
        self._add_to_list_button.setToolTip(t("reader_library_multi_select_hint"))
        qconnect(self._add_to_list_button.clicked, self._add_selected_to_list)
        count_row.addWidget(self._add_to_list_button)
        self._add_to_list_button.setVisible(not self._selection_only)
        self._details_button = QPushButton(t("reader_library_details"))
        self._details_button.setAutoDefault(False)
        self._details_button.setCheckable(True)
        count_row.addWidget(self._details_button)
        self._display_button = QPushButton(t("reader_bookshelf_display"))
        self._display_button.setAutoDefault(False)
        qconnect(self._display_button.clicked, self._configure_display)
        count_row.addWidget(self._display_button)
        layout.addLayout(count_row)

        self._list = QListWidget()
        self._list.setViewMode(QListView.ViewMode.IconMode)
        self._list.setResizeMode(QListView.ResizeMode.Adjust)
        self._list.setMovement(QListView.Movement.Static)
        self._list.setWrapping(True)
        self._list.setWordWrap(True)
        self._list.setUniformItemSizes(True)
        self._list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self._list.setSpacing(8)
        self._list.setIconSize(QSize(_PREVIEW_WIDTH, _PREVIEW_HEIGHT))
        self._list.setGridSize(QSize(_TILE_WIDTH, _TILE_HEIGHT))
        self._list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection if selection_only and not tab_picker
                                    else QAbstractItemView.SelectionMode.ExtendedSelection)
        self._list.setAccessibleDescription(t("reader_library_multi_select_hint"))
        self._list.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._list.setStyleSheet(
            "QListWidget::item {"
            f" color: {self._caption_color};"
            " padding: 4px;"
            "}"
            "QListWidget::item:selected {"
            f" color: {self._caption_color};"
            "}"
        )
        self._bookshelf_item_delegate = _BookshelfItemDelegate(self._list)
        self._list.setItemDelegate(self._bookshelf_item_delegate)
        layout.addWidget(self._list, 1)

        self._preserve_history_cb = QCheckBox(
            t("reader_bookshelf_preserve_history")
        )
        self._preserve_history_cb.setChecked(False)
        layout.addWidget(self._preserve_history_cb)

        self._study_card_cb = QCheckBox(t("reader_open_card_to_study"))
        self._study_card_cb.setChecked(False)
        layout.addWidget(self._study_card_cb)
        if self._selection_only:
            self._study_card_cb.hide()
            self._preserve_history_cb.hide()

        footer = QHBoxLayout()
        footer.setSpacing(12)
        footer.addStretch(1)
        cancel_button = QPushButton(t("reader_cancel"))
        qconnect(cancel_button.clicked, self.reject)
        footer.addWidget(cancel_button)
        self._open_button = QPushButton(t("reader_library_open_book"))
        self._open_button.setDefault(True)
        qconnect(self._open_button.clicked, self._accept_current)
        footer.addWidget(self._open_button)
        self._open_button.setVisible(not tab_picker)
        self._open_tabs_button = QPushButton(t("workspace_open_in_new_tabs"), self)
        self._open_tabs_button.setVisible(not self._selection_only or tab_picker)
        self._open_tabs_button.setToolTip(t("reader_library_multi_select_hint"))
        qconnect(self._open_tabs_button.clicked, self._accept_tabs)
        footer.addWidget(self._open_tabs_button)
        layout.addLayout(footer)

        try:
            from .document_details import BookDetailsEditor
        except ImportError:
            from document_details import BookDetailsEditor
        details_panel = QScrollArea()
        self._details_panel = details_panel
        details_panel.setWidgetResizable(True)
        details_panel.setFrameShape(QScrollArea.Shape.NoFrame)
        details_panel.setAccessibleName(t("reader_library_details"))
        details_panel.setMinimumWidth(260)
        details_panel.setMaximumWidth(360)
        details_content = QWidget()
        details_panel.setWidget(details_content)
        details_layout = QVBoxLayout(details_content)
        details_layout.setContentsMargins(16, 0, 0, 0)
        self._book_title = QLabel(t("reader_library_select_book"))
        self._book_title.setTextFormat(Qt.TextFormat.PlainText)
        self._book_title.setWordWrap(True)
        self._book_title.setStyleSheet("font-size: 17px; font-weight: bold;")
        self._book_cover = QLabel()
        self._book_cover.setAlignment(Qt.AlignmentFlag.AlignLeft)
        details_layout.addWidget(self._book_cover)
        details_layout.addWidget(self._book_title)
        self._book_kind = QLabel()
        details_layout.addWidget(self._book_kind)
        self._book_details = BookDetailsEditor(self._addon_dir, self._profile, details_content, available_lists=[])
        qconnect(self._book_details.changed, self._book_details_changed)
        details_layout.addWidget(self._book_details)
        save_row = QHBoxLayout()
        self._book_status = QLabel()
        save_row.addWidget(self._book_status, 1)
        self._save_book_button = QPushButton(t("reader_library_save_changes"))
        self._save_book_button.setAutoDefault(False)
        qconnect(self._save_book_button.clicked, self._save_book_details)
        save_row.addWidget(self._save_book_button)
        details_layout.addLayout(save_row)
        details_layout.addStretch(1)
        self._splitter.addWidget(details_panel)
        if not self._selection_only:
            self._setup_reading_queue(heading)
            self._setup_reading_plan(heading, reading_plan_from_config(config, self._profile))
        self._splitter.setSizes([170, 790, 310, 270, 300] if not self._selection_only else [170, 790, 310])
        details_panel.hide()
        qconnect(self._details_button.toggled, details_panel.setVisible)

        self._filter_timer = QTimer(self)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.setInterval(160)
        qconnect(self._filter_timer.timeout, self._refresh)
        self._thumbnail_timer = QTimer(self)
        self._thumbnail_timer.setSingleShot(True)
        self._thumbnail_timer.setInterval(80)
        qconnect(self._thumbnail_timer.timeout, self._prioritize_thumbnails)
        qconnect(self._list.verticalScrollBar().valueChanged, lambda _value: self._thumbnail_timer.start())
        if not self._selection_only:
            qconnect(self._queue_list.verticalScrollBar().valueChanged, lambda _value: self._thumbnail_timer.start())
            qconnect(self._queue_button.toggled, lambda _visible: self._thumbnail_timer.start())
        qconnect(self._search.textChanged, lambda _text: self._filter_timer.start())
        qconnect(self._kind_combo.currentIndexChanged, self._refresh)
        qconnect(self._view_combo.currentIndexChanged, self._refresh)
        qconnect(self._missing_files_only_cb.stateChanged, self._missing_files_filter_changed)
        qconnect(self._check_files_button.clicked, self._start_missing_files_scan)
        qconnect(self._sort_combo.currentIndexChanged, self._sort_changed)
        qconnect(self._reverse_sort_cb.stateChanged, self._sort_direction_changed)
        qconnect(
            self._duplicates_only_cb.stateChanged,
            self._duplicates_filter_changed,
        )
        qconnect(self._tag_search.textChanged, lambda _text: self._filter_timer.start())
        qconnect(self._tag_mode_combo.currentIndexChanged, self._refresh)
        qconnect(self._browse_tags_button.clicked, self._show_tag_suggestions)
        qconnect(self._search.returnPressed, self._accept_current)
        qconnect(self._tag_search.returnPressed, self._accept_current)
        qconnect(self._list.itemActivated, self._accept_item)
        qconnect(self._list.currentItemChanged, self._update_option_availability)
        qconnect(self._list.currentItemChanged, self._update_book_details)
        qconnect(self._list.itemSelectionChanged, self._book_selection_changed)
        qconnect(self._list.customContextMenuRequested, self._show_context_menu)
        qconnect(
            self.finished,
            lambda *_args: self._pdf_metadata_cancelled.set(),
        )
        qconnect(self.finished, lambda *_args: self._statistics_cancelled.set())
        qconnect(self.finished, lambda *_args: self._summary_cancelled.set())
        qconnect(self.finished, lambda *_args: self._missing_files_cancelled.set())
        qconnect(self.finished, self._release_thumbnails)
        self._search.installEventFilter(self)
        self._tag_search.installEventFilter(self)

        self._update_duplicate_filter_state()
        self._reload_library_lists()
        self._sort_changed(remember=False)
        self._search.setFocus()

    def _setup_reading_queue(self, heading) -> None:
        description = t("reader_bookshelf_queue_description")
        self._queue_button = QPushButton()
        self._queue_button.setCheckable(True)
        self._queue_button.setAutoDefault(False)
        self._queue_button.setToolTip("<qt>" + html.escape(description) + "</qt>")
        self._queue_button.setAccessibleDescription(description)
        heading.addWidget(self._queue_button)

        self._queue_panel = QWidget()
        self._queue_panel.setMinimumWidth(240)
        layout = QVBoxLayout(self._queue_panel)
        help_label = QLabel(description)
        help_label.setTextFormat(Qt.TextFormat.PlainText)
        help_label.setWordWrap(True)
        layout.addWidget(help_label)
        self._queue_hint = QLabel()
        self._queue_hint.setWordWrap(True)
        layout.addWidget(self._queue_hint)

        self._queue_next_button = QPushButton(t("reader_bookshelf_queue_next"))
        self._queue_next_button.setAutoDefault(False)
        qconnect(self._queue_next_button.clicked, lambda: self._accept_queue_item(self._queue_list.item(0)))
        layout.addWidget(self._queue_next_button)

        self._queue_add_button = QPushButton(t("reader_bookshelf_queue_add"))
        self._queue_add_button.setAutoDefault(False)
        qconnect(self._queue_add_button.clicked, self._add_to_reading_queue)
        layout.addWidget(self._queue_add_button)

        self._queue_list = QListWidget()
        self._queue_list.setAccessibleName(t("reader_bookshelf_queue_title"))
        self._queue_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self._queue_list.setDragDropOverwriteMode(False)
        self._queue_list.setUniformItemSizes(True)
        self._queue_list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self._queue_list.setSpacing(4)
        self._queue_list.setItemDelegate(_BookshelfItemDelegate(self._queue_list, compact_covers=True))
        self._queue_list.model().rowsMoved.connect(self._queue_reordered, Qt.ConnectionType.QueuedConnection)
        qconnect(self._queue_list.currentRowChanged, self._update_queue_actions)
        qconnect(self._queue_list.itemDoubleClicked, self._accept_queue_item)

        manage = QHBoxLayout()
        self._queue_up_button = QPushButton()
        self._queue_down_button = QPushButton()
        for button, icon, key, offset in (
            (self._queue_up_button, QStyle.StandardPixmap.SP_ArrowUp, "reader_bookshelf_queue_up", -1),
            (self._queue_down_button, QStyle.StandardPixmap.SP_ArrowDown, "reader_bookshelf_queue_down", 1),
        ):
            # Keep localized labels available even where only icons fit.
            button.setIcon(button.style().standardIcon(icon))
            label = t(key)
            button.setToolTip(label)
            button.setAccessibleName(label)
            button.setAutoDefault(False)
            qconnect(button.clicked, lambda _checked=False, step=offset: self._move_queue_item(step))
            manage.addWidget(button)
        self._queue_remove_button = QPushButton(t("common_remove"))
        self._queue_remove_button.setAutoDefault(False)
        qconnect(self._queue_remove_button.clicked, self._remove_queue_item)
        manage.addWidget(self._queue_remove_button, 1)
        layout.addLayout(manage)
        layout.addWidget(self._queue_list, 1)

        self._splitter.addWidget(self._queue_panel)
        self._splitter.setCollapsible(self._splitter.indexOf(self._queue_panel), False)
        qconnect(self._queue_button.toggled, self._queue_panel.setVisible)
        self._queue_button.setChecked(bool(self._queue_ids))
        self._queue_panel.setVisible(self._queue_button.isChecked())

    def _setup_reading_plan(self, heading, plan: ReadingPlan) -> None:
        description = t("reader_bookshelf_plan_description")
        self._plan_button = QPushButton(t("reader_bookshelf_plan"))
        self._plan_button.setCheckable(True)
        self._plan_button.setAutoDefault(False)
        self._plan_button.setToolTip("<qt>" + html.escape(description) + "</qt>")
        self._plan_button.setAccessibleDescription(description)
        heading.addWidget(self._plan_button)
        self._plan_panel = _ReadingPlanPanel(self, plan)
        self._splitter.addWidget(self._plan_panel)
        self._splitter.setCollapsible(self._splitter.indexOf(self._plan_panel), False)
        self._plan_panel.hide()

        def toggle_plan(visible: bool) -> None:
            if visible:
                self._queue_button.setChecked(False)
                self._plan_panel.refresh()
            self._plan_panel.setVisible(visible)

        qconnect(self._plan_button.toggled, toggle_plan)
        qconnect(self._queue_button.toggled, lambda visible: self._plan_button.setChecked(False) if visible else None)
        if plan.order and not self._queue_button.isChecked():
            self._plan_button.setChecked(True)

    def _refresh_reading_plan(self) -> None:
        if not self._selection_only:
            self._plan_panel.refresh()

    def _accept_plan_entry(self, entry: _BookshelfEntry) -> None:
        if not self._library_current():
            return
        if not _bookshelf_source_path(entry, profile=self._profile):
            tooltip(t("reader_bookshelf_plan_unavailable"), parent=self)
            return
        self._queued_entry = entry
        self.accept()
        if self.result() != QDialog.DialogCode.Accepted:
            self._queued_entry = None

    def _refresh_reading_queue(self) -> None:
        if self._selection_only:
            return
        selected = self._queue_list.currentItem()
        selected_id = selected.data(Qt.ItemDataRole.UserRole).card_id if selected is not None else None
        queued = set(self._queue_ids)
        self._queue_entries = {entry.card_id: entry for entry in self._entries if entry.card_id in queued} if queued else {}
        self._queue_thumbnail_visible.clear()
        self._queue_list.clear()
        row_size = QSize(_QUEUE_TILE_WIDTH, _QUEUE_COVER_SIZE[1] + 38 + 2 * self._queue_list.fontMetrics().height())
        placeholder = self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon)
        for card_id in self._queue_ids:
            entry = self._queue_entries.get(card_id)
            if entry is None:
                continue
            item = QListWidgetItem(placeholder, entry.title)
            tooltip_text = t("reader_bookshelf_basic_tooltip", title=entry.title, kind=entry.kind)
            item.setToolTip("<qt>" + html.escape(tooltip_text).replace("\n", "<br>") + "</qt>")
            item.setData(Qt.ItemDataRole.UserRole, entry)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDropEnabled)
            item.setSizeHint(row_size)
            self._queue_list.addItem(item)
            if card_id == selected_id:
                self._queue_list.setCurrentItem(item)
        count = self._queue_list.count()
        self._queue_button.setText(t("reader_bookshelf_queue_toggle", count=count))
        self._queue_hint.setText(t("reader_bookshelf_queue_hint") if count else t("reader_bookshelf_queue_empty"))
        self._update_queue_actions()
        if self._queue_list.isVisible():
            self._thumbnail_timer.start()

    def _update_queue_actions(self, *_args) -> None:
        if self._selection_only:
            return
        row, count = self._queue_list.currentRow(), self._queue_list.count()
        self._queue_next_button.setEnabled(count > 0)
        self._queue_up_button.setEnabled(row > 0)
        self._queue_down_button.setEnabled(0 <= row < count - 1)
        self._queue_remove_button.setEnabled(row >= 0)
        self._queue_add_button.setEnabled(any(
            entry.card_id not in self._queue_entries and entry.source_filename
            for entry in self._selected_library_entries()
        ))

    def _save_reading_queue(self, order: list[int]) -> None:
        if order == self._queue_ids or not self._profile or self._profile != _active_profile():
            return
        parent = self if self.isVisible() else mw
        try:
            config = load_addon_config(mw.addonManager, _ADDON_PKG)
            saved = config[READING_QUEUES_KEY]
            current = saved.get(self._profile, [])
            if current != self._queue_ids:
                self._queue_ids = current
                tooltip(t("reader_bookshelf_queue_changed"), parent=parent)
                return
            save_addon_config(mw.addonManager, _ADDON_PKG, {
                **config, READING_QUEUES_KEY: {**saved, self._profile: order},
            })
            self._queue_ids = order
        except Exception:
            tooltip(t("settings_save_failed"), parent=parent)

    def _add_to_reading_queue(self) -> None:
        if not self._library_current():
            return
        queued = set(self._queue_ids)
        added = [entry.card_id for entry in self._selected_library_entries()
                 if entry.source_filename and entry.card_id not in queued]
        self._save_reading_queue(self._queue_ids + added)
        self._refresh_reading_queue()

    def _queue_reordered(self, *_args) -> None:
        if not self._library_current():
            return
        order = [self._queue_list.item(row).data(Qt.ItemDataRole.UserRole).card_id for row in range(self._queue_list.count())]
        # Keep removed Anki documents recoverable through Anki Undo.
        order.extend(card_id for card_id in self._queue_ids if card_id not in self._queue_entries)
        self._save_reading_queue(order)
        if order != self._queue_ids:
            self._refresh_reading_queue()
        else:
            self._update_queue_actions()
            self._thumbnail_timer.start()

    def _move_queue_item(self, offset: int) -> None:
        row = self._queue_list.currentRow()
        target = row + offset
        if row >= 0 and 0 <= target < self._queue_list.count():
            item = self._queue_list.takeItem(row)
            self._queue_list.insertItem(target, item)
            self._queue_list.setCurrentItem(item)
            self._queue_reordered()

    def _remove_queue_item(self) -> None:
        item = self._queue_list.currentItem()
        if item is not None and self._library_current():
            card_id = item.data(Qt.ItemDataRole.UserRole).card_id
            self._save_reading_queue([queued for queued in self._queue_ids if queued != card_id])
            self._refresh_reading_queue()

    def _accept_queue_item(self, item: QListWidgetItem | None) -> None:
        if item is None or not self._library_current():
            return
        entry = item.data(Qt.ItemDataRole.UserRole)
        if not _bookshelf_source_path(entry, profile=self._profile):
            tooltip(t("reader_bookshelf_queue_unavailable"), parent=self)
            return
        self._queued_entry = entry
        self._reference_mode = "queue"
        self.accept()
        if self.result() != QDialog.DialogCode.Accepted:
            self._queued_entry = None
            self._reference_mode = "main"

    def advance_reading_queue(self, card_id: int) -> None:
        """Rotate only after the selected reader has opened."""
        self._save_reading_queue(rotate_reading_queue(self._queue_ids, card_id))

    def _configure_display(self, *_args) -> None:
        if not self._library_current():
            return
        try:
            from .settings_dialog import BookshelfDisplayOptions
        except ImportError:
            from settings_dialog import BookshelfDisplayOptions
        captured_collection = mw.col
        dialog = QDialog(self)
        dialog.setWindowTitle(t("reader_bookshelf_display_title"))
        dialog.resize(440, 440)
        layout = QVBoxLayout(dialog)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        options = BookshelfDisplayOptions(self._caption_fields)
        scroll.setWidget(options)
        layout.addWidget(scroll, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        qconnect(buttons.accepted, dialog.accept)
        qconnect(buttons.rejected, dialog.reject)
        layout.addWidget(buttons)
        accepted = dialog.exec()
        fields = options.fields
        dialog.deleteLater()
        if (not accepted or not self._library_current() or mw.col is not captured_collection
                or fields == self._caption_fields):
            return
        try:
            config = dict(load_addon_config(mw.addonManager, _ADDON_PKG))
            config["bookshelf_caption_fields"] = fields
            save_addon_config(mw.addonManager, _ADDON_PKG, config)
        except Exception:
            tooltip(t("settings_save_failed"), parent=self)
            return
        self._caption_fields = fields
        self._summary_cancelled.set()
        self._summary_cancelled = threading.Event()
        self._summary_pending = False
        self._book_summaries.clear()
        self._refresh()

    def _library_current(self) -> bool:
        return (not self._pdf_metadata_cancelled.is_set()
                and str(_active_profile() or "") == self._profile)

    def _reload_library_lists(self) -> None:
        try:
            lists = _document_lists.get_document_lists(self._addon_dir, self._profile)
            positions = {list_id: index for index, list_id in enumerate(self._library_list_order)}
            self._library_lists = sorted(lists, key=lambda item: positions.get(item[0], len(positions)))
            self._library_available = True
        except Exception:
            self._library_available = False
        self._book_details.reload_lists(self._library_lists)
        names = dict(self._library_lists)
        self._entries = [replace(e, list_names=tuple(names[i] for i in e.list_ids if i in names))
                         for e in self._entries]
        self._refresh_library_sidebar()
        self._refresh_reading_queue()
        self._refresh_reading_plan()

    def _refresh_library_sidebar(self) -> None:
        if not hasattr(self, "_list_sidebar"):
            return
        self._list_sidebar.blockSignals(True)
        self._list_sidebar.clear()
        scopes = [(scope, t(label)) for scope, label in _LIBRARY_FILTERS] + self._library_lists
        if self._library_scope not in dict(scopes):
            self._library_scope = "all"
        counts = defaultdict(set)
        for entry in self._entries:
            identity = entry.library_key or entry.card_id
            for scope in ("all", *entry.list_ids):
                counts[scope].add(identity)
            if not entry.list_ids:
                counts["unlisted"].add(identity)
            if not entry.saved_reason.strip():
                counts["no_reason"].add(identity)
        for scope, name in scopes:
            count = len(counts[scope])
            item = QListWidgetItem(f"{name}  {count}")
            item.setData(Qt.ItemDataRole.UserRole, scope)
            flags = item.flags() & ~Qt.ItemFlag.ItemIsDropEnabled
            if isinstance(scope, str):
                flags &= ~Qt.ItemFlag.ItemIsDragEnabled
            item.setFlags(flags)
            self._list_sidebar.addItem(item)
            if scope == self._library_scope:
                self._list_sidebar.setCurrentItem(item)
        self._list_sidebar.blockSignals(False)

    def _library_lists_reordered(self, *_args) -> None:
        if not self._profile or not self._library_current():
            return
        sidebar = self._list_sidebar
        scopes = [sidebar.item(row).data(Qt.ItemDataRole.UserRole) for row in range(sidebar.count())]
        pinned = [scope for scope, _label in _LIBRARY_FILTERS]
        if scopes[:len(pinned)] != pinned:
            self._refresh_library_sidebar()
            return
        order = scopes[len(pinned):]
        names = dict(self._library_lists)
        if order == list(names):
            return
        try:
            config = load_addon_config(mw.addonManager, _ADDON_PKG)
            saved = config[_LIBRARY_LIST_ORDER_KEY]
            current = saved.get(self._profile, [])
            if current != self._library_list_order:
                self._library_list_order = current
                self._reload_library_lists()
                tooltip(t("settings_save_failed"), parent=self)
                return
            save_addon_config(mw.addonManager, _ADDON_PKG, {
                **config, _LIBRARY_LIST_ORDER_KEY: {**saved, self._profile: order},
            })
        except Exception:
            self._refresh_library_sidebar()
            tooltip(t("settings_save_failed"), parent=self)
            return
        self._library_list_order = order
        self._library_lists = [(list_id, names[list_id]) for list_id in order]
        self._book_details.reload_lists(self._library_lists)

    def _save_library_scope(self) -> None:
        if self._selection_only or not self._profile or not self._library_current():
            return
        try:
            config = load_addon_config(mw.addonManager, _ADDON_PKG)
            saved = config[_LIBRARY_SELECTED_LIST_KEY]
            if saved.get(self._profile, "all") == self._library_scope:
                return
            save_addon_config(mw.addonManager, _ADDON_PKG, {
                **config, _LIBRARY_SELECTED_LIST_KEY: {**saved, self._profile: self._library_scope},
            })
        except Exception:
            tooltip(t("settings_save_failed"), parent=self)

    def _library_scope_changed(self, current, _previous=None) -> None:
        if current is not None:
            self._library_scope = current.data(Qt.ItemDataRole.UserRole)
            self._save_library_scope()
            self._refresh()

    def _create_library_list(self) -> None:
        if not self._library_current():
            return
        name, accepted = QInputDialog.getText(self, t("reader_library_new_list"), t("reader_library_list_name"))
        if accepted and self._library_current():
            try:
                _document_lists.create_document_list(self._addon_dir, self._profile, name)
                self._reload_library_lists()
            except Exception:
                tooltip(t("reader_library_list_error"), parent=self)

    def _library_list_menu(self, position) -> None:
        item = self._list_sidebar.itemAt(position)
        list_id = item.data(Qt.ItemDataRole.UserRole) if item else None
        if type(list_id) is not int or not self._library_current():
            return
        name = dict(self._library_lists).get(list_id, "")
        menu = QMenu(self)
        rename_action = menu.addAction(t("reader_library_rename_list"))
        delete_action = menu.addAction(t("reader_library_delete_list"))
        chosen = menu.exec(self._list_sidebar.viewport().mapToGlobal(position))
        try:
            if chosen is rename_action:
                renamed, accepted = QInputDialog.getText(self, t("reader_library_rename_list"),
                                                        t("reader_library_list_name"), text=name)
                if accepted and self._library_current():
                    _document_lists.rename_document_list(self._addon_dir, self._profile, list_id, renamed)
            elif chosen is delete_action and askUser(
                    t("reader_library_delete_confirmation", name=html.escape(name)), parent=self):
                if not self._library_current():
                    return
                _document_lists.delete_document_list(self._addon_dir, self._profile, list_id)
                self._entries = [replace(e, list_ids=tuple(i for i in e.list_ids if i != list_id))
                                 for e in self._entries]
                for draft in self._book_drafts.values():
                    draft["list_ids"] = [i for i in draft["list_ids"] if i != list_id]
            else:
                return
            self._reload_library_lists()
            self._refresh()
        except Exception:
            tooltip(t("reader_library_list_error"), parent=self)

    @staticmethod
    def _entry_details(entry):
        return {"reason": entry.saved_reason, "source": entry.saved_source, "list_ids": list(entry.list_ids)}

    def _selected_library_entries(self) -> list[_BookshelfEntry]:
        return [entry for item in self._list.selectedItems()
                if isinstance(entry := item.data(Qt.ItemDataRole.UserRole), _BookshelfEntry)]

    def _book_selection_changed(self) -> None:
        self._selection_revision += 1
        self._selection_restore_ids.clear()
        self._update_book_details()
        if not self._selection_only:
            self._plan_panel.update_actions()

    def _update_book_details(self, *_args) -> None:
        selected = self._selected_library_entries()
        entry = self._selected_entry() if len(selected) == 1 else None
        self._book_current_key = entry.library_key if entry else None
        enabled = bool(self._book_current_key and self._library_available and not self._list_update_pending)
        self._book_details.setEnabled(enabled)
        self._book_title.setText(entry.title if entry else
            tn("reader_library_selected_books", len(selected)) if selected else t("reader_library_select_book"))
        metadata = [entry.kind] if entry else []
        if entry:
            metadata.append(t("reader_bookshelf_priority_value", value=int(round(entry.priority)))
                            if entry.priority is not None else t("reader_bookshelf_priority_unset"))
            tags_text = ", ".join(entry.tags[:20])
            if len(entry.tags) > 20:
                tags_text += " " + t("reader_bookshelf_more_tags", count=len(entry.tags) - 20)
            if tags_text:
                metadata.append(t("reader_tags") + " " + tags_text)
            if entry.metadata_title:
                metadata.append(t("reader_bookshelf_pdf_metadata_title", title=entry.metadata_title))
        self._book_kind.setText("\n".join(filter(None, metadata)) if entry else
                                t("reader_library_multi_select_hint") if selected else "")
        self._book_kind.setTextFormat(Qt.TextFormat.PlainText)
        self._book_kind.setWordWrap(True)
        item = self._list.selectedItems()[0] if entry else None
        self._book_cover.setPixmap(item.icon().pixmap(QSize(70, 96)) if item and entry else QPixmap())
        self._book_details.set_details(self._book_drafts.get(self._book_current_key, self._entry_details(entry))
                                       if entry else {})
        self._update_book_save_state()
        self._open_button.setEnabled(entry is not None)
        self._open_tabs_button.setEnabled(bool(selected))
        if not self._selection_only or self._tab_picker:
            default_button = self._open_tabs_button if self._tab_picker or len(selected) > 1 else self._open_button
            default_button.setDefault(True)
        self._update_tag_action(selected)
        self._add_to_list_button.setEnabled(bool(selected) and all(e.library_key for e in selected)
                                           and self._library_current() and not self._list_update_pending)
        self._update_queue_actions()

    def _update_tag_action(self, selected) -> None:
        self._edit_tags_button.setEnabled(
            not self._selection_only and not self._tag_update_pending
            and bool(_bookshelf_note_ids(selected)) and self._library_current()
        )

    def _edit_selected_tags(self, *_args) -> None:
        from anki.collection import OpChanges
        from aqt.operations import CollectionOp, QueryOp
        try:
            from .bookshelf_tags import BookshelfTagDialog
            from ..backend.db import get_recent_reviewer_tags, touch_recent_reviewer_tags
        except ImportError:
            from bookshelf_tags import BookshelfTagDialog
            from db import get_recent_reviewer_tags, touch_recent_reviewer_tags

        selected = self._selected_library_entries()
        note_ids = _bookshelf_note_ids(selected)
        collection = mw.col

        def current() -> bool:
            return self._library_current() and mw.col is collection

        if self._selection_only or self._tag_update_pending or not note_ids or collection is None or not current():
            return
        profile, addon_dir = self._profile, self._addon_dir
        selection_revision = self._selection_revision
        self._tag_update_pending = True
        self._update_tag_action(selected)

        def finish() -> None:
            if current():
                self._tag_update_pending = False
                self._update_tag_action(self._selected_library_entries())

        def failed(_error) -> None:
            if current():
                finish()
                tooltip(t("backend_activity_failed"), parent=self)

        def load(col):
            if col is not collection or not current():
                raise RuntimeError("Bookshelf collection changed")
            notes = list(load_document_notes(col, note_ids))
            if len(notes) != len(note_ids):
                raise ValueError("A selected bookshelf note is unavailable")
            try:
                recent = get_recent_reviewer_tags(addon_dir, profile)
            except Exception:
                recent = []
            return col.tags.all(), recent, [note.tags for note in notes]

        def choose(options) -> None:
            if not current() or self._selection_revision != selection_revision:
                finish()
                return
            all_tags, recent_tags, note_tags = options
            picker = BookshelfTagDialog(
                parent=self, note_tags=note_tags, recent_tags=recent_tags, all_tags=all_tags,
            )
            try:
                additions, removals = picker.changes() if picker.exec() else ((), ())
            finally:
                picker.deleteLater()
            if not (additions or removals) or not current():
                finish()
                return

            def save(col):
                if col is not collection or not current():
                    raise RuntimeError("Bookshelf collection changed")
                changed = []
                tags_by_note = {}
                remove_keys = {tag.lower() for tag in removals}
                for note_id in note_ids:
                    note = col.get_note(note_id)
                    original = list(note.tags)
                    note.tags = [tag for tag in original if tag.lower() not in remove_keys]
                    for tag in additions:
                        if not note.has_tag(tag):
                            note.add_tag(tag)
                    if note.tags != original:
                        changed.append(note)
                    tags_by_note[note_id] = _note_tags(note.tags)
                changes = col.update_notes(changed) if changed else OpChanges()
                try:
                    touch_recent_reviewer_tags(addon_dir, profile, additions + removals)
                except Exception:
                    pass
                return SimpleNamespace(changes=changes, tags_by_note=tags_by_note)

            def saved(result) -> None:
                if not current():
                    return
                finish()
                self._entries = [
                    replace(entry, tags=result.tags_by_note[entry.note_id])
                    if entry.note_id in result.tags_by_note else entry
                    for entry in self._entries
                ]
                suggestions = _bookshelf_tag_suggestions(self._entries)
                self._tag_completer.model().setStringList(list(suggestions))
                self._browse_tags_button.setEnabled(bool(suggestions))
                self._browse_tags_button.setToolTip(t(
                    "reader_bookshelf_browse_tags_hint" if suggestions else "reader_bookshelf_no_tags"
                ))
                self._refresh_reading_queue()
                self._refresh_reading_plan()
                self._refresh(preserve_scroll=True)
                tooltip(t("reader_library_saved"), parent=self)

            try:
                CollectionOp(self, save).success(saved).failure(failed).run_in_background()
            except Exception as error:
                failed(error)

        try:
            QueryOp(parent=self, op=load, success=choose).failure(failed).run_in_background()
        except Exception as error:
            failed(error)

    def _book_details_changed(self) -> None:
        entry = self._selected_entry()
        if entry is None or not self._book_current_key:
            return
        draft = self._book_details.raw_details()
        if draft == self._entry_details(entry):
            self._book_drafts.pop(self._book_current_key, None)
        else:
            self._book_drafts[self._book_current_key] = draft
        if self._book_details._available_lists != self._library_lists:
            self._reload_library_lists()
        self._update_book_save_state()

    def _update_book_save_state(self) -> None:
        changed = self._book_current_key in self._book_drafts
        valid = True
        try:
            self._book_details.details()
        except ValueError:
            valid = False
        self._save_book_button.setEnabled(changed and valid and self._library_current() and not self._list_update_pending)
        self._book_status.setText(t("reader_library_grouping") if self._list_update_pending else
                                  t("reader_library_invalid_details") if not valid else
                                  t("reader_library_unsaved") if changed else
                                  t("reader_library_saved") if self._book_current_key else "")

    def _save_book_details(self, *_args) -> None:
        key = self._book_current_key
        if not key or not self._library_current() or key not in self._book_drafts or self._list_update_pending:
            return
        try:
            details = _document_lists.normalize_document_details(self._book_drafts[key])
            _document_lists.save_document_details(self._addon_dir, self._profile, *key, details)
        except Exception:
            tooltip(t("reader_library_save_error"), parent=self)
            return
        del self._book_drafts[key]
        names = dict(self._library_lists)
        self._entries = [replace(e, saved_reason=details["reason"], saved_source=details["source"],
            list_ids=tuple(details["list_ids"]), list_names=tuple(names[i] for i in details["list_ids"]))
            if e.library_key == key else e for e in self._entries]
        self._refresh_library_sidebar()
        self._refresh()

    def _add_selected_to_list(self, *_args) -> None:
        entries = self._selected_library_entries()
        if not entries or not self._library_current() or self._list_update_pending:
            return
        if not self._library_lists:
            self._create_library_list()
        if not self._library_lists or not self._library_current():
            return
        name, accepted = QInputDialog.getItem(self, t("reader_library_add_selected_to_list"),
            t("reader_library_lists"), [name for _key, name in self._library_lists], 0, False)
        if not accepted or not self._library_current():
            return
        try:
            list_id = next(key for key, label in self._library_lists if label == name)
            documents = tuple(_document_lists.document_key(e.kind, e.source_filename) for e in entries)
            for entry in entries:
                details = self._book_drafts.get(entry.library_key, self._entry_details(entry))
                _document_lists.normalize_document_details({"list_ids": sorted(set(details["list_ids"]) | {list_id})})
        except (ValueError, StopIteration):
            tooltip(t("reader_library_group_error"), parent=self)
            return
        self._list_update_pending = True
        self._update_book_details()
        addon_dir, profile, cancel = self._addon_dir, self._profile, self._pdf_metadata_cancelled

        def work():
            return _document_lists.add_documents_to_list(addon_dir, profile, documents, list_id, cancel_event=cancel)

        def complete(future):
            self._list_update_pending = False
            if not self._library_current():
                return
            try:
                keys = set(future.result())
            except Exception:
                self._update_book_details()
                tooltip(t("reader_library_group_error"), parent=self)
                return
            for key, draft in self._book_drafts.items():
                if key in keys:
                    draft["list_ids"] = sorted(set(draft["list_ids"]) | {list_id})
            names = dict(self._library_lists)
            self._entries = [replace(e, list_ids=tuple(sorted(set(e.list_ids) | {list_id})),
                list_names=tuple(names[i] for i in sorted(set(e.list_ids) | {list_id}) if i in names))
                if e.library_key in keys else e for e in self._entries]
            self._refresh_library_sidebar()
            self._refresh()

        try:
            mw.taskman.run_in_background(work, complete, uses_collection=False)
        except Exception:
            self._list_update_pending = False
            self._update_book_details()
            tooltip(t("reader_library_group_error"), parent=self)

    def done(self, result) -> None:
        drafts = getattr(self, "_book_drafts", {})
        if drafts and self._library_current():
            from aqt.qt import QMessageBox
            choice = QMessageBox.question(self, t("reader_bookshelf_title"), t("reader_library_unsaved_prompt"),
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel)
            if not self._library_current():
                super().done(result)
                return
            if choice == QMessageBox.StandardButton.Cancel:
                self._reference_mode = "main"
                return
            if choice == QMessageBox.StandardButton.Save:
                if self._list_update_pending:
                    tooltip(t("reader_library_grouping"), parent=self)
                    return
                try:
                    for key, details in list(drafts.items()):
                        _document_lists.save_document_details(self._addon_dir, self._profile, *key, details)
                        del drafts[key]
                except Exception:
                    self._reference_mode = "main"
                    tooltip(t("reader_library_save_error"), parent=self)
                    return
        super().done(result)

    def _import_books(self, callback) -> None:
        if not self._library_current():
            return
        callback()
        if not self._library_current():
            return
        from aqt.operations import QueryOp
        profile, addon_dir = self._profile, self._addon_dir
        def loaded(entries):
            if self._library_current():
                self._entries = entries
                self._reload_library_lists()
                self._refresh()
                self._metadata_scan_pending = True
                self._start_pdf_metadata_scan()
        QueryOp(parent=self, op=lambda col: _load_bookshelf_entries(addon_dir, collection=col, profile=profile),
                success=loaded).failure(lambda _error: tooltip(t("reader_library_reload_error"), parent=self)
                    if self._library_current() else None).run_in_background()

    def eventFilter(self, watched, event):
        if (
            watched in (self._search, self._tag_search)
            and event.type() == QEvent.Type.KeyPress
        ):
            if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up) and self._list.count():
                self._list.setFocus()
                return True
        return super().eventFilter(watched, event)

    def _update_duplicate_filter_state(self) -> None:
        has_duplicates = bool(self._duplicate_matches)
        self._duplicates_only_cb.setEnabled(has_duplicates)
        self._duplicates_only_cb.setToolTip(
            t("reader_bookshelf_duplicates_hint")
            if has_duplicates
            else t(
                "reader_bookshelf_duplicates_scanning_hint"
                if self._metadata_scan_pending
                else "reader_bookshelf_no_duplicates_hint"
            )
        )
        if not has_duplicates and self._duplicates_only_cb.isChecked():
            self._duplicates_only_cb.setChecked(False)

    def _duplicates_filter_changed(self, *_args) -> None:
        self._refresh()
        if self._duplicates_only_cb.isChecked():
            self._start_duplicate_attachment_scan()

    def _start_duplicate_attachment_scan(self) -> None:
        if (
            not self._duplicates_only_cb.isChecked()
            or self._attachment_scan_in_progress
        ):
            return
        pending_entries = [
            entry
            for entry in self._entries
            if entry.card_id in self._duplicate_matches
            and entry.card_id not in self._attachment_checked_card_ids
        ]
        if not pending_entries:
            return
        captured_profile = self._profile
        self._attachment_scan_in_progress = True
        self._attachment_scan_generation += 1
        generation = self._attachment_scan_generation
        checked_card_ids = {entry.card_id for entry in pending_entries}
        tooltip(t("reader_bookshelf_checking_duplicate_attachments"), parent=self)

        def inspect(col) -> dict[int, int]:
            return _bookshelf_attachment_counts(
                self._addon_dir,
                captured_profile,
                pending_entries,
                col=col,
            )

        def checked(counts: dict[int, int]) -> None:
            if generation != self._attachment_scan_generation:
                return
            self._attachment_scan_in_progress = False
            if self._pdf_metadata_cancelled.is_set():
                return
            try:
                if str(_active_profile() or "") != captured_profile:
                    return
                self._attachment_checked_card_ids.update(checked_card_ids)
                self._attachment_counts.update(
                    {
                        int(card_id): max(0, int(count or 0))
                        for card_id, count in dict(counts or {}).items()
                    }
                )
                if self._duplicates_only_cb.isChecked():
                    self._refresh()
                    self._start_duplicate_attachment_scan()
            except (AttributeError, RuntimeError, TypeError, ValueError):
                return

        def failed(_error: Exception) -> None:
            if generation != self._attachment_scan_generation:
                return
            self._attachment_scan_in_progress = False
            if self._pdf_metadata_cancelled.is_set():
                return
            try:
                tooltip(
                    t("reader_bookshelf_duplicate_attachment_check_failed"),
                    parent=self,
                )
            except RuntimeError:
                return

        from aqt.operations import QueryOp

        try:
            QueryOp(
                parent=self,
                op=inspect,
                success=checked,
            ).failure(failed).run_in_background()
        except Exception:
            failed(RuntimeError("duplicate attachment check could not start"))

    def _start_pdf_metadata_scan(self) -> None:
        if not self._metadata_scan_pending:
            return
        taskman = getattr(mw, "taskman", None)
        if taskman is None or not hasattr(taskman, "run_in_background"):
            self._metadata_scan_pending = False
            self._update_duplicate_filter_state()
            return

        snapshot = list(self._entries)
        captured_profile = self._profile
        self._analysis_generation += 1
        generation = self._analysis_generation
        cancelled = self._pdf_metadata_cancelled

        def scan():
            titles = _load_pdf_metadata_titles(
                snapshot, profile=captured_profile, cancelled=cancelled,
            )
            entries = _with_pdf_metadata_titles(snapshot, titles) if titles else snapshot
            matches = {} if cancelled.is_set() else _bookshelf_duplicate_matches(entries)
            return entries, matches

        def finished(future) -> None:
            if generation != self._analysis_generation:
                return
            self._metadata_scan_pending = False
            if self._pdf_metadata_cancelled.is_set():
                return
            try:
                if str(_active_profile() or "") != captured_profile:
                    return
                entries, matches = future.result()
                titles = {e.card_id: e.metadata_title for e in entries}
                self._entries = [replace(e, metadata_title=titles.get(e.card_id, e.metadata_title))
                                 for e in self._entries]
                live_card_ids = {entry.card_id for entry in self._entries}
                self._duplicate_matches = (
                    matches.without_cards(set(titles) - live_card_ids)
                    if isinstance(matches, _DuplicateMatches) else matches
                )
                self._update_duplicate_filter_state()
                self._refresh()
                if self._duplicates_only_cb.isChecked():
                    self._start_duplicate_attachment_scan()
            except (AttributeError, RuntimeError):
                return
            except Exception:
                self._update_duplicate_filter_state()

        taskman.run_in_background(
            scan,
            finished,
            uses_collection=False,
        )

    def _missing_files_filter_changed(self, *_args) -> None:
        if not self._missing_files_only_cb.isChecked() and self._missing_files_pending:
            self._missing_files_cancelled.set()
            self._missing_files_pending = False
        if (self._missing_files_only_cb.isChecked()
                and self._missing_pdf_card_ids is None and not self._missing_files_pending):
            self._start_missing_files_scan()
            return
        self._check_files_button.setEnabled(
            self._missing_files_only_cb.isChecked() and not self._missing_files_pending
        )
        self._refresh()

    def _start_missing_files_scan(self, *_args) -> None:
        if (self._missing_files_pending or self._pdf_metadata_cancelled.is_set()
                or str(_active_profile() or "") != self._profile):
            return
        self._missing_files_cancelled.set()
        self._missing_files_cancelled = threading.Event()
        cancelled = self._missing_files_cancelled
        self._missing_files_generation += 1
        generation = self._missing_files_generation
        captured_profile = self._profile
        captured_collection = mw.col
        snapshot = list(self._entries)
        self._missing_files_pending = True
        self._missing_pdf_card_ids = None
        self._check_files_button.setEnabled(False)
        self._refresh()

        def scan():
            if not captured_profile:
                raise RuntimeError("No profile captured for file check")
            return _load_missing_pdf_card_ids(snapshot, profile=captured_profile, cancelled=cancelled)

        def finished(future) -> None:
            if (cancelled.is_set() or self._pdf_metadata_cancelled.is_set()
                    or generation != self._missing_files_generation
                    or str(_active_profile() or "") != captured_profile
                    or mw.col is not captured_collection):
                return
            self._missing_files_pending = False
            try:
                self._missing_pdf_card_ids = future.result()
            except Exception:
                self._missing_files_only_cb.setChecked(False)
                tooltip(t("reader_bookshelf_file_check_failed"), parent=self)
            self._missing_files_filter_changed()

        try:
            mw.taskman.run_in_background(scan, finished, uses_collection=False)
        except Exception:
            self._missing_files_pending = False
            self._missing_files_only_cb.setChecked(False)
            self._missing_files_filter_changed()
            tooltip(t("reader_bookshelf_file_check_failed"), parent=self)

    def _save_sort_preferences(self) -> None:
        if not self._profile or not self._library_current():
            return
        try:
            config = load_addon_config(mw.addonManager, _ADDON_PKG)
            choice = {"mode": self._sort_combo.currentData(), "reverse": self._reverse_sort_cb.isChecked(),
                      "random_seed": self._random_seed}
            if config["bookshelf_sort_by_profile"].get(self._profile) == choice:
                return
            config["bookshelf_sort_by_profile"][self._profile] = choice
            save_addon_config(mw.addonManager, _ADDON_PKG, config)
        except Exception:
            tooltip(t("settings_save_failed"), parent=self)

    def _sort_changed(self, *_args, remember: bool = True) -> None:
        self._statistics_cancelled.set()
        self._statistics_cancelled = threading.Event()
        self._sort_generation += 1
        mode = self._sort_combo.currentData()
        self._statistics_pending = mode in _STATISTIC_SORTS and mode not in self._statistics_cache
        self._shuffle_button.setEnabled(mode == "random")
        self._reverse_sort_cb.setEnabled(mode != "random")
        if mode == "random":
            if remember:
                self._random_seed = random.getrandbits(63)
            self._random_order = _shuffled_bookshelf_order(self._entries, rng=random.Random(self._random_seed))
        if remember:
            self._save_sort_preferences()
        self._sort_reset_selection = remember
        self._refresh()
        if self._statistics_pending:
            self._start_statistics_scan()

    def _sort_direction_changed(self, *_args) -> None:
        self._save_sort_preferences()
        self._sort_reset_selection = True
        self._refresh()

    def _shuffle_again(self, *_args) -> None:
        self._random_seed = random.getrandbits(63)
        self._random_order = _shuffled_bookshelf_order(self._entries, rng=random.Random(self._random_seed))
        self._save_sort_preferences()
        self._sort_reset_selection = True
        self._refresh()

    def _start_statistics_scan(self) -> None:
        from aqt.operations import QueryOp

        mode = self._sort_combo.currentData()
        generation = self._sort_generation
        captured_profile = self._profile
        captured_collection = mw.col
        addon_dir = self._addon_dir
        documents = [(entry.card_id, entry.kind) for entry in self._entries]
        cancelled = self._statistics_cancelled

        def current():
            return (
                not cancelled.is_set()
                and not self._pdf_metadata_cancelled.is_set()
                and generation == self._sort_generation
                and str(_active_profile() or "") == captured_profile
                and mw.col is captured_collection
            )

        def inspect(col):
            return load_document_statistics(
                addon_dir, captured_profile, documents, col=col, metric=mode, cancelled=cancelled,
            )

        def checked(counts):
            if not current():
                return
            self._statistics_pending = False
            self._statistics_cache[mode] = dict(counts)
            self._sort_reset_selection = True
            self._refresh()

        def failed(_error):
            if not current():
                return
            self._statistics_pending = False
            self._refresh()
            tooltip(t("reader_bookshelf_statistics_failed"), parent=self)

        try:
            QueryOp(parent=self, op=inspect, success=checked).failure(failed).run_in_background()
        except Exception as error:
            failed(error)

    def _current_kind(self) -> str:
        kind = self._kind_combo.currentData()
        return str(kind or _KIND_ALL).strip().upper()

    def _current_tag_mode(self) -> str:
        mode = self._tag_mode_combo.currentData()
        return (
            _TAG_MODE_AND
            if str(mode or "").strip().upper() == _TAG_MODE_AND
            else _TAG_MODE_OR
        )

    def _show_tag_suggestions(self) -> None:
        self._tag_search.setFocus()
        query = self._tag_search.text()
        cursor = self._tag_search.cursorPosition()
        start, _end = _bookshelf_tag_token_bounds(query, cursor)
        self._tag_completer.setCompletionPrefix(query[start:cursor])
        completion_model = self._tag_completer.completionModel()
        if completion_model.rowCount() <= 0:
            return
        popup = self._tag_completer.popup()
        popup.setCurrentIndex(completion_model.index(0, 0))
        self._tag_completer.complete()

    def _refresh(self, *_args, preserve_scroll: bool = False, open_selection: bool = False,
                 open_tabs: bool = False) -> None:
        scroll_position = self._list.verticalScrollBar().value() if preserve_scroll else None
        current = self._list.currentItem()
        selected_card_ids = {entry.card_id for entry in self._selected_library_entries()}
        selected_card_ids.update(self._selection_restore_ids)
        selection_revision = self._selection_revision
        current_entry = current.data(Qt.ItemDataRole.UserRole) if current else None
        preferred_card_id = (
            current_entry.card_id if isinstance(current_entry, _BookshelfEntry)
            else self._last_opened_card_id
        )
        if self._sort_reset_selection:
            preferred_card_id = None
            selected_card_ids.clear()
        self._sort_reset_selection = False
        self._selection_restore_ids = selected_card_ids.copy()
        kind = self._current_kind()
        visible_entries = _filter_bookshelf_entries(
            self._entries,
            self._search.text(),
            kind,
            tag_query=self._tag_search.text(),
            tag_mode=self._current_tag_mode(),
            duplicates_only=self._duplicates_only_cb.isChecked(),
            duplicate_card_ids=self._duplicate_matches,
            missing_files_only=self._missing_files_only_cb.isChecked(),
            missing_pdf_card_ids=self._missing_pdf_card_ids,
            library_scope=getattr(self, "_library_scope", "all"),
        )
        sort_mode = self._sort_combo.currentData()
        counts = self._statistics_cache.get(sort_mode)
        visible_entries = _sort_bookshelf_entries(
            visible_entries, sort_mode if not self._statistics_pending else "title",
            reverse=self._reverse_sort_cb.isChecked(), counts=counts,
            random_order=self._random_order,
            priority_lower_is_more_important=self._priority_lower_is_more_important,
        )
        self._thumbnail_generation += 1
        generation = self._thumbnail_generation
        self._thumbnail_queue.clear()
        self._thumbnail_visible.clear()
        self._thumbnail_attempted.clear()
        blocker = QSignalBlocker(self._list)
        self._list.clear()
        blocker.unblock()
        reason_view = hasattr(self, "_view_combo") and self._view_combo.currentData() == "reasons"
        line_height = self._list.fontMetrics().height()
        caption_rows = len(set(self._caption_fields) - ({"lists", "reason"} if reason_view else set()))
        caption_rows += int("read_progress" in self._caption_fields)
        tile_height = max(_TILE_HEIGHT, 180 + line_height * (3 + caption_rows))
        reason_height = max(_REASON_ROW_HEIGHT, 28 + line_height * (5 + caption_rows))
        if hasattr(self, "_view_combo"):
            self._list.setViewMode(QListView.ViewMode.ListMode if reason_view else QListView.ViewMode.IconMode)
            self._list.setWrapping(not reason_view)
            self._list.setIconSize(QSize(48, 66) if reason_view else QSize(_PREVIEW_WIDTH, _PREVIEW_HEIGHT))
            self._list.setGridSize(QSize() if reason_view else QSize(_TILE_WIDTH, tile_height))

        placeholder = self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon)
        selected_item = None
        def populate(offset=0):
            nonlocal selected_item
            if (generation != self._thumbnail_generation or self._pdf_metadata_cancelled.is_set()
                    or str(_active_profile() or "") != self._profile):
                return
            blocker = QSignalBlocker(self._list)
            # Show the first screen quickly, then amortize Qt's layout/repaint
            # overhead without building the entire library in one UI callback.
            batch_size = 40 if offset == 0 else 200
            for entry in visible_entries[offset:offset + batch_size]:
                metric_text = ""
                if counts is not None:
                    metric_text = t({
                        "due": "reader_bookshelf_metric_due",
                        "reviews": "reader_bookshelf_metric_reviews",
                        "annotations": "reader_bookshelf_metric_annotations",
                    }[sort_mode], count=counts.get(entry.card_id, 0))
                elif sort_mode == "priority":
                    metric_text = (
                        t("reader_bookshelf_priority_value", value=int(round(entry.priority)))
                        if entry.priority is not None else t("reader_bookshelf_default_priority")
                    )
                caption = [entry.title]
                if reason_view and entry.list_names:
                    caption.append(" · ".join(entry.list_names))
                if reason_view and entry.saved_reason:
                    preview = " ".join(entry.saved_reason.split())
                    caption.append(preview[:120] + ("…" if len(preview) > 120 else ""))
                if metric_text:
                    caption.append(metric_text)
                summary_text = _bookshelf_summary_text(self._book_summaries.get(entry.card_id),
                    self._caption_fields, entry, reason_view=reason_view)
                if summary_text:
                    caption.append(summary_text)
                item = QListWidgetItem("\n".join(caption))
                item.setData(Qt.ItemDataRole.UserRole, entry)
                item.setData(_BOOK_METRIC_ROLE, metric_text)
                item.setData(_BOOK_SUMMARY_ROLE, summary_text)
                item.setTextAlignment(
                    (Qt.AlignmentFlag.AlignLeft if reason_view else Qt.AlignmentFlag.AlignHCenter) | Qt.AlignmentFlag.AlignTop
                )
                item.setForeground(QColor(self._caption_color))
                title_font = item.font()
                title_font.setBold(True)
                item.setFont(title_font)
                # QListView's icon mode can ignore gridSize() for the item's own
                # paint rectangle, which clips the text directly beneath tall
                # covers. An explicit size hint reserves a real caption area.
                item.setSizeHint(QSize(0, reason_height) if reason_view else QSize(_TILE_WIDTH, tile_height))
                item_tooltip = t(
                    "reader_bookshelf_basic_tooltip",
                    title=entry.title,
                    kind=entry.kind,
                )
                if metric_text:
                    item_tooltip += "\n" + metric_text
                item_tooltip += "\n" + summary_text
                if entry.card_id in (self._missing_pdf_card_ids or ()):
                    item_tooltip += "\n" + t("reader_bookshelf_missing_pdf_status")
                show_attachment_badge = _bookshelf_entry_has_attachment_badge(
                    entry,
                    duplicates_only=self._duplicates_only_cb.isChecked(),
                    attachment_counts=self._attachment_counts,
                )
                if show_attachment_badge:
                    item_tooltip += "\n" + tn(
                        "reader_bookshelf_attached_badge_tooltip",
                        self._attachment_counts.get(entry.card_id, 0),
                    )
                item.setData(
                    _ATTACHMENT_BADGE_ROLE,
                    self._attachment_counts.get(entry.card_id, 0)
                    if show_attachment_badge
                    else 0,
                )
                item.setToolTip("<qt>" + html.escape(item_tooltip).replace("\n", "<br>") + "</qt>")
                # Restore the first screen's warm covers before the first paint.
                source = self._thumbnail_source(entry) if offset == 0 and self._thumbnail_cache.bytes_used else None
                cached = self._thumbnail_cache.get(source[2]) if source else None
                item.setIcon(cached if cached is not None else placeholder)
                if cached is not None:
                    self._thumbnail_visible[entry.card_id] = item
                self._list.addItem(item)
                if entry.card_id in selected_card_ids and selection_revision == self._selection_revision:
                    item.setSelected(True)
                if entry.card_id == preferred_card_id:
                    selected_item = item
            blocker.unblock()
            if offset == 0:
                QTimer.singleShot(0, self._prioritize_thumbnails)
            if offset + batch_size < len(visible_entries):
                QTimer.singleShot(0, lambda: populate(offset + batch_size))
                return
            # Do not replace a selection made while later batches were loading.
            open_after_filter = (open_selection or open_tabs) and selection_revision == self._selection_revision
            if self._list.currentItem() is not None:
                selected_item = self._list.currentItem()
            if selected_item is None and self._list.count():
                selected_item = self._list.item(0)
            if selected_item is not None:
                self._list.setCurrentItem(selected_item, QItemSelectionModel.SelectionFlag.NoUpdate)
                if not self._list.selectedItems() and selection_revision == self._selection_revision:
                    selected_item.setSelected(True)
                if not preserve_scroll:
                    self._list.scrollToItem(selected_item)
            self._update_option_availability()
            self._update_book_details()
            self._selection_restore_ids.clear()
            if scroll_position is not None:
                # Lay out all batches before restoring the viewport; the selected
                # book may now be elsewhere in the priority order.
                self._list.doItemsLayout()
                self._list.verticalScrollBar().setValue(scroll_position)

            QTimer.singleShot(0, self._prioritize_thumbnails)
            if open_after_filter and not self._filter_timer.isActive():
                if open_tabs:
                    self._accept_tabs()
                else:
                    self._accept_current()

        count_text = _bookshelf_count_text(self._entries, visible_entries, kind)
        if self._statistics_pending:
            count_text += " · " + t("reader_bookshelf_statistics_loading")
        if self._missing_files_pending:
            count_text += " · " + t("reader_bookshelf_checking_files")
        self._count_label.setText(count_text)

        populate()

    def _duplicates_for_entry(
        self,
        entry: _BookshelfEntry,
    ) -> tuple[_BookshelfEntry, ...]:
        return self._duplicate_matches.get(entry.card_id, ())

    def _show_context_menu(self, position) -> None:
        item = self._list.itemAt(position)
        entry = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        if not isinstance(entry, _BookshelfEntry):
            return
        if item.isSelected():
            self._list.setCurrentItem(item, QItemSelectionModel.SelectionFlag.NoUpdate)
        else:
            self._list.setCurrentItem(item, QItemSelectionModel.SelectionFlag.ClearAndSelect)

        menu = QMenu(self)
        selected = self._selected_library_entries()
        selection_only = getattr(self, "_selection_only", False)

        def add_priority_action():
            action = menu.addAction(t("imports_priority_title") + "…")
            action.setEnabled(str(_active_profile() or "") == self._profile)
            qconnect(action.triggered, lambda _checked=False: self._set_entry_priorities(selected))

        def add_tag_action():
            action = menu.addAction(t("reader_library_quick_edit_tags"))
            action.setEnabled(self._edit_tags_button.isEnabled())
            qconnect(action.triggered, self._edit_selected_tags)

        def add_delete_sources_action(targets):
            if not all(target.kind == _KIND_PDF and target.note_id > 0 for target in targets):
                return
            action = menu.addAction(t("reader_bookshelf_delete_pdf_sources"))
            action.setEnabled(self._library_current() and not self._delete_check_in_progress)
            qconnect(action.triggered, lambda _checked=False: self._confirm_delete_entries(
                targets, delete_pdf_sources=True,
            ))

        if len(selected) > 1:
            action = menu.addAction(t("reader_library_add_selected_to_list"))
            action.setEnabled(self._add_to_list_button.isEnabled())
            qconnect(action.triggered, self._add_selected_to_list)
            add_priority_action()
            if not selection_only:
                add_tag_action()
                action = menu.addAction(t("reader_delete_selected"))
                action.setEnabled(self._library_current() and not self._delete_check_in_progress
                                  and bool(_bookshelf_note_ids(selected)))
                qconnect(action.triggered, lambda _checked=False: self._confirm_delete_entries(selected))
                add_delete_sources_action(selected)
            menu.exec(self._list.viewport().mapToGlobal(position))
            return
        reveal_key = (
            "reader_pdf_sync_reveal_finder" if sys.platform == "darwin" else
            "reader_pdf_sync_reveal_explorer" if sys.platform.startswith("win") else
            "reader_pdf_sync_reveal_folder"
        )
        reveal_action = menu.addAction(t(reveal_key))
        reveal_action.setEnabled(
            str(_active_profile() or "") == self._profile
            and bool(_bookshelf_source_path(entry, profile=self._profile))
        )
        qconnect(
            reveal_action.triggered,
            lambda _checked=False, target=entry: self._reveal_entry(target),
        )
        if entry.kind == _KIND_PDF:
            rename_action = menu.addAction(t("reader_bookshelf_edit_pdf_name"))
            rename_action.setEnabled(
                str(_active_profile() or "") == self._profile and entry.note_id > 0
            )
            qconnect(
                rename_action.triggered,
                lambda _checked=False, target=entry: self._edit_pdf_name(target),
            )
        add_priority_action()
        menu.addSeparator()
        if selection_only:
            menu.exec(self._list.viewport().mapToGlobal(position))
            return
        add_tag_action()
        if entry.kind == _KIND_PDF:
            window_action = menu.addAction(t('workspace_open_new_window'))
            qconnect(window_action.triggered, lambda checked=False: self._accept_reference(beside=False, new_window=True))
            for key, beside in (("reader_reference_preview", False), ("reader_reference_pin", True)):
                action = menu.addAction(t(key))
                qconnect(action.triggered, lambda checked=False, pin=beside: self._accept_reference(beside=pin))
        delete_action = menu.addAction(t("reader_bookshelf_delete_document"))
        qconnect(
            delete_action.triggered,
            lambda _checked=False, target=entry: self._confirm_delete_entries(
                [target]
            ),
        )
        add_delete_sources_action([entry])

        duplicates = tuple(
            candidate
            for candidate in self._duplicates_for_entry(entry)
            if candidate.note_id != entry.note_id
        )
        if duplicates:
            delete_others_action = menu.addAction(
                t("reader_bookshelf_delete_other_duplicates")
            )
            qconnect(
                delete_others_action.triggered,
                lambda _checked=False, targets=duplicates: self._confirm_delete_entries(
                    list(targets),
                    keep_one=True,
                ),
            )

        menu.exec(self._list.viewport().mapToGlobal(position))

    def _set_entry_priorities(self, entries) -> None:
        from aqt.operations import QueryOp
        try:
            from .priority_dialog import PriorityDialog
        except ImportError:
            from priority_dialog import PriorityDialog

        addon_dir, profile, collection = self._addon_dir, self._profile, mw.col
        cancelled = self._pdf_metadata_cancelled

        def current():
            return not cancelled.is_set() and str(_active_profile() or "") == profile and mw.col is collection

        if not entries or not current():
            return
        card_ids = tuple(dict.fromkeys(entry.card_id for entry in entries))
        values = {entry.priority if entry.priority is not None else 50.0 for entry in entries}
        dialog = PriorityDialog(
            current_priority=values.pop() if len(values) == 1 else 50.0,
            card_label=entries[0].title if len(entries) == 1 else tn("reader_library_selected_books", len(card_ids)),
            lower_is_more_important=self._priority_lower_is_more_important,
            parent=self,
        )
        if not dialog.exec() or not current():
            return
        priority = dialog.priority

        def save(col):
            if col is not collection or not current():
                return False
            for start in range(0, len(card_ids), 900):
                chunk = card_ids[start:start + 900]
                marks = ",".join("?" for _ in chunk)
                if set(col.db.list(f"SELECT id FROM cards WHERE id IN ({marks})", *chunk)) != set(chunk):
                    raise ValueError("Selected document cards no longer exist")
            if not current():
                return False
            set_priorities(addon_dir, profile, ((card_id, priority) for card_id in card_ids))
            return True

        def saved(updated):
            if not updated or not current():
                return
            selected = set(card_ids)
            self._entries = [replace(entry, priority=priority) if entry.card_id in selected else entry
                             for entry in self._entries]
            self._refresh(preserve_scroll=True)
            tooltip(t("root_reviewer_priority_set", priority=f"{priority:g}"), parent=self)

        def failed(_error):
            if current():
                tooltip(t("reader_bookshelf_priority_failed"), parent=self)

        try:
            QueryOp(parent=self, op=save, success=saved).failure(failed).run_in_background()
        except Exception as error:
            failed(error)

    def _edit_pdf_name(self, entry: _BookshelfEntry) -> None:
        captured_profile = self._profile
        captured_collection = mw.col
        cancelled = self._pdf_metadata_cancelled

        def current() -> bool:
            return (
                not cancelled.is_set()
                and str(_active_profile() or "") == captured_profile
                and mw.col is captured_collection
            )

        if entry.kind != _KIND_PDF or entry.note_id <= 0 or not current():
            return
        prompt = QInputDialog(self)
        prompt.setWindowTitle(t("reader_bookshelf_edit_pdf_name"))
        prompt.setLabelText(t("reader_bookshelf_pdf_name_prompt"))
        prompt.setTextValue(entry.title)
        prompt.setMinimumWidth(640)
        prompt.resize(760, prompt.sizeHint().height())
        accepted = prompt.exec()
        name = prompt.textValue()
        prompt.deleteLater()
        if not accepted or not current():
            return
        name = name.strip()
        if not name or len(name) > 2_000 or any(ord(char) < 32 or ord(char) == 127 for char in name):
            tooltip(t("reader_bookshelf_pdf_name_invalid"), parent=self)
            return
        if name == entry.title:
            return

        def save(col):
            if col is not captured_collection or not current():
                raise RuntimeError("PDF name edit is no longer current")
            card = col.get_card(entry.card_id)
            if int(card.nid) != entry.note_id:
                raise ValueError("PDF note identity changed")
            note = col.get_note(entry.note_id)
            if note.note_type()["name"] != PDF_NOTE_TYPE:
                raise ValueError("PDF note type changed")
            note["Title"] = html.escape(name)
            return col.update_note(note)

        def saved(_changes) -> None:
            if not current():
                return
            self._entries = [
                replace(candidate, title=name) if candidate.note_id == entry.note_id else candidate
                for candidate in self._entries
            ]
            self._refresh_reading_queue()
            self._refresh_reading_plan()
            # Supersede metadata snapshots that still contain the old name.
            self._duplicate_matches = {}
            self._metadata_scan_pending = True
            self._start_pdf_metadata_scan()
            self._refresh()

        def failed(_error) -> None:
            if current():
                tooltip(t("reader_bookshelf_pdf_name_failed"), parent=self)

        from aqt.operations import CollectionOp

        try:
            CollectionOp(self, save).success(saved).failure(failed).run_in_background()
        except Exception as error:
            failed(error)

    def _reveal_entry(self, entry: _BookshelfEntry) -> None:
        source_path = ""
        if str(_active_profile() or "") == self._profile:
            source_path = _bookshelf_source_path(entry, profile=self._profile)
        if not source_path or not reveal_local_file(source_path):
            tooltip(t("admin_file_reveal_failed"), parent=self)

    def _confirm_delete_entries(
        self,
        entries: list[_BookshelfEntry],
        *,
        keep_one: bool = False,
        delete_pdf_sources: bool = False,
    ) -> None:
        if self._delete_check_in_progress:
            tooltip(t("reader_bookshelf_attachment_check_busy"), parent=self)
            return
        from aqt.operations import CollectionOp, QueryOp

        note_ids = _bookshelf_note_ids(entries)
        captured_collection = mw.col
        if not note_ids or captured_collection is None or not self._library_current():
            tooltip(t("reader_bookshelf_delete_unavailable"), parent=self)
            return
        addon_dir, captured_profile = self._addon_dir, self._profile
        cancelled = self._pdf_metadata_cancelled
        selected_notes = set(note_ids)
        targets = [entry for entry in self._entries if entry.note_id in selected_notes]
        if {entry.note_id for entry in targets} != selected_notes:
            tooltip(t("reader_bookshelf_delete_unavailable"), parent=self)
            return
        pdf_selection = {}
        if delete_pdf_sources:
            pdf_selection = {entry.note_id: entry.source_filename for entry in targets if entry.kind == _KIND_PDF}
            if len(pdf_selection) != len(note_ids):
                tooltip(t("reader_bookshelf_delete_pdf_sources_unavailable"), parent=self)
                return
        documents = tuple((entry.card_id, entry.kind.casefold()) for entry in targets)
        classifier = resolve_topic_card_classifier()
        approved_rows = {}
        approved_sources = ()
        review_cancelled = threading.Event()
        review = _BookshelfDeleteDialog(self, document_count=len(note_ids), permanent=delete_pdf_sources)
        self._delete_check_in_progress = True

        def current() -> bool:
            return (not cancelled.is_set() and not review_cancelled.is_set() and mw.col is captured_collection
                    and str(_active_profile() or "") == captured_profile)

        def attachments(col):
            rows = inspect_document_attachments(
                addon_dir, captured_profile, documents, col=col,
                topic_classifier=classifier, cancelled=review_cancelled,
            )
            return {
                card_id: sorted(attached,
                                key=lambda row: (row["media_position"] is None, row["media_position"] or 0))
                for card_id, attached in rows.items()
            }

        def inspect(col):
            if col is not captured_collection or not current():
                raise ValueError("Bookshelf collection changed")
            sources = plan_pdf_source_deletion(addon_dir, captured_profile, col, pdf_selection) if delete_pdf_sources else ()
            if delete_pdf_sources and not sources:
                return {}, ()
            return attachments(col), sources

        def remove(col):
            if col is not captured_collection or not current():
                raise ValueError("Bookshelf collection changed")
            if delete_pdf_sources and plan_pdf_source_deletion(addon_dir, captured_profile, col, pdf_selection) != approved_sources:
                raise ValueError("The selected PDF files changed after confirmation.")
            if attachments(col) != approved_rows or not current():
                raise ValueError("The attached cards changed after confirmation.")
            result = col.remove_notes(note_ids)
            if not delete_pdf_sources:
                return result
            removed = unlink_planned_pdf_sources(addon_dir, captured_profile, approved_sources)
            return SimpleNamespace(changes=getattr(result, "changes", result), removed=removed)

        def deleted(result) -> None:
            self._delete_check_in_progress = False
            if not current():
                return
            if not delete_pdf_sources:
                self._after_entries_deleted(note_ids)
                return
            message = t("reader_bookshelf_delete_pdf_sources_done", documents=len(note_ids), files=result.removed)
            if result.removed < len(approved_sources):
                message += "\n" + tn("reader_bookshelf_delete_pdf_sources_partial", len(approved_sources) - result.removed)
            self._after_entries_deleted(note_ids, message=message)

        def delete_failed(_error: Exception) -> None:
            self._delete_check_in_progress = False
            if current():
                tooltip(t("reader_bookshelf_delete_pdf_sources_failed") if delete_pdf_sources
                        else t("reader_bookshelf_delete_failed"), parent=self)

        def reject_review() -> None:
            review_cancelled.set()
            self._delete_check_in_progress = False

        def review_is_current() -> bool:
            if review_cancelled.is_set() or sip.isdeleted(review):
                return False
            if not current():
                review.reject()
                if not cancelled.is_set():
                    tooltip(t("reader_bookshelf_delete_profile_changed"), parent=self)
                return False
            return True

        def checked(inspection) -> None:
            nonlocal approved_rows, approved_sources
            if not review_is_current():
                return
            approved_rows, approved_sources = inspection
            if delete_pdf_sources and not approved_sources:
                review.show_failure(t("reader_bookshelf_delete_pdf_sources_unavailable"))
                return
            review.show_review(
                targets, approved_rows,
                deleted_notes=selected_notes,
                impact=_bookshelf_delete_confirmation(
                    document_count=len(note_ids),
                    keep_one=keep_one,
                    source_files=approved_sources,
                ),
                file_count=len(approved_sources),
            )

        def confirm_review() -> None:
            if not current():
                delete_failed(ValueError("Bookshelf collection changed"))
                return
            try:
                CollectionOp(self, remove).success(deleted).failure(delete_failed).run_in_background()
            except Exception as error:
                delete_failed(error)

        def failed(_error: Exception) -> None:
            if review_is_current():
                review.show_failure(t("reader_bookshelf_delete_pdf_sources_failed") if delete_pdf_sources
                                    else t("reader_bookshelf_attachment_check_failed"))

        qconnect(review.rejected, reject_review)
        qconnect(review.accepted, confirm_review)
        review.open()
        try:
            QueryOp(
                parent=self,
                op=inspect,
                success=checked,
            ).failure(failed).run_in_background()
        except Exception:
            failed(RuntimeError("attachment check could not start"))

    def _after_entries_deleted(self, note_ids: tuple[int, ...], *, message: str = "") -> None:
        deleted = set(note_ids)
        deleted_card_ids = {
            entry.card_id for entry in self._entries if entry.note_id in deleted
        }
        self._entries = _without_bookshelf_notes(self._entries, note_ids)
        self._refresh_reading_queue()
        self._refresh_reading_plan()
        self._attachment_checked_card_ids.difference_update(deleted_card_ids)
        for card_id in deleted_card_ids:
            self._attachment_counts.pop(card_id, None)
            self._book_summaries.pop(card_id, None)
        if isinstance(self._duplicate_matches, _DuplicateMatches):
            self._duplicate_matches = self._duplicate_matches.without_cards(deleted_card_ids)
        with QSignalBlocker(self._duplicates_only_cb):
            self._update_duplicate_filter_state()
        self._refresh_library_sidebar()
        self._statistics_cache.clear()
        if self._sort_combo.currentData() in _STATISTIC_SORTS:
            self._sort_changed(remember=False)
        else:
            self._refresh(preserve_scroll=True)
        tooltip(message or tn("reader_bookshelf_deleted_count", len(note_ids)), parent=self)

    def _release_thumbnails(self, *_args) -> None:
        """Keep selected entry data for the opener, without retaining its pixels."""
        self._thumbnail_timer.stop()
        self._thumbnail_queue.clear()
        for visible in (self._thumbnail_visible, self._queue_thumbnail_visible):
            for item in visible.values():
                item.setIcon(QIcon())
            visible.clear()
        self._book_cover.clear()

    def _thumbnail_source(self, entry: _BookshelfEntry) -> tuple[str, bool, tuple] | None:
        return _bookshelf_thumbnail_source(entry, media_dir=self._media_dir, profile=self._profile)

    def _start_book_summary_scan(self, entries) -> None:
        fields = set(self._caption_fields) & _SUMMARY_FIELDS
        if self._summary_pending or not entries or not fields:
            return
        from aqt.operations import QueryOp
        try:
            from .learning_stats import _document_pdf_pages
        except ImportError:
            from learning_stats import _document_pdf_pages

        self._summary_pending = True
        captured_profile, captured_collection = self._profile, mw.col
        addon_dir = self._addon_dir
        cancelled = self._summary_cancelled
        documents = [(entry.card_id, entry.kind) for entry in entries]

        def current():
            return (not cancelled.is_set() and not self._pdf_metadata_cancelled.is_set()
                    and str(_active_profile() or "") == captured_profile
                    and mw.col is captured_collection)

        def inspect(col):
            progress = document_progress_from_collection(
                col, addon_dir, captured_profile, card_ids=[cid for cid, _kind in documents],
                should_cancel=cancelled.is_set, pdf_page_counter=_document_pdf_pages,
            ) if fields & {"read_progress", "page_count"} else ()
            counts = load_document_statistics(
                addon_dir, captured_profile, documents, col=col, metric="cards", cancelled=cancelled,
            ) if "cards_created" in fields else {}
            by_id = {row["card_id"]: row for row in progress or ()}
            return {cid: {**by_id.get(cid, {}), "cards": counts.get(cid)} for cid, _kind in documents}

        def checked(summaries):
            if not current():
                return
            self._summary_pending = False
            self._book_summaries.update(summaries)
            self._prioritize_thumbnails()

        def failed(_error):
            checked({cid: {} for cid, _kind in documents})

        try:
            QueryOp(parent=self, op=inspect, success=checked).failure(failed).run_in_background()
        except Exception as error:
            failed(error)

    def _prioritize_thumbnails(self) -> None:
        if not self._library_current() or not self.isVisible():
            return
        viewport = self._list.viewport()
        # QListView's grid already includes spacing; adding it again drifts
        # away from the actual visible rows in a long library.
        reason_view = hasattr(self, "_view_combo") and self._view_combo.currentData() == "reasons"
        row_height = (self._list.item(0).sizeHint().height() + 2 * self._list.spacing() if reason_view and self._list.count()
                      else max(_TILE_HEIGHT, self._list.gridSize().height()))
        columns = 1 if reason_view else max(1, viewport.width() // _TILE_WIDTH)
        first_row = self._list.verticalScrollBar().value() // row_height
        rows = max(1, math.ceil(viewport.height() / row_height))
        window = thumbnail_window(self._list.count(), columns=columns, first_row=first_row, visible_rows=rows)
        shelf_items = {}
        missing_summaries = []
        for index in window:
            item = self._list.item(index)
            if item is None:
                continue
            entry = item.data(Qt.ItemDataRole.UserRole)
            shelf_items[entry.card_id] = item
            summary = _bookshelf_summary_text(self._book_summaries.get(entry.card_id),
                self._caption_fields, entry, reason_view=reason_view)
            previous = item.data(_BOOK_SUMMARY_ROLE)
            if summary != previous:
                item.setText(item.text().removesuffix(previous) + summary)
                item.setToolTip(item.toolTip().replace(
                    html.escape(previous).replace("\n", "<br>"), html.escape(summary).replace("\n", "<br>")))
                item.setData(_BOOK_SUMMARY_ROLE, summary)
            if entry.card_id not in self._book_summaries:
                missing_summaries.append(entry)

        queue_items = self._visible_queue_tiles()
        placeholder = self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon)
        for previous_items, current_items in ((self._thumbnail_visible, shelf_items),
                                               (self._queue_thumbnail_visible, queue_items)):
            for card_id in previous_items.keys() - current_items.keys():
                previous_items[card_id].setIcon(placeholder)
        self._thumbnail_visible = shelf_items
        self._queue_thumbnail_visible = queue_items
        self._thumbnail_queue.clear()
        for item in (queue_items | shelf_items).values():
            entry = item.data(Qt.ItemDataRole.UserRole)
            key = (entry.kind, entry.card_id)
            source = self._thumbnail_source(entry)
            cached = self._thumbnail_cache.get(source[2]) if source else None
            self._set_thumbnail(entry.card_id, cached if cached is not None else placeholder)
            if cached is None and key not in self._thumbnail_attempted:
                self._thumbnail_queue.append(entry)
        self._load_next_thumbnail(self._thumbnail_generation)
        self._start_book_summary_scan(missing_summaries[:40])

    def _visible_queue_tiles(self) -> dict[int, QListWidgetItem]:
        if self._selection_only or not self._queue_list.isVisible() or not self._queue_list.count():
            return {}
        view = self._queue_list
        row_height = view.item(0).sizeHint().height() + 2 * view.spacing()
        window = thumbnail_window(view.count(), columns=1, first_row=view.verticalScrollBar().value() // row_height,
                                  visible_rows=math.ceil(view.viewport().height() / row_height))
        items = (view.item(row) for row in window)
        return {item.data(Qt.ItemDataRole.UserRole).card_id: item for item in items}

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if hasattr(self, "_thumbnail_timer"):
            self._thumbnail_timer.start()

    def _load_next_thumbnail(self, generation: int) -> None:
        if self._pdf_metadata_cancelled.is_set() or generation != self._thumbnail_generation or not self.isVisible():
            return
        if self._thumbnail_busy or self._profile != str(_active_profile() or ""):
            return

        while self._thumbnail_queue:
            entry = self._thumbnail_queue.popleft()
            entry_key = (entry.kind, entry.card_id)
            self._thumbnail_attempted.add(entry_key)
            source = self._thumbnail_source(entry)
            if source is None:
                continue
            source_path, stored_cover, cache_key = source
            cached = self._thumbnail_cache.get(cache_key)
            if cached is not None:
                self._thumbnail_attempted.discard(entry_key)
                self._set_thumbnail(entry.card_id, cached)
                continue

            addon_dir, profile, media_dir = self._addon_dir, self._profile, self._media_dir
            def render(path=source_path, stored_cover=stored_cover):
                pixels = _cover_cache.read(addon_dir, profile, cache_key)
                if pixels is not None:
                    return _image_from_cached_pixels(pixels)
                if stored_cover:
                    reader = QImageReader(path)
                    size = reader.size()
                    if size.isValid():
                        reader.setScaledSize(size.scaled(
                            QSize(_PREVIEW_WIDTH, _PREVIEW_WIDTH * 2),
                            Qt.AspectRatioMode.KeepAspectRatio))
                    image = reader.read()
                else:
                    image = _render_pdf_first_page(path)
                if image is None or image.isNull():
                    return None
                if source == _bookshelf_thumbnail_source(entry, media_dir=media_dir, profile=profile):
                    rgba = image.convertToFormat(QImage.Format.Format_RGBA8888)
                    _cover_cache.write(addon_dir, profile, cache_key, rgba.width(), rgba.height(),
                                       rgba.constBits().asstring(rgba.sizeInBytes()))
                return image

            captured_collection = getattr(mw, "col", None)

            def finished(future):
                self._thumbnail_busy = False
                if not self._library_current() or not self.isVisible() or getattr(mw, "col", None) is not captured_collection:
                    return
                if generation != self._thumbnail_generation:
                    self._thumbnail_timer.start()
                    return
                try:
                    image = future.result()
                except Exception:
                    image = None
                if image is not None:
                    # A file replaced during decoding must not poison warm opens.
                    latest = self._thumbnail_source(entry)
                    self._thumbnail_attempted.discard(entry_key)
                    if latest == source:
                        icon = QIcon(QPixmap.fromImage(image))
                        self._thumbnail_cache.put(cache_key, icon, _PREVIEW_WIDTH * _PREVIEW_WIDTH * 2 * 4)
                        self._set_thumbnail(entry.card_id, icon)
                    elif latest is not None and (entry.card_id in self._thumbnail_visible
                                                 or entry.card_id in self._queue_thumbnail_visible):
                        self._thumbnail_queue.append(entry)
                QTimer.singleShot(
                    0,
                    lambda: self._load_next_thumbnail(generation),
                )

            taskman = getattr(mw, "taskman", None)
            if taskman is not None and hasattr(taskman, "run_in_background"):
                self._thumbnail_busy = True
                taskman.run_in_background(render, finished, uses_collection=False)
                return

            # Never fall back to synchronous image decoding on the UI thread.
            continue

        # No preview is available for remaining placeholder entries.

    def _set_thumbnail(self, card_id: int, icon: QIcon) -> None:
        if (item := self._queue_thumbnail_visible.get(card_id)) is not None:
            item.setIcon(icon)
        if (item := self._thumbnail_visible.get(card_id)) is not None:
            item.setIcon(icon)
            if item is self._list.currentItem() and hasattr(self, "_book_cover"):
                self._book_cover.setPixmap(icon.pixmap(QSize(70, 96)))

    def _accept_reference(self, *, beside: bool, new_window: bool = False) -> None:
        entry = self._selected_entry()
        if (entry is None or entry.kind != _KIND_PDF
                or str(_active_profile() or "") != self._profile):
            return
        self._reference_mode = "window" if new_window else "beside" if beside else "preview"
        self.accept()

    @property
    def reference_mode(self) -> str:
        return self._reference_mode

    def _accept_item(self, item: QListWidgetItem) -> None:
        if self._tab_picker or len(self._selected_library_entries()) > 1:
            self._accept_tabs()
            return
        entry = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        if isinstance(entry, _BookshelfEntry):
            self._list.setCurrentItem(item)
            self.accept()

    def _accept_tabs(self) -> None:
        if not self._library_current():
            return
        if self._filter_timer.isActive():
            self._filter_timer.stop()
            self._refresh(open_tabs=True)
            return
        items = sorted(self._list.selectedItems(), key=self._list.row)
        self.tab_cards = tuple((entry.kind, entry.card_id) for item in items
                               if isinstance(entry := item.data(Qt.ItemDataRole.UserRole), _BookshelfEntry))
        if self.tab_cards:
            self._reference_mode = "tabs"
            self.accept()

    def _accept_current(self) -> None:
        if self._filter_timer.isActive():
            self._filter_timer.stop()
            self._refresh(open_selection=True)
            return
        items = self._list.selectedItems()
        if self._tab_picker or len(items) > 1:
            self._accept_tabs()
        elif len(items) == 1:
            self._accept_item(items[0])

    def _selected_entry(self) -> _BookshelfEntry | None:
        item = self._list.currentItem()
        if item is None or not item.isSelected():
            item = next(iter(self._list.selectedItems()), None)
        entry = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        return entry if isinstance(entry, _BookshelfEntry) else None

    def _update_option_availability(self, *_args) -> None:
        entry = self._selected_entry()
        is_pdf = entry is not None and entry.kind == _KIND_PDF
        self._preserve_history_cb.setEnabled(is_pdf)
        self._preserve_history_cb.setToolTip(
            t("reader_bookshelf_preserve_history_hint")
            if is_pdf
            else t("reader_bookshelf_pdf_only_hint")
        )

    @property
    def selected_card_id(self) -> int | None:
        entry = self._queued_entry or self._selected_entry()
        return int(entry.card_id) if entry is not None else None

    @property
    def selected_card_type(self) -> str:
        entry = self._queued_entry or self._selected_entry()
        return str(entry.kind) if entry is not None else ""

    @property
    def preserve_history(self) -> bool:
        return bool(
            self._queued_entry is None
            and self.selected_card_type == _KIND_PDF
            and self._preserve_history_cb.isChecked()
        )

    @property
    def open_card_to_study(self) -> bool:
        return self._queued_entry is None and self._study_card_cb.isChecked()

"""Batched, read-only document metadata from the operation's Anki collection."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
import re

try:
    from .card_projection import supports_projection
    from .scheduler_config import build_ready_filter
except ImportError:
    from card_projection import supports_projection
    from scheduler_config import build_ready_filter


_NOTE_BATCH_SIZE = 900


@dataclass(frozen=True)
class DocumentNote:
    note_id: int
    card_id: int
    fields: dict[str, str]
    first_field: str
    tags: tuple[str, ...]


def load_document_notes(col, note_ids: Iterable[int]) -> Iterator[DocumentNote]:
    """Project live document notes without constructing a Note/Card per entry.

    Search remains owned by the caller. Include suspended cards, omit notes
    without cards, and choose the lowest card id when a note has multiple cards.
    Field definitions are cached only for this read, so later schema changes
    and profile switches cannot reuse stale metadata.
    """
    ids = list(dict.fromkeys(int(note_id) for note_id in note_ids))
    field_maps: dict[int, dict[str, int]] = {}
    for offset in range(0, len(ids), _NOTE_BATCH_SIZE):
        chunk = ids[offset:offset + _NOTE_BATCH_SIZE]
        placeholders = ",".join("?" for _ in chunk)
        rows = col.db.all(
            "SELECT n.id, n.mid, n.flds, n.tags, "
            "(SELECT MIN(c.id) FROM cards c WHERE c.nid = n.id) "
            f"FROM notes n WHERE n.id IN ({placeholders}) ORDER BY n.id",
            *chunk,
        )
        for note_id, model_id, raw_fields, raw_tags, card_id in rows:
            if card_id is None:
                continue
            if model_id not in field_maps:
                model = col.models.get(model_id)
                field_maps[model_id] = {
                    field["name"]: int(field["ord"])
                    for field in (model or {}).get("flds", [])
                }
            field_map = field_maps[model_id]
            if not field_map:
                continue
            values = str(raw_fields or "").split("\x1f")
            yield DocumentNote(
                note_id=int(note_id),
                card_id=int(card_id),
                fields={name: values[index] for name, index in field_map.items()
                        if 0 <= index < len(values)},
                first_field=values[0],
                tags=tuple(str(raw_tags or "").split()),
            )


def _due_extract_details(col, due_ids, *, native):
    if native:
        for offset in range(0, len(due_ids), _NOTE_BATCH_SIZE):
            batch = due_ids[offset:offset + _NOTE_BATCH_SIZE]
            marks = ",".join("?" for _ in batch)
            for cid, nid, queue, due, fields in col.db.all(
                "SELECT c.id,c.nid,c.queue,c.due,n.flds FROM cards c "
                f"JOIN notes n ON n.id=c.nid WHERE c.id IN ({marks})", *batch,
            ):
                yield cid, nid, queue, due, fields.partition("\x1f")[0]
        return
    for cid in due_ids:
        try:
            card = col.get_card(int(cid))
            note = col.get_note(card.nid)
        except Exception:
            continue
        if note is not None:
            fields = getattr(note, "fields", []) or []
            yield card.id, card.nid, getattr(card, "queue", 0), getattr(card, "due", 0), fields[0] if fields else ""


def due_document_extracts(col, source_rows, position_field):
    """Resolve reader extracts using Anki's native due/learning search."""
    by_note = {}
    for row in source_rows:
        nid = int(row.get("note_id") or 0)
        if nid > 0 and nid not in by_note:
            by_note[nid] = (int(row.get(position_field) or 0), str(row.get("excerpt") or "").strip())
    if not by_note:
        return []
    if col is None:
        from aqt import mw
        col = mw.col

    note_ids = sorted(by_note)
    native = supports_projection(col)
    ready = build_ready_filter(include_new=False, include_learning=True, include_due=True)
    try:
        if native:
            query = "nid:" + ",".join(map(str, note_ids))
        else:
            query = " OR ".join(f"nid:{nid}" for nid in note_ids)
        due_ids = list(col.find_cards(f"({query}) {ready}"))
    except Exception:
        return []

    rows = []
    for cid, nid, queue, due, first_field in _due_extract_details(col, due_ids, native=native):
        source = by_note.get(int(nid or 0))
        if source is None:
            continue
        position, excerpt = source
        title = " ".join(re.sub(r"<[^>]+>", "", str(first_field or "")).split()) or f"Card {cid}"
        queue = int(queue or 0)
        try:
            due = int(due or 0)
        except (ValueError, TypeError, OverflowError):
            due = 0
        rows.append({
            "card_id": int(cid), "note_id": int(nid), position_field: position,
            "title": title, "excerpt": excerpt, "queue": queue, "due": due,
            "due_state": "learning" if queue in {1, 3} else "due",
        })
    rows.sort(key=lambda row: (row[position_field], row["due"], row["card_id"]))
    return rows

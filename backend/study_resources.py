"""Bounded read models for card → document → local recording reference visits."""
from __future__ import annotations

from html import unescape
from itertools import islice
import json
from pathlib import Path
import re

try:
    from .db import get_connection, get_knowledge_tree_node
    from .document_links import list_document_links
    from .epub_reference import resolve_epub_reference, validate_location, location_allowed
    from .epub_manager import get_epub_daily_limit_status
    from .pdf_reference import resolve_pdf_reference
    from .pdf_reader_state import maximum_reference_page
    from .pdf_manager import get_pdf_daily_limit_status
    from .paths import get_videos_dir
    from .note_metadata import INCREMENTO_METADATA_FIELDS, INCREMENTO_OPTIONAL_METADATA_FIELDS
    from .recording_links import normalize_source, list_recording_links, validate_segment
    from .video_manager import get_video_note_media, local_video_abspath, supported_local_video_extensions
except ImportError:
    from db import get_connection, get_knowledge_tree_node
    from document_links import list_document_links
    from epub_reference import resolve_epub_reference, validate_location, location_allowed
    from epub_manager import get_epub_daily_limit_status
    from pdf_reference import resolve_pdf_reference
    from pdf_reader_state import maximum_reference_page
    from pdf_manager import get_pdf_daily_limit_status
    from paths import get_videos_dir
    from note_metadata import INCREMENTO_METADATA_FIELDS, INCREMENTO_OPTIONAL_METADATA_FIELDS
    from recording_links import normalize_source, list_recording_links, validate_segment
    from video_manager import get_video_note_media, local_video_abspath, supported_local_video_extensions

MAX_RESOURCES = 32
MAX_RECORDINGS = 500
MAX_LINKED_RESOURCES = 200
_EPUB = re.compile(r"incremento_open_epub:(\d+):(\d+):(-?\d+)(?::([0-9.]+))?")
_VIDEO = re.compile(r"incremento_open_video:(\d+):([0-9.]+)")
_OLD_PDF = re.compile(r"incremento_open_pdf:(\d+):(\d+)")


def note_field(note, key):
    try:
        return str(note[key] or "").strip()
    except (KeyError, TypeError, AttributeError):
        return ""


def is_incremento_card(addon_dir, profile, collection, card, *, config=None):
    """Recognize Incremento use without treating every non-topic as an item.

    Standard Anki note types may hold extracts or explicitly linked resources.
    Supplemental lookups are limited to the current card in the captured profile.
    """
    if card is None or collection is None:
        return False
    try:
        # Resource/path utilities are also imported without a running Anki UI.
        try:
            from .topic_scheduler import is_topic_card, resolve_topic_card_classifier
        except ImportError:
            from topic_scheduler import is_topic_card, resolve_topic_card_classifier
        note = card.note()
        classifier = resolve_topic_card_classifier(config)
        tags = {str(tag).strip().casefold() for tag in getattr(note, 'tags', [])}
        if (str((note.note_type() or {}).get('name') or '').startswith('Incremento ')
                or bool(tags & classifier.item_tags)
                or is_topic_card(card, classifier=classifier, col=collection)
                or any(note_field(note, field) for field in
                       INCREMENTO_METADATA_FIELDS + INCREMENTO_OPTIONAL_METADATA_FIELDS)):
            return True
        card_id = int(card.id)
        if (get_knowledge_tree_node(addon_dir, profile, card_id)
                or list_document_links(addon_dir, profile, card_id)):
            return True
        text = _note_text(note)
        return bool(_VIDEO.search(text) or _source_locations(addon_dir, profile, card.nid, text, ())
                    or list_recording_links(addon_dir, profile, source=dict(kind='card', card_id=card_id)))
    except Exception:
        # Missing/deleted cards and unavailable stores must not decorate normal review.
        return False


def file_signature(path):
    info = Path(path).stat()
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def resolve_recording(addon_dir, profile, collection, card_id):
    if type(card_id) is not int or not 1 <= card_id <= 2**53 - 1:
        raise ValueError("Recording unavailable")
    try:
        note = collection.get_note(collection.get_card(card_id).nid)
    except Exception as error:
        # Anki's missing-card exceptions differ across supported releases.
        raise ValueError("Local recording unavailable") from error
    try:
        kind = (note.note_type() or {}).get("name")
        if kind == "Incremento Video":
            media = get_video_note_media(note)
            raw = local_video_abspath(addon_dir, profile, media["local_video_file"])
            root = get_videos_dir(addon_dir, profile).resolve()
            path = Path(raw).resolve()
            if not raw or path.suffix.lower() not in supported_local_video_extensions():
                raise ValueError("A local recording is required")
            kind = "video"
        elif kind == "Incremento Audio":
            raw = note_field(note, "Audio_Filename")
            if not raw or Path(raw).name != raw or "/" in raw or "\\" in raw or "\0" in raw:
                raise ValueError("Audio media unavailable")
            root = Path(collection.media.dir()).resolve()
            path = (root / raw).resolve()
            kind = "audio"
        else:
            raise ValueError("Unsupported recording card")
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("Local recording unavailable")
        return dict(card_id=card_id, kind=kind, title=note_field(note, "Title")[:240] or path.stem,
                    path=str(path), signature=file_signature(path))
    except (OSError, KeyError, TypeError, AttributeError) as error:
        raise ValueError("Local recording unavailable") from error


def list_recordings(addon_dir, profile, collection):
    """Explicit library picker: one bounded background query, no startup scan."""
    ids = collection.db.list(
        "SELECT min(c.id) FROM cards c JOIN notes n ON n.id=c.nid JOIN notetypes m ON m.id=n.mid "
        "WHERE m.name IN (?,?) GROUP BY n.id ORDER BY n.id DESC LIMIT ?",
        "Incremento Video", "Incremento Audio", MAX_RECORDINGS + 1,
    )
    rows = []
    for cid in ids[:MAX_RECORDINGS]:
        try:
            rows.append({**resolve_recording(addon_dir, profile, collection, int(cid)), "available": True})
        except ValueError:
            try:
                note = collection.get_note(collection.get_card(cid).nid)
                title = note_field(note, "Title")[:240]
            except Exception:
                continue
            rows.append(dict(card_id=int(cid), title=title, available=False))
    return rows, len(ids) > MAX_RECORDINGS


def _note_text(note):
    # Existing citations are data. No HTML or Python/JavaScript is executed.
    remaining = 400_000
    parts = []
    for field in islice(note.fields, 80):
        if parts:
            remaining -= 1  # newline between fields
        part = str(field)[:min(200_000, remaining)]
        parts.append(part)
        remaining -= len(part)
        if remaining == 0:
            break
    return unescape("\n".join(parts)).replace('\\"', '"')


def inline_locations(text):
    result = []
    prefix = "incremento_open_pdf_ref:"
    for part in text.split(prefix, MAX_RESOURCES)[1:]:
        try:
            data, _ = json.JSONDecoder().raw_decode(part)
            result.append(normalize_source(dict(kind="pdf", card_id=data["card_id"], page=data["page"],
                scroll=data.get("scroll_ratio") or 0, page_y=data.get('page_y'),
                quote=str(data.get("excerpt") or "")[:2000], passage=data.get("passage"))))
        except (ValueError, TypeError, KeyError):
            continue
    for part in text.split('incremento_open_epub:', MAX_RESOURCES)[1:]:
        if not part.startswith('{'):
            continue
        try:
            data, _ = json.JSONDecoder().raw_decode(part)
            result.append(normalize_source(dict(kind='epub', card_id=data['card_id'], section=data['section_index'],
                offset=data['focus_offset'], scroll=data.get('scroll_ratio', 0), passage=data.get('passage'))))
        except (ValueError, TypeError, KeyError):
            continue
    for match in islice(_OLD_PDF.finditer(text), MAX_RESOURCES):
        try:
            result.append(normalize_source(dict(kind="pdf", card_id=int(match[1]), page=int(match[2]))))
        except ValueError:
            continue
    for match in islice(_EPUB.finditer(text), MAX_RESOURCES):
        try:
            result.append(normalize_source(dict(kind="epub", card_id=int(match[1]), section=int(match[2]),
                offset=int(match[3]), scroll=float(match[4] or 0))))
        except ValueError:
            continue
    return result[:MAX_RESOURCES]


def source_locations(addon_dir, profile, collection, card_id):
    card = collection.get_card(card_id)
    note = collection.get_note(card.nid)
    return _source_locations(addon_dir, profile, card.nid, _note_text(note),
                             list_document_links(addon_dir, profile, card_id))


def _source_locations(addon_dir, profile, note_id, note_text, document_links):
    sources = []
    conn = get_connection(addon_dir, profile)
    for row in document_links:
        if row["target_card_id"] > 0:
            sources.append(dict(kind="pdf", card_id=row["target_card_id"], page=row["target_page"],
                                scroll=row["target_scroll"], page_y=row.get("target_y"), quote=row["quote"], passage=row.get("target_passage")))
    sources.extend(inline_locations(note_text))
    for cid, page, quote in conn.execute(
        "SELECT pdf_card_id,page,excerpt FROM pdf_card_sources WHERE note_id=? ORDER BY id LIMIT ?",
        (note_id, MAX_RESOURCES),
    ).fetchall():
        sources.append(dict(kind="pdf", card_id=cid, page=page, quote=str(quote)[:2000]))
    for cid, section, quote in conn.execute(
        "SELECT epub_card_id,section_index,excerpt FROM epub_card_sources WHERE note_id=? ORDER BY id LIMIT ?",
        (note_id, MAX_RESOURCES),
    ).fetchall():
        sources.append(dict(kind="epub", card_id=cid, section=section, quote=str(quote)[:2000]))
    result, seen = [], set()
    for source in sources:
        try:
            source = normalize_source(source)
        except ValueError:
            continue
        key = (source["kind"], source["card_id"], source.get("page", source.get("section")),
               source.get('scroll', 0), source.get('page_y'))
        if key not in seen:
            seen.add(key)
            result.append(source)
        if len(result) >= MAX_LINKED_RESOURCES:
            break
    return result


def resolve_document(addon_dir, profile, collection, source):
    source = normalize_source(source)
    if source["kind"] == "pdf":
        snapshot = resolve_pdf_reference(addon_dir, profile, collection, source["card_id"])
        status = get_pdf_daily_limit_status(addon_dir, profile, source["card_id"],
                                           count_current_page=False, persist_usage=False)
        maximum = maximum_reference_page(status)
        if source["page"] > maximum:
            raise ValueError("Reference page is locked")
        return {**snapshot, "max_page": maximum}
    if source["kind"] == "epub":
        snapshot = resolve_epub_reference(addon_dir, profile, collection, source["card_id"])
        validate_location(snapshot, source)
        status = get_epub_daily_limit_status(addon_dir, profile, source["card_id"],
                                            count_current_page=False, persist_usage=False)
        if not location_allowed(source, status):
            raise ValueError("Reference passage is locked")
        return {**snapshot, 'path': snapshot['paths'][source['section']]}
    raise ValueError("A document source is required")


def resolve_link_rows(addon_dir, profile, collection, rows):
    result = []
    for row in rows[:200]:
        try:
            recording = resolve_recording(addon_dir, profile, collection, row["recording_card_id"])
            result.append({**row, "recording": recording, "available": True})
        except ValueError:
            result.append({**row, "recording": None, "available": False})
    return result


def load_card_hierarchy(addon_dir, profile, collection, card_id):
    """Read only this card's ancestor chain, with bounded work and no repairs."""
    path, seen = [], set()
    while card_id is not None and card_id not in seen and len(seen) < 64:
        seen.add(card_id)
        row = get_knowledge_tree_node(addon_dir, profile, card_id)
        if row is None:
            break
        try:
            note = collection.get_note(collection.get_card(card_id).nid)
        except Exception:
            # Match the tree's promotion through deleted ancestors.
            if not path:
                return []
        else:
            raw = note_field(note, 'Title') or str(next(iter(note.fields), ''))[:4000]
            title = ' '.join(unescape(re.sub(r'<[^>]*>', ' ', raw[:4000])).split())[:240]
            path.append(dict(card_id=card_id, title=title))
        card_id = row['parent_card_id']
    return list(reversed(path))


def load_card_resources(addon_dir, profile, collection, card_id):
    card = collection.get_card(card_id)
    note = collection.get_note(card.nid)
    text = _note_text(note)
    saved_documents = list_document_links(addon_dir, profile, card_id)
    sources = _source_locations(addon_dir, profile, card.nid, text, saved_documents)
    direct = dict(kind="card", card_id=card_id)
    documents, recordings = [], list_recording_links(addon_dir, profile, source=direct)
    for source in sources:
        saved = next((row for row in saved_documents if row['source_kind'] == 'card'
            and source['kind'] == 'pdf' and row['target_card_id'] == source['card_id']
            and row['target_page'] == source['page'] and row['target_scroll'] == source.get('scroll', 0)
            and row.get('target_y') == source.get('page_y')), None)
        metadata = dict(link_id=saved['id'] if saved else 0,
                        owner_card_id=card_id if saved else 0, label=saved['quote'] if saved else '')
        try:
            snapshot = resolve_document(addon_dir, profile, collection, source)
            documents.append(dict(location=source, title=snapshot["title"], available=True, **metadata))
        except ValueError:
            documents.append(dict(location=source, title="", available=False, **metadata))
        if len(recordings) < MAX_LINKED_RESOURCES:
            recordings.extend(list_recording_links(addon_dir, profile, source=source)[:MAX_LINKED_RESOURCES-len(recordings)])
    for row in saved_documents:
        if row['source_kind'] == 'card' and row['target_card_id'] == 0:
            documents.append(dict(location=dict(kind='pdf', card_id=0, page=row['target_page'],
                scroll=row['target_scroll'], page_y=row.get('target_y')), title='', available=False,
                link_id=row['id'], owner_card_id=card_id, label=row['quote']))
    # Video extracts already contain exact source timestamps; retain those too.
    for match in islice(_VIDEO.finditer(text), MAX_RESOURCES):
        try:
            start, _ = validate_segment(float(match[2]))
            recordings.append(dict(id=0, source=normalize_source(direct), recording_card_id=int(match[1]),
                                   start=start, end=None, label=""))
        except ValueError:
            continue
    unique = {}
    for row in recordings:
        unique.setdefault((row["recording_card_id"], row["start"], row["end"]), row)
    raw_title = note_field(note, 'Title') or str(next(iter(note.fields), ''))[:4000]
    card_title = ' '.join(unescape(re.sub(r'<[^>]*>', ' ', raw_title)).split())[:240]
    return dict(documents=documents, recordings=resolve_link_rows(
        addon_dir, profile, collection, list(unique.values())[:MAX_LINKED_RESOURCES]), card_title=card_title,
        hierarchy=load_card_hierarchy(addon_dir, profile, collection, card_id))

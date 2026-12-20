"""Read-only book selection and order changes for the document reading queue."""

import os

try:
    from .epub_manager import EPUB_FILE_FIELD, EPUB_NOTE_TYPE, epub_storage_abspath
    from .pdf_manager import PDF_NOTE_TYPE, pdf_storage_abspath
except ImportError:
    from epub_manager import EPUB_FILE_FIELD, EPUB_NOTE_TYPE, epub_storage_abspath
    from pdf_manager import PDF_NOTE_TYPE, pdf_storage_abspath


READING_QUEUES_KEY = "bookshelf_reading_queue_by_profile"


def reading_queue_candidates(config, profile: str, current_card_id: int | None) -> tuple[int, ...]:
    order = config.get(READING_QUEUES_KEY, {}).get(profile, ())
    if current_card_id not in order:
        return ()
    return tuple(card_id for card_id in order if card_id != current_card_id)


def rotate_reading_queue(order: list[int], *opened: int) -> list[int]:
    """Put the books that have had their turn at the back of the queue."""
    read = dict.fromkeys(card_id for card_id in opened if card_id in order)
    return [card_id for card_id in order if card_id not in read] + list(read)


def first_readable_book(addon_dir: str, profile: str, collection, candidates: tuple[int, ...]) -> tuple[int, str] | None:
    """Resolve queued cards in order using their live note types and managed files."""
    for card_id in candidates:
        try:
            note = collection.get_note(collection.get_card(card_id).nid)
            note_type = (note.note_type() or {}).get("name")
            if note_type == PDF_NOTE_TYPE:
                kind = "PDF"
                path = pdf_storage_abspath(note["PDF_Filename"], profile=profile, addon_dir=addon_dir)
            elif note_type == EPUB_NOTE_TYPE:
                kind = "EPUB"
                path = epub_storage_abspath(note[EPUB_FILE_FIELD], profile=profile, addon_dir=addon_dir)
            else:
                continue
            if path and os.path.isfile(path):
                return card_id, kind
        except Exception:
            # Saved queue entries can outlive their cards and source files.
            continue
    return None

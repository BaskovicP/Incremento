"""Background-safe document indexing with persistent retry state."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from concurrent.futures import CancelledError
from pathlib import Path
from typing import Callable, Iterable

try:
    from .db import get_connection
    from .pdf_manager import extract_pdf_pages_text
    from .pdf_search import PdfIndexDocument, publishing_pdf_index
    from .mcp_ocr import load_pdf_ocr_overrides
except ImportError:
    from db import get_connection  # type: ignore
    from pdf_manager import extract_pdf_pages_text  # type: ignore
    from pdf_search import PdfIndexDocument, publishing_pdf_index
    from mcp_ocr import load_pdf_ocr_overrides


_ERROR_RETRY_SECONDS = 24 * 60 * 60


@dataclass(frozen=True)
class IndexResult:
    total: int
    indexed: int
    skipped: int
    failed: int
    cancelled: bool


def _signature(path: str) -> tuple[int, int]:
    stat = Path(path).stat()
    return int(stat.st_mtime_ns), int(stat.st_size)


def _state_is_current(row, *, mtime_ns: int, size_bytes: int, now: int) -> bool:
    if row is None:
        return False
    status, saved_mtime, saved_size, indexed_at = row
    if int(saved_mtime or 0) != mtime_ns or int(saved_size or 0) != size_bytes:
        return False
    if str(status or "") in {"ready", "empty"}:
        return True
    return (
        str(status or "") == "error"
        and now - int(indexed_at or 0) < _ERROR_RETRY_SECONDS
    )


def index_pdf_documents(
    addon_dir: str,
    profile: str,
    documents: Iterable[tuple[int, str] | PdfIndexDocument],
    *,
    cancelled: Callable[[], bool] | None = None,
    progress: Callable[[int, int], None] | None = None,
    extractor: Callable[..., list[str]] | None = None,
    force: bool = False,
) -> IndexResult:
    """Index PDF documents off the UI thread, checking cancellation per file."""
    work = list(documents)
    total = len(work)
    indexed = skipped = failed = 0
    is_cancelled = cancelled or (lambda: False)
    if is_cancelled():
        return IndexResult(total, indexed, skipped, failed, True)
    conn = get_connection(addon_dir, profile)

    for position, document in enumerate(work, start=1):
        if is_cancelled():
            return IndexResult(total, indexed, skipped, failed, True)
        card_id, path = (
            (document.card_id, document.path) if isinstance(document, PdfIndexDocument)
            else (int(document[0]), os.fspath(document[1]))
        )
        with publishing_pdf_index(addon_dir, profile, document) as current:
            if not current:
                skipped += 1
                if progress is not None:
                    progress(position, total)
                continue
        now = int(time.time())
        mtime_ns = 0
        size_bytes = 0
        try:
            mtime_ns, size_bytes = _signature(path)
            row = conn.execute(
                "SELECT status, source_mtime_ns, source_size, indexed_at "
                "FROM document_index_state WHERE kind='pdf' AND card_id=?",
                (card_id,),
            ).fetchone()
            if not force and _state_is_current(
                row,
                mtime_ns=mtime_ns,
                size_bytes=size_bytes,
                now=now,
            ):
                skipped += 1
            else:
                # A legacy text row without a source signature cannot prove
                # that it still describes the current file. Re-extract it once
                # in the background; new imports record state immediately.
                if extractor is None:
                    pages = extract_pdf_pages_text(
                        path, allow_qt=False, cancelled=is_cancelled, require_success=True,
                    )
                else:
                    try:
                        pages = extractor(path, allow_qt=False, cancelled=is_cancelled)
                    except TypeError:
                        pages = extractor(path)
                # Extractors may omit trailing blank pages or return no rows at
                # all for a scan. OCR overrides belong to verified source pages.
                if is_cancelled():
                    raise CancelledError()
                text_by_page = dict(enumerate(pages, start=1))
                text_by_page.update(load_pdf_ocr_overrides(addon_dir, profile, card_id, path))
                rows = [
                    (card_id, page, str(text).strip())
                    for page, text in text_by_page.items() if str(text or "").strip()
                ]
                status = "ready" if rows else "empty"
                with publishing_pdf_index(addon_dir, profile, document) as current:
                    if is_cancelled():
                        raise CancelledError()
                    if not current:
                        skipped += 1
                    else:
                        with conn:
                            conn.execute("DELETE FROM pdf_text_index WHERE card_id=?", (card_id,))
                            conn.executemany(
                                "INSERT INTO pdf_text_index(card_id,page,text) VALUES (?,?,?)",
                                rows,
                            )
                            conn.execute(
                                "INSERT INTO document_index_state "
                                "(kind, card_id, source_mtime_ns, source_size, status, indexed_at) "
                                "VALUES ('pdf', ?, ?, ?, ?, ?) "
                                "ON CONFLICT(kind, card_id) DO UPDATE SET "
                                "source_mtime_ns=excluded.source_mtime_ns, "
                                "source_size=excluded.source_size, status=excluded.status, "
                                "indexed_at=excluded.indexed_at",
                                (card_id, mtime_ns, size_bytes, status, now),
                            )
                        indexed += 1
        except CancelledError:
            return IndexResult(total, indexed, skipped, failed, True)
        except Exception:
            failed += 1
            try:
                with publishing_pdf_index(addon_dir, profile, document) as current:
                    if current and not is_cancelled():
                        with conn:
                            conn.execute(
                                "INSERT INTO document_index_state "
                                "(kind, card_id, source_mtime_ns, source_size, status, indexed_at) "
                                "VALUES ('pdf', ?, ?, ?, 'error', ?) "
                                "ON CONFLICT(kind, card_id) DO UPDATE SET "
                                "source_mtime_ns=excluded.source_mtime_ns, "
                                "source_size=excluded.source_size, status='error', "
                                "indexed_at=excluded.indexed_at",
                                (card_id, mtime_ns, size_bytes, now),
                            )
            except Exception:
                pass
        if progress is not None:
            progress(position, total)

    return IndexResult(total, indexed, skipped, failed, False)

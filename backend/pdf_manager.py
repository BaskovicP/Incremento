import json
import html
import os
import re
import shutil
import signal
import stat
import subprocess
import tempfile
import time
import uuid
from concurrent.futures import CancelledError
from collections.abc import Callable
from pathlib import Path
from dataclasses import dataclass
from contextlib import closing

from PyQt6.QtPdf import QPdfDocument

try:
    from .i18n import t
    from .pdf_extraction import ExtractionBudget, ExtractionLimit, PdfValidationError, bounded_text_process
except ImportError:
    from i18n import t
    from pdf_extraction import ExtractionBudget, ExtractionLimit, PdfValidationError, bounded_text_process


_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_MAX_FILENAME_STEM = 80
_PDF_DISPLAY_LABEL_MAX_LEN = 48
_PDF_UUID_SUFFIX_RE = re.compile(r"^(?P<label>.+)-(?P<uuid>[0-9a-f]{32})$", re.IGNORECASE)
PDF_APPEARANCE_MODES = frozenset({"original", "dark", "night"})


def _safe_pdf_stem(raw_name: str, fallback: str = "document") -> str:
    stem = _SAFE_FILENAME_RE.sub("_", str(raw_name or "").strip()).strip("._-")
    stem = stem[:_MAX_FILENAME_STEM].strip("._-")
    return stem or fallback


def pdf_display_label_from_filename(filename: str, fallback: str = "PDF") -> str:
    """Return a short readable label for a stored PDF filename."""
    stem = os.path.splitext(os.path.basename(str(filename or "").strip()))[0].strip("._-")
    if not stem:
        return fallback

    match = _PDF_UUID_SUFFIX_RE.match(stem)
    if match:
        stem = match.group("label").strip("._-")

    stem = re.sub(r"[_-]+", " ", stem).strip()
    if len(stem) > _PDF_DISPLAY_LABEL_MAX_LEN:
        stem = stem[:_PDF_DISPLAY_LABEL_MAX_LEN].rstrip(" ._-")
    return stem or fallback


def _pdf_filename_lookup_key(filename: str) -> str:
    stem = os.path.splitext(os.path.basename(str(filename or "").strip()))[0].strip("._-")
    if not stem:
        return ""

    match = _PDF_UUID_SUFFIX_RE.match(stem)
    if match:
        stem = match.group("label").strip("._-")
    return stem.casefold()


def pdf_import_name_key(value: str) -> str:
    """Comparable title/original filename, including managed UUID filenames."""
    if not re.search(r"\.(pdf|djvu|djv)$", value, re.IGNORECASE):
        value += ".pdf"
    return re.sub(r"[\W_]+", " ", _pdf_filename_lookup_key(value)).strip()


def pdf_import_name_keys(col) -> set[str]:
    """Read PDF names in a QueryOp, without opening any document files."""
    model = col.models.by_name(PDF_NOTE_TYPE)
    if not model:
        return set()
    indexes = [i for i, field in enumerate(model["flds"]) if field["name"] in {"Title", "PDF_Filename"}]
    keys = set()
    for (raw_fields,) in col.db.all("SELECT flds FROM notes WHERE mid = ?", model["id"]):
        fields = raw_fields.split("\x1f")
        for index in indexes:
            if index < len(fields):
                key = pdf_import_name_key(html.unescape(_plain_first_field(fields[index])))
                if key:
                    keys.add(key)
    return keys


@dataclass
class PreparedPdfImport:
    directory: tempfile.TemporaryDirectory
    path: str
    page_texts: list[str]

    def close(self) -> None:
        self.directory.cleanup()


def prepare_pdf_import(source_path: str, *, do_ocr=False, progress_cb=None, cancel_cb=None) -> PreparedPdfImport:
    """Prepare a private copy before any managed file or Anki note exists."""
    def check():
        if cancel_cb and cancel_cb():
            raise CancelledError()

    check()
    validate_pdf_file(source_path)
    directory = tempfile.TemporaryDirectory(prefix="incremento-pdf-import-")
    try:
        path = str(Path(directory.name) / Path(source_path).name)
        with open(source_path, "rb") as source, open(path, "xb") as target:
            while chunk := source.read(1024 * 1024):
                check()
                target.write(chunk)
        check()
        if do_ocr:
            ocr_pdf_in_place(path, progress_cb=progress_cb, cancel_cb=cancel_cb)
        check()
        texts = extract_pdf_pages_text(path, cancelled=cancel_cb)
        check()
        return PreparedPdfImport(directory, path, texts)
    except BaseException:
        directory.cleanup()
        raise


def _find_exact_live_pdf_card_by_filename(col, filename: str) -> int | None:
    clean_filename = os.path.basename(str(filename or "").strip())
    if not clean_filename:
        return None
    try:
        note_ids = col.find_notes(f'note:"{PDF_NOTE_TYPE}"')
    except Exception:
        return None
    for nid in note_ids:
        try:
            note = col.get_note(nid)
            stored = str(note["PDF_Filename"] or "").strip()
        except Exception:
            continue
        if os.path.basename(stored) == clean_filename:
            try:
                cids = col.find_cards(f"nid:{nid}")
            except Exception:
                cids = []
            if cids:
                try:
                    return int(cids[0])
                except Exception:
                    return None
    return None


def find_live_pdf_card_by_filename(col, filename: str) -> int | None:
    clean_filename = os.path.basename(str(filename or "").strip())
    if not clean_filename:
        return None

    lookup_key = _pdf_filename_lookup_key(clean_filename)
    try:
        note_ids = col.find_notes(f'note:"{PDF_NOTE_TYPE}"')
    except Exception:
        return None

    # Keep exact-match precedence without reading every PDF twice. Defer
    # fuzzy card lookups until the single note pass has ruled out an exact hit.
    fuzzy_note_ids = []
    for nid in note_ids:
        try:
            stored = str(col.get_note(nid)["PDF_Filename"] or "").strip()
        except Exception:
            continue
        if os.path.basename(stored) == clean_filename:
            try:
                cids = col.find_cards(f"nid:{nid}")
                if cids:
                    return int(cids[0])
            except Exception:
                continue
        elif lookup_key and _pdf_filename_lookup_key(stored) == lookup_key:
            fuzzy_note_ids.append(nid)

    fuzzy_card_ids: list[int] = []
    for nid in fuzzy_note_ids:
        try:
            cids = col.find_cards(f"nid:{nid}")
            if cids:
                fuzzy_card_ids.append(int(cids[0]))
        except Exception:
            continue

    unique_card_ids = sorted(set(fuzzy_card_ids))
    if len(unique_card_ids) == 1:
        return unique_card_ids[0]
    return None

try:
    from .content_safety import external_plain_text, external_plain_text_to_anki_html
    from .db import (
        get_connection,
        get_pdf_card_sources_up_to_page,
        get_pdf_daily_limit_config,
        get_pdf_due_review_prompt_config,
        get_pdf_daily_limit_usage,
        replace_pdf_text_index,
        set_pdf_daily_limit_config,
        set_pdf_due_review_prompt_config,
        set_pdf_daily_limit_usage,
    )
    from . import paths as _paths
    from .operation_journal import ImportOperation
    from .note_metadata import (
        apply_incremento_metadata,
        build_incremento_metadata,
        INCREMENTO_METADATA_FIELDS,
        INCREMENTO_CONTENT_ID_FIELD,
        INCREMENTO_IMPORTED_AT_FIELD,
        INCREMENTO_PARENT_CARD_ID_FIELD,
        INCREMENTO_PARENT_FIELD,
        INCREMENTO_SOURCE_AUTHOR_FIELD,
        INCREMENTO_SOURCE_LINK_FIELD,
    )
    from .note_type_updates import NoteTypeSpec, ensure_note_type
    from .scheduler_config import build_ready_filter, load_scheduler_config
    from .statistics import _effective_date
except ImportError:
    from content_safety import (  # type: ignore
        external_plain_text,
        external_plain_text_to_anki_html,
    )
    from db import (  # test environment
        get_connection,
        get_pdf_card_sources_up_to_page,
        get_pdf_daily_limit_config,
        get_pdf_due_review_prompt_config,
        get_pdf_daily_limit_usage,
        replace_pdf_text_index,
        set_pdf_daily_limit_config,
        set_pdf_due_review_prompt_config,
        set_pdf_daily_limit_usage,
    )
    import paths as _paths
    from operation_journal import ImportOperation  # type: ignore
    from note_metadata import (  # type: ignore
        apply_incremento_metadata,
        build_incremento_metadata,
        INCREMENTO_METADATA_FIELDS,
        INCREMENTO_CONTENT_ID_FIELD,
        INCREMENTO_IMPORTED_AT_FIELD,
        INCREMENTO_PARENT_CARD_ID_FIELD,
        INCREMENTO_PARENT_FIELD,
        INCREMENTO_SOURCE_AUTHOR_FIELD,
        INCREMENTO_SOURCE_LINK_FIELD,
    )
    from note_type_updates import NoteTypeSpec, ensure_note_type  # type: ignore
    from scheduler_config import build_ready_filter, load_scheduler_config  # type: ignore
    from statistics import _effective_date  # type: ignore


def get_pdf_dir(profile: str | None = None) -> str:
    """Return (and create) the addon's user_files/<profile>/pdfs/ folder."""
    addon_dir = os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    )
    d = str(_paths.get_pdf_dir(addon_dir, profile or _paths.get_active_profile()))
    os.makedirs(d, exist_ok=True)
    return d


def _stored_pdf_path(stored_filename: str) -> str:
    raw = str(stored_filename or "").strip().replace("\\", "/")
    if raw.startswith("user_files/") and "/pdfs/" in raw:
        return raw.split("/pdfs/", 1)[1]
    return raw.removeprefix("pdfs/")


def pdf_storage_abspath(
    stored_filename: str, *, profile: str | None = None, addon_dir: str | None = None,
) -> str:
    """Resolve a stored PDF filename inside the managed profile PDF directory."""
    raw = _stored_pdf_path(stored_filename)
    if not raw:
        return ""

    root = (Path(get_pdf_dir(profile)) if addon_dir is None else
            _paths.get_pdf_dir(addon_dir, profile or _paths.get_active_profile())).resolve()
    raw_path = Path(raw)
    candidate = raw_path.resolve() if raw_path.is_absolute() else (root / raw_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return ""
    return str(candidate)


@dataclass(frozen=True)
class PDFSourceFile:
    name: str
    device: int
    inode: int
    size: int
    modified_ns: int
    changed_ns: int


def _pdf_deletion_root(addon_dir: str, profile: str) -> Path:
    root = _paths.get_pdf_dir(str(Path(addon_dir).resolve()), profile)
    if root != root.resolve():
        raise ValueError("PDF storage has a symbolic link in its path.")
    return root


def _pdf_source_file(name: str, info: os.stat_result) -> PDFSourceFile | None:
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        return None
    return PDFSourceFile(name, info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def plan_pdf_source_deletion(addon_dir: str, profile: str, col, selection: dict[int, str]) -> tuple[PDFSourceFile, ...]:
    """Resolve unchanged selected notes and exclude files used by retained document notes."""
    root = _pdf_deletion_root(addon_dir, profile)
    current = {}
    retained_paths = set()
    for model in col.models.all():
        field = next((f for f in model["flds"] if f["name"] == "PDF_Filename"), None)
        if field is None:
            continue
        index = field["ord"]
        for nid, raw_fields in col.db.all("SELECT id, flds FROM notes WHERE mid = ?", model["id"]):
            fields = raw_fields.split("\x1f")
            filename = fields[index].strip() if index < len(fields) else ""
            if nid not in selection:
                if filename:
                    retained_paths.add(filename)
            elif model["name"] == PDF_NOTE_TYPE:
                current[nid] = filename
    if current != selection:
        raise ValueError("Selected PDF notes changed.")

    files = {}
    for filename in set(current.values()):
        path = root / _stored_pdf_path(filename)
        if path.parent != root or path.suffix.lower() != ".pdf" or ":" in path.name:
            continue
        try:
            item = _pdf_source_file(path.name, path.lstat())
        except (OSError, ValueError):
            continue
        if item is not None:
            key = item.device, item.inode
            if key not in files or item.name < files[key].name:
                files[key] = item

    for filename in retained_paths:
        if not files:
            break
        try:
            path = root / _stored_pdf_path(filename)
            info = path.lstat() if path.parent == root else None
            if info is None or stat.S_ISLNK(info.st_mode):
                # Resolve legacy paths and aliases to the same managed PDF.
                path = path.resolve()
                if path.parent != root:
                    continue
                info = path.stat()
            files.pop((info.st_dev, info.st_ino), None)
        except (FileNotFoundError, NotADirectoryError, RuntimeError, ValueError):
            continue
    return tuple(sorted(files.values(), key=lambda item: item.name))


def unlink_planned_pdf_sources(addon_dir: str, profile: str, files: tuple[PDFSourceFile, ...]) -> int:
    """Unlink approved regular files after the collection mutation has succeeded."""
    directory_fd = None
    removed = 0
    try:
        root = _pdf_deletion_root(addon_dir, profile)
        if os.unlink in os.supports_dir_fd:
            directory_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            if not os.path.samestat(os.fstat(directory_fd), root.lstat()) or root != root.resolve():
                return 0
        for item in files:
            if Path(item.name).name != item.name:
                continue
            try:
                if directory_fd is None and root != root.resolve():
                    break
                path = root / item.name if directory_fd is None else item.name
                info = os.stat(path, dir_fd=directory_fd, follow_symlinks=False)
                if _pdf_source_file(item.name, info) == item:
                    os.unlink(path, dir_fd=directory_fd)
                    removed += 1
            except (OSError, ValueError):
                continue
    except (OSError, RuntimeError, ValueError):
        pass
    finally:
        if directory_fd is not None:
            os.close(directory_fd)
    return removed


def validate_pdf_file(pdf_path: str, *, allow_qt: bool = True) -> int:
    """Check the header, page tree and first page before any import side effects.

    Text extraction is deliberately unnecessary: scanned and blank PDFs are valid.
    This is an opening check, not an exhaustive check of every page's resources.
    """
    with open(pdf_path, "rb") as source:
        if b"%PDF-" not in source.read(1024):
            raise PdfValidationError(t("backend_pdf_unreadable"))
    try:
        import fitz
    except ImportError:
        fitz = None
    if fitz is not None:
        try:
            with fitz.open(pdf_path) as document:
                if document.needs_pass:
                    raise PdfValidationError(t("backend_pdf_password_required"))
                if not document.is_pdf or document.page_count <= 0:
                    raise PdfValidationError(t("backend_pdf_unreadable"))
                document.load_page(0)
                return document.page_count
        except PdfValidationError:
            raise
        except Exception:
            raise PdfValidationError(t("backend_pdf_unreadable")) from None

    if not allow_qt:
        raise PdfValidationError(t("backend_pdf_validation_unavailable"))
    document = QPdfDocument(None)
    try:
        document.load(pdf_path)
        if document.error() == QPdfDocument.Error.IncorrectPassword:
            raise PdfValidationError(t("backend_pdf_password_required"))
        if document.pageCount() <= 0:
            raise PdfValidationError(t("backend_pdf_unreadable"))
        return document.pageCount()
    finally:
        document.close()


def _copy_to_pdf_dir(
    pdf_path: str,
    *,
    profile: str | None = None,
    created_relpath_cb: Callable[[str], None] | None = None,
    addon_dir: str | None = None,
) -> str:
    """Copy *pdf_path* into the profile PDF dir; return the stored filename.

    Stored filenames always get a UUID suffix so repeated imports never reuse
    an older file just because the basename matches.
    """
    pdf_dir = get_pdf_dir(profile) if addon_dir is None else str(_paths.get_pdf_dir(addon_dir,profile or _paths.get_active_profile()))
    os.makedirs(pdf_dir,exist_ok=True)
    raw_name = os.path.basename(pdf_path)
    stem, ext = os.path.splitext(raw_name)
    stem = _safe_pdf_stem(stem, fallback="document")
    ext = ext if ext.lower() == ".pdf" else ".pdf"
    dest_name = f"{stem}-{uuid.uuid4().hex}{ext}"
    dest_path = os.path.join(pdf_dir, dest_name)

    if created_relpath_cb is not None:
        created_relpath_cb(f"pdfs/{dest_name}")
    shutil.copy2(pdf_path, dest_path)
    return dest_name


def _record_pdf_index_state(
    addon_dir: str,
    profile: str,
    card_id: int,
    pdf_path: str,
    page_texts: list[str],
) -> None:
    """Record the source signature for text that was indexed successfully."""
    stat = os.stat(pdf_path)
    status = (
        "ready"
        if any(str(page or "").strip() for page in list(page_texts or []))
        else "empty"
    )
    conn = get_connection(addon_dir, profile)
    with conn:
        conn.execute(
            "INSERT INTO document_index_state "
            "(kind, card_id, source_mtime_ns, source_size, status, indexed_at) "
            "VALUES ('pdf', ?, ?, ?, ?, ?) "
            "ON CONFLICT(kind, card_id) DO UPDATE SET "
            "source_mtime_ns=excluded.source_mtime_ns, "
            "source_size=excluded.source_size, status=excluded.status, "
            "indexed_at=excluded.indexed_at",
            (
                int(card_id),
                int(stat.st_mtime_ns),
                int(stat.st_size),
                status,
                int(time.time()),
            ),
        )

PDF_NOTE_TYPE = "Incremento PDF"
PDF_COVER_FIELD = "PDF_Cover_Image"
_PDF_COVER_RENDER_WIDTH = 360

CARD_TEMPLATE_FRONT = """
<div style="text-align:center; padding:36px 20px 44px; font-family:sans-serif; color:#888;">
  {{#PDF_Cover_Image}}
    <div style="margin:0 auto 22px; max-width:340px;">
      <img
        src="{{PDF_Cover_Image}}"
        alt="PDF cover"
        style="display:block; width:100%; height:auto; border-radius:14px; box-shadow:0 16px 42px rgba(0,0,0,0.28);"
      >
    </div>
  {{/PDF_Cover_Image}}
  <div style="font-size:1.3em; margin-bottom:10px; color:#ccc;">{{text:Title}}</div>
  <div style="font-size:0.85em;">PDF open in sidebar &nbsp;·&nbsp; select text → ⌘C → ⌘1–4 to fill fields</div>
</div>
<div style="display:none;">{{PDF_Filename}}</div>
""".strip()

CARD_TEMPLATE_BACK = "{{text:Title}}"


def _stored_pdf_title(title: str, attempt: int) -> str:
    base_title = external_plain_text(title, max_chars=2_000).strip() or "Untitled"
    visible_title = base_title if attempt <= 0 else f"{base_title} [{attempt + 1}]"
    return external_plain_text_to_anki_html(visible_title, max_chars=2_050)


# ---------------------------------------------------------------------------
# Page progress I/O
# ---------------------------------------------------------------------------


def _normalize_scroll_ratio(value) -> float:
    try:
        ratio = float(value or 0.0)
    except Exception:
        ratio = 0.0
    return max(0.0, min(ratio, 1.0))


def get_page(addon_dir: str, profile: str, card_id: int) -> int:
    row = (
        get_connection(addon_dir, profile)
        .execute("SELECT page FROM pdf_progress WHERE card_id = ?", (card_id,))
        .fetchone()
    )
    return row[0] if row else 1


def get_zoom(addon_dir: str, profile: str, card_id: int) -> float:
    row = (
        get_connection(addon_dir, profile)
        .execute("SELECT zoom FROM pdf_progress WHERE card_id = ?", (card_id,))
        .fetchone()
    )
    return row[0] if row else 1.0


def get_scroll_ratio(addon_dir: str, profile: str, card_id: int) -> float:
    row = (
        get_connection(addon_dir, profile)
        .execute("SELECT scroll_ratio FROM pdf_progress WHERE card_id = ?", (card_id,))
        .fetchone()
    )
    return _normalize_scroll_ratio(row[0]) if row else 0.0


def get_pdf_resume_position(addon_dir: str, profile: str, card_id: int) -> tuple[int, float]:
    """Read the page and its scroll position from the same saved row."""
    row = get_connection(addon_dir, profile).execute(
        "SELECT page, scroll_ratio FROM pdf_progress WHERE card_id = ?", (card_id,)
    ).fetchone()
    return (max(1, row[0]), _normalize_scroll_ratio(row[1])) if row else (1, 0.0)


def get_pdf_appearance_mode(
    addon_dir: str,
    profile: str,
    card_id: int,
) -> str | None:
    """Return this PDF's explicit appearance choice, if one has been saved."""
    row = (
        get_connection(addon_dir, profile)
        .execute(
            "SELECT appearance_mode FROM pdf_progress WHERE card_id = ?",
            (int(card_id),),
        )
        .fetchone()
    )
    mode = str(row[0] or "") if row else ""
    return mode if mode in PDF_APPEARANCE_MODES else None


def set_pdf_appearance_mode(
    addon_dir: str,
    profile: str,
    card_id: int,
    mode: str,
) -> None:
    """Persist one validated appearance without changing reading progress."""
    normalized = str(mode or "").strip().casefold()
    if normalized not in PDF_APPEARANCE_MODES:
        raise ValueError("Unsupported PDF appearance mode.")
    normalized_card_id = int(card_id)
    if normalized_card_id <= 0:
        raise ValueError("PDF card id must be positive.")
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO pdf_progress (card_id, appearance_mode) VALUES (?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET appearance_mode = excluded.appearance_mode",
        (normalized_card_id, normalized),
    )
    conn.commit()


def set_page(addon_dir: str, profile: str, card_id: int, page: int) -> None:
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO pdf_progress (card_id, page, zoom, scroll_ratio) VALUES (?, ?, 1.0, 0.0) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "page = excluded.page, "
        "scroll_ratio = CASE "
        "WHEN pdf_progress.page = excluded.page THEN pdf_progress.scroll_ratio "
        "ELSE 0.0 END",
        (card_id, page),
    )
    conn.commit()


def set_zoom(addon_dir: str, profile: str, card_id: int, zoom: float) -> None:
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO pdf_progress (card_id, page, zoom) VALUES (?, 1, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET zoom = excluded.zoom",
        (card_id, float(zoom)),
    )
    conn.commit()


def set_scroll_ratio(addon_dir: str, profile: str, card_id: int, scroll_ratio: float) -> None:
    conn = get_connection(addon_dir, profile)
    conn.execute(
        "INSERT INTO pdf_progress (card_id, page, zoom, scroll_ratio) VALUES (?, 1, 1.0, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET scroll_ratio = excluded.scroll_ratio",
        (card_id, _normalize_scroll_ratio(scroll_ratio)),
    )
    conn.commit()


def get_read_page(addon_dir: str, profile: str, card_id: int) -> int:
    """Return the highest page marked as read (0 = nothing marked yet)."""
    row = (
        get_connection(addon_dir, profile)
        .execute("SELECT read_page FROM pdf_progress WHERE card_id = ?", (card_id,))
        .fetchone()
    )
    return row[0] if row else 0


def _normalize_read_anchor(anchor) -> dict:
    if not isinstance(anchor, dict):
        return {}

    text = str(anchor.get("text") or "").strip()
    try:
        page = max(1, int(anchor.get("page", 1) or 1))
    except Exception:
        page = 1

    def _coord(name: str, default: float = 0.0) -> float:
        try:
            value = float(anchor.get(name, default) or default)
        except Exception:
            value = default
        return round(max(0.0, value), 3)

    normalized = {
        "page": page,
        "x": _coord("x"),
        "y": _coord("y"),
        "w": _coord("w"),
        "h": _coord("h"),
    }
    if text:
        normalized["text"] = text[:240]
    return normalized


def get_read_anchor(addon_dir: str, profile: str, card_id: int) -> dict | None:
    row = (
        get_connection(addon_dir, profile)
        .execute("SELECT read_anchor_json FROM pdf_progress WHERE card_id = ?", (card_id,))
        .fetchone()
    )
    if not row or not str(row[0] or "").strip():
        return None
    try:
        return _normalize_read_anchor(json.loads(row[0] or "{}")) or None
    except Exception:
        return None


def set_read_page(
    addon_dir: str,
    profile: str,
    card_id: int,
    read_page: int,
    read_anchor: dict | None = None,
) -> None:
    conn = get_connection(addon_dir, profile)
    anchor_json = ""
    if int(read_page or 0) > 0 and read_anchor:
        normalized_anchor = _normalize_read_anchor(read_anchor)
        if normalized_anchor:
            anchor_json = json.dumps(normalized_anchor, ensure_ascii=False, sort_keys=True)
    conn.execute(
        "INSERT INTO pdf_progress (card_id, page, zoom, read_page, read_anchor_json) "
        "VALUES (?, 1, 1.0, ?, ?) "
        "ON CONFLICT(card_id) DO UPDATE SET "
        "read_page = excluded.read_page, "
        "read_anchor_json = excluded.read_anchor_json",
        (card_id, read_page, anchor_json),
    )
    conn.commit()


_PDF_LIMIT_MODE_LABELS = {
    "warning": "Warning",
    "soft_lock": "Soft Lock",
    "hard_stop": "Hard Stop",
}
_DEFAULT_DAY_END_TIME = "04:00"


def _current_day_end_time() -> str:
    try:
        cfg = load_scheduler_config()
        day_end_time = str(
            getattr(cfg, "day_end_time", _DEFAULT_DAY_END_TIME) or _DEFAULT_DAY_END_TIME
        ).strip()
    except Exception:
        day_end_time = _DEFAULT_DAY_END_TIME
    return day_end_time or _DEFAULT_DAY_END_TIME


def get_pdf_limit_mode_label(mode: str) -> str:
    return _PDF_LIMIT_MODE_LABELS.get(str(mode or "").strip().lower(), "Warning")


def get_pdf_daily_limit_settings(addon_dir: str, profile: str, card_id: int) -> dict:
    config = get_pdf_daily_limit_config(addon_dir, profile, card_id)
    limit = int(config.get("daily_page_limit", 0) or 0)
    mode = str(config.get("enforcement_mode") or "warning").strip().lower()
    if mode not in _PDF_LIMIT_MODE_LABELS:
        mode = "warning"
    return {
        "enabled": limit > 0,
        "daily_page_limit": limit,
        "enforcement_mode": mode,
        "enforcement_label": get_pdf_limit_mode_label(mode),
        "updated_at": int(config.get("updated_at", 0) or 0),
    }


def save_pdf_daily_limit_settings(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    enabled: bool,
    daily_page_limit: int,
    enforcement_mode: str,
) -> dict:
    limit = int(daily_page_limit or 0)
    if not enabled or limit <= 0:
        set_pdf_daily_limit_config(
            addon_dir,
            profile,
            card_id,
            daily_page_limit=0,
            enforcement_mode=enforcement_mode,
        )
        return get_pdf_daily_limit_settings(addon_dir, profile, card_id)

    set_pdf_daily_limit_config(
        addon_dir,
        profile,
        card_id,
        daily_page_limit=limit,
        enforcement_mode=enforcement_mode,
    )
    return get_pdf_daily_limit_settings(addon_dir, profile, card_id)


def get_pdf_due_review_prompt_settings(addon_dir: str, profile: str, card_id: int) -> dict:
    config = get_pdf_due_review_prompt_config(addon_dir, profile, card_id)
    return {
        "enabled": bool(config.get("enabled", True)),
        "updated_at": int(config.get("updated_at", 0) or 0),
    }


def save_pdf_due_review_prompt_settings(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    enabled: bool,
) -> dict:
    set_pdf_due_review_prompt_config(
        addon_dir,
        profile,
        card_id,
        enabled=bool(enabled),
    )
    return get_pdf_due_review_prompt_settings(addon_dir, profile, card_id)


def _plain_first_field(value: str) -> str:
    text = re.sub(r"<[^>]+>", "", str(value or ""))
    return " ".join(text.split()).strip()


def get_due_pdf_source_cards(
    addon_dir: str,
    profile: str,
    pdf_card_id: int,
    max_page: int,
    *,
    col=None,
) -> list[dict]:
    """Return due/learning extracted cards from this PDF up to max_page."""
    max_pg = max(0, int(max_page or 0))
    if max_pg <= 0:
        return []

    source_rows = get_pdf_card_sources_up_to_page(addon_dir, profile, int(pdf_card_id), max_pg)
    if not source_rows:
        return []

    source_by_note: dict[int, dict] = {}
    for row in source_rows:
        note_id = int(row.get("note_id", 0) or 0)
        if note_id <= 0 or note_id in source_by_note:
            continue
        source_by_note[note_id] = {
            "page": int(row.get("page", 0) or 0),
            "excerpt": str(row.get("excerpt") or "").strip(),
        }
    if not source_by_note:
        return []

    if col is None:
        from aqt import mw

        col = mw.col

    note_ids = sorted(source_by_note)
    note_query = " OR ".join(f"nid:{nid}" for nid in note_ids)
    ready_filter = build_ready_filter(
        include_new=False,
        include_learning=True,
        include_due=True,
    )
    try:
        due_card_ids = list(col.find_cards(f"({note_query}) {ready_filter}"))
    except Exception:
        return []

    rows: list[dict] = []
    for card_id in due_card_ids:
        try:
            card = col.get_card(int(card_id))
        except Exception:
            continue
        if card is None:
            continue
        source = source_by_note.get(int(getattr(card, "nid", 0) or 0))
        if not source:
            continue
        try:
            note = col.get_note(card.nid)
        except Exception:
            continue
        if note is None:
            continue
        fields = getattr(note, "fields", []) or []
        title = _plain_first_field(fields[0] if fields else f"Card {card.id}") or f"Card {card.id}"
        queue = int(getattr(card, "queue", 0) or 0)
        due_value = getattr(card, "due", 0)
        try:
            due_value = int(due_value or 0)
        except Exception:
            due_value = 0
        rows.append(
            {
                "card_id": int(card.id),
                "note_id": int(card.nid),
                "page": int(source["page"]),
                "title": title,
                "excerpt": str(source["excerpt"] or ""),
                "queue": queue,
                "due": due_value,
                "due_state": "learning" if queue in {1, 3} else "due",
            }
        )

    rows.sort(key=lambda row: (int(row["page"]), int(row["due"]), int(row["card_id"])))
    return rows


def get_pdf_daily_limit_status(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    current_page: int | None = None,
    count_current_page: bool = True,
    persist_usage: bool = True,
) -> dict:
    settings = get_pdf_daily_limit_settings(addon_dir, profile, card_id)
    page = max(1, int(current_page or get_page(addon_dir, profile, card_id) or 1))
    day_end_time = _current_day_end_time()
    logical_date = _effective_date(day_end_time)

    status = {
        "enabled": settings["enabled"],
        "daily_page_limit": settings["daily_page_limit"],
        "enforcement_mode": settings["enforcement_mode"],
        "enforcement_label": settings["enforcement_label"],
        "logical_date": logical_date,
        "day_end_time": day_end_time,
        "current_page": page,
        "baseline_page": max(0, page - 1),
        "highest_page": page if count_current_page else max(0, page - 1),
        "pages_used": 0,
        "pages_remaining": 0,
        "allowed_max_page": None,
        "override_enabled": False,
        "limit_reached": False,
        "blocking_active": False,
        "can_override": False,
    }

    if not settings["enabled"]:
        return status

    usage = get_pdf_daily_limit_usage(addon_dir, profile, card_id, logical_date)
    baseline_page = int(usage.get("baseline_page", 0) or 0)
    highest_page = int(usage.get("highest_page", 0) or 0)
    override_enabled = bool(usage.get("override_enabled"))

    if baseline_page <= 0 and highest_page <= 0:
        baseline_page = max(0, page - 1)
        highest_page = page if count_current_page else baseline_page
        if persist_usage:
            set_pdf_daily_limit_usage(
                addon_dir,
                profile,
                card_id,
                logical_date,
                baseline_page=baseline_page,
                highest_page=highest_page,
                override_enabled=override_enabled,
            )
    elif count_current_page and page > highest_page:
        highest_page = page
        if persist_usage:
            set_pdf_daily_limit_usage(
                addon_dir,
                profile,
                card_id,
                logical_date,
                baseline_page=baseline_page,
                highest_page=highest_page,
                override_enabled=override_enabled,
            )

    daily_limit = int(settings["daily_page_limit"] or 0)
    pages_used = max(0, highest_page - baseline_page)
    allowed_max_page = baseline_page + daily_limit if daily_limit > 0 else None
    pages_remaining = max(0, daily_limit - pages_used) if daily_limit > 0 else 0
    limit_reached = bool(daily_limit > 0 and pages_used >= daily_limit)
    blocking_active = bool(
        daily_limit > 0
        and settings["enforcement_mode"] in {"soft_lock", "hard_stop"}
        and not override_enabled
        and limit_reached
    )

    status.update(
        {
            "baseline_page": baseline_page,
            "highest_page": highest_page,
            "pages_used": pages_used,
            "pages_remaining": pages_remaining,
            "allowed_max_page": allowed_max_page,
            "override_enabled": override_enabled,
            "limit_reached": limit_reached,
            "blocking_active": blocking_active,
            "can_override": bool(
                settings["enforcement_mode"] == "soft_lock"
                and daily_limit > 0
                and not override_enabled
            ),
        }
    )
    return status


def set_pdf_daily_limit_override(
    addon_dir: str,
    profile: str,
    card_id: int,
    *,
    enabled: bool,
    current_page: int | None = None,
) -> dict:
    settings = get_pdf_daily_limit_settings(addon_dir, profile, card_id)
    if not settings["enabled"]:
        return get_pdf_daily_limit_status(
            addon_dir,
            profile,
            card_id,
            current_page=current_page,
        )

    page = max(1, int(current_page or get_page(addon_dir, profile, card_id) or 1))
    logical_date = _effective_date(_current_day_end_time())
    usage = get_pdf_daily_limit_usage(addon_dir, profile, card_id, logical_date)
    baseline_page = int(usage.get("baseline_page", 0) or max(0, page - 1))
    highest_page = int(usage.get("highest_page", 0) or page)
    if page > highest_page:
        highest_page = page
    set_pdf_daily_limit_usage(
        addon_dir,
        profile,
        card_id,
        logical_date,
        baseline_page=baseline_page,
        highest_page=highest_page,
        override_enabled=bool(enabled),
    )
    return get_pdf_daily_limit_status(
        addon_dir,
        profile,
        card_id,
        current_page=page,
    )


# ---------------------------------------------------------------------------
# Note type management
# ---------------------------------------------------------------------------


def extract_pdf_pages_text(
    pdf_path: str, *, allow_qt: bool = True, require_success: bool = False,
    cancelled: Callable[[], bool] | None = None,
    max_pages: int = 50_000, max_bytes: int = 32 * 1024 * 1024,
    timeout: float = 120.0,
) -> list[str]:
    """Extract per-page text from a PDF.

    Extraction order:
      1. PyMuPDF (fitz) — handles Tesseract invisible-text layers (rendering
         mode 3) and is safe to call from background threads.
      2. Qt QPdfDocument — fast for regular PDFs; skips invisible text.
      3. pdftotext (poppler) — last resort external binary.

    With require_success, distinguish a completed empty result from unavailable
    extraction backends so background callers can retain the Qt fallback.
    """
    completed = False
    budget = ExtractionBudget(cancelled or (lambda: False), max_pages, max_bytes, timeout)
    budget.check()
    # 1. PyMuPDF — best at reading Tesseract OCR output
    try:
        import fitz
        doc = fitz.open(pdf_path)
        try:
            pages = []
            for i in range(len(doc)):
                budget.check()
                pages.append(budget.add_page(doc.load_page(i).get_text("text").strip()))
        finally:
            doc.close()
        completed = bool(pages)
        if any(pages):
            return pages
    except (CancelledError, ExtractionLimit):
        raise
    except Exception:
        pass

    # 2. Qt QPdfDocument
    if allow_qt:
        budget.pages = budget.size = 0
        doc = QPdfDocument(None)
        try:
            doc.load(pdf_path)
            if doc.pageCount() > 0:
                pages = []
                for i in range(doc.pageCount()):
                    budget.check()
                    sel = doc.getAllText(i)
                    pages.append(budget.add_page(sel.text().strip() if sel.isValid() else ""))
                completed = True
                if any(pages):
                    return pages
        except (CancelledError, ExtractionLimit):
            raise
        except Exception:
            pass
        finally:
            doc.close()

    # 3. pdftotext (poppler)
    _candidates = [
        shutil.which("pdftotext"),
        "/opt/homebrew/bin/pdftotext",
        "/usr/local/bin/pdftotext",
        "/usr/bin/pdftotext",
    ]
    exe = next((c for c in _candidates if c and os.path.isfile(c)), None)
    if exe:
        try:
            output = bounded_text_process([exe, "-layout", "-enc", "UTF-8", pdf_path, "-"], budget)
            completed = True
            parts = [p.strip() for p in output.split("\f")]
            while parts and not parts[-1]:
                parts.pop()
            if len(parts) > max_pages:
                raise ExtractionLimit("PDF extraction page budget exceeded.")
            if parts:
                return parts
        except (CancelledError, ExtractionLimit):
            raise
        except Exception:
            pass

    if require_success and not completed:
        raise RuntimeError("PDF text extraction unavailable.")
    return []


def extract_pdf_text(pdf_path: str) -> str:
    pages = extract_pdf_pages_text(pdf_path)
    return "\n\n".join([p for p in pages if p]).strip()

    return ""


def render_pdf_cover_media(col, pdf_path: str, *, title: str = "", source_filename: str = "") -> str:
    """Render the first PDF page to Anki media and return the stored media filename."""
    if not pdf_path or not os.path.exists(pdf_path):
        raise FileNotFoundError(t("backend_document_file_missing", kind="PDF"))

    try:
        from PyQt6.QtCore import QSize
    except Exception:
        return ""

    doc = QPdfDocument(None)
    try:
        doc.load(pdf_path)
        if doc.pageCount() <= 0:
            return ""

        render_w = _PDF_COVER_RENDER_WIDTH
        render_h = int(render_w * 1.414)
        try:
            page_size = doc.pagePointSize(0)
            width = float(page_size.width() or 0)
            height = float(page_size.height() or 0)
            if width > 0 and height > 0:
                render_h = max(1, int(render_w * height / width))
        except Exception:
            pass

        image = doc.render(0, QSize(render_w, render_h))
        if image is None or image.isNull():
            return ""

        stem_source = title or source_filename or os.path.splitext(os.path.basename(pdf_path))[0]
        image_name = f"{_safe_pdf_stem(stem_source, fallback='pdf_cover')}-cover-{uuid.uuid4().hex}.png"
        tmp_dir = tempfile.mkdtemp(prefix="incremento-pdf-cover-")
        tmp_path = os.path.join(tmp_dir, image_name)
        try:
            if not image.save(tmp_path, "PNG"):
                return ""
            return str(col.media.add_file(tmp_path) or "").strip()
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            try:
                os.rmdir(tmp_dir)
            except OSError:
                pass
    except Exception:
        return ""
    finally:
        doc.close()


def regenerate_pdf_note_cover(col, note, pdf_path: str) -> str:
    """Refresh a PDF note's stored cover media reference and persist the note."""
    ensure_pdf_note_type(col)
    cover_media = render_pdf_cover_media(
        col,
        pdf_path,
        title=str(note["Title"] or "").strip(),
        source_filename=str(note["PDF_Filename"] or "").strip(),
    )
    note[PDF_COVER_FIELD] = cover_media
    col.update_note(note)
    return cover_media


def regenerate_pdf_card_cover(addon_dir: str, col, card_id: int) -> str:
    """Regenerate the stored cover preview for an existing PDF card."""
    cid = int(card_id)
    card = col.get_card(cid)
    if card is None:
        raise RuntimeError(t("backend_document_card_missing", kind="PDF"))
    note = col.get_note(card.nid)
    if note is None:
        raise RuntimeError(t("backend_document_note_missing", kind="PDF"))

    pdf_filename = str(note["PDF_Filename"] or "").strip()
    if not pdf_filename:
        raise RuntimeError(t("backend_document_filename_missing", kind="PDF"))

    pdf_path = pdf_storage_abspath(pdf_filename)
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(t("backend_document_stored_missing", kind="PDF", path=pdf_path))

    return regenerate_pdf_note_cover(col, note, pdf_path)


def pdf_note_type_spec() -> NoteTypeSpec:
    return NoteTypeSpec(
        name=PDF_NOTE_TYPE,
        fields=("Title", "PDF_Filename", PDF_COVER_FIELD, *INCREMENTO_METADATA_FIELDS),
        question_template=CARD_TEMPLATE_FRONT,
        answer_template=CARD_TEMPLATE_BACK,
    )


def ensure_pdf_note_type(col, *, allow_existing_update: bool = False) -> None:
    """Create the PDF type, but never silently update an existing Anki schema."""
    ensure_note_type(
        col,
        pdf_note_type_spec(),
        allow_existing_update=allow_existing_update,
    )


# ---------------------------------------------------------------------------
# Card creation
# ---------------------------------------------------------------------------


def _find_bin(*candidates: str) -> str | None:
    """Return the first existing executable path from candidates."""
    return next((c for c in candidates if c and os.path.isfile(c)), None)


def _run_ocr_process(args, timeout, cancel_cb=None):
    if cancel_cb is None:
        return subprocess.run(args, capture_output=True, timeout=timeout).returncode
    if cancel_cb():
        raise CancelledError()
    process = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               start_new_session=os.name != "nt")
    deadline = time.monotonic() + timeout
    try:
        while True:
            if cancel_cb():
                raise CancelledError()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(args, timeout)
            try:
                return process.wait(timeout=min(0.1, remaining))
            except subprocess.TimeoutExpired:
                continue
    finally:
        if process.poll() is None:
            # ocrmypdf can own Tesseract children; stop only this job's tree.
            if os.name != "nt":
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                try:
                    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
                except (OSError, subprocess.TimeoutExpired):
                    pass
            if process.poll() is None:
                process.kill()
        process.wait()


def ocr_pdf_in_place(pdf_path: str, progress_cb=None, *, cancel_cb=None) -> bool:
    """OCR a scanned PDF and replace it with a searchable version.

    Pipeline:
      1. PyMuPDF renders all pages to PNG at 200 DPI (sequential — fitz is not thread-safe)
      2. Tesseract OCRs all pages in parallel (ThreadPoolExecutor, one thread per core)
      3. PyMuPDF merges the per-page PDFs (no pdfunite dependency)
      4. The merged file replaces the original

    Falls back to ocrmypdf if Tesseract is unavailable.
    Returns True on success, False if required tools are missing or OCR fails.
    """
    import tempfile
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def check():
        if cancel_cb and cancel_cb():
            raise CancelledError()

    check()

    # --- preferred pipeline: tesseract + PyMuPDF ---------------------------
    tesseract = _find_bin(
        shutil.which("tesseract"),
        "/opt/homebrew/bin/tesseract",
        "/usr/local/bin/tesseract",
        "/usr/bin/tesseract",
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    )

    if tesseract:
        try:
            import fitz  # PyMuPDF
        except ImportError:
            pass
        else:
            with tempfile.TemporaryDirectory() as tmpdir:
                # Step 1: render all pages to PNG (sequential — fitz not thread-safe)
                img_paths: list[str] = []
                out_bases: list[str] = []
                total_pages = 0
                try:
                    with closing(fitz.open(pdf_path)) as doc:
                        total_pages = len(doc)
                        mat = fitz.Matrix(200 / 72, 200 / 72)  # 200 DPI
                        for i in range(total_pages):
                            check()
                            pix = doc.load_page(i).get_pixmap(matrix=mat)
                            img_path = os.path.join(tmpdir, f"p{i:04d}.png")
                            pix.save(img_path)
                            img_paths.append(img_path)
                            out_bases.append(os.path.join(tmpdir, f"p{i:04d}"))
                except CancelledError:
                    raise
                except Exception:
                    total_pages = 0

                if total_pages == 0:
                    pass  # fall through to ocrmypdf
                else:
                    # Step 2: OCR all pages in parallel
                    page_pdfs: dict[int, str] = {}
                    workers = min(os.cpu_count() or 1, total_pages, 8)
                    done_count = 0
                    failed = False

                    def _ocr_page(i: int):
                        code = _run_ocr_process([tesseract, img_paths[i], out_bases[i], "pdf"], 120, cancel_cb)
                        return i, code == 0

                    try:
                        with ThreadPoolExecutor(max_workers=workers) as pool:
                            futs = {pool.submit(_ocr_page, i): i for i in range(total_pages)}
                            for fut in as_completed(futs):
                                i, ok = fut.result()
                                if not ok:
                                    failed = True
                                    break
                                page_pdfs[i] = out_bases[i] + ".pdf"
                                done_count += 1
                                if progress_cb:
                                    progress_cb(done_count, total_pages)
                    except CancelledError:
                        raise
                    except Exception:
                        failed = True

                    if not failed and len(page_pdfs) == total_pages:
                        # Step 3: merge with PyMuPDF (no pdfunite needed)
                        try:
                            with closing(fitz.open()) as merged_doc:
                                for i in range(total_pages):
                                    check()
                                    with fitz.open(page_pdfs[i]) as part:
                                        merged_doc.insert_pdf(part)
                                merged_path = os.path.join(tmpdir, "merged.pdf")
                                merged_doc.save(merged_path)
                            if os.path.getsize(merged_path) > 0:
                                check()
                                shutil.move(merged_path, pdf_path)
                                return True
                        except CancelledError:
                            raise
                        except Exception:
                            pass

    # --- fallback: ocrmypdf ------------------------------------------------
    ocrmypdf = _find_bin(
        shutil.which("ocrmypdf"),
        "/opt/homebrew/bin/ocrmypdf",
        "/usr/local/bin/ocrmypdf",
        "/usr/bin/ocrmypdf",
    )
    if not ocrmypdf:
        return False

    import tempfile as _tempfile
    fd, tmp_path = _tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    try:
        code = _run_ocr_process([ocrmypdf, "--skip-text", "--quiet", pdf_path, tmp_path], 300, cancel_cb)
        check()
        if code == 0 and os.path.getsize(tmp_path) > 0:
            shutil.move(tmp_path, pdf_path)
            return True
    except CancelledError:
        raise
    except Exception:
        pass
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
    return False


def _find_missing_pdf_card_to_relink(
    addon_dir: str,
    profile: str,
    col,
    *,
    incoming_filename: str,
    title: str,
) -> int | None:
    candidate_keys: list[str] = []
    for raw_name in (incoming_filename, title):
        key = _pdf_filename_lookup_key(raw_name)
        if key and key not in candidate_keys:
            candidate_keys.append(key)

    if not candidate_keys:
        return None

    try:
        note_ids = col.find_notes(f'note:"{PDF_NOTE_TYPE}"')
    except Exception:
        return None

    live_matches: list[int] = []
    missing_matches: list[int] = []
    for nid in note_ids:
        try:
            note = col.get_note(nid)
            stored_filename = os.path.basename(str(note["PDF_Filename"] or "").strip())
        except Exception:
            continue
        if _pdf_filename_lookup_key(stored_filename) not in candidate_keys:
            continue

        try:
            card_ids = col.find_cards(f"nid:{nid}")
        except Exception:
            card_ids = []
        if not card_ids:
            continue
        try:
            card_id = int(card_ids[0])
        except Exception:
            continue

        stored_path = pdf_storage_abspath(stored_filename, profile=profile)
        if stored_path and os.path.exists(stored_path):
            live_matches.append(card_id)
        else:
            missing_matches.append(card_id)

    if live_matches:
        return None

    unique_missing = sorted(set(missing_matches))
    if len(unique_missing) == 1:
        return unique_missing[0]
    return None


def add_pdf_card(
    addon_dir: str,
    col,
    pdf_path: str,
    title: str,
    deck_name: str = "Topics",
    tags: list[str] | None = None,
    metadata: dict[str, str] | None = None,
    daily_page_limit: int | None = None,
    enforcement_mode: str = "warning",
    precomputed_page_texts: list[str] | None = None,
    profile: str | None = None,
    document_details: dict | None = None,
) -> int:
    """Copy PDF to media, create note, return card id."""
    if document_details is not None:
        try:
            from .document_lists import normalize_document_details
        except ImportError:
            from document_lists import normalize_document_details
        document_details = normalize_document_details(document_details)
    validate_pdf_file(pdf_path)
    ensure_pdf_note_type(col)
    profile = profile or _paths.get_active_profile()

    relink_card_id = _find_missing_pdf_card_to_relink(
        addon_dir,
        profile,
        col,
        incoming_filename=os.path.basename(pdf_path),
        title=title,
    )
    if relink_card_id is not None:
        replacement_filename = replace_pdf_card_file(
            addon_dir,
            col,
            relink_card_id,
            pdf_path,
            profile=profile,
        )
        if document_details is not None:
            try:
                from .document_lists import save_document_details
            except ImportError:
                from document_lists import save_document_details
            save_document_details(addon_dir, profile, "pdf", replacement_filename, document_details)
        try:
            save_pdf_daily_limit_settings(
                addon_dir,
                profile,
                relink_card_id,
                enabled=bool(int(daily_page_limit or 0) > 0),
                daily_page_limit=int(daily_page_limit or 0),
                enforcement_mode=enforcement_mode,
            )
        except Exception:
            pass
        return relink_card_id

    with ImportOperation(addon_dir, profile, "pdf", document_details=document_details) as operation:
        return _create_new_pdf_card(
            addon_dir,
            profile,
            col,
            pdf_path=pdf_path,
            title=title,
            deck_name=deck_name,
            tags=tags,
            metadata=metadata,
            daily_page_limit=daily_page_limit,
            enforcement_mode=enforcement_mode,
            precomputed_page_texts=precomputed_page_texts,
            operation=operation,
        )


def _create_new_pdf_card(
    addon_dir: str,
    profile: str,
    col,
    *,
    pdf_path: str,
    title: str,
    deck_name: str,
    tags: list[str] | None,
    metadata: dict[str, str] | None,
    daily_page_limit: int | None,
    enforcement_mode: str,
    precomputed_page_texts: list[str] | None,
    operation: ImportOperation,
) -> int:
    """Create one new PDF card inside a durable cross-store operation."""

    # Copy file to profile-local PDF dir (not Anki media, so it won't sync)
    media_filename = _copy_to_pdf_dir(
        pdf_path,
        profile=profile,
        created_relpath_cb=operation.track_created_relpath,
    )
    dest_path = os.path.join(get_pdf_dir(profile), media_filename)

    deck = col.decks.by_name(deck_name)
    if deck is None:
        deck_id = col.decks.add_normal_deck_with_name(deck_name).id
    else:
        deck_id = deck["id"]

    model = col.models.by_name(PDF_NOTE_TYPE)

    page_texts = (
        list(precomputed_page_texts)
        if precomputed_page_texts is not None
        else extract_pdf_pages_text(dest_path)
    )
    cover_media = render_pdf_cover_media(
        col,
        dest_path,
        title=title,
        source_filename=media_filename,
    )

    resolved_metadata = dict(
        metadata
        or build_incremento_metadata(
            source_type="PDF",
            source_title=title,
            source_link=f"pdfs/{media_filename}",
            content_id=operation.content_id,
        )
    )
    # A new external content item always gets the journal's identity. Caller
    # metadata may describe the source, but must not reuse another item's ID.
    resolved_metadata[INCREMENTO_CONTENT_ID_FIELD] = operation.content_id

    def _build_note(stored_title: str):
        note = col.new_note(model)
        note["Title"] = stored_title
        note["PDF_Filename"] = media_filename
        note[PDF_COVER_FIELD] = cover_media
        apply_incremento_metadata(note, resolved_metadata)
        for tag in ["Incremento"] + [t for t in (tags or []) if t != "Incremento"]:
            if not tag:
                continue
            if hasattr(note, "add_tag"):
                note.add_tag(tag)
            elif hasattr(note, "tags"):
                note.tags.append(tag)
        note.note_type()["did"] = deck_id
        return note

    cid = 0
    for attempt in range(25):
        stored_title = _stored_pdf_title(title, attempt)
        note = _build_note(stored_title)
        added = col.add_note(note, deck_id)
        if not added:
            continue
        cards = col.find_cards(f"nid:{note.id}")
        if cards:
            cid = cards[0]
            break
    if not cid:
        raise RuntimeError(t("backend_document_note_rejected", kind="PDF"))

    operation.bind_anki(card_id=cid, note_id=getattr(note, "id", None))

    try:
        replace_pdf_text_index(addon_dir, profile, cid, page_texts)
        _record_pdf_index_state(
            addon_dir,
            profile,
            cid,
            dest_path,
            page_texts,
        )
    except Exception:
        pass
    try:
        save_pdf_daily_limit_settings(
            addon_dir,
            profile,
            cid,
            enabled=bool(int(daily_page_limit or 0) > 0),
            daily_page_limit=int(daily_page_limit or 0),
            enforcement_mode=enforcement_mode,
        )
    except Exception:
        pass
    operation.commit(storage_key=f"pdfs/{media_filename}")
    return cid


def sync_pdf_card_file_references(
    addon_dir: str,
    profile: str,
    col,
    card_id: int,
) -> str:
    """Canonicalize stored PDF references for one live PDF card."""
    cid = int(card_id)
    card = col.get_card(cid)
    if card is None:
        raise RuntimeError(t("backend_document_card_missing", kind="PDF"))

    note = col.get_note(card.nid)
    if note is None:
        raise RuntimeError(t("backend_document_note_missing", kind="PDF"))

    raw_filename = str(note["PDF_Filename"] or "").strip()
    clean_filename = os.path.basename(raw_filename)
    if not clean_filename:
        return ""

    note_changed = False
    if raw_filename != clean_filename:
        note["PDF_Filename"] = clean_filename
        note_changed = True

    desired_source_link = f"pdfs/{clean_filename}"
    try:
        current_source_link = str(note[INCREMENTO_SOURCE_LINK_FIELD] or "").strip()
    except Exception:
        current_source_link = ""
    normalized_source_link = current_source_link.replace("\\", "/")
    if (
        not current_source_link
        or normalized_source_link.startswith("pdfs/")
    ) and normalized_source_link != desired_source_link:
        try:
            note[INCREMENTO_SOURCE_LINK_FIELD] = desired_source_link
            note_changed = True
        except Exception:
            pass

    if note_changed:
        col.update_note(note)

    conn = get_connection(addon_dir, profile)
    conn.execute(
        "UPDATE pdf_card_sources SET pdf_filename = ? "
        "WHERE pdf_card_id = ? AND pdf_filename != ?",
        (clean_filename, cid, clean_filename),
    )
    conn.commit()
    return clean_filename


def replace_pdf_card_file(
    addon_dir: str,
    col,
    card_id: int,
    pdf_path: str,
    *,
    profile: str | None = None,
    created_relpath_cb: Callable[[str],None] | None = None,
    allow_qt: bool = True,
) -> str:
    """Copy a replacement PDF into storage and relink an existing PDF card."""
    cid = int(card_id)
    profile_name = str(profile or _paths.get_active_profile())
    if not pdf_path or not os.path.exists(pdf_path):
        raise FileNotFoundError(t("backend_pdf_replacement_missing"))
    validate_pdf_file(pdf_path, allow_qt=allow_qt)
    ensure_pdf_note_type(col)

    card = col.get_card(cid)
    if card is None:
        raise RuntimeError(t("backend_document_card_missing", kind="PDF"))
    note = col.get_note(card.nid)
    if note is None:
        raise RuntimeError(t("backend_document_note_missing", kind="PDF"))

    original_filename = str(note["PDF_Filename"] or "").strip()
    if created_relpath_cb is None:
        media_filename = _copy_to_pdf_dir(pdf_path, profile=profile_name)
        dest_path = os.path.join(get_pdf_dir(profile_name), media_filename)
    else:
        media_filename=_copy_to_pdf_dir(pdf_path,profile=profile_name,addon_dir=addon_dir,created_relpath_cb=created_relpath_cb)
        dest_path=str(_paths.get_pdf_dir(addon_dir,profile_name)/media_filename)
    try:
        page_texts = extract_pdf_pages_text(dest_path) if allow_qt else extract_pdf_pages_text(dest_path,allow_qt=False)
        cover_media = render_pdf_cover_media(
            col,
            dest_path,
            title=str(note["Title"] or "").strip(),
            source_filename=media_filename,
        )
    except Exception:
        # The unique replacement file is not referenced yet, so it is safe to
        # compensate this attempt without touching the card's old source.
        try:
            os.remove(dest_path)
        except OSError:
            pass
        raise

    note["PDF_Filename"] = media_filename
    note[PDF_COVER_FIELD] = cover_media
    try:
        current_author = str(note[INCREMENTO_SOURCE_AUTHOR_FIELD] or "").strip()
    except Exception:
        current_author = ""
    try:
        current_content_id = str(note[INCREMENTO_CONTENT_ID_FIELD] or "").strip()
    except Exception:
        current_content_id = ""
    metadata = build_incremento_metadata(
        source_type="PDF",
        source_title=str(note["Title"] or "").strip(),
        source_link=f"pdfs/{media_filename}",
        source_author=current_author,
        content_id=current_content_id or None,
    )
    for field_name in (
        INCREMENTO_IMPORTED_AT_FIELD,
        INCREMENTO_PARENT_FIELD,
        INCREMENTO_PARENT_CARD_ID_FIELD,
    ):
        try:
            current_value = str(note[field_name] or "").strip()
        except Exception:
            current_value = ""
        if current_value:
            metadata[field_name] = current_value
    apply_incremento_metadata(note, metadata)
    try:
        col.update_note(note)
    except Exception:
        try:
            os.remove(dest_path)
        except OSError:
            pass
        raise
    sync_pdf_card_file_references(addon_dir, profile_name, col, cid)
    try:
        from .document_lists import copy_document_details
    except ImportError:
        from document_lists import copy_document_details
    copy_document_details(addon_dir, profile_name, "pdf", original_filename, media_filename)
    # An explicit replacement no longer refers to the linked original document.
    # Leave saved highlights and backups intact; the next open starts a baseline
    # for the newly selected managed PDF.
    conn = get_connection(addon_dir, profile_name)
    with conn:
        conn.execute('DELETE FROM pdf_annotation_sync WHERE card_id=?', (cid,))

    try:
        replace_pdf_text_index(addon_dir, profile_name, cid, page_texts)
        _record_pdf_index_state(
            addon_dir,
            profile_name,
            cid,
            dest_path,
            page_texts,
        )
    except Exception:
        pass
    try:
        conn = get_connection(addon_dir, profile_name)
        with conn:
            conn.execute(
                "UPDATE content_items SET storage_key=?, updated_at=? "
                "WHERE kind='pdf' AND card_id=?",
                (f"pdfs/{media_filename}", int(time.time()), cid),
            )
    except Exception:
        pass
    return media_filename


def repair_pdf_card_filename(
    addon_dir: str,
    profile: str,
    col,
    card_id: int,
    *,
    missing_filename: str = "",
) -> str:
    """Repair a stale stored PDF filename when a unique local replacement exists."""
    cid = int(card_id)
    card = col.get_card(cid)
    if card is None:
        raise RuntimeError(t("backend_document_card_missing", kind="PDF"))

    note = col.get_note(card.nid)
    if note is None:
        raise RuntimeError(t("backend_document_note_missing", kind="PDF"))

    pdf_dir = Path(_paths.get_pdf_dir(addon_dir, profile))
    try:
        disk_files = sorted(
            {
                path.name
                for path in pdf_dir.iterdir()
                if path.is_file() and path.suffix.lower() == ".pdf"
            }
        )
    except OSError:
        return ""

    current_filename = os.path.basename(str(note["PDF_Filename"] or "").strip())
    if current_filename and (pdf_dir / current_filename).exists():
        return current_filename

    try:
        source_link = str(note[INCREMENTO_SOURCE_LINK_FIELD] or "").strip()
    except Exception:
        source_link = ""
    normalized_source_link = source_link.replace("\\", "/")
    source_filename = (
        os.path.basename(normalized_source_link)
        if normalized_source_link.startswith("pdfs/")
        else ""
    )

    candidate_filename = ""
    if source_filename and source_filename in disk_files:
        candidate_filename = source_filename

    if not candidate_filename:
        candidate_keys: list[str] = []
        for raw_name in (missing_filename, current_filename, source_filename):
            key = _pdf_filename_lookup_key(raw_name)
            if key and key not in candidate_keys:
                candidate_keys.append(key)

        try:
            title_key = _safe_pdf_stem(str(note["Title"] or "").strip(), fallback="").casefold()
        except Exception:
            title_key = ""
        if title_key and title_key not in candidate_keys:
            candidate_keys.append(title_key)

        if not candidate_keys:
            return ""

        matches = sorted(
            {
                disk_name
                for disk_name in disk_files
                if _pdf_filename_lookup_key(disk_name) in candidate_keys
            }
        )
        if len(matches) != 1:
            return ""
        candidate_filename = matches[0]

    owner_card_id = _find_exact_live_pdf_card_by_filename(col, candidate_filename)
    if owner_card_id is not None and owner_card_id != cid:
        return ""

    note["PDF_Filename"] = candidate_filename
    if not source_link or normalized_source_link.startswith("pdfs/"):
        try:
            note[INCREMENTO_SOURCE_LINK_FIELD] = f"pdfs/{candidate_filename}"
        except Exception:
            pass
    col.update_note(note)
    return sync_pdf_card_file_references(addon_dir, profile, col, cid)

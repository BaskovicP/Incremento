"""Local, profile-scoped bookmarks for the lookup browser."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .content_safety import normalize_external_http_url
from .paths import get_search_bookmarks_path

MAX_SEARCH_BOOKMARKS = 32
_MAX_FILE_BYTES = 512 * 1024


def _normalize_bookmarks(data: object) -> dict[str, str]:
    bookmarks: dict[str, str] = {}
    if not isinstance(data, dict):
        return bookmarks
    for url, title in data.items():
        if not isinstance(url, str) or "\\" in url or not isinstance(title, str):
            continue
        try:
            address = normalize_external_http_url(url)
        except ValueError:
            continue
        clean_title = " ".join(title.split()).encode("utf-8", "ignore").decode("utf-8")[:160]
        bookmarks.setdefault(address, clean_title)
        if len(bookmarks) == MAX_SEARCH_BOOKMARKS:
            break
    return bookmarks


def read_search_bookmarks(addon_dir: str, profile: str) -> dict[str, str]:
    path = get_search_bookmarks_path(addon_dir, profile)
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Invalid bookmark path.")
    try:
        with path.open("rb") as file:
            payload = file.read(_MAX_FILE_BYTES + 1)
    except FileNotFoundError:
        return {}
    if len(payload) > _MAX_FILE_BYTES:
        raise ValueError("Bookmark file is too large.")
    return _normalize_bookmarks(json.loads(payload))


def save_search_bookmarks(addon_dir: str, profile: str, bookmarks: dict[str, str]) -> None:
    path = get_search_bookmarks_path(addon_dir, profile)
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Invalid bookmark path.")
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(_normalize_bookmarks(bookmarks), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(payload) > _MAX_FILE_BYTES:
        raise ValueError("Bookmark file is too large.")
    temporary = None
    try:
        with NamedTemporaryFile(mode="wb", dir=path.parent, prefix=".search-bookmarks-",
                                suffix=".tmp", delete=False) as file:
            temporary = Path(file.name)
            file.write(payload)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

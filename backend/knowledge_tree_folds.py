"""Local fold choices for the Knowledge Tree and Mind Map."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

try:
    from .paths import get_knowledge_tree_folds_path
except ImportError:
    from paths import get_knowledge_tree_folds_path  # type: ignore


_MAX_FILE_BYTES = 4 * 1024 * 1024


def load_knowledge_tree_folds(addon_dir: str, profile: str) -> tuple[dict[int, bool], set[int]]:
    path = get_knowledge_tree_folds_path(addon_dir, profile)
    if path.is_symlink() or path.parent.is_symlink() or not path.is_file():
        return {}, set()
    try:
        with path.open("rb") as file:
            payload = file.read(_MAX_FILE_BYTES + 1)
        if len(payload) > _MAX_FILE_BYTES:
            return {}, set()
        data = json.loads(payload)
    except (OSError, ValueError, RecursionError):
        return {}, set()
    if not isinstance(data, dict):
        return {}, set()

    tree = data.get("tree")
    mind_map = data.get("mind_map")
    return (
        {int(key): expanded for key, expanded in tree.items()
         if key.isascii() and key.isdecimal() and len(key) <= 19 and type(expanded) is bool}
        if isinstance(tree, dict) else {},
        {card_id for card_id in mind_map if type(card_id) is int and 0 < card_id < 2**63}
        if isinstance(mind_map, list) else set(),
    )


def save_knowledge_tree_folds(
    addon_dir: str, profile: str, tree: dict[int, bool], mind_map: set[int],
) -> None:
    path = get_knowledge_tree_folds_path(addon_dir, profile)
    if path.is_symlink() or path.parent.is_symlink():
        raise OSError("Invalid tree fold state path")
    payload = json.dumps({"tree": tree, "mind_map": sorted(mind_map)}, separators=(",", ":")).encode()
    if len(payload) > _MAX_FILE_BYTES:
        raise OSError("Tree fold state is too large")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="wb", dir=path.parent, prefix=".knowledge-tree-folds-", suffix=".tmp", delete=False,
        ) as file:
            temporary = Path(file.name)
            file.write(payload)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

"""Local scheduler state for an existing Anki filtered deck."""

import json
import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

from .paths import get_session_checkpoint_path

_VERSION = 1
_MAX_BYTES = 16 * 1024 * 1024


def load_session_checkpoint(addon_dir: str, profile: str, deck_id: int) -> dict | None:
    path = get_session_checkpoint_path(addon_dir, profile, deck_id)
    if path.parent.is_symlink():
        raise ValueError("Invalid Incremento session checkpoint path.")
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Invalid Incremento session checkpoint file.")
        if info.st_size > _MAX_BYTES:
            raise ValueError("Incremento session checkpoint exceeds its storage limit.")
        with path.open("rb") as source:
            data = source.read(_MAX_BYTES + 1)
    except FileNotFoundError:
        return None
    if len(data) > _MAX_BYTES:
        raise ValueError("Incremento session checkpoint exceeds its storage limit.")
    checkpoint = json.loads(data)
    if not isinstance(checkpoint, dict) or checkpoint.get("version") != _VERSION:
        raise ValueError("Unsupported Incremento session checkpoint.")
    return checkpoint


def save_session_checkpoint(addon_dir: str, profile: str, deck_id: int, checkpoint: dict) -> None:
    data = json.dumps({**checkpoint, "version": _VERSION}, separators=(",", ":")).encode("utf-8")
    if len(data) > _MAX_BYTES:
        raise ValueError("Incremento session checkpoint exceeds its storage limit.")
    path = get_session_checkpoint_path(addon_dir, profile, deck_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.parent.is_symlink():
        raise ValueError("Invalid Incremento session checkpoint path.")
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as target:
            temporary = Path(target.name)
            target.write(data)
            target.flush()
            os.fsync(target.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

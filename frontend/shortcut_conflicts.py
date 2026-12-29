"""Pure keyboard-shortcut identity and conflict detection."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


_ALIASES = {
    "control": "ctrl",
    "ctl": "ctrl",
    "option": "alt",
    "command": "meta",
    "cmd": "meta",
}
_MODIFIER_ORDER = {"ctrl": 0, "alt": 1, "meta": 2, "shift": 3}
_DEFAULT_ALIASES = {
    **{f"reader_extract_field_{number}": (f"Meta+{number}",) for number in range(1, 5)},
    "reader_highlight_selection": ("Ctrl+H", "Meta+H"),
    "epub_text_smaller": ("Meta+-",),
    "epub_text_larger": ("Meta+=",),
    "writing_smaller_text": ("Meta+-",),
    "writing_larger_text": ("Meta+=",),
    "writing_bold": ("Alt+B", "Meta+B"),
    "writing_italic": ("Alt+I", "Meta+I"),
    "writing_insert_link": ("Meta+K",),
    "writing_preview_excerpt": ("Meta+J",),
    "search_current_document": ("Meta+F",),
}


@dataclass(frozen=True)
class ShortcutConflict:
    shortcut: str
    action_ids: tuple[str, ...]


def _normalize_chord(raw_chord: str) -> str:
    parts: list[str] = []
    for raw_part in str(raw_chord or "").split("+"):
        part = raw_part.strip().casefold()
        if not part:
            continue
        parts.append(_ALIASES.get(part, part))
    modifiers = sorted(
        {part for part in parts if part in _MODIFIER_ORDER},
        key=lambda part: _MODIFIER_ORDER[part],
    )
    keys = [part for part in parts if part not in _MODIFIER_ORDER]
    return "+".join((*modifiers, *keys))


def normalize_shortcut_identity(shortcut: str | None) -> str:
    chords = [
        _normalize_chord(chord)
        for chord in str(shortcut or "").split(",")
    ]
    return ",".join(chord for chord in chords if chord)


def shortcut_default_aliases(action_id: str, primary: str, default: str) -> tuple[str, ...]:
    if primary and normalize_shortcut_identity(primary) == normalize_shortcut_identity(default):
        return _DEFAULT_ALIASES.get(action_id, ())
    return ()


def find_shortcut_conflicts(
    shortcuts: Mapping[str, str] | None,
    *,
    aliases: Mapping[str, tuple[str, ...]] | None = None,
    include_prefixes: bool = False,
) -> list[ShortcutConflict]:
    by_shortcut: dict[str, list[str]] = {}
    for raw_action_id, raw_shortcut in dict(shortcuts or {}).items():
        action_id = str(raw_action_id or "").strip()
        if not action_id:
            continue
        sequences = (raw_shortcut, *(aliases or {}).get(action_id, ()))
        for identity in dict.fromkeys(map(normalize_shortcut_identity, sequences)):
            if identity:
                by_shortcut.setdefault(identity, []).append(action_id)
    if include_prefixes:
        for sequence, action_ids in tuple(by_shortcut.items()):
            chords = sequence.split(",")
            for length in range(1, len(chords)):
                prefix = ",".join(chords[:length])
                if prefix in by_shortcut:
                    by_shortcut[prefix] = list(dict.fromkeys((*by_shortcut[prefix], *action_ids)))
    return [
        ShortcutConflict(shortcut, tuple(action_ids))
        for shortcut, action_ids in sorted(by_shortcut.items())
        if len(action_ids) > 1
    ]

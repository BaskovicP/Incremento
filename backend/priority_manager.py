try:
    from .config_service import load_addon_config
    from .db import get_connection, write_topic_a_factors
except ImportError:
    from config_service import load_addon_config  # type: ignore
    from db import get_connection, write_topic_a_factors  # test environment (backend/ on sys.path)


_DEFAULT_PRIORITY_LOWER_IS_MORE_IMPORTANT = True
_DEFAULT_SHOW_PRIORITY_DIALOG_AFTER_ANSWER = False
_PRIORITY_LOOKUP_CHUNK = 900


def _resolved_config(config: dict | None = None) -> dict:
    if config is not None:
        return config or {}
    try:
        from aqt import mw

        addon_name = __name__.split(".")[0]
        return load_addon_config(mw.addonManager, addon_name)
    except Exception:
        return {}


def configured_priority_lower_is_more_important(config: dict | None = None) -> bool:
    """Return whether lower stored priority values should rank ahead of higher ones."""
    config = _resolved_config(config)
    return bool(
        (config or {}).get(
            "priority_lower_is_more_important",
            _DEFAULT_PRIORITY_LOWER_IS_MORE_IMPORTANT,
        )
    )


def configured_show_priority_dialog_after_answer(config: dict | None = None) -> bool:
    """Return whether answered cards should prompt for priority before advancing."""
    config = _resolved_config(config)
    return bool(
        (config or {}).get(
            "show_priority_dialog_after_answer",
            _DEFAULT_SHOW_PRIORITY_DIALOG_AFTER_ANSWER,
        )
    )


def get_priority(addon_dir: str, profile: str, card_id: int) -> float:
    """Return stored card priority (0.0–100.0). Default 50.0."""
    row = get_connection(addon_dir, profile).execute(
        "SELECT priority FROM priorities WHERE card_id = ?", (card_id,)
    ).fetchone()
    return row[0] if row else 50.0


def set_priority(
    addon_dir: str, profile: str, card_id: int, priority: float, *,
    a_factor: float | None = None, default_interval: float = 1,
) -> None:
    """Persist the priority and any edited topic factor in one transaction."""
    with get_connection(addon_dir, profile) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO priorities (card_id, priority) VALUES (?, ?)",
            (card_id, round(float(priority), 4)),
        )
        if a_factor is not None:
            write_topic_a_factors(conn, [(card_id, default_interval)], a_factor)


def get_priorities(addon_dir: str, profile: str, card_ids) -> dict[int, float]:
    ids = list(dict.fromkeys(int(cid) for cid in card_ids))
    result = {}
    conn = get_connection(addon_dir, profile)
    for start in range(0, len(ids), _PRIORITY_LOOKUP_CHUNK):
        chunk = ids[start:start + _PRIORITY_LOOKUP_CHUNK]
        marks = ",".join("?" for _ in chunk)
        result.update(conn.execute(f"SELECT card_id, priority FROM priorities WHERE card_id IN ({marks})", chunk))
    return result


def get_sort_priorities(addon_dir: str, profile: str, card_ids: list[int]) -> dict[int, float]:
    """Return sort keys for candidates. Dense lookups may include other keys."""
    if len(card_ids) > _PRIORITY_LOOKUP_CHUNK:
        # Many individual index probes cost more than a sequential read when
        # the table is comparable in size to the pool. Bound the size check
        # by the candidate count so a branch never scans a huge profile.
        conn = get_connection(addon_dir, profile)
        larger_table = conn.execute(
            "SELECT 1 FROM priorities LIMIT 1 OFFSET ?", (2 * len(card_ids),)
        ).fetchone()
        if larger_table is None:
            return get_all_priorities(addon_dir, profile)
    return get_priorities(addon_dir, profile, card_ids)


def set_priorities(addon_dir: str, profile: str, rows) -> None:
    normalized = [(int(cid), round(float(value), 4)) for cid, value in rows]
    if normalized:
        conn = get_connection(addon_dir, profile)
        with conn:
            conn.executemany("INSERT OR REPLACE INTO priorities(card_id,priority) VALUES (?,?)", normalized)


def invert_all_priorities(addon_dir: str, profile: str) -> int:
    """Invert all stored priorities for the profile using `100 - priority`.

    Returns the number of stored priority rows that were updated.
    """
    conn = get_connection(addon_dir, profile)
    rows = conn.execute("SELECT card_id, priority FROM priorities").fetchall()
    if not rows:
        return 0

    updates = []
    for card_id, priority in rows:
        try:
            value = float(priority)
        except Exception:
            value = 50.0
        inverted = max(0.0, min(100.0, round(100.0 - value, 4)))
        updates.append((inverted, int(card_id)))

    conn.executemany("UPDATE priorities SET priority = ? WHERE card_id = ?", updates)
    conn.commit()
    return len(updates)


def get_all_priorities(addon_dir: str, profile: str) -> dict[int, float]:
    """Return all stored priorities as {card_id: priority}. Useful for bulk scheduler reads."""
    rows = get_connection(addon_dir, profile).execute("SELECT card_id, priority FROM priorities")
    return dict(rows)

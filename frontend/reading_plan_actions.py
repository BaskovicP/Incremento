"""Shared reading-plan controls for the main PDF and EPUB readers."""

from aqt.utils import tooltip

try:
    from ..backend.config_service import set_reading_plan_book_complete
    from ..backend.i18n import t
    from ..backend.reading_plan import reading_plan_from_config
except ImportError:
    from config_service import set_reading_plan_book_complete
    from i18n import t
    from reading_plan import reading_plan_from_config


def reading_plan_action(config, profile: str, card_id: int | None, *, col=None) -> dict | None:
    plan = reading_plan_from_config(config, profile)
    if card_id not in plan.order:
        return None
    complete = card_id not in plan.completed_books((card_id,), col=col)
    label = t("reader_bookshelf_plan_mark_complete") if complete else t("reader_bookshelf_plan_reopen")
    return {"complete": complete, "label": label}


def apply_reading_plan_action(addon_manager, package: str, profile: str, card_id: int, *, complete: bool, col=None) -> None:
    try:
        changed = set_reading_plan_book_complete(addon_manager, package, profile, card_id, complete=complete, col=col)
    except Exception:
        tooltip(t("settings_save_failed"))
        return
    if changed is None:
        tooltip(t("reader_bookshelf_plan_changed"))
    elif changed:
        tooltip(t("reader_plan_complete_saved") if complete else t("reader_plan_unfinished_saved"))

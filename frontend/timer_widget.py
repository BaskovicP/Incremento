"""Focus timer widget and related session-state helpers.

All timer globals live here so __init__.py doesn't need to own them.
__init__.py imports the public API (build_timer_toolbar, on_timer_question_shown,
timer_on_card_answered) and accesses live state via the module reference.
"""

import os
from collections.abc import Callable
from datetime import date
from functools import partial

from aqt import mw
from aqt.qt import (QWidget, QGridLayout, QPushButton, QLabel, QTimer,
                    QDialog, QVBoxLayout, Qt, QToolBar, QSizePolicy,
                    QApplication, QAbstractButton, QMessageBox, qconnect)

try:
    from ..backend.i18n import t as _t, tn as _tn
except ImportError:
    from backend.i18n import t as _t, tn as _tn


try:
    from ..backend.config_service import load_addon_config
    from ..backend.study_focus import card_timer, reading_timer, study_clock
except ImportError:
    from config_service import load_addon_config  # type: ignore
    from backend.study_focus import card_timer, reading_timer, study_clock

# Addon root — same derivation used by learn_dialog.py and scheduler_config.py
_ADDON_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
)

# ── Timer session state ───────────────────────────────────────────────────────

_timer_running:        bool = False
_timer_duration_min:   int  = 30
_timer_cards_answered: int  = 0
_timer_pdf_pages:      set  = set()   # {(card_id, page)} unique pages seen since the last timer report
_timer_epub_pages:     set  = set()   # {(card_id, page)} unique EPUB pages seen since the last timer report
_timer_daily_logical_date: str = ""
_timer_daily_cards_answered: int = 0
_timer_daily_pdf_pages: set = set()    # {(card_id, page)} unique PDF pages seen today
_timer_daily_epub_pages: set = set()   # {(card_id, page)} unique EPUB pages seen today
_timer_toolbar               = None   # QToolBar instance, set by build_timer_toolbar
_timer_widget                = None   # _TimerWidget instance, set by build_timer_toolbar
_reading_page_callback       = None   # profile-aware persistence boundary registered by addon root
_reading_history_loader      = None   # bounded current-day read model registered by addon root

_DEFAULT_AUTO_TIMER_CARD_TYPES = {
    "pdf": True,
    "epub": True,
    "video": False,
    "web": False,
    "writing": False,
    "local_file": False,
}
_AUTO_TIMER_TYPE_NOTE_TYPES = {
    "pdf": {"Incremento PDF"},
    "epub": {"Incremento EPUB"},
    "video": {"Incremento Video"},
    "web": {"Incremento Web"},
    "writing": {"Incremento Writing"},
    "local_file": {"Incremento Local File"},
}
_DEFAULT_DAY_END_TIME = "04:00"


def _timer_running_set(val: bool) -> None:
    global _timer_running
    _timer_running = val


def _current_day_end_time() -> str:
    try:
        try:
            from ..backend.scheduler_config import load_scheduler_config
        except Exception:
            from scheduler_config import load_scheduler_config  # type: ignore
        cfg = load_scheduler_config()
        day_end_time = str(
            getattr(cfg, "day_end_time", _DEFAULT_DAY_END_TIME) or _DEFAULT_DAY_END_TIME
        ).strip()
    except Exception:
        day_end_time = _DEFAULT_DAY_END_TIME
    return day_end_time or _DEFAULT_DAY_END_TIME


def _current_timer_logical_date() -> str:
    try:
        try:
            from ..backend.statistics import _effective_date
        except Exception:
            from statistics import _effective_date  # type: ignore
        logical_date = str(_effective_date(_current_day_end_time()) or "").strip()
        return logical_date or date.today().isoformat()
    except Exception:
        return date.today().isoformat()


def reset_daily_activity_counters(logical_date: str | None = None) -> None:
    """Clear cumulative activity for today's timer report line."""
    global _timer_daily_logical_date, _timer_daily_cards_answered
    global _timer_daily_pdf_pages, _timer_daily_epub_pages
    _timer_daily_logical_date = str(logical_date or _current_timer_logical_date()).strip()
    _timer_daily_cards_answered = 0
    _timer_daily_pdf_pages = set()
    _timer_daily_epub_pages = set()


def _ensure_daily_activity_date() -> None:
    current = _current_timer_logical_date()
    if _timer_daily_logical_date != current:
        reset_daily_activity_counters(current)


def reset_activity_counters() -> None:
    """Clear card/page activity collected for the next timer report."""
    global _timer_cards_answered, _timer_pdf_pages, _timer_epub_pages
    _timer_cards_answered = 0
    _timer_pdf_pages = set()
    _timer_epub_pages = set()


def register_reading_page_callback(callback) -> None:
    """Register the profile-aware persistence boundary used by reader docks."""
    global _reading_page_callback
    _reading_page_callback = callback if callable(callback) else None


def register_reading_history_loader(callback) -> None:
    """Register the profile-aware loader used by the cumulative timer line."""
    global _reading_history_loader
    _reading_history_loader = callback if callable(callback) else None


def _persist_reading_page(kind: str, card_id: int, page: int) -> None:
    callback = _reading_page_callback
    if callback is None:
        return
    try:
        callback(kind, card_id, page, _current_day_end_time())
    except Exception:
        # Reader navigation and focus-timer behavior must survive a best-effort
        # supplemental statistics failure.
        return


def _persisted_daily_reading() -> dict:
    loader = _reading_history_loader
    if loader is None:
        return {"pdf_pages": 0, "epub_pages": 0, "pages": 0}
    try:
        raw = loader(_current_day_end_time())
    except Exception:
        raw = {}
    if not isinstance(raw, dict):
        raw = {}

    def clean(key: str) -> int:
        try:
            return max(0, int(raw.get(key, 0) or 0))
        except Exception:
            return 0

    pdf_pages = clean("pdf_pages")
    epub_pages = clean("epub_pages")
    return {
        "pdf_pages": pdf_pages,
        "epub_pages": epub_pages,
        "pages": pdf_pages + epub_pages,
    }


def record_card_answered() -> None:
    """Count an answered card only while a focus timer is actively running."""
    if not _timer_running or not study_clock.focused:
        return
    global _timer_cards_answered, _timer_daily_cards_answered
    _ensure_daily_activity_date()
    _timer_cards_answered += 1
    _timer_daily_cards_answered += 1


def record_pdf_page_read(card_id: int, page: int) -> None:
    """Persist a PDF page view; add it to timer counters while active."""
    if not study_clock.focused:
        return
    try:
        cid = int(card_id)
        pg = int(page)
    except Exception:
        return
    if cid <= 0 or pg <= 0:
        return
    _persist_reading_page("pdf", cid, pg)
    if not _timer_running:
        return
    _ensure_daily_activity_date()
    _timer_pdf_pages.add((cid, pg))
    _timer_daily_pdf_pages.add((cid, pg))


def record_epub_page_read(card_id: int, page_index: int) -> None:
    """Persist an EPUB page view; add it to timer counters while active."""
    if not study_clock.focused:
        return
    try:
        cid = int(card_id)
        pg = int(page_index) + 1
    except Exception:
        return
    if cid <= 0 or pg <= 0:
        return
    _persist_reading_page("epub", cid, pg)
    if not _timer_running:
        return
    _ensure_daily_activity_date()
    _timer_epub_pages.add((cid, pg))
    _timer_daily_epub_pages.add((cid, pg))


def begin_timer_session(duration_min: int) -> None:
    """Mark the current focus-timer run as active."""
    global _timer_running, _timer_duration_min
    _ensure_daily_activity_date()
    _timer_running = True
    _timer_duration_min = int(duration_min or 0)


def daily_activity_summary() -> dict:
    """Return cumulative timer-tracked activity for the current logical day."""
    _ensure_daily_activity_date()
    pdf_pages = set(_timer_daily_pdf_pages)
    epub_pages = set(_timer_daily_epub_pages)
    persisted = _persisted_daily_reading()
    pdf_count = max(len(pdf_pages), int(persisted["pdf_pages"]))
    epub_count = max(len(epub_pages), int(persisted["epub_pages"]))
    return {
        "logical_date": _timer_daily_logical_date,
        "cards": int(_timer_daily_cards_answered),
        "pdf_pages": pdf_count,
        "epub_pages": epub_count,
        "pages": pdf_count + epub_count,
    }


def _load_persisted_daily_reviewed_card_count() -> int:
    """Return the actual persisted Incremento daily reviewed-card total."""
    try:
        try:
            from ..backend.scheduler_config import load_scheduler_config
            from ..backend.statistics import StatsManager
            from ..backend.paths import get_active_profile as _active_profile
        except Exception:
            from scheduler_config import load_scheduler_config  # type: ignore
            from statistics import StatsManager  # type: ignore
            from paths import get_active_profile as _active_profile  # type: ignore

        cfg = load_scheduler_config()
        sm = StatsManager(_ADDON_DIR, _active_profile(), day_end_time=cfg.day_end_time)
        counts = sm.daily.get("type", {}) if isinstance(sm.daily, dict) else {}
        return sum(int(value or 0) for value in counts.values())
    except Exception:
        return 0


def _daily_activity_summary_for_report(cards: int, pdf_pages: set, epub_pages: set) -> dict:
    """Return daily totals for display, including the completed report as a floor."""
    daily = daily_activity_summary()
    daily_pdf_pages = set(_timer_daily_pdf_pages) | set(pdf_pages)
    daily_epub_pages = set(_timer_daily_epub_pages) | set(epub_pages)
    daily_cards = max(
        _load_persisted_daily_reviewed_card_count(),
        int(daily.get("cards", 0)),
        int(cards or 0),
    )
    return {
        "logical_date": daily.get("logical_date", _timer_daily_logical_date),
        "cards": daily_cards,
        "pdf_pages": max(len(daily_pdf_pages), int(daily.get("pdf_pages", 0))),
        "epub_pages": max(len(daily_epub_pages), int(daily.get("epub_pages", 0))),
        "pages": (
            max(len(daily_pdf_pages), int(daily.get("pdf_pages", 0)))
            + max(len(daily_epub_pages), int(daily.get("epub_pages", 0)))
        ),
    }


def _timer_run_summary_lines(cards: int, pdf_pages: set, epub_pages: set) -> list[str]:
    lines = [_tn("admin_timer_cards_reviewed", cards)]
    for kind, pages in (("PDF", pdf_pages), ("EPUB", epub_pages)):
        if not pages:
            continue
        books = len({card_id for card_id, _page in pages})
        lines.append(_t(
            "admin_timer_across",
            pages=_tn("admin_timer_media_pages_read", len(pages), kind=kind),
            books=_tn("admin_timer_books", books),
        ))
    if cards == 0 and not pdf_pages and not epub_pages:
        return [_t("admin_timer_empty")]
    return lines


def _today_summary_line(daily: dict) -> str:
    page_text = _tn("admin_timer_pages_read", int(daily["pages"]))
    breakdown = []
    for kind, key in (("PDF", "pdf_pages"), ("EPUB", "epub_pages")):
        count = int(daily.get(key, 0) or 0)
        if count:
            breakdown.append(_tn("admin_timer_media_pages", count, kind=kind))
    if breakdown:
        details = _t("admin_timer_and", first=breakdown[0], second=breakdown[1]) if len(breakdown) > 1 else breakdown[0]
        page_text = f"{page_text} ({details})"
    return _t("admin_timer_today_summary", pages=page_text, cards=_tn("admin_timer_cards_reviewed", int(daily["cards"])))


def _resolved_config(config: dict | None = None) -> dict:
    if config is not None:
        return config or {}
    try:
        addon_name = __name__.split(".")[0]
        return load_addon_config(mw.addonManager, addon_name)
    except Exception:
        return {}


def _normalize_tag_list(raw: list[str] | str | tuple[str, ...] | set[str] | None) -> list[str]:
    if isinstance(raw, str):
        parts = raw.replace("\n", ",").split(",")
    elif isinstance(raw, (list, tuple, set)):
        parts = list(raw)
    else:
        parts = []

    tags: list[str] = []
    seen: set[str] = set()
    for item in parts:
        tag = str(item or "").strip()
        if not tag:
            continue
        normalized = tag.lower()
        if normalized in seen:
            continue
        seen.add(normalized)
        tags.append(tag)
    return tags


def configured_auto_timer_enabled(config: dict | None = None) -> bool:
    return bool(_resolved_config(config).get("auto_timer_enabled", False))


def configured_auto_timer_card_types(config: dict | None = None) -> dict[str, bool]:
    raw = _resolved_config(config).get("auto_timer_card_types")
    resolved = dict(_DEFAULT_AUTO_TIMER_CARD_TYPES)
    if isinstance(raw, dict):
        for key in resolved:
            if key in raw:
                resolved[key] = bool(raw.get(key))
    return resolved


def configured_auto_timer_tags(config: dict | None = None) -> list[str]:
    return _normalize_tag_list(_resolved_config(config).get("auto_timer_tags"))


def configured_auto_timer_minutes(config: dict | None = None) -> int:
    raw = _resolved_config(config).get("auto_timer_minutes", 30)
    try:
        minutes = int(raw)
    except Exception:
        minutes = 30
    return max(1, min(1440, minutes))


def configured_timer_completion_beep_enabled(config: dict | None = None) -> bool:
    return bool(_resolved_config(config).get("timer_completion_beep", True))


def _card_note_type_name(card) -> str:
    try:
        note = card.note()
    except Exception:
        note = None

    if note is not None:
        try:
            note_type = note.note_type()
            if isinstance(note_type, dict):
                return str(note_type.get("name") or "").strip()
        except Exception:
            pass
        try:
            model = getattr(note, "_model", None)
            if isinstance(model, dict):
                return str(model.get("name") or "").strip()
        except Exception:
            pass

    try:
        note = mw.col.get_note(card.nid)
        model = mw.col.models.get(note.mid)
        if isinstance(model, dict):
            return str(model.get("name") or "").strip()
    except Exception:
        pass

    return ""


def _card_tags(card) -> set[str]:
    try:
        note = card.note()
    except Exception:
        note = None
    if note is None:
        try:
            note = mw.col.get_note(card.nid)
        except Exception:
            note = None
    if note is None:
        return set()
    try:
        return {
            str(tag or "").strip().lower()
            for tag in (getattr(note, "tags", None) or [])
            if str(tag or "").strip()
        }
    except Exception:
        return set()


def card_matches_auto_timer_config(card, config: dict | None = None) -> bool:
    if card is None:
        return False
    # One fresh snapshot per card, shared by all matching rules. Do not cache
    # across cards: accepted Settings changes must take effect immediately.
    config = _resolved_config(config)
    if not configured_auto_timer_enabled(config):
        return False

    enabled_types = configured_auto_timer_card_types(config)
    note_type_name = _card_note_type_name(card)
    for key, enabled in enabled_types.items():
        if enabled and note_type_name in _AUTO_TIMER_TYPE_NOTE_TYPES.get(key, set()):
            return True

    wanted_tags = {
        tag.lower()
        for tag in configured_auto_timer_tags(config)
        if str(tag or "").strip()
    }
    return bool(wanted_tags and (_card_tags(card) & wanted_tags))


def auto_start_timer_for_card(card) -> bool:
    """Start the toolbar timer for a matching card if it is currently idle."""
    if _timer_running or not card_matches_auto_timer_config(card):
        return False
    widget = _timer_widget
    if widget is None:
        return False
    try:
        widget.start_if_idle(configured_auto_timer_minutes())
        return True
    except Exception:
        return False


def play_timer_completion_tone() -> None:
    """Play a lightweight completion tone when the focus timer finishes."""
    if not configured_timer_completion_beep_enabled():
        return
    try:
        QApplication.beep()
    except Exception:
        pass


def finish_timer(widget) -> None:
    """Finalize timer state, play the completion tone, and show the summary."""
    widget._qt_timer.stop()
    widget._running = False
    widget._start_btn.setText(_t("admin_timer_start"))
    _timer_running_set(False)
    play_timer_completion_tone()
    QTimer.singleShot(0, show_timer_summary)


# ── Timer widget ──────────────────────────────────────────────────────────────

_CLOCK_STYLE = "font-weight: bold; font-family: monospace; qproperty-alignment: AlignCenter;"


def reset_reading_timer() -> None:
    reading_timer.reset()
    card_timer.stop()
    if _timer_widget is not None:
        _timer_widget.reading_display.dismiss_reminder()
        _timer_widget.reading_display.refresh()


def configure_card_timer(config: dict) -> None:
    card_timer.configure(config.get("card_reminder_seconds", 0), config.get("card_reminder_note_types", []))


def stop_card_timer() -> None:
    card_timer.stop()
    if _timer_widget is not None:
        _timer_widget.reading_display.dismiss_card_reminder()
        _timer_widget.reading_display.render_elapsed()


class _ReadingTimerDisplay(QLabel):
    def __init__(self, parent):
        super().__init__(parent)
        self._reminder = None
        self._card_reminder = False
        self.setStyleSheet(f"QLabel {{ {_CLOCK_STYLE} font-size: 15px; }}")
        self._refresh_timer = QTimer(self)
        self._refresh_timer.timeout.connect(self.refresh)
        self._refresh_timer.start(1000)
        self.refresh()

    @staticmethod
    def _format_elapsed(seconds: float) -> str:
        minutes, seconds = divmod(int(seconds), 60)
        hours, minutes = divmod(minutes, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def render_elapsed(self) -> None:
        elapsed = card_timer.elapsed
        if elapsed is None:
            elapsed = reading_timer.reading_seconds
        self.setText(_t("admin_reading_timer_elapsed", reading=self._format_elapsed(elapsed)))

    def refresh(self) -> None:
        self.render_elapsed()
        if self._reminder is not None:
            return
        seconds = card_timer.take_reminder()
        if seconds is not None:
            self._show_reminder(
                _t("settings_card_timer"), _t("admin_card_timer_reminder", seconds=seconds), card=True
            )
            return
        minutes = reading_timer.take_reminder()
        if minutes is not None:
            self._show_reminder(
                _t("settings_reading_timer"), _t("admin_reading_timer_reminder", minutes=minutes)
            )

    def _show_reminder(self, title: str, message: str, *, card: bool = False) -> None:
        reminder = QMessageBox(mw)
        reminder.setWindowModality(Qt.WindowModality.NonModal)
        reminder.setWindowTitle(title)
        reminder.setText(message)
        reminder.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        actions: dict[QAbstractButton, Callable[[], None]] = {}
        if card:
            reset_button = reminder.addButton(_t("admin_card_timer_reset"), QMessageBox.ButtonRole.ResetRole)
            actions[reset_button] = card_timer.reset_elapsed
            for minutes in (3, 5, 10):
                button = reminder.addButton(
                    _t("admin_card_timer_snooze", minutes=minutes), QMessageBox.ButtonRole.ActionRole
                )
                actions[button] = partial(card_timer.snooze_reminder, minutes)
            continue_button = reminder.addButton(_t("admin_session_continue"), QMessageBox.ButtonRole.AcceptRole)
            reminder.setDefaultButton(continue_button)
            reminder.setEscapeButton(continue_button)
        else:
            reminder.setStandardButtons(QMessageBox.StandardButton.Ok)
        reminder.finished.connect(lambda _result: self._reminder_finished(reminder, actions))
        self._reminder = reminder
        self._card_reminder = card
        reminder.show()

    def _reminder_finished(
        self, reminder: QMessageBox, actions: dict[QAbstractButton, Callable[[], None]]
    ) -> None:
        if reminder is not self._reminder:
            return
        self._reminder = None
        self._card_reminder = False
        action = actions.get(reminder.clickedButton())
        if action is not None:
            action()
            self.render_elapsed()

    def dismiss_card_reminder(self) -> None:
        if self._card_reminder:
            self.dismiss_reminder()

    def dismiss_reminder(self) -> None:
        if self._reminder is not None:
            reminder = self._reminder
            self._reminder = None
            self._card_reminder = False
            reminder.close()


class _TimerWidget(QWidget):
    """Compact focus timer embedded in the Anki toolbar (never overlaps cards)."""

    _PRESETS = [5, 10, 15, 25, 30, 45, 60]
    _NORMAL_SS = f"QLabel {{ {_CLOCK_STYLE} font-size: 18px; min-width: 72px; }}"
    _URGENT_SS = f"QLabel {{ {_CLOCK_STYLE} font-size: 18px; min-width: 72px; color: #ff4444; }}"
    _PRESET_SS = (
        "QPushButton { padding: 2px 7px; border-radius: 3px; }"
        " QPushButton:checked { color: #ff8c00; font-weight: bold; }"
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sel = 30
        self._rem = 30 * 60
        self._running = False
        self._qt_timer = QTimer(self)
        self._qt_timer.setInterval(1000)
        self._qt_timer.timeout.connect(self._tick)

        layout = QGridLayout(self)
        layout.setContentsMargins(10, 2, 10, 2)
        layout.setHorizontalSpacing(5)
        layout.setVerticalSpacing(1)

        self._preset_btns: dict[int, QPushButton] = {}
        for column, m in enumerate(self._PRESETS):
            b = QPushButton(str(m))
            b.setToolTip(_t("hover_timer_preset", minutes=m))
            b.setCheckable(True)
            b.setFixedHeight(22)
            b.setStyleSheet(self._PRESET_SS)
            b.clicked.connect(lambda _, mins=m: self._pick(mins))
            layout.addWidget(b, 0, column)
            self._preset_btns[m] = b

        clock_column = len(self._PRESETS)
        self._display = QLabel("30:00")
        self._display.setStyleSheet(self._NORMAL_SS)
        layout.addWidget(self._display, 0, clock_column)

        self._start_btn = QPushButton(_t("admin_timer_start"))
        self._start_btn.setFixedHeight(22)
        self._start_btn.clicked.connect(self._toggle)
        layout.addWidget(self._start_btn, 0, clock_column + 1)

        reset_btn = QPushButton("↺")
        reset_btn.setFixedHeight(22)
        reset_btn.setFixedWidth(26)
        reset_btn.setToolTip(_t("admin_timer_reset"))
        reset_btn.clicked.connect(self._reset)
        layout.addWidget(reset_btn, 0, clock_column + 2)

        self.reading_display = _ReadingTimerDisplay(self)
        layout.addWidget(self.reading_display, 1, clock_column)

        self._display.mouseDoubleClickEvent = lambda _: self._reset()
        self._pick(30, init=True)

    # ── helpers ───────────────────────────────────────────────────────────────

    def _fmt(self, s: int) -> str:
        return f"{s // 60:02d}:{s % 60:02d}"

    def _render(self) -> None:
        self._display.setText(self._fmt(self._rem))
        urgent = self._running and self._rem <= 60
        self._display.setStyleSheet(self._URGENT_SS if urgent else self._NORMAL_SS)

    def _pick(self, mins: int, init: bool = False) -> None:
        if self._running and not init:
            return
        self._sel = mins
        self._rem = mins * 60
        for m, b in self._preset_btns.items():
            b.setChecked(m == mins)
        self._render()

    # ── actions ───────────────────────────────────────────────────────────────

    def _toggle(self) -> None:
        if self._running:
            self._pause()
        else:
            self._start()

    def _start(self) -> None:
        if self._rem <= 0:
            self._rem = self._sel * 60
        self._running = True
        self._start_btn.setText(_t("admin_timer_pause"))
        self._render()
        self._begin_session()
        self._qt_timer.start()

    def start_if_idle(self, mins: int | None = None) -> None:
        if not self._running:
            if mins is not None:
                try:
                    self._pick(max(1, min(1440, int(mins))))
                except Exception:
                    pass
            self._start()

    def _pause(self) -> None:
        self._qt_timer.stop()
        self._running = False
        self._start_btn.setText(_t("admin_timer_resume"))
        self._render()
        _timer_running_set(False)

    def _reset(self) -> None:
        self._qt_timer.stop()
        self._running = False
        self._rem = self._sel * 60
        self._start_btn.setText(_t("admin_timer_start"))
        self._render()
        _timer_running_set(False)
        reset_activity_counters()

    def _tick(self) -> None:
        self._rem = max(0, self._rem - 1)
        self._render()
        if self._rem == 0:
            finish_timer(self)

    # ── session state helpers (write to module globals) ───────────────────────

    def _begin_session(self) -> None:
        begin_timer_session(self._sel)


# ── Summary dialog ────────────────────────────────────────────────────────────

def show_timer_summary() -> None:
    """Show the end-of-timer summary dialog."""
    _timer_running_set(False)
    dur   = _timer_duration_min
    cards = _timer_cards_answered
    pdf_pages = set(_timer_pdf_pages)
    epub_pages = set(_timer_epub_pages)
    daily = _daily_activity_summary_for_report(cards, pdf_pages, epub_pages)
    reset_activity_counters()

    dlg = QDialog(mw)
    dlg.setProperty("incrementoButtonHints", True)
    dlg.setWindowTitle(_t("admin_timer_complete"))
    dlg.setMinimumWidth(360)

    layout = QVBoxLayout(dlg)
    layout.setSpacing(12)
    layout.setContentsMargins(24, 24, 24, 20)

    title_lbl = QLabel(_t("admin_timer_duration", minutes=dur))
    title_lbl.setStyleSheet("font-size: 17px; font-weight: bold;")
    layout.addWidget(title_lbl)

    run_heading = QLabel(_t("admin_timer_this"))
    run_heading.setStyleSheet("font-size: 12px; font-weight: bold;")
    layout.addWidget(run_heading)

    for line in _timer_run_summary_lines(cards, pdf_pages, epub_pages):
        line_lbl = QLabel(line)
        line_lbl.setStyleSheet("font-size: 14px;")
        line_lbl.setWordWrap(True)
        layout.addWidget(line_lbl)

    layout.addSpacing(2)

    today_heading = QLabel(_t("admin_timer_today"))
    today_heading.setStyleSheet("font-size: 12px; font-weight: bold;")
    layout.addWidget(today_heading)

    today_lbl = QLabel(_today_summary_line(daily))
    today_lbl.setStyleSheet("font-size: 14px;")
    today_lbl.setWordWrap(True)
    layout.addWidget(today_lbl)

    layout.addSpacing(4)

    ok_btn = QPushButton(_t("admin_timer_done"))
    ok_btn.setStyleSheet(
        "QPushButton { background: #2979ff; color: white; border: none;"
        " padding: 9px; font-size: 14px; border-radius: 4px; }"
        " QPushButton:hover { background: #1565c0; }"
    )
    ok_btn.clicked.connect(dlg.accept)
    layout.addWidget(ok_btn)

    dlg.exec()


# ── Reviewer hooks ────────────────────────────────────────────────────────────

def on_timer_question_shown(card) -> None:
    """Start the card stopwatch and record the current PDF page."""
    if card is None:
        return
    if _timer_widget is not None:
        _timer_widget.reading_display.dismiss_card_reminder()
    card_timer.start(_card_note_type_name(card), focused=study_clock.has_focus)
    if _timer_widget is not None:
        _timer_widget.reading_display.render_elapsed()
    auto_start_timer_for_card(card)
    try:
        try:
            from ..backend.pdf_manager import PDF_NOTE_TYPE, get_page
            from ..backend.paths import get_active_profile as _active_profile
        except Exception:
            from pdf_manager import PDF_NOTE_TYPE, get_page
            from paths import get_active_profile as _active_profile
        note  = mw.col.get_note(card.nid)
        model = mw.col.models.get(note.mid)
        if model and model.get("name") == PDF_NOTE_TYPE:
            page = get_page(_ADDON_DIR, _active_profile(), card.id)
            record_pdf_page_read(card.id, page)
    except Exception:
        pass


def timer_on_card_answered(reviewer, card, ease: int) -> None:
    """Global hook: counts answered cards only while the timer is running."""
    stop_card_timer()
    record_card_answered()


# ── Toolbar construction ──────────────────────────────────────────────────────

def build_timer_toolbar(timer_toggle_action) -> None:
    """Create and dock the focus timer toolbar; restore saved visibility.

    Called from __init__.py via gui_hooks.main_window_did_init.
    timer_toggle_action is the QAction in the Incremento menu — passed in to
    avoid importing __init__ from here (which would be circular).
    """
    global _timer_toolbar, _timer_widget
    tb = QToolBar(_t("admin_timer_title"), mw)
    tb.setObjectName("incremento_timer_toolbar")
    tb.setMovable(False)
    tb.setFloatable(False)
    spacer = QWidget(tb)
    spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    tb.addWidget(spacer)
    _timer_widget = _TimerWidget(tb)
    tb.addWidget(_timer_widget)
    mw.addToolBar(Qt.ToolBarArea.TopToolBarArea, tb)
    _timer_toolbar = tb

    # Restore saved visibility and sync the menu action checkmark
    _addon_pkg = __name__.split(".")[0]   # "incremento"
    cfg = load_addon_config(mw.addonManager, _addon_pkg)
    reading_timer.set_reminder_minutes(cfg.get("reading_reminder_minutes", 0))
    configure_card_timer(cfg)
    visible = cfg.get("show_timer", True)
    tb.setVisible(visible)
    timer_toggle_action.setChecked(visible)

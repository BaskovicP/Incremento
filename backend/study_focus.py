"""Monotonic study time bounded by focus and inactivity."""

from collections.abc import Callable
from time import monotonic


STUDY_IDLE_SECONDS = 60.0


def review_time_limit(card) -> float:
    """Use Anki's deck limit when it is shorter than one minute."""
    try:
        native_limit = card.time_limit() / 1000.0
    except Exception:
        return STUDY_IDLE_SECONDS
    return min(STUDY_IDLE_SECONDS, max(0.0, native_limit))


class StudyClock:
    def __init__(self, now: Callable[[], float] = monotonic, *, focused: bool = True) -> None:
        self._now = now
        self._elapsed = 0.0
        start = now()
        self._active_since: float | None = start if focused else None
        self._idle_at = start + STUDY_IDLE_SECONDS

    @property
    def focused_since(self) -> float | None:
        return self._active_since if self._now() < self._idle_at else None

    @property
    def focused(self) -> bool:
        return self.focused_since is not None

    @property
    def has_focus(self) -> bool:
        """Report pane focus even when the clock is paused for inactivity."""
        return self._active_since is not None

    def set_focused(self, focused: bool) -> None:
        if focused == (self._active_since is not None):
            return
        now = self._now()
        self._elapsed = self._elapsed_at(now)
        self._active_since = now if focused else None
        self._idle_at = now + STUDY_IDLE_SECONDS

    def note_activity(self) -> None:
        if self._active_since is None:
            return
        now = self._now()
        if now >= self._idle_at:
            self._elapsed = self._elapsed_at(now)
            self._active_since = now
        self._idle_at = now + STUDY_IDLE_SECONDS

    def _elapsed_at(self, now: float) -> float:
        if self._active_since is None:
            return self._elapsed
        return self._elapsed + min(now, self._idle_at) - self._active_since

    def elapsed(self) -> float:
        return self._elapsed_at(self._now())


class ReadingTimer:
    """Track active document reading time for the open profile."""

    def __init__(self, now: Callable[[], float] = monotonic) -> None:
        self._now = now
        self._reminder_minutes = 0
        self.reset()

    def reset(self) -> None:
        self._reading = StudyClock(self._now, focused=False)
        self._reminder_baseline = 0.0

    def set_focused(self, focused: bool) -> None:
        self._reading.set_focused(focused)

    def note_activity(self) -> None:
        self._reading.note_activity()

    @property
    def reading_seconds(self) -> float:
        return self._reading.elapsed()

    def set_reminder_minutes(self, minutes: int) -> None:
        if self._reminder_minutes != minutes:
            self._reminder_minutes = minutes
            self._reminder_baseline = self.reading_seconds

    def take_reminder(self) -> int | None:
        if not self._reminder_minutes or not self._reading.has_focus:
            return None
        elapsed = self.reading_seconds
        if elapsed - self._reminder_baseline < 60 * self._reminder_minutes:
            return None
        self._reminder_baseline = elapsed
        return self._reminder_minutes


class CardTimer:
    """Track elapsed study time and the reminder for one reviewer presentation."""

    def __init__(self, now: Callable[[], float] = monotonic) -> None:
        self._now = now
        self._reminder_seconds = 0
        self._note_types: set[str] = set()
        self._clock: StudyClock | None = None
        self._note_type = ""
        self._reminded = False
        self._snoozed_until: float | None = None

    def configure(self, seconds: int, note_types: list[str]) -> None:
        self._reminder_seconds = seconds
        self._note_types = set(note_types)

    def start(self, note_type: str, *, focused: bool) -> None:
        self._clock = StudyClock(self._now, focused=focused)
        self._note_type = note_type
        self._reminded = False
        self._snoozed_until = None

    def stop(self) -> None:
        self._clock = None

    def reset_elapsed(self) -> None:
        if self._clock is not None:
            self.start(self._note_type, focused=self._clock.has_focus)

    def snooze_reminder(self, minutes: int) -> None:
        if self._clock is not None and self._reminded:
            self._snoozed_until = self._now() + minutes * 60
            self._reminded = False

    def set_focused(self, focused: bool) -> None:
        if self._clock is not None:
            self._clock.set_focused(focused)

    def note_activity(self) -> None:
        if self._clock is not None:
            self._clock.note_activity()

    @property
    def elapsed(self) -> float | None:
        return self._clock.elapsed() if self._clock is not None else None

    def take_reminder(self) -> int | None:
        if (
            self._clock is None
            or not self._clock.has_focus
            or self._reminded
            or not self._reminder_seconds
            or self._note_type not in self._note_types
        ):
            return None
        if self._snoozed_until is not None:
            if self._now() < self._snoozed_until:
                return None
        elif self._clock.elapsed() < self._reminder_seconds:
            return None
        self._snoozed_until = None
        self._reminded = True
        return self._reminder_seconds


study_clock = StudyClock()
video_study_clock = StudyClock()
reading_timer = ReadingTimer()
card_timer = CardTimer()

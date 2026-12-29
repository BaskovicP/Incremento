"""Monotonic clock that advances only while Anki has a focused window."""

from collections.abc import Callable
from time import monotonic


class StudyClock:
    def __init__(self, now: Callable[[], float] = monotonic) -> None:
        self._now = now
        self._elapsed = 0.0
        self.focused_since: float | None = now()

    @property
    def focused(self) -> bool:
        return self.focused_since is not None

    def set_focused(self, focused: bool) -> None:
        if focused == self.focused:
            return
        now = self._now()
        if self.focused_since is not None:
            self._elapsed += now - self.focused_since
        self.focused_since = now if focused else None

    def elapsed(self) -> float:
        if self.focused_since is None:
            return self._elapsed
        return self._elapsed + (self._now() - self.focused_since)


study_clock = StudyClock()

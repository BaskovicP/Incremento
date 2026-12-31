"""Elapsed study time and reading reminders use the same active-time rules."""

from backend.study_focus import ReadingTimer


def test_reading_clock_pauses_outside_reader_focus_and_excludes_idle_time():
    now = 0.0
    timer = ReadingTimer(lambda: now)
    now = 10
    timer.set_focused(True)
    now = 100
    timer.note_activity()
    now = 110
    timer.set_focused(False)
    now = 120

    assert timer.reading_seconds == 70


def test_reminder_repeats_after_active_reading_and_waits_for_reader_focus():
    now = 0.0
    timer = ReadingTimer(lambda: now)
    timer.set_reminder_minutes(1)
    now = 60
    assert timer.take_reminder() is None

    timer.set_focused(True)
    now = 90
    timer.set_focused(False)
    now = 300
    assert timer.take_reminder() is None
    timer.set_focused(True)
    now = 330
    assert timer.take_reminder() == 1
    assert timer.take_reminder() is None
    timer.note_activity()

    now = 395
    assert timer.take_reminder() == 1
    assert timer.take_reminder() is None


def test_changing_interval_restarts_reminder_and_profile_reset_clears_totals():
    now = 0.0
    timer = ReadingTimer(lambda: now)
    timer.set_focused(True)
    now = 50
    assert timer.take_reminder() is None
    timer.set_reminder_minutes(1)
    timer.note_activity()
    now = 105
    timer.set_reminder_minutes(1)
    timer.note_activity()
    assert timer.take_reminder() is None
    now = 110
    assert timer.take_reminder() == 1

    timer.reset()
    assert timer.reading_seconds == 0
    timer.set_focused(True)
    now = 170
    assert timer.take_reminder() == 1
    timer.set_reminder_minutes(0)
    timer.note_activity()
    now = 235
    assert timer.take_reminder() is None

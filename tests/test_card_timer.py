import pytest

from backend.study_focus import CardTimer


def test_card_timer_starts_on_each_question_and_pauses_when_unfocused():
    now = 0.0
    timer = CardTimer(lambda: now)
    timer.start("Basic", focused=True)
    now = 10
    timer.set_focused(False)
    now = 30
    assert timer.elapsed == 10
    timer.set_focused(True)
    now = 35
    assert timer.elapsed == 15
    timer.start("Basic", focused=True)
    assert timer.elapsed == 0
    now = 40
    assert timer.elapsed == 5
    timer.stop()
    assert timer.elapsed is None


def test_reminder_is_once_per_matching_card_and_waits_for_focus():
    now = 0.0
    timer = CardTimer(lambda: now)
    timer.configure(10, ["Incremento PDF"])
    timer.start("Basic", focused=True)
    now = 12
    assert timer.take_reminder() is None

    timer.start("Incremento PDF", focused=True)
    now = 23
    timer.set_focused(False)
    assert timer.take_reminder() is None
    timer.set_focused(True)
    assert timer.take_reminder() == 10
    assert timer.take_reminder() is None
    timer.start("Incremento PDF", focused=True)
    now = 33
    assert timer.take_reminder() == 10


def test_reset_restarts_current_card_reminder_without_counting_lost_focus():
    now = 0.0
    timer = CardTimer(lambda: now)
    timer.configure(10, ["Basic"])
    timer.start("Basic", focused=True)
    now = 10
    assert timer.take_reminder() == 10

    timer.set_focused(False)
    timer.reset_elapsed()
    now = 30
    assert timer.elapsed == 0
    assert timer.take_reminder() is None

    timer.set_focused(True)
    now = 40
    assert timer.take_reminder() == 10


@pytest.mark.parametrize("minutes", [3, 5, 10])
def test_snooze_delays_only_the_reminder_and_waits_for_card_focus(minutes):
    now = 0.0
    timer = CardTimer(lambda: now)
    timer.configure(10, ["Basic"])
    timer.start("Basic", focused=True)
    now = 10
    assert timer.take_reminder() == 10

    timer.snooze_reminder(minutes)
    assert timer.elapsed == 10
    now = 15
    assert timer.take_reminder() is None
    timer.set_focused(False)
    now = 9 + minutes * 60
    timer.set_focused(True)
    assert timer.take_reminder() is None
    timer.set_focused(False)
    now = 10 + minutes * 60
    assert timer.take_reminder() is None
    assert timer.elapsed == 15
    timer.set_focused(True)
    assert timer.take_reminder() == 10
    assert timer.take_reminder() is None


def test_next_card_starts_its_own_reminder_after_snooze():
    now = 0.0
    timer = CardTimer(lambda: now)
    timer.configure(10, ["Basic"])
    timer.start("Basic", focused=True)
    now = 10
    assert timer.take_reminder() == 10
    timer.snooze_reminder(10)

    timer.start("Basic", focused=True)
    now = 20
    assert timer.take_reminder() == 10

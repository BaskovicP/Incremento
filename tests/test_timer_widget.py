import pytest
import timer_widget

from backend.study_focus import StudyClock


class _FakeNote:
    def __init__(self, note_type_name="Basic", tags=None):
        self.tags = list(tags or [])
        self._note_type_name = note_type_name

    def note_type(self):
        return {"name": self._note_type_name}


class _FakeCard:
    def __init__(self, note_type_name="Basic", tags=None):
        self.id = 1
        self.nid = 10
        self._note = _FakeNote(note_type_name, tags)

    def note(self):
        return self._note


@pytest.fixture(autouse=True)
def _reset_timer_state(monkeypatch):
    monkeypatch.setattr(timer_widget, "study_clock", StudyClock(lambda: 0.0))
    timer_widget._timer_running = False
    timer_widget._timer_duration_min = 30
    timer_widget._timer_widget = None
    timer_widget.register_reading_page_callback(None)
    timer_widget.register_reading_history_loader(None)
    timer_widget.reset_activity_counters()
    timer_widget.reset_daily_activity_counters()


def test_card_answers_only_count_while_timer_is_running():
    timer_widget.timer_on_card_answered(None, object(), 3)
    timer_widget.timer_on_card_answered(None, object(), 3)

    assert timer_widget._timer_cards_answered == 0
    assert timer_widget.daily_activity_summary()["cards"] == 0

    timer_widget.begin_timer_session(25)
    timer_widget.timer_on_card_answered(None, object(), 3)
    timer_widget.timer_on_card_answered(None, object(), 3)

    assert timer_widget._timer_cards_answered == 2
    assert timer_widget.daily_activity_summary()["cards"] == 2


def test_pdf_pages_only_count_while_timer_is_running():
    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_pdf_page_read(10, 5)

    assert timer_widget._timer_pdf_pages == set()
    assert timer_widget.daily_activity_summary()["pdf_pages"] == 0

    timer_widget.begin_timer_session(25)
    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_pdf_page_read(10, 5)

    assert timer_widget._timer_pdf_pages == {(10, 4), (10, 5)}


def test_epub_pages_only_count_while_timer_is_running():
    timer_widget.record_epub_page_read(10, 0)
    timer_widget.record_epub_page_read(10, 0)
    timer_widget.record_epub_page_read(10, 2)

    assert timer_widget._timer_epub_pages == set()
    assert timer_widget.daily_activity_summary()["epub_pages"] == 0

    timer_widget.begin_timer_session(25)
    timer_widget.record_epub_page_read(10, 0)
    timer_widget.record_epub_page_read(10, 0)
    timer_widget.record_epub_page_read(10, 2)

    assert timer_widget._timer_epub_pages == {(10, 1), (10, 3)}


def test_reader_pages_persist_even_when_focus_timer_is_not_running():
    calls = []
    timer_widget.register_reading_page_callback(
        lambda kind, card_id, page, day_end: calls.append(
            (kind, card_id, page, day_end)
        )
    )

    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_epub_page_read(20, 1)

    assert calls == [
        ("pdf", 10, 4, timer_widget._current_day_end_time()),
        ("epub", 20, 2, timer_widget._current_day_end_time()),
    ]
    assert timer_widget._timer_pdf_pages == set()
    assert timer_widget._timer_epub_pages == set()


def test_background_pages_and_answers_do_not_enter_activity_counters():
    clock = timer_widget.study_clock
    persisted = []
    timer_widget.register_reading_page_callback(lambda kind, cid, page, _cutoff: persisted.append((kind, cid, page)))
    timer_widget.begin_timer_session(25)

    clock.set_focused(False)
    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_epub_page_read(20, 1)
    timer_widget.record_card_answered()

    clock.set_focused(True)
    timer_widget.record_pdf_page_read(10, 5)
    timer_widget.record_epub_page_read(20, 2)
    timer_widget.record_card_answered()

    assert persisted == [("pdf", 10, 5), ("epub", 20, 3)]
    daily = timer_widget.daily_activity_summary()
    assert (daily["pdf_pages"], daily["epub_pages"], daily["cards"]) == (1, 1, 1)


def test_timer_run_starts_without_pre_timer_activity():
    timer_widget.record_card_answered()
    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_epub_page_read(20, 1)

    timer_widget.begin_timer_session(25)

    assert timer_widget._timer_running is True
    assert timer_widget._timer_duration_min == 25
    assert timer_widget._timer_cards_answered == 0
    assert timer_widget._timer_pdf_pages == set()
    assert timer_widget._timer_epub_pages == set()

    timer_widget.record_card_answered()
    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_epub_page_read(20, 1)

    assert timer_widget._timer_cards_answered == 1
    assert timer_widget._timer_pdf_pages == {(10, 4)}
    assert timer_widget._timer_epub_pages == {(20, 2)}


def test_timer_summary_clears_activity_after_capturing_counts():
    timer_widget.begin_timer_session(25)
    timer_widget.record_card_answered()
    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_epub_page_read(20, 1)

    timer_widget.show_timer_summary()

    assert timer_widget._timer_running is False
    assert timer_widget._timer_cards_answered == 0
    assert timer_widget._timer_pdf_pages == set()
    assert timer_widget._timer_epub_pages == set()


def test_daily_activity_accumulates_across_timer_reports(monkeypatch):
    monkeypatch.setattr(timer_widget, "_current_timer_logical_date", lambda: "2026-04-23")
    timer_widget.reset_daily_activity_counters()

    timer_widget.begin_timer_session(25)
    timer_widget.record_card_answered()
    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_epub_page_read(20, 1)

    timer_widget.show_timer_summary()

    assert timer_widget.daily_activity_summary() == {
        "logical_date": "2026-04-23",
        "cards": 1,
        "pdf_pages": 1,
        "epub_pages": 1,
        "pages": 2,
    }

    timer_widget.begin_timer_session(25)
    timer_widget.record_card_answered()
    timer_widget.record_pdf_page_read(10, 5)

    assert timer_widget.daily_activity_summary() == {
        "logical_date": "2026-04-23",
        "cards": 2,
        "pdf_pages": 2,
        "epub_pages": 1,
        "pages": 3,
    }


def test_daily_activity_resets_on_logical_day_change(monkeypatch):
    logical_date = {"value": "2026-04-23"}
    monkeypatch.setattr(timer_widget, "_current_timer_logical_date", lambda: logical_date["value"])
    timer_widget.reset_daily_activity_counters()

    timer_widget.begin_timer_session(25)
    timer_widget.record_card_answered()
    logical_date["value"] = "2026-04-24"
    timer_widget.record_card_answered()

    summary = timer_widget.daily_activity_summary()
    assert summary["logical_date"] == "2026-04-24"
    assert summary["cards"] == 1


def test_timer_run_summary_lines_are_scoped_to_completed_timer():
    lines = timer_widget._timer_run_summary_lines(
        1,
        {(10, 4), (10, 5)},
        {(20, 1)},
    )

    assert lines == [
        "<b>1</b> card reviewed",
        "<b>2</b> PDF pages read across 1 book",
        "<b>1</b> EPUB page read across 1 book",
    ]


def test_today_summary_line_is_clearly_cumulative():
    line = timer_widget._today_summary_line({"pages": 6, "cards": 1})

    assert line == "<b>6</b> pages read and <b>1</b> card reviewed so far today."


def test_today_summary_line_shows_reader_breakdown():
    line = timer_widget._today_summary_line(
        {"pages": 5, "pdf_pages": 1, "epub_pages": 4, "cards": 0}
    )

    assert line == (
        "<b>5</b> pages read (<b>1</b> PDF page and <b>4</b> EPUB pages) "
        "and <b>0</b> cards reviewed so far today."
    )


def test_report_display_daily_summary_cannot_be_less_than_report(monkeypatch):
    logical_date = {"value": "2026-04-23"}
    monkeypatch.setattr(timer_widget, "_current_timer_logical_date", lambda: logical_date["value"])
    timer_widget.reset_daily_activity_counters()

    timer_widget.begin_timer_session(25)
    timer_widget.record_card_answered()
    timer_widget.record_pdf_page_read(10, 4)
    timer_widget.record_epub_page_read(20, 1)

    logical_date["value"] = "2026-04-24"
    daily = timer_widget._daily_activity_summary_for_report(
        1,
        {(10, 4)},
        {(20, 2)},
    )

    assert daily == {
        "logical_date": "2026-04-24",
        "cards": 1,
        "pdf_pages": 1,
        "epub_pages": 1,
        "pages": 2,
    }


def test_report_display_daily_summary_uses_persisted_daily_card_total(monkeypatch):
    monkeypatch.setattr(timer_widget, "_load_persisted_daily_reviewed_card_count", lambda: 6)
    timer_widget.reset_daily_activity_counters("2026-04-23")
    timer_widget.begin_timer_session(25)

    timer_widget.record_card_answered()

    daily = timer_widget._daily_activity_summary_for_report(1, set(), set())

    assert daily["cards"] == 6


def test_report_display_daily_summary_uses_persisted_reading_totals(monkeypatch):
    monkeypatch.setattr(timer_widget, "_load_persisted_daily_reviewed_card_count", lambda: 0)
    timer_widget.register_reading_history_loader(
        lambda _day_end: {"pdf_pages": 4, "epub_pages": 3, "pages": 7}
    )
    timer_widget.reset_daily_activity_counters("2026-04-23")

    daily = timer_widget._daily_activity_summary_for_report(0, set(), set())

    assert daily["pdf_pages"] == 4
    assert daily["epub_pages"] == 3
    assert daily["pages"] == 7


def test_auto_timer_config_defaults_to_disabled_with_pdf_and_epub_selected():
    assert timer_widget.configured_auto_timer_enabled({}) is False
    assert timer_widget.configured_auto_timer_minutes({}) == 30
    assert timer_widget.configured_timer_completion_beep_enabled({}) is True
    assert timer_widget.configured_auto_timer_card_types({}) == {
        "pdf": True,
        "epub": True,
        "video": False,
        "web": False,
        "writing": False,
        "local_file": False,
    }


def test_auto_timer_matches_enabled_card_type():
    cfg = {
        "auto_timer_enabled": True,
        "auto_timer_card_types": {"pdf": True, "epub": False},
        "auto_timer_tags": [],
    }
    card = _FakeCard("Incremento PDF")

    assert timer_widget.card_matches_auto_timer_config(card, cfg) is True


def test_auto_timer_respects_disabled_card_type():
    cfg = {
        "auto_timer_enabled": True,
        "auto_timer_card_types": {"pdf": False, "epub": False},
        "auto_timer_tags": [],
    }
    card = _FakeCard("Incremento PDF")

    assert timer_widget.card_matches_auto_timer_config(card, cfg) is False


def test_auto_timer_matches_tags_for_other_card_types():
    cfg = {
        "auto_timer_enabled": True,
        "auto_timer_card_types": {
            "pdf": False,
            "epub": False,
            "video": False,
            "web": False,
            "writing": False,
            "local_file": False,
        },
        "auto_timer_tags": "focus, reading",
    }
    card = _FakeCard("Basic", tags=["Reading"])

    assert timer_widget.card_matches_auto_timer_config(card, cfg) is True


def test_auto_timer_starts_idle_toolbar_widget_for_matching_card():
    class _FakeTimerWidget:
        def __init__(self):
            self.started = False
            self.started_minutes = None

        def start_if_idle(self, mins=None):
            self.started = True
            self.started_minutes = mins

    fake_widget = _FakeTimerWidget()
    timer_widget._timer_widget = fake_widget
    card = _FakeCard("Incremento EPUB")

    with_config = {
        "auto_timer_enabled": True,
        "auto_timer_card_types": {"epub": True},
        "auto_timer_minutes": 45,
    }

    original_config = timer_widget.configured_auto_timer_minutes
    original = timer_widget.card_matches_auto_timer_config
    timer_widget.card_matches_auto_timer_config = lambda c: original(c, with_config)
    timer_widget.configured_auto_timer_minutes = lambda config=None: original_config(with_config)
    try:
        assert timer_widget.auto_start_timer_for_card(card) is True
    finally:
        timer_widget.card_matches_auto_timer_config = original
        timer_widget.configured_auto_timer_minutes = original_config

    assert fake_widget.started is True
    assert fake_widget.started_minutes == 45


def test_timer_completion_plays_tone_and_shows_summary(monkeypatch):
    class _FakeQtTimer:
        def __init__(self):
            self.stopped = False

        def stop(self):
            self.stopped = True

    class _FakeButton:
        def __init__(self):
            self.text = None

        def setText(self, text):
            self.text = text

    class _FakeTimerWidget:
        def __init__(self):
            self._rem = 1
            self._running = True
            self._qt_timer = _FakeQtTimer()
            self._start_btn = _FakeButton()
            self.rendered = 0

        def _render(self):
            self.rendered += 1

    fake_widget = _FakeTimerWidget()
    calls = []

    monkeypatch.setattr(timer_widget, "_timer_running_set", lambda running: calls.append(("running", running)))
    monkeypatch.setattr(timer_widget, "play_timer_completion_tone", lambda: calls.append(("tone", None)))
    monkeypatch.setattr(timer_widget, "show_timer_summary", lambda: calls.append(("summary", None)))
    monkeypatch.setattr(
        timer_widget.QTimer,
        "singleShot",
        staticmethod(lambda _delay, callback: callback()),
    )

    timer_widget.finish_timer(fake_widget)

    assert fake_widget._qt_timer.stopped is True
    assert fake_widget._running is False
    assert fake_widget._start_btn.text == "▶  Start"
    assert calls == [("running", False), ("tone", None), ("summary", None)]


def test_timer_completion_tone_respects_disabled_setting(monkeypatch):
    beeps = []
    monkeypatch.setattr(timer_widget, "configured_timer_completion_beep_enabled", lambda config=None: False)
    monkeypatch.setattr(timer_widget.QApplication, "beep", staticmethod(lambda: beeps.append(True)))

    timer_widget.play_timer_completion_tone()

    assert beeps == []


def test_auto_timer_matching_reads_one_fresh_config_snapshot_per_card(monkeypatch):
    configs = [
        {'auto_timer_enabled': True, 'auto_timer_tags': ['focus'],
         'auto_timer_card_types': {'pdf': False, 'epub': False}},
        {'auto_timer_enabled': False},
    ]
    reads = []
    def load(*_args):
        reads.append(True)
        return configs[0]
    monkeypatch.setattr(timer_widget, 'load_addon_config', load)
    card = _FakeCard('Basic', tags=['focus'])
    assert timer_widget.card_matches_auto_timer_config(card) is True
    assert len(reads) == 1
    configs.pop(0)
    assert timer_widget.card_matches_auto_timer_config(card) is False
    assert len(reads) == 2

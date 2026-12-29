from copy import deepcopy
from importlib import import_module
import sys
from types import SimpleNamespace

import pytest


@pytest.fixture
def readers(monkeypatch):
    if "session" not in sys.modules:
        monkeypatch.setitem(sys.modules, "session", import_module("backend.session"))
    return SimpleNamespace(epub=import_module("epub_dock"), pdf=import_module("pdf_dock"))


@pytest.fixture
def plan_config():
    saved = {
        "bookshelf_reading_plan_by_profile": {
            "A": {"order": [42, 43], "completed": []},
            "B": {"order": [42, 55], "completed": []},
        },
        "bookshelf_reading_queue_by_profile": {"A": [43, 42]},
    }
    return saved, SimpleNamespace(
        getConfig=lambda *_: deepcopy(saved),
        writeConfig=lambda _, values: saved.update(deepcopy(values)),
    )


def test_pdf_plan_completion_ignores_stale_reader_and_profile(monkeypatch, plan_config, readers):
    pdf_dock = readers.pdf
    saved, manager = plan_config
    collection = SimpleNamespace(sched=SimpleNamespace(
        suspend_cards=lambda *_: pytest.fail("Plan completion must not suspend an Anki card.")))
    profile, visible = ["A"], [True]
    page = SimpleNamespace(_bridge_nonce="current", _bridge_card_id=42, _bridge_profile="A")
    old_page = SimpleNamespace(_bridge_nonce="old", _bridge_card_id=42, _bridge_profile="A")
    monkeypatch.setattr(pdf_dock, "mw", SimpleNamespace(addonManager=manager, col=collection))
    monkeypatch.setattr(pdf_dock, "_active_profile", lambda: profile[0])
    monkeypatch.setattr(pdf_dock, "_current_pdf_card_id", 42)
    monkeypatch.setattr(pdf_dock, "_pdf_dock", SimpleNamespace(
        _view=SimpleNamespace(page=lambda: page), isVisible=lambda: visible[0]))
    monkeypatch.setattr(pdf_dock, "refresh_pdf_reading_queue", lambda: None)

    def send(source, nonce, cid=42, value="1"):
        pdf_dock._dispatch_pdf_bridge_message(
            source, f"{pdf_dock._PYCMD_BRIDGE}{nonce}:incremento_pdf_plan_completion:{cid}:{value}"
        )

    send(page, "wrong")
    send(old_page, "old")
    send(page, "current", cid=43)
    send(page, "current", value="yes")
    profile[0] = "B"
    send(page, "current")
    profile[0] = "A"
    visible[0] = False
    send(page, "current")
    plans = saved["bookshelf_reading_plan_by_profile"]
    assert plans["A"]["completed"] == plans["B"]["completed"] == []

    visible[0] = True
    send(page, "current")
    send(page, "current")
    assert saved["bookshelf_reading_plan_by_profile"]["A"]["completed"] == [42]
    assert saved["bookshelf_reading_plan_by_profile"]["B"]["completed"] == []
    assert saved["bookshelf_reading_queue_by_profile"] == {"A": [43, 42]}

    send(page, "current", value="0")
    assert saved["bookshelf_reading_plan_by_profile"]["A"]["completed"] == []


def test_epub_plan_button_completes_book_without_changing_reading_position(monkeypatch, plan_config, readers):
    epub_dock = readers.epub
    saved, manager = plan_config
    profile = ["A"]
    dock = SimpleNamespace(isVisible=lambda: True, _view=SimpleNamespace())
    button_state = {}
    dock._plan_complete_btn = SimpleNamespace(
        setVisible=lambda value: button_state.update(visible=value),
        setText=lambda value: button_state.update(text=value),
        setAccessibleName=lambda value: None,
    )
    dock._finished_status = SimpleNamespace(setVisible=lambda value: button_state.update(legacy=value))
    monkeypatch.setattr(epub_dock, "mw", SimpleNamespace(addonManager=manager))
    monkeypatch.setattr(epub_dock, "_epub_dock", dock)
    monkeypatch.setattr(epub_dock, "_active_profile", lambda: profile[0])
    monkeypatch.setattr(epub_dock, "_current_epub_card_id", 42)
    monkeypatch.setattr(epub_dock, "set_epub_progress", lambda *args, **kwargs: pytest.fail(
        "Plan completion must not change EPUB page coverage."
    ))

    epub_dock.refresh_epub_reading_queue()
    assert button_state == {"visible": True, "text": "Mark complete", "legacy": False}
    profile[0] = "B"
    epub_dock._toggle_epub_plan_completion()
    assert saved["bookshelf_reading_plan_by_profile"]["B"]["completed"] == []

    profile[0] = "A"
    epub_dock._toggle_epub_plan_completion()
    assert saved["bookshelf_reading_plan_by_profile"]["A"]["completed"] == [42]
    assert button_state["text"] == "Mark unfinished"
    epub_dock._toggle_epub_plan_completion()
    assert saved["bookshelf_reading_plan_by_profile"]["A"]["completed"] == []

    monkeypatch.setattr(epub_dock, "_current_epub_card_id", 99)
    epub_dock.refresh_epub_reading_queue()
    assert not button_state["visible"] and button_state["legacy"]
    epub_dock._toggle_epub_plan_completion()
    assert saved["bookshelf_reading_plan_by_profile"]["A"]["completed"] == []

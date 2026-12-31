import importlib.util
import inspect
import os
import sys
from types import SimpleNamespace
import types

import pytest


def _dummy_class(name):
    return type(name, (), {"__init__": lambda self, *args, **kwargs: None})


_qt_module = types.ModuleType("aqt.qt")
for _name in (
    "QDialog", "QDialogButtonBox", "QVBoxLayout", "QHBoxLayout", "QFormLayout",
    "QLabel", "QSlider", "QCheckBox", "QComboBox", "QCompleter", "QPushButton", "QWidget",
    "QTimeEdit", "QTime", "QSpinBox", "QLineEdit", "QMessageBox", "QFileDialog",
    "QFrame", "QInputDialog", "QScrollArea", "QObject", "QEvent",
    "QGraphicsOpacityEffect", "QSplitter", "QTextBrowser", "QListWidget", "QTableWidget",
    "QTableWidgetItem", "QHeaderView", "QTimer", "QColor", "QPainter", "QPalette", "QRectF",
):
    setattr(_qt_module, _name, _dummy_class(_name))

_qt_module.QMessageBox.StandardButton = SimpleNamespace(Yes=1, No=2)
_qt_module.QMessageBox.Icon = SimpleNamespace(Question=1)
_qt_module.QMessageBox.button = lambda _self, _which: SimpleNamespace(setText=lambda _text: None)
_qt_module.QMessageBox.exec = lambda _self: _qt_module.QMessageBox.StandardButton.No
_qt_module.QMessageBox.warning = staticmethod(lambda *args, **kwargs: None)
_qt_module.QMessageBox.question = staticmethod(lambda *args, **kwargs: _qt_module.QMessageBox.StandardButton.No)
_qt_module.QInputDialog.getText = staticmethod(lambda *args, **kwargs: ("", False))
_qt_module.qconnect = lambda *args, **kwargs: None
_qt_module.Qt = SimpleNamespace(
    Orientation=SimpleNamespace(Horizontal=1),
    AlignmentFlag=SimpleNamespace(AlignCenter=0),
    ItemDataRole=SimpleNamespace(UserRole=0),
    FocusPolicy=SimpleNamespace(NoFocus=0),
)

_utils_module = types.ModuleType("aqt.utils")
_utils_module.showInfo = lambda *args, **kwargs: None
_utils_module.tooltip = lambda *args, **kwargs: None

_aqt_module = types.ModuleType("aqt")
_aqt_module.mw = SimpleNamespace(addonManager=None, col=None)
_aqt_module.qt = _qt_module

_original_modules = {
    name: sys.modules.get(name)
    for name in ("aqt", "aqt.qt", "aqt.utils")
}
sys.modules["aqt"] = _aqt_module
sys.modules["aqt.qt"] = _qt_module
sys.modules["aqt.utils"] = _utils_module


_SPEC = importlib.util.spec_from_file_location(
    "_incremento_learn_dialog",
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "learn_dialog.py")),
)
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules["_incremento_learn_dialog"] = _MOD
try:
    _SPEC.loader.exec_module(_MOD)
finally:
    for _name, _original in _original_modules.items():
        if _original is None:
            sys.modules.pop(_name, None)
        else:
            sys.modules[_name] = _original

_normalize_selected_scheduler_profile = _MOD._normalize_selected_scheduler_profile
_initial_scheduler_dialog_state = _MOD._initial_scheduler_dialog_state
_write_named_scheduler_profile = _MOD._write_named_scheduler_profile
_rename_named_scheduler_profile = _MOD._rename_named_scheduler_profile
SchedulerConfigDialog = _MOD.SchedulerConfigDialog


def test_session_count_projection_classifies_each_pool_once_and_reuses_it_for_tags(monkeypatch):
    from threading import Event
    calls = []
    classifier = object()
    col = SimpleNamespace(find_cards=lambda query: calls.append(query) or [1, 3, 9])
    monkeypatch.setattr(_MOD._card_utils, "get_all_topic_cards", lambda **kw: calls.append(kw) or [1, 2])
    monkeypatch.setattr(_MOD._card_utils, "get_all_item_cards", lambda **kw: calls.append(kw) or [3, 4])
    monkeypatch.setattr(_MOD._card_utils, "clear_topic_item_cache", lambda: None)
    result = _MOD._session_count_snapshot(
        col, topics_filter="topic-filter", items_filter="item-filter", ready="ready",
        tags=["tag-one", "tag-one"], content_queries={}, classifier=classifier, cancel=Event(),
    )
    assert result == {"topics": 2, "items": 2, "tags": {"tag-one": (1, 1)}, "content": {}}
    assert len(calls) == 3
    assert calls[0]["col"] is col and calls[0]["topic_classifier"] is classifier
    assert calls[1]["col"] is col and calls[1]["topic_classifier"] is classifier


def test_session_count_typing_invalidates_immediately_and_only_starts_timer():
    calls = []
    dialog = object.__new__(SchedulerConfigDialog)
    dialog._mix_preview_closed = False
    dialog._counts_query = SimpleNamespace(invalidate=lambda: calls.append("invalidate"))
    dialog._counts_timer = SimpleNamespace(start=lambda: calls.append("timer"))
    dialog._counts_lbl = SimpleNamespace(setText=lambda text: calls.append(text))
    dialog._refresh_counts()
    dialog._refresh_counts()
    assert calls == ["invalidate", "…", "timer"] * 2


def test_croatian_live_preview_translates_labels_and_preserves_escaped_content(monkeypatch):
    from backend.i18n import Translator
    translator = Translator('hr')
    monkeypatch.setattr(_MOD, 't', translator.t)
    monkeypatch.setattr(_MOD, 'tn', translator.tn)
    html = []
    dialog = object.__new__(_MOD._LiveSchedulerPreviewDialog)
    dialog._preview = SimpleNamespace(setHtml=html.append)
    entry = {'title': '<Document>', 'card_id': 42, 'card_type': 'pdf',
             'mode': 'priority', 'tag': 'EnglishTag', 'tags': 'EnglishTag',
             'fields': [('User field', '<script>alert(1)</script>')],
             'selection_stage': 'ordered_priority', 'priority_order': 2,
             'pdf_filename': 'user.pdf', 'pdf_exists': True, 'pdf_page': 3,
             'pdf_read_page': 2,
             'pdf_limit_status': {'pages_used': 1, 'daily_page_limit': 10,
                                  'pages_remaining': 9, 'enforcement_mode': 'soft_lock',
                                  'enforcement_label': 'Soft Lock'}}

    dialog._show_entry(entry)

    assert 'ID kartice:' in html[0]
    assert 'Vrsta:' in html[0] and 'Prioritet' in html[0]
    assert 'Trenutačna stranica:' in html[0] and 'Soft Lock' not in html[0]
    assert '&lt;Document&gt;' in html[0] and '&lt;script&gt;' in html[0]
    assert 'EnglishTag' in html[0] and 'User field' in html[0]
    assert entry['card_type'] == 'pdf' and entry['mode'] == 'priority'


def test_chinese_live_preview_summary_translates_metadata_not_user_tag(monkeypatch):
    from backend.i18n import Translator
    translator = Translator('zh-Hans')
    monkeypatch.setattr(_MOD, 't', translator.t)
    monkeypatch.setattr(_MOD, 'tn', translator.tn)
    text = []
    dialog = object.__new__(_MOD._LiveSchedulerPreviewDialog)
    dialog._summary_lbl = SimpleNamespace(setText=text.append)
    dialog._update_summary([42], {42: {'card_type': 'topics', 'mode': 'priority',
                                      'tag': 'EnglishTag'}}, 2)
    assert '主题' in text[0] and '优先级' in text[0]
    assert 'EnglishTag' in text[0] and 'Scheduled' not in text[0]


def test_live_preview_summary_uses_the_same_content_groups_as_the_estimate_table(monkeypatch):
    from backend.i18n import Translator
    monkeypatch.setattr(_MOD, 't', Translator('en').t)
    summary = []
    dialog = object.__new__(_MOD._LiveSchedulerPreviewDialog)
    dialog._summary_lbl = SimpleNamespace(setText=summary.append)
    metadata = {
        1: {'card_type': 'pdf'}, 2: {'card_type': 'epub', 'study_kind': 'items'},
        3: {'card_type': 'topics'}, 4: {'card_type': 'items'},
    }

    dialog._update_summary(list(metadata), metadata, 500)

    assert 'Documents (Topics): 1' in summary[0]
    assert 'Other Topics: 1' in summary[0]
    assert 'Items: 2' in summary[0]


def test_branch_scope_label_uses_croatian_plural_without_changing_user_title(monkeypatch):
    from backend.i18n import Translator
    translator = Translator('hr')
    monkeypatch.setattr(_MOD, 't', translator.t)
    monkeypatch.setattr(_MOD, 'tn', translator.tn)
    dialog = object.__new__(SchedulerConfigDialog)
    dialog._branch_scope = {'root_title': 'English title', 'card_ids': [1, 2, 3]}
    assert dialog._branch_scope_label() == 'English title · 3 kartice u podstablu'


def test_heatmap_localizes_synthetic_other_without_renaming_real_other_tag(monkeypatch):
    from backend.i18n import Translator
    monkeypatch.setattr(_MOD, 't', Translator('hr').t)
    items, notes = {}, []
    monkeypatch.setattr(_MOD, 'QTableWidgetItem', lambda text: SimpleNamespace(
        text=text, setTextAlignment=lambda value: None))
    monkeypatch.setattr(_MOD, 'Qt', SimpleNamespace(AlignmentFlag=SimpleNamespace(AlignRight=1, AlignVCenter=2)))
    dialog = object.__new__(SchedulerConfigDialog)
    dialog._tag_content_table = SimpleNamespace(setRowCount=lambda value: None,
                                                setItem=lambda row, col, item: items.update({(row, col): item.text}))
    dialog._tag_content_note_lbl = SimpleNamespace(setText=notes.append)
    dialog._linked_rows = [{'tag': 'Other'}]
    dialog._set_heatmap_cell = lambda *args: None
    dialog._update_tag_content_heatmap(
        selected_ids=[1, 2], picked_meta={
            1: {'card_type': 'pdf', 'tag': 'Other'},
            2: {'card_type': 'pdf', 'tag': _MOD.NO_TAGS_KEY}})
    assert items[(0, 0)] == 'Ukupno'
    assert items[(1, 0)] == 'Other' and items[(2, 0)] == 'Ostalo'
    assert items[(1, 4)] == '1' and items[(2, 4)] == '1'
    assert 'Ćelije' in notes[0]


def test_heatmap_adds_localized_column_totals_row(monkeypatch):
    from backend.i18n import Translator

    monkeypatch.setattr(_MOD, 't', Translator('hr').t)
    items, row_counts = {}, []
    monkeypatch.setattr(_MOD, 'QTableWidgetItem', lambda text: SimpleNamespace(
        text=text, setTextAlignment=lambda value: None))
    monkeypatch.setattr(
        _MOD,
        'Qt',
        SimpleNamespace(
            AlignmentFlag=SimpleNamespace(AlignRight=1, AlignVCenter=2)
        ),
    )
    dialog = object.__new__(SchedulerConfigDialog)
    dialog._tag_content_table = SimpleNamespace(
        setRowCount=row_counts.append,
        setItem=lambda row, col, item: items.update({(row, col): item.text}),
    )
    dialog._tag_content_note_lbl = SimpleNamespace(setText=lambda _text: None)
    dialog._linked_rows = [{'tag': 'law'}, {'tag': 'data'}]

    def _capture_heatmap_cell(table, row, col, count, _content_total):
        table.setItem(row, col, SimpleNamespace(text=str(count)))

    dialog._set_heatmap_cell = _capture_heatmap_cell
    picked_meta = {
        cid: {'card_type': kind, 'tag': 'law' if cid % 4 == 0 else 'data'}
        for kind, ids in [('pdf', range(1, 5)), ('topics', range(5, 13)), ('items', range(13, 25))]
        for cid in ids
    }
    dialog._update_tag_content_heatmap(
        selected_ids=list(picked_meta), picked_meta=picked_meta,
    )

    assert row_counts == [4]  # Total, both configured tags, and the Other bucket.
    assert items[(0, 0)] == 'Ukupno'
    assert [items[(0, col)] for col in range(1, 5)] == ['4', '8', '12', '24']


def _availability_preview_dialog(monkeypatch, target=500):
    """Keep collection operations deferred while exercising the visible summary."""
    from backend.i18n import Translator

    monkeypatch.setattr(_MOD, 't', Translator('en').t)
    monkeypatch.setattr(_MOD, '_active_profile', lambda: 'PreviewProfile')
    monkeypatch.setattr(_MOD, 'QTableWidgetItem', lambda text: SimpleNamespace(
        text=text, setTextAlignment=lambda value: None))
    monkeypatch.setattr(_MOD, 'Qt', SimpleNamespace(
        AlignmentFlag=SimpleNamespace(AlignRight=1, AlignVCenter=2)))
    monkeypatch.setattr(_MOD, 'load_addon_config', lambda *_args: {})
    monkeypatch.setattr(_MOD, 'mw', SimpleNamespace(addonManager=object(), col=object()))
    monkeypatch.setattr(_MOD._card_utils, 'resolve_topic_card_classifier',
                        lambda *_args, **_kwargs: 'classifier')
    labels = {}
    items = {}
    row_counts = []
    requests = []
    timer_starts = []
    dialog = object.__new__(SchedulerConfigDialog)
    for name in ('_expected_mix_lbl', '_expected_counts_lbl',
                 '_tag_content_title_lbl', '_tag_content_note_lbl'):
        setattr(dialog, name, SimpleNamespace(
            setText=lambda value, key=name: labels.update({key: value})))
    dialog._tag_content_table = SimpleNamespace(
        setRowCount=row_counts.append,
        setItem=lambda row, col, item: items.update({(row, col): item.text}))
    dialog._set_heatmap_cell = lambda table, row, col, count, total: table.setItem(
        row, col, SimpleNamespace(text=str(count)))
    dialog._count_spin = _FakeValueWidget(target)
    dialog._topics_slider = _FakeValueWidget(54)
    dialog._pdf_slider = _FakeValueWidget(100)
    dialog._random_slider = _FakeValueWidget(15)
    dialog._linked_rows = [
        {'tag': 'blockchain', 'slider': _FakeValueWidget(100)},
        {'tag': _MOD.NO_TAGS_KEY, 'slider': _FakeValueWidget(0)},
    ]
    dialog._live_preview_dialog = None
    dialog._selected_profile_name = None
    dialog._profiles = {}
    dialog._live_preview_cache = None
    dialog._live_preview_signature = None
    dialog._live_preview_entries = None
    dialog._preview_details_requested = False
    dialog._selection_signature = lambda: 'same-settings'
    dialog._mix_preview_ready = True
    dialog._mix_preview_closed = False
    dialog._mix_preview_running = False
    dialog._mix_preview_generation = 0
    dialog._funnel = SimpleNamespace(set_on_changed=lambda callback: None)
    dialog._mix_preview_timer = SimpleNamespace(
        start=lambda: timer_starts.append(True), stop=lambda: None)
    dialog._preview_refresh_timer = SimpleNamespace(stop=lambda: None)
    dialog._counts_timer = SimpleNamespace(stop=lambda: None)
    dialog._counts_query = SimpleNamespace(close=lambda: None)
    dialog._pdf_targets_query = SimpleNamespace(close=lambda: None)
    dialog._branch_scope = {'root_card_id': 1, 'card_ids': [1, 2]}
    dialog.to_config = lambda: SimpleNamespace(session_card_count=target)
    monkeypatch.setattr(_MOD, '_run_session_preview_query',
                        lambda **kwargs: requests.append(kwargs), raising=False)
    return dialog, labels, items, row_counts, requests, timer_starts


def _preview_selection(selected_ids, picked_meta):
    return {
        'selected_ids': selected_ids, 'picked_meta': picked_meta,
        'session_counts': {}, 'session_time': {}, 'picker_snapshot': None,
    }


def _preview_response(selected_ids, picked_meta):
    return {'selection': _preview_selection(selected_ids, picked_meta), 'entries': None}


def test_500_card_target_shows_only_20_selected_cards_in_summary_and_heatmap(monkeypatch):
    dialog, labels, items, row_counts, requests, timer_starts = _availability_preview_dialog(monkeypatch)
    selected_ids = list(range(1, 21))
    picked_meta = {cid: {'card_type': 'topics' if cid <= 7 else 'items',
                         'tag': 'blockchain'} for cid in selected_ids}
    calls = []

    def select(cfg, addon_dir, **kwargs):
        calls.append((cfg.session_card_count, kwargs))
        return _preview_selection(selected_ids, picked_meta)

    monkeypatch.setattr(_MOD, 'select_session_cards', select)
    dialog._refresh_expected_mix_preview()
    # A target is never presented as an available count, including while loading.
    assert labels['_expected_counts_lbl'] == '…'
    assert row_counts[-1] == 0
    dialog._schedule_live_preview_refresh()
    assert timer_starts
    assert not calls, 'Collection selection must wait for the background operation'
    dialog._refresh_available_mix()
    assert len(requests) == 1
    collection = _MOD.mw.col
    result = requests[0]['op'](collection)
    requests[0]['success'](result)

    assert calls == [(500, {'col': collection, 'profile': 'PreviewProfile',
                            'branch_scope': {'root_card_id': 1, 'card_ids': [1, 2]},
                            'topic_classifier': 'classifier', 'session_deck_name': 'Incremento Session',
                            'reading_plan': _MOD.reading_plan_from_config({}, 'PreviewProfile')})]
    assert '20 / 500' in labels['_expected_counts_lbl']
    assert 'Limited by current availability' in labels['_expected_counts_lbl']
    assert [items[(0, col)] for col in range(1, 5)] == ['0', '7', '13', '20']
    assert items[(1, 4)] == '20'
    assert dialog._count_spin.value() == 500


@pytest.mark.parametrize('selected_count', [0, 1, 500])
def test_available_mix_renders_empty_single_and_full_sessions(monkeypatch, selected_count):
    dialog, labels, items, _rows, requests, _starts = _availability_preview_dialog(monkeypatch)
    dialog._refresh_available_mix()
    ids = list(range(selected_count))
    requests[0]['success'](_preview_response(ids, {cid: {'card_type': 'items'} for cid in ids}))

    assert f'{selected_count} / 500' in labels['_expected_counts_lbl']
    assert ('Limited by current availability' in labels['_expected_counts_lbl']) == (selected_count < 500)
    assert [items[(0, col)] for col in range(1, 5)] == ['0', '0', str(selected_count), str(selected_count)]


def test_available_mix_explains_the_next_books_prerequisite(monkeypatch):
    dialog, labels, _items, _rows, requests, _starts = _availability_preview_dialog(monkeypatch)
    config = {'bookshelf_reading_plan_by_profile': {'PreviewProfile': {'order': [11, 12]}}}
    monkeypatch.setattr(_MOD, 'load_addon_config', lambda *_args: config)
    books = {11: {'Title': '<b>First book</b>'}, 12: {'Title': 'Second book'}}
    collection = SimpleNamespace(get_card=lambda cid: SimpleNamespace(note=lambda: books[cid]))
    monkeypatch.setattr(_MOD.mw, 'col', collection)

    def select(_cfg, _addon_dir, **kwargs):
        assert kwargs['reading_plan'].order == (11, 12)
        return SimpleNamespace(
            selected_ids=[11],
            picked_meta={11: {'card_type': 'pdf'}},
            stats=SimpleNamespace(session={}, session_time={}),
            picker_snapshot=None,
            reading_plan_pending=(11, 12),
        )

    monkeypatch.setattr(_MOD, 'select_session_cards', select)
    dialog._refresh_available_mix()
    request = requests[0]
    request['success'](request['op'](collection))

    assert labels['_expected_counts_lbl'].endswith(
        'Second book is waiting for First book in the reading plan.'
    )


def test_available_heatmap_keeps_document_items_out_of_document_topic_column(monkeypatch):
    dialog, _labels, items, *_rest = _availability_preview_dialog(monkeypatch)
    picked_meta = {
        1: {'card_type': 'pdf', 'tag': 'blockchain'},
        2: {'card_type': 'epub', 'tag': 'blockchain'},
        3: {'card_type': 'pdf', 'study_kind': 'items', 'tag': 'blockchain'},
        4: {'card_type': 'epub', 'study_kind': 'items'},
        5: {'card_type': 'youtube'},
        6: {'card_type': 'topics'},
    }
    dialog._update_tag_content_heatmap(list(picked_meta), picked_meta)

    assert [items[(0, col)] for col in range(1, 5)] == ['2', '2', '2', '6']
    assert [items[(1, col)] for col in range(1, 5)] == ['2', '0', '1', '3']
    assert [items[(2, col)] for col in range(1, 5)] == ['0', '2', '1', '3']


def test_available_mix_discards_old_results_and_coalesces_changes_during_selection(monkeypatch):
    dialog, labels, items, _rows, requests, timer_starts = _availability_preview_dialog(monkeypatch)
    dialog._schedule_live_preview_refresh()
    dialog._refresh_available_mix()
    dialog._schedule_live_preview_refresh()
    dialog._schedule_live_preview_refresh()
    dialog._refresh_available_mix()
    assert len(requests) == 1
    requests[0]['success'](_preview_response([1], {1: {'card_type': 'items'}}))
    assert labels['_expected_counts_lbl'] == '…'
    assert not items
    assert len(timer_starts) == 4  # Three edits, then one replacement query.

    dialog._refresh_available_mix()
    assert len(requests) == 2
    requests[1]['success'](_preview_response([2, 3], {cid: {'card_type': 'topics'} for cid in [2, 3]}))
    assert '2 / 500' in labels['_expected_counts_lbl']
    assert items[(0, 4)] == '2'


@pytest.mark.parametrize('stale_reason', ['profile-switch', 'dialog-close'])
@pytest.mark.parametrize('outcome', ['success', 'failure'])
def test_available_mix_callbacks_are_harmless_after_profile_switch_or_close(monkeypatch, stale_reason, outcome):
    dialog, labels, items, _rows, requests, _starts = _availability_preview_dialog(monkeypatch)
    dialog._schedule_live_preview_refresh()
    dialog._refresh_available_mix()
    if stale_reason == 'profile-switch':
        monkeypatch.setattr(_MOD, '_active_profile', lambda: 'AnotherProfile')
    else:
        dialog._stop_mix_preview()
    if outcome == 'success':
        requests[0]['success'](_preview_response([1], {1: {'card_type': 'topics'}}))
    else:
        requests[0]['failure'](RuntimeError('query failed'))

    assert labels['_expected_counts_lbl'] == '…'
    assert not items


def test_failed_available_mix_does_not_present_target_as_available(monkeypatch):
    dialog, labels, items, _rows, requests, _starts = _availability_preview_dialog(monkeypatch)
    dialog._schedule_live_preview_refresh()
    dialog._refresh_available_mix()
    requests[0]['failure'](RuntimeError('query failed'))

    assert labels['_expected_counts_lbl'] == 'Unavailable'
    assert not items
    assert not dialog._mix_preview_running


@pytest.mark.parametrize('stale_reason', ['profile-switch', 'dialog-close', 'collection-replaced'])
def test_queued_available_mix_drops_stale_work_before_reading_collection(monkeypatch, stale_reason):
    dialog, _labels, _items, _rows, requests, _starts = _availability_preview_dialog(monkeypatch)
    calls = []
    def select(*args, **kwargs):
        calls.append(kwargs)
        return SimpleNamespace(selected_ids=[], picked_meta={})
    monkeypatch.setattr(_MOD, 'select_session_cards', select)
    dialog._refresh_available_mix()
    if stale_reason == 'profile-switch':
        monkeypatch.setattr(_MOD, '_active_profile', lambda: 'AnotherProfile')
    elif stale_reason == 'dialog-close':
        dialog._stop_mix_preview()
    else:
        monkeypatch.setattr(_MOD.mw, 'col', object())

    requests[0]['op'](_MOD.mw.col)
    assert not calls, 'A queued preview must not inspect a different or closed profile'


def test_available_mix_uses_non_modal_collection_query(monkeypatch):
    submitted = []

    class Query:
        def __init__(self, **kwargs):
            submitted.append(kwargs)

        def failure(self, callback):
            submitted[-1]['failure'] = callback
            return self

        def run_in_background(self):
            submitted[-1]['background'] = True

    monkeypatch.setitem(sys.modules, 'aqt.operations', SimpleNamespace(QueryOp=Query))
    callbacks = dict(parent=object(), op=object(), success=object(), failure=object())
    _MOD._run_session_preview_query(**callbacks)
    assert submitted == [{**callbacks, 'background': True}]


def test_normal_start_reuses_current_preview_instead_of_drawing_a_new_sample(monkeypatch):
    dialog, _labels, _items, _rows, _requests, _starts = _availability_preview_dialog(monkeypatch)
    dialog._selection_signature = lambda: 'same-settings'
    dialog._use_live_preview_enabled = False
    result = SimpleNamespace(
        selected_ids=[101, 102],
        picked_meta={101: {'card_type': 'topics'}, 102: {'card_type': 'items'}},
        stats=SimpleNamespace(session={'type': {'topics': 1, 'items': 1}}, session_time={}),
        picker_snapshot=SimpleNamespace(selected_ids=[101, 102]),
    )
    dialog._cache_live_preview_result(result)

    preview = dialog.get_preview_override()

    assert preview is not None, 'Normal start must preserve the displayed sample too'
    assert preview['selected_ids'] == [101, 102]
    preview['selected_ids'].clear()
    assert dialog.get_preview_override()['selected_ids'] == [101, 102]


def test_session_debug_translates_enums_and_preserves_note_content(monkeypatch):
    import ast
    from pathlib import Path
    from backend.i18n import Translator
    translator = Translator('hr')
    monkeypatch.setattr(_MOD, 't', translator.t)
    path = Path(__file__).resolve().parents[1] / 'frontend/session_launcher.py'
    tree = ast.parse(path.read_text())
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                    and node.name == '_show_scheduled_debug')
    output = []
    dialog = SimpleNamespace(setWindowTitle=lambda value: None, resize=lambda *args: None,
                             accept=lambda: None, exec=lambda: None, setProperty=lambda *_: None)
    layout = SimpleNamespace(addWidget=lambda value: None)
    edit = SimpleNamespace(setReadOnly=lambda value: None, setFontFamily=lambda value: None,
                           setPlainText=output.append)
    button = SimpleNamespace(clicked=SimpleNamespace(connect=lambda value: None))
    namespace = {'_t': translator.t, 'session_type_label': _MOD.session_type_label,
                 'session_mode_label': _MOD.session_mode_label,
                 'QDialog': lambda parent: dialog, 'QVBoxLayout': lambda parent: layout,
                 'QTextEdit': lambda: edit, 'QPushButton': lambda label: button,
                 'mw': SimpleNamespace(col=SimpleNamespace(get_card=lambda cid: SimpleNamespace(nid=1),
                     get_note=lambda nid: SimpleNamespace(fields=['User English content'])))}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), 'exec'), namespace)
    meta = {1: {'card_type': 'topics', 'mode': 'priority', 'tag': 'EnglishTag'}}
    namespace['_show_scheduled_debug']([1], meta, None)
    assert 'Teme' in output[0] and 'Prioritet' in output[0]
    assert 'EnglishTag' in output[0] and 'User English content' in output[0]
    assert meta[1]['card_type'] == 'topics'


class _NaturallySizedButton:
    def __init__(self, width: int):
        self._width = width
        self.minimum_width = None

    def sizeHint(self):
        return SimpleNamespace(width=lambda: self._width)

    def setMinimumWidth(self, width: int) -> None:
        self.minimum_width = width


def test_preset_action_buttons_use_theme_aware_natural_widths():
    button = _NaturallySizedButton(84)

    _MOD._keep_button_label_readable(button)

    assert button.minimum_width == 84
    setup_source = inspect.getsource(SchedulerConfigDialog._setup_ui)
    assert setup_source.count("_keep_button_label_readable(") == 5
    profile_source = setup_source.split("# -- Profiles --", 1)[1].split(
        "# ── 1. Session size", 1
    )[0]
    assert "setFixedWidth" not in profile_source


def test_session_uses_settings_cutoff_even_with_legacy_preset_widgets(monkeypatch):
    monkeypatch.setattr(
        _MOD,
        "load_addon_config",
        lambda *_args: {"day_end_time": "02:15", "dialog": {"day_end_time": "06:00"}},
    )
    dialog = SimpleNamespace(_day_end_preset=SimpleNamespace(currentData=lambda: "06:00"))

    assert SchedulerConfigDialog._get_day_end_time(dialog) == "02:15"


def test_session_presets_do_not_save_shared_cutoff():
    dialog = _build_dialog_for_state_tests()

    assert "day_end_time" not in dialog._build_current_dict()


def test_session_dialog_help_and_confirmation_copy_use_shipped_locales():
    from backend.i18n import Translator

    hr = Translator("hr")
    zh = Translator("zh-Hans")

    assert hr.t("session_delete_today_title") == "Izbriši današnje podatke"
    assert "strogo" in hr.t("session_funnel_help").lower()
    assert hr.t("session_lock_all_tags") == "Zaključaj sve oznake"
    assert hr.t("session_unlock_all_tags") == "Otključaj sve oznake"
    assert zh.t("session_export_statistics_title") == "导出统计数据"
    assert "PDF" in zh.t("session_content_pdf_help")
    assert zh.t("session_lock_all_tags") == "锁定所有标签"
    assert zh.t("session_unlock_all_tags") == "解锁所有标签"


def test_statistics_export_uses_history_aware_snapshot(tmp_path, monkeypatch):
    output_path = tmp_path / "stats.json"
    calls = []
    snapshot = {
        "history": {
            "daily": [
                {
                    "date": "2026-04-23",
                    "counts": {"type": {"topics": 1}, "tags": {}, "mode": {}},
                    "seconds": {"type": {}, "tags": {}},
                    "reading": {"pdf_pages": 2, "epub_pages": 0, "pages": 2},
                }
            ]
        }
    }
    monkeypatch.setattr(
        _MOD,
        "export_stats_data",
        lambda addon_dir, profile, day_end_time: calls.append(
            (addon_dir, profile, day_end_time)
        ) or snapshot,
        raising=False,
    )
    monkeypatch.setattr(
        _MOD,
        "load_stats",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("history-aware export must be used")
        ),
        raising=False,
    )
    monkeypatch.setattr(_MOD, "_active_profile", lambda: "TestProfile")
    monkeypatch.setattr(
        _MOD.QFileDialog,
        "getSaveFileName",
        staticmethod(lambda *_args, **_kwargs: (str(output_path), "JSON")),
        raising=False,
    )
    monkeypatch.setattr(_MOD, "showInfo", lambda *_args, **_kwargs: None)
    dialog = SimpleNamespace(_get_day_end_time=lambda: "03:00")

    SchedulerConfigDialog._export_json(dialog)

    assert calls == [(_MOD._ADDON_DIR, "TestProfile", "03:00")]
    assert __import__("json").loads(output_path.read_text(encoding="utf-8")) == snapshot


def test_delete_today_uses_the_dialog_logical_day_boundary(monkeypatch):
    calls = []
    monkeypatch.setattr(
        _MOD,
        "delete_daily_stats",
        lambda addon_dir, profile, day_end_time: calls.append(
            (addon_dir, profile, day_end_time)
        ),
    )
    monkeypatch.setattr(_MOD, "_active_profile", lambda: "TestProfile")
    monkeypatch.setattr(_MOD.mw, "col", object())
    monkeypatch.setattr(_MOD, "showInfo", lambda *_args, **_kwargs: None)
    dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
    dialog._confirm = lambda *_args: True
    dialog._get_day_end_time = lambda: "05:30"

    SchedulerConfigDialog._delete_daily(dialog)

    assert calls == [(_MOD._ADDON_DIR, "TestProfile", "05:30")]


@pytest.mark.parametrize("handler,backend", [
    ("_delete_daily", "delete_daily_stats"),
    ("_delete_lifetime", "delete_lifetime_stats"),
    ("_delete_all", "delete_all_stats"),
    ("_delete_session", None),
])
@pytest.mark.parametrize("same_profile", [True, False])
def test_statistics_deletion_ignores_confirmation_from_replaced_collection(
    monkeypatch, handler, backend, same_profile,
):
    profile = ["First"]
    events = []
    monkeypatch.setattr(_MOD, "_active_profile", lambda: profile[0])
    monkeypatch.setattr(_MOD.mw, "col", object())
    monkeypatch.setattr(_MOD, "showInfo", lambda message: events.append(message))
    if backend:
        monkeypatch.setattr(_MOD, backend, lambda *args: events.append(args))

    def accept_after_replacement(*_args):
        _MOD.mw.col = object()
        if not same_profile:
            profile[0] = "Second"
        return True

    dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
    dialog._confirm = accept_after_replacement
    dialog._get_day_end_time = lambda: "04:00"
    dialog._on_clear_session = lambda: events.append("session reset")
    getattr(dialog, handler)()

    assert events == []


@pytest.mark.parametrize("handler,backend", [
    ("_delete_daily", "delete_daily_stats"),
    ("_delete_lifetime", "delete_lifetime_stats"),
    ("_delete_all", "delete_all_stats"),
])
def test_statistics_deletion_failure_shows_error_and_preserves_session(
    monkeypatch, handler, backend,
):
    events = []
    warnings = []
    monkeypatch.setattr(_MOD, "_active_profile", lambda: "First")
    monkeypatch.setattr(_MOD.mw, "col", object())
    monkeypatch.setattr(_MOD, "showInfo", lambda message: events.append(message))
    monkeypatch.setattr(_MOD.QMessageBox, "warning", lambda _dialog, title, message: warnings.append((title, message)))

    def fail(*_args):
        raise OSError("storage is read-only")

    monkeypatch.setattr(_MOD, backend, fail)
    dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
    dialog._confirm = lambda *_args: True
    dialog._get_day_end_time = lambda: "04:00"
    dialog._on_clear_session = lambda: events.append("session reset")
    getattr(dialog, handler)()

    assert events == []
    assert len(warnings) == 1 and "storage is read-only" in warnings[0][1]


@pytest.mark.parametrize("confirmed", [True, False])
def test_delete_all_statistics_resets_session_after_confirmed_storage_write(monkeypatch, confirmed):
    events = []
    monkeypatch.setattr(_MOD, "_active_profile", lambda: "First")
    monkeypatch.setattr(_MOD.mw, "col", object())
    monkeypatch.setattr(_MOD, "delete_all_stats", lambda _addon, profile: events.append(profile))
    monkeypatch.setattr(_MOD, "showInfo", events.append)
    dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
    dialog._confirm = lambda *_args: confirmed
    dialog._on_clear_session = lambda: events.append("session reset")

    dialog._delete_all()

    expected = ["First", "session reset", _MOD.t("session_statistics_history_deleted")]
    assert events == (expected if confirmed else [])


class _FakeButton:
    def __init__(self):
        self.enabled = None

    def setEnabled(self, enabled):
        self.enabled = bool(enabled)


class _FakeComboBox:
    def __init__(self):
        self.items = []
        self.current_index = -1

    def blockSignals(self, _blocked):
        return None

    def clear(self):
        self.items = []
        self.current_index = -1

    def addItem(self, label, data=None):
        self.items.append((label, data))

    def findText(self, text):
        for index, (label, _data) in enumerate(self.items):
            if label == text:
                return index
        return -1

    def setCurrentIndex(self, index):
        self.current_index = index

    def currentData(self):
        if 0 <= self.current_index < len(self.items):
            return self.items[self.current_index][1]
        return None

    def currentText(self):
        if 0 <= self.current_index < len(self.items):
            return self.items[self.current_index][0]
        return ""


class _FakeCheckBox:
    def __init__(self, checked=False):
        self._checked = bool(checked)

    def isChecked(self):
        return self._checked

    def setChecked(self, checked):
        self._checked = bool(checked)


class _FakeValueWidget:
    def __init__(self, value=0):
        self._value = value
        self.enabled = True

    def value(self):
        return self._value

    def setValue(self, value):
        self._value = value

    def blockSignals(self, _blocked):
        return None

    def setEnabled(self, enabled):
        self.enabled = bool(enabled)


def test_document_mix_is_disabled_in_both_views_for_items_only_and_restored_with_topics():
    dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
    dialog._topics_slider = _FakeValueWidget(100)
    dialog._pdf_slider = _FakeValueWidget(90)
    dialog._basic_docs_slider = _FakeValueWidget(90)
    dialog._pdf_lock_cb = _FakeCheckBox(False)

    dialog._refresh_document_mix_enabled()
    assert not dialog._pdf_slider.enabled and not dialog._basic_docs_slider.enabled
    assert dialog._pdf_slider.value() == 90  # retain the preference for switching back to Topics

    dialog._topics_slider.setValue(40)
    dialog._refresh_document_mix_enabled()
    assert dialog._pdf_slider.enabled and dialog._basic_docs_slider.enabled

    dialog._pdf_lock_cb.setChecked(True)
    dialog._refresh_document_mix_enabled()
    assert not dialog._pdf_slider.enabled and not dialog._basic_docs_slider.enabled


def test_conditional_documents_do_not_rebalance_the_whole_session_topic_percentage():
    dialog = _build_dialog_for_state_tests()
    dialog._updating = False
    dialog._topics_lock_cb.setChecked(False)
    dialog._priority_lock_cb.setChecked(False)
    dialog._topics_slider.setValue(40)
    dialog._pdf_slider.setValue(90)
    dialog._topics_group_edit.setText("shared")
    dialog._pdf_group_edit.setText("shared")

    dialog._rebalance_main_pool("pdf")

    assert dialog._topics_slider.value() == 40
    assert dialog._pdf_slider.value() == 90


class _FakeLineEdit:
    def __init__(self, text=""):
        self._text = str(text)

    def text(self):
        return self._text

    def setText(self, text):
        self._text = str(text)


class _FakeDataCombo:
    def __init__(self, items, current_data=None):
        self.items = list(items)
        self.current_index = 0 if self.items else -1
        if current_data is not None:
            for index, (_label, data) in enumerate(self.items):
                if data == current_data:
                    self.current_index = index
                    break

    def currentData(self):
        if 0 <= self.current_index < len(self.items):
            return self.items[self.current_index][1]
        return None

    def count(self):
        return len(self.items)

    def itemData(self, index):
        return self.items[index][1]

    def setCurrentIndex(self, index):
        self.current_index = index


class _FakeFunnel:
    def __init__(self, order=None, enabled=None):
        self._order = list(order or [])
        self._enabled = dict(enabled or {})

    def get_order(self):
        return list(self._order)

    def get_enabled(self):
        return dict(self._enabled)

    def set_order(self, order, enabled=None):
        self._order = list(order)
        self._enabled = dict(enabled or {})


class _FakePreviewDialog:
    def __init__(self):
        self.synced = False

    def sync_use_preview_checkbox(self):
        self.synced = True


def _build_dialog_for_profile_tests(profiles, selected_name=None, current_data=None):
    dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
    dialog._profiles = dict(profiles)
    dialog._selected_profile_name = selected_name
    dialog._profile_combo = _FakeComboBox()
    dialog._profile_load_btn = _FakeButton()
    dialog._profile_save_btn = _FakeButton()
    dialog._profile_rename_btn = _FakeButton()
    dialog._profile_delete_btn = _FakeButton()
    def _build_current_dict(*, include_selected_profile=False):
        data = dict(current_data or {})
        if include_selected_profile:
            data["selected_profile"] = dialog.selected_dialog_profile_name()
        return data
    dialog._build_current_dict = _build_current_dict
    return dialog


def _build_dialog_for_state_tests():
    dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
    dialog._linked_rows = [
        {
            "tag": "writing",
            "slider": _FakeValueWidget(35),
            "lock_cb": _FakeCheckBox(True),
            "group_edit": _FakeLineEdit("focus"),
            "order_edit": _FakeLineEdit("2"),
        },
        {
            "tag": _MOD.NO_TAGS_KEY,
            "slider": _FakeValueWidget(15),
            "lock_cb": _FakeCheckBox(False),
            "group_edit": _FakeLineEdit("tags"),
        },
    ]
    dialog._ct_rows = [
        {
            "type": "pdf",
            "cb": _FakeCheckBox(True),
            "slider": _FakeValueWidget(25),
            "pct_label": SimpleNamespace(setText=lambda _text: None),
            "order_edit": _FakeLineEdit("1"),
        }
    ]
    dialog._count_spin = _FakeValueWidget(42)
    dialog._topics_slider = _FakeValueWidget(20)
    dialog._random_slider = _FakeValueWidget(70)
    dialog._pdf_slider = _FakeValueWidget(25)
    dialog._topics_lock_cb = _FakeCheckBox(True)
    dialog._pdf_lock_cb = _FakeCheckBox(False)
    dialog._priority_lock_cb = _FakeCheckBox(True)
    dialog._topics_group_edit = _FakeLineEdit("topics")
    dialog._pdf_group_edit = _FakeLineEdit("docs")
    dialog._priority_group_edit = _FakeLineEdit("pace")
    dialog._enforce_cb = _FakeCheckBox(False)
    dialog._auto_refill_session_cb = _FakeCheckBox(True)
    dialog._allow_content_tag_fallback_cb = _FakeCheckBox(False)
    dialog._scope_combo = _FakeDataCombo([("Session", "session"), ("Daily", "daily")], current_data="daily")
    dialog._priority_order_cb = _FakeCheckBox(True)
    dialog._funnel = _FakeFunnel(order=["tags", "mode"], enabled={"tags": True, "mode": False})
    dialog._topics_filter_edit = _FakeLineEdit("deck:Science")
    dialog._items_filter_edit = _FakeLineEdit("-deck:Science")
    dialog._cb_new = _FakeCheckBox(False)
    dialog._cb_learning = _FakeCheckBox(True)
    dialog._cb_due = _FakeCheckBox(False)
    dialog._preserve_order_cb = _FakeCheckBox(False)
    dialog._show_debug_cb = _FakeCheckBox(True)
    dialog._use_live_preview_enabled = True
    dialog._selected_profile_name = "Focus"
    dialog._profiles = {"Focus": {}}
    dialog._branch_scope = None
    dialog._current_include_rest_from_other_slider = lambda: True
    dialog._current_priority_order_entries = lambda: [
        {"kind": "tag", "value": "writing", "order": 2},
        {"kind": "content_type", "value": "pdf", "order": 1},
    ]
    dialog._parse_order_value = SchedulerConfigDialog._parse_order_value
    dialog._get_day_end_time = lambda: "04:00"
    return dialog


class TestWriteNamedSchedulerProfile:
    def test_overwrites_selected_profile_only(self, monkeypatch):
        stored_config = {
            "dialog": {"session_card_count": 50, "topics_slider": 10},
            "profiles": {
                "Focus": {"session_card_count": 20, "topics_slider": 80},
                "Spare": {"session_card_count": 99, "topics_slider": 1},
            },
        }
        write_calls = []
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: write_calls.append(config),
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))

        updated_profiles = _write_named_scheduler_profile(
            "Focus",
            {"session_card_count": 42, "topics_slider": 33},
            stored_config["profiles"],
        )

        assert updated_profiles == {
            "Focus": {"session_card_count": 42, "topics_slider": 33},
            "Spare": {"session_card_count": 99, "topics_slider": 1},
        }
        assert stored_config["dialog"] == {"session_card_count": 50, "topics_slider": 10}
        assert stored_config["profiles"] == updated_profiles
        assert write_calls == [stored_config]

    def test_uses_addon_package_config_key(self, monkeypatch):
        stored_config = {"dialog": {}, "profiles": {}}
        seen_names = []
        addon_manager = SimpleNamespace(
            getConfig=lambda name: seen_names.append(("get", name)) or stored_config,
            writeConfig=lambda name, config: seen_names.append(("write", name, config)),
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))

        _write_named_scheduler_profile(
            "Focus",
            {"session_card_count": 42},
            stored_config["profiles"],
        )

        assert seen_names == [
            ("get", _MOD._ADDON_PKG),
            ("write", _MOD._ADDON_PKG, stored_config),
        ]

    def test_adds_new_profile_without_mutating_input_mapping(self, monkeypatch):
        stored_config = {"dialog": {"session_card_count": 50}, "profiles": {"Focus": {"session_card_count": 20}}}
        original_profiles = dict(stored_config["profiles"])
        write_calls = []
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: write_calls.append(config),
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))

        updated_profiles = _write_named_scheduler_profile(
            "Fresh",
            {"session_card_count": 12},
            original_profiles,
        )

        assert original_profiles == {"Focus": {"session_card_count": 20}}
        assert updated_profiles == {
            "Focus": {"session_card_count": 20},
            "Fresh": {"session_card_count": 12},
        }
        assert stored_config["profiles"] == updated_profiles
        assert write_calls == [stored_config]


class TestRenameNamedSchedulerProfile:
    def test_renames_profile_and_updates_selected_dialog_profile(self, monkeypatch):
        stored_config = {
            "dialog": {"session_card_count": 50, "topics_slider": 10, "selected_profile": "Writing"},
            "profiles": {
                "Writing": {"session_card_count": 20, "topics_slider": 80},
                "Spare": {"session_card_count": 99, "topics_slider": 1},
            },
        }
        write_calls = []
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: write_calls.append(config),
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))

        updated_profiles = _rename_named_scheduler_profile(
            "Writing",
            "Deep Writing",
            stored_config["profiles"],
        )

        assert updated_profiles == {
            "Deep Writing": {"session_card_count": 20, "topics_slider": 80},
            "Spare": {"session_card_count": 99, "topics_slider": 1},
        }
        assert stored_config["dialog"] == {
            "session_card_count": 50,
            "topics_slider": 10,
            "selected_profile": "Deep Writing",
        }
        assert stored_config["profiles"] == updated_profiles
        assert write_calls == [stored_config]

    def test_renames_profile_without_mutating_input_mapping(self, monkeypatch):
        stored_config = {"dialog": {"session_card_count": 50}, "profiles": {"Old": {"session_card_count": 20}}}
        original_profiles = dict(stored_config["profiles"])
        write_calls = []
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: write_calls.append(config),
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))

        updated_profiles = _rename_named_scheduler_profile(
            "Old",
            "New",
            original_profiles,
        )

        assert original_profiles == {"Old": {"session_card_count": 20}}
        assert updated_profiles == {"New": {"session_card_count": 20}}
        assert stored_config["profiles"] == updated_profiles
        assert write_calls == [stored_config]


class TestSelectedSchedulerProfile:
    def test_restores_known_selected_profile(self):
        assert _normalize_selected_scheduler_profile(
            "Focus",
            {"Focus": {"session_card_count": 20}, "Writing": {"session_card_count": 30}},
        ) == "Focus"

    def test_unknown_or_blank_selected_profile_restores_as_none(self):
        profiles = {"Focus": {"session_card_count": 20}}

        assert _normalize_selected_scheduler_profile(None, profiles) is None
        assert _normalize_selected_scheduler_profile("", profiles) is None
        assert _normalize_selected_scheduler_profile("Missing", profiles) is None


class TestInitialSchedulerDialogState:
    def test_selected_profile_overrides_dialog_values_on_restore(self):
        state = _initial_scheduler_dialog_state(
            {
                "session_card_count": 50,
                "topics_slider": 10,
                "include_due": False,
                "selected_profile": "Focus",
            },
            {
                "Focus": {
                    "session_card_count": 20,
                    "topics_slider": 80,
                }
            },
            "Focus",
        )

        assert state == {
            "session_card_count": 20,
            "topics_slider": 80,
            "include_due": False,
            "selected_profile": "Focus",
        }

    def test_unknown_selected_profile_keeps_dialog_state(self):
        state = _initial_scheduler_dialog_state(
            {"session_card_count": 50, "selected_profile": "Missing"},
            {"Focus": {"session_card_count": 20}},
            "Missing",
        )

        assert state == {
            "session_card_count": 50,
            "selected_profile": "Missing",
        }


class TestPriorityOrderState:
    def test_priority_order_map_prefers_new_entries(self):
        mapping = SchedulerConfigDialog._priority_order_map_from_dict(
            {
                "priority_order_entries": [
                    {"kind": "tag", "value": "Writing", "order": "2"},
                    {"kind": "content_type", "value": "PDF", "order": 1},
                ],
                "prioritized_tags_first": ["Legacy"],
            }
        )

        assert mapping == {
            ("tag", "writing"): 2,
            ("content_type", "pdf"): 1,
        }

    def test_priority_order_map_migrates_legacy_prioritized_tags(self):
        mapping = SchedulerConfigDialog._priority_order_map_from_dict(
            {"prioritized_tags_first": ["alpha", "beta"]}
        )

        assert mapping == {
            ("tag", "alpha"): 1,
            ("tag", "beta"): 2,
        }


class TestSchedulerConfigDialogProfiles:
    def test_add_profile_persists_new_preset_under_config_profiles(self, monkeypatch):
        stored_config = {"dialog": {"session_card_count": 50}, "profiles": {"Focus": {"session_card_count": 20}}}
        write_calls = []
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: write_calls.append(config),
        )
        dialog = _build_dialog_for_profile_tests(
            stored_config["profiles"],
            selected_name="Focus",
            current_data={"session_card_count": 42, "topics_slider": 33},
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))
        monkeypatch.setattr(_MOD.QInputDialog, "getText", lambda *args, **kwargs: ("Fresh", True))
        monkeypatch.setattr(_MOD.QMessageBox, "warning", lambda *args, **kwargs: None)
        monkeypatch.setattr(_MOD, "tooltip", lambda _message: None)

        dialog._add_profile()

        assert stored_config["profiles"] == {
            "Focus": {"session_card_count": 20},
            "Fresh": {"session_card_count": 42, "topics_slider": 33},
        }
        assert stored_config["dialog"] == {
            "session_card_count": 42,
            "topics_slider": 33,
            "selected_profile": "Fresh",
        }
        assert dialog._profiles == stored_config["profiles"]
        assert dialog.selected_dialog_profile_name() == "Fresh"
        assert write_calls == [stored_config, stored_config]

    def test_add_profile_does_not_overwrite_duplicate_name(self, monkeypatch):
        stored_config = {"dialog": {"session_card_count": 50}, "profiles": {"Focus": {"session_card_count": 20}}}
        write_calls = []
        warnings = []
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: write_calls.append(config),
        )
        dialog = _build_dialog_for_profile_tests(
            stored_config["profiles"],
            selected_name="Focus",
            current_data={"session_card_count": 99},
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))
        monkeypatch.setattr(_MOD.QInputDialog, "getText", lambda *args, **kwargs: ("Focus", True))
        monkeypatch.setattr(_MOD.QMessageBox, "warning", lambda *args, **kwargs: warnings.append(args[2]))
        monkeypatch.setattr(_MOD, "tooltip", lambda _message: None)

        dialog._add_profile()

        assert stored_config["profiles"] == {"Focus": {"session_card_count": 20}}
        assert dialog._profiles == {"Focus": {"session_card_count": 20}}
        assert dialog.selected_dialog_profile_name() == "Focus"
        assert warnings == ['Preset "Focus" already exists.']
        assert write_calls == []

    def test_add_profile_selects_new_preset_and_enables_profile_actions(self, monkeypatch):
        stored_config = {"dialog": {}, "profiles": {}}
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: None,
        )
        dialog = _build_dialog_for_profile_tests(
            stored_config["profiles"],
            selected_name=None,
            current_data={"session_card_count": 12},
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))
        monkeypatch.setattr(_MOD.QInputDialog, "getText", lambda *args, **kwargs: ("Writing", True))
        monkeypatch.setattr(_MOD.QMessageBox, "warning", lambda *args, **kwargs: None)
        monkeypatch.setattr(_MOD, "tooltip", lambda _message: None)

        dialog._add_profile()

        assert dialog._profile_combo.currentText() == "Writing"
        assert dialog._profile_load_btn.enabled is True
        assert dialog._profile_save_btn.enabled is True
        assert dialog._profile_rename_btn.enabled is True
        assert dialog._profile_delete_btn.enabled is True

    def test_save_profile_only_overwrites_selected_preset(self, monkeypatch):
        stored_config = {
            "dialog": {"session_card_count": 50},
            "profiles": {
                "Focus": {"session_card_count": 20, "topics_slider": 80},
                "Spare": {"session_card_count": 99, "topics_slider": 1},
            },
        }
        write_calls = []
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: write_calls.append(config),
        )
        dialog = _build_dialog_for_profile_tests(
            stored_config["profiles"],
            selected_name="Focus",
            current_data={"session_card_count": 42, "topics_slider": 33},
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))
        monkeypatch.setattr(_MOD, "tooltip", lambda _message: None)

        dialog._save_profile()

        assert stored_config["profiles"] == {
            "Focus": {"session_card_count": 42, "topics_slider": 33},
            "Spare": {"session_card_count": 99, "topics_slider": 1},
        }
        assert stored_config["dialog"] == {
            "session_card_count": 42,
            "topics_slider": 33,
            "selected_profile": "Focus",
        }
        assert dialog.selected_dialog_profile_name() == "Focus"
        assert dialog._profile_combo.currentText() == "Focus"
        assert write_calls == [stored_config, stored_config]

    def test_switching_to_current_settings_keeps_values_and_disables_save(self):
        dialog = _build_dialog_for_profile_tests(
            {"Focus": {"session_card_count": 20}},
            selected_name="Focus",
        )
        dialog._count_spin = _FakeValueWidget(42)

        dialog._refresh_profile_combo()
        dialog._profile_combo.setCurrentIndex(0)
        dialog._on_profile_combo_changed(0)

        assert dialog._profile_combo.currentText() == SchedulerConfigDialog._CURRENT_SETTINGS_LABEL
        assert dialog.selected_dialog_profile_name() is None
        assert dialog._count_spin.value() == 42
        assert dialog._profile_save_btn.enabled is False


class TestSchedulerConfigDialogPersistence:
    def test_save_config_writes_dialog_to_addon_package(self, monkeypatch):
        stored_config = {"dialog": {"session_card_count": 10}, "profiles": {"Main": {"session_card_count": 20}}}
        seen_names = []
        addon_manager = SimpleNamespace(
            getConfig=lambda name: seen_names.append(("get", name)) or stored_config,
            writeConfig=lambda name, config: seen_names.append(("write", name, config)),
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))

        dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
        dialog._build_current_dict = lambda *, include_selected_profile=True: {
            "session_card_count": 42,
            "selected_profile": "Main" if include_selected_profile else None,
        }

        dialog.save_config()

        assert stored_config["dialog"] == {
            "session_card_count": 42,
            "selected_profile": "Main",
        }
        assert stored_config["profiles"] == {"Main": {"session_card_count": 20}}
        assert seen_names == [
            ("get", _MOD._ADDON_PKG),
            ("write", _MOD._ADDON_PKG, stored_config),
        ]


class TestSchedulerConfigDialogState:
    def test_basic_summary_reads_the_live_primary_controls(self):
        dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
        dialog._count_spin = _FakeValueWidget(40)
        dialog._topics_slider = _FakeValueWidget(30)
        dialog._pdf_slider = _FakeValueWidget(85)
        dialog.selected_dialog_profile_name = lambda: "Morning"

        assert dialog._basic_summary_text() == (
            "40 cards · Topics 70% / Items 30% · "
            "Within Topics: Documents 15% / Other 85% · "
            "Target: 4 Documents + 24 other Topics + 12 Items · Preset: Morning"
        )

    def test_setup_mode_switches_between_basic_and_advanced_panels(self):
        class Panel:
            def __init__(self):
                self.visible = None

            def setVisible(self, visible):
                self.visible = bool(visible)

        class Button(_FakeCheckBox):
            def blockSignals(self, _blocked):
                return None

        dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
        dialog._basic_panel = Panel()
        dialog._advanced_panel = Panel()
        dialog._basic_mode_button = Button()
        dialog._advanced_mode_button = Button()

        dialog._set_setup_mode("advanced")

        assert dialog._basic_panel.visible is False
        assert dialog._advanced_panel.visible is True
        assert dialog._basic_mode_button.isChecked() is False
        assert dialog._advanced_mode_button.isChecked() is True

    def test_lone_other_slider_is_forced_to_100_percent_and_disabled(self):
        dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
        other_slider = _FakeValueWidget(35)
        dialog._linked_rows = [
            {
                "tag": _MOD.NO_TAGS_KEY,
                "slider": other_slider,
                "lock_cb": _FakeCheckBox(False),
                "group_edit": _FakeLineEdit("tags"),
            }
        ]
        dialog._updating = False

        dialog._rebalance_tag_groups(changed_row=None)

        assert other_slider.value() == 100
        assert other_slider.enabled is False
        assert dialog._current_include_rest_from_other_slider() is True

    def test_other_slider_remains_editable_when_a_real_tag_exists(self):
        dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
        other_slider = _FakeValueWidget(35)
        dialog._linked_rows = [
            {
                "tag": "work",
                "slider": _FakeValueWidget(65),
                "lock_cb": _FakeCheckBox(False),
                "group_edit": _FakeLineEdit("tags"),
            },
            {
                "tag": _MOD.NO_TAGS_KEY,
                "slider": other_slider,
                "lock_cb": _FakeCheckBox(False),
                "group_edit": _FakeLineEdit("tags"),
            },
        ]
        dialog._updating = False

        dialog._rebalance_tag_groups(changed_row=None)

        assert other_slider.value() == 35
        assert other_slider.enabled is True

    def test_lock_all_tags_button_toggles_every_row_without_changing_weights(self):
        dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
        writing_slider = _FakeValueWidget(65)
        other_slider = _FakeValueWidget(35)
        dialog._linked_rows = [
            {
                "tag": "writing",
                "slider": writing_slider,
                "lock_cb": _FakeCheckBox(False),
            },
            {
                "tag": _MOD.NO_TAGS_KEY,
                "slider": other_slider,
                "lock_cb": _FakeCheckBox(False),
            },
        ]
        dialog._updating = False
        refreshes = []
        labels = []
        dialog._lock_all_tags_btn = SimpleNamespace(setText=labels.append)
        dialog._refresh_expected_mix_preview = lambda: refreshes.append("mix")
        dialog._schedule_live_preview_refresh = lambda: refreshes.append("live")

        dialog._toggle_all_tag_locks()

        assert [row["lock_cb"].isChecked() for row in dialog._linked_rows] == [
            True,
            True,
        ]
        assert [writing_slider.value(), other_slider.value()] == [65, 35]
        assert writing_slider.enabled is False and other_slider.enabled is False
        assert refreshes == ["mix", "live"]
        assert labels[-1] == "Unlock all tags"

        dialog._toggle_all_tag_locks()

        assert [row["lock_cb"].isChecked() for row in dialog._linked_rows] == [
            False,
            False,
        ]
        assert [writing_slider.value(), other_slider.value()] == [65, 35]
        assert writing_slider.enabled is True and other_slider.enabled is True
        assert refreshes == ["mix", "live", "mix", "live"]
        assert labels[-1] == "Lock all tags"

    def test_setup_ui_wires_localized_lock_all_tags_button(self):
        setup_source = inspect.getsource(SchedulerConfigDialog._setup_ui)

        assert 'QPushButton(t("session_lock_all_tags"))' in setup_source
        assert "self._lock_all_tags_btn" in setup_source
        assert "self._toggle_all_tag_locks" in setup_source

    def test_accept_persists_current_values_into_selected_preset(self, monkeypatch):
        stored_config = {
            "dialog": {"session_card_count": 20, "selected_profile": "Focus"},
            "scheduler_presets": {
                "Focus": {"session_card_count": 20, "topics_slider": 80},
                "Spare": {"session_card_count": 99, "topics_slider": 1},
            },
            "future_setting": {"keep": True},
        }
        write_calls = []
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: write_calls.append(config),
        )
        dialog = _build_dialog_for_profile_tests(
            stored_config["scheduler_presets"],
            selected_name="Focus",
            current_data={"session_card_count": 42, "topics_slider": 100},
        )
        dialog._use_live_preview_enabled = False
        dialog._live_preview_cache_is_current = lambda: False
        dialog._close_live_preview = lambda: None
        accepted = []
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))
        monkeypatch.setattr(
            _MOD.QDialog,
            "accept",
            lambda _self: accepted.append(True),
            raising=False,
        )

        dialog.accept()

        assert stored_config["scheduler_presets"] == {
            "Focus": {"session_card_count": 42, "topics_slider": 100},
            "Spare": {"session_card_count": 99, "topics_slider": 1},
        }
        assert stored_config["profiles"] == stored_config["scheduler_presets"]
        assert stored_config["dialog"] == {
            "session_card_count": 42,
            "topics_slider": 100,
            "selected_profile": "Focus",
        }
        assert stored_config["future_setting"] == {"keep": True}
        assert dialog._profiles == stored_config["scheduler_presets"]
        assert len(write_calls) == 1
        assert accepted == [True]

    def test_accept_with_current_settings_does_not_modify_named_presets(self, monkeypatch):
        stored_config = {
            "dialog": {"session_card_count": 20},
            "scheduler_presets": {
                "Focus": {"session_card_count": 20, "topics_slider": 80},
            },
        }
        write_calls = []
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: write_calls.append(config),
        )
        dialog = _build_dialog_for_profile_tests(
            stored_config["scheduler_presets"],
            selected_name=None,
            current_data={"session_card_count": 42, "topics_slider": 100},
        )
        dialog._use_live_preview_enabled = False
        dialog._live_preview_cache_is_current = lambda: False
        dialog._close_live_preview = lambda: None
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))
        monkeypatch.setattr(_MOD.QDialog, "accept", lambda _self: None, raising=False)

        dialog.accept()

        assert stored_config["scheduler_presets"] == {
            "Focus": {"session_card_count": 20, "topics_slider": 80},
        }
        assert stored_config["dialog"] == {
            "session_card_count": 42,
            "topics_slider": 100,
            "selected_profile": None,
        }
        assert len(write_calls) == 1

    def test_stale_required_preview_blocks_preset_save_and_accept(self, monkeypatch):
        dialog = _build_dialog_for_profile_tests(
            {"Focus": {"session_card_count": 20}},
            selected_name="Focus",
            current_data={"session_card_count": 42},
        )
        dialog._use_live_preview_enabled = True
        dialog._live_preview_cache_is_current = lambda: False
        saves = []
        closes = []
        accepted = []
        warnings = []
        dialog.save_config = lambda **kwargs: saves.append(kwargs)
        dialog._close_live_preview = lambda: closes.append(True)
        monkeypatch.setattr(
            _MOD.QMessageBox,
            "warning",
            lambda _parent, title, message: warnings.append((title, message)),
        )
        monkeypatch.setattr(
            _MOD.QDialog,
            "accept",
            lambda _self: accepted.append(True),
            raising=False,
        )

        dialog.accept()

        assert saves == []
        assert closes == []
        assert accepted == []
        assert warnings and warnings[0][0] == "Live Preview Required"

    def test_accept_does_not_scan_cards_on_the_qt_thread(self, monkeypatch):
        dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
        dialog._use_live_preview_enabled = False
        dialog._live_preview_cache_is_current = lambda: False
        save_calls = []
        dialog.save_config = lambda **kwargs: save_calls.append(kwargs)
        dialog._close_live_preview = lambda: None
        accepted = []
        monkeypatch.setattr(
            _MOD.QDialog,
            "accept",
            lambda _self: accepted.append(True),
            raising=False,
        )
        monkeypatch.setattr(
            _MOD._card_utils,
            "clear_topic_item_cache",
            lambda: (_ for _ in ()).throw(AssertionError("accept must not scan")),
        )
        monkeypatch.setattr(
            _MOD._card_utils,
            "count_ready_topic_cards",
            lambda **_kwargs: (_ for _ in ()).throw(AssertionError("accept must not count")),
        )

        dialog.accept()

        assert save_calls == [{"save_selected_profile": True}]
        assert accepted == [True]

    def test_build_current_dict_includes_auto_refill_session(self):
        dialog = _build_dialog_for_state_tests()

        data = dialog._build_current_dict()

        assert data["auto_refill_session"] is True
        assert data["document_mix_version"] == 2

    def test_to_config_forwards_auto_refill_session(self):
        dialog = _build_dialog_for_state_tests()

        cfg = dialog.to_config()

        assert cfg.auto_refill_session is True

    def test_to_config_uses_left_hand_docs_percentage_and_ignores_zero_tags(self):
        dialog = _build_dialog_for_state_tests()
        dialog._pdf_slider.setValue(80)
        for row in dialog._linked_rows:
            if row["tag"] != _MOD.NO_TAGS_KEY:
                row["slider"].setValue(0)

        cfg = dialog.to_config()

        assert cfg.pdf_rate == pytest.approx(0.20)
        assert cfg.use_tags is False
        assert cfg.tag_weights == {}

    def test_build_current_dict_includes_content_tag_fallback(self):
        dialog = _build_dialog_for_state_tests()
        dialog._allow_content_tag_fallback_cb.setChecked(True)

        data = dialog._build_current_dict()

        assert data["allow_content_tag_fallback"] is True

    def test_to_config_forwards_content_tag_fallback(self):
        dialog = _build_dialog_for_state_tests()
        dialog._allow_content_tag_fallback_cb.setChecked(True)

        cfg = dialog.to_config()

        assert cfg.allow_content_tag_fallback is True

    def test_selection_signature_changes_when_auto_refill_changes(self):
        dialog = _build_dialog_for_state_tests()

        before = dialog._selection_signature_payload()
        dialog._auto_refill_session_cb.setChecked(False)
        after = dialog._selection_signature_payload()

        assert before["auto_refill_session"] is True
        assert after["auto_refill_session"] is False
        assert before != after

    def test_selection_signature_changes_when_content_tag_fallback_changes(self):
        dialog = _build_dialog_for_state_tests()

        before = dialog._selection_signature_payload()
        dialog._allow_content_tag_fallback_cb.setChecked(True)
        after = dialog._selection_signature_payload()

        assert before["allow_content_tag_fallback"] is False
        assert after["allow_content_tag_fallback"] is True
        assert before != after

    def test_live_preview_cache_stores_picker_snapshot(self):
        dialog = _build_dialog_for_state_tests()
        dialog._live_preview_cache = None
        dialog._live_preview_signature = None
        dialog._selection_signature = lambda: "sig-1"
        dialog._use_live_preview_enabled = True
        snapshot = SimpleNamespace(selected_ids=[1], ordered_priority_picked={"tag:writing": 1})
        result = SimpleNamespace(
            selected_ids=[101, 102],
            picked_meta={101: {"card_type": "topics"}},
            stats=SimpleNamespace(
                session={"type": {"topics": 1}, "tags": {}, "mode": {}},
                session_time={"type": {}, "tags": {}},
            ),
            picker_snapshot=snapshot,
        )

        dialog._cache_live_preview_result(result)
        cached = dialog.get_preview_override()

        assert dialog._live_preview_cache["picker_snapshot"].ordered_priority_picked == {"tag:writing": 1}
        assert cached["picker_snapshot"].selected_ids == [1]

    @pytest.mark.parametrize("load_via", ["load_button", "advanced", "basic"])
    def test_loading_preset_restores_values_in_both_views(self, monkeypatch, load_via):
        dialog = SchedulerConfigDialog.__new__(SchedulerConfigDialog)
        dialog._count_spin = _FakeValueWidget()
        dialog._topics_slider = _FakeValueWidget()
        dialog._topics_left_lbl = SimpleNamespace(setText=lambda _text: None)
        dialog._topics_right_lbl = SimpleNamespace(setText=lambda _text: None)
        dialog._pdf_slider = _FakeValueWidget()
        dialog._pdf_left_lbl = SimpleNamespace(setText=lambda _text: None)
        dialog._pdf_right_lbl = SimpleNamespace(setText=lambda _text: None)
        dialog._random_slider = _FakeValueWidget()
        dialog._random_left_lbl = SimpleNamespace(setText=lambda _text: None)
        dialog._random_right_lbl = SimpleNamespace(setText=lambda _text: None)
        dialog._topics_lock_cb = _FakeCheckBox()
        dialog._pdf_lock_cb = _FakeCheckBox()
        dialog._priority_lock_cb = _FakeCheckBox()
        dialog._topics_group_edit = _FakeLineEdit()
        dialog._pdf_group_edit = _FakeLineEdit()
        dialog._priority_group_edit = _FakeLineEdit()
        dialog._rebalance_main_pool = lambda changed_key=None: None
        dialog._cb_new = _FakeCheckBox()
        dialog._cb_learning = _FakeCheckBox()
        dialog._cb_due = _FakeCheckBox()
        dialog._no_tags_cb = _FakeCheckBox()
        dialog._enforce_cb = _FakeCheckBox()
        dialog._auto_refill_session_cb = _FakeCheckBox()
        dialog._allow_content_tag_fallback_cb = _FakeCheckBox()
        dialog._scope_combo = _FakeDataCombo([("Session", "session"), ("Daily", "daily")], current_data="session")
        dialog._saved_priority_order_map = {}
        dialog._priority_order_cb = _FakeCheckBox()
        dialog._funnel = _FakeFunnel()
        dialog._topics_filter_edit = _FakeLineEdit()
        dialog._items_filter_edit = _FakeLineEdit()
        dialog._preserve_order_cb = _FakeCheckBox()
        dialog._show_debug_cb = _FakeCheckBox()
        dialog._live_preview_dialog = _FakePreviewDialog()
        dialog._linked_rows = []
        dialog._ct_rows = []
        dialog._normalized_saved_filter = lambda key, source=None: str((source or {}).get(key, "") or "")
        dialog._priority_order_map_from_dict = SchedulerConfigDialog._priority_order_map_from_dict
        dialog._resolve_tag_for_current_profile = lambda tag: tag
        dialog._priority_order_for = lambda kind, value: None
        dialog._add_tag_row = lambda *args, **kwargs: None
        dialog._ensure_other_tag_row = lambda **kwargs: None
        dialog._finalize_tag_row_batch_restore = lambda: None
        dialog._update_other_label = lambda: None
        dialog._sync_priority_order_visibility = lambda: None
        dialog._refresh_expected_mix_preview = lambda: None
        dialog._refresh_counts = lambda: None
        dialog._schedule_live_preview_refresh = lambda: None
        dialog._remove_row = lambda row, allow_other=False: None

        preset = {
            "session_card_count": 75,
            "topics_slider": 40,
            "pdf_slider": 80,
            "document_mix_version": _MOD.DOCUMENT_MIX_VERSION,
            "auto_refill_session": True,
            "allow_content_tag_fallback": True,
            "use_live_preview": True,
        }
        stored_config = {"scheduler_presets": {"Focus": preset, "Spare": {"session_card_count": 99}}}
        writes = []
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: writes.append(config),
        )))
        dialog._profiles = stored_config["scheduler_presets"]
        dialog._selected_profile_name = None
        dialog._profile_combo = _FakeComboBox()
        dialog._basic_profile_combo = _FakeComboBox()
        for name in ("load", "save", "rename", "delete"):
            setattr(dialog, f"_profile_{name}_btn", _FakeButton())
        for name in ("count_spin", "topics_slider", "docs_slider"):
            setattr(dialog, f"_basic_{name}", _FakeValueWidget())
        for name in ("topics_left", "topics_right", "docs_left", "docs_right", "summary"):
            setattr(dialog, f"_basic_{name}_label", _FakeLineEdit())
        dialog._refresh_profile_combo()

        if load_via == "basic":
            index = dialog._basic_profile_combo.findText("Focus")
            dialog._basic_profile_combo.setCurrentIndex(index)
            dialog._on_basic_profile_changed(index)
        else:
            index = dialog._profile_combo.findText("Focus")
            dialog._profile_combo.setCurrentIndex(index)
            if load_via == "load_button":
                dialog._selected_profile_name = "Focus"
                dialog._load_profile()
            else:
                dialog._on_profile_combo_changed(index)

        assert dialog._count_spin.value() == dialog._basic_count_spin.value() == 75
        assert dialog._topics_slider.value() == dialog._basic_topics_slider.value() == 40
        assert dialog._pdf_slider.value() == dialog._basic_docs_slider.value() == 80
        assert "75 cards" in dialog._basic_summary_label.text()
        assert "Preset: Focus" in dialog._basic_summary_label.text()
        assert dialog._auto_refill_session_cb.isChecked() is True
        assert dialog._allow_content_tag_fallback_cb.isChecked() is True
        assert dialog._live_preview_dialog.synced is True
        assert stored_config["dialog"]["session_card_count"] == 75
        assert stored_config["dialog"]["selected_profile"] == "Focus"
        assert stored_config["scheduler_presets"] == {"Focus": preset, "Spare": {"session_card_count": 99}}
        assert len(writes) == 1

    def test_named_profile_save_load_preserves_auto_refill_session(self, monkeypatch):
        stored_config = {"dialog": {}, "profiles": {"Focus": {"session_card_count": 20}}}
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: None,
        )
        dialog = _build_dialog_for_profile_tests(
            stored_config["profiles"],
            selected_name="Focus",
            current_data={"session_card_count": 42, "auto_refill_session": True},
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))
        monkeypatch.setattr(_MOD, "tooltip", lambda _message: None)

        dialog._save_profile()

        assert stored_config["profiles"]["Focus"]["auto_refill_session"] is True

    def test_named_profile_save_load_preserves_content_tag_fallback(self, monkeypatch):
        stored_config = {"dialog": {}, "profiles": {"Focus": {"session_card_count": 20}}}
        addon_manager = SimpleNamespace(
            getConfig=lambda _name: stored_config,
            writeConfig=lambda _name, config: None,
        )
        dialog = _build_dialog_for_profile_tests(
            stored_config["profiles"],
            selected_name="Focus",
            current_data={"session_card_count": 42, "allow_content_tag_fallback": True},
        )
        monkeypatch.setattr(_MOD, "mw", SimpleNamespace(addonManager=addon_manager))
        monkeypatch.setattr(_MOD, "tooltip", lambda _message: None)

        dialog._save_profile()

        assert stored_config["profiles"]["Focus"]["allow_content_tag_fallback"] is True

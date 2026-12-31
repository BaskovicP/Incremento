import importlib.util
import os
import sys
import types
from unittest.mock import Mock

import pytest


def test_button_hover_help_is_editable_and_restores_the_saved_preference():
    dialog = IncrementoSettingsDialog({})
    assert dialog.button_hover_help is True
    dialog = IncrementoSettingsDialog({}, current_button_hover_help=False)
    assert dialog.button_hover_help is False
    dialog._button_hover_help_cb.setChecked(True)
    assert dialog.button_hover_help is True


def test_tab_restore_setting_and_navigation_shortcuts_share_normal_settings_validation():
    dialog = IncrementoSettingsDialog({})
    assert dialog.workspace_restore_last_session is True
    dialog._restore_tabs_cb.setChecked(False)
    assert dialog.workspace_restore_last_session is False
    restored = IncrementoSettingsDialog({}, current_workspace_restore_last_session=False)
    assert restored.workspace_restore_last_session is False
    defaults = default_shortcuts()
    assert len([key for key in defaults if key.startswith('workspace_')]) == 14
    assert not dialog._shortcut_conflicts()


def test_mcp_settings_default_off_and_restore_both_permissions():
    dialog = IncrementoSettingsDialog({})
    assert dialog.mcp_enabled is False
    assert dialog.mcp_allow_writes is False
    restored = IncrementoSettingsDialog({}, current_mcp_enabled=True, current_mcp_allow_writes=True)
    assert restored.mcp_enabled is True
    assert restored.mcp_allow_writes is True
    restored._mcp_writes_cb.setChecked(False)
    assert restored.mcp_allow_writes is False


def test_bookshelf_display_settings_load_edit_and_restore_the_three_default_stats():
    dialog = IncrementoSettingsDialog({})
    assert dialog.bookshelf_caption_fields == ['read_progress', 'cards_created', 'page_count']
    assert dialog.bookshelf_caption_fields_changed is False
    restored = IncrementoSettingsDialog({}, current_bookshelf_caption_fields=['tags'])
    options = restored._bookshelf_display_options
    assert restored.bookshelf_caption_fields == ['tags']
    options._checkboxes['page_count'].setChecked(True)
    assert restored.bookshelf_caption_fields == ['page_count', 'tags']
    assert restored.bookshelf_caption_fields_changed is True
    options._defaults_button.clicked.emit()
    assert restored.bookshelf_caption_fields == ['read_progress', 'cards_created', 'page_count']
    for checkbox in options._checkboxes.values():
        checkbox.setChecked(False)
    assert restored.bookshelf_caption_fields == []


class _Signal:
    def __init__(self):
        self._callbacks = []

    def connect(self, _callback):
        self._callbacks.append(_callback)

    def emit(self, *args):
        for callback in self._callbacks:
            callback(*args)


class _BaseWidget:
    def __init__(self, *args, **kwargs):
        self._enabled = True
        self._visible = True

    def setVisible(self, visible):
        self._visible = bool(visible)

    def isVisible(self):
        return self._visible

    def setEnabled(self, enabled):
        self._enabled = bool(enabled)

    def isEnabled(self):
        return self._enabled

    def setWordWrap(self, _value):
        return None

    def setFrameShape(self, _value):
        return None

    def setWidgetResizable(self, _value):
        return None

    def setWidget(self, _value):
        return None

    def setContentsMargins(self, *args):
        return None

    def setSpacing(self, _value):
        return None

    def setHorizontalSpacing(self, _value):
        return None

    def setVerticalSpacing(self, _value):
        return None

    def addWidget(self, *args):
        return None

    def addLayout(self, *args):
        return None

    def addStretch(self, *args):
        return None

    def addRow(self, *args):
        return None

    def setToolTip(self, _value):
        return None

    def setPlaceholderText(self, _value):
        return None

    def setMinimumHeight(self, _value):
        return None

    def setMinimumWidth(self, _value):
        return None

    def setMaximumWidth(self, _value):
        return None

    def resize(self, *args):
        return None

    def setWindowTitle(self, _value):
        return None

    def setPixmap(self, _value):
        return None

    def style(self):
        return _Style()

    def accept(self):
        return None

    def reject(self):
        return None

    def __getattr__(self, _name):
        return lambda *args, **kwargs: None


class _Widget(_BaseWidget):
    pass


class _Dialog(_BaseWidget):
    pass


class _Layout(_BaseWidget):
    pass


class _Label(_BaseWidget):
    def __init__(self, text="", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.text = text

    def setText(self, text):
        self.text = str(text)


class _ButtonGroup(_BaseWidget):
    def addButton(self, _button):
        return None


class _CheckBox(_BaseWidget):
    def __init__(self, text="", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.text = text
        self._checked = False
        self.toggled = _Signal()

    def setChecked(self, value):
        changed = self._checked != bool(value)
        self._checked = bool(value)
        if changed:
            self.toggled.emit(self._checked)

    def isChecked(self):
        return self._checked


class _RadioButton(_CheckBox):
    pass


class _LineEdit(_BaseWidget):
    class EchoMode:
        Password = 2

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._text = ""

    def setText(self, value):
        self._text = str(value)

    def text(self):
        return self._text


def test_local_math_settings_need_no_credentials():
    dialog = IncrementoSettingsDialog({})
    assert '_simpletex_app_id' not in vars(dialog)
    assert '_simpletex_secret' not in vars(dialog)


class _PlainTextEdit(_BaseWidget):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._text = ""

    def setPlainText(self, value):
        self._text = str(value)

    def toPlainText(self):
        return self._text


class _Time:
    def __init__(self, hour, minute):
        self.hour, self.minute = hour, minute

    def toString(self, _format):
        return f"{self.hour:02d}:{self.minute:02d}"


class _TimeEdit(_BaseWidget):
    def setTime(self, value):
        self._time = value

    def time(self):
        return self._time


class _ComboBox(_BaseWidget):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._items = []
        self._current_index = 0
        self.currentIndexChanged = _Signal()

    def addItem(self, label, data=None):
        self._items.append((label, data))

    def count(self):
        return len(self._items)

    def itemData(self, index):
        return self._items[index][1]

    def findData(self, data):
        return next((i for i, (_, value) in enumerate(self._items) if value == data), -1)

    def setCurrentIndex(self, index):
        self._current_index = int(index)

    def currentData(self):
        if 0 <= self._current_index < len(self._items):
            return self._items[self._current_index][1]
        return None


class _SpinBase(_BaseWidget):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._min = 0
        self._max = 100
        self._value = 0

    def setRange(self, minimum, maximum):
        self._min = minimum
        self._max = maximum

    def setValue(self, value):
        self._value = max(self._min, min(self._max, value))

    def value(self):
        return self._value

    def minimum(self):
        return self._min

    def maximum(self):
        return self._max

    def setSuffix(self, _value):
        return None


class _DoubleSpinBox(_SpinBase):
    def setDecimals(self, value):
        self._decimals = int(value)

    def decimals(self):
        return getattr(self, "_decimals", 0)

    def setSingleStep(self, value):
        self._step = float(value)

    def singleStep(self):
        return getattr(self, "_step", 0.0)


class _SpinBox(_SpinBase):
    pass


class _PushButton(_BaseWidget):
    def __init__(self, text="", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.text = text
        self.clicked = _Signal()

    def setText(self, value):
        self.text = str(value)


class _ToolButton(_PushButton):
    def setAutoRaise(self, _value):
        return None


class _TabWidget(_BaseWidget):
    def __init__(self, *args):
        super().__init__(*args)
        self.tabs = []

    def addTab(self, widget, label):
        self.tabs.append((widget, label))


class _ScrollArea(_BaseWidget):
    class Shape:
        NoFrame = 0


class _DialogButtonBox(_BaseWidget):
    class StandardButton:
        Ok = 1
        Cancel = 2

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.accepted = _Signal()
        self.rejected = _Signal()
        self._buttons = {self.StandardButton.Ok: _PushButton(), self.StandardButton.Cancel: _PushButton()}

    def button(self, which):
        return self._buttons[which]


class _KeySequence:
    class SequenceFormat:
        PortableText = 0

    def __init__(self, text=""):
        self._text = str(text)

    def toString(self, _format=None):
        return self._text


class _KeySequenceEdit(_BaseWidget):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._sequence = _KeySequence("")

    def setKeySequence(self, sequence):
        self._sequence = sequence

    def keySequence(self):
        return self._sequence

    def clear(self):
        self._sequence = _KeySequence("")


class _Style:
    class StandardPixmap:
        SP_MessageBoxWarning = 1

    class _Icon:
        def pixmap(self, *_args):
            return None

    def standardIcon(self, _pixmap):
        return self._Icon()


_qt_module = types.ModuleType("aqt.qt")
_qt_module.QButtonGroup = _ButtonGroup
_qt_module.QCheckBox = _CheckBox
_qt_module.QComboBox = _ComboBox
_qt_module.QCompleter = _BaseWidget
_qt_module.QDialog = _Dialog
_qt_module.QDialogButtonBox = _DialogButtonBox
_qt_module.QFormLayout = _Layout
_qt_module.QFrame = _Widget
_qt_module.QGridLayout = _Layout
_qt_module.QHBoxLayout = _Layout
_qt_module.QKeySequence = _KeySequence
_qt_module.QKeySequenceEdit = _KeySequenceEdit
_qt_module.QLabel = _Label
_qt_module.QLineEdit = _LineEdit
_qt_module.QPlainTextEdit = _PlainTextEdit
_qt_module.QPushButton = _PushButton
_qt_module.QRadioButton = _RadioButton
_qt_module.QScrollArea = _ScrollArea
_qt_module.QStyle = _Style
_qt_module.QDoubleSpinBox = _DoubleSpinBox
_qt_module.QSpinBox = _SpinBox
_qt_module.QTabWidget = _TabWidget
_qt_module.QToolButton = _ToolButton
_qt_module.QTime = _Time
_qt_module.QTimeEdit = _TimeEdit
_qt_module.QTimer = _BaseWidget
_qt_module.QVBoxLayout = _Layout
_qt_module.QWidget = _Widget
_qt_module.Qt = types.SimpleNamespace(TextFormat=types.SimpleNamespace(PlainText=0))

_aqt_module = types.ModuleType("aqt")
_aqt_module.qt = _qt_module
_aqt_module.mw = types.SimpleNamespace(addonManager=None)

_original_modules = {
    name: sys.modules.get(name)
    for name in ("aqt", "aqt.qt")
}
sys.modules["aqt"] = _aqt_module
sys.modules["aqt.qt"] = _qt_module


_SPEC = importlib.util.spec_from_file_location(
    "_incremento_settings_dialog",
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "frontend", "settings_dialog.py")
    ),
)
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules["_incremento_settings_dialog"] = _MOD
try:
    _SPEC.loader.exec_module(_MOD)
finally:
    for _name, _original in _original_modules.items():
        if _original is None:
            sys.modules.pop(_name, None)
        else:
            sys.modules[_name] = _original

IncrementoSettingsDialog = _MOD.IncrementoSettingsDialog
default_shortcuts = _MOD.default_shortcuts
resolved_runtime_shortcuts = _MOD.resolved_runtime_shortcuts
SHORTCUT_ACTION_SPECS = _MOD.SHORTCUT_ACTION_SPECS


@pytest.fixture(autouse=True)
def _stub_qt_settings_search(monkeypatch):
    # Navigation is exercised with real Qt in test_settings_layout.py.
    monkeypatch.setattr(IncrementoSettingsDialog, "_make_settings_search", lambda self: _Widget())


def test_review_settings_can_restore_and_toggle_the_study_workspace():
    default = IncrementoSettingsDialog({})
    assert default.study_workspace_enabled is False
    enabled = IncrementoSettingsDialog({}, current_study_workspace_enabled=True)
    assert enabled.study_workspace_enabled is True
    enabled._study_workspace_enabled_cb.setChecked(False)
    assert enabled.study_workspace_enabled is False


def test_search_settings_default_to_google_and_private_and_restore_saved_choices():
    dialog = IncrementoSettingsDialog({})
    assert dialog.web_search_engine == "google"
    assert dialog.search_remember_logins is False
    restored = IncrementoSettingsDialog({}, current_web_search_engine="duckduckgo", current_search_remember_logins=True)
    assert restored.web_search_engine == "duckduckgo"
    assert restored.search_remember_logins is True
    restored._web_search_engine_combo.setCurrentIndex(0)
    restored._search_remember_logins_cb.setChecked(False)
    assert restored.web_search_engine == "google"
    assert restored.search_remember_logins is False


def test_companion_browser_defaults_to_chrome_and_can_select_firefox():
    dialog = IncrementoSettingsDialog({})
    assert dialog.companion_browser == "chrome"
    combo = dialog._companion_browser_combo
    assert [combo.itemData(i) for i in range(combo.count())] == ["chrome", "firefox"]
    combo.setCurrentIndex(combo.findData("firefox"))
    assert dialog.companion_browser == "firefox"
    restored = IncrementoSettingsDialog({}, current_companion_browser="firefox")
    assert restored.companion_browser == "firefox"


def test_extension_setup_uses_the_current_choice_without_saving_settings(monkeypatch):
    shown = []
    monkeypatch.setitem(sys.modules, "companion_setup", types.SimpleNamespace(
        show_companion_setup=lambda browser, parent: shown.append((browser, parent))))
    dialog = IncrementoSettingsDialog({})
    dialog._companion_setup_button.clicked.emit()
    dialog._companion_browser_combo.setCurrentIndex(1)
    dialog._companion_setup_button.clicked.emit()
    assert shown == [("chrome", dialog), ("firefox", dialog)]


@pytest.mark.parametrize("saved", ["00:00", "04:00", "05:45", "23:59"])
def test_review_settings_loads_shared_cutoff_and_exposes_edits(saved):
    dialog = IncrementoSettingsDialog({}, current_day_end_time=saved)

    assert dialog.day_end_time == saved
    assert dialog._day_end_edit.isVisible()
    dialog._day_end_edit.setTime(_Time(2, 15))
    assert dialog.day_end_time == "02:15"


@pytest.mark.parametrize("accepted,save_fails", [(True, False), (False, False), (True, True)], ids=["save", "cancel", "save-failed"])
@pytest.mark.parametrize('edit_annotation_default', [False, True], ids=['keep-reader-default', 'edit-reader-default'])
@pytest.mark.parametrize('edit_bookshelf_display', [False, True], ids=['keep-bookshelf-display', 'edit-bookshelf-display'])
def test_settings_cutoff_changes_only_on_ok_and_preserves_presets(accepted, save_fails, edit_annotation_default, edit_bookshelf_display):
    import ast
    import builtins
    import copy
    from pathlib import Path
    from types import SimpleNamespace
    import config_service

    path = Path(__file__).resolve().parents[1] / "__init__.py"
    tree = ast.parse(path.read_text())
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "openSettingsFunction")
    helper = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_save_settings_with_language_pack")
    namespace = {n.id: Mock(name=n.id) for n in ast.walk(function) if isinstance(n, ast.Name)}
    namespace.update(vars(builtins))
    saved = config_service.normalize_config({
        "companion_browser": "chrome", "day_end_time": "05:30", "dialog": {"day_end_time": "06:00"},
        "reading_reminder_minutes": 15,
        "card_reminder_seconds": 25,
        "card_reminder_note_types": ["Cloze"],
        "scheduler_presets": {"Evening": {"day_end_time": "23:00"}},
        "future_setting": {"keep": True},
        "pdf_focus_mode": True,
        "epub_focus_mode": True,
        "study_workspace_enabled": False,
        "bookshelf_caption_fields": ['tags'],
        "bookshelf_reading_queue_by_profile": {'A': [1, 2]},
        "bookshelf_list_order_by_profile": {'A': [5, 6], 'B': [3, 1]},
        "bookshelf_selected_list_by_profile": {'A': 5, 'B': 3},
        "reader_default_highlight_color_by_profile": {'A': 'yellow', 'B': 'purple'},
    })
    original = copy.deepcopy(saved)
    manager = Mock()
    manager.getConfig.side_effect = lambda _name: saved
    if save_fails:
        manager.writeConfig.side_effect = OSError("Synthetic save failure")
    col = Mock()
    col.models.all_names_and_ids.return_value = []

    def open_dialog(shortcuts, **kwargs):
        # A background side pane can change its own controls while Settings is open.
        saved['pdf_toolbar_by_profile'] = {'A': {'active': True, 'items': ['search']}}
        saved['pdf_controls_collapsed_by_profile'] = {'A': {'main': False, 'side': True}}
        saved['epub_controls_collapsed_by_profile'] = {'A': {'main': False}}
        saved['bookshelf_caption_fields'] = ['reason']
        saved['bookshelf_sort_by_profile'] = {'A': {'mode': 'priority', 'reverse': True, 'random_seed': 0}}
        saved['bookshelf_reading_queue_by_profile'] = {'A': [2, 1]}
        saved['bookshelf_list_order_by_profile']['A'] = [6, 5]
        saved['bookshelf_selected_list_by_profile']['A'] = 6
        saved['reader_default_highlight_color_by_profile']['A'] = '#abcdef'
        saved['pdf_link_preview_size_by_profile'] = {'A': {'width': 760, 'height': 500}}
        saved['study_layout_by_profile'] = {'A': {'book': {'focus': True, 'horizontal': .65}}}
        saved['workspace_layouts'] = {'A': {'Desk': {
            'version': 1, 'state': 'UXQ=', 'geometry': 'UXQ=',
            'panes': [{'name': 'incremento_writing_dock', 'kind': 'writing', 'card_id': 42}]}}}
        assert kwargs["current_companion_browser"] == "chrome"
        assert kwargs["current_web_search_engine"] == "google"
        assert kwargs["current_search_remember_logins"] is False
        assert kwargs["current_day_end_time"] == "05:30"
        assert kwargs["current_reading_reminder_minutes"] == 15
        assert kwargs["current_card_reminder_seconds"] == 25
        assert kwargs["current_card_reminder_note_types"] == ["Cloze"]
        assert kwargs["current_pdf_focus_mode"] is True
        assert kwargs["current_epub_focus_mode"] is True
        assert kwargs["current_button_hover_help"] is True
        assert kwargs['current_study_workspace_enabled'] is False
        assert kwargs['current_reader_default_highlight_color'] == 'yellow'
        assert kwargs['current_bookshelf_caption_fields'] == ['tags']
        dialog = IncrementoSettingsDialog(shortcuts, current_day_end_time=kwargs["current_day_end_time"],
            current_reading_reminder_minutes=kwargs["current_reading_reminder_minutes"],
            current_card_reminder_seconds=kwargs["current_card_reminder_seconds"],
            current_card_reminder_note_types=kwargs["current_card_reminder_note_types"],
            current_pdf_focus_mode=kwargs["current_pdf_focus_mode"],
            current_epub_focus_mode=kwargs["current_epub_focus_mode"],
            current_study_workspace_enabled=kwargs['current_study_workspace_enabled'],
            current_bookshelf_caption_fields=kwargs['current_bookshelf_caption_fields'])
        if edit_bookshelf_display:
            dialog._bookshelf_display_options.set_fields(None)
        dialog._study_workspace_enabled_cb.setChecked(True)
        if edit_annotation_default:
            combo = dialog._reader_default_highlight_color_combo
            combo.setCurrentIndex(combo.findData('green'))
        dialog._pdf_focus_mode_cb.setChecked(False)
        dialog._epub_focus_mode_cb.setChecked(False)
        dialog._button_hover_help_cb.setChecked(False)
        dialog._day_end_edit.setTime(_Time(0, 0))
        dialog._reading_reminder_minutes_spin.setValue(20)
        dialog._card_reminder_minutes_spin.setValue(2.5)
        dialog._companion_browser_combo.setCurrentIndex(1)
        dialog._web_search_engine_combo.setCurrentIndex(1)
        dialog._search_remember_logins_cb.setChecked(True)
        dialog.exec = lambda: accepted
        return dialog

    namespace.update({
        "__name__": "incremento", "copy": copy,
        "mw": SimpleNamespace(addonManager=manager, col=col, state="overview"),
        "IncrementoSettingsDialog": open_dialog,
        "configured_priority_lower_is_more_important": lambda _cfg: True,
        "configured_companion_browser": config_service.configured_companion_browser,
        "_load_addon_config": config_service.load_addon_config,
        "_save_addon_config": config_service.save_addon_config,
        "_current_profile_name": lambda: 'A',
    })
    namespace['_epub_dock_mod'].configured_epub_focus_mode.side_effect = lambda cfg: cfg['epub_focus_mode']
    namespace['_pdf_dock_mod'].configured_pdf_focus_mode.side_effect = lambda cfg: cfg['pdf_focus_mode']
    namespace['_pdf_dock_mod'].configured_reader_default_highlight_color.side_effect = config_service.configured_reader_default_highlight_color
    exec(compile(ast.Module(body=[helper, function], type_ignores=[]), str(path), "exec"), namespace)
    namespace["openSettingsFunction"]()

    assert saved == {**original, 'pdf_toolbar_by_profile': {'A': {'active': True, 'items': ['search']}},
                     'pdf_controls_collapsed_by_profile': {'A': {'main': False, 'side': True}},
                     'bookshelf_caption_fields': ['reason'],
                     'bookshelf_sort_by_profile': {'A': {'mode': 'priority', 'reverse': True, 'random_seed': 0}},
                     'bookshelf_reading_queue_by_profile': {'A': [2, 1]},
                     'bookshelf_list_order_by_profile': {'A': [6, 5], 'B': [3, 1]},
                     'bookshelf_selected_list_by_profile': {'A': 6, 'B': 3},
                     'pdf_link_preview_size_by_profile': {'A': {'width': 760, 'height': 500}},
                     'reader_default_highlight_color_by_profile': {'A': '#abcdef', 'B': 'purple'},
                     'epub_controls_collapsed_by_profile': {'A': {'main': False}},
                     'study_layout_by_profile': {'A': {'book': {'focus': True, 'horizontal': .65}}},
                     'workspace_layouts': {'A': {'Desk': {
                         'version': 1, 'state': 'UXQ=', 'geometry': 'UXQ=',
                         'panes': [{'name': 'incremento_writing_dock', 'kind': 'writing', 'card_id': 42}]}}}}
    if accepted and not save_fails:
        stored = manager.writeConfig.call_args.args[1]
        assert stored["companion_browser"] == "firefox"
        assert stored["web_search_engine"] == "duckduckgo"
        assert stored["search_remember_logins"] is True
        assert stored["pdf_focus_mode"] is False
        assert stored["epub_focus_mode"] is False
        assert stored["button_hover_help"] is False
        namespace['_pdf_dock_mod'].apply_pdf_button_hints.assert_called_once_with(stored)
        namespace['_epub_dock_mod'].apply_epub_button_hints.assert_called_once_with(stored)
        namespace['_refresh_open_editor_button_hints'].assert_called_once_with(False)
        assert stored['bookshelf_caption_fields'] == (
            ['read_progress', 'cards_created', 'page_count'] if edit_bookshelf_display else ['reason'])
        assert stored['bookshelf_sort_by_profile'] == saved['bookshelf_sort_by_profile']
        assert stored['bookshelf_reading_queue_by_profile'] == {'A': [2, 1]}
        assert stored['bookshelf_list_order_by_profile'] == {'A': [6, 5], 'B': [3, 1]}
        assert stored['bookshelf_selected_list_by_profile'] == {'A': 6, 'B': 3}
        assert stored['study_workspace_enabled'] is True
        namespace['_study_workspace_mod'].apply_settings.assert_called_once_with(stored)
        assert stored['reader_default_highlight_color_by_profile'] == {
            'A': 'green' if edit_annotation_default else '#abcdef', 'B': 'purple'}
        namespace['_epub_dock_mod'].apply_epub_focus_preference.assert_called_once_with(stored)
        assert stored['pdf_controls_collapsed_by_profile'] == {'A': {'main': False, 'side': True}}
        assert stored['epub_controls_collapsed_by_profile'] == {'A': {'main': False}}
        assert stored['pdf_link_preview_size_by_profile'] == saved['pdf_link_preview_size_by_profile']
        assert stored['study_layout_by_profile'] == saved['study_layout_by_profile']
        assert stored['workspace_layouts'] == saved['workspace_layouts']
        namespace['_pdf_dock_mod'].apply_pdf_focus_preference.assert_called_once_with(stored)
        namespace["_selection_search_mod"].configure_search.assert_called_once_with(stored)
        namespace["_configure_companion_browser"].assert_called_once_with(stored)
        assert stored["day_end_time"] == "00:00"
        assert stored["reading_reminder_minutes"] == 20
        assert stored["card_reminder_seconds"] == 150
        assert stored["card_reminder_note_types"] == ["Cloze"]
        namespace["_timer_mod"].configure_card_timer.assert_called_once_with(stored)
        namespace["_reading_timer"].set_reminder_minutes.assert_called_once_with(20)
        assert stored["scheduler_presets"] == original["scheduler_presets"]
        assert stored["dialog"] == original["dialog"]
        assert stored["future_setting"] == {"keep": True}
    else:
        if not accepted:
            manager.writeConfig.assert_not_called()
        namespace["_configure_companion_browser"].assert_not_called()
        namespace["_selection_search_mod"].configure_search.assert_not_called()
        namespace["_reading_timer"].set_reminder_minutes.assert_not_called()
        namespace["_timer_mod"].configure_card_timer.assert_not_called()
        namespace['_pdf_dock_mod'].apply_pdf_focus_preference.assert_not_called()
        namespace['_study_workspace_mod'].apply_settings.assert_not_called()
        namespace['_pdf_dock_mod'].refresh_default_highlight_color.assert_not_called()


@pytest.mark.parametrize("choice,expected", [("auto", "auto"),("hr", "hr"),("zh_CN", "zh-Hans")])
def test_language_tab_loads_selection_as_stable_code(choice, expected):
    dialog = IncrementoSettingsDialog({}, current_ui_language=choice)
    assert dialog.ui_language == expected
    assert dialog._language_combo._items == [
        ("Automatic — follow Anki", "auto"), ("English", "en"),
        ("Hrvatski", "hr"), ("简体中文", "zh-Hans"),
    ]
    assert dialog._tabs.tabs[0][1] == "Language"


def test_language_selection_is_only_a_draft_until_settings_are_accepted():
    from backend import i18n
    before = i18n.get_locale()
    dialog = IncrementoSettingsDialog({}, current_ui_language="en")
    dialog._language_combo.setCurrentIndex(2)
    assert dialog.ui_language == "hr"
    dialog.reject()
    assert i18n.get_locale() == before
    assert "restart Anki" in dialog._language_restart_hint.text


def test_language_tab_can_be_found_and_language_names_read_in_chinese(monkeypatch):
    from backend import i18n
    monkeypatch.setattr(i18n, "_translator", i18n.Translator("zh-Hans"))
    dialog = IncrementoSettingsDialog({}, current_ui_language="zh-Hans")
    assert dialog._tabs.tabs[0][1] == "语言 / Language"
    assert dialog._language_combo._items[1:] == [("English", "en"),("Hrvatski", "hr"),("简体中文", "zh-Hans")]


class TestIncrementoSettingsDialogDefaultTopicAFactor:
    def test_initializes_default_topic_a_factor_spin(self):
        dialog = IncrementoSettingsDialog({}, current_default_topic_a_factor=4.25)
        assert dialog._default_topic_a_factor_spin.value() == 4.25
        assert dialog._default_topic_a_factor_spin.minimum() == 1.1
        assert dialog._default_topic_a_factor_spin.maximum() == 100.0
        assert dialog._default_topic_a_factor_spin.decimals() == 3
        assert dialog._default_topic_a_factor_spin.singleStep() == 0.1

    def test_clamps_out_of_range_default_topic_a_factor(self):
        low = IncrementoSettingsDialog({}, current_default_topic_a_factor=0.5)
        high = IncrementoSettingsDialog({}, current_default_topic_a_factor=250.0)
        assert low.default_topic_a_factor == 1.1
        assert high.default_topic_a_factor == 100.0

    def test_exposes_default_topic_a_factor_for_save(self):
        dialog = IncrementoSettingsDialog({}, current_default_topic_a_factor=3.5)
        dialog._default_topic_a_factor_spin.setValue(6.7894)
        assert dialog.default_topic_a_factor == 6.789


class TestIncrementoSettingsDialogTopicAdjustments:
    def test_initializes_topic_adjustment_spins(self):
        dialog = IncrementoSettingsDialog(
            {},
            current_topic_more_adjustment_percent=15.5,
            current_topic_less_adjustment_percent=22.0,
        )
        assert dialog.topic_more_adjustment_percent == 15.5
        assert dialog.topic_less_adjustment_percent == 22.0
        assert dialog._topic_more_adjustment_percent_spin.minimum() == 0.0
        assert dialog._topic_more_adjustment_percent_spin.maximum() == 100.0
        assert dialog._topic_less_adjustment_percent_spin.minimum() == 0.0
        assert dialog._topic_less_adjustment_percent_spin.maximum() == 100.0

    def test_topic_adjustment_spins_default_to_ten_percent(self):
        dialog = IncrementoSettingsDialog({})
        assert dialog.topic_more_adjustment_percent == 10.0
        assert dialog.topic_less_adjustment_percent == 10.0

    def test_topic_adjustment_spins_clamp_for_save(self):
        low = IncrementoSettingsDialog(
            {},
            current_topic_more_adjustment_percent=-5,
        )
        high = IncrementoSettingsDialog(
            {},
            current_topic_less_adjustment_percent=150,
        )
        assert low.topic_more_adjustment_percent == 0.0
        assert high.topic_less_adjustment_percent == 100.0


class TestIncrementoSettingsDialogLearningLeech:
    def test_defaults_and_edits_are_exposed_for_save(self):
        dialog = IncrementoSettingsDialog({})
        assert (dialog.learning_leech_enabled, dialog.learning_leech_threshold,
                dialog.learning_leech_tag) == (False, 5, "learning_leech")
        assert not dialog._learning_leech_threshold_spin.isEnabled()
        dialog._learning_leech_enabled_cb.setChecked(True)
        dialog._learning_leech_threshold_spin.setValue(8)
        dialog._learning_leech_tag_edit.setText(" needs::rewrite ")
        assert dialog._learning_leech_threshold_spin.isEnabled()
        assert (dialog.learning_leech_enabled, dialog.learning_leech_threshold,
                dialog.learning_leech_tag) == (True, 8, "needs::rewrite")

    def test_loads_saved_values(self):
        dialog = IncrementoSettingsDialog({}, current_learning_leech_enabled=True,
            current_learning_leech_threshold=7, current_learning_leech_tag="rewrite")
        assert (dialog.learning_leech_enabled, dialog.learning_leech_threshold,
                dialog.learning_leech_tag) == (True, 7, "rewrite")

    @pytest.mark.parametrize("invalid", ["two tags", "bad\u0000tag", "::", "x" * 256])
    def test_invalid_tag_blocks_save(self, invalid):
        dialog = IncrementoSettingsDialog({})
        dialog.accept = Mock()
        dialog._learning_leech_tag_edit.setText(invalid)
        assert not dialog._accept_if_shortcuts_valid()
        dialog.accept.assert_not_called()
        assert dialog._learning_leech_tag_error.isVisible()
        dialog._learning_leech_tag_edit.setText("learning_leech")
        assert dialog._accept_if_shortcuts_valid()
        dialog.accept.assert_called_once()


    def test_settings_entrypoint_loads_and_persists_learning_leech(self):
        import ast
        from pathlib import Path
        from types import SimpleNamespace
        import config_service

        path = Path(__file__).resolve().parents[1] / "__init__.py"
        tree = ast.parse(path.read_text())
        function = next(node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "openSettingsFunction")
        namespace = {node.id: Mock(name=node.id) for node in ast.walk(function) if isinstance(node, ast.Name)}
        manager = Mock()
        manager.getConfig.return_value = {"learning_leech_enabled": True,
            "learning_leech_threshold": 7, "learning_leech_tag": "saved_tag", "future": 42}
        col = Mock()
        col.models.all_names_and_ids.return_value = []

        def open_dialog(shortcuts, **kwargs):
            values = {key: kwargs[key] for key in ("current_learning_leech_enabled",
                "current_learning_leech_threshold", "current_learning_leech_tag")}
            assert tuple(values.values()) == (True, 7, "saved_tag")
            dialog = IncrementoSettingsDialog(shortcuts, **values)
            dialog._learning_leech_threshold_spin.setValue(5)
            dialog._learning_leech_tag_edit.setText("learning_leech")
            dialog.exec = Mock(return_value=True)
            return dialog

        class Saved(BaseException):
            pass

        def save(cfg, *_args, **_kwargs):
            config_service.save_addon_config(manager, "incremento", cfg)
            raise Saved

        namespace.update({"__name__": "incremento", "mw": SimpleNamespace(addonManager=manager, col=col),
            "copy": __import__("copy"), "Exception": Exception, "sorted": sorted,
            "IncrementoSettingsDialog": open_dialog, "_load_addon_config": config_service.load_addon_config,
            "_save_settings_with_language_pack": save})
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), "exec"), namespace)
        with pytest.raises(Saved):
            namespace["openSettingsFunction"]()
        stored = manager.writeConfig.call_args.args[1]
        assert (stored["learning_leech_enabled"], stored["learning_leech_threshold"],
                stored["learning_leech_tag"]) == (True, 5, "learning_leech")
        assert stored["future"] == 42


class TestIncrementoSettingsDialogTopicDoneTag:
    def test_defaults_to_topic_done(self):
        assert IncrementoSettingsDialog({}).topic_done_tag == "topic/done"

    def test_loads_custom_tag_and_exposes_edited_tag_for_save(self):
        dialog = IncrementoSettingsDialog({}, current_topic_done_tag="reading::finished")
        assert dialog._topic_done_tag_edit.text() == "reading::finished"
        dialog._topic_done_tag_edit.setText("  reference/completed  ")
        assert dialog.topic_done_tag == "reference/completed"
        dialog._topic_done_tag_edit.setText("")
        assert dialog.topic_done_tag == "topic/done"

    @pytest.mark.parametrize("invalid", ["two tags", "bad\u0000tag", "::", "x" * 256])
    def test_invalid_done_tag_blocks_save_until_corrected(self, invalid):
        dialog = IncrementoSettingsDialog({})
        dialog.accept = Mock()
        dialog._topic_done_tag_edit.setText(invalid)
        assert dialog._accept_if_shortcuts_valid() is False
        dialog.accept.assert_not_called()
        assert "tag" in dialog._topic_done_tag_error.text.lower()
        dialog._topic_done_tag_edit.setText("reading::finished")
        assert dialog._accept_if_shortcuts_valid() is True
        dialog.accept.assert_called_once()

    def test_settings_entrypoint_loads_and_persists_selected_tag(self):
        import ast
        from pathlib import Path
        from types import SimpleNamespace
        import config_service

        # Execute the actual root settings adapter without importing its Anki
        # startup hooks. Stop at the persistence boundary before UI refreshes.
        path = Path(__file__).resolve().parents[1] / "__init__.py"
        function = next(
            node for node in ast.parse(path.read_text()).body
            if isinstance(node, ast.FunctionDef) and node.name == "openSettingsFunction"
        )
        namespace = {node.id: Mock(name=node.id) for node in ast.walk(function) if isinstance(node, ast.Name)}
        manager = Mock()
        manager.getConfig.return_value = {"topic_done_tag": "saved/done", "future_setting": {"keep": True}}
        col = Mock()
        col.models.all_names_and_ids.return_value = []

        def open_dialog(shortcuts, **kwargs):
            assert kwargs["current_topic_done_tag"] == "saved/done"
            dialog = IncrementoSettingsDialog(shortcuts, current_topic_done_tag=kwargs["current_topic_done_tag"])
            dialog._topic_done_tag_edit.setText("reading::finished")
            dialog.exec = Mock(return_value=True)
            return dialog

        class Saved(BaseException):
            pass

        def save(addon_manager, package, config):
            config_service.save_addon_config(addon_manager, package, config)
            raise Saved

        namespace.update({
            "__name__": "incremento", "mw": SimpleNamespace(addonManager=manager, col=col),
            "copy": __import__("copy"), "Exception": Exception,
            "dict": dict, "str": str,
            "sorted": sorted, "IncrementoSettingsDialog": open_dialog,
            "_configured_topic_done_tag": config_service.configured_topic_done_tag,
            "_load_addon_config": config_service.load_addon_config, "_save_addon_config": save,
        })
        save_helper = next(node for node in ast.parse(path.read_text()).body
                           if isinstance(node, ast.FunctionDef) and node.name == "_save_settings_with_language_pack")
        exec(compile(ast.Module(body=[save_helper, function], type_ignores=[]), str(path), "exec"), namespace)
        with pytest.raises(Saved):
            namespace["openSettingsFunction"]()
        stored = manager.writeConfig.call_args.args[1]
        assert stored["topic_done_tag"] == "reading::finished"
        assert stored["future_setting"] == {"keep": True}


class TestIncrementoSettingsDialogTopicMaximumInterval:
    def test_defaults_to_anki_hundred_year_cap(self):
        dialog = IncrementoSettingsDialog({})
        assert dialog.topic_maximum_interval_days == 36500
        assert dialog._topic_maximum_interval_days_spin.minimum() == 1
        assert dialog._topic_maximum_interval_days_spin.maximum() == 36500

    def test_reads_and_clamps_topic_maximum_interval(self):
        configured = IncrementoSettingsDialog(
            {},
            current_topic_maximum_interval_days=120,
        )
        too_high = IncrementoSettingsDialog(
            {},
            current_topic_maximum_interval_days=99999,
        )
        assert configured.topic_maximum_interval_days == 120
        assert too_high.topic_maximum_interval_days == 36500


class TestIncrementoSettingsDialogExtractionHighlight:
    def test_pdf_highlight_delete_x_can_be_hidden_and_restored(self):
        dialog = IncrementoSettingsDialog({}, current_pdf_show_highlight_delete_buttons=False)
        assert dialog.pdf_show_highlight_delete_buttons is False
        dialog._pdf_show_highlight_delete_buttons_cb.setChecked(True)
        assert dialog.pdf_show_highlight_delete_buttons is True

    def test_highlight_when_extracting_defaults_enabled(self):
        dialog = IncrementoSettingsDialog({})
        assert dialog.extract_highlight_when_extracting is True

    def test_highlight_when_extracting_respects_current_value(self):
        dialog = IncrementoSettingsDialog(
            {},
            current_extract_highlight_when_extracting=False,
        )
        assert dialog.extract_highlight_when_extracting is False


class TestIncrementoSettingsDialogPdfHighlightExtractField:
    def test_pdf_highlight_extract_field_defaults_to_first_field(self):
        dialog = IncrementoSettingsDialog({})
        assert dialog.pdf_highlight_extract_field == 1

    def test_pdf_highlight_extract_field_respects_current_value(self):
        dialog = IncrementoSettingsDialog({}, current_pdf_highlight_extract_field=4)
        assert dialog._pdf_highlight_extract_field_spin.value() == 4
        assert dialog.pdf_highlight_extract_field == 4

    def test_pdf_highlight_extract_field_clamps_to_safe_range(self):
        low = IncrementoSettingsDialog({}, current_pdf_highlight_extract_field=-2)
        high = IncrementoSettingsDialog({}, current_pdf_highlight_extract_field=99)
        assert low.pdf_highlight_extract_field == 1
        assert high.pdf_highlight_extract_field == 20


class TestIncrementoSettingsDialogPdfSnapshotAutoField:
    def test_remembered_snapshot_field_defaults_disabled(self):
        dialog = IncrementoSettingsDialog({})
        assert dialog.pdf_snapshot_auto_field_enabled is False

    def test_remembered_snapshot_field_can_be_disabled_from_settings(self):
        dialog = IncrementoSettingsDialog(
            {},
            current_pdf_snapshot_auto_field_enabled=True,
        )
        assert dialog._pdf_snapshot_auto_field_enabled_cb.isChecked() is True

        dialog._pdf_snapshot_auto_field_enabled_cb.setChecked(False)

        assert dialog.pdf_snapshot_auto_field_enabled is False

    def test_settings_entrypoint_loads_and_saves_snapshot_auto_field(self):
        import ast
        from pathlib import Path

        source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
        function = next(
            node
            for node in ast.parse(source).body
            if isinstance(node, ast.FunctionDef)
            and node.name == "openSettingsFunction"
        )
        function_source = ast.get_source_segment(source, function)

        assert (
            "current_pdf_snapshot_auto_field_enabled="
            "_pdf_dock_mod.configured_pdf_snapshot_auto_field_enabled(cfg)"
        ) in function_source
        assert (
            'cfg["pdf_snapshot_auto_field_enabled"] = '
            "dlg.pdf_snapshot_auto_field_enabled"
        ) in function_source


class TestIncrementoSettingsDialogPdfLinkHoverPreview:
    def test_pdf_citation_numbering_defaults_to_printed(self):
        dialog = IncrementoSettingsDialog({})

        assert dialog.pdf_citation_page_numbering == "printed"

    @pytest.mark.parametrize("mode", ["printed", "pdf", "both"])
    def test_pdf_citation_numbering_loads_saved_value_and_allows_switching(self, mode):
        dialog = IncrementoSettingsDialog({}, current_pdf_citation_page_numbering=mode)
        combo = dialog._pdf_citation_page_numbering_combo

        assert dialog.pdf_citation_page_numbering == mode
        assert [combo.itemData(i) for i in range(combo.count())] == ["printed", "pdf", "both"]
        combo.setCurrentIndex(1)
        assert dialog.pdf_citation_page_numbering == "pdf"

    def test_settings_entrypoint_loads_and_saves_pdf_citation_numbering(self):
        import ast
        from pathlib import Path

        source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
        function = next(node for node in ast.parse(source).body
                        if isinstance(node, ast.FunctionDef) and node.name == "openSettingsFunction")
        function_source = ast.get_source_segment(source, function)

        assert "current_pdf_citation_page_numbering=_pdf_dock_mod.configured_pdf_citation_page_numbering(cfg)" in function_source
        assert 'cfg["pdf_citation_page_numbering"] = dlg.pdf_citation_page_numbering' in function_source

    def test_pdf_link_hover_preview_defaults_enabled(self):
        dialog = IncrementoSettingsDialog({})

        assert dialog.pdf_link_hover_preview_enabled is True

    def test_pdf_link_hover_preview_can_be_disabled(self):
        dialog = IncrementoSettingsDialog(
            {},
            current_pdf_link_hover_preview_enabled=False,
        )

        assert dialog._pdf_link_hover_preview_enabled_cb.isChecked() is False
        dialog._pdf_link_hover_preview_enabled_cb.setChecked(True)
        assert dialog.pdf_link_hover_preview_enabled is True

    def test_pdf_context_rows_default_and_saved_value(self):
        default_dialog = IncrementoSettingsDialog({})
        configured_dialog = IncrementoSettingsDialog(
            {},
            current_pdf_context_rows=9,
        )

        assert default_dialog.pdf_context_rows == 5
        assert configured_dialog._pdf_context_rows_spin.value() == 9
        configured_dialog._pdf_context_rows_spin.setValue(12)
        assert configured_dialog.pdf_context_rows == 12

    def test_settings_entrypoint_loads_and_saves_pdf_link_hover_preview(self):
        import ast
        from pathlib import Path

        source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
        function = next(
            node
            for node in ast.parse(source).body
            if isinstance(node, ast.FunctionDef)
            and node.name == "openSettingsFunction"
        )
        function_source = ast.get_source_segment(source, function)

        assert (
            "current_pdf_link_hover_preview_enabled="
            'bool(cfg.get("pdf_link_hover_preview_enabled", True))'
        ) in function_source
        assert (
            'cfg["pdf_link_hover_preview_enabled"] = '
            "dlg.pdf_link_hover_preview_enabled"
        ) in function_source
        assert (
            "current_pdf_context_rows="
            "_pdf_dock_mod.configured_pdf_context_rows(cfg)"
        ) in function_source
        assert 'cfg["pdf_context_rows"] = dlg.pdf_context_rows' in function_source


class TestIncrementoSettingsDialogExtractDefaultType:
    def test_new_extracts_default_to_item(self):
        assert IncrementoSettingsDialog({}).extract_default_type == "item"

    @pytest.mark.parametrize("kind", ["item", "topic", "none"])
    def test_selected_classification_round_trips(self, kind):
        dialog = IncrementoSettingsDialog({}, current_extract_default_type=kind)
        assert dialog.extract_default_type == kind
        combo = dialog._extract_default_type_combo
        combo.setCurrentIndex(combo.findData("none"))
        assert dialog.extract_default_type == "none"

    def test_settings_entry_point_loads_and_saves_default_type(self):
        import ast
        from pathlib import Path

        source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
        function = next(
            node for node in ast.parse(source).body
            if isinstance(node, ast.FunctionDef) and node.name == "openSettingsFunction"
        )
        settings_source = ast.get_source_segment(source, function)
        assert (
            "current_extract_default_type=_add_card_dock_mod.configured_extract_default_type(cfg)"
        ) in settings_source
        assert 'cfg["extract_default_type"] = dlg.extract_default_type' in settings_source


class TestIncrementoSettingsDialogExtractCopySourceTags:
    def test_checkbox_reflects_incoming_value(self):
        dialog = IncrementoSettingsDialog(
            {},
            current_extract_copy_source_tags=True,
        )
        assert dialog._extract_copy_source_tags_cb.isChecked() is True

    def test_property_returns_saved_value(self):
        dialog = IncrementoSettingsDialog({})
        dialog._extract_copy_source_tags_cb.setChecked(True)
        assert dialog.extract_copy_source_tags is True


class TestIncrementoSettingsDialogTimerCompletionBeep:
    def test_checkbox_defaults_enabled(self):
        dialog = IncrementoSettingsDialog({})
        assert dialog.timer_completion_beep is True

    def test_checkbox_reflects_incoming_value(self):
        dialog = IncrementoSettingsDialog(
            {},
            current_timer_completion_beep=False,
        )
        assert dialog._timer_completion_beep_cb.isChecked() is False

    def test_property_returns_saved_value(self):
        dialog = IncrementoSettingsDialog({})
        dialog._timer_completion_beep_cb.setChecked(False)
        assert dialog.timer_completion_beep is False


class TestIncrementoSettingsDialogDeckBrowserTagCharts:
    def test_deck_browser_chart_toggle_is_removed_after_charts_move_to_statistics(self):
        dialog = IncrementoSettingsDialog({})

        assert "_show_deck_browser_tag_charts_cb" not in dialog.__dict__
        assert "show_deck_browser_tag_charts" not in type(dialog).__dict__

    def test_settings_entrypoint_does_not_save_retired_chart_visibility(self):
        import ast
        from pathlib import Path

        source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
        function = next(
            node
            for node in ast.parse(source).body
            if isinstance(node, ast.FunctionDef)
            and node.name == "openSettingsFunction"
        )
        function_source = ast.get_source_segment(source, function)

        assert "show_deck_browser_tag_charts" not in function_source


class TestIncrementoSettingsDialogReviewerButtons:
    def test_parent_context_icon_defaults_visible_and_restores_saved_choice(self):
        dialog = IncrementoSettingsDialog({})
        assert dialog.reviewer_parent_context_enabled is True
        dialog._reviewer_parent_context_cb.setChecked(False)
        assert dialog.reviewer_parent_context_enabled is False
        restored = IncrementoSettingsDialog({}, current_reviewer_parent_context_enabled=False)
        assert restored.reviewer_parent_context_enabled is False
        restored._reviewer_parent_context_cb.setChecked(True)
        assert restored.reviewer_parent_context_enabled is True

    def test_fail_pass_defaults_enabled_for_new_profiles(self):
        dialog = IncrementoSettingsDialog({})
        assert dialog.use_fail_pass_on_items is True

    def test_fail_pass_respects_explicit_saved_value(self):
        dialog = IncrementoSettingsDialog({}, current_use_fail_pass_on_items=False)
        assert dialog.use_fail_pass_on_items is False

    def test_more_menu_buttons_are_also_editable_in_review_settings(self):
        dialog = IncrementoSettingsDialog(
            {}, current_reviewer_button_visibility={
                "done": False, "postpone": True, "extract": True,
            },
            current_reviewer_button_group_visible=False,
        )
        assert dialog.reviewer_button_group_visible is False
        assert dialog.reviewer_button_visibility == {
            "done": False, "postpone": True, "skip": True, "extract": True,
        }
        dialog._reviewer_button_group_cb.setChecked(True)
        assert dialog.reviewer_button_group_visible is True
        dialog._reviewer_extract_button_cb.setChecked(False)
        assert dialog.reviewer_button_visibility == {
            "done": False, "postpone": True, "skip": True, "extract": False,
        }

    def test_review_settings_restore_skip_visibility_and_keep_the_timed_skip_configuration(self):
        dialog = IncrementoSettingsDialog(
            {}, current_reviewer_button_visibility={"skip": False},
            current_item_skip_enabled=True, current_item_skip_minutes=45,
        )

        assert dialog.reviewer_button_visibility["skip"] is False
        dialog._reviewer_skip_button_cb.setChecked(True)

        assert dialog.reviewer_button_visibility["skip"] is True
        assert dialog.item_skip_enabled and dialog.item_skip_minutes == 45

    def test_settings_wiring_refreshes_current_review_bar(self):
        import ast
        from pathlib import Path

        source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
        function = next(
            node for node in ast.parse(source).body
            if isinstance(node, ast.FunctionDef) and node.name == "openSettingsFunction"
        )
        body = ast.get_source_segment(source, function)
        assert "current_reviewer_button_visibility=configured_reviewer_button_visibility(cfg)" in body
        assert "current_reviewer_button_group_visible=configured_reviewer_button_group_visible(cfg)" in body
        assert 'visibility = dict(cfg.get("reviewer_button_visibility") or {})' in body
        assert 'visibility.update(dlg.reviewer_button_visibility)' in body
        assert 'cfg["reviewer_button_visibility"] = visibility' in body
        assert 'cfg["reviewer_button_group_visible"] = dlg.reviewer_button_group_visible' in body
        assert "_sync_reviewer_extract_button(mw.reviewer)" in body
        assert "current_reviewer_parent_context_enabled=configured_reviewer_parent_context_enabled(cfg)" in body
        assert 'cfg["reviewer_parent_context_enabled"] = dlg.reviewer_parent_context_enabled' in body
        assert body.index("_save_settings_with_language_pack(cfg, dlg.pending_language_pack, settings_profile)") < body.index("_reviewer_parent_context_mod.reviewer_shown()")


class TestIncrementoSettingsDialogReviewerPriorityBadge:
    def test_card_type_visibility_defaults_enabled(self):
        dialog = IncrementoSettingsDialog({})

        assert dialog.reviewer_priority_badge_card_types == {
            "topics": True,
            "items": True,
        }

    def test_card_type_visibility_reflects_and_returns_checkbox_values(self):
        dialog = IncrementoSettingsDialog(
            {},
            current_reviewer_priority_badge_card_types={
                "topics": False,
                "items": True,
            },
        )

        assert dialog._reviewer_priority_badge_topics_cb.isChecked() is False
        assert dialog._reviewer_priority_badge_items_cb.isChecked() is True
        dialog._reviewer_priority_badge_items_cb.setChecked(False)
        assert dialog.reviewer_priority_badge_card_types == {
            "topics": False,
            "items": False,
        }

    def test_settings_entrypoint_loads_saves_and_refreshes_badge_visibility(self):
        import ast
        from pathlib import Path

        source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
        function = next(
            node for node in ast.parse(source).body
            if isinstance(node, ast.FunctionDef) and node.name == "openSettingsFunction"
        )
        source = ast.get_source_segment(source, function)

        assert (
            "current_reviewer_priority_badge_card_types="
            "configured_reviewer_priority_badge_card_types(cfg)"
        ) in source
        assert (
            'cfg["reviewer_priority_badge_card_types"] = '
            "dlg.reviewer_priority_badge_card_types"
        ) in source
        assert source.index("_save_settings_with_language_pack(cfg, dlg.pending_language_pack, settings_profile)") < source.index("_sync_reviewer_priority_badge()")


class TestIncrementoSettingsDialogPdfPaging:
    def test_saved_pdf_focus_is_loaded_and_can_be_disabled(self):
        assert IncrementoSettingsDialog({}).pdf_focus_mode is False
        dialog = IncrementoSettingsDialog({}, current_pdf_focus_mode=True)
        assert dialog.pdf_focus_mode is True
        dialog._pdf_focus_mode_cb.setChecked(False)
        assert dialog.pdf_focus_mode is False

    def test_scroll_to_top_on_next_page_defaults_enabled(self):
        dialog = IncrementoSettingsDialog({})
        assert dialog.pdf_scroll_to_top_on_page_change is True

    def test_scroll_to_top_on_next_page_respects_current_value(self):
        dialog = IncrementoSettingsDialog(
            {},
            current_pdf_scroll_to_top_on_page_change=False,
        )
        assert dialog.pdf_scroll_to_top_on_page_change is False


class TestIncrementoSettingsDialogPdfAppearance:
    def test_pdf_appearance_policy_defaults_to_original_without_force(self):
        dialog = IncrementoSettingsDialog({})

        assert dialog.pdf_default_appearance == "original"
        assert dialog.pdf_force_default_appearance is False

    def test_pdf_appearance_policy_respects_saved_values(self):
        dialog = IncrementoSettingsDialog(
            {},
            current_pdf_default_appearance="night",
            current_pdf_force_default_appearance=True,
        )

        assert dialog.pdf_default_appearance == "night"
        assert dialog.pdf_force_default_appearance is True

    def test_settings_entrypoint_loads_and_saves_pdf_appearance_policy(self):
        from pathlib import Path

        source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()

        assert "current_pdf_default_appearance=" in source
        assert "current_pdf_force_default_appearance=" in source
        assert 'cfg["pdf_default_appearance"] = dlg.pdf_default_appearance' in source
        assert (
            'cfg["pdf_force_default_appearance"] = '
            "dlg.pdf_force_default_appearance"
        ) in source


class TestPdfLinkPreviewZoom:
    def test_annotation_default_restores_named_and_custom_colors_and_can_be_changed(self):
        assert IncrementoSettingsDialog({}).reader_default_highlight_color == 'yellow'
        dialog = IncrementoSettingsDialog({}, current_reader_default_highlight_color='#123abc')
        assert dialog.reader_default_highlight_color == '#123abc'
        combo = dialog._reader_default_highlight_color_combo
        combo.setCurrentIndex(combo.findData('green'))
        assert dialog.reader_default_highlight_color == 'green'

    def test_pdf_link_preview_zoom_restores_and_edits_the_profile_preference(self):
        assert IncrementoSettingsDialog({}).pdf_link_preview_zoom == 1.5
        dialog = IncrementoSettingsDialog({}, current_pdf_link_preview_zoom=2.5)
        assert dialog.pdf_link_preview_zoom == 2.5
        dialog._pdf_link_preview_zoom_spin.setValue(200)
        assert dialog.pdf_link_preview_zoom == 2.0

    def test_pdf_link_preview_zoom_settings_load_save_and_live_reader_update_are_wired(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
        assert "current_pdf_link_preview_zoom=_pdf_dock_mod.configured_pdf_link_preview_zoom(cfg, settings_profile)" in source
        assert 'cfg["pdf_link_preview_zoom_by_profile"][settings_profile] = dlg.pdf_link_preview_zoom' in source
        assert "window.incrementoSetPdfLinkPreviewZoom" in source


class TestIncrementoSettingsDialogTopicsDeckCreation:
    def test_topics_deck_creation_defaults_enabled_for_all_profiles(self):
        dialog = IncrementoSettingsDialog({})
        assert dialog.auto_create_topics_deck is True
        assert dialog.auto_create_topics_deck_profiles == []

    def test_topics_deck_creation_respects_saved_checkbox_value(self):
        dialog = IncrementoSettingsDialog({}, current_auto_create_topics_deck=False)
        assert dialog._auto_create_topics_deck_cb.isChecked() is False
        assert dialog.auto_create_topics_deck is False

    def test_topics_deck_profile_list_is_normalized_and_deduplicated(self):
        dialog = IncrementoSettingsDialog(
            {},
            current_auto_create_topics_deck_profiles=["Main", "Work"],
        )
        dialog._auto_create_topics_deck_profiles_edit.setPlainText(
            " Main \nwork\nMAIN\nResearch "
        )
        assert dialog.auto_create_topics_deck_profiles == ["Main", "work", "Research"]


class TestIncrementoSettingsDialogShortcuts:
    @pytest.mark.parametrize(('action_id', 'default'), [
        ('browser_quick_tags', 'Ctrl+T'),
        ('reader_extract_field_1', 'Ctrl+1'),
        ('reader_extract_field_4', 'Ctrl+4'),
        ('reader_highlight_selection', 'Alt+H'),
        ('epub_snapshot_selection', 'Alt+S'),
        ('epub_text_larger', 'Ctrl+='),
        ('writing_insert_link', 'Ctrl+K'),
        ('highlight_note_math', 'Ctrl+M, M'),
        ('quick_open_first', 'Ctrl+F'),
        ('add_audio', ''),
    ])
    def test_missing_action_accepts_a_new_key_clear_and_restore(self, action_id, default):
        dialog = IncrementoSettingsDialog({action_id: 'Shift+F8'})
        assert dialog.shortcuts_map[action_id] == 'Shift+F8'
        dialog._editors[action_id].clear()
        assert dialog.shortcuts_map[action_id] == ''
        dialog._restore_defaults()
        assert dialog.shortcuts_map[action_id] == default

    @pytest.mark.parametrize("key", ["Ctrl+1", "Meta+1", "Ctrl+F"])
    def test_rejects_rebinding_two_actions_in_the_same_reader_to_one_key(self, key):
        dialog = IncrementoSettingsDialog({'epub_snapshot_selection': key})
        assert dialog._accept_if_shortcuts_valid() is False
        assert key.lower() in dialog._shortcut_conflict_label.text.lower()

    def test_rejects_a_sequence_that_starts_with_an_existing_single_key_shortcut(self):
        dialog = IncrementoSettingsDialog({'writing_insert_link': 'Ctrl+K, I'})
        assert dialog._accept_if_shortcuts_valid() is False
        assert 'ctrl+k' in dialog._shortcut_conflict_label.text.lower()

    def test_document_contents_has_a_configurable_default_shortcut(self):
        assert default_shortcuts()["document_contents"] == "Ctrl+Alt+T"
        assert resolved_runtime_shortcuts({"document_contents": "Alt+C"})["document_contents"] == "Alt+C"

    def test_markdown_document_is_separate_from_writing_and_assignable(self):
        spec = next(spec for spec in SHORTCUT_ACTION_SPECS if spec["id"] == "add_markdown_document")
        assert spec["label"] == "Add Markdown Document"
        assert default_shortcuts()["add_markdown_document"] == ""
        assert resolved_runtime_shortcuts({"add_markdown_document": "Alt+M"})["add_markdown_document"] == "Alt+M"
        assert default_shortcuts()["add_writing"] == ""

    def test_command_palette_uses_the_cross_platform_ctrl_k_default(self):
        palette_spec = next(
            spec for spec in SHORTCUT_ACTION_SPECS if spec["id"] == "command_palette"
        )

        assert palette_spec["label"] == "Command Palette"
        assert default_shortcuts()["command_palette"] == "Ctrl+K"

    def test_extract_card_shortcut_is_exposed_in_settings(self):
        extract_spec = next(
            spec for spec in SHORTCUT_ACTION_SPECS if spec["id"] == "extract_card"
        )

        assert extract_spec["label"] == "Extract Card"
        assert default_shortcuts()["extract_card"] == "Alt+X"

    def test_review_button_group_shortcut_is_assignable_without_a_default(self):
        spec = next(
            spec for spec in SHORTCUT_ACTION_SPECS
            if spec["id"] == "toggle_reviewer_buttons"
        )
        assert spec["label"] == "Toggle Reviewer Buttons"
        assert default_shortcuts()["toggle_reviewer_buttons"] == ""
        assert resolved_runtime_shortcuts({"toggle_reviewer_buttons": "Alt+B"})[
            "toggle_reviewer_buttons"
        ] == "Alt+B"

    def test_document_bookshelf_shortcut_is_exposed_in_settings(self):
        bookshelf_spec = next(
            spec
            for spec in SHORTCUT_ACTION_SPECS
            if spec["id"] == "document_bookshelf"
        )

        assert bookshelf_spec["label"] == "Document Bookshelf"
        assert default_shortcuts()["document_bookshelf"] == "Alt+Shift+P"

    def test_document_bookshelf_wins_legacy_option_shift_p_collision(self):
        resolved = resolved_runtime_shortcuts(
            {
                "quick_open_pdf": "Alt+Shift+P",
            }
        )

        assert resolved["document_bookshelf"] == "Alt+Shift+P"
        assert resolved["quick_open_pdf"] == ""

    def test_legacy_pdf_bookshelf_shortcut_is_migrated(self):
        resolved = resolved_runtime_shortcuts(
            {
                "pdf_bookshelf": "Ctrl+Shift+B",
            }
        )

        assert resolved["document_bookshelf"] == "Ctrl+Shift+B"
        assert "pdf_bookshelf" not in resolved

    def test_quick_open_keeps_a_distinct_custom_shortcut(self):
        resolved = resolved_runtime_shortcuts(
            {
                "quick_open_pdf": "Ctrl+Alt+O",
            }
        )

        assert resolved["document_bookshelf"] == "Alt+Shift+P"
        assert resolved["quick_open_pdf"] == "Ctrl+Alt+O"


def test_settings_preserves_builtin_preset_identity_until_user_edits_label():
    presets = [{'builtin_id': 'daily', 'label': 'Daily', 'interval_value': 1, 'interval_unit': 'days'}]
    dialog = IncrementoSettingsDialog({}, current_custom_schedule_presets=presets)
    assert dialog.custom_schedule_presets[0]['builtin_id'] == 'daily'
    dialog._custom_schedule_presets_edit.setPlainText('My daily | 1 | days')
    assert dialog.custom_schedule_presets[0]['label'] == 'My daily'
    assert 'builtin_id' not in dialog.custom_schedule_presets[0]


@pytest.mark.parametrize('accepted,write_fails', [(True, False), (False, False), (True, True)])
def test_language_settings_adapter_saves_only_on_ok_and_keeps_running_locale(accepted, write_fails):
    import ast
    import builtins
    import copy
    import json
    from pathlib import Path
    from types import SimpleNamespace
    from backend import i18n
    import config_service

    path = Path(__file__).resolve().parents[1] / '__init__.py'
    function = next(n for n in ast.parse(path.read_text()).body if isinstance(n, ast.FunctionDef) and n.name == 'openSettingsFunction')
    namespace = {n.id: Mock(name=n.id) for n in ast.walk(function) if isinstance(n, ast.Name)}
    namespace.update(vars(builtins))
    # Startup already normalizes the add-on manager's cached config.
    saved = config_service.normalize_config({'ui_language': 'en', 'future_setting': {'keep': True}})
    original = copy.deepcopy(saved)
    manager = Mock()
    manager.getConfig.side_effect = lambda _name: saved
    writes = []

    def write(_name, value):
        if write_fails:
            raise OSError('synthetic save failure')
        writes.append(copy.deepcopy(value))

    manager.writeConfig.side_effect = write
    col = Mock()
    col.models.all_names_and_ids.return_value = []

    def dialog(shortcuts, **kwargs):
        assert kwargs['current_ui_language'] == 'en'
        instance = IncrementoSettingsDialog(shortcuts, current_ui_language=kwargs['current_ui_language'])
        instance._language_combo.setCurrentIndex(2)
        instance.exec = lambda: accepted
        return instance

    namespace.update({
        '__name__': 'incremento', 'copy': copy, 'json': json,
        'mw': SimpleNamespace(addonManager=manager, col=col, state='overview'),
        'IncrementoSettingsDialog': dialog,
        'configured_priority_lower_is_more_important': lambda _cfg: True,
        '_load_addon_config': config_service.load_addon_config,
        '_save_addon_config': config_service.save_addon_config,
        '_t': i18n.t,
    })
    old = i18n.get_locale()
    try:
        i18n.initialize_language('en')
        save_helper = next(node for node in ast.parse(path.read_text()).body
                           if isinstance(node, ast.FunctionDef) and node.name == '_save_settings_with_language_pack')
        exec(compile(ast.Module(body=[save_helper, function], type_ignores=[]), str(path), 'exec'), namespace)
        namespace['openSettingsFunction']()
        assert i18n.get_locale() == 'en'
        assert saved == original
        if accepted and not write_fails:
            assert len(writes) == 1
            assert writes[0]['ui_language'] == 'hr'
            assert writes[0]['future_setting'] == {'keep': True}
        else:
            assert writes == []
        if write_fails:
            namespace['showInfo'].assert_called_once_with('Could not save settings. Please try again.')
            namespace['_sync_reviewer_priority_badge'].assert_not_called()
    finally:
        i18n.initialize_language(old)


@pytest.mark.parametrize('had_previous', [False, True])
def test_failed_settings_save_restores_staged_language_pack(had_previous):
    import ast
    from pathlib import Path
    store = Mock()
    previous = {'locale': 'de', 'name': 'Previous'} if had_previous else None
    store.load_pack.return_value = previous
    save_config = Mock(side_effect=OSError('synthetic failure'))
    namespace = {'_ADDON_DIR': '/synthetic', '_language_packs': store,
                 '_save_addon_config': save_config, 'mw': Mock(), '__name__': 'incremento'}
    path = Path(__file__).resolve().parents[1] / '__init__.py'
    helper = next(n for n in ast.parse(path.read_text()).body
                  if isinstance(n, ast.FunctionDef) and n.name == '_save_settings_with_language_pack')
    exec(compile(ast.Module(body=[helper], type_ignores=[]), str(path), 'exec'), namespace)
    pending = {'locale': 'de', 'name': 'New'}
    with pytest.raises(OSError):
        namespace['_save_settings_with_language_pack']({}, pending, 'A')
    assert store.save_pack.call_args_list[0].args == ('/synthetic', 'A', pending)
    if had_previous:
        assert store.save_pack.call_args_list[1].args == ('/synthetic', 'A', previous)
        store.delete_pack.assert_not_called()
    else:
        store.delete_pack.assert_called_once_with('/synthetic', 'A', 'de')


def test_reading_reminder_interval_is_editable_and_zero_disables_it():
    dialog = IncrementoSettingsDialog({}, current_reading_reminder_minutes=15)
    assert dialog.reading_reminder_minutes == 15
    dialog._reading_reminder_minutes_spin.setValue(0)
    assert dialog.reading_reminder_minutes == 0


def test_card_timer_reminder_selects_actual_note_types():
    dialog = IncrementoSettingsDialog(
        {},
        note_type_names=["Basic", "Incremento PDF", "Custom type"],
        current_card_reminder_seconds=25,
        current_card_reminder_note_types=["Incremento PDF"],
    )
    assert dialog.card_reminder_seconds == 25
    assert dialog.card_reminder_note_types == ["Incremento PDF"]
    dialog._card_reminder_note_type_boxes["Custom type"].setChecked(True)
    assert dialog.card_reminder_note_types == ["Custom type", "Incremento PDF"]


def test_card_reminder_displays_minutes_and_preserves_a_saved_partial_minute():
    dialog = IncrementoSettingsDialog({}, current_card_reminder_seconds=37)
    field = dialog._card_reminder_minutes_spin
    assert field.value() == pytest.approx(0.62, abs=0.005)
    assert dialog.card_reminder_seconds == 37
    field.setValue(3)
    assert dialog.card_reminder_seconds == 180
    field.setValue(0)
    assert dialog.card_reminder_seconds == 0

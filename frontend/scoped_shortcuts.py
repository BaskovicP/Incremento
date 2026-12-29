"""Bind configurable shortcuts to the reader, editor, or dialog that owns them."""

from weakref import WeakSet

from aqt.qt import QApplication, QEvent, QKeySequence, QShortcut, Qt

try:
    from .shortcut_conflicts import shortcut_default_aliases
except ImportError:
    from shortcut_conflicts import shortcut_default_aliases


READER_EXTRACT_IDS = tuple(f"reader_extract_field_{number}" for number in range(1, 5))

_owners = WeakSet()
_defaults: dict[str, str] = {}
_configured: dict[str, str] = {}


def _update_binding(action_id, target) -> None:
    primary = _configured.get(action_id, "")
    keys = [QKeySequence(primary)] if primary else []
    keys.extend(QKeySequence(alias) for alias in shortcut_default_aliases(
        action_id, primary, _defaults.get(action_id, "")))
    if hasattr(target, "setShortcuts"):
        target.setShortcuts(keys)
    else:
        target.setKeys(keys)


def apply_scoped_shortcuts(configured: dict[str, str], defaults: dict[str, str]) -> None:
    global _configured, _defaults
    _configured, _defaults = configured, defaults
    for owner in list(_owners):
        for action_id, target in owner._incremento_scoped_shortcuts.items():
            try:
                _update_binding(action_id, target)
            except RuntimeError:
                # Qt can delete a window and its actions before their wrappers.
                continue


def bind_scoped_action(owner, action_id: str, action) -> None:
    bindings = getattr(owner, "_incremento_scoped_shortcuts", None)
    if bindings is None:
        bindings = owner._incremento_scoped_shortcuts = {}
        _owners.add(owner)
    bindings[action_id] = action
    _update_binding(action_id, action)


def bind_scoped_shortcut(owner, action_id: str, callback) -> None:
    if action_id in getattr(owner, "_incremento_scoped_shortcuts", {}):
        return
    shortcut = QShortcut(owner)
    shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
    shortcut.activated.connect(callback)
    bind_scoped_action(owner, action_id, shortcut)


def bind_reader_extraction(owner, extract) -> None:
    for index, action_id in enumerate(READER_EXTRACT_IDS):
        bind_scoped_shortcut(owner, action_id, lambda index=index: extract(index))


def use_native_reader_shortcuts(page) -> None:
    from PyQt6.QtWebEngineCore import QWebEngineScript

    script = QWebEngineScript()
    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
    script.setSourceCode("window._incrementoNativeReaderShortcuts = true;")
    page.scripts().insert(script)


def dispatch_scoped_shortcut(event) -> bool:
    """Let the focused control's single chord take precedence over a menu key."""
    if QApplication.activePopupWidget() is not None:
        return False
    focus = QApplication.focusWidget()
    if focus is None:
        return False
    window = focus.window()
    chord = QKeySequence(event.keyCombination())
    while focus is not None:
        for target in getattr(focus, "_incremento_scoped_shortcuts", {}).values():
            if not target.isEnabled():
                continue
            keys = target.shortcuts() if hasattr(target, "shortcuts") else target.keys()
            if chord not in keys:
                continue
            event.accept()
            if event.type() == QEvent.Type.KeyPress:
                if hasattr(target, "trigger"):
                    target.trigger()
                else:
                    target.activated.emit()
            return True
        if focus is window:
            break
        focus = focus.parentWidget()
    return False

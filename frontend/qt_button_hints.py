"""Display help for Incremento's native controls without changing their actions."""

from html import escape

from aqt.qt import (
    QAbstractButton, QApplication, QEvent, QKeySequence, QMenu, QObject, QTabBar, QToolButton, QToolTip,
)

from .button_hints import native_shortcut_text, shortcut_hint

try:
    from ..backend.i18n import t
except ImportError:
    from backend.i18n import t


_MENU_DESCRIPTIONS = {
    "root_menu_start_learning": "hover_start_learning",
    "root_menu_command_palette": "hover_command_palette",
    "root_menu_document_bookshelf": "hover_document_bookshelf",
    "root_menu_find_current_document": "reader_hover_find",
    "root_menu_search_all": "hover_search_all",
    "root_menu_settings": "hover_settings",
    "reader_contents": "reader_contents_hint",
}


def _marked(widget) -> bool:
    return bool(widget.property("incrementoButtonHints")
                or widget.objectName().startswith(("incremento_", "incremento-")))


def _belongs_to_incremento(widget) -> bool:
    while widget is not None:
        if _marked(widget) or type(widget).__module__.startswith(__package__ + "."):
            return True
        widget = widget.parentWidget()
    return False


def _plain_label(text: str) -> str:
    return text.split("\t", 1)[0].replace("&&", "\0").replace("&", "").replace("\0", "&").strip()


def _plain_tooltip(text: str) -> str:
    # Qt interprets markup in tooltips. A control label can contain a document title.
    plain = text[:400]
    escaped = escape(plain, quote=False)
    return f"<span>{escaped}</span>" if escaped != plain else plain


def _action_help(action, shortcuts) -> tuple[str, str]:
    tooltip = action.toolTip()
    label = _plain_label(action.text())
    if not tooltip or _plain_label(tooltip) == label:
        key = _MENU_DESCRIPTIONS.get(action.property("incremento_translation_key"))
        tooltip = _plain_tooltip(t(key) if key else action.statusTip() or label)
    keys = [key.toString(QKeySequence.SequenceFormat.NativeText) for key in action.shortcuts()]
    if not keys:
        shortcut_id = action.property("incrementoHoverActionId")
        assigned = native_shortcut_text(shortcuts.get(shortcut_id) if shortcut_id
                                        else action.property("incrementoHoverShortcut"))
        if assigned:
            keys.append(assigned)
    return tooltip, " / ".join(key for key in keys if key)


class ButtonHoverHelp(QObject):
    def __init__(self, app):
        super().__init__(app)
        self.enabled = True
        self.shortcuts = {}

    def eventFilter(self, widget, event):
        if event.type() != QEvent.Type.ToolTip:
            return False
        if isinstance(widget, QMenu):
            action = widget.actionAt(event.pos())
            if action is None or action.isSeparator():
                return False
            if not (_belongs_to_incremento(widget) or _marked(action)):
                return False
            description, shortcut = _action_help(action, self.shortcuts)
        elif isinstance(widget, QTabBar) and _belongs_to_incremento(widget):
            index = widget.tabAt(event.pos())
            if index < 0:
                return False
            description = widget.tabToolTip(index) or _plain_tooltip(_plain_label(widget.tabText(index)))
            shortcut = ""
        elif isinstance(widget, QAbstractButton) and _belongs_to_incremento(widget):
            action = widget.defaultAction() if isinstance(widget, QToolButton) else None
            action_description, action_shortcut = _action_help(action, self.shortcuts) if action else ("", "")
            description = action_description or widget.toolTip() or _plain_tooltip(
                widget.accessibleDescription() or widget.accessibleName() or _plain_label(widget.text())
            )
            shortcut_id = widget.property("incrementoHoverActionId")
            key = self.shortcuts.get(shortcut_id) if shortcut_id else widget.property("incrementoHoverShortcut")
            shortcut = (native_shortcut_text(key)
                        or action_shortcut or widget.shortcut().toString(QKeySequence.SequenceFormat.NativeText))
        else:
            return False

        if self.enabled and description:
            QToolTip.showText(event.globalPos(), shortcut_hint(description, shortcut), widget)
        else:
            QToolTip.hideText()
        return True


def configure_button_hover_help(enabled: bool, shortcuts: dict[str, str]) -> None:
    app = QApplication.instance()
    if app is None:
        return
    help_filter = getattr(app, "_incremento_button_hover_help", None)
    if help_filter is None:
        help_filter = app._incremento_button_hover_help = ButtonHoverHelp(app)
        app.installEventFilter(help_filter)
    if help_filter.enabled != enabled:
        QToolTip.hideText()
        help_filter.enabled = enabled
    help_filter.shortcuts = shortcuts

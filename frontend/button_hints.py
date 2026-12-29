"""Button descriptions and shortcut labels shared by the document readers."""

import json

from aqt.qt import QKeySequence

try:
    from ..backend.i18n import t
except ImportError:
    from backend.i18n import t


def native_shortcut_text(shortcut: str | None) -> str:
    if not shortcut:
        return ""
    return QKeySequence(shortcut).toString(QKeySequence.SequenceFormat.NativeText)


def shortcut_hint(description: str, shortcut: str) -> str:
    if not shortcut or f"({shortcut})" in description or f"（{shortcut}）" in description:
        return description
    return t("button_hover_with_shortcut", description=description, shortcut=shortcut)


def document_button_hints(config: dict, reader: str) -> dict[str, str]:
    if not config.get("button_hover_help", True):
        return {}
    try:
        from .settings_dialog import resolved_runtime_shortcuts
    except ImportError:
        from settings_dialog import resolved_runtime_shortcuts

    shortcuts = resolved_runtime_shortcuts(config.get("shortcuts") or {})
    specs = {
        "contents": ("reader_contents_hint", shortcuts["document_contents"]),
        "search": ("reader_hover_find", shortcuts["search_current_document"]),
        "extract": ("reader_epub_extract_tooltip", shortcuts["reader_extract_field_1"]),
        "highlight": ("reader_hover_mark_selection", shortcuts["reader_highlight_selection"]),
    }
    if reader == "pdf":
        specs.update({
            "previous": ("reader_previous_pdf_page", shortcuts["pdf_prev_page"]),
            "next": ("reader_next_pdf_page", shortcuts["pdf_next_page"]),
            "zoom_out": ("reader_hover_zoom_out", shortcuts["pdf_zoom_out"]),
            "zoom_in": ("reader_hover_zoom_in", shortcuts["pdf_zoom_in"]),
            "mark_read": ("reader_mark_read_to_here", shortcuts["pdf_mark_read"]),
            "bookmark": ("reader_bookmark_current", ""),
            "review_all": ("reader_review_all_tooltip", ""),
        })
    else:
        specs.update({
            "previous": ("reader_epub_previous_tooltip", ""),
            "next": ("reader_epub_next_tooltip", ""),
            "zoom_out": ("reader_decrease_text_size", shortcuts["epub_text_smaller"]),
            "zoom_in": ("reader_increase_text_size", shortcuts["epub_text_larger"]),
            "mark_read": ("reader_epub_read_to_here_tooltip", ""),
            "bookmark": ("reader_epub_bookmark_tooltip", ""),
            "review_all": ("reader_epub_review_all_tooltip", ""),
            "snapshot": ("reader_hover_snapshot_selection", shortcuts["epub_snapshot_selection"]),
        })

    hints = {}
    for action, (description_key, shortcut) in specs.items():
        description = t(description_key)
        key = native_shortcut_text(shortcut)
        hints[action] = shortcut_hint(description, key)
    return hints


def pdf_button_hints_js(config: dict) -> str:
    return (
        f"window._incButtonHoverHelpEnabled = {json.dumps(config.get('button_hover_help', True))};"
        f"window._incPdfButtonHints = {json.dumps(document_button_hints(config, 'pdf'))};"
        "window.incrementoSetPdfButtonHints?.(window._incPdfButtonHints);"
    )


def editor_button_hints_js(enabled: bool) -> str:
    return """(() => {
  if (!window.incrementoEditorButtonHints) {
    const selector = 'button[id^="incremento-"], button[data-command^="incremento"], .incremento-transfer-btn';
    const hiddenTitles = new WeakMap();
    let enabled = true;
    const update = button => {
      const description = button.title || hiddenTitles.get(button);
      if (!description) return;
      button.setAttribute('aria-description', description);
      if (enabled) {
        button.title = description;
        hiddenTitles.delete(button);
      } else {
        hiddenTitles.set(button, description);
        button.title = '';
      }
    };
    document.addEventListener('pointerover', event => {
      const button = event.composedPath().find(element => element.matches?.(selector));
      if (button) update(button);
    }, true);
    window.incrementoEditorButtonHints = value => {
      enabled = value;
      document.querySelectorAll(selector).forEach(update);
    };
  }
  window.incrementoEditorButtonHints(%s);
})();""" % json.dumps(enabled)

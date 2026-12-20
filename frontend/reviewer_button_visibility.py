"""Compact reviewer-bar visibility controls shared by More and Settings."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping

try:
    from ..backend.i18n import t
except ImportError:
    from backend.i18n import t


_BUTTONS = (
    ("done", "reviewer_visibility_show_done", "incremento-topic-done-cell"),
    ("postpone", "reviewer_visibility_show_postpone", "incremento-topic-postpone-cell"),
    ("skip", "reviewer_visibility_show_skip", "incremento-item-skip-cell"),
    ("extract", "reviewer_visibility_show_extract", "incremento-reviewer-extract-cell"),
)
_STYLE_ID = "incremento-reviewer-button-visibility"


def build_answer_button_hints_js(descriptions: Mapping[int, str], hints: Mapping[int, str]) -> str:
    return """(() => {
  const descriptions = %s;
  const hints = %s;
  for (const button of document.querySelectorAll('button[data-ease]')) {
    const ease = button.dataset.ease;
    if (!descriptions[ease]) continue;
    button.title = hints[ease] || "";
    button.setAttribute('aria-description', descriptions[ease]);
  }
})();""" % (json.dumps(descriptions), json.dumps(hints))


def add_reviewer_button_visibility_menu(
    menu: object,
    visibility: Mapping[str, bool],
    on_toggle: Callable[[str, bool], None],
    *,
    group_visible: bool = True,
    topic_card: bool = True,
    on_group_toggle: Callable[[bool], None] | None = None,
) -> None:
    """Offer independent, live toggles without changing the current card."""
    submenu = menu.addMenu(t("reviewer_visibility_menu"))
    if on_group_toggle is not None:
        group_action = submenu.addAction(t("reviewer_visibility_show_group"))
        group_action.setCheckable(True)
        group_action.setChecked(bool(group_visible))
        group_action.triggered.connect(lambda checked=False: on_group_toggle(bool(checked)))
        submenu.addSeparator()
    for key, label_id, _cell_id in _BUTTONS:
        required_card_type = None
        if topic_card and key == "skip":
            required_card_type = t("settings_item_and_other_cards")
        elif not topic_card and key in ("done", "postpone"):
            required_card_type = t("settings_topic_cards")
        label = t(label_id)
        if required_card_type is not None:
            label = t("reviewer_visibility_card_type_hint", label=label, card_type=required_card_type)
        action = submenu.addAction(label)
        action.setCheckable(True)
        action.setChecked(bool(visibility.get(key, True)))
        action.setEnabled(group_visible and required_card_type is None)
        action.triggered.connect(
            lambda checked=False, button=key: on_toggle(button, bool(checked))
        )


def effective_reviewer_button_visibility(
    visibility: Mapping[str, bool], group_visible: bool,
) -> dict[str, bool]:
    """Collapse the group without losing the user's per-button preferences."""
    return {key: bool(group_visible and visibility.get(key, True)) for key, _, _ in _BUTTONS}


def build_reviewer_button_visibility_js(visibility: Mapping[str, bool]) -> str:
    """Hide whole cells so bar spacing closes even for asynchronously added buttons."""
    css = "\n".join(
        f"#{cell_id} {{ display: none !important; }}"
        for key, _label, cell_id in _BUTTONS
        if not visibility.get(key, True)
    )
    return """(() => {
  const id = %s;
  const css = %s;
  let style = document.getElementById(id);
  if (!css) {
    style?.remove();
    return;
  }
  if (!style) {
    style = document.createElement("style");
    style.id = id;
    document.head.appendChild(style);
  }
  style.textContent = css;
})();""" % (json.dumps(_STYLE_ID), json.dumps(css))


def build_topic_postpone_button_js(command: str | None, due: str = "", *, hover_help: bool = True) -> str:
    """Place Postpone beside the native question or answer controls."""
    return _build_timed_button_js(
        command, due, cell_id="incremento-topic-postpone-cell", button_id="incremento-postpone-but",
        anchor="#middle :is(#ansbut, button[data-ease])", label=t("settings_postpone"),
        description=t("reviewer_hover_postpone"), hover_help=hover_help,
    )


def build_item_skip_button_js(command: str | None, due: str = "", *, hover_help: bool = True) -> str:
    """Place Skip beside Show Answer on an item question."""
    return _build_timed_button_js(
        command, due, cell_id="incremento-item-skip-cell", button_id="incremento-item-skip-but",
        anchor="#middle #ansbut", label=t("root_reviewer_skip"),
        description=t("reviewer_hover_skip"), hover_help=hover_help,
    )


def _build_timed_button_js(
    command: str | None, due: str, *, cell_id: str, button_id: str, anchor: str, label: str,
    description: str, hover_help: bool,
) -> str:
    return """(() => {
  const command = %s;
  const cellId = %s;
  document.getElementById(cellId)?.remove();
  if (!command) return;
  const row = document.querySelector(%s)?.closest("tr");
  if (!row) return;

  const cell = document.createElement("td");
  cell.id = cellId;
  cell.className = "stat2";
  cell.setAttribute("align", "center");
  const button = document.createElement("button");
  button.id = %s;
  button.type = "button";
  button.textContent = %s;
  button.title = %s;
  button.setAttribute("aria-description", %s);
  button.onclick = () => pycmd(command);
  const duration = document.createElement("span");
  duration.className = "stattxt";
  duration.textContent = %s;
  button.appendChild(duration);
  cell.appendChild(button);
  row.insertBefore(cell, row.querySelector("#incremento-reviewer-extract-cell"));
})();""" % (
        json.dumps(command), json.dumps(cell_id), json.dumps(anchor),
        json.dumps(button_id), json.dumps(label), json.dumps(description if hover_help else ""),
        json.dumps(description), json.dumps(due),
    )

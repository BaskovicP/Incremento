"""Edit note tags for one or more Document Bookshelf entries."""

from collections import Counter

from aqt.qt import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    Qt,
    QVBoxLayout,
)

try:
    from ..backend.i18n import t, tn
    from ..backend.reviewer_tags import normalize_tag_list
except ImportError:
    from backend.i18n import t, tn
    from backend.reviewer_tags import normalize_tag_list


class BookshelfTagDialog(QDialog):
    def __init__(self, *, note_tags, all_tags, recent_tags, parent=None):
        super().__init__(parent)
        self.setWindowTitle(t("reader_library_quick_edit_tags").removesuffix("…"))
        self.resize(500, 530)

        self._rows: dict[str, QListWidgetItem] = {}
        self._initial: dict[str, Qt.CheckState] = {}
        self._edits: dict[str, Qt.CheckState] = {}
        counts = Counter(key for tags in note_tags for key in {tag.lower() for tag in tags})
        existing_tags = sorted({tag for tags in note_tags for tag in tags}, key=str.lower)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(tn("reader_library_selected_books", len(note_tags))))
        hint = QLabel(t("reader_library_edit_tags_hint"))
        hint.setWordWrap(True)
        layout.addWidget(hint)

        search_row = QHBoxLayout()
        self._search = QLineEdit(self)
        prompt = t("imports_reviewer_search_placeholder")
        self._search.setPlaceholderText(prompt)
        self._search.setAccessibleName(prompt)
        self._search.setClearButtonEnabled(True)
        search_row.addWidget(self._search, 1)
        add_typed = QPushButton(t("imports_reviewer_add_typed"), self)
        add_typed.setAutoDefault(False)
        search_row.addWidget(add_typed)
        layout.addLayout(search_row)

        self._list = QListWidget(self)
        self._list.setAccessibleName(t("reader_tags_label"))
        self._list.setUniformItemSizes(True)
        layout.addWidget(self._list, 1)
        labels = {tag.lower(): tag for tag in [*all_tags, *existing_tags]}
        for tag in [*recent_tags, *existing_tags, *sorted(all_tags, key=str.lower)]:
            key = tag.lower()
            if key in self._rows:
                continue
            count = counts[key]
            state = Qt.CheckState.Unchecked
            if count:
                state = Qt.CheckState.Checked if count == len(note_tags) else Qt.CheckState.PartiallyChecked
            self._add_row(labels.get(key, tag), state)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Apply | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self._apply_button = buttons.button(QDialogButtonBox.StandardButton.Apply)
        self._apply_button.setText(t("reader_apply"))
        self._apply_button.setEnabled(False)
        self._apply_button.clicked.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        add_typed.setEnabled(False)
        self._search.textChanged.connect(self._filter)
        self._search.textChanged.connect(lambda text: add_typed.setEnabled(bool(normalize_tag_list(text))))
        self._search.returnPressed.connect(self._add_typed)
        add_typed.clicked.connect(self._add_typed)
        self._list.itemChanged.connect(self._record_edit)
        self._search.setFocus()

    def _add_row(self, tag: str, state: Qt.CheckState) -> QListWidgetItem:
        item = QListWidgetItem(tag)
        flags = item.flags() | Qt.ItemFlag.ItemIsUserCheckable
        if state == Qt.CheckState.PartiallyChecked:
            flags |= Qt.ItemFlag.ItemIsUserTristate
        item.setFlags(flags)
        item.setCheckState(state)
        key = tag.lower()
        self._initial[key] = state
        self._rows[key] = item
        self._list.addItem(item)
        return item

    def _record_edit(self, item: QListWidgetItem) -> None:
        key = item.text().lower()
        state = item.checkState()
        if state == self._initial[key]:
            self._edits.pop(key, None)
        else:
            self._edits[key] = state
        self._apply_button.setEnabled(bool(self._edits))

    def _filter(self, text: str) -> None:
        query = text.strip().lower()
        for key, item in self._rows.items():
            item.setHidden(query not in key)

    def _add_typed(self) -> None:
        for tag in normalize_tag_list(self._search.text()):
            item = self._rows.get(tag.lower())
            if item is None:
                item = self._add_row(tag, Qt.CheckState.Unchecked)
            item.setCheckState(Qt.CheckState.Checked)
        self._search.clear()

    def changes(self) -> tuple[tuple[str, ...], tuple[str, ...]]:
        additions = tuple(self._rows[key].text() for key, state in self._edits.items()
                          if state == Qt.CheckState.Checked)
        removals = tuple(self._rows[key].text() for key, state in self._edits.items()
                         if state == Qt.CheckState.Unchecked)
        return additions, removals

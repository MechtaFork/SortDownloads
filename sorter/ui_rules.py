"""Страница «Правила»: категории и слова, по которым файл в них попадает.

Правки ложатся в `my_rules.json` сразу (`save`), отдельной кнопки «Сохранить» нет: забытая, она
теряла бы работу молча. Вместо неё - «Отменить правку», по шагу назад.
"""
from __future__ import annotations

import copy

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QInputDialog, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from . import user_rules as ur
from .i18n import tr, trn
from .ui_kit import Look, button, column, columns, heading, label, row


class RulesPage(QWidget):
    """`save(edits)` пишет правки и отвечает, вышло ли. Без него страница живёт сама по себе."""

    def __init__(self, config, names: list[str], look: Look | None = None, save=None):
        super().__init__(objectName="page")
        look = look or Look()
        self.config = config
        # Имена файлов из текущего плана: по ним видно, что сделает новое слово.
        self.names = list(names)
        self.edits = ur.norm(copy.deepcopy(config.user_rules))
        self.past: list[dict] = []
        self._save = save
        self.mine_icon = look.icon("pencil", "link")

        self.cats = QListWidget()
        self.cats.setAccessibleName(tr("Categories"))
        self.cats.currentRowChanged.connect(lambda *_: self._fill_words())
        self.words = QListWidget()
        for listed in (self.cats, self.words):
            listed.setIconSize(QSize(16, 16))
        self.words.setAccessibleName(tr("Keywords"))
        self.words.currentRowChanged.connect(lambda *_: self._sync_buttons())
        self.word_edit = QLineEdit()
        self.word_edit.setPlaceholderText(tr("New keyword"))
        self.word_edit.setAccessibleName(tr("New keyword"))
        self.word_edit.textChanged.connect(self._preview_word)
        self.word_edit.returnPressed.connect(self.add_word)
        self.hint = label("", "dim", wrap=True)
        self.words_title = label("", "h2", wrap=True)

        self.add_btn = button(tr("Add keyword"), self.add_word, look, "plus")
        self.remove_word_btn = button(tr("Remove keyword"), self.remove_word, look, "trash")
        self.undo_btn = button(tr("Undo the change"), self.undo_change, look, "undo")
        self.undo_btn.setEnabled(False)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        root.addLayout(heading(tr("Rules"), tr(
            "A file goes to the first category whose keyword is in its name. Higher in the list - stronger.")))
        root.addLayout(columns(
            column(label(tr("Categories"), "h2"), (self.cats, 1),
                   row(button(tr("New"), self.add_category, look, "plus", tip=tr("New category")),
                       button("", self.rename_category, look, "pencil", tip=tr("Rename the category")),
                       button("", self.remove_category, look, "trash", tip=tr("Remove the category")), 1)),
            column(self.words_title, (self.words, 1), row((self.word_edit, 1), self.add_btn),
                   row(self.remove_word_btn, 1)), (4, 5)), stretch=1)
        root.addLayout(row((self.hint, 1), self.undo_btn))
        mark = label()
        mark.setPixmap(self.mine_icon.pixmap(16, 16))
        root.addLayout(row(mark, (label(tr("added by you, not shipped with the program"), "dim"), 1)))
        self._fill_categories()

    # --- состояние ---

    def current(self):
        return ur.apply(self.config, self.edits)

    def category_names(self) -> list[str]:
        return list(self.current().categories)

    def selected(self) -> str | None:
        item = self.cats.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def select(self, name: str) -> None:
        for row in range(self.cats.count()):
            if self.cats.item(row).data(Qt.ItemDataRole.UserRole) == name:
                self.cats.setCurrentRow(row)
                return

    def word_names(self) -> list[str]:
        return [self.words.item(r).data(Qt.ItemDataRole.UserRole)
                for r in range(self.words.count())]

    def select_word(self, word: str) -> None:
        self.words.setCurrentRow(self.word_names().index(word))

    def is_mine(self, word: str) -> bool:
        name = self.selected()
        key = ur._find(self.edits["categories"], name) if name else None
        added = self.edits["categories"][key]["add"] if key else []
        return ur._has_word(added, word)

    def _category_is_mine(self, name: str) -> bool:
        """Создана или переименована человеком."""
        return ur._origin(self.config.base, self.edits, name) is None or any(
            ur.folder_key(new) == ur.folder_key(name)
            for new in self.edits["renamed"].values())

    # --- списки ---

    def _item(self, raw: str, mine: bool) -> QListWidgetItem:
        item = QListWidgetItem(raw)
        item.setData(Qt.ItemDataRole.UserRole, raw)
        if mine:
            item.setIcon(self.mine_icon)
            item.setToolTip(tr("Added by you, not shipped with the program"))
        return item

    def _fill_categories(self, select: str | None = None) -> None:
        keep = select or self.selected()
        names = self.category_names()
        self.cats.blockSignals(True)
        self.cats.clear()
        for name in names:
            self.cats.addItem(self._item(name, self._category_is_mine(name)))
        self.cats.blockSignals(False)
        found = ur._find(names, keep) if keep else None
        if found:
            self.select(found)
        elif self.cats.count():
            self.cats.setCurrentRow(0)
        self._fill_words()

    def _fill_words(self) -> None:
        self.words.clear()
        name = self.selected()
        self.words_title.setText(tr('Keywords of "{0}"', name) if name else tr("Keywords"))
        if name is None:
            return
        for word in self.current().categories.get(name, []):
            self.words.addItem(self._item(word, self.is_mine(word)))
        self._preview_word(self.word_edit.text())
        self._sync_buttons()

    def _sync_buttons(self) -> None:
        self.remove_word_btn.setEnabled(self.words.currentItem() is not None)
        self.undo_btn.setEnabled(bool(self.past))

    # --- действия ---

    def _do(self, fn, *args) -> bool:
        try:
            edits = fn(self.edits, self.config.base, *args)
        except ValueError as exc:
            self.hint.setText(str(exc))
            return False
        return self._keep(edits, self.edits)

    def _keep(self, edits: dict, before: dict | None) -> bool:
        """Записывает правку. Не записалось - на странице всё остаётся как в файле."""
        if self._save is not None and not self._save(edits):
            return False
        self.edits = edits
        if before is not None:
            self.past.append(before)
        self.hint.setText("")
        self._sync_buttons()
        return True

    def undo_change(self) -> None:
        if self.past and self._keep(self.past[-1], None):
            self.past.pop()
            self._fill_categories()

    def add_category(self) -> None:
        name, ok = QInputDialog.getText(self, tr("New category"), tr("Category name:"))
        if ok and self._do(ur.add_category, name):
            self._fill_categories(select=name)

    def rename_category(self) -> None:
        old = self.selected()
        if old is None:
            return
        new, ok = QInputDialog.getText(self, tr("Rename the category"), tr("New name:"), text=old)
        if ok and self._do(ur.rename_category, old, new):
            self._fill_categories(select=new)

    def remove_category(self) -> None:
        name = self.selected()
        if name is not None and self._do(ur.remove_category, name):
            self._fill_categories()

    def add_word(self) -> None:
        name = self.selected()
        word = self.word_edit.text()
        if name is not None and self._do(ur.add_word, name, word):
            self.word_edit.clear()
            self._fill_words()

    def remove_word(self) -> None:
        name = self.selected()
        item = self.words.currentItem()
        if name is None or item is None:
            return
        if self._do(ur.remove_word, name, item.data(Qt.ItemDataRole.UserRole)):
            self._fill_words()

    def _preview_word(self, text: str) -> None:
        """Что сделает слово с текущим планом — до того, как его добавили."""
        name = self.selected()
        if not text.strip() or name is None:
            self.hint.setText("")
            return
        try:
            trial = ur.add_word(self.edits, self.config.base, name, text)
        except ValueError as exc:
            self.hint.setText(str(exc))
            return
        moved = ur.moved_by(self.names, self.current(), ur.apply(self.config, trial))
        if not moved:
            # «Таких файлов нет» врало бы про слово, которое в плане есть: файл
            # с ним может и так ехать сюда, или его держит правило или шаблон.
            hits = sum(text.lower() in name.lower() for name in self.names)
            self.hint.setText(
                trn("The plan has {0} file with this keyword, but it already goes there|"
                    "The plan has {0} files with this keyword, but they already go there", hits)
                if hits else tr("There are no such files in the current plan."))
            return
        parts = ", ".join(f"{k}: {v}" for k, v in moved.most_common())
        self.hint.setText(tr("Will take from the plan: {0} ({1}).", sum(moved.values()), parts))

"""Страница «Исключения»: чего программа не трогает. Рядом сразу видно, какие файлы это сейчас."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QFileDialog, QLineEdit, QVBoxLayout, QWidget

from . import exclusions as ex, icons
from .config import Config
from .i18n import tr, trn
from .scanner import FOLDER_LIMIT, covered, reachable
from .ui_kit import Look, Table, button, column, columns, heading, label, row
from .util import rel_to


class ExclusionsPage(QWidget):
    """`add` и `remove` - действия окна: оно пишет config.json и отвечает ValueError с причиной."""

    def __init__(self, config: Config, look: Look | None = None, add=None, remove=None):
        super().__init__(objectName="page")
        self.look = look or Look()
        self.config = config
        self._add, self._remove = add, remove
        self.files: list[Path] = []      # всё, до чего программа дотянулась бы: собираем один раз
        self.setAcceptDrops(True)

        self.edit = QLineEdit()
        self.edit.setPlaceholderText(tr("Name, mask or folder: report.pdf, *.iso, D:\\Projects\\"))
        self.edit.setAccessibleName(tr("New exclusion"))
        self.edit.setClearButtonEnabled(True)
        self.edit.setAcceptDrops(False)     # иначе брошенный файл вписался бы сюда как file:///…
        self.edit.textChanged.connect(self._typed)
        self.edit.returnPressed.connect(self.add_typed)
        self.add_btn = button(tr("Add"), self.add_typed, self.look, "plus", "primary")
        self.files_btn = button(tr("Choose files…"), self.choose_files, self.look, "file")
        self.folder_btn = button(tr("Choose a folder…"), self.choose_folder, self.look, "folder")
        self.hint = label("", "dim", wrap=True)

        self.table = Table([tr("Never touch"), tr("Files")], stretch=(0,))
        self.table.setAccessibleName(tr("Exclusions"))
        self.table.currentCellChanged.connect(lambda *_: self._show_selected())
        self.remove_btn = button(tr("Remove from the list"), self.remove_selected, self.look, "trash")
        delete = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.table)
        delete.setContext(Qt.ShortcutContext.WidgetShortcut)
        delete.activated.connect(self.remove_selected)

        self.shown = Table([tr("File"), tr("Where it is")], stretch=(0, 1))
        self.shown.setAccessibleName(tr("Files that stay in place"))
        self.shown_title = label("", "h2", wrap=True)
        self.unread = label("", "error", wrap=True)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        root.addLayout(heading(tr("Exclusions"), tr(
            "Files and folders from this list always stay where they are. "
            "Program updates never change the list.")))
        root.addLayout(row((self.edit, 1), self.add_btn))
        root.addLayout(row(self.files_btn, self.folder_btn, (self.hint, 1)))
        root.addLayout(columns(
            column((self.table, 1), row(self.remove_btn, 1)),
            column(self.shown_title, (self.shown, 1)), (1, 1)), stretch=1)
        root.addWidget(self.unread)
        self.footer = label(tr("Unfinished downloads and service files are skipped without any list: {0}.",
                               ", ".join(ex.SHIPPED_IGNORE)), "dim", wrap=True)
        root.addWidget(self.footer)
        self.reload()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.footer.setVisible(event.size().height() >= 440)    # в низком окне место нужнее спискам

    # --- список ---------------------------------------------------------------------

    def entries(self) -> list[str]:
        return [self.table.item(r, 0).data(Qt.ItemDataRole.UserRole) for r in range(self.table.rowCount())]

    def selected(self) -> str | None:
        item = self.table.item(self.table.currentRow(), 0) if self.table.currentRow() >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def reload(self, config: Config | None = None, select: str = "") -> None:
        """Заново: список из настроек и файлы с диска."""
        self.config = config or self.config
        unread: list[str] = []
        self.files = reachable(self.config, problems=unread)
        # Непрочитанная папка похожа на пустую: «0 файлов» без этой строки был бы неправдой.
        self.unread.setText(trn("{0} folder could not be read, its files are not in the list.|"
                                "{0} folders could not be read, their files are not in the list.", len(unread)))
        self.unread.setToolTip("\n".join(unread))
        self.unread.setVisible(bool(unread))
        keep = select or self.selected() or ""
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.config.exclusions))
        color = self.look.colors["dim"]
        for r, entry in enumerate(self.config.exclusions):
            folder = entry.endswith(("\\", "/"))
            self.table.put(r, 0, entry, icons.icon("folder" if folder else "file", color))
            self.table.item(r, 0).setData(Qt.ItemDataRole.UserRole, entry)
            self.table.put(r, 1, self._count(covered(entry, self.files, self.config)))
        self.table.blockSignals(False)
        self.table.say_when_empty(tr("The list is empty"), tr(
            "Type a name above, choose a file, or drop files and folders here."))
        rows = [r for r, e in enumerate(self.config.exclusions) if ex.same(e, keep)]
        if self.config.exclusions:
            self.table.selectRow(rows[0] if rows else 0)
        self._typed()

    @staticmethod
    def _count(files: list[Path]) -> str:
        return f"{FOLDER_LIMIT}+" if len(files) >= FOLDER_LIMIT else str(len(files))

    # --- что сейчас под исключением ---------------------------------------------------

    def _typed(self, *_args) -> None:
        """Пока человек пишет, справа - файлы под тем, что уже написано."""
        text = self.edit.text()
        self.add_btn.setEnabled(bool(text.strip()))
        if not text.strip():
            self.hint.setText("")
            self._show_selected()
            return
        trouble = ex.problem(text)
        if trouble:
            self.hint.setText(trouble)
            self._list([], tr("No files match yet"))
            return
        files = covered(text, self.files, self.config)
        self.hint.setText(trn("Covers {0} file right now|Covers {0} files right now", len(files)) if files
                          else tr("No such files now. The entry will work for the ones that appear later."))
        self._list(files, tr('Will stay in place with "{0}"', ex.clean(text)))

    def _show_selected(self) -> None:
        if self.edit.text().strip():
            return
        entry = self.selected()
        self.remove_btn.setEnabled(entry is not None)
        if entry is None:
            self._list([], tr("Files that stay in place"))
            return
        self._list(covered(entry, self.files, self.config), tr('Stay in place because of "{0}"', entry))

    def _list(self, files: list[Path], title: str) -> None:
        self.shown_title.setText(title)
        self.shown.setRowCount(len(files))
        root = Path(self.config.downloads_path)
        for r, path in enumerate(files):
            place = rel_to(path.parent, root)
            self.shown.put(r, 0, path.name)
            self.shown.put(r, 1, tr("top of the folder") if place == "." else place, tip=str(path.parent),
                           dim=self.look.colors["dim"])
        self.shown.say_when_empty("", tr("No such files right now."))

    # --- действия ---------------------------------------------------------------------

    def add_entry(self, text: str) -> bool:
        try:
            self._add(text)
        except ValueError as exc:
            self.hint.setText(str(exc))
            return False
        return True

    def add_typed(self) -> None:
        text = self.edit.text()
        if text.strip() and self.add_entry(text):
            self.edit.clear()

    def choose_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self, tr("Files to leave in place"), str(self.config.downloads_path))
        self.add_paths(paths)

    def choose_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, tr("Folder to leave in place"), str(self.config.downloads_path))
        if path:
            self.add_paths([path])

    def add_paths(self, paths) -> None:
        for path in paths:
            try:
                entry = ex.for_folder(path, self.config) if Path(path).is_dir() else ex.for_file(path)
            except ValueError as exc:
                self.hint.setText(str(exc))
                continue
            self.add_entry(entry)

    def remove_selected(self) -> None:
        entry = self.selected()
        if entry is not None:
            self._remove(entry)

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        self.add_paths([u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()])
        event.acceptProposedAction()

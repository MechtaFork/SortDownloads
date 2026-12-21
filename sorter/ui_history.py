"""Страница «История»: прошлые сортировки и возврат любой из них."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QVBoxLayout, QWidget

from . import history
from .config import Config
from .i18n import tr, trn
from .ui_kit import Look, Table, button, column, columns, heading, label, row
from .util import listing, rel_to


def _silent(*_args, **_kwargs) -> None:
    """Страница сама по себе, без окна: сообщать некому."""


class HistoryPage(QWidget):
    def __init__(self, config: Config, look: Look | None = None, say=_silent, undone=_silent):
        super().__init__(objectName="page")
        look = look or Look()
        self.config = config
        self.say, self.undone = say, undone
        self.ops: list[history.Operation] = []

        self.table = Table([tr("When"), tr("Files")], stretch=(0,))
        self.table.setAccessibleName(tr("Earlier sorts"))
        self.table.currentCellChanged.connect(self._show_details)
        self.details = Table([tr("File"), tr("Moved to")], stretch=(0, 1))
        self.details.setAccessibleName(tr("Files of the chosen sort"))
        self.hint = label("", "dim", wrap=True)
        self.undo_btn = button(tr("Return the files"), self._undo_selected, look, "undo", "primary",
                               tr("Puts the files of the chosen sort back where they were"))

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        root.addLayout(heading(tr("History"), tr(
            "Every sort is remembered. Choose one to see what moved, and return the files if you need to.")))
        root.addLayout(columns(column((self.table, 1)), column((self.details, 1)), (3, 4)), stretch=1)
        root.addLayout(row((self.hint, 1), self.undo_btn))
        self.reload()

    def reload(self) -> None:
        """Перечитывает журналы. Нечитаемый журнал не прячем: отменить эту сортировку уже нельзя,
        и сказать об этом надо здесь, а не оставить человека гадать, куда она делась."""
        broken: list[str] = []
        self.ops = history.list_operations(self.config.downloads_path, broken)
        self.table.setRowCount(len(self.ops))
        for r, op in enumerate(self.ops):
            self.table.put(r, 0, op.when.strftime("%d.%m.%Y %H:%M"), tip=op.when.strftime("%d.%m.%Y %H:%M:%S"))
            self.table.put(r, 1, str(op.count))
        empty = not self.ops
        root = self.config.downloads_path
        if root and Path(root).is_dir():
            self.table.say_when_empty(tr("Nothing here yet"), tr("Sorts of this folder will appear here."))
        else:
            self.table.say_when_empty(tr("Folder not found"), root)
        self.undo_btn.setEnabled(not empty)
        self.hint.setText(
            trn("Unreadable logs: {0}. That sort cannot be undone from here.|"
                "Unreadable logs: {0}. Those sorts cannot be undone from here.", len(broken)) if broken else "")
        self.hint.setToolTip("\n".join(broken))
        if empty:
            self.details.setRowCount(0)
        else:
            self.table.selectRow(0)
            self._show_details(0)

    def _show_details(self, row: int, *_rest) -> None:
        if row < 0 or row >= len(self.ops):
            self.details.setRowCount(0)
            return
        root = Path(self.config.downloads_path)
        entries = self.ops[row].entries
        self.details.setRowCount(len(entries))
        for r, entry in enumerate(entries):
            src, dst = Path(entry["src"]), Path(entry["dst"])
            self.details.put(r, 0, rel_to(src, root), tip=str(src))
            self.details.put(r, 1, rel_to(dst, root), tip=str(dst))

    def _undo_selected(self) -> None:
        row = self.table.currentRow()
        if 0 <= row < len(self.ops):
            self.undo(self.ops[row])

    def undo(self, op: history.Operation) -> None:
        """Возвращает файлы одной сортировки. Без вопроса: разложить их снова - одно нажатие."""
        try:
            notes = history.undo_operation(op, self.config)
        except OSError as exc:
            self.say("error", tr("The files could not be returned"), str(exc))
            return
        if notes:
            self.say("warn", tr("Not everything returned to its place"), listing(notes))
        else:
            self.say("ok", trn("{0} file is back in its place|{0} files are back in their places", op.count))
        self.reload()
        self.undone()

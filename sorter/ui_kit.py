"""Общие детали окна: заголовки, кнопки со значком, таблицы, полоса сообщений, две колонки."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QHeaderView, QLabel, QPushButton, QScrollArea, QSizePolicy, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from . import icons, theme
from .i18n import tr

GAP = 12
NARROW = 860    # уже этого в боковом меню остаются только значки


class Look:
    """Вид, в котором сейчас рисуется окно. Страницы строятся заново при смене вида и языка."""

    def __init__(self, name: str = "dark"):
        self.name = name
        self.colors = theme.PALETTES[name]

    def icon(self, name: str, color: str = "text", size: int = 18):
        return icons.icon(name, self.colors[color], size, off=self.colors["edge"])


def label(text: str = "", name: str = "", wrap: bool = False) -> QLabel:
    made = QLabel(text)
    made.setObjectName(name)
    made.setTextFormat(Qt.TextFormat.PlainText)
    made.setWordWrap(wrap)
    return made


def button(text: str, slot, look: Look, icon: str = "", name: str = "", tip: str = "",
           color: str = "") -> QPushButton:
    made = QPushButton(text)
    made.setObjectName(name)
    if icon:
        made.setIcon(look.icon(icon, color or ("on_accent" if name == "primary" else "text")))
        made.setIconSize(QSize(18, 18))
    if tip:
        made.setToolTip(tip)
    if not text:
        made.setAccessibleName(tip)
    made.setCursor(Qt.CursorShape.PointingHandCursor)
    # Рамка фокуса - для тех, кто ходит клавишей Tab; после щелчка мышью она только мешает.
    made.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    # `clicked` несёт галочку: слот без аргументов не должен принять её за свой первый.
    made.clicked.connect(lambda _=False: slot())
    return made


def heading(title: str, lead: str = "") -> QVBoxLayout:
    box = QVBoxLayout()
    box.setSpacing(4)
    box.addWidget(label(title, "h1"))
    if lead:
        box.addWidget(label(lead, "lead", wrap=True))
    return box


class Table(QTableWidget):
    """Таблица только для чтения. Пустая - говорит посередине, почему пусто и что делать."""

    def __init__(self, headers: list[str], stretch: tuple[int, ...]):
        super().__init__(0, len(headers))
        self.setHorizontalHeaderLabels(headers)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(36)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.setIconSize(QSize(18, 18))
        self.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.setHorizontalScrollMode(QTableWidget.ScrollMode.ScrollPerPixel)
        # Tab уводит из таблицы дальше по окну, а не гоняет по клеткам.
        self.setTabKeyNavigation(False)
        head = self.horizontalHeader()
        head.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        head.setHighlightSections(False)
        for column in range(len(headers)):
            head.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch if column in stretch
                                      else QHeaderView.ResizeMode.ResizeToContents)
        box = QVBoxLayout(self.viewport())
        box.setContentsMargins(24, 16, 24, 16)
        box.addStretch(1)
        self.empty_title = label("", "emptyTitle", wrap=True)
        self.empty_hint = label("", "dim", wrap=True)
        for part in (self.empty_title, self.empty_hint):
            part.setAlignment(Qt.AlignmentFlag.AlignCenter)
            box.addWidget(part)
        box.addStretch(1)
        self.say_when_empty("", "")

    def setRowCount(self, rows: int) -> None:
        super().setRowCount(rows)
        self._sync_empty()

    def say_when_empty(self, title: str, text: str) -> None:
        self.empty_title.setText(title)
        self.empty_hint.setText(text)
        self._sync_empty()

    def _sync_empty(self) -> None:
        empty = self.rowCount() == 0
        self.empty_title.setVisible(empty and bool(self.empty_title.text()))
        self.empty_hint.setVisible(empty and bool(self.empty_hint.text()))

    def put(self, row: int, column: int, text: str, icon=None, tip: str = "", dim: str = "") -> None:
        item = QTableWidgetItem(text)
        item.setToolTip(tip or text)
        if icon is not None:
            item.setIcon(icon)
        if dim:
            item.setForeground(QColor(dim))
        self.setItem(row, column, item)


class Banner(QFrame):
    """Полоса сообщения над страницей вместо окон, которые надо закрывать.

    Виды: ok, info, warn, error. Длинный текст прокручивается внутри, действие - одной кнопкой.
    """
    def __init__(self, look: Look):
        super().__init__(objectName="banner")
        self.kind = self.title = self.text = ""
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 10, 8, 10)
        row.setSpacing(GAP)
        words = QVBoxLayout()
        words.setSpacing(2)
        self._title = label("", "h2", wrap=True)
        self._text = label("", "dim", wrap=True)
        self._text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        inner = QWidget(objectName="scrolled")
        box = QVBoxLayout(inner)
        box.setContentsMargins(0, 0, 8, 0)
        box.addWidget(self._text)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._scroll.setWidget(inner)
        words.addWidget(self._title)
        words.addWidget(self._scroll)
        row.addLayout(words, stretch=1)
        self.action = button("", self._act, look)
        self.close_btn = button("", self.dismiss, look, "close", "flat", tr("Close the message"))
        row.addWidget(self.action, alignment=Qt.AlignmentFlag.AlignTop)
        row.addWidget(self.close_btn, alignment=Qt.AlignmentFlag.AlignTop)
        self._todo = None
        self.hide()

    def say(self, kind: str, title: str, text: str = "", action: str = "", todo=None) -> None:
        self.kind, self.title, self.text = kind, title, text
        self._todo = todo
        self.setProperty("kind", kind)
        self.style().unpolish(self)
        self.style().polish(self)
        self._title.setText(title)
        self._text.setText(text)
        self._scroll.setVisible(bool(text))
        self.action.setText(action)
        self.action.setVisible(bool(action))
        self.setAccessibleName(f"{title}. {text}")
        self.show()
        self._fit()

    def dismiss(self) -> None:
        self.kind = self.title = self.text = ""
        self._todo = None
        self.hide()

    def _act(self) -> None:
        todo = self._todo
        if todo is not None:
            todo()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit()

    def _fit(self) -> None:
        width = max(self._scroll.viewport().width() - 8, 120)
        need = self._text.heightForWidth(width) + 4
        # Не больше седьмой части окна: под сообщением должна остаться видна страница.
        self._scroll.setFixedHeight(min(need, max(44, self.window().height() // 7)))


def columns(left: QWidget, right: QWidget, ratio: tuple[int, int] = (1, 1)) -> QHBoxLayout:
    """Две колонки с долями ширины, которые не зависят от содержимого."""
    for part in (left, right):
        policy = part.sizePolicy()
        policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
        part.setSizePolicy(policy)
    return row((left, ratio[0]), (right, ratio[1]), spacing=16)


def column(*parts) -> QWidget:
    """Колонка из виджетов и раскладок. Кортеж (виджет, доля) растягивается."""
    holder = QWidget()
    box = QVBoxLayout(holder)
    box.setContentsMargins(0, 0, 0, 0)
    box.setSpacing(8)
    for part in parts:
        part, stretch = part if isinstance(part, tuple) else (part, 0)
        if isinstance(part, QWidget):
            box.addWidget(part, stretch)
        else:
            box.addLayout(part, stretch)
    return holder


def row(*parts, spacing: int = 8) -> QHBoxLayout:
    """Строка. Число - растяжка, кортеж (виджет, доля) растягивается."""
    line = QHBoxLayout()
    line.setSpacing(spacing)
    for part in parts:
        if isinstance(part, int):
            line.addStretch(part)
        elif isinstance(part, tuple):
            line.addWidget(part[0], part[1])
        else:
            line.addWidget(part)
    return line


def page() -> tuple[QWidget, QVBoxLayout]:
    holder = QWidget(objectName="page")
    box = QVBoxLayout(holder)
    box.setContentsMargins(24, 20, 24, 20)
    box.setSpacing(GAP)
    return holder, box


def card(*parts) -> QFrame:
    frame = QFrame(objectName="card")
    box = QVBoxLayout(frame)
    box.setContentsMargins(18, 16, 18, 16)
    box.setSpacing(10)
    for part in parts:
        if isinstance(part, QWidget):
            box.addWidget(part)
        else:
            box.addLayout(part)
    return frame


def scrolled(*parts) -> QScrollArea:
    inner = QWidget(objectName="scrolled")
    box = QVBoxLayout(inner)
    box.setContentsMargins(0, 0, 10, 0)
    box.setSpacing(GAP)
    for part in parts:
        box.addWidget(part)
    box.addStretch(1)
    area = QScrollArea()
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setWidgetResizable(True)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setWidget(inner)
    return area

"""Окно программы на PySide6: боковое меню и страницы «Разбор», «Исключения», «Правила», «История»…"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMenu,
    QStackedWidget, QVBoxLayout, QWidget,
)

from . import exclusions as ex, history, i18n, icons, theme, user_rules, win_frame, window_file, window_geometry
from .config import Config
from .i18n import tr, trn
from .mover import apply
from .planner import Move, build_plan, external_3d_warning
from .scanner import kept_by_exclusions
from .ui_exclusions import ExclusionsPage
from .ui_help import SHORTCUTS, HelpPage
from .ui_history import HistoryPage
from .ui_kit import NARROW, Banner, Look, Table, button, heading, label, page, row
from .ui_rules import RulesPage
from .ui_settings import SettingsPage
from .util import (
    PLAN_EMPTY, PLAN_NO_FOLDER, PLAN_NOT_BUILT, nothing_to_apply, rel_to, report, report_title,
    settings_message, shown_path,
)
from .version import REPO

PAGES = [("sort", "Sorting", "sort"), ("exclusions", "Exclusions", "shield"), ("rules", "Rules", "rules"),
         ("history", "History", "history"), ("settings", "Settings", "settings"), ("help", "Help", "help")]
SIDE_WIDE, SIDE_NARROW = 208, 62


def _asset(name: str) -> Path:
    """Файл из папки sorter: рядом с модулями, а в сборке - в распакованной папке."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "sorter" / name


def program_icon() -> QIcon:
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent.parent
    return QIcon(str(base / "icon.ico"))


class MainWindow(QWidget):
    def __init__(self, config_path: Path):
        super().__init__(objectName="root")
        self.config_path = Path(config_path)
        first_time = not self.config_path.exists()
        self.config = Config.load(self.config_path)
        self.config.settle(self.config_path)
        # Последняя годная папка: пустое поле пути её не затирает (`_save_settings`).
        self.saved_path = self.config.downloads_path
        self.moves: list[Move] = []
        # Из трёх пустых планов у каждого своя причина (`util.nothing_to_apply`).
        self._plan_state = PLAN_NOT_BUILT
        self.unread_tail = ""
        # Для каких папок и галочек построен показанный план. None - плана на экране нет.
        self._planned_for: tuple | None = None
        self._last_log: Path | None = None
        self.current = "sort"

        self.setMinimumSize(680, 560)
        self.resize(1040, 700)
        self.window_path = self.config_path.with_name("window.json")
        saved = window_file.load(self.window_path)
        window_geometry.restore(self, saved.get("qt") if isinstance(saved, dict) else None)

        self._outer = QHBoxLayout(self)
        self._outer.setContentsMargins(0, 0, 0, 0)
        self._outer.setSpacing(0)
        self._body: QWidget | None = None
        self._build()
        for keys, _what, method in SHORTCUTS:
            if method:
                self._bind(keys, method)
        QApplication.styleHints().colorSchemeChanged.connect(self._system_theme_changed)
        self._greet(first_time)

    def _bind(self, keys: str, method: str) -> None:
        shortcut = QShortcut(QKeySequence(keys), self)
        kind, _, target = method.partition(":")
        shortcut.activated.connect((lambda: self.open_page(target)) if kind == "page"
                                   else getattr(self, method))

    # --- постройка окна ---------------------------------------------------------------

    def theme_name(self) -> str:
        if self.config.theme in theme.PALETTES:
            return self.config.theme
        light = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Light
        return "light" if light else "dark"

    def _build(self) -> None:
        """Всё содержимое окна. Смена вида и языка строит его заново - так ни одна надпись не отстанет."""
        self.look = Look(self.theme_name())
        self.setWindowTitle(tr("Downloads Sorter"))
        self.setStyleSheet(theme.sheet(self.look.name, _asset(f"check_{self.look.name}.svg").as_posix()))
        self._body = QWidget()
        line = QHBoxLayout(self._body)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(0)
        line.addWidget(self._side())
        right = QVBoxLayout()
        right.setSpacing(0)
        self.banner = Banner(self.look)
        holder = QHBoxLayout()
        holder.setContentsMargins(24, 14, 24, 0)
        holder.addWidget(self.banner)
        right.addLayout(holder)
        self.stack = QStackedWidget()
        right.addWidget(self.stack, stretch=1)
        line.addLayout(right, stretch=1)
        self.pages: dict[str, QWidget] = {}
        self.settings = self._add_page("settings", SettingsPage(self.config, self.look, self))
        self.to_3d, self.path_3d_edit = self.settings.to_3d, self.settings.path_3d_edit
        self.browse_3d_btn = self.settings.browse_3d_btn
        self._add_page("sort", self._sort_page())
        self.stack.setCurrentWidget(self.pages["sort"])
        self._outer.addWidget(self._body)
        self.find_btn.setFocus()
        self._fit_side()
        self._sync_plan()
        self._paint_frame()

    def _rebuild(self) -> None:
        """Заново в новом виде или языке: страница, план и сообщение на экране остаются."""
        old, planned, resort = self._body, self.plan_shown(), self.resort.isChecked()
        path, focus = self.path_edit.text(), self.current
        said = (self.banner.kind, self.banner.title)
        self._build()
        self._outer.removeWidget(old)
        old.hide()
        old.deleteLater()
        self.path_edit.setText(path)
        self.resort.blockSignals(True)
        self.resort.setChecked(resort)
        self.resort.blockSignals(False)
        if planned:
            self.preview()
        self.open_page(focus)
        if said[0] in ("warn", "error"):
            self._greet(False)

    def _add_page(self, key: str, made: QWidget) -> QWidget:
        self.pages[key] = made
        self.stack.addWidget(made)
        return made

    def _side(self) -> QWidget:
        self.side = QWidget(objectName="side")
        self.side.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        box = QVBoxLayout(self.side)
        box.setContentsMargins(8, 14, 8, 12)
        box.setSpacing(4)
        self.mark = QLabel()
        self.mark.setPixmap(program_icon().pixmap(28, 28))
        self.brand = label(tr("Downloads\nSorter"), "brand")
        top = row(self.mark, (self.brand, 1), spacing=10)
        top.setContentsMargins(9, 0, 0, 12)
        box.addLayout(top)
        self.nav = {}
        group = QButtonGroup(self.side)
        for key, title, icon in PAGES:
            if key == "settings":
                box.addStretch(1)
            made = button(tr(title), lambda k=key: self.open_page(k), self.look, icon, "nav")
            made.setCheckable(True)
            made.setAccessibleName(tr(title))
            group.addButton(made)
            box.addWidget(made)
            self.nav[key] = made
        self.nav[self.current].setChecked(True)
        return self.side

    def _fit_side(self) -> None:
        narrow = self.width() < NARROW
        self.side.setFixedWidth(SIDE_NARROW if narrow else SIDE_WIDE)
        self.brand.setVisible(not narrow)
        for key, title, _icon in PAGES:
            self.nav[key].setText("" if narrow else tr(title))
            self.nav[key].setToolTip(tr(title) if narrow else "")

    def _sort_page(self) -> QWidget:
        holder, root = page()
        root.addLayout(heading(tr("Sorting")))

        self.path_edit = QLineEdit(shown_path(self.config.downloads_path))
        self.path_edit.setPlaceholderText(tr("Folder to sort"))
        self.path_edit.setAccessibleName(tr("Folder to sort"))
        # `editingFinished`, а не каждая буква: на полпути путь ведёт в чужую папку.
        self.path_edit.editingFinished.connect(self.refresh_plan)
        self.browse_btn = button(tr("Choose…"), self.browse_folder, self.look, "folder")
        self.open_btn = button("", self.open_downloads, self.look, "open", tip=tr("Open the folder"))
        root.addLayout(row((self.path_edit, 1), self.browse_btn, self.open_btn))

        self.resort = QCheckBox(tr("Re-sort old files"))
        self.resort.setToolTip(tr(
            "Also check what the program has already sorted, so that new rules\n"
            "apply to old downloads. Other folders (unpacked archives, games,\n"
            "projects) are never touched."))
        self.resort.stateChanged.connect(lambda *_: self.refresh_plan())
        self.kept_btn = button("", lambda: self.open_page("exclusions"), self.look, "shield", "flat",
                               tr("Open the list of exclusions"))
        root.addLayout(row(self.resort, 1, self.kept_btn))

        self.table = Table([tr("File"), tr("Goes to"), tr("Why")], stretch=(0, 1))
        self.table.setAccessibleName(tr("What will move"))
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._table_menu)
        root.addWidget(self.table, stretch=1)

        self.status = label("", "dim", wrap=True)
        self.find_btn = button(tr("Find files"), self.find, self.look, "search",
                               tip=tr("Shows what would move and where. Moves nothing."))
        self.apply_btn = button("", self.do_apply, self.look, "check")
        root.addLayout(row((self.status, 1), self.find_btn, self.apply_btn))
        return holder

    def _greet(self, first_time: bool) -> None:
        """Что сказать при открытии: испорченные настройки, перенесённые исключения, первый запуск."""
        config = self.config
        if config.problems or config.notices:
            title, text, broken = settings_message(config.problems, config.notices)
            if config.locked:
                self.banner.say("error", title, text, tr("Start with new settings"), self.start_over)
            else:
                self.banner.say("warn" if broken else "info", title, text)
        elif first_time:
            self.banner.say("info", tr("Nothing moves without you"), tr(
                "Press \"Find files\" and look at the list. Files move only when you press \"Move\", "
                "and every move can be undone."), tr("How to use"), self.show_help)

    # --- страницы ----------------------------------------------------------------------

    def open_page(self, key: str) -> None:
        self._ready_page(key)
        if key != self.current and self.banner.kind in ("ok", "info"):
            self.banner.dismiss()   # «перемещено 12 файлов» над чужой страницей уже ни о чём
        self.current = key
        self.nav[key].setChecked(True)
        self.stack.setCurrentWidget(self.pages[key])

    def _ready_page(self, key: str) -> None:
        """Страница построена и показывает то, что есть сейчас."""
        if key not in self.pages:
            self._add_page(key, self._make_page(key))
        elif key == "exclusions":
            self._sync_config()
            self.pages[key].reload(self.config)
        elif key == "history":
            self._sync_config()
            self.pages[key].config = self.config
            self.pages[key].reload()
        elif key == "rules":
            self.pages[key].names = [mv.src.name for mv in self.moves]

    def _make_page(self, key: str) -> QWidget:
        self._sync_config()
        if key == "exclusions":
            return ExclusionsPage(self.config, self.look, self.add_exclusion, self.remove_exclusion)
        if key == "rules":
            return RulesPage(self.config, [mv.src.name for mv in self.moves], self.look, self._write_rules)
        if key == "history":
            return HistoryPage(self.config, self.look, self.banner.say,
                               lambda: self.refresh_plan(force=True))
        return HelpPage(self.look)

    def show_help(self) -> None:
        section = self.current if self.current != "help" else "sort"
        self.open_page("help")
        self.pages["help"].show_section(section)

    # --- настройки -----------------------------------------------------------------------

    def set_theme(self, name: str) -> None:
        self.config.theme = name
        self._after_look_change()

    def set_language(self, code: str) -> None:
        self.config.language = i18n.set_language(code)
        self._after_look_change()

    def _after_look_change(self) -> None:
        trouble = self._save_settings()
        self._rebuild()
        if trouble:
            self.banner.say("error", tr("The settings were not saved"), trouble)

    def _system_theme_changed(self, *_args) -> None:
        if self.config.theme == "system" and self.theme_name() != self.look.name:
            self._rebuild()

    def _sync_config(self) -> None:
        """Переносит значения полей в конфиг."""
        self.config.downloads_path = self.path_edit.text().strip()
        if not isinstance(self.config.external_3d, dict):
            self.config.external_3d = {}
        self.config.external_3d["enabled"] = self.to_3d.isChecked()
        self.config.external_3d["path"] = self.path_3d_edit.text().strip()

    def _save_settings(self) -> str:
        """Пишет config.json. Возвращает причину, если не вышло; пустая строка - записано.

        Пустое поле пути не сохраняет: это не «другая папка», а недописанная правка, и на её место
        встаёт последняя годная. Папку, которой сейчас нет на диске, сохраняет: флешку вернут.
        """
        self._sync_config()
        typed = self.config.downloads_path
        if not typed:
            self.config.downloads_path = self.saved_path
        try:
            self.config.save(self.config_path)
        except OSError as exc:
            return str(exc)
        finally:
            saved, self.config.downloads_path = self.config.downloads_path, typed
        self.saved_path = saved
        return ""

    def start_over(self) -> None:
        """Испорченный config.json - в сторону, рядом новый (`Config.start_over`)."""
        self._sync_config()
        try:
            self.config.start_over(self.config_path)
        except OSError as exc:
            self.banner.say("error", tr("The settings were not saved"), str(exc))
            return
        self.config.problems, self.config.notices = [], []
        self.banner.say("ok", tr("New settings are saved"),
                        tr("The damaged file is kept next to them as config.broken.json."))
        self.refresh_plan(force=True)

    # --- исключения ----------------------------------------------------------------------

    def add_exclusion(self, text: str) -> None:
        """Причина отказа - ValueError. Пишет сразу: закрытия окна список не ждёт."""
        self.config.refresh_exclusions(self.config_path)
        self._keep_exclusions(ex.add(self.config.exclusions, text), ex.clean(text))

    def remove_exclusion(self, text: str) -> None:
        self.config.refresh_exclusions(self.config_path)
        if self._keep_exclusions(ex.remove(self.config.exclusions, text)):
            self.banner.say("info", tr('"{0}" is off the list', text),
                            tr("The next sort may move such files."), tr("Put it back"),
                            lambda: self._put_back(text))

    def _put_back(self, text: str) -> None:
        self.banner.dismiss()
        if not ex.contains(self.config.exclusions, text):
            self.add_exclusion(text)

    def _keep_exclusions(self, entries: list[str], select: str = "") -> bool:
        before, self.config.exclusions = self.config.exclusions, entries
        if self.config.locked:
            # Человек меняет список сам - значит, готов продолжать. Испорченный файл остаётся рядом.
            self.start_over()
        trouble = self._save_settings()
        if trouble:
            self.config.exclusions = before
            self.banner.say("error", tr("The exclusion list was not saved"), trouble)
        if "exclusions" in self.pages:
            self.pages["exclusions"].reload(self.config, select)
        self.refresh_plan(force=True)
        return not trouble

    def exclude_file(self, name: str) -> None:
        """«Не трогать этот файл» из меню строки плана."""
        entry = ex.for_file(name)
        try:
            self.add_exclusion(entry)
        except ValueError as exc:
            self.banner.say("info", str(exc))
            return
        if ex.contains(self.config.exclusions, entry):
            self.banner.say("ok", tr('"{0}" will stay in place', entry), "",
                            tr("Open the list"), lambda: self.open_page("exclusions"))

    # --- папки ---------------------------------------------------------------------------

    def browse_folder(self) -> None:
        d = QFileDialog.getExistingDirectory(self, tr("Folder to sort"), self.path_edit.text() or "")
        if d:
            self.path_edit.setText(shown_path(d))
            self.refresh_plan()

    def browse_3d_folder(self) -> None:
        d = QFileDialog.getExistingDirectory(self, tr("Folder for 3D models"), self.path_3d_edit.text() or "")
        if d:
            self.path_3d_edit.setText(shown_path(d))
            self.refresh_plan()

    def _open(self, path: str) -> None:
        if not path or not Path(path).is_dir():
            self.banner.say("warn", *nothing_to_apply(PLAN_NO_FOLDER))
            return
        try:
            os.startfile(path)  # type: ignore[attr-defined]
        except OSError as exc:
            self.banner.say("error", tr("The folder did not open"), str(exc))

    def open_downloads(self) -> None:
        self._open(self.path_edit.text().strip())

    def open_settings_folder(self) -> None:
        self._open(str(self.config_path.parent))

    def open_site(self) -> None:
        QDesktopServices.openUrl(QUrl(REPO))

    # --- правила ---------------------------------------------------------------------------

    def rule_menu(self, row: int) -> QMenu | None:
        """Меню строки плана. None - строки нет."""
        if not 0 <= row < len(self.moves):
            return None
        src = self.moves[row].src
        name = src.name
        menu = QMenu(self)
        into = menu.addMenu(tr("Always put into"))
        for category in self.config.categories:
            into.addAction(category).triggered.connect(
                lambda _=False, c=category: self.set_file_rule(name, c))
        if user_rules.file_rule(self.config.user_rules, name):
            menu.addAction(tr("Remove my rule")).triggered.connect(
                lambda _=False: self.clear_file_rule(name))
        menu.addAction(self.look.icon("shield"), tr("Never touch this file")).triggered.connect(
            lambda _=False: self.exclude_file(name))
        menu.addSeparator()
        menu.addAction(self.look.icon("open"), tr("Open its folder")).triggered.connect(
            lambda _=False: self._open(str(src.parent)))
        return menu

    def _table_menu(self, pos) -> None:
        menu = self.rule_menu(self.table.rowAt(pos.y()))
        if menu is not None:
            menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            menu.exec(self.table.viewport().mapToGlobal(pos))

    def set_file_rule(self, name: str, category: str) -> None:
        self._change_rules(user_rules.set_file, name, category)

    def clear_file_rule(self, name: str) -> None:
        self._change_rules(user_rules.clear_file, name)

    def _change_rules(self, fn, *args) -> None:
        try:
            edits = fn(self.config.user_rules, self.config.base, *args)
        except ValueError as exc:
            self.banner.say("info", tr("The rule was not set"), str(exc))
            return
        if self._write_rules(edits) and "rules" in self.pages:
            # Страница правил держит свои правки: перечитать её дешевле, чем сливать.
            gone = self.pages.pop("rules")
            self.stack.removeWidget(gone)
            gone.deleteLater()

    def _write_rules(self, edits) -> bool:
        """Пишет my_rules.json, перечитывает правила и перестраивает показанный план.

        Нечитаемый файл не переписываем: там правки человека, и заменить их пустыми нельзя.
        """
        if self.config.user_rules_unreadable:
            self.banner.say("error", tr("The rules were not saved"), tr(
                "{0} cannot be read, and the window does not write over it so as not to erase your rules. "
                "Fix it in an editor or delete it and try again.", user_rules.USER_RULES_FILENAME))
            return False
        try:
            user_rules.write(user_rules.path_for(self.config_path), edits)
        except OSError as exc:
            self.banner.say("error", tr("The rules were not saved"), str(exc))
            return False
        fresh = Config.load(self.config_path)
        for name in ("categories", "patterns", "overrides", "managed_folders", "base", "user_rules",
                     "user_rules_unreadable"):
            setattr(self.config, name, getattr(fresh, name))
        self.refresh_plan(force=True)
        return True

    # --- план --------------------------------------------------------------------------------

    @property
    def plan_state(self) -> str:
        return self._plan_state

    @plan_state.setter
    def plan_state(self, value: str) -> None:
        self._plan_state = value
        self._sync_plan()

    def _sync_plan(self) -> None:
        """Кнопки, счётчик и слова в пустой таблице - по состоянию плана.

        Главная кнопка одна: пока двигать нечего - «Найти файлы», есть что - «Переместить».
        """
        ready = not self._plan_state and bool(self.moves)
        title, text = nothing_to_apply(self._plan_state or PLAN_EMPTY)
        self.apply_btn.setText(trn("Move {0} file|Move {0} files", len(self.moves)) if ready else tr("Move"))
        self.apply_btn.setEnabled(ready)
        self.apply_btn.setToolTip("" if ready else f"{title}. {text}")
        for made, main, icon in ((self.apply_btn, ready, "check"), (self.find_btn, not ready, "search")):
            made.setObjectName("primary" if main else "")
            made.setIcon(self.look.icon(icon, "on_accent" if main else "text"))
            made.style().unpolish(made)
            made.style().polish(made)
        self.table.say_when_empty(title, text)
        if not self.plan_shown():
            self.kept_btn.hide()

    def _plan_key(self) -> tuple:
        """Всё, от чего зависит план: обе папки и обе галочки."""
        return (self.path_edit.text().strip(), self.path_3d_edit.text().strip(),
                self.to_3d.isChecked(), self.resort.isChecked())

    def plan_shown(self) -> bool:
        """Показан ли план (или его попытка): «Найти файлы» уже нажимали."""
        return self._planned_for is not None

    def refresh_plan(self, force: bool = False) -> None:
        """Пересобирает ПОКАЗАННЫЙ план, если изменилось то, из чего он построен.

        Нового не строит: поиск запускает только «Найти файлы» (Алексей 30.10).
        """
        if self.plan_shown() and (force or self._planned_for != self._plan_key()):
            self.preview()

    def find(self) -> None:
        self.open_page("sort")
        self.banner.dismiss()
        self.preview()

    def preview(self) -> None:
        """Строит план и показывает его. Файлы не трогает."""
        self._sync_config()
        self.config.refresh_exclusions(self.config_path)
        self._planned_for = self._plan_key()
        root = Path(self.config.downloads_path)
        self.unread_tail = ""
        self.status.setToolTip("")
        if not self.config.downloads_path or not root.is_dir():
            self._show_moves([], root)
            self.plan_state = PLAN_NO_FOLDER
            self.kept_btn.hide()
            self.status.setText(tr("Folder not found"))
            return
        # Папка, которую не удалось прочитать, наружу выглядит пустой: «0 файлов» на ней - неверный
        # ответ уверенным тоном, поэтому о ней сказано в строке состояния и в подсказке.
        unread: list[str] = []
        held: list[Path] = []
        deep = self.resort.isChecked()
        moves = build_plan(self.config, send_3d_external=self.to_3d.isChecked(), deep=deep,
                           problems=unread, held=held)
        self._show_moves(moves, root)
        kept = len(kept_by_exclusions(self.config, deep=deep, problems=[])) + len(held)
        self.kept_btn.setText(trn("{0} file stays under exclusions|{0} files stay under exclusions", kept))
        self.plan_state = PLAN_EMPTY if not moves else ""
        self.kept_btn.setVisible(bool(kept))
        if unread:
            self.unread_tail = " " + trn("{0} folder could not be read, its files are not in the list.|"
                                         "{0} folders could not be read, their files are not in the list.",
                                         len(unread))
            self.status.setToolTip("\n".join(unread))
        hint = tr("Right-click a file to change where it goes or to leave it alone.") if moves else ""
        warning = external_3d_warning(self.config, self.to_3d.isChecked())
        self.status.setText(" ".join(t for t in (hint, warning, self.unread_tail.strip()) if t))

    def _show_moves(self, moves: list[Move], root: Path) -> None:
        self.moves = moves
        dim = self.look.colors["dim"]
        self.table.setRowCount(len(moves))
        for r, mv in enumerate(moves):
            kind = icons.KINDS.get(mv.dst.parent.name, "file")
            self.table.put(r, 0, rel_to(mv.src, root), icons.icon(kind, dim), tip=str(mv.src))
            target = rel_to(mv.dst.parent, root)
            if mv.dst.name != mv.src.name:
                target = tr("{0} as {1}", target, mv.dst.name)
            self.table.put(r, 1, target, tip=str(mv.dst))
            self.table.put(r, 2, tr(mv.note), dim=dim)

    # --- перенос и возврат ----------------------------------------------------------------------

    def do_apply(self) -> None:
        """Переносит показанный план. Вопроса нет: список на экране, а всё перенесённое возвращается."""
        if self.moves and self._planned_for != self._plan_key():
            # Поле уже показывает другую папку, а план построен по прежней: двигать по нему нельзя.
            self.preview()
        if not self.moves:
            self.banner.say("info", *nothing_to_apply(self.plan_state or PLAN_EMPTY))
            return
        self.config.refresh_exclusions(self.config_path)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            result = apply(self.moves, self.config, dry_run=False)
        finally:
            QApplication.restoreOverrideCursor()
        self._save_settings()
        self.preview()
        self._last_log = result.undo_log
        trouble = (result.errors or result.notes or result.undo_failed or result.kept or result.blocked)
        if trouble:
            title, text = report_title(result), report(result)
        else:
            title, text = trn("{0} file moved|{0} files moved", result.moved), ""
        self.banner.say("warn" if trouble else "ok", title, text,
                        tr("Return the files") if result.undo_log else "", self.undo_last)

    def undo_last(self) -> None:
        """Возвращает файлы сортировки, сделанной только что. Более ранние - на странице истории."""
        log, self._last_log = self._last_log, None
        if log is None:
            return
        broken: list[str] = []
        found = [op for op in history.list_operations(log.parent.parent, broken) if op.log_path == log]
        if not found:
            self.banner.say("warn", tr("Nothing to return"),
                            "\n".join([tr("This sort is no longer in History."), *broken]))
            return
        self._ready_page("history")
        self.pages["history"].undo(found[0])

    # --- события окна -------------------------------------------------------------------------------

    def _paint_frame(self) -> None:
        if self.isVisible():
            c = self.look.colors
            win_frame.paint(int(self.winId()), self.look.name == "dark", c["side"], c["text"])

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._paint_frame()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._body is not None:
            self._fit_side()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow() and self.current == "exclusions":
            # Вернулись из проводника - файлы могли смениться.
            self.pages["exclusions"].reload(self.config)

    def closeEvent(self, event) -> None:
        self._save_settings()
        self._save_window()
        super().closeEvent(event)

    def _save_window(self) -> None:
        """Ключ qt в window.json; другие ключи остаются как были."""
        saved = window_file.load(self.window_path)
        state = saved if isinstance(saved, dict) else {}
        state["qt"] = window_geometry.encode(self)
        window_file.save(self.window_path, state)


def launch(config_path: Path) -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setWindowIcon(program_icon())
    win = MainWindow(config_path)
    win.show()
    app.exec()

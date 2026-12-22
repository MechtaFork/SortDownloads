"""Страница «Справка»: что делает программа, по страницам окна, клавиши и частые вопросы."""
from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QGridLayout, QVBoxLayout, QWidget

from .i18n import tr
from .ui_kit import Look, card, heading, label, scrolled

# Ключ раздела - ключ страницы окна: F1 открывает справку на той странице, где стоит человек.
SECTIONS = [
    ("sort", "Sorting", [
        "The program looks through your downloads and moves each file into a folder like Study \\ Documents: first the category, then the type of file.",
        "1. Check the folder at the top. Usually it is Downloads and there is nothing to change.",
        "2. Press \"Find files\". You will see a list: what will move, where to, and why. Nothing has moved yet.",
        "3. If the list looks right, press \"Move\". If you change your mind, press \"Return the files\" in the message at the top, or do it later in History.",
        "Right-click a file in the list to always put it into a category or to never touch it.",
        "\"Re-sort old files\" also checks the files sorted earlier. Use it after changing the rules.",
        "The program enters only its own category folders. Unpacked archives, games and projects in Downloads are never taken apart.",
    ]),
    ("exclusions", "Exclusions", [
        "Everything on this list stays where it is: an ordinary sort, a re-sort of old files and returning files all skip it.",
        "report.pdf - a file or a folder with exactly this name. *.iso - every file with this ending. Backup*.zip - names that begin with Backup and end with .zip. The star stands for any characters, the question mark for one.",
        "Projects\\ - a folder with everything inside. The slash at the end means a folder. You can also write the full path: D:\\Projects\\.",
        "While you type, the files the entry covers right now are shown on the right. You can also choose files, choose a folder, or drop them onto the page.",
        "New files are not put into an excluded folder either.",
        "The list is kept in your settings (config.json), and there is a copy next to it. Program updates do not touch it.",
    ]),
    ("rules", "Rules", [
        "A category is a folder and a list of keywords. If a keyword is part of the file name, the file goes to that category. The category higher in the list wins.",
        "While you type a new keyword, the page shows how many files of the current list it will take.",
        "Changes are saved at once. \"Undo the change\" goes one step back.",
        "Files the program could not recognise go to Others.",
    ]),
    ("history", "History", [
        "Every sort is kept here with the list of its files. \"Return the files\" puts them back where they were.",
        "If you sorted several times, return the latest sort first.",
        "A file that is under an exclusion now stays in place even when you return the rest.",
    ]),
    ("settings", "Settings", [
        "3D models can go to a separate folder, each type into its own subfolder.",
        "The window can be light, dark, or the same as Windows. The language changes at once, without a restart.",
    ]),
    ("keys", "Keyboard", []),
    ("console", "Command line", [
        "Сортировщик.exe --cli shows the plan without the window. --apply moves the files, --deep also checks the files sorted earlier, --path D:\\Folder sorts another folder. Exclusions work there as well.",
    ]),
    ("faq", "Common questions", [
        "A file goes to the wrong place. Right-click it in the list and choose the category, or add a keyword in Rules.",
        "A file must not move. Right-click it and choose \"Never touch this file\", or add it in Exclusions.",
        "\"Move\" is off. Press \"Find files\" first; if the list is empty, everything is already in its place.",
        "Can files be lost? No: the program only moves files and never overwrites. If the name is taken, the file is saved as \"name (1)\".",
        "The settings file is damaged. The program takes your settings and exclusions from the copy and says so. If there is no copy either, it moves nothing until you decide what to do.",
    ]),
]

# (клавиши, что делают, метод окна)
SHORTCUTS = [
    ("F5", "Find files", "find"),
    ("Ctrl+Return", "Move the files from the list", "do_apply"),
    ("Ctrl+Z", "Return the files of the sort just made", "undo_last"),
    ("Ctrl+O", "Choose the folder to sort", "browse_folder"),
    ("Ctrl+1", "Sorting", "page:sort"),
    ("Ctrl+2", "Exclusions", "page:exclusions"),
    ("Ctrl+3", "Rules", "page:rules"),
    ("Ctrl+4", "History", "page:history"),
    ("Ctrl+5", "Settings", "page:settings"),
    ("F1", "Help for the open page", "show_help"),
    ("Delete", "Remove the chosen exclusion", ""),
]


def whole_paths(text: str) -> str:
    """Строка не рвётся между «D:» и «\\»: невидимый соединитель слов внутри пути."""
    return text.replace(":\\", ":\u2060\\")


class HelpPage(QWidget):
    def __init__(self, look: Look | None = None):
        super().__init__(objectName="page")
        self.cards = {}
        for key, title, paragraphs in SECTIONS:
            parts = [label(tr(title), "h2")]
            parts += [label(whole_paths(tr(p)), wrap=True) for p in paragraphs]
            if key == "keys":
                parts.append(self._keys())
            self.cards[key] = card(*parts)
        self.area = scrolled(*self.cards.values())
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        root.addLayout(heading(tr("How to use")))
        root.addWidget(self.area, stretch=1)

    @staticmethod
    def _keys() -> QWidget:
        holder = QWidget()
        grid = QGridLayout(holder)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(8)
        for n, (keys, what, _method) in enumerate(SHORTCUTS):
            grid.addWidget(label(keys.replace("Return", "Enter"), "h2"), n, 0)
            grid.addWidget(label(tr(what), wrap=True), n, 1)
        grid.setColumnStretch(1, 1)
        return holder

    def show_section(self, key: str) -> None:
        """Прокрутить к разделу. После показа: до него у карточек ещё нет мест."""
        QTimer.singleShot(0, self, lambda: self.area.verticalScrollBar().setValue(
            max(0, self.cards.get(key, self.cards["sort"]).y() - 4)))

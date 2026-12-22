"""Страница «Настройки»: папка 3D, вид, язык, где лежат файлы программы."""
from __future__ import annotations

from PySide6.QtWidgets import QButtonGroup, QCheckBox, QLineEdit, QVBoxLayout, QWidget

from . import i18n
from .config import DEFAULT_3D_EXTENSIONS, Config, external_3d_extensions
from .i18n import tr
from .ui_kit import Look, button, card, heading, label, row, scrolled
from .util import shown_path
from .version import VERSION


class Choice(QWidget):
    """Ряд кнопок, из которых выбрана одна."""

    def __init__(self, options: list[tuple[str, str, str]], current: str, picked, look: Look, name: str):
        super().__init__()
        self.setAccessibleName(name)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons = {}
        for value, text, icon in options:
            made = button(text, lambda v=value: picked(v), look, icon, "choice")
            made.setCheckable(True)
            made.setChecked(value == current)
            self.group.addButton(made)
            self.buttons[value] = made
        line = row(*self.buttons.values(), 1)
        line.setContentsMargins(0, 0, 0, 0)
        self.setLayout(line)


class SettingsPage(QWidget):
    """`win` - окно: оно хранит настройки и умеет перестроиться."""

    def __init__(self, config: Config, look: Look, win):
        super().__init__(objectName="page")
        outer = config.external_3d if isinstance(config.external_3d, dict) else {}
        extensions = sorted(external_3d_extensions(outer) or DEFAULT_3D_EXTENSIONS)

        self.to_3d = QCheckBox(tr("Keep 3D models in a separate folder"))
        self.to_3d.setChecked(bool(outer.get("enabled", False)))
        self.path_3d_edit = QLineEdit(shown_path(outer.get("path", "")))
        self.path_3d_edit.setPlaceholderText(tr("Folder for 3D models"))
        self.path_3d_edit.setAccessibleName(tr("Folder for 3D models"))
        self.browse_3d_btn = button(tr("Choose…"), win.browse_3d_folder, look, "folder")
        self.to_3d.stateChanged.connect(lambda *_: win.refresh_plan())
        self.path_3d_edit.editingFinished.connect(win.refresh_plan)

        self.theme = Choice(
            [("system", tr("As in Windows"), "monitor"), ("light", tr("Light"), "sun"), ("dark", tr("Dark"), "moon")],
            config.theme, win.set_theme, look, tr("Theme"))
        self.language = Choice([(code, name, "") for code, name in i18n.LANGUAGES.items()],
                               i18n.language(), win.set_language, look, tr("Language"))
        self.config_path = label(str(win.config_path.parent), "dim", wrap=True)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        root.addLayout(heading(tr("Settings")))
        root.addWidget(scrolled(
            card(label(tr("3D models"), "h2"), self.to_3d, row((self.path_3d_edit, 1), self.browse_3d_btn),
                 label(tr("Files {0} go there, each type into its own folder. While a folder is set, it is kept "
                          "in order even with the box off; clear the field to stop that.",
                          ", ".join(extensions)), "dim", wrap=True)),
            card(label(tr("Theme"), "h2"), self.theme),
            card(label(tr("Language"), "h2"), self.language),
            card(label(tr("Your files"), "h2"),
                 label(tr("Settings, exclusions and your rules are kept here. Updates do not touch them."),
                       "dim", wrap=True),
                 self.config_path, row(button(tr("Open the folder"), win.open_settings_folder, look, "open"), 1)),
            card(label(tr("Downloads Sorter {0}", VERSION), "h2"),
                 label(tr("Free and open source. By MechtaFork."), "dim", wrap=True),
                 row(button(tr("Page on GitHub"), win.open_site, look, "open"), 1)),
        ), stretch=1)

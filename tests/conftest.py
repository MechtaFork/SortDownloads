"""Общее для тестов: окно вне экрана, русский язык (тексты в старых законах русские), временная папка."""
import json
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from sorter import i18n

RULES = {
    "categories": {"Медиа": ["клип"], "Документы": ["отчёт"]},
    "type_map": {"Videos": ["mp4"], "Documents": ["pdf"]},
    "managed_folders": ["Медиа", "Документы", "Videos", "Documents", "Others", "Misc"],
    "ignore": ["*.part"], "fallback_category": "Others", "fallback_type": "Misc",
}


@pytest.fixture(autouse=True)
def russian(monkeypatch):
    monkeypatch.setattr(i18n, "system_language", lambda: "ru")
    i18n.set_language("ru")
    yield
    i18n.set_language("ru")


@pytest.fixture(scope="session")
def app():
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication
    made = QApplication.instance() or QApplication([])
    made.setStyle("Fusion")
    # Вне экрана Qt не видит шрифтов Windows, а от них зависят размеры надписей.
    for name in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "SegUIVar.ttf"):
        if os.path.isfile("C:/Windows/Fonts/" + name):
            QFontDatabase.addApplicationFont("C:/Windows/Fonts/" + name)
    return made


@pytest.fixture
def place(tmp_path):
    """Папка программы: правила, настройки и загрузки с двумя файлами."""
    downloads = tmp_path / "загрузки"
    downloads.mkdir()
    for name in ("клип.mp4", "отчёт.pdf"):
        (downloads / name).write_text(name, encoding="utf-8")
    (tmp_path / "rules.json").write_text(json.dumps(RULES, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "config.json").write_text(json.dumps(
        {"downloads_path": str(downloads), "language": "ru", "theme": "dark"}), encoding="utf-8")
    return tmp_path


@pytest.fixture
def make(app, place):
    """Открывает окна на `place` и убирает их после теста."""
    from sorter.ui_qt import MainWindow
    made = []

    def build():
        made.append(MainWindow(place / "config.json"))
        return made[-1]
    yield build
    for win in made:
        win.deleteLater()


@pytest.fixture
def win(make):
    return make()


def saved(place) -> dict:
    return json.loads((place / "config.json").read_text(encoding="utf-8"))


def names(root) -> set:
    return {str(p.relative_to(root)).replace("\\", "/") for p in root.rglob("*")
            if p.is_file() and ".sorter" not in p.parts}

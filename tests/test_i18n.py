"""Законы языка: основной - английский, русский полон, окно на английском без единого русского слова."""
import ast
import json
import re
from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QAbstractButton, QLabel, QLineEdit, QTableWidget

from sorter import i18n, settings, ui_help, ui_qt
from sorter.config import Config
from sorter.i18n import tr, trn
from sorter.strings_ru import RU

ROOT = Path(__file__).resolve().parent.parent
FILES = [ROOT / "main.py", *(p for p in (ROOT / "sorter").glob("*.py") if p.name != "strings_ru.py")]


def constants():
    """Все строки кода и отдельно те, что идут прямо в tr()/trn()."""
    every, asked = set(), {}
    for path in FILES:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                every.add(node.value)
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("tr", "trn") and node.args:
                arg = node.args[0]
                for part in [arg.body, arg.orelse] if isinstance(arg, ast.IfExp) else [arg]:
                    if isinstance(part, ast.Constant):
                        asked[part.value] = f"{path.name}:{node.lineno}"
    for _key, title, paragraphs in ui_help.SECTIONS:
        asked.update(dict.fromkeys([title, *paragraphs], "ui_help"))
    asked.update({what: "ui_help" for _k, what, _m in ui_help.SHORTCUTS})
    asked.update({title: "ui_qt" for _k, title, _i in ui_qt.PAGES})
    return every, asked


def test_every_text_has_a_russian_translation_and_none_is_left_over():
    every, asked = constants()
    assert not {k: v for k, v in asked.items() if k not in RU}
    assert not [k for k in RU if k not in every], "переводы, которых никто не просит"


def test_places_and_number_forms_match():
    for key, text in RU.items():
        assert set(re.findall(r"\{\d\}", key)) == set(re.findall(r"\{\d\}", text)), key
        if len(key.split("|")) == 2 and "{0}" in key:
            assert len(text.split("|")) == 3, f"нужны три русские формы: {key}"
            for part in text.split("|"):
                assert "{0}" in part, key


def test_english_texts_are_english():
    _every, asked = constants()
    cyr = [k for k in asked if re.search("[а-яё]", k.replace("Сортировщик.exe", ""), re.I)]
    assert not cyr, cyr


@pytest.mark.parametrize("n,ru,en", [(0, "0 файлов", "0 files"), (1, "1 файл", "1 file"), (2, "2 файла", "2 files"),
                                     (5, "5 файлов", "5 files"), (11, "11 файлов", "11 files"),
                                     (12, "12 файлов", "12 files"), (21, "21 файл", "21 files"),
                                     (22, "22 файла", "22 files"), (111, "111 файлов", "111 files")])
def test_number_forms(n, ru, en):
    text = "Move {0} file|Move {0} files"
    assert trn(text, n) == "Переместить " + ru
    i18n.set_language("en")
    assert trn(text, n) == "Move " + en


def test_unknown_texts_and_languages_fall_back_to_english():
    assert tr("no such text {0}", 5) == "no such text 5"
    assert i18n.set_language("xx") == "en" == i18n.language()


def test_the_old_version_stays_russian_and_a_new_one_follows_windows(place, monkeypatch):
    """4.3 была только русской: обновление не должно внезапно заговорить по-английски."""
    monkeypatch.setattr(i18n, "system_language", lambda: "en")
    path = place / "config.json"
    path.write_text('{"downloads_path": "x"}', encoding="utf-8")
    assert Config.load(path).language == "ru"
    path.write_text('{"language": "en"}', encoding="utf-8")
    assert Config.load(path).language == "en"
    for broken in ('{"language": ["en"]}', '{"language": "zz"}'):
        path.write_text(broken, encoding="utf-8")
        assert Config.load(path).language in i18n.LANGUAGES
    path.unlink()
    for copy in place.glob("config.*"):
        copy.unlink()
    assert Config.load(path).language == "en"
    assert settings.language_for(path) == "en"


def test_the_english_window_has_no_russian(make, place):
    for name in ("клип.mp4", "отчёт.pdf"):
        (place / "загрузки" / name).unlink()
    (place / "rules.json").write_text(json.dumps({
        "categories": {"Media": ["clip"]}, "type_map": {"Videos": ["mp4"]},
        "managed_folders": ["Media", "Videos", "Others", "Misc"]}), encoding="utf-8")
    win = make()
    win.set_language("en")
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)     # прежнее, русское содержимое
    win.show()
    left = set()
    allowed = {"Русский"}
    for key, *_ in ui_qt.PAGES:
        win.open_page(key)
    win.find()
    win.do_apply()
    texts = [win.windowTitle(), win.banner.title, win.banner.text]
    for w in win.findChildren(QLabel) + win.findChildren(QAbstractButton):
        texts += [w.text(), w.toolTip(), w.accessibleName()]
    for w in win.findChildren(QLineEdit):
        texts += [w.placeholderText(), w.accessibleName()]
    for t in win.findChildren(QTableWidget):
        texts += [t.horizontalHeaderItem(c).text() for c in range(t.columnCount())] + [t.accessibleName()]
    for text in texts:
        if re.search("[а-яё]", text.replace("Сортировщик.exe", ""), re.I) and text not in allowed:
            left.add(text)
    assert not left, left
